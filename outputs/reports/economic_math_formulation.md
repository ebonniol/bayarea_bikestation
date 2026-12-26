# Monetary inventory and routing formulation

## Decisions

The [Phase 6 formulation](redistribution_math_formulation.md) defines the underlying physical model. Each city, date, model, baseline scenario, road matrix, capacity and cost profile defines an instance. Enumerate N available identical vehicles from zero to the configured maximum. N is fixed within a solve. The zero case evaluates the historical start and carries no dispatches.

At every eligible station i, exactly one binary z(i,q) selects q from zero through modeled capacity. With b initial bikes, the selected positive parts of b−q and q−b give pickup and delivery. Their sum H across stations counts handling events. An active visit occurs exactly when q differs from b. Hard service targets never truncate the domain. R and T sum the selected expected rental and return misses. P sums max(0, target−rate) over each station and endpoint using ratios of expected counts, with one for absent demand.

For each vehicle k, use binary use and directed arcs, binary visits, integer pickup and delivery assignments, integer arc loads bounded by Q times arc use, and continuous station-order variables. One departure and one terminal arrival per use, balanced incoming and outgoing visits and increasing station order ensure connectivity. A changed station must have one visit, with all its transfers assigned there. No reload, split or empty used route. Orders increase on every selected station arc using the n+1 relaxation for n stations.

Outgoing minus incoming load equals pickup minus delivery. Initial loads sum to S, bounded by available opening depot stock without reuse of returns. End stock equals opening stock minus S plus terminal loads. Together with station balances this conserves operator inventory. Bound each route's kilometres and minutes independently. D is total km. M sums minutes over all vehicles including arc travel, station setup, station pickup and delivery, origin loading and terminal unloading. U counts active vehicles. Labor uses M, not the longest route.

## Objective

For configured rates f, u, d, l, h, r, t, s and p in the [registry](economic_assumptions.md), minimize

    C = N f + U u + D d + M l / 60 + H h + R r + T t + S s + P p

All components are monetary. Operator expense is the first five terms. Customer penalty is R r + T t + P p. Depot preference S s remains separate. The builder assigns raw USD coefficients directly to inventory choices, use variables, arcs and loads. Every entry of the per-vehicle duration expression also receives the labor rate per minute. No reference scaling is used. The old normalized objective remains the default outside currency USD. The validator recomputes the route, duration, stock and candidate service terms and checks the variable score against solver values. Economic accounting reconstructs all nine terms independently.

## Search and bounds

The fixed availability term is added to every incumbent and valid lower bound after each solve. Identical variable problems differing only by availability reuse an exact solve. A second lower bound takes the smaller of no-dispatch cost and the sum of per-station minimum customer penalties plus one dispatch fee. This relaxes station coupling and all other nonnegative costs. Take the maximum of that bound and the available solver dual, then add N f. The zero fleet is exact. Structural bounds can be weak on short solves. Never transfer duals between different variable problems.

All executable alternatives are rechecked using the destination constraints. The search uses zero movement, compatible Phase 6.1 routes, monetary greedy appends, monetary local search, joint MILP incumbents and solutions from smaller fleets. Batch experiments exchange feasible station orders and signed quantities across profiles on the same network, date and model. Each reused route receives the minimum loading implied by the worst cumulative deficit. Every directed arc, duration, storage, fleet and load limit is rechecked. No outcome data enter selection. Local improvement considers single insertions, quantity changes, paired requests, removal, relocation and segment or vehicle exchanges. Pair screening can miss improvements and the search is not exhaustive.

Minimize recomputed total within N, breaking ties by used vehicles, S, D and ID. Across N choose minimum total then smaller N. A per-fleet relative gap is (feasible cost−lower bound)/max(abs(feasible cost),0.00001), clipped at zero for numerical noise. The full solution is certified only when all fleet bounds match or exceed the winning cost within USD 0.00001. Fleet separation compares other sizes only. A separated count can still have an unproven route. The common fleet minimizes summed daily feasible costs at one N with the same daily availability fee on both dates. Summed lower bounds are valid for this retrospective reset design.

## Independent uncertainty

Freeze all fleet winners before generating 512 common evaluation paths per compatible city-day and model from Phase 5.1 seed 95107. Verify sampled January–June source dates against the archived stream. The same block and event randomness is used for no action and the alternative. On each draw combine fixed operator and depot costs with endpoint penalties. If enabled, the aggregate floor is computed on expected fulfillment over the entire evaluation sample and held constant within that sample. Quantiles come from simulated totals. The strict benefit frequency compares paired costs. The standard error uses paired sample standard deviation divided by the square root of 512, conditional on the frozen library and floor estimate. The floor's own estimation uncertainty is excluded.

Pairwise break-even divides incremental non-endpoint expense by the corresponding positive reduction in misses. Holding return price fixed subtracts the avoided return penalty from the numerator before dividing by avoided rentals. Nonpositive denominators yield missing values. Fixed fee headroom divides the decrease in variable cost by added available vehicles. These comparisons do not establish a global switching boundary.
