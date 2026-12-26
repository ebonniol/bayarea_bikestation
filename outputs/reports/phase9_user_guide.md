# Bay Shift | Local user guide

From the repository root, run the following in PowerShell using the existing environment and frozen analytical products.

~~~powershell
.venv\Scripts\python.exe -m uvicorn app.backend.main:api --port 8765
~~~

Open [Bay Shift](http://127.0.0.1:8765). The initial example uses San Francisco on August 25, 2015 with the weather-free Hurdle forecast and road matrix.

1. Open Settings. Pick a city, eligible day and forecast. Balanced restores rates. Service raises the two flow penalties to $20 and shortfall to $25. Operating sets both flow penalties to $1. Depot sets initial loading to $100 per bike. Each preset starts from balanced rates.
2. Drag the two fleet limits or use arrow keys. Advanced exposes all groups. Hover for 400 ms, focus or tap an information button. Type larger USD values directly. A soft target only influences cost with a positive shortfall weight.
3. Press Calculate. The previous plan remains visible during edits and planning. Check the header for precomputed, cached or recalculated results. Reset restores inputs. Calculate applies them. On error, review eligibility and retry. Canceling a request can leave server work running.
4. In Redistribution, read signed station changes, toggle vehicles and follow numbered stops. D is a hypothetical depot. Lines are schematic. Truck table changes use the opposite sign to station changes.
5. Choose Predicted inventory and switch before/after. Scrub or play hours at 1×, 2× or 4×. Tap a marker for observed completed trips, forecast means and simulated inventory. Click a chart or use the hour buttons to inspect another hour. Hourly projections process departures first. They assume all redistribution at opening.
6. Service risk switches between daily expected missed rentals and blocked returns. These stochastic estimates can differ from hourly mean paths. Capacity uses registered docks, which may overstate usable docks.
7. Read Results for costs, daily failures and truck utilization. Expand diagnostics for the possible improvement relative to a lower bound and fleet sizes still in contention. Low route slack means little time remains after the reserve. Costs are assumptions and modeled benefits are not realized savings.

Street and satellite layers request external tiles. Select Plain for a coordinate-only view. Use Fit city after zooming. See [ranges and limitations](phase9_ux_report.md).

