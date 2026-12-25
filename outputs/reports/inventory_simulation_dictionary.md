# Inventory data dictionary

All listed tables are local Parquets under outputs/inventory with a CSV preview. Join only at the given keys. The scenario and demand method determine provenance. Null denotes unavailable evidence or an undefined bound, never a zero. Rates and probabilities are fractions. Positive error means simulated minus recorded. The dated configuration describes thresholds and exclusions.

## opening_audit · 17,010 rows

Key — day, station_id. All 2015 labels in the forecast window. Historical diagnostic fields only. selected marks run scope.

station_id (INTEGER) · day (TIMESTAMP) · snapshot_at (TIMESTAMP) · snapshot_age_s (BIGINT) · snapshot_usable (BOOLEAN) · opening_bikes (SMALLINT) · opening_docks (SMALLINT) · effective (SMALLINT) · valid_start (BOOLEAN) · prior_mean (DOUBLE) · silent_hours (DOUBLE) · polls (DOUBLE) · empty_polls (DOUBLE) · full_polls (DOUBLE) · mismatches (DOUBLE) · activity (DOUBLE) · ordinary_day (BOOLEAN) · suspected_idle (BOOLEAN) · station_name (VARCHAR) · city (VARCHAR) · latitude (DOUBLE) · longitude (DOUBLE) · dock_count (INTEGER) · period (VARCHAR) · eligible (BOOLEAN) · reason (VARCHAR) · earlier_blocks (BIGINT) · selected (BOOLEAN)

## transit_proxy · 432 rows

Key — day0, city. Historical trip timestamps. Missing city-day implies no recorded crossing. Retrospective only.

day0 (TIMESTAMP) · city (VARCHAR) · crossing (BIGINT) · flagged (DOUBLE)

## deterministic_inventory · 2,023,920 rows

Key — day, station_id, hour, model, method. Forecast fractional or historical replay paths. Baseline only.

day (TIMESTAMP) · station_id (INTEGER) · city (VARCHAR) · hour (BIGINT) · policy (VARCHAR) · begin_stock (DOUBLE) · end_stock (DOUBLE) · miss_rental (DOUBLE) · miss_return (DOUBLE) · min_stock (DOUBLE) · max_stock (DOUBLE) · held (DOUBLE) · held_change (DOUBLE) · capacity (BIGINT) · docks (DOUBLE) · rentals (DOUBLE) · returns (DOUBLE) · fulfilled (DOUBLE) · accepted (DOUBLE) · p_empty (DOUBLE) · p_full (DOUBLE) · p05 (DOUBLE) · p95 (DOUBLE) · observed_end (DOUBLE) · operator_add (DOUBLE) · operator_remove (DOUBLE) · model (VARCHAR) · method (VARCHAR) · scenario (VARCHAR)

## inventory_validation · 159,870 rows

Key — day, station_id, model, method, scenario, policy. One simulated station-day and its retrospective scoring sums.

day (TIMESTAMP) · station_id (INTEGER) · city (VARCHAR) · period (VARCHAR) · policy (VARCHAR) · initial (BIGINT) · allocation (DOUBLE) · operator_add (DOUBLE) · operator_remove (DOUBLE) · capacity (BIGINT) · rentals (DOUBLE) · miss_rental (DOUBLE) · rate_rental (DOUBLE) · p_miss_rental (DOUBLE) · returns (DOUBLE) · miss_return (DOUBLE) · rate_return (DOUBLE) · p_miss_return (DOUBLE) · p_empty (DOUBLE) · p_full (DOUBLE) · mean_peak_held (DOUBLE) · p95_loss (DOUBLE) · empty_hours (DOUBLE) · full_hours (DOUBLE) · expected_end (DOUBLE) · held_end (DOUBLE) · scored (BIGINT) · abs_error_sum (DOUBLE) · sq_error_sum (DOUBLE) · error_sum (DOUBLE) · end_error (DOUBLE) · max_error (DOUBLE) · covered (BIGINT) · model (VARCHAR) · method (VARCHAR) · scenario (VARCHAR)

## accounting · 276,336 rows

Key — day, city, hour, model, method, scenario, policy. Hourly aggregate ledger, with Network as a separate total. Do not sum Network and city rows together.

day (TIMESTAMP) · city (VARCHAR) · policy (VARCHAR) · hour (BIGINT) · complete (BOOLEAN) · stations (BIGINT) · initial (BIGINT) · additions (DOUBLE) · removals (DOUBLE) · station_stock (DOUBLE) · departure_requests (DOUBLE) · arrival_requests (DOUBLE) · fulfilled (DOUBLE) · accepted (DOUBLE) · unserved (DOUBLE) · blocked (DOUBLE) · requested_cumulative (DOUBLE) · served_cumulative (DOUBLE) · opening_transit_proxy (BIGINT) · flagged_crossings (DOUBLE) · implied_transit (DOUBLE) · p_negative (DOUBLE) · unresolved_gap (DOUBLE) · model (VARCHAR) · method (VARCHAR) · scenario (VARCHAR)

## inventory_inputs · 809,568 rows

Key — day, station_id, hour, model. Prior metadata, midnight inventory and frozen forecast means. No future measurements.

day (TIMESTAMP) · station_id (INTEGER) · city (VARCHAR) · period (VARCHAR) · station_name (VARCHAR) · latitude (DOUBLE) · longitude (DOUBLE) · dock_count (INTEGER) · snapshot_at (TIMESTAMP) · snapshot_age_s (BIGINT) · opening_bikes (SMALLINT) · prior_mean (DOUBLE) · hour (BIGINT) · rentals (DOUBLE) · returns (DOUBLE) · model (VARCHAR)

## residual_dates · 15,360 rows

Key — day, scenario, draw. Source block shared by all stations and models. Each model contributes its own paired errors.

day (TIMESTAMP_NS) · draw (BIGINT) · source_day (TIMESTAMP_NS) · scenario (VARCHAR)

## scenario_coverage · 17,080 rows

Key — day, station_id, scenario, model. Eligibility including invalid starts and demand at excluded stations.

day (TIMESTAMP) · station_id (INTEGER) · city (VARCHAR) · reason (VARCHAR) · proposed_opening (DOUBLE) · capacity (BIGINT) · removal_required (DOUBLE) · rental_requests (DOUBLE) · return_requests (DOUBLE) · model (VARCHAR) · scenario (VARCHAR)

## draw_diagnostics · 368 rows

Key — model, scenario, endpoint, stage, first_day. Batch moments before and after rounding.

model (VARCHAR) · scenario (VARCHAR) · endpoint (VARCHAR) · stage (VARCHAR) · first_day (TIMESTAMP_NS) · last_day (TIMESTAMP_NS) · n (BIGINT) · mean (DOUBLE) · variance (DOUBLE) · bias (DOUBLE) · change (DOUBLE) · negative_share (DOUBLE)

## opening_inventory_candidates · 309,078 rows

Key — day, station_id, model, scenario, opening. All possible integer starts using the same demand paths.

day (TIMESTAMP) · station_id (INTEGER) · city (VARCHAR) · opening (BIGINT) · miss_rental (DOUBLE) · rate_rental (DOUBLE) · p_miss_rental (DOUBLE) · p95_miss_rental (DOUBLE) · miss_return (DOUBLE) · rate_return (DOUBLE) · p_miss_return (DOUBLE) · p95_miss_return (DOUBLE) · p_empty (DOUBLE) · p_full (DOUBLE) · p_hold (DOUBLE) · min_stock (DOUBLE) · max_stock (DOUBLE) · end_stock (DOUBLE) · p05_end (DOUBLE) · p95_end (DOUBLE) · loss_departures (DOUBLE) · safe_departures (BOOLEAN) · loss_arrivals (DOUBLE) · safe_arrivals (BOOLEAN) · model (VARCHAR) · method (VARCHAR) · scenario (VARCHAR)

## inventory_targets · 49,920 rows

Key — day, station_id, model, scenario, threshold_id. Station requirements and allocations. Join candidate curves by day, station, model and scenario.

day (TIMESTAMP) · station_id (INTEGER) · city (VARCHAR) · station_name (VARCHAR) · latitude (DOUBLE) · longitude (DOUBLE) · dock_count (INTEGER) · initial (BIGINT) · capacity (BIGINT) · free_docks (BIGINT) · envelope_low (DOUBLE) · envelope_high (DOUBLE) · envelope_feasible (BOOLEAN) · rental_requests (DOUBLE) · return_requests (DOUBLE) · feasible_set (VARCHAR) · contiguous (BOOLEAN) · low (DOUBLE) · high (DOUBLE) · min_delivery (DOUBLE) · max_delivery (DOUBLE) · min_pickup (DOUBLE) · max_pickup (DOUBLE) · no_move (BOOLEAN) · target (BIGINT) · feasible (BOOLEAN) · best_rental (DOUBLE) · best_return (DOUBLE) · best_joint_floor (DOUBLE) · target_rental (DOUBLE) · target_return (DOUBLE) · initial_rental (DOUBLE) · initial_return (DOUBLE) · target_hold (DOUBLE) · threshold_id (BIGINT) · rental_threshold (DOUBLE) · return_threshold (DOUBLE) · internal (BIGINT) · ideal_delta (BIGINT) · internal_delta (BIGINT) · model (VARCHAR) · method (VARCHAR) · scenario (VARCHAR)

## city_inventory_balance · 3,570 rows

Key — day, city, model, scenario, threshold_id. Aggregate bounds, independent within each historical city.

day (TIMESTAMP_NS) · city (VARCHAR) · threshold_id (BIGINT) · stations (BIGINT) · complete_city (BOOLEAN) · initial (BIGINT) · registered (BIGINT) · capacity (BIGINT) · mandatory_delivery (DOUBLE) · mandatory_pickup (DOUBLE) · available_pickup (DOUBLE) · extra_supply (DOUBLE) · max_useful_delivery (DOUBLE) · interventions (BIGINT) · infeasible (BIGINT) · exact_bound (BOOLEAN) · aggregate_low (DOUBLE) · aggregate_high (DOUBLE) · external_add (DOUBLE) · external_remove (DOUBLE) · illustrative_net (BIGINT) · transferred (BIGINT) · unmet_delivery (BIGINT) · unmet_pickup (BIGINT) · outside_set (BIGINT) · model (VARCHAR) · method (VARCHAR) · scenario (VARCHAR)

## convergence · 64 rows

Key — model, first_day, draws. Nested simulation prefixes in each date batch. Timing includes candidate and policy path calculation.

model (VARCHAR) · first_day (TIMESTAMP_NS) · station_days (BIGINT) · draws (BIGINT) · mean_loss (DOUBLE) · mean_abs_gap_to_full (DOUBLE) · daily_mean_mcse (DOUBLE) · stockout_probability (DOUBLE) · seconds_full_batch (DOUBLE)

## stochastic_inventory_summary · 1,198,080 rows

Key — day, station_id, hour, model, scenario, policy. Simulated means by hour with empirical inventory quantiles.

day (TIMESTAMP) · station_id (INTEGER) · city (VARCHAR) · hour (BIGINT) · policy (VARCHAR) · begin_stock (DOUBLE) · end_stock (DOUBLE) · miss_rental (DOUBLE) · miss_return (DOUBLE) · min_stock (DOUBLE) · max_stock (DOUBLE) · held (DOUBLE) · held_change (DOUBLE) · capacity (BIGINT) · docks (DOUBLE) · rentals (DOUBLE) · returns (DOUBLE) · fulfilled (DOUBLE) · accepted (DOUBLE) · p_empty (DOUBLE) · p_full (DOUBLE) · p05 (DOUBLE) · p95 (DOUBLE) · observed_end (DOUBLE) · operator_add (DOUBLE) · operator_remove (DOUBLE) · model (VARCHAR) · method (VARCHAR) · scenario (VARCHAR)

## example_paths · 13,440 rows

Key — day, station_id, hour, model, draw. Selected integer paths for illustration. A single path has degenerate quantiles.

day (TIMESTAMP) · station_id (INTEGER) · city (VARCHAR) · hour (BIGINT) · policy (VARCHAR) · begin_stock (DOUBLE) · end_stock (DOUBLE) · miss_rental (DOUBLE) · miss_return (DOUBLE) · min_stock (DOUBLE) · max_stock (DOUBLE) · held (DOUBLE) · held_change (DOUBLE) · capacity (BIGINT) · docks (DOUBLE) · rentals (DOUBLE) · returns (DOUBLE) · fulfilled (DOUBLE) · accepted (DOUBLE) · p_empty (DOUBLE) · p_full (DOUBLE) · p05 (DOUBLE) · p95 (DOUBLE) · observed_end (DOUBLE) · operator_add (DOUBLE) · operator_remove (DOUBLE) · draw (BIGINT) · model (VARCHAR) · method (VARCHAR) · scenario (VARCHAR)

## Shared glossary

- abs_error_sum — Sum of absolute, squared or signed active stock errors against usable snapshots, in bikes or bikes squared.
- accepted — Fulfilled rentals or accepted returns, counts.
- activity — Recorded endpoint count and retrospective seven-day zero-run flag respectively.
- additions — Bikes added or removed once at midnight. Hourly begin_stock already includes the adjustment.
- aggregate_high — Whether independent interval bounds apply, and sums of lower and upper openings in bikes.
- aggregate_low — Whether independent interval bounds apply, and sums of lower and upper openings in bikes.
- allocation — Candidate or assigned initial bicycles respectively.
- arrival_requests — Demand requests for rentals or returns. Forecast means, historical completions or scenario averages according to method. Coverage uses pre-draw means.
- available_pickup — Sum of defined station minimum deliveries, minimum pickups, maximum deliveries or maximum pickups in bikes.
- begin_stock — Active bikes at start after opening changes, close, minimum or maximum across events, averaged over paths.
- best_joint_floor — Maximum no-failure probabilities separately or maximum of the smaller of the two, across candidates.
- best_rental — Maximum no-failure probabilities separately or maximum of the smaller of the two, across candidates.
- best_return — Maximum no-failure probabilities separately or maximum of the smaller of the two, across candidates.
- bias — Batch count, mean, population variance, mean minus recorded demand, mean minus forecast and negative share. Units requests per station-hour, squared for variance.
- blocked — Mean unresolved rental or return requests, respectively. City unserved is rental only.
- capacity — Effective scenario slots, free slots before opening allocation, free slots at close respectively.
- change — Batch count, mean, population variance, mean minus recorded demand, mean minus forecast and negative share. Units requests per station-hour, squared for variance.
- city — Historical city, registry station key and display name respectively.
- complete — Number of stations and indicators that all registered stations in scope were represented.
- complete_city — Number of stations and indicators that all registered stations in scope were represented.
- contiguous — Nonempty contiguous set, nonempty set and initial inventory membership flags.
- covered — Usable comparisons and number inside inclusive simulated 5th–95th stock bounds. Only mc intervals evaluated.
- crossing — Trips spanning midnight by departure city and subset over 24 hours or with timestamp mismatch.
- daily_mean_mcse — Mean unserved requests per station-day, mean absolute difference from full prefix and average daily cross-station Monte Carlo standard error.
- day — Nominal Pacific midnight, also forecast origin. day0 is the trip-crossing date.
- day0 — Nominal Pacific midnight, also forecast origin. day0 is the trip-crossing date.
- departure_requests — Demand requests for rentals or returns. Forecast means, historical completions or scenario averages according to method. Coverage uses pre-draw means.
- dock_count — Registered station or aggregate capacity in slots.
- docks — Effective scenario slots, free slots before opening allocation, free slots at close respectively.
- draw — Zero-based draw ID or number of draws, respectively.
- draws — Zero-based draw ID or number of draws, respectively.
- earlier_blocks — Number of earlier compatible ordinary validation dates.
- effective — Observed opening bikes plus available docks, slots.
- eligible — Phase 2 freshness, valid historical start, historical inclusion, no clock discontinuity and requested scope flags respectively.
- empty_hours — Expected count of hourly closings at zero bikes or free docks. Duration proxy only.
- empty_polls — Number of polls overall, showing no bikes, showing no docks or unequal registered and effective capacity respectively.
- end_error — Maximum absolute hourly discrepancy or signed hour-23 discrepancy, bikes. Null without usable reference.
- end_stock — Active bikes at start after opening changes, close, minimum or maximum across events, averaged over paths.
- endpoint — Rental or return and forecast, raw residual-added, clipped or rounded integer stage.
- envelope_feasible — Integer lower and upper hourly fluid envelope and nonempty flag. Bounds undefined for varying capacity.
- envelope_high — Integer lower and upper hourly fluid envelope and nonempty flag. Bounds undefined for varying capacity.
- envelope_low — Integer lower and upper hourly fluid envelope and nonempty flag. Bounds undefined for varying capacity.
- error_sum — Sum of absolute, squared or signed active stock errors against usable snapshots, in bikes or bikes squared.
- exact_bound — Whether independent interval bounds apply, and sums of lower and upper openings in bikes.
- expected_end — Mean day-end active inventory, bikes.
- external_add — Lower bound on external additions or removals. Null when interval test is invalid.
- external_remove — Lower bound on external additions or removals. Null when interval test is invalid.
- extra_supply — Available pickups beyond mandatory pickups, bikes.
- feasible — Nonempty contiguous set, nonempty set and initial inventory membership flags.
- feasible_set — Space-separated acceptable integer openings. Empty string means infeasible.
- first_day — First and last simulated dates in a processing batch.
- flagged — Trips spanning midnight by departure city and subset over 24 hours or with timestamp mismatch.
- flagged_crossings — Recorded crossings at midnight and flagged subset. Null for partial scopes.
- free_docks — Effective scenario slots, free slots before opening allocation, free slots at close respectively.
- fulfilled — Fulfilled rentals or accepted returns, counts.
- full_hours — Expected count of hourly closings at zero bikes or free docks. Duration proxy only.
- full_polls — Number of polls overall, showing no bikes, showing no docks or unequal registered and effective capacity respectively.
- held — Unavailable physical bikes on site at hour close, change at hour start, day-end level or mean daily maximum respectively.
- held_change — Unavailable physical bikes on site at hour close, change at hour start, day-end level or mean daily maximum respectively.
- held_end — Unavailable physical bikes on site at hour close, change at hour start, day-end level or mean daily maximum respectively.
- high — Minimum and maximum feasible starts. Use feasible_set for gaps. Null if infeasible.
- hour — Local label 0–23. Closing stock aligns with the next hour boundary.
- ideal_delta — Signed opening change versus initial inventory, bikes.
- illustrative_net — Signed ideal city change and gross positive internal transfers in bikes.
- implied_transit — Opening proxy (zero-relative if partial) minus cumulative served net flow, bikes.
- infeasible — Counts of feasible stations needing change, empty sets, or internal assignments outside acceptable sets.
- initial — Opening bicycles before allocation, proposed scenario start, or observed usable snapshot respectively.
- initial_rental — Probability of no missed request at selected target or original start for the indicated endpoint.
- initial_return — Probability of no missed request at selected target or original start for the indicated endpoint.
- internal — Illustrative independent choice and conservation-adjusted opening in bikes.
- internal_delta — Signed opening change versus initial inventory, bikes.
- interventions — Counts of feasible stations needing change, empty sets, or internal assignments outside acceptable sets.
- last_day — First and last simulated dates in a processing batch.
- latitude — Registry degrees north and east respectively.
- longitude — Registry degrees north and east respectively.
- loss_arrivals — Total fractional missed requests and no-miss/no-hold flags for the specified first endpoint.
- loss_departures — Total fractional missed requests and no-miss/no-hold flags for the specified first endpoint.
- low — Minimum and maximum feasible starts. Use feasible_set for gaps. Null if infeasible.
- mandatory_delivery — Sum of defined station minimum deliveries, minimum pickups, maximum deliveries or maximum pickups in bikes.
- mandatory_pickup — Sum of defined station minimum deliveries, minimum pickups, maximum deliveries or maximum pickups in bikes.
- max_delivery — Required minimum or useful maximum directional adjustment to set extremes in bikes. Null without feasible set.
- max_error — Maximum absolute hourly discrepancy or signed hour-23 discrepancy, bikes. Null without usable reference.
- max_pickup — Required minimum or useful maximum directional adjustment to set extremes in bikes. Null without feasible set.
- max_stock — Active bikes at start after opening changes, close, minimum or maximum across events, averaged over paths.
- max_useful_delivery — Sum of defined station minimum deliveries, minimum pickups, maximum deliveries or maximum pickups in bikes.
- mean — Batch count, mean, population variance, mean minus recorded demand, mean minus forecast and negative share. Units requests per station-hour, squared for variance.
- mean_abs_gap_to_full — Mean unserved requests per station-day, mean absolute difference from full prefix and average daily cross-station Monte Carlo standard error.
- mean_loss — Mean unserved requests per station-day, mean absolute difference from full prefix and average daily cross-station Monte Carlo standard error.
- mean_peak_held — Unavailable physical bikes on site at hour close, change at hour start, day-end level or mean daily maximum respectively.
- method — replay uses recorded minutes, policy_replay replays after forecast allocation, departures/arrivals are fractional first-order batches, mc uses empirical draws.
- min_delivery — Required minimum or useful maximum directional adjustment to set extremes in bikes. Null without feasible set.
- min_pickup — Required minimum or useful maximum directional adjustment to set extremes in bikes. Null without feasible set.
- min_stock — Active bikes at start after opening changes, close, minimum or maximum across events, averaged over paths.
- mismatches — Number of polls overall, showing no bikes, showing no docks or unequal registered and effective capacity respectively.
- miss_rental — Mean unresolved rental or return requests, respectively. City unserved is rental only.
- miss_return — Mean unresolved rental or return requests, respectively. City unserved is rental only.
- model — Frozen forecast ID or observed for historical replay.
- n — Batch count, mean, population variance, mean minus recorded demand, mean minus forecast and negative share. Units requests per station-hour, squared for variance.
- negative_share — Batch count, mean, population variance, mean minus recorded demand, mean minus forecast and negative share. Units requests per station-hour, squared for variance.
- no_move — Nonempty contiguous set, nonempty set and initial inventory membership flags.
- observed_end — Usable historical next opening in bikes, null if absent, stale, ambiguous or beyond study.
- opening — Candidate or assigned initial bicycles respectively.
- opening_bikes — Opening bicycles before allocation, proposed scenario start, or observed usable snapshot respectively.
- opening_docks — Free slots at the historical opening snapshot.
- opening_transit_proxy — Recorded crossings at midnight and flagged subset. Null for partial scopes.
- operator_add — Bikes added or removed once at midnight. Hourly begin_stock already includes the adjustment.
- operator_remove — Bikes added or removed once at midnight. Hourly begin_stock already includes the adjustment.
- ordinary_day — Phase 2 freshness, valid historical start, historical inclusion, no clock discontinuity and requested scope flags respectively.
- outside_set — Counts of feasible stations needing change, empty sets, or internal assignments outside acceptable sets.
- p05 — Empirical nearest 5th or 95th percentile of active closing bikes, hourly or daily.
- p05_end — Empirical nearest 5th or 95th percentile of active closing bikes, hourly or daily.
- p95 — Empirical nearest 5th or 95th percentile of active closing bikes, hourly or daily.
- p95_end — Empirical nearest 5th or 95th percentile of active closing bikes, hourly or daily.
- p95_loss — Upper empirical 95th percentile of daily total or endpoint-specific unserved requests.
- p95_miss_rental — Upper empirical 95th percentile of daily total or endpoint-specific unserved requests.
- p95_miss_return — Upper empirical 95th percentile of daily total or endpoint-specific unserved requests.
- p_empty — Probability of touching zero bikes or capacity at any point in the row period, including opening.
- p_full — Probability of touching zero bikes or capacity at any point in the row period, including opening.
- p_hold — Probability of held stock at this candidate or selected target.
- p_miss_rental — Fraction of draws with at least one unserved request of the indicated type.
- p_miss_return — Fraction of draws with at least one unserved request of the indicated type.
- p_negative — Share of paths below zero transit and mean nonnegative size of that shortfall, bikes.
- period — Validation through June or test July–August 2015.
- policy — initial uses scenario opening, internal conserves city inventory, ideal uses independent targets.
- polls — Number of polls overall, showing no bikes, showing no docks or unequal registered and effective capacity respectively.
- prior_mean — Mean valid midnight bikes strictly before this day.
- proposed_opening — Opening bicycles before allocation, proposed scenario start, or observed usable snapshot respectively.
- rate_rental — 1 minus total missed divided by total requests for that type. No requests gives rate one.
- rate_return — 1 minus total missed divided by total requests for that type. No requests gives rate one.
- reason — Inclusion or exclusion code. no_eligible_block also covers forced day-type mismatch.
- registered — Registered station or aggregate capacity in slots.
- removal_required — Bikes above opening capacity. Such starts are excluded.
- removals — Bikes added or removed once at midnight. Hourly begin_stock already includes the adjustment.
- rental_requests — Demand requests for rentals or returns. Forecast means, historical completions or scenario averages according to method. Coverage uses pre-draw means.
- rental_threshold — Zero-based configuration index and minimum no-miss probabilities for rentals and returns.
- rentals — Demand requests for rentals or returns. Forecast means, historical completions or scenario averages according to method. Coverage uses pre-draw means.
- requested_cumulative — Running arrival minus departure totals for requests or accepted/fulfilled events.
- return_requests — Demand requests for rentals or returns. Forecast means, historical completions or scenario averages according to method. Coverage uses pre-draw means.
- return_threshold — Zero-based configuration index and minimum no-miss probabilities for rentals and returns.
- returns — Demand requests for rentals or returns. Forecast means, historical completions or scenario averages according to method. Coverage uses pre-draw means.
- safe_arrivals — Total fractional missed requests and no-miss/no-hold flags for the specified first endpoint.
- safe_departures — Total fractional missed requests and no-miss/no-hold flags for the specified first endpoint.
- scenario — Configuration key. All departures from baseline are hypothetical.
- scored — Usable comparisons and number inside inclusive simulated 5th–95th stock bounds. Only mc intervals evaluated.
- seconds_full_batch — Probability of any empty state, and elapsed seconds for the complete batch.
- selected — Phase 2 freshness, valid historical start, historical inclusion, no clock discontinuity and requested scope flags respectively.
- served_cumulative — Running arrival minus departure totals for requests or accepted/fulfilled events.
- silent_hours — Eligible hour labels without a status reading.
- snapshot_age_s — As-of timestamp and age in seconds at midnight.
- snapshot_at — As-of timestamp and age in seconds at midnight.
- snapshot_usable — Phase 2 freshness, valid historical start, historical inclusion, no clock discontinuity and requested scope flags respectively.
- source_day — Earlier ordinary day used for a paired residual block.
- sq_error_sum — Sum of absolute, squared or signed active stock errors against usable snapshots, in bikes or bikes squared.
- stage — Rental or return and forecast, raw residual-added, clipped or rounded integer stage.
- station_days — Number of station-days in the batch.
- station_id — Historical city, registry station key and display name respectively.
- station_name — Historical city, registry station key and display name respectively.
- station_stock — Total active plus held bikes at stations at hour close.
- stations — Number of stations and indicators that all registered stations in scope were represented.
- stockout_probability — Probability of any empty state, and elapsed seconds for the complete batch.
- suspected_idle — Recorded endpoint count and retrospective seven-day zero-run flag respectively.
- target — Illustrative independent choice and conservation-adjusted opening in bikes.
- target_hold — Probability of held stock at this candidate or selected target.
- target_rental — Probability of no missed request at selected target or original start for the indicated endpoint.
- target_return — Probability of no missed request at selected target or original start for the indicated endpoint.
- threshold_id — Zero-based configuration index and minimum no-miss probabilities for rentals and returns.
- transferred — Signed ideal city change and gross positive internal transfers in bikes.
- unmet_delivery — Remaining shortages below or excesses above defined feasible extremes after internal allocation.
- unmet_pickup — Remaining shortages below or excesses above defined feasible extremes after internal allocation.
- unresolved_gap — Share of paths below zero transit and mean nonnegative size of that shortfall, bikes.
- unserved — Mean unresolved rental or return requests, respectively. City unserved is rental only.
- valid_start — Phase 2 freshness, valid historical start, historical inclusion, no clock discontinuity and requested scope flags respectively.
- variance — Batch count, mean, population variance, mean minus recorded demand, mean minus forecast and negative share. Units requests per station-hour, squared for variance.

Summary CSVs group by the leading identification columns. Service totals sum expected counts. Rate denominators pool requests. MAE, RMSE and bias pool usable hourly readings. End MAE and signed end error use n_end available final references. max_error and p95_loss average station-day maxima and quantiles. coverage90 divides covered by scored. Matched scenario changes use only shared station-days. External bounds sum exact days only. All other descriptive probabilities and hourly-count proxies average station-days equally.