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

## Task 2 — protect build() against incompatible cohorts, finish real Gandak build
- Implemented against the 7 failing tests already in `tests/nisar/test_build_general.py`: `build()` now
  rejects misaligned grids (crs/transform/shape) before writing anything, rejects a manifest-mixed-mode
  cohort, accepts an explicit `selected_dates=` with `provenance.selected_dates`/`omitted_dates` recorded in
  `summary.json`, and replaces the old mtime-only `.done` marker with a `provenance.cache_key` (hash of input
  file identity + `CHANGE_DB` + every `orion/nisar/*.py` mtime) so a config or code change invalidates stale
  cached output, not just a changed input file. Full suite: 59 passed (52 existing + 7 new).
- Ran the real Gandak build on the documented compatible cohort (Jul 06 / Sep 04 / Sep 28 / Oct 10 —
  DHDH_M/PROVISIONAL/20m): completed in **37.3 s** (vs. the killed hang on the old nanpercentile path),
  removed the earlier stale partial-build output first. Real result: `water_km2` 147.7 → 152.6 → **174.3**
  (Sep 28, closest image to the Sep 27 flood peak) → 111.6 (Oct 10, receding) — matches the AOI's documented
  story. `n_events=20059` (median area 0.019 km², largest 234.3 km²); `moves_pct={}` with an honest reason
  ("only 4 observation(s); Dance Card classification needs at least 6") rather than a forced classification.
  `reason` also still reports the missing WorldCover layer (D4, not yet done).
- Note for whoever serves this to the UI: `events.geojson` is **127 MB** or ~20k features, almost all tiny
  speckle-driven blobs at/near the `MIN_EVENT_PX` floor. Serving this whole file to a browser as-is will be
  slow; the API/UI lane should decide whether to paginate, simplify, or raise `MIN_EVENT_PX` for display
  (not addressed here — out of this lane's current task scope, flagging for joint decision).

## Next task
D4 (worldcover=None still passed into every Evidence in build.py — land-cover rules can never fire even once
a worldcover.tif exists) and D5 (small integration bundle for Laptop 2) remain open.

## AI usage
| Session | Tool | Work | Review |
|---|---|---|---|
| 2026-11-13 | pi/GPT | inventory; classifier regression tests, performance/nodata fix; real-cube timing | Human review pending; integrator should copy to private AI log |
| 2026-11-13 | Claude | build() cohort/grid/cache-key protections (TDD against pi's failing tests); real 4-date Gandak build run and sanity-checked | Human review pending; integrator should copy to private AI log |
