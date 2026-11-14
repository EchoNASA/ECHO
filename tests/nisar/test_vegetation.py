# Generated with AI assistance (Claude) — pending human review
import gzip
import json

import numpy as np
import pytest
import rasterio
from fastapi.testclient import TestClient
from rasterio.transform import Affine, from_origin

from orion.nisar import vegetation as veg
from orion.nisar.api import create_app


def test_quadkeys_match_metas_tile_index():
    # the tiles Meta's own tiles.geojson lists over these AOIs (checked 2026-11-15)
    assert sorted(veg.quadkeys((83.8, 26.85, 84.6, 27.6))) == ["123130333", "123131222", "123132111", "123133000"]
    assert veg.quadkeys((85.15, 27.9, 85.5, 28.25)) == ["123131221"]


def test_aggregate_block_cover_and_canopy_top():
    h = np.zeros((64, 64), np.uint8)
    h[:32, :32] = 20            # full forest, 20 m
    h[:32, 32:48] = 10          # half the cell covered by 10 m trees
    h[32:, :32] = 3             # shrubs under the 5 m tree threshold
    h[32:, 32:] = 255           # no data
    cover, top = veg.aggregate_block(h, 32)
    assert cover[0, 0] == 1.0 and top[0, 0] == 20
    assert cover[0, 1] == 0.5 and top[0, 1] == 10      # top height, not diluted by the open half
    assert cover[1, 0] == 0.0 and np.isnan(top[1, 0])   # shrubs are not trees
    assert np.isnan(cover[1, 1]) and np.isnan(top[1, 1])


def test_heights_only_when_an_independent_map_agrees():
    ok, why = veg.heights_validated({"meta_minus_glad_median_m": -2.0, "meta_height_median_m": 18, "glad_height_median_m": 20})
    assert ok and "agree" in why
    ok, why = veg.heights_validated({"meta_minus_glad_median_m": -9.0, "meta_height_median_m": 19, "glad_height_median_m": 28})
    assert not ok and "GEDI" in why
    assert veg.heights_validated(None)[0] is False


def _mesh(heights):
    cover = np.zeros((4, 4), np.float32)
    cover[1:3, 1:3] = 1.0
    top = np.where(cover > 0, 20.0, np.nan)
    ground = np.full((5, 5), 100.0)
    return veg.veg_mesh(cover, top, ground, Affine(40, 0, 0, 0, -40, 0), [0.5, 0.5], heights=heights)


def test_tree_block_has_a_top_at_canopy_height_and_walls_to_the_ground():
    v, t = _mesh(True)
    top = v[(v[:, 3] > 0) & (v[:, 5] > 0.9) | (v[:, 2] == 120)]
    assert np.isclose(v[:, 2].max(), 120.0) and np.isclose(v[:, 2].min(), 100.0)  # canopy top 100 + 20, wall foot 100
    assert t.size == 4 * 6 + 4 * 2 * 6  # 2x2 top quads + 8 wall quads (2 per side)
    assert t.max() < len(v) and len(top)


def test_extent_only_mode_draws_a_flat_sheet():
    v, t = _mesh(False)
    assert np.allclose(v[:, 2], 100.0) and np.allclose(v[:, 3], 0.0) and t.size == 4 * 6


@pytest.fixture()
def built(tmp_path):
    aoi = tmp_path / "nepal_gandak"
    (aoi / "context").mkdir(parents=True)
    (aoi / "terrain").mkdir()
    (aoi / "terrain" / "terrain.json").write_text(json.dumps(
        {"dem_file": "dem_fabdem.tif", "surface_type": "bare-earth DTM", "source": "FABDEM V1-2 (x)"}))
    # DEM in lon/lat, canopy in Web Mercator, like the real inputs
    with rasterio.open(aoi / "context" / "dem_fabdem.tif", "w", driver="GTiff", count=1, height=40, width=40,
                       dtype="float32", crs="EPSG:4326", transform=from_origin(84.0, 27.01, 0.001, 0.001)) as d:
        d.write(np.full((40, 40), 90.0, np.float32), 1)
    x0, y0 = 9351407.0, 3122000.0  # ~84.005 E, 26.99 N: inside the DEM
    cover = np.zeros((20, 20), np.float32)
    cover[5:15, 5:15] = 0.8
    top = np.where(cover > 0, 18.0, np.nan).astype(np.float32)
    with rasterio.open(veg.canopy_path(aoi), "w", driver="GTiff", count=2, height=20, width=20, dtype="float32",
                       crs="EPSG:3857", nodata=np.nan, transform=from_origin(x0, y0, 38.2, 38.2)) as d:
        d.write(cover, 1)
        d.write(top, 2)
    veg.write_meta(aoi, {"cross_check": {"meta_minus_glad_median_m": -1.5, "meta_height_median_m": 18,
                                         "glad_height_median_m": 19.5}})
    return tmp_path, aoi, veg.build_mesh(aoi)


def test_build_mesh_and_api(built):
    root, aoi, idx = built
    assert idx["heights_shown"] is True and idx["ground"] == "FABDEM V1-2"
    v = np.frombuffer(gzip.decompress((veg.veg_dir(aoi) / "trees.bin").read_bytes()), np.float32)
    v = v[: idx["vertices"] * 6].reshape(-1, 6)
    assert np.isclose(v[:, 2].max(), 108.0, atol=0.01) and np.isclose(v[:, 2].min(), 90.0, atol=0.01)
    client = TestClient(create_app(data_root=root))
    r = client.get("/api/nisar/nepal_gandak/vegetation")
    assert r.status_code == 200 and r.json()["bin_url"].endswith(f"/vegetation/{idx['version']}.bin")
    b = client.get(r.json()["bin_url"])
    assert b.status_code == 200 and "immutable" in b.headers["Cache-Control"]
    assert client.get("/api/nisar/nepal_gandak/vegetation/000000000000.bin").status_code == 404


def test_refuses_to_stack_trees_on_a_surface_model(built):
    _, aoi, _ = built
    (aoi / "terrain" / "terrain.json").write_text(json.dumps({"dem_file": "dem_fabdem.tif", "surface_type": "DSM"}))
    with pytest.raises(ValueError, match="bare earth"):
        veg.build_mesh(aoi)
