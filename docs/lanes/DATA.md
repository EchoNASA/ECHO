<!-- Generated with AI assistance (pi/GPT) — human review pending -->
# Data/backend lane — continuation from Claude

Branch: `work/nepal-data-backend`. Own processing and backend tests; do not edit frontend/API files owned by the other laptop. No Rasuwa download authorized.

## Inventory (2026-11-13 snapshot)
- All 10 non-excluded Gandak manifest dates already have local stacks. Sep 16 is explicitly excluded. No download needed for the current manifest.
- Existing NISAR files total ~3.53 GB; filesystem had 34 GiB free. No downloader/build was active when inspected.
- Critical finding: downloaded stacks are NOT one compatible series. DHDH_A dates have 10 m grids; DHDH_M/QPDH_A dates have 20 m grids with different origins. Maturity/CRID also changes in October. The old builder's top-left array truncation is geographically invalid and must not be used.
- Candidate conservative cohort: Jul 06, Sep 04, Sep 28, Oct 10 — all DHDH_M / PROVISIONAL / P05023 and identical 20 m grids. This is a coarse, four-observation study, insufficient for Dance Card classification (minimum 6). Cohort choice must be recorded, not hidden.

## Task 1 — classifier performance and nodata safety
- Test-first: added regressions; observed 3 failing tests before implementation (insufficient observations still reduced full cube; all-NaN pixels crashed; vectorized percentile missing).
- `moves.py` now returns immediately for fewer than six dates / no eligible pixels, validates dimensions, uses equivalent vectorized linear NaN percentiles, and avoids all-NaN argmin/argmax crashes.
- Full Python suite: 52 passed. Remaining warnings: expected empty-slice means on nodata and reference NumPy percentile on all-NaN test pixels.
- Real original three-date cube `(3,4259,4070)` classified in **0.016 s**, yielding only nodata/insufficient-observation codes as required. Read actual existing Aug23/Sep28/Oct10 stack files; wrapped run in a 40 s timeout. This fixes the wasteful three-date path; it does not establish runtime for a future eligible full six-plus-date cube.
- No downloads, frontend edits, API edits, pushes or credential changes.

## Next task
Protect build against incompatible grids/metadata; allow explicit selected dates; invalidate cache by inputs/config/code; build only a documented compatible cohort and record limitations. Preserve original stacks.

## AI usage
| Session | Tool | Work | Review |
|---|---|---|---|
| 2026-11-13 | pi/GPT | inventory; classifier regression tests, performance/nodata fix; real-cube timing | Human review pending; integrator should copy to private AI log |
