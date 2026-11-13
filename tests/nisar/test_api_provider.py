from fastapi.testclient import TestClient
import pytest

from orion.nisar.api import create_app
from orion.nisar.bundle import Bundle
from orion.nisar.contracts import RasterAsset
from orion.nisar.providers import DemoProvider


from tests.nisar.test_providers import sample_demo_bundle

@pytest.fixture
def demo_app(sample_demo_bundle):
    bundle_root = sample_demo_bundle
    provider = DemoProvider.from_root(bundle_root)
    app = create_app(provider=provider)
    return TestClient(app)


def test_healthz_and_readyz(demo_app):
    r_health = demo_app.get("/healthz")
    assert r_health.status_code == 200
    assert r_health.json() == {"status": "ok"}

    r_ready = demo_app.get("/readyz")
    assert r_ready.status_code == 200
    assert r_ready.json()["status"] == "ready"
    assert r_ready.json()["mode"] == "demo"


def test_dataset_endpoint(demo_app):
    r = demo_app.get("/api/nisar/dataset")
    assert r.status_code == 200
    d = r.json()
    assert d["dataset_id"] == "sample-demo-v1"
    assert d["mode"] == "demo"
    assert d["synthetic"] is True
    # Headers
    assert r.headers["X-Echo-Data-Mode"] == "demo"
    assert "X-Echo-Dataset-Version" in r.headers
    assert r.headers["Cache-Control"] == "no-store"


def test_availability_endpoint(demo_app):
    r = demo_app.get("/api/nisar/sample_aoi/availability")
    assert r.status_code == 200
    avail = r.json()
    assert avail["aoi"] == "sample_aoi"
    assert avail["status"] == "ready"
    assert "layers" in avail

    r_404 = demo_app.get("/api/nisar/nonexistent/availability")
    assert r_404.status_code == 404


def test_tile_bounds_validation(demo_app):
    # zoom 10: valid tile range is 0..1023
    r_bad = demo_app.get("/api/nisar/sample_aoi/tiles/hh/2026-09-28/10/2000/0.png")
    assert r_bad.status_code == 422
    assert "bounds" in r_bad.json()["detail"]


def test_series_nonfinite_coordinates(demo_app):
    r_nan = demo_app.get("/api/nisar/sample_aoi/series", params={"lon": "nan", "lat": 27.0})
    assert r_nan.status_code == 422
