# Refinement tables
All files use the refinement_ prefix under outputs/optimization_refinement. See [field definitions](optimization_economic_handoff.md).

## instances · 27 rows

|Column|Parquet type|
|---|---|
|instance|VARCHAR|
|city|VARCHAR|
|date|VARCHAR|
|model|VARCHAR|
|identity|VARCHAR|
|travel_source|VARCHAR|
|profile|VARCHAR|
|fleet|BIGINT|
|Q|BIGINT|
|stock|BIGINT|
|depot_lat|DOUBLE|
|depot_lon|DOUBLE|
|max_minutes|BIGINT|
|km_limit|BIGINT|
|blockers|VARCHAR|
|max_transfer|BIGINT|
|weights|VARCHAR|
|references|VARCHAR|

## solver_progress · 67 rows

|Column|Parquet type|
|---|---|
|instance|VARCHAR|
|city|VARCHAR|
|date|VARCHAR|
|model|VARCHAR|
|identity|VARCHAR|
|travel_source|VARCHAR|
|mode|VARCHAR|
|policy|VARCHAR|
|limit|BIGINT|
|candidate_id|VARCHAR|
|solver|VARCHAR|
|objective|DOUBLE|
|bound|DOUBLE|
|gap|DOUBLE|
|seconds|DOUBLE|
|incumbent|BOOLEAN|
|proven|BOOLEAN|
|variables|BIGINT|
|constraints|BIGINT|
|binary|BIGINT|
|integers|BIGINT|
|nodes|DOUBLE|
|status|VARCHAR|

## station_allocations · 16,958 rows

|Column|Parquet type|
|---|---|
|id|VARCHAR|
|station_id|BIGINT|
|initial|BIGINT|
|final|BIGINT|
|lat|DOUBLE|
|lon|DOUBLE|
|name|VARCHAR|

## routes · 585 rows

|Column|Parquet type|
|---|---|
|id|VARCHAR|
|vehicle|BIGINT|
|km|DOUBLE|
|minutes|DOUBLE|
|start_load|BIGINT|
|returned|BIGINT|
|stops|BIGINT|
|peak|BIGINT|
|time_fraction|DOUBLE|
|load_fraction|DOUBLE|

## route_stops · 6,600 rows

|Column|Parquet type|
|---|---|
|id|VARCHAR|
|vehicle|BIGINT|
|seq|BIGINT|
|previous|DOUBLE|
|node|BIGINT|
|name|VARCHAR|
|lat|DOUBLE|
|lon|DOUBLE|
|km|DOUBLE|
|travel|DOUBLE|
|arrival|BIGINT|
|pickup|BIGINT|
|delivery|BIGINT|
|departure|BIGINT|
|initial|DOUBLE|
|final|DOUBLE|
|service|DOUBLE|
|cum_km|DOUBLE|
|cum_minutes|DOUBLE|

## selection_history · 74 rows

|Column|Parquet type|
|---|---|
|instance|VARCHAR|
|city|VARCHAR|
|date|VARCHAR|
|model|VARCHAR|
|identity|VARCHAR|
|travel_source|VARCHAR|
|mode|VARCHAR|
|selected_id|VARCHAR|
|method|VARCHAR|
|score|DOUBLE|
|bound|DOUBLE|
|gap|DOUBLE|
|target|DOUBLE|
|reached|VARCHAR|
|seconds|DOUBLE|

## economic_handoff · 542 rows

|Column|Parquet type|
|---|---|
|instance|VARCHAR|
|city|VARCHAR|
|date|VARCHAR|
|model|VARCHAR|
|identity|VARCHAR|
|travel_source|VARCHAR|
|profile|VARCHAR|
|fleet|BIGINT|
|Q|BIGINT|
|stock|BIGINT|
|depot_lat|DOUBLE|
|depot_lon|DOUBLE|
|max_minutes|BIGINT|
|km_limit|BIGINT|
|blockers|VARCHAR|
|max_transfer|BIGINT|
|weights|VARCHAR|
|references|VARCHAR|
|R|DOUBLE|
|T|DOUBLE|
|P|DOUBLE|
|H|BIGINT|
|D|DOUBLE|
|S|DOUBLE|
|norm_R|DOUBLE|
|norm_T|DOUBLE|
|norm_P|DOUBLE|
|norm_H|DOUBLE|
|norm_D|DOUBLE|
|norm_S|DOUBLE|
|score|DOUBLE|
|station_pickups|BIGINT|
|station_deliveries|BIGINT|
|station_start|BIGINT|
|station_end|BIGINT|
|depot_end|BIGINT|
|net_usage|BIGINT|
|depot_returns|DOUBLE|
|used|DOUBLE|
|changed|BIGINT|
|minutes|DOUBLE|
|validated|BOOLEAN|
|idle|DOUBLE|
|travel_minutes|DOUBLE|
|fixed_minutes|DOUBLE|
|loading_minutes|DOUBLE|
|unloading_minutes|DOUBLE|
|utilization|DOUBLE|
|id|VARCHAR|
|method|VARCHAR|
|status|VARCHAR|
|seconds|DOUBLE|
|routed|BOOLEAN|
|reused_from|VARCHAR|
|depot_change|BIGINT|
|planning_loss|DOUBLE|
|selected_id|VARCHAR|
|selected|BOOLEAN|
|bound|DOUBLE|
|gap|DOUBLE|
|requests_rental|DOUBLE|
|requests_return|DOUBLE|
|fulfilled|DOUBLE|
|accepted|DOUBLE|
|miss_rental|DOUBLE|
|miss_return|DOUBLE|
|failures|DOUBLE|
|evaluation_shortfall|DOUBLE|
|rental_rate|DOUBLE|
|return_rate|DOUBLE|
|evaluation_seed|BIGINT|
|evaluation_draws|BIGINT|
|avoided|DOUBLE|
|evaluation_stream|VARCHAR|
|planning_stream|VARCHAR|
|reason|VARCHAR|

## selected_solutions · 27 rows

|Column|Parquet type|
|---|---|
|instance|VARCHAR|
|city|VARCHAR|
|date|VARCHAR|
|model|VARCHAR|
|identity|VARCHAR|
|travel_source|VARCHAR|
|profile|VARCHAR|
|fleet|BIGINT|
|Q|BIGINT|
|stock|BIGINT|
|depot_lat|DOUBLE|
|depot_lon|DOUBLE|
|max_minutes|BIGINT|
|km_limit|BIGINT|
|blockers|VARCHAR|
|max_transfer|BIGINT|
|weights|VARCHAR|
|references|VARCHAR|
|R|DOUBLE|
|T|DOUBLE|
|P|DOUBLE|
|H|BIGINT|
|D|DOUBLE|
|S|DOUBLE|
|norm_R|DOUBLE|
|norm_T|DOUBLE|
|norm_P|DOUBLE|
|norm_H|DOUBLE|
|norm_D|DOUBLE|
|norm_S|DOUBLE|
|score|DOUBLE|
|station_pickups|BIGINT|
|station_deliveries|BIGINT|
|station_start|BIGINT|
|station_end|BIGINT|
|depot_end|BIGINT|
|net_usage|BIGINT|
|depot_returns|DOUBLE|
|used|DOUBLE|
|changed|BIGINT|
|minutes|DOUBLE|
|validated|BOOLEAN|
|idle|DOUBLE|
|travel_minutes|DOUBLE|
|fixed_minutes|DOUBLE|
|loading_minutes|DOUBLE|
|unloading_minutes|DOUBLE|
|utilization|DOUBLE|
|id|VARCHAR|
|method|VARCHAR|
|status|VARCHAR|
|seconds|DOUBLE|
|routed|BOOLEAN|
|reused_from|VARCHAR|
|depot_change|BIGINT|
|planning_loss|DOUBLE|
|selected_id|VARCHAR|
|selected|BOOLEAN|
|bound|DOUBLE|
|gap|DOUBLE|
|requests_rental|DOUBLE|
|requests_return|DOUBLE|
|fulfilled|DOUBLE|
|accepted|DOUBLE|
|miss_rental|DOUBLE|
|miss_return|DOUBLE|
|failures|DOUBLE|
|evaluation_shortfall|DOUBLE|
|rental_rate|DOUBLE|
|return_rate|DOUBLE|
|evaluation_seed|BIGINT|
|evaluation_draws|BIGINT|
|avoided|DOUBLE|
|evaluation_stream|VARCHAR|
|planning_stream|VARCHAR|
|reason|VARCHAR|