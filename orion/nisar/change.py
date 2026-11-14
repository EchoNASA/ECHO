# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Signed dB change, classification and change polygons for a two-date pair.

Deliberately does not label every radar change as flooding — this only classifies a *direction* (brighter/darker)
and magnitude in HH dB; orion/nisar/build.py decides what to call that for the pilot summary, and keeps "could be
X or Y" language rather than asserting a single cause from two dates.
"""
import numpy as np
from pyproj import Transformer
from rasterio.features import shapes
from scipy import ndimage
from shapely.geometry import mapping, shape

from orion.change.gate import components
from orion.nisar.config import CHANGE_DB, MIN_EVENT_PX


def db_change(before, after):
    """after - before, in dB. NaN propagates (either date nodata -> nodata)."""
    return (after.astype(np.float32) - before.astype(np.float32))


def change_class(d, thr=None):
    """uint8: 1 = increase (d >= thr), 2 = decrease (d <= -thr), 0 = no significant change, 255 = nodata (NaN)."""
    thr = CHANGE_DB if thr is None else thr
    out = np.where(~np.isfinite(d), 255,
                    np.where(d >= thr, 1, np.where(d <= -thr, 2, 0))).astype(np.uint8)
    return out


def _valid_fraction(mask_u8, lab, labels):
    """Per-label fraction of pixels with mask_u8 == 1 among that label's pixels where mask_u8 is valid (!= 255);
    NaN for a label with no valid mask pixels."""
    valid = (mask_u8 != 255)
    n_valid = np.atleast_1d(ndimage.sum(valid, labels=lab, index=labels)).astype(np.float64)
    n_one = np.atleast_1d(ndimage.sum(mask_u8 == 1, labels=lab, index=labels)).astype(np.float64)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(n_valid > 0, n_one / np.maximum(n_valid, 1), np.nan)


def events(cls, d_hh, d_hv, grid_transform, epsg, min_px=None, water_before=None, water_after=None):
    """One GeoJSON Feature (EPSG:4326) per connected component of cls==1 or cls==2 with >= min_px pixels.
    Properties: date-agnostic here (build.py adds date_a/date_b); direction, area_km2, d_hh, d_hv (mean), cx, cy.
    If water_before/water_after (water_mask() uint8 arrays, 1=water, 255=nodata) are given, also
    water_before_frac / water_after_frac: the fraction of the event's pixels that were water on each date."""
    min_px = MIN_EVENT_PX if min_px is None else min_px
    feats = []
    if grid_transform is None:
        return feats  # no-change short-circuit (tests pass transform=None when cls is all zeros)
    to_lonlat = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    px_area_m2 = abs(grid_transform.a) * abs(grid_transform.e)
    for code, direction in ((1, "increase"), (2, "decrease")):
        mask = cls == code
        if not mask.any():
            continue
        lab, regions = components(mask, min_px=min_px)
        if not regions:
            continue
        labels = [r.label for r in regions]
        # One full-array pass per statistic (scipy.ndimage, C-implemented) instead of building a fresh
        # H*W boolean mask and rescanning per component — matters once there are hundreds of real speckle-driven
        # components on a multi-million-pixel image (this was previously O(n_components * H * W)).
        mean_hh = ndimage.mean(d_hh, labels=lab, index=labels)
        mean_hv = ndimage.mean(d_hv, labels=lab, index=labels)
        mean_hh = np.atleast_1d(mean_hh)
        mean_hv = np.atleast_1d(mean_hv)
        wb = _valid_fraction(water_before, lab, labels) if water_before is not None else None
        wa = _valid_fraction(water_after, lab, labels) if water_after is not None else None
        # One polygonize pass over the whole labeled array -> {label: geometry}, not one shapes() call per region.
        # Simplify in the source CRS (meters) at a half-pixel tolerance before reprojecting: this only removes
        # near-collinear staircase vertices from the raster-to-polygon conversion, it does not change area_km2
        # (computed from the pixel count above, not the geometry) or which pixels/components were detected.
        simplify_tol_m = abs(grid_transform.a) / 2
        geoms_by_label = {int(val): mapping(shape(geom).simplify(simplify_tol_m, preserve_topology=True))
                           for geom, val in shapes(lab.astype(np.int32), mask=lab > 0, transform=grid_transform)
                           if int(val) in labels}
        for i_region, (r, m_hh, m_hv) in enumerate(zip(regions, mean_hh, mean_hv)):
            area_m2 = r.area * px_area_m2
            cy_px, cx_px = r.centroid
            cx, cy = grid_transform * (cx_px, cy_px)
            lon, lat = to_lonlat.transform(cx, cy)
            geom = geoms_by_label.get(r.label)
            # Rounded to ~0.1 m at this latitude (1e-6 deg) — plenty for a map display, far below GCOV's own
            # pixel size, and keeps the served GeoJSON from carrying full float64 (~17 significant digit) noise.
            def _ll(x, y):
                lo, la = to_lonlat.transform(x, y)
                return [round(lo, 6), round(la, 6)]
            if geom is not None and geom["type"] == "Polygon":
                geom = {"type": geom["type"], "coordinates": [[_ll(x, y) for x, y in ring]
                                                                for ring in geom["coordinates"]]}
            elif geom is not None:  # rare: simplify split a pinched component into a MultiPolygon
                geom = {"type": geom["type"],
                        "coordinates": [[[_ll(x, y) for x, y in ring] for ring in poly]
                                         for poly in geom["coordinates"]]}
            feats.append({
                "type": "Feature",
                "geometry": geom,
                "properties": {
                    "direction": direction,
                    "area_km2": round(area_m2 / 1e6, 6),
                    "d_hh": float(m_hh),
                    "d_hv": float(m_hv),
                    "cx": float(lon), "cy": float(lat),
                },
            })
            for key, frac in (("water_before_frac", wb), ("water_after_frac", wa)):
                if frac is not None:
                    v = float(frac[i_region])
                    feats[-1]["properties"][key] = round(v, 4) if np.isfinite(v) else None
    return feats
