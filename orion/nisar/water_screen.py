# Generated with AI assistance (Claude) — pending human review
"""Terrain plausibility screen for the radar water mask.

Why: a pixel can be dark in HH for two reasons, smooth open water (specular reflection) or radar shadow (a slope
facing away from the side-looking radar returns nothing). In mountains the second dominates: on Rasuwa's
2026-06-20 pass, 86 % of "water" pixels sat on slopes > 20°, where still water cannot rest.

Rule (deliberately simple and explainable):
  keep a water pixel  if  terrain slope <= SLOPE_MAX_DEG   (still water lies on near-flat ground)
                      or  ESA WorldCover 2021 says permanent water (class 80): an independent optical source, so
                          real rivers in steep gorges, where 30 m slope is inflated by the gorge walls, survive.
  otherwise the pixel becomes class 2 "dark like water but on a slope: likely radar shadow" — kept visible on the
  map, never counted as water.
On Rasuwa the kept area is insensitive to the threshold (0.56 / 0.59 / 0.64 km² at 5° / 10° / 15°).

Slope comes from the AOI's terrain DEM (Copernicus GLO-30, or FABDEM bare earth; see terrain.py). The exact radar-shadow
geometry (from the GCOV incidence/LOS metadata cubes) is a planned refinement that needs Earthdata access; this
screen does not depend on it.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.warp import Resampling, reproject

SLOPE_MAX_DEG = 10.0
WATER, SHADOW_LIKELY = 1, 2
WORLDCOVER_URL = ("https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
                  "ESA_WorldCover_10m_2021_v200_{tile}_Map.tif")
WORLDCOVER_WATER, WORLDCOVER_SNOW = 80, 70
PW_WATER, PW_SNOW = 1, 2  # values in context/permanent_water.tif (0 = neither, 255 = nodata)


def dem_path(aoi_dir: Path) -> Path:
    """DEM for the radar-shadow slope screen. GLO-30 where it exists: it is the surface NISAR's processor geocodes
    against, so its slopes are the ones that cast the radar shadow (a canopy-free bare-earth model would not). Falls
    back to the AOI's terrain DEM (FABDEM-only AOIs such as Gandak)."""
    glo30 = Path(aoi_dir) / "context" / "dem_glo30.tif"
    if glo30.exists():
        return glo30
    from orion.nisar.terrain import dem_file
    return dem_file(aoi_dir)


def permanent_water_path(aoi_dir: Path) -> Path:
    return Path(aoi_dir) / "context" / "permanent_water.tif"


def _worldcover_tiles(bbox):
    """3°×3° WorldCover tile names (SW corner) covering bbox."""
    import math
    lon0, lat0, lon1, lat1 = bbox
    out = []
    for la in range(math.floor(lat0 / 3) * 3, math.floor((lat1 - 1e-9) / 3) * 3 + 1, 3):
        for lo in range(math.floor(lon0 / 3) * 3, math.floor((lon1 - 1e-9) / 3) * 3 + 1, 3):
            out.append(f"{'N' if la >= 0 else 'S'}{abs(la):02d}{'E' if lo >= 0 else 'W'}{abs(lo):03d}")
    return out


def fetch_permanent_water(aoi_dir: Path, bbox, url_template: str = WORLDCOVER_URL) -> Path:
    """Window-read WorldCover 2021 over bbox (COG over HTTPS, no login, ~20 s) and store a small mask in
    EPSG:4326 at native 10 m: 1 = permanent water (class 80), 2 = snow and ice (class 70; wet snow is radar-dark
    too, so water there gets flagged), 0 = anything else. Separate from context/worldcover.tif on purpose: that file switches on
    land-cover rules in build.py, which this screen must not do as a side effect."""
    srcs = [rasterio.open(f"/vsicurl/{url_template.format(tile=t)}") for t in _worldcover_tiles(bbox)]
    try:
        data, transform = merge(srcs, bounds=bbox)
    finally:
        for s in srcs:
            s.close()
    out = permanent_water_path(aoi_dir)
    out.parent.mkdir(parents=True, exist_ok=True)
    band = np.where(data[0] == WORLDCOVER_WATER, PW_WATER, np.where(data[0] == WORLDCOVER_SNOW, PW_SNOW, 0))
    band = band.astype(np.uint8)
    with rasterio.open(out, "w", driver="GTiff", dtype="uint8", count=1, height=band.shape[0], width=band.shape[1],
                       crs="EPSG:4326", transform=transform, nodata=255, compress="deflate") as dst:
        dst.write(band[None])
        dst.update_tags(SOURCE="ESA WorldCover 10 m 2021 v200: 1 = class 80 permanent water, 2 = class 70 snow/ice")
    return out


def slope_on_grid(dem_file: Path, transform, crs, shape) -> np.ndarray:
    """Slope in degrees on the target (projected, metre) grid. The 30 m DEM is resampled bilinearly first, so the
    gradient is that of the DEM surface, not of 10 m noise."""
    dem = np.full(shape, np.nan, np.float32)
    with rasterio.open(dem_file) as src:
        reproject(rasterio.band(src, 1), dem, dst_transform=transform, dst_crs=crs, resampling=Resampling.bilinear)
    gy, gx = np.gradient(dem, abs(transform.e), abs(transform.a))
    return np.degrees(np.arctan(np.hypot(gx, gy))).astype(np.float32)


def worldcover_flags_on_grid(pw_file: Path, transform, crs, shape) -> np.ndarray:
    """uint8 on the target grid: PW_WATER / PW_SNOW / 0, 255 = no coverage."""
    # 255 is nodata on both sides; 0 must stay a valid "not water" value (using 0 as dst nodata marked every
    # pixel as water in testing).
    out = np.full(shape, 255, np.uint8)
    with rasterio.open(pw_file) as src:
        reproject(src.read(1), out, src_transform=src.transform, src_crs=src.crs, dst_transform=transform,
                  dst_crs=crs, resampling=Resampling.nearest, src_nodata=255, dst_nodata=255)
    return out


def permanent_water_on_grid(pw_file: Path, transform, crs, shape) -> np.ndarray:
    return worldcover_flags_on_grid(pw_file, transform, crs, shape) == PW_WATER


class Screen:
    """Precomputed per AOI grid; apply() to each date's water mask."""

    def __init__(self, slope: np.ndarray, permanent: np.ndarray | None, dem_name: str = "Copernicus DEM GLO-30"):
        self.dem_name = dem_name
        self.plausible = np.isfinite(slope) & (slope <= SLOPE_MAX_DEG)
        if permanent is not None:
            self.plausible |= permanent
        self.has_permanent = permanent is not None

    def apply(self, mask: np.ndarray) -> np.ndarray:
        """mask: 0 land / 1 water / 255 nodata -> same, with implausible water turned into SHADOW_LIKELY (2)."""
        out = mask.copy()
        out[(mask == WATER) & ~self.plausible] = SHADOW_LIKELY
        return out

    def describe(self) -> dict:
        return {"slope_max_deg": SLOPE_MAX_DEG, "dem": self.dem_name,
                "permanent_water": "ESA WorldCover 2021 class 80" if self.has_permanent else None}


def load_screen(aoi_dir: Path, transform, crs, shape) -> Screen | None:
    """None when the AOI has no DEM (then the water mask is used unscreened, as before)."""
    dem = dem_path(aoi_dir)
    if not dem.exists():
        return None
    pw = permanent_water_path(aoi_dir)
    permanent = permanent_water_on_grid(pw, transform, crs, shape) if pw.exists() else None
    return Screen(slope_on_grid(dem, transform, crs, shape), permanent,
                  "FABDEM V1-2 (bare earth)" if "fabdem" in dem.name else "Copernicus DEM GLO-30")
