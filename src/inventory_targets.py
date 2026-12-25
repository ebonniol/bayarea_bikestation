"""Common-draw service curves and city stock accounting. No routing."""
import numpy as np
import pandas as pd
from inventory_engine import simulate,rate,deterministic_range

KEY=["day","station_id","city"]
GEO=KEY+["station_name","latitude","longitude","dock_count"]


def feasible(values,start):
    values=np.asarray(values,dtype=int)
    if not len(values):
        return ("",False,None,None,None,None,None,None,False)
    low,high=int(values.min()),int(values.max())
    return (" ".join(map(str,values)),len(values)==high-low+1,low,high,
            max(0,low-start),max(0,high-start),max(0,start-high),max(0,start-low),start in values)


def candidates(frame,x,k,means,flow,order,seeds,thresholds):
    starts=np.minimum(np.arange(k[:,0].max()+1)[None,:],k[:,0,None])
    i,j=np.where(np.arange(starts.shape[1])[None,:]<=k[:,0,None])
    result,_=simulate(flow,k,starts,order,seeds,detailed=False)
    r=result[i,j]
    demand=flow.sum(axis=2).mean(axis=1)[i]
    curves=frame[KEY].iloc[i].reset_index(drop=True)
    curves["opening"]=j
    for z,label in enumerate(["rental","return"]):
        miss=r[:,:,z]
        curves["miss_"+label]=miss.mean(1)
        curves["rate_"+label]=rate(miss.mean(1),demand[:,z])
        curves["p_miss_"+label]=(miss>0).mean(1)
        curves["p95_miss_"+label]=np.quantile(miss,.95,axis=1,method="higher")
    curves["p_empty"]=(r[:,:,2]==0).mean(1)
    curves["p_full"]=r[:,:,5].mean(1)
    curves["p_hold"]=(r[:,:,6]>0).mean(1)
    for z,label in enumerate(["min_stock","max_stock","end_stock"],2):
        curves[label]=r[:,:,z].mean(1)
    curves["p05_end"],curves["p95_end"]=np.quantile(r[:,:,4],[.05,.95],axis=1,method="nearest")
    # Validate the hourly envelope against both fluid orderings.
    low,high=deterministic_range(means,k[:,0])
    fixed=np.all(k==k[:,0,None],axis=1)
    for method in ["departures","arrivals"]:
        eq=simulate(means[:,None],k,starts,method,detailed=False)[0][i,j,0]
        curves["loss_"+method]=eq[:,0]+eq[:,1]
        curves["safe_"+method]=(curves["loss_"+method]<1e-8)&(eq[:,6]==0)
    targets=frame[GEO].reset_index(drop=True)
    targets["initial"]=x
    targets["capacity"]=k[:,0]
    targets["free_docks"]=k[:,0]-x
    targets["envelope_low"]=np.where(fixed,low,np.nan)
    targets["envelope_high"]=np.where(fixed,high,np.nan)
    targets["envelope_feasible"]=fixed&(low<=high)
    targets["rental_requests"]=flow[:,:,:,0].sum(axis=2).mean(1)
    targets["return_requests"]=flow[:,:,:,1].sum(axis=2).mean(1)
    p=1-np.stack([curves.p_miss_rental,curves.p_miss_return],axis=1)
    cost=(curves.miss_rental+curves.miss_return).to_numpy()
    holds=curves.p_hold.to_numpy()
    offsets=np.r_[0,np.cumsum(k[:,0]+1)]
    records=[]
    for q,(rent,ret) in enumerate(thresholds):
        ok=(p[:,0]>=rent)&(p[:,1]>=ret)&(holds==0)
        attrs=[]
        for row,stock in enumerate(x):
            a,b=offsets[row:row+2]
            choices=np.flatnonzero(ok[a:b])
            possible=np.flatnonzero(holds[a:b]==0)
            pool=choices if len(choices) else possible
            if not len(pool):
                pool=np.arange(b-a)
            delta=np.abs(pool-stock)
            pos=np.lexsort((pool,cost[a+pool],delta)) if len(choices) else np.lexsort((pool,delta,cost[a+pool],holds[a+pool]))
            chosen=int(pool[pos[0]])
            attrs.append((*feasible(choices,stock),chosen,len(choices)>0,
                          p[a:b,0].max(),p[a:b,1].max(),p[a:b].min(axis=1).max(),
                          p[a+chosen,0],p[a+chosen,1],p[a+stock,0],p[a+stock,1],holds[a+chosen]))
        names="""feasible_set contiguous low high min_delivery max_delivery min_pickup max_pickup
          no_move target feasible best_rental best_return best_joint_floor target_rental target_return
          initial_rental initial_return target_hold""".split()
        part=pd.concat([targets,pd.DataFrame(attrs,columns=names)],axis=1)
        part["threshold_id"]=q
        part["rental_threshold"]=rent
        part["return_threshold"]=ret
        records.append(part)
    return curves,pd.concat(records,ignore_index=True)


def internal_allocation(initial,target,lo,hi):
    """Project nearest targets to a conserved city total, keeping bounds if possible."""
    answer=np.asarray(target,dtype=int).copy()
    difference=int(sum(initial)-sum(answer))
    for bound in (np.where(difference>0,hi,lo),initial):
        for i in range(len(answer)):
            if not difference:
                break
            amount=int(np.sign(difference)*min(abs(difference),max(0,np.sign(difference)*(bound[i]-answer[i]))))
            answer[i]+=amount
            difference-=amount
    if difference or answer.sum()!=sum(initial):
        raise ValueError("unbalanced transfers")
    return answer


def city_requirements(targets,counts):
    targets=targets.copy()
    targets["internal"]=targets.initial
    records=[]
    for (q,day,city),g in targets.groupby(["threshold_id","day","city"],sort=False):
        initial=g.initial.to_numpy(int)
        target=g.target.to_numpy(int)
        bounded=(g.contiguous&g.feasible).all()
        entire=len(g)==counts[city]
        lo=g.low.astype(float).fillna(g.target).to_numpy(int)
        hi=g.high.astype(float).fillna(g.target).to_numpy(int)
        after=internal_allocation(initial,target,lo,hi)
        targets.loc[g.index,"internal"]=after
        if np.any((after<0)|(after>g.capacity)):
            raise ValueError("allocated beyond capacity")
        valid=bounded and entire
        total=initial.sum()
        supply=g.max_pickup.sum()
        deficit=g.min_delivery.sum()
        pull=g.min_pickup.sum()
        records.append(dict(day=day,city=city,threshold_id=q,stations=len(g),complete_city=entire,
            initial=total,registered=g.dock_count.sum(),capacity=g.capacity.sum(),
            mandatory_delivery=deficit,mandatory_pickup=pull,available_pickup=supply,
            extra_supply=supply-pull,max_useful_delivery=g.max_delivery.sum(),
            interventions=(~g.no_move & g.feasible).sum(),infeasible=(~g.feasible).sum(),
            exact_bound=valid,aggregate_low=lo.sum() if valid else np.nan,
            aggregate_high=hi.sum() if valid else np.nan,
            external_add=max(0,lo.sum()-total) if valid else np.nan,
            external_remove=max(0,total-hi.sum()) if valid else np.nan,
            illustrative_net=int(target.sum()-total),transferred=int(np.maximum(after-initial,0).sum()),
            unmet_delivery=np.where(g.feasible,np.maximum(lo-after,0),0).sum(),
            unmet_pickup=np.where(g.feasible,np.maximum(after-hi,0),0).sum(),
            outside_set=sum(str(a) not in v.split() for a,v in zip(after,g.feasible_set))))
    targets["ideal_delta"]=targets.target-targets.initial
    targets["internal_delta"]=targets.internal-targets.initial
    return targets,pd.DataFrame(records)
