# Phase 6 execution summary

Starting revision 8e5c670 had a clean working tree. All 292 earlier output files matched their prior SHA-256 hashes after execution. No historical forecasts or simulation artifacts were regenerated. The existing forecasting regression suite fits only small test fixtures.

The [commands and defaults](redistribution_assumptions.md) reproduce the study. A synthetic one-bike transfer gave a 0.015 allocation score and 0.105 routed score. Reverse order required one opening depot bicycle. Cutting the available distance from three to two units made the original assignment infeasible and changed the joint decision to a single pickup returned to the depot.

The isolated smoke run took 4.24 seconds. The 94.24-second full run covered five cities, July 4 and August 25, both models and 18 additional sensitivity cases. Of 114 MILP attempts, 86 achieved proven optimality, 14 returned time-limited incumbents, two timed out without a solution and 12 fixed assignments were infeasible. All 214 published policy records passed independent validation, including 100 routed policy records with optional vehicle use. All plans were frozen before 512-draw evaluation. The [report](redistribution_optimization_report.md) discusses where greedy routes beat exact-model incumbents.

Gurobi 12.0.3 installed but Windows Application Control blocked its native library. HiGHS ran the common formulation. The directed road interface passed synthetic tests. Real road inputs remain pending. Only spherical benchmark distances were published.

Ten Phase 6 tests and 31 prior tests passed. The cross-solver comparison skipped because Gurobi could not load. Offline Chrome passed the six selectors, geographic plot, stop ledger and mobile width. The archive includes Git status, original hash verification, schemas, samples, code, tests, configuration and a manifest of all other entries. Full datasets, caches, virtual environments and license material are excluded. No staging, commit or push was performed.

Proceed only to controlled economic model development after reviewing operational assumptions, solver quality requirements and the missing road inputs. Actual overnight feasibility, economic fleet sizing and deployment remain open.
