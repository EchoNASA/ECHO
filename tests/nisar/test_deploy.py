# Generated with AI assistance (Codex) — reviewed by Person B
"""Deployment contract checks over the generated bundle and serving app."""
import json
import os

import pytest
from fastapi import HTTPException

from orion.nisar.bundle import Bundle
from orion.nisar.providers import DemoProvider
from orion.nisar.api import create_app
from scripts.nisar_make_demo import make_demo

# orion.nisar.serve eagerly builds its module-level `app` on first import
# unless opted out; avoid that side effect running against whatever
# ECHO_BUNDLE_ROOT/ECHO_DATA_MODE happen to be set when this module is
# first imported (e.g. when this file runs standalone, not after
# test_serve.py).
os.environ.setdefault("ECHO_LAZY_SERVE", "1")


@pytest.fixture
def demo_client(tmp_path):
    root = make_demo(tmp_path / "bundle", seed=28)
    provider = DemoProvider(Bundle.load(root))
    app = create_app(provider=provider)
    routes = {route.path: route.endpoint for route in app.routes if hasattr(route, "endpoint")}
    return routes, root


def test_app_serves_demo_contract_and_partial_bundle(demo_client, tmp_path):
    routes, _root = demo_client
    assert {"/healthz", "/readyz", "/api/nisar/dataset", "/api/nisar/aois"} <= routes.keys()
    assert routes["/healthz"]() == {"status": "ok"}
    assert routes["/readyz"]()["mode"] == "demo"
    assert routes["/api/nisar/dataset"]()["synthetic"] is True
    assert routes["/api/nisar/aois"]()[0]["name"] == "demo_gandak"
    availability = routes["/api/nisar/{aoi}/availability"]("demo_gandak")
    assert availability["status"] == "ready"
    assert routes["/api/nisar/{aoi}/series"]("demo_gandak", 87.01, 27.55)["dates"]
    csv = routes["/api/nisar/{aoi}/series.csv"]("demo_gandak", 87.01, 27.55)
    assert csv.headers["Content-Disposition"].startswith('attachment; filename="demo_gandak_demo_')
    events = routes["/api/nisar/{aoi}/events.geojson"]("demo_gandak")
    assert json.loads(events.body)["echo:mode"] == "demo"

    partial_root = make_demo(tmp_path / "partial", seed=28, partial=True)
    partial_app = create_app(provider=DemoProvider(Bundle.load(partial_root)))
    partial_routes = {route.path: route.endpoint for route in partial_app.routes if hasattr(route, "endpoint")}
    partial = partial_routes["/api/nisar/{aoi}/availability"]("demo_gandak")
    assert partial["status"] == "partial"
    assert partial["layers"]["hh"]["dates"]
    assert partial["layers"]["moves"]["available"] is False
    with pytest.raises(HTTPException) as error:
        partial_routes["/api/nisar/{aoi}/summary"]("demo_gandak")
    assert error.value.status_code == 404


def test_startup_rejects_mode_mismatch(monkeypatch, tmp_path):
    root = make_demo(tmp_path / "bundle", seed=28)
    monkeypatch.setenv("ECHO_BUNDLE_ROOT", str(root))
    monkeypatch.setenv("ECHO_DATA_MODE", "real")
    monkeypatch.setenv("ECHO_WEB_DIR", str(tmp_path / "missing-web"))
    from orion.nisar.serve import create_serving_app

    with pytest.raises(Exception, match="RealProvider requires"):
        create_serving_app()
