# Static city redistribution model

One problem fixes a date, city, reference model, baseline scenario, planning curves, travel matrix and operating profile. The implementation uses one sparse coefficient matrix in [optimization_model.py](../../src/optimization_model.py). The inventory model, fixed-target routing model and joint model share the same inventory constraints.

## Station choices

Let I be eligible stations and V identical available vehicles. Each station i starts with bᵢ bikes and capacity Kᵢ. For each integer q in 0 through Kᵢ, binary zᵢq selects a planning record. Require ∑q zᵢq = 1. The selected inventory is yᵢ = ∑q q zᵢq. For any column f, write Fᵢ(f) = ∑q fᵢq zᵢq.

Use the following linear expressions, which are integer-valued by one-hot selection.

- Pickup pᵢ = Fᵢ(max(bᵢ−q,0)).
- Delivery dᵢ = Fᵢ(max(q−bᵢ,0)).
- Visit vᵢ = 1−zᵢ,bᵢ.

This gives yᵢ = bᵢ+dᵢ−pᵢ and excludes simultaneous pickup and delivery. Keep options outside every hard service set. With opening depot stock B and optional storage C, require B−C ≤ ∑ᵢ(yᵢ−bᵢ) ≤ B, omitting the lower bound without storage. Net depot issues and receipts for allocation alone are the positive and negative parts of that sum. No vehicle loading is inferred from this relaxation.

## Routing

Use logical origin 0 and terminal −1 at the same coordinate. A contains reachable arcs from origin to stations, between distinct stations and from stations to terminal. Delete unchanged stations in fixed routing and fix the chosen z variables by equality. Joint routing retains all stations and all choices. For each vehicle k use binary use uₖ, visits vᵢₖ and arcs xᵢⱼₖ. Arc loads Lᵢⱼₖ and station transfers pᵢₖ,dᵢₖ are nonnegative integers. Let Q be bicycle capacity.

1. Outgoing origin and incoming terminal arc sums each equal uₖ. Order use flags nonincreasingly to break vehicle symmetry. No direct depot arc exists.
2. Incoming and outgoing station arc sums each equal vᵢₖ. Require ∑ₖ vᵢₖ = vᵢ, ∑ₖ pᵢₖ = pᵢ and ∑ₖ dᵢₖ = dᵢ. Bound transfers by pᵢₖ+dᵢₖ ≤ Q vᵢₖ, pᵢₖ ≤ bᵢ and dᵢₖ ≤ Kᵢ−bᵢ. Each changed station is visited once and every visit moves stock.
3. Require Lᵢⱼₖ ≤ Q xᵢⱼₖ. Outgoing minus incoming load at a station equals pᵢₖ−dᵢₖ. Define sₖ and rₖ as the outgoing origin and incoming terminal load sums. Consequently each lies in [0,Q uₖ]. Require ∑ₖ sₖ ≤ B. End stock B−∑ₖ sₖ+∑ₖ rₖ equals B−∑ᵢ(yᵢ−bᵢ) by telescoping. Returns cannot fund other starts.
4. For n routing stations, continuous order variables hᵢₖ lie in [0,n]. For each station arc require hᵢₖ−hⱼₖ+(n+1)xᵢⱼₖ ≤ n. A selected arc raises order by at least one, eliminating disconnected cycles even with balanced loads.
5. For arc kilometres a and travel minutes t, Dₖ = ∑ aᵢⱼ xᵢⱼₖ ≤ km_limit uₖ. Route minutes equal ∑ tᵢⱼ xᵢⱼₖ + stop ∑ vᵢₖ + pickup ∑ pᵢₖ + delivery ∑ dᵢₖ + load sₖ + unload rₖ. Bound by minutes_limit uₖ. The optional epsilon experiment adds ∑Dₖ ≤ budget.

## Preference score

Minimize ∑ⱼ wⱼ componentⱼ/referenceⱼ. Weights must be finite, nonnegative and not all zero. Reject nonpositive or nonfinite references. Use the same references across all solutions.

|Component|Definition|Reference|Base weight|
|---|---|---:|---:|
|D|Sum of route kilometres|10|0.30|
|R|Sum of selected expected rental failures|10|1|
|T|Sum of selected expected return failures|10|1|
|H|Sum of absolute station changes|20|0.15|
|P|Sum of positive shortfalls below 95% for each endpoint's demand-weighted fulfillment|1|0.10|
|S|Sum of initial vehicle loads|6|0.25|

P adds a modest service-floor preference to count penalties, deliberately emphasizing relative service at quieter stations. H counts both handling events for a direct transfer. Inventory-only scoring omits D and S. Fixed routing keeps the chosen inventory score constant. Joint routing trades all terms simultaneously. Scores are dimensionless and comparable only within one preference profile and scope.

## Computation and checks

The shared builder passes the same rows to Gurobi or SciPy MILP with HiGHS. This run used HiGHS, seed 610, one solver thread, four seconds per solve and zero requested relative gap. Variable counts separate binary and general integer columns. Continuous order columns are the remainder. Bounds and gaps can be unavailable. A time limit is never a proof. Incumbents undergo matrix feasibility and integrality checks at 1e−5 before discrete extraction. Independent replay verifies connected routes, load arithmetic, operating limits, stock conservation and objective agreement. A failed check aborts publication.

The additional greedy benchmark appends the single feasible transfer with greatest positive incremental planning score improvement including the return leg. It reserves initial stock across vehicles, can start with a delivery and closes each vehicle at the depot. It can miss beneficial pairs or longer sequences and gives no optimality certificate. No sequential target is relaxed.
