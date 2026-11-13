# Generated with AI assistance (Codex) — reviewed by Person B
"""Lightweight production ASGI entry point for NISAR serving.

Loads the validated dataset bundle specified by environment variables,
instantiates the corresponding DemoProvider or RealProvider,
and mounts the web interface.

Environment variables:
  ECHO_BUNDLE_ROOT: Absolute or relative path to the bundle directory (default: 'data/echo-demo-v1')
  ECHO_DATA_MODE:   Expected mode: 'demo' or 'real' (default: 'demo')
  ECHO_WEB_DIR:     Path to the frontend static files (default: 'web')

Startup fails immediately if the bundle is invalid or does not match ECHO_DATA_MODE.
Zero heavy processing or machine learning libraries are imported here.
"""
import os
from pathlib import Path

from orion.nisar.api import create_app
from orion.nisar.bundle import Bundle
from orion.nisar.providers import DemoProvider, RealProvider


def create_serving_app():
    bundle_root_str = os.environ.get("ECHO_BUNDLE_ROOT", "data/echo-demo-v1")
    data_mode = os.environ.get("ECHO_DATA_MODE", "demo").lower()
    web_dir_str = os.environ.get("ECHO_WEB_DIR", "web")

    bundle_root = Path(bundle_root_str).resolve()
    if not bundle_root.exists() or not bundle_root.is_dir():
        raise RuntimeError(
            f"ECHO_BUNDLE_ROOT directory does not exist: {bundle_root}. "
            "Ensure a valid dataset bundle is present before starting the server."
        )

    bundle = Bundle.load(bundle_root)

    if data_mode == "demo":
        provider = DemoProvider(bundle)
    elif data_mode == "real":
        provider = RealProvider(bundle)
    else:
        raise RuntimeError(f"Invalid ECHO_DATA_MODE: {data_mode!r}. Must be 'demo' or 'real'.")

    web_dir = Path(web_dir_str).resolve()
    return create_app(web_dir=web_dir if web_dir.is_dir() else None, provider=provider)


# ASGI application instance for uvicorn (e.g. uvicorn orion.nisar.serve:app)
# Set ECHO_LAZY_SERVE=1 to import this module without constructing the app
# (e.g. for import-graph checks). Any other startup path lets a bad bundle
# or mode mismatch raise and crash the process rather than silently serving
# app=None over a corrupt bundle.
app = None
if os.environ.get("ECHO_LAZY_SERVE") != "1":
    app = create_serving_app()
