# Bay Shift | Final validation, December 26, 2026

**Local release verified. Public deployment pending.** No hosting credentials, billing, remote push, website change or public URL were created.

## Measured release

| Measurement | Observed result |
|---|---:|
| Original four local CSVs | 2,070,348,941 bytes |
| Existing analytical Parquet store | 304,690,256 bytes |
| Release data products | 4,729,430 bytes |
| Static UI, catalog and example | 294,749 bytes |
| Complete directory including manifest, excluding runtime and caches | 5,155,956 bytes, 45 files |
| Compressed standalone ZIP | 4,734,299 bytes |
| Local Windows runtime environment | 377,304,206 bytes at sampling |
| Startup to first successful health response | 2.58 seconds |
| Peak aggregate sampled server and child RSS | 238.89 MiB |
| San Francisco Fast, 15-minute reserve | 7.33 seconds end to end, 1.96 seconds planner, $1,154.93 total |
| Palo Alto historical Poisson, straight-line Standard, maximum one truck | 5.90 seconds end to end, 0.33 seconds planner, $0.00 objective |

These are single final local measurements from [the release check](../../tests/check_release.py), not minimum hardware requirements. A prior successful candidate started in 1.08 seconds and used 236.41 MiB at peak. Sampling every 80 ms may miss transient peaks or double-count shared pages. Timings include process creation, libraries and local data access. Cloud CPU throttling, cold starts and worst-case Thorough memory remain unmeasured.

## Evidence

- A fresh CPython 3.12.14 virtual environment installed 23 runtime distributions. Top-level runtime components are DuckDB, pandas, NumPy, SciPy with HiGHS, Numba, FastAPI, Pydantic and Uvicorn. No Gurobi, training engine or raw source path is required. Linux x86-64 binary dependency resolution passed a dry run. Docker was not installed, so the image and provider blueprint remain unverified.
- Regression discovery ran 58 tests in 41.866 seconds. 57 passed. Gurobi startup returned 10009, license expired November 23, 2026. The optional cross-solver comparison was skipped explicitly. HiGHS remained active.
- Chrome passed desktop 1480 × 920, tablet 820 × 1024 and phone 390 × 844 emulation. Controls, pending changes, rates, dual fleet limits, tooltips, station lookup, risk rings, route toggles, charts, timeline, four presets, cache, stale responses and errors were exercised. The last cached scripted workflow took 1.17 seconds. No human usability or physical-device study occurred.
- The independent server read only the release directory. Both live test plans passed the model audit, station plus depot conservation, cost reconciliation, 24-hour coverage and rental-loss aggregation. Repeating requests hit the cache. A live browser run with blocked API requests retained the labeled precomputed plan. Restoring requests produced a Recalculated service plan. This simulates API failure while the static site is reachable.
- The packaged API rejected invalid values, a foreign origin, oversized requests, non-JSON input and excess requests. It denied direct source, Parquet and API documentation access. The health endpoint returned 610 combinations. A forced short deadline returned 504 and the busy guard returned 429. A first candidate failed because a trailing space invalidated the CSP header. The corrected releases passed.
- SHA-256 comparisons matched all 604 pre-existing outputs after restoring original Phase 9.1 screenshots from the verified prior archive. Future browser tests write portfolio images. Raw data and historical notebooks were preserved. No retraining or notebook execution occurred.
- Git listed no tracked dataset files. An empty untracked git file is ignored. A tracked terminal pager help dump was removed from the index only. The review archive excludes environment directories, raw records, prior review archives, caches and large generated dashboards. [File checks](../../tests/check_public_files.py) inspect sizes, text decoding, JSON, notebook structure and common secret signatures. Pattern scanning cannot certify the absence of every secret or historical exposure. The largest retained Git artifact is the existing inventory HTML dashboard at 10,546,784 bytes.

## File and archive verification

Normal Windows user checks passed for 779 inventory paths. All 242 tracked or nonignored candidate files and the two delivery archives opened for reading and modification without changing their bytes. The Git file audit flagged no matching secret patterns. Local documentation links resolved. The release manifest matched all 44 payload files. The review ZIP includes Git status and a copy of that manifest. Its code and documentation were checked against the working tree. The standalone ZIP is separate to keep derived Parquet products out of the source review.

## Release gate

The original data license was not independently established. The owner confirmed permission for this personal project. Keep source terms and mapping obligations with the release. Follow [deployment instructions](../../docs/deployment_guide.md) to connect a free account and authorize access to a private release repository. Check anonymous external access, origin policy, cold and warm runtime, resource limits and failure recovery. Do not claim public readiness until those checks pass. A complete historical refit and paid infrastructure are outside this verification.
