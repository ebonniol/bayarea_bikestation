"""Historical inputs, audit and aligned validation blocks."""
from pathlib import Path
import hashlib
import duckdb
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"outputs"
MODELS=["hurdle","poisson_history"]
FILES={m:OUT/"handoff"/(m+".parquet") for m in MODELS}
for name in ["station_hour","stations_clean","trips_clean"]:
    FILES[name]=OUT/"processed"/(name+".parquet")
FILES["actuals"]=OUT/"forecasts/actuals.parquet"


def hashes():
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in FILES.values()}


def load():
    with duckdb.connect(config={"threads":4}) as db:
        for name,path in FILES.items():
            db.read_parquet(str(path)).create_view(name)
        for m in MODELS:
            ok=db.execute(f"""select count(*)=408240 and count(distinct(h.station_id,stamp))=408240
             and countif(h.dock_count=s.dock_count and h.city=s.city and h.longitude=s.longitude
             and h.latitude=s.latitude and h.model_id='{m}' and h.origin=date_trunc('day',stamp)
             and h.horizon=hour(stamp) and h.predicted_arrivals>=0 and h.predicted_departures>=0)=408240
             from {m} h join stations_clean s using(station_id)""").fetchone()[0]
            if not ok:
                raise ValueError(m+" coverage or station metadata")
        daily=db.execute("""with dates as (
             select station_id,local_date as day,countif(status_missing) silent_hours,
             sum(observations) polls,sum(empty_count) empty_polls,sum(full_count) full_polls,
             sum(mismatch_count) mismatches,sum(arrivals+departures) activity,
             bool_and(clock_status='ordinary') ordinary_day from station_hour group by all),
             runs as (select *,sum((activity>0)::int) over(partition by station_id order by day) grp from dates),
             marked as (select *,activity=0 and countif(activity=0) over(partition by station_id,grp)>=7 suspected_idle from runs),
             starts as (select station_id,hour_start as day,snapshot_at,snapshot_age_s,snapshot_usable,
               opening_bikes,opening_docks,opening_bikes+opening_docks effective,
               coalesce(snapshot_usable and snapshot_at<=hour_start and snapshot_age_s between 0 and 120
               and opening_bikes between 0 and dock_count and opening_docks>=0 and effective>0,false) valid_start
               from station_hour where hour_of_day=0),
             history as (select *,avg(opening_bikes) filter(valid_start) over(partition by station_id
              order by day rows between unbounded preceding and 1 preceding) prior_mean from starts)
             select * exclude(grp,installation_date) from history join marked using(station_id,day)
             join stations_clean using(station_id) where year(day)=2015 order by day,station_id""").df()
        hourly=db.execute("""select h.station_id,h.stamp,h.ordinary,
          h.predicted_departures hd,h.predicted_arrivals ha,p.predicted_departures pdemand,p.predicted_arrivals pa,
          a.departures d,a.arrivals a,case when g.snapshot_usable then g.opening_bikes end closing
          from hurdle h join poisson_history p using(station_id,stamp,ordinary,fold)
          join actuals a using(station_id,stamp,fold) left join station_hour g
          on g.station_id=h.station_id and g.hour_start=h.stamp+interval 1 hour
          order by h.origin,h.station_id,h.horizon""").df()
        if len(hourly)!=408240 or len(daily)!=17010:
            raise ValueError("unexpected grid")
        # Timed replay. Minute ties across directions use rental first.
        events=db.execute("""with e as (
          select origin station_id,departed_at ts,-1 sign_event from trips_clean
          union all select destination,arrived_at,1 from trips_clean)
          select station_id,date_trunc('hour',ts) stamp,list(sign_event order by ts,sign_event) seq,
          count(*)-count(distinct ts) tied from e where year(ts)=2015 group by 1,2""").fetchall()
        transit=db.execute("""with crossings as (
           select unnest(generate_series(date_trunc('day',departed_at)+interval 1 day,
             date_trunc('day',arrived_at),interval 1 day)) day0,origin,duration_seconds,duration_mismatch
             from trips_clean where date_trunc('day',departed_at)<date_trunc('day',arrived_at))
           select day0,city,count(*) crossing,countif(duration_seconds>86400 or duration_mismatch) flagged
           from crossings join stations_clean on origin=station_id where year(day0)=2015 group by all""").df()
    # Arrays use day-major, station-major, nominal hour, [rentals, returns].
    if not np.array_equal(hourly.station_id.values.reshape(-1,24),np.repeat(daily.station_id.values[:,None],24,1)):
        raise ValueError("station alignment")
    if not np.array_equal(hourly.stamp.values.reshape(-1,24),daily.day.values[:,None]+np.arange(24)*np.timedelta64(1,"h")):
        raise ValueError("clock alignment")
    demand={m:hourly[cols].to_numpy(dtype=float).reshape(-1,24,2)
            for m,cols in zip(MODELS+["replay"],[["hd","ha"],["pdemand","pa"],["d","a"]])}
    closing=hourly.closing.to_numpy(dtype=float,na_value=np.nan).reshape(-1,24)
    seq=np.zeros((len(daily),24,int(demand["replay"].sum(axis=2).max())),np.int8)
    station={v:i for i,v in enumerate(daily.station_id.unique())}
    ties=0
    for sid,stamp,values,tied in events:
        idx=(stamp.timetuple().tm_yday-1)*70+station[sid]
        seq[idx,stamp.hour,:len(values)]=values
        ties+=tied
    if not np.array_equal((seq>0).sum(axis=2),demand["replay"][:,:,1]) or not np.array_equal(
            (seq<0).sum(axis=2),demand["replay"][:,:,0]):
        raise ValueError("trip timestamps do not reconcile")
    daily["period"]=np.where(daily.day<"2015-07-01","validation","test")
    daily["eligible"]=daily.valid_start & daily.ordinary_day
    daily["reason"]=np.select([~daily.ordinary_day,~daily.snapshot_usable,~daily.valid_start],
                               ["clock","missing_or_stale","invalid"],"valid")
    return daily,demand,closing,seq,transit,ties


def library(day,dates):
    """Fixed Jan-June residual source, restricted to completed days for early runs."""
    return dates[(dates<min(pd.Timestamp(day),pd.Timestamp("2015-07-01")))&
                 ((dates.weekday>=5)==(pd.Timestamp(day).weekday()>=5))]


def blocks(days,dates,count,seed,minimum,forced=None):
    bank={}
    for day in pd.DatetimeIndex(days).unique():
        pool=library(day,dates)
        if len(pool)<minimum:
            continue
        rng=np.random.default_rng([seed,day.dayofyear])
        if forced:
            date=pd.Timestamp(forced)
            if date not in pool:
                continue
            bank[day]=np.full(count,date.dayofyear-1)
        else:
            bank[day]=rng.choice(pool.dayofyear.values-1,count)
    return bank


def draws(part,means,residual,bank):
    source=np.stack([bank[day] for day in part.day])
    raw=means[:,None,:,:]+residual[source*70+part.index.to_numpy()[:,None]%70]
    positive=np.maximum(raw,0)
    integer=np.rint(positive).astype(np.int32)
    return integer,raw
