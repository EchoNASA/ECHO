
"""Safety tests for downloading and installing real NISAR bundles from R2."""

import io
import json
import os
from pathlib import Path

import pytest

from orion.nisar import r2_bundle


@pytest.fixture
def r2_setup(monkeypatch):
    payload = b"real-data"
    manifest = {
        "mode": "real",
        "synthetic": False,
        "files": {
            "data.bin": {"bytes": len(payload)},
        },
    }

    class FakeClient:
        def get_object(self, **kwargs):
            return {"Body": io.BytesIO(json.dumps(manifest).encode())}

        def download_file(self, bucket, key, filename):
            Path(filename).write_bytes(payload)

    monkeypatch.setattr(
        r2_bundle.boto3,
        "client",
        lambda *args, **kwargs: FakeClient(),
    )

    monkeypatch.setenv("R2_ENDPOINT_URL", "https://example.r2.cloudflarestorage.com")
    monkeypatch.setenv("R2_BUCKET", "test-bucket")
    monkeypatch.setenv("R2_ACCESS_KEY_ID", "test-key")
    monkeypatch.setenv("R2_SECRET_ACCESS_KEY", "test-secret")

    return manifest, payload


def test_downloads_and_installs_valid_bundle(r2_setup, monkeypatch, tmp_path):
    _manifest, payload = r2_setup
    monkeypatch.setattr(r2_bundle.Bundle, "load", lambda *a, **k: "validated")

    destination = tmp_path / "installed"

    result = r2_bundle.download_real_bundle(destination)

    assert result == "validated"
    assert (destination / "data.bin").read_bytes() == payload
    assert (destination / "bundle.json").is_file()


@pytest.mark.parametrize(
    "unsafe_name",
    [
        "../outside.bin",
        "/absolute.bin",
        "folder/../outside.bin",
        "folder//file.bin",
        "folder/./file.bin",
        r"folder\file.bin",
        "bundle.json",
    ],
)
def test_rejects_unsafe_registry_paths(
    r2_setup, monkeypatch, tmp_path, unsafe_name
):
    manifest, _payload = r2_setup
    manifest["files"] = {unsafe_name: {"bytes": 1}}

    monkeypatch.setattr(
        r2_bundle,
        "Bundle",
        type("FakeBundle", (), {"load": staticmethod(lambda *a, **k: "validated")}),
    )

    with pytest.raises(RuntimeError, match="Unsafe"):
        r2_bundle.download_real_bundle(tmp_path / "installed")


def test_rejects_synthetic_bundle(r2_setup, tmp_path):
    manifest, _payload = r2_setup
    manifest["synthetic"] = True

    with pytest.raises(RuntimeError, match="genuine real-data"):
        r2_bundle.download_real_bundle(tmp_path / "installed")


def test_validation_failure_preserves_existing_bundle(
    r2_setup, monkeypatch, tmp_path
):
    destination = tmp_path / "installed"
    destination.mkdir()
    old_file = destination / "old-data.bin"
    old_file.write_bytes(b"previous-valid-data")

    def reject_bundle(*args, **kwargs):
        raise RuntimeError("checksum validation failed")

    monkeypatch.setattr(r2_bundle.Bundle, "load", reject_bundle)

    with pytest.raises(RuntimeError, match="checksum validation failed"):
        r2_bundle.download_real_bundle(destination)

    assert old_file.read_bytes() == b"previous-valid-data"
    assert not (destination / "data.bin").exists()


def test_install_failure_restores_previous_bundle(
    r2_setup, monkeypatch, tmp_path
):
    destination = tmp_path / "installed"
    destination.mkdir()
    old_file = destination / "old-data.bin"
    old_file.write_bytes(b"previous-valid-data")

    monkeypatch.setattr(
        r2_bundle.Bundle,
        "load",
        lambda *args, **kwargs: "validated",
    )

    real_replace = os.replace

    def fail_staging_install(source, target):
        source = Path(source)
        target = Path(target)

        if source.name == "bundle" and target == destination:
            raise OSError("simulated installation failure")

        return real_replace(source, target)

    monkeypatch.setattr(r2_bundle.os, "replace", fail_staging_install)

    with pytest.raises(OSError, match="simulated installation failure"):
        r2_bundle.download_real_bundle(destination)

    assert old_file.read_bytes() == b"previous-valid-data"
    assert not (destination / "data.bin").exists()
