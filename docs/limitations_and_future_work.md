# Limitations and future work

The implemented system is a retrospective, single-city, opening-time decision aid. The proposals below require additional evidence or new models.

| Current limitation | Proposed investigation | Test before operational use |
|---|---|---|
| Weather-free forecasts | Archive weather forecasts as issued, including revisions and publication delays. | Compare against the same weather-free folds using only available vintages. |
| Completed trips censor demand | With consent and privacy controls, aggregate app abandonment, unsuccessful unlocks and failed rental attempts. Separate mechanical, payment and inventory causes and remove retries. | Validate against sampled station observations. Report bounds when intent is ambiguous. |
| Station counts obscure bike condition | Link bike IDs across trips, maintenance tickets and availability audits. Treat unobserved gaps as unknown. | Measure the effect of outages and unusable docks before changing effective capacity. |
| Independent endpoint predictions drift | Model linked origins, destinations, duration and bikes in transit. | Reconcile conservation across day boundaries and compare station-day errors. |
| Instantaneous opening moves | Model forecast issue time, depot shifts and dynamic intraday redistribution. | Backtest a rolling horizon with actual information delays, service windows and replanning costs. |
| Centroid depots and illustrative costs | Obtain operator depots, staffing, truck availability, handling times and verified penalties. | Stress test profitability assumptions separately from customer service measures. |
| Contemporary road matrices and schematic lines | Obtain licensed route geometry, turn restrictions and time-dependent travel times. | Compare planned arrivals with measured trips and delay distributions. |
| Narrow historical fleet experiments | Expand seasons, weekdays, cities and extreme demand periods. | Reserve fresh historical periods for independent evaluation and assess stability of fleet choice. |
| Residual bank and search limits | Expand the scenario library, vary dependence, compare robust and stochastic methods, and run longer exact searches. | Report uncertainty intervals, regret, bound gaps and feasible-set stability together. |
| Hosting and usability | Observe provider cold starts and resource use, test assistive technology and recruit first-time users. | Verify anonymous access, embedding restrictions, fallback, comprehension and latency before portfolio integration. |

No field operations, weather-conditioned production forecasts, live station feeds, financial returns or historical truck movements are claimed.
