
"""Download and atomically install a validated real NISAR bundle from private R2."""

import json
import os
import shutil
from pathlib import Path, PurePosixPath

import boto3
from botocore.config import Config

from orion.nisar.bundle import Bundle, compute_dataset_version, compute_file_sha256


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

        # Verify the installed copy before discarding the previous one.
        Bundle.load(destination, verify_checksums=True)

    except Exception:
        if destination.exists():
            shutil.rmtree(destination)

        if had_previous and backup.exists():
            os.replace(backup, destination)

        raise

    if backup.exists():
        shutil.rmtree(backup)


def _remove_path(path: Path) -> None:
    if path.is_symlink() or (path.exists() and not path.is_dir()):
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def _matches_registry_entry(
    path: Path,
    expected_size: int | None,
    expected_sha: str,
) -> bool:
    if path.is_symlink() or not path.is_file():
        return False
    try:
        if expected_size is not None and path.stat().st_size != expected_size:
            return False
        return compute_file_sha256(path).lower() == expected_sha.lower()
    except OSError:
        return False

def download_real_bundle(destination: Path) -> Bundle:
    destination = Path(destination).resolve()
    expected_version = os.environ.get("ECHO_EXPECTED_DATASET_VERSION")
    if expected_version:
        try:
            installed = Bundle.load(destination, verify_checksums=True)
            if (
                installed.metadata.mode == "real"
                and installed.metadata.dataset_version == expected_version
            ):
                return installed
        except Exception:
            # A missing, incomplete, or corrupt install is handled below.
            pass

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

    destination.parent.mkdir(parents=True, exist_ok=True)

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

    dataset_version = compute_dataset_version(manifest)
    try:
        installed = Bundle.load(destination, verify_checksums=True)
        if (
            installed.metadata.mode == "real"
            and compute_dataset_version(installed.manifest) == dataset_version
        ):
            return installed
    except Exception:
        # An absent, incomplete, or corrupt install falls through to persistent staging.
        pass

    # Azure Files is mounted at the parent of ECHO_BUNDLE_ROOT. Keep staging as a
    # stable sibling of the installed bundle so replica replacement can resume it.
    staging = destination.parent / f".{destination.name}.r2-staging"
    if staging.is_symlink() or (staging.exists() and not staging.is_dir()):
        raise RuntimeError("R2 staging path must be a directory, not a file or symlink")

    marker = staging / "bundle.json"
    if staging.exists():
        try:
            if marker.is_symlink():
                raise ValueError("staging manifest is a symlink")
            staged_manifest = json.loads(marker.read_text(encoding="utf-8"))
            if compute_dataset_version(staged_manifest) != dataset_version:
                _remove_path(staging)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError):
            _remove_path(staging)

    staging.mkdir(parents=True, exist_ok=True)
    canonical_manifest = (
        json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("utf-8")
    marker_temp = staging / ".bundle.json.part"
    if marker_temp.exists() or marker_temp.is_symlink():
        _remove_path(marker_temp)
    marker_temp.write_bytes(canonical_manifest)
    os.replace(marker_temp, marker)

    validated_entries = []
    for name, metadata in registry.items():
        relative = _validate_relative_path(name)
        if not isinstance(metadata, dict):
            raise RuntimeError(f"Invalid metadata for {name!r}")

        expected_size = metadata.get("bytes")
        if expected_size is not None and (
            isinstance(expected_size, bool)
            or not isinstance(expected_size, int)
            or expected_size < 0
        ):
            raise RuntimeError(f"Invalid byte size for {name!r}")

        expected_sha = metadata.get("sha256")
        if not isinstance(expected_sha, str) or len(expected_sha) != 64:
            raise RuntimeError(f"Invalid SHA-256 checksum for {name!r}")
        try:
            int(expected_sha, 16)
        except ValueError as exc:
            raise RuntimeError(f"Invalid SHA-256 checksum for {name!r}") from exc

        validated_entries.append((name, relative, expected_size, expected_sha))

    for name, relative, expected_size, expected_sha in validated_entries:
        target = staging.joinpath(*relative.parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            target.parent.resolve().relative_to(staging.resolve())
        except ValueError as exc:
            raise RuntimeError(f"Unsafe staging path for {name!r}") from exc
        if any(
            parent.is_symlink()
            for parent in (target, *target.parents)
            if parent != staging.parent
        ):
            raise RuntimeError(f"Symlink in R2 staging path for {name!r}")

        if _matches_registry_entry(target, expected_size, expected_sha):
            continue
        if target.exists() or target.is_symlink():
            _remove_path(target)

        key = f"{prefix}/{name}" if prefix else name
        partial = target.with_name(f".{target.name}.part")
        if partial.exists() or partial.is_symlink():
            _remove_path(partial)
        try:
            client.download_file(bucket, key, str(partial))
            if not _matches_registry_entry(partial, expected_size, expected_sha):
                raise RuntimeError(f"Downloaded file failed size/checksum verification: {name}")
            os.replace(partial, target)
        except Exception:
            if partial.exists() or partial.is_symlink():
                _remove_path(partial)
            raise

    # Validate the entire persistent staging bundle before atomically installing it.
    Bundle.load(staging, verify_checksums=True)
    _install_atomically(staging, destination)
    return Bundle.load(destination, verify_checksums=True)
