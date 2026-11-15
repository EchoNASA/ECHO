
"""Download and atomically install a validated real NISAR bundle from private R2."""

import json
import os
import shutil
import tempfile
from pathlib import Path, PurePosixPath

import boto3
from botocore.config import Config

from orion.nisar.bundle import Bundle


def _validate_relative_path(name: str) -> PurePosixPath:
    if not isinstance(name, str) or not name:
        raise RuntimeError(f"Invalid bundle path: {name!r}")

    if "\x00" in name or "\\" in name or ":" in name:
        raise RuntimeError(f"Unsafe bundle path: {name!r}")

    parts = name.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise RuntimeError(f"Unsafe bundle path: {name!r}")

    relative = PurePosixPath(name)

    if relative.is_absolute() or relative.parts[0] == "bundle.json":
        raise RuntimeError(f"Unsafe or reserved bundle path: {name!r}")

    return relative


def _install_atomically(staging: Path, destination: Path) -> None:
    """Install a validated directory, restoring the previous one on failure."""
    backup = destination.parent / (
        f".{destination.name}.backup-{os.getpid()}"
    )

    if destination.is_symlink() or (destination.exists() and not destination.is_dir()):
        raise RuntimeError("Bundle destination must be a directory, not a file or symlink")

    if backup.exists():
        shutil.rmtree(backup)

    had_previous = destination.exists()

    try:
        if had_previous:
            os.replace(destination, backup)

        os.replace(staging, destination)

        # Verify the installed copy before discarding the previous version.
        bundle = Bundle.load(destination, verify_checksums=True)

    except Exception:
        if destination.exists():
            shutil.rmtree(destination)

        if had_previous and backup.exists():
            os.replace(backup, destination)

        raise

    if backup.exists():
        shutil.rmtree(backup)


def download_real_bundle(destination: Path) -> Bundle:
    endpoint = os.environ["R2_ENDPOINT_URL"]
    bucket = os.environ["R2_BUCKET"]
    prefix = os.environ.get("R2_OBJECT_PREFIX", "").strip("/")
    access_key = os.environ["R2_ACCESS_KEY_ID"]
    secret_key = os.environ["R2_SECRET_ACCESS_KEY"]

    client = boto3.client(
        "s3",
        endpoint_url=endpoint,
        region_name="auto",
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        config=Config(
            connect_timeout=10,
            read_timeout=60,
            retries={"max_attempts": 5, "mode": "standard"},
        ),
    )

    destination = Path(destination).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(
        prefix=".echo-r2-",
        dir=destination.parent,
    ) as temporary:
        staging = Path(temporary) / "bundle"
        staging.mkdir()

        manifest_key = f"{prefix}/bundle.json" if prefix else "bundle.json"

        response = client.get_object(Bucket=bucket, Key=manifest_key)
        try:
            manifest_bytes = response["Body"].read()
        finally:
            response["Body"].close()

        try:
            manifest = json.loads(manifest_bytes)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError("R2 bundle manifest is invalid JSON") from exc

        if not isinstance(manifest, dict):
            raise RuntimeError("R2 bundle manifest must be a JSON object")

        if manifest.get("mode") != "real" or manifest.get("synthetic") is not False:
            raise RuntimeError("R2 bundle is not a genuine real-data bundle")

        registry = manifest.get("files")
        if not isinstance(registry, dict) or not registry:
            raise RuntimeError("R2 bundle has an invalid or empty files registry")

        validated_entries = []

        for name, metadata in registry.items():
            relative = _validate_relative_path(name)

            if not isinstance(metadata, dict):
                raise RuntimeError(f"Invalid metadata for {name!r}")

            expected_size = metadata.get("bytes")
            if expected_size is not None:
                if (
                    isinstance(expected_size, bool)
                    or not isinstance(expected_size, int)
                    or expected_size < 0
                ):
                    raise RuntimeError(f"Invalid byte size for {name!r}")

            validated_entries.append((name, relative, expected_size))

        for name, relative, expected_size in validated_entries:
            target = staging.joinpath(*relative.parts)
            target.parent.mkdir(parents=True, exist_ok=True)

            key = f"{prefix}/{name}" if prefix else name
            client.download_file(bucket, key, str(target))

            if not target.is_file():
                raise RuntimeError(f"Downloaded object is not a file: {name}")

            if expected_size is not None and target.stat().st_size != expected_size:
                raise RuntimeError(f"Size mismatch for {name}")

        (staging / "bundle.json").write_text(
            json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n",
            encoding="utf-8",
        )

        # Validate every registered file and its SHA-256 before installation.
        Bundle.load(staging, verify_checksums=True)

        # Rename the validated staging directory into place.
        # The staging directory and destination share the same filesystem.
        _install_atomically(staging, destination)

    return Bundle.load(destination, verify_checksums=True)
