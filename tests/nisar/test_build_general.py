# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Tests for the generalized, multi-date, multi-AOI build() (replaces the Tonle-Sap-only run_pilot())."""
import json

import numpy as np
import rasterio
from rasterio.transform import Affine

from orion.nisar.build import build


def _write_stack(path, hh_db, hv_db):
    path.parent.mkdir(parents=True, exist_ok=True)
    stack = np.stack([hh_db, hv_db]).astype(np.float32)
    with rasterio.open(path, "w", driver="GTiff", dtype=stack.dtype, count=2,
                       height=stack.shape[1], width=stack.shape[2], crs="EPSG:32645",
                       transform=Affine(20, 0, 400000.0, 0, -20, 1410000.0), nodata=float("nan")) as dst:
        dst.write(stack)
        dst.descriptions = ("hh", "hv")


def test_build_three_dates_general_aoi(tmp_path, monkeypatch):
    import orion.nisar.config as cfg
    monkeypatch.setitem(cfg.AOIS, "test_aoi", {"bbox": (0, 0, 1, 1), "track": "001A_001",
                                                "exclude_dates": [], "dry_ref": (), "display_res_m": 20,
                                                "stretch": False, "story": "test"})
    hh_base = np.full((24, 24), -10.0, np.float32)
    hv_base = np.full((24, 24), -18.0, np.float32)
    dates = ["2026-06-01", "2026-06-13", "2026-06-25", "2026-07-07", "2026-07-19", "2026-07-31", "2026-08-12"]
    stack_dir = tmp_path / "test_aoi" / "stack"
    for i, d in enumerate(dates):
        hh = hh_base.copy()
        if i == 3:
            hh -= 8.0  # a flood-like darkening mid-series (pulse), MIN_SEG=3 clear on both sides
        _write_stack(stack_dir / f"001A_001_{d.replace('-', '')}.tif", hh, hv_base)

    result = build("test_aoi", data_root=tmp_path)
    summary = json.loads((result.out_dir / "summary.json").read_text())
    assert summary["dates"] == dates
    assert len(summary["water_km2"]) == 7
    assert "moves_pct" in summary and sum(summary["moves_pct"].values()) == pytest.approx(100.0, abs=1.0)
    assert (result.out_dir / "moves.tif").exists()
    events = json.loads((result.out_dir / "events.geojson").read_text())
    assert events["type"] == "FeatureCollection"
    if events["features"]:
        assert "explanation" in events["features"][0]["properties"]


def test_build_no_stack_files_reason(tmp_path):
    result = build("tonle_sap", data_root=tmp_path)  # known AOI, but no stack COGs written yet
    assert result.reason is not None and "no stack" in result.reason.lower()


import pytest  # noqa: E402
