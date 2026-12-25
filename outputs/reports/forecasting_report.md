# Day-ahead station demand · 2015 historical backtest

[Offline dashboard](forecasting_dashboard.html) · [Feature registry](feature_registry.csv) · [Metadata](model_metadata.json) · [Output dictionary](forecast_schema.md)

## Decision

Use **hurdle** for both completed-trip endpoints. The validation mean endpoint MAE 0.3934 versus 0.4079 for poisson_history, a reduction of 0.0145 (3.55%). On the reserved dates, the test mean endpoint MAE 0.4167 versus 0.4307 for poisson_history, a reduction of 0.0140 (3.24%).
The comparison uses 104,160 test labels and 70 historical stations. Expected arrivals minus expected departures defines customer net flow. Trips can cross hours. No network balancing or invented lost trips enter the targets.

| target | mae | rmse | deviance | wape | bias | actual | predicted | peak_mae | macro_city | macro_station_id | activity_weighted_mae |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| arrivals | 0.4140 | 0.9077 | 0.6320 | 0.6698 | 0.0167 | 64381 | 66122.3740 | 0.7489 | 0.2505 | 0.4140 | 2.0676 |
| departures | 0.4194 | 0.8915 | 0.6384 | 0.6785 | 0.0102 | 64380 | 65443.8290 | 0.7656 | 0.2522 | 0.4194 | 1.9207 |
| net | 0.5286 | 1.1748 | — | — | 0.0065 | 1 | 678.5449 | 1.0081 | 0.3173 | 0.5286 | 2.5801 |

Net direction accuracy on nonzero observed labels was 71.4%. Mean absolute cumulative error at the end of a station-day was 2.650 bikes with signed bias +0.156. The reference model's corresponding end-of-day MAE was 2.645. Across all station-hours the selected model predicted +678.5 net bikes versus +1 recorded. This drift can accumulate in an inventory simulation. Compare both specifications before making operational decisions.

## Design and selection

Local America/Los_Angeles nominal hours. Issue 0 hours before target midnight, predicting hour starts at leads 0–23. Prior completed labels are assumed available immediately. No ingestion timestamps exist. Earlier origins conservatively omit the entire partial day. Calendar and registered metadata are assumed available, with no verified history of capacity revisions. Ordinary training labels begin at the first eligible station hour. Spring gaps and fall folds remain in the output as diagnostics only. A 24-label day need not span 24 elapsed hours.

Train through December 2014, expand monthly January–June 2015, then refit through June for July–August. Earlier issue times also truncate fitting at the first issue. No within-fold parameter updates. Past means and lags update daily from completed history. Phase 3 examined all dates descriptively. The test period was reserved from fitting and selection, with previous completed test days used only for history. Smoke mode instead uses five stations and one June validation fold.

The fixed joint ranking weights average endpoint MAE 55%, peak MAE 15%, macro city MAE 10%, macro station MAE 5% and net MAE 15% using ranks. Prefer the earlier simpler specification on ties. Require an advanced winner to beat the lowest endpoint-MAE baseline overall and in a majority of months. Joint selection avoids two distinct operational specifications. Review calibration and timing separately. Scores are descriptive without significance claims.

| model | mae | peak_mae | macro_city | macro_station_id | net | rank_score |
| --- | --- | --- | --- | --- | --- | --- |
| hurdle | 0.3934 | 0.7158 | 0.2308 | 0.3934 | 0.4986 | 1.0000 |
| deep | 0.3985 | 0.7257 | 0.2354 | 0.3985 | 0.5023 | 2.3000 |
| history | 0.4007 | 0.7317 | 0.2365 | 0.4007 | 0.5035 | 3.3000 |
| context | 0.4008 | 0.7319 | 0.2366 | 0.4008 | 0.5037 | 4.3000 |
| poisson_history | 0.4079 | 0.7446 | 0.2433 | 0.4079 | 0.5017 | 4.6500 |
| nb2 | 0.4082 | 0.7469 | 0.2433 | 0.4082 | 0.5021 | 5.4500 |
| weekly_mean | 0.4242 | 0.8081 | 0.2469 | 0.4242 | 0.5359 | 7.1500 |
| calendar | 0.4428 | 0.8447 | 0.2640 | 0.4428 | 0.5324 | 7.9500 |
| naive | 0.4709 | 0.8993 | 0.2603 | 0.4709 | 0.6774 | 9.0500 |
| poisson | 0.4856 | 1.0036 | 0.2796 | 0.4856 | 0.6136 | 9.8500 |

| level | hurdle | poisson_history |
| --- | --- | --- |
| 2015-01 | 0.3752 | 0.3937 |
| 2015-02 | 0.3774 | 0.3907 |
| 2015-03 | 0.4035 | 0.4181 |
| 2015-04 | 0.4018 | 0.4089 |
| 2015-05 | 0.3880 | 0.4046 |
| 2015-06 | 0.4140 | 0.4307 |

The chosen specification beat the reference in 6 of 6 months. [All folds](forecast_folds.csv) · [Full metrics](model_comparison.csv)

## Candidates and computational cost

Weekly mean uses prior same station, weekday and hour, backing off to same day type, station-hour then zero. Naive uses the ordinary prior week else this hierarchy. For count regression use categorical station, hour × weekend, weekday, month and observed holiday with log link and penalty 5 times squared coefficient norm. The history variant adds log(0.15 + mean) for day type, weekly and 28-day hour means. Negative binomial NB2 estimates alpha from training Poisson residual excess variance divided by summed squared means, floored at 0.00001, then refits. All reported fits required successful L-BFGS termination. The initial 100-step pilot failed convergence. The full protocol uses 300 steps maximum and relative objective tolerance 1e-6.

LightGBM Poisson uses 31 leaves for calendar, history and context, then 63 for deep with context. The latter adds coordinates, dock count and past utilization to history. Four fixed Poisson configurations, 75 rounds, learning rate 0.12, four threads, seed 409. Station and city are categorical. The hurdle diagnostic tests conditional zero mismatch using a 31-leaf binary model times one plus the Poisson estimate of excess above one among positive outcomes. No arbitrary zero threshold.

| model | fit_s | predict_s |
| --- | --- | --- |
| calendar | 38.7776 | 0.6134 |
| context | 94.1163 | 1.0711 |
| deep | 107.4707 | 1.1381 |
| history | 86.2392 | 1.0584 |
| hurdle | 129.7713 | 2.3136 |
| naive | 0.0000 | 0.0010 |
| nb2 | 79.8735 | 0.2510 |
| poisson | 49.8683 | 0.1411 |
| poisson_history | 46.6062 | 0.2864 |
| weekly_mean | 0.0000 | 0.0019 |

Seconds sum both endpoints, validation and final fits. Timings exclude shared preparation and permutation. [Iterations, training sizes and NB dispersion](forecast_training.csv). See metadata for process memory and runtime.

## Interpretation

Adding histories changed validation MAE by -0.0420 for trees and -0.0777 for regression. Adding geography and past utilization changed tree MAE by +0.0001. Negative differences favor the added group. The station calendar tree can learn interactions without a historical encoding.

June permutation increases for hurdle averaged over targets. Correlated inputs can mask each other. These are predictive diagnostics, with no causal interpretation. [All split gains and permutation scores](forecast_importance.csv)

| feature | value |
| --- | --- |
| arrivals_type | 0.1086 |
| departures_type | 0.1016 |
| departures_rolling | 0.0184 |
| arrivals_sd | 0.0177 |
| dow | 0.0169 |
| arrivals_week | 0.0122 |
| arrivals_rolling | 0.0109 |
| departures_sd | 0.0104 |
| departures_lag7 | 0.0015 |
| arrivals_lag1 | 0.0014 |
| departures_lag1 | 0.0008 |
| arrivals_lag7 | 0.0007 |
| observed | 0.0000 |
| weekend | 0.0000 |
| longitude | -0.0000 |

## Geography and time

Positive gains mean lower endpoint MAE than the baseline. Compare WAPE alongside raw errors because low-volume locations have many zeros. Activity tiers are equal station thirds ranked by pre-January mean endpoints, ties by station ID.

| level | arrivals | departures | net | gain_vs_base |
| --- | --- | --- | --- | --- |
| Mountain View | 0.1994 | 0.2006 | 0.2653 | 0.0214 |
| Palo Alto | 0.1452 | 0.1412 | 0.1614 | 0.0106 |
| Redwood City | 0.0624 | 0.0612 | 0.0867 | 0.0102 |
| San Francisco | 0.6786 | 0.6888 | 0.8715 | 0.0125 |
| San Jose | 0.1668 | 0.1692 | 0.2018 | 0.0167 |

| level | target | mae | wape | bias | peak_mae |
| --- | --- | --- | --- | --- | --- |
| high | arrivals | 0.7605 | 0.5658 | 0.0433 | 1.3878 |
| low | arrivals | 0.1107 | 1.4964 | -0.0010 | 0.2130 |
| middle | arrivals | 0.3558 | 0.8790 | 0.0067 | 0.6181 |
| high | departures | 0.7667 | 0.5756 | 0.0309 | 1.4069 |
| low | departures | 0.1112 | 1.4537 | -0.0011 | 0.2196 |
| middle | departures | 0.3650 | 0.8805 | 0.0000 | 0.6424 |
| high | net | 0.9769 | — | 0.0124 | 1.8409 |
| low | net | 0.1355 | — | 0.0001 | 0.2983 |
| middle | net | 0.4539 | — | 0.0067 | 0.8488 |

Largest station errors, in bikes per hour

| level | arrivals | departures | net | name | mean |
| --- | --- | --- | --- | --- | --- |
| 70 | 1.3326 | 1.1038 | 1.5942 | San Francisco Caltrain (Townsend at 4th) | 1.2182 |
| 69 | 1.2332 | 1.1605 | 1.6436 | San Francisco Caltrain 2 (330 Townsend) | 1.1968 |
| 60 | 1.2233 | 1.0853 | 1.3616 | Embarcadero at Sansome | 1.1543 |
| 50 | 1.0757 | 1.0718 | 1.2860 | Harry Bridges Plaza (Ferry Building) | 1.0738 |
| 61 | 0.9776 | 0.9949 | 1.2792 | 2nd at Townsend | 0.9863 |
| 74 | 0.9374 | 0.9303 | 1.1774 | Steuart at Market | 0.9338 |

Strong and weak station-days by mean endpoint error, including zero-activity days

| station_name | day | error |
| --- | --- | --- |
| Redwood City Medical Center | 2015-08-09 00:00:00 | 0.0096 |
| Redwood City Medical Center | 2015-08-02 00:00:00 | 0.0097 |
| San Francisco Caltrain 2 (330 Townsend) | 2015-07-03 00:00:00 | 3.0494 |
| San Francisco Caltrain (Townsend at 4th) | 2015-07-03 00:00:00 | 3.7632 |

[Stations](forecast_stations.csv) · [Cities](forecast_cities.csv) · [Hours, lead, day type, holiday, commute and observed positivity](forecast_groups.csv)

### Calendar risks

| level | target | n | actual | predicted | bias | peak_mae |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | arrivals | 100800 | 63500 | 64677.6109 | 0.0117 | 0.7411 |
| 1 | arrivals | 3360 | 881 | 1444.7630 | 0.1678 | 0.9818 |
| 0 | departures | 100800 | 63492 | 63964.8368 | 0.0047 | 0.7584 |
| 1 | departures | 3360 | 888 | 1478.9923 | 0.1759 | 0.9822 |

The holiday group includes observed federal dates. Its small number of calendar days limits generalization. Avoid interpreting each station-hour as an independent holiday.

## Zeros and uncertainty

Conditional diagnostics stratify validation labels by target, fold and expected-count bin. Observed rates and variance in [the bin table](forecast_zeros.csv) separate heterogeneity from pooled zero counts. Implied zeros use Poisson reference probabilities for mean-only models, fitted NB2 for nb2 and the classifier for hurdle. Brier is mean squared zero-probability error. Lower Brier and interval score are better. The 80% reference intervals use the same distributions, with shifted Poisson positive counts for the hurdle model.

| model | observed_zero | implied_zero | brier | coverage80 | interval_score80 |
| --- | --- | --- | --- | --- | --- |
| calendar | 0.7673 | 0.7439 | 0.0974 | 0.9481 | 1.9242 |
| context | 0.7673 | 0.7507 | 0.0911 | 0.9572 | 1.6760 |
| deep | 0.7673 | 0.7511 | 0.0907 | 0.9578 | 1.6643 |
| history | 0.7673 | 0.7507 | 0.0911 | 0.9573 | 1.6758 |
| hurdle | 0.7673 | 0.7670 | 0.0893 | 0.9575 | 1.6387 |
| naive | 0.7673 | 0.8213 | 0.1403 | 0.8774 | 2.8038 |
| nb2 | 0.7673 | 0.7568 | 0.0940 | 0.9597 | 1.7071 |
| poisson | 0.7673 | 0.7475 | 0.1035 | 0.9365 | 2.2641 |
| poisson_history | 0.7673 | 0.7510 | 0.0941 | 0.9547 | 1.7115 |
| weekly_mean | 0.7673 | 0.7529 | 0.0963 | 0.9493 | 1.8319 |

The hurdle classifier addresses the shortfall in predicted zeros from the history Poisson regression. The reference table evaluates that classifier directly. The exported bounds and zero probabilities instead use a common mean-based dispersion model, so they need not match the classifier probabilities.

For the chosen mean, fit NB2 moment dispersion separately in expected-count bins with lower edges 0, .05, .25, .5, 1, 2, 5 and 10 using earlier ordinary validation folds only. Clip alpha to [0,5]. Use Poisson for fewer than 100 examples or alpha ≤0.0001. July and August share one calibration from validation only. Central discrete intervals can overcover. Interval score adds width and outside distance divided by tail probability.

| fold | group_value | coverage | width | interval_score | brier | n | dimension | target | level |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| test | 0 | 0.9581 | 1.1421 | 1.7505 | 0.0936 | 104160 | network | arrivals | 80 |
| test | high | 0.9397 | 2.2216 | 3.1913 | 0.1306 | 35712 | activity | arrivals | 80 |
| test | low | 0.9748 | 0.1975 | 0.5110 | 0.0431 | 34224 | activity | arrivals | 80 |
| test | middle | 0.9604 | 0.9601 | 1.4866 | 0.1053 | 34224 | activity | arrivals | 80 |
| test | False | 0.9639 | 0.7682 | 1.2593 | 0.0877 | 78120 | peak | arrivals | 80 |
| test | True | 0.9405 | 2.2637 | 3.2241 | 0.1112 | 26040 | peak | arrivals | 80 |
| test | 0 | 0.9878 | 1.9792 | 2.7104 | 0.0936 | 104160 | network | arrivals | 95 |
| test | high | 0.9845 | 3.5154 | 4.5918 | 0.1306 | 35712 | activity | arrivals | 95 |
| test | low | 0.9909 | 0.6393 | 1.0881 | 0.0431 | 34224 | activity | arrivals | 95 |
| test | middle | 0.9880 | 1.7161 | 2.3695 | 0.1053 | 34224 | activity | arrivals | 95 |
| test | False | 0.9886 | 1.4185 | 2.0626 | 0.0877 | 78120 | peak | arrivals | 95 |
| test | True | 0.9853 | 3.6614 | 4.6538 | 0.1112 | 26040 | peak | arrivals | 95 |
| test | 0 | 0.9568 | 1.1501 | 1.7736 | 0.0929 | 104160 | network | departures | 80 |
| test | high | 0.9399 | 2.2534 | 3.2068 | 0.1313 | 35712 | activity | departures | 80 |
| test | low | 0.9735 | 0.1864 | 0.5169 | 0.0429 | 34224 | activity | departures | 80 |
| test | middle | 0.9577 | 0.9625 | 1.5349 | 0.1028 | 34224 | activity | departures | 80 |
| test | False | 0.9631 | 0.7590 | 1.2753 | 0.0878 | 78120 | peak | departures | 80 |
| test | True | 0.9377 | 2.3235 | 3.2685 | 0.1081 | 26040 | peak | departures | 80 |
| test | 0 | 0.9873 | 1.9980 | 2.7664 | 0.0929 | 104160 | network | departures | 95 |
| test | high | 0.9832 | 3.5530 | 4.6854 | 0.1313 | 35712 | activity | departures | 95 |
| test | low | 0.9909 | 0.6383 | 1.0964 | 0.0429 | 34224 | activity | departures | 95 |
| test | middle | 0.9880 | 1.7351 | 2.4340 | 0.1028 | 34224 | activity | departures | 95 |
| test | False | 0.9884 | 1.4116 | 2.1131 | 0.0878 | 78120 | peak | departures | 95 |
| test | True | 0.9841 | 3.7571 | 4.7263 | 0.1081 | 26040 | peak | departures | 95 |

| period | target | paired_corr | mean_lag1 | within_city | between_city |
| --- | --- | --- | --- | --- | --- |
| validation | arrivals | 0.1470 | 0.0092 | 0.0244 | 0.0057 |
| validation | departures | 0.1470 | 0.0011 | 0.0248 | 0.0057 |
| test | arrivals | 0.1473 | 0.0042 | 0.0231 | 0.0087 |
| test | departures | 0.1473 | -0.0035 | 0.0232 | 0.0075 |

The central intervals are conservative for sparse discrete counts. Do not equate their nominal levels with achieved service probabilities. The correlations compare simultaneous arrival and departure errors, adjacent hourly errors and simultaneous station errors. The example samples a whole ordinary validation day of the same day type, preserving paired spatial and temporal patterns before rounding and clipping at zero. These transformations can change marginal means. Neither the draw nor the marginal bounds establish joint calibration.

## Sensitivity

| sample | target | n | excluded | mae | bias | period |
| --- | --- | --- | --- | --- | --- | --- |
| ordinary | arrivals | 304010 | 70 | 0.3905 | -0.0057 | validation |
| ordinary | departures | 304010 | 70 | 0.3963 | -0.0082 | validation |
| with_dst | arrivals | 304080 | 0 | 0.3904 | -0.0057 | validation |
| with_dst | departures | 304080 | 0 | 0.3962 | -0.0082 | validation |
| omit_silence | arrivals | 299451 | 4629 | 0.3963 | -0.0060 | validation |
| omit_silence | departures | 299451 | 4629 | 0.4022 | -0.0085 | validation |
| omit_telemetry_gaps | arrivals | 303642 | 438 | 0.3905 | -0.0059 | validation |
| omit_telemetry_gaps | departures | 303642 | 438 | 0.3962 | -0.0084 | validation |
| omit_duration_flags | arrivals | 303867 | 213 | 0.3902 | -0.0054 | validation |
| omit_duration_flags | departures | 303867 | 213 | 0.3960 | -0.0078 | validation |
| restricted | arrivals | 298945 | 5135 | 0.3960 | -0.0059 | validation |
| restricted | departures | 298945 | 5135 | 0.4018 | -0.0083 | validation |
| unexplained_change | arrivals | 49845 | 254235 | 0.7894 | -0.1029 | validation |
| unexplained_change | departures | 49845 | 254235 | 0.8018 | -0.1187 | validation |
| stable_balance | arrivals | 250099 | 53981 | 0.3000 | 0.0193 | validation |
| stable_balance | departures | 250099 | 53981 | 0.3051 | 0.0162 | validation |
| ordinary | arrivals | 104160 | 0 | 0.4140 | 0.0167 | test |
| ordinary | departures | 104160 | 0 | 0.4194 | 0.0102 | test |
| with_dst | arrivals | 104160 | 0 | 0.4140 | 0.0167 | test |
| with_dst | departures | 104160 | 0 | 0.4194 | 0.0102 | test |
| omit_silence | arrivals | 103152 | 1008 | 0.4179 | 0.0167 | test |
| omit_silence | departures | 103152 | 1008 | 0.4234 | 0.0102 | test |
| omit_telemetry_gaps | arrivals | 104090 | 70 | 0.4143 | 0.0167 | test |
| omit_telemetry_gaps | departures | 104090 | 70 | 0.4196 | 0.0102 | test |
| omit_duration_flags | arrivals | 104122 | 38 | 0.4139 | 0.0169 | test |
| omit_duration_flags | departures | 104122 | 38 | 0.4190 | 0.0107 | test |
| restricted | arrivals | 103044 | 1116 | 0.4180 | 0.0169 | test |
| restricted | departures | 103044 | 1116 | 0.4233 | 0.0106 | test |
| unexplained_change | arrivals | 14682 | 89478 | 0.8800 | -0.0573 | test |
| unexplained_change | departures | 14682 | 89478 | 0.8857 | -0.0922 | test |
| stable_balance | arrivals | 87921 | 16239 | 0.3258 | 0.0329 | test |
| stable_balance | departures | 87921 | 16239 | 0.3334 | 0.0287 | test |

Seven consecutive calendar dates with no endpoints flag suspected inactivity retrospectively. Missing polls and hours containing a trip over 24 hours or with a timestamp discrepancy ≥60 seconds are separate diagnostics. Restricted removes their union plus DST. Excluded counts use all nominal labels as denominator. No exclusions beyond DST enter primary scoring. Missing subgroup scores indicate no eligible examples.

Inventory changes use adjacent ordinary usable openings at most 120 seconds old with equal boundary slot totals. Subtract customer net flow from inventory change. Maintenance, capacity changes within the hour, timing and unrecorded transfers remain unresolved. No operator decisions are identified.

## Weather and downstream use

The [NCAR quarter-degree GFS archive](https://gdex.ucar.edu/datasets/d084001/) begins January 15, 2015. No archive covering training and evaluation with verified pre-issue availability was obtained. Realized daily weather is excluded. No oracle comparison was used.

Use the historical forecasts for bounded inventory experiments by city. Initialize only from fresh usable openings within planning capacity. Exclude and count invalid starts until a fallback is approved. Obtain dated capacities, service logs and travel inputs before optimization. A later intercity option can reuse pooled station outputs. No fleet, cost, service or routing assumptions are inferred.
