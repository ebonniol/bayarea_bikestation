# Phase 6 | Which plans can actually move the bikes?

[Offline dashboard](redistribution_optimization_dashboard.html) · [Mathematics](redistribution_math_formulation.md) · [Assumptions and commands](redistribution_assumptions.md) · [Dictionary](redistribution_optimization_dictionary.md)

**Use the engine for controlled optimization experiments.** Retain the best validated planning alternative, including no action, when a solve stops early. A solver incumbent can be considerably worse than an available heuristic. No road travel, overnight execution or monetary benefit has been established.

## Scope and evidence

The four-second solve limit permitted 38 instances and 114 exact-formulation attempts in a 94.24 s run after a 4.24 s Redwood City smoke test. The 20 base cases cross five independent cities, two dates and two forecasting references. Another 18 configurations probe weekday sensitivity in San Jose and San Francisco. Every eligible opening quantity was available to the inventory model, including stations whose hard service set was empty. July 8 remains excluded across both models. See [attempts](optimization_solver_benchmarks.csv) and [policy results](optimization_model_comparison.csv).

| Model | Proven optimal | Time limit with plan | Time limit without plan | Infeasible |
|---|---:|---:|---:|---:|
| Inventory |38|0|0|0|
| Fixed routing |24|2|0|12|
| Joint |24|12|2|0|

Automatic fallback used HiGHS after Windows Application Control blocked the Gurobi native library under both accounts. License eligibility and cross-solver agreement remain unverified. All returned solutions passed independent checks. The two missing joint incumbents were the five-bike and zero-stock San Francisco weekday scenarios. No infeasibility inference follows from those timeouts.

## What routing changed

In 11 San Francisco sequential failures at least one fixed transfer exceeded the one-visit vehicle capacity. For example, instance 25 requires 15 at one station versus 12 available. Adding more identical vehicles, changing loading order or expanding depot stock cannot alone remove that obstruction. A larger carrying capacity or a separately approved revisit policy would be necessary to preserve those targets. The twelfth failure was the San Jose epsilon case under a combined 4 km budget and service-only targets. No constraints were relaxed. The original targets are retained under the allocation policy.

On August 25, the primary San Jose fixed plan traveled 3.52 km and reduced independently simulated failures from 1.006 to 0.301. Its planning score was 0.169. The proven joint solution kept initial stocks for a score of 0.109. Here the preference for lower handling and distance outweighed a small absolute improvement. Redwood City and Palo Alto had zero simulated baseline failures that day. Mountain View averaged 0.252. All three cities selected no moves in both routed formulations.

### San Francisco · August 25 · hurdle · base

|Policy|Independent failures|km|Gross initial load|Planning score|
|---|---:|---:|---:|---:|
|Initial|275.28|—|—|27.787|
|Phase 5.1 internal|211.78|—|—|22.317|
|Inventory relaxation|207.99|—|—|21.943|
|Sequential|infeasible|—|—|—|
|Joint incumbent|281.00|2.13|0|28.473|
|Greedy|221.00|20.45|0|23.469|

The first three rows omit routing terms. The initial allocation can also be implemented with no vehicle activity. The raw joint incumbent increased simulated failures and scored worse than doing nothing. The greedy plan scored about 1.04 above the joint lower bound of 22.43. It used one vehicle, visited 15 stations, peaked at 12 bikes and took 148.36 modeled minutes. It picked up and delivered 42 bikes, recording 84 handling events. The resulting 19.72% simulated reduction leaves little time margin. For Poisson history, initial and greedy failures were 304.92 and 243.63. These are separate model-specific scenario evaluations.

On July 4, hurdle baseline failures were only 14.40. Sequential routing achieved 6.57 failures in 11.67 km with three opening depot bikes and a 1.1% reported gap. The time-limited joint solution achieved 7.71 in 13.18 km with five opening bikes. Greedy achieved 10.64 in 4.22 km without depot loading. Its lower preference score favored less travel at the expense of service. Joint optimization can reproduce any feasible sequential plan mathematically. Finite solve times explain why the returned incumbent need not do so.

## Sensitivities

- Of 38 nonzero routed policy records, 32 used no initial depot bikes. Such routes must pick up first. A synthetic one-bike test demonstrates that reversing the order requires one depot bike and adds both loading and return handling. Initial stock cannot always be eliminated for a fixed order.
- In the weekday San Francisco case the one-vehicle joint incumbent gave 213.21 failures over 12.31 km. The two-vehicle feasible set includes that plan. Differences in search progress preclude inferring that fewer vehicles are better. The five-bike greedy case yielded 232.80 failures. A 25-minute limit gave 251.74 greedy failures and a 4 km per-route limit gave 237.40.
- The high loading penalty preserved the zero-load greedy result. The service-focused profile used four initial bikes and 45.36 km across routes for 213.47 failures. The 4 km combined epsilon case gave 266.88 greedy failures in 3.92 km. These comparisons do not identify an economic optimum.
- [Trade-offs](optimization_tradeoffs.csv) mark observed nondominance on planning failures, distance, initial loads and handling within matched physical conditions. Equal points can coexist. This is a finite sample with time-limited solutions and does not certify the full integer frontier. Post-solve evaluation was never used to tune decisions.

## Reliability and next decisions

Each policy was frozen before regenerating its 512 conditional evaluation draws. Residual dates matched the archived evaluation stream and historical-start and internal-policy results matched the earlier evaluation. Customer endpoints remain unlinked, with unresolved negative implied transit inventory in earlier simulations. Every operator movement conserves bikes across stations, depot and vehicles. The two accounting questions are distinct.

Before operational use, obtain a directed road matrix and accessible depot locations, validate handling times and dispatch timing, and approve service priorities and physical stock rules. Before economic work, establish acceptable optimality gaps and solver access. Compare stronger incumbents and longer solves in San Francisco. This phase did not estimate economic fleet size or deploy routes.
