"""Phase 6.1 summaries and standalone, precomputed dashboard."""
from pathlib import Path
import json
import duckdb
import pandas as pd
import numpy as np
from inventory_inputs import OUT

F=OUT/"optimization_refinement"
docs=OUT/"reports"
meta=json.loads((F/"run.json").read_text())
def read(name):
    return duckdb.read_parquet(str(F/("refinement_"+name+".parquet"))).df()


def csv(name,frame):
    frame.to_csv(docs/("optimization_"+name+".csv"),index=False,float_format="%.9g")


e=read("economic_handoff")
s=e[e.selected].set_index("instance",drop=False)
p=read("solver_progress")
history=read("selection_history")
stops=read("route_stops")
alloc=read("station_allocations")
display=["instance","city","date","model","profile","travel_source","id","method","reused_from",
         "fleet","Q","stock","used","idle","R","T","H","D","S","minutes","depot_returns",
         "planning_loss","score","bound","gap","failures","avoided","status","seconds"]
summary=s[display].copy()
summary["baseline_score"]=e[e.method=="initial"].set_index("instance").score
summary["greedy_score"]=e[e.method=="greedy"].set_index("instance").score
summary["best_solver"]=e[e.method.str.endswith("_joint")].groupby("instance").score.min()
summary["gap_target"]=history.groupby("instance",sort=False).tail(1).set_index("instance").target
summary["target_met"]=(summary.gap<=summary.gap_target+1e-8).astype("boolean")
summary.loc[summary.gap.isna(),"target_met"]=None
summary["original_sequential"]=p[p.policy=="sequential"].groupby("instance").status.first()
summary["fixed_plan_exists"]=summary.index.isin(e[e.method.str.endswith(("sequential","witness"))].instance)
summary["max_transfer"]=s.max_transfer
summary["blockers"]=s.blockers
from scipy.sparse.csgraph import minimum_spanning_tree
from refine_exact import case
_,_,_,_,distance,_,_=case(21)
nodes=[0]+alloc.loc[(alloc.id=="21-allocation")&(alloc.initial!=alloc.final),"station_id"].tolist()
mst=minimum_spanning_tree([[distance[i,j][0] for i in nodes] for j in nodes]).sum()
assert mst>4
summary["diagnostic"]=np.select([s.blockers!="",summary.fixed_plan_exists,summary.index=="21"],
    ["single visit capacity","validated fixed plan","combined budget below spanning tree lower bound"],
    "unresolved")
csv("best_solution_comparison",summary)
csv("capacity_sensitivity",summary.loc[["27","25","capacity16","capacity20"]])
csv("fleet_sensitivity",summary.loc[["26","25","fleet3","fleet4"]])
csv("heuristic_comparison",e.loc[e.method.isin(["greedy","fast","standard_local","thorough_local","extended_local"]),display])
csv("refinement_evaluation",e[display+["selected","rental_rate","return_rate","miss_rental","miss_return"]])
progress=p.merge(history[["instance","mode","selected_id","score","bound","gap","target","reached","seconds"]],
                 on=["instance","mode"],suffixes=("","_system"),how="left")
for col in ["D","S","planning_loss","failures","minutes"]:
    progress["solver_"+col]=progress.candidate_id.map(e.set_index("id")[col])
    progress["system_"+col]=progress.selected_id.map(e.set_index("id")[col])
progress.loc[progress["mode"]=="archive","seconds_system"]=progress.loc[progress["mode"]=="archive"].groupby("instance").seconds.transform("sum")
csv("solver_time_comparison",progress)
def sequence(sid):
    return "|".join(str(int(i)) for i in stops[stops.id==sid].node)
roads=[]
snaps=[]
for label in meta["config"]["roads"]:
    index=label.split("_")[1]
    a,b=s.loc[index],s.loc[label]
    source=json.loads((F/(label+".json")).read_text())
    for i,v in source["snaps"].items():
        snaps.append(dict(city=a.city,node=i,latitude=v["original"][0],longitude=v["original"][1],
            snapped_lat=v["snapped"][0],snapped_lon=v["snapped"][1],metres=v["metres"],review=v["review"]))
    pairs={(i,j):(km,t) for i,j,km,t in source["pairs"]}
    record=dict(city=a.city,source=source["source"],retrieved=source["retrieved"],version=source["version"],
        pairs=len(pairs),unreachable=sum(km is None for km,t in pairs.values()),
        asymmetric=sum(v!=pairs[j,i] for (i,j),v in pairs.items()),geo_id=a.id,road_id=b.id,
        geo_sequence=sequence(a.id),road_sequence=sequence(b.id),same_order=sequence(a.id)==sequence(b.id),
        geo_fixed=summary.loc[index,"diagnostic"],road_fixed=summary.loc[label,"diagnostic"])
    for col in ["D","minutes","S","failures","score"]:
        record["geo_"+col]=a[col]
        record["road_"+col]=b[col]
        record["change_"+col]=b[col]-a[col]
    roads.append(record)
csv("road_comparison",pd.DataFrame(roads))
csv("refinement_snaps",pd.DataFrame(snaps))
meta["solver_seconds_new"]=p.loc[p["mode"]!="archive","seconds"].sum()
meta["road_attribution"]="OpenStreetMap contributors / FOSSGIS OSRM car"
(docs/"optimization_refinement_metadata.json").write_text(json.dumps(meta,indent=2))
schema=["# Refinement tables","All files use the refinement_ prefix under outputs/optimization_refinement. See [field definitions](optimization_economic_handoff.md)."]
for name,table in meta["tables"].items():
    schema.extend([f"\n## {name} · {table['rows']:,} rows\n","|Column|Parquet type|","|---|---|",
                   *[f"|{k}|{v}|" for k,v in table["fields"].items()]])
(docs/"optimization_economic_schema.md").write_text("\n".join(schema),encoding="utf8")
ids=set(s.id)
compact=e[e.selected | ~e.method.str.startswith("reuse")]
payload={k:json.loads(v.to_json(orient="records")) for k,v in dict(
    best=summary,plans=compact[display+["selected"]],history=history,progress=progress,
    stops=stops[stops.id.isin(ids)],stations=alloc[alloc.id.isin(ids)],roads=pd.DataFrame(roads)).items()}
template=Path(__file__).with_name("refine_dashboard.html")
if template.exists():
    (docs/"optimization_refinement_dashboard.html").write_text(template.read_text(encoding="utf8").replace(
        "__PAYLOAD__",json.dumps(payload,separators=(",",":")).replace("</","<\\/")),encoding="utf8")
