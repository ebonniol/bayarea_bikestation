"""Persist validated alternatives, then score frozen starts on the earlier evaluation stream."""
import argparse
import time
import json
import duckdb
import pandas as pd
import numpy as np
from refine_exact import F,CFG,CACHE,case,original,oldbench,read
from refine_search import improve,choose,gap,fixed_routes,decode,encode
from optimization_model import greedy
from optimization_validation import check
from inventory_inputs import load
from inventory_engine import simulate
from refinement import sample


def evaluate(plans):
    daily,demand,_,_,_,_=load()
    dates=pd.DatetimeIndex(daily.loc[daily.ordinary_day & (daily.period=="validation"),"day"].unique())
    draws=read("scenario_draws","inventory_refinement")
    ref=read("optimization_evaluation","inventory_refinement")
    rows=[]
    for (date,city,model),g in pd.DataFrame(plans).groupby(["date","city","model"]):
        day=pd.Timestamp(date)
        frame=daily[(daily.day==day)&(daily.city==city)&daily.eligible]
        audit=draws[(draws.day==day)&(draws.role=="evaluation")].sort_values("draw")
        flow,seeds,bank=sample(frame,demand[model][frame.index],demand["replay"]-demand[model],
                               dates,len(audit),int(audit.seed.iloc[0]))
        assert np.array_equal(bank,audit.source_day.dt.dayofyear.values-1)
        cap=np.repeat(frame.dock_count.to_numpy(int)[:,None],24,axis=1)
        req=flow.sum(axis=(0,2)).mean(0)
        old=ref[(ref.role=="evaluation")&(ref.model==model)&(ref.city==city)&(ref.day==day)]
        unique={}
        for p in g.itertuples():
            key=tuple(p.target[i] for i in frame.station_id)
            if key not in unique:
                r=simulate(flow,cap,np.array(key)[:,None],"random",seeds,detailed=False)[0][:,0,:,:2].mean(1)
                rate=1-np.divide(r,flow.sum(2).mean(1),out=np.zeros_like(r),where=flow.sum(2).mean(1)>0)
                unique[key]=(*r.sum(0),np.maximum(.95-rate,0).sum())
            a,b,short=unique[key]
            if p.method in ("initial","internal"):
                check_ref=old[old.policy==("initial" if p.method=="initial" else "refined")]
                np.testing.assert_allclose([a,b],[check_ref.miss_rental.sum(),check_ref.miss_return.sum()])
            rows.append(dict(id=p.id,requests_rental=req[0],requests_return=req[1],fulfilled=req[0]-a,
                accepted=req[1]-b,miss_rental=a,miss_return=b,failures=a+b,evaluation_shortfall=short,
                rental_rate=1-a/req[0] if req[0] else 1,return_rate=1-b/req[1] if req[1] else 1,
                evaluation_seed=int(audit.seed.iloc[0]),evaluation_draws=len(bank)))
    return pd.DataFrame(rows)


def run(mode):
    tick=time.perf_counter()
    tables={k:[] for k in ["instances","solver_progress","station_allocations","routes","route_stops","selection_history"]}
    plans=[]
    contexts={}
    candidates=[]
    for index in CFG["instances"]+list(CFG["extra"])+CFG["roads"]:
        start=time.perf_counter()
        row,cfg,s,c,d,xy,key=case(index)
        b=s.initial.astype(int).to_dict()
        label=str(index)
        origin=int(label.split("_")[1]) if label.startswith("road_") else index if isinstance(index,int) else 25
        tag=dict(instance=label,city=row.city,date=row.date,model=row.model,identity=key,travel_source=cfg["distance"])
        fixed=original(origin,"allocation")[0]
        blockers=[i for i in b if abs(fixed[i]-b[i])>cfg["Q"]]
        table=dict(**tag,profile=row.profile,fleet=cfg["fleet"],Q=cfg["Q"],stock=cfg["stock"],
            depot_lat=xy[0][0],depot_lon=xy[0][1],max_minutes=cfg["minutes"],km_limit=cfg["km"],
            blockers=" ".join(map(str,blockers)),max_transfer=max(abs(fixed[i]-b[i]) for i in b),
            weights=json.dumps(cfg["weights"]),references=json.dumps(cfg["references"]))
        tables["instances"].append(table)
        records=[]
        bounds=[]
        solutions={}
        def add(method,q,a,elapsed=0,status="heuristic",objective=None,source="",*,s=s,c=c,cfg=cfg,d=d,xy=xy,
                label=label,solutions=solutions,table=table,records=records,tag=tag,b=b):
            result,vehicles,events=check(s,c,cfg,d,xy,q,a,objective)
            sid=label+"-"+method
            if sid in solutions:
                raise ValueError("duplicate candidate")
            if a is not None:
                solutions[sid]=(q,a)
            extra={}
            if a is not None:
                travel=sum(e["travel"] for e in events)
                service=sum(r["stops"] for r in vehicles)*cfg["stop"]
                loading=result["station_pickups"]*cfg["pickup"]+result["S"]*cfg["load"]
                unloading=result["station_deliveries"]*cfg["delivery"]+result["depot_returns"]*cfg["unload"]
                assert abs(result["minutes"]-travel-service-loading-unloading)<1e-6
                extra=dict(idle=cfg["fleet"]-len(vehicles),travel_minutes=travel,fixed_minutes=service,
                   loading_minutes=loading,unloading_minutes=unloading,utilization=len(vehicles)/cfg["fleet"])
            records.append(dict(**table,**result,**extra,id=sid,method=method,status=status,
                seconds=elapsed,routed=a is not None,reused_from=source,depot_change=-result["net_usage"],
                planning_loss=result["R"]+result["T"]))
            plans.append(dict(**tag,id=sid,method=method,target=q.copy()))
            tables["routes"].extend(dict(id=sid,**v,time_fraction=v["minutes"]/cfg["minutes"],
                load_fraction=v["peak"]/cfg["Q"]) for v in vehicles)
            tables["route_stops"].extend(dict(id=sid,**e) for e in events)
            tables["station_allocations"].extend(dict(id=sid,station_id=i,initial=b[i],final=q[i],
                lat=xy[i][0],lon=xy[i][1],name=r.station_name) for i,r in s.iterrows())
        def snapshot(stage,elapsed):
            winner=choose(records,key)
            bound=max(bounds,default=None)
            target=CFG["modes"].get(stage,{"gap":0})["gap"]
            achieved=gap(winner["score"],bound)
            tables["selection_history"].append(dict(**tag,mode=stage,selected_id=winner["id"],
                 method=winner["method"],score=winner["score"],bound=bound,gap=achieved,
                 target=target,reached=None if achieved is None else achieved<=target+1e-8,seconds=elapsed))
            return solutions[winner["id"]]
        add("initial",b,{},status="fallback")
        begin=time.perf_counter()
        seed=greedy(s,c,cfg,d)
        add("greedy",*seed,time.perf_counter()-begin)
        begin=time.perf_counter()
        fast=improve(s,c,cfg,d,seed,CFG["modes"]["fast"]["rounds"],True)
        add("fast",*fast,time.perf_counter()-begin)
        snapshot("fast",time.perf_counter()-start)
        add("internal",s.internal.astype(int).to_dict(),None,status="unrouted")
        add("allocation",fixed,None,status="relaxation")
        def attempt(policy,stage,info,q,a,limit):
            stat=info["status"]
            if stat=="optimal" and not info["proven"]:
                stat="tolerance"
            if policy=="joint" and pd.notna(info["bound"]) and np.isfinite(info["bound"]):
                bounds.append(info["bound"])
            sid=stage+"_"+policy
            if q:
                if policy=="sequential" and q!=fixed:
                    raise ValueError("sequential transfer changed")
                add(sid,q,a,info["seconds"],stat,info["objective"])
            tables["solver_progress"].append(dict(**tag,mode=stage,policy=policy,limit=limit,
                candidate_id=label+"-"+sid if q else None,**{k:info.get(k) for k in
                "solver objective bound gap seconds incumbent proven variables constraints binary integers nodes".split()},
                status=stat))
        if mode!="fast" and isinstance(index,int):
            for policy in ["sequential","joint"]:
                inf=oldbench[oldbench.id==f"{index}-{policy}"].iloc[0].to_dict()
                attempt(policy,"archive",inf,*original(index,policy),4)
            snapshot("archive",4)
        if mode!="fast" and label in ("capacity16","capacity20"):
            t=time.perf_counter()
            witness=fixed_routes(b,fixed,cfg,d)
            if witness:
                add("fixed_witness",*witness,time.perf_counter()-t)
        for stage in ["standard","thorough","extended"][:["fast","standard","thorough","extended"].index(mode)]:
            if stage!="standard" and index not in CFG[stage]:
                continue
            begin=time.perf_counter()
            # Independent heuristic construction. No solver or evaluation outcomes used.
            seed=improve(s,c,cfg,d,seed,CFG["modes"][stage]["rounds"])
            add(stage+"_local",*seed,time.perf_counter()-begin)
            for policy in ["sequential","joint"]:
                path=CACHE/f"{index}_{stage}_{policy}.json"
                if not path.exists():
                    if policy=="joint" and (index in CFG[stage] or index in CFG["roads"]):
                        raise ValueError(f"run refine_exact.py first: {path}")
                    continue
                cached=json.loads(path.read_text())
                if cached["key"]!=key or cached["params"]!=CFG["modes"][stage]:
                    raise ValueError("incompatible search")
                q={int(i):v for i,v in (cached["q"] or {}).items()}
                a={(k,i,j):v for k,i,j,v in cached["arcs"]}
                attempt(policy,stage,cached["info"],q,a,cached["params"]["seconds"])
            snapshot(stage,time.perf_counter()-start+sum(r["seconds"] for r in tables["solver_progress"]
                     if r["instance"]==label and r["mode"]!="archive"))
        contexts[label]=(tag,s,c,d,xy,cfg,b,records,solutions,bounds,add)
        candidates.extend(records)
        print(label,len(records),round(time.perf_counter()-tick,2),flush=True)
    return tables,candidates,plans,contexts,tick


def publish(mode):
    tables,candidates,plans,contexts,tick=run(mode)
    pool=[(tag,sid,q,a) for tag,*_,solutions,bounds,add in contexts.values() for sid,(q,a) in solutions.items()]
    for label,(tag,s,c,d,xy,cfg,b,records,solutions,bounds,add) in contexts.items():
        seen=set()
        for source,sid,q,a in pool:
            if any(tag[k]!=source[k] for k in ("city","date","model")):
                continue
            # Reconstruct routes from scratch under destination constraints and travel.
            vehicles=sorted({k for k,i,j in a})
            if len(vehicles)>cfg["fleet"]:
                continue
            remapped={(vehicles.index(k),i,j):l for (k,i,j),l in a.items()}
            paths=decode(q,remapped,b,cfg["fleet"])
            signature=tuple(tuple(path) for path in paths)
            if signature in seen:
                continue
            seen.add(signature)
            begin=time.perf_counter()
            result=encode(paths,b,cfg,d)
            if result and (result[1]!=a or source["instance"]!=label):
                if any(result[1]==p[1] for p in solutions.values()):
                    continue
                add("reuse"+str(len(seen)),*result[:2],time.perf_counter()-begin,source=sid)
                candidates.append(records[-1])
        best=choose(records,tag["identity"])
        bound=max(bounds,default=None)
        for record in records:
            record.update(selected_id=best["id"],selected=record["id"]==best["id"],
                          bound=bound if record["routed"] else None,
                          gap=gap(record["score"],bound) if record["routed"] else None)
    # No evaluation data loaded until all winners have been frozen.
    decision=pd.DataFrame(candidates)
    ev=evaluate(plans)
    economic=decision.merge(ev,on="id",validate="1:1")
    baseline=economic[economic.method=="initial"].set_index("instance").failures
    economic["avoided"]=economic.instance.map(baseline)-economic.failures
    economic["evaluation_stream"]="Phase 5.1 independent residual draws"
    economic["planning_stream"]="Phase 5.1 adaptive baseline"
    economic["reason"]=np.where(economic.selected,"minimum score then gross load, distance, vehicles, id","")
    data={name:pd.DataFrame(rows) for name,rows in tables.items()}
    data["economic_handoff"]=economic
    data["selected_solutions"]=economic[economic.selected]
    out=F if mode=="extended" else F/mode
    out.mkdir(exist_ok=True)
    metadata=dict(config=CFG,mode=mode,seconds_excluding_cached_solves=time.perf_counter()-tick,tables={})
    for name,frame in data.items():
        if frame.empty:
            continue
        file=out/("refinement_"+name+".parquet")
        rel=duckdb.from_df(frame)
        rel.write_parquet(str(file),compression="zstd")
        metadata["tables"][name]=dict(rows=len(frame),bytes=file.stat().st_size,
                                        fields=dict(zip(rel.columns,map(str,rel.types))))
        frame.head(10).to_csv(file.with_name(file.stem+"_preview.csv"),index=False)
    (out/"run.json").write_text(json.dumps(metadata,indent=2))
    print("published",len(economic),time.perf_counter()-tick)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--mode",choices=CFG["modes"],default="extended")
    publish(cli.parse_args().mode)
