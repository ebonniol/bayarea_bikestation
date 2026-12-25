"""Small state machines and published historical contracts. No demand refitting."""
import sys
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
import duckdb

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from inventory_engine import simulate,rate,deterministic_range
from inventory_targets import candidates,feasible,internal_allocation,city_requirements
from inventory_inputs import blocks,library,draws
from inventory_scenarios import scenario
from inventory_evaluation import evaluate


def fixture(d=0,a=0):
    flow=np.zeros((1,1,24,2))
    flow[0,0,0]=d,a
    return flow,np.full((1,24),3),np.array([[1]])


class Engine(unittest.TestCase):
    def test_idle_boundary_is_not_failure(self):
        flow,k,_=fixture()
        r,p=simulate(flow,k,[[0,3]],"random")
        self.assertEqual(p[0,0,0,0,4],0)
        self.assertEqual(r[0,1,0,5],1)
        self.assertEqual(r[:,:,:,:2].sum(),0)
        self.assertEqual(rate(np.array([0]),np.array([0]))[0],1)

    def test_shortage_orders(self):
        flow,k,_=fixture(2,2)
        r,p=simulate(flow,k,[[0,3]],"departures")
        self.assertEqual(r[0,0,0,0],2)
        self.assertEqual(r[0,1,0,1],0)
        r,p=simulate(flow,k,[[0,3]],"arrivals")
        self.assertEqual(r[0,1,0,1],2)
        self.assertEqual(r[0,0,0,0],0)
        self.assertTrue(np.all(p[:,:,:,:,1]>=0))

    def test_fractional(self):
        flow,k,x=fixture(1.25,4.5)
        r,p=simulate(flow,k,x,"departures")
        np.testing.assert_allclose(r[0,0,0,:2],[.25,1.5])
        self.assertEqual(p[0,0,0,0,1],3)
        with self.assertRaises(ValueError):
            simulate(flow,k,x,"random")

    def test_invalid(self):
        flow,k,x=fixture()
        for bad in (-1,4,1.5,np.nan):
            with self.assertRaises(ValueError):
                simulate(flow,k,[[bad]],"random")
        for bad_flow,bad_capacity in [(flow-1,k),(flow,-k)]:
            with self.assertRaises(ValueError):
                simulate(bad_flow,bad_capacity,x,"departures")

    def test_replay_and_common_draws(self):
        flow,k,_=fixture(2,2)
        seq=np.zeros((1,24,4),int)
        seq[0,0]=[1,-1,1,-1]
        r,_=simulate(flow,k,[[0]],"replay",replay=seq)
        self.assertEqual(r[0,0,0,0],0)
        flow=np.repeat(flow,100,axis=1)
        r,p=simulate(flow,k,[[0,1,2]],"random",[44])
        rr,pp=simulate(flow,k,[[1]],"random",[44])
        np.testing.assert_array_equal(r[:,1],rr[:,0])
        np.testing.assert_array_equal(p[:,1],pp[:,0])
        self.assertGreater(np.std(r[0,0,:,0]),0)
        self.assertTrue(np.equal(p,np.rint(p)).all())
        np.testing.assert_array_equal(p[...,1],p[...,0]+flow[:,None,:,:,1]-p[...,3]-flow[:,None,:,:,0]+p[...,2])

    def test_capacity_shutdown(self):
        flow,k,x=fixture()
        k[0,1:3]=0
        flow[0,0,1]=[1,2]
        r,p=simulate(flow,k,x,"random")
        np.testing.assert_array_equal(r[0,0,0,:2],[1,2])
        np.testing.assert_array_equal(p[0,0,0,:,1]+p[0,0,0,:,6],np.ones(24))
        self.assertEqual(p[0,0,0,1,6],1)
        self.assertEqual(p[0,0,0,3,6],0)
        with self.assertRaises(ValueError):
            simulate(flow,k*0,x,"random")

    def test_history_cutoff(self):
        dates=pd.date_range("2015-01-01","2015-08-31").difference(pd.to_datetime(["2015-03-08"]))
        for day in ["2015-02-02","2015-07-01","2015-08-31"]:
            pool=library(day,dates)
            self.assertTrue((pool<pd.Timestamp(day)).all())
            self.assertTrue((pool<"2015-07-01").all())
            self.assertNotIn(pd.Timestamp("2015-03-08"),pool)
        self.assertFalse(blocks(["2015-01-01"],dates,16,5,7))
        self.assertFalse(blocks(["2015-06-03"],dates,16,5,7,"2015-07-01"))
        sample=blocks(["2015-07-01"],dates,16,5,7)
        np.testing.assert_array_equal(next(iter(sample.values())),
                                      next(iter(blocks(["2015-07-01"],dates,16,5,7).values())))

    def test_hypothetical_and_missing(self):
        frame=pd.DataFrame(dict(station_id=[2],opening_bikes=[np.nan],dock_count=[3],valid_start=[False],
                                prior_mean=[1.6],city=["A"],day=[pd.Timestamp("2015-01-01")]))
        y=np.ones((1,24,2))
        self.assertTrue(np.isnan(scenario(frame,y,{})[0][0]))
        x,k,z=scenario(frame,y,{"init":"average","rentals":.5,"hours":[3]})
        self.assertEqual(x[0],2)
        self.assertEqual(z[0,3,0],1.5)
        self.assertEqual(y[0,3,0],1)
        x,k,_=scenario(frame,y,{"init":"manual","overrides":{"2":2},"closed":[2]})
        self.assertGreater(x[0],k[0,0])

    def test_sets_and_moves(self):
        self.assertFalse(feasible([],1)[1])
        self.assertEqual(feasible([0,2],1)[:2],("0 2",False))
        self.assertFalse(feasible([0,2],1)[-1])
        self.assertEqual(feasible([2,3],0)[4:8],(2,3,0,0))
        self.assertEqual(feasible([0,1],3)[4:8],(0,0,2,3))
        np.testing.assert_array_equal(internal_allocation(np.array([3,0]),np.array([1,1]),
            np.array([1,1]),np.array([1,2])),[1,2])

    def test_enumeration_and_bounds(self):
        frame=pd.DataFrame(dict(day=[pd.Timestamp("2015-07-01")],station_id=[2],city=["A"],
                           station_name=["a"],latitude=[37.],longitude=[-122.],dock_count=[3]))
        for demand,valid,bound in [(2,True,1),(4,False,np.nan)]:
            flow,k,x=fixture(demand,0)
            lo,hi=deterministic_range(flow[:,0],k[:,0])
            self.assertEqual(lo[0],demand)
            curves,targets=candidates(frame,x[:,0],k,flow[:,0],flow,"random",[1],[[1,1]])
            self.assertEqual(len(curves),4)
            self.assertEqual(targets.feasible.iloc[0],valid)
            t,c=city_requirements(targets,{"A":1})
            np.testing.assert_allclose(c.external_add,[bound],equal_nan=True)
            self.assertEqual(t.internal_delta.sum(),0)
            self.assertFalse(city_requirements(targets,{"A":2})[1].exact_bound.iloc[0])


class Historical(unittest.TestCase):
    def test_published(self):
        folder=ROOT/"outputs/inventory"
        with duckdb.connect() as db:
            for p in folder.glob("*.parquet"):
                db.read_parquet(str(p)).create_view(p.stem)
            def check(q):
                self.assertEqual(db.execute(q).fetchone(),(True,),q)
            check("""select count(*)=17010 and countif(period='test' and eligible)=4270
             and countif(reason='clock')=70 and countif(eligible and (snapshot_at>day or snapshot_age_s>120
             or opening_bikes is null or not ordinary_day))=0 from opening_audit""")
            check("""select bool_and(source_day<day and source_day<'2015-07-01'
             and source_day<>'2015-03-08' and (isodow(day)>5)=(isodow(source_day)>5)) from residual_dates""")
            check("""select count(*)=0 from inventory_targets where threshold_id=0 and scenario='baseline'
             and feasible and not list_contains(string_split(feasible_set,' '),cast(target as varchar))""")
            check("""select count(*)=8540 and sum(capacity+1)=(select count(*) from opening_inventory_candidates
             where scenario='baseline') from inventory_targets where threshold_id=0 and scenario='baseline'""")
            check("""select bool_and(abs(additions-removals)<1e-8) from accounting where policy='internal'""")
            check("""select bool_and(abs(station_stock-initial-additions+removals-served_cumulative)<1e-6
              and abs(implied_transit+served_cumulative-coalesce(opening_transit_proxy,0))<1e-6)
              and countif(unresolved_gap>0)>0 from accounting""")
            check("""select bool_and((exact_bound or external_add is null) and
             (not exact_bound or (external_add=greatest(0,aggregate_low-initial) and
             external_remove=greatest(0,initial-aggregate_high)))) from city_inventory_balance""")
            check("""select count(*)=0 from scenario_coverage where reason='included' and
              (proposed_opening>capacity or proposed_opening is null)""")
            check("""select count(*)>0 from stochastic_inventory_summary where scenario='closure_empty'
              and station_id=70 and capacity=0 and fulfilled=0 and accepted=0 and miss_return=returns and miss_rental=rentals""")
            db.read_parquet(str(ROOT/"outputs/processed/station_hour.parquet")).create_view("actual")
            for table in ["deterministic_inventory","stochastic_inventory_summary"]:
                check(f"""select bool_and(end_stock>=0 and end_stock<=capacity and
                  abs(end_stock-begin_stock-accepted+fulfilled)<1e-7 and abs(fulfilled+miss_rental-rentals)<1e-7
                  and abs(accepted+miss_return-returns)<1e-7 and held>=0) from {table}""")
                check(f"""select count(*)=0 from {table} p left join actual a
                    on p.station_id=a.station_id and p.day+(p.hour+1)*interval 1 hour=a.hour_start
                    where p.observed_end is distinct from a.opening_bikes""")
            self.assertNotIn("observed_end",db.table("inventory_inputs").columns)
            self.assertNotIn("suspected_idle",db.table("inventory_inputs").columns)


if __name__=="__main__":
    unittest.main(verbosity=2)
