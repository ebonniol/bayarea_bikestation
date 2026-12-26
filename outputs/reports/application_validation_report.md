# Phase 8 validation

The existing unittest discovery run completed 55 tests in 36.499 seconds with one skip and no failures. Three additional application tests passed in 5.419 seconds. SHA-256 comparisons matched all 588 files captured under outputs before implementation.

The catalog returned 610 eligible combinations across five cities and two forecasts. Tests exercised invalid parameters, missing openings, the default snapshot, caching, a zero-fleet Poisson geodesic comparison, 24-hour stock recurrence, daily rental loss totals, cost reconciliation and station plus depot conservation. The fast default took 1.44 seconds of planner time. The 10 and 15 minute reserves produced a 116.89 minute route within 140 and 135 minutes respectively in 0.82 and 1.09 seconds of planner time. These timings exclude chart preparation and network latency.

Headless Chrome exercised the running server at 1480 by 920 and 390 by 844, including 35 station markers plus depot, hourly detail, street and satellite loading, buffer recalculation, cache reuse and a simulated server error. Coverage samples scenarios and does not enumerate all parameter combinations.

Run from the repository root with the virtual environment selected. The browser check needs Chrome and the server on port 8765.

~~~powershell
.venv\Scripts\python.exe -m unittest discover -s tests
.venv\Scripts\python.exe tests/check_application.py
.venv\Scripts\python.exe src/check_file_accessibility.py
~~~
