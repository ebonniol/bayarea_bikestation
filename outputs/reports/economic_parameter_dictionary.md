# Economic parameters and output contract

[Editable values](../../config/economic_optimization.json) · [Units, rationale and provenance](economic_assumptions.md) · [Exact field types, byte sizes and row counts](economic_optimization_metadata.json)

All economic inputs are hypothetical, finite and nonnegative. Zero disables a term. Rates are USD per unit.

| Registry key | Unit or interpretation | Accounting column |
|---|---|---|
|fixed_vehicle_cost_per_day|Available vehicle per day|availability|
|dispatch_cost_per_vehicle|Vehicle actually used|dispatch|
|cost_per_km|Kilometre driven|mileage|
|labor_cost_per_hour|Vehicle operating hour|labor|
|optional_handling_cost_per_event|Station bike handled, excluding labor|handling|
|penalty_per_unfulfilled_rental|Expected failed rental|rental_penalty|
|penalty_per_unfulfilled_return|Expected blocked return|return_penalty|
|penalty_per_initial_depot_bike|Bike loaded at origin|depot_penalty|
|shortfall_cost|Unit of summed rate deficit|floor_penalty|

Service_target is the common fraction for each endpoint. Profiles override central fields individually. The fee grid is per available vehicle-day. Modes give seconds per positive-fleet MILP and local-search rounds. Road keys identify cached matrices. Seed 710 controls HiGHS. Phase 5.1 controls the demand draws separately.

## Local tables

The economic_ prefix applies under outputs/economic_optimization. Each Parquet has a CSV preview. The full schema is in metadata. Treat string IDs as opaque. The case field identifies the combination of date, city, model, travel source, vehicle, depot and prices.

- instances has one row per case. Fleet is the preferred count. Used is the number dispatched. Q is carrying capacity. Stock is gross opening depot availability. Matrix identifies the cached file. Rates and competing sizes are JSON. Lower is the minimum valid fleet bound. Certified applies to the full objective. Fleet_separated excludes only other fleet sizes. Runtime covers case computation and plan exchange excluding precomputed solver time.
- candidate_solutions contains id, case, fleet, method, physical validation and all costs. Initial is zero dispatch. Reference and prior identify Phase 6.1 starts rescored at destination settings. Carry reuses a smaller fleet. Greedy, local, construct and milp are monetary searches. From indicates a revalidated exchange from another fleet or profile. Equivalent route orders may share physical checks.
- fleet_comparison has one winning id per case and fleet. Chosen marks the preferred size. Selected_solutions is the preferred subset. Prior is the cheapest compatible older portfolio or no action at that N. Reference is a compatible earlier selected base plan, blank if unavailable. Milp is a validated new monetary incumbent if present. Status describes solver termination, not how the winning plan was generated. Lower and gap apply to that size including fixed fees.
- R and T are planning expected rental and return failures. P is summed shortfall. H is station handling volume. D is km. S is gross opening depot loading. Depot_returns and depot_end are distinct. Net_usage is station stock increase. Changed counts stations. Minutes sum complete vehicle time. Operator combines the first five accounting columns. Service combines both failed-request penalties and floor. Total adds the depot preference. Variable excludes fleet availability only. Gross_avoided compares service to the zero fleet. Benefit equals baseline minus total. Pct_change uses the opposite sign and is null for zero baseline.
- station_allocations uses id and station_id. Final minus initial is a net delivery. Original coordinates, assumed depot coordinates, capacity and station-level planning losses are included. Routes uses id and zero-based vehicle. Start_load, returned, stops, peak, km and minutes summarize used tours only. Route_stops adds seq. Origin 0 and terminal −1 represent the same depot. Arrival and departure are loads. Service, travel and cum_minutes are minutes. Cum_km includes the incoming leg.
- independent_evaluation uses id for each frozen size. Probabilities and percentiles use 512 paired paths. Operator and depot penalties are frozen. Benefit_se is a conditional Monte Carlo standard error. Rates are fulfilled fractions of aggregate expected requests, with one at zero demand.
- solver_benchmarks uses case and fleet. Objective and bound exclude fixed fees. Incumbent_total adds availability. Full_bound also incorporates the structural lower bound. Solve_id identifies reusable variable problems. Null values indicate unavailable solver statistics. Solver seconds must not be summed across repeated solve IDs.
- common_fleet sums two reset dates at common N. Used is dispatch-days. Break_even compares adjacent sizes and baseline to each positive size. Equal_value and rental_value are USD per failed endpoint and fixed_per_added is USD per added available vehicle-day.

Cost breakdown, validation fields, capacity and sensitivity are projections or joins of these tables. Their readable CSVs avoid duplicating large local data. The availability sweep shifts matching costs and bounds and reselects the fleet on each price grid point. It introduces no new route IDs.
