import os
import sys

import pytest
from fastapi.testclient import TestClient

# Importing orion.nisar.serve eagerly constructs its module-level `app`
# unless opted out; this test module exercises create_serving_app() directly
# and must not depend on a real bundle being present at collection time.
os.environ.setdefault("ECHO_LAZY_SERVE", "1")

from orion.nisar.serve import create_serving_app
from tests.nisar.test_providers import sample_demo_bundle


def test_serve_app_demo_launch(sample_demo_bundle, monkeypatch):
    monkeypatch.setenv("ECHO_BUNDLE_ROOT", str(sample_demo_bundle))
    monkeypatch.setenv("ECHO_DATA_MODE", "demo")

    app = create_serving_app()
    client = TestClient(app)

    r_ready = client.get("/readyz")
    assert r_ready.status_code == 200
    assert r_ready.json()["status"] == "ready"
    assert r_ready.json()["mode"] == "demo"


def test_demo_serving_keeps_local_bundle_ready_without_azure_mount(
    sample_demo_bundle, monkeypatch
):
    monkeypatch.setenv("ECHO_BUNDLE_ROOT", str(sample_demo_bundle))
    monkeypatch.setenv("ECHO_DATA_MODE", "demo")
    monkeypatch.delenv("ECHO_REAL_SOURCE", raising=False)

    app = create_serving_app()
    ready = next(
        route.endpoint for route in app.routes
        if getattr(route, "path", None) == "/readyz"
    )

    assert app.state.dataset_status()[0] == "ready"
    assert ready()["mode"] == "demo"


def test_serve_app_mode_mismatch_fails(sample_demo_bundle, monkeypatch):
    monkeypatch.setenv("ECHO_BUNDLE_ROOT", str(sample_demo_bundle))
    monkeypatch.setenv("ECHO_DATA_MODE", "real")

    with pytest.raises(Exception):
        create_serving_app()


def test_serve_app_missing_root_fails(monkeypatch, tmp_path):
    monkeypatch.setenv("ECHO_BUNDLE_ROOT", str(tmp_path / "nonexistent"))
    monkeypatch.setenv("ECHO_DATA_MODE", "demo")

    with pytest.raises(RuntimeError, match="does not exist"):
        create_serving_app()


def test_serve_lightweight_imports():
    import subprocess
    env = dict(os.environ, ECHO_LAZY_SERVE="1")
    cmd = [
        sys.executable,
        "-c",
        (
            "import sys, orion.nisar.serve; "
            "heavy = ['h5py', 'torch', 'sklearn', 'faiss', 'asf_search', 'earthaccess']; "
            "found = [m for m in heavy if m in sys.modules]; "
            "assert not found, f'Heavy modules imported: {found}'"
        ),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, env=env)
    assert res.returncode == 0, res.stderr


def test_serve_eager_startup_fails_fast_on_bad_bundle(monkeypatch, tmp_path):
    """Module-level `app` construction must raise, not silently leave app=None."""
    import subprocess
    env = dict(os.environ)
    env.pop("ECHO_LAZY_SERVE", None)
    env["ECHO_BUNDLE_ROOT"] = str(tmp_path / "nonexistent")
    env["ECHO_DATA_MODE"] = "demo"
    cmd = [sys.executable, "-c", "import orion.nisar.serve"]
    res = subprocess.run(cmd, capture_output=True, text=True, env=env)
    assert res.returncode != 0
    assert "does not exist" in res.stderr


def test_real_r2_load_is_background_retryable_and_single_worker(monkeypatch, tmp_path):
    import asyncio
    import threading
    import time

    from orion.nisar import r2_bundle

    monkeypatch.setenv("ECHO_DATA_MODE", "real")
    monkeypatch.setenv("ECHO_BUNDLE_ROOT", str(tmp_path / "real"))
    monkeypatch.setenv("R2_ENDPOINT_URL", "https://example.r2.cloudflarestorage.com")
    monkeypatch.setenv("R2_BUCKET", "private")
    monkeypatch.setenv("R2_ACCESS_KEY_ID", "key")
    monkeypatch.setenv("R2_SECRET_ACCESS_KEY", "secret")
    monkeypatch.delenv("ECHO_REAL_SOURCE", raising=False)

    entered = threading.Event()
    release = threading.Event()
    attempts = []

    class Metadata:
        mode = "real"
        synthetic = False
        dataset_version = "verified-version"

        def to_dict(self):
            return {
                "dataset_id": "real",
                "dataset_version": self.dataset_version,
                "mode": self.mode,
            }

    class FakeBundle:
        metadata = Metadata()
        aoi_records = []
        manifest = {}

    def download(_destination):
        attempts.append(1)
        entered.set()
        if len(attempts) == 1:
            raise OSError("temporary R2 failure")
        assert release.wait(timeout=2)
        return FakeBundle()

    monkeypatch.setattr(r2_bundle, "download_real_bundle", download)

    app = create_serving_app()
    routes = {route.path: route.endpoint for route in app.routes if hasattr(route, "endpoint")}
    health = routes["/healthz"]
    ready = routes["/readyz"]

    async def exercise_lifespan():
        async with app.router.lifespan_context(app):
            assert entered.wait(timeout=1)
            assert health() == {"status": "ok"}
            assert ready().status_code == 503

            deadline = asyncio.get_running_loop().time() + 2
            while len(attempts) < 2 and asyncio.get_running_loop().time() < deadline:
                time.sleep(0.01)
            assert len(attempts) == 2
            assert ready().status_code == 503

            release.set()
            deadline = asyncio.get_running_loop().time() + 2
            result = ready()
            while not isinstance(result, dict) and asyncio.get_running_loop().time() < deadline:
                time.sleep(0.01)
                result = ready()
            assert result["status"] == "ready"
            assert result["dataset_version"] == "verified-version"

        # A second lifespan must not start a duplicate loader after readiness.
        async with app.router.lifespan_context(app):
            time.sleep(0.05)
            assert len(attempts) == 2
            assert ready()["status"] == "ready"

    try:
        asyncio.run(exercise_lifespan())
    finally:
        release.set()
