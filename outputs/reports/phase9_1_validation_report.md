# Phase 9.1 validation | December 26, 2026

## Regression and preservation

Unittest discovery ran 58 tests in 39.236 seconds. 57 passed and one optional comparison skipped. A separate Gurobi environment startup reproduced the license expiry of November 23, 2026. The test now checks availability before solving. Import failure or NO_LICENSE (10009) during startup records a skip with its reason. Other startup errors, solve exceptions and mismatches still fail. No licensing or Windows protections were changed. Renew the license to verify cross-solver agreement.

SHA-256 checks matched all 599 prior files under outputs, including Phase 9 screenshots. No raw files, notebooks, frozen examples or backend files changed. The default accessibility inventory adds the three reports, two PNGs and review archive.

## Browser coverage

Chrome passed at 1480 × 920, 820 × 1024 and 390 × 844. The two smaller profiles emulate touch. The desktop and mobile default screenshots were visually inspected. Tests cover the precomputed example, collapsed settings, help by hover, keyboard and tap, numeric ranges, Basic and Advanced, forecast visibility, risk rings, search selection, route visibility, map modes, comparison switches, conditional timeline, playback, chart interaction, all results sections, reset, pending edits, cached requests, stale responses and server errors.

The unbuffered balanced example shows $174.52 (13.11%) modeled benefit and 57.85 fewer unmet requests per day. The following desktop comparisons use the same San Francisco day and default inputs except for a **15-minute reserve** and the specified rate preset. These are observed application outputs from the fast planner. Cached results can be reused.

| Objective | Fewer expected daily failures | Modeled benefit vs own baseline |
|---|---:|---:|
| Balanced economics | 54.62 | $175.90 |
| Customer service priority | 65.53 | $1,146.00 |
| Minimize operating expenses | 0.00 | $0.00 |
| Minimize depot usage | 50.44 | $162.92 |

The dollar columns use different assumptions. They cannot establish which alternative saves more cash. Different heuristic outcomes do not prove that tighter time constraints improve optimal plans.

## One-minute assessment

A separate timed desktop run opened the default example, selected Customer service priority, pressed Optimize redistribution and verified the objective plus both failure labels in Overview. It took 0.94 seconds with a cached response and no simulated reading pauses. The original solve time displayed in the header is separate. The short path leaves room for reading within a minute on this machine. This internal check does not establish first-time comprehension, cold solver latency or performance on real mobile devices. No participants were tested. A future study should ask new visitors to explain the dispatch count, daily service improvement and meaning of modeled benefit unaided within 60 seconds.

## Reproduce

Run the local server as described in the [guide](phase9_1_user_guide.md), then run in a second terminal.

~~~powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe tests/check_application.py
.venv\Scripts\python.exe src/check_file_accessibility.py
~~~

The archive supplements the existing local data products. Chrome and the repository environment are required.
