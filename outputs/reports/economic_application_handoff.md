# Phase 8 planning interface

Call the Python function with src on the import path. No server, training or prior pipeline execution is part of a call.

```python
from economic_planner import plan

answer = plan(
    city="San Francisco", date="2015-08-25", model="hurdle",
    scenario="baseline", min_fleet=0, max_fleet=4, Q=12, stock=6,
    rates={"fixed_vehicle_cost_per_day": 40, "dispatch_cost_per_vehicle": 8,
           "cost_per_km": 0.55, "labor_cost_per_hour": 25,
           "penalty_per_unfulfilled_rental": 6,
           "penalty_per_unfulfilled_return": 4,
           "penalty_per_initial_depot_bike": 2, "shortfall_cost": 0},
    travel="road", mode="fast", service_target=0.95
)
print(answer["fleet"], answer["used"], answer["physical_and_costs"])
```

Rates are partial overrides with keys in the [dictionary](economic_parameter_dictionary.md). Pass times as a dictionary of per-event minutes for stop, pickup, delivery, load or unload. All vehicles in one call share a specification. Use ISO dates, registered city spellings, hurdle or poisson_history and road or geodesic. The optional service target is soft. No hard commitment is implied. Min_fleet constrains selection but no action at zero remains the external comparison. The public defaults return JSON-compatible Python data. Leave details and cache at their defaults for application calls.

- fleet, used, id and physical_and_costs identify the recommended plan and nine components. Routes, stops and changes contain used tours, event loads, coordinates, movements and signed station changes. Zero action has empty tours. The sign convention for changes is positive for delivery.
- Baseline, total and benefit are planning estimates. Lower, certified, fleet_separated and competing describe mathematical uncertainty. Diagnostics and fleet_comparison give per-size statuses, bounds and time. Runtime is wall time for this call. Currency, assumptions, city, model, scenario, travel, matrix, rates, mode, Q and stock identify inputs. UI code should expose the gap even if a route looks attractive.
- Fast uses two local rounds without MILP. Standard adds one second per MILP and five rounds. Thorough allows twelve seconds and ten rounds. Loading, portfolio replay and local search add time. Run analytical solves asynchronously outside the UI. The batch also exchanges native candidates among tested scenarios. A standalone recalculation does not have that extra portfolio and time-limited results may differ. Serve stored results for exact historical reproduction.
- Only complete eligible city openings are accepted. July 8 is excluded. Altered demand, dock capacities, operating hours, forecasting models or opening policies require matching inventory curves and evaluation inputs. Changing vehicle capacity alone does not. Changed station coordinates, road profile or depot location require a newly authorized directed matrix and compatibility checks. Never substitute geodesic links for missing roads. Matrix IDs preserve the original snap audit. Straight connections are schematic.
- Dependencies include the Phase 5.1 station and candidate tables, Phase 6.1 economic and stop tables, matching travel caches and the original physical configuration. Snapshot inputs remain cached in memory. Restart the process after replacing data. Keep the independent evaluation stream outside application planning.

## Reproduce the study

From the repository root with the project virtual environment active, use these commands in order.

```powershell
python tests/test_economic.py Money
python src/economic_runs.py
python src/07_run_economic_optimization.py
python src/economic_reports.py
python tests/test_economic.py
python tests/check_economic_browser.py
python src/check_file_accessibility.py
```

The solver stage stores isolated JSON records and the batch can fill missing entries. It reuses identical variable coefficients and physical constraints when only availability changes. The publication step recomputes independent paths only for frozen allocations and does not overwrite older phases. The Chrome test uses the optional existing Playwright installation. No deployment or dynamic routing is included.
