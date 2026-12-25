# Phase 6.1 execution record

Starting revision eb9896b had a clean working tree. All 341 existing output files matched the SHA-256 snapshot after execution. The original optimization configuration is unchanged. The shared solver adapter gained a node-count diagnostic. Forecasts, planning curves and previous simulation outputs were preserved. No security settings, license files or credentials changed.

## Coverage

- 27 targeted instances, 542 policy records, 27 validated winners, 585 active vehicle routes and 6,600 ledger events. Unrouted comparators cannot win.
- 36 archived and 31 new solver attempts. New HiGHS runs consumed 438 aggregate solver seconds. Scenario publication took another 17.4 s using the cached solves. The fast-only trial took 8.7 s including offline evaluation and exports. The [handoff](optimization_economic_handoff.md) gives exact commands and definitions.
- The main San Francisco hurdle plan achieved a 22.5794 planning score with a 0.56% bound gap and 209.85 expected failures versus 275.28 without redistribution. The 60-second run found the same score as 180 seconds. Both were time-limited.
- Fixed 15-bike transfers prevented single visits at capacity 12. Capacities 16 and 20 admitted validated fixed plans. Reusing verified plans avoided deteriorating selected scores as fleet availability grew.
- Five directed road matrices were acquired and checked. San Francisco distance rose from 17.53 to 28.66 total km. The actual road graph vintage is unknown. No navigation geometries or historical traffic claims are included.

## Checks and boundaries

48 automated tests passed and one cross-solver check skipped due to Windows Application Control blocking Gurobi. Offline Chrome passed the 27-option dashboard, load plots, solver history and mobile width. The archive includes small ODbL road tables with attribution in the handoff, output previews, route samples, schemas, tests, configuration, Git status and a SHA-256 manifest covering every other entry.

Proceed to Phase 7 physical scenario costing after approval of the financial assumptions, operational time basis and solver quality requirements. No monetary calculation, fleet sizing, deployment, staging, commit or push was performed.
