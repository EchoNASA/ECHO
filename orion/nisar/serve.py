
# Generated with AI assistance (Codex) — reviewed by Person B
"""Lightweight production ASGI entry point for NISAR serving.

Loads and validates a NISAR dataset bundle, instantiates the corresponding
DemoProvider or RealProvider, and mounts the web interface.

Environment variables:
  ECHO_BUNDLE_ROOT: Bundle directory (default: data/echo-demo-v1)
  ECHO_DATA_MODE:   Expected mode: demo or real (default: demo)
  ECHO_WEB_DIR:     Frontend static files (default: web)
  ECHO_EXPECTED_DATASET_VERSION:
                    Optional expected SHA-256 manifest version for real data.

  ECHO_REAL_SOURCE: Set to 'local' to serve a local real bundle from
                    ECHO_BUNDLE_ROOT (checksums verified) instead of R2.

Real mode requires private R2 configuration unless ECHO_REAL_SOURCE=local is
set explicitly. It never falls back to a local or demo bundle on its own.
"""

import os
from pathlib import Path

from orion.nisar.api import create_app
from orion.nisar.bundle import Bundle
from orion.nisar.providers import DemoProvider, RealProvider


def create_serving_app():
    bundle_root_str = os.environ.get(
        "ECHO_BUNDLE_ROOT",
        "data/echo-demo-v1",
    )
    data_mode = os.environ.get("ECHO_DATA_MODE", "demo").lower()
    web_dir_str = os.environ.get("ECHO_WEB_DIR", "web")

    # Validate mode before loading any dataset.
    if data_mode not in ("demo", "real"):
        raise RuntimeError(
            f"Invalid ECHO_DATA_MODE: {data_mode!r}. "
            "Must be 'demo' or 'real'."
        )

    bundle_root = Path(bundle_root_str).resolve()

    if data_mode == "real" and os.environ.get("ECHO_REAL_SOURCE", "").lower() == "local":
        # Explicit opt-in (never a fallback): serve a local real bundle, checksums verified, e.g. for development
        # or a single-machine deployment with the data on disk (Dockerfile.real).
        if not bundle_root.is_dir():
            raise RuntimeError(f"ECHO_REAL_SOURCE=local but ECHO_BUNDLE_ROOT is not a directory: {bundle_root}")
        bundle = Bundle.load(bundle_root, verify_checksums=True)
        expected_version = os.environ.get("ECHO_EXPECTED_DATASET_VERSION")
        if expected_version and bundle.metadata.dataset_version != expected_version:
            raise RuntimeError(f"Dataset version mismatch: expected {expected_version}, "
                               f"got {bundle.metadata.dataset_version}")
        provider = RealProvider(bundle)
    elif data_mode == "real":
        # Production real-data mode must use the configured private R2 store.
        if not os.environ.get("R2_ENDPOINT_URL"):
            raise RuntimeError(
                "Real production mode requires R2_ENDPOINT_URL. "
                "Refusing to fall back to a local or demo bundle."
            )

        required_r2_vars = (
            "R2_BUCKET",
            "R2_ACCESS_KEY_ID",
            "R2_SECRET_ACCESS_KEY",
        )

        missing = [
            name for name in required_r2_vars
            if not os.environ.get(name)
        ]

        if missing:
            raise RuntimeError(
                "Missing required R2 configuration: "
                + ", ".join(missing)
            )

        from orion.nisar.r2_bundle import download_real_bundle

        bundle = download_real_bundle(bundle_root)

        # Optionally pin the exact expected manifest version.
        expected_version = os.environ.get(
            "ECHO_EXPECTED_DATASET_VERSION"
        )

        if (
            expected_version
            and bundle.metadata.dataset_version != expected_version
        ):
            raise RuntimeError(
                "Dataset version mismatch: "
                f"expected {expected_version}, "
                f"got {bundle.metadata.dataset_version}"
            )

        provider = RealProvider(bundle)

    else:
        # Demo mode loads only the explicitly configured local bundle.
        if not bundle_root.exists() or not bundle_root.is_dir():
            raise RuntimeError(
                f"ECHO_BUNDLE_ROOT directory does not exist: {bundle_root}. "
                "Ensure a valid dataset bundle is present before starting "
                "the server."
            )

        bundle = Bundle.load(bundle_root)
        provider = DemoProvider(bundle)

    # Mount the frontend if the configured directory exists.
    web_dir = Path(web_dir_str).resolve()

    return create_app(
        web_dir=web_dir if web_dir.is_dir() else None,
        provider=provider,
    )


# ASGI application instance for uvicorn (e.g. uvicorn orion.nisar.serve:app).
#
# Set ECHO_LAZY_SERVE=1 to import this module without constructing the app,
# for example during import-graph checks.
#
# Normal startup fails immediately if the dataset is invalid, the mode is
# incorrect, or production R2 configuration is incomplete.
app = None

if os.environ.get("ECHO_LAZY_SERVE") != "1":
    app = create_serving_app()
