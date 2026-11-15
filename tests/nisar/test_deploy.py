
# Generated with AI assistance (Codex) — reviewed by Person B
"""Deployment contract checks over the generated bundle and serving app."""

import json
import os

import pytest
from fastapi import HTTPException

from orion.nisar.bundle import Bundle, InvalidBundle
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
    routes = {
        route.path: route.endpoint
        for route in app.routes
        if hasattr(route, "endpoint")
    }
    return routes, root


def test_app_serves_demo_contract_and_partial_bundle(demo_client, tmp_path):
    routes, _root = demo_client

    assert {
        "/healthz",
        "/readyz",
        "/api/nisar/dataset",
        "/api/nisar/aois",
    } <= routes.keys()

    assert routes["/healthz"]() == {"status": "ok"}
    assert routes["/readyz"]()["mode"] == "demo"
    assert routes["/api/nisar/dataset"]()["synthetic"] is True
    assert routes["/api/nisar/aois"]()[0]["name"] == "demo_synthetic"

    availability = routes["/api/nisar/{aoi}/availability"](
        "demo_synthetic"
    )
    assert availability["status"] == "ready"

    assert routes["/api/nisar/{aoi}/series"](
        "demo_synthetic", 87.01, 27.55
    )["dates"]

    csv = routes["/api/nisar/{aoi}/series.csv"](
        "demo_synthetic", 87.01, 27.55
    )
    assert csv.headers["Content-Disposition"].startswith(
        'attachment; filename="demo_synthetic_demo_'
    )

    events = routes["/api/nisar/{aoi}/events.geojson"](
        "demo_synthetic"
    )
    assert json.loads(events.body)["echo:mode"] == "demo"

    partial_root = make_demo(
        tmp_path / "partial",
        seed=28,
        partial=True,
    )
    partial_app = create_app(
        provider=DemoProvider(Bundle.load(partial_root))
    )
    partial_routes = {
        route.path: route.endpoint
        for route in partial_app.routes
        if hasattr(route, "endpoint")
    }

    partial = partial_routes["/api/nisar/{aoi}/availability"](
        "demo_synthetic"
    )
    assert partial["status"] == "partial"
    assert partial["layers"]["hh"]["dates"]
    assert partial["layers"]["moves"]["available"] is False

    with pytest.raises(HTTPException) as error:
        partial_routes["/api/nisar/{aoi}/summary"](
            "demo_synthetic"
        )

    assert error.value.status_code == 404


def test_startup_rejects_mode_mismatch(monkeypatch, tmp_path):
    root = make_demo(tmp_path / "bundle", seed=28)

    monkeypatch.setenv("ECHO_BUNDLE_ROOT", str(root))
    monkeypatch.setenv("ECHO_DATA_MODE", "real")
    monkeypatch.setenv(
        "ECHO_WEB_DIR",
        str(tmp_path / "missing-web"),
    )

    # Ensure this test does not depend on the developer's R2 environment.
    monkeypatch.delenv("R2_ENDPOINT_URL", raising=False)

    from orion.nisar.serve import create_serving_app

    with pytest.raises(
        RuntimeError,
        match="requires R2_ENDPOINT_URL",
    ):
        create_serving_app()


def test_fetch_all_allowlist_and_budget_refuse_before_download(tmp_path):
    from orion.nisar.config import manifest
    from scripts import nisar_fetch_all as fetch

    gandak = manifest("nepal_gandak")
    all_dates = fetch.planned_dates("nepal_gandak", gandak)

    total = fetch.check_run_allowed(
        "nepal_gandak",
        gandak,
        all_dates,
    )
    assert 50 < total < fetch.DEFAULT_MAX_GB

    with pytest.raises(SystemExit, match="max-gb"):
        fetch.check_run_allowed(
            "nepal_gandak",
            gandak,
            all_dates,
            max_gb=10,
        )

    rasuwa = manifest("nepal_rasuwa")

    with pytest.raises(SystemExit, match="allowlist"):
        fetch.check_run_allowed(
            "nepal_rasuwa",
            rasuwa,
            fetch.planned_dates("nepal_rasuwa", rasuwa),
        )

    # Allowlisted explicitly, but still over budget.
    with pytest.raises(SystemExit, match="max-gb"):
        fetch.check_run_allowed(
            "nepal_rasuwa",
            rasuwa,
            fetch.planned_dates("nepal_rasuwa", rasuwa),
            allowed_aois=("nepal_rasuwa",),
        )

    # Dates whose stack COG already exists are not counted against the budget.
    d0 = all_dates[0]
    (
        tmp_path / f"{gandak['track']}_{d0.replace('-', '')}.tif"
    ).write_bytes(b"x")

    assert d0 not in fetch.planned_dates(
        "nepal_gandak",
        gandak,
        stack_dir=tmp_path,
    )


def test_local_real_source_is_explicit_and_still_validated(monkeypatch, tmp_path):
    """ECHO_REAL_SOURCE=local is opt-in only: it loads ECHO_BUNDLE_ROOT with checksums and still refuses a demo
    bundle or a missing folder; it never needs (or touches) R2."""
    from orion.nisar.serve import create_serving_app
    monkeypatch.setenv("ECHO_DATA_MODE", "real")
    monkeypatch.setenv("ECHO_REAL_SOURCE", "local")
    monkeypatch.setenv("ECHO_WEB_DIR", str(tmp_path / "missing-web"))
    monkeypatch.delenv("R2_ENDPOINT_URL", raising=False)
    monkeypatch.setenv("ECHO_BUNDLE_ROOT", str(tmp_path / "nope"))
    with pytest.raises(RuntimeError, match="not a directory"):
        create_serving_app()
    monkeypatch.setenv("ECHO_BUNDLE_ROOT", str(make_demo(tmp_path / "bundle", seed=29)))
    with pytest.raises(InvalidBundle, match="mode=.real."):  # a synthetic bundle is never served as real
        create_serving_app()
