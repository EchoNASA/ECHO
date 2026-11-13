# Dancing with the SARs — Phase 1: Foundation & NISAR Ingestion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** For a configured AOI, find NISAR GCOV granules on one track, read only the AOI window from each (L or S
band), and write one despeckled γ0-dB COG per date on a common 20 m grid, registered in SQLite + ledger; plus GUNW
coherence and context layers (WorldCover, Sentinel-2 RGB, OPERA DSWx-S1) on the same grid.

**Architecture:** Roadmap §Architecture. `orion/nisar/reader.py` turns an HDF5 granule (local path or remote file object)
into a `Granule` (window arrays + metadata). `orion/nisar/stack.py` warps a `Granule` onto the AOI `Grid` and writes a COG.
`orion/nisar/registry.py` records it in ORION's `scenes` table plus the new `nisar_scenes` table (added to
`orion/db.py SCHEMA`) and ORION's ledger. `orion/nisar/budget.py` guards the 20 GB disk ceiling before every write.
`orion/nisar/fetch.py` and `orion/nisar/context.py` are the only network modules. The CLI is a `nisar` subcommand
group registered in ORION's `orion/__main__.py`.

**Tech Stack:** h5py, numpy, rasterio (reproject, COG via GDAL), asf_search, earthaccess (+fsspec), ORION `db`,
`ledger`, `ingest.sar.despeckle/to_db`, `ingest.tiler.utm_epsg`, `ingest.earthsearch.search`.

**Spec:** roadmap Global Constraints + Review Focus; `plan.md` §1 (data facts), §2 (study areas); `docs/challenge.md` R1, R2,
R5, R6.

## Global Constraints

See roadmap. Phase-specific:
- Never read a full GCOV raster: slice `HHHH`/`HVHV` with the AOI row/column window computed from
  `xCoordinates`/`yCoordinates`.
- Remote reads use fsspec `cache_type="blockcache"`, `block_size=8*1024*1024`; h5py opened with
  `page_buf_size=16*1024*1024`, `rdcc_nbytes=4*1024*1024` (NISAR user guide / MAAP tutorial values).
- COG naming: `data/nisar/<aoi>/stack/<sensor>_<track>_<YYYYMMDD>.tif`, bands in order `hh, hv` (band descriptions
  set), NaN nodata, float32.

## Review Focus (this phase)

1. AOI that misses the granule → `None`, no file. Test: Task 3 `test_aoi_outside_granule_returns_none`.
2. Masked/fill pixels (GCOV `mask` invalid values, power ≤ 0, NaN) → NaN in the COG. Test: Task 2
   `test_mask_and_nonpositive_become_nan`.
3. Same granule ingested twice → one row, one file. Test: Task 4 `test_register_idempotent`.
4. S-band file goes through the same reader and is tagged `NISAR_S`. Test: Task 2 `test_reads_s_band`.
5. Network attempted in a test → failure. Test: Task 1 `test_network_is_blocked`.
6. Write that would exceed the disk budget → refused before writing, naming prunable dirs. Test: Task 4a
   `test_ensure_room_refuses_and_names_dirs`.
7. Fallback download fails midway → the raw granule is deleted anyway. Test: Task 5 `test_fallback_deletes_raw_even_on_error`.
8. Excluded dates / single-pol dates are recorded with their mode so later phases can filter. Test: Task 2
   `test_mode_parsed_from_name`.

## File Structure

```
orion/nisar/__init__.py
orion/nisar/config.py        NISAR_DATA, RES_M, DB_CLIP, SPECKLE_PX, AOIS, MISSION_GAPS, NISAR_BUDGET_GB, ... (all NISAR thresholds)
orion/nisar/budget.py        BudgetExceeded, usage(), ensure_room(), largest_dirs()
orion/nisar/reader.py         Granule, read_gcov(), read_gunw_coherence()
orion/nisar/stack.py         Grid, aoi_grid(), write_date(), write_coh()
orion/nisar/registry.py      register(), list_scenes()
orion/nisar/fetch.py         search_params(), maturity_of(), select(), open_remote(), fetch()      [network]
orion/nisar/context.py       worldcover_tiles(), fetch_worldcover(), fetch_s2_rgb(), fetch_dswx_s1(), fetch_population(),
                             persons_per_pixel(), fetch_rtc_s1() (stretch)   [network]
orion/nisar/cli.py      CLI: fetch, ingest, context (Phase 2 adds build, Phase 3 adds serve)
orion/db.py            SCHEMA += nisar_scenes table
orion/__main__.py      registers the `nisar` subcommand group (orion.nisar.cli.add_parser)
.gitignore             + .netrc, data/, *.h5, deploy/
tests/conftest.py      socket guard (copied from SIH-ORION)
tests/nisar/__init__.py
tests/nisar/helpers.py make_gcov(), make_gunw()
tests/nisar/test_config.py test_reader.py test_stack.py test_registry.py test_budget.py test_fetch.py test_context.py test_cli.py
```

---

### Task 1: Scaffold, config, dependencies, network guard

**Files:**
- Create: `orion/nisar/__init__.py` (empty), `orion/nisar/config.py`, `tests/conftest.py`, `tests/nisar/__init__.py`,
  `tests/nisar/test_config.py`, `docs/lanes/{a,b,c,d}.md` (empty lane notes, plan 06 §6)
- **Parallel-run addition (plan 06 §3):** `config.py` also gets every constant used in Phases 2–5 in this same task, so
  no other lane ever edits it; after this task only lane E changes `config.py`.
- Modify: `pyproject.toml` (add `h5py>=3.11`, `asf_search>=8.0`, `earthaccess>=0.12`), `.gitignore` (`data/` is already
  ignored; add `.netrc`, `*.h5`, `deploy/`; the packs reach the Space via Git LFS from a separate Space repo or the HF
  Dataset fallback — never un-ignore `data/` in this repo). `orion/config.py family()` needs **no change**: it already returns the sensor
  name for unknown sensors (`orion/config.py:125`), so `family("NISAR_L") == "NISAR_L"`; the test pins that.

**Interfaces:**
- Produces: `orion.nisar.config` constants:
  `NISAR_DATA = Path(os.environ.get("NISAR_DATA", orion.config.DATA / "nisar"))` (read via `data_root()` so
  tests can monkeypatch), `RES_M = 20`, `DB_CLIP = (-35.0, 10.0)`, `SPECKLE_PX = 5`, `NISAR_BUDGET_GB = 20`,
  `MISSION_GAPS = [("2026-07-27", "2026-08-10", "NISAR mission data outage")]`,
  `AOIS: dict[str, dict]` — keys `bbox` (lon0, lat0, lon1, lat1), `tracks: list[str]`, `exclude_dates: list[str]`,
  `dry_ref: tuple[str, ...]`, `display_res_m: int`:

  | key | bbox | tracks | exclude_dates | dry_ref *[R]* | display_res_m |
  |---|---|---|---|---|---|
  | `nepal_gandak` | (83.80, 26.85, 84.60, 27.60) | `["149D_075", "026A_015"]` | `["2026-09-16"]` | `("2026-10-22",)` | 40 |
  | `nepal_rasuwa` | (85.15, 27.90, 85.50, 28.25) | `["098A_016", "048D_074"]` | `[]` | `("2026-05-27",)` | 20 |
  | `tonle_sap` | (103.55, 12.35, 104.55, 13.25) | `["083A_008"]` | `[]` | `("2026-07-13",)` | 40 |
  | `central_valley` | (-120.00, 35.85, -119.30, 36.35) | `["034A_020"]` | `[]` | `()` | 20 |
  | `kuttanad` | (76.25, 9.25, 76.60, 9.75) | `["077D_084"]` | `[]` | `()` | 20 |
  | `nepal_langtang` *(stretch: ice)* | (85.30, 28.15, 85.65, 28.40) | `["098A_016"]` | `[]` | `()` | 20 |

  Every AOI dict also has `stretch: bool` (only `nepal_langtang` is `True`; the CLI skips stretch AOIs unless
  `--include-stretch`).

  `GCOV_MASK_INVALID = (0, 255)` *[verify in Task 2 Step 6]*,
  `GUNW_COH_PATH = "unwrappedInterferogram/HH/coherenceMagnitude"` *[verify in Task 6]*,
  `aoi(name) -> dict` raising `KeyError(f"unknown AOI {name!r}; known: {sorted(AOIS)}")`,
  `data_root() -> Path` returning the module-level `NISAR_DATA` at call time.
  `orion.config.family("NISAR_L") == "NISAR_L"` (existing behaviour).

- [ ] **Step 1: Copy the socket guard**

Copy `/home/ash/Projects/SIH-ORION/tests/conftest.py` to `tests/conftest.py` unchanged (autouse fixture that patches
`socket.socket.connect`, `connect_ex`, `socket.create_connection`, `socket.getaddrinfo`; skipped for
`@pytest.mark.network`).

- [ ] **Step 2: Write the failing tests** — `tests/nisar/test_config.py`

```python
import socket
import pytest
from orion.nisar import config
from orion.config import family


def test_network_is_blocked():
    with pytest.raises(Exception, match="network access attempted"):
        socket.create_connection(("example.com", 80))


def test_aois_have_valid_bbox_and_tracks():
    for name, a in config.AOIS.items():
        lon0, lat0, lon1, lat1 = a["bbox"]
        assert lon0 < lon1 and lat0 < lat1, name
        assert a["tracks"] and all(len(t) == 8 and t[3] in "AD" for t in a["tracks"]), name
        assert a["display_res_m"] in (20, 40) and all(len(d) == 10 for d in a["exclude_dates"]), name


def test_five_final_aois():
    core = {k for k, a in config.AOIS.items() if not a["stretch"]}
    assert core == {"nepal_gandak", "nepal_rasuwa", "tonle_sap", "central_valley", "kuttanad"}
    assert {k for k, a in config.AOIS.items() if a["stretch"]} == {"nepal_langtang"}


def test_unknown_aoi_names_known_ones():
    with pytest.raises(KeyError, match="nepal_gandak"):
        config.aoi("atlantis")


def test_family_nisar():
    assert family("NISAR_L") == "NISAR_L" and family("NISAR_S") == "NISAR_S"
```

- [ ] **Step 3: Run to verify failure**

Run: `uv run pytest tests/nisar/test_config.py -v` → FAIL `ModuleNotFoundError: No module named 'orion.nisar'`
(`test_family_nisar` alone would already pass — it documents existing ORION behaviour).

- [ ] **Step 4: Implement `orion/nisar/config.py`, add deps and `.gitignore` entries**

Add the three deps to `pyproject.toml`, then `uv lock && uv sync`.

- [ ] **Step 5: Run to verify pass** — same command → 5 passed.

- [ ] **Step 6: Commit** — `git add orion/nisar orion/db.py tests pyproject.toml uv.lock && git commit -m "nisar: scaffold, config, network guard"`

---

### Task 2: GCOV reader (L and S band, window-only)

**Files:**
- Create: `orion/nisar/reader.py`, `tests/nisar/helpers.py`, `tests/nisar/test_reader.py`

**Interfaces:**
- Consumes: `orion.nisar.config.GCOV_MASK_INVALID`.
- Produces:
  ```python
  @dataclass
  class Granule:
      product_id: str            # file stem, e.g. "NISAR_L2_PR_GCOV_..._001"
      sensor: str                # "NISAR_L" (/science/LSAR) | "NISAR_S" (/science/SSAR)
      acq_time: str              # ISO-8601 UTC with "Z", from identification/zeroDopplerStartTime
      track: str                 # f"{trackNumber:03d}{'A' if Ascending else 'D'}_{frameNumber:03d}"
      epsg: int                  # from grids/frequencyA/projection attr "epsg_code"
      transform: Affine          # of the returned window (pixel-corner, north-up)
      data: dict[str, np.ndarray]  # "hh"/"hv"/"coh" -> float32, NaN = nodata
      pair_time: str | None = None # GUNW only: secondary acquisition time
      mode: str = "UNKNOWN"        # from the file name, e.g. "4005_DHDH", "2005_QPDH", "2000_SHSH" 
  read_gcov(src: str | Path | IO[bytes], bbox: tuple[float, float, float, float]) -> Granule | None
  ```
  `src` may be a path or an fsspec file object. Returns `None` when bbox does not intersect the grid.
  `HHHH → "hh"`, `HVHV → "hv"`; a missing polarization is simply absent from `data` (single-pol `SHSH` dates
  have no `"hv"`). `mode_of(name: str) -> str` parses `"<bandwidth>_<pol>"` from a NISAR product name
  (`..._A_018_4005_DHDH_A_...` → `"4005_DHDH"`), `"UNKNOWN"` if absent.
- Test helper (`tests/nisar/helpers.py`):
  `make_gcov(path, band="LSAR", epsg=32646, x0=700000.0, y0=2950000.0, dx=20.0, shape=(200, 300),
  hh=0.01, hv=0.001, start="2026-07-10T23:40:00.000000", track=40, frame=15, direction="Ascending",
  mask=None) -> Path` writes the minimal HDF5 layout below; `hh`/`hv` may be scalars or arrays of `shape`.

  ```
  /science/{band}/identification/zeroDopplerStartTime  (bytes)
  /science/{band}/identification/trackNumber, frameNumber (int), orbitPassDirection (bytes)
  /science/{band}/GCOV/grids/frequencyA/HHHH, HVHV      (float32, shape)
  /science/{band}/GCOV/grids/frequencyA/xCoordinates    (x0 + dx/2 + dx*arange(cols))   pixel centres
  /science/{band}/GCOV/grids/frequencyA/yCoordinates    (y0 - dx/2 - dx*arange(rows))   descending
  /science/{band}/GCOV/grids/frequencyA/projection      (uint32 scalar, attr epsg_code)
  /science/{band}/GCOV/grids/frequencyA/mask            (uint8, shape; default all 1)
  ```

- [ ] **Step 1: Write the failing tests** — `tests/nisar/test_reader.py`

```python
import numpy as np
from pyproj import Transformer
from orion.nisar.reader import read_gcov
from tests.nisar.helpers import make_gcov


def bbox_of(x0, y0, x1, y1, epsg=32646):
    t = Transformer.from_crs(epsg, 4326, always_xy=True)
    (a, b), (c, d) = t.transform(x0, y0), t.transform(x1, y1)
    return (a, b, c, d)


def test_reads_window_and_metadata(tmp_path):
    p = make_gcov(tmp_path / "g.h5")
    g = read_gcov(p, bbox_of(701000, 2947000, 703000, 2949000))
    assert g.sensor == "NISAR_L" and g.track == "040A_015" and g.epsg == 32646
    assert g.acq_time.startswith("2026-07-10T23:40:00") and g.acq_time.endswith("Z")
    h, w = g.data["hh"].shape
    assert 90 <= h <= 110 and 90 <= w <= 110            # ~2 km / 20 m, not the whole 200x300 grid
    assert np.allclose(g.data["hh"], 0.01) and np.allclose(g.data["hv"], 0.001)


def test_reads_s_band(tmp_path):
    g = read_gcov(make_gcov(tmp_path / "s.h5", band="SSAR"), bbox_of(701000, 2947000, 703000, 2949000))
    assert g.sensor == "NISAR_S"


def test_mask_and_nonpositive_become_nan(tmp_path):
    hh = np.full((200, 300), 0.01, np.float32)
    hh[0:50, :] = 0.0                                     # non-positive power
    mask = np.ones((200, 300), np.uint8)
    mask[:, 0:50] = 255                                   # fill value
    g = read_gcov(make_gcov(tmp_path / "m.h5", hh=hh, mask=mask), bbox_of(700000, 2946000, 706000, 2950000))
    assert np.isnan(g.data["hh"][:50]).all() and np.isnan(g.data["hh"][:, :50]).all()
    assert np.isfinite(g.data["hh"][60:, 60:]).all()


def test_mode_parsed_from_name():
    from orion.nisar.reader import mode_of
    assert mode_of("NISAR_L2_PR_GCOV_026_040_A_015_4005_DHDH_A_20260722T230528_x") == "4005_DHDH"
    assert mode_of("NISAR_L2_PR_GCOV_024_163_D_075_2005_QPDH_A_20260707T122530_x") == "2005_QPDH"
    assert mode_of("whatever.h5") == "UNKNOWN"


def test_bbox_outside_returns_none(tmp_path):
    assert read_gcov(make_gcov(tmp_path / "o.h5"), (10.0, 10.0, 10.1, 10.1)) is None
```

- [ ] **Step 2: Run to verify failure** — `uv run pytest tests/nisar/test_reader.py -v` → FAIL (module missing).

- [ ] **Step 3: Implement `read_gcov` in `orion/nisar/reader.py`**

Band group: the single key under `/science` (`LSAR`→`NISAR_L`, `SSAR`→`NISAR_S`). Transform the bbox corners (all 4)
to the grid EPSG, find row/col ranges with `np.searchsorted` on the coordinate vectors (y descending → search on
`-y`), clip to the grid; empty → `None`. Slice `HHHH[r0:r1, c0:c1]`, `HVHV`, `mask`; set NaN where
`mask ∈ GCOV_MASK_INVALID`, value ≤ 0 or non-finite. Transform = `from_origin(x[c0] - dx/2, y[r0] + dy/2, dx, dy)`.
Open paths with `h5py.File(src, "r", page_buf_size=16*2**20, rdcc_nbytes=4*2**20)`; file objects the same way.

- [ ] **Step 4: Run to verify pass** — 5 passed.

- [ ] **Step 5: Commit** — `git commit -m "nisar: window-only NISAR GCOV reader (L/S band)"`

- [ ] **Step 6: Verify against a real granule (slow test, run once data exists)**

Add `test_real_gcov_layout` marked `@pytest.mark.slow`, skipped unless `data/raw/nisar/sample_gcov.h5` exists; it
asserts `read_gcov` returns finite values over the AOI. Before relying on it, run
`h5dump -A -d /science/LSAR/GCOV/grids/frequencyA/mask data/raw/nisar/sample_gcov.h5 | head -40` and set
`GCOV_MASK_INVALID` to the documented fill/invalid values (record the attribute text in `docs/research/decisions.md`).
Commit: `nisar: verify GCOV mask semantics on a real granule`.

---

### Task 3: AOI grid and per-date COG writer

**Files:**
- Create: `orion/nisar/stack.py`, `tests/nisar/test_stack.py`

**Interfaces:**
- Consumes: `Granule`, `read_gcov` (Task 2); `orion.ingest.tiler.utm_epsg`; `orion.ingest.sar.despeckle(lin, size)`,
  `to_db(lin)`; `orion.nisar.config.RES_M, DB_CLIP, SPECKLE_PX`.
- Produces:
  ```python
  @dataclass(frozen=True)
  class Grid:
      crs: str            # "EPSG:32646"
      transform: Affine   # north-up, RES_M pixels, origin snapped to a multiple of RES_M
      width: int
      height: int
  aoi_grid(bbox) -> Grid
  write_date(g: Granule, grid: Grid, out_dir: Path) -> Path | None
      # bilinear reproject of linear power per pol, despeckle(SPECKLE_PX), to_db, clip DB_CLIP;
      # 2-band float32 COG "hh","hv" (missing pol = all NaN); None if no finite pixel in grid.
      # File: out_dir / f"{g.sensor}_{g.track}_{g.acq_time[:10].replace('-', '')}.tif"
  ```

- [ ] **Step 1: Write the failing tests** — `tests/nisar/test_stack.py`

```python
import numpy as np, rasterio
from orion.nisar.stack import aoi_grid, write_date
from orion.nisar.reader import read_gcov
from tests.nisar.helpers import make_gcov
from tests.nisar.test_reader import bbox_of

BBOX = bbox_of(701000, 2947000, 704000, 2949500)


def test_grid_is_20m_utm_snapped():
    g = aoi_grid(BBOX)
    assert g.crs == "EPSG:32646" and g.transform.a == 20 and g.transform.e == -20
    assert g.transform.c % 20 == 0 and g.transform.f % 20 == 0 and g.width > 100


def test_write_date_db_values(tmp_path):
    gr = read_gcov(make_gcov(tmp_path / "g.h5", hh=0.01, hv=0.001), BBOX)
    p = write_date(gr, aoi_grid(BBOX), tmp_path / "stack")
    assert p.name == "NISAR_L_040A_015_20260710.tif"
    with rasterio.open(p) as r:
        assert r.descriptions == ("hh", "hv") and r.count == 2
        hh, hv = r.read(1), r.read(2)
    c = (slice(20, -20), slice(20, -20))
    assert np.allclose(np.nanmedian(hh[c]), -20.0, atol=0.1) and np.allclose(np.nanmedian(hv[c]), -30.0, atol=0.1)


def test_aoi_outside_granule_returns_none(tmp_path):
    gr = read_gcov(make_gcov(tmp_path / "g.h5"), BBOX)
    far = aoi_grid(bbox_of(800000, 2800000, 802000, 2802000))
    assert write_date(gr, far, tmp_path / "stack") is None
    assert not (tmp_path / "stack").exists() or not any((tmp_path / "stack").iterdir())
```

- [ ] **Step 2: Run to verify failure** — `uv run pytest tests/nisar/test_stack.py -v` → FAIL.
- [ ] **Step 3: Implement `aoi_grid`, `write_date`** (COG via `rasterio` driver `COG`, `compress="deflate"`,
  `predictor=3`; set `descriptions`).
- [ ] **Step 4: Run to verify pass** — 3 passed.
- [ ] **Step 5: Commit** — `git commit -m "nisar: AOI grid + per-date gamma0 dB COG writer"`

---

### Task 4: Scene registry (SQLite + ledger)

**Files:**
- Create: `orion/nisar/registry.py`, `tests/nisar/test_registry.py`
- Modify: `orion/db.py` — append the `nisar_scenes` DDL below to `SCHEMA` (ORION keeps one DB and one schema)

**Interfaces:**
- Consumes: `orion.db.connect`, `orion.ledger.append(conn, action, analyst, payload)`, `orion.ledger.verify(conn)`,
  `orion.ingest.ingest.sha256_files`.
- Produces:
  ```python
  # orion/db.py SCHEMA addition (also used by list_scenes):
  # CREATE TABLE IF NOT EXISTS nisar_scenes(scene_id INTEGER PRIMARY KEY REFERENCES scenes(id),
  #   aoi TEXT NOT NULL, maturity TEXT NOT NULL CHECK (maturity IN ('BETA','PROVISIONAL','VALIDATED','UNKNOWN')),
  #   kind TEXT NOT NULL CHECK (kind IN ('gcov','coh')), mode TEXT NOT NULL, granule_id TEXT NOT NULL);
  register(conn, g: Granule, cog: Path, aoi: str, maturity: str, kind: str = "gcov", source: Path | None = None) -> int | None
      # scenes row: product_id=f"{aoi}/{g.product_id}", sensor=g.sensor, family=family(g.sensor), modality="sar",
      # native_res_m=RES_M, orbit=g.track, radiometry="gamma0" (kind "coh": "coherence"), acq_time=g.acq_time,
      # crs, bands="hh,hv" or "coh", cog_path=qa_path=str(cog), source_sha256 (file sha or sha256(product_id)).
      # nisar_scenes row: aoi, maturity, kind, mode=g.mode, granule_id=g.product_id.
      # Returns None if product_id already present. Ledger action "ingest_nisar" with maturity, track, mode and
      # granule_id (the ASF file ID), so pruned full-res layers can always be rebuilt from the ledger.
  list_scenes(conn, aoi: str, sensor: str | None = None, track: str | None = None, kind: str = "gcov") -> list[dict]
      # ordered by acq_time; each dict has scene columns + "maturity"
  ```

- [ ] **Step 1: Write the failing tests** — `tests/nisar/test_registry.py`

```python
from orion import db, ledger
from orion.nisar.registry import register, list_scenes
from orion.nisar.reader import read_gcov
from orion.nisar.stack import aoi_grid, write_date
from tests.nisar.helpers import make_gcov
from tests.nisar.test_stack import BBOX


def _one(tmp_path, start="2026-07-10T23:40:00.000000", name="g.h5"):
    gr = read_gcov(make_gcov(tmp_path / name, start=start), BBOX)
    return gr, write_date(gr, aoi_grid(BBOX), tmp_path / "stack")


def test_register_and_list(tmp_path):
    conn = db.connect(tmp_path / "o.sqlite")
    gr, cog = _one(tmp_path)
    sid = register(conn, gr, cog, "kuttanad", "PROVISIONAL")
    rows = list_scenes(conn, "kuttanad")
    assert sid and len(rows) == 1 and rows[0]["orbit"] == "040A_015" and rows[0]["maturity"] == "PROVISIONAL"
    assert ledger.verify(conn) == (True, None)


def test_register_idempotent(tmp_path):
    conn = db.connect(tmp_path / "o.sqlite")
    gr, cog = _one(tmp_path)
    assert register(conn, gr, cog, "kuttanad", "PROVISIONAL")
    assert register(conn, gr, cog, "kuttanad", "PROVISIONAL") is None
    assert len(list_scenes(conn, "kuttanad")) == 1


def test_list_filters_track_and_orders_by_time(tmp_path):
    conn = db.connect(tmp_path / "o.sqlite")
    for i, d in enumerate(["2026-08-15", "2026-07-10"]):
        gr, cog = _one(tmp_path, start=f"{d}T23:40:00.000000", name=f"{i}.h5")
        gr.product_id += str(i)
        register(conn, gr, cog, "kuttanad", "PROVISIONAL")
    rows = list_scenes(conn, "kuttanad", track="040A_015")
    assert [r["acq_time"][:10] for r in rows] == ["2026-07-10", "2026-08-15"]
    assert list_scenes(conn, "kuttanad", track="163D_075") == []
```

- [ ] **Step 2: Run to verify failure.** - [ ] **Step 3: Implement.** - [ ] **Step 4: Run to verify pass** (3 passed).
- [ ] **Step 5: Commit** — `git commit -m "nisar: scene registry with aoi/maturity and ledger"`

---

### Task 4a: Disk budget guard (20 GB ceiling)

**Files:**
- Create: `orion/nisar/budget.py`, `tests/nisar/test_budget.py`

**Interfaces:**
- Consumes: `orion.nisar.config.data_root()`, `NISAR_BUDGET_GB`.
- Produces:
  ```python
  class BudgetExceeded(RuntimeError): ...
  usage(root: Path | None = None) -> int                       # bytes of all files under data_root() (incl. raw/ scratch)
  largest_dirs(root: Path | None = None, n: int = 5) -> list[tuple[str, int]]   # prunable dirs, biggest first
  ensure_room(need_bytes: int, root: Path | None = None, budget_gb: float | None = None) -> None
      # raises BudgetExceeded(f"need {need/1e9:.1f} GB, used {used/1e9:.1f} of {budget} GB; prune: {dirs}")
      # when usage + need > budget. Never deletes anything itself.
  ```
  `largest_dirs` lists only `<aoi>/stack`, `<aoi>/products`, `raw/*` — never `packs/` (the deliverable).

- [ ] **Step 1: Failing tests** — `tests/nisar/test_budget.py`
```python
import pytest
from orion.nisar.budget import usage, ensure_room, largest_dirs, BudgetExceeded

def touch(p, n):
    p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b"0" * n)

def test_usage_counts_all_files(tmp_path):
    touch(tmp_path / "a/stack/x.tif", 1000); touch(tmp_path / "raw/g.h5", 500)
    assert usage(tmp_path) == 1500

def test_ensure_room_refuses_and_names_dirs(tmp_path):
    touch(tmp_path / "tonle_sap/stack/x.tif", 3000); touch(tmp_path / "packs/tonle_sap/p.tif", 10)
    with pytest.raises(BudgetExceeded, match="tonle_sap/stack"):
        ensure_room(2000, tmp_path, budget_gb=4e-6)              # 4000-byte budget
    assert all("packs" not in d for d, _ in largest_dirs(tmp_path))

def test_ensure_room_allows_within_budget(tmp_path):
    touch(tmp_path / "a/stack/x.tif", 1000)
    ensure_room(1000, tmp_path, budget_gb=4e-6)
```
- [ ] **Step 2: Run → FAIL.** - [ ] **Step 3: Implement** (`os.scandir` walk; sizes via `stat().st_size`).
- [ ] **Step 4: Run → PASS (3).**
- [ ] **Step 5: Commit** — `git commit -m "nisar: 20 GB disk budget guard"`

---

### Task 5: ASF search and remote window fetch

**Files:**
- Create: `orion/nisar/fetch.py`, `tests/nisar/test_fetch.py`

**Interfaces:**
- Consumes: `read_gcov`, `aoi_grid`, `write_date`, `register`, `ensure_room` (Task 4a); `orion.nisar.config.aoi`.
- Produces:
  ```python
  MATURITY_RANK = {"VALIDATED": 3, "PROVISIONAL": 2, "UNKNOWN": 1, "BETA": 0}
  search_params(aoi: str, product: str, start: str, end: str) -> dict
      # {"dataset": "NISAR", "processingLevel": product, "intersectsWith": <WKT POLYGON of bbox>, "start", "end"}
  maturity_of(name: str) -> str      # contains "_BETA_" -> "BETA"; "_PROVISIONAL_" -> "PROVISIONAL"; else "VALIDATED"
  track_of(props: dict) -> str       # from pathNumber, frameNumber, flightDirection -> "040A_015"
  select(results: list[dict], track: str) -> list[dict]
      # keep only that track; one result per UTC date, highest MATURITY_RANK wins; sorted by startTime
  open_remote(url: str) -> IO[bytes] # earthaccess.get_fsspec_https_session().open(url, cache_type="blockcache", block_size=8*2**20)
  window_bytes(grid: Grid) -> int    # grid.width * grid.height * 2 bands * 4 bytes (estimate for ensure_room)
  fetch_one(conn, feature: dict, aoi: str, mode: str = "window") -> int | None
      # mode "window": ensure_room(window_bytes) -> read_gcov(open_remote(url)) -> write_date -> register
      # mode "download": ensure_room(granule_bytes + window_bytes) -> download to data_root()/raw/<fileName>
      #   -> verify md5 against properties["md5sum"] -> read_gcov(local) -> write_date -> register
      #   -> ALWAYS delete the raw file in a `finally:` block (success, error or KeyboardInterrupt)
  fetch(conn, aoi: str, track: str, start: str, end: str, product: str = "GCOV", mode: str = "auto") -> list[int]
      # mode "auto": try "window" per granule; on timeout (WINDOW_TIMEOUT_S = 300) or fsspec error use "download".
      # Skips dates in AOIS[aoi]["exclude_dates"] and granules already in nisar_scenes (checked by granule_id BEFORE any
      # read), so an interrupted fetch resumes where it stopped; at most one raw granule exists at any time.
  ```
  `results` items are asf_search GeoJSON features (`{"properties": {...}}`).

- [ ] **Step 1: Write the failing tests** — `tests/nisar/test_fetch.py` (offline: pure functions only)

```python
from orion.nisar.fetch import search_params, maturity_of, track_of, select


def feat(date, path=40, frame=15, direction="ASCENDING", name="NISAR_L2_GCOV_PROVISIONAL_V1_x"):
    return {"properties": {"startTime": f"{date}T23:40:00Z", "pathNumber": path, "frameNumber": frame,
                           "flightDirection": direction, "fileID": name, "url": f"https://x/{name}-{date}.h5"}}


def test_search_params():
    p = search_params("nepal_gandak", "GCOV", "2026-06-01", "2026-11-13")
    assert p["dataset"] == "NISAR" and p["processingLevel"] == "GCOV"
    assert p["intersectsWith"].startswith("POLYGON((83.8 26.85")


def test_maturity():
    assert maturity_of("NISAR_L2_GCOV_BETA_V1/abc") == "BETA"
    assert maturity_of("NISAR_L2_GCOV_PROVISIONAL_V1/abc") == "PROVISIONAL"
    assert maturity_of("NISAR_L2_GCOV_V1/abc") == "VALIDATED"


def test_select_keeps_track_and_best_maturity_per_date():
    rs = [feat("2026-10-26", name="NISAR_L2_GCOV_PROVISIONAL_V1_a"),
          feat("2026-10-26", name="NISAR_L2_GCOV_V1_b"),
          feat("2026-07-10"),
          feat("2026-07-19", path=163, frame=75, direction="DESCENDING")]
    out = select(rs, "040A_015")
    assert [r["properties"]["startTime"][:10] for r in out] == ["2026-07-10", "2026-10-26"]
    assert out[1]["properties"]["fileID"].endswith("_b")
    assert track_of(rs[3]["properties"]) == "163D_075"


def test_fallback_deletes_raw_even_on_error(tmp_path, monkeypatch):
    from orion.nisar import config, fetch as F
    monkeypatch.setattr(config, "NISAR_DATA", tmp_path)
    def fake_download(url, dest):          # writes a "granule" then the pipeline fails afterwards
        dest.write_bytes(b"x" * 100); return dest
    monkeypatch.setattr(F, "_download", fake_download)
    monkeypatch.setattr(F, "_md5", lambda p: "bad")
    f = feat("2026-09-28", path=149, frame=75, direction="DESCENDING")
    f["properties"].update({"fileName": "g.h5", "md5sum": "good", "bytes": {"g.h5": {"bytes": 100}}})
    with pytest.raises(ValueError, match="md5"):
        F.fetch_one(None, f, "nepal_gandak", mode="download")
    assert not any((tmp_path / "raw").glob("*"))


def test_fetch_skips_already_ingested(monkeypatch):
    from orion.nisar import fetch as F
    monkeypatch.setattr(F, "_known_granules", lambda conn, aoi: {"NISAR_L2_GCOV_PROVISIONAL_V1_x"})
    calls = []
    monkeypatch.setattr(F, "fetch_one", lambda conn, f, aoi, mode="window": calls.append(f) or 1)
    monkeypatch.setattr(F, "_search", lambda **kw: [feat("2026-09-28", path=149, frame=75, direction="DESCENDING")])
    assert F.fetch(None, "nepal_gandak", "149D_075", "2026-09-01", "2026-10-31") == [] and calls == []
```
(`_search(**params) -> list[dict]` wraps `asf_search.search(...).geojson()["features"]`; `_known_granules(conn, aoi)
-> set[str]` reads `nisar_scenes.granule_id`.)
(Add `import pytest` at the top of the file. `_download(url, dest) -> Path` and `_md5(path) -> str` are the two
private seams the test patches; `_download` uses `earthaccess.get_requests_https_session()` streaming in 8 MB chunks.)

- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Implement.** Before coding `maturity_of`/`track_of`, run one live query
  (`uv run python -c "import asf_search as a, json; r=a.search(dataset='NISAR', processingLevel='GCOV', intersectsWith='POINT(93.4 26.6)', maxResults=2); print(json.dumps(r.geojson()['features'][0]['properties'], indent=1))"`)
  and confirm the property names `pathNumber`, `frameNumber`, `flightDirection`, `fileID`, `url`, `startTime` and
  where the collection/maturity appears; adjust names (and the test fixture) to the real ones.
  `fetch` = `asf_search.search(**search_params(...))` → `select` → for each: `read_gcov(open_remote(url), bbox)` →
  `write_date` → `register(..., maturity_of(...))`; skip (log) granules where `read_gcov`/`write_date` return `None`.
- [ ] **Step 4: Run to verify pass** (5 passed).
- [ ] **Step 5: Commit** — `git commit -m "nisar: ASF search, window fetch, download-extract-delete fallback"`

Run fetch on the **build machine** (D1, D6). If many granules need the download fallback, run the same command on the
HPC and copy back only `packs/`. Manual fallback for a single stubborn granule: download it by hand from Vertex into
`data/nisar/raw/`, run `python -m orion nisar ingest <aoi> <file> --delete-after` (Task 8).

---

### Task 6: GUNW coherence

**Files:**
- Modify: `orion/nisar/reader.py`, `orion/nisar/stack.py`, `tests/nisar/helpers.py`
- Test: `tests/nisar/test_reader.py`, `tests/nisar/test_stack.py`

**Interfaces:**
- Produces: `read_gunw_coherence(src, bbox) -> Granule | None` (`data={"coh": float32 0..1}`,
  `acq_time` = reference time, `pair_time` = secondary time; identification datasets
  `referenceZeroDopplerStartTime` / `secondaryZeroDopplerStartTime`; raster at
  `/science/{band}/GUNW/grids/frequencyA/{GUNW_COH_PATH}` with its sibling or parent `xCoordinates`/`yCoordinates`);
  `write_coh(g, grid, out_dir) -> Path | None` → `out_dir / f"COH_{g.track}_{ref:%Y%m%d}_{sec:%Y%m%d}.tif"`,
  1 band "coh", bilinear, no dB, no despeckle. Helper `make_gunw(path, coh=0.6, start=..., end=..., ...)`.

- [ ] **Step 1: Failing tests** `test_reads_gunw_coherence_pair_times` (coh ≈ 0.6, `pair_time` set, track parsed)
  and `test_write_coh_name_and_range` (file name pattern, values in [0, 1], NaN outside).
- [ ] **Step 2: Run → FAIL.**
- [ ] **Step 3: Verify the real layout first:** `h5ls -r <one GUNW file> | grep -i coherence` and the coordinate
  datasets next to it; set `GUNW_COH_PATH` accordingly (also cross-check with `fastice/nisarhdf` source). Implement.
- [ ] **Step 4: Run → PASS.** - [ ] **Step 5: Commit** — `git commit -m "nisar: GUNW coherence reader/writer"`

---

### Task 7: Context layers (WorldCover, Sentinel-2 RGB, OPERA DSWx-S1)

**Files:**
- Create: `orion/nisar/context.py`, `tests/nisar/test_context.py`

**Interfaces:**
- Consumes: `Grid`, `aoi_grid`; `orion.ingest.earthsearch.search(bbox, start, end, max_cloud)`.
- Produces (all write onto the AOI `Grid` under `data/nisar/<aoi>/context/`):
  ```python
  WORLDCOVER_URL = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{tile}_Map.tif"
  worldcover_tiles(bbox) -> list[str]     # 3°x3° tiles, e.g. "N24E093"; lat/lon floored to multiples of 3
  fetch_worldcover(aoi: str, out_dir: Path) -> Path          # worldcover.tif, uint8 class codes, nearest
  fetch_s2_rgb(aoi: str, date: str, out_dir: Path, days: int = 15, max_cloud: float = 20) -> Path | None
      # least-cloudy Earth Search item within ±days; red/green/blue assets window-read -> uint8 RGB s2_<YYYYMMDD>.tif
  fetch_dswx_s1(aoi: str, start: str, end: str, out_dir: Path) -> list[Path]
      # earthaccess short_name "OPERA_L3_DSWX-S1_V1"; WTR layer -> dswx_<YYYYMMDD>.tif (uint8 codes, nearest)
  POP_SOURCE = "GHSL GHS-POP R2023A, epoch 2025, 100 m (CC BY 4.0)"   # fallback: WorldPop 2020 100 m (CC BY 4.0)
  persons_per_pixel(persons_per_cell: np.ndarray, src_res_m: float, dst_res_m: float) -> np.ndarray
      # sum-preserving rescale: persons_per_cell * (dst_res_m / src_res_m) ** 2 (used after bilinear warp)
  fetch_population(aoi: str, out_dir: Path) -> Path
      # population.tif: float32 persons per 20 m pixel on the AOI grid; total within 2 % of the source total
  # Reality Check (optical vs radar on the same event; never claims the same hour):
  nearest_optical(items: list[dict], radar_dt: str, max_days: int = 5) -> dict | None
      # the Earth Search item closest in time to the radar acquisition (ANY cloud cover — no cherry-picking);
      # returns {"datetime", "cloud_pct", "id", "days_from_radar"}
  first_clear_optical(items: list[dict], radar_dt: str, max_cloud: float = 20, max_days: int = 60) -> dict | None
      # first item AFTER radar_dt with eo:cloud_cover <= max_cloud (same keys); None if none within max_days
  reality_check(aoi: str, radar_dt: str, out_dir: Path) -> dict
      # writes s2_<YYYYMMDD>.tif for both picks and appends to context/reality.json:
      # {"radar_datetime", "nearest": {...,"path"}, "first_clear": {...,"path"} | null, "caption"}; caption e.g.
      # "Radar 2026-09-28 06:12 UTC · nearest optical 2026-09-27 10:31 UTC, 96 % cloud · first clear optical view
      #  2026-10-22 (24 days later)"
  fetch_rtc_s1(aoi: str, dates: list[str], out_dir: Path, max_days: int = 6) -> list[Path]   # STRETCH (C-band ladder)
      # earthaccess short_name "OPERA_L2_RTC-S1_V1" (γ0 RTC, 30 m, VV/VH); nearest acquisition to each date within
      # max_days -> c_<YYYYMMDD>.tif with band "vh" only (cross-pol, comparable with NISAR HV); records the real date
  ```

- [ ] **Step 1: Failing test** (offline):
```python
from orion.nisar.context import worldcover_tiles

def test_worldcover_tiles():
    assert worldcover_tiles((93.10, 26.50, 93.80, 26.85)) == ["N24E093"]
    assert worldcover_tiles((75.60, 30.75, 76.10, 31.05)) == ["N30E075"]
    assert sorted(worldcover_tiles((92.5, 26.9, 93.5, 27.2))) == ["N24E090", "N24E093", "N27E090", "N27E093"]


def _it(dt, cloud):
    return {"id": dt, "properties": {"datetime": dt, "eo:cloud_cover": cloud}}

def test_nearest_optical_ignores_cloud_and_reports_gap():
    from orion.nisar.context import nearest_optical
    items = [_it("2026-09-25T10:31:00Z", 5.0), _it("2026-09-27T10:31:00Z", 96.0)]
    n = nearest_optical(items, "2026-09-28T06:12:00Z")
    assert n["datetime"].startswith("2026-09-27") and n["cloud_pct"] == 96.0 and n["days_from_radar"] == 1

def test_first_clear_optical_after_radar():
    from orion.nisar.context import first_clear_optical
    items = [_it("2026-09-25T10:31:00Z", 5.0), _it("2026-10-02T10:31:00Z", 80.0), _it("2026-10-22T10:31:00Z", 8.0)]
    c = first_clear_optical(items, "2026-09-28T06:12:00Z")
    assert c["datetime"].startswith("2026-10-22") and c["days_from_radar"] == 24
    assert first_clear_optical(items[:2], "2026-09-28T06:12:00Z") is None

def test_population_sum_preserved():
    import numpy as np
    from orion.nisar.context import persons_per_pixel
    cell = np.full((2, 2), 100.0, np.float32)                 # 100 people per 100 m cell
    px = persons_per_pixel(cell, 100.0, 20.0)
    assert np.allclose(px, 4.0) and np.isclose(px.sum() * 25, cell.sum())
```
  Before implementing `fetch_population`, open the GHSL download page, record the exact tile URL scheme and licence in
  `docs/research/decisions.md` (D7); if GHSL tiles are awkward to window-read, use the WorldPop country GeoTIFF.
- [ ] **Step 2: Run → FAIL.** - [ ] **Step 3: Implement** (window reads via `rasterio.open(url)` +
  `rasterio.warp.reproject`; for DSWx-S1 confirm the WTR asset name and value codes in one result's metadata and
  record them in `docs/research/decisions.md`). - [ ] **Step 4: Run → PASS.**
- [ ] **Step 5: Commit** — `git commit -m "nisar: context layers (WorldCover, S2 RGB, DSWx-S1, population)"`

---

### Task 8: CLI (`fetch`, `ingest`, `context`)

**Files:**
- Create: `orion/nisar/cli.py`, `tests/nisar/test_cli.py`
- Modify: `orion/__main__.py` — in `main()`, right after `sub = p.add_subparsers(...)`:
  `from orion.nisar.cli import add_parser; add_parser(sub)` (the old ORION commands were removed in the 2026-11-13 cleanup)

**Interfaces:**
- Produces: `add_parser(sub) -> None` registering `nisar` with its own subcommands; each handler returns a failure
  count like ORION's `cmd_*` functions (so `orion.__main__.main` maps it to the exit code). DB: ORION's
  `orion.db.connect(orion.config.DB_PATH)` (one DB for ORION + NISAR).
  - `nisar fetch <aoi> [--track T] [--start D] [--end D] [--product GCOV|GUNW] [--mode auto|window|download]`
    (no `--track` → every track in `AOIS[aoi]`)
  - `nisar ingest <aoi> FILES... [--maturity …] [--delete-after]` (GCOV/GUNW and L/S auto-detected)
  - `nisar context <aoi> [--worldcover] [--s2 DATE ...] [--dswx START END] [--population] [--reality RADAR_DATE ...]
    [--rtc-s1 DATE ...]`
  - `nisar du` — prints `usage()` vs budget and `largest_dirs()`
  Prints one line per new scene: `ingested <product_id> <track> <date> <maturity>`; prints `skipped <file>: <reason>`
  for `None` results. Exit code 0.

- [ ] **Step 1: Failing test**
```python
from orion.__main__ import main
from tests.nisar.helpers import make_gcov

def test_cli_ingest_local_file(tmp_path, monkeypatch, capsys):
    import orion.config as ocfg
    from orion.nisar import config
    monkeypatch.setattr(config, "NISAR_DATA", tmp_path)
    monkeypatch.setattr(ocfg, "DB_PATH", tmp_path / "orion.sqlite")
    f = make_gcov(tmp_path / "g.h5", band="SSAR")
    from tests.nisar.test_stack import BBOX          # inside make_gcov's default grid
    monkeypatch.setitem(config.AOIS, "test", {"bbox": BBOX, "tracks": ["040A_015"]})
    assert main(["nisar", "ingest", "test", str(f), "--maturity", "PROVISIONAL"]) == 0
    assert "ingested" in capsys.readouterr().out
```
- [ ] **Step 2: Run → FAIL.** - [ ] **Step 3: Implement.** - [ ] **Step 4: Run → PASS.**
- [ ] **Step 5: Real run on the build machine (H1–H3, P1):** `uv run python -m orion nisar fetch nepal_gandak` (all tracks);
  expect ~10 `ingested` lines per track and `nisar du` < 3 GB. Then `nisar context nepal_gandak --worldcover --s2
  2026-10-22 --dswx 2026-09-01 2026-10-31 --population --reality 2026-09-28`. Continue AOI by AOI in the roadmap order (build/pack/prune between AOIs,
  Phase 2).
- [ ] **Step 6: Commit** — `git commit -m "nisar: CLI fetch/ingest/context"`

## Phase exit check

`uv run pytest tests/nisar -m "not slow" -q` all green; `data/nisar/nepal_gandak/stack/` holds ≥ 8 COGs per track;
`sqlite3 data/orion.sqlite "select count(*) from nisar_scenes"` matches; `python -m orion nisar du` < 20 GB; no file
left under `data/nisar/raw/`.
