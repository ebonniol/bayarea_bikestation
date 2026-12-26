"""Feasible neighborhood search. A stop is (station, signed pickup)."""
from itertools import accumulate
from math import isfinite
from optimization_model import prices


def minimum(changes,capacity):
    path=list(accumulate(changes,initial=0))
    start=-min(path)
    return start if start+max(path)<=capacity else None


def encode(routes,b,cfg,d):
    q=b.copy()
    arcs={}
    stock=km=total_minutes=0
    seen=set()
    if len(routes)>cfg["fleet"]:
        return None
    for k,path in enumerate(routes):
        if not path:
            continue
        load=minimum((v for i,v in path),cfg["Q"])
        if load is None:
            return None
        stock+=load
        elapsed=load*cfg["load"]
        length=prev=0
        for i,v in [*path,(-1,0)]:
            if (prev,i) not in d:
                return None
            dist,t=d[prev,i]
            length+=dist
            elapsed+=t
            arcs[k,prev,i]=load
            if i!=-1:
                if i in seen or not v or i not in b or int(v)!=v:
                    return None
                seen.add(i)
                q[i]-=v
                elapsed+=cfg["stop"]+abs(v)*cfg["pickup" if v>0 else "delivery"]
                load+=v
            prev=i
        km+=length
        total_minutes+=elapsed+load*cfg["unload"]
        if length>cfg["km"] or elapsed+load*cfg["unload"]>cfg["minutes"]:
            return None
    if stock>cfg["stock"] or (cfg["budget"] is not None and km>cfg["budget"]):
        return None
    end=cfg["stock"]+sum(b.values())-sum(q.values())
    if end<0 or (cfg["storage"] is not None and end>cfg["storage"]):
        return None
    if "minute_usd" in cfg:
        return q,arcs,km,stock,total_minutes
    return q,arcs,km,stock


def decode(q,arcs,b,fleet):
    routes=[[] for _ in range(fleet)]
    for k,r in enumerate(routes):
        nxt={i:j for (a,i,j) in arcs if k==a}
        i=0
        while i in nxt:
            i=nxt.pop(i)
            if i!=-1:
                r.append((i,b[i]-q[i]))
        if nxt:
            raise ValueError("disconnected")
    return routes


def choose(records,identity):
    valid=[r for r in records if r["validated"] and r["routed"] and r["identity"]==identity and isfinite(r["score"])]
    return min(valid,key=lambda r:(r["score"],r["S"],r["D"],r["used"],r["id"]))


def gap(value,bound,tol=1e-5):
    if bound is None or not isfinite(bound):
        return None
    if value+tol<bound:
        raise ValueError("inconsistent bound")
    return max(0,value-bound)/max(abs(value),tol)


def improve(s,c,cfg,d,seed,rounds,fast=False):
    b=s.initial.astype(int).to_dict()
    w=prices(cfg)
    cost={(i,q):w["R"]*r+w["T"]*t+w["P"]*(a+h)+w["H"]*abs(b[i]-q)
          for i,q,r,t,a,h in c[["station_id","opening","miss_rental","miss_return",
          "shortfall_rental","shortfall_return"]].itertuples(index=False,name=None)}
    values={i:{} for i in b}
    for (i,q),v in cost.items():
        if abs(b[i]-q)<=cfg["Q"]:
            values[i][b[i]-q]=v-cost[i,b[i]]
    routes=decode(*seed,b,cfg["fleet"])
    def value(paths):
        encoded=encode(paths,b,cfg,d)
        if encoded is None:
            return float("inf")
        extra=0
        if "minute_usd" in cfg:
            extra=cfg["minute_usd"]*encoded[4]+cfg["dispatch_usd"]*sum(map(bool,paths))
        return sum(values[i][v] for path in paths for i,v in path)+w["D"]*encoded[2]+w["S"]*encoded[3]+extra
    best=value(routes)
    for _ in range(rounds):
        candidate=None
        def try_move(k,path,l=None,other=None):
            nonlocal candidate,best
            trial=routes.copy()
            trial[k]=path
            if l is not None:
                trial[l]=other
            score=value(trial)
            if score<best-1e-9:
                best,candidate=score,trial
        used={i for path in routes for i,v in path}
        unused=sorted(set(b)-used)
        for k,r in enumerate(routes):
            for a,(i,v) in enumerate(r):
                rest=r[:a]+r[a+1:]
                try_move(k,rest)
                for u in values[i]:
                    if u and u!=v:
                        try_move(k,r[:a]+[(i,u)]+r[a+1:])
                for j in range(a+2,len(r)+1):
                    try_move(k,r[:a]+r[a:j][::-1]+r[j:])
                for l,t in enumerate(routes):
                    dest=rest if l==k else t
                    for j in range(len(dest)+1):
                        z=dest[:j]+[(i,v)]+dest[j:]
                        if k==l:
                            try_move(k,z)
                        else:
                            try_move(k,rest,l,z)
                            if j<len(t):
                                try_move(k,r[:a]+[t[j]]+r[a+1:],l,t[:j]+[(i,v)]+t[j+1:])
            if not r and any(not p for p in routes[:k]):
                continue
            for i in unused:
                for v in values[i]:
                    if v and values[i][v]<0:
                        for a in range(len(r)+1):
                            try_move(k,r[:a]+[(i,v)]+r[a:])
            # Rank adjacent pairs on the entire feasible transfer domain.
            if not fast or not r:
                for i in unused:
                    for j in unused:
                        if i==j:
                            continue
                        options=[(loss+values[j][-v],v) for v,loss in values[i].items()
                                 if v>0 and -v in values[j]]
                        if options and min(options)[0]<0:
                            v=min(options)[1]
                            for a in range(len(r)+1):
                                try_move(k,r[:a]+[(i,v),(j,-v)]+r[a:])
        if candidate is None:
            break
        routes=candidate
    return encode(routes,b,cfg,d)[:2]


def fixed_routes(b,q,cfg,d):
    """Two-tour feasibility probe, holding all station changes fixed."""
    import random
    rng=random.Random(cfg["seed"])
    jobs=[(i,b[i]-q[i]) for i in b if b[i]!=q[i]]
    if any(abs(v)>cfg["Q"] for i,v in jobs) or cfg["fleet"]<2:
        return None
    best=None
    w=prices(cfg)
    for _ in range(500):
        remaining=jobs.copy()
        path=[]
        load=cfg["stock"]
        prev=0
        while remaining:
            available=[(d[prev,i][0]*rng.uniform(.4,2),i,v) for i,v in remaining
                       if 0<=load+v<=cfg["Q"] and (prev,i) in d]
            if not available:
                break
            _,i,v=min(available)
            path.append((i,v))
            remaining.remove((i,v))
            load+=v
            prev=i
        if remaining:
            continue
        for split in range(1,len(path)):
            item=encode([path[:split],path[split:]],b,cfg,d)
            if item:
                price=item[2]*w["D"]+item[3]*w["S"]
                if best is None or price<best[0]:
                    best=price,item
    return best[1][:2] if best else None
