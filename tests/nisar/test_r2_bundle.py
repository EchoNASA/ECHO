
"""Safety tests for downloading and installing real NISAR bundles from R2."""

import io
import hashlib
import json
import os
import shutil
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
            "data.bin": {
                "bytes": len(payload),
                "sha256": hashlib.sha256(payload).hexdigest(),
            },
        },
    }
    calls = {}
    fail_once = set()
    objects = {"data.bin": payload}

    class FakeClient:
        def get_object(self, **kwargs):
            return {"Body": io.BytesIO(json.dumps(manifest).encode())}

        def download_file(self, bucket, key, filename):
            calls[key] = calls.get(key, 0) + 1
            if key in fail_once:
                fail_once.remove(key)
                Path(filename).write_bytes(objects[key][:3])
                raise OSError("simulated interrupted download")
            Path(filename).write_bytes(objects[key])

    monkeypatch.setattr(
        r2_bundle.boto3,
        "client",
        lambda *args, **kwargs: FakeClient(),
    )

    monkeypatch.setenv("R2_ENDPOINT_URL", "https://example.r2.cloudflarestorage.com")
    monkeypatch.setenv("R2_BUCKET", "test-bucket")
    monkeypatch.setenv("R2_ACCESS_KEY_ID", "test-key")
    monkeypatch.setenv("R2_SECRET_ACCESS_KEY", "test-secret")

    return manifest, payload, calls, fail_once, objects


def test_downloads_and_installs_valid_bundle(r2_setup, monkeypatch, tmp_path):
    _manifest, payload, _calls, _fail_once, _objects = r2_setup
    monkeypatch.setattr(r2_bundle.Bundle, "load", lambda *a, **k: "validated")

    destination = tmp_path / "installed"

    result = r2_bundle.download_real_bundle(destination)

    assert result == "validated"
    assert (destination / "data.bin").read_bytes() == payload
    assert (destination / "bundle.json").is_file()


def test_reuses_pinned_verified_install_without_r2(r2_setup, monkeypatch, tmp_path):
    manifest, _payload, _calls, _fail_once, _objects = r2_setup
    from orion.nisar.bundle import compute_dataset_version

    version = compute_dataset_version(manifest)
    installed = type(
        "InstalledBundle",
        (),
        {
            "metadata": type("Metadata", (), {"mode": "real", "dataset_version": version})(),
        },
    )()
    destination = tmp_path / "installed"
    monkeypatch.setenv("ECHO_EXPECTED_DATASET_VERSION", version)
    monkeypatch.setattr(
        r2_bundle,
        "Bundle",
        type("FakeBundle", (), {"load": staticmethod(lambda *a, **k: installed)}),
    )
    monkeypatch.setattr(
        r2_bundle.boto3,
        "client",
        lambda *args, **kwargs: pytest.fail("R2 should not be contacted for a pinned valid cache"),
    )

    assert r2_bundle.download_real_bundle(destination) is installed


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
    manifest, _payload, _calls, _fail_once, _objects = r2_setup
    manifest["files"] = {unsafe_name: {"bytes": 1}}

    monkeypatch.setattr(
        r2_bundle,
        "Bundle",
        type("FakeBundle", (), {"load": staticmethod(lambda *a, **k: "validated")}),
    )

    with pytest.raises(RuntimeError, match="Unsafe"):
        r2_bundle.download_real_bundle(tmp_path / "installed")


def test_rejects_synthetic_bundle(r2_setup, tmp_path):
    manifest, _payload, _calls, _fail_once, _objects = r2_setup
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
    staging = destination.parent / f".{destination.name}.r2-staging"

    def fail_staging_install(source, target):
        source = Path(source)
        target = Path(target)

        if source == staging and target == destination:
            raise OSError("simulated installation failure")

        return real_replace(source, target)

    monkeypatch.setattr(r2_bundle.os, "replace", fail_staging_install)

    with pytest.raises(OSError, match="simulated installation failure"):
        r2_bundle.download_real_bundle(destination)

    assert old_file.read_bytes() == b"previous-valid-data"
    assert not (destination / "data.bin").exists()


def test_resumes_verified_staging_and_redownloads_corrupt_files(
    r2_setup, monkeypatch, tmp_path
):
    manifest, payload, calls, fail_once, objects = r2_setup
    second_payload = b"second-file"
    objects["second.bin"] = second_payload
    manifest["files"]["second.bin"] = {
        "bytes": len(second_payload),
        "sha256": hashlib.sha256(second_payload).hexdigest(),
    }
    fail_once.add("second.bin")

    class FakeBundle:
        @staticmethod
        def load(root, verify_checksums=True):
            root = Path(root)
            if (root / "bundle.json").read_text(encoding="utf-8"):
                return "validated"

    monkeypatch.setattr(r2_bundle, "Bundle", FakeBundle)
    destination = tmp_path / "installed"

    with pytest.raises(OSError, match="interrupted"):
        r2_bundle.download_real_bundle(destination)

    staging = tmp_path / ".installed.r2-staging"
    assert (staging / "data.bin").read_bytes() == payload
    assert not (staging / ".second.bin.part").exists()

    result = r2_bundle.download_real_bundle(destination)

    assert result == "validated"
    assert calls["data.bin"] == 1
    assert calls["second.bin"] == 2
    assert (destination / "data.bin").read_bytes() == payload
    assert (destination / "second.bin").read_bytes() == second_payload

    # Recreate persistent staging with a same-size corrupted file and a stale
    # partial download; neither may be treated as a reusable completed object.
    shutil.rmtree(destination)
    staging.mkdir()
    (staging / "bundle.json").write_text(
        json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    (staging / "data.bin").write_bytes(b"bad-data!")
    (staging / ".second.bin.part").write_bytes(b"second")

    result = r2_bundle.download_real_bundle(destination)
    assert result == "validated"
    assert calls["data.bin"] == 2
    assert calls["second.bin"] == 3
    assert (destination / "data.bin").read_bytes() == payload
    assert (destination / "second.bin").read_bytes() == second_payload
