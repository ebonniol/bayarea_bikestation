# Phase 5 execution record | 25 December 2026

## Decision for review

Carry both frozen forecasts forward for comparison. Hurdle had lower hourly inventory error and fewer simulated service failures. Poisson history had a 0.0023-bike advantage in end-of-day MAE. Neither resolves the San Francisco target feasibility problem. The July–August 2015 test period was known before this study.

## Inputs and coverage

Both Phase 4.1 exports passed checks for 408,240 unique station-hours each, 70 stations, midnight origins, horizons 0–23, nonnegative endpoint predictions and consistent registry attributes. The separate actuals supply outcomes. Processed station_hour (1,208,880 × 78), stations_clean and trips_clean (669,959 × 20) supply polls, capacity, geography and timed endpoints. See the review package for exact input and output types, sizes and counts.

Each day resets to an eligible midnight reading at most 120 seconds old. Validation retained 12,596 starts, excluded 70 clock-day rows and four missing or stale starts. Test retained 4,270 of 4,340 starts. July 8 failed across all stations with readings 898 seconds old. We retained 239 opening capacity discrepancies and 42 possibly inactive station-days as flags. Of 6,141,030 polls on included days, 51,985 showed empty and 27,144 full. These counts describe stock, not unmet demand.

## Validation and simulation

Historical completed endpoints replayed in minute order, rentals first for ties, gave hourly MAE 1.1964 bikes and closing MAE 2.0165. Unobserved activity, polling and capacity variation can explain discrepancies without identifying a cause. The next valid hour boundary was scored 102,200 times, including 4,130 midnight closes. Missing comparisons were not imputed.

| Test metric in bikes unless indicated | Hurdle | Poisson history |
|---|---:|---:|
| Fractional MAE, arrivals first |1.7833|1.8119|
| Fractional MAE, departures first |1.8284|1.8621|
| Monte Carlo hourly MAE |1.6937|1.7115|
| RMSE |2.9074|2.9302|
| Mean signed error |+0.1323|+0.1472|
| Day-end MAE |2.4575|2.4552|
| Nominal 90% inventory coverage |84.84%|84.51%|
| Expected rental failures before / internal |5286 / 3576|5895 / 4011|
| Expected return failures before / internal |6285 / 4683|6783 / 5007|
| Internal bikes transferred across dates |3806|4053|

Model-specific January–June errors were sampled as whole paired network days by weekday/weekend, with common draws, nonnegative clipping and integer rounding. The frozen bank contains 180 ordinary days. January 1–11, 17–18 and 24 had fewer than seven earlier matching blocks. Stochastic evaluation uses July–August only. A June pilot found mean absolute station-day loss differences of 0.068 and 0.078 at 128 versus 256 draws. With seed 5105, the final 64-to-128 differences were 0.120 and 0.130 and 128-draw spatial-average MC standard errors were 0.047 and 0.062. Repeated historical blocks limit tail precision. Recheck interval calibration and threshold stability on fresh data before deployment.

## Feasibility and service

At separate 90% probabilities of a day free of rental and return failures, hurdle yielded 2,507 unchanged starts, 607 requiring intervention and 1,156 without a feasible integer start. Poisson yielded 2,516, 567 and 1,187. Hurdle infeasibility rose to 1,391 and 1,747 at 95% and 99%. On feasible hurdle rows the minimum deliveries and pickups totaled 1,353 and 795, with 13,644 potentially available bikes summed across days. Supply cannot be pooled across dates.

Mountain View, Palo Alto, Redwood City and San Jose each met the city stock test on all 61 days. Hurdle internal transfers totaled 81, 10, 7 and 104 respectively. San Francisco had infeasible stations every day, 3,604 transfers and 57 minimum deliveries still unmet. External need there remains indeterminate. The internal heuristic conserves opening stock within each city. Independent ideal starts can require outside inventory. Neither plan establishes that moves can be executed at midnight.

Hurdle rental and return service fractions increased from 91.75% and 90.22% to 94.42% and 92.72% in simulation. Against the same completed events, replay failures fell from 9,965 to 7,612 for hurdle and 7,642 for Poisson under frozen internal moves. These are hypothetical comparisons. Historical completions censor demand and do not reveal how customers would respond.

## Sensitivities and accounting

Across July 1, July 4, August 3 and August 9, hurdle failures increased by 153 for 20% higher rentals, 141 for 20% higher returns and 250 under peak stress. The hypothetical empty closure added 391. Reduced capacity added 101 on 274 matched starts. Occupied closures require prior removals and excluded rows cannot be counted as successes. Historical-average starts reduced failures by 82 on this sample. See inventory_scenario_comparison.csv for both models and matched counts.

The retrospective midnight transit proxy counted 192 crossings including 77 flagged cases. The implied network transit balance was negative in 24.45% and 24.95% of baseline stochastic hour-draws respectively. Independent endpoints, boundary flows and blocked returns leave unresolved inventory. Reconcile actual movements, transit, maintenance and rerouting before treating this as a physical network model.

## Reproduction and checks

Run from the repository virtual environment with requirements.txt installed.

- `python src/05_run_inventory_pipeline.py --smoke` completed in 44.20 s before historical execution.
- `python src/05_run_inventory_pipeline.py` completed in 143.12 s including checks, with simulation tables ready at 131.24 s.
- `python src/05_run_inventory_pipeline.py --station 2 --date 2015-07-01 --model hurdle --simulations 8` passed in 5.30 s after limiting cuts to selected stations and adding partial-network accounting. Partial runs are isolated. Use explicit start and end dates for a custom range.
- Direct Python tests passed for cleaning (5), forecasting (2 plus contracts), handoff (2), inventory (11) and accessibility (3). Forecast mutation tests fit isolated fixtures only. No validated model was retrained. The EDA regeneration script was left untouched.
- Offline Chrome passed the forecast dashboard and both smoke and historical inventory dashboards, including inventory selectors, seven plots, mobile layout, links and map. The 10,546,784-byte inventory HTML follows the repository dashboard convention and stays outside the lightweight archive.
- Windows account eloyb passed the repository accessibility checker, including reader checks for all 48 historical artifacts. SHA-256 comparisons matched all 86 pre-existing output files. No raw files or notebooks changed.

## File inventory and next decisions

Modified PROJECT_SPEC.md, .gitignore, requirements.txt, src/check_file_accessibility.py and tests/test_file_accessibility.py. Added config/inventory.json, src/05_run_inventory_pipeline.py, the importable src/inventory_* modules and browser code, tests/test_inventory.py and tests/check_inventory_browser.py. The runner shares modules across steps. Outputs include 15 Parquet tables and their CSV previews in outputs/inventory, inventory_* reports and redistribution_example.csv in outputs/reports. Smoke and selected runs are isolated. The archive manifest, metadata and Git status enumerate files. Large tables and phase5_review.zip are ignored. No staging, commit or push.

Before Phase 6, approve a service criterion, treatment of infeasible stations, a realistic forecast lead time and transfer window, allowable external stock and city boundaries, and a policy for blocked returns. Obtain operator movement records and validate demand assumptions before estimating operational benefits. Routing, depot selection, fleet sizing and economics remain outside this phase.
