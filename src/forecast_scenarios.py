"""Illustrative demands and planning constraints. No simulated fulfillment."""
import numpy as np
import pandas as pd

KINDS=("baseline","rentals","returns","peak","station","constraint")


def stress(example,kind,uplift,stations=(),hours=(7,8,9,16,17,18)):
    if kind not in KINDS or not np.isfinite(uplift) or uplift<0:
        raise ValueError("invalid scenario or uplift")
    if not set(hours)<=set(range(24)) or not set(stations)<=set(example.station_id):
        raise ValueError("invalid hours or station")
    if kind in ("station","constraint") and not stations:
        raise ValueError("explicit affected station IDs required")
    out=example[["station_id","city","stamp","origin"]].copy()
    out["scenario"]=kind
    out["kind"]="forecast_observed" if kind=="baseline" else "hypothetical_latent"
    for t in ("arrivals","departures"):
        apply=np.ones(len(out),bool)
        if kind=="peak":
            apply=out.stamp.dt.hour.isin(hours)
        if kind in ("station","constraint"):
            apply=out.station_id.isin(stations)
        if kind=="constraint":
            apply &= out.stamp.dt.hour.isin(hours)
        if kind=="baseline" or (kind=="rentals" and t=="arrivals") or (kind=="returns" and t=="departures"):
            apply=np.zeros(len(out),bool)
        out[t+"_uplift"]=np.where(apply,uplift,0)
        out[t]=example["predicted_"+t]*(1+out[t+"_uplift"])
    return out


def planning_inputs(example,reduction=0.,station_cuts=None,temporary=None,shocks=None):
    """Cuts are dock counts. Temporary losses and signed shocks use (station, timestamp)."""
    if not 0<=reduction<=1:
        raise ValueError("invalid reduction")
    out=example[["station_id","stamp","dock_count","city"]].copy()
    keys=list(zip(out.station_id,out.stamp))
    station_cuts,temporary,shocks=station_cuts or {},temporary or {},shocks or {}
    if set(station_cuts)-set(out.station_id) or (set(temporary)|set(shocks))-set(keys):
        raise ValueError("unknown station or timestamp")
    for mapping in (station_cuts,temporary,shocks):
        if any(not isinstance(v,int) or (mapping is not shocks and v<0) for v in mapping.values()):
            raise ValueError("integer dock reductions or signed inventory shocks required")
    cap=np.floor(out.dock_count*(1-reduction)).astype(int)
    out["planning_capacity"]=cap-out.station_id.map(station_cuts).fillna(0).astype(int)-np.array([temporary.get(k,0) for k in keys])
    if out.planning_capacity.min()<0:
        raise ValueError("capacity below zero")
    out["unexplained_change"]=[shocks.get(k,0) for k in keys]
    return out.assign(kind="hypothetical_planning_inputs")
