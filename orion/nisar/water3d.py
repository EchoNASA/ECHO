# Generated with AI assistance (Claude) — pending human review
"""3D water surfaces for the terrain view: one triangle mesh per pass, built offline from the screened NISAR water
mask (class 1 only, see water_screen.py) and Copernicus DEM GLO-30.

Every water pixel is classified, and only what can be defended is drawn:
  permanent  ESA WorldCover permanent water. Copernicus DEM (and FABDEM, built on it) edits water bodies to their
             surface level, so the DEM *is* the water surface there: drawn at DEM height, depth = not measured
             (no bathymetry exists in any of these sources).
  new        water on ground that was dry in the DEM/WorldCover epoch. Water level from the elevation of the
             body's own shoreline against dry land, interpolated inward (FwDET, Cohen et al. 2018/2019) and
             smoothed over ~200 m; depth = level - ground, clipped at 0. Shoreline pixels that touch the river,
             radar shadow, no-data or the map edge are never used (they are not a waterline on land). Depths
             under the DEM's relative accuracy (2 m) are flagged: depth is a difference between nearby points of
             one DEM, so its absolute offset cancels but its relative error does not.
  snow       on WorldCover snow/ice: wet snow is radar-dark too, so it is flagged as possibly not water.

SWOT (swot.py): where a NASA SWOT water-surface measurement exists within 3 days of the pass, it replaces both
guesses. The level is SWOT's measured water surface (river and flood alike), and new-water depth = SWOT level -
FABDEM bare ground. SWOT's own error is ~0.1 m, so the DEM's ~2 m relative error dominates, and a depth is only
coloured where it exceeds that 2 m; shallower water is drawn in one "under 2 m" shade.

FwDET depth is only *shown* for a pass when it is resolvable: at least half of that pass's new water must be deeper
than the DEM's relative accuracy. Otherwise every new-water pixel without a SWOT level gets depth code -2 ("not
resolvable") and is drawn as one uniform sheet. Measured on Gandak 2026-09-28: level - ground was spread evenly
around 0 (5th-95th percentile -0.66..+0.63 m, 49 % negative), the same size as the DEM's own texture on dry flat land
(median local std 0.22 m), so a depth colour there would be painting noise. SWOT later confirmed the flood was mostly
shallow. Water is never drawn below the ground (level >= DEM).

Output under <aoi>/products/water3d/: index.json (version, origin, per-date counts and per-body facts) and
<date>.bin = float32 [dx, dy, level_m, depth_m, kind] per vertex (dx/dy in Web-Mercator units relative to a
float64 origin, so float32 keeps sub-metre precision; depth_m = -1 where not measured; kind 0 permanent / 1 new /
2 snow) followed by uint32 triangle indices. Vertices sit on pixel corners and are shared, so river surfaces slope smoothly instead of stair-stepping.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.warp import Resampling, reproject
from scipy import ndimage

from orion.nisar import swot
from orion.nisar.terrain import dem_file as terrain_dem_file
from orion.nisar.water_screen import PW_SNOW, PW_WATER, permanent_water_path, worldcover_flags_on_grid

DEM_ACCURACY_M = 2.0         # relative vertical accuracy of GLO-30 / FABDEM on gentle slopes; shallower depths flagged
RESOLVED_SHARE = 0.5         # depth is shown for a pass only if at least this share of new water exceeds the accuracy
DEPTH_NOT_MEASURED, DEPTH_NOT_RESOLVABLE = -1.0, -2.0
SMOOTH_M = 200.0             # FwDET-style focal smoothing of the interpolated water level
MAX_CELLS = 250_000          # per date; larger masks are block-aggregated so the browser payload stays small
KIND_CODE = {"permanent": 0, "new": 1, "snow": 2}


def _mercator(lon, lat):
    x = (np.asarray(lon, np.float64) + 180.0) / 360.0
    s = np.sin(np.radians(np.asarray(lat, np.float64)))
    y = 0.5 - np.log((1 + s) / (1 - s)) / (4 * math.pi)
    return x, y


def _dem_on_grid(dem_file, transform, crs, shape):
    out = np.full(shape, np.nan, np.float32)
    with rasterio.open(dem_file) as src:
        reproject(rasterio.band(src, 1), out, dst_transform=transform, dst_crs=crs, resampling=Resampling.bilinear)
    return out


def _masked_mean(values, mask, size):
    v = np.where(mask, values, 0.0)
    num = ndimage.uniform_filter(v, size, mode="nearest")
    den = ndimage.uniform_filter(mask.astype(np.float64), size, mode="nearest")
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(mask, num / den, np.nan)


def water_levels(water, dem, flags, land=None, pixel_m=10.0):
    """water: bool (H, W); land: bool dry-land pixels (default: everything not water). Returns
    (level_m, depth_m, kind_code, bodies). depth_m is -1 where not measurable; NaN outside water."""
    land = ~water if land is None else land
    labels, n = ndimage.label(water)
    level = np.full(water.shape, np.nan, np.float64)
    depth = np.full(water.shape, np.nan, np.float64)
    kind_px = np.full(water.shape, 255, np.uint8)
    if n == 0:
        return level, depth, kind_px, []
    perm_px = water & (flags == PW_WATER)
    snow_px = water & (flags == PW_SNOW) & ~perm_px
    kind_px[water] = KIND_CODE["new"]
    kind_px[snow_px] = KIND_CODE["snow"]
    kind_px[perm_px] = KIND_CODE["permanent"]

    # permanent: the DEM is the water surface; depth unknown
    level[perm_px] = dem[perm_px]
    depth[perm_px] = -1.0

    # new / snow: FwDET - level = DEM at the nearest true shoreline pixel of the same body, smoothed within it
    fmask = water & ~perm_px
    if fmask.any():
        shore = fmask & ndimage.binary_dilation(land, structure=np.ones((3, 3))) & np.isfinite(dem)
        if shore.any():
            _, (ri, ci) = ndimage.distance_transform_edt(~shore, return_indices=True)
            raw = dem[ri, ci].astype(np.float64)
            same = labels[ri, ci] == labels  # never borrow a shoreline from a different body
            raw = np.where(fmask & same, raw, np.nan)
            ok = np.isfinite(raw)
            size_px = max(3, int(round(SMOOTH_M / pixel_m)) | 1)
            smoothed = _masked_mean(np.nan_to_num(raw), ok, size_px)
            level[ok] = smoothed[ok]
            depth[ok] = np.clip(smoothed[ok] - dem[ok], 0.0, None)

    idx = np.arange(1, n + 1)
    size = ndimage.sum(water, labels, idx)
    com = ndimage.center_of_mass(water, labels, idx)
    names = {v: k for k, v in KIND_CODE.items()}
    bodies = []
    for i, sl in enumerate(ndimage.find_objects(labels)):
        m = labels[sl] == i + 1
        d = depth[sl][m]
        d = d[np.isfinite(d) & (d >= 0)]
        lv = level[sl][m]
        lv = lv[np.isfinite(lv)]
        kinds = np.bincount(kind_px[sl][m], minlength=3)[:3]
        bodies.append({
            "id": i + 1, "kind": names[int(np.argmax(kinds))], "pixels": int(size[i]),
            "row": float(com[i][0]), "col": float(com[i][1]),
            "level_m": round(float(np.median(lv)), 1) if lv.size else None,
            "depth_median_m": round(float(np.median(d)), 2) if d.size else None,
            "depth_p95_m": round(float(np.percentile(d, 95)), 2) if d.size else None,
            "depth_max_m": round(float(d.max()), 2) if d.size else None,
        })
    return level, depth, kind_px, bodies


def _aggregate(water, level, depth, kind_px, k):
    """k×k block aggregation for very large masks: majority water, mean level/depth."""
    if k == 1:
        return water, level, depth, kind_px
    H, W = (water.shape[0] // k) * k, (water.shape[1] // k) * k
    def blocks(a):
        return a[:H, :W].reshape(H // k, k, W // k, k)
    w = blocks(water).mean(axis=(1, 3)) >= 0.5
    with np.errstate(invalid="ignore"):
        lv = np.nanmean(blocks(level), axis=(1, 3))
        dp = np.nanmax(blocks(depth), axis=(1, 3))
    kd = blocks(kind_px).min(axis=(1, 3))
    return w & np.isfinite(lv), lv, dp, kd


def mesh(water, level, depth, kind_px, transform, crs, origin):
    """Shared-corner mesh over water pixels. Returns (vertices float32 (N, 5), indices uint32 (M,))."""
    H, W = water.shape
    pad = lambda a, v: np.pad(a, 1, constant_values=v)  # noqa: E731
    wp, lp, dp = pad(water, False), pad(np.nan_to_num(level), 0.0), pad(np.nan_to_num(depth, nan=-1.0), -1.0)
    kp = pad(kind_px.astype(np.float64), 0.0)
    # corner (r, c) touches pixels (r-1..r, c-1..c) -> in padded coords (r..r+1, c..c+1)
    quads = [(slice(0, H + 1), slice(0, W + 1)), (slice(0, H + 1), slice(1, W + 2)),
             (slice(1, H + 2), slice(0, W + 1)), (slice(1, H + 2), slice(1, W + 2))]
    cnt = sum(wp[q].astype(np.int32) for q in quads)
    used = cnt > 0
    lvl = sum(np.where(wp[q], lp[q], 0.0) for q in quads) / np.maximum(cnt, 1)
    # depth: mean of the touching pixels that have a depth; codes (-1 / -2) are never averaged with depths
    has = [wp[q] & (dp[q] >= 0) for q in quads]
    n_d = sum(m.astype(np.int32) for m in has)
    s_d = sum(np.where(m, dp[q], 0.0) for m, q in zip(has, quads))
    unres = sum((wp[q] & (dp[q] < -1.5)).astype(np.int32) for q in quads) > 0
    dep = np.where(n_d > 0, s_d / np.maximum(n_d, 1), np.where(unres, DEPTH_NOT_RESOLVABLE, DEPTH_NOT_MEASURED))
    kin = np.zeros(used.shape)  # 0 permanent / 1 new / 2 snow, per corner (max of touching pixels)
    for q in quads:
        kin = np.where(wp[q], np.maximum(kin, kp[q]), kin)
    # depth stays -1 ("not measured") wherever a permanent pixel touches the corner
    perm_touch = sum((wp[q] & (kp[q] == KIND_CODE["permanent"])).astype(np.int32) for q in quads) > 0
    dep = np.where(perm_touch, -1.0, dep)

    vid = np.full(used.shape, -1, np.int64)
    rr, cc = np.nonzero(used)
    vid[rr, cc] = np.arange(rr.size)
    xs = transform.c + cc * transform.a
    ys = transform.f + rr * transform.e
    lon, lat = Transformer.from_crs(crs, "EPSG:4326", always_xy=True).transform(xs, ys)
    mx, my = _mercator(lon, lat)
    verts = np.stack([mx - origin[0], my - origin[1], lvl[rr, cc], dep[rr, cc], kin[rr, cc]], axis=1).astype(np.float32)

    pr, pc = np.nonzero(water)
    a, b, c, d = vid[pr, pc], vid[pr, pc + 1], vid[pr + 1, pc], vid[pr + 1, pc + 1]
    tris = np.stack([a, c, b, b, c, d], axis=1).reshape(-1).astype(np.uint32)
    return verts, tris


def _pct(a, q):
    return [round(float(v), 2) for v in np.percentile(a, q)]


def _swot_stats(g, gap, raw, wse, unc, fwdet_level, water, new_px, new_sw, river_sw, kind_px, px_km2):
    """What SWOT says about this pass: coverage, measured depth on new water, and how far FwDET was from it."""
    d = raw[new_sw]
    fw = new_sw & np.isfinite(fwdet_level)
    vs = (wse - fwdet_level)[fw]
    deep = d >= DEM_ACCURACY_M
    return {
        "granule": g["name"], "time_utc": g["time"].strftime("%Y-%m-%dT%H:%M:%SZ"), "gap_days": int(gap),
        "new_water_covered_share": round(float(new_sw.sum() / max(new_px.sum(), 1)), 3),
        "river_covered_share": round(float(river_sw.sum() / max((water & ~new_px).sum(), 1)), 3),
        "uncert_median_m": round(float(np.nanmedian(unc[new_sw | river_sw])), 2) if (new_sw | river_sw).any() else None,
        "new_water_depth": ({
            "percentiles_m": dict(zip(("p5", "p25", "p50", "p75", "p95"), _pct(d, [5, 25, 50, 75, 95]))),
            "share_deeper_than_accuracy": round(float(deep.mean()), 3),
            "area_km2_deeper_than_accuracy": round(float(deep.sum() * px_km2), 2),
            "share_below_ground": round(float((d < 0).mean()), 3),
        } if d.size else None),
        "fwdet_level_error_m": ({"median": round(float(np.median(vs)), 2), "p25": _pct(vs, [25])[0],
                                 "p75": _pct(vs, [75])[0], "n": int(vs.size)} if vs.size else None),
    }


def build(aoi_dir: Path, dates=None) -> dict | None:
    """Write products/water3d/ for every date with a water mask. None if the AOI has no DEM."""
    aoi_dir = Path(aoi_dir)
    products = aoi_dir / "products"
    dem_file = terrain_dem_file(aoi_dir)  # the ground drawn in 3D, so water sits exactly on it
    if not dem_file.exists():
        return None
    files = sorted(products.glob("water_*.tif"))
    if dates is not None:
        files = [f for f in files if f.stem.removeprefix("water_") in dates]
    if not files:
        return None
    with rasterio.open(files[0]) as r:
        transform, crs, shape = r.transform, r.crs, (r.height, r.width)
    dem = _dem_on_grid(dem_file, transform, crs, shape)
    pw = permanent_water_path(aoi_dir)
    flags = worldcover_flags_on_grid(pw, transform, crs, shape) if pw.exists() else np.zeros(shape, np.uint8)
    cx, cy = transform * (shape[1] / 2, shape[0] / 2)
    lon0, lat0 = Transformer.from_crs(crs, "EPSG:4326", always_xy=True).transform(cx, cy)
    origin = [float(v) for v in _mercator(lon0, lat0)]
    to_ll = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)

    out_dir = products / "water3d"
    out_dir.mkdir(exist_ok=True)
    index_encoding = "gzip"
    for old in out_dir.glob("*.bin"):
        old.unlink()
    index = {"origin": origin, "method": __doc__.split("\n\n")[1].strip(),
             "dem": "FABDEM V1-2 (bare earth)" if "fabdem" in dem_file.name else "Copernicus DEM GLO-30",
             "dem_accuracy_m": DEM_ACCURACY_M, "permanent_water": "ESA WorldCover 2021 class 80",
             "vertex_layout": ["dx", "dy", "level_m", "depth_m", "kind"], "encoding": index_encoding,
             "depth_codes": {"not_measured": DEPTH_NOT_MEASURED, "not_resolvable": DEPTH_NOT_RESOLVABLE},
             "resolved_share": RESOLVED_SHARE, "dates": {}}
    granules = swot.granules(aoi_dir)
    if granules:
        index["swot"] = {"product": "NASA SWOT L2_HR_Raster_100m version D (water surface elevation above EGM2008)",
                         "max_gap_days": swot.MAX_GAP_DAYS,
                         "filter": f"wse_qual <= {swot.MAX_QUAL} and water_frac >= {swot.MIN_WATER_FRAC}",
                         "granules": [{"name": g["name"], "time_utc": g["time"].strftime("%Y-%m-%dT%H:%M:%SZ")} for g in granules]}
    h = hashlib.sha256()
    for f in files:
        date = f.stem.removeprefix("water_")
        with rasterio.open(f) as r:
            m = r.read(1)
        water = m == 1
        level, depth, kind_px, bodies = water_levels(water, dem, flags, land=(m == 0), pixel_m=abs(transform.a))
        fwdet_level = level.copy()
        new_px = water & (kind_px == KIND_CODE["new"])
        d_chk = depth[new_px & np.isfinite(depth) & (depth >= 0)]
        if not (d_chk.size and float((d_chk >= DEM_ACCURACY_M).mean()) >= RESOLVED_SHARE):
            depth[new_px & np.isfinite(depth)] = DEPTH_NOT_RESOLVABLE
        # SWOT: a measured water surface replaces the DEM river surface and the FwDET level where available
        g, gap = swot.nearest(granules, date)
        swot_stats = None
        if g is not None:
            wse, unc = swot.on_grid(g["path"], transform, crs, shape)
            got = water & np.isfinite(wse) & np.isfinite(dem) & (kind_px != KIND_CODE["snow"])
            new_sw = got & new_px
            raw = wse - dem
            level[got] = wse[got]
            depth[new_sw] = np.clip(raw[new_sw], 0.0, None)
            swot_stats = _swot_stats(g, gap, raw, wse, unc, fwdet_level, water, new_px, new_sw, got & ~new_px,
                                     kind_px, abs(transform.a * transform.e) / 1e6)
        drawn = np.isfinite(level)
        level[drawn] = np.fmax(level[drawn], dem[drawn])  # never drawn below the ground it covers
        drawable = water & np.isfinite(level)  # a pixel with no defensible level is not drawn (never as 0 m)
        k = max(1, math.ceil(math.sqrt(drawable.sum() / MAX_CELLS)))
        w2, l2, d2, k2 = _aggregate(drawable, level, depth, kind_px, k)
        tr = transform * transform.scale(k, k)
        verts, tris = mesh(w2, l2, d2, k2, tr, crs, origin)
        blob = verts.tobytes() + tris.tobytes()
        (out_dir / f"{date}.bin").write_bytes(gzip.compress(blob, 6, mtime=0))  # served with Content-Encoding: gzip
        h.update(date.encode() + blob)
        for b in bodies:
            x, y = transform * (b.pop("col") + 0.5, b.pop("row") + 0.5)
            lo, la = to_ll.transform(x, y)
            b["lon"], b["lat"] = round(lo, 5), round(la, 5)
            px_km2 = abs(transform.a * transform.e) / 1e6
            b["area_km2"] = round(b.pop("pixels") * px_km2, 4)
            b["below_dem_accuracy"] = b["kind"] != "permanent" and (b["depth_p95_m"] or 0) < DEM_ACCURACY_M
        px_km2 = abs(transform.a * transform.e) / 1e6
        counts = {kd: round(float((kind_px == code).sum()) * px_km2, 4) for kd, code in KIND_CODE.items()}
        d_new = d_chk  # measured before "not resolvable" codes replaced the values
        resolved = bool(d_new.size) and float((d_new >= DEM_ACCURACY_M).mean()) >= RESOLVED_SHARE
        depth_stats = ({"median_m": round(float(np.median(d_new)), 2), "p95_m": round(float(np.percentile(d_new, 95)), 2),
                        "share_below_accuracy": round(float((d_new < DEM_ACCURACY_M).mean()), 3),
                        "resolved": resolved} if d_new.size else None)
        index["dates"][date] = {"file": f"{date}.bin", "vertices": int(verts.shape[0]), "indices": int(tris.size),
                                "aggregation": k, "area_km2_by_kind": counts, "new_water_depth": depth_stats,
                                "swot": swot_stats,
                                "bodies": sorted(bodies, key=lambda b: -b["area_km2"])[:50]}
    index["version"] = h.hexdigest()[:12]
    (out_dir / "index.json").write_text(json.dumps(index, separators=(",", ":")))
    return index


def load_index(aoi_dir: Path) -> dict | None:
    p = Path(aoi_dir) / "products" / "water3d" / "index.json"
    return json.loads(p.read_text()) if p.exists() else None
