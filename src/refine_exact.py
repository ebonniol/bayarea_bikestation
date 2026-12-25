"""Phase 6.1 solver runs. Never open service evaluation records here."""
import json
import hashlib
import time
import sys
import duckdb
from inventory_inputs import OUT,ROOT
from optimization_model import solve
from optimization_travel import matrix
from optimization_validation import check

F=OUT/"optimization_refinement"
F.mkdir(exist_ok=True)
CACHE=F/"search"
CACHE.mkdir(exist_ok=True)
CFG=json.loads((ROOT/"config/optimization_refinement.json").read_text())
BASE=json.loads((ROOT/CFG["base"]).read_text())
if BASE!=json.loads((OUT/"optimization/run.json").read_text())["config"]:
    raise ValueError("Phase 6 config mismatch")


def read(name,folder="optimization"):
    return duckdb.read_parquet(str(OUT/folder/(name+".parquet"))).df()


instances=read("optimization_instances").set_index("instance")
stations=read("optimization_stations","inventory_refinement")
curves=read("optimization_inventory_candidates","inventory_refinement")
prior=read("optimization_station_allocations")
oldstops=read("optimization_route_stops")
oldbench=read("optimization_solver_benchmarks")


def original(index,method):
    name=f"{index}-{method}"
    target={int(r.station_id):int(r.final) for r in prior[prior.id==name].itertuples()}
    arcs={(int(r.vehicle),int(r.previous),int(r.node)):int(r.arrival)
          for r in oldstops[(oldstops.id==name)&(oldstops.seq>0)].itertuples()}
    return target,arcs


def case(index):
    road=str(index).startswith("road_")
    source=int(index.split("_")[1]) if road else index if isinstance(index,int) else 25
    row=instances.loc[source]
    extra=CFG["extra"].get(str(index),{})
    mod=BASE["experiments"].get(row.profile,{})
    cfg={**BASE,**mod,**extra,"solver":CFG["solver"],"weights":json.loads(row.weights)}
    def part(df):
        return df[(df.day==row.date)&(df.model==row.model)&(df.city==row.city)&(df.scenario==row.scenario)]
    s=part(stations).query("eligible").set_index("station_id").sort_index()
    c=part(curves).sort_values(["station_id","opening"])
    travel,coords,key=matrix(s,c,cfg,OUT/"optimization/matrices")
    assert key==row.matrix and len(s)==row.stations
    if road:
        cfg.update(distance="road",road_file="outputs/optimization_refinement/"+index+".json")
        travel,coords,key=matrix(s,c,cfg,F)
    digest=hashlib.sha256((json.dumps(cfg,sort_keys=True)+key+s.to_csv()+c.to_csv(index=False)).encode()).hexdigest()
    return row,cfg,s,c,travel,coords,digest


def run(index,mode):
    row,cfg,s,c,d,xy,key=case(index)
    cfg.update(CFG["modes"][mode])
    fixed=original(int(index.split("_")[1]) if str(index).startswith("road_") else index if isinstance(index,int) else 25,"allocation")[0]
    for policy in (["sequential","joint"] if isinstance(index,str) or index in (36,37) else ["joint"]):
        path=CACHE/f"{index}_{mode}_{policy}.json"
        if path.exists():
            prev=json.loads(path.read_text())
            if prev["key"]!=key or prev["params"]!=CFG["modes"][mode]:
                raise ValueError("stale benchmark")
            continue
        q,a,info=solve(s,c,cfg,d,fixed if policy=="sequential" else None)
        if q is not None:
            check(s,c,cfg,d,xy,q,a,info["objective"])
            assert policy!="sequential" or q==fixed
        print(index,mode,policy,info["status"],info["objective"],info["bound"],flush=True)
        path.write_text(json.dumps(dict(key=key,params=CFG["modes"][mode],q=q,
            arcs=[[*k,v] for k,v in (a or {}).items()],info=info),default=lambda x:x.item()))


if __name__=="__main__":
    for mode in sys.argv[1:] or ["standard","thorough"]:
        for index in CFG[mode]:
            run(index,"standard" if mode=="roads" else mode)
