# Inventory refinement and optimization readiness

[Standalone analysis](inventory_optimization_readiness.html) · [Interface](inventory_optimization_handoff.md) · [Types and counts](inventory_optimization_schema.md)

## 1. Stability of original targets

The first 128 planning draws reproduced every baseline feasible set and heuristic target. Against the final adaptive sample, 27.2% of hurdle sets changed and 1.2% switched feasibility. Exact boundaries remain uncertain. Below, MAE and signed quantity changes use only pairs with two nonempty sets. Boundary is the larger absolute endpoint change in bikes. Gaps average absolute candidate differences within stations.

| model | station_days | changed_share | flip_share | choice_changed | mean_boundary | max_boundary | delivery_mae | pickup_mae | delivery_delta | pickup_delta | loss_gap | rental_probability_gap | return_probability_gap | tail_gap | mean_max_se |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hurdle | 4270 | 0.2724 | 0.0119 | 0.1166 | 0.3782 | 3.0000 | 0.0552 | 0.0294 | -19.0000 | -17.0000 | 0.1144 | 0.0100 | 0.0087 | 0.3770 | 0.1150 |
| poisson_history | 4270 | 0.2674 | 0.0077 | 0.1155 | 0.3823 | 3.0000 | 0.0453 | 0.0322 | -11.0000 | -11.0000 | 0.1287 | 0.0101 | 0.0088 | 0.4153 | 0.1237 |

## 2. Sensitive stations

Weekends account for 16 of the 18 network days that failed the stop test, compared with two of 43 eligible weekdays. The weekend bank has only 51 historical dates versus 129 weekdays. This association does not establish a cause.

These hurdle stations had the largest shares of changed sets. Near a probability cutoff even a one-bike shift can change the recommended move. The four-date pilot covered every city, all station sizes and activity levels, July 4, two weekdays including August 25 (highest original expected hurdle rentals), and August 9. It included 447 feasible and 113 infeasible final station-model-days.

| station_id | city | changed_share | flip_share | mean_boundary | max_boundary |
| --- | --- | --- | --- | --- | --- |
| 68 | San Francisco | 0.7705 | 0.0164 | 0.8000 | 2.0000 |
| 67 | San Francisco | 0.6721 | 0.0164 | 0.7667 | 3.0000 |
| 46 | San Francisco | 0.6393 | 0.0000 | 0.6393 | 1.0000 |
| 47 | San Francisco | 0.6393 | 0.1803 | 0.6667 | 2.0000 |
| 66 | San Francisco | 0.5902 | 0.0000 | 0.6066 | 2.0000 |

## 3. Computational practicality

Smoke took 6.0 s and the forced four-level pilot 17.2 s. The full batch took 229.5 s with peak process working set 847 MiB. Both models share one count per network day. The table counts flagged stations separately from network stop decisions. Reaching the cap without passing remains unresolved.

| model | draws | days_used | flagged | failed_days |
| --- | --- | --- | --- | --- |
| hurdle | 256.0000 | 8 | 209.0000 | 0 |
| hurdle | 512.0000 | 21 | 418.0000 | 0 |
| hurdle | 1,024.0000 | 32 | 494.0000 | 18 |
| poisson_history | 256.0000 | 8 | 211.0000 | 0 |
| poisson_history | 512.0000 | 21 | 422.0000 | 0 |
| poisson_history | 1,024.0000 | 32 | 496.0000 | 18 |

Successive nested comparisons below only include days reaching each level. The sample composition changes. The pilot compared the same dates at every level. Increasing draws reduces simulation noise conditional on 180 days of history. It cannot resolve limited historical diversity.

| model | draws | station_days | changed_share | flip_share | loss_gap | tail_gap | mean_max_se |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hurdle | 256 | 4270 | 0.2222 | 0.0108 | 0.0918 | 0.2982 | 0.1752 |
| hurdle | 512 | 3710 | 0.1833 | 0.0067 | 0.0649 | 0.2105 | 0.1212 |
| hurdle | 1024 | 2240 | 0.1621 | 0.0045 | 0.0396 | 0.1507 | 0.0771 |
| poisson_history | 256 | 4270 | 0.2141 | 0.0073 | 0.1026 | 0.3316 | 0.1877 |
| poisson_history | 512 | 3710 | 0.1693 | 0.0024 | 0.0684 | 0.2358 | 0.1295 |
| poisson_history | 1024 | 2240 | 0.1478 | 0.0004 | 0.0437 | 0.1470 | 0.0815 |

## 4. Frozen policy evaluation

Original internal moves reduced combined simulated failures by 28.35% on new draws versus the prior 28.6% estimate. The refined allocation avoided fewer than one additional expected failure across the period. There is no material performance advantage demonstrated here. Compare this with the planning and replay rows below. Replay uses recorded completions, which censor demand. Evaluation resamples the same historical library and cannot establish real-world benefits. The CSV includes Poisson history, failure probabilities, mean station-day P95, closing inventory, movement and city balance.

| role | policy | failures | reduction | rental_rate | return_rate | imbalanced_city_days |
| --- | --- | --- | --- | --- | --- | --- |
| evaluation | initial | 11,590.7754 | 0.0000 | 0.9174 | 0.9022 | 0.0000 |
| evaluation | old_ideal | 8,016.2578 | 0.3084 | 0.9494 | 0.9259 | 131.0000 |
| evaluation | old_internal | 8,305.2598 | 0.2835 | 0.9438 | 0.9270 | 0.0000 |
| evaluation | refined | 8,304.3301 | 0.2835 | 0.9437 | 0.9271 | 0.0000 |
| planning | initial | 11,591.8945 | 0.0000 | 0.9174 | 0.9023 | 0.0000 |
| planning | old_ideal | 8,016.5801 | 0.3084 | 0.9494 | 0.9259 | 131.0000 |
| planning | old_internal | 8,306.9023 | 0.2834 | 0.9438 | 0.9270 | 0.0000 |
| planning | refined | 8,306.6924 | 0.2834 | 0.9437 | 0.9270 | 0.0000 |
| replay | initial | 9,965.0000 | 0.0000 | 0.9300 | 0.9118 | 0.0000 |
| replay | old_ideal | 7,440.0000 | 0.2534 | 0.9530 | 0.9289 | 131.0000 |
| replay | old_internal | 7,612.0000 | 0.2361 | 0.9486 | 0.9306 | 0.0000 |
| replay | refined | 7,593.0000 | 0.2380 | 0.9487 | 0.9308 | 0.0000 |

## 5. Objective sensitivity

Separate thresholds require each endpoint to pass independently. Joint 90 requires a day without either failure. Weighted uses 95% fulfillment for each endpoint. Loss cap allows one expected failure per endpoint. Soft keeps every opening. Stricter cutoffs can shrink summed deliveries by dropping infeasible rows from that subtotal even with unchanged underlying demand. External minima cover only complete cities with contiguous feasible sets.

| model | criterion | eligible | infeasible | deliveries | pickups | supply | exact_days | additions | removals |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hurdle | joint_90 | 4,270.0000 | 1,339.0000 | 846.0000 | 504.0000 | 13,265.0000 | 244.0000 | 0.0000 | 0.0000 |
| hurdle | loss_cap | 4,270.0000 | 652.0000 | 1,393.0000 | 1,061.0000 | 20,837.0000 | 244.0000 | 0.0000 | 0.0000 |
| hurdle | separate_90 | 4,270.0000 | 1,135.0000 | 1,410.0000 | 765.0000 | 13,662.0000 | 244.0000 | 0.0000 | 0.0000 |
| hurdle | separate_95 | 4,270.0000 | 1,421.0000 | 1,015.0000 | 570.0000 | 11,613.0000 | 244.0000 | 0.0000 | 0.0000 |
| hurdle | separate_99 | 4,270.0000 | 1,821.0000 | 1,254.0000 | 441.0000 | 8,232.0000 | 165.0000 | 0.0000 | 0.0000 |
| hurdle | soft | 4,270.0000 | 0.0000 | 0.0000 | 0.0000 | 35,458.0000 | 305.0000 | 0.0000 | 0.0000 |
| hurdle | weighted | 4,270.0000 | 418.0000 | 1,790.0000 | 1,261.0000 | 16,976.0000 | 255.0000 | 0.0000 | 0.0000 |

## 6. Flexible station service

All 4,270 eligible station-days per model retain the full integer domain including service-infeasible stations. All 1,135 primary hard-service failures occurred in San Francisco, out of 2,135 eligible San Francisco station-days. A weighted 95% fulfillment rule leaves 418 infeasible station-days network-wide, while a joint 90% clean-day requirement leaves 1,339. Soft penalties preserve all choices. A null external bound means the hard-service interval calculation is unavailable. No depot quantity follows from that null.

| city | exact_days | infeasible | delivery | pickup | transferred | external_min |
| --- | --- | --- | --- | --- | --- | --- |
| Mountain View | 61.0000 | 0.0000 | 64.0000 | 35.0000 | 80.0000 | 0.0000 |
| Palo Alto | 61.0000 | 0.0000 | 5.0000 | 4.0000 | 8.0000 | 0.0000 |
| Redwood City | 61.0000 | 0.0000 | 8.0000 | 0.0000 | 8.0000 | 0.0000 |
| San Francisco | 0.0000 | 1,135.0000 | 1,300.0000 | 634.0000 | 3,570.0000 | — |
| San Jose | 61.0000 | 0.0000 | 33.0000 | 92.0000 | 103.0000 | 0.0000 |

## 7. Handoff readiness

Ready for a constrained allocation prototype using exact discrete curves. The 70 stale July 8 starts are explicitly ineligible per model. The export does not supply route travel times, vehicle loads, depot policy or a validated execution window. Approve trade-off weights, service criteria, handling of unstable recommendations and permitted external stock before operational use.

## 8. Unresolved limitations

Independent endpoints can violate network bicycle conservation. Original negative implied transit shares were 24.45% for hurdle and 24.95% for Poisson history. No artificial balancing or blocked-return removal was applied. Internal operator movements conserve stock exactly within each city. Midnight allocations are instantaneous benchmarks. Validate earlier forecasts or timed operations before claiming overnight execution.
