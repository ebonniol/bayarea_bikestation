# Bay Shift | Project materials

[Source repository](https://github.com/ebonniol/bayarea_bikestation) · [Technical report](../docs/technical_report.md) · [Local demonstration](../docs/reproducibility.md)

A public demo URL is pending external verification.

## Short description

Bay Shift helps bike-share operators decide where to move bicycles before morning demand begins. It combines hourly forecasts, station inventory simulations and truck routing to compare customer service against operating costs. An interactive map shows recommended transfers, expected shortages and how a different fleet or objective changes the plan.

## Expanded description

Bike-share customers need a bicycle when departing and an empty dock when arriving. A morning delivery can prevent missed rentals at one station while leaving another without enough bikes. Bay Shift evaluates both sides of that decision across five Bay Area cities.

The project connects 669,959 historical trips with station locations and almost 72 million inventory readings. It compares hourly demand models using chronological validation, then uses historical forecast errors to simulate how different starting inventories affect service. The optimizer evaluates fleet sizes, chooses pickups and deliveries, and checks whether trucks can complete the work within time and capacity limits.

For a San Francisco weekday, the research benchmark favored one available and dispatched truck. Under illustrative cost assumptions, its plan reduced the daily objective by 14.87%. That result came with a practical warning. The proposed route left only about 21 seconds of spare time. Visitors can explore how reserving more time or assigning greater value to customer service changes the recommendation.

The interactive map distinguishes historical trip counts from forecasts and simulated failures. Visitors can inspect a station, follow a truck's stop sequence and compare expected outcomes. The estimates describe a historical planning exercise. A field trial would need real operating costs, validated travel times and evidence of unsuccessful customer requests.

## Evidence for a technical audience

| Finding | Evidence |
|---|---|
| Hurdle model versus historical Poisson | Mean test endpoint MAE 0.4167 versus 0.4307. Daily cumulative error remained slightly worse. |
| Research benchmark | One truck, 56 pickups, 56 deliveries, 17.43 km. Other fleet sizes ruled out by bounds within the assumed domain. Route gap 0.223%. |
| Independent evaluation | $195.93 modeled benefit under separate conditional draws versus $197.85 in planning. |
| Interactive example | $174.52 modeled benefit and 57.85 fewer expected daily failures. Fast search leaves an 11.58% overall gap. |

Skills include DuckDB and SQL aggregation, pandas, temporal validation, LightGBM, residual resampling, Numba simulation, mixed-integer programming, HiGHS, route improvement, FastAPI, Leaflet, SVG, Playwright and container packaging.

## Walkthrough

1. **0–10 seconds.** Show the [desktop](desktop.png) or [phone](mobile.png) view. Explain that green stations receive bikes and blue stations supply them.
2. **10–25 seconds.** Read the expected service change in Overview. Compare the balanced objective with [customer service priority](service.png). Press Optimize redistribution and wait for a live or cached response.
3. **25–40 seconds.** Open [Routes](routes.png). Identify the peak load and remaining time. Explain that dashed lines join stops in order.
4. **40–60 seconds.** Open [Inventory](inventory.png), search Powell, and compare projected hour-end inventory with and without opening moves. The daily risk estimate stays fixed.

These are suggested narration timings. Network latency and solver time vary. If live requests fail, reset to the labeled precomputed example. Do not describe an unchanged display as a new solution.

[Architecture diagram](architecture.svg) · [Workflow diagram](workflow.svg) · [Fleet cost chart](fleet.svg)

## Future embedding

First verify the static demo in a signed-out browser. Allow only the exact HTTPS portfolio origin in the static host's Content-Security-Policy frame-ancestors directive. If framing the Docker UI, set FRAME_ORIGINS on the API instead. Keep WEB_ORIGINS limited to the frontend host. Framing and cross-origin API permission serve different purposes. Set the portfolio's frame-src policy to the verified demo origin. Use the following only after replacing the placeholder.

~~~html
<iframe title="Bay Shift bike redistribution planner"
        src="https://DEMO-HOST.invalid/" loading="lazy"
        referrerpolicy="strict-origin-when-cross-origin"
        style="width:100%;height:85vh;min-height:680px;border:0"></iframe>
~~~

Provide a direct link for small screens, keyboard users and blocked frames. Verify map attribution, scroll behavior, keyboard navigation and the unavailable-API state. No personal website files have been modified.

Map screenshots use [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Routing inputs come from [FOSSGIS OSRM](https://routing.openstreetmap.de/about.html).
