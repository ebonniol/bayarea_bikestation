"""Read-only checks on the published handoff. No training or generation."""
import json
from pathlib import Path
import runpy
import sys
import unittest

import duckdb

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
sys.path.insert(0,str(ROOT/"src"))


class Handoff(unittest.TestCase):
    def test_isolation(self):
        route = runpy.run_path(str(ROOT/"src/04_run_forecasting.py"))["output_root"]
        self.assertEqual(route(0,False),OUT)
        self.assertEqual(route(0,True),OUT/"smoke")
        routes = [route(i,s)/folder for i in range(24) for s in (True,False)
                  for folder in ("models","forecasts","reports")]
        self.assertEqual(len(set(routes)),144)
        for i in (-1,24):
            with self.assertRaises(ValueError):
                route(i,False)

    def test_contract(self):
        frozen=json.loads((OUT/"models/frozen.json").read_text())
        self.assertEqual((frozen["model"],frozen["baseline"],frozen["advance"]),
                         ("hurdle","poisson_history",0))
        with duckdb.connect() as db:
            for name in ("hourly_errors","station_days","hurdle","poisson_history"):
                db.read_parquet(str(OUT/"handoff"/(name+".parquet"))).create_view(name)
            db.read_parquet(str(OUT/"forecasts/actuals.parquet")).create_view("actuals")
            db.read_parquet(str(OUT/"forecasts/uncertainty.parquet")).create_view("bounds")
            db.read_csv(str(OUT/"reports/forecast_operations.csv"),header=True).create_view("summary")
            for period,n in [("validation",304080),("test",104160)]:
                db.read_parquet(str(OUT/"models"/(period+"_cache.parquet"))).create_view(period+"_cache")
                db.read_parquet(str(OUT/"forecasts"/(period+".parquet"))).create_view(period+"_original")
                for model in ("hurdle","poisson_history"):
                    source="uncertainty.parquet" if model=="hurdle" else "unavailable"
                    self.assertEqual(set(db.table(model).columns),set("""
                        station_id station_name city latitude longitude dock_count origin stamp
                        horizon model_id model_version period fold ordinary quality_flag forecast_type
                        uncertainty_source predicted_arrivals predicted_departures predicted_net_flow
                        """.split()))
                    hits=db.execute(f"""select count(distinct(p.station_id,p.stamp)) from {model} p
                        join {period}_cache c using(station_id,stamp,fold)
                        join {period}_original o using(station_id,stamp,fold)
                        where p.period=? and p.model_id=? and p.uncertainty_source=?
                        and p.predicted_arrivals=c.arrivals_{model}
                        and p.predicted_departures=c.departures_{model}
                        and p.predicted_net_flow=p.predicted_arrivals-p.predicted_departures
                        and (p.model_id!='hurdle' or p.predicted_net_flow=o.predicted_net_flow)
                        and (p.station_name,p.city,p.latitude,p.longitude,p.dock_count,p.origin,
                             p.horizon,p.ordinary,p.quality_flag,p.model_version)=
                            (o.station_name,o.city,o.latitude,o.longitude,o.dock_count,o.origin,
                             o.horizon,o.ordinary,o.quality_flag,o.model_version)""",
                        [period,model,source]).fetchone()[0]
                    self.assertEqual(hits,n)
            self.assertEqual(db.execute("""select count(*) from hurdle join bounds
                using(station_id,stamp,fold)""").fetchone()[0],408240)
            # Recompute each path from endpoint differences and check the daily resets.
            db.execute("""create temp table audit as
                with p as (from hurdle union all from poisson_history)
                select p.model_id,p.station_id,p.origin,p.horizon,p.ordinary,p.dock_count,
                h.cumulative_error,h.cumulative_capacity_fraction,
                sum(if(p.ordinary,(p.predicted_arrivals-a.arrivals)-(p.predicted_departures-a.departures),0))
                over(partition by p.station_id,p.model_id,p.origin order by p.horizon) expected
                from p join actuals a using(station_id,stamp,fold)
                join hourly_errors h using(station_id,stamp,model_id,origin)""")
            self.assertEqual(db.execute("""select count(*),countif(not ordinary),
                countif(if(ordinary,abs(cumulative_error-expected)<1e-8 and
                abs(cumulative_capacity_fraction-expected/dock_count)<1e-8,
                cumulative_error is null and cumulative_capacity_fraction is null)) from audit""").fetchone(),
                (816480,140,816480))
            self.assertEqual(db.execute("""with chk as (select station_id,model_id,origin,
                max(abs(expected)) mx, max(expected) filter(horizon=9) am,
                max(expected) filter(horizon=18) pm,max(expected) filter(horizon=23) last_value
                from audit where ordinary group by all)
                select count(*) from chk join station_days using(station_id,model_id,origin)
                where abs(day_end_error-last_value)<1e-8 and abs(max_abs_cumulative-mx)<1e-8
                and abs(morning_cumulative-am)<1e-8 and abs(evening_cumulative-pm)<1e-8
                and abs(max_capacity_fraction-mx/dock_count)<1e-8""").fetchone()[0],34020)
            self.assertEqual(db.execute("""select count(*),countif(scope='city'),countif(scope='station')
                from summary""").fetchone(),(304,20,280))


if __name__=="__main__":
    unittest.main(verbosity=2)
