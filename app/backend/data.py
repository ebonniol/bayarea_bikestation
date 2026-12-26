"""Read frozen forecasts and append observed comparisons only after planning."""
import sys
import json
from pathlib import Path
import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from economic_planner import plan
from economic_model import CFG, OUT, inputs
from economic_runs import sibling
from inventory_engine import simulate

SNAP = Path(__file__).with_name("example.json")
DEFAULT = dict(city="San Francisco", date="2015-08-25", model="hurdle", travel="road",
               mode="fast", min_fleet=0, max_fleet=4, Q=12, stock=6, buffer=0,
               service_target=.95, rates=CFG["central"])


def catalog():
    with duckdb.connect() as db:
        db.read_parquet(str(OUT/"inventory_refinement/optimization_stations.parquet")).create_view("stations")
        return db.execute("""select city, model, strftime(day,'%Y-%m-%d') from stations
            where scenario='baseline' group by city, model, day
            having bool_and(eligible) and count(*)=count(initial)
            order by 1,2,3""").fetchall()


def calculate(params):
    result = plan(**params)
    city, day, model = (params[k] for k in ("city","date","model"))
    stations, curves, _, coords, _ = inputs(city,day,model,params["travel"],params["service_target"])
    with duckdb.connect() as db:
        db.read_parquet(str(OUT/"handoff"/(model+".parquet"))).create_view("forecast")
        db.read_parquet(str(OUT/"forecasts/actuals.parquet")).create_view("actual")
        rows = db.execute("""select station_id, hour(stamp), predicted_departures,
            predicted_arrivals, departures, arrivals from forecast join actual using(station_id,stamp)
            where city=? and cast(stamp as date)=? order by station_id, stamp""",[city,day]).fetchall()
    if [r[:2] for r in rows] != [(i,h) for i in stations.index for h in range(24)]:
        raise ValueError("Incomplete station hours")
    hourly = np.array(rows)[:,2:].reshape(len(stations),24,4)
    opening = stations.initial.to_numpy(dtype=int)
    final = opening + [result["changes"][str(i)] for i in stations.index]
    capacity = np.repeat(stations.capacity.to_numpy()[:,None],24,axis=1)
    _, paths = simulate(hourly[:,None,:,:2],capacity,np.column_stack([opening,final]),"departures")
    curves = curves.set_index(["station_id","opening"])
    points = []
    for j,(i,s) in enumerate(stations.iterrows()):
        def loss(q):
            r = curves.loc[(i,q)]
            return [float(r.miss_rental),float(r.miss_return)]
        points.append(dict(id=i,name=s.station_name,xy=coords[i],capacity=int(s.capacity),
                           start=int(opening[j]),end=int(final[j]),before=loss(opening[j]),
                           after=loss(final[j]),hours=np.column_stack(
                               [hourly[j],paths[j,0,0,:,1],paths[j,1,0,:,1]]).round(5).tolist()))
    return dict(result,stations=points,depot=coords[0])


if __name__ == "__main__":
    with sibling(SNAP) as tmp:
        tmp.write_text(json.dumps(dict(params=DEFAULT,result=calculate(DEFAULT)),allow_nan=False),encoding="utf8")
