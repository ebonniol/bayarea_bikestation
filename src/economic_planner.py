"""Phase 8 callable planning interface. No use of evaluation outcomes."""
import time
from functools import lru_cache
import numpy as np
import duckdb
from economic_model import CFG,OLD,configure,inputs,audit,certify,read
from economic_runs import exact
from optimization_model import greedy
from refine_search import encode,decode,improve


@lru_cache(None)
def portfolio(city,date,model):
    with duckdb.connect() as db:
        for name in ("economic_handoff","route_stops"):
            db.read_parquet(str(OLD/("refinement_"+name+".parquet"))).create_view(name)
        # Explicit projection of previously frozen route identities, never evaluated service.
        rows=db.execute("""select id,selected,travel_source,profile,Q,fleet,stock,vehicle,seq,node,pickup-delivery
          from economic_handoff join route_stops using(id)
          where city=? and date=? and model=? and routed and node>0 order by id,vehicle,seq""",
          [city,date,model]).fetchall()
    paths={}
    for sid,selected,travel,profile,Q,n,stock,k,seq,i,v in rows:
        if sid not in paths:
            paths[sid]=([],selected and profile=="base" and Q==12 and n==2 and stock==6,travel)
        r=paths[sid][0]
        while len(r)<=k:
            r.append([])
        r[k].append((i,v))
    return paths


def plan(city,date,model="hurdle",scenario="baseline",min_fleet=0,max_fleet=None,Q=12,stock=6,
         rates=None,travel="road",mode="standard",service_target=None,times=None,cache=False,
         name="custom",details=False,buffer=0):
    if type(buffer) is not int or buffer not in (0,10,15):
        raise ValueError("unsupported route buffer")
    start=time.perf_counter()
    if scenario!="baseline":
        raise ValueError("matching scenario curves required")
    maximum=CFG["max_fleet"] if max_fleet is None else max_fleet
    if not 0<=min_fleet<=maximum:
        raise ValueError("fleet range")
    target=CFG["service_target"] if service_target is None else service_target
    p={**CFG["central"],**(rates or {})}
    s,c,d,xy,matrix=inputs(city,date,model,travel,target)
    b=s.initial.astype(int).to_dict()
    pool=portfolio(city,date,model)
    plans={}
    records=[]
    diagnostics=[]
    winners={}
    carried=(b,{})
    cache_audit={}
    def candidate(method,q,a,objective=None):
        sid=f"{name}-{n}-{method}"
        # Recheck at each fleet size. Duplicate physical plans within one fleet share replay.
        key=tuple(sorted(a.items())),tuple(sorted(q.items()))
        if key not in cache_audit or objective is not None:
            cache_audit[key]=audit(s,c,cfg,d,xy,q,a,objective)
        bill,vehicles,ledger=cache_audit[key]
        record=dict(case=name,id=sid,fleet=n,method=method,**bill)
        records.append(record)
        plans[sid]=(q,a,vehicles,ledger)
        return record
    def rank(r):
        return r["total"],r["used"],r["S"],r["D"],r["id"]
    for n in sorted(set([0]+list(range(min_fleet,maximum+1)))):
        cache_audit.clear()
        first=len(records)
        cfg=configure(p,n,Q,stock,mode,target,times)
        cfg["minutes"]-=buffer
        initial=candidate("initial",b,{})
        if not n:
            baseline=initial
            info=dict(status="analytic",seconds=0,bound=baseline["total"],objective=baseline["total"])
        else:
            candidate("carry",*carried)
            active=set()
            for old,(paths,selected,source) in pool.items():
                if len(paths)>n:
                    continue
                sig=tuple(map(tuple,paths))
                reference=selected and source==travel
                if sig in active and not reference:
                    continue
                active.add(sig)
                x=encode(paths,b,cfg,d)
                if x:
                    candidate(("reference_" if reference else "prior_")+old,*x[:2])
            seed=greedy(s,c,cfg,d)
            candidate("greedy",*seed)
            q,a,info=exact(s,c,cfg,d,cache and not buffer)
            if q is not None:
                candidate("milp",q,a,info["objective"])
            best=min(records[first:],key=rank)
            base=plans[best["id"]][:2]
            for label,pair in [("local",base),("construct",seed)]:
                if label=="construct" and (mode=="fast" or pair==base):
                    continue
                result=improve(s,c,cfg,d,pair,cfg["rounds"],mode=="fast")
                candidate(label,*result)
        win=min(records[first:],key=rank)
        carried=plans[win["id"]][:2]
        # A dispatch needs at least one use. Service-only minima relax all physical couplings.
        curve=c.miss_rental*cfg["weights"]["R"]+c.miss_return*cfg["weights"]["T"]+(
            c.shortfall_rental+c.shortfall_return)*cfg["weights"]["P"]
        structural=min(baseline["total"],curve.groupby(c.station_id).min().sum()+cfg["dispatch_usd"])
        dual=info.get("bound")
        lower=max(structural,dual if dual is not None and np.isfinite(dual) else 0)+win["availability"]
        if lower>win["total"]+1e-5:
            raise ValueError("invalid monetary bound")
        winners[n]=dict(**win,lower=lower,gap=max(0,win["total"]-lower)/max(1e-5,win["total"]),
                        status=info["status"],mode=mode)
        diagnostics.append(dict(case=name,fleet=n,full_bound=lower,
            incumbent_total=None if info.get("objective") is None else info["objective"]+win["availability"],**info))
    valid={n:r for n,r in winners.items() if n>=min_fleet}
    chosen=min(valid,key=lambda n:(valid[n]["total"],n))
    winner=valid[chosen]
    q,a,routes,events=plans[winner["id"]]
    reference=baseline["total"]
    result=dict(case=name,city=city,date=date,model=model,scenario=scenario,travel=travel,matrix=matrix,
        buffer=buffer,limit=cfg["minutes"],currency="USD",assumptions="illustrative",rates=p,mode=mode,Q=Q,stock=stock,service_target=target,
        fleet=chosen,available_max=maximum,used=winner["used"],id=winner["id"],total=winner["total"],
        baseline=reference,benefit=reference-winner["total"],certified=certify(valid,chosen),
        competing=[n for n,r in valid.items() if n!=chosen and r["lower"]<winner["total"]-1e-5],
        lower=min(r["lower"] for r in valid.values()),runtime=time.perf_counter()-start,
        fleet_separated=all(n==chosen or r["lower"]>=winner["total"]-1e-5 for n,r in valid.items()),
        physical_and_costs=winner,routes=routes,stops=events,changes={int(i):int(q[i]-b[i]) for i in b},
        fleet_comparison=list(valid.values()),diagnostics=diagnostics)
    if details:
        return result,records,plans,s,c,xy
    import json
    return json.loads(json.dumps(result,default=lambda x:x.item(),allow_nan=False))
