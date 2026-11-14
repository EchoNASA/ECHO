# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
import json

import numpy as np
import pytest
import rasterio
from fastapi.testclient import TestClient
from rasterio.transform import Affine

from orion.nisar.api import create_app
from orion.nisar.build import build


def _write_stack(path, hh_db, hv_db, crs="EPSG:32645"):
    path.parent.mkdir(parents=True, exist_ok=True)
    stack = np.stack([hh_db, hv_db]).astype(np.float32)
    with rasterio.open(path, "w", driver="GTiff", dtype=stack.dtype, count=2,
                       height=stack.shape[1], width=stack.shape[2], crs=crs,
                       transform=Affine(20, 0, 500000.0, 0, -20, 3100000.0), nodata=float("nan")) as dst:
        dst.write(stack)
        dst.descriptions = ("hh", "hv")


@pytest.fixture
def client(tmp_path, monkeypatch):
    import orion.nisar.config as cfg
    monkeypatch.setitem(cfg.AOIS, "test_aoi", {"bbox": (0, 0, 1, 1), "track": "001A_001", "exclude_dates": [],
                                                "dry_ref": (), "display_res_m": 20, "stretch": False, "story": "t"})
    hh = np.full((30, 30), -10.0, np.float32)
    hv = np.full((30, 30), -18.0, np.float32)
    dates = ["2026-06-01", "2026-06-13", "2026-06-25", "2026-07-07", "2026-07-19", "2026-07-31", "2026-08-12"]
    for d in dates:
        _write_stack(tmp_path / "test_aoi" / "stack" / f"001A_001_{d.replace('-', '')}.tif", hh, hv)
    build("test_aoi", data_root=tmp_path)
    return TestClient(create_app(tmp_path))


def test_aois_lists_test_aoi(client):
    names = [a["name"] for a in client.get("/api/nisar/aois").json()]
    assert "test_aoi" in names


def test_layers_have_legends(client):
    layers = client.get("/api/nisar/layers").json()
    assert "hh" in layers and layers["hh"]["explain"]


def test_summary_route(client):
    s = client.get("/api/nisar/test_aoi/summary").json()
    assert len(s["dates"]) == 7


def test_series_outside_aoi_404(client):
    r = client.get("/api/nisar/test_aoi/series", params={"lon": 90.0, "lat": 45.0})
    assert r.status_code == 404 and r.json()["detail"] == "point outside AOI"


def test_unknown_aoi_404(client):
    assert client.get("/api/nisar/doesnotexist/summary").status_code == 404


def test_unknown_layer_404(client):
    r = client.get("/api/nisar/test_aoi/tiles/notalayer/2026-06-01/10/0/0.png")
    assert r.status_code == 404 and "hh" in r.json()["detail"]


def test_events_route(client):
    r = client.get("/api/nisar/test_aoi/events")
    assert r.status_code == 200 and r.json()["type"] == "FeatureCollection"


def test_display_range_route(tmp_path, monkeypatch):
    import orion.nisar.config as cfg
    monkeypatch.setitem(cfg.AOIS, "grad_aoi", {"bbox": (0, 0, 1, 1), "track": "001A_001", "exclude_dates": [],
                                                "dry_ref": (), "display_res_m": 20, "stretch": False, "story": "t"})
    hh = np.tile(np.linspace(-15.0, -1.0, 40, dtype=np.float32), (40, 1))
    hv = hh - 8.0
    for d in ["2026-06-01", "2026-06-13"]:
        _write_stack(tmp_path / "grad_aoi" / "stack" / f"001A_001_{d.replace('-', '')}.tif", hh, hv)
    c = TestClient(create_app(tmp_path))
    r = c.get("/api/nisar/grad_aoi/display-range").json()
    assert -15.0 <= r["hh"][0] < -14.0 and -2.0 < r["hh"][1] <= -1.0
    assert r["hv"][0] < r["hh"][0]
    assert r["base_date"] in ("2026-06-01", "2026-06-13")
    assert c.get("/api/nisar/doesnotexist/display-range").status_code == 404


def test_region_story_route(tmp_path, monkeypatch):
    import orion.nisar.config as cfg
    monkeypatch.setitem(cfg.AOIS, "chg_aoi", {"bbox": (0, 0, 1, 1), "track": "001A_001", "exclude_dates": [],
                                               "dry_ref": (), "display_res_m": 20, "stretch": False, "story": "t"})
    dates = ["2026-06-01", "2026-06-13", "2026-06-25", "2026-07-07", "2026-07-19", "2026-07-31", "2026-08-12"]
    for i, d in enumerate(dates):
        hh = np.full((40, 40), -10.0, np.float32)
        if i >= 3:
            hh[5:25, 5:25] = -3.0
        _write_stack(tmp_path / "chg_aoi" / "stack" / f"001A_001_{d.replace('-', '')}.tif", hh, hh - 8)
    build("chg_aoi", data_root=tmp_path)
    c = TestClient(create_app(tmp_path))
    n = len(c.get("/api/nisar/chg_aoi/events").json()["features"])
    assert n >= 1
    s = c.get("/api/nisar/chg_aoi/regions/0/story").json()
    assert s["onset"]["date_a"] == "2026-06-25" and s["onset"]["date_b"] == "2026-07-07"
    assert s["lasting"] is True and len(s["hh"]) == len(dates)
    assert {x["kind"] for x in s["statements"]} >= {"measured", "hypothesis"}
    assert c.get(f"/api/nisar/chg_aoi/regions/{n}/story").status_code == 404
    assert c.get("/api/nisar/nope/regions/0/story").status_code == 404


def test_area_synthesis_route(tmp_path, monkeypatch):
    import orion.nisar.config as cfg
    monkeypatch.setitem(cfg.AOIS, "syn_aoi", {"bbox": (0, 0, 1, 1), "track": "001A_001", "exclude_dates": [],
                                               "dry_ref": (), "display_res_m": 20, "stretch": False, "story": "t"})
    dates = ["2026-06-01", "2026-06-13", "2026-06-25", "2026-07-07", "2026-07-19", "2026-07-31", "2026-08-12"]
    for i, d in enumerate(dates):
        hh = np.full((80, 80), -10.0, np.float32)
        if i >= 3:
            hh[5:45, 5:45] = -3.0  # 40x40 px at 20 m = 0.64 km2, above the 0.5 km2 synthesis floor
        _write_stack(tmp_path / "syn_aoi" / "stack" / f"001A_001_{d.replace('-', '')}.tif", hh, hh - 8)
    build("syn_aoi", data_root=tmp_path)
    c = TestClient(create_app(tmp_path))
    s = c.get("/api/nisar/syn_aoi/synthesis").json()
    assert s["n_regions"] >= 1 and s["min_area_km2"] == 0.5
    assert s["by_inference"][0]["key"] == "lasting"
    assert s["by_onset"][0]["date_a"] == "2026-06-25" and s["by_onset"][0]["date_b"] == "2026-07-07"
    assert s["clusters"] and s["clusters"][0]["region_idx"]
    assert s["resolution_m"] > 0 and s["statements"]
    assert c.get("/api/nisar/nope/synthesis").status_code == 404
