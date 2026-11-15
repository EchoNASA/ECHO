# Generated with AI assistance (Claude) â€” pending human review
"""Vegetation for the 3D view: real tree heights standing on bare-earth terrain.

Source: Meta / World Resources Institute Global Canopy Height Map v1 (Tolan et al. 2024, Remote Sensing of
Environment 300:113888). 1 m canopy height from Maxar imagery (mostly 2018-2020) by a vision model trained on
airborne lidar and corrected with NASA GEDI spaceborne lidar. Public on AWS Open Data, no login, CC BY 4.0. One
uint8 COG (metres) per Web-Mercator zoom-9 quadkey tile, on a global 1.194 m pixel grid.

What is drawn is aggregated, not invented: every 32 x 32 block of 1 m pixels (one 38.2 m Web-Mercator zoom-12
pixel, ~34 m on the ground at 27-28 deg N, tile-aligned so no block straddles a source tile) becomes one cell with
  tree_cover  share of 1 m pixels at least TREE_MIN_M tall (the FAO tree threshold, 5 m)
  height_m    canopy top height: 95th percentile of the 1 m heights (NaN where no trees)
The 3D layer draws a cell as a block of that mean height, coloured by cover, on top of the bare-earth DEM (FABDEM).
Individual trees are never placed: positions inside a cell are not known at this scale, so none are drawn.

Cross-check: UMD GLAD Global Forest Canopy Height 2019 (Potapov et al. 2021, 30 m, Landsat calibrated with GEDI),
an independently produced map, is compared over the same cells (see cross_check()).
"""
from __future__ import annotations

import json
import math
import warnings
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import Affine
from rasterio.warp import Resampling, reproject, transform_bounds
from rasterio.windows import Window, from_bounds

META_CHM = "https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/{qk}.tif"
# UMD GLAD ships this product as separate regional mosaics, not one global file. Bounds below are the real
# extents read off each file (rasterio .bounds), not guessed from a map -- an AOI outside all of them should
# fail loudly (ValueError) rather than silently cross-check against the wrong continent's forest heights.
GLAD_REGIONS = {
    "NASIA": (62.9995, 24.9995, 159.0005, 52.0005),
    "SASIA": (65.9995, -11.0005, 168.0005, 25.0005),
    "NAM": (-161.0005, 12.9995, -51.9995, 52.0005),
    "SAM": (-88.0005, -56.0005, -33.9995, 13.0005),
    "AUS": (111.9995, -48.0005, 180.0005, -10.9995),
}


def glad_url_for(bbox) -> str:
    """The one GLAD regional mosaic whose real extent contains this AOI's bbox centre."""
    cx, cy = (bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2
    for region, (x0, y0, x1, y1) in GLAD_REGIONS.items():
        if x0 <= cx <= x1 and y0 <= cy <= y1:
            return f"https://glad.geog.umd.edu/Potapov/Forest_height_2019/Forest_height_2019_{region}.tif"
    raise ValueError(f"no known GLAD regional tile covers bbox {bbox}; check https://glad.umd.edu for the "
                      f"right one and add it to GLAD_REGIONS with its real bounds")
QK_ZOOM = 9
BLOCK = 32                   # 1 m pixels per output cell side -> zoom-12 Web-Mercator pixel (38.2 m)
TREE_MIN_M = 5.0
CHUNK_ROWS = BLOCK * 64      # rows read per request batch (~2048 strips)
WORLD = 2 * 20037508.342789244
META = {
    "source": "Meta / WRI Global Canopy Height Map v1 (Tolan et al. 2024)",
    "source_url": "https://registry.opendata.aws/dataforgood-fb-forests/",
    "license": "CC BY 4.0",
    "imagery_epoch": "Maxar imagery, mostly 2018-2020",
    "method": "1 m canopy height from satellite imagery (vision model trained on airborne lidar, corrected with NASA GEDI)",
    "accuracy": "reported mean absolute error 2.8 m against airborne lidar; tall trees tend to be underestimated",
    "tree_min_m": TREE_MIN_M,
}


def canopy_path(aoi_dir) -> Path:
    return Path(aoi_dir) / "context" / "canopy_meta.tif"


def _tile_xy(lon, lat, z):
    n = 2 ** z
    x = int((lon + 180.0) / 360.0 * n)
    s = math.sin(math.radians(lat))
    y = int((0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n)
    return min(max(x, 0), n - 1), min(max(y, 0), n - 1)


def quadkey(x, y, z):
    return "".join(str(((x >> i) & 1) + 2 * ((y >> i) & 1)) for i in range(z - 1, -1, -1))


def quadkeys(bbox, z=QK_ZOOM):
    """Zoom-z quadkeys covering a lon/lat bbox (west, south, east, north)."""
    x0, y0 = _tile_xy(bbox[0], bbox[3], z)
    x1, y1 = _tile_xy(bbox[2], bbox[1], z)
    return [quadkey(x, y, z) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]


def aggregate_block(h: np.ndarray, block: int = BLOCK):
    """(rows, cols) uint8 heights, both multiples of `block` -> (tree_cover, canopy top height) per block.
    Top height = 95th percentile of the cell's 1 m heights, the same quantity lidar canopy products report (GEDI
    RH95/RH98, GLAD). A mean over tree pixels would include crown shoulders and read several metres lower."""
    r, c = h.shape[0] // block, h.shape[1] // block
    hb = (h[: r * block, : c * block].reshape(r, block, c, block).transpose(0, 2, 1, 3)
          .reshape(r, c, block * block).astype(np.float32))
    hb[hb > 100] = np.nan  # anything above 100 m is not a tree height (no-data/fill)
    with np.errstate(invalid="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # all-NaN cells (no data) stay NaN
        n_valid = np.isfinite(hb).sum(axis=2)
        cover = np.where(n_valid > 0, (hb >= TREE_MIN_M).sum(axis=2) / np.maximum(n_valid, 1), np.nan)
        top = np.nanpercentile(hb, 95, axis=2)
    top = np.where((cover > 0) & (top >= TREE_MIN_M), top, np.nan)
    return cover.astype(np.float32), top.astype(np.float32)


def fetch_canopy(aoi_dir, bbox, *, url_template=META_CHM, log=print) -> dict:
    """Read the Meta 1 m canopy height over bbox (lon/lat) and write context/canopy_meta.tif (EPSG:3857, 2 bands:
    tree_cover 0-1, height_m). Only the rows over the AOI are downloaded; the 1 m data is never stored."""
    west, south, east, north = transform_bounds("EPSG:4326", "EPSG:3857", *bbox)
    cell = None  # set from the source files' own pixel size
    pieces = []
    env = rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
                       GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="2", GDAL_HTTP_MULTIRANGE="YES",
                       GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES", VSI_CACHE="FALSE")
    with env:
        for qk in quadkeys(bbox):
            with rasterio.open("/vsicurl/" + url_template.format(qk=qk)) as src:
                t = src.transform
                cell = abs(t.a) * BLOCK
                w = from_bounds(west, south, east, north, t).intersection(Window(0, 0, src.width, src.height))
                c0 = int(w.col_off // BLOCK) * BLOCK
                r0 = int(w.row_off // BLOCK) * BLOCK
                c1 = min(src.width, int(math.ceil((w.col_off + w.width) / BLOCK)) * BLOCK)
                r1 = min(src.height, int(math.ceil((w.row_off + w.height) / BLOCK)) * BLOCK)
                cov = np.full(((r1 - r0) // BLOCK, (c1 - c0) // BLOCK), np.nan, np.float32)
                hgt = cov.copy()
                for r in range(r0, r1, CHUNK_ROWS):
                    n = min(CHUNK_ROWS, r1 - r)
                    a = src.read(1, window=Window(c0, r, c1 - c0, n))
                    cv, hg = aggregate_block(a)
                    i = (r - r0) // BLOCK
                    cov[i:i + cv.shape[0]], hgt[i:i + hg.shape[0]] = cv, hg
                    log(f"  {qk}: rows {r - r0 + n}/{r1 - r0}")
                x0, y0 = t * (c0, r0)
                pieces.append((x0, y0, cov, hgt))
    # mosaic on the shared tile-aligned grid
    xmin = min(p[0] for p in pieces)
    ymax = max(p[1] for p in pieces)
    xmax = max(p[0] + p[2].shape[1] * cell for p in pieces)
    ymin = min(p[1] - p[2].shape[0] * cell for p in pieces)
    W, H = int(round((xmax - xmin) / cell)), int(round((ymax - ymin) / cell))
    cover = np.full((H, W), np.nan, np.float32)
    height = cover.copy()
    for x0, y0, cv, hg in pieces:
        c, r = int(round((x0 - xmin) / cell)), int(round((ymax - y0) / cell))
        cover[r:r + cv.shape[0], c:c + cv.shape[1]] = cv
        height[r:r + hg.shape[0], c:c + hg.shape[1]] = hg
    out = canopy_path(aoi_dir)
    out.parent.mkdir(parents=True, exist_ok=True)
    prof = dict(driver="GTiff", count=2, dtype="float32", width=W, height=H, crs="EPSG:3857", nodata=np.nan,
                transform=Affine(cell, 0, xmin, 0, -cell, ymax), compress="deflate", tiled=True,
                blockxsize=256, blockysize=256)
    with rasterio.open(out, "w", **prof) as dst:
        dst.write(cover, 1)
        dst.write(height, 2)
        dst.set_band_description(1, "tree_cover_fraction")
        dst.set_band_description(2, "canopy_top_height_p95_m")
        dst.update_tags(source=META["source"], url=url_template, tree_min_m=str(TREE_MIN_M),
                        generated_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    return {"path": str(out), "shape": [H, W], "cell_m": cell, "tiles": quadkeys(bbox)}


def read_canopy(aoi_dir):
    with rasterio.open(canopy_path(aoi_dir)) as src:
        return src.read(1), src.read(2), src.transform, src.crs


def cross_check(aoi_dir, bbox, glad_url=None) -> dict:
    """Compare Meta (aggregated) with UMD GLAD 2019 (30 m) over the AOI: forest cells in both (height >= 5 m)."""
    glad_url = glad_url or glad_url_for(bbox)
    cover, height, tr, crs = read_canopy(aoi_dir)
    env = rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif")
    with env, rasterio.open("/vsicurl/" + glad_url) as g:
        w = from_bounds(*bbox, g.transform)
        glad = g.read(1, window=w).astype(np.float32)
        gtr = g.window_transform(w)
        gcrs = g.crs
    glad[glad > 60] = np.nan  # 101 water, 102 snow/ice, 103 no data
    # GLAD's 30 m pixels averaged onto the Meta cells (both ~30-38 m)
    g_on = np.full(cover.shape, np.nan, np.float32)
    reproject(glad, g_on, src_transform=gtr, src_crs=gcrs, dst_transform=tr, dst_crs=crs,
              resampling=Resampling.average, src_nodata=np.nan, dst_nodata=np.nan)
    both = np.isfinite(height) & np.isfinite(g_on) & (cover >= 0.5) & (g_on >= TREE_MIN_M)
    d = height[both] - g_on[both]
    res = {"source": "UMD GLAD Global Forest Canopy Height 2019 (Potapov et al. 2021), 30 m",
           "cells": int(both.sum())}
    if both.sum() > 100:
        res.update({"meta_minus_glad_median_m": round(float(np.median(d)), 2),
                    "meta_minus_glad_p25_m": round(float(np.percentile(d, 25)), 2),
                    "meta_minus_glad_p75_m": round(float(np.percentile(d, 75)), 2),
                    "correlation": round(float(np.corrcoef(height[both], g_on[both])[0, 1]), 3),
                    "meta_height_median_m": round(float(np.median(height[both])), 1),
                    "glad_height_median_m": round(float(np.median(g_on[both])), 1)})
    # forest agreement: Meta cover >= 0.5 vs GLAD >= 5 m
    ok = np.isfinite(cover) & np.isfinite(g_on)
    mf, gf = (cover >= 0.5) & ok, (g_on >= TREE_MIN_M) & ok
    if ok.any():
        res["forest_agreement"] = round(float(((mf == gf) & ok).sum() / ok.sum()), 3)
        res["forest_share_meta"] = round(float(mf.sum() / ok.sum()), 3)
        res["forest_share_glad"] = round(float(gf.sum() / ok.sum()), 3)
    return res


MIN_COVER = 0.2        # cells with less tree cover than this are not drawn (scattered trees in fields)
MAX_CELLS = 250_000    # browser payload bound: cells are block-aggregated (k x k) above this
SUN = (315.0, 45.0)    # azimuth, altitude of the shading light (cartographic convention, from the north-west)
WALL_SHADE = {"n": 0.62, "s": 0.95, "w": 0.72, "e": 0.85}


def veg_dir(aoi_dir) -> Path:
    return Path(aoi_dir) / "products" / "veg3d"


def load_index(aoi_dir) -> dict | None:
    p = veg_dir(aoi_dir) / "index.json"
    return json.loads(p.read_text()) if p.exists() else None


def _block(a, k, weights=None):
    if k == 1:
        return a
    H, W = (a.shape[0] // k) * k, (a.shape[1] // k) * k
    b = a[:H, :W].reshape(H // k, k, W // k, k)
    with np.errstate(invalid="ignore", divide="ignore"):
        if weights is None:
            return np.nanmean(b, axis=(1, 3))
        wb = np.nan_to_num(weights[:H, :W].reshape(H // k, k, W // k, k))
        return np.nansum(b * wb, axis=(1, 3)) / np.where(wb.sum(axis=(1, 3)) > 0, wb.sum(axis=(1, 3)), np.nan)


def _hillshade(z, cell_m, zf=3.0):
    gy, gx = np.gradient(z * zf, cell_m)
    az, alt = np.radians(360.0 - SUN[0] + 90.0), np.radians(SUN[1])
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    return np.clip(np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect), 0, 1)


HEIGHT_AGREE_M = 5.0   # heights are drawn only if Meta and GLAD agree on the median forest top within this
                       # (between Meta's ~2.8 m and GLAD's ~6 m reported mean absolute errors)


def heights_validated(cross: dict | None) -> tuple[bool, str]:
    """Show tree heights only when an independent canopy map agrees; otherwise draw extent only."""
    if not cross or cross.get("meta_minus_glad_median_m") is None:
        return False, "no independent tree-height check available"
    d = cross["meta_minus_glad_median_m"]
    if abs(d) <= HEIGHT_AGREE_M:
        return True, f"Meta and GLAD agree on the median forest top within {abs(d):.1f} m"
    return False, (f"Meta ({cross['meta_height_median_m']} m) and GLAD ({cross['glad_height_median_m']} m) disagree on "
                   f"the median forest top by {abs(d):.1f} m (> {HEIGHT_AGREE_M} m); NASA GEDI lidar needed to settle it")


def veg_mesh(cover, height, ground_c, transform, origin, heights=True):
    """Blocks of trees: a shared-corner canopy top plus vertical walls down to the ground where a block borders open
    land. cover/height: (H, W) cells; ground_c: (H+1, W+1) bare-earth height at cell corners. Returns
    (vertices float32 (N, 6) [dx, dy, z_m, tree_height_m, cover, shade], indices uint32)."""
    H, W = cover.shape
    g_ok = np.isfinite(ground_c)
    m = ((cover >= MIN_COVER) & np.isfinite(height) & np.isfinite(cover)
         & g_ok[:-1, :-1] & g_ok[:-1, 1:] & g_ok[1:, :-1] & g_ok[1:, 1:])  # no ground under it -> not drawn
    if not heights:  # extent only: a flat canopy sheet on the ground, no walls
        height = np.where(m, 0.0, np.nan)
    cell = abs(transform.a)
    pad = lambda a, v: np.pad(a, 1, constant_values=v)  # noqa: E731
    mp, hp, cp = pad(m, False), pad(np.nan_to_num(height), 0.0), pad(np.nan_to_num(cover), 0.0)
    quads = [(slice(0, H + 1), slice(0, W + 1)), (slice(0, H + 1), slice(1, W + 2)),
             (slice(1, H + 2), slice(0, W + 1)), (slice(1, H + 2), slice(1, W + 2))]
    cnt = sum(mp[q].astype(np.int32) for q in quads)
    h_c = sum(np.where(mp[q], hp[q], 0.0) for q in quads) / np.maximum(cnt, 1)
    c_c = sum(np.where(mp[q], cp[q], 0.0) for q in quads) / np.maximum(cnt, 1)
    top_z = ground_c + h_c
    shade_top = 0.55 + 0.45 * _hillshade(np.nan_to_num(top_z, nan=0.0), cell)

    def mercator(rr, cc):  # corner (row, col) -> normalised Web-Mercator, relative to origin
        x = transform.c + cc * transform.a
        y = transform.f + rr * transform.e
        return (x + WORLD / 2) / WORLD - origin[0], (WORLD / 2 - y) / WORLD - origin[1]

    verts, tris, base = [], [], 0
    used = (cnt > 0) & np.isfinite(top_z)
    vid = np.full(used.shape, -1, np.int64)
    rr, cc = np.nonzero(used)
    vid[rr, cc] = np.arange(rr.size)
    mx, my = mercator(rr, cc)
    verts.append(np.stack([mx, my, top_z[rr, cc], h_c[rr, cc], c_c[rr, cc], shade_top[rr, cc]], axis=1))
    pr, pc = np.nonzero(m)
    a, b, c, d = vid[pr, pc], vid[pr, pc + 1], vid[pr + 1, pc], vid[pr + 1, pc + 1]
    ok = (a >= 0) & (b >= 0) & (c >= 0) & (d >= 0)
    tris.append(np.stack([a, c, b, b, c, d], axis=1)[ok].reshape(-1))
    base = rr.size

    # walls: one set of top/bottom corner vertices per facing direction, so each face gets its own shade
    nb = np.pad(m, 1, constant_values=False)
    edges = {  # neighbour offset in padded coords, and the two corners (row, col offsets) of the shared edge
        "n": ((0, 1), (0, 0), (0, 1)), "s": ((2, 1), (1, 0), (1, 1)),
        "w": ((1, 0), (0, 0), (1, 0)), "e": ((1, 2), (0, 1), (1, 1)),
    }
    for side, ((dr, dc), k0, k1) in (edges.items() if heights else ()):
        open_side = m & ~nb[dr:dr + H, dc:dc + W]
        er, ec = np.nonzero(open_side)
        if not er.size:
            continue
        cr = np.concatenate([er + k0[0], er + k1[0]])
        ccol = np.concatenate([ec + k0[1], ec + k1[1]])
        key = cr * (W + 1) + ccol
        uniq, inv = np.unique(key, return_inverse=True)
        ur, uc = uniq // (W + 1), uniq % (W + 1)
        n = uniq.size
        mx, my = mercator(ur, uc)
        z_top, z_bot = top_z[ur, uc], ground_c[ur, uc]
        s = WALL_SHADE[side]
        verts.append(np.stack([mx, my, z_top, h_c[ur, uc], c_c[ur, uc], np.full(n, s)], axis=1))
        verts.append(np.stack([mx, my, z_bot, np.zeros(n), c_c[ur, uc], np.full(n, s * 0.7)], axis=1))
        t0, t1 = base + inv[: er.size], base + inv[er.size:]
        b0, b1 = t0 + n, t1 + n
        good = np.isfinite(z_top[inv[: er.size]]) & np.isfinite(z_top[inv[er.size:]]) & \
            np.isfinite(z_bot[inv[: er.size]]) & np.isfinite(z_bot[inv[er.size:]])
        tris.append(np.stack([t0, t1, b0, t1, b1, b0], axis=1)[good].reshape(-1))
        base += 2 * n
    v = np.concatenate(verts).astype(np.float32)
    return v, np.concatenate(tris).astype(np.uint32)


def build_mesh(aoi_dir) -> dict | None:
    """products/veg3d/{index.json, trees.bin} from context/canopy_meta.tif on the AOI's bare-earth terrain."""
    import gzip
    import hashlib

    from orion.nisar.terrain import dem_file, load_meta

    aoi_dir = Path(aoi_dir)
    tmeta = load_meta(aoi_dir) or {}
    if not canopy_path(aoi_dir).exists():
        return None
    if "bare" not in (tmeta.get("surface_type") or ""):
        # a surface model already contains the canopy: stacking tree heights on it would count them twice
        raise ValueError(f"{aoi_dir.name}: terrain is not bare earth ({tmeta.get('surface_type')}); build FABDEM terrain first")
    cover, height, tr, crs = read_canopy(aoi_dir)
    n = int(((cover >= MIN_COVER) & np.isfinite(height)).sum())
    k = max(1, math.ceil(math.sqrt(n / MAX_CELLS)))
    cov_k = _block(cover, k)
    hgt_k = _block(height, k, weights=cover)  # cover-weighted mean tree height
    tr_k = tr * Affine.scale(k, k)
    H, W = cov_k.shape
    ground_c = np.full((H + 1, W + 1), np.nan, np.float64)
    with rasterio.open(dem_file(aoi_dir)) as src:
        reproject(rasterio.band(src, 1), ground_c, dst_transform=tr_k * Affine.translation(-0.5, -0.5), dst_crs=crs,
                  resampling=Resampling.bilinear, dst_nodata=np.nan)
    cx, cy = tr_k * (W / 2, H / 2)
    origin = [(cx + WORLD / 2) / WORLD, (WORLD / 2 - cy) / WORLD]
    cm_path = aoi_dir / "context" / "canopy_meta.json"
    cm = json.loads(cm_path.read_text()) if cm_path.exists() else dict(META)
    shown, reason = heights_validated(cm.get("cross_check"))
    verts, tris = veg_mesh(cov_k, hgt_k, ground_c, tr_k, origin, heights=shown)
    out = veg_dir(aoi_dir)
    out.mkdir(parents=True, exist_ok=True)
    blob = verts.tobytes() + tris.tobytes()
    (out / "trees.bin").write_bytes(gzip.compress(blob, 6, mtime=0))
    drawn = (cov_k >= MIN_COVER) & np.isfinite(hgt_k)
    ground_km2 = (abs(tr_k.a) * math.cos(math.radians(_lat_of(cy)))) ** 2 / 1e6
    idx = {**cm, "heights_shown": shown, "heights_reason": reason, "origin": origin, "vertex_layout": ["dx", "dy", "z_m", "tree_height_m", "cover", "shade"],
           "encoding": "gzip", "file": "trees.bin", "vertices": int(verts.shape[0]), "indices": int(tris.size),
           "cell_m": round(abs(tr_k.a) * math.cos(math.radians(_lat_of(cy))), 1), "aggregation": k,
           "min_cover": MIN_COVER, "ground": tmeta.get("source", "").split(" (")[0],
           "drawn_km2": round(float(drawn.sum() * ground_km2), 1),
           "height_m": {"p10": round(float(np.nanpercentile(hgt_k[drawn], 10)), 1),
                        "median": round(float(np.nanmedian(hgt_k[drawn])), 1),
                        "p90": round(float(np.nanpercentile(hgt_k[drawn], 90)), 1)} if drawn.any() else None,
           "version": hashlib.sha256(blob).hexdigest()[:12]}
    (out / "index.json").write_text(json.dumps(idx, separators=(",", ":")))
    return idx


def _lat_of(y_merc):
    return math.degrees(math.atan(math.sinh(y_merc / (WORLD / 2) * math.pi)))


def write_meta(aoi_dir, extra: dict) -> dict:
    meta = dict(META, **extra)
    p = Path(aoi_dir) / "context" / "canopy_meta.json"
    p.write_text(json.dumps(meta, indent=1))
    return meta
