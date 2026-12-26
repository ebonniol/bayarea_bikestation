# Economic assumptions | Phase 7

All rates in [the editable registry](../../config/economic_optimization.json) are illustrative USD. No operator invoices, actual fares, ownership contracts, insurance records or wage schedules were identified as verified project inputs. No reference year or inflation conversion applies. The figures are round experimental values intended to put plausible trade-offs within the search range. They are unsuitable for procurement or profit forecasts.

| Component | Low operating | Central | High operating | Accounting rationale |
|---|---:|---:|---:|---|
| Daily availability per vehicle |10|40|100|Commitment even on idle days. Excludes distance, labor and dispatch.|
| Dispatch per vehicle used |0|8|20|Incremental release and administrative expense. Excludes timed work.|
| Distance per km |0.25|0.55|1|Fuel and mileage-related wear only.|
| Labor per vehicle-hour |15|25|45|One crew per vehicle, paid only for modeled operating time.|
| Extra per station event |0|0|0|No separate nonlabor consumable assumed.|
| Rental failure |6|6|6|Illustrative access penalty, potentially including inconvenience.|
| Return failure |4|4|4|Separate disruption value for inability to dock.|
| Gross initial depot bike |2|2|2|Preference for direct reuse. No permanent withdrawal or acquisition assumed.|
| Aggregate rate shortfall unit |0|0|0|Optional additional service floor penalty.|

The 6 to 4 split tests a modest preference for rental availability. Counts are endpoint failures. The same customer may be represented more than once. Values are neither fares nor measured lost revenue. A depot withdrawal incurs a preference penalty once even if that bike returns. No extra net withdrawal charge is applied.

## Sensitivity design

Central operations are compared with low and high bundles, zero and 120 daily availability, 30 dispatch, 2 per km, 50 hourly labor, 0 and 20 per depot bike, and endpoint pairs (1,1), (2,2), (20,20), (12,4) and (6,12). The interaction uses 120 daily availability and 12 per missed rental. The floor case adds 25 per unit of aggregate shortfall below 95% across station directions. This intentionally adds weight to low relative service even when absolute failures are small. The optional incremental handling price remains zero in published runs and is exercised in tests.

The base homogeneous fleet has 12-bike capacity. Compare 5, 16 and 20 at identical rates, then a separate 20-bike type with 65 daily availability, 12 dispatch and 0.85 per km. Handling minutes can vary through the interface. No mixed fleets. Six opening depot bikes and storage for 40 are inherited except in the zero-stock case. Each vehicle has 150 minutes and 28 km. Stations require three setup minutes, 0.5 minutes per bike and depot events 0.4 per bike. All are assumptions.

The two-day fixed-fleet comparison commits availability on both dates and charges dispatch separately. Stocks reset daily. No interday carry, paid minimum shifts, overtime, route congestion interaction or labor sharing is represented. The weekend and high-demand weekday were deliberately chosen and do not define a typical annual calendar.

Road tables © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) via [FOSSGIS OSRM](https://routing.openstreetmap.de/about.html) · [Fix the map](https://www.openstreetmap.org/fixthemap). Source data under [ODbL](https://opendatacommons.org/licenses/odbl/1-0/). Cached car tables retrieved December 25, 2026 have unknown graph vintage. The [snap audit](optimization_refinement_snaps.csv) records original and snapped positions. Unreachable pairs stay unavailable. Geodesic runs use the original sphere and 20 km/h proxy separately.
