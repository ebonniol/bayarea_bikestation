# Inventory readiness | historical run

[Offline explorer](inventory_simulation_dashboard.html) · [Data dictionary](inventory_simulation_dictionary.md) · [Assumptions](inventory_scenario_config.md)

## Study design

The historical run reuses the known July–August 2015 test period. It is an operational backtest, not a new holdout. January–June provides earlier deterministic comparisons and the model-specific residual bank. No model was refit. At midnight each station resets to an eligible historical opening. All later historical readings are reserved for evaluation. Customer events are endpoint requests. Simulated failures cannot measure historical lost rides.

| period | reason | station_days | silent_hours | idle_days | opening_mismatches | max_age_s | polls | empty_polls | full_polls |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| test | missing_or_stale | 70 | 70.0000 | 0.0000 | — | 898 | 93,240.0000 | 598.0000 | 361.0000 |
| test | valid | 4270 | 0.0000 | 42.0000 | 239.0000 | 59 | 6,141,030.0000 | 51,985.0000 | 27,144.0000 |
| validation | clock | 70 | 70.0000 | 1.0000 | 2.0000 | 59 | 96,600.0000 | 117.0000 | 98.0000 |
| validation | missing_or_stale | 4 | 75.0000 | 0.0000 | — | 183238 | 1,227.0000 | 67.0000 | 0.0000 |
| validation | valid | 12596 | 293.0000 | 189.0000 | 508.0000 | 59 | 18,105,520.0000 | 174,796.0000 | 97,737.0000 |

Opening eligibility requires an ordinary day and a nonnegative usable boundary snapshot at most 120 seconds old, with positive effective capacity and bikes within registered capacity. Unusable openings are excluded without substitution. Seven consecutive zero-activity dates trigger review only. The March clock gap excludes the entire affected day. The last label of August has no September boundary. Missing comparison snapshots stay missing.

## Historical and forecast inventory

| model | method | station_days | mae | rmse | bias | end_mae | max_error | coverage90 | miss_rental | miss_return |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hurdle | arrivals | 4270 | 1.7833 | 3.0729 | 0.0312 | 2.6685 | 4.8470 | — | 2,850.0279 | 5,071.1083 |
| hurdle | departures | 4270 | 1.8284 | 3.2020 | 0.3637 | 2.7457 | 4.9407 | — | 4,331.8526 | 4,297.6676 |
| hurdle | mc | 4270 | 1.6937 | 2.9074 | 0.1323 | 2.4575 | 4.7010 | 0.8484 | 5,286.2734 | 6,284.9062 |
| observed | replay | 4270 | 1.1964 | 2.6635 | 0.0828 | 2.0165 | 3.3665 | — | 4,409.0000 | 5,556.0000 |
| poisson_history | arrivals | 4270 | 1.8119 | 3.1037 | 0.0014 | 2.7023 | 4.9103 | — | 3,406.1841 | 5,629.8949 |
| poisson_history | departures | 4270 | 1.8621 | 3.2524 | 0.3747 | 2.7458 | 5.0206 | — | 5,124.5110 | 4,817.8112 |
| poisson_history | mc | 4270 | 1.7115 | 2.9302 | 0.1472 | 2.4552 | 4.7410 | 0.8451 | 5,894.7188 | 6,783.3281 |

All errors compare simulated active closing stock to the next usable opening, including midnight across days. Historical replay uses cleaned endpoint minutes. At identical station minutes rentals precede returns. There are 53,724 endpoints beyond the first in tied station-minutes across the input period. Poll alignment, capacity changes, maintenance and unrecorded actions can contribute to discrepancies. No cause is assigned to residuals. The fractional simulations process all requests on one side before the other, explicitly accounting for both unmet quantities.

## Day-start comparisons

| model | method | policy | miss_rental | miss_return | rate_rental | rate_return | p_empty | p_full | p_miss_rental | p_miss_return | operator_add | operator_remove |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hurdle | mc | ideal | 3,218.1016 | 4,752.7969 | 0.9498 | 0.9261 | 0.1567 | 0.1454 | 0.1143 | 0.1021 | 4,239.0000 | 3,424.0000 |
| hurdle | mc | initial | 5,286.2734 | 6,284.9062 | 0.9175 | 0.9022 | 0.1899 | 0.1710 | 0.1583 | 0.1445 | 0.0000 | 0.0000 |
| hurdle | mc | internal | 3,576.1953 | 4,682.5312 | 0.9442 | 0.9272 | 0.1694 | 0.1381 | 0.1248 | 0.0977 | 3,806.0000 | 3,806.0000 |
| hurdle | policy_replay | ideal | 2,961.0000 | 4,479.0000 | 0.9530 | 0.9289 | 0.1532 | 0.1340 | 0.1117 | 0.0948 | 4,239.0000 | 3,424.0000 |
| hurdle | policy_replay | initial | 4,409.0000 | 5,556.0000 | 0.9300 | 0.9118 | 0.1888 | 0.1590 | 0.1450 | 0.1262 | 0.0000 | 0.0000 |
| hurdle | policy_replay | internal | 3,240.0000 | 4,372.0000 | 0.9486 | 0.9306 | 0.1700 | 0.1255 | 0.1248 | 0.0904 | 3,806.0000 | 3,806.0000 |
| poisson_history | mc | ideal | 3,700.3906 | 5,063.8281 | 0.9436 | 0.9230 | 0.1679 | 0.1525 | 0.1240 | 0.1087 | 4,384.0000 | 3,698.0000 |
| poisson_history | mc | initial | 5,894.7188 | 6,783.3281 | 0.9101 | 0.8968 | 0.1952 | 0.1778 | 0.1645 | 0.1521 | 0.0000 | 0.0000 |
| poisson_history | mc | internal | 4,011.3672 | 5,006.9844 | 0.9388 | 0.9238 | 0.1775 | 0.1456 | 0.1315 | 0.1049 | 4,053.0000 | 4,053.0000 |
| poisson_history | policy_replay | ideal | 3,020.0000 | 4,495.0000 | 0.9520 | 0.9286 | 0.1616 | 0.1319 | 0.1148 | 0.0951 | 4,384.0000 | 3,698.0000 |
| poisson_history | policy_replay | initial | 4,409.0000 | 5,556.0000 | 0.9300 | 0.9118 | 0.1888 | 0.1590 | 0.1450 | 0.1262 | 0.0000 | 0.0000 |
| poisson_history | policy_replay | internal | 3,245.0000 | 4,397.0000 | 0.9485 | 0.9302 | 0.1773 | 0.1241 | 0.1251 | 0.0892 | 4,053.0000 | 4,053.0000 |

The mc rows evaluate opening choices on the same simulated draws used to construct the target sets. These are in-sample scenario comparisons. Policy replay freezes each allocation first, then applies historical completed trips in timestamp order. No customer substitution or induced trips are assumed. Observed poll counts in the coverage table measure availability separately. Empty/full hours elsewhere are counts of hourly endpoints, never exact durations.

## Opening requirements

For fixed K, include zero in cumulative net C. The integer envelope runs from ceil(−min C) to floor(K−max C). It ignores intermediate peaks. Enumerating all starts under both fractional orders tests the approximation. The last column counts station-days with some feasible start in each order, which may differ.

| model | station_days | envelope_ok | departures_first_ok | arrivals_first_ok | both_ok |
| --- | --- | --- | --- | --- | --- |
| hurdle | 4270 | 4,068.0000 | 4,008.0000 | 4,027.0000 | 3,995.0000 |
| poisson_history | 4270 | 4,075.0000 | 3,963.0000 | 4,009.0000 | 3,941.0000 |

| model | rental_threshold | return_threshold | station_days | infeasible | no_move | intervention | required_in | required_out | supply |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hurdle | 0.9000 | 0.9000 | 4270 | 1,156.0000 | 2,507.0000 | 607.0000 | 1,353.0000 | 795.0000 | 13,644.0000 |
| hurdle | 0.9500 | 0.9500 | 4270 | 1,391.0000 | 2,284.0000 | 595.0000 | 1,109.0000 | 591.0000 | 11,659.0000 |
| hurdle | 0.9900 | 0.9900 | 4270 | 1,747.0000 | 1,876.0000 | 647.0000 | 1,230.0000 | 485.0000 | 8,650.0000 |
| poisson_history | 0.9000 | 0.9000 | 4270 | 1,187.0000 | 2,516.0000 | 567.0000 | 1,259.0000 | 723.0000 | 13,701.0000 |
| poisson_history | 0.9500 | 0.9500 | 4270 | 1,419.0000 | 2,307.0000 | 544.0000 | 996.0000 | 564.0000 | 11,740.0000 |
| poisson_history | 0.9900 | 0.9900 | 4270 | 1,748.0000 | 1,902.0000 | 620.0000 | 1,229.0000 | 446.0000 | 8,734.0000 |

Each threshold concerns the probability of avoiding any missed request of that type all day. These illustrative thresholds do not represent established service commitments. An empty set flags a potential need for intraday intervention. The full integer sets and loss curves remain available, including infeasible cases.

| model | city | city_days | exact_days | infeasible | required_in | required_out | extra_supply | external_in | external_out | transfers | unmet_in | unmet_out | outside_set |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hurdle | Mountain View | 61 | 61.0000 | 0.0000 | 67.0000 | 36.0000 | 1,617.0000 | 0.0000 | 0.0000 | 81.0000 | 0.0000 | 0.0000 | 0.0000 |
| hurdle | Palo Alto | 61 | 61.0000 | 0.0000 | 6.0000 | 5.0000 | 1,571.0000 | 0.0000 | 0.0000 | 10.0000 | 0.0000 | 0.0000 | 0.0000 |
| hurdle | Redwood City | 61 | 61.0000 | 0.0000 | 7.0000 | 0.0000 | 2,644.0000 | 0.0000 | 0.0000 | 7.0000 | 0.0000 | 0.0000 | 0.0000 |
| hurdle | San Francisco | 61 | 0.0000 | 1,156.0000 | 1,237.0000 | 662.0000 | 1,939.0000 | — | — | 3,604.0000 | 57.0000 | 0.0000 | 1,173.0000 |
| hurdle | San Jose | 61 | 61.0000 | 0.0000 | 36.0000 | 92.0000 | 5,078.0000 | 0.0000 | 0.0000 | 104.0000 | 0.0000 | 0.0000 | 0.0000 |
| poisson_history | Mountain View | 61 | 61.0000 | 0.0000 | 49.0000 | 29.0000 | 1,677.0000 | 0.0000 | 0.0000 | 63.0000 | 0.0000 | 0.0000 | 0.0000 |
| poisson_history | Palo Alto | 61 | 61.0000 | 0.0000 | 4.0000 | 5.0000 | 1,594.0000 | 0.0000 | 0.0000 | 8.0000 | 0.0000 | 0.0000 | 0.0000 |
| poisson_history | Redwood City | 61 | 61.0000 | 0.0000 | 2.0000 | 0.0000 | 2,644.0000 | 0.0000 | 0.0000 | 2.0000 | 0.0000 | 0.0000 | 0.0000 |
| poisson_history | San Francisco | 61 | 0.0000 | 1,187.0000 | 1,169.0000 | 601.0000 | 1,912.0000 | — | — | 3,880.0000 | 14.0000 | 0.0000 | 1,196.0000 |
| poisson_history | San Jose | 61 | 61.0000 | 0.0000 | 35.0000 | 88.0000 | 5,151.0000 | 0.0000 | 0.0000 | 100.0000 | 0.0000 | 0.0000 | 0.0000 |

Bounds apply only on complete city-days with every set feasible and contiguous. External columns sum those days only. Mandatory quantities sum defined station minima. No exact bound can be inferred for other days. Internal movements conserve existing city stock. The separate ideal benchmark may require external stock and can include fallback compromises. Transfers are positive opening changes counted once, not van loads, route feasibility or gross depot needs.

## Paired uncertainty

The bank contains 180 ordinary dates before July. A draw samples the same weekday/weekend-compatible validation date across stations, hours, endpoints and models. Earlier selected dates restrict history to strictly earlier complete days. Sampling with replacement preserves paired historical errors before nonnegative clipping and nearest-even rounding. Randomly interleaving requests without replacement is equivalent to independent uniform event times. It does not reconstruct customer timing.

| model | endpoint | stage | mean_events | var_events | bias_events | mean_change | negative_share |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hurdle | rentals | clipped | 0.6447 | 3.3047 | 0.0302 | 0.0192 | 0.0000 |
| hurdle | rentals | forecast | 0.6255 | 2.3253 | 0.0110 | 0.0000 | 0.0000 |
| hurdle | rentals | integer | 0.6255 | 3.3273 | 0.0110 | 0.0000 | 0.0000 |
| hurdle | rentals | raw | 0.6328 | 3.3223 | 0.0183 | 0.0074 | 0.3471 |
| hurdle | returns | clipped | 0.6489 | 3.6970 | 0.0344 | 0.0170 | 0.0000 |
| hurdle | returns | forecast | 0.6319 | 2.7468 | 0.0174 | 0.0000 | 0.0000 |
| hurdle | returns | integer | 0.6272 | 3.7205 | 0.0127 | -0.0047 | 0.0000 |
| hurdle | returns | raw | 0.6369 | 3.7152 | 0.0224 | 0.0050 | 0.3336 |
| poisson_history | rentals | clipped | 0.6644 | 3.6144 | 0.0499 | 0.0193 | 0.0000 |
| poisson_history | rentals | forecast | 0.6451 | 2.7659 | 0.0306 | 0.0000 | 0.0000 |
| poisson_history | rentals | integer | 0.6400 | 3.6282 | 0.0255 | -0.0051 | 0.0000 |
| poisson_history | rentals | raw | 0.6561 | 3.6272 | 0.0416 | 0.0110 | 0.2853 |
| poisson_history | returns | clipped | 0.6655 | 4.0017 | 0.0509 | 0.0179 | 0.0000 |
| poisson_history | returns | forecast | 0.6476 | 3.2007 | 0.0330 | 0.0000 | 0.0000 |
| poisson_history | returns | integer | 0.6414 | 4.0188 | 0.0268 | -0.0062 | 0.0000 |
| poisson_history | returns | raw | 0.6571 | 4.0146 | 0.0426 | 0.0095 | 0.2874 |

Mean change is relative to forecast requests per station-hour. Raw negative values, clipping and rounding can change both moments. No bias correction is applied. These empirical blocks and marginal 5th–95th stock quantiles do not establish joint calibration. Comparisons with observed stock also reflect unmodeled historical actions.

| model | draws | station_days | mean_loss | gap | mcse | p_empty | full_batch_seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hurdle | 16 | 4,270.0000 | 2.7045 | 0.2990 | 0.1252 | 0.1900 | 11.6277 |
| hurdle | 32 | 4,270.0000 | 2.7026 | 0.1957 | 0.0905 | 0.1894 | 11.6277 |
| hurdle | 64 | 4,270.0000 | 2.6971 | 0.1204 | 0.0654 | 0.1891 | 11.6277 |
| hurdle | 128 | 4,270.0000 | 2.7099 | 0.0000 | 0.0470 | 0.1899 | 11.6277 |
| poisson_history | 16 | 4,270.0000 | 2.9547 | 0.3181 | 0.1651 | 0.1958 | 11.7143 |
| poisson_history | 32 | 4,270.0000 | 2.9713 | 0.2198 | 0.1203 | 0.1953 | 11.7143 |
| poisson_history | 64 | 4,270.0000 | 2.9667 | 0.1300 | 0.0873 | 0.1946 | 11.7143 |
| poisson_history | 128 | 4,270.0000 | 2.9691 | 0.0000 | 0.0622 | 0.1952 | 11.7143 |

A preliminary June 3 and 6 pilot compared 16–256 draws. At 128 the mean absolute station-day loss differences from 256 were 0.068 and 0.078 for hurdle and Poisson. This motivated 128 as a runtime compromise. The table compares nested prefixes to the configured count. MCSE describes a daily spatial average. Individual tail risks are less precise. Full-batch runtime repeats across prefixes.

## Flow accounting

| model | method | policy | day_hours | negative_share | max_mean_gap | mean_requested_net | mean_served_net |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hurdle | arrivals | initial | 1464 | 0.1673 | 21.8066 | 10.8356 | -25.5755 |
| hurdle | departures | initial | 1464 | 0.4672 | 69.6845 | 10.8356 | 11.3960 |
| hurdle | mc | initial | 1464 | 0.2445 | 33.3906 | 2.8855 | -13.4855 |
| observed | replay | initial | 1464 | 0.1646 | 44.0000 | 0.0820 | -18.7213 |
| poisson_history | arrivals | initial | 1464 | 0.1585 | 24.9750 | 4.2131 | -32.2411 |
| poisson_history | departures | initial | 1464 | 0.4413 | 75.0823 | 4.2131 | 9.2410 |
| poisson_history | mc | initial | 1464 | 0.2495 | 38.0234 | 2.3212 | -12.2462 |

Recorded rides crossing midnight provide a retrospective transit proxy based on departure before midnight and arrival at or after midnight, grouped by origin city. July–August has 192 crossing trip-boundary pairs, including 77 long or timing-flagged cases. The proxy uses information unavailable at issue, never in planning. Partial networks use a zero-relative balance only. Independent fulfilled rentals add to the ledger and accepted returns subtract. Negative balances expose unexplained requirements. Blocked returns remain unresolved rather than being rerouted or erased. City boundary travel and independently generated arrivals preclude a physical network conservation claim.

## Sensitivities and next decisions

[Matched scenario comparisons](inventory_scenario_comparison.csv) · [Eligibility and unresolved removals](inventory_scenario_coverage.csv) · [City metrics](inventory_city_metrics.csv) · [Station metrics](inventory_station_metrics.csv)

Stress comparisons use matched baseline rows on designated dates only. A forced residual date tests one realization, with random ordering variation only. Temporary outages retain displaced bicycles separately on site. Closures have no customer substitution. Any pre-opening removal remains unresolved unless a separate hypothetical opening is explicitly supplied.

Midnight allocations are instantaneous thought experiments. An overnight plan requires independently validated earlier issuance or explicitly timed completion and stock changes. Before Phase 6, decide service probabilities, trade-offs for infeasible stations, physical transit and boundary reconciliation, starting-stock policy, capacity history and operational timing. No vehicles, routes, depots or costs are selected.
