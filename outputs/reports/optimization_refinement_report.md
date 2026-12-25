# Phase 6.1 | Validated redistribution choices

[Precomputed dashboard](optimization_refinement_dashboard.html) · [Selected plans](optimization_best_solution_comparison.csv) · [Economic interface](optimization_economic_handoff.md) · [Schema](optimization_economic_schema.md)

**Recommendation.** Carry the validated route portfolio into Phase 7 scenario analysis. Keep a no-action option, preserve the original service forecasts and use physical quantities to construct future cost functions. Financial preferences may change the ranking and require new optimization. No costs, purchases or economic fleet sizes have been estimated.

## 1. Does selection prevent a worse recommendation?

Yes, within the validated candidate pool for each instance. Every routed plan is checked under the destination constraints and scored with the same station curves, reference quantities and weights. The zero-move route is feasible in all 27 experiments. The winner never exceeds the lowest eligible recomputed score. This is a guarantee about planning preference within a finite pool only. It does not impose monotonic service outcomes or prove global optimality.

We reconstructed 18 earlier geodesic experiments, added four capacity or fleet cases and five directed road cases. All alternatives were frozen before opening the Phase 5.1 evaluation stream. The inventory relaxation and internal allocation remain unrouted comparators. Transfer candidates from different assumptions have their routes rebuilt and revalidated. Bounds are never transferred between configurations.

## 2. Does more solver time help?

San Francisco, August 25, hurdle, 12 bikes, two available vehicles and six depot bikes. The best columns show retained candidates at that stage before cross-case reuse. The four-second solver record is archived. The fast heuristic is a new comparison against that record.

| Joint limit | Actual solver s | Solver score | Retained score | Lower bound | Retained gap | Independent failures of retained plan |
|---|---:|---:|---:|---:|---:|---:|
|4|4.18|28.4730|23.2673|22.4280|3.61%|219.16|
|15|15.09|28.4730|22.8905|22.4318|2.00%|216.23|
|60|60.07|22.5794|22.5794|22.4391|0.62%|209.85|
|180|180.15|22.5794|22.5794|22.4539|0.56%|209.85|

The 15-second solver alone made no progress over the archived incumbent. At 60 seconds the solver found a much stronger plan. The next 120 seconds improved only the certificate. The 0.1% target was missed. These are independent time-limited runs, with retention across levels. HiGHS exposed node counts for new solves but the SciPy interface supplied neither warm starts nor times to first and best incumbent. No cutoff or solver-start claim is made. Windows Application Control still prevented importing Gurobi. No security settings changed.

The 15-second search also produced incumbents for the previous five-bike and zero-stock failures. July 4 and Poisson comparisons are in the [solver table](optimization_solver_time_comparison.csv). Only the priority weekday hurdle case went beyond 15 seconds. The 31 new MILP attempts used 438.0 aggregate solver seconds. This is targeted coverage, not an all-date experiment.

## 3. Is the heuristic stronger?

The standard local search strictly improved the original greedy planning score in 17 of 27 instances. It reduced the main score from 23.4692 to 22.8905 with distance falling from 20.45 to 14.50 km and expected evaluation failures from 221.00 to 216.23. It won directly for August 25 Poisson and both July 4 San Francisco cases. Equal scores are common on quiet days. [Heuristic comparisons](optimization_heuristic_comparison.csv) include every native search level.

Search evaluates complete integer curves, single transfers at every insertion point, adjacent balanced pickup-delivery pairs, removal, relocation, swaps between routes, segment reversals and quantity changes. The pair search uses the best combined service-and-handling quantity for each ordered pair. Single insertions screen for a favorable station contribution. Strict descent, bounded rounds and restricted pair choices can miss improvements requiring a temporary worsening. Each proposal recomputes directed travel, depot stock and duration. No local stopping rule certifies global optimality.

## 4. Why did fixed routing fail?

Eleven earlier San Francisco failures had an individual station movement exceeding capacity. Station 77 required 15 bikes in the base allocation. The same obstruction applies to the matching road case and expanded fleets of 12-bike vehicles. The capacity CSV identifies all offending stations by case. At San Jose, the fixed service-only allocation requires 16 station visits. Even a minimum spanning tree connecting these stations and the depot is 6.728 km. All tours together must connect those nodes, so the combined 4 km budget is insufficient. Neither depot nor fleet shortages were inferred merely from a timeout.

## 5. Does higher capacity help?

| Capacity | Fixed allocation | Best joint or hybrid score | Independent failures |
|---|---|---:|---:|
|5|Single visit impossible|24.0632|227.33|
|12|Single visit impossible|22.5794|209.85|
|16|Validated fixed route|22.5260|209.80|
|20|Validated fixed route|22.5260|209.80|

Both larger fixed-target MILPs timed out without incumbents. A separate seeded construction preserved every transfer and found two-route witnesses of 19.01 and 18.02 km respectively, each using six opening depot bikes. The fixed plan is therefore feasible for both tested larger capacities. The selected flexible 20-bike plan also passed at 16 bikes. This establishes feasibility for this case only. See [capacity results](optimization_capacity_sensitivity.csv).

## 6. Are fleet comparisons consistent?

With all other assumptions fixed, selected scores were 22.5981, 22.5794, 22.5794 and 22.5794 for one through four vehicles. The three- and four-vehicle incumbents alone scored 27.54 and 29.37. Revalidating the two-vehicle alternative removed this search artifact. The last two winners leave one and two vehicles idle. Additional vehicles might still improve the true optimum. The [fleet comparison](optimization_fleet_sensitivity.csv) does not price vehicles.

## 7. Is fast selection practical?

In-memory fast selection took a median 0.106 seconds and a maximum 0.255 seconds across the 27 cases in the full publication run. This excludes process startup, loading the handoff, offline evaluation and rendering. Fast uses three rounds and no solver. Standard allows 12 rounds and a 15-second targeted solve. Thorough adds 30 rounds and a 60-second run on the priority case. Extended adds 40 rounds and 180 seconds for diminishing-return analysis. Standard is a reasonable analytical starting point and 60 seconds is useful for difficult offline cases. No end-to-end interactive latency guarantee is implied.

## 8. Are road matrices available?

Yes. The [road comparison](optimization_road_comparison.csv) uses five directed FOSSGIS OSRM car tables retrieved on December 25, 2026 using public coordinates and unchanged hypothetical centroids. Of 1,904 ordered pairs including logical depot aliases, none were unreachable. Reverse-direction values differed for 1,792 ordered pairs. The largest [coordinate snap](optimization_refinement_snaps.csv) was 61.87 metres. None exceeded the illustrative 100 m screen. This does not certify parking, vehicle access or a legal warehouse.

San Francisco's selected order remained feasible. Total distance increased from 17.53 to 28.66 km and total vehicle time from 199.59 to 208.05 minutes. Individual road tours were 15.60 and 13.06 km, taking 110.05 and 98.00 minutes. Both start and return empty. The 28 km limit applies to each route. The revalidated road score was 22.9132 with a 1.27% gap. The other four cities selected zero movement under both matrices. No selected plan changed service or depot loading. Matrix times lack historical traffic and no polylines were requested. Straight links illustrate visit order only.

Road attribution © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [FOSSGIS OSRM](https://routing.openstreetmap.de/about.html) · [Fix the map](https://www.openstreetmap.org/fixthemap). The graph date was unavailable. The matrix is contemporary and does not reconstruct 2015 roads.

## 9. Did service gains hold up?

For the main benchmark, selected planning failures were 209.60 versus 275.07 at the historical start. The 512 independent draws gave 209.85 versus 275.28, a 23.77% reduction. The original greedy result was 221.00 and the archived joint incumbent gave 281.00. The internal and inventory-only benchmarks gave 211.78 and 207.99 without route guarantees. The selected plan made 63 pickups and 63 deliveries with no initial loading. Independent draws use the same empirical residual bank. This does not measure customer behavior, prove actual lost trips or validate a dispatch operation.

## 10. Is the handoff sufficient?

Yes for physical scenario accounting and prototype economic analysis. The [handoff](optimization_economic_handoff.md) separates travel, fixed stop work and handling for each validated plan. Operator stock conserves exactly. Unlinked customer endpoints, hypothetical depots, illustrative service times, midnight issue timing and remaining gaps still limit deployment. Approve economic inputs, fleet availability rules, acceptable gaps, planning horizons and realistic timing before making financial or operational decisions.
