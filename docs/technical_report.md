# Bay Shift | From recorded trips to a fleet decision

**Decision.** For a given city and historical morning, how many vehicles should be available, which should leave the depot, and what opening bike counts should they deliver? Too few bikes can cost a rental. Too many can prevent a return. Paying for an idle truck also has a cost. The project estimates these trade-offs before service begins.

![Analytical workflow](../portfolio/workflow.svg)

## 1. Observations and quality controls

The four local Bay Area Bike Share tables span August 2013 through August 2015. Station identifiers link transactions and inventory readings. Weather is daily and geographic. It cannot be joined as if it were observed at every station-hour. The [audit](../outputs/reports/data_audit.md), [cleaning report](../outputs/reports/data_cleaning_report.md) and [dictionary](../outputs/reports/data_dictionary.md) describe the contracts.

| Source | Rows | Treatment |
|---|---:|---|
| Stations | 70 | Check unique IDs, positive dock counts, coordinates and installation dates. Registered capacity totals 1,236. |
| Trips | 669,959 | Retain both endpoints. A departure and its arrival can occur in different hours. |
| Status | 71,984,434 | Summarize polls against the installed station-hour grid. Preserve missing coverage and discrepancies. |
| Weather | 3,665 | Retain unique ZIP-days and distinguish unavailable values. |

The resulting 1,208,880 eligible station-hours include quiet periods. Of these, 811,285 (67.1%) had no recorded endpoint. Trips occurred in 819 of 4,046 hours without telemetry. Dropping those hours would erase real demand observations. A silent station may have had no customers or no usable bikes. See [exploration](../outputs/reports/exploratory_data_analysis.md).

## 2. Forecast design and validation

The targets are completed rentals and returns per station and nominal local hour, for 24 hours from midnight. A pooled model can learn shared calendar effects while retaining station identity. Comparisons include weekly and naïve rules, Poisson models with and without history, negative binomial regression and boosted trees. A two-stage hurdle model estimates the probability of activity and the conditional volume given activity. Their product gives an expected count.

Training starts with data through December 2014. Six expanding monthly folds from January to June 2015 support selection. The final fit through June predicts July and August, using only already completed days for updated historical features. Calendar, station and lag features assume immediate historical availability. This is a retrospective test. Earlier exploratory work had seen the full period.

| Mean endpoint absolute error | Historical Poisson | Hurdle | Relative reduction |
|---|---:|---:|---:|
| Validation | 0.4079 | 0.3934 | 3.55% |
| Held-out test | 0.4307 | 0.4167 | 3.24% |

The [forecast report](../outputs/reports/forecasting_report.md) covers 104,160 test station-hours. Test MAE was 0.4140 for arrivals and 0.4194 for departures. Hourly net-flow MAE reached 0.5286. End-of-day cumulative MAE was 2.650 bikes versus 2.645 for the reference. Predicted total net change was +678.5 versus +1 recorded. An improvement on the selection metric therefore does not establish better inventory balance. The app retains both specifications. Forecasts exclude future observed weather.

## 3. Inventory and uncertainty

A historical opening is the last sufficiently recent eligible poll. Later readings do not enter planning. July 8 lacks a valid network opening. Across the test period, 4,270 station-days were usable, including 239 capacity discrepancies. The app limits its catalog to complete eligible city-days, covering 610 city, day and model combinations.

The [simulation](../outputs/reports/inventory_simulation_report.md) uses residual blocks from earlier validation dates to preserve paired flows and shared day effects. For each physically possible integer opening, it measures missed rentals, blocked returns and service shortfalls. The [refinement](../outputs/reports/inventory_refinement_report.md) expands nested planning samples. Relative to the first 128 draws, 27.2% of hurdle service sets changed and 1.2% switched feasibility. A hard service filter could exclude useful plans. The economic model keeps all physical openings and assigns an optional cost to shortfalls.

Planning curves select decisions. Separate conditional draws evaluate frozen decisions. Historical replay answers a third question using recorded completions. None of these measures true abandoned demand. The app's hour-by-hour chart instead applies mean departures before mean returns. Clipping inventory at physical limits is nonlinear, so this chart need not reproduce stochastic daily losses.

## 4. Joint redistribution and economics

[The formulation](mathematical_formulation.md) links a chosen opening at every station to a connected depot route. Each visit changes a truck's load by the opposite of the station change. An audit replays the ordered stops, checks limits and recomputes the bill. Distance estimates use either a straight-line proxy or a frozen directed car matrix. Screen lines convey sequence only.

The [routing benchmark](../outputs/reports/redistribution_optimization_report.md) compares inventory relaxation, routing and joint search. [Refinement](../outputs/reports/optimization_refinement_report.md) adds previously feasible alternatives, greedy construction and local route and quantity changes. The monetary planner evaluates availability from zero through four trucks, charging availability separately from dispatch. Fast search is heuristic. Standard and Thorough add bounded HiGHS searches. A carried plan can leave extra vehicles idle. Independent replay and physical checks precede ranking. An incumbent is a feasible upper bound on cost. A lower bound quantifies what may still be gained.

### San Francisco, Tuesday August 25, 2015

The [economic study](../outputs/reports/economic_optimization_report.md) contains 145 fleet comparisons across 29 experiments. With 12-bike trucks, the hurdle model, road distances and central assumptions, the planning objective by available fleet was as follows.

![Modeled fleet costs](../portfolio/fleet.svg)

| Planning measure | No fleet | One vehicle |
|---|---:|---:|
| Expected missed rentals | 115.28 | 81.13 |
| Expected blocked returns | 159.79 | 131.56 |
| Service penalties | $1,330.83 | $1,013.04 |
| Operator expense | $0 | $119.94 |
| Total objective | $1,330.83 | $1,132.98 |

The modeled reduction is $197.85 (14.87%). Evaluation on separate draws gives $195.93. The route visits 19 stations, collects and delivers 56 bikes each, needs no starting depot load and travels 17.43 km. At 149.66 minutes it has about 21 seconds of slack. This is a fragile operating plan.

The next competing fleet lower bound was $1,168.83. This exceeds the one-vehicle feasible cost. Within these assumptions and fleet range, the fleet size is separated. Its routing lower bound of $1,130.46 leaves a 0.223% gap. No claim of a globally optimal route follows.

## 5. Application and interpretation

![System architecture](../portfolio/architecture.svg)

The frozen **interactive** fast example has a smaller search budget. Its cost is $1,156.31 against $1,330.83, or $174.52 modeled benefit (13.11%). It moves 48 bikes in each direction and lowers estimated unmet requests from 275.07 to 217.22. Its overall gap is 11.58%. The fleet is not proven for that run. These figures should never be combined with the research benchmark's independent evaluation.

The frontend keeps draft inputs separate from submitted settings. Overview, Routes and Technical details explain the recommendation, execution and evidence. The release reads a bundled scenario immediately. A different request needs the API. If it fails, the previous result remains labeled and the visitor can reset to the example. A separate static origin is needed for availability during a complete backend outage.

See [validation](../outputs/reports/final_validation_report.md), [reproduction](reproducibility.md) and [future work](limitations_and_future_work.md). An operational pilot would require measured costs, feasible issue times and demand observations beyond completions.
