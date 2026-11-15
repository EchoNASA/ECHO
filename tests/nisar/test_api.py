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


@pytest.mark.parametrize("date", [r"..\..\x", "..%5C..%5Cx", "%5C..%5Cwater_2026-06-01", "../../x",
                                  r"2026-06-01\..\..\summary"])
def test_legacy_raster_rejects_traversal_dates(client, tmp_path, date):
    (tmp_path / "x.tif").write_bytes(b"not a raster")  # a would-be traversal target outside products/
    r = client.get(f"/api/nisar/test_aoi/tiles/water/{date}/10/0/0.png")
    assert r.status_code == 404


def test_legacy_raster_only_serves_indexed_dates(tmp_path, client):
    from orion.nisar.api import LegacyDirectoryProvider
    from orion.nisar.contracts import UnavailableProduct

    provider = LegacyDirectoryProvider(tmp_path)
    assert provider.raster("test_aoi", "water", "2026-06-01").path.name == "water_2026-06-01.tif"
    for bad in (r"..\..\x", "..%5C..%5Cx", "../products/water_2026-06-01", "2026-13-99", None):
        with pytest.raises(UnavailableProduct):
            provider.raster("test_aoi", "water", bad)


def test_legacy_availability_contract(client):
    avail = client.get("/api/nisar/test_aoi/availability").json()
    assert avail["layers"]["fv"]["per_date"] is True
    assert avail["layers"]["change"]["date_a"] == "2026-07-31"
    assert avail["layers"]["change"]["date_b"] == "2026-08-12"


class _BrokenProvider:
    secret = r"D:\secret\path\bundle.json"

    def dataset(self):
        raise RuntimeError(f"cannot read {self.secret}")

    def raster(self, aoi, layer, date=None):
        from orion.nisar.contracts import RasterAsset
        from pathlib import Path
        return RasterAsset(path=Path("D:/secret/path/missing.tif"), band=1, kind="gray",
                           encoding="gamma0_db_float32")


def test_error_responses_do_not_leak_paths_or_exception_text():
    c = TestClient(create_app(provider=_BrokenProvider()))
    r = c.get("/readyz")
    assert r.status_code == 503 and "secret" not in r.text and "cannot read" not in r.text
    r = c.get("/api/nisar/any/tiles/hh/2026-06-01/10/0/0.png")
    assert r.status_code == 500 and "secret" not in r.text and "missing.tif" not in r.text


def test_aois_include_checkpoints_field(client):
    aois = {a["name"]: a for a in client.get("/api/nisar/aois").json()}
    assert aois["test_aoi"]["checkpoints"] == []
    cps = aois["nepal_gandak"]["checkpoints"]
    assert [c["id"] for c in cps] == [f"gandak-cp{i}" for i in range(1, 6)]
    for c in cps:
        assert_checkpoint_shape(c)


def assert_checkpoint_shape(c):
    assert set(c) == {"id", "rank", "name", "country", "bbox", "point", "status", "source", "real_check",
                      "evidence", "check"}
    assert isinstance(c["id"], str) and isinstance(c["rank"], int)
    rc = c["real_check"]
    assert set(rc) == {"checked_on", "pin_dhh_db", "water_pct", "result"} and c["status"] == rc["result"]
    assert rc["result"] in ("supported", "not_confirmed") and len(rc["water_pct"]) == 2
    assert isinstance(c["name"], str) and isinstance(c["country"], str)
    lon0, lat0, lon1, lat1 = c["bbox"]
    assert lon0 < lon1 and lat0 < lat1
    lon, lat = c["point"]
    assert lon0 <= lon <= lon1 and lat0 <= lat <= lat1
    assert c["source"].startswith("NISAR GCOV browse previews (track 149D)") and "real GCOV stack" in c["source"]
    ev = c["evidence"]
    assert set(ev) == {"nisar_dark_km2", "nisar_drop_pct", "s2_before", "s2_after", "s2_after_clear_pct", "note"}
    assert isinstance(ev["nisar_dark_km2"], float) and isinstance(ev["nisar_drop_pct"], int)
    assert isinstance(ev["s2_after_clear_pct"], int) and isinstance(ev["note"], str)
    assert ev["s2_before"]["date"] == "2026-09-21" and isinstance(ev["s2_before"]["water_km2"], float)
    assert ev["s2_after"]["date"] == "2026-10-01" and isinstance(ev["s2_after"]["water_km2"], float)
    assert c["check"] == {
        "water_dates": ["2026-09-04", "2026-09-28"], "change_pair": ["2026-09-16", "2026-09-28"],
        "recovery_date": "2026-10-10",
        "expect": "HH about 4–6 dB lower on 2026-09-28 than 2026-09-04, back up on 2026-10-10 "
                  "(rough estimate from preview images)",
    }


def test_external_network_is_still_blocked():
    import socket
    from tests.conftest import NetworkBlocked

    with pytest.raises(NetworkBlocked):
        socket.create_connection(("example.com", 80), timeout=1)
    with pytest.raises(NetworkBlocked):
        socket.getaddrinfo("example.com", 80)


def test_checkpoint_status_follows_real_check():
    from orion.nisar.config import CHECK_DROP_DB, checkpoints
    status = {c["id"]: c["status"] for c in checkpoints("nepal_gandak")}
    assert status == {"gandak-cp1": "not_confirmed", "gandak-cp2": "not_confirmed", "gandak-cp3": "supported",
                      "gandak-cp4": "supported", "gandak-cp5": "supported"}
    for c in checkpoints("nepal_gandak"):
        rc = c["real_check"]
        ok = rc["pin_dhh_db"] <= -CHECK_DROP_DB and rc["water_pct"][1] > rc["water_pct"][0]
        assert c["status"] == ("supported" if ok else "not_confirmed")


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
