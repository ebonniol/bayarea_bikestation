# Bay Shift | Phase 9 design

[Desktop](phase9_desktop.png) · [Phone](phase9_mobile.png) · [Guide](phase9_user_guide.md)

The central map stays visible while either desktop panel closes. At 1000 CSS pixels and below, one drawer opens at a time. The header keeps calculation state separate from the selected hour. Basic exposes scenario, preset, fleet and capacity controls. Advanced adds route, search and economic choices. The two fleet thumbs share a track and split vertically at equality.

## Parameter contract

| Control | Slider limits | Step | Default |
|---|---:|---:|---:|
| Minimum and maximum vehicles | 0–4 | 1 | 0 and 4 |
| Bikes per vehicle | 1–40 | 1 | 12 |
| Depot bikes | 0–40 | 1 | 6 |
| Availability USD/vehicle-day | 0–200 | 5 | 40 |
| Dispatch USD/vehicle | 0–100 | 1 | 8 |
| Distance USD/km | 0–5 | 0.05 | 0.55 |
| Labor USD/hour | 0–100 | 1 | 25 |
| Handling USD/event | 0–10 | 0.25 | 0 |
| Depot issue USD/bike | 0–100 | 1 | 2 |
| Missed rental USD/trip | 0–50 | 0.5 | 6 |
| Blocked return USD/trip | 0–50 | 0.5 | 4 |
| Shortfall USD/fraction unit | 0–100 | 1 | 0 |
| Soft service target % | 0–100 | 1 | 95 |
| Local hour | 0–23 | 1 | 8 |

USD tracks emphasize values around illustrative defaults and presets. Typed amounts accept decimals from 0 through 10,000. The thumb shows the nearest track position while the number controls the request. Typed fractional percentages are divided by 100. Shortfalls need positive weight. Reserve options subtract 0 (default), 10 or 15 minutes from 150. Fast is the default heuristic. Standard and Thorough add 1 and 12 seconds of exact search per positive fleet.

## Mapping and implementation

FastAPI and its existing worker, cached plans and example are unchanged. Static app.js owns control state and aborts obsolete requests. views.js draws Leaflet markers, SVG plots and daily summaries. Playback updates inventory markers and selected details locally. Daily routes and stochastic losses stay fixed. Thin leaders connect displaced markers to coordinates. Dense areas can still have crossing leaders or crowded labels at low zoom. Zoom in to resolve them.

Inventory thresholds of 20%, 50% and 80% and daily failure thresholds of 1, 3 and 6 are display choices. They have no solver effect. Capacity circles use a minimum readable diameter plus a square-root scale. Route utilization is relative to capacity and buffered time. Other bars share the largest value within each comparison. Dollar totals include any depot preference separately from operating and service costs.

The app keeps attributed OpenStreetMap streets and NASA GIBS Terra imagery from August 25, 2015. Imagery is coarse and independent of scenario date. Plain mode removes external tiles. Review tile terms, attribution, privacy, accessibility, hosting and embedding before public use. No deployment or model changes.

