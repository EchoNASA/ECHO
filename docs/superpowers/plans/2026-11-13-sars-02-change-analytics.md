# Dancing with the SARs — Phase 2: Change Analytics Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** From one AOI/track stack of γ0-dB COGs, precompute the stable-pipeline products: per-date open-water and
flooded-vegetation masks, water frequency, date-to-date dB change maps, season statistics, change events (polygons)
and a `summary.json` with areas per date — everything the app and the story need, with no NASA calls at runtime.

**Architecture:** `orion/nisar/stackio.py` loads a `Stack` (one sensor + one track, ordered real dates) and reads bands or a
pixel series. Pure array functions live in `orion/nisar/water.py` and `orion/nisar/change.py`. `orion/nisar/build.py` orchestrates and
writes `data/nisar/<aoi>/products/<track>/…`. All thresholds come from `orion/nisar/config.py`.

**Tech Stack:** numpy, scikit-image (`threshold_otsu`), rasterio (+`rasterio.features.shapes`), pyproj, ORION
`change.gate.components`.

**Spec:** roadmap; `docs/challenge.md` R3 (track ≥ 1 change), R5 (polarizations), R12 (findings numbers); `plan.md` §4 (product).

## Global Constraints

See roadmap. Phase-specific:
- A `Stack` holds exactly one `(sensor, track)`; BETA dates excluded unless `include_beta=True` (then flagged).
- Products are written on the stack's `Grid`; categorical rasters are `uint8` with **255 = nodata**.
- Areas: `km2 = count * RES_M**2 / 1e6`.
- New thresholds (all in `orion/nisar/config.py`, *[R-decision]* = set by research gate, these are starting values):
  `WATER_THR_BOUNDS = (-26.0, -15.0)` (Otsu result clipped to this HH dB range), `WATER_THR_DEFAULT = -20.0`
  (used when < `MIN_WATER_SAMPLE = 500` valid px), `FV_RISE_DB = 3.0` *[R]*, `FV_CLASSES = (10, 20, 30, 40, 90, 95)`
  (WorldCover trees, shrub, grass, cropland, herbaceous wetland, mangroves), `CHANGE_DB = 3.0` *[R]*,
  `MIN_OBS = 3`, `MIN_EVENT_PX = 25` (1 ha at 20 m), `COH_LOW = 0.3` *[R]*, `BLOCK_PX = 2048`, per-AOI `dry_ref: tuple[str, ...]` dates
  (set per AOI in Phase 1 Task 1, e.g. `nepal_gandak` `("2026-10-22",)` *[R]*).

## Review Focus (this phase)

1. Mixed tracks in one AOI without `--track` → `ValueError` naming the tracks. Test: Task 1 `test_stack_refuses_mixed_tracks`.
2. NaN pixels are never water / change. Tests: Task 2 `test_nodata_never_water`, Task 3 `test_nodata_never_changes`.
3. A unimodal scene (no water at all) must not invent water via Otsu. Test: Task 2 `test_no_water_scene_uses_bounds`.
4. Single date → `reason`, not a crash. Test: Task 5 `test_build_single_date_reason`.
5. Missing WorldCover → flooded vegetation skipped with a reason, rest of the build completes. Test: Task 5
   `test_build_without_worldcover`.
6. `exclude_dates` (e.g. the striped Gandak Sep 16 granule) never enter a stack. Test: Task 1 `test_exclude_dates_dropped`.
7. A single-pol (HH-only) date never yields an HV change for its pairs; the pair is flagged `mode_change`. Test: Task 5
   `test_build_skips_missing_pol_and_flags_mode_change`.
8. Large AOIs (Tonle Sap ≈ 27 Mpx) are processed in row blocks with identical results. Test: Task 5
   `test_blockwise_equals_whole`.
9. After `pack` + `prune`, only `packs/<aoi>/` + `summary.json` remain, the NISAR app can still serve the AOI, and
   disk usage dropped. Test: Task 6 `test_pack_then_prune_keeps_servable_pack`.

## File Structure

```
orion/nisar/stackio.py   Stack, load_stack(), read_band(), pixel_series(), reference()
orion/nisar/water.py     water_threshold(), water_mask(), flooded_veg(), water_frequency()
orion/nisar/change.py    db_change(), change_class(), season_stats(), events()
orion/nisar/build.py     BuildResult, build()   (block-wise)
orion/nisar/pack.py      to_u8(), pack(), prune()   (display pack + 20 GB lifecycle)
orion/nisar/config.py    + thresholds listed above
orion/nisar/cli.py  + `build` subcommand
tests/nisar/helpers.py   + make_stack()
tests/nisar/test_stackio.py test_water.py test_change.py test_build.py test_pack.py
```

---

### Task 1: Stack loading and pixel series

**Files:**
- Create: `orion/nisar/stackio.py`, `tests/nisar/test_stackio.py`
- Modify: `tests/nisar/helpers.py` (add `make_stack`)

**Interfaces:**
- Consumes: `list_scenes(conn, aoi, sensor, track)` (Phase 1 Task 4), `aoi_grid`, `Grid` (Phase 1 Task 3),
  `orion.nisar.config.aoi`.
- Produces:
  ```python
  @dataclass(frozen=True)
  class Stack:
      aoi: str
      sensor: str
      track: str
      dates: tuple[str, ...]      # "YYYY-MM-DD", ascending, unique
      paths: tuple[Path, ...]     # stack COG per date
      maturity: tuple[str, ...]
      modes: tuple[str, ...]      # per date, e.g. "4005_DHDH" (from nisar_scenes.mode)
      grid: Grid
  load_stack(conn, aoi: str, sensor: str = "NISAR_L", track: str | None = None, include_beta: bool = False) -> Stack
      # drops dates listed in AOIS[aoi]["exclude_dates"]
      # track None + >1 tracks present -> ValueError(f"{aoi}: several tracks {sorted(ts)}; choose one with --track")
      # duplicate date -> keep highest maturity
  read_band(stack, band: str) -> np.ndarray          # (T, H, W) float32, band "hh" | "hv"
  pixel_series(stack, lon: float, lat: float) -> dict | None
      # {"dates": [...], "hh": [float | None], "hv": [...], "maturity": [...]}; None if outside the grid
  reference(stack, band: str, dates: tuple[str, ...]) -> np.ndarray   # nanmedian over those dates; KeyError if a date is absent
  ```
- Test helper: `make_stack(tmp_path, monkeypatch, cubes: dict[str, tuple[np.ndarray, np.ndarray]], track="040A_015",
  sensor="NISAR_L", aoi="test", shape=(60, 80), conn=None) -> tuple[sqlite3.Connection, Stack]` (pass `conn` to add
  another track to the same DB; then it returns `(conn, None)` if `load_stack` would raise) — registers AOI `test` (bbox
  covering a 20 m UTM 32646 grid of `shape`), builds in-memory `Granule`s from HH/HV **dB** arrays
  (`linear = 10**(db/10)`; an `hv` of `None` writes an HH-only, single-pol date with mode `"2000_SHSH"`, others
  `"4005_DHDH"`), registers AOI `test` with `exclude_dates=[]`, `dry_ref=()`, `display_res_m=20`, sets `config.NISAR_DATA = tmp_path` (monkeypatch) and writes COGs to
  `tmp_path/<aoi>/stack/` via `write_date` + `register`, returns `load_stack(...)`. Use `SPECKLE_PX=1` via
  `monkeypatch.setattr(config, "SPECKLE_PX", 1)` so test values are exact.

- [ ] **Step 1: Failing tests** — `tests/nisar/test_stackio.py`
```python
import numpy as np, pytest
from orion.nisar.stackio import load_stack, read_band, pixel_series, reference
from tests.nisar.helpers import make_stack

def flat(v, shape=(60, 80)):
    return np.full(shape, v, np.float32)

def test_load_orders_dates_and_reads(tmp_path, monkeypatch):
    conn, st = make_stack(tmp_path, monkeypatch, {"2026-08-15": (flat(-8), flat(-14)),
                                                   "2026-07-10": (flat(-10), flat(-16))})
    assert st.dates == ("2026-07-10", "2026-08-15")
    hh = read_band(st, "hh")
    assert hh.shape[0] == 2 and np.allclose(np.nanmedian(hh[0]), -10, atol=0.05)

def test_stack_refuses_mixed_tracks(tmp_path, monkeypatch):
    conn, _ = make_stack(tmp_path, monkeypatch, {"2026-07-10": (flat(-10), flat(-16))})
    make_stack(tmp_path, monkeypatch, {"2026-07-19": (flat(-10), flat(-16))}, track="163D_075", conn=conn)
    with pytest.raises(ValueError, match="163D_075"):
        load_stack(conn, "test")

def test_pixel_series_and_outside(tmp_path, monkeypatch):
    conn, st = make_stack(tmp_path, monkeypatch, {"2026-07-10": (flat(-10), flat(-16))})
    from pyproj import Transformer
    g = st.grid
    x, y = g.transform * (g.width / 2, g.height / 2)
    lon, lat = Transformer.from_crs(g.crs, 4326, always_xy=True).transform(x, y)
    s = pixel_series(st, lon, lat)
    assert s["dates"] == ["2026-07-10"] and abs(s["hh"][0] + 10) < 0.05
    assert pixel_series(st, 0.0, 0.0) is None

def test_exclude_dates_dropped(tmp_path, monkeypatch):
    from orion.nisar import config
    conn, _ = make_stack(tmp_path, monkeypatch, {"2026-09-16": (flat(-10), flat(-16)), "2026-09-28": (flat(-12), flat(-18))})
    monkeypatch.setitem(config.AOIS["test"], "exclude_dates", ["2026-09-16"])
    assert load_stack(conn, "test").dates == ("2026-09-28",)

def test_reference_missing_date(tmp_path, monkeypatch):
    conn, st = make_stack(tmp_path, monkeypatch, {"2026-07-10": (flat(-10), flat(-16))})
    with pytest.raises(KeyError, match="2026-11-07"):
        reference(st, "hh", ("2026-11-07",))
```
- [ ] **Step 2: Run → FAIL.** - [ ] **Step 3: Implement.** - [ ] **Step 4: Run → PASS (5).**
- [ ] **Step 5: Commit** — `git commit -m "nisar: Stack loading, band read, pixel series"`

---

### Task 2: Open water, flooded vegetation, water frequency

**Files:**
- Create: `orion/nisar/water.py`, `tests/nisar/test_water.py`; Modify: `orion/nisar/config.py`

**Interfaces:**
- Produces:
  ```python
  water_threshold(hh_db: np.ndarray) -> float
      # Otsu over finite values; clip to WATER_THR_BOUNDS; WATER_THR_DEFAULT if < MIN_WATER_SAMPLE finite px
      # or if the Otsu split leaves < 1 % of finite px on the low side (unimodal scene)
  water_mask(hh_db: np.ndarray, thr: float) -> np.ndarray          # uint8: 1 water, 0 land, 255 nodata
  flooded_veg(hh_db: np.ndarray, hh_ref_db: np.ndarray, worldcover: np.ndarray) -> np.ndarray
      # uint8: 1 where hh - hh_ref >= FV_RISE_DB and worldcover in FV_CLASSES and not open water; 0 else; 255 nodata
  exposed_population(mask: np.ndarray, persons: np.ndarray) -> float
      # sum of persons (persons per pixel, Phase 1 Task 7) where mask == 1; 255/NaN excluded; 0.0 if nothing flooded
  water_frequency(masks: np.ndarray) -> tuple[np.ndarray, np.ndarray]
      # masks (T,H,W) uint8 -> (freq float32 = water/valid, NaN where valid < MIN_OBS; n_valid uint16)
  ```

- [ ] **Step 1: Failing tests**
```python
import numpy as np
from orion.nisar.water import water_threshold, water_mask, flooded_veg, water_frequency
from orion.nisar import config

def bimodal():
    a = np.full((100, 100), -8.0, np.float32); a[:, :40] = -24.0
    return a + np.random.default_rng(0).normal(0, 0.8, a.shape).astype(np.float32)

def test_threshold_between_modes():
    assert -22 < water_threshold(bimodal()) < -10

def test_no_water_scene_uses_bounds():
    land = np.random.default_rng(1).normal(-8, 1, (100, 100)).astype(np.float32)
    t = water_threshold(land)
    assert t <= config.WATER_THR_BOUNDS[1] and (water_mask(land, t) == 1).mean() < 0.01

def test_nodata_never_water():
    a = bimodal(); a[0:10] = np.nan
    m = water_mask(a, water_threshold(a))
    assert (m[0:10] == 255).all() and set(np.unique(m[10:])) <= {0, 1}

def test_flooded_veg_only_in_vegetation_classes():
    ref = np.full((2, 3), -10, np.float32); now = ref + 4
    wc = np.array([[10, 40, 50], [80, 90, 95]], np.uint8)          # 50 built-up, 80 water excluded
    fv = flooded_veg(now, ref, wc)
    assert fv.tolist() == [[1, 1, 0], [0, 1, 1]]

def test_exposed_population():
    from orion.nisar.water import exposed_population
    m = np.array([[1, 0], [255, 1]], np.uint8)
    p = np.array([[4.0, 4.0], [4.0, np.nan]], np.float32)
    assert exposed_population(m, p) == 4.0

def test_frequency_min_obs():
    m = np.array([[[1]], [[0]], [[1]], [[255]]], np.uint8)
    f, n = water_frequency(m)
    assert n[0, 0] == 3 and np.isclose(f[0, 0], 2 / 3)
    f2, _ = water_frequency(m[:2])
    assert np.isnan(f2[0, 0])
```
- [ ] **Step 2: Run → FAIL.** - [ ] **Step 3: Implement + add constants.** - [ ] **Step 4: Run → PASS (6).**
- [ ] **Step 5: Commit** — `git commit -m "nisar: water, flooded vegetation, frequency"`

---

### Task 3: dB change, season statistics

**Files:**
- Create: `orion/nisar/change.py`, `tests/nisar/test_change.py`

**Interfaces:**
- Produces:
  ```python
  db_change(before: np.ndarray, after: np.ndarray) -> np.ndarray    # after - before (dB), NaN propagates
  change_class(diff: np.ndarray, thr: float | None = None) -> np.ndarray
      # uint8: 1 increase (>= thr), 2 decrease (<= -thr), 0 none, 255 nodata; thr default CHANGE_DB read at call time
  season_stats(cube: np.ndarray, dates: tuple[str, ...]) -> dict[str, np.ndarray]
      # keys "min","max","mean","std","amp"(p95-p5),"doy_max","doy_min" (day-of-year of the extreme date);
      # all float32, NaN where < MIN_OBS finite values
  ```

- [ ] **Step 1: Failing tests**
```python
import numpy as np
from orion.nisar.change import db_change, change_class, season_stats

def test_change_class_and_threshold():
    d = db_change(np.array([-10, -10, -10, -10], np.float32), np.array([-6, -14, -11, np.nan], np.float32))
    assert change_class(d, 3.0).tolist() == [1, 2, 0, 255]

def test_nodata_never_changes():
    a = np.full((5, 5), -10, np.float32); b = a + 6; b[2, 2] = np.nan
    c = change_class(db_change(a, b))
    assert c[2, 2] == 255 and (np.delete(c.ravel(), 12) == 1).all()

def test_season_stats_doy_and_min_obs():
    dates = ("2026-07-10", "2026-08-15", "2026-09-08")
    cube = np.array([[[-10.0]], [[-4.0]], [[-9.0]]], np.float32)
    s = season_stats(cube, dates)
    assert s["max"][0, 0] == -4 and s["doy_max"][0, 0] == 227      # 2026-08-15
    s2 = season_stats(cube[:2], dates[:2])
    assert np.isnan(s2["mean"][0, 0])
```
- [ ] **Step 2: Run → FAIL.** - [ ] **Step 3: Implement.** - [ ] **Step 4: Run → PASS (3).**
- [ ] **Step 5: Commit** — `git commit -m "nisar: dB change classes and season stats"`

---

### Task 4: Change events (polygons)

**Files:**
- Modify: `orion/nisar/change.py`, `tests/nisar/test_change.py`

**Interfaces:**
- Consumes: `orion.change.gate.components(mask, min_px) -> (labels, regionprops)`; `Grid`.
- Produces:
  `events(cls: np.ndarray, d_hh: np.ndarray, d_hv: np.ndarray, grid: Grid, date_a: str, date_b: str,
  worldcover: np.ndarray | None = None, min_px: int | None = None) -> list[dict]` — GeoJSON Features in **EPSG:4326**,
  one per connected component (8-connectivity) of `cls == 1` and of `cls == 2` with ≥ `MIN_EVENT_PX` pixels;
  properties: `id` (f"{date_b}-{n}"), `date_a`, `date_b`, `direction` ("increase"|"decrease"), `area_km2` (3 dp),
  `d_hh`, `d_hv` (mean dB, 2 dp), `worldcover` (majority class or `None`), `cx`, `cy` (centroid lon/lat).

- [ ] **Step 1: Failing test** `test_events_polygons_area_and_props`: a 10×10 block of class 1 and a 3×3 block
  (below 25 px) in a 40×40 array on a test `Grid` → exactly 1 feature, `area_km2 == 0.04`, `direction == "increase"`,
  polygon coordinates within the grid's lon/lat bounds, `d_hh` equals the block mean.
- [ ] **Step 2: Run → FAIL.** - [ ] **Step 3: Implement** (`rasterio.features.shapes` on the component label mask with
  `grid.transform`, then `pyproj.Transformer` to 4326). - [ ] **Step 4: Run → PASS.**
- [ ] **Step 5: Commit** — `git commit -m "nisar: change events as GeoJSON"`

---

### Task 5: `build` — precompute products and summary

**Files:**
- Create: `orion/nisar/build.py`, `tests/nisar/test_build.py`; Modify: `orion/nisar/cli.py`

**Interfaces:**
- Consumes: everything above; `out_root/<aoi>/context/worldcover.tif` (Phase 1 Task 7). `out_root` defaults to
  `config.data_root()` and must be the directory whose `<aoi>/stack/` holds the stack COGs (summary paths are relative to
  `out_root/<aoi>/`).
- Produces: `build(conn, aoi: str, sensor: str = "NISAR_L", track: str | None = None, out_root: Path | None = None,
  block_px: int | None = None) -> BuildResult`. Processing runs over row blocks of `block_px` rows
  (default `config.BLOCK_PX = 2048`, all columns): per-pixel products are computed block by block and written with
  windowed writes; whole-AOI quantities (one Otsu threshold per date, areas, events) are computed from a first pass
  that reads HH at 1/4 resolution for the threshold and accumulates counts per block. Before writing, the build calls
  `ensure_room(estimated_bytes)` (Phase 1 Task 4a).
  Polarization guard: for each consecutive pair, a polarization is used only if present on both dates (HV absent on
  single-pol dates); `summary["changes"][i]["mode_change"] = modes[a] != modes[b]` and
  `summary["changes"][i]["pols"]` lists what was compared.
  Exposure: if `<aoi>/context/population.tif` exists, `summary["exposed_pop"][i] = exposed_population(water ∪ fv,
  persons)` per date and `pop_source = POP_SOURCE`; otherwise `exposed_pop` is null and the reason gains
  "no population layer".
  ```python
  @dataclass
  class BuildResult:
      out_dir: Path                 # data/nisar/<aoi>/products/<sensor>_<track>/
      reason: str | None            # human-readable when something could not be produced
      summary: dict
  ```
  Writes under `out_dir`:
  - `water/<date>.tif` (uint8), `fv/<date>.tif` (uint8; only if WorldCover present and `dry_ref` dates present)
  - for each consecutive date pair: `change/<date_b>_cls.tif` (uint8 classes on HH) and `change/<date_b>_dhh.tif`,
    `change/<date_b>_dhv.tif` (float32 dB differences)
  - `freq.tif` (float32), `stats_hh.tif` / `stats_hv.tif` (7 bands, order of `season_stats` keys, descriptions set)
  - `events.geojson` (FeatureCollection of all pairs' events)
  - `summary.json`:
    ```json
    {"aoi": "...", "sensor": "...", "track": "...", "grid": {"crs": "...", "transform": [6 floats], "width": 0, "height": 0},
     "dates": [...], "maturity": [...], "modes": [...], "stack": ["relative/path.tif", ...], "gaps": [["2026-07-27","2026-08-10","NISAR mission data outage"]],
     "water_thr_db": [...], "water_km2": [...], "fv_km2": [... or null],
     "exposed_pop": [persons inside water ∪ flooded-vegetation per date, or null], "pop_source": "..." | null,
     "changes": [{"date_a","date_b","inc_km2","dec_km2","pols","mode_change"}],
     "thresholds": {"CHANGE_DB": 3.0, "FV_RISE_DB": 3.0, "...": "..."}, "reason": null, "built_at": "ISO"}
    ```
    All paths in `summary.json` are relative to `data/nisar/<aoi>/` so the deploy copy works anywhere.
  CLI: `build <aoi> [--track T] [--sensor NISAR_L|NISAR_S] [--include-beta]` prints the summary's `water_km2` per
  date and `reason` if any.

- [ ] **Step 1: Failing tests** — `tests/nisar/test_build.py`
```python
import json, numpy as np
from orion.nisar.build import build
from tests.nisar.helpers import make_stack

def scene(water_cols):
    hh = np.full((60, 80), -8.0, np.float32); hh[:, :water_cols] = -24.0
    return hh, np.full((60, 80), -15.0, np.float32)

def test_build_end_to_end(tmp_path, monkeypatch):
    conn, st = make_stack(tmp_path, monkeypatch, {"2026-07-10": scene(10), "2026-08-15": scene(40),
                                                   "2026-09-08": scene(20)})
    r = build(conn, "test", out_root=tmp_path)
    s = json.loads((r.out_dir / "summary.json").read_text())
    assert s["dates"] == list(st.dates) and r.reason is not None          # no WorldCover in this test -> reason
    w = s["water_km2"]
    assert w[1] > w[2] > w[0] > 0                                         # flood pulse peaks on 08-15
    assert len(s["changes"]) == 2 and s["changes"][0]["dec_km2"] > 0      # water appearing = HH decrease
    assert (r.out_dir / "events.geojson").exists() and (r.out_dir / "freq.tif").exists()
    assert s["exposed_pop"] is None and "no population layer" in r.reason

def test_build_single_date_reason(tmp_path, monkeypatch):
    conn, _ = make_stack(tmp_path, monkeypatch, {"2026-07-10": scene(10)})
    r = build(conn, "test", out_root=tmp_path)
    assert "need at least 2 dates" in r.reason and (r.out_dir / "water").exists()

def test_build_without_worldcover(tmp_path, monkeypatch):
    conn, _ = make_stack(tmp_path, monkeypatch, {"2026-07-10": scene(10), "2026-08-15": scene(40)})
    r = build(conn, "test", out_root=tmp_path)
    assert "WorldCover" in r.reason and json.loads((r.out_dir / "summary.json").read_text())["fv_km2"] is None

def test_build_skips_missing_pol_and_flags_mode_change(tmp_path, monkeypatch):
    hh, hv = scene(10)
    conn, _ = make_stack(tmp_path, monkeypatch, {"2026-09-04": (hh, hv), "2026-09-16": (hh - 1, None), "2026-09-28": (hh, hv)})
    r = build(conn, "test", out_root=tmp_path)
    c = json.loads((r.out_dir / "summary.json").read_text())["changes"]
    assert c[0]["pols"] == ["hh"] and c[0]["mode_change"] is True
    assert not (r.out_dir / "change" / "2026-09-16_dhv.tif").exists()

def test_blockwise_equals_whole(tmp_path, monkeypatch):
    conn, _ = make_stack(tmp_path, monkeypatch, {"2026-07-10": scene(10), "2026-08-15": scene(40)})
    a = build(conn, "test", out_root=tmp_path / "a", block_px=16).summary
    b = build(conn, "test", out_root=tmp_path / "b", block_px=4096).summary
    assert a["water_km2"] == b["water_km2"] and a["changes"] == b["changes"]
```
(For `out_root` other than the stack's root, `build` reads the stack via `Stack.paths` and writes products under
`out_root/<aoi>/products/…`; summary stack paths stay relative to the stack's AOI dir.)
- [ ] **Step 2: Run → FAIL.** - [ ] **Step 3: Implement** (one water threshold per date, recorded; reasons are
  joined with "; "). - [ ] **Step 4: Run → PASS (5).**
- [ ] **Step 5: Real run on the build machine (P1, by H8):** `uv run python -m orion nisar build nepal_gandak --track 149D_075`;
  sanity-check: peak `water_km2` on **2026-09-28**, back down by 2026-10-22; open `water/2026-09-28.tif` next to
  `context/s2_*.tif` and OPERA DSWx in QGIS. Record the numbers in `docs/research/decisions.md`.
- [ ] **Step 6: Commit** — `git commit -m "nisar: block-wise build products + summary"`

---

### Task 6: Display pack + prune (keeps the build machine under 20 GB)

**Files:**
- Create: `orion/nisar/pack.py`, `tests/nisar/test_pack.py`; Modify: `orion/nisar/cli.py`

**Interfaces:**
- Consumes: `BuildResult.out_dir`, `summary.json`, `AOIS[aoi]["display_res_m"]`, `ensure_room`, `usage`.
- Produces:
  ```python
  to_u8(db: np.ndarray) -> np.ndarray      # round((clip(db, -35, 10) + 35) / 45 * 254) + 1 ; NaN -> 0  (uint8)
  from_u8(u: np.ndarray) -> np.ndarray     # inverse for the API (0 -> NaN); |from_u8(to_u8(x)) - x| <= 0.09 dB
  pack(aoi: str, pid: str, root: Path | None = None) -> Path
      # writes root/packs/<aoi>/<pid>/: stack_u8/<date>.tif (2-band uint8), water/, fv/, change/*_cls.tif (uint8 as is),
      # change/*_dhh.tif -> uint8 via to_u8 on (d + 25) [range -25..+20 dB], freq_u8.tif (0..250 = 0..1, 255 nodata),
      # moves.tif + moves_when.tif + lsdiff/ (Phase 4, if present), events.geojson, summary.json (paths rewritten to the pack, "pack": {"res_m",
      # "encoding": "u8_db_-35_10"}); resampled to display_res_m with average (continuous) / mode (categorical);
      # context/ (s2, worldcover, dswx, population, reality.json, c_* RTC-S1 if present) copied at display_res_m; docs/story/story.json copied to packs/story.json.
      # Calls ensure_room(estimated pack bytes) first. Returns the pack dir.
  prune(aoi: str, root: Path | None = None) -> int
      # deletes root/<aoi>/stack/ and root/<aoi>/products/ ONLY if packs/<aoi>/ exists and holds a summary.json for
      # every product dir; returns bytes freed; ledger action "nisar_prune" listing granule_ids for rebuild.
  ```
  CLI: `nisar pack <aoi>`, `nisar prune <aoi>`, and `nisar run <aoi>` = fetch → build (each track) → [validate →
  findings, once Phase 5 Tasks 1–2 exist] → pack → prune, printing `nisar du` after each step. `pack` also copies
  `validation.json` / `findings.json` when present.

- [ ] **Step 1: Failing tests** — `tests/nisar/test_pack.py`
```python
import json, numpy as np
from orion.nisar.pack import to_u8, from_u8, pack, prune
from orion.nisar.build import build
from orion.nisar.budget import usage
from tests.nisar.helpers import make_stack
from tests.nisar.test_build import scene

def test_u8_roundtrip_and_nodata():
    x = np.array([-35.0, -20.0, 10.0, np.nan], np.float32)
    u = to_u8(x)
    assert u[3] == 0 and u.min() >= 0 and np.nanmax(np.abs(from_u8(u)[:3] - x[:3])) <= 0.09

def test_pack_then_prune_keeps_servable_pack(tmp_path, monkeypatch):
    conn, st = make_stack(tmp_path, monkeypatch, {"2026-07-10": scene(10), "2026-08-15": scene(40)})
    r = build(conn, "test", out_root=tmp_path)
    before = usage(tmp_path)
    d = pack("test", r.out_dir.name, tmp_path)
    assert json.loads((d / "summary.json").read_text())["pack"]["encoding"] == "u8_db_-35_10"
    freed = prune("test", tmp_path)
    assert freed > 0 and usage(tmp_path) < before
    assert not (tmp_path / "test" / "stack").exists() and (d / "stack_u8").exists()

def test_prune_refuses_without_pack(tmp_path, monkeypatch):
    conn, st = make_stack(tmp_path, monkeypatch, {"2026-07-10": scene(10)})
    build(conn, "test", out_root=tmp_path)
    import pytest
    with pytest.raises(FileNotFoundError, match="pack"):
        prune("test", tmp_path)
```
- [ ] **Step 2: Run → FAIL.** - [ ] **Step 3: Implement.** - [ ] **Step 4: Run → PASS (3).**
- [ ] **Step 5: Real run on the build machine:** `python -m orion nisar run nepal_gandak`, then `tonle_sap`, `nepal_rasuwa`,
  `central_valley`, `kuttanad` (roadmap order). After each AOI `nisar du` must show < 20 GB and `packs/` growing by
  ≈ 0.2–0.6 GB. rsync `data/nisar/packs/` to the laptops (D5).
- [ ] **Step 6: Commit** — `git commit -m "nisar: display pack + prune lifecycle"`

## Phase exit check

`uv run pytest tests/nisar -m "not slow" -q` green; `data/nisar/packs/nepal_gandak/NISAR_L_149D_075/summary.json`
exists with ≥ 8 dates and non-null `water_km2`; `python -m orion nisar du` < 20 GB.
