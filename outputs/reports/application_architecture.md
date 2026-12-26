# Local architecture

FastAPI serves the static Leaflet 1.9.4 client and inline SVG chart on one origin. Native JavaScript avoids a Node build dependency. The Leaflet license accompanies its local files. Street tiles come from OpenStreetMap and satellite tiles from NASA GIBS. Attribution stays on the map. The Plain option works without tiles.

GET /api/catalog returns defaults and eligible city, model and date tuples from baseline station records. POST /api/plan accepts the defaults object with overrides applied by the client. Strict validation limits fleets to 0 through 4, capacity to 1 through 40, stock to 0 through 40 and coefficients to $0 through $10,000. The target is a fraction. A positive shortfall coefficient gives it weight. Presets change prices and leave physical constraints intact.

A matching request reads the bundled fast snapshot. Other requests await a single worker with up to four queued requests. A 32-entry in-memory cache uses sorted validated parameters. The browser cancels superseded fetches and checks generation numbers before rendering. Active solver work may finish after disconnection. Restart after input changes and refresh the example with .venv\\Scripts\\python.exe app/backend/data.py.

The adapter uses economic_planner.plan, Phase 5.1 curves, Phase 6.1 routes and cached matrices. The reserve reduces the duration in greedy construction, exact search, neighborhood search and audit. Buffered solves bypass the old disk cache. Full bounds certify the chosen objective only if every eligible fleet lower bound reaches it within tolerance. Fleet separation alone excludes cheaper competitors while leaving route quality uncertain.

After planning, DuckDB aligns 24 forecast and observed hours by station and timestamp. inventory_engine.simulate uses departures first on fractional forecast means at both openings. The daily loss and economic panels use stochastic candidate curves. These estimators can differ. No model training or evaluation-stream selection occurs.
