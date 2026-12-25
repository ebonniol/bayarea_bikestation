"""Rebuild in isolation. Publish only after all steps and checks succeed."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import shutil
from uuid import uuid4
from check_file_accessibility import validate

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)
steps = ["02a_clean_stations", "02b_clean_trips", "02c_clean_status",
         "02d_clean_weather", "02e_build_station_hour_dataset"]
inputs = ["70 stations", "669,959 trips + 70 stations", "71,984,434 readings + stations and flows",
          "3,665 daily rows + 70 stations", "fresh hourly tables, stations, crosswalk and weather"]


def publish(source, target):
    """Create a sibling with destination ACLs before atomic replacement."""
    sibling = target.with_name(f".{target.name}.{uuid4().hex}.tmp")
    with source.open("rb") as reader:
        writer = sibling.open("xb")
        try:
            with writer:
                shutil.copyfileobj(reader, writer)
            sibling.replace(target)
        finally:
            sibling.unlink(missing_ok=True)


def run():
    timings = {}
    with tempfile.TemporaryDirectory(dir=OUT, prefix="phase2_") as folder:
        stage = Path(folder) / "processed"
        env = dict(os.environ, BIKE_STAGE=str(stage), PYTHONUTF8="1")
        for step, source in zip(steps, inputs):
            print(f"Running {step} on {source}", flush=True)
            start = time.perf_counter()
            options = env.copy()
            if step.startswith("02c"):
                options["BIKE_DB"] = str(Path(folder) / "scratch.duckdb")
            subprocess.run([sys.executable, ROOT / "src" / (step + ".py")],
                           env=options, cwd=ROOT, check=True)
            timings[step] = round(time.perf_counter()-start, 2)
            print(f"Completed in {timings[step]} seconds", flush=True)
        subprocess.run([sys.executable, "tests/test_data_cleaning.py"], cwd=ROOT, env=env, check=True)
        from cleaning_docs import document
        document(stage, timings)
        published = []
        for directory in (stage, Path(folder) / "reports"):
            dest = OUT / directory.name
            dest.mkdir(exist_ok=True)
            for path in directory.iterdir():
                publish(path, dest / path.name)
                published.append(dest / path.name)
        validate(published)
        print("Published validated tables and reports.")


if __name__ == "__main__":
    try:
        run()
    except Exception:
        print("Phase 2 failed. Do not use any existing files as a new run.", file=sys.stderr)
        raise
