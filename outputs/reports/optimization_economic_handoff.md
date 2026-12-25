# Physical quantities for Phase 7

[Results](optimization_refinement_report.md) · [Exact fields and counts](optimization_economic_schema.md) · [Inherited formulation](redistribution_math_formulation.md) · [Scenario assumptions](redistribution_assumptions.md)

The local interface lives under outputs/optimization_refinement. Use the refinement_ prefix and .parquet extension. The selected rows are a reference portfolio under dimensionless planning weights. Future monetary weights can change both inventory and tour choices. Do not treat this portfolio as exhaustive or recover economic optima by pricing these rows alone.

## Data contract

- **instances** has a string instance key. Numeric-looking strings refer to Phase 6 IDs. Capacity and fleet additions change only the named parameter from 25. Road IDs use the corresponding original geodesic instance. Identity hashes the configuration, travel key, station inputs and candidate curves. Mode budgets and requested gap are search settings separate from this physical identity. Dates use the original nominal day. Scenario is baseline throughout.
- **economic_handoff** combines the candidate register, validation results, independent evaluation and depot balance to prevent conflicting copies. The primary key is id. Join on instance for assumptions. Use routed AND validated for executable plans. Internal and allocation are unrouted comparison rows with no route cost or vehicle quantities. Only selected=true belongs to the final winner view **selected_solutions**. Each instance has one selected_id. The initial candidate is an explicit zero-route plan with unchanged inventory. It is eligible to win.
- **station_allocations** is keyed by id and station_id. Initial and final refer to planned opening stocks before customer activity. Coordinates are original degrees, including in road scenarios. The city-level station_start and station_end are their totals. Sign convention is final minus initial for station net receipts.
- **routes** uses id and zero-based vehicle. Km and minutes are totals per active vehicle. Start_load and returned count depot issues and receipts. Peak and load_fraction give maximum load and its fraction of Q. Time_fraction uses the per-route duration limit. Idle vehicles do not have route records. Fleet utilization is used divided by available, independent of load or time utilization.
- **route_stops** adds seq, starting at zero. Origin 0 and terminal −1 represent one physical depot. Arrival plus pickup minus delivery equals departure. Arc km and travel lead into the event. Service includes handling. Cum_minutes includes service through the event. Depot events are explicit. Do not include them again in station handling.
- **solver_progress** covers each exact attempt, including absent incumbents. Mode archive means a saved Phase 6 result. Limit and seconds are requested and actual solver seconds. Objective, bound, gap, status, incumbent, proven, nodes and model sizes are solver diagnostics. Tolerance signals early termination at positive requested gap, not proof. Only joint lower bounds are compared with the portfolio. Unavailable statistics are null.
- **selection_history** records the best native solution after each stage, before cross-case transfer. Its seconds are cumulative search accounting, excluding separate offline evaluation. Archive stores the nominal four-second budget. Use the solver CSV seconds column for actual per-attempt time and seconds_system for stage totals including sequential work. Archived stage totals in the CSV sum original solve times. Cumulative standard and deeper stages add cached new solver times to local wall time, excluding prior archived solves. No solver runs during fast mode. Stage comparisons are distinct from final cross-case winners.
- Capacity, fleet and road sensitivity are derived CSVs rather than duplicated Parquet tables. In these summaries best_solver is the minimum native joint score, original_sequential is the first available fixed-routing status and fixed_plan_exists includes constructive witnesses. Missing bounds and gaps are unknown. The evaluation CSV gives model-specific endpoint statistics and the main physical totals for all candidate IDs.

## Conservation and duration

For routed rows the following identities hold in physical units.

1. station_end = station_start + station_deliveries − station_pickups.
2. depot_end = stock − S + depot_returns. Net_usage is the opposite of depot_change. Vehicles finish empty after unloading. Returned stock cannot be borrowed at dispatch.
3. H = station_pickups + station_deliveries. A bicycle picked up and delivered generates two handling events. Unique bicycle identities are not observed.
4. minutes = travel_minutes + fixed_minutes + loading_minutes + unloading_minutes. Loading includes station pickups and initial depot issues. Unloading includes station deliveries and terminal receipts. Use either the total or its components. Total vehicle-minutes are summed across vehicles, not elapsed shift duration. The maximum route duration approximates simultaneous-start elapsed time.
5. For each fixed order, let cumulative pickup minus delivery start at zero. Minimum initial loading is the negative of its smallest prefix. Reject paths whose maximum shifted prefix exceeds Q. Sum all opening loads before any returns, then check end storage. Recompute every directed leg and all service times. Reused plans are evaluated against the destination's matrix, stock, fleet, capacities, limits, curves, weights and references. Historical raw incumbents remain available separately.

## Scores and customer outcomes

R and T are planning expected unserved rentals and blocked returns. P sums endpoint rate shortfalls below 95% across stations. D is km, H station handling and S gross starting depot load. Norm fields divide these components by the fixed references. Multiply by the weights in the same row and sum for score. Unrouted rows omit D and S. Independent demand columns requests_rental, requests_return, fulfilled, accepted, miss_rental, miss_return and failures are expected daily counts from 512 common evaluation draws, seed 95107. Fulfillment rates use ratios of expected totals and default to one for zero demand. Evaluation_shortfall is the corresponding sum of station endpoint shortfalls. Avoided is the initial policy's independent failures minus the current policy's. These are conditional synthetic quantities, not observed unmet demand.

Selection minimizes recomputed score, then S, D, vehicles used and lexical candidate ID. Scores are not rounded before comparison. Exact ties may favor a later ID even when the earlier solution is identical. The bound is the largest finite matching joint lower bound available in the completed run. The gap is max(0, score − bound) divided by max(abs(score), 0.00001). A lower bound above a feasible score by more than 0.00001 fails validation. Bounds are never reused across different instances. Candidate seconds reflect construction or solve time, excluding upstream seeds. Reused_from identifies the original candidate whose order and quantities were rechecked. Refer to history for cumulative time. Only a matching certificate supports an optimality claim.

## Reproduction and road provenance

Use the repository virtual environment and its pinned dependencies. From the root, run the following for the full targeted publication.

```powershell
python src/refine_roads.py 12
python src/refine_roads.py 25 0 4 8
python src/refine_exact.py standard thorough extended roads
python src/06_1_refinement.py
python src/refine_reports.py
python tests/test_optimization_refinement.py
python tests/check_refine_browser.py
python src/check_file_accessibility.py
```

The road commands reuse local JSON files. Only request missing matrices where the [demo server conditions](https://routing.openstreetmap.de/about.html) allow noncommercial use. The pilot used one car table per city with no API keys, at least two seconds between requests. The five cached tables use road_ID.json under outputs/optimization_refinement. Each has source, version if supplied, retrieval time, original coordinates, snapped coordinates, snap distances in metres, a review flag over 100 m and ordered pairs [from,to,km,minutes]. Null distance and duration together denote an unreachable arc. The single physical depot has two logical aliases. No geodesic fallback is allowed. No turn geometry was provided. Derived road data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL](https://opendatacommons.org/licenses/odbl/1-0/), via FOSSGIS OSRM. [Fix the map](https://www.openstreetmap.org/fixthemap).

Search results are cached in search/ by instance, mode and formulation with compatibility checks. Use --mode fast, standard or thorough on 06_1_refinement.py for separate subfolders. Supply the corresponding exact caches first for non-fast modes. The default extended publication includes the priority 180-second case. Only listed cases receive new solves. Machine speed and time limits may change incumbents. The legacy solver adapter now also reports HiGHS node counts. No model equation or original configuration changed.
