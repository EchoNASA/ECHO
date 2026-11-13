# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Orchestrate one AOI's full date series -> water masks, dB change between consecutive dates, change polygons
with a driver explanation, the Dance Card (moves), and a summary — for any AOI/track, any number of dates.

Reruns reuse existing output when the stack files haven't changed since the last successful build.
"""
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import rasterio

from orion.nisar.change import change_class, db_change, events as change_events
from orion.nisar.config import CHANGE_DB, aoi as get_aoi, data_root as default_data_root
from orion.nisar.explain import Evidence, explain
from orion.nisar.moves import MOVES, classify
from orion.nisar.water import water_mask, water_threshold


@dataclass
class BuildResult:
    out_dir: Path
    reason: str | None
    summary: dict | None = None


def _write_u8_geotiff(path, band, crs, transform, nodata=255):
    """Single-band uint8 GeoTIFF so rio-tiler can serve real map tiles for a categorical layer. `band` already
    uses the style.py convention for that layer (e.g. water_mask()'s 0=land/1=water/255=nodata, unchanged)."""
    with rasterio.open(path, "w", driver="GTiff", dtype=np.uint8, count=1,
                       height=band.shape[0], width=band.shape[1], crs=crs, transform=transform,
                       nodata=nodata) as dst:
        dst.write(band[None])


def _find_stack(stack_dir, track):
    files = sorted(stack_dir.glob(f"{track}_*.tif"))
    out = []
    for p in files:
        date_part = p.stem.split("_")[-1]
        date = f"{date_part[:4]}-{date_part[4:6]}-{date_part[6:8]}"
        out.append((date, p))
    out.sort()
    return out


def build(aoi_name, data_root=None):
    root = Path(data_root) if data_root is not None else default_data_root()
    cfg = get_aoi(aoi_name)
    stack_dir = root / aoi_name / "stack"
    out_dir = root / aoi_name / "products"

    dated_paths = _find_stack(stack_dir, cfg["track"])
    dated_paths = [(d, p) for d, p in dated_paths if d not in cfg["exclude_dates"]]
    if not dated_paths:
        return BuildResult(out_dir, f"no stack COGs found under {stack_dir} for track {cfg['track']}")

    marker = out_dir / ".done"
    newest_input = max(p.stat().st_mtime for _, p in dated_paths)
    if marker.exists() and marker.stat().st_mtime >= newest_input:
        summary = json.loads((out_dir / "summary.json").read_text())
        return BuildResult(out_dir, None, summary)

    out_dir.mkdir(parents=True, exist_ok=True)
    dates = [d for d, _ in dated_paths]

    # Load every date's hh/hv into one (T,H,W) cube, cropped to the smallest common shape (consecutive dates on
    # the same track/frame should already match; this guards a stray mismatched file rather than crashing).
    arrays = []
    transform = crs = None
    for _, p in dated_paths:
        with rasterio.open(p) as r:
            arrays.append((r.read(1), r.read(2)))
            if transform is None:
                transform, crs = r.transform, r.crs
    min_h = min(a[0].shape[0] for a in arrays)
    min_w = min(a[0].shape[1] for a in arrays)
    hh = np.stack([a[0][:min_h, :min_w] for a in arrays])
    hv = np.stack([a[1][:min_h, :min_w] for a in arrays])

    px_km2 = abs(transform.a) * abs(transform.e) / 1e6
    reason_parts = []

    water_km2 = {}
    for i, d in enumerate(dates):
        thr = water_threshold(hh[i])
        m = water_mask(hh[i], thr)
        water_km2[d] = round(float((m == 1).sum()) * px_km2, 6)
        # "water" categorical layer as its own small GeoTIFF; "hh"/"hv" are served straight from the stack COG
        # (orion/nisar/api.py reads band 1/2 of <track>_<date>.tif directly) — no separate file needed for those.
        _write_u8_geotiff(out_dir / f"water_{d}.tif", m, crs, transform, nodata=255)

    epsg = int(str(crs).split(":")[-1])
    all_events = []
    change_summary = []
    worldcover_path = root / aoi_name / "context" / "worldcover.tif"
    worldcover = None
    if worldcover_path.exists():
        with rasterio.open(worldcover_path) as r:
            worldcover = r.read(1)
    else:
        reason_parts.append("no WorldCover layer: event explanations skip land-cover-dependent rules")

    for i in range(len(dates) - 1):
        d_hh = db_change(hh[i], hh[i + 1])
        d_hv = db_change(hv[i], hv[i + 1])
        cls = change_class(d_hh, CHANGE_DB)
        feats = change_events(cls, d_hh, d_hv, transform, epsg)
        for f in feats:
            f["properties"]["date_a"], f["properties"]["date_b"] = dates[i], dates[i + 1]
            ev = Evidence(d_hh=f["properties"]["d_hh"], d_hv=f["properties"]["d_hv"], worldcover=None)
            x = explain(ev)
            f["properties"]["explanation"] = {
                "driver": x.driver, "mechanism": x.mechanism, "confidence": x.confidence,
                "because": x.because, "cant_tell": x.cant_tell,
            }
        all_events.extend(feats)
        inc_km2 = round(float((cls == 1).sum()) * px_km2, 6)
        dec_km2 = round(float((cls == 2).sum()) * px_km2, 6)
        change_summary.append({"date_a": dates[i], "date_b": dates[i + 1], "inc_km2": inc_km2, "dec_km2": dec_km2})
        if i == len(dates) - 2:  # the most recent pair is what the dashboard's "change" layer shows
            _write_u8_geotiff(out_dir / "change.tif", cls, crs, transform, nodata=255)

    moves_pct = {}
    if len(dates) >= 2:
        codes, when = classify(hh, hv, tuple(dates))
        valid = codes != 0
        total_valid = max(int(valid.sum()), 1)
        for idx, name in enumerate(MOVES):
            moves_pct[name] = round(float((codes == idx).sum()) / total_valid * 100, 2) if idx > 0 else None
        moves_pct = {k: v for k, v in moves_pct.items() if v is not None}
        _write_u8_geotiff(out_dir / "moves.tif", codes, crs, transform, nodata=0)

    summary = {
        "aoi": aoi_name, "track": cfg["track"], "dates": dates,
        "water_km2": water_km2, "changes": change_summary, "n_events": len(all_events),
        "moves_pct": moves_pct, "reason": "; ".join(reason_parts) or None,
        "gaps": [[s, e, why] for s, e, why in __import__("orion.nisar.config", fromlist=["MISSION_GAPS"]).MISSION_GAPS],
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    (out_dir / "events.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": all_events}, indent=2))
    marker.touch()
    return BuildResult(out_dir, "; ".join(reason_parts) or None, summary)
