# Reproduction and maintenance

## Fastest route from the supplied local release

The independent directory `dist/bay-shift/` and its distributable ZIP are local deliverables. They are ignored by Git. The review archive is a source review, not a complete data store. Extract the release into a new directory and run from the directory containing Dockerfile and manifest.json. Keep the environment outside any directory that will be published.

~~~powershell
uv venv ../bay-runtime --python 3.12
uv pip install --python ../bay-runtime/Scripts/python.exe -r requirements.txt
../bay-runtime/Scripts/python.exe -m uvicorn app.backend.production:api --port 8791 --no-proxy-headers --limit-concurrency 32
~~~

Open [the release](http://127.0.0.1:8791) and [health check](http://127.0.0.1:8791/healthz). Expect 610 combinations. Check the initial $174.52 benefit. Change the route reserve to 15 minutes, optimize and check a 135-minute cap. A repeated request should return Cached. The manifest records SHA-256 and size for each file other than itself.

## Build a release from existing products

On a clean checkout use CPython 3.12 and uv. Windows commands below assume PowerShell in the repository root. Reuse a working environment rather than overwriting it.

~~~powershell
uv venv .venv-deploy --python 3.12
uv pip install --python .venv-deploy/Scripts/python.exe -r deploy/requirements.txt
.venv-deploy/Scripts/python.exe src/build_release.py my-release
~~~

The builder rejects an existing nonempty destination. It reads the application example, frontend, solver modules, configurations and the following local files under outputs. See [the allowlist and projections](../src/build_release.py) for exact fields. It creates fresh siblings and publishes them after close. It does not fit a model or run a solver.

| Frozen source | Purpose |
|---|---|
| inventory_refinement/optimization_stations.parquet | Eligible openings and registered station properties |
| inventory_refinement/optimization_inventory_candidates.parquet | Baseline service rates and expected losses by integer opening |
| handoff/hurdle.parquet and handoff/poisson_history.parquet | Hourly mean predictions |
| forecasts/actuals.parquet | Completed hourly endpoints for comparison only |
| optimization/optimization_instances.parquet | Instance to matrix lookup |
| optimization/matrices/ plus optimization_refinement/road_{0,4,8,12,25}.json | Five matching straight-line and five directed travel matrices |
| optimization_refinement/refinement_economic_handoff.parquet and refinement_route_stops.parquet | Previous feasible route identities and stop quantities, excluding evaluation measures |

The release contains the necessary projections, not the full research tables. Do not substitute them into the training pipeline. Preserve historical matrix versions to reproduce the benchmark. Changing a frozen input requires rebuilding the example using `python app/backend/data.py`, reviewing the changed metrics, rebuilding the release and restarting to clear caches.

## Rebuild the analytical products

Use a separate Windows checkout to avoid replacing validated historical products. Place the authorized station.csv, trip.csv, status.csv and weather.csv originals under dataset. Capture hashes and compare audit counts before proceeding. The [historical public listing](https://www.kaggle.com/datasets/benhamner/sf-bay-area-bike-share) is a discovery aid. The exact source snapshot cannot be certified from this checkout alone.

~~~powershell
uv venv .venv --python 3.12
uv pip install --python .venv/Scripts/python.exe -r requirements.txt
$py = ".venv/Scripts/python.exe"
& $py src/01_data_audit.py
& $py src/01_station_network_map.py
& $py src/02_run_cleaning_pipeline.py
& $py src/03_run_eda.py
& $py src/04_run_forecasting.py
& $py src/04_1_forecast_handoff.py
& $py src/05_run_inventory_pipeline.py
& $py src/05_1_refine.py full
& $py src/refinement_reports.py
& $py src/06_run_optimization.py
~~~

Stop on any error. For Phase 6 choose HiGHS explicitly in a working copy of config/optimization.json if automatic solver detection finds an unlicensed installation. The public runtime always uses HiGHS. Use the five original cached road JSONs in outputs/optimization_refinement. If unavailable, review the provider terms first. A new authorized collection via `python src/refine_roads.py 0 4 8 12 25` changes the road snapshot. Do not compare it as the same experiment.

~~~powershell
& $py src/refine_exact.py standard thorough extended roads
& $py src/06_1_refinement.py --mode extended
& $py src/refine_reports.py
& $py src/07_run_economic_optimization.py
& $py src/economic_reports.py
& $py app/backend/data.py
& $py -m uvicorn app.backend.main:api --port 8765
~~~

Training is intentionally outside the public package. Use the versioned config files for draw counts, training and evaluation seeds, fleet domains and solver budgets. Forecast seed 409, routing seed 610 and economic seed 710 are preserved. Time-limited solutions may change with hardware. The historical notebooks are never executed. This phase tested the frozen release path, not a complete refit.

## Verify

Run from a second terminal. Chrome is needed for browser checks. The final two commands assume the generated my-release. The release test starts and stops its own port 8791 server. Browser tests refresh portfolio screenshots.

~~~powershell
.venv/Scripts/python.exe -m unittest discover -s tests -v
.venv/Scripts/python.exe tests/check_application.py
.venv/Scripts/python.exe tests/check_public_files.py
.venv/Scripts/python.exe tests/check_release.py my-release --browser
Push-Location dist/my-release
../../.venv-deploy/Scripts/python.exe ../../tests/check_guards.py
Pop-Location
~~~

Run `.venv/Scripts/python.exe src/check_file_accessibility.py` in the complete local workspace including earlier review files. That comprehensive inventory is intentionally larger than a Git clone.
