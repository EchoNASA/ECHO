# Generated with AI assistance (Claude) — pending human review
import gzip
import json

import numpy as np
import pytest
import rasterio
from fastapi.testclient import TestClient
from rasterio.transform import from_origin

from orion.nisar.api import create_app
from orion.nisar.water3d import KIND_CODE, build, load_index, mesh, water_levels
from orion.nisar.water_screen import PW_SNOW, PW_WATER

AOI = "nepal_rasuwa"


def _bowl(n=60, rim=110.0, floor=100.0):
    """Square-ish bowl: ground rises linearly from `floor` at the centre to `rim` at radius n/2."""
    yy, xx = np.mgrid[0:n, 0:n]
    r = np.hypot(yy - n / 2 + 0.5, xx - n / 2 + 0.5)
    return (floor + (rim - floor) * np.clip(r / (n / 2), 0, 1)).astype(np.float64)


def test_new_water_fills_to_its_shoreline_level():
    dem = _bowl()
    water = dem <= 104.0  # a flood filling the bowl up to ~104 m
    level, depth, kind, bodies = water_levels(water, dem, np.zeros(dem.shape, np.uint8))
    assert len(bodies) == 1 and bodies[0]["kind"] == "new"
    # level ≈ shoreline elevation (~104 m) everywhere; depth = level - ground, deepest at the centre (~4 m)
    assert np.nanmedian(level[water]) == pytest.approx(104.0, abs=0.6)
    assert np.nanmax(depth[water]) == pytest.approx(4.0, abs=0.7)
    assert np.nanmin(depth[water]) >= 0
    assert np.isnan(depth[~water]).all()


def test_permanent_water_has_dem_surface_and_no_invented_depth():
    dem = _bowl()
    water = dem <= 104.0
    flags = np.where(water, PW_WATER, 0).astype(np.uint8)
    level, depth, kind, bodies = water_levels(water, dem, flags)
    assert bodies[0]["kind"] == "permanent"
    np.testing.assert_allclose(level[water], dem[water])
    assert (depth[water] == -1).all() and bodies[0]["depth_max_m"] is None


def test_water_on_mapped_snow_is_flagged():
    dem = _bowl()
    water = dem <= 104.0
    level, depth, kind, bodies = water_levels(water, dem, np.where(water, PW_SNOW, 0).astype(np.uint8))
    assert bodies[0]["kind"] == "snow" and (kind[water] == KIND_CODE["snow"]).all()


def test_two_bodies_never_borrow_each_others_shoreline():
    dem = np.full((40, 80), 200.0)
    dem[:, :40] = _bowl(40, rim=110, floor=100)   # low basin
    dem[:, 40:] = _bowl(40, rim=510, floor=500)   # high basin
    water = np.zeros(dem.shape, bool)
    water[15:25, 15:25] = True
    water[15:25, 55:65] = True
    level, depth, _, bodies = water_levels(water, dem, np.zeros(dem.shape, np.uint8))
    assert np.nanmax(level[:, :40]) < 120 and np.nanmin(level[:, 40:][water[:, 40:]]) > 490
    assert np.nanmax(depth[water]) < 20


def test_flood_beside_a_river_takes_its_level_from_the_land_shore_not_the_river():
    # cols 0-9 permanent river at 95 m; cols 10-29 flooded floodplain rising 100 -> 102 m; dry land from col 30
    dem = np.tile(np.r_[np.full(10, 95.0), 100 + 0.1 * np.arange(30)], (40, 1))
    water = np.zeros(dem.shape, bool)
    water[:, :30] = True
    flags = np.zeros(dem.shape, np.uint8)
    flags[:, :10] = PW_WATER
    land = ~water
    land[:, 39] = False  # the map's own edge is not a shoreline either
    level, depth, kind, _ = water_levels(water, dem, flags, land=land, pixel_m=20.0)
    assert (kind[:, :10] == KIND_CODE["permanent"]).all() and (depth[:, :10] == -1).all()
    # without the rule, pixels next to the river would take the river's 95-100 m as their waterline (depth ~0)
    assert np.nanmin(level[5:35, 10:30]) > 101.5
    assert depth[20, 10] == pytest.approx(level[20, 10] - 100.0) and depth[20, 10] > 1.5


def test_mesh_shares_corners_and_keeps_layout():
    water = np.zeros((4, 5), bool)
    water[1:3, 1:4] = True  # 2×3 block -> 3×4 corners, 6 quads
    level = np.where(water, 100.0, np.nan)
    depth = np.where(water, 1.0, np.nan)
    kind = np.where(water, KIND_CODE["new"], 255).astype(np.uint8)
    verts, tris = mesh(water, level, depth, kind, from_origin(330000, 3110000, 10, 10), "EPSG:32645", [0.7, 0.4])
    assert verts.shape == (12, 5) and tris.size == 6 * 6
    assert np.allclose(verts[:, 2], 100.0) and np.allclose(verts[:, 3], 1.0)
    assert tris.max() < 12


@pytest.fixture()
def built(tmp_path):
    """AOI dir with a UTM DEM bowl and two dated water masks; water3d built without network."""
    aoi = tmp_path / AOI
    (aoi / "context").mkdir(parents=True)
    (aoi / "products").mkdir()
    tr = from_origin(330000, 3110000, 10, 10)
    prof = dict(driver="GTiff", count=1, height=60, width=60, crs="EPSG:32645", transform=tr)
    dem = _bowl().astype("float32")
    with rasterio.open(aoi / "context" / "dem_glo30.tif", "w", dtype="float32", nodata=np.nan, **prof) as d:
        d.write(dem, 1)
    for date, lvl in (("2026-06-20", 102.0), ("2026-07-02", 108.0)):
        m = np.where(dem <= lvl, 1, 0).astype("uint8")
        with rasterio.open(aoi / "products" / f"water_{date}.tif", "w", dtype="uint8", nodata=255, **prof) as d:
            d.write(m, 1)
    return tmp_path, build(aoi)


def test_build_writes_index_and_binaries(built):
    root, idx = built
    assert load_index(root / AOI) == json.loads(json.dumps(idx))
    assert set(idx["dates"]) == {"2026-06-20", "2026-07-02"} and len(idx["version"]) == 12
    d = idx["dates"]["2026-07-02"]
    blob = gzip.decompress((root / AOI / "products" / "water3d" / d["file"]).read_bytes())
    assert len(blob) == d["vertices"] * 20 + d["indices"] * 4
    assert d["area_km2_by_kind"]["new"] > idx["dates"]["2026-06-20"]["area_km2_by_kind"]["new"]
    assert idx["dates"]["2026-06-20"]["bodies"][0]["below_dem_accuracy"] is True  # <= 2 m deep vs 2 m accuracy
    # 20 Jun: flood ~2 m deep at most -> depth not resolvable, every new-water vertex carries code -2
    v20 = np.frombuffer(gzip.decompress((root / AOI / "products" / "water3d" / "2026-06-20.bin").read_bytes()),
                        np.float32)[: idx["dates"]["2026-06-20"]["vertices"] * 5].reshape(-1, 5)
    assert idx["dates"]["2026-06-20"]["new_water_depth"]["resolved"] is False and (v20[:, 3] == -2).all()
    # 2 Jul: filled to 108 m in a bowl with a 100 m floor -> 56 % deeper than 2 m -> depth shown
    assert idx["dates"]["2026-07-02"]["new_water_depth"]["resolved"] is True


def test_api_serves_water3d(built):
    root, idx = built
    client = TestClient(create_app(data_root=root))
    r = client.get(f"/api/nisar/{AOI}/water3d")
    assert r.status_code == 200 and r.json()["bin_url"].endswith(f"/water3d/{idx['version']}/{{date}}.bin")
    r = client.get(f"/api/nisar/{AOI}/water3d/{idx['version']}/2026-06-20.bin")
    assert r.status_code == 200 and r.headers["Cache-Control"] == "public, max-age=31536000, immutable"
    assert client.get(f"/api/nisar/{AOI}/water3d/000000000000/2026-06-20.bin").status_code == 404
    assert client.get(f"/api/nisar/{AOI}/water3d/{idx['version']}/1999-01-01.bin").status_code == 404
    assert client.get("/api/nisar/nepal_gandak/water3d").status_code == 404
