"""Run smoke, pilot or full baseline refinement without updating Phase 5."""
import argparse
import json
import time
import subprocess
from collections import defaultdict
import duckdb
import numpy as np
import pandas as pd
from inventory_inputs import ROOT, OUT, MODELS, load
from inventory_targets import KEY,city_requirements
from inventory_pipeline import Tables
from refinement import sample,curve,objectives,sets,changes,stable,score


def peak():
    return int(subprocess.check_output(["powershell","-NoProfile","-Command",
        f"(Get-Process -Id {__import__('os').getpid()}).PeakWorkingSet64"]))/2**20


def run(mode):
    tick=time.perf_counter()
    cfg=json.loads((ROOT/"config/inventory_refinement.json").read_text())
    levels=cfg["levels"]
    assert cfg["planning"]!=cfg["evaluation"] and levels==sorted(set(levels)) and levels[0]==128
    folder=OUT/("inventory_refinement"+("" if mode=="full" else "_"+mode))
    folder.mkdir(exist_ok=True)
    daily,demand,_,seq,_,_=load()
    dates=pd.DatetimeIndex(daily.loc[daily.ordinary_day & (daily.period=="validation"),"day"].unique())
    counts=daily.groupby("city").station_id.nunique().to_dict()
    test=daily[daily.period=="test"]
    if mode!="full":
        test=test[test.day.isin(pd.to_datetime(cfg["pilot"][:1 if mode=="smoke" else None]))]
    old=duckdb.read_parquet(str(OUT/"inventory/inventory_targets.parquet")).filter(
        "scenario='baseline' and threshold_id=0").df().sort_values(["day","station_id"])
    data=defaultdict(list)
    def add(name,df,**tags):
        data[name].append(df.assign(**tags))
    residual={m:demand["replay"]-demand[m] for m in MODELS}
    for day,frame in test[test.eligible].groupby("day"):
        k=np.repeat(frame.dock_count.to_numpy(int)[:,None],24,axis=1)
        idx=frame.index.to_numpy()
        original={m:old[(old.day==day)&(old.model==m)].reset_index(drop=True) for m in MODELS}
        last={}
        base={}
        for n in levels:
            ready=True
            for m in MODELS:
                start=time.perf_counter()
                flow,seeds,bank=sample(frame,demand[m][idx],residual[m],dates,n,cfg["planning"])
                c=curve(frame,k,flow,seeds,cfg)
                t=sets(frame,c,objectives(c,cfg)["separate_90"])
                if n==128:
                    assert t.station_id.tolist()==original[m].station_id.tolist()
                    assert t.feasible_set.tolist()==original[m].feasible_set.tolist()
                    assert t.target.tolist()==original[m].target.tolist()
                    base[m]=(t,c)
                    last[m]=(t,c)
                delta=changes(t,last[m][0],c,last[m][1])
                ok=n>128 and stable(delta,cfg)
                ready &= ok
                add("simulation_stability",delta,model=m,draws=n,passed=ok,seconds=time.perf_counter()-start)
                last[m]=(t,c)
            if ready and mode!="pilot":
                break
        for m in MODELS:
            t,c=last[m]
            gap=changes(t,base[m][0],c,base[m][1])
            add("original_comparison",gap,model=m,draws=n)
            add("optimization_inventory_candidates",c,model=m)
            for label,mask in objectives(c,cfg).items():
                a=sets(frame,c,mask)
                a,city=city_requirements(a,counts)
                add("service_sets",a.drop(columns=["target","internal","ideal_delta","internal_delta"]),
                    model=m,criterion=label)
                add("optimization_city_balance",city,model=m,criterion=label)
                if label=="separate_90":
                    plan=a.copy()
            old_m=original[m]
            starts=np.column_stack([plan.initial,old_m.internal,plan.internal,old_m.target]).astype(int)
            starts.setflags(write=False)
            station=plan.drop(columns=["target","ideal_delta","threshold_id"]).assign(
                old_internal=starts[:,1],old_ideal=starts[:,3],draws=n,batch_converged=ready,
                at_limit=n==levels[-1],original_set=old_m.feasible_set)
            recent=data["simulation_stability"][-2 if m==MODELS[0] else -1]
            station["unresolved"]=recent.changed | recent.choice_changed | (recent.gap_mean_loss>cfg["mean_gap"])
            add("optimization_stations",station,model=m)
            for role,count in [("planning",n),("evaluation",cfg["evaluation_count"]),("replay",1)]:
                if role=="replay":
                    y=score(frame,k,starts,demand["replay"][idx,None],None,seq[idx])
                else:
                    flow,seeds,bank=sample(frame,demand[m][idx],residual[m],dates,count,cfg[role])
                    if m==MODELS[0]:
                        add("scenario_draws",pd.DataFrame(dict(draw=np.arange(count),
                            source_day=pd.Timestamp("2015-01-01")+pd.to_timedelta(bank,unit="D"))),
                            day=day,role=role,seed=cfg[role])
                    y=score(frame,k,starts,flow,seeds)
                add("optimization_evaluation",y,model=m,role=role)
        print(day.date(),n,ready,round(time.perf_counter()-tick,2),flush=True)
    coverage=test[KEY+["station_name","latitude","longitude","dock_count","eligible","reason",
        "snapshot_at","snapshot_age_s","effective","opening_bikes","opening_docks"]].copy()
    coverage["capacity_mismatch"]=coverage.effective!=coverage.dock_count
    coverage["provenance"]="midnight_poll"
    with duckdb.connect(config={"threads":4}) as db:
        store=Tables(db,folder)
        for name,parts in data.items():
            df=pd.concat(parts,ignore_index=True)
            if name=="optimization_stations":
                df=pd.concat([coverage.assign(model=m) for m in MODELS]).merge(
                    df.drop(columns="dock_count"),on=KEY+["model"],how="left",validate="1:1")
            if name=="optimization_city_balance":
                full=pd.MultiIndex.from_product([test.day.unique(),counts,MODELS,df.criterion.unique()],
                    names=["day","city","model","criterion"]).to_frame(index=False)
                df=full.merge(df,how="left",on=list(full.columns),validate="1:1")
                df.loc[df.stations.isna(),["stations","complete_city","exact_bound"]]=[0,False,False]
            store.add(name,df,scenario="baseline")
        store.publish()
        meta=dict(configuration=cfg,mode=mode,tables=store.schema,peak_MiB=peak(),seconds=time.perf_counter()-tick)
        (folder/"run.json").write_text(json.dumps(meta,indent=2))
        print(mode,meta["seconds"],meta["peak_MiB"])


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("mode",choices=["smoke","pilot","full"])
    run(cli.parse_args().mode)
