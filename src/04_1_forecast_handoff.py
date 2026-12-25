"""Phase 4.1. Publish immutable midnight-cache predictions without fitting."""
import json
from pathlib import Path
from uuid import uuid4

import duckdb

from check_file_accessibility import OUT, validate

MODELS = ("hurdle", "poisson_history")
DEST = OUT / "handoff"
REPORT = OUT / "reports" / "forecast_operations.csv"


def reference(model, version):
    interval_source = "uncertainty.parquet" if model == "hurdle" else "unavailable"
    return f"""
        select station_id, station_name, city, latitude, longitude, dock_count,
               origin, stamp, horizon, '{model}' model_id, '{version}' model_version,
               period, fold, ordinary, if(ordinary,'ordinary','DST_diagnostic') quality_flag,
               'historical_observed_demand_forecast' forecast_type,
               '{interval_source}' uncertainty_source,
               arrivals_{model} predicted_arrivals, departures_{model} predicted_departures,
               predicted_arrivals - predicted_departures predicted_net_flow
        from cache order by period, station_id, stamp
    """


HOURLY = """
    with aligned as (
        select period, model_id, p.station_id, station_name, city, dock_count,
               origin, p.stamp, horizon, ordinary,
               if(ordinary, predicted_net_flow - (a.arrivals - a.departures), null) as error
        from predictions p join actuals a using(station_id, stamp, fold)
    )
    select *, if(ordinary, sum(error) over (
        partition by period,model_id,station_id,origin order by stamp
        rows between unbounded preceding and current row), null) cumulative_error,
        cumulative_error / dock_count cumulative_capacity_fraction
    from aligned order by period, model_id, station_id, stamp
"""

DAILY = """
    select period, model_id, station_id, station_name, city, dock_count, origin,
           count(error) evaluated_hours, sum(error) day_end_error,
           max(abs(cumulative_error)) max_abs_cumulative,
           max(cumulative_error) filter(horizon=9) morning_cumulative,
           max(cumulative_error) filter(horizon=18) evening_cumulative,
           sum(error) filter(horizon between 7 and 9) morning_window_error,
           sum(error) filter(horizon between 16 and 18) evening_window_error,
           avg(cumulative_error) mean_cumulative_bias,
           avg(abs(cumulative_error)) mean_abs_cumulative,
           day_end_error/dock_count end_capacity_fraction,
           max_abs_cumulative/dock_count max_capacity_fraction
    from hourly group by 1,2,3,4,5,6,7 order by period,model_id,station_id,origin
"""

SUMMARY = """
    select period,model_id,
           case when grouping(city)=1 then 'network' when grouping(station_id)=1
                then 'city' else 'station' end as scope,
           city,station_id,station_name,count(*) station_days,
           sum(evaluated_hours) evaluated_hours_total,
           avg(mean_cumulative_bias) mean_cumulative_bias,
           avg(mean_abs_cumulative) mean_abs_cumulative,
           avg(max_abs_cumulative) mean_daily_max_abs,
           quantile_cont(max_abs_cumulative,0.95) p95_daily_max_abs,
           avg(morning_cumulative) morning_bias,avg(abs(morning_cumulative)) morning_mae,
           avg(evening_cumulative) evening_bias,avg(abs(evening_cumulative)) evening_mae,
           avg(abs(morning_window_error)) morning_window_mae,
           avg(abs(evening_window_error)) evening_window_mae,
           avg(day_end_error) day_end_bias,avg(abs(day_end_error)) day_end_mae,
           avg(abs(end_capacity_fraction)) mean_abs_end_fraction,
           avg(max_capacity_fraction) mean_max_fraction
    from daily group by grouping sets ((period,model_id),(period,model_id,city),
         (period,model_id,city,station_id,station_name))
    order by period,model_id,scope,city,station_id
"""


def check_values(db):
    """Match both model outputs against independent Phase 4 artifacts."""
    for model in MODELS:
        for period, n in [("validation",304080),("test",104160)]:
            p = f"model_id='{model}' and period='{period}'"
            count = db.execute(f"""select count(*),count(distinct(station_id,stamp)),
                countif(predicted_arrivals>=0 and predicted_departures>=0
                 and isfinite(predicted_net_flow) and dock_count>0
                 and origin=date_trunc('day',stamp) and horizon=hour(stamp))
                from predictions where {p}""").fetchone()
            if count != (n,n,n):
                raise ValueError((model,period,count))
            for target,observed in [("arrivals","arrivals"),("departures","departures"),
                                    ("net_flow","(arrivals-departures)")]:
                row = db.execute(f"""select count(*), sum({observed}),sum(predicted_{target}),
                      avg(abs(predicted_{target}-{observed})),avg(predicted_{target}-{observed})
                      from predictions join actuals using(station_id,stamp,fold)
                      where {p} and ordinary""").fetchone()
                expected = db.execute("""select n,actual,predicted,mae,bias from metrics
                    where model=? and period=? and target=?""",
                    [model,period,target.split('_')[0]]).fetchone()
                compare(row,expected)
            compare(db.execute(f"""select avg(abs(day_end_error)),avg(day_end_error)
                    from daily where {p}""").fetchone(),
                    db.execute("""select daily_mae,daily_bias from metrics
                    where model=? and period=? and target='net'""",[model,period]).fetchone())


def compare(row, expected):
    from math import isclose
    if not expected or not all(isclose(x,y,rel_tol=1e-7,abs_tol=1e-8)
                               for x,y in zip(row,expected,strict=True)):
        raise ValueError(f"Phase 4 reconciliation failed: {row} vs {expected}")


def run():
    frozen = json.loads((OUT/"models/frozen.json").read_text())
    if (frozen["model"],frozen["baseline"]) != MODELS or frozen["advance"] or frozen["smoke"]:
        raise ValueError("Expected the validated midnight model pair")
    DEST.mkdir(exist_ok=True)
    pending = {}

    def stage(path):
        tmp = path.with_name(f".{uuid4().hex}{path.suffix}")
        pending[path] = tmp
        return tmp

    try:
        with duckdb.connect(config={"threads":4}) as db:
            for period in ("validation","test"):
                db.read_parquet(str(OUT/"models"/f"{period}_cache.parquet")).create_view(period+"_cache")
            db.execute("""create view cache as select *, 'validation' as period from validation_cache
                union all by name select *, 'test' as period from test_cache""")
            db.read_parquet(str(OUT/"forecasts/actuals.parquet")).create_view("actuals")
            db.read_csv(str(OUT/"reports/model_comparison.csv"),header=True).create_view("metrics")
            for model in MODELS:
                path = stage(DEST/(model+".parquet"))
                db.sql(reference(model,frozen["version"])).write_parquet(str(path),compression="zstd")
                db.read_parquet(str(path)).create_view(model)
            db.execute("create view predictions as from hurdle union all from poisson_history")
            for name,query,view in [("hourly_errors",HOURLY,"hourly"),("station_days",DAILY,"daily")]:
                path = stage(DEST/(name+".parquet"))
                db.sql(query).write_parquet(str(path),compression="zstd")
                db.read_parquet(str(path)).create_view(view)
            check_values(db)
            db.sql(SUMMARY).write_csv(str(stage(REPORT)),header=True)
        validate(pending.values())
        for path,tmp in pending.items():
            tmp.replace(path)
        validate(pending.keys())
    finally:
        for tmp in pending.values():
            tmp.unlink(missing_ok=True)


if __name__=="__main__":
    run()
