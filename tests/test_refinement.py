"""Read-only checks on the full Phase 5.1 handoff."""
import sys
import json
from pathlib import Path
import unittest
import duckdb
import pandas as pd
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from refinement import sample,curve,stable
from check_file_accessibility import validate

F=ROOT/"outputs/inventory_refinement"
cfg=json.loads((ROOT/"config/inventory_refinement.json").read_text())


class Refinement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=duckdb.connect()
        for name in json.loads((F/"run.json").read_text())["tables"]:
            cls.db.read_parquet(str(F/(name+".parquet"))).create_view(name)
        cls.db.read_parquet(str(ROOT/"outputs/inventory/inventory_targets.parquet")).create_view("old")

    def check(self,sql):
        self.assertEqual(self.db.sql(sql).fetchone(),(True,))

    def test_streams(self):
        dates=pd.date_range("2015-01-01","2015-08-31")
        f=pd.DataFrame(dict(day=[dates[-1]]*2,station_id=[2,3],city=["A","B"]))
        r=np.zeros((len(dates)*70,24,2))
        r[:]=np.repeat(np.arange(len(dates)),70)[:,None,None]
        def make(n,seed):
            return sample(f,np.zeros((2,24,2)),r,dates,n,seed)
        a,s,b=make(128,cfg["planning"])
        np.testing.assert_array_equal(a,make(256,cfg["planning"])[0][:,:128])
        np.testing.assert_array_equal(a[0,:,0,0],b)
        np.testing.assert_array_equal(a[1,:,2,1],b)
        self.assertFalse(np.array_equal(b,make(128,cfg["evaluation"])[2]))
        self.check("select bool_and(source_day<'2015-07-01' and source_day<day) and count(distinct seed)=2 and count(*)=count(distinct(day,role,draw)) from scenario_draws")

    def test_zero_and_ratios(self):
        frame=pd.DataFrame(dict(day=[pd.Timestamp("2015-07-01")],station_id=[1],city=["A"]))
        flow=np.zeros((1,2,24,2))
        flow[0,1,0,0]=4
        c=curve(frame,np.ones((1,24),int),flow,np.array([1]),cfg)
        self.assertEqual(tuple(c.iloc[1][["p_miss_rental","rate_rental","mean_ratio_rental","rate_return"]]),(.5,.25,.625,1.))

    def test_adaptive(self):
        d=pd.DataFrame(dict(changed=[False],flip=[False],gap_mean_loss=[0.]))
        self.assertTrue(stable(d,cfg))
        self.assertFalse(stable(d.assign(changed=True),cfg))
        self.check("""select bool_and(batch_converged or at_limit) and countif(not batch_converged)>0
        and countif(not at_limit)>0 from optimization_stations where eligible""")
        self.check("""select max(n)=1 from (select day,count(distinct draws) n from optimization_stations group by day)""")

    def test_original(self):
        self.check("""select count(*)=8540 and bool_and(s.original_set=o.feasible_set and
        s.old_internal=o.internal and s.old_ideal=o.target and s.initial=o.initial)
        from optimization_stations s join old o using(day,model,scenario,station_id) where o.threshold_id=0""")

    def test_domain(self):
        self.check("""select count(*)=8680 and count(distinct(day,model,scenario,station_id))=8680
        and countif(eligible)=8540 and countif(not eligible and initial is not null)=0 from optimization_stations""")
        self.check("""select count(*)=8540 and bool_and(eligible and n=capacity+1 and lo=0 and hi=capacity and n=u)
        and countif(not feasible)>0 from (select day,model,scenario,station_id,count(*) n,
        count(distinct opening) u,min(opening) lo,max(opening) hi from optimization_inventory_candidates group by all)
        full join optimization_stations using(day,model,scenario,station_id) where eligible or n is not null""")

    def test_marginal(self):
        self.check("""select bool_and(benefit_rental is not distinct from dr and benefit_return is not distinct from da)
        from (select *,miss_rental-lead(miss_rental) over w dr,miss_return-lead(miss_return) over w da
        from optimization_inventory_candidates window w as(partition by day,station_id,model order by opening))""")

    def test_frozen(self):
        self.check("""select count(*)=8540*12 and bool_and(opening=case policy when 'initial' then initial
        when 'old_internal' then old_internal when 'refined' then internal else old_ideal end)
        from optimization_evaluation join optimization_stations using(day,model,station_id,scenario)""")
        self.check("""select bool_and(net=0) from (select day,model,role,policy,city,sum(movement) net
        from optimization_evaluation where policy!='old_ideal' group by all)""")
        self.check("""select bool_and(miss_rental=c_r and miss_return=c_a) from
        (select e.*,c.miss_rental c_r,c.miss_return c_a from optimization_evaluation e
        join optimization_inventory_candidates c using(day,model,station_id,scenario,opening) where role='planning')""")

    def test_files(self):
        self.assertNotEqual(F.resolve(),(F.parent/"inventory").resolve())
        validate(list(F.glob("*")))


if __name__=="__main__":
    unittest.main(verbosity=2)
