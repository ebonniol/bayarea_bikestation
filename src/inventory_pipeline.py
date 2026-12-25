"""Batch computations and local publication. Never fit a demand model."""
from pathlib import Path
from uuid import uuid4
from time import perf_counter
import numpy as np
import pandas as pd
import duckdb
from inventory_inputs import blocks,draws,library
from inventory_engine import simulate
from inventory_targets import candidates,city_requirements,KEY
from inventory_scenarios import scenario
from inventory_evaluation import hourly,evaluate,ledger,aggregate


class Tables:
    def __init__(self,db,folder):
        self.db=db
        self.folder=folder
        self.names=[]
        self.schema={}

    def add(self,name,data,**tags):
        batch=data.assign(**tags)
        if name not in self.names:
            self.db.execute(f"create table {name} as from batch")
            self.names.append(name)
        else:
            self.db.execute(f"insert into {name} by name from batch")

    def get(self,name):
        return self.db.table(name).df()

    def publish(self):
        for name in self.names:
            dest=self.folder/(name+".parquet")
            tmp=dest.with_name(uuid4().hex+".tmp")
            try:
                self.db.table(name).write_parquet(str(tmp),compression="zstd")
                tmp.replace(dest)
            finally:
                tmp.unlink(missing_ok=True)
            rel=self.db.table(name)
            self.schema[name]={"rows":rel.shape[0],"bytes":dest.stat().st_size,
                               "fields":dict(zip(rel.columns,map(str,rel.types)))}
            rel.limit(12).df().to_csv(self.folder/(name+"_preview.csv"),index=False)


def tag(model,method,name):
    return dict(model=model,method=method,scenario=name)


def deterministic(store,frame,flow,x,k,obs,seq,model,method,transit,counts):
    flow=flow[:,None]
    result,path=simulate(flow,k,x[:,None],method,replay=seq if method=="replay" else None)
    kw=tag(model,method,"baseline")
    store.add("deterministic_inventory",hourly(frame,k,flow,path[:,0],"initial",obs,x),**kw)
    store.add("inventory_validation",evaluate(frame,x,k,flow,path[:,0],result[:,0],"initial",obs),**kw)
    store.add("accounting",ledger(frame,x,flow,path[:,0],"initial",transit,counts),**kw)


def calibration(flow,raw,means,obs,day,model,name):
    rows=[]
    for i,endpoint in enumerate(["rentals","returns"]):
        for label,y in [("forecast",means[:,None,:,i]),("raw",raw[:,:,:,i]),
                        ("clipped",np.maximum(raw[:,:,:,i],0)),("integer",flow[:,:,:,i])]:
            rows.append(dict(model=model,scenario=name,endpoint=endpoint,stage=label,
                first_day=day.min(),last_day=day.max(),n=y.size,mean=y.mean(),variance=y.var(),
                bias=y.mean()-obs[:,:,i].mean(),change=y.mean()-means[:,:,i].mean(),
                negative_share=(y<0).mean()))
    return pd.DataFrame(rows)


def convergence(frame,x,flow,result,model,elapsed):
    records=[]
    n=flow.shape[1]
    losses=result[:,0,:,:2].sum(2)
    for count in sorted({min(n,v) for v in [16,32,64,128,n]}):
        part=losses[:,:count]
        # Independent simulation replicates within each date. Average cities jointly.
        se=[]
        for idx in frame.groupby("day").indices.values():
            if count>1:
                se.append(part[idx].mean(0).std(ddof=1)/np.sqrt(count))
        records.append(dict(model=model,first_day=frame.day.min(),station_days=len(x),draws=count,
            mean_loss=part.mean(),mean_abs_gap_to_full=abs(part.mean(1)-losses.mean(1)).mean(),
            daily_mean_mcse=np.mean(se) if se else np.nan,stockout_probability=(result[:,0,:count,2]==0).mean(),
            seconds_full_batch=elapsed))
    return pd.DataFrame(records)


def stochastic(store,frame,sc,means,k,x,bank,residual,observed,real,model,cfg,transit,counts,examples,seq):
    tick=perf_counter()
    name=sc["name"]
    order=sc.get("order","random")
    seeds=(frame.index.to_numpy(dtype=np.uint64)*100003+cfg["seed"])%(2**32)
    flow,raw=draws(frame,means,residual,bank)
    kw=tag(model,"mc",name)
    store.add("draw_diagnostics",calibration(flow,raw,means,real,frame.day,model,name))
    curves,targets=candidates(frame,x,k,means,flow,order,seeds,cfg["thresholds"])
    targets,city=city_requirements(targets,counts)
    store.add("opening_inventory_candidates",curves,**kw)
    store.add("inventory_targets",targets,**kw)
    store.add("city_inventory_balance",city,**kw)
    primary=targets[targets.threshold_id==0]
    starts=primary[["initial","internal","target"]].to_numpy(int)
    if name=="baseline":
        # Freeze the allocation before inspecting that day's actual events.
        replay,history=simulate(real[:,None],k,starts,"replay",replay=seq)
        for j,policy in enumerate(["initial","internal","ideal"]):
            daily=evaluate(frame,x,k,real[:,None],history[:,j],replay[:,j],policy,observed)
            store.add("inventory_validation",daily,**tag(model,"policy_replay",name))
    # Same row seeds and draw order as the candidate enumeration.
    result,path=simulate(flow,k,starts,order,seeds)
    if name=="baseline":
        store.add("convergence",convergence(frame,x,flow,result,model,perf_counter()-tick))
    for j,policy in enumerate(["initial","internal","ideal"]):
        subset=path[:,j]
        daily=evaluate(frame,x,k,flow,subset,result[:,j],policy,observed)
        if j==0:
            check=curves.loc[curves.opening.to_numpy()==np.repeat(x,k[:,0]+1)]
            if not np.allclose(check.miss_rental,daily.miss_rental):
                raise ValueError("common random numbers failed")
        store.add("inventory_validation",daily,**kw)
        store.add("stochastic_inventory_summary",hourly(frame,k,flow,subset,policy,observed,x),**kw)
        store.add("accounting",ledger(frame,x,flow,subset,policy,transit,counts),**kw)
        if name=="baseline" and j==0:
            take=frame.day.isin(examples).values
            if take.any():
                for draw in range(min(2,flow.shape[1])):
                    selected=hourly(frame[take],k[take],flow[take,draw:draw+1],
                                    subset[take,draw:draw+1],policy,observed[take],x[take])
                    store.add("example_paths",selected,draw=draw,**kw)


def run_batches(store,inputs,args,cfg,selected,example_dates):
    daily,demand,obs,seq,transit,ties=inputs
    counts=daily.groupby("city").station_id.nunique().to_dict()
    dates=pd.DatetimeIndex(daily.loc[daily.ordinary_day & (daily.period=="validation"),"day"].unique())
    daily["earlier_blocks"]=daily.day.map({day:len(library(day,dates)) for day in pd.DatetimeIndex(daily.day.unique())})
    daily["selected"]=daily.index.isin(selected.index)
    store.add("opening_audit",daily)
    store.add("transit_proxy",transit)
    models=args.model or ["hurdle","poisson_history"]
    days=pd.DatetimeIndex(selected.day.unique())
    test_days=days[days>=pd.Timestamp("2015-07-01")] if args.mode=="historical" else days
    mask=selected.eligible.astype(bool)
    for start in range(0,len(days),20):
        d=selected[mask & selected.day.isin(days[start:start+20])]
        if d.empty:
            continue
        idx=d.index.to_numpy()
        x,k,_=scenario(d,demand["replay"][idx],{})
        x=x.astype(int)
        deterministic(store,d,demand["replay"][idx],x,k,obs[idx],seq[idx],"observed","replay",transit,counts)
        for model in models:
            means=demand[model][idx]
            inp=d[KEY+["period","station_name","latitude","longitude","dock_count","snapshot_at","snapshot_age_s","opening_bikes","prior_mean"]]
            hourly_in=inp.iloc[np.repeat(np.arange(len(d)),24)].reset_index(drop=True)
            hourly_in["hour"]=np.tile(np.arange(24),len(d))
            hourly_in["rentals"]=means[:,:,0].ravel()
            hourly_in["returns"]=means[:,:,1].ravel()
            store.add("inventory_inputs",hourly_in,model=model)
            for order in ["departures","arrivals"]:
                deterministic(store,d,means,x,k,obs[idx],None,model,order,transit,counts)
    print("Completed deterministic and historical replay",flush=True)
    for sc in cfg["scenarios"]:
        name=sc["name"]
        scope=test_days if name=="baseline" or args.mode!="historical" else test_days.intersection(pd.to_datetime(cfg["stress_dates"]))
        bank=blocks(scope,dates,cfg["simulations"],cfg["seed"],cfg["minimum_blocks"],sc.get("block"))
        if bank:
            store.add("residual_dates",pd.DataFrame([dict(day=day,draw=j,source_day=pd.Timestamp("2015-01-01")+pd.Timedelta(days=int(val)))
                        for day,sources in bank.items() for j,val in enumerate(sources)]),scenario=name)
        for model in models:
            residual=demand["replay"]-demand[model]
            for start in range(0,len(scope),max(1,min(10,1024//cfg["simulations"]))):
                d=selected[selected.day.isin(scope[start:start+max(1,min(10,1024//cfg["simulations"]))])]
                x,k,means=scenario(d,demand[model][d.index],sc)
                reasons=np.select([~d.ordinary_day,~np.isfinite(x),x>k[:,0],~d.day.isin(bank.keys())],
                    ["clock","missing_start","removal_required","no_eligible_block"],"included")
                audit=d[KEY].assign(reason=reasons,proposed_opening=x,capacity=k[:,0],
                        removal_required=np.maximum(x-k[:,0],0),rental_requests=means[:,:,0].sum(1),
                        return_requests=means[:,:,1].sum(1))
                store.add("scenario_coverage",audit,model=model,scenario=name)
                ok=reasons=="included"
                if not ok.any():
                    continue
                frame=d[ok]
                idx=frame.index.to_numpy()
                stochastic(store,frame,sc,means[ok],k[ok],x[ok].astype(int),bank,residual,
                           obs[idx],demand["replay"][idx],model,cfg,transit,counts,example_dates,seq[idx])
        print("Completed scenario",name,flush=True)
    return dates
