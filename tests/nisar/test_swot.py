# Generated with AI assistance (Claude) — pending human review
import gzip
from datetime import datetime

import h5py
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from orion.nisar import swot
from orion.nisar.water3d import KIND_CODE, build

FILL = np.float32(9.96921e36)


def _bowl(n=60, rim=110.0, floor=100.0):
    yy, xx = np.mgrid[0:n, 0:n]
    r = np.hypot(yy - n / 2 + 0.5, xx - n / 2 + 0.5)
    return (floor + (rim - floor) * np.clip(r / (n / 2), 0, 1)).astype(np.float64)


def write_swot(path, wse=105.0, bad_cell=(0, 0)):
    """A 6x6 100 m SWOT raster over the test grid (UTM 45N, y stored south -> north like the real product)."""
    x = 330050.0 + 100.0 * np.arange(6)
    y = 3109450.0 + 100.0 * np.arange(6)
    with h5py.File(path, "w") as f:
        f.attrs["utm_zone_num"] = np.array([45])
        f.attrs["mgrs_latitude_band"] = b"R"
        f["x"], f["y"] = x, y
        def var(name, value):
            d = f.create_dataset(name, data=np.full((6, 6), value, np.float32))
            d.attrs["_FillValue"] = np.array([FILL])
            return d
        var("wse", wse)
        var("wse_uncert", 0.1)
        q = var("wse_qual", 0.0)
        q[bad_cell] = 3.0  # "bad": must be ignored
        var("water_frac", 1.0)
        f["wse"][5, 5] = FILL  # missing cell (row 5 = northernmost)
    return path


def test_granule_names_and_nearest(tmp_path):
    d = tmp_path / "context" / "swot"
    d.mkdir(parents=True)
    for name in ("SWOT_L2_HR_Raster_100m_UTM45R_N_x_x_x_056_551_101F_20260930T110223_20260930T110244_PID0_01.nc",
                 "SWOT_L2_HR_Raster_100m_UTM44R_N_x_x_x_057_314_054F_20261012T201847_20261012T201908_PID0_01.nc"):
        (d / name).write_bytes(b"")
    gs = swot.granules(tmp_path)
    assert [g["time"] for g in gs] == [datetime(2026, 9, 30, 11, 2, 23), datetime(2026, 10, 12, 20, 18, 47)]
    g, gap = swot.nearest(gs, "2026-09-28")
    assert g["time"].day == 30 and gap == 2
    assert swot.nearest(gs, "2026-09-16") == (None, 14)  # too far apart: a flood moves metres in two weeks
    assert swot.nearest([], "2026-09-16") == (None, None)


def test_quality_and_water_filters(tmp_path):
    p = write_swot(tmp_path / "s.nc")
    tr = from_origin(330000, 3110000, 10, 10)
    wse, unc = swot.on_grid(p, tr, "EPSG:32645", (60, 60))
    # bad_cell (0, 0) is the southernmost-west cell -> bottom-left 10x10 block of the grid; missing (5, 5) -> top-right
    assert np.isnan(wse[50:, :10]).all() and np.isnan(wse[:10, 50:]).all()
    assert np.nanmin(wse) == pytest.approx(105.0) and np.isfinite(wse).sum() == 34 * 100
    assert np.nanmax(unc) == pytest.approx(0.1)


@pytest.fixture()
def built(tmp_path):
    aoi = tmp_path / "nepal_gandak"
    (aoi / "context" / "swot").mkdir(parents=True)
    (aoi / "products").mkdir()
    tr = from_origin(330000, 3110000, 10, 10)
    prof = dict(driver="GTiff", count=1, height=60, width=60, crs="EPSG:32645", transform=tr)
    dem = _bowl().astype("float32")
    with rasterio.open(aoi / "context" / "dem_glo30.tif", "w", dtype="float32", nodata=np.nan, **prof) as d:
        d.write(dem, 1)
    for date in ("2026-06-20", "2026-07-02"):
        with rasterio.open(aoi / "products" / f"water_{date}.tif", "w", dtype="uint8", nodata=255, **prof) as d:
            d.write(np.where(dem <= 103.0, 1, 0).astype("uint8"), 1)
    # SWOT one day after the 20 Jun pass sees the flood surface at 105 m: 2-5 m deep in a bowl with a 100 m floor
    write_swot(aoi / "context" / "swot" /
               "SWOT_L2_HR_Raster_100m_UTM45R_N_x_x_x_001_002_003F_20260621T050000_20260621T050020_PID0_01.nc")
    return aoi, build(aoi), dem


def test_swot_level_and_depth_replace_the_shoreline_guess(built):
    aoi, idx, dem = built
    s = idx["dates"]["2026-06-20"]["swot"]
    assert idx["swot"]["granules"][0]["time_utc"] == "2026-06-21T05:00:00Z"
    assert s["gap_days"] == 1 and s["new_water_covered_share"] > 0.9
    # depth = 105 - ground; flood is within ground <= 103 -> every measured depth >= 2 m
    assert s["new_water_depth"]["percentiles_m"]["p5"] >= 2.0 - 1e-6
    assert s["new_water_depth"]["share_deeper_than_accuracy"] == 1.0 and s["new_water_depth"]["share_below_ground"] == 0
    # FwDET put the level at the ~103 m shoreline, SWOT measured 105 m -> FwDET ~2 m low
    assert s["fwdet_level_error_m"]["median"] == pytest.approx(2.0, abs=0.6)
    meta = idx["dates"]["2026-06-20"]
    v = np.frombuffer(gzip.decompress((aoi / "products" / "water3d" / meta["file"]).read_bytes()),
                      np.float32)[: meta["vertices"] * 5].reshape(-1, 5)
    new = v[:, 4] == KIND_CODE["new"]
    assert np.median(v[new, 2]) == pytest.approx(105.0, abs=0.01)  # drawn at SWOT's level
    assert np.median(v[new, 3]) > 2.0  # real depths, not the "not resolvable" code


def test_pass_without_nearby_swot_keeps_the_old_rule(built):
    _, idx, _ = built
    assert idx["dates"]["2026-07-02"]["swot"] is None  # SWOT 11 days earlier: not used
