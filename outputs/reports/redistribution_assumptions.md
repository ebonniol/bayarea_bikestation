# Experimental assumptions and reproduction

All operating parameters are illustrative. No historical vehicle, warehouse, road access or operating-cost data support these settings. The static decision occurs at midnight after forecast issue. No travel before issue, intermediate reloads, customer interactions during routes or repeated visits are modeled.

## Reference design

- Two identical vehicles per city, 12 bikes each. This permits testing split work across routes while exposing the one-stop limit on large transfers. Each may remain idle.
- Each route allows 28 km and 150 minutes. At 20 km/h this leaves 66 minutes for handling if the distance limit binds. This is a stress-test window, not a measured shift.
- Allow three minutes per station for parking and setup, 30 seconds per bike at stations and 24 seconds per bike at the depot to represent simpler staging there. No separate fixed depot time.
- Each hypothetical city centroid starts with six bikes, half a vehicle load, and can finish with 40, enough to accept two full returns. A weighted option uses planning requests from the curves. Manual coordinates use a city-keyed [latitude, longitude] object. No site has been verified.
- Great-circle kilometres use a 6,371.0088 km sphere and factor 1. Travel minutes equal 60 times adjusted distance divided by assumed speed. The choice gives a reproducible spatial benchmark without asserting road travel.
- Reference quantities in the [formulation](redistribution_math_formulation.md) represent a 10 km tour, ten missed requests per direction, ten direct transfers, one aggregate unit of shortfall and a full opening depot issue. Equal endpoint weights value both customer actions symmetrically. Smaller handling, travel and loading weights allow meaningful operational comparisons. No financial interpretation is intended.

## Experiments

Use all cities and both forecasts on July 4 and August 25, 2015. The former samples holiday weekend demand. The latter had the highest original hurdle expected rentals in the test window. The San Jose and San Francisco weekday hurdle cases also vary one parameter or objective profile at a time. Single uses one vehicle, small uses five-bike capacity, short allows 4 km per vehicle, brief allows 25 minutes, zero disallows opening depot stock. Load_first raises S weight to 2, distance raises D weight to 2, service reduces D,H,S weights to 0.01. Epsilon minimizes R+T under a 4 km combined budget. No fleet sizing is inferred. The physical limits stay fixed across policies within each instance.

## Road input contract

No authorized road matrix was supplied. The road interface was exercised on synthetic directed data only. For a single city set distance to road and road_file to an authorized JSON path. Supply source, version or data date, units ["km","minutes"], coords keyed by station ID and logical depot IDs "0" and "-1" with exact coordinate pairs from the geodesic cache, and pairs containing [from_id,to_id,km,minutes,optional_geometry]. Include every ordered pair and zero diagonals. Use two null values for unreachable off-diagonal entries. Missing or duplicate pairs are rejected and unreachable arcs are excluded. Geometry is retained in the cache if present. No road geometries are displayed in this benchmark. The cache key covers coordinates, source metadata, assumptions and supplied file content. Creation time is UTC.

## Commands

From the repository root with the virtual environment active, install requirements.txt, then run

```powershell
python src/06_run_optimization.py --smoke
python src/06_run_optimization.py
python src/optimization_reports.py
python tests/test_optimization.py
python tests/check_optimization_browser.py
python src/check_file_accessibility.py
```

The Chrome test uses the existing optional Playwright environment. Configured solver auto attempts gurobipy 12.0.3 then SciPy 1.15.3 bundled HiGHS 1.8.0. Explicit highs bypasses Gurobi. Explicit gurobi requires a usable installation and license. No secrets belong in configuration. Wall-clock-limited incumbents can vary across machines and runs.

For a separate benchmark pass --config with a copy of config/optimization.json and a fresh output directory under outputs named optimization followed by a suffix. The report builder and published integration tests use the default run only. The smoke case is isolated. Baseline curves are valid only for the existing demand and capacity assumptions. Other scenarios require regenerated planning curves and matching independent draws before optimization.
