# Phase 5.1 execution summary

Starting Git revision b64867b had a clean working tree. Before changes, 23 tests passed and SHA-256 snapshots covered all 231 existing output files. The original seed was 5105 with 128 draws. The archive includes both configurations, original hash checks, exact Git status, samples and a manifest.

## Run record

Run the following with the project virtual environment active.

| Command | Result |
|---|---|
| python src/05_1_refine.py smoke | July 4, 6.0 s, 722 MiB peak |
| python src/05_1_refine.py pilot | Four network days, 17.2 s, 727 MiB peak |
| python src/05_1_refine.py full | Both models, 229.5 s, 847 MiB peak |
| python src/refinement_reports.py | Markdown, CSV, metadata and offline HTML |
| python tests/test_refinement.py | 8 passed |
| python tests/check_refinement_browser.py | Nine charts and two tables at desktop and mobile widths in offline Chrome |

The 23 prior regression tests passed again across cleaning, forecasts, handoff, simulation and file access. The forecast mutation test uses isolated fixtures. No archived forecast was regenerated. The regular Windows account eloyb read the full handoff in the new test suite. No original Phase 5 module or configuration changed. The accessibility checker now requires Phase 5.1 outputs.

## Results and decisions

Both models reproduced every original 128-draw baseline target. The pilot compared 560 station-model-days at all levels. Between 512 and 1,024 draws, 15.7% changed sets and none changed feasibility. The full adaptive evaluation used 256 draws on eight network days, 512 on 21 and 1,024 on 32. Eighteen days remained unresolved, including 16 weekends.

Coverage includes 70 stations and all 62 July–August dates. July 8 remains ineligible. The 159,332 candidate rows cover every allowable start on eligible station-model-days. Separate 90% thresholds left 1,135 primary cases infeasible. These cases retain complete loss curves. Simulated failures under original internal moves fell 28.35% on independent draws. Refined moves gave essentially the same result. See the [report](inventory_refinement_report.md) for conditional uncertainty and the [interface](inventory_optimization_handoff.md) for the join contract.

Proceed to allocation prototyping after reviewing service priorities, penalties, tolerance for unstable decisions and stock rules. Execution timing and real vehicle feasibility remain unvalidated. No routes, economic optimization or operational deployment were undertaken.
