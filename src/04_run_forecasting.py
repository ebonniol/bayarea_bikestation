"""Historical pooled backtest. Default always refits. Smoke outputs stay isolated."""
import os
os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="4"
import argparse
from time import perf_counter
from hashlib import sha256
import platform
import importlib.metadata
import json
import runpy
import psutil
from forecast_fit import ROOT, prepare, validation, predict, save, META, pd, np, duckdb
from forecast_features import DATA, load, TARGETS
from forecast_models import MODELS, PARAM, SEED
from forecast_metrics import score,select,sensitivity
from forecast_uncertainty import intervals, diagnostics, dependence, draw_block
from forecast_scenarios import stress, planning_inputs, KINDS
from check_file_accessibility import validate


def read(path):
    with duckdb.connect() as db:
        return db.read_parquet(str(path)).df()


def freeze(val,log,imp,work,advance,smoke):
    scores=score(val,MODELS,"validation",False)
    winner,base,ranking=select(scores)
    print("Validation only",ranking.to_string(index=False),flush=True)
    spec=dict(model=winner,baseline=base,advance=advance,smoke=smoke,version="4.0",parameters=PARAM,
              validation_months=sorted(val.fold.unique()),test="2015-07-01 through 2015-08-31",
              initial_training_end="2014-12-31",seed=SEED,python=platform.python_version(),
              packages={p:importlib.metadata.version(p) for p in
                        ["duckdb","numpy","pandas","scipy","lightgbm","holidays","plotly","psutil"]},
              inputs={p.name:sha256(p.read_bytes()).hexdigest() for p in
                      [DATA/"station_hour.parquet",DATA/"trips_clean.parquet"]},
              candidates=MODELS,rounds=5 if smoke else 75,leaves={"default":31,"deep":63})
    (work/"frozen.json").write_text(json.dumps(spec,indent=2),encoding="utf8")
    return spec,scores,ranking


def final_fit(f,spec,work):
    models=list(dict.fromkeys([spec["model"],spec["baseline"],"weekly_mean","naive"]))
    test,log,imp=predict(f,["2015-07"],models,spec["advance"],spec["smoke"],True)
    save(test,work/"test_cache.parquet")
    log.to_csv(work/"final_training.csv",index=False)
    return test,log


def deliver(root,val,test,log,imp,spec,scores,ranking):
    from forecast_report import document
    from forecast_dashboard import dashboard
    report=root/"reports"
    forecast=root/"forecasts"
    for folder in (report,forecast):
        folder.mkdir(exist_ok=True,parents=True)
    selected,base=spec["model"],spec["baseline"]
    models=list(dict.fromkeys([selected,base,"weekly_mean","naive"]))
    metrics=pd.concat([scores,score(test,models,"test")],ignore_index=True)
    f=pd.concat([val,test],ignore_index=True)
    bounds,calibration=intervals(f,selected)
    sensitivity_rows=[]
    raw=load()
    for period,g in [("validation",val),("test",test)]:
        sensitivity_rows.append(sensitivity(g,raw,selected).assign(period=period))
    zero=diagnostics(val,log)
    tables={"model_comparison":metrics[metrics.dimension=="network"],"model_ranking":ranking,
        "forecast_folds":metrics[metrics.dimension=="fold"],"forecast_cities":metrics[metrics.dimension=="city"],
        "forecast_stations":metrics[metrics.dimension=="station"],
        "forecast_groups":metrics[~metrics.dimension.isin(["network","fold","city","station"])],
        "forecast_sensitivity":pd.concat(sensitivity_rows),"forecast_uncertainty":calibration,
        "forecast_dependence":dependence(f,selected),"forecast_training":log,
        "forecast_importance":imp,"forecast_zeros":zero,
        "forecast_ablation":scores[(scores.dimension=="network")&scores.model.isin(["calendar","history","context","deep","poisson","poisson_history"])]}
    for key,df in tables.items():
        df.to_csv(report/(key+".csv"),index=False,float_format="%.9g")
    published=f[META].copy()
    for t in TARGETS:
        published["predicted_"+t]=f[t+"_"+selected]
    published["predicted_net_flow"]=published.predicted_arrivals-published.predicted_departures
    published["model_id"]=selected
    published["model_version"]=spec["version"]
    published["forecast_type"]="historical_observed_demand_forecast"
    published["quality_flag"]=np.where(f.ordinary,"ordinary","DST_diagnostic")
    published=published.join(bounds.drop(columns=["station_id","stamp","fold"]))
    for label,mask in [("validation",f.fold!="test"),("test",f.fold=="test")]:
        save(published[mask],forecast/(label+".parquet"))
    save(bounds.assign(kind="marginal_uncertainty"),forecast/"uncertainty.parquet")
    save(f[["station_id","stamp","fold"]+TARGETS].assign(kind="observed_completed"),forecast/"actuals.parquet")
    demo=published[published.day==test.day.min()].copy()
    save(demo,forecast/"operational_example.parquet")
    station=int(demo.station_id.min())
    save(pd.concat([stress(demo,k,.20,[station]) for k in KINDS]),forecast/"latent_examples.parquet")
    save(draw_block(val,test[test.day==test.day.min()],selected,SEED),forecast/"block_draw.parquet")
    save(planning_inputs(demo,.10,{station:1},{(station,demo.stamp.min()):1},
                         {(station,demo.stamp.min()):1}),forecast/"planning_example.parquet")
    document(report,spec,tables,test)
    dashboard(report,spec,tables,test,published[published.fold=="test"].reset_index(drop=True))
    return tables


def output_root(advance, smoke):
    """Keep the original midnight and smoke layouts, isolate each earlier issue."""
    if not 0 <= advance <= 23:
        raise ValueError("advance must be 0..23 hours before midnight")
    root = ROOT / "outputs"
    if advance:
        root = root / "alternate_cutoffs" / f"advance_{advance:02d}h"
    return root / "smoke" if smoke else root


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke",action="store_true")
    parser.add_argument("--advance",type=int,default=0)
    args=parser.parse_args()
    root=output_root(args.advance,args.smoke)
    work=root/"models"
    tick=perf_counter()
    f,val,log,imp=validation(work,args.advance,args.smoke)
    spec,scores,ranking=freeze(val,log,imp,work,args.advance,args.smoke)
    test,last=final_fit(f,spec,work)
    del f
    finish(root,val,test,pd.concat([log,last]),imp,spec,scores,ranking,tick)


def finish(root,val,test,log,imp,spec,scores,ranking,tick,prior=0):
    tables=deliver(root,val,test,log,imp,spec,scores,ranking)
    spec["elapsed_s_before_checks"]=prior+perf_counter()-tick
    mem=psutil.Process().memory_info()
    spec["peak_working_set_bytes"]=getattr(mem,"peak_wset",mem.rss)
    (root/"reports/model_metadata.json").write_text(json.dumps(spec,indent=2),encoding="utf8")
    runpy.run_path(str(ROOT/"tests/test_forecasting.py"))["verify"](root,spec)
    validate(p for folder in ["forecasts","models","reports"] for p in (root/folder).glob("*") if p.is_file())
    print(f"Completed in {prior+perf_counter()-tick:.1f}s",flush=True)


if __name__=="__main__":
    main()
