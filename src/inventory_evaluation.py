"""Aggregate paths before persistence. Historical closings are scoring inputs only."""
import numpy as np
import pandas as pd
from inventory_targets import KEY
from inventory_engine import rate


def hourly(frame,k,flow,path,policy,observed,x):
    n=len(frame)
    out=frame[KEY].iloc[np.repeat(np.arange(n),24)].reset_index(drop=True)
    out["hour"]=np.tile(np.arange(24),n)
    out["policy"]=policy
    avg=path.mean(axis=1)
    for i,name in enumerate(["begin_stock","end_stock","miss_rental","miss_return",
                             "min_stock","max_stock","held","held_change"]):
        out[name]=avg[:,:,i].ravel()
    out["capacity"]=k.ravel()
    out["docks"]=out.capacity-out.end_stock
    out["rentals"]=flow[:,:,:,0].mean(axis=1).ravel()
    out["returns"]=flow[:,:,:,1].mean(axis=1).ravel()
    out["fulfilled"]=out.rentals-out.miss_rental
    out["accepted"]=out.returns-out.miss_return
    out["p_empty"]=(path[:,:,:,4]==0).mean(axis=1).ravel()
    out["p_full"]=(path[:,:,:,5]==k[:,None,:]).mean(axis=1).ravel()
    out["p05"],out["p95"]=np.quantile(path[:,:,:,1],[.05,.95],axis=1,method="nearest").reshape(2,-1)
    out["observed_end"]=observed.ravel()
    change=out.begin_stock.values.reshape(n,24)[:,0]-x
    out["operator_add"]=np.where(out.hour==0,np.repeat(np.maximum(change,0),24),0.)
    out["operator_remove"]=np.where(out.hour==0,np.repeat(np.maximum(-change,0),24),0.)
    if not np.allclose(out.end_stock,out.begin_stock+out.accepted-out.fulfilled):
        raise ValueError("published hourly stock")
    if not np.allclose(avg[:,1:,0]+avg[:,1:,6],avg[:,:-1,1]+avg[:,:-1,6]):
        raise ValueError("unaccounted stock between hours")
    return out


def evaluate(frame,x,k,flow,path,result,policy,observed):
    day=frame[KEY+["period"]].reset_index(drop=True)
    day["policy"]=policy
    day["initial"]=x
    day["allocation"]=path[:,0,0,0]
    day["operator_add"]=(day.allocation-x).clip(lower=0)
    day["operator_remove"]=(x-day.allocation).clip(lower=0)
    day["capacity"]=k[:,0]
    for i,label in enumerate(["rental","return"]):
        requested=flow[:,:,:,i].sum(2).mean(1)
        missed=result[:,:,i].mean(1)
        day[label+"s"]=requested
        day["miss_"+label]=missed
        day["rate_"+label]=rate(missed,requested)
        day["p_miss_"+label]=(result[:,:,i]>1e-8).mean(1)
    day["p_empty"]=(result[:,:,2]==0).mean(1)
    day["p_full"]=result[:,:,5].mean(1)
    day["mean_peak_held"]=result[:,:,6].mean(1)
    day["p95_loss"]=np.quantile(result[:,:,:2].sum(2),.95,axis=1,method="higher")
    stock=path[:,:,:,1]
    day["empty_hours"]=(stock==0).sum(axis=2).mean(1)
    day["full_hours"]=(stock==k[:,None,:]).sum(axis=2).mean(1)
    day["expected_end"]=stock[:,:,-1].mean(1)
    day["held_end"]=path[:,:,-1,6].mean(1)
    err=stock.mean(1)-observed
    day["scored"]=np.isfinite(err).sum(1)
    day["abs_error_sum"]=np.nansum(abs(err),axis=1)
    day["sq_error_sum"]=np.nansum(err**2,axis=1)
    day["error_sum"]=np.nansum(err,axis=1)
    day["end_error"]=err[:,-1]
    day["max_error"]=pd.DataFrame(abs(err)).max(axis=1)
    bounds=np.quantile(stock,[.05,.95],axis=1,method="nearest")
    day["covered"]=((bounds[0]<=observed)&(observed<=bounds[1])).sum(1)
    return day


def ledger(frame,x,flow,path,policy,transit,counts):
    tables=[]
    for group in [["day"],["day","city"]]:
        for key,idx in frame.groupby(group).indices.items():
            date=key[0] if isinstance(key,tuple) else key
            city=frame.city.iloc[idx[0]] if len(group)==2 else "Network"
            crossings=transit[transit.day0==date]
            if city!="Network":
                crossings=crossings[crossings.city==city]
            complete=len(idx)==(70 if city=="Network" else counts[city])
            offset=crossings.crossing.sum() if complete else 0
            d=flow[idx,:,:,0].sum(0)
            a=flow[idx,:,:,1].sum(0)
            missed=path[idx,:,:,2].sum(0)
            blocked=path[idx,:,:,3].sum(0)
            delta=np.cumsum(a-blocked-(d-missed),axis=1)
            station=(path[idx,:,:,1]+path[idx,:,:,6]).sum(0)
            change=path[idx,0,0,0]-x[idx]
            if policy=="internal" and abs(change.sum())>1e-7:
                raise ValueError("operator conservation")
            if not np.allclose(station,x[idx].sum()+change.sum()+delta):
                raise ValueError("city stock identity")
            balance=offset-delta
            tables.append(pd.DataFrame(dict(day=date,city=city,policy=policy,hour=np.arange(24),
                complete=complete,stations=len(idx),initial=x[idx].sum(),additions=np.maximum(change,0).sum(),
                removals=np.maximum(-change,0).sum(),station_stock=station.mean(0),
                departure_requests=d.mean(0),arrival_requests=a.mean(0),
                fulfilled=(d-missed).mean(0),accepted=(a-blocked).mean(0),
                unserved=missed.mean(0),blocked=blocked.mean(0),
                requested_cumulative=np.cumsum(a-d,axis=1).mean(0),
                served_cumulative=delta.mean(0),opening_transit_proxy=offset if complete else np.nan,
                flagged_crossings=crossings.flagged.sum() if complete else np.nan,
                implied_transit=balance.mean(0),p_negative=(balance < -1e-8).mean(0),
                unresolved_gap=np.maximum(-balance,0).mean(0))))
    return pd.concat(tables,ignore_index=True)


def aggregate(df,cols):
    group=df.groupby(cols,dropna=False)
    sums=group[["rentals","returns","miss_rental","miss_return","operator_add","operator_remove",
                "scored","covered","abs_error_sum","sq_error_sum","error_sum"]].sum()
    out=group[["p_empty","p_full","p_miss_rental","p_miss_return","empty_hours","full_hours",
               "max_error","end_error","mean_peak_held","p95_loss"]].mean()
    out["station_days"]=group.size()
    out["missing_snapshots"]=24*out.station_days-sums.scored
    out["end_mae"]=df.assign(end_abs=df.end_error.abs()).groupby(cols,dropna=False).end_abs.mean()
    out["n_end"]=group.end_error.count()
    n=sums.scored.replace(0,np.nan)
    out["mae"]=sums.abs_error_sum/n
    out["rmse"]=np.sqrt(sums.sq_error_sum/n)
    out["bias"]=sums.error_sum/n
    out["coverage90"]=(sums.covered/n).where(out.index.get_level_values("method")=="mc")
    for t in ["rental","return"]:
        out["rate_"+t]=1-(sums["miss_"+t]/sums[t+"s"].replace(0,np.nan)).fillna(0)
    return out.join(sums.iloc[:,:7]).reset_index()
