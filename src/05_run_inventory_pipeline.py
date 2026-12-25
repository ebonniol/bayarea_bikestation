"""Phase 5 CLI. Historical runs reuse both frozen reference exports."""
import argparse
from datetime import datetime
import importlib.metadata
import json
import platform
import shutil
import sys
import tempfile
from time import perf_counter
from uuid import uuid4

from inventory_inputs import ROOT, OUT, MODELS, hashes, load, pd, duckdb, Path
from inventory_scenarios import validate_config
from inventory_pipeline import Tables,run_batches
from check_file_accessibility import validate


def parse():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--mode",choices=["historical","smoke","selected"],default="historical")
    cli.add_argument("--smoke",action="store_true")
    cli.add_argument("--model",action="append",choices=MODELS)
    cli.add_argument("--city",action="append")
    cli.add_argument("--station",action="append",type=int)
    cli.add_argument("--start")
    cli.add_argument("--end")
    cli.add_argument("--date")
    cli.add_argument("--simulations",type=int)
    cli.add_argument("--seed",type=int)
    cli.add_argument("--config",type=Path,default=ROOT/"config/inventory.json")
    cli.add_argument("--output",type=Path)
    args=cli.parse_args()
    if args.smoke:
        args.mode="smoke"
    if args.mode=="historical" and any([args.model,args.city,args.station,args.start,args.end,args.date,
            args.simulations is not None,args.seed is not None,args.config.resolve()!=ROOT/"config/inventory.json"]):
        args.mode="selected"
    if args.model and len(args.model)!=len(set(args.model)):
        cli.error("duplicate model")
    if args.date and (args.start or args.end):
        cli.error("use --date or a range")
    if args.output:
        root=args.output.resolve()
        if root in [ROOT,OUT] or any(p in root.parents or p==root for p in
            [OUT/sub for sub in ("processed","models","reports","forecasts","handoff","inventory","smoke","alternate_cutoffs")]):
            cli.error("choose a dedicated run directory outside primary output directories")
    else:
        root=OUT if args.mode=="historical" else OUT/("inventory_"+args.mode)
    return args,root


def subset(d,args):
    if args.mode=="historical":
        return d
    if args.date:
        chosen=d[d.day==pd.Timestamp(args.date)]
    elif args.start or args.end:
        chosen=d[d.day.between(args.start or d.day.min(),args.end or d.day.max())]
    else:
        chosen=d[d.day.isin(pd.to_datetime(["2015-07-01","2015-07-04"]))] if args.mode=="smoke" else d[d.day=="2015-07-01"]
    for field,items in [("station_id",args.station),("city",args.city)]:
        if items:
            if not set(items)<=set(chosen[field]):
                raise ValueError(f"unknown or mismatched {field}")
            chosen=chosen[chosen[field].isin(items)]
    if not len(chosen):
        raise ValueError("empty selection")
    return chosen


def main():
    start=perf_counter()
    args,root=parse()
    cfg=json.loads(args.config.read_text(encoding="utf8"))
    if args.simulations is not None:
        cfg["simulations"]=args.simulations
    if args.seed is not None:
        cfg["seed"]=args.seed
    folder=root/"inventory"
    report=root/"reports"
    for p in [folder,report]:
        p.mkdir(parents=True,exist_ok=True)
    before=hashes()
    inputs=load()
    daily=inputs[0]
    validate_config(cfg,daily)
    selected=subset(daily,args)
    examples=pd.DatetimeIndex(selected.loc[selected.eligible & (selected.period=="test"),"day"].unique())[:2]
    print(args.mode,len(selected),"station-days",cfg["simulations"],"draws",flush=True)
    with tempfile.TemporaryDirectory(dir=root) as temp:
        with duckdb.connect(str(Path(temp)/"inventory.duckdb"),config={"threads":4,"memory_limit":"3GB"}) as db:
            store=Tables(db,folder)
            dates=run_batches(store,inputs,args,cfg,selected,examples)
            store.publish()
            schema=store.schema
    before_reports=perf_counter()-start
    meta=dict(mode=args.mode,models=args.model or MODELS,configuration=cfg,input_sha256=before,
        command="python src/05_run_inventory_pipeline.py "+" ".join(sys.argv[1:]),
        python=platform.python_version(),packages={p:importlib.metadata.version(p) for p in
              ["duckdb","pandas","numpy","numba","plotly"]},tables=schema,
        library=[str(v.date()) for v in dates],tied_endpoints=inputs[-1],
        coverage=selected.groupby(["period","reason"]).size().rename("count").reset_index().to_dict("records"),
        simulation_seconds=before_reports)
    print(f"Simulation tables saved after {before_reports:.2f}s",flush=True)
    from inventory_report import reports
    with tempfile.TemporaryDirectory(dir=root) as temp:
        docs=Path(temp)
        reports(folder,docs,meta)
        meta["elapsed_before_validation_s"]=perf_counter()-start
        (docs/"inventory_run_metadata.json").write_text(json.dumps(meta,indent=2),encoding="utf8")
        published=[]
        for src in docs.iterdir():
            dest=report/src.name
            sibling=dest.with_name(uuid4().hex+".tmp")
            try:
                shutil.copyfile(src,sibling)
                sibling.replace(dest)
            finally:
                sibling.unlink(missing_ok=True)
            published.append(dest)
    if before!=hashes():
        raise ValueError("input changed")
    validate(published+[folder/(n+suffix) for n in schema for suffix in [".parquet","_preview.csv"]])
    print(f"Finished in {perf_counter()-start:.2f}s")


if __name__=="__main__":
    main()
