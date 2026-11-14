# Generated with AI assistance (Claude) — pending human review
import numpy as np
import rasterio
from rasterio.transform import from_origin

from orion.nisar.water_screen import (
    SHADOW_LIKELY, SLOPE_MAX_DEG, Screen, _worldcover_tiles, load_screen, permanent_water_on_grid, slope_on_grid,
)

UTM = "EPSG:32645"
GRID = from_origin(330000, 3110000, 10, 10)  # 10 m UTM grid, 200×200 px, inside the DEM below
SHAPE = (200, 200)


def _write(path, arr, transform, crs, nodata):
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", driver="GTiff", dtype=arr.dtype, count=1, height=arr.shape[0], width=arr.shape[1],
                       crs=crs, transform=transform, nodata=nodata) as dst:
        dst.write(arr[None])


def _dem_west_flat_east_steep(path):
    """DEM in UTM: flat (1000 m) west half, a 30° slope rising eastward in the east half."""
    n, res = 400, 10.0
    x = np.arange(n) * res
    row = np.where(x < 2000, 1000.0, 1000.0 + (x - 2000) * np.tan(np.radians(30)))
    _write(path, np.tile(row, (n, 1)).astype("float32"), from_origin(329000, 3111000, res, res), UTM, np.nan)


def test_worldcover_tiles():
    assert _worldcover_tiles((85.1, 27.85, 85.55, 28.3)) == ["N27E084"]
    assert _worldcover_tiles((86.9, 29.9, 87.1, 30.1)) == ["N27E084", "N27E087", "N30E084", "N30E087"]


def test_slope_on_grid_matches_geometry(tmp_path):
    _dem_west_flat_east_steep(tmp_path / "dem.tif")
    s = slope_on_grid(tmp_path / "dem.tif", GRID, UTM, SHAPE)
    assert np.nanmedian(s[:, :80]) < 1           # flat west (grid x 330000-330800 = dem x 1000-1800 m)
    assert abs(np.nanmedian(s[:, 120:]) - 30) < 1  # 30° east (dem x >= 2200 m)


def test_screen_turns_water_on_slopes_into_shadow_unless_worldcover_water():
    slope = np.array([[0.0, 5.0, SLOPE_MAX_DEG, 25.0, 40.0, np.nan]], np.float32)
    mask = np.array([[1, 1, 1, 1, 1, 1]], np.uint8)
    out = Screen(slope, None).apply(mask)
    assert out.tolist() == [[1, 1, 1, SHADOW_LIKELY, SHADOW_LIKELY, SHADOW_LIKELY]]
    perm = np.array([[False, False, False, False, True, False]])
    assert Screen(slope, perm).apply(mask).tolist() == [[1, 1, 1, SHADOW_LIKELY, 1, SHADOW_LIKELY]]
    # land and nodata are never touched
    assert Screen(slope, None).apply(np.array([[0, 255, 0, 0, 255, 0]], np.uint8)).tolist() == [[0, 255, 0, 0, 255, 0]]


def test_permanent_water_reprojection_keeps_zero_as_land(tmp_path):
    pw = np.zeros((100, 100), np.uint8)
    pw[40:60, :] = 1
    pw[0:5, 0:5] = 255
    lon0, lat0 = rasterio.warp.transform(UTM, "EPSG:4326", [330000], [3110000])
    _write(tmp_path / "pw.tif", pw, from_origin(lon0[0] - 0.005, lat0[0] + 0.005, 0.0001, 0.0001), "EPSG:4326", 255)
    got = permanent_water_on_grid(tmp_path / "pw.tif", GRID, UTM, SHAPE)
    assert 0 < got.mean() < 0.5  # a band of water, not "everything is water" (the original nodata bug)


def test_style_renders_shadow_class_and_can_draw_it_alone():
    from orion.nisar.style import render
    codes = np.array([[0, 1, 2, 255]], np.uint8)
    rgb, alpha = render("water", codes)
    assert alpha.tolist() == [[0, 255, 255, 0]] and tuple(rgb[:, 0, 2]) == (0x6E, 0x63, 0x78)
    _, alpha = render("water", codes, only_codes={2})  # 3D view: open water is drawn as a surface instead
    assert alpha.tolist() == [[0, 0, 255, 0]]


def test_load_screen_none_without_dem(tmp_path):
    assert load_screen(tmp_path, GRID, UTM, SHAPE) is None
