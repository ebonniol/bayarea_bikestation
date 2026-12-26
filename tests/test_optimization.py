"""Known synthetic optima plus published solution contracts."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import duckdb
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from optimization_model import solve,prices
from optimization_validation import check
from optimization_travel import matrix
from check_file_accessibility import validate


class Synthetic(unittest.TestCase):
    def setUp(self):
        self.cfg=json.loads((ROOT/"config/optimization.json").read_text())
        self.cfg.update(stock=0,Q=1,fleet=2,solver="highs")
        self.s=pd.DataFrame(dict(initial=[1,0],capacity=[1,1],station_name=["A","B"],
                                 latitude=[37,37.1],longitude=[-122,-122.1]),index=[1,2])
        self.c=pd.DataFrame(dict(station_id=[1,1,2,2],opening=[0,1,0,1],miss_rental=[0,10,10,0],
                                 miss_return=0,shortfall_rental=0,shortfall_return=0))
        self.travel={(i,j):(1,3) for i in [0,1,2] for j in [1,2,-1] if i!=j}
        self.coords={i:[0,0] for i in [0,-1,1,2]}
        self.q={1:0,2:1}
        self.a={(0,0,1):0,(0,1,2):1,(0,2,-1):0}

    def audit(self,arcs,q=None,obj=None):
        return check(self.s,self.c,self.cfg,self.travel,self.coords,q or self.q,arcs,obj)[0]

    def test_inventory(self):
        q,_,info=solve(self.s,self.c,self.cfg)
        self.assertEqual(q,self.q)
        self.assertAlmostEqual(info["objective"],.015)
        with self.assertRaises(ValueError):
            solve(self.s,self.c.iloc[:-1],self.cfg)

    def test_known_route(self):
        for fixed in [self.q,None]:
            q,a,v=solve(self.s,self.c,self.cfg,self.travel,fixed)
            r=self.audit(a,q,v["objective"])
            self.assertEqual((r["used"],r["minutes"],r["D"],r["S"]),(1,16,3,0))
            self.assertAlmostEqual(r["score"],.105)

    def test_different_joint(self):
        self.cfg["km"]=2
        q,a,v=solve(self.s,self.c,self.cfg,self.travel,self.q)
        self.assertEqual((q,a,v["status"]),(None,None,"infeasible"))
        q,a,v=solve(self.s,self.c,self.cfg,self.travel)
        self.assertEqual(q,{1:0,2:0})
        self.assertEqual(self.audit(a,q)["depot_end"],1)
        self.cfg["storage"]=0
        self.assertEqual(solve(self.s,self.c,self.cfg,self.travel)[1],{})

    def test_order(self):
        reverse={(0,0,2):1,(0,2,1):0,(0,1,-1):1}
        with self.assertRaises(ValueError):
            self.audit(reverse)
        self.cfg["stock"]=1
        self.assertEqual(self.audit(reverse)["S"],1)
        self.assertAlmostEqual(self.audit(reverse)["minutes"],16.8)
        self.assertEqual(self.audit(self.a)["S"],0)
        self.cfg["minutes"]=16.2
        with self.assertRaises(ValueError):
            self.audit(reverse)

    def test_invalid(self):
        bad=[{}, {(0,0,-1):0}, {(0,1,2):1,(0,2,1):0},
             {**self.a,(1,0,1):0,(1,1,-1):1}, {**self.a,(0,1,2):.5},
             {**self.a,(0,1,2):-1},{**self.a,(0,1,2):2}]
        for arcs in bad:
            with self.assertRaises(ValueError):
                self.audit(arcs)
        with self.assertRaises(ValueError):
            self.audit(self.a,obj=0)
        self.cfg["km"]=2
        with self.assertRaises(ValueError):
            self.audit(self.a)

    def test_shared(self):
        self.cfg.update(stock=1,Q=2)
        two={(0,0,1):1,(0,1,-1):2,(1,0,2):1,(1,2,-1):0}
        with self.assertRaises(ValueError):
            self.audit(two)
        self.cfg["stock"]=2
        self.assertEqual(self.audit(two)["depot_end"],2)

    def test_coefficients(self):
        for values in [dict.fromkeys("DRTHPS",0),dict.fromkeys("DRTHPS",-1)]:
            with self.assertRaises(ValueError):
                prices(dict(self.cfg,weights=values))
        self.cfg["references"]["D"]=0
        with self.assertRaises(ValueError):
            prices(self.cfg)

    def test_status(self):
        for x in [None,[1,0,0,1]]:
            r=SimpleNamespace(status=1,message="Time limit",mip_dual_bound=0,mip_gap=1,x=x)
            with patch("optimization_model.milp",return_value=r):
                q,_,info=solve(self.s,self.c,self.cfg)
                self.assertEqual(q,self.q if x else None)
                self.assertFalse(info["proven"])

    def test_matrix(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            d,coords,key=matrix(self.s,self.c,self.cfg,root)
            self.assertEqual(d,matrix(self.s,self.c,self.cfg,root)[0])
            self.assertEqual(d[1,2],d[2,1])
            self.assertTrue(all(d[i,i]==(0,0) for i in coords))
            obj=json.loads((root/(key+".json")).read_text())
            f=root/"supply.json"
            self.cfg.update(distance="road",road_file=str(f))
            for row in obj["pairs"]:
                if row[:2]==[1,2]:
                    row[2:]=[None,None]
            f.write_text(json.dumps(obj))
            road=matrix(self.s,self.c,self.cfg,root)[0]
            self.assertNotIn((1,2),road)
            self.assertIn((2,1),road)
            obj["pairs"].pop()
            f.write_text(json.dumps(obj))
            with self.assertRaises(ValueError):
                matrix(self.s,self.c,self.cfg,root)

    def test_cross_solver(self):
        try:
            import gurobipy as gp
        except ImportError as exc:
            self.skipTest(f"Optional Gurobi import unavailable: {exc}")
        # Check licensing separately so solver and comparison errors still fail.
        with gp.Env(empty=True) as env:
            env.setParam("OutputFlag", 0)
            try:
                env.start()
            except gp.GurobiError as exc:
                if exc.errno != gp.GRB.Error.NO_LICENSE:
                    raise
                self.skipTest(f"Optional Gurobi unavailable ({exc.errno}): {exc}")
        q,_,info=solve(self.s,self.c,dict(self.cfg,solver="gurobi"),self.travel)
        self.assertEqual(q,self.q)
        self.assertAlmostEqual(info["objective"],.105)


class Published(unittest.TestCase):
    def test_outputs(self):
        root=ROOT/"outputs/optimization"
        db=duckdb.connect()
        for p in root.glob("*.parquet"):
            db.read_parquet(str(p)).create_view(p.stem[13:])
        for sql in [
            "select count(*)=140 and bool_and(day='2015-07-08') from exclusions",
            "select bool_and(validated and station_start-station_end+net_usage=0) from results",
            "select countif(not feasible)>0 and count(*)=count(distinct(id,station_id)) from station_allocations",
            "select count(*)=count(distinct id) and count(*)=(select count(*) from results) from evaluation",
            "select count(*)=0 from solver_benchmarks join results using(id) where not incumbent",
            "select bool_and(departure between 0 and Q and arrival between 0 and Q) from route_stops join results using(id) join instances using(instance)"
        ]:
            self.assertTrue(db.sql(sql).fetchone()[0],sql)
        validate(list(root.glob("optimization_*")))


if __name__=="__main__":
    unittest.main(verbosity=2)
