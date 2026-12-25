# Phase 4.1 · Historical forecast handoff

**Keep the hurdle model as the hourly choice and carry both specifications into inventory experiments.** The 4,340 station-days in July–August 2015 show why. Hurdle had smaller typical intraday errors, while Poisson history had a 0.0048-bike advantage at day-end. The latter advantage reversed during validation (day-end MAE 2.565 for hurdle and 2.654 for Poisson). No significance claim or model reselection follows.

| Test measure, bikes unless stated | Hurdle | Poisson history |
|---|---:|---:|
| Mean hourly endpoint MAE | 0.4167 | 0.4307 |
| Hourly net-flow MAE | 0.5286 | 0.5309 |
| Mean absolute running error | 1.610 | 1.636 |
| Morning cumulative MAE through 09:59 | 1.714 | 1.795 |
| Evening cumulative MAE through 18:59 | 2.558 | 2.554 |
| Mean daily maximum absolute running error | 4.207 | 4.261 |
| Mean daily maximum as a share of registered docks | 23.29% | 23.66% |
| Day-end MAE | 2.6497 | 2.6449 |
| Day-end signed bias | +0.156 | +0.060 |

San Francisco's mean running bias was +0.168 bikes for hurdle and +0.041 for Poisson. San Jose's was −0.035 and +0.015 respectively. The [station, city and network table](forecast_operations.csv) averages station-days equally. City values describe an average station, not the sum of errors across a city.

## Inputs and diagnostics

Run `python src/04_1_forecast_handoff.py` from the repository root with the existing Phase 4 caches, then `python tests/test_forecast_handoff.py`. No fitting occurs. All four Parquet files below are in `outputs/handoff/`.

- **hurdle.parquet** and **poisson_history.parquet** each contain 304,080 validation and 104,160 test labels. Use station_id and stamp within a model. origin is local midnight, stamp the nominal Pacific hour start and horizon the lead in hours (0–23). period and fold distinguish evaluation windows. Station metadata includes static dock_count. Predicted net flow equals predicted arrivals minus predicted departures. These are historical means for completed trips. Keep `outputs/forecasts/actuals.parquet` separate for scoring.
- **hourly_errors.parquet** and **station_days.parquet** are retrospective diagnostics only. Error is predicted minus recorded net flow, positive when predicted accumulation is too high. Sum from midnight through each label and reset each station-day. Exclude the 70 March gap rows from scoring, leave their error fields null and resume the running sum afterward. Daily maxima use absolute running error. Morning and evening cumulative checkpoints include the 09 and 18 labels. Window-only errors sum 07–09 and 16–18 respectively. Fractions divide each station's error by registered docks before averaging. Running bias averages evaluated hours within each day, then days. These values do not measure shortages or fulfilled trips.

Independent endpoint means do not conserve bicycles. The hurdle test totals imply +678.5 net bikes versus +1 recorded. Never rebalance the predictions algebraically. A later simulation must reconcile station stock with bikes in transit, cross-boundary movements or external inventory and distinguish unexplained changes from confirmed transfers.

## Limits on operational interpretation

- **Uncertainty.** Join only hurdle rows to `outputs/forecasts/uncertainty.parquet` by station_id, stamp and fold. Poisson history has no exported intervals. The hurdle model combines a positive-demand classifier with a shifted positive-count model. Exported intervals instead center a separate Poisson or NB2 distribution on the unconditional mean, estimating dispersion by mean bin from earlier validation labels. Its zero probability can differ from the classifier's. Nominal 80% intervals covered 95.81% of arrivals and 95.68% of departures. Nominal 95% intervals covered 98.78% and 98.73%. Conservative discrete marginal bounds do not establish joint calibration or service guarantees.
- **Demand mix.** Across two federal holiday or observance dates, hurdle predicted 1,445 arrivals and 1,479 departures versus 881 and 888 recorded. Low-activity station WAPE reached 149.6% and 145.4% despite hourly MAE near 0.11. Sparse counts limit relative accuracy.
- **Coverage.** Registered capacity lacks verified revision history. No weather-enhanced model has validated issue-time coverage. The proposed ordinary linear regression, CART and random forest benchmarks were not run in Phase 4. See the [original comparison](forecasting_report.md).

## Reuse and isolation

Historical replay should use these exports. The frozen JSON records settings, not fitted weights. To reproduce fitting later in a separate workspace, pin [the recorded environment and input hashes](model_metadata.json), use `forecast_fit.prepare(0, False)` and `forecast_fit.predict` with the two model IDs, the six frozen validation months separately from the July final split, and final=True only for July–August. Compare keyed predictions to the caches before reuse. No deployment artifact was created.

For repeat inference, a future approved fit could retain four native LightGBM boosters (occurrence and positive excess per endpoint) and two Poisson coefficient vectors with exact design columns, feature order, station/city coding, cutoff, timestamp rules, version and historical feature state. Require prediction parity after reload. Future service dates and metadata need independent validation.

The training runner keeps midnight outputs in `outputs/`, midnight smoke in `outputs/smoke/`, and an earlier cutoff such as --advance 6 under `outputs/alternate_cutoffs/advance_06h/` with its own smoke subdirectory. A default full training run still replaces primary artifacts. Use the handoff script for replay.
