# Generated with AI assistance (Codex) — reviewed by Person B
"""Create a deterministic, wholly synthetic NISAR-shaped demo bundle offline."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from rasterio.features import shapes
from rasterio.transform import from_origin
from rasterio.warp import transform as transform_coords, transform_bounds
from rasterio.shutil import copy as raster_copy


DATES = [
    "2026-06-03", "2026-06-15", "2026-06-27", "2026-07-09",
    "2026-07-21", "2026-08-14", "2026-08-26", "2026-09-07",
    "2026-09-19", "2026-10-01",
]
WIDTH = HEIGHT = 256
PIXEL_SIZE_M = 20
CRS = "EPSG:32645"
DISCLOSURE = "Synthetic radar-like fields; not NASA observations or verified events."
# A neutral name: the synthetic grid sits near 87.0E, 27.55N (eastern Nepal), which is NOT the Gandak river
# (~84E), so the demo must not borrow a real study area's name.
AOI_NAME = "demo_synthetic"
AOI_STORY = ("Fictional scenario: synthetic expanding-water and vegetation fields on a small made-up grid; "
             "not real observations of any place or event")
ORIGIN_X, ORIGIN_Y = 500_000, 3_050_000


def raster_bbox() -> list[float]:
    """Advertised AOI bbox = the rasters' own footprint in lon/lat (bounding box of the UTM grid), so every
    point inside the bbox the UI offers is (up to the small UTM-vs-lon/lat rotation at the corners) on-raster."""
    left, top = ORIGIN_X, ORIGIN_Y
    right, bottom = ORIGIN_X + WIDTH * PIXEL_SIZE_M, ORIGIN_Y - HEIGHT * PIXEL_SIZE_M
    lon0, lat0, lon1, lat1 = transform_bounds(CRS, "EPSG:4326", left, bottom, right, top, densify_pts=21)
    return [round(lon0, 6), round(lat0, 6), round(lon1, 6), round(lat1, 6)]


def _write_raster(path: Path, array: np.ndarray, transform, *, nodata=None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if array.ndim == 2:
        array = array[np.newaxis, ...]
    profile = {
        "driver": "GTiff", "width": array.shape[2], "height": array.shape[1],
        "count": array.shape[0], "dtype": array.dtype, "crs": CRS,
        "transform": transform, "nodata": nodata, "compress": "deflate",
        "predictor": 3 if array.dtype.kind == "f" else 2, "tiled": True,
        "blockxsize": 256, "blockysize": 256,
    }
    staging_path = path.with_name(f".{path.name}.staging.tif")
    with rasterio.open(staging_path, "w", **profile) as dst:
        dst.write(array)
    raster_copy(
        staging_path, path, driver="COG", compress="DEFLATE",
        predictor=3 if array.dtype.kind == "f" else 2, blocksize=256,
    )
    staging_path.unlink()


def _sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _geometry_to_wgs84(geometry: dict[str, Any]) -> dict[str, Any]:
    """Transform a rasterio polygon geometry from the demo CRS to GeoJSON CRS."""
    coordinates = geometry["coordinates"]
    rings = coordinates if geometry["type"] == "Polygon" else [ring for polygon in coordinates for ring in polygon]
    transformed = []
    for ring in rings:
        xs, ys = zip(*ring)
        lon, lat = transform_coords(CRS, "EPSG:4326", xs, ys)
        transformed.append([[x, y] for x, y in zip(lon, lat)])
    if geometry["type"] == "Polygon":
        return {"type": "Polygon", "coordinates": transformed}
    # The demo's connected mask is one polygon; normalize it to MultiPolygon.
    return {"type": "MultiPolygon", "coordinates": [[ring] for ring in transformed]}


def make_demo(output_root: str | Path, seed: int = 20261114, *, partial: bool = False) -> Path:
    """Write a reproducible manifest and synthetic rasters under ``output_root``."""
    root = Path(output_root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    transform = from_origin(ORIGIN_X, ORIGIN_Y, PIXEL_SIZE_M, PIXEL_SIZE_M)
    yy, xx = np.mgrid[:HEIGHT, :WIDTH]
    x = (xx - WIDTH / 2) / WIDTH
    y = (yy - HEIGHT / 2) / HEIGHT
    texture = rng.normal(0, 0.42, (HEIGHT, WIDTH)).astype(np.float32)
    radial = np.exp(-((x / 0.52) ** 2 + (y / 0.38) ** 2)).astype(np.float32)
    stripe = (xx > 246) | ((xx > 119) & (xx < 124))
    stack_paths: dict[str, Path] = {}
    hh_series: list[np.ndarray] = []
    hv_series: list[np.ndarray] = []
    water_masks: list[np.ndarray] = []
    assets = []

    for index, date in enumerate(DATES):
        progress = index / (len(DATES) - 1)
        water_radius = 0.105 + 0.07 * np.sin(progress * np.pi)
        water = ((x / 0.63) ** 2 + ((y + 0.015) / water_radius) ** 2 < 1).astype(np.uint8)
        water[stripe] = 255
        water_masks.append(water)
        flood_delta = np.where(water == 1, -5.8, 0).astype(np.float32)
        bright_patch = (((x - 0.18) ** 2 + (y + 0.12) ** 2) < 0.018).astype(np.float32)
        bright_delta = (bright_patch * (3.2 if index >= 6 else -1.0)).astype(np.float32)
        vegetation = np.exp(-(((x + 0.12) / 0.22) ** 2 + ((y - 0.04) / 0.28) ** 2)).astype(np.float32)
        hh = -16.5 + radial * 1.8 + flood_delta + bright_delta + texture + np.float32(rng.normal(0, 0.05))
        hv = -23.0 + radial * 1.1 + 2.5 * vegetation * np.sin(progress * np.pi) + 0.7 * texture
        hh[stripe] = np.nan
        hv[stripe] = np.nan
        if index == 4:
            # One interior pixel has a single missing observation, for chart null-break coverage.
            hh[40, 40] = np.nan
            hv[40, 40] = np.nan
        hh_series.append(hh)
        hv_series.append(hv.astype(np.float32))

        stack_path = root / f"aois/{AOI_NAME}/stack" / f"{date}.tif"
        # Single numeric two-band raster: the API selects band 1 (HH) or band 2 (HV).
        _write_raster(stack_path, np.stack([hh, hv.astype(np.float32)]), transform, nodata=np.nan)
        stack_paths[date] = stack_path
        for layer, band in (("hh", 1), ("hv", 2)):
            assets.append({
                "layer": layer, "date": date,
                "path": stack_path.relative_to(root).as_posix(), "band": band,
                "kind": "gray", "encoding": "gamma0_db_float32", "nodata": None,
                "nodata_is_nan": True, "crs": CRS, "shape": [HEIGHT, WIDTH],
                "transform": [PIXEL_SIZE_M, 0, 500_000, 0, -PIXEL_SIZE_M, 3_050_000],
                "resolution_m": [PIXEL_SIZE_M, PIXEL_SIZE_M],
            })

        water_path = root / f"aois/{AOI_NAME}/products" / f"water_{date}.tif"
        _write_raster(water_path, water, transform, nodata=255)
        assets.append({
            "layer": "water", "date": date,
            "path": water_path.relative_to(root).as_posix(), "band": 1,
            "kind": "categorical", "encoding": "category_uint8", "nodata": 255,
            "crs": CRS, "shape": [HEIGHT, WIDTH],
            "transform": [PIXEL_SIZE_M, 0, 500_000, 0, -PIXEL_SIZE_M, 3_050_000],
            "resolution_m": [PIXEL_SIZE_M, PIXEL_SIZE_M],
        })

    avail_layers = {
        "hh": {"per_date": True, "dates": DATES, "reason": None},
        "hv": {"per_date": True, "dates": DATES, "reason": None},
        "water": {"per_date": True, "dates": DATES, "reason": None},
        "change": {"per_date": False, "available": not partial, "date_a": DATES[-2] if not partial else None,
                   "date_b": DATES[-1] if not partial else None, "reason": "Not included in partial raw-only fixture" if partial else None},
        "moves": {"per_date": False, "available": False, "reason": "Not included in partial raw-only fixture" if partial else "Synthetic temporal classes are illustrative"},
        "fv": {"per_date": True, "dates": [], "available": False,
               "reason": "No optical land-cover source in synthetic demo"},
    }
    summary_path = events_path = None
    summary: dict[str, Any] | None = None
    if not partial:
        # Change product represents the same pair referenced by summary.
        change_delta = hh_series[-1] - hh_series[-2]
        change = np.full((HEIGHT, WIDTH), 255, dtype=np.uint8)
        eligible_pair = np.isfinite(hh_series[-1]) & np.isfinite(hh_series[-2])
        change[eligible_pair] = 0
        change[eligible_pair & (change_delta >= 3.0)] = 1
        change[eligible_pair & (change_delta <= -3.0)] = 2
        change_path = root / f"aois/{AOI_NAME}/products/change.tif"
        _write_raster(change_path, change, transform, nodata=255)
        assets.append({
            "layer": "change", "date": None, "path": change_path.relative_to(root).as_posix(),
            "band": 1, "kind": "categorical", "encoding": "category_uint8", "nodata": 255,
            "crs": CRS, "shape": [HEIGHT, WIDTH],
            "transform": [PIXEL_SIZE_M, 0, 500_000, 0, -PIXEL_SIZE_M, 3_050_000],
            "resolution_m": [PIXEL_SIZE_M, PIXEL_SIZE_M],
        })
        change_mask = change > 0
        eligible = np.all(np.isfinite(np.stack(hh_series)), axis=0) & np.all(np.isfinite(np.stack(hv_series)), axis=0)
        moves = np.full((HEIGHT, WIDTH), 255, dtype=np.uint8)
        moves[eligible] = 1
        moves[eligible & change_mask] = 3
        _write_raster(root / f"aois/{AOI_NAME}/products/moves.tif", moves, transform, nodata=255)
        assets.append({
            "layer": "moves", "date": None, "path": f"aois/{AOI_NAME}/products/moves.tif",
            "band": 1, "kind": "categorical", "encoding": "category_uint8", "nodata": 255,
            "crs": CRS, "shape": [HEIGHT, WIDTH],
            "transform": [PIXEL_SIZE_M, 0, 500_000, 0, -PIXEL_SIZE_M, 3_050_000],
            "resolution_m": [PIXEL_SIZE_M, PIXEL_SIZE_M],
        })
        avail_layers["change"].update(available=True, reason=None)
        avail_layers["moves"].update(available=True, reason=None)
        summary = {
            "aoi": AOI_NAME, "track": "synthetic", "dates": DATES,
            "water_km2": {
                date: float(np.count_nonzero(mask == 1) * PIXEL_SIZE_M**2 / 1_000_000)
                for date, mask in zip(DATES, water_masks)
            },
            "changes": [{"date_a": DATES[-2], "date_b": DATES[-1],
                         "inc_km2": float(np.count_nonzero(change == 1) * PIXEL_SIZE_M**2 / 1_000_000),
                         "dec_km2": float(np.count_nonzero(change == 2) * PIXEL_SIZE_M**2 / 1_000_000),
                         "spans_gap": False, "gap_reason": None}],
            "n_events": 1,
            "moves_pct": {
                "steady": round(float(np.count_nonzero(eligible & ~change_mask) / np.count_nonzero(eligible) * 100), 4),
                "step": round(float(np.count_nonzero(eligible & change_mask) / np.count_nonzero(eligible) * 100), 4),
            },
            "reason": "Synthetic scenario statistics; not scientific estimates.", "gaps": [],
        }
        summary_path = f"aois/{AOI_NAME}/products/summary.json"
        (root / summary_path).write_text(json.dumps(summary, sort_keys=True, separators=(",", ":")) + "\n")
        event_mask = (water_masks[-1] == 1).astype(np.uint8)
        geometries = list(shapes(event_mask, mask=event_mask.astype(bool), transform=transform))
        geometry, _value = max(geometries, key=lambda item: len(json.dumps(item[0])))
        event_geometry = _geometry_to_wgs84(geometry)
        outer = (event_geometry["coordinates"][0] if event_geometry["type"] == "Polygon"
                 else event_geometry["coordinates"][0][0])
        cx = round(float(np.mean([pt[0] for pt in outer])), 6)
        cy = round(float(np.mean([pt[1] for pt in outer])), 6)
        events = {
            "type": "FeatureCollection", "features": [{
                "type": "Feature", "geometry": event_geometry,
                "properties": {"direction": "decrease", "area_km2": summary["water_km2"][DATES[-1]],
                               "d_hh": -5.8, "d_hv": -1.2, "cx": cx, "cy": cy,
                               "date_a": DATES[-2], "date_b": DATES[-1],
                               "spans_gap": False, "gap_reason": None,
                               "explanation": {"driver": "synthetic water expansion", "mechanism": "illustrative",
                                               "confidence": 0.0, "because": ["fictional scenario"],
                                               "cant_tell": ["not a verified event"]}},
            }],
        }
        events_path = f"aois/{AOI_NAME}/products/events.geojson"
        (root / events_path).write_text(json.dumps(events, sort_keys=True, separators=(",", ":")) + "\n")

    provenance = {
        "synthetic": True, "source": "seeded synthetic arrays; no source imagery",
        "generator": "scripts/nisar_make_demo.py", "generator_version": "1",
        "parameters": {"seed": seed, "width": WIDTH, "height": HEIGHT, "pixel_size_m": PIXEL_SIZE_M},
        "exclusions": ["No NASA observations were used."],
        "validation_status": "software consistency fixture only; not scientifically validated",
        "limitations": ["Fictional radar-like signal and event geometry.", "Dates are synthetic scenario dates."],
    }
    prov_path = root / "provenance.json"
    prov_path.write_text(json.dumps(provenance, sort_keys=True, separators=(",", ":")) + "\n")

    referenced: set[str] = {"provenance.json"}
    referenced.update(asset["path"] for asset in assets)
    if summary_path:
        referenced.add(summary_path)
    if events_path:
        referenced.add(events_path)
    files = {name: {"sha256": _sha(root / name), "bytes": (root / name).stat().st_size} for name in sorted(referenced)}
    aoi = {
        "name": AOI_NAME, "bbox": raster_bbox(),
        "track": "synthetic", "story": AOI_STORY,
        "stretch": False, "dates": DATES, "has_summary": summary is not None,
        "availability": {
            "status": "partial" if partial else "ready", "raw_dates": DATES,
            "analysis_dates": DATES, "comparison_groups": [{"id": "synthetic-sequence", "dates": DATES,
                "label": "Synthetic sequence; no acquisition compatibility claim"}],
            "layers": avail_layers, "summary_available": summary is not None,
            "events_available": events_path is not None,
            "limitations": ["Synthetic fields only; no NASA observations were used."],
        },
        "assets": assets, "summary_path": summary_path, "events_path": events_path,
    }
    manifest = {
        "schema_version": 1, "dataset_id": "echo-demo-v1", "mode": "demo", "synthetic": True,
        "title": "Synthetic surface-change demonstration", "disclosure": DISCLOSURE,
        "provenance_path": "provenance.json", "mission_gaps": [], "files": files, "aois": [aoi],
    }
    (root / "bundle.json").write_text(json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n")
    return root


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", required=True, type=Path)
    parser.add_argument("--seed", default=20261114, type=int)
    parser.add_argument("--partial", action="store_true", help="omit summary, events, moves and change products")
    args = parser.parse_args()
    print(make_demo(args.output_root, seed=args.seed, partial=args.partial))


if __name__ == "__main__":
    main()
