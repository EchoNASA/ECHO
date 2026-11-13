# Lane B — Dance / Story UI

AI usage: 2026-11-13, pi/GPT, implemented and tested the frontend using the supplied `/api/nisar` contract. Human review pending. Lane E should copy this usage entry to the private AI log.

## Implemented
- Replaced legacy screens in `web/index.html` with exactly Dance and Story; preserved ORION header/glass styling and local MapLibre assets. Old `web/app.js` remains untouched and is not loaded.
- Added safe DOM/fetch helpers (`web/common.js`), SVG chart (`web/chart.js`), map/timeline/dashboard/events/story behavior (`web/nisar.js`), additive `web/style.css` rules, and `web/nisar-ui.test.cjs`.
- All frontend requests use the supplied API. Missing summaries and layers have explicit states. Refresh button reloads processing status.
- Comparison uses two synchronized maps: primary on left, independently selected layer/date on right. Divider supports pointer drag and a keyboard-accessible slider.
- Change and moves maps are explicitly labelled aggregate, not per-date, because the supplied tile API ignores their date segment.
- Confidence shown as heuristic confidence, not statistical probability. Uncertain/unknown drivers have dashed outlines and no fill.

## Verification
- `node --test web/`: 5 passing tests (including safe helper behavior, fetch errors, exact tabs/assets, elapsed-time SVG coordinates, null line breaks and highlighting).
- `.venv/bin/python -m pytest tests/nisar -m 'not slow' -q`: 48 passed at verification time; no backend edits.
- `grep -n innerHTML web/common.js web/nisar.js web/chart.js`: no output.
- `git diff --check -- web/index.html web/style.css`: clean.
- Chromium via a temporary local fixture server: two WebGL map canvases, expected tile URLs, elapsed-time timeline, outage notes, play/pause, layer selection, swipe, clickable event evidence/confidence/limitations, literal fetched markup, clicked series + CSV link, outside-data 404, Story findings/navigation, unfinished AOI and 375px no-overflow checked; zero uncaught runtime exceptions.
- Temporary browser harness: `/tmp/nisar-ui-browser-check.cjs`. Screenshots: `/tmp/nisar-ui-desktop.png`, `/tmp/nisar-ui-mobile.png`. Fixture tiles return 204; these screenshots are layout tests, NOT scientific/raster validation.

## Integration hand-off / assumptions
- Existing server on 127.0.0.1:8000 returns 404 for `/api/nisar/aois`; lane E should restart its app and validate the real UI against the completed backend. No running backend was restarted or modified by this lane.
- Driver colours and responsive three-column layout are presentation choices for human review.
- Summary area values are labelled estimates; peak water comes directly from available `water_km2`. No population, attribution-of-cause, or scientific accuracy claims added.
- Actual-date tick positions and range values use elapsed UTC days; the range snaps to real acquisitions. Observation intervals >13 days are hatched in addition to explicit mission gaps.
- Core interaction works with the supplied contract. Backend raster appearance and on-disk real-data correctness are not validated by fixture tests.
- No changes to `orion/`, `pyproject.toml`, or `uv.lock`; no dependency additions, commits, pushes, or data-generation runs.
