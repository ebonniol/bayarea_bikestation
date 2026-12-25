"""Publish the default precomputed comparison without re-solving."""
from pathlib import Path
import json
import duckdb
import pandas as pd
import numpy as np
from inventory_inputs import OUT

root=OUT/"optimization"
docs=OUT/"reports"
meta=json.loads((root/"run.json").read_text())
tables={}
meta["tables"]={}
for file in sorted(root.glob("optimization_*.parquet")):
    rel=duckdb.read_parquet(str(file))
    name=file.stem[13:]
    tables[name]=rel.df()
    meta["tables"][file.stem]=dict(rows=len(tables[name]),bytes=file.stat().st_size,
                                     fields=dict(zip(rel.columns,map(str,rel.types))))
(docs/"optimization_metadata.json").write_text(json.dumps(meta,indent=2))
instances=tables["instances"].rename(columns={"minutes":"duration_limit"})
stops=tables["route_stops"]
stations=tables["station_allocations"]
bench=tables["solver_benchmarks"]
df=tables["results"].merge(tables["evaluation"],validate="1:1",on="id").merge(instances,validate="m:1")
df["planning_loss"]=df.R+df["T"]
df["avoided"]=df.instance.map(df[df.policy=="initial"].set_index("instance").failures)-df.failures
df["reduction"]=df.avoided/(df.failures+df.avoided).replace(0,np.nan)
df["depot_change"]=-df.net_usage
df["joint_bound"]=df.instance.map(bench[bench.policy=="joint"].set_index("instance").bound)
df["above_bound"]=np.where(df.D.notna(),df.score-df.joint_bound,np.nan)
df["balance_error"]=df.station_end+df.depot_end-df.station_start-df.stock
df["gross_error"]=df.stock-df.S+df.depot_returns-df.depot_end
df["direct_min"]=np.maximum(0,df.station_deliveries-df.S)
df["direct_max"]=np.minimum(df.station_pickups,df.station_deliveries).where(df.D.notna())
# Min/max station-sourced deliveries under the fixed stop order, per vehicle.
for sid,g in stops.groupby("id"):
    bounds=[]
    for first in (True,False):
        total=0
        for _,path in g.groupby("vehicle"):
            origin=0
            for row in path.sort_values("seq").itertuples():
                if row.node in (0,-1):
                    continue
                taken=min(origin,row.delivery) if first else max(0,row.delivery-(row.arrival-origin))
                total+=taken
                origin+=row.pickup-taken
        bounds.append(total)
    df.loc[df.id==sid,["direct_min","direct_max"]]=[min(bounds),max(bounds)]
df["max_move"]=df.id.map((stations.final-stations.initial).abs().groupby(stations.id).max())
bench["max_allocated_move"]=bench.instance.map(df[df.policy=="allocation"].set_index("instance").max_move)
bench["Q"]=bench.instance.map(instances.set_index("instance").Q)
bench["exceeds_single_visit"]=bench.max_allocated_move>bench.Q
trade=df[df.D.notna()].copy()
trade["observed_nondominated"]=False
for _,g in trade.groupby(["city","date","model","fleet","Q","km","duration_limit","stock"]):
    # Compare only equal physical budgets, including the total-distance restriction.
    for _,h in g.groupby(g.budget.fillna(-1)):
        a=h[["planning_loss","D","S","H"]].to_numpy()
        trade.loc[h.index,"observed_nondominated"]=[not ((a<=v).all(1)&(a<v).any(1)).any() for v in a]
df=df.merge(trade[["id","observed_nondominated"]],how="left")
for name,frame in dict(model_comparison=df,solver_benchmarks=bench,tradeoffs=trade,
        vehicle_metrics=tables["routes"],depot_metrics=df[["id","station_start","station_end","station_pickups",
        "station_deliveries","stock","S","depot_returns","net_usage","depot_change","depot_end","direct_min","direct_max"]],
        validation=df[["id","validated","balance_error","gross_error","max_move","Q","status","score"]]).items():
    frame.to_csv(docs/("optimization_"+name+".csv"),index=False,float_format="%.9g")
payload={key:json.loads(frame.to_json(orient="records")) for key,frame in
         dict(results=df,stations=stations,stops=stops,solves=bench).items()}
template=Path(__file__).with_name("optimization_view.html").read_text(encoding="utf8")
(docs/"redistribution_optimization_dashboard.html").write_text(
    template.replace("__DATA__",json.dumps(payload,separators=(",",":")).replace("</","<\\/")),encoding="utf8")
