"""Summary tables, application examples and offline dashboard from frozen records."""
import json
import importlib
from pathlib import Path
import pandas as pd
import numpy as np
import duckdb
from economic_model import CFG,F,OUT,COMPONENTS
from check_file_accessibility import validate
publish=importlib.import_module("07_run_economic_optimization").publish
docs=OUT/"reports"


def read(name):
    with duckdb.connect() as db:
        return db.read_parquet(str(F/f"economic_{name}.parquet")).df()


def render():
    f=read("fleet_comparison")
    i=read("instances")
    e=read("independent_evaluation")
    b=read("break_even")
    raw=read("candidate_solutions")
    sol=read("solver_benchmarks")
    s=f[f.chosen].merge(i[["case","city","date","model","Q","stock","travel","fleet_separated","certified",
                         "competing","rates","runtime"]],on="case")
    prior=f.groupby("case").prior.min()
    s["portfolio_min"]=s.case.map(prior)
    s["reoptimization_gain"]=s.portfolio_min-s.total
    s["evaluation_benefit"]=s.id.map(e.set_index("id").benefit)
    s["evaluation_total"]=s.id.map(e.set_index("id").total)
    s["failures"]=s.R+s["T"]
    cap=s[s.case.isin(["capacity5","central","capacity16","capacity20","premium"])].copy()
    cap["daily_premium_headroom"]=float(s[s.case=="central"].total.iloc[0])-cap.total
    cap.loc[cap.case=="premium","daily_premium_headroom"]=float("nan")
    outputs=dict(fleet_comparison=f,capacity_comparison=cap,
        cost_breakdown=f[["case","fleet","id","chosen",*COMPONENTS,"operator","service","total","benefit"]],
        sensitivity=s,break_even=b,independent_evaluation=e,solver_benchmarks=sol,common_fleet=read("common_fleet"))
    # Changing only a fleet constant preserves every within-size objective and bound.
    sweep=[]
    for name,g in f.groupby("case"):
        g=g.sort_values("fleet")
        for fee in CFG["daily_fee_grid"]:
            if not np.isfinite(fee) or fee<0:
                raise ValueError("invalid fee")
            cost=g.variable+g.fleet*fee
            bound=g.lower-g.availability+g.fleet*fee
            j=cost.idxmin()
            rivals=g.loc[(bound<cost[j]-1e-5)&(g.index!=j),"fleet"].tolist()
            sweep.append(dict(case=name,fee=fee,preferred=g.loc[j,"fleet"],used=g.loc[j,"used"],
                         plan=g.loc[j,"id"],total=cost[j],lower=bound.min(),competing=json.dumps(rivals),
                         separated=not rivals,certified=bound.min()>=cost[j]-1e-5))
    outputs["availability_sweep"]=pd.DataFrame(sweep)
    paths=[]
    for name,frame in outputs.items():
        path=docs/f"economic_{name}.csv"
        publish(path,frame)
        paths.append(path)
    meta=json.loads((F/"run.json").read_text())
    meta["solver_seconds_unique"]=sol[sol.solve_id.notna()].drop_duplicates("solve_id").seconds.sum()
    meta["config"]["daily_fee_grid"]=CFG["daily_fee_grid"]
    meta["source"]="Phase 5.1 planning curves and separate evaluation draws, Phase 6.1 OSRM car matrices"
    paths.append(docs/"economic_optimization_metadata.json")
    publish(paths[-1],json.dumps(meta,indent=2))
    template=Path(__file__).with_name("economic_view.html")
    if template.exists():
        tables=dict(fleet=f,summary=s,evaluation=e,breakEven=b,stations=read("station_allocations"),stops=read("route_stops"),fees=outputs["availability_sweep"])
        payload={k:json.loads(v.to_json(orient="records")) for k,v in tables.items()}
        paths.append(docs/"economic_optimization_dashboard.html")
        publish(paths[-1],template.read_text(encoding="utf8").replace("__DATA__",json.dumps(payload,separators=(",",":")).replace("</","<\\/")))
    validate(paths)


if __name__=="__main__":
    render()
