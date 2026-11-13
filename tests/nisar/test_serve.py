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
