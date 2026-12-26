"""One sparse MILP for inventory, fixed routing and joint allocation."""
import time
import warnings
import numpy as np
from scipy.optimize import milp,Bounds,LinearConstraint
from scipy.sparse import coo_matrix


class Model:
    def __init__(self):
        self.cost,self.upper,self.dom,self.rows,self.low,self.high=[],[],[],[],[],[]

    def var(self,ub=1,c=0,kind="B"):
        self.upper.append(ub)
        self.cost.append(c)
        self.dom.append(kind)
        return len(self.dom)-1

    def row(self,terms,lo,hi):
        self.rows.append(terms)
        self.low.append(lo)
        self.high.append(hi)

    def solve(self,cfg):
        tick=time.perf_counter()
        n=len(self.dom)
        entries=[(i,j,v) for i,row in enumerate(self.rows) for j,v in row]
        i,j,v=zip(*entries)
        A=coo_matrix((v,(i,j)),shape=(len(self.rows),n)).tocsr()
        info=dict(variables=n,constraints=A.shape[0],binary=self.dom.count("B"),
                  integers=self.dom.count("I"),fallback="")
        x=None
        if cfg["solver"]!="highs":
            try:
                import gurobipy as g
                with g.Model() as m:
                    m.Params.OutputFlag=0
                    m.Params.TimeLimit=cfg["seconds"]
                    m.Params.MIPGap=cfg["gap"]
                    m.Params.Seed=cfg["seed"]
                    y=m.addMVar(n,ub=np.array(self.upper),vtype=np.array(self.dom),obj=np.array(self.cost))
                    for bound,sense in [(self.low,">"),(self.high,"<")]:
                        mask=np.isfinite(bound)
                        m.addMConstr(A[mask],y,sense,np.array(bound)[mask])
                    m.optimize()
                    status={2:"optimal",3:"infeasible",4:"ambiguous",5:"unbounded",9:"time_limit",
                            11:"interrupted"}.get(m.Status,str(m.Status))
                    x=y.X if m.SolCount else None
                    info.update(solver="Gurobi "+str(g.gurobi.version()),status=status,
                                bound=m.ObjBound,gap=m.MIPGap if x is not None else None)
            except Exception as exc:
                if cfg["solver"]!="auto":
                    raise
                info["fallback"]=type(exc).__name__
        if "solver" not in info:
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore",message="Unrecognized options detected.*")
                r=milp(self.cost,integrality=np.array(self.dom)!="C",bounds=Bounds(0,self.upper),
                       constraints=LinearConstraint(A,self.low,self.high),
                       options=dict(time_limit=cfg["seconds"],mip_rel_gap=cfg["gap"],random_seed=cfg["seed"],threads=1))
            status={0:"optimal",1:"time_limit" if "Time limit" in r.message else "interrupted",
                    2:"infeasible",3:"unbounded",4:"error"}.get(r.status,"unknown")
            x=r.x
            info.update(solver="HiGHS 1.8.0 / SciPy 1.15.3",status=status,bound=r.mip_dual_bound,gap=r.mip_gap,
                        nodes=getattr(r,"mip_node_count",None))
        if x is not None:
            x=np.asarray(x)
            ix=np.array(self.dom)!="C"
            if (not np.isfinite(x).all() or min(x)<-1e-5 or max(x-self.upper)>1e-5 or
                max(abs(x[ix]-np.rint(x[ix])))>1e-5 or min(A@x-self.low)<-1e-5 or max(A@x-self.high)>1e-5):
                raise ValueError("invalid primal")
        info.update(seconds=time.perf_counter()-tick,incumbent=x is not None,
                    proven=status=="optimal" and (info["gap"] or 0)<1e-8,
                    objective=float(x@self.cost) if x is not None else None)
        return x,info


def prices(cfg):
    if cfg.get("currency")=="USD":
        return cfg["weights"]
    w,r=cfg["weights"],cfg["references"]
    if set(w)!=set("DRTHPS") or not any(w.values()) or any(
        not np.isfinite(w[k]+r[k]) or w[k]<0 or r[k]<=0 for k in w):
        raise ValueError("invalid weights or references")
    return {k:w[k]/r[k] for k in w}


def build(stations,candidates,cfg):
    m=Model()
    b=stations.initial.astype(int).to_dict()
    w=prices(cfg)
    z={}
    stock=[]
    for i,g in candidates.groupby("station_id"):
        if sorted(g.opening)!=list(range(int(stations.loc[i,"capacity"])+1)):
            raise ValueError("incomplete domain")
        z[i]={}
        for a in g.itertuples():
            q=a.opening
            cost=(w["R"]*a.miss_rental+w["T"]*a.miss_return+
                  w["P"]*(a.shortfall_rental+a.shortfall_return)+w["H"]*abs(q-b[i]))
            z[i][q]=m.var(c=cost)
            stock.append((z[i][q],q-b[i]))
        m.row([(j,1) for j in z[i].values()],1,1)
    if set(z)!=set(b):
        raise ValueError("station mismatch")
    m.row(stock,cfg["stock"]-cfg["storage"] if cfg["storage"] is not None else -np.inf,cfg["stock"])
    return m,z,b


def extract(z,x):
    return {i:next(q for q,j in choices.items() if x[j]>.5) for i,choices in z.items()}


def route(m,z,b,travel,cfg,fixed=None):
    """Integer arc loads and order constraints. Zero index denotes origin, -1 destination."""
    w=prices(cfg)
    nodes=[i for i in b if fixed is None or fixed[i]!=b[i]]
    n=len(nodes)
    Q=cfg["Q"]
    starts=[]
    all_dist=[]
    arcs={}
    assignment={i:[] for i in nodes}
    for i in b:
        if fixed is not None:
            m.row([(z[i][fixed[i]],1)],1,1)
    for k in range(cfg["fleet"]):
        use=m.var(c=cfg.get("dispatch_usd",0))
        order={i:m.var(n,kind="C") for i in nodes}
        dist=[]
        duration=[]
        outgoing={i:[] for i in [0]+nodes}
        incoming={i:[] for i in nodes+[-1]}
        for i in outgoing:
            for j in incoming:
                if i==j or (i==0 and j==-1) or (i,j) not in travel:
                    continue
                km,t=travel[i,j]
                a=m.var(c=w["D"]*km)
                l=m.var(Q,w["S"] if i==0 else 0,"I")
                arcs[k,i,j]=(a,l)
                outgoing[i].append((a,l))
                incoming[j].append((a,l))
                m.row([(l,1),(a,-Q)],-np.inf,0)
                dist.append((a,km))
                duration.append((a,t))
                if i==0:
                    starts.append((l,1))
                    duration.append((l,cfg["load"]))
                if j==-1:
                    duration.append((l,cfg["unload"]))
                if i and j!=-1:
                    m.row([(order[i],1),(order[j],-1),(a,n+1)],-np.inf,n)
        for group in [outgoing[0],incoming[-1]]:
            m.row([(a,1) for a,l in group]+[(use,-1)],0,0)
        if k:
            m.row([(use,1),(prev,-1)],-np.inf,0)
        prev=use
        for i in nodes:
            visit=m.var()
            p=m.var(min(Q,b[i]),kind="I")
            d=m.var(min(Q,max(z[i])-b[i]),kind="I")
            assignment[i].append((visit,p,d))
            for group in [incoming[i],outgoing[i]]:
                m.row([(a,1) for a,l in group]+[(visit,-1)],0,0)
            m.row([(p,1),(d,1),(visit,-Q)],-np.inf,0)
            m.row([(l,1) for a,l in outgoing[i]]+[(l,-1) for a,l in incoming[i]]+[(p,-1),(d,1)],0,0)
            duration.extend([(visit,cfg["stop"]),(p,cfg["pickup"]),(d,cfg["delivery"])])
        all_dist+=dist
        for variable,minutes in duration:
            m.cost[variable]+=minutes*cfg.get("minute_usd",0)
        m.row(dist+[(use,-cfg["km"])],-np.inf,0)
        m.row(duration+[(use,-cfg["minutes"])],-np.inf,0)
    for i,assigned in assignment.items():
        for h,fn in enumerate([lambda q:int(q!=b[i]),lambda q:max(b[i]-q,0),lambda q:max(q-b[i],0)]):
            m.row([(row[h],1) for row in assigned]+[(v,-fn(q)) for q,v in z[i].items()],0,0)
    m.row(starts,-np.inf,cfg["stock"])
    if cfg["budget"] is not None:
        m.row(all_dist,-np.inf,cfg["budget"])
    return arcs


def solve(s,c,cfg,travel=None,fixed=None):
    m,z,b=build(s,c,cfg)
    arcs=route(m,z,b,travel,cfg,fixed) if travel is not None else {}
    x,info=m.solve(cfg)
    if x is None:
        return None,None,info
    target=extract(z,x)
    selected={(k,i,j):int(round(x[l])) for (k,i,j),(a,l) in arcs.items() if x[a]>.5}
    return target,selected if travel is not None else None,info


def greedy(s,c,cfg,travel):
    """Append profitable single transfers to closed tours. No future load reuse."""
    w=prices(cfg)
    b=s.initial.astype(int).to_dict()
    target=b.copy()
    arcs={}
    remaining=set(b)
    stock=cfg["stock"]
    total=0
    values={(a.station_id,a.opening):w["R"]*a.miss_rental+w["T"]*a.miss_return+
            w["P"]*(a.shortfall_rental+a.shortfall_return) for a in c.itertuples()}
    for k in range(cfg["fleet"]):
        i=0
        km=minutes=load=0
        while remaining:
            best=None
            for j in sorted(remaining):
                if (i,j) not in travel or (j,-1) not in travel:
                    continue
                d,t=travel[i,j]
                back,bt=travel[j,-1]
                length=km+d+back
                if length>cfg["km"] or (cfg["budget"] is not None and length+total>cfg["budget"]):
                    continue
                for q in range(int(s.loc[j,"capacity"])+1):
                    delta=q-b[j]
                    start=max(delta,0) if not i else 0
                    after=load+start-delta
                    if not delta or not 0<=after<=cfg["Q"] or start>min(stock,cfg["Q"]):
                        continue
                    if cfg["storage"] is not None and cfg["stock"]-sum(target[h]-b[h] for h in b)-delta>cfg["storage"]:
                        continue
                    tm=minutes+t+cfg["stop"]+start*cfg["load"]+abs(delta)*cfg["delivery" if delta>0 else "pickup"]
                    if tm+bt+after*cfg["unload"]>cfg["minutes"]:
                        continue
                    gain=values[j,b[j]]-values[j,q]-w["H"]*abs(delta)-w["S"]*start
                    gain-=w["D"]*(d+back-(travel[i,-1][0] if i else 0))
                    if "minute_usd" in cfg:
                        previous=minutes+travel[i,-1][1]+load*cfg["unload"] if i else 0
                        gain-=cfg["minute_usd"]*(tm+bt+after*cfg["unload"]-previous)
                        if not i:
                            gain-=cfg["dispatch_usd"]
                    if gain>1e-9 and (best is None or gain>best[0]):
                        best=gain,j,q,start,after,d,tm
            if best is None:
                break
            _,j,q,start,after,d,minutes=best
            stock-=start
            arcs[k,i,j]=load+start
            km+=d
            target[j]=q
            remaining.remove(j)
            i,load=j,after
        if i:
            arcs[k,i,-1]=load
            total+=km+travel[i,-1][0]
    return target,arcs
