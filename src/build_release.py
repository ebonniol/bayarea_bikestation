'''Build only from frozen outputs. Run from the repository root.'''
import argparse
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.backend.data import DEFAULT, SNAP, catalog
from economic_model import CFG
from economic_runs import sibling

TABLES = {
    "inventory_refinement/optimization_stations":
        "station_id,station_name,city,day,model,scenario,eligible,latitude,longitude,initial,capacity",
    "inventory_refinement/optimization_inventory_candidates":
        "station_id,city,day,model,scenario,opening,miss_rental,miss_return,rate_rental,rate_return",
    "optimization/optimization_instances": "instance,matrix",
    "optimization_refinement/refinement_economic_handoff":
        "id,selected,travel_source,profile,Q,fleet,stock,city,date,model,routed",
    "optimization_refinement/refinement_route_stops": "id,vehicle,seq,node,pickup,delivery",
    "forecasts/actuals": "station_id,stamp,departures,arrivals",
    **{"handoff/"+m: "station_id,city,stamp,predicted_departures,predicted_arrivals"
       for m in ("hurdle","poisson_history")},
}
MODULES = ("economic_model economic_planner economic_runs inventory_inputs inventory_engine "
           "optimization_model optimization_validation refine_search").split()


def build(dst, api_origin=""):
    if api_origin:
        url = urlsplit(api_origin)
        if url.scheme != "https" or not url.hostname or url.username or api_origin != "https://"+url.netloc:
            raise ValueError("Expected a bare HTTPS API origin")
    if dst.exists() and any(dst.iterdir()):
        raise ValueError("Use a fresh release name to avoid stale files")
    manifest = {}

    def put(name, content=None):
        source = ROOT/name
        path = dst/name
        with sibling(path) as tmp:
            tmp.write_bytes(source.read_bytes() if content is None else content)
        record(path)

    def record(path):
        manifest[path.relative_to(dst).as_posix()] = dict(
            bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())

    for name in MODULES:
        put(f"src/{name}.py")
    for name in ("economic_optimization", "optimization"):
        put(f"config/{name}.json")
    for name in ("contract.py", "data.py", "production.py", "job.py", "example.json"):
        put("app/backend/"+name)
    for name in ("app.js", "views.js", "style.css", "vendor/leaflet.css",
                 "vendor/leaflet.js", "vendor/LICENSE"):
        put("app/frontend/"+name)
    for name in ("Dockerfile", "requirements.txt", "render.yaml"):
        put(name, (ROOT/"deploy"/name).read_bytes())
    example = json.loads(SNAP.read_bytes())
    if example["params"] != DEFAULT:
        raise ValueError("Example differs from defaults")
    payload = dict(defaults=DEFAULT, options=catalog(), result=example["result"], api=api_origin)
    put("app/frontend/demo.json", json.dumps(payload, allow_nan=False).encode())
    html = (ROOT/"app/frontend/index.html").read_text(encoding="utf-8-sig")
    put("app/frontend/index.html", html.replace("<body>",'<body data-release="true">').encode())
    with duckdb.connect() as db:
        for name, cols in TABLES.items():
            path = Path("outputs")/(name+".parquet")
            table = db.read_parquet(str(ROOT/path))
            if name.startswith("inventory_refinement/"):
                table = table.filter("scenario='baseline'")
            if name.startswith(("handoff/", "forecasts/")):
                table = table.filter("stamp >= '2015-07-01' AND stamp < '2015-09-01'")
            with sibling(dst/path) as tmp:
                table.project(cols).write_parquet(str(tmp), compression="zstd")
            record(dst/path)
        matrices = dict(db.read_parquet(str(dst/"outputs/optimization/optimization_instances.parquet")).fetchall())
        for key in CFG["road_keys"].values():
            put(f"outputs/optimization_refinement/road_{key}.json")
            put(f"outputs/optimization/matrices/{matrices[key]}.json")
    put("manifest.json", json.dumps(manifest,indent=2,sort_keys=True).encode())
    print(dst.name, len(manifest), "files", sum(v["bytes"] for v in manifest.values()), "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("release", nargs="?", default="bay-shift")
    parser.add_argument("--api-origin", default="")
    args = parser.parse_args()
    if not args.release.replace("-", "").isalnum():
        parser.error("Use letters, numbers and hyphens only")
    build(ROOT/"dist"/args.release, args.api_origin)
