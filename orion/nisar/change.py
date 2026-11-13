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


def events(cls, d_hh, d_hv, grid_transform, epsg, min_px=None):
    """One GeoJSON Feature (EPSG:4326) per connected component of cls==1 or cls==2 with >= min_px pixels.
    Properties: date-agnostic here (build.py adds date_a/date_b); direction, area_km2, d_hh, d_hv (mean), cx, cy."""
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
        # One polygonize pass over the whole labeled array -> {label: geometry}, not one shapes() call per region.
        geoms_by_label = {int(val): geom for geom, val in shapes(lab.astype(np.int32), mask=lab > 0,
                                                                  transform=grid_transform) if int(val) in labels}
        for r, m_hh, m_hv in zip(regions, mean_hh, mean_hv):
            area_m2 = r.area * px_area_m2
            cy_px, cx_px = r.centroid
            cx, cy = grid_transform * (cx_px, cy_px)
            lon, lat = to_lonlat.transform(cx, cy)
            geom = geoms_by_label.get(r.label)
            if geom is not None:
                geom = {"type": geom["type"],
                        "coordinates": [[list(to_lonlat.transform(x, y)) for x, y in ring]
                                        for ring in geom["coordinates"]]}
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
    return feats
