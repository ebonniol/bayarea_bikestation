# Bay Shift | Phase 8

## Start on Windows

Open the repository folder in VS Code and select the project .venv interpreter. Use the integrated PowerShell terminal. The existing workspace has the dependencies installed. For a fresh Python 3.11 environment with uv, run the first two commands before starting the server.

~~~powershell
uv venv --python 3.11
uv pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn app.backend.main:api --port 8765
~~~

Visit http://127.0.0.1:8765. Stop with Ctrl+C. The review archive accompanies the existing repository and requires its prior local analytical products.

Select a city, eligible date and forecast. Adjust costs or use a preset and press Calculate. Reset restores the example inputs. The menu toggles controls and Results toggles economics. Zoom to separate nearby stations. Marker color indicates the larger expected missed flow before moves, with ties assigned to rentals. Signed quantities describe station changes. Small numbers give route order. Click a station and scrub the hour to compare historical completed trips with forecasts. Expand cost and route rows for accounting and truck loads.

The precomputed fast example for San Francisco on August 25 recommends one truck, 48 pickups and 48 deliveries. The modeled daily objective falls from $1,330.83 to $1,156.31. The $174.52 benefit has an 11.58% plan optimality gap and the fleet choice is uncertain. The Phase 7 batch used a larger candidate pool and search budget. Its published results remain separate.

[Desktop](application_desktop.png) | [Mobile](application_mobile.png) | [Architecture](application_architecture.md) | [Validation](application_validation_report.md) | [Limitations](application_limitations.md)
