# Generated with AI assistance (Claude) — pending human review
"""NASA SWOT water-surface elevation (L2_HR_Raster_100m, version D) on a NISAR water-mask grid.

SWOT's KaRIn interferometer measures the height of the water surface itself (Ka-band, ~0.1-0.25 m per 100 m cell),
in metres above the EGM2008 geoid, the same datum as Copernicus GLO-30 / FABDEM. It replaces the shoreline guess
(FwDET) with a measured water level wherever both satellites saw water within a couple of days.

Granules are downloaded by hand (Earthdata login) into <aoi>/context/swot/*.nc; nothing here touches the network.
A cell is used only if SWOT rates its height good or suspect (wse_qual <= 1; 2-3 = degraded/bad) and at least half
of it is water (water_frac >= 0.5), so the height is a water surface, not land.
"""
from __future__ import annotations

import re
from datetime import date, datetime
from pathlib import Path

import numpy as np
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject

MAX_QUAL = 1            # 0 good, 1 suspect, 2 degraded, 3 bad (SWOT product description)
MIN_WATER_FRAC = 0.5
MAX_GAP_DAYS = 3        # a SWOT level is used for a NISAR pass at most this many days away (floods move metres/week)
NAME_TIME = re.compile(r"_(\d{8})T(\d{6})_")


def swot_dir(aoi_dir) -> Path:
    return Path(aoi_dir) / "context" / "swot"


def granules(aoi_dir) -> list[dict]:
    """[{path, name, time (datetime UTC)}] for every SWOT raster file in the AOI, oldest first."""
    out = []
    for p in sorted(swot_dir(aoi_dir).glob("SWOT_L2_HR_Raster_*.nc")):
        m = NAME_TIME.search(p.name)
        if m:
            out.append({"path": p, "name": p.stem, "time": datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S")})
    return sorted(out, key=lambda g: g["time"])


def nearest(granule_list, pass_date: str, max_gap_days: float = MAX_GAP_DAYS):
    """The granule closest in time to a NISAR pass date (YYYY-MM-DD), and the signed gap in days; or (None, None)."""
    d = date.fromisoformat(pass_date)
    best = min(granule_list, key=lambda g: abs((g["time"].date() - d).days), default=None)
    if best is None:
        return None, None
    gap = (best["time"].date() - d).days
    return (best, gap) if abs(gap) <= max_gap_days else (None, gap)


def _read(f, key):
    d = f[key]
    a = d[:].astype(np.float64)
    fill = d.attrs.get("_FillValue")
    if fill is not None:
        a[a == np.ravel(fill)[0]] = np.nan
    return a


def read(path) -> dict:
    """SWOT layers north-up, with their transform and CRS. wse is NaN where the quality/water rules reject it."""
    import h5py  # offline build only: the serving API must stay free of heavy imports

    with h5py.File(path, "r") as f:
        x, y = f["x"][:], f["y"][:]
        zone = int(np.ravel(f.attrs["utm_zone_num"])[0])
        band = f.attrs.get("mgrs_latitude_band", b"N")
        band = band.decode() if isinstance(band, bytes) else str(band)
        L = {k: _read(f, k) for k in ("wse", "wse_uncert", "wse_qual", "water_frac")}
    dx, dy = float(x[1] - x[0]), float(y[1] - y[0])
    if dy > 0:  # rows stored south -> north
        L = {k: v[::-1] for k, v in L.items()}
    top = float(y.max()) + abs(dy) / 2
    transform = from_origin(float(x.min()) - dx / 2, top, dx, abs(dy))
    epsg = (32600 if band.upper() >= "N" else 32700) + zone
    ok = np.isfinite(L["wse"]) & (L["wse_qual"] <= MAX_QUAL) & (L["water_frac"] >= MIN_WATER_FRAC)
    L["wse"] = np.where(ok, L["wse"], np.nan)
    L["wse_uncert"] = np.where(ok, L["wse_uncert"], np.nan)
    return {"layers": L, "transform": transform, "crs": f"EPSG:{epsg}"}


def on_grid(path, transform, crs, shape) -> tuple[np.ndarray, np.ndarray]:
    """(wse_m, wse_uncert_m) resampled (nearest: each 100 m cell keeps its own measurement) onto a target grid."""
    s = read(path)
    out = []
    for k in ("wse", "wse_uncert"):
        o = np.full(shape, np.nan, np.float64)
        reproject(s["layers"][k], o, src_transform=s["transform"], src_crs=s["crs"], dst_transform=transform,
                  dst_crs=crs, resampling=Resampling.nearest, src_nodata=np.nan, dst_nodata=np.nan)
        out.append(o)
    return out[0], out[1]
