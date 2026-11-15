# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Tests for the generalized, multi-date, multi-AOI build() (replaces the Tonle-Sap-only run_pilot())."""
import json

import numpy as np
import rasterio
from rasterio.transform import Affine

from orion.nisar.build import build


def _write_stack(path, hh_db, hv_db):
    path.parent.mkdir(parents=True, exist_ok=True)
    stack = np.stack([hh_db, hv_db]).astype(np.float32)
    with rasterio.open(path, "w", driver="GTiff", dtype=stack.dtype, count=2,
                       height=stack.shape[1], width=stack.shape[2], crs="EPSG:32645",
                       transform=Affine(20, 0, 400000.0, 0, -20, 1410000.0), nodata=float("nan")) as dst:
        dst.write(stack)
        dst.descriptions = ("hh", "hv")


def test_build_three_dates_general_aoi(tmp_path, monkeypatch):
    import orion.nisar.config as cfg
    monkeypatch.setitem(cfg.AOIS, "test_aoi", {"bbox": (0, 0, 1, 1), "track": "001A_001",
                                                "exclude_dates": [], "dry_ref": (), "display_res_m": 20,
                                                "stretch": False, "story": "test"})
    hh_base = np.full((24, 24), -10.0, np.float32)
    hv_base = np.full((24, 24), -18.0, np.float32)
    dates = ["2026-06-01", "2026-06-13", "2026-06-25", "2026-07-07", "2026-07-19", "2026-07-31", "2026-08-12"]
    stack_dir = tmp_path / "test_aoi" / "stack"
    for i, d in enumerate(dates):
        hh = hh_base.copy()
        if i == 3:
            hh -= 8.0  # a flood-like darkening mid-series (pulse), MIN_SEG=3 clear on both sides
        _write_stack(stack_dir / f"001A_001_{d.replace('-', '')}.tif", hh, hv_base)

    result = build("test_aoi", data_root=tmp_path)
    summary = json.loads((result.out_dir / "summary.json").read_text())
    assert summary["dates"] == dates
    assert len(summary["water_km2"]) == 7
    assert "moves_pct" in summary and sum(summary["moves_pct"].values()) == pytest.approx(100.0, abs=1.0)
    assert (result.out_dir / "moves.tif").exists()
    events = json.loads((result.out_dir / "events.geojson").read_text())
    assert events["type"] == "FeatureCollection"
    if events["features"]:
        assert "explanation" in events["features"][0]["properties"]


def test_build_no_stack_files_reason(tmp_path):
    result = build("tonle_sap", data_root=tmp_path)  # known AOI, but no stack COGs written yet
    assert result.reason is not None and "no stack" in result.reason.lower()


import pytest  # noqa: E402


@pytest.fixture
def two_date_stack(tmp_path, monkeypatch):
    import orion.nisar.config as cfg
    monkeypatch.setitem(cfg.AOIS, "test_aoi", {"track": "001A_001", "exclude_dates": []})
    dates = ["2026-06-01", "2026-06-13"]
    paths = []
    for d in dates:
        p = tmp_path / "test_aoi" / "stack" / f"001A_001_{d.replace('-', '')}.tif"
        _write_stack(p, np.full((24, 24), -10.0), np.full((24, 24), -18.0))
        paths.append(p)
    return dates, paths


@pytest.mark.parametrize("change", ["transform", "crs", "shape"])
def test_build_rejects_misaligned_grids_before_writing(tmp_path, two_date_stack, change):
    _, paths = two_date_stack
    with rasterio.open(paths[1]) as r:
        profile = r.profile
        data = r.read()
    if change == "transform":
        profile["transform"] = Affine(20, 0, 400020, 0, -20, 1410000)
    elif change == "crs":
        profile["crs"] = "EPSG:32644"
    else:
        profile["height"] -= 1
        data = data[:, :-1]
    with rasterio.open(paths[1], "w", **profile) as r:
        r.write(data)
    with pytest.raises(ValueError, match="grid"):
        build("test_aoi", data_root=tmp_path)
    assert not (tmp_path / "test_aoi" / "products" / "water_2026-06-01.tif").exists()


def test_explicit_dates_and_insufficient_moves_are_recorded(tmp_path, two_date_stack):
    dates, _ = two_date_stack
    result = build("test_aoi", data_root=tmp_path, selected_dates=dates[:1])
    assert result.summary["dates"] == dates[:1]
    assert result.summary["moves_pct"] == {}
    assert "6" in result.reason and "observation" in result.reason
    assert result.summary["provenance"]["selected_dates"] == dates[:1]
    assert result.summary["provenance"]["omitted_dates"] == dates[1:]


def test_invalid_selected_dates_are_rejected(tmp_path, two_date_stack):
    with pytest.raises(ValueError, match="selected"):
        build("test_aoi", data_root=tmp_path, selected_dates=["2026-01-01"])


def test_config_change_invalidates_cache(tmp_path, two_date_stack, monkeypatch):
    import orion.nisar.build as module
    first = build("test_aoi", data_root=tmp_path)
    monkeypatch.setattr(module, "CHANGE_DB", 123.0)
    second = build("test_aoi", data_root=tmp_path)
    assert first.summary["provenance"]["cache_key"] != second.summary["provenance"]["cache_key"]


def test_worldcover_is_wired_into_event_explanations(tmp_path, two_date_stack):
    """Evidence.worldcover must stop being hardcoded None: an HH rise with flat HV, over WorldCover shrubland
    (class 20, in FV_CLASSES), is exactly the flooded-vegetation signature explain.py fires a confident rule
    for -- this only passes if build() actually looks the per-event pixel up in the fetched WorldCover raster."""
    dates, paths = two_date_stack
    with rasterio.open(paths[1]) as r:
        profile = r.profile
        hh, hv = r.read(1), r.read(2)
    with rasterio.open(paths[1], "w", **profile) as dst:
        dst.write(np.stack([hh + 5.0, hv]))  # HH up 5 dB, HV unchanged -> flooded-vegetation evidence

    with rasterio.open(paths[0]) as r:
        wc_profile = {"driver": "GTiff", "dtype": "uint8", "count": 1, "height": r.height, "width": r.width,
                      "crs": r.crs, "transform": r.transform, "nodata": 0}
    wc_path = tmp_path / "test_aoi" / "context" / "worldcover.tif"
    wc_path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(wc_path, "w", **wc_profile) as dst:
        dst.write(np.full((wc_profile["height"], wc_profile["width"]), 20, np.uint8)[None])  # shrubland everywhere

    result = build("test_aoi", data_root=tmp_path)
    events = json.loads((result.out_dir / "events.geojson").read_text())
    assert events["features"], "expected at least one change event from the engineered 5 dB HH rise"
    drivers = {f["properties"]["explanation"]["driver"] for f in events["features"]}
    assert "flooded vegetation" in drivers


def test_mixed_catalogue_modes_are_rejected(tmp_path, two_date_stack, monkeypatch):
    import orion.nisar.config as cfg
    dates, _ = two_date_stack
    monkeypatch.setattr(cfg, "MANIFEST_DIR", tmp_path)
    (tmp_path / "test_aoi.json").write_text(json.dumps({
        "track": "001A_001", "dates": {
            dates[0]: {"mode": "DHDH_M", "maturity": "PROVISIONAL"},
            dates[1]: {"mode": "QPDH_A", "maturity": "PROVISIONAL"},
        },
    }))
    with pytest.raises(ValueError, match="mode|cohort|compatible"):
        build("test_aoi", data_root=tmp_path)


def test_same_config_different_polarization_mode_is_accepted(tmp_path, two_date_stack, monkeypatch):
    """A dual-pol (DHDH_M) and quad-pol (QPDH_A) product sharing the same grid-config number ("2005", say)
    DO share the same grid in practice (verified against real Gandak data in docs/lanes/DATA.md) -- unlike
    the mismatched-config case above, build() must accept this rather than rejecting by polarization label."""
    import orion.nisar.config as cfg
    dates, _ = two_date_stack
    monkeypatch.setattr(cfg, "MANIFEST_DIR", tmp_path)
    (tmp_path / "test_aoi.json").write_text(json.dumps({
        "track": "001A_001", "dates": {
            dates[0]: {"mode": "DHDH_M", "config": "2005", "maturity": "PROVISIONAL"},
            dates[1]: {"mode": "QPDH_A", "config": "2005", "maturity": "PROVISIONAL"},
        },
    }))
    result = build("test_aoi", data_root=tmp_path)
    assert result.summary["dates"] == dates


def _aoi_cfg(**extra):
    cfg = {"bbox": (0, 0, 1, 1), "track": "001A_001", "exclude_dates": [], "dry_ref": (),
           "display_res_m": 20, "stretch": False, "story": "test"}
    cfg.update(extra)
    return cfg


def _flood_stack(tmp_path, dates, flood_idx):
    """Land at -8 dB everywhere, plus a 10x10 patch that turns to open water (-24 dB) on flood_idx dates.
    A tiny always-water strip keeps the Otsu threshold bimodal on every date."""
    stack_dir = tmp_path / "test_aoi" / "stack"
    for i, d in enumerate(dates):
        hh = np.full((40, 40), -8.0, np.float32)
        hh[:, :3] = -25.0
        if i in flood_idx:
            hh[10:20, 10:20] = -24.0
        _write_stack(stack_dir / f"001A_001_{d.replace('-', '')}.tif", hh, np.full((40, 40), -18.0, np.float32))


def test_change_pairs_across_mission_gap_are_flagged(tmp_path, monkeypatch):
    import orion.nisar.config as cfg
    monkeypatch.setitem(cfg.AOIS, "test_aoi", _aoi_cfg())
    dates = ["2026-07-06", "2026-08-23", "2026-09-04"]  # 07-06 -> 08-23 spans the 07-27..08-10 outage
    _flood_stack(tmp_path, dates, flood_idx={1})
    summary = build("test_aoi", data_root=tmp_path).summary
    first, second = summary["changes"]
    assert first["spans_gap"] is True and "outage" in first["gap_reason"]
    assert second["spans_gap"] is False and second["gap_reason"] is None
    events = json.loads((tmp_path / "test_aoi" / "products" / "events.geojson").read_text())
    by_pair = {(f["properties"]["date_a"], f["properties"]["spans_gap"]) for f in events["features"]}
    assert ("2026-07-06", True) in by_pair


def test_event_water_before_after_fires_flooding_and_receding(tmp_path, monkeypatch):
    import orion.nisar.config as cfg
    monkeypatch.setitem(cfg.AOIS, "test_aoi", _aoi_cfg())
    dates = ["2026-09-04", "2026-09-16", "2026-09-28"]
    _flood_stack(tmp_path, dates, flood_idx={1})
    build("test_aoi", data_root=tmp_path)
    events = json.loads((tmp_path / "test_aoi" / "products" / "events.geojson").read_text())
    by_date = {f["properties"]["date_b"]: f["properties"] for f in events["features"]}
    flood, recede = by_date["2026-09-16"], by_date["2026-09-28"]
    assert flood["water_before_frac"] == 0.0 and flood["water_after_frac"] == 1.0
    assert flood["explanation"]["driver"] == "flooding"
    assert recede["explanation"]["driver"] == "water receding"
    for props in (flood, recede):
        expl = props["explanation"]
        assert isinstance(expl["because"], list) and all(isinstance(b, str) for b in expl["because"])
        assert isinstance(expl["cant_tell"], list) and all(isinstance(c, str) for c in expl["cant_tell"])


def test_build_defaults_to_configured_analysis_dates(tmp_path, monkeypatch):
    import orion.nisar.config as cfg
    dates = ["2026-06-01", "2026-06-13", "2026-06-25"]
    monkeypatch.setitem(cfg.AOIS, "test_aoi", _aoi_cfg(analysis_dates=dates[:2] + ["2026-12-31"]))
    monkeypatch.setattr(cfg, "MANIFEST_DIR", tmp_path)
    (tmp_path / "test_aoi.json").write_text(json.dumps({"track": "001A_001", "dates": {
        dates[0]: {"config": "2005"}, dates[1]: {"config": "2005"}, dates[2]: {"config": "4005"}}}))
    _flood_stack(tmp_path, dates, flood_idx=set())
    result = build("test_aoi", data_root=tmp_path)  # would raise "incompatible cohort" over all three dates
    assert result.summary["dates"] == dates[:2]
    assert result.summary["provenance"]["selected_dates"] == dates[:2]
    assert result.summary["provenance"]["omitted_dates"] == dates[2:]


def test_gandak_config_has_analysis_cohort_of_one_config():
    from orion.nisar.config import aoi, manifest
    gandak = aoi("nepal_gandak")
    assert gandak["analysis_dates"] == ["2026-07-06", "2026-08-23", "2026-09-04", "2026-09-16",
                                        "2026-09-28", "2026-10-10"]
    man = manifest("nepal_gandak")["dates"]
    assert {man[d]["config"] for d in gandak["analysis_dates"]} == {"2005"}


def _write_worldcover(tmp_path, ref, codes):
    with rasterio.open(ref) as r:
        profile = {"driver": "GTiff", "dtype": "uint8", "count": 1, "height": r.height, "width": r.width,
                   "crs": r.crs, "transform": r.transform, "nodata": 0}
    wc_path = tmp_path / "test_aoi" / "context" / "worldcover.tif"
    wc_path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(wc_path, "w", **profile) as dst:
        dst.write(codes[None])


def test_water_rules_off_drops_water_drivers_and_fv(tmp_path, two_date_stack, monkeypatch):
    """Same flooded-vegetation evidence as above, but on an AOI where radar-dark is not water (dry grass, lava,
    wet snow): no water-based driver, no flooded-vegetation layer, and the summary says why."""
    import orion.nisar.config as cfg
    dates, paths = two_date_stack
    cfg.AOIS["test_aoi"].update({"water_rules": False, "water_rules_why": "test: dark is not water"})
    with rasterio.open(paths[1]) as r:
        profile, hh, hv = r.profile, r.read(1), r.read(2)
    with rasterio.open(paths[1], "w", **profile) as dst:
        dst.write(np.stack([hh + 5.0, hv]))
    _write_worldcover(tmp_path, paths[0], np.full((24, 24), 20, np.uint8))
    result = build("test_aoi", data_root=tmp_path)
    drivers = set(result.summary["driver_km2"])
    assert drivers and not drivers & {"flooding", "water receding", "flooded vegetation"}
    assert result.summary["fv_km2"] == {} and "water rules off" in result.reason and result.summary["water_rules"] is False


def test_burn_counts_only_forest_when_worldcover_exists(tmp_path, two_date_stack):
    """HV drops 5 dB everywhere; only the half mapped as trees counts as possible burn scar (grass curing isn't)."""
    dates, paths = two_date_stack
    with rasterio.open(paths[1]) as r:
        profile, hh, hv = r.profile, r.read(1), r.read(2)
    with rasterio.open(paths[1], "w", **profile) as dst:
        dst.write(np.stack([hh, hv - 5.0]))
    codes = np.full((24, 24), 30, np.uint8)
    codes[:, :12] = 10
    _write_worldcover(tmp_path, paths[0], codes)
    result = build("test_aoi", data_root=tmp_path)
    px_km2 = 20 * 20 / 1e6
    assert result.summary["burn_km2"][dates[1]] == pytest.approx(24 * 12 * px_km2)


def test_melt_layer_flags_wet_snow_only_on_snow_ice(tmp_path, two_date_stack):
    """HH falls 5 dB everywhere after the dry-snow reference pass; only the half mapped as snow/ice counts as
    wet snow, and the reference pass itself never gets a melt layer."""
    import orion.nisar.config as cfg
    dates, paths = two_date_stack
    cfg.AOIS["test_aoi"]["melt_ref"] = [dates[0]]
    with rasterio.open(paths[1]) as r:
        profile, hh, hv = r.profile, r.read(1), r.read(2)
    with rasterio.open(paths[1], "w", **profile) as dst:
        dst.write(np.stack([hh - 5.0, hv]))
    codes = np.full((24, 24), 60, np.uint8)
    codes[:12, :] = 70
    _write_worldcover(tmp_path, paths[0], codes)
    result = build("test_aoi", data_root=tmp_path)
    px_km2 = 20 * 20 / 1e6
    assert result.summary["melt_km2"] == {dates[1]: pytest.approx(12 * 24 * px_km2)}
    assert result.summary["provenance"]["melt_ref"] == [dates[0]]
    assert (result.out_dir / f"melt_{dates[1]}.tif").exists() and not (result.out_dir / f"melt_{dates[0]}.tif").exists()


def test_store_min_event_size_keeps_counts_but_drops_small_regions(tmp_path, two_date_stack):
    import orion.nisar.config as cfg
    dates, paths = two_date_stack
    with rasterio.open(paths[1]) as r:
        profile, hh, hv = r.profile, r.read(1), r.read(2)
    with rasterio.open(paths[1], "w", **profile) as dst:
        dst.write(np.stack([hh + 5.0, hv]))
    full = build("test_aoi", data_root=tmp_path).summary
    assert full["n_events"] >= 1 and "events_stored_min_km2" not in full
    cfg.AOIS["test_aoi"]["store_min_event_km2"] = 10.0  # bigger than the whole 24x24 test scene
    result = build("test_aoi", data_root=tmp_path)
    stored = json.loads((result.out_dir / "events.geojson").read_text())["features"]
    assert stored == [] and result.summary["n_events"] == full["n_events"]
    assert result.summary["events_stored_min_km2"] == 10.0 and result.summary["driver_km2"] == full["driver_km2"]


def test_simplified_outline_drops_pixel_staircase_at_high_latitude():
    """A 20 m pixel staircase at 64°N: one-pixel simplification removes most vertices, keeps the area within 5%."""
    import math
    from shapely.geometry import Polygon, shape
    from orion.nisar.build import _simplified
    dy, dx = 20 / 111_320, 20 / (111_320 * math.cos(math.radians(64)))
    pts = [(-16.0 + i * dx, 64.0 + i * dy) for i in range(40)]
    ring = [p for i, (x, y) in enumerate(pts) for p in ((x, y), (x + dx, y))] + [(-16.0 + 40 * dx, 64.0), (-16.0, 64.0)]
    poly = Polygon(ring)
    out = shape(_simplified({"type": "Polygon", "coordinates": [list(poly.exterior.coords)]}, 20))
    assert len(out.exterior.coords) < len(poly.exterior.coords) / 4
    assert abs(out.area - poly.area) / poly.area < 0.05
