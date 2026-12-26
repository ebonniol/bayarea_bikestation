# Repository instructions

Read PROJECT_SPEC.md first. Implement only the explicitly authorized phase. Phase 1 ends at the independent audit and integration proposal. Preserve README.md, raw files and historical notebooks. Never execute historical notebooks. Keep source in src/, tests in tests/ and reports in outputs/reports/. Install requirements.txt in a virtual environment and run python src/01_data_audit.py to regenerate the report. Verify counts and Git status before handoff. Report tracked raw data before any tracking changes.


- Work incrementally, one analytical phase at a time.
- Use separate, logically organized Python files for major analytical steps.
- Keep reusable functions modular and avoid unnecessary duplication.
- Use notebooks primarily for experimentation and interactive analysis.
- Preserve reproducibility through documented dependencies, configuration, and random seeds.
- Use relative file paths rather than machine-specific absolute paths.
- Consider memory usage and computational efficiency when processing large datasets.
- Use clear variable names and concise documentation.
- Do not silently drop records, invent data, or assume undocumented relationships.
- Explicitly distinguish observed data, predictions, assumptions, and synthetic demonstration data.
- Do not push changes to GitHub without my instruction.
- Never commit raw datasets, credentials, or unnecessarily large generated files.

## Windows file accessibility and output validation

These rules apply to every phase.

- Ensure the normal Windows user can read and modify project outputs. Preserve destination directory permission inheritance. Create a fresh sibling in the destination and atomically replace the final file after closing it. Never move files directly out of private temporary directories into published outputs.
- Close file handles and database connections on success and failure. Investigate access denials and locks before continuing. Preserve existing bytes and verify hashes when repairing permissions. Limit repairs to affected paths. Avoid unnecessary elevation, broad grants and changes to system security.
- Call check_file_accessibility.validate with required output paths at stage completion. Update the default inventory for new required deliverables. Before handoff run python src/check_file_accessibility.py on the complete local workspace, preferably as the normal Windows user. Verify normal-user access independently when running under a sandbox identity.
- Resolve failures before reporting success. Use format-specific readers and bounded samples. A text editor rejecting binary Parquet does not establish an access failure. Check DuckDB schema, row count and sample records. Validate notebooks as JSON without executing them.



## Phase 8 | Local decision support

Implemented FastAPI with static JavaScript, SVG and Leaflet in app/. From the repository root run
`.venv\Scripts\python.exe -m uvicorn app.backend.main:api --port 8765` and open http://127.0.0.1:8765.
Use existing frozen outputs. Refresh the fast example with `python app/backend/data.py` after changing inputs.
Route reserves reduce the 150-minute constraint. Baseline only, weather-free forecasts, schematic routes,
hypothetical depots and illustrative costs. Read outputs/reports/application_report.md before changes.
Deployment requires separate authorization.

## Phase 9 | Local portfolio interface

The map-first redesign is complete locally. Phase 8 startup and frozen inputs still apply.
FastAPI serves static Leaflet, SVG and JavaScript. app.js handles settings and asynchronous requests.
views.js separates daily redistribution, stochastic failures and capacity from hourly mean inventory.
Basic and Advanced controls share values. Calculate applies edits. No training or solver changes.

Default SF example, 2015-08-25, Hurdle, road, Fast, balanced costs. Fleet 0-4 defaults to the full range.
Vehicle 1-40 defaults to 12 bikes and depot 0-40 to 6. Soft target 0-100% defaults to 95%
with zero shortfall weight. Reserve 0/10/15 defaults to zero minutes. Dollar sliders start at zero.
Upper limits/defaults in order are availability 200/40, dispatch 100/8, km 5/0.55, labor 100/25,
handling 10/0, depot 100/2, rental 50/6, return 50/4 and shortfall 100/0. Typed rates allow 0-10000.
See outputs/reports/phase9_ux_report.md for increments and phase9_user_guide.md for interaction.

Chrome desktop and mobile emulation passed tests/check_application.py. 594 prior output hashes matched.
57 of 58 regression tests passed. Renew the expired Gurobi license to rerun the optional comparison.
Read outputs/reports/phase9_validation_report.md. Routes remain schematic and satellite imagery coarse.
Review accessibility on devices, tile terms, embedding, authentication and hosting before separately
authorized portfolio integration or deployment.

## Phase 9.1 | Local usability refinement

Supersedes Phase 9 interaction instructions. Keep the Phase 8 server command and frozen baseline.
Settings starts closed. Choose an objective and press Optimize redistribution. Overview, Routes
and Technical details use the submitted settings. Basic covers scenario, fleet and capacity.
Forecast choice and technical assumptions are in Advanced. Phase 9 slider ranges remain unchanged.

app/frontend/app.js manages form state and asynchronous requests. views.js renders segmented
Leaflet modes, search, five highest combined pre-move failure counts, contextual hourly playback,
station SVG and results. Hourly estimates do not change stochastic daily risk or opening moves.
No backend, training or solver changes. Costs are illustrative and routes schematic.

Regression discovery passed 57 with one optional Gurobi startup skip (10009, expired license).
Chrome passed desktop, tablet and mobile emulation. 599 prior output hashes matched. The 60-second
assessment is internal. Read outputs/reports/phase9_1_validation_report.md and phase9_1_user_guide.md.
Next steps require separate authorization for portfolio integration and deployment. Validate with
first-time users, assistive technology and physical devices. Review tile terms and hosting security.

## Phase 10 | Standalone release and publication status

Local release, documentation and portfolio materials completed December 26, 2026. Public hosting
and external verification remain pending Render connection and an authorized release repository.
No push, billing or portfolio site changes. The owner confirms data-use rights for this personal
project. Exact original license provenance remains unverified. Read docs/deployment_guide.md
before publication. Never upload raw records, environment files or a full local working tree.

Keep Phase 9.1 UI and planning semantics. app.backend.main is local. The deployment-only
app.backend.production uses a shared validation contract, one isolated HiGHS job, a 90-second
deadline, admission limits and a 32-entry cache. src/build_release.py builds an allowlisted
package from frozen inputs. dist/bay-shift.zip is the independent local release. The static
demo stays labeled Precomputed. Use --api-origin for split hosting and explicit WEB_ORIGINS.
Framing is denied until approved. See portfolio/README.md for future embedding.

See docs/reproducibility.md for maintenance, docs/technical_report.md for evidence and
outputs/reports/final_validation_report.md for tests. 57 regressions passed, one optional
expired Gurobi license skip. Desktop, tablet, mobile and isolated release checks passed.
604 prior hashes matched. No Docker or external host validation yet. Retain matrix snapshots,
regenerate the example after input changes, build into a fresh directory, verify the manifest
and rerun browser, release and accessibility checks. Do not overwrite the historical results.
