# Lane UI — Laptop 2 (frontend)

Branch: `work/nepal-ui`. Design source: Claude Design canvas "ECHO — Dancing with the SARs" (Nord palette; Dance desktop/compare/evidence, mobile, Story, components, states).

## Status

### U1 — raw exploration without a summary: done
- HH/HV tiles, date navigation, playback and spot series work when `/summary` returns 404.
- Derived layers (water, flooded vegetation, change, yearly move) are disabled ("N/A") until a summary exists; the findings panel shows the "still processing" state with dashes, never zeros.

### U2 — Dance redesign: done
- Full-bleed map with HUD (layer code, track, selected date, cursor coordinates, scale bar).
- Left panel: study-area picker, track line, story line, pass badges, layer groups "follows timeline" / "ignores timeline", legend with "What does this mean?", outline switch. Collapses to a rail when a spot chart opens.
- Right panel: peak open water (estimate), water-per-pass chart with gaps, region/pass tiles, yearly-move breakdown, change-between-passes bars, GeoJSON download; region list; evidence card (proposed driver, mechanism, 12-day window, area estimate, mean ΔHH/ΔHV, heuristic confidence meter, "Because… · MEASURED", "What radar can't tell us", Compare dates).
- Timeline dock: prev/play/next, speed (1×/2×/½×), pass counter, real-time-spaced ticks, mission and revisit gaps hatched with reason, measured water silhouette, playhead, compare window.
- Compare: swipe handle (drag + keyboard slider), side labels, right-side layer + real-pass date chips, swap/close, "between passes" readout with the N-day-window caveat.
- States: loading, processing, layer missing for a date (toast with "Show HH" / "Next pass"), outside data (orange pin + toast), no regions, single pass (play/compare disabled with reason), network error banner + retry, sample-data badge/banner/watermark (`?fixture` or `?sample`).
- Keyboard: Space play/pause, ←/→ step, C compare, Esc closes cards. Help popover in the top bar.
- Mobile (≤760px): top chips (area, layer), FABs (compare, outlines, recenter), bottom sheet with Findings / Layers / Regions tabs, docked timeline.

### U3 — Story: done within current scope
- Hero, "How to read this" key (measured / reported / hypothesis), one chapter per AOI with passes, "Coming later" for AOIs without passes.
- Chapter thumbnail is a mosaic of real HH tiles framed on the AOI bbox.
- Guided steps (before / peak water / after) and MEASURED claims are derived from `summary.water_km2` and `n_events` only.
- The AOI `story` line is shown as "CONTEXT" (it mixes reported and imaged facts and has no source link). No HYPOTHESIS lines are shown: the API has none.

### U4 — testing
- `node --test web/nisar-ui.test.cjs`: 12 passed (5 existing + 7 new helper tests).
- Note: `node --test web/` (directory form) fails on Node 25.2 even on the untouched baseline; run the file path.
- `grep -n innerHTML web/common.js web/nisar.js web/chart.js`: no matches.
- Headless Chrome against a local fixture API (synthetic tiles, contract per context.md §6), 1440×900 and 375×812: all flows above exercised, zero runtime exceptions, no dialogs from literal `<img onerror>` / `<b>` test strings, no horizontal overflow. This is a layout/interaction check, not scientific or real-raster validation.
- Real-data integration check: pending Laptop 1's Gandak sample bundle.

## Design elements intentionally not implemented (no data source)
- "Peak reported 27 Sep" marker on the timeline and REPORTED claims with source links — no reported-event field in the API.
- Hypothesis lines in Story chapters.
- "N/5 checks" confidence wording — the API gives a 0–1 heuristic score; shown as a 5-segment meter plus the number.
- Acquisition time of day in the HUD.
- "Cached at hh:mm" in the offline banner — the app has no cache; the banner says nothing is cached.
- Inter / JetBrains Mono are used if installed locally; otherwise system UI and monospace fonts (no CDN).

## Requests to Laptop 1 (backend)
1. **Nord tile colours** (`orion/nisar/style.py`, `LEGENDS` and `_CATEGORY_COLOURS`). The frontend legends use the API stops, so map tiles and legends stay consistent either way; this is only for visual match with the design:
   - water `#5E81AC`; flooded vegetation `#A3BE8C`; change brighter `#D08770`, darker `#5E81AC`;
   - moves: steady `#4C566A`, pulse `#88C0D0`, step `#BF616A`, cycle `#A3BE8C`, irregular `#B48EAD`.
2. Optional, needs joint approval: a per-AOI `reported` field (date, text, source URL) to drive the "REPORTED" claims and the timeline marker in the design.
