<!-- Generated with AI assistance (pi/GPT) — reviewed by project owner / pending review -->
# ECHO — current context and two-laptop work split

This is the entry point for continuing on another laptop. Read this, `AGENTS.md`, and your assigned section before editing.

**Repository:** https://github.com/AsharHusain/ECHO.git

**Context snapshot:** 2026-11-13; baseline commit `2920869`. This document supersedes stale running-process and next-step instructions in `docs/lanes/HANDOFF.md`, not the implementation/specification itself.

## 1. What we are building

An interactive NISAR surface-change application for NASA Space Apps 2026, **Dancing with the SARs**, built inside the ORION repository. The UI retains ORION's glass-panel styling and has exactly **Dance** and **Story** tabs.

This is calibrated radar processing, change analysis and explanation—not neural-network training. There is no reason to add torch, faiss or an optical foundation model for this work.

The user wants two machines to work in parallel:
- **Laptop 1: this existing machine** — imagery downloads, real-data processing, Python/backend fixes and validation.
- **Laptop 2: another laptop** — frontend implementation/polish and browser tests, initially using API fixtures and later a small real-data bundle.

**Scope authorization: Gandak only for downloading. DO NOT start the approximately 199 GB Rasuwa download without new explicit user permission.** Rasuwa metadata/manifests existing in the repository are not authorization to fetch its data. Gandak's approximately 54 GB figure is source-download volume, not necessarily retained disk usage.

## 2. Current status: implemented is not the same as verified end to end

### Implemented and pushed at the baseline
- NISAR reader, cropped two-band HH/HV stack writer, water/change operations.
- Generalized multi-date/multi-AOI build orchestrator.
- Event-region extraction performance fix in `orion/nisar/change.py`.
- Temporal pattern classifier in `moves.py` and driver explainer in `explain.py`.
- Styles, API, findings, Nepal manifests and portable download script.
- Dance/Story frontend: maps, swipe, actual-date timeline/playback, chart, dashboard, event explanations, Story cards, exports and missing-data states.
- Frontend files: `web/index.html`, `common.js`, `nisar.js`, `chart.js`, `style.css`, `nisar-ui.test.cjs`. The old `web/app.js` is not loaded; do not restore old Search/Change/Review/Discover tabs or `/api/pilot` routes.

### Last verified local state (re-check; files/processes can change)
- Current application tested in-process: `/` returned 200 and `/api/nisar/aois` returned 200.
- Gandak has **10 local stack dates**. Its products directory contains partial water/change rasters, but **no completed `summary.json`**; its summary route returned 404.
- The full Gandak build did **not** complete successfully. It was killed after a prolonged CPU-bound slowdown. This is an unresolved performance problem, not proof of successful processing.
- Last test run: **48 Python NISAR tests passed** and **5 frontend Node tests passed**.
- Chromium frontend checks used a temporary fixture API with 204 tile responses. They verified actual map canvases/interactions, not real Nepal raster appearance or scientific accuracy.
- Browser checks included playback, elapsed-time spacing, swipe, layer URLs, event details, literal rendering of untrusted strings, pixel charts, outside-data 404, Story navigation and 375px no-overflow. No uncaught runtime exceptions were observed.
- At last process check, no downloader/build was running. A stale uvicorn on port 8000 was still serving an older app. Do not trust the old handoff's statement that a downloader is running; inspect processes first. Do not kill workloads without coordination.

### Explicitly NOT finished
1. Real Gandak build completion and performance verification.
2. Real-data UI/backend integration acceptance checks.
3. WorldCover-to-explainer integration and independent scientific validation.
4. A verified lightweight portable display-pack workflow. The current API reads `stack/` and `products/` directly; do not assume it already serves only uint8 packs.
5. Every feature in the original full plan. Story is currently AOI cards, not a complete guided narrative. Optical Reality Check, cross-band comparisons and other optional features must not be presented as complete.

## 3. Shared constraints and science safeguards

- Do not rewrite completed modules, replace frameworks or create another parallel application.
- Preserve unrelated uncommitted work. Never force-push, reset or discard another worker's changes.
- Follow the existing Python 3.12/uv environment; frontend is vanilla JS with vendored MapLibre and handwritten SVG.
- Use real data/provenance; no fabricated findings, metrics or validation scores.
- A dB threshold identifies brightness change, not statistical significance or a confirmed physical cause.
- A 12-day acquisition gap reflects repeat visits; a change could occur anywhere within that interval. Different frames/tracks collected minutes apart are not automatically repeat observations of the same ground.
- Same AOI/track/frame/frequency/channel, compatible processing and aligned grids are required for a defensible comparison. Check modes, bandwidth, maturity and CRID; do not silently mix unlike products.
- Respect masks and nodata; use valid observations/area for denominators. Too few observations should produce an honest unavailable result, not invented classifications.
- Gandak and Rasuwa are related geographic chapters, not evidence that the upstream event caused the downstream flood.
- Keep data, credentials and tokens out of Git. Do not copy session scratchpads wholesale into the repository.
- Keep ≤20 GB of managed NISAR data on the build machine according to the existing budget plan. Check actual free space before downloads; the previous free-space figure was ~38 GB and is not a guarantee now. Stage one large granule at a time where necessary.
- Append AI-use notes to your lane document; the integrator transfers them to the private AI usage log. Follow the event's timing, attribution and disclosure rules in `docs/spaceapps_rules_2026.md`.

## 4. Laptop 1 — DATA / BACKEND lane

### Owns
- `orion/nisar/**` (including manifests and API)
- `scripts/nisar_fetch_all.py`
- Python tests under `tests/nisar/` and Python test fixtures; coordinate shared test infrastructure changes
- `pyproject.toml`, `uv.lock` only when strictly necessary
- `docs/lanes/DATA.md`

**Does not edit `web/`.** Request frontend changes in lane notes.

### Ordered tasks

**D1. Establish actual data state**
- Inspect the manifest, exclusions, local stack files, available space and running processes.
- Resume only missing authorized Gandak acquisitions if needed. Do not equate 10 files with 10 scientifically compatible observations; inspect metadata.
- Use `scripts/nisar_fetch_all.py`, not session-specific `/tmp/.../fetch_all.py` paths. It is currently restricted to Gandak. Do not broaden its main loop.
- Check authentication before a large transfer. The script uses `curl --netrc`, which normally reads the user's HOME `.netrc`; an ignored repo-root `.netrc` is not automatically selected. Verify the actual credential path rather than relying on stale documentation. Never print credentials.

**D2. Diagnose and fix build performance BEFORE a full rerun**
- The handoff suspects `moves.py::classify()`, percentile/median reductions and split/cycle calculations over large cubes. This is a hypothesis; profile to locate the real bottleneck.
- Use a small crop, explicit timings/progress and a bounded runtime. Check insufficient-valid-observation early returns before expensive calculations.
- Existing `change.py::events()` has already had one performance fix; do not assume every slowdown is that same problem.
- Add correctness and meaningful performance regression tests. Avoid brittle machine-specific timing assertions.

**D3. Finish the Gandak build**
- Produce consistent `summary.json`, `events.geojson`, water/change outputs and temporal outputs when supported.
- Unsupported temporal classification is an acceptable scientific outcome; report a reason. Do not force nonempty moves/results.
- Verify grid compatibility, nodata, valid-area accounting, source IDs/processing settings, exclusions and cache invalidation.
- Be careful with cache invalidation: source identity, configuration and processing version matter, not just input modification times.

**D4. Fix the known explainer gap**
- The handoff reports `worldcover=None` being passed into `Evidence(...)` even if a WorldCover raster is loaded. Inspect the current code and fix this, or explicitly disable unsupported land-cover rules.
- A real, aligned context raster is required; do not generate confident forest/crop explanations from missing context.
- Independently validate suitable water/change outputs where an appropriate reference exists. Report uncertainty and temporal/reference mismatch.

**D5. Supply integration artifacts to Laptop 2**
- Document measured runtime, disk usage, selected dates/granules, exclusions and limitations.
- Provide a SMALL georeferenced Gandak sample bundle with enough dates/layers to exercise the API, plus matching summary and events. Sample rasters, statistics and geometry must describe the same crop.
- Do not send the full raw HDF5 archive, credentials or authentication cookies. Transfer data outside Git.
- Coordinate any API changes before implementing them.

### Done when
The real Gandak build finishes with a measured runtime; tests pass; actual API tiles, summaries, series, events and downloads are checked; a reproducible small integration bundle and lane handoff exist. No Rasuwa download started.

## 5. Laptop 2 — UI / UX lane

### Owns
- `web/index.html`, `web/style.css`
- `web/common.js`, `web/nisar.js`, `web/chart.js`
- `web/nisar-ui.test.cjs` and additional frontend-only tests/assets
- `docs/lanes/UI.md`

**Does not edit `orion/`, dependency files, download scripts or Python tests. Does not download NASA imagery.**

### Ordered tasks

**U1. Remove the unnecessary summary gate for raw exploration**
- The frontend currently gates imagery/pixel exploration on successful summary loading, although the API can serve available HH/HV stacks without a summary.
- Allow raw HH/HV layers, date navigation and pixel series for ingested dates even if summary is 404.
- Keep dashboard/derived outputs explicitly unavailable until built. Do not assume every layer in the global catalogue exists for every AOI/date.
- Use existing routes; do not invent fields or modify the backend to accommodate a frontend assumption.

**U2. Polish the existing Dance UI rather than rebuilding it**
- AOI/layer controls, date labels, legends, real-date playback/gaps, synchronized comparison and point charts.
- Clear missing-layer, loading, network, empty-data and incomplete-processing states.
- Make aggregate change/moves semantics visible: their tile route ignores the selected date.
- Retain accessible controls, mobile layout, safe text-node rendering and no external basemap/CDN requirements.
- Ensure no fetched data is inserted through HTML parsing.

**U3. Improve Story within the current scope**
- AOI cards, verified descriptions, available findings and Explore in Dance navigation.
- Separate measurements, independently verified event context and hypotheses. No invented findings or causal links.
- Any expansion to a guided chapter schema, optical Reality Check or new endpoints requires joint approval first.

**U4. Test with fixtures, then real data**
- Small fixtures must match section 6 exactly; clearly identify fixture/mock mode and never present it as real scientific evidence.
- Test AOI switching/races, summary 404 while raw data exists, empty dates, missing layers, real-time gaps, playback, swipe, null-series gaps, events, export URLs and 375px layout.
- After Laptop 1 supplies a sample, test actual raster appearance/geographic alignment, series values, event panels and downloads.

### Done when
Existing UI is polished and tested, raw imagery remains usable while derived processing is incomplete, frontend/browser tests pass, and the real sample integration check is recorded. No backend changes or NASA downloads performed.

## 6. Frozen API contract — coordinate before changing

Base: `/api/nisar`. Local code/tests remain authoritative; the following is the agreed frontend contract.

| Route | Response / behavior |
|---|---|
| `GET /aois` | Array of `{name,bbox,track,story,stretch,dates,has_summary}`; dates are actual ingested dates |
| `GET /layers` | Object keyed by layer: `{title,units,stops:[[value,color,label],...],explain}` |
| `GET /mode` | `{gaps:[[start,end,reason],...]}` |
| `GET /{aoi}/summary` | `{aoi,track,dates,water_km2,changes,n_events,moves_pct,reason,gaps}`; 404 if unbuilt |
| `GET /{aoi}/tiles/{layer}/{date}/{z}/{x}/{y}.png` | Standard XYZ raster; 204 outside extent; 404 missing layer/date. `change` and `moves` ignore date |
| `GET /{aoi}/series?lon=&lat=` | `{dates,hh,hv}` with number/null arrays; 404 outside data |
| `GET /{aoi}/series.csv?lon=&lat=` | CSV attachment |
| `GET /{aoi}/events` | GeoJSON FeatureCollection |
| `GET /{aoi}/events.geojson` | GeoJSON attachment |

Summary `changes` entries: `{date_a,date_b,inc_km2,dec_km2}`. `moves_pct` contains nonzero classification percentages, not fractions.

Event properties: `direction,area_km2,d_hh,d_hv,cx,cy,date_a,date_b,explanation`. Explanation: `{driver,mechanism,confidence,because,cant_tell}`. Confidence is 0..1 and must be labelled heuristic—not a calibrated statistical probability. Unknown/uncertain drivers use dashed outlines, not a confident solid fill.

Both agents must document a proposed interface change and agree before merging it. Existing server processes may need a coordinated restart to load new code.

## 7. Git workflow and integration ownership

Use TWO branches, one worker per lane. Neither worker directly pushes to `main`. The project owner (or one explicitly designated integrator) merges reviewed work.

Laptop 1, from a clean checkout:
```bash
git switch main
git pull --ff-only
git switch -c work/nepal-data-backend
```

Laptop 2, first checkout:
```bash
git clone https://github.com/AsharHusain/ECHO.git
cd ECHO
git switch -c work/nepal-ui
uv sync
```

If a branch already exists, switch to it rather than recreating it. If already cloned, update clean `main` before branching. Never discard local work to make these commands succeed.

Workers commit focused changes and push their OWN branches when authorized by the owner, then open PRs. Coordinate integrations through the owner; do not independently merge each other's branches or edit the same shared handoff. Use `DATA.md` and `UI.md` for separate progress notes. The owner updates this shared context when milestones change.

## 8. Running and testing the current application

The current API factory requires an explicit data root and optional web directory. Do not use an old `api:app` command or a factory command without required arguments.

From repository root:
```bash
uv sync
uv run python -c "from pathlib import Path; import uvicorn; from orion.nisar.api import create_app; uvicorn.run(create_app(Path('data/nisar'), Path('web')), host='127.0.0.1', port=8010)"
```
Open **http://127.0.0.1:8010/**. Use an unused port; do not disrupt another process. Missing data should produce honest unavailable states, not require large downloads merely to load the shell.

Tests:
```bash
uv run pytest tests/nisar -m 'not slow' -q
node --test web/
grep -n innerHTML web/common.js web/nisar.js web/chart.js
```
The grep should print nothing. Backend tests must not make live network calls. Browser fixture tests do not establish scientific accuracy; document actual real-data checks separately.

## 9. What travels to the other laptop

**Git:** code, tests, manifests (metadata), public planning/research documents and lane notes.

**Not Git:** `data/`, raw HDF5 files, credentials, cookies, `.venv`, private AI logs and `/tmp` session files. The new laptop needs its own Python/uv environment; a UI-only worker does not need Earthdata credentials. Do not include secrets in a data bundle.

Helpful references:
- `plan.md`
- `docs/superpowers/plans/2026-11-13-sars-00-roadmap.md` and relevant phase plans
- `docs/lanes/HANDOFF.md` (older detailed backend handoff; stale statuses noted above)
- `docs/lanes/B.md` (frontend implementation and fixture-testing details)
- `docs/research/decisions.md`
- `docs/spaceapps_rules_2026.md`

## 10. Immediate assignments

**Laptop 1:** verify Gandak inventory → profile/fix build bottleneck → finish real outputs → supply small integration data.

**Laptop 2:** fix raw-exploration-without-summary → polish existing Dance/Story → fixture/browser tests → verify against the real sample.

**Joint exit gate:** one verified Gandak application with real tiles, dated comparisons, honest explanations, charts and exports. No one claims the entire original plan is complete merely because unit tests pass.
