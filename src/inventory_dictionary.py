"""Field guide backed by physical DuckDB types."""
GUIDE={
"opening_audit":("day, station_id","All 2015 labels in the forecast window. Historical diagnostic fields only. selected marks run scope."),
"transit_proxy":("day0, city","Historical trip timestamps. Missing city-day implies no recorded crossing. Retrospective only."),
"inventory_inputs":("day, station_id, hour, model","Prior metadata, midnight inventory and frozen forecast means. No future measurements."),
"deterministic_inventory":("day, station_id, hour, model, method","Forecast fractional or historical replay paths. Baseline only."),
"stochastic_inventory_summary":("day, station_id, hour, model, scenario, policy","Simulated means by hour with empirical inventory quantiles."),
"example_paths":("day, station_id, hour, model, draw","Selected integer paths for illustration. A single path has degenerate quantiles."),
"inventory_validation":("day, station_id, model, method, scenario, policy","One simulated station-day and its retrospective scoring sums."),
"inventory_targets":("day, station_id, model, scenario, threshold_id","Station requirements and allocations. Join candidate curves by day, station, model and scenario."),
"opening_inventory_candidates":("day, station_id, model, scenario, opening","All possible integer starts using the same demand paths."),
"city_inventory_balance":("day, city, model, scenario, threshold_id","Aggregate bounds, independent within each historical city."),
"accounting":("day, city, hour, model, method, scenario, policy","Hourly aggregate ledger, with Network as a separate total. Do not sum Network and city rows together."),
"scenario_coverage":("day, station_id, scenario, model","Eligibility including invalid starts and demand at excluded stations."),
"residual_dates":("day, scenario, draw","Source block shared by all stations and models. Each model contributes its own paired errors."),
"draw_diagnostics":("model, scenario, endpoint, stage, first_day","Batch moments before and after rounding."),
"convergence":("model, first_day, draws","Nested simulation prefixes in each date batch. Timing includes candidate and policy path calculation.")
}

FIELDS={}
def define(names,text):
    FIELDS.update({name:text for name in names.split()})

define("day day0","Nominal Pacific midnight, also forecast origin. day0 is the trip-crossing date.")
define("period","Validation through June or test July–August 2015.")
define("hour","Local label 0–23. Closing stock aligns with the next hour boundary.")
define("city station_id station_name","Historical city, registry station key and display name respectively.")
define("latitude longitude","Registry degrees north and east respectively.")
define("model","Frozen forecast ID or observed for historical replay.")
define("method","replay uses recorded minutes, policy_replay replays after forecast allocation, departures/arrivals are fractional first-order batches, mc uses empirical draws.")
define("policy","initial uses scenario opening, internal conserves city inventory, ideal uses independent targets.")
define("scenario","Configuration key. All departures from baseline are hypothetical.")
define("draw draws","Zero-based draw ID or number of draws, respectively.")
define("source_day","Earlier ordinary day used for a paired residual block.")
define("first_day last_day","First and last simulated dates in a processing batch.")
define("initial proposed_opening opening_bikes","Opening bicycles before allocation, proposed scenario start, or observed usable snapshot respectively.")
define("opening allocation","Candidate or assigned initial bicycles respectively.")
define("opening_docks","Free slots at the historical opening snapshot.")
define("snapshot_at snapshot_age_s","As-of timestamp and age in seconds at midnight.")
define("snapshot_usable valid_start eligible ordinary_day selected","Phase 2 freshness, valid historical start, historical inclusion, no clock discontinuity and requested scope flags respectively.")
define("effective","Observed opening bikes plus available docks, slots.")
define("prior_mean","Mean valid midnight bikes strictly before this day.")
define("reason","Inclusion or exclusion code. no_eligible_block also covers forced day-type mismatch.")
define("earlier_blocks","Number of earlier compatible ordinary validation dates.")
define("silent_hours","Eligible hour labels without a status reading.")
define("polls empty_polls full_polls mismatches","Number of polls overall, showing no bikes, showing no docks or unequal registered and effective capacity respectively.")
define("activity suspected_idle","Recorded endpoint count and retrospective seven-day zero-run flag respectively.")
define("crossing flagged","Trips spanning midnight by departure city and subset over 24 hours or with timestamp mismatch.")
define("dock_count registered","Registered station or aggregate capacity in slots.")
define("capacity free_docks docks","Effective scenario slots, free slots before opening allocation, free slots at close respectively.")
define("begin_stock end_stock min_stock max_stock","Active bikes at start after opening changes, close, minimum or maximum across events, averaged over paths.")
define("held held_change held_end mean_peak_held","Unavailable physical bikes on site at hour close, change at hour start, day-end level or mean daily maximum respectively.")
define("rentals returns rental_requests return_requests departure_requests arrival_requests","Demand requests for rentals or returns. Forecast means, historical completions or scenario averages according to method. Coverage uses pre-draw means.")
define("fulfilled accepted","Fulfilled rentals or accepted returns, counts.")
define("miss_rental miss_return unserved blocked","Mean unresolved rental or return requests, respectively. City unserved is rental only.")
define("operator_add operator_remove additions removals","Bikes added or removed once at midnight. Hourly begin_stock already includes the adjustment.")
define("p_empty p_full","Probability of touching zero bikes or capacity at any point in the row period, including opening.")
define("p_miss_rental p_miss_return","Fraction of draws with at least one unserved request of the indicated type.")
define("rate_rental rate_return","1 minus total missed divided by total requests for that type. No requests gives rate one.")
define("p05 p95 p05_end p95_end","Empirical nearest 5th or 95th percentile of active closing bikes, hourly or daily.")
define("p95_loss p95_miss_rental p95_miss_return","Upper empirical 95th percentile of daily total or endpoint-specific unserved requests.")
define("observed_end","Usable historical next opening in bikes, null if absent, stale, ambiguous or beyond study.")
define("expected_end","Mean day-end active inventory, bikes.")
define("empty_hours full_hours","Expected count of hourly closings at zero bikes or free docks. Duration proxy only.")
define("scored covered","Usable comparisons and number inside inclusive simulated 5th–95th stock bounds. Only mc intervals evaluated.")
define("abs_error_sum sq_error_sum error_sum","Sum of absolute, squared or signed active stock errors against usable snapshots, in bikes or bikes squared.")
define("max_error end_error","Maximum absolute hourly discrepancy or signed hour-23 discrepancy, bikes. Null without usable reference.")
define("threshold_id rental_threshold return_threshold","Zero-based configuration index and minimum no-miss probabilities for rentals and returns.")
define("envelope_low envelope_high envelope_feasible","Integer lower and upper hourly fluid envelope and nonempty flag. Bounds undefined for varying capacity.")
define("loss_departures loss_arrivals safe_departures safe_arrivals","Total fractional missed requests and no-miss/no-hold flags for the specified first endpoint.")
define("p_hold target_hold","Probability of held stock at this candidate or selected target.")
define("feasible_set","Space-separated acceptable integer openings. Empty string means infeasible.")
define("contiguous feasible no_move","Nonempty contiguous set, nonempty set and initial inventory membership flags.")
define("low high","Minimum and maximum feasible starts. Use feasible_set for gaps. Null if infeasible.")
define("min_delivery max_delivery min_pickup max_pickup","Required minimum or useful maximum directional adjustment to set extremes in bikes. Null without feasible set.")
define("target internal","Illustrative independent choice and conservation-adjusted opening in bikes.")
define("ideal_delta internal_delta","Signed opening change versus initial inventory, bikes.")
define("best_rental best_return best_joint_floor","Maximum no-failure probabilities separately or maximum of the smaller of the two, across candidates.")
define("target_rental target_return initial_rental initial_return","Probability of no missed request at selected target or original start for the indicated endpoint.")
define("removal_required","Bikes above opening capacity. Such starts are excluded.")
define("stations complete_city complete","Number of stations and indicators that all registered stations in scope were represented.")
define("station_days","Number of station-days in the batch.")
define("mandatory_delivery mandatory_pickup max_useful_delivery available_pickup","Sum of defined station minimum deliveries, minimum pickups, maximum deliveries or maximum pickups in bikes.")
define("extra_supply","Available pickups beyond mandatory pickups, bikes.")
define("interventions infeasible outside_set","Counts of feasible stations needing change, empty sets, or internal assignments outside acceptable sets.")
define("exact_bound aggregate_low aggregate_high","Whether independent interval bounds apply, and sums of lower and upper openings in bikes.")
define("external_add external_remove","Lower bound on external additions or removals. Null when interval test is invalid.")
define("illustrative_net transferred","Signed ideal city change and gross positive internal transfers in bikes.")
define("unmet_delivery unmet_pickup","Remaining shortages below or excesses above defined feasible extremes after internal allocation.")
define("station_stock","Total active plus held bikes at stations at hour close.")
define("requested_cumulative served_cumulative","Running arrival minus departure totals for requests or accepted/fulfilled events.")
define("opening_transit_proxy flagged_crossings","Recorded crossings at midnight and flagged subset. Null for partial scopes.")
define("implied_transit","Opening proxy (zero-relative if partial) minus cumulative served net flow, bikes.")
define("p_negative unresolved_gap","Share of paths below zero transit and mean nonnegative size of that shortfall, bikes.")
define("endpoint stage","Rental or return and forecast, raw residual-added, clipped or rounded integer stage.")
define("n mean variance bias change negative_share","Batch count, mean, population variance, mean minus recorded demand, mean minus forecast and negative share. Units requests per station-hour, squared for variance.")
define("mean_loss mean_abs_gap_to_full daily_mean_mcse","Mean unserved requests per station-day, mean absolute difference from full prefix and average daily cross-station Monte Carlo standard error.")
define("stockout_probability seconds_full_batch","Probability of any empty state, and elapsed seconds for the complete batch.")


def dictionary(meta):
    rows=["# Inventory data dictionary","All listed tables are local Parquets under outputs/inventory with a CSV preview. Join only at the given keys. The scenario and demand method determine provenance. Null denotes unavailable evidence or an undefined bound, never a zero. Rates and probabilities are fractions. Positive error means simulated minus recorded. The dated configuration describes thresholds and exclusions."]
    fields=set()
    for name,info in meta["tables"].items():
        key,note=GUIDE[name]
        rows.extend([f"## {name} · {info['rows']:,} rows",f"Key — {key}. {note}",
                     " · ".join(f"{k} ({v})" for k,v in info["fields"].items())])
        fields.update(info["fields"])
    rows.append("## Shared glossary")
    rows.append("\n".join(f"- {k} — {FIELDS[k]}" for k in sorted(fields)))
    rows.append("Summary CSVs group by the leading identification columns. Service totals sum expected counts. Rate denominators pool requests. MAE, RMSE and bias pool usable hourly readings. End MAE and signed end error use n_end available final references. max_error and p95_loss average station-day maxima and quantiles. coverage90 divides covered by scored. Matched scenario changes use only shared station-days. External bounds sum exact days only. All other descriptive probabilities and hourly-count proxies average station-days equally.")
    return "\n\n".join(rows)
