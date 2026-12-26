# Phase 7 | When does redistribution justify its cost?

[Precomputed dashboard](economic_optimization_dashboard.html) · [Formulation](economic_math_formulation.md) · [Illustrative rates](economic_assumptions.md) · [Dictionary](economic_parameter_dictionary.md) · [Application interface](economic_application_handoff.md)

**One available and dispatched vehicle is the preferred San Francisco weekday configuration under the central assumptions.** Its modeled benefit is $197.85 on planning demand and $195.93 on independent draws. This measures operating expenses plus assumed customer penalties. It is not operator profit or evidence of actual savings.

## 1. Value of redistribution

San Francisco, August 25, 2015, hurdle forecast, directed road matrix, 12-bike capacity. The best validated monetary plan visits 19 stations in 17.43 km, with 56 pickups, 56 deliveries and no opening depot bikes. It takes 149.66 modeled minutes, leaving only about 21 seconds under the 150-minute cap. Even a small delay could invalidate the route.

| Daily planning quantity | No fleet | One vehicle |
|---|---:|---:|
| Expected rental failures |115.28|81.13|
| Expected return failures |159.79|131.56|
| Fleet availability and dispatch |$0|$48.00|
| Mileage and labor |$0|$71.94|
| Service penalties |$1,330.83|$1,013.04|
| Total objective |$1,330.83|$1,132.98|

The $317.79 reduction in modeled service penalties exceeds $119.94 additional expenses. The resulting 14.87% reduction in the objective excludes actual fare recovery, ownership decisions and measured customer welfare.

## 2–3. Fleet availability and dispatch

[All 145 fleet comparisons](economic_fleet_comparison.csv) cover 29 experiments with zero through four available vehicles. Central planning costs for N=0 through 4 were $1,330.83, $1,132.98, $1,172.98, $1,212.98 and $1,252.98. Every positive size dispatched one vehicle. The next-best competing fleet lower bound was $1,168.83, above the best validated one-vehicle result. The one-vehicle routing bound was $1,130.46, leaving a 0.223% route gap. The fleet count is separated from competitors even though the exact route optimum remains unknown.

The independent city runs preferred no fleet for Redwood City, Palo Alto, Mountain View and San Jose on August 25. San Francisco on July 4 also preferred no action. The Poisson weekday comparison selected one, with $194.03 independent modeled benefit and overlapping fleet bounds. The separate geodesic benchmark projected $201.43 planning benefit compared with $197.85 by road.

A [fixed fleet across the two San Francisco dates](economic_common_fleet.csv) prefers one available vehicle. It dispatches only on August 25. Two-day cost is $1,243.54 against $1,401.39 for zero available. The additional $40 relative to flexible daily availability pays for an idle holiday. This retrospective example assumes daily resets and is not a continuous or prospective fleet study.

## 4. Sensitivity and break-even

[Profiles](economic_sensitivity.csv) retain one vehicle on the busy weekday under both low and high operating bundles. Planning benefit falls from $266.02 to $68.12. The low service valuation of $1 per failed endpoint favors no action. At $2 each, a reoptimized route costs $9.83 less than no action during planning and $8.54 less on average in evaluation, with a positive difference on 66.4% of draws.

For the central fixed route versus no fleet, the [pairwise threshold](economic_break_even.csv) is $1.923 per avoided endpoint if both have identical value. Holding the return penalty at $4 instead gives a $0.206 break-even rental penalty. The additional availability cost that exhausts the margin is $197.85 above the current $40, giving a $237.85 total daily fee ceiling for this plan.

The [availability sweep](economic_availability_sweep.csv) reselects N using each fleet's variable objective and shifted bound. The central result favors one at $230. At $238 the best observed choice is zero but one remains competitive by bounds. At $250 zero is certified. Under the $20/$20 service profile the observed switch between two and one occurs between $29 and $30 per vehicle-day. The corresponding second-vehicle headroom is about $29.82. In the low operating bundle the switch lies between $0.50 and $1. Both switches have overlapping bounds. No sampled central increment from two to three justified a positive fee. A third vehicle cannot be ruled out in every profile.

## 5. Monetary reoptimization

Repricing the earlier two-vehicle road selection costs $1,197.17 at its original fleet size. The best feasible rescored earlier portfolio across fleet sizes costs $1,158.12. The new monetary plan improves on that portfolio by $25.14. The winning one-vehicle local search even improved on the new time-limited monetary MILP incumbent of $1,133.16. Earlier route IDs are recorded for compatible alternatives. A selected route may have originated in another profile, but it is always checked at destination prices and constraints.

## 6–7. Depot use and capacity

All 29 preferred plans loaded zero bikes at departure. Removing the opening stock and varying its penalty from $0 to $20 produced no additional central benefit. Initial loading could matter for other orders. No general claim about eliminating depot inventory follows.

At equal operating rates, 5-, 12-, 16- and 20-bike best daily costs were $1,224.99, $1,132.98, $1,132.98 and $1,128.60. A 20-bike vehicle saved only $4.39 relative to the best 12-bike plan, the observed daily premium headroom. With the configured price premium its cost rose to $1,162.45, or $29.46 above the 12-bike reference. The [capacity comparison](economic_capacity_comparison.csv) does not establish a purchasing case.

## 8–9. No action and uncertainty

The independent stream gave 82.26 rental and 130.96 return failures on the central plan, versus 116.07 and 159.21 without redistribution. Evaluated fulfillment reached 93.53% and 90.01%. Total cost averaged $1,137.33 with 5th and 95th percentiles $853.04 and $1,567.54. The plan beat no action on 97.27% of paired draws. The mean benefit's Monte Carlo standard error was $3.59. These are conditional on the historical residual library and fixed prices. [Evaluation](economic_independent_evaluation.csv) includes every frozen fleet winner. The independent draws never chose fleet size.

Seven of 29 full objectives were certified to USD 0.00001, including six no-action outcomes and the equal-cost 20-bike case. Seven more had separated fleet counts but uncertified routes. Fifteen retained competing fleet bounds, including Poisson, geodesic, zero stock, capacities 5 and 16, free fleet, dispatch, mileage, labor, priority, rental, return, both depot penalty changes and the floor case. Inspect competing sizes in the sensitivity table.

[Solver diagnostics](economic_solver_benchmarks.csv) cover 108 distinct final positive-fleet solves. HiGHS proved 17, reached time limits with 35 incumbents and returned no plan in 56. All instances retained independently checked routes or a zero-action fallback. Bounds can be weak. The maximum tested fleet was never a strict winner, so the range was not expanded.

## 10. Readiness and limits

The interface is appropriate for a Phase 8 prototype showing precomputed choices and bounded recalculation. Present prices, gap, feasibility and scenario provenance together. Get approval for costs, service values, acceptable gaps, route slack and timing before operational interpretation. Matching Phase 5.1 latent-demand and reduced-dock curves are unavailable. Those experiments are explicitly deferred. Vehicle capacity experiments change only the redistribution vehicle.

The primary forecast is weather-free. Completed trips censor latent demand, unrecorded redistribution can alter observed stocks and registered capacity may differ from usable docks. Missing or invalid openings preclude execution, including July 8. Independent arrival and departure forecasts cannot ensure physical conservation of customer trips. Operator movements conserve bicycles exactly. Depots are hypothetical. Road matrices are contemporary, not historical. Vehicle limits and service times are illustrative. Midnight decisions assume instantaneous day-start repositioning, one visit per station and no demand during transfers. They cannot justify routes finished before forecast issue. Time-limited solutions may be approximate and the economic coefficients are unverified.

Future work remains separate. Use app interactions, station searches, failed unlocks and abandoned attempts to estimate latent demand. Model substitution between nearby stations. Reconstruct individual bicycle histories from bike_id, origin, destination and timestamps. Investigate gaps as possible unrecorded relocation without treating discrepancies as proof. Obtain condition, maintenance and repair records to assess bicycle availability and reliability. Investigate maintenance-aware redistribution, origin-destination-linked customer demand and bicycle conservation, dynamic intraday redistribution and validated weather-dependent forecasts.

Road data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) via [FOSSGIS OSRM](https://routing.openstreetmap.de/about.html) · [Fix the map](https://www.openstreetmap.org/fixthemap). No road geometry is inferred.
