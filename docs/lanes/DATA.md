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

## Task 3 — shrink events.geojson, fetch real WorldCover, build the UI integration bundle (D5)
- `events.geojson` size fix (pure representation change, no science/count change — area_km2 comes from
  pixel counts, not geometry): simplified each event polygon at a half-pixel tolerance in its source CRS
  before reprojecting (`change.py::events()`), rounded reprojected lon/lat to 1e-6 deg (~0.1 m, far below
  GCOV's own pixel size), and dropped `indent=2` pretty-printing for `events.geojson` specifically (kept for
  `summary.json`, which is small and meant to be human-readable). Same 20,059 events, same areas/classes:
  **127 MB → 31.6 MB**. Added `shapely` as a new dependency for this (`uv add shapely`) — nothing else
  changed it; it's a lightweight pure-geometry library, not in the torch/faiss/sklearn/open_clip-forbidden
  category from AGENTS.md rule 7.
- WorldCover fetch (`orion/nisar/context.py`, new — network-only module per AGENTS.md rule 5): downloads the
  ESA WorldCover 10 m 2021 tiles (public AWS Open Data, no credentials) covering an AOI's bbox, mosaics and
  reprojects them onto that AOI's exact stack grid (nearest-neighbor, since it's categorical), writes
  `context/worldcover.tif`. **Measured problem**: this machine's connection throttles raw S3 (`*.s3.*.amazonaws.com`)
  specifically to ~22-25 KB/s single-stream (general internet and NASA Earthdata downloads are normal speed,
  ~2.5 MB/s and ~9-10 MB/s respectively) — a 123 MB WorldCover tile would take over an hour at that rate.
  Measured ~5x aggregate throughput from 6 parallel range-requests to the same host (~124 KB/s), so
  `context._download()` now does a parallel ranged download instead of one stream. 4 tiles are needed for
  Gandak's bbox (N24E081/N24E084/N27E081/N27E084, confirmed to exist via HEAD requests); fetch was still
  running in the background when this note was written — **check `data/nisar/nepal_gandak/context/worldcover.tif`
  for whether it finished**; if not, rerun `uv run python3 -c "from orion.nisar.context import fetch_worldcover; print(fetch_worldcover('nepal_gandak'))"`.
  D4 itself (wiring the per-event `Evidence.worldcover` lookup in `build.py`, currently hardcoded `None`) is
  **still not done** — fetching the raster is a prerequisite, not the fix; do that wiring once the raster
  exists, then rebuild and confirm land-cover-dependent explainer rules (flooded vegetation/biomass
  loss/crop growth/harvest) actually fire on at least one real event.
- D5 integration bundle: `scripts/make_sample_bundle.py` crops the real, documented compatible 4-date Gandak
  cohort to a 500x500 px (~10x10 km) window centered on the real water signal in the Sep 28 image, then calls
  `build()` **on the crop itself** (not crop-after-build) so `summary.json`/`events.geojson`/rasters all
  describe exactly the same area, per context.md's requirement. Output: **9.2 MB** total
  (`/tmp/nisar_sample_bundle`, zipped at `/tmp/nisar_sample_bundle.zip`, 7.2 MB). Smoke-tested through the
  real `create_app()` with FastAPI's TestClient: `/api/nisar/aois`, `/summary`, an in-bounds tile at z12 (200,
  real PNG bytes), `/series` at the bundle's center (real dB values returned), `/events` (700 features) all
  passed. **Honesty note for whoever uses this bundle**: this small crop's own water_km2 trend (14.1 → 14.35
  → 7.6 → 10.2) does NOT match the full-AOI flood story (147.7 → 152.6 → 174.3 → 111.6) — it's a real but
  spatially local pattern, not a miniature of the AOI-wide flood pulse. Don't present it as reproducing the
  flood narrative; it's for exercising the API/UI against real raster/vector shapes and values, not for the
  Story tab's narrative.
- Laptop 2 needs this bundle transferred by some channel other than Git (per context.md section 9) — e.g.
  copy `/tmp/nisar_sample_bundle.zip` via a drive/cloud share, unzip it anywhere, then run the app with
  `--data-root` (or the `data_root` positional arg to `create_app`) pointed at the unzipped folder instead of
  `data/nisar`.

## Task 4 — D4 done: wire WorldCover into the explainer, rebuild
- WorldCover fetch finished (2582 s / 43 min via the parallel downloader, 69.4 MB at
  `data/nisar/nepal_gandak/context/worldcover.tif`, aligned to the stack grid).
- `build.py` now looks up each event's lon/lat centroid in that raster (inverse-transformed back into the
  grid's pixel space) and passes the real class into `Evidence.worldcover`, instead of the hardcoded `None`.
  Nodata (class 0) and off-raster lookups both map to `None`, same as "no layer at all". Added
  `test_worldcover_is_wired_into_event_explanations` (engineers an HH-up/HV-flat event over a synthetic
  shrubland raster and asserts `explanation.driver == "flooded vegetation"` actually appears) so this can't
  silently regress back to always-None. 62/62 tests pass.
- Rebuilt the real Gandak cohort: `reason` no longer mentions a missing WorldCover layer. Driver counts
  over the real events are no longer 100% "uncertain": `uncertain` 9606, **flooded vegetation 8917**,
  harvest 574, crop growth 499, biomass loss 463. Spot-checked one flooded-vegetation event: HH +3.8 dB /
  HV +1.4 dB over real shrubland, confidence 0.6, mechanism and "can't tell" caveat both present and
  correctly worded. `events.geojson` now 33.0 MB (was 31.6 MB pre-WorldCover; same event count, same sizes,
  only the explanation payload changed).
- All D1-D5 backend tasks from context.md are now done for the Gandak AOI on its one scientifically
  compatible 4-date cohort. Remaining known limitations, not bugs: only 4 of the needed 6 observations exist
  for Dance Card (the other 6 downloaded dates are geometrically/radiometrically incompatible, documented in
  Task 1's inventory above); `water_before`/`water_after`/`coh`/`ls_diff` are never set in build.py so the
  flooding/water-receding/surface-disturbance explainer rules can never fire from the real pipeline yet
  (only the land-cover-only rules can) — a real follow-up, not something to silently fake.

- Regenerated the D5 sample bundle after D4 landed: `make_sample_bundle.py` now also crops
  `context/worldcover.tif` (same window, since it's reprojected onto the identical full-AOI grid) into the
  bundle. New bundle: 9.48 MB unzipped / 7.26 MB zipped, `reason` no longer mentions a missing WorldCover
  layer, and its 700 events include real land-cover-aware drivers (uncertain 425, flooded vegetation 122,
  harvest 69, biomass loss 53, crop growth 31) — the UI laptop now exercises the full real explainer, not a
  pre-WorldCover stub. Re-zipped at `/tmp/nisar_sample_bundle.zip`.

## Task 5 — nepal_rasuwa full build; extended Gandak cohort to 6 dates; 4-machine parallel fetch
- Fixed a manifest bug for nepal_rasuwa the same class as Task 1's Gandak finding, but on a different axis:
  the old manifest (28 dates, ~199 GB) picked the eXperimental-tier (X-prefix CRID) granule over the
  Production-tier (P-prefix) one wherever both existed, verified against a live ASF catalog query. Every
  rasuwa date uses the same mode/frame (no Gandak-style resolution split), so the only real compatibility
  axis here is maturity. Rebuilt the manifest to the 10 dates (Jun 20-Oct 18) that share one production CRID
  (P05023) -- ~71 GB, not ~199 GB, and these 10 actually are mutually compatible (confirmed post-download:
  identical grid/CRS/shape on all 10 real files). 17 earlier dates are experimental-only; Oct 30 uses the
  newer P05036 baseline and was left out of this manifest, same caution as Gandak's Nov 03.
- Separately fixed `build.py`'s cohort-compatibility check to key on the manifest's grid-determining
  "config" number (parsed from each granule ID) instead of the polarization mode label -- a dual-pol and
  quad-pol product sharing the same config share the same grid in practice (confirmed on real Aug 23 data).
  This let 2026-09-16 (QPDH_A, same config as the DHDH_M dates) rejoin Gandak's compatible cohort, which had
  been excluded with no documented reason since the AOI config was first written. Gandak's usable cohort
  grows from 4 to **6 dates** (Jul 06, Aug 23, Sep 04, Sep 16, Sep 28, Oct 10) -- meeting Dance Card's
  6-observation minimum for the first time.
- Downloaded nepal_rasuwa's 10 dates (~71 GB raw, ~1.3 GB retained after extract-delete) and Gandak's Sep 16
  (~7.9 GB raw) in parallel across 3 machines (`hpc`, `shaunhpc`, a teammate's `nivedhpc`), rebalancing the
  per-machine date assignment twice as hosts finished early, then pulled every resulting stack file back to
  this laptop with byte-size verification against the remote source (caught and fixed a real truncation bug
  where an earlier batched transfer silently cut 8 of 10 files short -- always verify size after a remote
  copy, never trust "file exists locally" alone). A 4th machine (`niranjanhpc`) was set up and
  auth-verified but never used (no remaining work once the others were rebalanced). All 4 HPC working
  directories were wiped after confirming the pulled-back files matched remote sizes exactly.
- Ran the real build on both AOIs from this laptop:
  - **nepal_rasuwa** (first real build, all 10 dates, 47.5 s): `moves_pct` populated for the first time
    anywhere in this project (10 >= the 6-observation minimum) -- 51.2% steady, 0.5% pulse, 2.6% step,
    0.1% cycle, 45.5% irregular. The largest single-pair decrease in the whole series is Sep 24 -> Oct 06
    (33.0 km^2), about a month after the real Aug 26 avalanche -- consistent with ongoing debris
    change, but NOT verified against the actual event geometry/location yet, so this is a pattern worth a
    closer look, not a confirmed attribution. The Jul 26 -> Aug 19 pair also shows an unusually large
    increase (13.2 km^2 vs ~5-7 km^2 baseline) just before the event.
  - **nepal_gandak** (rebuilt, 6 dates, 32.1 s): `reason` is now `None` -- no missing-WorldCover note (already
    fetched) and no insufficient-observations note (6 dates clears the minimum). `moves_pct`: 30.8% steady,
    6.3% step, 62.9% irregular. Water trend across the extended cohort still peaks at Sep 28 (174.3 km^2,
    unchanged from the 4-date build) and now also shows a dip at Sep 16 (119.7 km^2) just before the peak.
- 63/63 nisar tests pass. Total retained disk for both AOIs: 5.0 GB.

## Next task
Neither AOI has anything blocking left from the original D1-D5 list. Two real, undone follow-ups if wanted:
(1) check whether the Rasuwa change events noted above actually sit along the Bhote Koshi valley path before
calling them avalanche-related; (2) build a Rasuwa integration sample bundle for the UI laptop the same way
`make_sample_bundle.py` already does for Gandak (not done -- only Gandak has one so far).

## AI usage
| Session | Tool | Work | Review |
|---|---|---|---|
| 2026-11-13 | pi/GPT | inventory; classifier regression tests, performance/nodata fix; real-cube timing | Human review pending; integrator should copy to private AI log |
| 2026-11-13 | Claude | build() cohort/grid/cache-key protections (TDD against pi's failing tests); real 4-date Gandak build run and sanity-checked | Human review pending; integrator should copy to private AI log |
| 2026-11-13 | Claude | events.geojson size fix; WorldCover fetcher (context.py) with parallel downloader; UI integration sample bundle, smoke-tested end to end | Human review pending; integrator should copy to private AI log |
| 2026-11-14 | Claude | rasuwa manifest fix; grid-config-based cohort check; 4-machine parallel HPC fetch with rebalancing; real builds for both AOIs | Human review pending; integrator should copy to private AI log |
