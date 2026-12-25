"""Cutoff mutation tests and persisted forecast contract checks."""
from pathlib import Path
import json
import re
import sys
import unittest
import numpy as np
import pandas as pd
import duckdb
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from forecast_features import build,load,FEATURES,TARGETS
from forecast_fit import split
from forecast_models import fit_predict,MODELS
from forecast_scenarios import stress,planning_inputs
from forecast_uncertainty import draw_block


class Leakage(unittest.TestCase):
    def test_mutation(self):
        raw=load()
        raw=raw[(raw.station_id.isin([2,50]))&raw.stamp.between("2014-12-01","2015-03-10")]
        for advance in (0,6):
            day=pd.Timestamp("2015-01-01")
            origin=day-pd.Timedelta(hours=advance)
            modified=raw.copy()
            modified.loc[modified.stamp>=origin,TARGETS+["utilization"]]=9
            a,b=build(raw,advance),build(modified,advance)
            self.assertTrue((a.history_end<=a.origin).all())
            self.assertEqual(len(a[~a.ordinary]),2)
            pd.testing.assert_frame_equal(a.loc[a.day==day,FEATURES],b.loc[b.day==day,FEATURES])
            first=a.iloc[0]
            self.assertEqual(first.arrivals_lag7,0)
            for lag in (1,7,14):
                g=a[a.day==day]
                expected=a[a.day==day-pd.Timedelta(days=lag)].arrivals
                if advance and lag==1:
                    expected=g.arrivals_week
                np.testing.assert_array_equal(g[f"arrivals_lag{lag}"],expected)
            ta,va=split(a,"2015-01",advance)
            tb,vb=split(b,"2015-01",advance)
            self.assertLess(ta.stamp.max(),origin)
            for t in TARGETS:
                left=fit_predict(ta,va[va.day==day],t,MODELS,"mutation",True)[0]
                right=fit_predict(tb,vb[vb.day==day],t,MODELS,"mutation",True)[0]
                for name in left:
                    np.testing.assert_array_equal(left[name],right[name])
            with self.assertRaises(AssertionError):
                split(a,"2015-07",0)

    def test_scenarios(self):
        with self.assertRaises(ValueError):
            stress(None,"peak",-1)
        with self.assertRaises(ValueError):
            planning_inputs(None,1.1)
        demo=pd.DataFrame({"station_id":[2],"stamp":[pd.Timestamp("2015-07-01")],
                           "weekend":[0],"hour":[0],"day":[pd.Timestamp("2015-07-01")]})
        bank=demo.assign(ordinary=True,arrivals=2,departures=1,arrivals_m=1.,departures_m=.5)
        pd.testing.assert_frame_equal(draw_block(bank,bank,"m",409),draw_block(bank,bank,"m",409))


def verify(root,spec):
    n=5 if spec["smoke"] else 70
    days=30 if spec["smoke"] else 181
    with duckdb.connect() as db:
        for path in (root/"forecasts").glob("*.parquet"):
            db.read_parquet(str(path)).create_view("p_"+path.stem)
        db.read_parquet(str(ROOT/"outputs/processed/station_hour.parquet")).create_view("g")
        def check(q):
            if db.execute(q).fetchone()!=(True,):
                raise AssertionError(q)
        check("select count(*)=1208880 and count(distinct(station_id,hour_start))=count(*) and min(least(arrivals,departures))>=0 and sum(arrivals)=669959 and sum(departures)=669959 from g")
        for period,total in [("validation",days),("test",62)]:
            view="p_"+period
            check(f"""select count(*)={total*n*24} and count(distinct(station_id,stamp))=count(*)
             and count(distinct city)=5 and count(distinct station_id)={n}
             and countif(not ordinary)={n if period=='validation' and not spec['smoke'] else 0}
             and countif(forecast_type='historical_observed_demand_forecast'
             and model_id='{spec["model"]}' and predicted_arrivals>=0 and predicted_departures>=0
             and isfinite(predicted_net_flow) and abs(predicted_net_flow-(predicted_arrivals-predicted_departures))<1e-6
             and origin=day-interval {spec["advance"]} hour and stamp=origin+horizon*interval 1 hour)=count(*)
             from {view}""")
            check(f"""select count(*)={n*total*24} from {view} p join g on p.station_id=g.station_id
              and p.stamp=g.hour_start and p.city=g.city and p.station_name=g.station_name
              and p.dock_count=g.dock_count and p.ordinary=(g.clock_status='ordinary')
              and p.latitude=g.latitude and p.longitude=g.longitude""")
            for t in TARGETS:
                check(f"""select countif(0<={t}_lo95 and {t}_lo95<={t}_lo80 and {t}_lo80<={t}_hi80
                and {t}_hi80<={t}_hi95)=count(*) from {view}""")
            assert not set(TARGETS)&set(db.table(view).columns)
        check("select max(stamp)<(select min(stamp) from p_test) and max(stamp)<timestamp '2015-07-01' from p_validation")
        check("select min(stamp)=timestamp '2015-07-01' and max(stamp)=timestamp '2015-08-31 23:00' from p_test")
        check(f"""select count(*)={(days+62)*24*n} from p_actuals a join g on a.stamp=g.hour_start and
         a.station_id=g.station_id and a.arrivals=g.arrivals and a.departures=g.departures
         join p_uncertainty u on a.station_id=u.station_id and a.stamp=u.stamp
         where a.kind='observed_completed' and u.kind='marginal_uncertainty'""")
        check(f"""select count(*)={n*24*6} and count(distinct scenario)=6 and
         bool_and((scenario='baseline')=(kind='forecast_observed')) and
         bool_and(kind in ('forecast_observed','hypothetical_latent')) from p_latent_examples""")
        check("select bool_and(kind='statistical_block_draw' and arrivals>=0 and departures>=0 and source_day<stamp) from p_block_draw")
    report=root/"reports"
    assert "test" not in spec["validation_months"]
    page=(report/"forecasting_dashboard.html").read_text(encoding="utf8")
    assert len(page)>10000
    for ref in re.findall(r'href="([^"]+)"',page.split("<script>")[0]):
        if ref.startswith("#"):
            assert f'id="{ref[1:]}"' in page
        else:
            assert (report/ref).is_file()
    for ref in re.findall(r'\]\(([^)]+)\)',(report/"forecasting_report.md").read_text(encoding="utf8")):
        if not ref.startswith("https://"):
            assert (report/ref).is_file(),ref
    result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(Leakage))
    if not result.wasSuccessful():
        raise AssertionError("Forecast tests failed")
    print("Forecast output contracts passed")


if __name__=="__main__":
    root=ROOT/"outputs"
    verify(root,json.loads((root/"reports/model_metadata.json").read_text()))
