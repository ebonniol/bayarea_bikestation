"""Independent event replay using selected station inventories and selected arcs."""
import math
import pandas as pd


def require(ok):
    if not ok:
        raise ValueError("route, inventory or objective mismatch")


def check(s,c,cfg,travel,coords,target,arcs,objective=None):
    b=s.initial.astype(int).to_dict()
    require(set(target)==set(b))
    for i,x in target.items():
        require(int(x)==x and 0<=x<=s.loc[i,"capacity"])
    delta={i:int(target[i]-b[i]) for i in b}
    pickup=sum(max(0,-v) for v in delta.values())
    delivery=sum(max(0,v) for v in delta.values())
    end=cfg["stock"]+pickup-delivery
    require(end>=0 and (cfg["storage"] is None or end<=cfg["storage"]))
    selected=c.set_index(["station_id","opening"]).loc[list(target.items())]
    require(len(selected)==len(b))
    raw=dict(R=selected.miss_rental.sum(),T=selected.miss_return.sum(),
             P=selected.shortfall_rental.sum()+selected.shortfall_return.sum(),H=pickup+delivery)
    ledger=[]
    routes=[]
    visited=set()
    depot_in=depot_out=0
    if arcs is not None:
        for k in sorted({k for k,i,j in arcs}):
            require(k in range(cfg["fleet"]))
            edges=[(i,j,l) for (a,i,j),l in arcs.items() if a==k]
            nxt={i:(j,l) for i,j,l in edges}
            require(len(nxt)==len(edges) and 0 in nxt and -1 not in nxt)
            start=nxt[0][1]
            depot_out+=start
            km=elapsed=0
            prev=None
            load=0
            node=0
            seq=0
            while True:
                d,t=(0,0) if prev is None else travel[prev,node]
                km+=d
                if node==0:
                    p,r=start,0
                    service=start*cfg["load"]
                elif node==-1:
                    p,r=0,load
                    depot_in+=load
                    service=load*cfg["unload"]
                else:
                    require(node in delta and node not in visited and delta[node]!=0)
                    visited.add(node)
                    p,r=max(-delta[node],0),max(delta[node],0)
                    service=cfg["stop"]+p*cfg["pickup"]+r*cfg["delivery"]
                elapsed+=t+service
                after=load+p-r
                require(0<=after<=cfg["Q"] and int(after)==after)
                ledger.append(dict(vehicle=k,seq=seq,previous=prev,node=node,
                    name=s.loc[node,"station_name"] if node in b else "Hypothetical depot",
                    lat=coords[node][0],lon=coords[node][1],km=d,travel=t,arrival=load,pickup=p,
                    delivery=r,departure=after,initial=b.get(node),final=target.get(node),
                    service=service,cum_km=km,cum_minutes=elapsed))
                if node==-1:
                    break
                require(node in nxt)
                j,l=nxt.pop(node)
                require(l==after and j!=0 and (node,j) in travel)
                prev,node,load=node,j,after
                seq+=1
            require(not nxt and seq>=2 and km<=cfg["km"]+1e-6 and elapsed<=cfg["minutes"]+1e-6)
            routes.append(dict(vehicle=k,km=km,minutes=elapsed,start_load=start,returned=load,
                               stops=seq-1,peak=max(e["departure"] for e in ledger if e["vehicle"]==k)))
        require(visited=={i for i in b if delta[i]})
        require(depot_out<=cfg["stock"] and end==cfg["stock"]-depot_out+depot_in)
        raw.update(D=sum(a["km"] for a in routes),S=depot_out)
        require(cfg["budget"] is None or raw["D"]<=cfg["budget"]+1e-6)
    require(sum(target.values())+end==sum(b.values())+cfg["stock"])
    norm={"norm_"+k:v/cfg["references"][k] for k,v in raw.items()}
    score=sum(cfg["weights"][k]*norm["norm_"+k] for k in raw)
    if cfg.get("currency")=="USD":
        score+=len(routes)*cfg["dispatch_usd"]+sum(r["minutes"] for r in routes)*cfg["minute_usd"]
    require(objective is None or math.isclose(score,objective,abs_tol=1e-5))
    result=dict(**raw,**norm,score=score,station_pickups=pickup,station_deliveries=delivery,
        station_start=sum(b.values()),station_end=sum(target.values()),depot_end=end,
        net_usage=delivery-pickup,depot_returns=depot_in if arcs is not None else None,
        used=len(routes) if arcs is not None else None,changed=sum(v!=0 for v in delta.values()),
        minutes=sum(a["minutes"] for a in routes) if arcs is not None else None,validated=True)
    return result,routes,ledger
