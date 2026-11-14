# Generated with AI assistance (Claude Code) — reviewed by lane E (orchestrator)
import numpy as np
import rasterio
from rasterio.transform import Affine

from orion.nisar.region_story import sample_region, story

DATES = ["2026-07-06", "2026-07-18", "2026-07-30", "2026-08-11", "2026-08-23", "2026-09-04", "2026-09-16"]


def _kinds(s, kind):
    return [x["text"] for x in s["statements"] if x["kind"] == kind]


def test_flood_that_drains_is_temporary_and_supports_flooding():
    hh = [-8, -8, -16, -18, -9, -8, -8]
    hv = [-15, -15, -21, -22, -15, -15, -15]
    water = [0.0, 0.0, 0.9, 0.85, 0.1, 0.0, 0.0]
    s = story(DATES, hh, hv, water, {"Cropland": 0.8}, {"driver": "flooding"})
    assert s["onset"] == {"date_a": "2026-07-18", "date_b": "2026-07-30", "d_hh": -8.0, "d_hv": -6.0}
    assert s["lasting"] is False and s["move"] == "pulse"
    assert s["consistency"] == "supports"
    assert any("did not last" in t for t in _kinds(s, "measured"))
    assert any("90%" in t for t in _kinds(s, "measured"))
    assert any("80% cropland" in t.lower() for t in _kinds(s, "reported"))
    assert _kinds(s, "hypothesis")


def test_lasting_rise_questions_a_flood_driver():
    hh = [-12, -12, -12, -5, -5, -5, -5]
    s = story(DATES, hh, [-18] * 7, [0.0] * 7, {}, {"driver": "flooding"})
    assert s["lasting"] is True and s["consistency"] == "questions"


def test_change_on_last_pass_is_too_early_to_tell():
    hh = [-10, -10, -10, -10, -10, -10, -3]
    s = story(DATES, hh, [-18] * 7, None, None, {"driver": "uncertain"})
    assert s["lasting"] is None
    assert any("too early" in t for t in _kinds(s, "measured"))


def test_few_dates_skip_move_and_nan_safe():
    s = story(DATES[:3], [-10, float("nan"), -4], [-18, -18, -18], None, None, None)
    assert s["move"] is None and s["onset"]["date_a"] == "2026-07-06" and s["onset"]["date_b"] == "2026-07-30"


def _write(path, bands, nodata, dtype):
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.stack(bands).astype(dtype)
    with rasterio.open(path, "w", driver="GTiff", dtype=dtype, count=arr.shape[0], height=arr.shape[1],
                       width=arr.shape[2], crs="EPSG:32645", transform=Affine(20, 0, 500000.0, 0, -20, 3100000.0),
                       nodata=nodata) as dst:
        dst.write(arr)


def test_sample_region_averages_in_linear_power_inside_polygon(tmp_path):
    hh = np.full((20, 20), -20.0)
    hh[:10, :10] = -10.0  # inside the polygon below
    _write(tmp_path / "s.tif", [hh, hh - 8], float("nan"), "float32")
    w = np.zeros((20, 20)); w[:10, :5] = 1
    _write(tmp_path / "w.tif", [w], 255, "uint8")
    lc = np.full((20, 20), 40); lc[:10, :2] = 10
    _write(tmp_path / "lc.tif", [lc], 0, "uint8")
    from pyproj import Transformer
    t = Transformer.from_crs("EPSG:32645", "EPSG:4326", always_xy=True)
    ring = [t.transform(x, y) for x, y in [(500000, 3100000), (500200, 3100000), (500200, 3099800),
                                          (500000, 3099800), (500000, 3100000)]]
    geom = {"type": "Polygon", "coordinates": [ring]}
    out = sample_region(geom, {"2026-07-06": tmp_path / "s.tif"}, {"2026-07-06": tmp_path / "w.tif"},
                        tmp_path / "lc.tif")
    assert abs(out["hh"][0] - -10.0) < 0.05 and abs(out["hv"][0] - -18.0) < 0.05
    assert abs(out["water"][0] - 0.5) < 0.05
    assert abs(out["landcover"]["Cropland"] - 0.8) < 0.05 and abs(out["landcover"]["Tree cover"] - 0.2) < 0.05


def test_short_water_pulse_overrides_single_pair_crop_label():
    dates = ["2026-07-06", "2026-08-23", "2026-09-04", "2026-09-16", "2026-09-28", "2026-10-10"]
    hh = [-10.16, -7.8, -8.01, -7.34, -11.96, -6.82]
    hv = [-16, -15, -15, -15, -21, -15]
    water = [0.07, 0.034, 0.021, 0.006, 0.293, 0.001]
    s = story(dates, hh, hv, water, {"Cropland": 0.7}, {"driver": "crop growth"}, detected=("2026-07-06", "2026-08-23"))
    assert s["water_pulse"] == {"date": "2026-09-28", "peak": 0.293, "before": 0.006, "drained_by": "2026-10-10"}
    assert s["consistency"] == "questions"
    hyp = " ".join(_kinds(s, "hypothesis"))
    assert "flood" in hyp.lower() and "2026-09-28" in hyp and "crop growth" in hyp
    assert any("2026-07-06" in t and "2026-08-23" in t and "flagged" in t for t in _kinds(s, "measured"))
    assert not any("as a 'irregular'" in t for t in _kinds(s, "measured"))
