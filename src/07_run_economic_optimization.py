"""Daily planning, then paired evaluation without feedback into planning."""
import json,time
from pathlib import Path
import numpy as np
import pandas as pd
import duckdb
from economic_planner import plan
from economic_model import CFG,F,OUT,read,threshold,COMPONENTS,configure,inputs,audit,certify
from refine_search import encode,decode
from economic_runs import cases,sibling
from check_file_accessibility import validate
from refinement import sample
from inventory_inputs import load
from inventory_engine import simulate


def publish(path,data):
    with sibling(path) as tmp:
        if isinstance(data,str):
            tmp.write_text(data,encoding="utf8")
        else:
            data.to_csv(tmp,index=False,float_format="%.10g",encoding="utf8")


def independent(fleet,alloc,instances):
    daily,demand,_,_,_,_=load()
    dates=pd.DatetimeIndex(daily.loc[daily.ordinary_day & (daily.period=="validation"),"day"].unique())
    bank=read("scenario_draws")
    results=[]
    for (date,city,model),group in fleet.merge(instances,on="case",suffixes=("","_instance")).groupby(["date","city","model"]):
        frame=daily[(daily.day==date)&(daily.city==city)&daily.eligible]
        audit=bank[(bank.day==date)&(bank.role=="evaluation")].sort_values("draw")
        flow,seeds,sources=sample(frame,demand[model][frame.index],demand["replay"]-demand[model],
                                  dates,len(audit),int(audit.seed.iloc[0]))
        np.testing.assert_array_equal(sources,audit.source_day.dt.dayofyear.values-1)
        cap=np.repeat(frame.dock_count.to_numpy(int)[:,None],24,axis=1)
        req=flow.sum(2)
        cache={}
        def draw(q):
            key=tuple(q)
            if key not in cache:
                cache[key]=simulate(flow,cap,np.array(key)[:,None],"random",seeds,detailed=False)[0][:,0,:,:2]
            return cache[key]
        initial=draw(frame.opening_bikes.astype(int))
        for r in group.itertuples():
            x=alloc[alloc.id==r.id].set_index("station_id").loc[frame.station_id]
            z=draw(x.final)
            p=json.loads(r.rates)
            def penalties(loss):
                total=loss.sum(0)
                fill=1-np.divide(loss.mean(1),req.mean(1),out=np.zeros_like(loss.mean(1)),where=req.mean(1)>0)
                floor=p["shortfall_cost"]*np.maximum(r.service_target-fill,0).sum()
                return total[:,0]*p["penalty_per_unfulfilled_rental"]+total[:,1]*p["penalty_per_unfulfilled_return"]+floor
            service=penalties(z)
            total=service+r.operator+r.depot_penalty
            no=penalties(initial)
            gain=no-total
            a,b=z.sum(0).mean(0)
            d,h=req.sum(0).mean(0)
            results.append(dict(case=r.case,id=r.id,fleet=r.fleet,chosen=r.chosen,draws=len(total),
                rental_failures=a,return_failures=b,rental_rate=1-a/d if d else 1,return_rate=1-b/h if h else 1,
                initial_failures=initial.sum((0,2)).mean(),operator=r.operator,depot_penalty=r.depot_penalty,
                service=service.mean(),total=total.mean(),baseline=no.mean(),benefit=gain.mean(),
                p05=np.quantile(total,.05),median=np.median(total),p95=np.quantile(total,.95),
                probability_better=(gain>1e-9).mean(),benefit_se=gain.std(ddof=1)/np.sqrt(len(gain))))
    return pd.DataFrame(results)


def exchange(native):
    """Propagate compatible planning tours, never solver bounds, across experiments."""
    pool={}
    for name,(t,records,plans,s,c,xy) in native.items():
        key=t["city"],t["date"],t["model"]
        b=s.initial.astype(int).to_dict()
        for r in records:
            if not r["used"] or r["method"].startswith(("reference_","prior_")):
                continue
            q,a=plans[r["id"]][:2]
            paths=tuple(tuple(p) for p in decode(q,a,b,r["fleet"]) if p)
            pool.setdefault(key,{}).setdefault(paths,r["id"])
    for name,(t,records,plans,s,c,xy) in native.items():
        tick=time.perf_counter()
        key=t["city"],t["date"],t["model"]
        b=s.initial.astype(int).to_dict()
        d=inputs(*key,t["travel"],t["service_target"])[2]
        candidates=[]
        for paths,source in pool.get(key,{}).items():
            cfg=configure(t["rates"],len(paths),t["Q"],t["stock"],t["mode"])
            x=encode(paths,b,cfg,d)
            if x:
                candidates.append((source,x[0],x[1],len(paths)))
        by_n={}
        for r in t["fleet_comparison"]:
            n=r["fleet"]
            cfg=configure(t["rates"],n,t["Q"],t["stock"],t["mode"])
            seen={tuple(sorted(plans[v["id"]][1].items())) for v in records if v["fleet"]==n}
            for source,q,a,count in candidates:
                signature=tuple(sorted(a.items()))
                if count>n or signature in seen:
                    continue
                seen.add(signature)
                bill,v,e=audit(s,c,cfg,d,xy,q,a)
                sid=f"{name}-{n}-from-{source}"
                records.append(dict(case=name,id=sid,fleet=n,method="from-"+source,**bill))
                plans[sid]=q,a,v,e
            best=min((v for v in records if v["fleet"]==n),key=lambda v:(v["total"],v["used"],v["S"],v["D"],v["id"]))
            r.update(best)
            assert r["lower"]<=r["total"]+1e-5
            r["gap"]=max(0,r["total"]-r["lower"])/max(1e-5,r["total"])
            by_n[n]=r
        best=min(by_n,key=lambda n:(by_n[n]["total"],n))
        cost=by_n[best]["total"]
        rivals=[n for n,v in by_n.items() if n!=best and v["lower"]<cost-1e-5]
        t.update(id=by_n[best]["id"],fleet=best,used=by_n[best]["used"],total=cost,benefit=t["baseline"]-cost,
                 certified=certify(by_n,best),fleet_separated=not rivals,competing=rivals,
                 runtime=t["runtime"]+time.perf_counter()-tick)


def main():
    start=time.perf_counter()
    instances,records,summary,solvers,stations,routes,stops=[],[],[],[],[],[],[]
    native={}
    for name,kwargs in cases():
        native[name]=plan(**kwargs,name=name,cache=True,details=True)
        print("native",name,flush=True)
    exchange(native)
    for name,(t,alternatives,plans,s,c,xy) in native.items():
        instances.append({k:json.dumps(v) if isinstance(v,(list,dict)) else v for k,v in t.items()
                          if k not in ["physical_and_costs","routes","stops","fleet_comparison","changes","diagnostics"]})
        records.extend(alternatives)
        solvers.extend(t["diagnostics"])
        curves=c.set_index(["station_id","opening"])
        for win in t["fleet_comparison"]:
            sid=win["id"]
            n=win["fleet"]
            options=[r for r in alternatives if r["fleet"]==n]
            def cheapest(prefix):
                return min((r["total"] for r in options if r["method"].startswith(prefix)),default=np.nan)
            base=t["fleet_comparison"][0]
            summary.append(dict(**win,chosen=sid==t["id"],baseline=base["total"],
                gross_avoided=base["service"]-win["service"],benefit=base["total"]-win["total"],
                pct_change=100*(win["total"]/base["total"]-1) if base["total"] else None,
                prior=min(base["total"]+win["availability"],min((a["total"] for a in options if
                    a["method"].startswith(("prior_","reference_"))),default=np.inf)),
                reference=cheapest("reference_"),milp=cheapest("milp")))
            q,_,vehicles,events=plans[sid]
            routes.extend(dict(id=sid,**r) for r in vehicles)
            stops.extend(dict(id=sid,**r) for r in events)
            for i,row in s.iterrows():
                a=curves.loc[i,q[i]]
                stations.append(dict(id=sid,station_id=i,name=row.station_name,lat=xy[i][0],lon=xy[i][1],
                    initial=row.initial,final=q[i],capacity=row.capacity,miss_rental=a.miss_rental,
                    miss_return=a.miss_return,depot_lat=xy[0][0],depot_lon=xy[0][1]))
        print(name,t["fleet"],round(t["benefit"],2),round(t["runtime"],1),flush=True)
    tables={k:pd.DataFrame(v) for k,v in dict(instances=instances,candidate_solutions=records,
        fleet_comparison=summary,solver_benchmarks=solvers,station_allocations=stations,
        routes=routes,route_stops=stops).items()}
    fleet=tables["fleet_comparison"]
    tables["independent_evaluation"]=independent(fleet,tables["station_allocations"],tables["instances"])
    tables["selected_solutions"]=fleet[fleet.chosen].copy()
    rows=[]
    for name,g in fleet.groupby("case"):
        g=g.sort_values("fleet")
        initial=g.iloc[0]
        p=json.loads(tables["instances"].set_index("case").loc[name,"rates"])
        for j in range(1,len(g)):
            r=g.iloc[j]
            for i in sorted({0,j-1}):
                a=g.iloc[i]
                dr,dt=a.R-r.R,a["T"]-r["T"]
                expense=r.operator-a.operator+r.depot_penalty-a.depot_penalty+r.floor_penalty-a.floor_penalty
                rows.append(dict(case=name,base_fleet=i,new_fleet=j,rental_avoided=dr,return_avoided=dt,
                    extra_non_endpoint=expense,equal_value=threshold(expense,dr+dt),
                    rental_value=threshold(expense-dt*p["penalty_per_unfulfilled_return"],dr),
                    fixed_per_added=(a.variable-r.variable)/(j-i)))
    tables["break_even"]=pd.DataFrame(rows)
    common=fleet[fleet.case.isin(["central","weekend"])].groupby("fleet")[["total","lower","availability","used"]].sum()
    common["preferred"]=common.index==common.total.idxmin()
    tables["common_fleet"]=common.reset_index()
    meta=dict(config=CFG,elapsed_excluding_solver=time.perf_counter()-start,tables={})
    files=[]
    with duckdb.connect() as db:
        for k,frame in tables.items():
            file=F/f"economic_{k}.parquet"
            rel=db.from_df(frame)
            with sibling(file) as tmp:
                rel.write_parquet(str(tmp),compression="zstd")
            preview=file.with_name(file.stem+"_preview.csv")
            publish(preview,frame.head(12))
            files.extend([file,preview])
            meta["tables"][k]=dict(rows=len(frame),bytes=file.stat().st_size,fields=dict(zip(rel.columns,map(str,rel.types))))
    publish(F/"run.json",json.dumps(meta,indent=2))
    validate(files+[F/"run.json"])


if __name__=="__main__":
    main()
