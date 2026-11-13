# UI Lane Notes (Person A)

Status: **Implemented and verified — frontend provenance, availability integration, and summary-gate removal complete.**

Branch: `work/prototype-api`

## Implemented Deliverables

1. **Persistent Demo Banner & Provenance (`web/index.html`, `web/style.css`, `web/nisar.js`)**:
   - Added `#demo-banner` with `role="alert"` and persistent amber styling.
   - Bootstraps `GET /api/nisar/dataset`:
     - If `mode === 'demo'` or `synthetic === true`, displays the amber demo banner: `"DEMO — Synthetic radar-like data. Not NASA observations."` and shows dataset version/id in topbar status.
     - If `mode === 'real'`, hides the demo banner, shows `dataset_version`, and provides provenance context.
     - If the `/dataset` request fails or is unreachable, sets status to `"Unknown dataset provenance — verify connection"` (never silently falls back to demo mode or assumes real data).
     - Custom map attribution reflects `"Synthetic demonstration"` in demo mode.

2. **Decoupled Summary Gating (`web/nisar.js`)**:
   - Removed the architectural blocker where raw map rendering, date slider playback, and click-a-pixel series were gated on `state.summary`.
   - Raw HH and HV layers now load, compare via swipe, and animate across UTC acquisition dates even when `summary.json` is absent (404).
   - Point backscatter sampling (`/series?lon=&lat=`) works for all ingested dates regardless of summary processing status.
   - Degraded states in dashboard and events panels:
     - Missing summary: displays notice that surface change analysis has not yet been processed while raw radar data remains fully active.
     - Missing events: displays notice that change polygons have not yet been generated.

3. **Capability & Availability Integration (`web/nisar.js`)**:
   - Queries `GET /api/nisar/{aoi}/availability` per study area before layer selection.
   - Disables unavailable layers in the layer and compare-layer `<select>` elements and displays the backend reason in the option label and tooltip.
   - Prevents issuing repeated 404 tile requests for unavailable layers.

4. **Dynamic AOI Viewport (`web/nisar.js`)**:
   - Removed hardcoded camera coordinates (`[84.2, 27.3], zoom: 7`).
   - Automatically fits the MapLibre map viewport to `aoi.bbox` (`[west, south, east, north]`).

5. **Chart & Export Enhancements (`web/chart.js`, `web/nisar.js`)**:
   - Chart supports multi-cohort warnings when observations span multiple comparison groups.
   - Exports (`series.csv`, `events.geojson`) link directly to backend attachment routes and include mode/version tags.
   - Story cards display `"Fictional demo scenario"` badge in synthetic demo mode.

6. **Safety & Security Compliance (Rule 8)**:
   - Verified zero occurrences of `innerHTML` in active scripts (`web/common.js`, `web/nisar.js`, `web/chart.js`).
   - All DOM updates use safe text nodes via `common.js: h()` and `textContent`.
   - Zero remote CDN dependencies; all assets remain offline-capable.

## Verification Results

- Frontend tests: **5 passed** (`node --test web/nisar-ui.test.cjs`)
- Zero `innerHTML` audit: **Clean** (`git grep -n "innerHTML" web/common.js web/nisar.js web/chart.js` returned zero matches).
- No Python, Docker, or dependency lock files modified.

## AI Usage

- Generated with AI assistance (Antigravity) — reviewed by Person A (UI lane)
- Files modified/added: `web/index.html`, `web/style.css`, `web/common.js`, `web/chart.js`, `web/nisar.js`, `web/nisar-ui.test.cjs`, `docs/lanes/UI.md`
