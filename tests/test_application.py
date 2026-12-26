import unittest
from fastapi.testclient import TestClient
from app.backend.main import api, DEFAULT, solve


class Application(unittest.TestCase):
    client = TestClient(api)

    def request(self, **changes):
        return self.client.post("/api/plan",json=dict(DEFAULT,**changes))

    def test_validation(self):
        self.assertEqual(len(self.client.get("/api/catalog").json()["options"]),610)
        for changes in [dict(date="2015-07-08"),dict(buffer=5),dict(Q=0),dict(stock=41),
                        dict(min_fleet=3,max_fleet=2),dict(rates={}),dict(mode="fake")]:
            self.assertEqual(self.request(**changes).status_code,422)

    def test_plan(self):
        solve.cache_clear()
        initial = self.request().json()
        self.assertEqual(initial["source"],"Precomputed")
        for buffer in [15,10]:
            data=self.request(buffer=buffer).json()
            self.assertEqual(data["source"],"Recalculated")
            self.assertEqual(self.request(buffer=buffer).json()["source"],"Cached")
            r=data["result"]
            b=r["physical_and_costs"]
            print(buffer,r["runtime"],b["minutes"],r["total"])
            self.assertTrue(all(x["minutes"]<=150-buffer+1e-6 for x in r["routes"]))
            self.assertEqual(b["station_start"]+6,b["station_end"]+b["depot_end"])
            self.assertAlmostEqual(r["total"],b["operator"]+b["service"]+b["depot_penalty"])
            self.assertAlmostEqual(sum(s["after"][0] for s in r["stations"]),b["R"])
            for s in r["stations"]:
                self.assertEqual(len(s["hours"]),24)
                stock=s["end"]
                for d,a,od,oa,before,after in s["hours"]:
                    self.assertAlmostEqual(min(s["capacity"],max(0,stock-d)+a),after,delta=.00003)
                    stock=after

    def test_other_model(self):
        r=self.request(city="Palo Alto",model="poisson_history",travel="geodesic",max_fleet=0).json()["result"]
        self.assertEqual(r["total"],r["baseline"])
