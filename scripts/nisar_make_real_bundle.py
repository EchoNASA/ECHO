#!/usr/bin/env python3
# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Package the real, already-built Gandak/Rasuwa data (orion.nisar.build output under data/nisar/<aoi>/)
into the bundle.json format orion.nisar.bundle.Bundle.load()/RealProvider expect.

Honest about the raw/analysis split per AOI: every downloaded stack date gets hh/hv raster assets ("raw"),
but water/change/moves/summary/events only exist for the subset of dates that are actually one compatible
cohort (same grid, same catalogue config) -- the real limitation documented in docs/lanes/DATA.md, not
something this script invents or hides. mode="real", synthetic=False throughout; no synthetic values appear
anywhere in this bundle.
"""
import hashlib
import json
import sys
from pathlib import Path

import rasterio

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from orion.nisar.config import MISSION_GAPS, aoi as get_aoi, data_root, manifest as get_manifest  # noqa: E402

# The real, scientifically-compatible cohort per AOI now lives in config.AOIS[<aoi>]["analysis_dates"] (see
# docs/lanes/DATA.md Task 1/5) -- the same list build() uses by default, so the bundle and the build can't drift.
# Every other downloaded date for that AOI is still served as raw HH/HV imagery, just not part of the analysis.
LIMITATIONS = {
    "nepal_gandak": [
        "2026-06-24, 2026-07-18, 2026-08-11 and 2026-10-22 use a different acquisition config (10 m pixels, "
        "catalogue config 4005) than the 20 m analysis cohort (config 2005) and cannot be stacked with it "
        "pixel-for-pixel; only raw HH/HV imagery is available for those dates, no water/change/Dance Card.",
        "2026-11-03 shares the 20 m grid but uses a newer processing baseline (CRID P05036 vs the cohort's "
        "P05023) and was conservatively excluded pending a cross-baseline radiometric check.",
    ],
    "nepal_rasuwa": [
        "17 earlier acquisitions (Nov 2025-Jun 2026) are experimental-grade (X-prefix CRID, no production "
        "alternative existed yet) and were not downloaded for analysis.",
        "2026-10-30 uses a newer processing baseline (CRID P05036 vs the cohort's P05023) and was "
        "conservatively excluded pending a cross-baseline radiometric check, same caution as Gandak.",
    ],
    "haylibubbi_volcano": [
        "Only 4 of 28 available dates on track 172A_008 were fetched; too sparse (<6 obs) for Dance Card "
        "time-series classification.",
        "Bare rock, lava and sand (95% of the scene in WorldCover) are radar-dark like water, so the open-water layer "
        "over-counts here; the water numbers are not used in the story.",
        "Ground deformation from the dike (the main volcanic signal) needs interferometric phase (NISAR GUNW), "
        "not the backscatter (GCOV) used here, so uplift and subsidence are not measured.",
    ],
    "khumbu_glacier": [
        "Only 4 of 16 available dates on track 048D_074 were fetched; too sparse (<6 obs) for Dance Card "
        "time-series classification.",
        "The 4 passes come from three processing versions (2025-11-25 experimental X05009; 2026-07-11 and "
        "2026-09-21 P05023; 2026-11-08 P05036), so part of any change between them can be calibration rather than "
        "ice: on snow and ice HH is +1.5 dB brighter in July than in November, the opposite of a melt signal.",
        "Glacier flow speed needs feature tracking or interferometry between passes; backscatter (GCOV) shows "
        "where the surface changed (wet snow, melt, debris), not how fast the ice moved.",
        "Wet snow is radar-dark like water, so the open-water layer is not used for this area.",
    ],
    "lake_poopo": [
        "2026-11-01 uses a newer processing baseline (CRID P05036 vs the cohort's P05023) and was left out, same "
        "caution as Gandak and Rasuwa.",
        "A dry salt crust is very smooth and can be radar-dark like water, so near the shore the water mask may "
        "count dry lake bed as water; the Sentinel-2 check points test this.",
    ],
    "vatnajokull": [
        "2026-10-27 uses a newer processing baseline (CRID P05036 vs the cohort's P05023) and was left out.",
        "Raw 10 m products averaged to 20 m (linear power) before despeckling, like the other areas' 20 m cohorts.",
        "The wet-snow layer shows where snow is melting on each evening pass, not how much ice was lost; ice "
        "thinning needs elevation change or interferometry.",
    ],
    "crosswhite_fire": [
        "2026-09-13 was excluded: HH/HV both jumped +2-3 dB nearly uniformly across the whole ~2280 km^2 "
        "scene (checked per-quadrant, <0.2 dB variation) -- a real fire can't brighten an entire frame "
        "evenly, so this is a radiometric calibration anomaly on that one pass, not real backscatter change.",
        "WorldCover marks 70% of this scene as grassland: dry grass, shadow and bare soil are radar-dark like "
        "water, so the open-water layer over-counts here and is not used in the story.",
    ],
}


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def _raster_meta(path: Path):
    with rasterio.open(path) as r:
        return {"crs": str(r.crs), "shape": [r.height, r.width],
                "transform": [r.transform.a, r.transform.b, r.transform.c,
                               r.transform.d, r.transform.e, r.transform.f],
                "resolution_m": [abs(r.transform.a), abs(r.transform.e)]}


def _find_stack(stack_dir: Path, track: str):
    out = []
    for p in sorted(stack_dir.glob(f"{track}_*.tif")):
        date_part = p.stem.split("_")[-1]
        out.append((f"{date_part[:4]}-{date_part[4:6]}-{date_part[6:8]}", p))
    return sorted(out)


def _latest_change_pair(products_dir: Path):
    """(date_a, date_b) of the pair build() wrote to change.tif (the summary's last change), or (None, None)."""
    summary_path = products_dir / "summary.json"
    if not summary_path.exists():
        return (None, None)
    changes = json.loads(summary_path.read_text()).get("changes") or []
    return (changes[-1]["date_a"], changes[-1]["date_b"]) if changes else (None, None)


def check_cohort(aoi_name: str, products_dir: Path, analysis_dates: list):
    """Refuse to pack change/moves/summary/events built from a different date set than the advertised cohort:
    summary.provenance.selected_dates (what build() actually stacked) must equal analysis_dates."""
    summary_path = products_dir / "summary.json"
    if not summary_path.exists():
        return
    summary = json.loads(summary_path.read_text())
    built = (summary.get("provenance") or {}).get("selected_dates")
    if built is None:
        built = summary.get("dates")
    if list(built or []) != list(analysis_dates):
        raise ValueError(f"{aoi_name}: products were built from dates {built}, not the analysis cohort "
                         f"{analysis_dates}; rebuild with build('{aoi_name}') before packing")


def build_aoi_entry(aoi_name: str, root: Path, bundle_root: Path):
    cfg = get_aoi(aoi_name)
    stack_dir = root / aoi_name / "stack"
    products_dir = root / aoi_name / "products"
    dated_paths = _find_stack(stack_dir, cfg["track"])
    raw_dates = [d for d, _ in dated_paths]
    analysis_dates = [d for d in cfg.get("analysis_dates", []) if d in raw_dates]
    check_cohort(aoi_name, products_dir, analysis_dates)

    assets = []
    for d, p in dated_paths:
        rel = p.relative_to(bundle_root).as_posix()
        meta = _raster_meta(p)
        for layer, band in (("hh", 1), ("hv", 2)):
            assets.append({"layer": layer, "date": d, "path": rel, "band": band, "kind": "gray",
                            "encoding": "gamma0_db_float32", "nodata_is_nan": True, **meta})

    water_dates = []
    for d in analysis_dates:
        wp = products_dir / f"water_{d}.tif"
        if wp.exists():
            water_dates.append(d)
            meta = _raster_meta(wp)
            assets.append({"layer": "water", "date": d, "path": wp.relative_to(bundle_root).as_posix(),
                            "band": 1, "kind": "categorical", "encoding": "category_uint8", "nodata": 255, **meta})

    fv_dates = []
    for d in analysis_dates:
        fp = products_dir / f"fv_{d}.tif"
        if fp.exists():
            fv_dates.append(d)
            meta = _raster_meta(fp)
            assets.append({"layer": "fv", "date": d, "path": fp.relative_to(bundle_root).as_posix(),
                            "band": 1, "kind": "categorical", "encoding": "category_uint8", "nodata": 255, **meta})

    burn_dates = []
    for d in analysis_dates:
        fp = products_dir / f"burn_{d}.tif"
        if fp.exists():
            burn_dates.append(d)
            meta = _raster_meta(fp)
            assets.append({"layer": "burn", "date": d, "path": fp.relative_to(bundle_root).as_posix(),
                            "band": 1, "kind": "categorical", "encoding": "category_uint8", "nodata": 255, **meta})

    melt_dates = []
    for d in analysis_dates:
        fp = products_dir / f"melt_{d}.tif"
        if fp.exists():
            melt_dates.append(d)
            meta = _raster_meta(fp)
            assets.append({"layer": "melt", "date": d, "path": fp.relative_to(bundle_root).as_posix(),
                            "band": 1, "kind": "categorical", "encoding": "category_uint8", "nodata": 255, **meta})

    avail_layers = {
        "hh": {"per_date": True, "dates": raw_dates, "reason": None},
        "hv": {"per_date": True, "dates": raw_dates, "reason": None},
        "water": {"per_date": True, "dates": water_dates,
                   "reason": None if water_dates else "no compatible analysis cohort built yet"},
        "fv": {"per_date": True, "dates": fv_dates,
               "reason": None if fv_dates else "no WorldCover layer for this AOI yet: flooded-vegetation "
                                                "detection needs land cover to tell flooded canopy from open water"},
        "burn": {"per_date": True, "dates": burn_dates,
                 "reason": None if burn_dates else "no compatible analysis cohort built yet"},
        "melt": {"per_date": True, "dates": melt_dates,
                 "reason": None if melt_dates else "wet-snow layer is only built for glacier areas with a dry-winter "
                                                   "reference (melt_ref in config)"},
    }
    change_pair = _latest_change_pair(products_dir)
    for layer, fname, nodata in (("change", "change.tif", 255), ("moves", "moves.tif", 0)):
        fp = products_dir / fname
        if fp.exists():
            meta = _raster_meta(fp)
            assets.append({"layer": layer, "date": None, "path": fp.relative_to(bundle_root).as_posix(),
                            "band": 1, "kind": "categorical", "encoding": "category_uint8", "nodata": nodata, **meta})
            avail_layers[layer] = {"per_date": False, "available": True, "reason": None}
        else:
            avail_layers[layer] = {"per_date": False, "available": False, "reason": "not built"}
        if layer == "change":  # same contract as the demo bundle: which pair change.tif shows
            avail_layers[layer]["date_a"], avail_layers[layer]["date_b"] = (
                change_pair if avail_layers[layer]["available"] else (None, None))

    summary_path = products_dir / "summary.json"
    events_path = products_dir / "events.geojson"
    summary_rel = summary_path.relative_to(bundle_root).as_posix() if summary_path.exists() else None
    events_rel = events_path.relative_to(bundle_root).as_posix() if events_path.exists() else None

    man = get_manifest(aoi_name)
    comparison_groups = [{"id": f"{man['dates'].get(analysis_dates[0], {}).get('config', 'cohort')}-production",
                           "dates": analysis_dates,
                           "label": "One compatible grid/config, one production processing baseline"}] \
        if analysis_dates else []

    return {
        "name": aoi_name, "bbox": list(cfg["bbox"]), "track": cfg["track"], "story": cfg["story"],
        "stretch": cfg["stretch"], "dates": raw_dates, "has_summary": summary_rel is not None,
        "availability": {
            "status": "ready" if analysis_dates else "partial",
            "raw_dates": raw_dates, "analysis_dates": analysis_dates,
            "comparison_groups": comparison_groups, "layers": avail_layers,
            "summary_available": summary_rel is not None, "events_available": events_rel is not None,
            "limitations": LIMITATIONS.get(aoi_name, []),
        },
        "assets": assets, "summary_path": summary_rel, "events_path": events_rel,
    }, {f: {} for f in []}  # (file registry filled by caller from referenced paths)


# Everything else the API serves straight from an AOI folder (3D terrain/water/trees, land cover and DEM for the
# region stories and terrain probe, check points + images, fire / C-band comparisons). Registered so the bundle
# is complete: the R2 loader downloads exactly the registered files.
SERVED_DIRS = ("terrain", "context", "products/water3d", "products/veg3d", "products/checkpoints",
               "products/fire_compare")
SERVED_FILES = ("products/checkpoints.json", "products/fire_compare.json", "products/cband_compare.json",
                "products/optical_water.json")


def served_extras(aoi_dir: Path, bundle_root: Path):
    """Relative paths of served extras under aoi_dir. Never hidden files (e.g. an Earthdata login cookie left by a
    download), *.h5 granules or _tmp*/_scratch leftovers."""
    out = set()
    for d in SERVED_DIRS:
        for p in (aoi_dir / d).rglob("*") if (aoi_dir / d).is_dir() else ():
            rel = p.relative_to(aoi_dir)
            if p.is_file() and not any(part.startswith((".", "_tmp", "_scratch")) for part in rel.parts) \
                    and p.suffix != ".h5":
                out.add(p.relative_to(bundle_root).as_posix())
    out.update((aoi_dir / f).relative_to(bundle_root).as_posix() for f in SERVED_FILES if (aoi_dir / f).is_file())
    return out


def make_real_bundle(output_root, data_root_override=None):
    bundle_root = Path(output_root).resolve()
    bundle_root.mkdir(parents=True, exist_ok=True)
    root = (Path(data_root_override) if data_root_override else data_root()).resolve()

    aois = []
    for aoi_name in ("nepal_gandak", "nepal_rasuwa", "haylibubbi_volcano", "khumbu_glacier", "crosswhite_fire",
                     "lake_poopo", "vatnajokull"):
        if not (root / aoi_name / "stack").exists():
            continue
        entry, _ = build_aoi_entry(aoi_name, root, bundle_root)
        aois.append(entry)

    provenance = {
        "synthetic": False,
        "source": "NASA NISAR L2 GCOV, Earthdata (ASF DAAC), commissioning-phase data",
        "generator": "scripts/nisar_make_real_bundle.py", "generator_version": "1",
        "parameters": {"aois": [a["name"] for a in aois]},
        "exclusions": [item for a in aois for item in a["availability"]["limitations"]],
        "validation_status": "orion.nisar.build() pipeline output; not independently peer-reviewed",
        "limitations": ["Dates outside each AOI's analysis cohort are raw imagery only (no water/change/"
                         "Dance Card); see each AOI's own limitations for why.",
                         "Driver explanations are deterministic physics rules over measured dB/land-cover, "
                         "not a calibrated statistical model -- confidence values are heuristic."],
    }
    (bundle_root / "provenance.json").write_text(json.dumps(provenance, sort_keys=True, separators=(",", ":")) + "\n")

    referenced = {"provenance.json"}
    for a in aois:
        referenced.update(asset["path"] for asset in a["assets"])
        if a["summary_path"]:
            referenced.add(a["summary_path"])
        if a["events_path"]:
            referenced.add(a["events_path"])
        referenced.update(served_extras(bundle_root / a["name"], bundle_root))
    files = {name: {"sha256": _sha(bundle_root / name), "bytes": (bundle_root / name).stat().st_size}
             for name in sorted(referenced)}

    manifest = {
        "schema_version": 1, "dataset_id": "echo-real-v1", "mode": "real", "synthetic": False,
        "title": "Dancing with the SARs — real NISAR observations",
        "disclosure": "Real NISAR L2 GCOV radar observations from NASA's commissioning-phase mission data; "
                      "see provenance.json for per-AOI compatibility limitations.",
        "provenance_path": "provenance.json", "mission_gaps": list(MISSION_GAPS), "files": files, "aois": aois,
    }
    (bundle_root / "bundle.json").write_text(json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n")
    return bundle_root


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", required=True, type=Path)
    parser.add_argument("--data-root", type=Path, default=None)
    args = parser.parse_args()
    print(make_real_bundle(args.output_root, args.data_root))
