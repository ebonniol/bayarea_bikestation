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
Phase 9 visual refinement and deployment require separate authorization.
