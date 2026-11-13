import numpy as np
from scipy.ndimage import binary_opening
from skimage.filters import threshold_otsu
from skimage.measure import label, regionprops

from orion import config


def cva(ref, mov):
    d = ref - mov
    mag = np.sqrt(np.nansum(d * d, 0)).astype(np.float32)
    mag[np.isnan(d).all(0)] = np.nan
    return mag


def spectral_angle(ref, mov):
    both = ~(np.isnan(ref) | np.isnan(mov))
    r, m = np.where(both, ref, 0), np.where(both, mov, 0)
    cos = (r * m).sum(0) / (np.sqrt((r * r).sum(0) * (m * m).sum(0)) + 1e-12)
    return np.degrees(np.arccos(np.clip(cos, -1, 1)))


def change_mask(mag, valid, floor=None):
    floor = config.CVA_FLOOR if floor is None else floor
    v = valid & np.isfinite(mag)
    if v.sum() < 16:
        return np.zeros(mag.shape, bool), float("inf")
    vals = mag[v]
    t = max(float(threshold_otsu(vals)) if np.ptp(vals) > 0 else floor, floor)
    m = (np.nan_to_num(mag, nan=-1.0) > t) & v
    return binary_opening(m, structure=np.ones((2, 2), bool)), t


def components(mask, min_px=None):
    min_px = config.MIN_COMPONENT_PX if min_px is None else min_px
    lab = label(mask, connectivity=2)
    return lab, [r for r in regionprops(lab) if r.area >= min_px]
