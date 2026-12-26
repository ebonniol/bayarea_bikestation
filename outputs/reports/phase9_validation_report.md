# Phase 9 validation | December 26, 2026

## Reproduction

Use the repository environment and frozen products. Start the Phase 8 server before the browser check. Chrome is required.

~~~powershell
.venv\Scripts\python.exe -m unittest discover -s tests
.venv\Scripts\python.exe tests/check_application.py
.venv\Scripts\python.exe src/check_file_accessibility.py
~~~

## Results

- Regression discovery ran 58 tests. 57 passed. The optional synthetic cross-solver test raised GurobiError because the license expired November 23, 2026. Both sandbox and normal Windows runs reproduced the error. The normal run took 15.068 seconds. Renew the license and rerun to verify solver agreement. Application HiGHS tests passed.
- SHA-256 matched all 594 files inventoried under outputs before changes. Backend, frozen example, historical notebooks and raw inputs were left intact. Git listed no tracked files under dataset.
- Headless Chrome passed at 1480 × 920 and 390 × 844 with touch emulation. Visual inspection covered both default screens. The browser script exercises range ordering, synchronized input and rates beyond track limits, hover, keyboard and tap help, preset and reset, map modes, inventory changes, playback, station charts, route visibility, drawers, 15-minute reserve, caching, simulated server failure and superseded responses.
- The default shows 35 stations plus depot. The script checks plan cost and benefit against the frozen example and sums station-level after losses independently. At displayed precision the $1,330.83 baseline falls to $1,156.31. Expected daily failures fall from 275.07 to 217.22. The fleet remains uncertain.
- The accessibility inventory includes both PNGs, three reports, new view code, browser test and archive. PNG files and the ZIP follow existing Git ignore rules and are included as local deliverables.

## Scope

Browser emulation does not cover physical devices, all parameter combinations, screen readers or provider uptime. No public deployment test was performed. The archive requires the existing local analytical products.

