"""One bounded engine for fractional batches, historical replay and integer paths."""
import numpy as np
from numba import njit

# Hourly columns: opening active, ending active, missed rentals, blocked returns,
# minimum, maximum, closing held stock, net change to held stock.
# Summary columns: missed rentals, blocked returns, min, max, ending, touched full, peak held.
ORDERS={"random":0,"departures":1,"arrivals":2,"replay":3}


@njit
def _simulate(flow, capacity, starts, mode, seeds, replay, detailed):
    n,b,_,_=flow.shape
    c=starts.shape[1]
    result=np.zeros((n,c,b,7))
    paths=np.zeros((n if detailed else 0,c,b,24,8),np.float64)
    for i in range(n):
        if mode==0:
            np.random.seed(seeds[i])
        for draw in range(b):
            stock=starts[i].astype(np.float64)
            held=np.zeros(c)
            for x in range(c):
                result[i,x,draw,2]=stock[x]
                result[i,x,draw,3]=stock[x]
            for h in range(24):
                k=capacity[i,h]
                d,a=flow[i,draw,h,0],flow[i,draw,h,1]
                # Exchangeable continuous event times imply a uniform random permutation.
                count=int(d+a) if mode==0 or mode==3 else 2
                events=np.empty(count)
                rd,ra=d,a
                for j in range(count):
                    if mode==0:
                        if np.random.random()*(rd+ra)<rd:
                            events[j]=-1
                            rd-=1
                        else:
                            events[j]=1
                            ra-=1
                    elif mode==3:
                        events[j]=replay[i,h,j]
                    else:
                        events[j]=-d if (j==0)==(mode==1) else a
                for x in range(c):
                    previous=held[x]
                    # Out-of-service dock stock stays on site. Only a capacity change
                    # can release it. It is never consumed as a phantom transfer.
                    if h>0 and capacity[i,h-1]!=k:
                        total=stock[x]+previous
                        held[x]=max(0.,total-k)
                        stock[x]=total-held[x]
                    opening=stock[x]
                    inv=opening
                    lo,hi=inv,inv
                    miss,blocked=0.,0.
                    for j in range(count):
                        nxt=inv+events[j]
                        if nxt<0:
                            miss-=nxt
                            inv=0.
                        elif nxt>k:
                            blocked+=nxt-k
                            inv=float(k)
                        else:
                            inv=nxt
                        lo=min(lo,inv)
                        hi=max(hi,inv)
                    stock[x]=inv
                    if abs(inv-opening-(a-blocked)+(d-miss))>1e-7 or inv<0 or inv>k:
                        raise ValueError("station balance failure")
                    row=result[i,x,draw]
                    row[0]+=miss
                    row[1]+=blocked
                    row[2]=min(row[2],lo)
                    row[3]=max(row[3],hi)
                    row[4]=inv
                    if hi>=k:
                        row[5]=1
                    row[6]=max(row[6],held[x])
                    if detailed:
                        p=paths[i,x,draw,h]
                        p[0],p[1],p[2],p[3]=opening,inv,miss,blocked
                        p[4],p[5],p[6],p[7]=lo,hi,held[x],held[x]-previous
    return result,paths


def simulate(flow,capacity,starts,order,seeds=None,replay=None,detailed=True):
    flow=np.asarray(flow,dtype=float,order="C")
    capacity=np.asarray(capacity,dtype=float,order="C")
    starts=np.asarray(starts,dtype=float,order="C")
    n=len(flow)
    if flow.ndim!=4 or flow.shape[2:]!=(24,2) or not flow.shape[1] or capacity.shape!=(n,24):
        raise ValueError("expected station-day x draws x 24 x two endpoints")
    if starts.ndim!=2 or len(starts)!=n or np.any(starts>capacity[:,0,None]):
        raise ValueError("invalid opening inventory")
    for x in (flow,starts,capacity):
        if not np.isfinite(x).all() or (x<0).any():
            raise ValueError("invalid quantity")
    if order not in ORDERS or (capacity%1).any() or (starts%1).any():
        raise ValueError("invalid order, capacity or inventory")
    if order in ("random","replay") and (flow%1).any():
        raise ValueError("fractional event count")
    if order=="replay":
        if replay is None or replay.shape[:2]!=(n,24) or flow.shape[1]!=1 or not np.array_equal(
            np.stack([(replay<0).sum(2),(replay>0).sum(2)],axis=2),flow[:,0]):
            raise ValueError("replay mismatch")
    if replay is None:
        replay=np.zeros((1,1,1),np.int8)
    if seeds is None:
        seeds=np.arange(n,dtype=np.uint32)
    if len(seeds)!=n:
        raise ValueError("seed count")
    return _simulate(flow,capacity,starts,ORDERS[order],np.asarray(seeds,np.uint32),replay,detailed)


def rate(missed,requests):
    """Ratio of expected counts. An absent request type has vacuous service."""
    return 1-np.divide(missed,requests,out=np.zeros_like(missed,dtype=float),where=np.asarray(requests)>0)


def deterministic_range(means,k):
    path=np.c_[np.zeros(len(k)),np.cumsum(means[:,:,1]-means[:,:,0],axis=1)]
    return np.ceil(-path.min(1)-1e-9).astype(int),np.floor(k-path.max(1)+1e-9).astype(int)
