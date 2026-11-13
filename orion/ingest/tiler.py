import math
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject, transform_bounds

from orion import qa as Q
from orion.config import BANDS, GRID, RES, TILE_PX


def utm_epsg(lon, lat):
    return (32600 if lat >= 0 else 32700) + int((lon + 180) // 6) + 1


def cell_id(epsg, x, y):
    """Cell containing UTM point (x, y); keyed by the cell's lower-left corner."""
    return f"{epsg}_{math.floor(x / GRID)}_{math.floor(y / GRID)}"


def target_grid(src_crs, src_bounds, aoi=None):
    lon0, lat0, lon1, lat1 = transform_bounds(src_crs, "EPSG:4326", *src_bounds)
    if aoi:
        lon0, lat0 = max(lon0, aoi[0]), max(lat0, aoi[1])
        lon1, lat1 = min(lon1, aoi[2]), min(lat1, aoi[3])
        if lon0 >= lon1 or lat0 >= lat1:
            return None
    crs = f"EPSG:{utm_epsg((lon0 + lon1) / 2, (lat0 + lat1) / 2)}"
    x0, y0, x1, y1 = transform_bounds(src_crs, crs, *src_bounds)
    if aoi:
        a0, b0, a1, b1 = transform_bounds("EPSG:4326", crs, *aoi)
        x0, y0, x1, y1 = max(x0, a0), max(y0, b0), min(x1, a1), min(y1, b1)
    x0, y0 = math.floor(x0 / GRID) * GRID, math.floor(y0 / GRID) * GRID
    x1, y1 = math.ceil(x1 / GRID) * GRID, math.ceil(y1 / GRID) * GRID
    return crs, from_origin(x0, y1, RES, RES), int((x1 - x0) // RES), int((y1 - y0) // RES)


def _write_cog(path, arr, crs, transform, nodata, resampling):
    with rasterio.open(path, "w", driver="COG", dtype=arr.dtype, count=arr.shape[0],
                       height=arr.shape[1], width=arr.shape[2], crs=crs, transform=transform,
                       nodata=nodata, compress="DEFLATE", blocksize=TILE_PX,
                       overview_resampling=resampling) as dst:
        dst.write(arr)


def _qa(src, crs, transform, w, h):
    if src.qa is None:
        return np.full((h, w), Q.CLEAR, np.uint8)
    path, kind = src.qa
    with rasterio.open(path) as s:
        raw, st, sc = s.read(1), s.transform, s.crs
    norm = Q.from_s2_scl(raw) if kind == "s2_scl" else Q.from_landsat_qa_pixel(raw)
    out = np.full((h, w), Q.NODATA, np.uint8)
    reproject(norm, out, src_transform=st, src_crs=sc, dst_transform=transform, dst_crs=crs,
              src_nodata=Q.NODATA, dst_nodata=Q.NODATA, resampling=Resampling.nearest)
    return out


def write_scene(src, out_dir, aoi=None):
    if src.modality == "sar":                       # separate representation: σ0 dB, never reflectance
        from orion.ingest.sar import write_sar_scene
        return write_sar_scene(src, out_dir, aoi)
    ref_path, _ = src.bands.get("red") or next(iter(src.bands.values()))
    with rasterio.open(ref_path) as r:
        grid = target_grid(r.crs, r.bounds, aoi)
    if grid is None:
        return None
    crs, transform, w, h = grid
    stack = np.zeros((len(BANDS), h, w), np.uint16)
    nodata = np.zeros((h, w), bool)
    for i, band in enumerate(BANDS):
        if band not in src.bands:
            continue
        path, bidx = src.bands[band]
        a = np.full((h, w), np.nan, np.float32)
        with rasterio.open(path) as s:
            reproject(rasterio.band(s, bidx), a, src_nodata=0, dst_transform=transform, dst_crs=crs,
                      dst_nodata=np.nan, resampling=Resampling.bilinear)
        nodata |= np.isnan(a)
        refl = a * src.scale + src.offset
        stack[i] = np.where(np.isnan(refl), 0, np.clip(np.round(refl * 10000), 1, 10000))
    qa = _qa(src, crs, transform, w, h)
    qa[nodata] = Q.NODATA
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cog, qa_path = out_dir / f"{src.product_id}.tif", out_dir / f"{src.product_id}_qa.tif"
    _write_cog(cog, stack, crs, transform, 0, "average")
    _write_cog(qa_path, qa[None], crs, transform, Q.NODATA, "nearest")
    return cog, qa_path, crs, transform, qa


def cells(crs, transform, qa):
    h, w = qa.shape
    epsg = crs.split(":")[1]
    for r in range(0, h, TILE_PX):
        for c in range(0, w, TILE_PX):
            q = qa[r:r + TILE_PX, c:c + TILE_PX]
            if (q == Q.NODATA).mean() > 0.5:
                continue
            ux, uy = transform.c + c * RES, transform.f - r * RES
            lon0, lat0, lon1, lat1 = transform_bounds(crs, "EPSG:4326", ux, uy - GRID, ux + GRID, uy)
            yield {"cell": cell_id(epsg, ux, uy - GRID), "px_row": r, "px_col": c,
                   "minx": lon0, "miny": lat0, "maxx": lon1, "maxy": lat1,
                   "valid_frac": float(Q.usable(q).mean())}
