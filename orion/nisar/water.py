# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Open-water classification from HH dB: Otsu threshold, clipped to a plausible range so a unimodal
(all-land or all-water) scene can't invent a split."""
import numpy as np
from skimage.filters import threshold_otsu

from orion.nisar.config import MIN_WATER_SAMPLE, WATER_THR_BOUNDS, WATER_THR_DEFAULT


def water_threshold(hh_db):
    finite = hh_db[np.isfinite(hh_db)]
    if finite.size < MIN_WATER_SAMPLE or np.ptp(finite) == 0:
        return WATER_THR_DEFAULT
    t = float(threshold_otsu(finite))
    lo, hi = WATER_THR_BOUNDS
    return min(max(t, lo), hi)


def water_mask(hh_db, thr):
    """uint8: 1 = water (hh_db <= thr), 0 = land, 255 = nodata (NaN input)."""
    out = np.where(np.isfinite(hh_db), (hh_db <= thr).astype(np.uint8), 255).astype(np.uint8)
    return out
