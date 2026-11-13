# Dancing with the SARs — Phase 4: Novelty Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

> **Gate:** start only after the research decision gate (research plan §5) has (a) confirmed which of N1–N4 the team
> keeps, and (b) written the *[R-decision]* thresholds into `docs/research/decisions.md`. Drop any task the gate cut.

**Goal:** Four features the surveyed GitHub projects don't have: **N1** the **Canopy Peeler** (wavelength slider) — fade or swipe
between NISAR's S-band (9 cm) and L-band (24 cm) images of the same pass, plus an L−S "penetration" difference map
(stretch: a C-band 5.6 cm step from Sentinel-1 making a C → S → L ladder); **N2** the *Dance Card*, a per-pixel classification of each pixel's yearly move (steady, pulse,
step, cycle, irregular) with the date it happened; **N3** a physics-based driver explainer that says *why* the radar
changed, or abstains with the reason; **N4** sonification of a pixel's time series.

**Architecture:** Pure array / rule modules (`orion/nisar/bands.py`, `orion/nisar/moves.py`, `orion/nisar/explain.py`) called from
`build` (new outputs in the same product dir) and from the series API (per-pixel explanation). UI additions in
`web/`. Sonification is front-end only (`web/sonify.js`, tested with `node --test`).

**Tech Stack:** numpy (vectorised, no per-pixel Python loops for maps), dataclasses; Web Audio API; Node 26 test runner.

**Spec:** roadmap; `plan.md` §5 N1–N4; `docs/challenge.md` R5 (frequencies), R7 (drivers), R8 (human drivers),
R13 (what we can't see); research output `docs/research/decisions.md`.

## Global Constraints

See roadmap. Phase-specific:
- L and S are never pooled into one series; N1 compares only pairs with |Δt| ≤ `MAX_LS_GAP_DAYS = 1`.
- Wavelength-slider honesty: intermediate slider positions are a visual blend, labelled "blend — not a real
  wavelength"; on release the slider snaps to the nearest real band. A C-band step (stretch) is always labelled
  "Sentinel-1 · different satellite · <real date> (Δ n days)" and compares cross-pol only (C `VH` vs NISAR `HV`).
- S-band availability is decided by P4's Bhoonidhi check at the gate (D2). No pairs for an AOI → the slider is shown
  disabled with the reason "No same-pass S-band data released for this area", never hidden silently.
- Moves need ≥ `MIN_OBS_MOVE = 6` valid dates; fewer → `nodata`. Change dates are real calendar dates.
- The explainer is deterministic rules over numbers (no LLM decides). Each explanation lists the numbers it used
  (`because`) and always has a `cant_tell` sentence. Conflicting rules → `driver = "uncertain"`.
- Thresholds (starting values, *[R-decision]*): `STEADY_AMP_DB = 2.0`, `STEP_DB = 3.0`, `STEP_NOISE_RATIO = 2.0`,
  `MIN_SEG = 3`, `CYCLE_DB = 3.0`, `PULSE_DB = 4.0`, `LS_DIFF_DB = 3.0`, `COH_LOW = 0.3` (Phase 2).

## Review Focus (this phase)

1. L/S pairs more than 1 day apart are never compared. Test: Task 1 `test_pairs_only_same_pass`.
2. Short series → `nodata`, not a guessed move. Test: Task 2 `test_short_series_is_nodata`.
3. Irregular date spacing: the change date is the real date of the split. Test: Task 2 `test_change_date_uses_real_dates`.
4. HH rise in cropland without extra evidence → abstain, naming both hypotheses. Test: Task 3
   `test_ambiguous_cropland_rise_abstains`.
5. Two rules firing with different drivers → abstain. Test: Task 3 `test_conflict_abstains`.

## File Structure

```
orion/nisar/bands.py     same_pass_pairs(), penetration_diff()
orion/nisar/moves.py     MOVES, best_split(), classify(), classify_series()
orion/nisar/explain.py   Evidence, Explanation, RULES, explain(), evidence_for_event()
orion/nisar/build.py     + lsdiff/, moves.tif, moves_when.tif, events with "explanation"
orion/nisar/api.py       + series response: "move", "move_when", "explanation"
orion/nisar/style.py     + layers "moves", "moves_when", "lsdiff"; legends
web/nisar.js   + moves/lsdiff layers, explanation panel, events layer coloured by driver
web/sonify.js  web/sonify.test.mjs
tests/nisar/test_bands.py test_moves.py test_explain.py
```

---

### Task 1: N1 — L-band vs S-band penetration difference

**Files:**
- Create: `orion/nisar/bands.py`, `tests/nisar/test_bands.py`; Modify: `orion/nisar/build.py`, `orion/nisar/style.py`

**Interfaces:**
- Consumes: `Stack`, `load_stack(conn, aoi, sensor="NISAR_S", track=...)`. S-band GCOVs are downloaded by hand from
  Bhoonidhi (one at a time, budget permitting) and ingested with
  `python -m orion nisar ingest <aoi> <file> --maturity UNKNOWN --delete-after` (same reader, `/science/SSAR` →
  sensor `NISAR_S`; the raw file is deleted after its window is written).
- Produces:
  ```python
  same_pass_pairs(l: Stack, s: Stack, max_gap_days: int | None = None) -> list[tuple[int, int]]
      # (index in l.dates, index in s.dates), each L date used at most once, nearest S date; ValueError if grids differ
  penetration_diff(l_db: np.ndarray, s_db: np.ndarray) -> np.ndarray   # l - s in dB, NaN propagates
  ```
  `build(..., s_track=...)` additionally writes `lsdiff/<l_date>.tif` (2 bands: HH, HV differences) and adds
  `"ls_pairs": [[l_date, s_date], ...]` to `summary.json` (empty list + reason when no S-band stack), and `pack`
  (Phase 2 Task 6) writes the S stack for the paired dates only as `packs/<aoi>/<pid>/s_stack_u8/<s_date>.tif`,
  served as layers `s_hh` / `s_hv` (same gray scales as `hh` / `hv`).
  Layer `lsdiff`: diverging, **[-10, +10] dB**, blue (S brighter) → white → orange (L brighter); legend explain:
  "L-band (24 cm) passes through leaves and S-band (9 cm) mostly bounces off them. Orange = something under the
  canopy (water, trunks, ground) that only L-band sees."

- [ ] **Step 1: Failing tests**
```python
import numpy as np, pytest
from orion.nisar.bands import same_pass_pairs, penetration_diff
from orion.nisar.stack import aoi_grid
from tests.nisar.helpers import fake_stack       # add: fake_stack(dates, sensor, grid=None) -> Stack
                                                 # (paths/maturity empty; grid defaults to aoi_grid(test_stack.BBOX))
from tests.nisar.test_reader import bbox_of
OTHER = aoi_grid(bbox_of(800000, 2800000, 802000, 2802000))

def test_pairs_only_same_pass():
    l = fake_stack(["2026-07-10", "2026-07-22", "2026-08-15"], "NISAR_L")
    s = fake_stack(["2026-07-10", "2026-07-24", "2026-08-16"], "NISAR_S")
    assert same_pass_pairs(l, s) == [(0, 0), (2, 2)]           # 07-22 vs 07-24 is 2 days -> excluded

def test_grids_must_match():
    with pytest.raises(ValueError, match="grid"):
        same_pass_pairs(fake_stack(["2026-07-10"], "NISAR_L"), fake_stack(["2026-07-10"], "NISAR_S", grid=OTHER))

def test_penetration_diff():
    d = penetration_diff(np.array([-6.0, np.nan], np.float32), np.array([-12.0, -10.0], np.float32))
    assert d[0] == 6.0 and np.isnan(d[1])
```
- [ ] **Step 2: Run → FAIL.** - [ ] **Step 3: Implement + build + style.** - [ ] **Step 4: Run → PASS (3).**
- [ ] **Step 5: Real run (P4):** ingest the Bhoonidhi S-band GCOVs for whichever of `kuttanad` / `nepal_gandak` has
  same-pass pairs, then `python -m orion nisar build <aoi> --track <T> --s-track <T>`; inspect `lsdiff` over flooded
  vegetation (Kuttanad coconut homesteads and polder bunds; Chitwan forest and the Narayani floodplain on Sep 28).
  Record the clearest example (place, date, mean L−S dB) for story chapter 8.
- [ ] **Step 6: Commit** — `git commit -m "nisar: N1 L-vs-S penetration difference"`

---

### Task 2: N2 — Dance Card (per-pixel moves + when)

**Files:**
- Create: `orion/nisar/moves.py`, `tests/nisar/test_moves.py`; Modify: `orion/nisar/build.py`, `orion/nisar/style.py`, `orion/nisar/api.py`

**Interfaces:**
- Produces:
  ```python
  MOVES = ("nodata", "steady", "pulse", "step", "cycle", "irregular")      # uint8 code = index
  best_split(cube: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]
      # cube (T,H,W) dB with NaN -> (k (H,W) int16 split index: segments [:k], [k:], each >= MIN_SEG valid;
      #   delta (H,W) = mean(after) - mean(before); resid (H,W) pooled within-segment std); k = -1 when impossible
  classify(hh: np.ndarray, hv: np.ndarray, dates: tuple[str, ...]) -> tuple[np.ndarray, np.ndarray]
      # -> (codes uint8 (H,W), when_doy float32 (H,W), NaN when no event date)
  classify_series(hh: list, hv: list, dates: list) -> tuple[str, str | None]   # one pixel -> (move name, ISO date)
  ```
  Decision order per pixel (first match wins; all thresholds from config at call time):
  1. valid dates < `MIN_OBS_MOVE` → **nodata**
  2. max(p95−p5 of HH, p95−p5 of HV) < `STEADY_AMP_DB` → **steady**
  3. `best_split` on HH and on HV, take the larger |delta|: |delta| ≥ `STEP_DB` and resid ≤ |delta| /
     `STEP_NOISE_RATIO` → **step**, when = `dates[k]`
  4. HV (3-point running median) peak index p with p ≥ `MIN_SEG` and ≤ T−1−`MIN_SEG`, and HV[p] − median(HV[:p]) ≥
     `CYCLE_DB` and HV[p] − median(HV[p+1:]) ≥ `CYCLE_DB` → **cycle** (crop growth then harvest), when = `dates[p]`
  5. HH extreme e (min or max, whichever departs more from median of first 3 and last 3 valid values) inside the
     interior, departure ≥ `PULSE_DB`, and |mean(first 3) − mean(last 3)| < `STEP_DB` → **pulse** (comes and goes,
     e.g. flood), when = `dates[e]`
  6. otherwise → **irregular**
  `best_split` is vectorised: cumulative sums of value and count along T give every split's segment means in
  O(T·H·W); compute residual std from cumulative sums of squares.
  Build writes `moves.tif` (uint8) and `moves_when.tif` (float32 day-of-year) for HH/HV of the stack, and adds
  `"moves_pct": {move: percent of valid pixels}` (excluding nodata) to `summary.json`; series API adds
  `"move"`, `"move_when"`. Layer `moves` categorical: steady `#8b949e`, pulse `#1f6feb`, step `#d73a49`,
  cycle `#2ea043`, irregular `#a371f7`; legend explains each move in one sentence.

- [ ] **Step 1: Failing tests**
```python
import numpy as np
from orion.nisar.moves import classify_series, classify, MOVES

D = [f"2026-{m:02d}-{d:02d}" for m, d in [(6,16),(6,28),(7,10),(7,22),(8,15),(8,27),(9,8),(9,20),(10,2),(10,14),(10,26),(11,7)]]
flat = [-10.0] * 12

def test_steady():
    assert classify_series([-10 + 0.3 * (i % 2) for i in range(12)], [-18.0] * 12, D)[0] == "steady"

def test_pulse_flood():
    hh = [-10, -10, -11, -22, -24, -23, -15, -11, -10, -10, -10, -10]
    assert classify_series(hh, [-18.0] * 12, D) == ("pulse", "2026-08-15")

def test_step_erosion_or_clearing():
    hh = [-8] * 6 + [-20] * 6
    assert classify_series(hh, [-16] * 6 + [-26] * 6, D) == ("step", "2026-09-08")    # first date of the new level

def test_cycle_crop():
    hv = [-24, -23, -20, -17, -14, -13, -14, -18, -22, -24, -24, -24]
    assert classify_series([-10.0] * 12, hv, D)[0] == "cycle"

def test_short_series_is_nodata():
    assert classify_series([-10.0] * 5, [-18.0] * 5, D[:5]) == ("nodata", None)

def test_change_date_uses_real_dates():
    dates = ["2026-06-16", "2026-06-28", "2026-07-10", "2026-08-27", "2026-09-08", "2026-09-20"]
    _, when = classify_series([-8, -8, -8, -20, -20, -20], [-16, -16, -16, -26, -26, -26], dates)
    assert when == "2026-08-27"

def test_vectorised_matches_series():
    hh = np.array([[-10, -10, -11, -22, -24, -23, -15, -11, -10, -10, -10, -10]], np.float32).T[:, :, None]
    codes, when = classify(hh, np.full_like(hh, -18), tuple(D))
    assert MOVES[codes[0, 0]] == "pulse" and when[0, 0] == 227
```
- [ ] **Step 2: Run → FAIL.** - [ ] **Step 3: Implement** (`classify_series` calls `classify` on a 1×1 cube — one
  code path). - [ ] **Step 4: Run → PASS (7).**
- [ ] **Step 5: Real run + sanity:** `python -m orion nisar build` for each AOI; check: Narayani/Gandak floodplain →
  mostly `pulse` (Sep 28 peak); Bhote Koshi valley floor (`nepal_rasuwa`) → `step` dated 2026-08-31; Central Valley
  fields → `cycle`; Tonle Sap flooded-forest ring → `pulse`; Kuttanad polders → `pulse`/`cycle` mix. Screenshot each.
- [ ] **Step 6: Commit** — `git commit -m "nisar: N2 Dance Card moves + change dates"`

---

### Task 3: N3 — Driver explainer with abstention

**Files:**
- Create: `orion/nisar/explain.py`, `tests/nisar/test_explain.py`; Modify: `orion/nisar/build.py` (events get
  `properties.explanation`), `orion/nisar/api.py` (series gets `explanation` for the largest |ΔHH| consecutive pair)

**Interfaces:**
- Produces:
  ```python
  @dataclass
  class Evidence:
      d_hh: float                 # dB, after - before
      d_hv: float
      worldcover: int | None      # ESA class code
      water_before: bool | None
      water_after: bool | None
      coh: float | None = None    # GUNW coherence of the pair, if any
      ls_diff: float | None = None  # L - S HH dB at the after date, if a same-pass pair exists
  @dataclass
  class Explanation:
      driver: str                 # e.g. "flooding", "water receding", "flooded vegetation", "biomass loss",
                                  #       "crop growth", "harvest", "surface disturbance", "uncertain"
      mechanism: str              # plain-language physics
      confidence: float           # 0..1
      because: list[str]          # formatted evidence used, e.g. "HH fell 9.1 dB"
      cant_tell: str              # what SAR alone cannot decide here
  explain(e: Evidence) -> Explanation
  evidence_for_event(feature: dict, products: dict) -> Evidence     # used by build
  ```
  Rule table (this is the spec; thresholds from config; a rule "fires" when all its conditions hold):

  | # | Conditions | driver | mechanism | base conf |
  |---|---|---|---|---|
  | 1 | `water_before is False and water_after is True` | flooding | "Smooth water reflects radar away, so the area turned dark." | 0.8 (+0.1 if d_hv ≤ −3) |
  | 2 | `water_before is True and water_after is False` | water receding | "Water left; rough land scatters radar back again." | 0.8 |
  | 3 | worldcover ∈ FV_CLASSES, d_hh ≥ FV_RISE_DB, d_hv < FV_RISE_DB, not rule 1/2 | flooded vegetation | "Water under plants creates a double bounce (water → stem → radar), brightening HH more than HV." | 0.6 (+0.2 if ls_diff ≥ LS_DIFF_DB) |
  | 4 | worldcover ∈ (10, 20, 95), d_hv ≤ −STEP_DB | biomass loss | "Less leaves and branches means less volume scattering, so HV dropped." | 0.6 |
  | 5 | worldcover == 40, d_hv ≥ CYCLE_DB | crop growth | "Growing crops add volume scattering, so HV rose." | 0.6 |
  | 6 | worldcover == 40, d_hv ≤ −CYCLE_DB | harvest | "Harvest removed the crop canopy, so HV fell." | 0.6 |
  | 7 | coh is not None, coh < COH_LOW, \|d_hh\| < 1.5 | surface disturbance | "The surface changed in a way that scrambled the radar phase but not the brightness (ploughing, soil moisture, small movement)." | 0.4 |

  Resolution: 0 rules → `uncertain`, cant_tell names the missing evidence. 1 rule → it. ≥ 2 rules with different
  drivers → `uncertain`, `cant_tell = f"Could be {a} or {b}: " + reason`. If rule 3 fires in cropland (40) with
  `ls_diff is None`, abstain with "Could be flooded paddy or crop growth: we'd need S-band, coherence or an optical
  image on this date." (`test_ambiguous_cropland_rise_abstains`). Every explanation's `cant_tell` is non-empty, e.g. rule 1:
  "Radar can't tell flood water from a filled reservoir or a wet paddy field without the land-use context."

- [ ] **Step 1: Failing tests**
```python
import pytest
from orion.nisar.explain import Evidence, explain

def E(**k):
    base = dict(d_hh=0.0, d_hv=0.0, worldcover=None, water_before=None, water_after=None)
    base.update(k); return Evidence(**base)

def test_new_open_water():
    x = explain(E(d_hh=-9.1, d_hv=-4.0, worldcover=30, water_before=False, water_after=True))
    assert x.driver == "flooding" and x.confidence == pytest.approx(0.9) and any("9.1" in b for b in x.because) and x.cant_tell

def test_flooded_vegetation_with_lsdiff_boosts_confidence():
    a = explain(E(d_hh=5.0, d_hv=1.0, worldcover=10, water_before=False, water_after=False))
    b = explain(E(d_hh=5.0, d_hv=1.0, worldcover=10, water_before=False, water_after=False, ls_diff=6.0))
    assert a.driver == b.driver == "flooded vegetation" and b.confidence > a.confidence

def test_ambiguous_cropland_rise_abstains():
    x = explain(E(d_hh=5.0, d_hv=1.0, worldcover=40, water_before=False, water_after=False))
    assert x.driver == "uncertain" and "flooded paddy or crop growth" in x.cant_tell

def test_conflict_abstains():
    x = explain(E(d_hh=-1.0, d_hv=-5.0, worldcover=10, coh=0.2))      # rule 4 (biomass loss) + rule 7 (disturbance)
    assert x.driver == "uncertain" and "Could be" in x.cant_tell

def test_biomass_loss():
    assert explain(E(d_hh=-1.0, d_hv=-5.0, worldcover=10)).driver == "biomass loss"

def test_no_rule_abstains_with_reason():
    x = explain(E(d_hh=0.5, d_hv=0.2, worldcover=50))
    assert x.driver == "uncertain" and x.cant_tell
```
- [ ] **Step 2: Run → FAIL.** - [ ] **Step 3: Implement** (rules as data: list of dicts with a predicate, driver,
  mechanism, conf function; `because` strings formatted with 1 decimal). - [ ] **Step 4: Run → PASS (6).**
- [ ] **Step 5: Science review (P3):** read 20 real event explanations from `events.geojson` next to Sentinel-2;
  log agree / disagree / should-abstain in `docs/research/decisions.md`; adjust thresholds only in config.
- [ ] **Step 6: Commit** — `git commit -m "nisar: N3 driver explainer with abstention"`

---

### Task 4: UI for N1–N3

**Files:**
- Modify: `web/nisar.js`, `web/index.html`, `web/style.css`, `orion/nisar/style.py` (layers registered in
  Tasks 1–2 already)

Requirements:
1. Layer group *Dances*: `moves` (+ legend with the 5 moves), `lsdiff` (only when `summary.ls_pairs` non-empty;
   otherwise disabled with tooltip "No same-pass S-band data for this area").
2. `events` drawn as a vector layer (GeoJSON source from `/events`), fill colour by `explanation.driver`,
   `uncertain` hatched grey. Click an event → panel: driver, mechanism, confidence bar, `because` list, and the
   "What radar can't tell us" box.
3. Clicking a pixel shows its move ("This spot did a **pulse** — peaked on 15 Aug") above the chart and the
   explanation panel for its largest change.
4. **Canopy Peeler — wavelength slider** (the face of N1), in a "Canopy Peeler" panel of the Dance tab:
   - A horizontal range input from **"S-band · 9 cm"** (left) to **"L-band · 24 cm"** (right), with a small inline-SVG
     diagram above it: waves stopping at the leaves (S) vs reaching trunks and water (L).
   - **Fade mode** (default): two MapLibre raster layers, `s_hh` at the paired S date and `hh` at the L date;
     `raster-opacity` of L = slider value t ∈ [0, 1], S = 1 − t. Between 0.1 and 0.9 a badge reads "blend — not a real
     wavelength"; on pointer release the value animates to 0 or 1 (nearest).
   - **Swipe mode**: reuses the Phase 3 swipe bar with S on the left and L on the right.
   - **"Show what only L-band sees"** toggle: overlays `lsdiff` (orange = L brighter) with its legend sentence.
   - The panel shows the pair's real dates and Δt ("same pass, 0 days apart").
   - Disabled state with the reason when `summary.ls_pairs` is empty (constraint above).
   - Clicking a pixel adds the S-band HH/HV series (dashed) to the chart for paired dates.

- [ ] **Step 1: Implement.**
- [ ] **Step 2: Manual check** each requirement on `nepal_gandak` / `nepal_rasuwa` (and `central_valley` for `cycle`);
  abstained events visibly differ; the wavelength slider fades, swipes, snaps, shows the blend badge, and shows the
  disabled reason on an AOI without S-band (e.g. `tonle_sap`). Keyboard: the range input works with arrow keys and has
  an accessible label.
- [ ] **Step 3: Commit** — `git commit -m "nisar: UI for moves, wavelength slider, driver explanations"`

---

### Task 5: N4 — Sonification ("listen to the dance")

**Files:**
- Create: `web/sonify.js` (ES module), `web/sonify.test.mjs`; Modify: `web/nisar.js` ("Play Earth's Melody"
  button under the chart)

**Interfaces:**
- Produces (button label **"Play Earth's Melody"**): `toNotes(series, {msPerDay = 40} = {}) -> [{t, freq, gain, click}]` (pure);
  `play(series, opts) -> Promise<void>` (Web Audio: one oscillator per note, `click` = short noise burst).
  Mapping: `t = (date - first_date) days * msPerDay`; HH dB [-30, 0] → freq 220–880 Hz (exponential:
  `220 * 4 ** ((hh + 30) / 30)`); HV dB [-35, -10] → gain 0.05–0.5 linear; `click = water[i] === 1`; null values
  are skipped (silence = gap in data, audible).

- [ ] **Step 1: Failing test** (`node --test web/sonify.test.mjs`):
```js
import { test } from "node:test";
import assert from "node:assert/strict";
import { toNotes } from "./sonify.js";

test("maps real time, pitch, gain, water clicks, skips nulls", () => {
  const n = toNotes({ dates: ["2026-07-10", "2026-07-22", "2026-08-15"], hh: [-30, null, 0],
                      hv: [-35, -20, -10], water: [0, null, 1] });
  assert.equal(n.length, 2);
  assert.deepEqual(n.map((x) => x.t), [0, 36 * 40]);
  assert.equal(Math.round(n[0].freq), 220); assert.equal(Math.round(n[1].freq), 880);
  assert.equal(n[0].click, false); assert.equal(n[1].click, true);
});
```
- [ ] **Step 2: Run → FAIL.** - [ ] **Step 3: Implement.** - [ ] **Step 4: Run → PASS.**
- [ ] **Step 5: Manual check:** Listen on a flood-pulse pixel (pitch dives + clicks mid-season) vs a steady urban
  pixel (flat tone). Button has an accessible label; nothing auto-plays.
- [ ] **Step 6: Commit** — `git commit -m "nisar: N4 sonification"`

---

### Task 6 (stretch): C → S → L wavelength ladder

Only after Tasks 1–5 work and only if the gate kept it. Adds a third, clearly labelled step from Sentinel-1 C-band.

**Files:**
- Modify: `orion/nisar/bands.py`, `orion/nisar/build.py`, `orion/nisar/pack.py`, `orion/nisar/style.py`, `web/nisar.js`
- Test: `tests/nisar/test_bands.py`

**Interfaces:**
- Consumes: `fetch_rtc_s1` (Phase 1 Task 7) → `context/c_<YYYYMMDD>.tif` (`vh`, γ0 linear → dB on the AOI grid).
- Produces: `nearest_c(l_dates: list[str], c_dates: list[str], max_days: int = 6) -> list[tuple[int, int, int]]`
  (L index, C index, |Δt| days); `summary["lc_pairs"] = [[l_date, c_date, dt], ...]`; layer `c_vh` (gray
  **[-32, -12] dB**, same scale as `hv`). The slider gains a third stop: **C · 5.6 cm (Sentinel-1)** — **S · 9 cm** —
  **L · 24 cm**, and switches all three to the cross-pol layers (`c_vh`, `s_hv`, `hv`) while the ladder is active.
  Works for AOIs without S-band too (C ↔ L only), e.g. `tonle_sap`, `central_valley`.

- [ ] **Step 1: Failing test** `test_nearest_c_respects_max_days`: L dates `["2026-09-28", "2026-10-22"]`, C dates
  `["2026-09-25", "2026-10-30"]` → `[(0, 0, 3)]` (Oct 30 is 8 days away → dropped).
- [ ] **Step 2: Run → FAIL.** - [ ] **Step 3: Implement.** - [ ] **Step 4: Run → PASS.**
- [ ] **Step 5: Manual check:** the C stop always shows "Sentinel-1 · different satellite · <date> (Δ n days)".
- [ ] **Step 6: Commit** — `git commit -m "nisar: C-S-L wavelength ladder (stretch)"`

## Phase exit check

Fast suite + `node --test web/` green; every packed AOI shows moves, events with drivers (some abstaining), and — if
S-band arrived — the wavelength slider (fade, swipe, difference) on at least one AOI; otherwise its disabled reason.
