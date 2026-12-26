import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import pandas as pd
from economic_model import *
from optimization_model import solve


class Money(unittest.TestCase):
    def setUp(self):
        self.s=pd.DataFrame(dict(initial=[1,0],capacity=[1,1],station_name=["A","B"]),index=[1,2])
        self.c=pd.DataFrame(dict(station_id=[1,1,2,2],opening=[0,1,0,1],miss_rental=[0,20,20,0],
                                 miss_return=0,shortfall_rental=0,shortfall_return=0))
        self.d={(i,j):(1,3) for i in [0,1,2] for j in [1,2,-1] if i!=j}
        self.xy={i:[0,0] for i in [0,-1,1,2]}
        self.p=CFG["central"]

    def test_bill(self):
        cfg=configure(dict(self.p,optional_handling_cost_per_event=1,shortfall_cost=3),3,12,6,"standard")
        r=costs(cfg,dict(used=1,D=10,minutes=120,H=4,R=5,T=2,S=3,P=1))
        self.assertEqual([r[k] for k in COMPONENTS],[120,8,5.5,50,4,30,8,6,3])
        self.assertEqual(r["total"],234.5)
        self.assertIsNone(threshold(5,0))
        self.assertIsNone(threshold(5,-2))
        self.assertEqual(threshold(5,2),2.5)
        for bad in [-1,float("nan")]:
            with self.assertRaises(ValueError):
                configure(dict(self.p,cost_per_km=bad),1,1,1,"standard")

    def test_known(self):
        totals={}
        for n in range(3):
            cfg=configure(self.p,n,1,0,"standard")
            q,a,v=solve(self.s,self.c,cfg,self.d) if n else ({1:1,2:0},{},{})
            bill,_,_=audit(self.s,self.c,cfg,self.d,self.xy,q,a,v.get("objective"))
            if n:
                self.assertEqual(q,{1:0,2:1})
                self.assertEqual(bill["minutes"],16)
                self.assertEqual(bill["used"],1)
                self.assertAlmostEqual(bill["total"],n*40+8+3*.55+16*25/60)
            totals[n]=dict(total=bill["total"],lower=v.get("bound",240)+40*n)
        self.assertTrue(certify(totals,1))
        totals[2]["lower"]=0
        self.assertFalse(certify(totals,1))
        cfg=configure(dict(self.p,dispatch_cost_per_vehicle=500),2,1,0,"standard")
        self.assertEqual(solve(self.s,self.c,cfg,self.d)[:2],({1:1,2:0},{}))
        cfg=configure(dict.fromkeys(self.p,0),2,1,0,"standard")
        self.assertEqual(solve(self.s,self.c,cfg,self.d)[2]["objective"],0)


class Contracts(unittest.TestCase):
    def test_interface(self):
        from economic_planner import plan
        a=plan("San Francisco","2015-08-25",mode="fast",max_fleet=0)
        self.assertEqual((a["fleet"],a["benefit"],a["routes"]),(0,0,[]))
        with self.assertRaises(ValueError):
            plan("San Jose","2015-07-08",mode="fast")
        with self.assertRaises(ValueError):
            plan("San Jose","2015-07-04",scenario="latent")
        self.assertNotEqual(F,OLD)

    def test_gross(self):
        s=pd.DataFrame(dict(initial=[1,0],capacity=[1,1],station_name=["a","b"]),index=[1,2])
        c=pd.DataFrame(dict(station_id=[1,2],opening=[0,1],shortfall_rental=0,
                            shortfall_return=0,miss_rental=0,miss_return=0))
        cfg=configure(CFG["central"],1,1,1,"standard")
        a={(0,0,2):1,(0,2,1):0,(0,1,-1):1}
        r,_,_=audit(s,c,cfg,{(i,j):(1,3) for k,i,j in a},{i:(0,0) for i in [0,-1,1,2]},
                     {1:0,2:1},a)
        self.assertEqual((r["net_usage"],r["depot_penalty"]),(0,2))
        self.assertAlmostEqual(r["minutes"],16.8)

    def test_tables(self):
        from check_file_accessibility import validate
        with duckdb.connect() as db:
            def table(name):
                return db.read_parquet(str(F/("economic_"+name+".parquet"))).df()
            x=table("candidate_solutions")
            np.testing.assert_allclose(x[COMPONENTS].sum(axis=1),x.total)
            np.testing.assert_allclose(x.station_start+x.depot_end+x.net_usage,x.station_end+x.depot_end)
            np.testing.assert_allclose(x.station_start+x.depot_end+x.S-x.depot_returns,x.station_start+x.depot_end+x.net_usage)
            f=table("fleet_comparison")
            for _,g in f.groupby("case"):
                self.assertEqual(g.chosen.sum(),1)
                self.assertAlmostEqual(g[g.chosen].total.iloc[0],g.total.min())
                self.assertTrue((g.variable.diff().dropna()<=1e-5).all())
                self.assertTrue((g.lower<=g.total+1e-5).all())
            e=table("independent_evaluation")
            self.assertEqual(set(f.id),set(e.id))
            self.assertTrue((e.draws==512).all())
            np.testing.assert_allclose(e.operator,e.id.map(f.set_index("id").operator))
            np.testing.assert_allclose(e.total,e.operator+e.service+e.depot_penalty)
            self.assertTrue((e.benefit[e.fleet==0]==0).all())
            self.assertTrue((x.used<=x.fleet).all())
            self.assertTrue(x.validated.all())
            self.assertTrue((f.total<f.prior-1e-5).any())
            self.assertFalse(any(k in f for k in ("probability_better","benefit_se")))
        validate(list(F.glob("economic_*")))

    def test_road_and_draws(self):
        from refinement import sample
        s,c,d,xy,_=inputs("San Francisco","2015-08-25","hurdle","road",.95)
        self.assertEqual(len(xy),37)
        self.assertTrue(any(v!=d[j,i] for (i,j),v in d.items()))
        frame=pd.DataFrame({"day":[pd.Timestamp("2015-08-25")]})
        dates=pd.date_range("2015-01-01","2015-06-30")
        def draw():
            return sample(frame,np.zeros((1,24,2)),np.zeros((181*70,24,2)),dates,512,95107)[2]
        np.testing.assert_array_equal(draw(),draw())


if __name__=="__main__":
    unittest.main(verbosity=2)
