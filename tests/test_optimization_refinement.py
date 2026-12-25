"""Known synthetic plans plus complete refinement publication checks."""
import sys
import json
from pathlib import Path
import unittest
import pandas as pd
import numpy as np
import duckdb
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from refine_search import choose,minimum,gap,encode,improve
from optimization_validation import check
from check_file_accessibility import validate

F=ROOT/"outputs/optimization_refinement"


class Search(unittest.TestCase):
    def setUp(self):
        self.cfg=json.loads((ROOT/"config/optimization.json").read_text())
        self.cfg.update(Q=1,stock=1)
        self.d={(i,j):(1,2) for i in [0,1,2] for j in [1,2,-1]}
        self.b={1:1,2:0}

    def test_prefix(self):
        self.assertEqual(minimum([1,-1],1),0)
        self.assertEqual(minimum([-1,1],1),1)
        self.assertIsNone(minimum([-2,1],1))
        self.assertIsNone(minimum([-1,2],1))

    def test_directed(self):
        self.d[2,1]=(60,4)
        self.assertIsNone(encode([[(2,-1),(1,1)]],self.b,self.cfg,self.d))
        self.assertEqual(encode([[(1,1),(2,-1)]],self.b,self.cfg,self.d)[3],0)
        del self.d[1,2]
        self.assertIsNone(encode([[(1,1),(2,-1)]],self.b,self.cfg,self.d))

    def test_constraints(self):
        self.assertIsNone(encode([[(1,1)],[(1,1)]],self.b,self.cfg,self.d))
        self.assertIsNone(encode([[(1,-1)],[(2,-1)]],{1:0,2:0},self.cfg,self.d))
        self.cfg["stock"]=0
        self.assertIsNone(encode([[(2,-1)]],self.b,self.cfg,self.d))
        self.cfg["minutes"]=2
        self.assertIsNone(encode([[(1,1)]],self.b,self.cfg,self.d))

    def test_pair(self):
        self.cfg.update(stock=0,storage=0)
        s=pd.DataFrame(dict(initial=[1,0],capacity=[1,1],station_name=["a","b"]),index=[1,2])
        c=pd.DataFrame(dict(station_id=[1,1,2,2],opening=[0,1,0,1],miss_rental=[0,10,10,0],
                            miss_return=0,shortfall_rental=0,shortfall_return=0))
        q,a=improve(s,c,self.cfg,self.d,(self.b,{}),3)
        self.assertEqual(q,{1:0,2:1})
        r=check(s,c,self.cfg,self.d,{k:(0,0) for k in [0,-1,1,2]},q,a)[0]
        self.assertEqual(r["S"],0)
        self.assertAlmostEqual(r["score"],.105)

    def test_selection(self):
        a=dict(id="a",identity="x",validated=True,routed=True,score=2,S=0,D=0,used=0)
        pool=[a,dict(a,score=0,identity="y"),dict(a,score=1,routed=False),
              dict(a,score=0,validated=False),dict(a,id="milp",score=4,failures=0)]
        self.assertEqual(choose(pool,"x"),a)
        self.assertIsNone(gap(1,None))
        self.assertEqual(gap(0,0),0)
        self.assertAlmostEqual(gap(4,3),.25)
        with self.assertRaises(ValueError):
            gap(1,2)


class Published(unittest.TestCase):
    def test_outcomes(self):
        e=duckdb.read_parquet(str(F/"refinement_economic_handoff.parquet")).df()
        r=e[e.routed]
        self.assertTrue(r.validated.all())
        self.assertEqual(set(r.evaluation_seed),{95107})
        self.assertEqual(set(r.evaluation_draws),{512})
        for _,g in r.groupby("instance"):
            best=g[g.selected]
            self.assertEqual(len(best),1)
            self.assertAlmostEqual(best.score.iloc[0],g.score.min())
            self.assertEqual(g.references.nunique(),1)
            self.assertEqual(g.identity.nunique(),1)
            self.assertTrue((g[g.method=="initial"][["H","D","S","minutes","used"]]==0).all().all())
            self.assertTrue((g.gap.dropna()>=0).all())
        np.testing.assert_allclose(r.minutes,r.travel_minutes+r.fixed_minutes+r.loading_minutes+r.unloading_minutes)
        np.testing.assert_allclose(r.fulfilled+r.miss_rental,r.requests_rental)
        np.testing.assert_allclose(r.accepted+r.miss_return,r.requests_return)
        self.assertTrue((r.station_start+r.stock==r.station_end+r.depot_end).all())
        self.assertTrue((r.stock-r.S+r.depot_returns==r.depot_end).all())
        self.assertTrue((r.used<=r.fleet).all())
        chosen=r[r.selected].set_index("instance")
        for group in [["26","25","fleet3","fleet4"],["27","25","capacity16","capacity20"]]:
            self.assertTrue(np.all(np.diff(chosen.loc[group].score)<=1e-8))
        self.assertTrue((chosen.loc[["capacity16","capacity20"]].max_transfer<=chosen.loc[["capacity16","capacity20"]].Q).all())
        self.assertIn("77",chosen.loc["25"].blockers)
        self.assertFalse(r[r.method=="initial"].empty)

    def test_access(self):
        self.assertNotEqual(F.resolve(),(F.parent/"optimization").resolve())
        validate(list(F.glob("refinement_*")))


if __name__=="__main__":
    unittest.main(verbosity=2)
