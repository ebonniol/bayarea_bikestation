"""Phase 6. Freeze plans before loading independent scenario outcomes."""
import argparse
from pathlib import Path
import json
import time
import pandas as pd
import numpy as np
import duckdb
from optimization_model import solve,greedy,prices
from optimization_travel import matrix
from optimization_validation import check
from inventory_inputs import OUT,ROOT,load
from inventory_engine import simulate
from refinement import sample

SOURCE=OUT/"inventory_refinement"


def read(name):
    return duckdb.read_parquet(str(SOURCE/(name+".parquet"))).df()


def validate(cfg):
    prices(cfg)
    if cfg["scenario"]!="baseline" or cfg["solver"] not in ("highs","auto","gurobi"):
        raise ValueError("unsupported scenario or solver")
    for key in ["fleet","Q","stock","storage","seed"]:
        if key=="storage" and cfg[key] is None:
            continue
        if type(cfg[key])!=int or cfg[key]<0:
            raise ValueError(key)
    for key in "speed factor stop pickup delivery load unload seconds gap km minutes budget".split():
        if key=="budget" and cfg[key] is None:
            continue
        if not np.isfinite(cfg[key]) or cfg[key]<0:
            raise ValueError(key)
    if min(cfg[k] for k in ("speed","factor","seconds","Q","fleet"))<=0 or (
            cfg["storage"] is not None and cfg["stock"]>cfg["storage"]):
        raise ValueError("invalid operating assumptions")


def evaluate(plans):
    daily,demand,_,_,_,_=load()
    dates=pd.DatetimeIndex(daily.loc[daily.ordinary_day & (daily.period=="validation"),"day"].unique())
    draws=read("scenario_draws")
    prior=read("optimization_evaluation")
    rows=[]
    for (date,city,model),group in pd.DataFrame(plans).groupby(["date","city","model"]):
        day=pd.Timestamp(date)
        frame=daily[(daily.day==day)&(daily.city==city)&daily.eligible]
        starts=np.array([[t[i] for t in group.target] for i in frame.station_id])
        audit=draws[(draws.day==day)&(draws.role=="evaluation")].sort_values("draw")
        flow,seeds,bank=sample(frame,demand[model][frame.index],demand["replay"]-demand[model],
                               dates,len(audit),int(audit.seed.iloc[0]))
        assert np.array_equal(bank,audit.source_day.dt.dayofyear.values-1)
        cap=np.repeat(frame.dock_count.to_numpy(int)[:,None],24,axis=1)
        r=simulate(flow,cap,starts,"random",seeds,detailed=False)[0]
        req=flow.sum(axis=(0,2)).mean(0)
        old=prior[(prior.role=="evaluation")&(prior.model==model)&(prior.city==city)&(prior.day==day)]
        for j,plan in enumerate(group.itertuples()):
            a,b=r[:,j,:,:2].sum(0).mean(0)
            if plan.policy in ("initial","internal"):
                ref=old[old.policy==("initial" if plan.policy=="initial" else "refined")]
                np.testing.assert_allclose([a,b],[ref.miss_rental.sum(),ref.miss_return.sum()])
            rows.append(dict(id=plan.id,rental_failures=a,return_failures=b,failures=a+b,
                rental_rate=1-a/req[0] if req[0] else 1,return_rate=1-b/req[1] if req[1] else 1))
    return pd.DataFrame(rows)


def run(cfg,smoke):
    start=time.perf_counter()
    validate(cfg)
    folder=(ROOT/cfg["output"]).resolve()
    if folder.parent!=OUT or not folder.name.startswith("optimization"):
        raise ValueError("use outputs/optimization*")
    if smoke:
        folder=OUT/"optimization_smoke"
    cache=folder/"matrices"
    cache.mkdir(parents=True,exist_ok=True)
    s0=read("optimization_stations")
    c0=read("optimization_inventory_candidates")
    assert len(c0)==159332 and len(s0)==8680
    assert len(read("service_sets"))==59780 and len(read("optimization_city_balance"))==4340
    tables={k:[] for k in ("instances","results","station_allocations","routes","route_stops","solver_benchmarks")}
    plans=[]
    for city in cfg["cities"][:1 if smoke else None]:
        for date in cfg["dates"][:1 if smoke else None]:
            for model in cfg["models"][:1 if smoke else None]:
                def select(df):
                    return df[(df.day==date)&(df.model==model)&(df.city==city)&(df.scenario==cfg["scenario"])]
                raw=select(s0)
                if raw.empty:
                    raise ValueError("unknown station scope")
                s=raw[raw.eligible].set_index("station_id").sort_index()
                if s.empty:
                    continue
                c=select(c0).sort_values(["station_id","opening"])
                travel,coords,key=matrix(s,c,cfg,cache)
                cases={"base":{}}
                if not smoke and model=="hurdle" and date=="2015-08-25" and city in ["San Jose","San Francisco"]:
                    cases.update(cfg["experiments"])
                for case,override in cases.items():
                    local={**cfg,**override,"weights":{**cfg["weights"],**override.get("weights",{})}}
                    validate(local)
                    instance=len(tables["instances"])
                    tag=dict(instance=instance,city=city,date=date,model=model,profile=case,scenario=cfg["scenario"])
                    tables["instances"].append(dict(**tag,matrix=key,depot_lat=coords[0][0],depot_lon=coords[0][1],
                        stations=len(s),infeasible=int((~s.feasible).sum()),unstable=int(s.unresolved.sum()),
                        **{k:local[k] for k in ["fleet","Q","km","minutes","stock","budget"]},
                        weights=json.dumps(local["weights"])))
                    fixed=None
                    for policy in ["initial","internal","allocation","sequential","joint","greedy"]:
                        sid=f"{instance}-{policy}"
                        info={}
                        tick=time.perf_counter()
                        if policy in ("initial","internal"):
                            target=s["initial" if policy=="initial" else "internal"].astype(int).to_dict()
                            arcs=None
                        elif policy=="greedy":
                            target,arcs=greedy(s,c,local,travel)
                        else:
                            if policy=="sequential" and fixed is None:
                                continue
                            target,arcs,info=solve(s,c,local,None if policy=="allocation" else travel,
                                                   fixed if policy=="sequential" else None)
                            tables["solver_benchmarks"].append(dict(**tag,id=sid,policy=policy,**info))
                            if target is None:
                                continue
                            if policy=="allocation":
                                fixed=target
                            if policy=="sequential" and target!=fixed:
                                raise ValueError("fixed target mismatch")
                        elapsed=time.perf_counter()-tick
                        result,routes,events=check(s,c,local,travel,coords,target,arcs,info.get("objective"))
                        tables["results"].append(dict(**tag,id=sid,policy=policy,**result,
                            seconds=info.get("seconds",elapsed),gap=info.get("gap"),
                            status=info.get("status","heuristic" if policy=="greedy" else "comparison")))
                        for name,rows in [("route_stops",events),("routes",routes)]:
                            tables[name].extend(dict(id=sid,**r) for r in rows)
                        tables["station_allocations"].extend(dict(id=sid,station_id=i,name=r.station_name,
                            lat=r.latitude,lon=r.longitude,initial=int(r.initial),final=target[i],capacity=int(r.capacity),
                            feasible=r.feasible,unresolved=r.unresolved) for i,r in s.iterrows())
                        plans.append(dict(**tag,id=sid,target=target,policy=policy))
                    print(instance,city,date,model,case,round(time.perf_counter()-start,1),flush=True)
    data={name:pd.DataFrame(rows) for name,rows in tables.items()}
    data["exclusions"]=s0[~s0.eligible][["day","city","station_id","model","reason"]]
    if plans:
        data["evaluation"]=evaluate(plans)
    for name,df in data.items():
        if df.empty:
            continue
        path=folder/("optimization_"+name)
        duckdb.from_df(df).write_parquet(str(path)+".parquet",compression="zstd")
        df.head(15).to_csv(str(path)+"_preview.csv",index=False)
    (folder/"run.json").write_text(json.dumps(dict(config=cfg,smoke=smoke,seconds=time.perf_counter()-start),indent=2))
    print("finished",time.perf_counter()-start)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--config",type=Path,default=ROOT/"config/optimization.json")
    cli.add_argument("--smoke",action="store_true")
    args=cli.parse_args()
    run(json.loads(args.config.read_text()),args.smoke)
