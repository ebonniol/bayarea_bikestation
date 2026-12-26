"""Read-only output checks. Default scope includes local Phase 1–5 deliverables."""
import argparse
import ast
import json
import os
from pathlib import Path
import subprocess
import sys
from html.parser import HTMLParser

import duckdb

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
TABLES = {
    "hourly_station_status": 1208880, "station_hour": 1208880,
    "hourly_trip_flows": 397595, "stations_clean": 70,
    "trips_clean": 669959, "weather_clean": 3665,
}
REPORTS = """data_audit.md station_network_map.html data_cleaning_report.md
data_dictionary.md eda_dashboard.html exploratory_data_analysis.md
station_demand_map.html station_inventory_map.html origin_destination_map.html
forecasting_dashboard.html forecasting_report.md forecast_schema.md model_metadata.json
feature_registry.csv model_comparison.csv model_ranking.csv forecast_training.csv
forecast_ablation.csv forecast_folds.csv forecast_cities.csv forecast_stations.csv
forecast_groups.csv forecast_sensitivity.csv forecast_uncertainty.csv forecast_zeros.csv
forecast_importance.csv forecast_dependence.csv forecast_operations.csv
forecast_operational_readiness.md""".split()
REPORTS += """inventory_simulation_dashboard.html inventory_simulation_report.md
inventory_simulation_dictionary.md inventory_scenario_config.md inventory_run_metadata.json
redistribution_example.csv""".split()
REPORTS += ["inventory_"+name+".csv" for name in
            "accounting city_metrics convergence coverage date_metrics draws model_comparison redistribution scenario_comparison scenario_coverage station_metrics thresholds".split()]
INVENTORY = """accounting city_inventory_balance convergence deterministic_inventory
draw_diagnostics example_paths inventory_inputs inventory_targets inventory_validation
opening_audit opening_inventory_candidates residual_dates scenario_coverage
stochastic_inventory_summary transit_proxy""".split()


def inventory():
    for name in ("README.md", "phase10_review.zip", "dist/bay-shift.zip",
                 "outputs/reports/final_validation_report.md", "src/build_release.py",
                 "app/backend/production.py", "app/backend/job.py", "app/backend/contract.py",
                 "deploy/requirements.txt", "deploy/Dockerfile", "deploy/render.yaml",
                 "tests/check_guards.py", "tests/check_public_files.py", "tests/check_release.py"):
        yield ROOT / name
    for name in ("technical_report", "mathematical_formulation", "reproducibility",
                 "deployment_guide", "limitations_and_future_work"):
        yield ROOT / "docs" / (name+".md")
    for name in ("README.md", "architecture.svg", "workflow.svg", "fleet.svg",
                 "desktop.png", "mobile.png", "service.png", "routes.png", "inventory.png"):
        yield ROOT / "portfolio" / name
    release = ROOT / "dist/bay-shift"
    yield release / "manifest.json"
    for item in json.loads((release / "manifest.json").read_bytes()):
        yield release / item
    yield ROOT / "phase9_1_review.zip"
    for name in ("ux_report.md", "user_guide.md", "validation_report.md", "desktop.png", "mobile.png"):
        yield OUT / "reports" / ("phase9_1_" + name)
    yield ROOT / "phase9_review.zip"
    yield ROOT / "app/frontend/views.js"
    yield ROOT / "tests/check_application.py"
    for name in ("ux_report.md", "user_guide.md", "validation_report.md", "desktop.png", "mobile.png"):
        yield OUT / "reports" / ("phase9_" + name)
    yield ROOT / "phase8_review.zip"
    for name in ("report.md", "architecture.md", "limitations.md", "validation_report.md",
                 "desktop.png", "mobile.png"):
        yield OUT / "reports" / ("application_" + name)
    for name in ("backend/example.json","backend/data.py","backend/main.py","frontend/index.html",
                 "frontend/style.css","frontend/app.js","frontend/vendor/leaflet.js",
                 "frontend/vendor/leaflet.css","frontend/vendor/LICENSE"):
        yield ROOT / "app" / name
    yield ROOT / "config/economic_optimization.json"
    for table in ("instances","candidate_solutions","selected_solutions","fleet_comparison","solver_benchmarks",
                  "station_allocations","routes","route_stops","independent_evaluation","break_even","common_fleet"):
        for suffix in (".parquet","_preview.csv"):
            yield OUT / "economic_optimization" / ("economic_"+table+suffix)
    for name in ("optimization_report.md","math_formulation.md","assumptions.md","parameter_dictionary.md",
                 "application_handoff.md","optimization_metadata.json","optimization_dashboard.html",
                 "execution_summary.md","cost_breakdown.csv","capacity_comparison.csv","fleet_comparison.csv",
                 "sensitivity.csv","break_even.csv","independent_evaluation.csv","solver_benchmarks.csv","common_fleet.csv",
                 "availability_sweep.csv"):
        yield OUT / "reports" / ("economic_"+name)
    yield ROOT / "config/optimization_refinement.json"
    for table in ("instances","solver_progress","station_allocations","routes","route_stops",
                  "selection_history","economic_handoff","selected_solutions"):
        for suffix in (".parquet","_preview.csv"):
            yield OUT / "optimization_refinement" / ("refinement_"+table+suffix)
    for name in ("solver_time_comparison.csv","heuristic_comparison.csv","best_solution_comparison.csv",
                 "capacity_sensitivity.csv","fleet_sensitivity.csv","road_comparison.csv","refinement_snaps.csv",
                 "refinement_evaluation.csv","refinement_report.md","economic_handoff.md","economic_schema.md",
                 "refinement_dashboard.html","refinement_metadata.json"):
        yield OUT / "reports" / ("optimization_"+name)
    yield ROOT / "config/optimization.json"
    for table in ("instances","results","station_allocations","routes","route_stops","solver_benchmarks",
                  "evaluation","exclusions"):
        for suffix in (".parquet","_preview.csv"):
            yield OUT / "optimization" / ("optimization_"+table+suffix)
    for name in ("model_comparison.csv","tradeoffs.csv","vehicle_metrics.csv","depot_metrics.csv",
                 "solver_benchmarks.csv","validation.csv","metadata.json"):
        yield OUT / "reports" / ("optimization_"+name)
    for name in ("optimization_report.md","math_formulation.md","optimization_dictionary.md",
                 "assumptions.md","optimization_dashboard.html"):
        yield OUT / "reports" / ("redistribution_"+name)
    yield ROOT / "config/inventory.json"
    yield ROOT / "config/inventory_refinement.json"
    for table in ("optimization_inventory_candidates", "optimization_stations", "optimization_evaluation",
                  "optimization_city_balance", "simulation_stability", "scenario_draws", "service_sets", "original_comparison"):
        for suffix in (".parquet", "_preview.csv"):
            yield OUT / "inventory_refinement" / (table+suffix)
    for name in ("refinement_report.md", "optimization_handoff.md", "optimization_schema.md",
                 "refinement_metadata.json", "optimization_readiness.html", "convergence_refinement.csv",
                 "target_stability.csv", "independent_evaluation.csv", "service_threshold_comparison.csv"):
        yield OUT / "reports" / ("inventory_"+name)
    for name in INVENTORY:
        for suffix in (".parquet","_preview.csv"):
            yield OUT / "inventory" / (name+suffix)
    for name in ("hurdle","poisson_history","hourly_errors","station_days"):
        yield OUT / "handoff" / (name + ".parquet")
    for name in ("validation","test","uncertainty","actuals","operational_example",
                 "latent_examples","block_draw","planning_example"):
        yield OUT / "forecasts" / (name + ".parquet")
    yield from (OUT / "reports" / name for name in REPORTS)
    yield from (OUT / "processed" / (name + ".parquet") for name in TABLES)
    yield OUT / "processed/station_weather_crosswalk.csv"
    for folder in (OUT, ROOT / "src", ROOT / "tests", ROOT / "notebooks"):
        for path in folder.rglob("*"):
            if "__pycache__" not in path.parts and path.name != ".gitkeep" and path.is_file():
                yield path
    yield from ROOT.glob("*.md")


def inheritance(paths):
    """Catch sandbox-only files even when their creator can read them."""
    if os.name != "nt":
        return set()
    command = """
    $ErrorActionPreference='Stop'
    $paths=ConvertFrom-Json -InputObject ([Console]::In.ReadToEnd())
    for ($i=0; $i -lt $paths.Count; $i++) {
        $acl=Get-Acl -LiteralPath $paths[$i]
        if ($acl.AreAccessRulesProtected -or !($acl.Access.IsInherited -contains $true)) {
            Write-Output $i
        }
    }"""
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
        input=json.dumps([str(p) for p in paths]), capture_output=True, text=True
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return {paths[int(i)] for i in result.stdout.split()}


def inspect(path, db, preview):
    ext = path.suffix.lower()
    with path.open("rb") as stream:
        prefix = stream.read(2)
        if not prefix:
            raise ValueError("empty file")
    if ext == ".zip":
        import zipfile
        with zipfile.ZipFile(path) as archive:
            if archive.testzip() or not archive.namelist():
                raise ValueError("invalid archive")
        return "verified archive"
    if ext == ".png":
        import struct
        with path.open("rb") as stream:
            if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                raise ValueError("invalid PNG")
            stream.read(8)
            return "PNG %dx%d" % struct.unpack(">II", stream.read(8))
    if ext in (".parquet", ".csv"):
        parquet = ext == ".parquet"
        rel = (db.read_parquet(str(path)) if parquet else
               db.read_csv(str(path), header=True, sample_size=2048))
        schema = list(zip(rel.columns, map(str, rel.types)))
        sample = rel.limit(3).fetchall()
        if not schema or not sample:
            raise ValueError("missing columns or data")
        if preview:
            print(schema, sample, sep="\n")
        count = "sample only"
        if parquet or path.name == "station_weather_crosswalk.csv":
            count = rel.aggregate("count(*)").fetchone()[0]
            expected = TABLES.get(path.stem) if parquet else 70
            if expected and count != expected:
                raise ValueError(f"{count} rows, expected {expected}")
        return f"{count} rows, {len(schema)} columns, {len(sample)} sampled"
    if ext == ".svg":
        from xml.etree import ElementTree
        if not ElementTree.parse(path).getroot().tag.endswith("}svg"):
            raise ValueError("invalid SVG")
        return "parsed SVG"
    if ext not in (".md", ".html", ".py", ".js", ".css", ".json", ".ipynb", ".txt", ".yaml") and path.name != "Dockerfile":
        return "format unsupported by validator, byte access only"
    encoding = "utf-16" if prefix in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    text = path.read_text(encoding=encoding)
    if not text.strip():
        raise ValueError("blank document")
    if ext == ".py":
        ast.parse(text, filename=str(path))
    elif ext in (".json", ".ipynb"):
        obj = json.loads(text)
        if ext == ".ipynb" and not (isinstance(obj, dict) and "nbformat" in obj
                                    and isinstance(obj.get("cells"), list)):
            raise ValueError("invalid notebook structure")
    elif ext == ".html":
        parser = HTMLParser()
        parser.feed(text)
        parser.close()
        if any(tag not in text.lower() for tag in ("<html", "</html>")):
            raise ValueError("incomplete HTML")
    return "readable"


def validate(paths, preview=False):
    paths = sorted({Path(p).absolute() for p in paths})
    failures = []
    with duckdb.connect() as db:
        for path in paths:
            try:
                status = inspect(path, db, preview)
                print("OK", path.relative_to(ROOT) if path.is_relative_to(ROOT) else path, status)
            except Exception as exc:
                category = ("locked" if getattr(exc, "winerror", None) in (32, 33)
                            else "permission" if isinstance(exc, PermissionError)
                            else "missing" if isinstance(exc, FileNotFoundError)
                            else "reader or format")
                failures.append(f"{category}: {path}: {exc}")
    outputs = {p for p in paths if p.is_relative_to(OUT) and p.exists()}
    if outputs:
        for p in inheritance(sorted(outputs | {p.parent for p in outputs} | {OUT})):
            failures.append(f"permission risk: {p}: missing inheritance, check normal user access")
    if failures:
        raise RuntimeError("\n".join(failures))
    user = subprocess.check_output(["whoami"], text=True).strip() if os.name == "nt" else "current user"
    print(f"Checked {len(paths)} files as {user}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", type=Path, nargs="*")
    parser.add_argument("--preview", action="store_true", help="Print schemas and three sample rows")
    args = parser.parse_args()
    try:
        validate(args.paths or inventory(), args.preview)
    except Exception as error:
        print(error, file=sys.stderr)
        sys.exit(1)
