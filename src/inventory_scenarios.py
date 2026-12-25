"""Validate and apply hypothetical settings without editing the handoff."""
import re
import numpy as np
import pandas as pd
from forecast_scenarios import planning_inputs


def validate_config(cfg,days):
    if set(cfg)!={"seed","simulations","thresholds","minimum_blocks","stress_dates","scenarios"}:
        raise ValueError("configuration keys")
    for key in ["seed","simulations","minimum_blocks"]:
        if type(cfg[key])!=int or not 1<=cfg[key]<2**31:
            raise ValueError(key)
    if not cfg["thresholds"] or any(len(pair)!=2 or not all(0<=v<=1 for v in pair) for pair in cfg["thresholds"]):
        raise ValueError("service probability thresholds")
    if len(set(map(tuple,cfg["thresholds"])))!=len(cfg["thresholds"]):
        raise ValueError("duplicate thresholds")
    if not set(pd.to_datetime(cfg["stress_dates"]))<=set(days.day):
        raise ValueError("unknown stress date")
    caps=days.groupby("station_id").dock_count.first().to_dict()
    names=set()
    if not cfg["scenarios"] or cfg["scenarios"][0]!={"name":"baseline"}:
        raise ValueError("first scenario must be baseline")
    for sc in cfg["scenarios"]:
        if set(sc)-set("name init order hours stations cities rentals returns fill overrides reduction cuts outages closed block".split()):
            raise ValueError("unknown scenario option")
        name=sc["name"]
        if not re.fullmatch("[a-z][a-z0-9_]*",name) or name in names:
            raise ValueError(name)
        names.add(name)
        if sc.get("init","historical") not in ("historical","uniform","average","manual"):
            raise ValueError("initialization")
        if sc.get("order","random") not in ("random","departures","arrivals"):
            raise ValueError("event order")
        if sc.get("init")=="manual" and not sc.get("overrides"):
            raise ValueError("missing overrides")
        if sc.get("init")=="uniform" and "fill" not in sc:
            raise ValueError("missing fill")
        for field in ("reduction","fill","rentals","returns"):
            v=sc.get(field,0)
            if type(v) not in (int,float) or not np.isfinite(v) or v<0 or (field in ("reduction","fill") and v>1):
                raise ValueError(field)
        if not set(sc.get("cities",[]))<=set(days.city):
            raise ValueError("cities")
        for field,allowed in [("hours",range(24)),("stations",caps),("closed",caps)]:
            if any(type(x)!=int or x not in allowed for x in sc.get(field,[])):
                raise ValueError(field)
        for field in ("cuts","overrides","outages"):
            for key,v in sc.get(field,{}).items():
                if int(key) not in caps:
                    raise ValueError("unknown station")
                if field=="outages":
                    begin,end,v=v
                    if type(begin)!=int or type(end)!=int or not 0<=begin<end<=24:
                        raise ValueError("outage")
                if type(v)!=int or not 0<=v<=caps[int(key)]:
                    raise ValueError(field)
        if "block" in sc and pd.Timestamp(sc["block"]) not in set(days.loc[(days.period=="validation")&days.ordinary_day,"day"]):
            raise ValueError("forced block must be an ordinary validation date")
        capacity(days.drop_duplicates("station_id"),sc)


def capacity(frame,sc):
    x=frame[["station_id","city","dock_count","day"]].rename(columns={"day":"stamp"})
    if sc.get("reduction") or sc.get("cuts"):
        ids=set(x.station_id)
        cuts={int(k):v for k,v in sc.get("cuts",{}).items() if int(k) in ids}
        base=planning_inputs(x,sc.get("reduction",0),cuts).planning_capacity
    else:
        base=frame.dock_count
    k=np.repeat(base.to_numpy(dtype=int)[:,None],24,axis=1)
    for sid,(start,end,cut) in sc.get("outages",{}).items():
        k[frame.station_id.values==int(sid),start:end]-=cut
    if (k<0).any():
        raise ValueError("negative revised capacity")
    k[frame.station_id.isin(sc.get("closed",[])).values]=0
    return k


def scenario(frame,base,sc):
    k=capacity(frame,sc)
    x=frame.opening_bikes.to_numpy(dtype=float,na_value=np.nan).copy()
    x[~frame.valid_start.to_numpy(dtype=bool)]=np.nan
    mode=sc.get("init","historical")
    if mode=="uniform":
        x=np.rint(k[:,0]*sc["fill"])
    elif mode=="average":
        x=np.rint(frame.prior_mean.to_numpy(dtype=float,na_value=np.nan))
    elif mode=="manual":
        for sid,v in sc["overrides"].items():
            x[frame.station_id.values==int(sid)]=v
    demand=base.copy()
    selected=np.ones(len(frame),bool)
    for col,name in [("station_id","stations"),("city","cities")]:
        if name in sc:
            selected &= frame[col].isin(sc[name]).values
    mask=selected[:,None]&np.isin(np.arange(24),sc.get("hours",list(range(24))))[None,:]
    demand[mask]*=np.array([1+sc.get("rentals",0),1+sc.get("returns",0)])
    return x,k,demand
