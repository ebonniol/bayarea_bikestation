# Phase 6 data dictionary

[Exact Parquet types, row counts, byte sizes and configuration](optimization_metadata.json) · [Preference definitions](redistribution_math_formulation.md)

Local optimization_*.parquet tables under outputs/optimization have same-stem CSV previews. Dates are nominal local dates. All quantities are bicycles unless indicated. Metrics with missing routing fields have no assigned route. Zero denotes a measured or computed zero. All solutions are hypothetical.

|Table suffix|Grain and contents|
|---|---|
|instances|One integer instance per city, date, model, scenario and profile. Matrix identifies a cached JSON file. Depot coordinates are degrees. Q is carrying capacity. Fleet is available vehicles. km and minutes are per-route limits. Budget is the optional combined km limit. Infeasible and unstable count hard-target and uncertainty flags.|
|station_allocations|One id and station_id. Initial and final stock, modeled capacity, geography, original hard-set feasibility and unresolved stability.|
|results|One id per validated policy. id combines instance and policy. R,T,P,H,D,S are raw planning components and norm_ fields divide by fixed references. Score sums weighted normalized terms. Seconds records solver execution or policy construction. Gap is fractional. Used counts nonempty routes. Minutes sums vehicle operating times.|
|routes|One id and zero-based vehicle. Start_load and returned are gross depot movements. Peak is the largest departure load. Stops exclude depots.|
|route_stops|One id, vehicle and seq. Includes arc loads, previous and current node, geometry coordinates, station initial and final stock, pickup onto vehicle, delivery off vehicle, arrival and departure loads, incoming km and travel minutes, service minutes and cumulative km and minutes after handling. Node 0 loads and −1 unloads. Depot event quantities are excluded from H.|
|evaluation|One id. Independent expected daily misses and demand-weighted fulfillment per endpoint. Zero requests count as fully served. Failures sum both directions.|
|solver_benchmarks|One optimization attempt per id, including failed attempts. Bound is a lower bound when reported. Incumbent means a primal solution exists. Proven distinguishes certified optima. Integer counts exclude binaries. Fallback records the exception class.|
|exclusions|One unusable station, date and model. All 140 records are July 8 stale openings.|

The result and stop tables incorporate depot and load fields to avoid duplicate Parquets. Review CSVs in outputs/reports provide additional views.

- optimization_model_comparison joins validated plans to independent results. Duration_limit is the route limit and minutes is actual modeled time. Avoided is baseline minus independent failures, reduction divides by baseline or is null at zero. Above_bound subtracts the matching joint lower bound from routed planning scores.
- optimization_depot_metrics distinguishes station handling from net_usage (station increase), depot_change (opposite sign), initial loading S and gross returns. Direct_min and direct_max bound station-sourced deliveries under fixed routes by using depot-sourced or station-sourced bikes first. No serial-number identity is assumed.
- optimization_vehicle_metrics summarizes active vehicles. optimization_validation reports station-plus-depot residual balance_error and the separate gross_error from initial loads and returns. Max_move is the largest absolute station change. A validation failure prevents publication.
- optimization_tradeoffs includes routed records and observed frontier membership. optimization_solver_benchmarks adds the inventory-only maximum transfer and its one-visit capacity diagnostic to all attempt rows, including joint rows where the allocation is free to change.
- The matrices directory stores source, creation time, assumptions, coordinates and ordered pairs. See [road contract](redistribution_assumptions.md). The dashboard selects only precomputed plans. The fleet indicators in the ledger start at one for readability.
