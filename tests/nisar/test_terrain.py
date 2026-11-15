# Generated with AI assistance (Claude) — pending human review
import numpy as np
import pytest
import rasterio
from fastapi.testclient import TestClient
from PIL import Image
from rasterio.transform import from_origin

from orion.nisar.api import create_app
from orion.nisar.terrain import (
    build, decode_terrarium, elevation_at, encode_terrarium, glo30_tiles, load_meta,
)

AOI = "nepal_rasuwa"
BBOX = (85.15, 27.90, 85.50, 28.25)


def test_glo30_tile_names_cover_bbox():
    assert glo30_tiles(BBOX) == ["N27_00_E085_00", "N28_00_E085_00"]
    assert glo30_tiles((85.15, 27.90, 85.50, 27.99)) == ["N27_00_E085_00"]
    assert glo30_tiles((85.15, 27.90, 86.00, 28.00)) == ["N27_00_E085_00"]  # edges exactly on a degree don't spill
    assert glo30_tiles((-0.5, -0.5, 0.5, 0.5)) == ["S01_00_W001_00", "S01_00_E000_00", "N00_00_W001_00", "N00_00_E000_00"]


@pytest.mark.parametrize("h", [-430.2, 0.0, 1389.37, 7216.21, 8848.86])
def test_terrarium_roundtrip_within_quantisation(h):
    arr = np.array([[h, h + 0.001], [h - 255.999, h + 0.5]])
    assert np.abs(decode_terrarium(encode_terrarium(arr)) - arr).max() <= 1 / 512 + 1e-9


@pytest.fixture()
def terrain_root(tmp_path):
    """Synthetic 0.5°×0.5° DEM (a ramp + a peak) laid out like a real AOI dir, terrain built without network."""
    aoi_dir = tmp_path / AOI
    (aoi_dir / "context").mkdir(parents=True)
    n, res = 600, 0.5 / 600
    yy, xx = np.mgrid[0:n, 0:n]
    dem = (800 + 6 * xx + 2000 * np.exp(-((xx - 400) ** 2 + (yy - 200) ** 2) / 4000.0)).astype("float32")
    dem[0:5, 0:5] = np.nan  # a void, as real GLO-30 tiles can have
    with rasterio.open(aoi_dir / "context" / "dem_glo30.tif", "w", driver="GTiff", dtype="float32", count=1,
                       height=n, width=n, crs="EPSG:4326", transform=from_origin(85.1, 28.3, res, res), nodata=np.nan) as dst:
        dst.write(dem, 1)
    meta = build(aoi_dir, BBOX, fetch=False)
    return tmp_path, meta, dem


def test_build_writes_versioned_metadata_and_tiles(terrain_root):
    root, meta, dem = terrain_root
    assert load_meta(root / AOI) == meta
    assert meta["encoding"] == "terrarium" and len(meta["version"]) == 12
    assert meta["surface_epoch"] == "2011-2015" and "Copernicus" in meta["attribution"]
    assert meta["elev_min_m"] == pytest.approx(float(np.nanmin(dem)), abs=0.1)
    assert sum(meta["tiles"].values()) == len(list((root / AOI / "terrain" / "tiles").rglob("*.png")))
    # no tile may contain the sea-level/nodata fill that would draw cliffs: every pixel decodes inside the DEM range
    for p in (root / AOI / "terrain" / "tiles").rglob("*.png"):
        h = decode_terrarium(np.array(Image.open(p)))
        assert h.min() >= meta["elev_min_m"] - 1 and h.max() <= meta["elev_max_m"] + 1


def test_point_elevation_is_the_source_value(terrain_root):
    root, _, dem = terrain_root
    lon, lat = 85.1 + (123 + 0.5) / 1200, 28.3 - (45 + 0.5) / 1200
    assert elevation_at(root / AOI, lon, lat) == pytest.approx(float(dem[45, 123]), abs=0.05)
    assert elevation_at(root / AOI, 10.0, 10.0) is None
    assert elevation_at(root / AOI, 85.1 + 1 / 2400, 28.3 - 1 / 2400) is None  # inside the void


def test_api_serves_terrain_with_versioned_immutable_tiles(terrain_root):
    root, meta, dem = terrain_root
    client = TestClient(create_app(data_root=root))
    r = client.get(f"/api/nisar/{AOI}/terrain")
    assert r.status_code == 200 and r.headers["Cache-Control"] == "no-store"
    body = r.json()
    assert body["tiles_url"] == f"/api/nisar/{AOI}/terrain/{meta['version']}/{{z}}/{{x}}/{{y}}.png"

    z, tiles = max((int(k), v) for k, v in meta["tiles"].items())
    tile = next((root / AOI / "terrain" / "tiles" / str(z)).rglob("*.png"))
    x, y = tile.parent.name, tile.stem
    r = client.get(f"/api/nisar/{AOI}/terrain/{meta['version']}/{z}/{x}/{y}.png")
    assert r.status_code == 200 and r.content == tile.read_bytes()
    assert r.headers["Cache-Control"] == "public, max-age=31536000, immutable"
    assert r.headers["X-Echo-Data-Mode"]

    assert client.get(f"/api/nisar/{AOI}/terrain/000000000000/{z}/{x}/{y}.png").status_code == 404  # stale version
    assert client.get(f"/api/nisar/{AOI}/terrain/{meta['version']}/{z}/0/0.png").status_code == 404  # no coverage

    p = client.get(f"/api/nisar/{AOI}/terrain/point", params={"lon": 85.1 + 123.5 / 1200, "lat": 28.3 - 45.5 / 1200})
    assert p.status_code == 200 and p.json()["elevation_m"] == pytest.approx(float(dem[45, 123]), abs=0.05)
    assert client.get(f"/api/nisar/{AOI}/terrain/point", params={"lon": 10, "lat": 10}).status_code == 404


def test_api_terrain_absent_or_unknown_aoi_is_404(tmp_path):
    client = TestClient(create_app(data_root=tmp_path))
    assert client.get("/api/nisar/nepal_gandak/terrain").status_code == 404
    assert client.get("/api/nisar/..%2F..%2Fetc/terrain").status_code == 404
    assert client.get("/api/nisar/not_an_aoi/terrain/abc/1/1/1.png").status_code == 404


def test_api_serves_cband_comparison_only_when_built(terrain_root):
    root, _, _ = terrain_root
    client = TestClient(create_app(data_root=root))
    assert client.get(f"/api/nisar/{AOI}/cband").json() is None
    (root / AOI / "products").mkdir(exist_ok=True)
    (root / AOI / "products" / "cband_compare.json").write_text('{"burn_km2": 1.5}')
    assert client.get(f"/api/nisar/{AOI}/cband").json() == {"burn_km2": 1.5}
    assert client.get("/api/nisar/..%2F..%2Fetc/cband").status_code == 404


def test_generated_checkpoints_and_images_are_served_by_id_only(terrain_root, monkeypatch):
    import json as _json
    import orion.nisar.config as cfg
    root, _, _ = terrain_root
    monkeypatch.setitem(cfg.AOIS, AOI, {**cfg.AOIS.get(AOI, {}), "checkpoints": []})
    prod = root / AOI / "products"
    (prod / "checkpoints").mkdir(parents=True, exist_ok=True)
    (prod / "checkpoints.json").write_text(_json.dumps([{"id": "x-cp1", "rank": 1, "bbox": [85, 28, 85.1, 28.1]}]))
    (prod / "checkpoints" / "x-cp1_s2_after.png").write_bytes(b"\x89PNG fake")
    assert [c["id"] for c in cfg.checkpoints(AOI, root)] == ["x-cp1"]
    client = TestClient(create_app(data_root=root))
    r = client.get(f"/api/nisar/{AOI}/checkpoints/x-cp1/s2_after.png")
    assert r.status_code == 200 and r.content == b"\x89PNG fake" and r.headers["content-type"] == "image/png"
    assert client.get(f"/api/nisar/{AOI}/checkpoints/x-cp1/s2_before.png").status_code == 404   # not built
    assert client.get(f"/api/nisar/{AOI}/checkpoints/x-cp9/s2_after.png").status_code == 404   # unknown id
    assert client.get(f"/api/nisar/{AOI}/checkpoints/x-cp1/..%2Fsummary.png").status_code == 404


def test_fire_compare_served_when_built(terrain_root):
    root, _, _ = terrain_root
    client = TestClient(create_app(data_root=root))
    assert client.get(f"/api/nisar/{AOI}/fire-compare").json() is None
    (root / AOI / "products" / "fire_compare").mkdir(parents=True, exist_ok=True)
    (root / AOI / "products" / "fire_compare.json").write_text('{"both_km2": 3}')
    (root / AOI / "products" / "fire_compare" / "agreement.png").write_bytes(b"png")
    assert client.get(f"/api/nisar/{AOI}/fire-compare").json() == {"both_km2": 3}
    assert client.get(f"/api/nisar/{AOI}/fire-compare/agreement.png").content == b"png"
    assert client.get(f"/api/nisar/{AOI}/fire-compare/summary.png").status_code == 404


def test_optical_water_served_when_built(terrain_root):
    root, _, _ = terrain_root
    client = TestClient(create_app(data_root=root))
    assert client.get(f"/api/nisar/{AOI}/optical-water").json() is None
    (root / AOI / "products").mkdir(parents=True, exist_ok=True)
    (root / AOI / "products" / "optical_water.json").write_text('{"series": {"2026-10-19": {"water_km2": 13}}}')
    assert client.get(f"/api/nisar/{AOI}/optical-water").json()["series"]["2026-10-19"]["water_km2"] == 13
