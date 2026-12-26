"""Targeted fleet search with isolated, fingerprinted solver outputs."""
from contextlib import contextmanager
from uuid import uuid4
import hashlib,json
from economic_model import CFG,F,configure,inputs,ROOT
from optimization_model import solve

@contextmanager
def sibling(path):
    path.parent.mkdir(exist_ok=True,parents=True)
    tmp=path.with_name(uuid4().hex+".tmp")
    try:
        yield tmp
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def cases():
    sf="San Francisco"
    default=dict(city=sf,date="2015-08-25",model="hurdle",travel="road",Q=12,stock=6,mode="standard")
    rows={"central":dict(default,mode="thorough"),"weekend":dict(default,date="2015-07-04"),
          "poisson":dict(default,model="poisson_history"),"geodesic":dict(default,travel="geodesic"),
          "no_stock":dict(default,stock=0)}
    for city in CFG["road_keys"]:
        if city!=sf:
            rows[city.replace(" ","_")]=dict(default,city=city)
    for Q in [5,16,20]:
        rows["capacity"+str(Q)]=dict(default,Q=Q)
    for name in CFG["profiles"]:
        rows[name]=dict(default,Q=20 if name=="premium" else 12)
    for name,row in rows.items():
        if name in ("near_switch","capacity20","low"):
            row["mode"]="thorough"
        yield name,dict(**row,rates={**CFG["central"],**CFG["profiles"].get(name,{})})


def exact(s,c,cfg,d,cache=False):
    # Availability is constant within a fixed fleet. Reuse only identical variable problems.
    if not cfg["seconds"] or not cfg["fleet"]:
        return None,None,dict(status="not_run",seconds=0)
    if not cache:
        return solve(s,c,cfg,d)
    key=hashlib.sha256((repr((cfg["fleet"],cfg["Q"],cfg["stock"],cfg["weights"],cfg["minute_usd"],
        cfg["dispatch_usd"],cfg["seconds"],cfg["seed"],d))+s.to_csv()+c.to_csv()+
        (ROOT/"config/optimization.json").read_text()+(ROOT/"src/optimization_model.py").read_text()).encode()).hexdigest()
    path=F/"solver"/(key+".json")
    if not path.exists():
        q,a,info=solve(s,c,cfg,d)
        with sibling(path) as tmp:
            tmp.write_text(json.dumps(dict(target=q,arcs=[[*k,l] for k,l in (a or {}).items()],info=info),
                                      default=lambda v:v.item()),encoding="utf8")
    r=json.loads(path.read_text())
    return ({int(i):x for i,x in r["target"].items()} if r["target"] else None,
            {(k,i,j):l for k,i,j,l in r["arcs"]},dict(r["info"],solve_id=key))


if __name__=="__main__":
    from check_file_accessibility import validate
    for name,row in cases():
        s,c,d,_,_=inputs(row["city"],row["date"],row["model"],row["travel"],CFG["service_target"])
        for n in range(1,CFG["max_fleet"]+1):
            cfg=configure(row["rates"],n,row["Q"],row["stock"],row["mode"])
            q,a,info=exact(s,c,cfg,d,True)
            print(name,n,info["status"],info["objective"],flush=True)
    validate(list((F/"solver").glob("*.json")))
