"""Daily USD objective and input contracts. No evaluation data here."""
import json, math
from pathlib import Path
from functools import lru_cache
import duckdb
import numpy as np
from inventory_inputs import OUT,ROOT
from optimization_validation import check

F=OUT/"economic_optimization"
OLD=OUT/"optimization_refinement"
CFG=json.loads((ROOT/"config/economic_optimization.json").read_text())
BASE=json.loads((ROOT/"config/optimization.json").read_text())
KEYS=("fixed_vehicle_cost_per_day","dispatch_cost_per_vehicle","cost_per_km","labor_cost_per_hour",
      "optional_handling_cost_per_event","penalty_per_unfulfilled_rental","penalty_per_unfulfilled_return",
      "penalty_per_initial_depot_bike","shortfall_cost")
COMPONENTS="availability dispatch mileage labor handling rental_penalty return_penalty depot_penalty floor_penalty".split()


def configure(p,n,Q,stock,mode,target=.95,times=None):
    if set(p)!=set(KEYS) or any(not math.isfinite(x) or x<0 for x in p.values()):
        raise ValueError("invalid USD parameters")
    if any(type(x)!=int or x<0 for x in (n,Q,stock)) or not Q or stock>BASE["storage"] or not 0<=target<=1:
        raise ValueError("invalid physical setting")
    if CFG["currency"]!="USD":
        raise ValueError("USD required")
    times=times or {}
    if any(k not in ("pickup","delivery","load","unload","stop") or not math.isfinite(v) or v<0 for k,v in times.items()):
        raise ValueError("invalid handling minutes")
    seconds,rounds=CFG["modes"][mode]
    weights=dict(D=p["cost_per_km"],H=p["optional_handling_cost_per_event"],
                 R=p["penalty_per_unfulfilled_rental"],T=p["penalty_per_unfulfilled_return"],
                 S=p["penalty_per_initial_depot_bike"],P=p["shortfall_cost"])
    return dict(BASE,**times,currency="USD",fleet=n,Q=Q,stock=stock,solver="highs",seed=CFG["seed"],
                weights=weights,references=dict.fromkeys(weights,1),seconds=seconds,rounds=rounds,
                minute_usd=p["labor_cost_per_hour"]/60,dispatch_usd=p["dispatch_cost_per_vehicle"],
                rates=p,target=target)


def costs(cfg,r):
    p=cfg["rates"]
    values=[cfg["fleet"],r["used"],r["D"],r["minutes"]/60,r["H"],r["R"],r["T"],r["S"],r["P"]]
    out={name:p[key]*v for name,key,v in zip(COMPONENTS,KEYS,values)}
    # Accounting groups separate the noncash stock preference.
    operator=sum(out[k] for k in COMPONENTS[:5])
    service=out["rental_penalty"]+out["return_penalty"]+out["floor_penalty"]
    total=sum(out.values())
    if not math.isclose(total,operator+service+out["depot_penalty"],abs_tol=1e-7):
        raise ValueError("cost reconciliation")
    return dict(**out,operator=operator,service=service,total=total,variable=total-out["availability"])


def audit(s,c,cfg,d,xy,q,a,obj=None):
    r,vehicles,events=check(s,c,cfg,d,xy,q,a,obj)
    if not math.isclose(r["minutes"],sum(x["travel"]+x["service"] for x in events),abs_tol=1e-6):
        raise ValueError("duration")
    bill=costs(cfg,r)
    if not math.isclose(bill["variable"],r["score"],abs_tol=1e-5):
        raise ValueError("USD objective")
    return dict(**{k:v for k,v in r.items() if not k.startswith("norm_") and k!="score"},**bill),vehicles,events


@lru_cache(None)
def read(name,refined=False):
    folder=OLD if refined else OUT/"inventory_refinement"
    with duckdb.connect() as db:
        return db.read_parquet(str(folder/(name+".parquet"))).df()


@lru_cache(None)
def inputs(city,date,model,travel,target):
    def pick(name):
        x=read("optimization_"+name)
        return x[(x.city==city)&(x.day==date)&(x.model==model)&(x.scenario=="baseline")].copy()
    s=pick("stations").set_index("station_id").sort_index()
    if s.empty or not s.eligible.all():
        raise ValueError("missing or ineligible city opening")
    c=pick("inventory_candidates").sort_values(["station_id","opening"])
    for side in ["rental","return"]:
        c["shortfall_"+side]=np.maximum(target-c["rate_"+side],0)
    if set(zip(c.station_id,c.opening))!={(i,q) for i,k in s.capacity.items() for q in range(int(k)+1)} or c.duplicated(["station_id","opening"]).any():
        raise ValueError("station domain")
    i=CFG["road_keys"][city]
    if travel=="road":
        path=OLD/f"road_{i}.json"
    elif travel=="geodesic":
        with duckdb.connect() as db:
            tab=db.read_parquet(str(OUT/"optimization/optimization_instances.parquet")).df()
        path=OUT/"optimization/matrices"/(tab.set_index("instance").loc[i,"matrix"]+".json")
    else:
        raise ValueError("travel source")
    source=json.loads(path.read_text())
    xy={int(k):v for k,v in source["coords"].items()}
    coords=s[["latitude","longitude"]]
    if source["units"]!=["km","minutes"] or set(xy)!=set(s.index)|{0,-1} or not all(
        np.allclose(xy[k],coords.loc[k] if k in s.index else coords.mean(),atol=1e-8,rtol=0) for k in xy):
        raise ValueError("new compatible matrix required")
    d={}
    seen=set()
    for u,v,km,t,*_ in source["pairs"]:
        if (u,v) in seen or u not in xy or v not in xy:
            raise ValueError("node mismatch")
        seen.add((u,v))
        if km is None and t is None and u!=v:
            continue
        if not math.isfinite(km+t) or min(km,t)<0 or (u==v and km+t):
            raise ValueError("travel")
        d[u,v]=km,t
    if len(seen)!=len(xy)**2:
        raise ValueError("matrix incomplete")
    return s,c,d,xy,path.name


def threshold(expense,benefit):
    return expense/benefit if benefit>0 else None


def certify(costs_by_n,chosen):
    best=costs_by_n[chosen]["total"]
    return all(row["lower"] is not None and row["lower"]>=best-1e-5 for row in costs_by_n.values())
