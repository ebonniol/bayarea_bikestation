# Project: Bay Area Bike-Share Demand Forecasting and Fleet Optimization

## Background

I am a UC Berkeley Master of Analytics student with a bachelor's degree in Industrial Engineering from Purdue University. This project is being developed as a flagship project for my professional portfolio, demonstrating machine learning, forecasting, operations research, mathematical optimization, geospatial analytics, and decision-support application development.

I will use ChatGPT separately for high-level project planning, methodological decisions, and reviewing results. You will be responsible for implementing, executing, testing, and maintaining the project files within VS Code.

We will develop this project incrementally. Do not implement future phases until explicitly instructed.

## Existing workspace

The current repository contains:

- `dataset/station.csv`
- `dataset/status.csv`
- `dataset/trip.csv`
- `dataset/weather.csv`
- `notebooks/data_clean.ipynb`
- `notebooks/sfbayarea.ipynb`
- `README.md`

The CSV files are original datasets stored locally because of their size.

The two notebooks are from a previous version of this academic project. They may be inspected for reference, but their methodology, data cleaning, and results should not automatically be considered correct.

We will reconstruct the analytical pipeline from the original CSV files.

Do not modify or delete the original datasets or notebooks.

## Overall project objectives

### 1. Data preparation and exploratory analysis

Understand, clean, validate, and integrate the four original datasets.

Analyze:

- Dataset dimensions and structure.
- Column names and data types.
- Missing values and duplicate records.
- Geographic coverage and station locations.
- Station capacities and historical bicycle availability.
- Historical trip volumes and patterns.
- Hourly, daily, weekly, and seasonal demand.
- Weather conditions and their relationship with bicycle demand.
- Potential data quality issues and limitations.

Create a reproducible data preparation pipeline.

### 2. Machine learning and demand forecasting

Develop a weather-sensitive predictive model for hourly bicycle arrivals and departures at individual bike-share stations.

Potential features include station identifiers, geographic information, temporal variables, weather conditions, and historical demand information where appropriate.

Compare several models, including:

- Historical average or seasonal naive benchmark.
- Linear Regression.
- CART regression tree.
- Random Forest Regressor.
- Histogram Gradient Boosting Regressor.
- Additional models only if justified.

Use chronological training, validation, and testing splits to prevent temporal data leakage.

Determine appropriate dataset filtering, aggregation, feature engineering, and evaluation methodology after exploratory analysis.

Evaluate models using appropriate metrics such as MAE, RMSE, R², computational runtime, and station-level predictive performance.

Do not invent model performance results.

### 3. Station inventory forecasting

Translate predicted hourly arrivals and departures into projected station inventory levels throughout the day.

Account for:

- Initial bicycle inventory.
- Station capacity.
- Bicycle shortages.
- Full stations and unavailable docking capacity.
- Expected unmet rental and return demand.
- Required bicycle redistribution quantities.

Retain hourly inventory projections rather than relying exclusively on net daily demand.

### 4. Mathematical optimization

Develop a bicycle redistribution optimization model.

The model should eventually support multiple vehicles, multiple depots, vehicle capacity constraints, route duration constraints, and variable operating costs.

Prioritize collecting surplus bicycles from stations and delivering them directly to stations with insufficient bicycles.

Minimize unnecessary bicycle withdrawals from depots and excessive vehicle loads.

The order in which stations are visited should account for bicycle pickups and deliveries, ensuring vehicle inventory remains feasible throughout each route.

The optimization should determine the economically appropriate number of vehicles to deploy rather than requiring a fixed fleet size.

Potential objective function components include:

- Fixed vehicle deployment costs.
- Distance-dependent transportation costs.
- Driver labor costs.
- Unmet rental demand penalties.
- Unmet return demand penalties.
- Depot bicycle withdrawal penalties.
- Other operational costs where justified.

The eventual formulation will likely resemble a capacitated, multi-depot bicycle rebalancing and vehicle routing problem rather than a conventional Traveling Salesman Problem.

Actual depot locations, costs, and operational constraints must be verified or explicitly identified as assumptions.

### 5. Interactive decision-support application

Develop a professional, map-first application with ergonomics inspired by Google Maps without copying its visual identity.

Potential functionality includes:

- Interactive geographic map of bike-share stations.
- Standard and satellite map layers.
- Station-level predicted demand and inventory.
- Bicycle surplus and deficit markers.
- Weather overlays.
- Color-coded optimized vehicle routes.
- Warehouse and depot locations.
- Date and time selection.
- Hourly inventory timeline.
- Collapsible configuration sidebar.
- Adjustable economic parameters and operational constraints.
- Optimization objective selection.
- Scenario comparison.
- Operational and model performance metrics.

The application should be suitable for embedding into a personal portfolio website.

Do not begin frontend implementation yet.

## Development principles

- Work incrementally, one analytical phase at a time.
- Use separate, logically organized Python files for major analytical steps.
- Keep reusable functions modular and avoid unnecessary duplication.
- Use notebooks primarily for experimentation and interactive analysis.
- Preserve reproducibility through documented dependencies, configuration, and random seeds.
- Use relative file paths rather than machine-specific absolute paths.
- Consider memory usage and computational efficiency when processing large datasets.
- Use clear variable names and concise documentation.
- Do not silently drop records, invent data, or assume undocumented relationships.
- Explicitly distinguish observed data, predictions, assumptions, and synthetic demonstration data.
- Do not push changes to GitHub without my instruction.
- Never commit raw datasets, credentials, or unnecessarily large generated files.

## CURRENT TASK — Phase 1: Repository setup and data audit

Only implement this phase now.

### A. Repository setup

1. Inspect the existing repository structure and Git status.
2. Create or update `.gitignore` to exclude the original `dataset/` directory, virtual environments, caches, credentials, and large generated artifacts.
3. Check whether any large CSV files are already tracked by Git. Report this before making any changes to Git tracking or history.
4. Create `PROJECT_SPEC.md` containing the overall project scope described above.
5. Create `AGENTS.md` containing persistent development instructions and the incremental workflow.
6. Establish an organized directory structure for source code, outputs, and future testing without creating unnecessary placeholder scripts.
7. Preserve the existing README and original notebooks.

### B. Data audit

Create a Python script named `src/01_data_audit.py`.

Inspect all four original CSV files independently before attempting to join or clean them.

For each dataset, determine:

- Filename and file size.
- Number of rows and columns.
- Exact column names.
- Inferred data types.
- Representative sample records.
- Missing values and percentages by column.
- Duplicate records.
- Unique-value counts where relevant.
- Numerical summary statistics.
- Date and timestamp ranges.
- Potential primary and foreign keys.
- Potential data inconsistencies.

For the station dataset, additionally investigate geographic coverage, coordinates, station identifiers, station capacities, and station opening dates if available.

For the status dataset, investigate observation frequency, station inventory information, timestamp coverage, and whether reported bicycles and available docks are consistent with station capacity.

For the trip dataset, investigate trip duration, departure and arrival timestamps, origin and destination station identifiers, and potential invalid records.

For the weather dataset, investigate geographic identifiers, observation frequency, date coverage, measurement units, missing-value conventions, and available weather variables.

Do not assume these columns exist. Determine their actual names and meanings from the files.

### C. Dataset relationship analysis

Determine how the four datasets could be integrated.

Investigate:

- Station identifiers across datasets.
- Origin and destination station relationships.
- Timestamp and date alignment.
- Geographic relationships between stations and weather observations.
- Join cardinalities.
- Unmatched keys.
- Risks of many-to-many joins and unintended row multiplication.
- Whether station-hour aggregation should occur before joining datasets.

Propose a data integration strategy, but do not implement the final merged dataset yet.

### D. Original notebook review

Inspect the existing notebooks without executing or modifying them.

Summarize:

- Original preprocessing approach.
- Original model features and targets.
- Original machine learning models.
- Original inventory calculations.
- Potentially reusable components.
- Potential methodological issues.

Treat this information as historical reference rather than automatically adopting it.

### E. Deliverables

Generate:

- `src/01_data_audit.py`
- `outputs/reports/data_audit.md`
- `PROJECT_SPEC.md`
- `AGENTS.md`
- An appropriate `.gitignore`
- A minimal dependency specification for this phase.

Execute the audit script and verify that it runs successfully.

Use memory-efficient methods where necessary, such as chunked CSV reading, and explicitly identify any statistics that are estimated rather than exact.

At the end, provide a concise summary of:

1. Files created or modified.
2. Key findings for each dataset.
3. Proposed dataset relationships.
4. Data quality concerns.
5. Original notebook findings.
6. Recommended next steps.
7. Decisions requiring my approval.

Stop after completing Phase 1. Do not begin data cleaning, model training, optimization, or application development.

## Phase 4 methodology addendum · 2026-12-25

The original scope above records the initial proposal and Phase 1 stopping point. Subsequent owner approvals covered cleaning, EDA, forecasting and this Phase 4.1 historical handoff. This amendment preserves the proposal and records the validated design.

- Forecast recorded arrivals and departures separately across five pooled cities at local midnight. Use nominal Pacific hourly labels and ordinary hours for scoring. Keep latent demand hypothetical. The primary models exclude realized future weather and inventory.
- Expand the training window monthly from the end of 2014 through six January–June 2015 validation folds. Preserve July–August 2015 for the final backtest with the specification frozen before scoring. Earlier descriptive EDA included these dates.
- Retain the LightGBM hurdle model as the hourly winner and historical Poisson regression as an inventory comparison. Linear regression, CART and random forest remain unevaluated proposals. The validated count-model comparison did not implement them.
- Publish unchanged means from the midnight caches. Keep observations and retrospective cumulative errors separate. The existing marginal uncertainty applies only to hurdle means. Earlier cutoffs and smoke runs use isolated directories.
- Future simulation must track trips in transit and explicitly account for boundary or external inventory. Evaluate cities separately initially. No approval for simulation, optimization, additional models, weather scenarios or corrections follows from this addendum.

See [operational readiness](outputs/reports/forecast_operational_readiness.md) for definitions, limitations and the reproducible handoff.

## Phase 5 methodology addendum · 2026-12-25

The owner approved an inventory simulation and opening-stock requirements study using the existing midnight forecasts. The Phase 4 model decision, chronological splits, archived predictions and original project scope remain in place.

- Use fresh historical midnight inventory within registered capacity. Do not fill missing starts from later observations. Exclude clock-transition days from standard 24-label runs. Keep alternative openings, capacity changes, closures and latent requests explicitly hypothetical.
- Compare fractional demand in both event orders, timestamp-ordered replay and integer simulations. Sample whole earlier validation dates jointly across stations and endpoints using each model's own residuals. Use no test errors to generate test demand. Report clipping, rounding, dependence and sampling limitations.
- Reuse July–August 2015 for operational evaluation. Compare with usable next-hour boundaries without assimilating observed stock. Historical endpoint completions cannot establish true losses. Treat unexplained inventory movement and any implied negative transit balance as unresolved.
- Enumerate integer starts under common draws. Retain the complete service trade-off curve, feasible sets and infeasible cases. Compare opening stock to station targets and illustrative city-conserving assignments. Thresholds, target tie breaks and stress levels are assumptions for evaluation.
- Use instantaneous midnight changes only as benchmarks. Do not imply overnight execution. Aggregate city stock bounds ignore route feasibility and are exact only for complete cities with feasible contiguous station intervals. No operator routing, depot, fleet, cost, weather, linked-trip model or final application work is approved here.

See the [simulation report](outputs/reports/inventory_simulation_report.md), [dictionary](outputs/reports/inventory_simulation_dictionary.md) and [scenario configuration](config/inventory.json). Run `python src/05_run_inventory_pipeline.py --smoke` for the isolated small case or omit the flag for the full historical evaluation. Run `python tests/test_inventory.py` and `python src/check_file_accessibility.py` after publication. Review service targets, residual stability, snapshot and capacity quality, vehicle timing, internal stock limits and physical bicycle accounting before authorizing a subsequent phase.

## Phase 5.1 methodology addendum · 2026-12-25

Retain both frozen midnight references and the original Phase 5 benchmark. Use aligned, paired network-day residuals and adaptive nested planning batches. Freeze city-conserving heuristic decisions before independent conditional simulation and historical replay. Preserve all physical opening candidates, including those missing hard targets. Carry uncertain sets and data exclusions explicitly. See the [refinement report](outputs/reports/inventory_refinement_report.md), [optimization interface](outputs/reports/inventory_optimization_handoff.md) and [configuration](config/inventory_refinement.json).

The approved direction combines soft service shortfalls and expected endpoint losses, prefers direct transfers and permits limited configurable depot inventory in a future model. Conserve every operator bicycle including vehicle loads and depot stock. Linked customer trips, realistic timing, capacity discrepancies, out-of-library validation and service weights remain unresolved. Instantaneous day-start moves do not imply advance forecast availability. This addendum authorizes no routing, depot siting, fleet sizing or economic optimization.

## Phase 6 methodology addendum · 2026-12-25

Phase 6 authorizes static, city-specific inventory and routing benchmarks. The [formulation](outputs/reports/redistribution_math_formulation.md) retains the full Phase 5.1 physical domain, uses planning-only service curves, and compares inventory relaxation, fixed routing, joint MILP and greedy transfers. Enforce connected one-visit routes, exact integer operator loads, limited simultaneous depot issues, end storage and route time and distance budgets. Independently validate extracted plans and evaluate them on the frozen conditional stream.

The [results](outputs/reports/redistribution_optimization_report.md) cover both models and two representative dates with selected sensitivities. The [configuration](config/optimization.json) defines hypothetical preferences and operations. Local Windows policy blocked Gurobi. HiGHS ran the benchmarks. Geodesic links do not establish road access. Directed road data, realistic issue and dispatch timing, stronger San Francisco bounds and owner-approved operational and economic parameters remain pending. No fleet sizing, financial optimization, linked customer trips or deployment is included.

## Phase 6.1 methodology addendum · 2026-12-25

Retain the Phase 6 one-visit MILP and full frozen planning curves. Compare explicit no-action routes, greedy search, local route and quantity improvements, sequential witnesses and joint incumbents. Recompute minimum prefix loads and revalidate transfers across compatible instances. Select solely by the configured normalized planning score, then gross loading, distance, vehicles and ID. Use matching joint bounds only. Freeze the portfolio before independent evaluation.

The [refinement report](outputs/reports/optimization_refinement_report.md) covers targeted 4, 15, 60 and 180 second comparisons, 5–20 bike vehicles, one to four available vehicles and contemporary directed OSRM car matrices for the five August 25 hurdle cases. These are experimental limits. Travel estimates are not historical traffic or verified depot access. HiGHS remains the tested backend. The [economic handoff](outputs/reports/optimization_economic_handoff.md) supplies physical quantities for later study without pricing or fleet decisions. Solver gaps, timing, endpoint demand assumptions and the hypothetical operating parameters remain open.

## Phase 7 methodology addendum · 2026-12-26

Use editable hypothetical USD rates for joint station inventory, route and fleet decisions. The [formulation](outputs/reports/economic_math_formulation.md) separates availability, dispatch, mileage, labor, optional nonlabor handling, endpoint penalties, initial depot loading and optional service shortfalls. Compare all configured fleet sizes including no fleet. Revalidate every transferred solution. Select on planning costs before independent paired evaluation. Keep daily decisions separate from retrospective common-fleet analysis. Report overlapping bounds and avoid interpreting simulated benefits as realized financial outcomes.

See the [analysis](outputs/reports/economic_optimization_report.md), [registry](config/economic_optimization.json) and [Phase 8 interface](outputs/reports/economic_application_handoff.md). No acquisition decision, production application or deployment is authorized by this phase.

The primary forecast is weather-free. Completed trips censor latent demand, unrecorded redistribution can alter observed stocks and registered capacity may differ from usable docks. Missing or invalid openings preclude execution, including July 8. Independent arrival and departure forecasts cannot ensure physical conservation of customer trips. Operator movements conserve bicycles exactly. Depots are hypothetical. Road matrices are contemporary, not historical. Vehicle limits and service times are illustrative. Midnight decisions assume instantaneous day-start repositioning, one visit per station and no demand during transfers. They cannot justify routes finished before forecast issue. Time-limited solutions may be approximate and the economic coefficients are unverified.

Future work remains separate. Use app interactions, station searches, failed unlocks and abandoned attempts to estimate latent demand. Model substitution between nearby stations. Reconstruct individual bicycle histories from bike_id, origin, destination and timestamps. Investigate gaps as possible unrecorded relocation without treating discrepancies as proof. Obtain condition, maintenance and repair records to assess bicycle availability and reliability. Investigate maintenance-aware redistribution, origin-destination-linked customer demand and bicycle conservation, dynamic intraday redistribution and validated weather-dependent forecasts.

## Phase 8 | Local decision support

Implemented FastAPI with static JavaScript, SVG and Leaflet in app/. From the repository root run
`.venv\Scripts\python.exe -m uvicorn app.backend.main:api --port 8765` and open http://127.0.0.1:8765.
Use existing frozen outputs. Refresh the fast example with `python app/backend/data.py` after changing inputs.
Route reserves reduce the 150-minute constraint. Baseline only, weather-free forecasts, schematic routes,
hypothetical depots and illustrative costs. Read outputs/reports/application_report.md before changes.
Deployment requires separate authorization.

## Phase 9 | Local portfolio interface

The map-first redesign is complete locally. Phase 8 startup and frozen inputs still apply.
FastAPI serves static Leaflet, SVG and JavaScript. app.js handles settings and asynchronous requests.
views.js separates daily redistribution, stochastic failures and capacity from hourly mean inventory.
Basic and Advanced controls share values. Calculate applies edits. No training or solver changes.

Default SF example, 2015-08-25, Hurdle, road, Fast, balanced costs. Fleet 0-4 defaults to the full range.
Vehicle 1-40 defaults to 12 bikes and depot 0-40 to 6. Soft target 0-100% defaults to 95%
with zero shortfall weight. Reserve 0/10/15 defaults to zero minutes. Dollar sliders start at zero.
Upper limits/defaults in order are availability 200/40, dispatch 100/8, km 5/0.55, labor 100/25,
handling 10/0, depot 100/2, rental 50/6, return 50/4 and shortfall 100/0. Typed rates allow 0-10000.
See outputs/reports/phase9_ux_report.md for increments and phase9_user_guide.md for interaction.

Chrome desktop and mobile emulation passed tests/check_application.py. 594 prior output hashes matched.
57 of 58 regression tests passed. Renew the expired Gurobi license to rerun the optional comparison.
Read outputs/reports/phase9_validation_report.md. Routes remain schematic and satellite imagery coarse.
Review accessibility on devices, tile terms, embedding, authentication and hosting before separately
authorized portfolio integration or deployment.

## Phase 9.1 | Local usability refinement

Supersedes Phase 9 interaction instructions. Keep the Phase 8 server command and frozen baseline.
Settings starts closed. Choose an objective and press Optimize redistribution. Overview, Routes
and Technical details use the submitted settings. Basic covers scenario, fleet and capacity.
Forecast choice and technical assumptions are in Advanced. Phase 9 slider ranges remain unchanged.

app/frontend/app.js manages form state and asynchronous requests. views.js renders segmented
Leaflet modes, search, five highest combined pre-move failure counts, contextual hourly playback,
station SVG and results. Hourly estimates do not change stochastic daily risk or opening moves.
No backend, training or solver changes. Costs are illustrative and routes schematic.

Regression discovery passed 57 with one optional Gurobi startup skip (10009, expired license).
Chrome passed desktop, tablet and mobile emulation. 599 prior output hashes matched. The 60-second
assessment is internal. Read outputs/reports/phase9_1_validation_report.md and phase9_1_user_guide.md.
Next steps require separate authorization for portfolio integration and deployment. Validate with
first-time users, assistive technology and physical devices. Review tile terms and hosting security.

## Phase 10 | Standalone release and publication status

Local release, documentation and portfolio materials completed December 26, 2026. Public hosting
and external verification remain pending Render connection and an authorized release repository.
No push, billing or portfolio site changes. The owner confirms data-use rights for this personal
project. Exact original license provenance remains unverified. Read docs/deployment_guide.md
before publication. Never upload raw records, environment files or a full local working tree.

Keep Phase 9.1 UI and planning semantics. app.backend.main is local. The deployment-only
app.backend.production uses a shared validation contract, one isolated HiGHS job, a 90-second
deadline, admission limits and a 32-entry cache. src/build_release.py builds an allowlisted
package from frozen inputs. dist/bay-shift.zip is the independent local release. The static
demo stays labeled Precomputed. Use --api-origin for split hosting and explicit WEB_ORIGINS.
Framing is denied until approved. See portfolio/README.md for future embedding.

See docs/reproducibility.md for maintenance, docs/technical_report.md for evidence and
outputs/reports/final_validation_report.md for tests. 57 regressions passed, one optional
expired Gurobi license skip. Desktop, tablet, mobile and isolated release checks passed.
604 prior hashes matched. No Docker or external host validation yet. Retain matrix snapshots,
regenerate the example after input changes, build into a fresh directory, verify the manifest
and rerun browser, release and accessibility checks. Do not overwrite the historical results.
