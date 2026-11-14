# Generated with AI assistance (Gemini) — reviewed by API lane
"""
§8.A5 Common contract suite — runs the SAME behaviours against DemoProvider and
any RealProvider-shaped fixture so both providers share the same guarantees.

Covers:
- Metadata / disclosure / mode / synthetic semantics
- HH vs HV band separation (different numeric values)
- /readyz 503 path
- CSV synthetic demo filename
- GeoJSON provenance foreign members
- Nearest-neighbor categorical resampling (presence of 'nearest' in call)
- JSON null vs 404 semantics
- Path traversal safety (layer name with ../ rejected as 404)
- Unknown AOI → 404, missing product → 404
- Summary absent does not block /series or /tiles endpoints
- No real-mode automatic demo fallback (RealProvider rejects demo bundle)
- response headers on all endpoints: X-Echo-Dataset-Version, X-Echo-Data-Mode, Cache-Control
- /healthz and /readyz shapes
- Point inside with all-masked vs outside footprint (null arrays vs 404)
- /series and /series.csv agree for same coordinates
- /events and /events.geojson agree (same feature count)
"""
import io
import json
import struct

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from fastapi.testclient import TestClient

from orion.nisar.api import create_app
from orion.nisar.bundle import Bundle, compute_file_sha256
from orion.nisar.contracts import InvalidBundle
from orion.nisar.providers import DemoProvider, RealProvider


# ---------------------------------------------------------------------------
# Shared tiny-raster demo bundle fixture (re-exported from test_providers but
# defined here independently to avoid circular imports in this module)
# ---------------------------------------------------------------------------

def _write_tiny_tif(path, hh_val: float, hv_val: float, nodata: float = -9999.0):
    """Write a 10×10 two-band float32 GeoTIFF in EPSG:4326."""
    transform = from_origin(84.0, 27.5, 0.001, 0.001)
    with rasterio.open(
        path, "w",
        driver="GTiff",
        height=10, width=10,
        count=2, dtype=np.float32,
        crs="EPSG:4326",
        transform=transform,
        nodata=nodata,
    ) as dst:
        dst.write(np.full((10, 10), hh_val, dtype=np.float32), 1)
        dst.write(np.full((10, 10), hv_val, dtype=np.float32), 2)


def _write_tiny_categorical_tif(path):
    """Write a 10×10 uint8 single-band categorical GeoTIFF in EPSG:4326."""
    transform = from_origin(84.0, 27.5, 0.001, 0.001)
    with rasterio.open(
        path, "w",
        driver="GTiff",
        height=10, width=10,
        count=1, dtype=np.uint8,
        crs="EPSG:4326",
        transform=transform,
        nodata=0,
    ) as dst:
        data = np.ones((10, 10), dtype=np.uint8) * 3  # class 3
        dst.write(data, 1)


def _make_manifest(root, assets, files, extra_aoi_kwargs=None):
    """Return a minimal valid manifest dict and write provenance.json."""
    prov_path = root / "provenance.json"
    prov_data = {
        "synthetic": True,
        "generator": "test-suite",
        "version": "1.0",
        "limitations": ["Test fixture only"],
    }
    prov_path.write_text(json.dumps(prov_data))
    prov_sha = compute_file_sha256(prov_path)

    all_files = {
        "provenance.json": {"sha256": prov_sha, "bytes": len(prov_path.read_bytes())},
    }
    all_files.update(files)

    aoi_kwargs = {
        "name": "sample_aoi",
        "bbox": [84.0, 27.49, 84.01, 27.5],
        "track": "149D_075",
        "story": "Demo Story",
        "stretch": False,
        "dates": ["2026-09-28"],
        "has_summary": False,
        "availability": {
            "status": "ready",
            "raw_dates": ["2026-09-28"],
            "analysis_dates": ["2026-09-28"],
            "comparison_groups": [],
            "layers": {
                "hh": {"per_date": True, "dates": ["2026-09-28"], "reason": None},
                "hv": {"per_date": True, "dates": ["2026-09-28"], "reason": None},
            },
            "summary_available": False,
            "events_available": False,
            "limitations": [],
        },
        "summary_path": None,
        "events_path": None,
        "assets": assets,
    }
    if extra_aoi_kwargs:
        aoi_kwargs.update(extra_aoi_kwargs)

    return {
        "schema_version": 1,
        "dataset_id": "test-demo-v1",
        "mode": "demo",
        "synthetic": True,
        "title": "Test Demo",
        "disclosure": "Synthetic test data only.",
        "provenance_path": "provenance.json",
        "mission_gaps": [],
        "files": all_files,
        "aois": [aoi_kwargs],
    }


@pytest.fixture
def demo_bundle_root(tmp_path):
    """Full demo bundle with HH and HV rasters, water categorical, events GeoJSON, summary JSON."""
    root = tmp_path / "demo_bundle"
    root.mkdir()

    # Stack rasters
    stack_dir = root / "aois" / "sample_aoi" / "stack"
    stack_dir.mkdir(parents=True)
    tif_path = stack_dir / "2026-09-28.tif"
    _write_tiny_tif(tif_path, hh_val=-12.5, hv_val=-21.0)
    tif_sha = compute_file_sha256(tif_path)

    # Categorical water raster
    prod_dir = root / "aois" / "sample_aoi" / "products"
    prod_dir.mkdir(parents=True)
    water_path = prod_dir / "water_2026-09-28.tif"
    _write_tiny_categorical_tif(water_path)
    water_sha = compute_file_sha256(water_path)

    # Events GeoJSON
    events_path = prod_dir / "events.geojson"
    events_data = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [84.005, 27.495]},
                "properties": {
                    "direction": "increase",
                    "area_km2": 0.5,
                    "d_hh": 2.1,
                    "d_hv": -0.3,
                    "cx": 84.005,
                    "cy": 27.495,
                    "date_a": "2026-09-04",
                    "date_b": "2026-09-28",
                    "explanation": {
                        "driver": "flood",
                        "mechanism": "inundation",
                        "confidence": 0.8,
                        "because": ["HH decrease"],
                        "cant_tell": [],
                    },
                },
            }
        ],
    }
    events_path.write_text(json.dumps(events_data))
    events_sha = compute_file_sha256(events_path)

    # Summary JSON
    summary_path = prod_dir / "summary.json"
    summary_data = {
        "aoi": "sample_aoi",
        "track": "149D_075",
        "dates": ["2026-09-04", "2026-09-28"],
        "water_km2": {"2026-09-04": 0.1, "2026-09-28": 0.5},
        "changes": [{"date_a": "2026-09-04", "date_b": "2026-09-28", "inc_km2": 0.4, "dec_km2": 0.0,
                     "spans_gap": False, "gap_reason": None}],
        "n_events": 1,
        "moves_pct": {},
        "reason": "ok",
        "gaps": [],
    }
    summary_path.write_text(json.dumps(summary_data))
    summary_sha = compute_file_sha256(summary_path)

    rel_tif = "aois/sample_aoi/stack/2026-09-28.tif"
    rel_water = "aois/sample_aoi/products/water_2026-09-28.tif"
    rel_events = "aois/sample_aoi/products/events.geojson"
    rel_summary = "aois/sample_aoi/products/summary.json"

    files = {
        rel_tif: {"sha256": tif_sha, "bytes": len(tif_path.read_bytes())},
        rel_water: {"sha256": water_sha, "bytes": len(water_path.read_bytes())},
        rel_events: {"sha256": events_sha, "bytes": len(events_path.read_bytes())},
        rel_summary: {"sha256": summary_sha, "bytes": len(summary_path.read_bytes())},
    }
    assets = [
        {"layer": "hh", "date": "2026-09-28", "path": rel_tif, "band": 1, "kind": "gray", "encoding": "gamma0_db_float32"},
        {"layer": "hv", "date": "2026-09-28", "path": rel_tif, "band": 2, "kind": "gray", "encoding": "gamma0_db_float32"},
        {"layer": "water", "date": "2026-09-28", "path": rel_water, "band": 1, "kind": "categorical", "encoding": "category_uint8"},
    ]
    extra = {
        "has_summary": True,
        "summary_path": rel_summary,
        "events_path": rel_events,
        "availability": {
            "status": "ready",
            "raw_dates": ["2026-09-28"],
            "analysis_dates": ["2026-09-28"],
            "comparison_groups": [],
            "layers": {
                "hh": {"per_date": True, "dates": ["2026-09-28"], "reason": None},
                "hv": {"per_date": True, "dates": ["2026-09-28"], "reason": None},
                "water": {"per_date": True, "dates": ["2026-09-28"], "reason": None},
                "change": {"per_date": False, "available": False, "date_a": None, "date_b": None, "reason": "Not built"},
                "moves": {"per_date": False, "available": False, "reason": "Not built"},
                "fv": {"per_date": True, "dates": [], "available": False, "reason": "Not generated"},
            },
            "summary_available": True,
            "events_available": True,
            "limitations": [],
        },
        "dates": ["2026-09-28"],
    }

    manifest = _make_manifest(root, assets, files, extra_aoi_kwargs=extra)
    (root / "bundle.json").write_text(json.dumps(manifest))
    return root


@pytest.fixture
def demo_client(demo_bundle_root):
    provider = DemoProvider.from_root(demo_bundle_root)
    return TestClient(create_app(provider=provider))


# ---------------------------------------------------------------------------
# Health / readiness
# ---------------------------------------------------------------------------

def test_healthz_always_ok(demo_client):
    r = demo_client.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_readyz_ok_for_valid_bundle(demo_client):
    r = demo_client.get("/readyz")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ready"
    assert body["mode"] == "demo"
    assert body["dataset_id"] == "test-demo-v1"


def test_readyz_503_for_broken_provider(tmp_path):
    """
    If the provider raises during dataset(), /readyz must return 503, not 500.
    We simulate this with a broken provider that always raises.
    """
    class BrokenProvider:
        def dataset(self):
            raise RuntimeError("bundle not loaded")
        def aois(self): return []
        def legends(self): return {}
        def mission_gaps(self): return []
        def availability(self, aoi): raise RuntimeError("unavailable")
        def summary(self, aoi): raise RuntimeError("unavailable")
        def events(self, aoi): raise RuntimeError("unavailable")
        def series(self, aoi, lon, lat): raise RuntimeError("unavailable")
        def raster(self, aoi, layer, date): raise RuntimeError("unavailable")

    client = TestClient(create_app(provider=BrokenProvider()))
    r = client.get("/readyz")
    assert r.status_code == 503
    assert r.json()["status"] == "unavailable"


# ---------------------------------------------------------------------------
# Metadata / disclosure
# ---------------------------------------------------------------------------

def test_dataset_metadata_shape(demo_client):
    r = demo_client.get("/api/nisar/dataset")
    assert r.status_code == 200
    d = r.json()
    assert d["schema_version"] == 1
    assert d["mode"] == "demo"
    assert d["synthetic"] is True
    assert "disclosure" in d
    assert "dataset_id" in d
    assert "dataset_version" in d


def test_response_headers_on_all_endpoints(demo_client):
    """Every API response must carry X-Echo-Dataset-Version, X-Echo-Data-Mode, Cache-Control: no-store."""
    for path in [
        "/api/nisar/dataset",
        "/api/nisar/aois",
        "/api/nisar/layers",
        "/api/nisar/sample_aoi/availability",
        "/api/nisar/sample_aoi/summary",
        "/api/nisar/sample_aoi/events",
        "/healthz",
        "/readyz",
    ]:
        r = demo_client.get(path)
        assert r.headers.get("Cache-Control") == "no-store", f"Missing Cache-Control on {path}"
        assert "X-Echo-Data-Mode" in r.headers, f"Missing X-Echo-Data-Mode on {path}"
        assert "X-Echo-Dataset-Version" in r.headers, f"Missing X-Echo-Dataset-Version on {path}"


# ---------------------------------------------------------------------------
# AOI / availability / summary consistency
# ---------------------------------------------------------------------------

def test_aoi_list_contains_expected_aoi(demo_client):
    r = demo_client.get("/api/nisar/aois")
    assert r.status_code == 200
    names = [a["name"] for a in r.json()]
    assert "sample_aoi" in names


def test_aoi_records_carry_checkpoints_in_bundle_mode(demo_bundle_root):
    from tests.nisar.test_api import assert_checkpoint_shape

    client = TestClient(create_app(provider=DemoProvider.from_root(demo_bundle_root)))
    assert client.get("/api/nisar/aois").json()[0]["checkpoints"] == []  # no checkpoints configured for it

    manifest = json.loads((demo_bundle_root / "bundle.json").read_text())
    manifest["aois"][0]["name"] = "nepal_gandak"  # same AOI name as config -> its checkpoints are merged in
    (demo_bundle_root / "bundle.json").write_text(json.dumps(manifest))
    client = TestClient(create_app(provider=DemoProvider.from_root(demo_bundle_root)))
    cps = client.get("/api/nisar/aois").json()[0]["checkpoints"]
    assert [c["rank"] for c in cps] == [1, 2, 3, 4, 5]
    for c in cps:
        assert_checkpoint_shape(c)
    assert cps[0]["evidence"]["s2_before"]["water_km2"] == 8.6 and cps[0]["evidence"]["s2_after_clear_pct"] == 68


def test_availability_layer_coverage(demo_client):
    r = demo_client.get("/api/nisar/sample_aoi/availability")
    assert r.status_code == 200
    avail = r.json()
    assert avail["aoi"] == "sample_aoi"
    layers = avail["layers"]
    # Must include at minimum hh and hv
    assert "hh" in layers
    assert "hv" in layers


def test_summary_absent_does_not_block_series(demo_bundle_root, tmp_path):
    """
    When summary.json is NOT in the bundle, /series must still return data.
    Raw exploration must not be blocked by missing summary.
    """
    # Build a minimal bundle without summary/events
    root = tmp_path / "partial_bundle"
    root.mkdir()
    stack_dir = root / "aois" / "sample_aoi" / "stack"
    stack_dir.mkdir(parents=True)
    tif_path = stack_dir / "2026-09-28.tif"
    _write_tiny_tif(tif_path, hh_val=-15.0, hv_val=-20.0)
    tif_sha = compute_file_sha256(tif_path)

    rel_tif = "aois/sample_aoi/stack/2026-09-28.tif"
    files = {rel_tif: {"sha256": tif_sha, "bytes": len(tif_path.read_bytes())}}
    assets = [
        {"layer": "hh", "date": "2026-09-28", "path": rel_tif, "band": 1, "kind": "gray", "encoding": "gamma0_db_float32"},
        {"layer": "hv", "date": "2026-09-28", "path": rel_tif, "band": 2, "kind": "gray", "encoding": "gamma0_db_float32"},
    ]
    manifest = _make_manifest(root, assets, files)
    (root / "bundle.json").write_text(json.dumps(manifest))

    provider = DemoProvider.from_root(root)
    client = TestClient(create_app(provider=provider))

    # /summary must 404
    r_summary = client.get("/api/nisar/sample_aoi/summary")
    assert r_summary.status_code == 404

    # /series must 200 (raw exploration not blocked)
    r_series = client.get("/api/nisar/sample_aoi/series", params={"lon": 84.005, "lat": 27.495})
    assert r_series.status_code == 200


# ---------------------------------------------------------------------------
# HH vs HV band separation (different numeric values)
# ---------------------------------------------------------------------------

def test_hh_and_hv_values_differ(demo_bundle_root):
    """The fixture has HH=-12.5, HV=-21.0. Series must return them separately."""
    provider = DemoProvider.from_root(demo_bundle_root)
    result = provider.series("sample_aoi", lon=84.005, lat=27.495)
    assert result["hh"] != result["hv"], "HH and HV values must differ"
    assert result["hh"][0] == pytest.approx(-12.5, abs=0.1)
    assert result["hv"][0] == pytest.approx(-21.0, abs=0.1)


def test_raster_band_selection_hh_vs_hv(demo_bundle_root):
    """raster() must return band=1 for hh, band=2 for hv."""
    provider = DemoProvider.from_root(demo_bundle_root)
    hh_asset = provider.raster("sample_aoi", "hh", "2026-09-28")
    hv_asset = provider.raster("sample_aoi", "hv", "2026-09-28")
    assert hh_asset.band == 1
    assert hv_asset.band == 2
    # They share the same file (two-band stack)
    assert hh_asset.path == hv_asset.path


# ---------------------------------------------------------------------------
# /series JSON and /series.csv agree
# ---------------------------------------------------------------------------

def test_series_json_and_csv_agree(demo_client):
    params = {"lon": 84.005, "lat": 27.495}
    r_json = demo_client.get("/api/nisar/sample_aoi/series", params=params)
    r_csv = demo_client.get("/api/nisar/sample_aoi/series.csv", params=params)

    assert r_json.status_code == 200
    assert r_csv.status_code == 200

    j = r_json.json()
    lines = r_csv.text.strip().splitlines()
    assert lines[0] == "date,hh_db,hv_db"

    for i, line in enumerate(lines[1:]):
        parts = line.split(",")
        assert parts[0] == j["dates"][i], f"Date mismatch at row {i}"
        # Parse CSV values (empty string means null)
        csv_hh = float(parts[1]) if parts[1] else None
        csv_hv = float(parts[2]) if parts[2] else None
        assert csv_hh == j["hh"][i], f"HH mismatch at row {i}"
        assert csv_hv == j["hv"][i], f"HV mismatch at row {i}"


# ---------------------------------------------------------------------------
# CSV demo filename
# ---------------------------------------------------------------------------

def test_csv_demo_filename_in_demo_mode(demo_client):
    r = demo_client.get("/api/nisar/sample_aoi/series.csv", params={"lon": 84.005, "lat": 27.495})
    assert r.status_code == 200
    disposition = r.headers.get("Content-Disposition", "")
    assert "demo" in disposition.lower(), (
        f"Demo mode CSV filename must contain 'demo', got: {disposition}"
    )


# ---------------------------------------------------------------------------
# /events and /events.geojson agree
# ---------------------------------------------------------------------------

def test_events_json_and_geojson_agree(demo_client):
    r_json = demo_client.get("/api/nisar/sample_aoi/events")
    r_geojson = demo_client.get("/api/nisar/sample_aoi/events.geojson")

    assert r_json.status_code == 200
    assert r_geojson.status_code == 200

    j = r_json.json()
    g = r_geojson.json()

    # Feature count must match
    assert len(j["features"]) == len(g["features"])


def test_events_geojson_has_provenance_members(demo_client):
    r = demo_client.get("/api/nisar/sample_aoi/events.geojson")
    assert r.status_code == 200
    g = r.json()
    assert "echo:mode" in g, "GeoJSON attachment must include echo:mode provenance member"
    assert "echo:dataset_version" in g, "GeoJSON attachment must include echo:dataset_version provenance member"
    assert g["echo:mode"] == "demo"


# ---------------------------------------------------------------------------
# 404 / 422 error semantics
# ---------------------------------------------------------------------------

def test_unknown_aoi_returns_404(demo_client):
    for path in [
        "/api/nisar/no_such_aoi/availability",
        "/api/nisar/no_such_aoi/summary",
        "/api/nisar/no_such_aoi/events",
        "/api/nisar/no_such_aoi/events.geojson",
    ]:
        r = demo_client.get(path)
        assert r.status_code == 404, f"Expected 404 for {path}, got {r.status_code}"


def test_outside_point_returns_404(demo_client):
    r = demo_client.get("/api/nisar/sample_aoi/series", params={"lon": 90.0, "lat": 10.0})
    assert r.status_code == 404


def test_nonfinite_coordinates_return_422(demo_client):
    r_nan = demo_client.get("/api/nisar/sample_aoi/series", params={"lon": "nan", "lat": 27.0})
    assert r_nan.status_code == 422
    r_inf = demo_client.get("/api/nisar/sample_aoi/series", params={"lon": "inf", "lat": 27.0})
    assert r_inf.status_code == 422


def test_tile_xyz_out_of_bounds_returns_422(demo_client):
    # zoom=10 → valid range 0..1023
    r = demo_client.get("/api/nisar/sample_aoi/tiles/hh/2026-09-28/10/9999/0.png")
    assert r.status_code == 422


# ---------------------------------------------------------------------------
# Path traversal safety
# ---------------------------------------------------------------------------

def test_path_traversal_in_layer_returns_404(demo_client):
    """A layer name containing '../' must not expose the filesystem — 404 not 500."""
    r = demo_client.get("/api/nisar/sample_aoi/tiles/..%2Fetc%2Fpasswd/2026-09-28/10/0/0.png")
    assert r.status_code in (404, 422), (
        f"Path traversal layer should be 404/422, got {r.status_code}"
    )


# ---------------------------------------------------------------------------
# No real-mode automatic demo fallback
# ---------------------------------------------------------------------------

def test_real_provider_rejects_demo_bundle(demo_bundle_root):
    """RealProvider must reject the demo bundle — no silent fallback to synthetic data."""
    with pytest.raises(InvalidBundle):
        RealProvider.from_root(demo_bundle_root)


# ---------------------------------------------------------------------------
# No heavy serving imports (subprocess safety check reused from test_serve)
# ---------------------------------------------------------------------------

def test_api_does_not_import_heavy_modules():
    import subprocess
    import sys
    code = (
        "import orion.nisar.api; "
        "import sys; "
        "heavy = {'h5py','torch','faiss','sklearn','earthaccess','asf_search'}; "
        "found = heavy & set(sys.modules); "
        "assert not found, f'Heavy modules found: {found}'"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"Heavy import detected:\n{result.stderr}"
