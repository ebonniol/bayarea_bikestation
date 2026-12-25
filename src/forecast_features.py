"""Nominal Pacific labels. History windows always end before the issue date."""
from pathlib import Path
import numpy as np
import pandas as pd
import holidays
import duckdb

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "outputs/processed"
TARGETS = ["arrivals", "departures"]
CAL = "station_id city_code hour dow month season weekend holiday observed am pm sin_hour cos_hour sin_dow cos_dow".split()
GEO = "latitude longitude dock_count prior_util".split()
HIST = [t+"_"+v for t in TARGETS for v in
        "hour type week lag1 lag7 lag14 rolling sd zero total city".split()] + ["imbalance"]
FEATURES = CAL + HIST + GEO


def load():
    with duckdb.connect() as db:
        return db.execute("""select station_id,station_name,city,latitude,longitude,dock_count,
          hour_start as stamp, arrivals::smallint arrivals,departures::smallint departures,
          clock_status='ordinary' as ordinary, status_missing, opening_bikes,opening_docks,
          avg_bikes/nullif(avg_capacity,0) utilization from read_parquet(?)
          order by station_id,hour_start""",[str(DATA/'station_hour.parquet')]).df()


def build(raw, advance=0):
    if not 0 <= advance <= 23:
        raise ValueError("advance must be 0..23 hours before midnight")
    f = raw.sort_values(["station_id","stamp"]).reset_index(drop=True).copy()
    f["day"] = f.stamp.dt.normalize()
    f["origin"] = f.day - pd.Timedelta(hours=advance)
    f["hour"] = f.stamp.dt.hour
    f["horizon"] = f.hour + advance
    f["dow"] = f.stamp.dt.weekday
    f["weekend"] = (f.dow>=5).astype(int)
    f["month"] = f.stamp.dt.month
    f["season"] = f.month%12//3
    for name,obs in [("holiday",False),("observed",True)]:
        dates = holidays.US(years=range(2013,2016),observed=obs)
        f[name] = f.day.isin(pd.to_datetime(list(dates))).astype(int)
    f["am"] = f.hour.between(7,9).astype(int)
    f["pm"] = f.hour.between(16,18).astype(int)
    for k,n in [("hour",24),("dow",7)]:
        f["sin_"+k] = np.sin(f[k]*2*np.pi/n)
        f["cos_"+k] = np.cos(f[k]*2*np.pi/n)
    f["city_code"] = f.city.map(dict(zip(sorted(f.city.unique()),range(f.city.nunique()))))
    # Station x hour sequences are dense in nominal days, including DST placeholders.
    by = [f.station_id,f.hour]
    if not f.groupby(by).stamp.diff().dropna().eq(pd.Timedelta(days=1)).all():
        raise ValueError("incomplete daily lag axis")
    delay = 1 + int(advance>0)
    f["history_end"] = f.day-pd.Timedelta(days=delay-1)
    valid = f.ordinary
    def past_mean(series, keys, shift):
        g = series.groupby(keys)
        sums = series.fillna(0).groupby(keys).cumsum().groupby(keys).shift(shift)
        counts = series.notna().groupby(keys).cumsum().groupby(keys).shift(shift)
        return sums/counts.replace(0,np.nan)
    f["prior_util"] = past_mean(f.utilization.where(valid),by,delay).fillna(-1)
    for t in TARGETS:
        y = f[t].where(valid)
        # Reindex subgroup means from eligible history only, including earlier cutoffs.
        def grouped(key):
            keys=by+[f[key]]
            older=past_mean(y,keys,1)
            if delay==2:
                older=older.where(f[key].groupby(by).shift()!=f[key],past_mean(y,keys,2))
            return older
        base = past_mean(y,by,delay).fillna(0)
        typ = grouped("weekend").fillna(base)
        week = grouped("dow").fillna(typ)
        values={"hour":base,"type":typ,"week":week}
        for lag in (1,7,14):
            values["lag"+str(lag)]=y.groupby(by).shift(lag).fillna(week) if lag>=delay else week
        prev=y.groupby(by).shift(delay)
        roll=prev.groupby(by).rolling(28,min_periods=1)
        for k,r in [("rolling",roll.mean()),("sd",roll.std(ddof=0))]:
            values[k]=r.droplevel([0,1]).reindex(f.index).fillna(0)
        values["zero"]=past_mean((y==0).where(valid).astype(float),by,delay).fillna(-1)
        daily=y.groupby([f.station_id,f.day]).sum(min_count=1)
        values["total"]=daily.reindex(pd.MultiIndex.from_arrays([f.station_id,f.day-pd.Timedelta(days=delay)])).fillna(0).to_numpy()
        city=y.groupby([f.city_code,f.hour,f.day]).mean()
        city_avg=past_mean(city,[city.index.get_level_values(i) for i in [0,1]],delay)
        values["city"]=city_avg.reindex(pd.MultiIndex.from_arrays([f.city_code,f.hour,f.day])).fillna(0).to_numpy()
        for k,v in values.items():
            f[t+"_"+k]=v.astype("float32")
    f["imbalance"]=f.arrivals_rolling-f.departures_rolling
    assert (f.history_end<=f.origin).all() and not f[FEATURES].isna().any().any()
    return f.sort_values(["stamp","station_id"]).reset_index(drop=True)
