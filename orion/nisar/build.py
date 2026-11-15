# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Orchestrate one AOI's date series -> water masks, dB change, change polygons with a driver explanation,
the Dance Card (moves), and a summary — for any AOI/track, any number of dates.

Real NISAR catalogues mix incompatible products across time (different pixel spacing, acquisition mode,
processing maturity/CRID) — stacking those as if they were one series would silently misalign geography.
build() therefore requires every date it stacks to share one grid (crs/transform/shape) and, when a manifest
is available, one catalogue mode; callers pick a compatible cohort explicitly via `selected_dates=`.

Reruns reuse the cached summary only while a cache key (input identity + relevant config) is unchanged.
"""
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import rasterio
import rasterio.warp
from pyproj import Transformer

from orion.nisar.change import change_class, db_change, events as change_events
from orion.nisar.config import (CHANGE_DB, FV_CLASSES, FV_RISE_DB, MIN_OBS_MOVE, MISSION_GAPS, SNOW_ICE_CLASS,
                                 STEP_DB,
                                 aoi as get_aoi, data_root as default_data_root)
from orion.nisar.config import manifest as get_manifest
from orion.nisar.explain import FOREST_CLASSES, Evidence, explain
from orion.nisar.findings import narrative
from orion.nisar.moves import MOVES, classify, move_limits
from orion.nisar.water import water_mask, water_threshold
from orion.nisar.water_screen import SHADOW_LIKELY, dem_path, load_screen, permanent_water_path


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


def _check_aligned_grids(dated_paths):
    """Read metadata only (no pixel data) and raise before any output is written if any date's grid
    (transform/crs/shape) doesn't match the first date's — stacking those would silently misalign geography."""
    ref_date, ref_profile = None, None
    for d, p in dated_paths:
        with rasterio.open(p) as r:
            profile = (r.transform, r.crs, r.height, r.width)
        if ref_profile is None:
            ref_date, ref_profile = d, profile
        elif profile != ref_profile:
            raise ValueError(f"misaligned grid: {d} (transform/crs/shape={profile}) does not match "
                              f"{ref_date} ({ref_profile}); pass selected_dates to build a compatible cohort")


def _check_compatible_modes(aoi_name, dates):
    """Raise if the manifest records more than one catalogue grid 'config' among the dates being stacked.
    This keys on the frame-config number (e.g. "2005" vs "4005" in the granule ID), which is what actually
    determines pixel spacing/grid origin -- confirmed empirically (see docs/lanes/DATA.md) that a dual-pol
    (DHDH) and quad-pol (QPDH) product sharing the same config number share the same grid too, so mixing
    those is fine; mixing config numbers is not, regardless of polarization label. Falls back to the older
    'mode' field for any manifest written before this field existed, so older fixtures still work."""
    man = get_manifest(aoi_name)
    configs = {d: man["dates"][d].get("config", man["dates"][d].get("mode"))
               for d in dates if d in man["dates"] and ("config" in man["dates"][d] or "mode" in man["dates"][d])}
    distinct = sorted(set(configs.values()))
    if len(distinct) > 1:
        raise ValueError(f"incompatible cohort: dates {sorted(configs)} use different catalogue configs "
                          f"{distinct}; pass selected_dates to pick one compatible config")


def _gap_reason(date_a, date_b):
    """Reason string if the pair's interval overlaps a known mission outage (MISSION_GAPS), else None. A change
    across an outage compares dates further apart than the series' usual revisit, so it is flagged, not hidden."""
    for start, end, why in MISSION_GAPS:
        if date_a < end and start < date_b:
            return f"{why} ({start} to {end}) falls between these dates; the change covers a longer interval"
    return None


def _simplified(geometry, tol_m):
    """GeoJSON (EPSG:4326) outline simplified to ~tol_m and rounded to 1e-5 deg (~1 m); areas are computed before.
    The tolerance is in longitude degrees at the outline's latitude (a degree of longitude shrinks toward the poles)."""
    import math
    from shapely.geometry import mapping, shape
    g = shape(geometry)
    tol_deg = tol_m / (111_320 * max(0.2, math.cos(math.radians(g.centroid.y))))
    g = g.simplify(tol_deg, preserve_topology=True)
    rnd = lambda c: [rnd(x) for x in c] if isinstance(c[0], (list, tuple)) else [round(c[0], 5), round(c[1], 5)]  # noqa: E731
    out = mapping(g)
    return {"type": out["type"], "coordinates": rnd(out["coordinates"])}


def _water_flag(frac):
    """Event-level water yes/no from the fraction of its pixels that are water (majority rule); None if unknown."""
    if frac is None:
        return None
    return bool(frac >= 0.5)


def _cache_key(dated_paths, selected_dates, omitted_dates, exclude_dates, context_paths=(), aoi_cfg=None):
    """Identity of everything that can change the output: input file contents (mtime+size) and the processing
    config/code (CHANGE_DB plus every .py file's mtime in this package, so a code edit also invalidates a
    stale cached summary, not just a changed input file). context_paths: optional layers (DEM, permanent water)
    whose arrival or change must also invalidate the cache."""
    h = hashlib.sha256()
    for d, p in dated_paths:
        st = p.stat()
        h.update(f"{d}:{p.name}:{st.st_mtime_ns}:{st.st_size}".encode())
    for p in context_paths:
        h.update(f"{p.name}:{p.stat().st_mtime_ns}:{p.stat().st_size}".encode() if p.exists() else f"{p.name}:-".encode())
    h.update(json.dumps({"selected_dates": selected_dates, "omitted_dates": omitted_dates,
                          "exclude_dates": exclude_dates, "CHANGE_DB": CHANGE_DB,
                          # the AOI's own settings (water_rules, melt_ref, store_min_event_km2, ...) change the output
                          "aoi_cfg": aoi_cfg}, sort_keys=True, default=str).encode())
    for py in sorted(Path(__file__).parent.glob("*.py")):
        h.update(f"{py.name}:{py.stat().st_mtime_ns}".encode())
    return h.hexdigest()


def build(aoi_name, data_root=None, selected_dates=None):
    root = Path(data_root) if data_root is not None else default_data_root()
    cfg = get_aoi(aoi_name)
    stack_dir = root / aoi_name / "stack"
    out_dir = root / aoi_name / "products"
    exclude_dates = cfg.get("exclude_dates", [])

    dated_paths = _find_stack(stack_dir, cfg["track"])
    dated_paths = [(d, p) for d, p in dated_paths if d not in exclude_dates]
    if not dated_paths:
        return BuildResult(out_dir, f"no stack COGs found under {stack_dir} for track {cfg['track']}")

    available_dates = [d for d, _ in dated_paths]
    omitted_dates = []
    if selected_dates is None and cfg.get("analysis_dates"):
        # Default to the AOI's configured compatible cohort (e.g. Gandak's config-2005 dates) rather than every
        # downloaded date, which can mix incompatible catalogue configs. Only dates actually on disk are used.
        selected_dates = [d for d in cfg["analysis_dates"] if d in available_dates]
        if not selected_dates:
            return BuildResult(out_dir, f"none of {aoi_name}'s analysis_dates {cfg['analysis_dates']} have a "
                                        f"stack COG under {stack_dir}")
    if selected_dates is not None:
        missing = [d for d in selected_dates if d not in available_dates]
        if missing:
            raise ValueError(f"selected_dates {missing} not available for {aoi_name}; "
                              f"available: {available_dates}")
        dated_paths = [(d, p) for d, p in dated_paths if d in selected_dates]
        omitted_dates = [d for d in available_dates if d not in selected_dates]

    dates = [d for d, _ in dated_paths]
    aoi_dir = root / aoi_name
    cache_key = _cache_key(dated_paths, selected_dates, omitted_dates, exclude_dates,
                           (dem_path(aoi_dir), permanent_water_path(aoi_dir)), aoi_cfg=cfg)
    summary_path = out_dir / "summary.json"
    if summary_path.exists():
        cached = json.loads(summary_path.read_text())
        if cached.get("provenance", {}).get("cache_key") == cache_key:
            return BuildResult(out_dir, cached.get("reason"), cached)

    _check_aligned_grids(dated_paths)
    _check_compatible_modes(aoi_name, dates)

    out_dir.mkdir(parents=True, exist_ok=True)

    # Load every date's hh/hv into one (T,H,W) cube; grids are already verified aligned above.
    arrays = []
    transform = crs = None
    for _, p in dated_paths:
        with rasterio.open(p) as r:
            arrays.append((r.read(1), r.read(2)))
            if transform is None:
                transform, crs = r.transform, r.crs
    hh = np.stack([a[0] for a in arrays])
    hv = np.stack([a[1] for a in arrays])

    px_km2 = abs(transform.a) * abs(transform.e) / 1e6
    reason_parts = []

    water_km2, dark_on_slope_km2 = {}, {}
    hh_db_mean, hv_db_mean = {}, {}
    # Terrain screen (water_screen.py): where a DEM exists, dark pixels on slopes where still water can't rest
    # become class 2 "likely radar shadow" and are not counted as water.
    screen = load_screen(aoi_dir, transform, crs, hh.shape[1:])
    water_masks = []
    for i, d in enumerate(dates):
        thr = water_threshold(hh[i])  # refit per date (Otsu), so water areas are estimates, not one fixed cut
        m = water_mask(hh[i], thr)
        if screen is not None:
            m = screen.apply(m)
            dark_on_slope_km2[d] = round(float((m == SHADOW_LIKELY).sum()) * px_km2, 6)
        water_masks.append(m)
        water_km2[d] = round(float((m == 1).sum()) * px_km2, 6)
        # "water" categorical layer as its own small GeoTIFF; "hh"/"hv" are served straight from the stack COG
        # (orion/nisar/api.py reads band 1/2 of <track>_<date>.tif directly) — no separate file needed for those.
        _write_u8_geotiff(out_dir / f"water_{d}.tif", m, crs, transform, nodata=255)
        # Whole-AOI brightness trend, independent of the water/change/moves classification: a plain mean
        # over valid pixels per date, so "is this area getting brighter/darker overall" has a real number
        # behind it rather than only ever being inferred from the derived layers.
        hh_db_mean[d] = round(float(np.nanmean(hh[i])), 3)
        hv_db_mean[d] = round(float(np.nanmean(hv[i])), 3)

    epsg = int(str(crs).split(":")[-1])
    all_events = []
    change_summary = []
    worldcover_path = root / aoi_name / "context" / "worldcover.tif"
    worldcover = None
    if worldcover_path.exists():
        with rasterio.open(worldcover_path) as r:
            raw, src_transform, src_crs = r.read(1), r.transform, r.crs
        if (raw.shape, src_transform, src_crs) == ((hh.shape[1], hh.shape[2]), transform, crs):
            worldcover = raw
        else:
            # The fetched raster's own grid (its native 10m pixel spacing) doesn't match this cohort's 20m
            # stack grid -- resample it onto the stack grid once here (nearest, since land-cover classes are
            # categorical) so every pixel-indexed lookup below (_worldcover_at and the FV mask) is addressing
            # the same geography, not silently misaligned.
            worldcover = np.zeros((hh.shape[1], hh.shape[2]), dtype=raw.dtype)
            rasterio.warp.reproject(raw, worldcover, src_transform=src_transform, src_crs=src_crs,
                                     dst_transform=transform, dst_crs=crs,
                                     resampling=rasterio.warp.Resampling.nearest)
    else:
        reason_parts.append("no WorldCover layer: event explanations and the flooded-vegetation layer skip "
                             "land-cover-dependent rules")

    # Flooded vegetation (per-date): double-bounce signature from explain.py's own rule (HH up, HV flat, over
    # forest/cropland/wetland), computed against a dry reference date rather than a fixed threshold, since
    # "flooded" only means something relative to that pixel's normal dry-season brightness. config.py's own
    # per-AOI dry_ref is often a date outside this cohort's grid (real example: Gandak's configured dry_ref,
    # 2026-10-22, uses a different pixel spacing than this cohort) so it can't be diffed pixel-for-pixel here
    # -- the date within *this* cohort with the least standing water is used as a practical stand-in instead,
    # recorded in provenance so it's never mistaken for the configured reference.
    fv_km2 = {}
    # Where radar-dark is mostly not water (dry grassland, bare lava, wet snow), the water-mask-based rules would
    # call ordinary change "flooding"; config turns them off per AOI and the summary says so.
    water_rules = cfg.get("water_rules", True)
    if not water_rules:
        reason_parts.append(f"water rules off for this area ({cfg.get('water_rules_why', 'radar-dark is mostly not water here')}): "
                            "no flooding/receding/flooded-vegetation drivers, no flooded-vegetation layer")
        for stale in out_dir.glob("fv_*.tif"):
            stale.unlink()
    if worldcover is not None and len(dates) >= 2 and water_rules:
        dry_idx = min(range(len(dates)), key=lambda i: water_km2[dates[i]])
        dry_date = dates[dry_idx]
        for i, d in enumerate(dates):
            if i == dry_idx:
                continue
            d_hh = db_change(hh[dry_idx], hh[i])
            d_hv = db_change(hv[dry_idx], hv[i])
            fv = (np.isin(worldcover, FV_CLASSES) & (d_hh >= FV_RISE_DB) & (d_hv < FV_RISE_DB)).astype(np.uint8)
            fv_km2[d] = round(float(fv.sum()) * px_km2, 6)
            _write_u8_geotiff(out_dir / f"fv_{d}.tif", fv, crs, transform, nodata=255)
    else:
        dry_date = None

    # Burn scar / biomass loss (per-date): same physical rule as explain.py's "biomass loss" driver (HV volume
    # scattering collapses when canopy burns away: d_hv <= -STEP_DB), but computed against the cohort's own
    # earliest pass rather than a chosen dry date, since fire is a one-off before/after event, not a seasonal
    # cycle -- the earliest pass is the only honest "before" available without a dedicated pre-event reference.
    # Gated on WorldCover forest/shrub (same classes as explain.py's "biomass loss" rule) when that layer exists:
    # curing summer grass and harvested fields also lose HV, and that isn't burned canopy. Without WorldCover the
    # map is ungated (provenance says which). Either way it can't rule out logging or storm damage, so it's
    # labelled "possible burn scar", not confirmed fire damage.
    burn_km2 = {}
    if len(dates) >= 2:
        base_idx = 0
        base_date = dates[base_idx]
        for i, d in enumerate(dates):
            if i == base_idx:
                continue
            d_hv = db_change(hv[base_idx], hv[i])
            burn = (d_hv <= -STEP_DB) & (np.isin(worldcover, FOREST_CLASSES) if worldcover is not None else True)
            burn = burn.astype(np.uint8)
            burn_km2[d] = round(float(burn.sum()) * px_km2, 6)
            _write_u8_geotiff(out_dir / f"burn_{d}.tif", burn, crs, transform, nodata=255)
    else:
        base_date = None

    # Wet snow (melt), per date: snow/ice (WorldCover 70) whose HH fell >= STEP_DB below its dry-snow reference
    # (mean linear power of the configured winter passes) -- the standard radar wet-snow rule: liquid water in
    # the snowpack absorbs the pulse. Only for AOIs that configure "melt_ref"; refrozen snow returns to normal.
    melt_km2, melt_ref = {}, [d for d in cfg.get("melt_ref", []) if d in dates]
    if melt_ref and worldcover is not None:
        with np.errstate(invalid="ignore", divide="ignore"):
            ref = 10 * np.log10(np.nanmean(np.stack([10 ** (hh[dates.index(d)] / 10) for d in melt_ref]), axis=0))
        snow = worldcover == SNOW_ICE_CLASS
        for i, d in enumerate(dates):
            if d in melt_ref:
                continue
            wet = (snow & (db_change(ref, hh[i]) <= -STEP_DB)).astype(np.uint8)
            melt_km2[d] = round(float(wet.sum()) * px_km2, 6)
            _write_u8_geotiff(out_dir / f"melt_{d}.tif", wet, crs, transform, nodata=255)

    to_grid = Transformer.from_crs("EPSG:4326", crs, always_xy=True) if worldcover is not None else None
    inv_transform = ~transform

    def _worldcover_at(lon, lat):
        """Look up the WorldCover class at an event's lon/lat centroid, on the same grid as hh/hv (reprojected
        there by context.fetch_worldcover) — None if there's no layer, the point falls outside it, or the
        pixel is nodata (class 0, not a real ESA WorldCover code)."""
        if worldcover is None:
            return None
        x, y = to_grid.transform(lon, lat)
        col, row = inv_transform * (x, y)
        row, col = int(row), int(col)
        if not (0 <= row < worldcover.shape[0] and 0 <= col < worldcover.shape[1]):
            return None
        val = int(worldcover[row, col])
        return val or None

    for i in range(len(dates) - 1):
        d_hh = db_change(hh[i], hh[i + 1])
        d_hv = db_change(hv[i], hv[i + 1])
        cls = change_class(d_hh, CHANGE_DB)
        feats = change_events(cls, d_hh, d_hv, transform, epsg,
                              water_before=water_masks[i], water_after=water_masks[i + 1])
        gap = _gap_reason(dates[i], dates[i + 1])
        for f in feats:
            props = f["properties"]
            props["date_a"], props["date_b"] = dates[i], dates[i + 1]
            props["spans_gap"], props["gap_reason"] = gap is not None, gap
            wc = _worldcover_at(props["cx"], props["cy"])
            ev = Evidence(d_hh=props["d_hh"], d_hv=props["d_hv"], worldcover=wc,
                          water_before=_water_flag(props.get("water_before_frac")) if water_rules else None,
                          water_after=_water_flag(props.get("water_after_frac")) if water_rules else None,
                          water_rules=water_rules)
            x = explain(ev)
            props["explanation"] = {
                "driver": x.driver, "mechanism": x.mechanism, "confidence": x.confidence,
                # API contract: both are lists of plain strings (explain.py keeps cant_tell as one sentence).
                "because": [str(b) for b in x.because],
                "cant_tell": [x.cant_tell] if isinstance(x.cant_tell, str) and x.cant_tell
                else [str(c) for c in (x.cant_tell or [])],
            }
        all_events.extend(feats)
        inc_km2 = round(float((cls == 1).sum()) * px_km2, 6)
        dec_km2 = round(float((cls == 2).sum()) * px_km2, 6)
        change_summary.append({"date_a": dates[i], "date_b": dates[i + 1], "inc_km2": inc_km2, "dec_km2": dec_km2,
                               "spans_gap": gap is not None, "gap_reason": gap})
        if i == len(dates) - 2:  # the most recent pair is what the dashboard's "change" layer shows
            _write_u8_geotiff(out_dir / "change.tif", cls, crs, transform, nodata=255)

    moves_pct = {}
    reason_parts.extend(move_limits(len(dates)))
    if len(dates) >= MIN_OBS_MOVE:
        codes, when = classify(hh, hv, tuple(dates))
        valid = codes != 0
        total_valid = max(int(valid.sum()), 1)
        for idx, name in enumerate(MOVES):
            moves_pct[name] = round(float((codes == idx).sum()) / total_valid * 100, 2) if idx > 0 else None
        moves_pct = {k: v for k, v in moves_pct.items() if v is not None}
        _write_u8_geotiff(out_dir / "moves.tif", codes, crs, transform, nodata=0)

    summary = {
        "aoi": aoi_name, "track": cfg["track"], "dates": dates,
        "water_km2": water_km2, "hh_db_mean": hh_db_mean, "hv_db_mean": hv_db_mean, "fv_km2": fv_km2,
        "burn_km2": burn_km2, "melt_km2": melt_km2,
        "changes": change_summary, "n_events": len(all_events), "water_rules": water_rules,
        # Changed area per proposed driver over the whole series (Story tab: natural vs human drivers).
        "driver_km2": {d: round(sum(f["properties"]["area_km2"] for f in all_events
                                    if f["properties"]["explanation"]["driver"] == d), 3)
                       for d in sorted({f["properties"]["explanation"]["driver"] for f in all_events})},
        "moves_pct": moves_pct, "reason": "; ".join(reason_parts) or None,
        "gaps": [[s, e, why] for s, e, why in MISSION_GAPS],
        "provenance": {"selected_dates": selected_dates, "omitted_dates": omitted_dates, "cache_key": cache_key,
                        "fv_dry_ref": dry_date, "burn_base_date": base_date,
                        "burn_landcover_gate": "WorldCover trees/shrub/mangroves" if worldcover is not None else None,
                        "melt_ref": melt_ref or None,
                        "water_screen": screen.describe() if screen is not None else None},
    }
    if screen is not None:
        summary["dark_on_slope_km2"] = dark_on_slope_km2
    if cfg.get("store_min_event_km2"):
        summary["events_stored_min_km2"] = cfg["store_min_event_km2"]
    summary["narrative"] = narrative(summary)
    summary_path.write_text(json.dumps(summary, indent=2))
    # No indent/pretty-printing here: this file is machine-served (api.py), never hand-edited, and with
    # thousands of real speckle-driven events per-number newlines would multiply its size for no reason.
    # Long series over big scenes produce tens of thousands of speckle-sized regions (e.g. Vatnajökull: 79,100, a
    # 156 MB file, 90% under 0.1 km² holding 12% of the changed area). An AOI can store only regions >= a minimum
    # size; n_events and driver_km2 above still count every region, and the summary records the cut-off.
    store_min = cfg.get("store_min_event_km2")
    stored = [f for f in all_events if f["properties"]["area_km2"] >= store_min] if store_min else all_events
    if store_min:  # and simplify outlines to one pixel: pixel-edge staircases are most of the file size
        stored = [{**f, "geometry": _simplified(f["geometry"], abs(transform.a))} for f in stored]
    (out_dir / "events.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": stored}, separators=(",", ":")))
    return BuildResult(out_dir, "; ".join(reason_parts) or None, summary)
