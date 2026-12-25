"""Nested planning batches and out-of-sample simulation conditional on historical blocks."""
import numpy as np
import pandas as pd
from inventory_inputs import blocks, draws
from inventory_engine import simulate, rate
from inventory_targets import feasible, city_requirements, KEY

POLICIES=["initial","old_internal","refined","old_ideal"]


def sample(frame,means,residual,dates,n,seed):
    bank=blocks(frame.day,dates,n,seed,7)
    flow=draws(frame,means,residual,bank)[0]
    seeds=(frame.index.to_numpy(dtype=np.uint64)*100003+seed)%(2**32)
    return flow,seeds,bank[frame.day.iloc[0]]


def curve(frame,k,flow,seeds,cfg):
    cap=k[:,0]
    grid=np.arange(cap.max()+1)[None,:]
    i,x=np.where(grid<=cap[:,None])
    result=simulate(flow,k,np.minimum(grid,cap[:,None]),"random",seeds,detailed=False)[0][i,x]
    c=frame[KEY].iloc[i].reset_index(drop=True).assign(opening=x,draws=flow.shape[1])
    for j,label in enumerate(["rental","return"]):
        loss=result[:,:,j]
        req=flow[:,:,:,j].sum(2)[i]
        avg=loss.mean(1)
        p=(loss>0).mean(1)
        c["miss_"+label]=avg
        c["served_"+label]=req.mean(1)-avg
        c["rate_"+label]=rate(avg,req.mean(1))
        c["mean_ratio_"+label]=rate(loss,req).mean(1)
        c["p_miss_"+label]=p
        c["se_p_"+label]=np.sqrt(p*(1-p)/loss.shape[1])
        c["p95_"+label]=np.quantile(loss,.95,axis=1,method="higher")
        c["shortfall_"+label]=np.maximum(cfg["soft_rate"]-c["rate_"+label],0)
        c["benefit_"+label]=np.where(x<cap[i],avg-np.roll(avg,-1),np.nan)
    total=result[:,:,:2].sum(2)
    c["p_clean"]=(total==0).mean(1)
    c["mean_loss"]=total.mean(1)
    c["se_loss"]=total.std(1,ddof=1)/np.sqrt(flow.shape[1])
    c["p95_loss"]=np.quantile(total,.95,axis=1,method="higher")
    c["p_empty"]=(result[:,:,2]==0).mean(1)
    c["p_full"]=result[:,:,5].mean(1)
    c[["minimum","maximum","ending"]]=result[:,:,2:5].mean(1)
    return c


def objectives(c,cfg):
    floor=1-np.maximum(c.p_miss_rental,c.p_miss_return)
    return {**{f"separate_{q}":floor>=q/100 for q in (90,95,99)},
            "joint_90":c.p_clean>=.90,
            "weighted":np.minimum(c.rate_rental,c.rate_return)>=cfg["soft_rate"],
            "loss_cap":np.maximum(c.miss_rental,c.miss_return)<=cfg["loss_limit"],
            "soft":np.ones(len(c),bool)}


def sets(frame,c,mask):
    stock=frame.opening_bikes.to_numpy(int)
    offsets=np.r_[0,np.cumsum(frame.dock_count.to_numpy(int)+1)]
    loss=c.mean_loss.values
    rows=[]
    for a,b,v in zip(offsets,offsets[1:],stock):
        pool=np.flatnonzero(np.asarray(mask)[a:b])
        if len(pool):
            choice=pool[np.lexsort((pool,loss[a+pool],abs(pool-v)))[0]]
        else:
            pool_all=np.arange(b-a)
            choice=np.lexsort((pool_all,abs(pool_all-v),loss[a:b]))[0]
        rows.append((*feasible(pool,v),choice,bool(len(pool))))
    cols="feasible_set contiguous low high min_delivery max_delivery min_pickup max_pickup no_move target feasible".split()
    out=frame[KEY].reset_index(drop=True).assign(initial=stock,capacity=frame.dock_count.values,
              dock_count=frame.dock_count.values,threshold_id=0)
    out[cols]=pd.DataFrame(rows,columns=cols)
    for name in cols[2:8]:
        out[name]=out[name].astype(float)
    return out


def changes(t,old,c,prev):
    d=t[KEY+["feasible_set","feasible","low","high","min_delivery","min_pickup","target"]].copy()
    d["changed"]=t.feasible_set!=old.feasible_set
    d["flip"]=t.feasible!=old.feasible
    d["choice_changed"]=t.target!=old.target
    for name in ["low","high","min_delivery","min_pickup"]:
        d["delta_"+name]=t[name]-old[name]
    d["boundary"]=d[["delta_low","delta_high"]].abs().max(axis=1)
    cols=["mean_loss","p_miss_rental","p_miss_return","p95_loss"]
    diff=(c[cols]-prev[cols]).abs().groupby(c.station_id,sort=False).mean()
    d[["gap_"+k for k in cols]]=diff.to_numpy()
    d["max_se"]=c.groupby("station_id",sort=False).se_loss.max().values
    return d


def stable(d,cfg):
    return (d.changed.mean()<=cfg["changed_share"] and d.flip.mean()<=cfg["flip_share"]
            and d.gap_mean_loss.mean()<=cfg["mean_gap"])


def score(frame,k,starts,flow,seeds,seq=None):
    r,path=simulate(flow,k,starts,"random" if seq is None else "replay",seeds,replay=seq)
    rows=[]
    for j,policy in enumerate(POLICIES):
        z=r[:,j]
        y=frame[KEY].reset_index(drop=True).assign(policy=policy,opening=starts[:,j],
                movement=starts[:,j]-starts[:,0],draws=flow.shape[1])
        for h,label in enumerate(["rental","return"]):
            y["miss_"+label]=z[:,:,h].mean(1)
            y["requests_"+label]=flow[:,:,:,h].sum(2).mean(1)
            y["p_miss_"+label]=(z[:,:,h]>0).mean(1)
        loss=z[:,:,:2].sum(2)
        y["p_failure"]=(loss>0).mean(1)
        y["p95_loss"]=np.quantile(loss,.95,axis=1,method="higher")
        y[[f"close_{a:02}" for a in range(24)]]=path[:,j,:,:,1].mean(1)
        rows.append(y)
    return pd.concat(rows,ignore_index=True)
