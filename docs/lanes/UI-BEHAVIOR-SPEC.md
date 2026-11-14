# ECHO / Dancing with the SARs — UI behavior specification

This is the ground truth for how the app is *supposed* to behave, written after an extensive bug-hunting
pass (headless-browser testing against the real running app with real NISAR data, not synthetic fixtures).
Use it to test against — anything that doesn't match this doc is a real bug worth fixing; anything that
does match is **expected**, even if it looks surprising at first (see "Known limitations" at the bottom
before filing something as a bug).

## How to run it

```bash
cd NASAHackathon
uv sync
uv run python3 scripts/nisar_make_real_bundle.py --output-root data/nisar --data-root data/nisar
ECHO_BUNDLE_ROOT=data/nisar ECHO_DATA_MODE=real ECHO_WEB_DIR=web uv run uvicorn orion.nisar.serve:app --host 127.0.0.1 --port 8020
```
Open `http://127.0.0.1:8020/`. Requires `data/nisar/` to already have real built data (`stack/`, `products/`
per AOI) — this app will not work against a fresh checkout with no data; see `docs/lanes/DATA.md`.

Tests: `uv run pytest tests/nisar -m "not slow" -q` (Python) and `node --test web/` (frontend).

## Top bar (always visible)

- **ECHO** logo + "Dancing with the SARs" (hidden on mobile, logo+icon only).
- **Dance / Story** tabs — switches the whole screen. Story's own scroll container is `.story`, not
  `document.body` — if you're scripting scroll, target that element specifically.
- **REAL · `<hash>`** badge — confirms real (not demo) data is loaded; truncates with ellipsis on narrow
  screens rather than clipping.
- **DATA LINK OK** status — green when the frontend successfully reached the API. Hidden on mobile.
- **Help (?)** button — opens a keyboard-shortcuts popup (Space, ←/→, C, Esc). Toggles on repeated clicks.

## Dance tab

### Study area panel (top-left)
- Dropdown lists every AOI the bundle has. Selecting one resets the whole view: map, timeline, layer list,
  Findings panel, events — all for the new AOI.
- "✓ READY" badge, track/orbit info, date range, one-line story blurb.
- A "«" collapse arrow shrinks this whole panel to a 4-icon vertical rail (desktop only) — this is a
  **different** control from the per-card close buttons below; don't confuse the two.

### Map layer list
Two groups:
- **Per-date** (follows the timeline): HH backscatter, HV backscatter, Open water, Flooded vegetation.
- **Whole period** (ignores the timeline, always shows the full-series aggregate): HH change, Dance Card
  (yearly move).

A layer button is disabled (dimmed, "N/A"/"mask"/etc. label) when that layer has no data for this AOI at
all. Clicking a disabled button must be a safe no-op — it must **not** change the selected layer, must not
throw, and must leave everything else exactly as it was.

Selecting a layer:
1. Updates the map's raster tile source to that layer. Derived layers (Open water, Flooded vegetation, HH change,
   Dance Card) draw over a dimmed HH image (same pass; first pass for whole-period layers) so a mask is never
   shown floating on an empty background.
2. Updates the **Legend** card below the layer list to describe only that layer (dB range + gradient for
   HH/HV, water/flooded-vegetation color key, change color key, or Dance Card move-type key).
3. Updates **"Change outlines"**: defaults **ON** when the layer is `change` or `moves` (these are already
   whole-period aggregates, so the outline overlay reinforces what you're looking at), defaults **OFF** for
   every other layer. This matters: the "flooding" event-driver color is the same blue as the water-mask
   layer's own color, so leaving outlines on while looking at water visually merges the two and makes real
   per-date change invisible. If you ever see "two different dates look visually identical," check whether
   outlines are on for a per-date layer before assuming the data is wrong.
4. Does **not** change the Findings panel on the right — that panel is intentionally AOI-wide summary stats
   (peak water, event count, yearly-move breakdown), not tied to whichever layer is currently selected. Only
   the Legend card is layer-specific.

### Findings panel layout (decluttered)
Top to bottom: peak open water + water chart; one row of tiles (change regions, passes, flooded vegetation);
**"What happened here"** (the area synthesis card); then collapsed sections — Full written summary, Yearly
move, Change between passes, Data limitations — and the GeoJSON download. Collapsed sections (`<details>`) keep
their open/closed state across re-renders (date steps, layer switches). Inside the synthesis card the reasoning
statements are folded under "Reasoning"; in "How it unfolded" the hypothesis stays visible and the measured /
reported facts fold under "Measured evidence". Story chapters show two Sentinel-2 cross-check sites and fold the rest.

### Area synthesis (Findings panel)
- Card **"What happened here"** (area synthesis), under the tiles (`GET /api/nisar/{aoi}/synthesis`, `area_synthesis.py`):
  every region ≥ 0.5 km² (Gandak: 449 of 22,400) gets the same full-season timeline as "How it unfolded"
  (computed on rasters decimated to ≤1500 px, ~60 m for Gandak), then they are added up:
  - area by outcome: short-lived flooding (water came and drained), water appeared and stayed, temporary change,
    lasting change, too recent to judge — stacked bar + rows (km², count);
  - how often the full timeline **questions / supports** the single-pair driver label;
  - **neighbouring regions that changed together**: regions with the same outcome and change window whose outlines
    lie within 1 km of each other. Clicking one zooms to it, highlights all its regions and opens the largest; a
    flood cluster switches to Open water on its flood date, others to HH change, outlines on;
  - MEASURED sentences for the totals and HYPOTHESIS sentences for the top clusters (always "Uncertain").
- Gandak (real data): 378 km² short-lived flooding; top cluster = 8 neighbouring regions, 304 km², flooded
  2026-09-28 and drained by 10-10 (the reported Sep 27 flood); the timeline questions 35 labels (300 km²).
- First request per AOI computes it (~2 s Gandak), then it's cached in the server process.

### Change outlines toggle
- Toggle switch below the legend (`#show-events` on desktop, `#m-outlines`/`#rail-outlines` on
  mobile/collapsed-rail — three different elements for three different layouts, same underlying state).
- When on, draws colored outlines (by driver: flooding, water receding, flooded vegetation, biomass loss,
  crop growth, harvest, surface disturbance, dashed = uncertain) over detected change regions.
- Whole-period layers draw over the analysed pass with the best coverage (`base_date` from display-range) —
  the first pass can be a partial swath (Gandak 06 Jul).
- HH/HV use a **per-AOI** gray stretch (`GET /api/nisar/{aoi}/display-range`: 2nd–98th percentile pooled over
  every date of that AOI, so all dates share one scale). The legend's dB ticks show that range. A fixed −25…0 dB
  stretch made Gandak (mean ≈ −6 dB) and Rasuwa nearly uniform light gray, hiding real date-to-date change.
- When an AOI has any significant region with an explained driver, **"uncertain" (dashed) regions are hidden by
  default** — on Gandak they were 282 of 449 significant regions and drew as lace over the whole map. If every
  region is uncertain (e.g. Rasuwa, no WorldCover), they are shown. The note says "explained drivers only" when
  this filter is active.
- Switching study area resets outlines to the current layer's default (off for per-date layers).
- **Only regions ≥ 0.5 km² are drawn by default** (`SIGNIFICANT_AREA_KM2` in `nisar.js`). Real SAR speckle
  produces thousands of tiny near-noise-floor detections (90% of Gandak's 22,400 are under 0.1 km²);
  drawing all of them saturates the map in overlapping color and makes nothing else visible. The note under
  the toggle ("Showing N of TOTAL — ≥0.5 km² only") must always be present and accurate when the AOI has
  more regions than are shown; empty when everything is shown.
- No floating text label should ever appear on the map for an individual region (removed deliberately — it
  doesn't scale past a handful of regions). The color key lives once, persistently, in the Legend card
  below every per-layer legend ("Change outline colors").
- Clicking a drawn outline opens **only** the evidence/explanation panel for that region (driver, mechanism,
  confidence, "can't tell" caveat, and its own region timeline); any open spot chart closes. Clicking bare ground
  opens only the spot chart. On the **HH change** layer, clicking a coloured change
  pixel that isn't under a drawn outline still opens the region it belongs to (smallest containing region,
  including hidden small/uncertain ones; `regionAt()` in `common.js`). Surface-disturbance outlines are purple
  (`#B48EAD`) so they can't be mistaken for HH change's amber "brighter" pixels.
- The evidence panel ends with **"How it unfolded"** (`GET /api/nisar/{aoi}/regions/{idx}/story`, `idx` = index
  into `events.geojson` features): the region-average HH/HV over every analysed pass (linear-power mean), the
  open-water share per pass (bars), the onset window (shaded), land cover, and statements tagged MEASURED /
  REPORTED / HYPOTHESIS in the Story tab's three frames. A line above them says whether the timing **supports**
  or **questions** the single-pair driver label. Example (Gandak R-01, labelled "crop growth" from 28 Sep → 10
  Oct): water jumps 1% → 29% on 28 Sep and drains by 10 Oct, so the panel says the timing questions the label
  and proposes short-lived flooding (the record Sep 27 flood) instead or as well. Hypotheses always say
  uncertain / "could look similar" — they are never presented as measured.

### Spot chart (click bare ground)
- Opens a floating card with a real per-pixel HH/HV time series chart and a marker pinned to the clicked
  point.
- **On desktop, opening this collapses the left side panel** to make room (intentional). **Closing it must
  restore the panel** — if you click the map, see the layer list disappear, close the spot chart, and the
  layer list is still gone, that's the exact bug that was already found and fixed once; if it's back, it
  regressed.
- A chart segment with only one data point either side of a gap (e.g. the single pass right before a
  mission-data-outage gap) must render as a visible dot, not nothing. A "NO DATA" hatched band with an
  invisible/missing point right next to it was a real, already-fixed bug.

### Timeline (bottom bar)
- Play/pause, prev/next, date scrubber. Real acquisition dates only, spaced by real elapsed time (not
  evenly, not by index) — a 12-day gap and a 48-day gap should look different widths.
- A hatched band marks any real mission-data-outage gap.
- Navigating to a new date must clear any stale toast from a previous date (e.g. a "no data on X" message
  must not linger describing a date you've already left once you've moved to a date that does have data).
- Scrubbing to a date with no file for the currently-selected layer shows a toast: "No `<layer>` on `<date>`.
  That pass has no file for this layer yet." with "Show HH" and "Next pass →" actions — this is honest,
  expected behavior for the AOI's raw-only (incompatible-grid) dates, not a bug; see "Known limitations".

### Compare mode
- "Compare" button opens a synced side-by-side split view (desktop) with a draggable divider.
- **Both sides must have their own Swap and Close controls** — previously only the right card did; the
  left card got its own matching Close button. If a symmetric control goes missing again, that's a
  regression.
- Each side independently selects its own layer/date; left side explicitly labeled with a "◀" marker (not
  clickable, purely a directional label matching "▶" on the right — don't expect it to do anything on click).

### Mobile (≤760px)
- Side panels replaced by a bottom sheet with Findings / Layers / Regions tabs.
- Top bar logo must render fully ("ECHO", not clipped) and the dataset-version badge must ellipsis rather
  than hard-clip at the screen edge.
- Map zoom controls (`+`/`-`, bottom-right) are MapLibre's real `NavigationControl` — a click must trigger
  an actual tile reload at a new zoom level (verify via the scale bar changing, e.g. "10 km" → "500 m"), not
  just a CSS scale transform.

### Background / basemap
- A muted world outline (local, no network dependency — vendored `vendor/world-outline.geojson`, Natural
  Earth 110m) renders behind the data so zooming out doesn't show a pure empty void. It must be clearly
  visible (not just technically present at an imperceptible contrast) and the currently selected AOI's bbox
  must draw as its own highlighted dashed rectangle distinct from the muted rest-of-world.

## Story tab

- Full-page scroll (inside `.story`, see note above). Intro section explains radar-vs-camera imaging with an
  explicit "Illustration, not data" label on the comparison graphic.
- "Three kinds of statement" legend: Measured (solid frame), Reported (neutral frame), Hypothesis (dashed
  frame) — every sentence in a chapter must visually match one of these three styles, never mixed.
- One chapter card per AOI that has real data, each with: a real HH thumbnail (actual tile, not a mockup),
  guided Before/Peak/After step buttons, measured-stat bullets citing real numbers, and an "Explore in
  Dance" button that must switch to the Dance tab at that exact AOI/date/layer/outlines-on state.
- Step-button and claim dates include the year when an AOI's passes span more than one year (Haylibubbi,
  Khumbu) — "04 DEC" next to "24 OCT" otherwise reads as out of order.
- AOIs with no data yet appear in a separate "Coming later" section, not as broken chapter cards.

## Known limitations — not bugs, don't waste time "finding" these

- **`nepal_gandak` has only 6 of 11 downloaded dates analyzable.** The other 5 use an incompatible grid/
  resolution (10m vs the cohort's 20m) and only ever show raw HH/HV — no water/change/Dance Card for them.
  Scrubbing between two of these raw-only dates will show no visible change on any derived layer, because
  there's genuinely nothing derived for either. This is documented per-AOI in the bundle's own
  `availability.limitations`.
- **`nepal_rasuwa` has no WorldCover layer fetched yet** — every event's driver explanation is "uncertain"
  for this AOI specifically (not a bug: the land-cover-dependent rules in `explain.py` correctly have
  nothing to go on).
- **Flooded vegetation layer is N/A for `nepal_rasuwa`** (and any AOI with no WorldCover context raster) —
  the detection rule is land-cover-dependent, so without WorldCover it has nothing to go on; the layer
  button is correctly disabled there, not broken. It IS real and enabled for `nepal_gandak` now (computed
  against `2026-10-10`, this cohort's driest date, used as a practical stand-in for the AOI's configured
  `dry_ref` since that date is on a grid-incompatible cohort).
- **A small, not-yet-root-caused intermittent 404** sometimes appears in the browser console. Every
  instance investigated so far traced to a legitimate "no file for this layer/date" request (the same honest
  gap as the raw-only dates above), just hit via MapLibre's own zoom-transition tile retries, not a code bug.
  If you find one that traces to something else, that's new information — note the exact URL.

## Recently fixed (so you don't re-report these)

1. Uncertain-event label spam on the map (removed; color key moved to a persistent legend section).
2. Mobile logo clipping + unbounded dataset-badge overflow.
3. Story-tab thumbnails competing with the active map view for tile bandwidth (now idle-deferred).
4. Side panel not restoring after closing the spot chart.
5. Change-outline map saturation from unfiltered tiny events (now filtered to ≥0.5 km² by default).
6. Water-mask layer visually indistinguishable from the "flooding" driver's identical color when outlines
   defaulted on for every layer (now layer-type-aware default).
7. Stale "no data" toast lingering past a date navigation.
8. Chart rendering an invisible single-point segment next to a mission-gap band.
9. World-outline basemap fill rendering at an imperceptible contrast.
10. Left-side compare card missing a close button the right side had.
11. Findings/legend covered only the water-mask layer — HH/HV brightness trend and a real flooded-vegetation
    layer are now computed too, plus an "Integrated findings" narrative paragraph combining all layers.
12. Outlines ON at first page load on HH (initial state ignored the per-layer default).
13. "Explore in Dance" landed with outlines OFF (`setLayer('hh')` ran after `setOutlines(true)`).
14. Fixed −25…0 dB HH stretch washing out every AOI (now per-AOI display range).
15. Story step dates missing the year on multi-year AOIs.
16. Cursor readout kept the previous AOI's coordinates after switching area.
17. Whole-period layers drawn over a partial-swath / raw-only HH backdrop.
18. Orange ("brighter") HH-change pixels opened only the spot chart, never a region's findings.

## If you find something new

Note: exact AOI, exact layer, exact date, exact steps to reproduce, and ideally a screenshot. "It doesn't
look right" without those specifics is much harder to act on than "On nepal_rasuwa, HV backscatter, date
2026-08-19, after opening Compare and closing it, the timeline buttons are disabled" — the second one can be
reproduced and fixed directly; the first one has to be re-investigated from scratch.
