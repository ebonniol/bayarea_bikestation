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


