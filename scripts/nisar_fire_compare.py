# Generated with AI assistance (Claude Code) — reviewed by lane E (orchestrator)
"""Whole-fire comparison: NISAR's possible-burn-scar mask (forest HV drop) against Sentinel-2 burn severity (dNBR)
over the entire AOI, on one ~60 m grid.

  PYTHONPATH=. uv run python scripts/nisar_fire_compare.py crosswhite_fire 2026-07-10 2026-10-15 2026-10-19

Sentinel-2 scenes of the two given dates (all tiles of that day, Earth Search on AWS, window reads only) are
mosaicked; dNBR >= 0.27 (USGS "moderate-low" or worse) on forest counts as burned. Writes
products/fire_compare.json and three PNGs in products/fire_compare/, cropped to the burn: Sentinel-2 false colour
before and after, and an agreement map (both / radar only / optical only).
"""
import json
import sys

import numpy as np
import rasterio
from PIL import Image
from rasterio.enums import Resampling
from rasterio.transform import from_bounds as transform_from_bounds
from rasterio.warp import reproject

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from nisar_build_checkpoints import CLEAR_SCL, nd, read_band, stac_items  # noqa: E402

from orion.nisar.config import AOIS, data_root  # noqa: E402
from orion.nisar.explain import FOREST_CLASSES  # noqa: E402

RES_DEG = 0.0006  # ~50-65 m
BURN_DNBR = 0.27
COLORS = {"both": (191, 97, 106), "radar": (235, 203, 139), "optical": (94, 129, 172)}


def mosaic(date, bbox, shape):
    """nan-mean mosaic of every Sentinel-2 tile acquired on `date` over bbox, on the bbox grid."""
    items = [it for it in stac_items(bbox, date, date)]
    acc = {b: [] for b in ("nir", "swir22", "red", "scl")}
    for it in items:
        for b in acc:
            acc[b].append(read_band(it, b, bbox, shape))
    if not items:
        sys.exit(f"no Sentinel-2 scene on {date}")
    out = {}
    with np.errstate(invalid="ignore"):
        for b in ("nir", "swir22", "red"):
            out[b] = np.nanmean(np.stack(acc[b]), axis=0)
    scl = np.stack(acc["scl"])
    out["clear"] = np.isin(scl, CLEAR_SCL).any(axis=0)
    return out, [it["id"] for it in items]


def false_colour(s, path):
    arr = np.dstack([np.clip(np.nan_to_num(c) / 0.45, 0, 1) ** 0.8 for c in (s["swir22"], s["nir"], s["red"])])
    Image.fromarray((arr * 255).astype(np.uint8)).save(path)


def on_grid(path, transform, shape, resampling):
    out = np.zeros(shape, np.float32)
    with rasterio.open(path) as r:
        reproject(rasterio.band(r, 1), out, dst_transform=transform, dst_crs="EPSG:4326", resampling=resampling,
                  src_nodata=r.nodata, dst_nodata=0)
    return out


def main(aoi, s2_before, s2_after, nisar_date):
    bbox = list(AOIS[aoi]["bbox"])
    shape = (int(round((bbox[3] - bbox[1]) / RES_DEG)), int(round((bbox[2] - bbox[0]) / RES_DEG)))
    transform = transform_from_bounds(*bbox, shape[1], shape[0])
    root = data_root() / aoi
    out_dir = root / "products" / "fire_compare"
    out_dir.mkdir(parents=True, exist_ok=True)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif"):
        pre, pre_ids = mosaic(s2_before, bbox, shape)
        post, post_ids = mosaic(s2_after, bbox, shape)

    # forest = WorldCover trees/shrub (majority on the coarse grid); NISAR burn = share of burn pixels >= 0.5
    forest = np.isin(on_grid(root / "context" / "worldcover.tif", transform, shape, Resampling.mode), FOREST_CLASSES)
    with rasterio.open(root / "products" / f"burn_{nisar_date}.tif") as r:
        burn = r.read(1)
        src = dict(src_transform=r.transform, src_crs=r.crs, dst_transform=transform, dst_crs="EPSG:4326",
                   resampling=Resampling.average)
    radar_frac, swath = np.zeros(shape, np.float32), np.zeros(shape, np.float32)
    reproject(np.where(burn == 1, 1.0, 0.0).astype(np.float32), radar_frac, **src)
    reproject((burn != 255).astype(np.float32), swath, **src)
    swath = swath >= 0.9  # inside the NISAR swath (burn has data there)
    radar = forest & (radar_frac >= 0.5)
    dnbr = nd(pre["nir"], pre["swir22"]) - nd(post["nir"], post["swir22"])
    valid = forest & pre["clear"] & post["clear"] & np.isfinite(dnbr) & swath
    optical = valid & (dnbr >= BURN_DNBR)
    radar &= valid
    px_km2 = (RES_DEG * 111.32) ** 2 * np.cos(np.radians((bbox[1] + bbox[3]) / 2))
    km2 = lambda m: round(float(m.sum()) * px_km2, 1)  # noqa: E731
    both = radar & optical
    res = {
        "s2": {"before": s2_before, "after": s2_after, "scenes_before": pre_ids, "scenes_after": post_ids,
               "rule": f"dNBR >= {BURN_DNBR} (USGS moderate-low or worse) on forest"},
        "nisar": {"date": nisar_date, "base": AOIS[aoi]["analysis_dates"][0],
                  "rule": "HV fell >= 3 dB vs the first pass, on forest (the app's possible-burn-scar layer)"},
        "grid_m": round(RES_DEG * 111320 * np.cos(np.radians((bbox[1] + bbox[3]) / 2))),
        "forest_km2": km2(valid), "optical_km2": km2(optical), "radar_km2": km2(radar), "both_km2": km2(both),
        "radar_confirmed_pct": round(100 * float(both.sum()) / max(1, int(radar.sum())), 1),
        "optical_caught_pct": round(100 * float(both.sum()) / max(1, int(optical.sum())), 1),
        "dnbr_classes_km2": {name: km2(valid & (dnbr >= lo) & (dnbr < hi)) for name, lo, hi in
                             (("low", 0.1, 0.27), ("moderate-low", 0.27, 0.44), ("moderate-high", 0.44, 0.66), ("high", 0.66, 9))},
    }
    # Images cropped to the fire: where both sensors see burn, padded 10% -- the AOI is far larger than
    # the fire, and at full extent the agreement map is unreadable.
    rows, cols = np.nonzero(both)  # where both agree; 2-98 % so stray specks elsewhere don't stretch the frame
    r0, r1 = (int(v) for v in np.percentile(rows, [2, 98]))
    c0, c1 = (int(v) for v in np.percentile(cols, [2, 98]))
    pr, pc = max(10, (r1 - r0) // 10), max(10, (c1 - c0) // 10)
    r0, r1, c0, c1 = max(0, r0 - pr), min(shape[0], r1 + pr), max(0, c0 - pc), min(shape[1], c1 + pc)
    crop = lambda a: a[r0:r1, c0:c1]  # noqa: E731
    big = lambda im: im.resize((im.width * 2, im.height * 2), Image.NEAREST)  # noqa: E731
    for s2, name in ((pre, "s2_before"), (post, "s2_after")):
        arr = np.dstack([np.clip(np.nan_to_num(crop(c)) / 0.45, 0, 1) ** 0.8 for c in (s2["swir22"], s2["nir"], s2["red"])])
        big(Image.fromarray((arr * 255).astype(np.uint8))).save(out_dir / f"{name}.png")
    base = np.dstack([np.clip(np.nan_to_num(crop(c)) / 0.45, 0, 1) ** 0.8 for c in (post["swir22"], post["nir"], post["red"])])
    img = (base * 0.35 * 255).astype(np.uint8)
    for key, m in (("radar", radar & ~optical), ("optical", optical & ~radar), ("both", both)):
        img[crop(m)] = COLORS[key]
    big(Image.fromarray(img)).save(out_dir / "agreement.png")
    res["crop_bbox"] = [round(v, 4) for v in (bbox[0] + c0 * RES_DEG, bbox[3] - r1 * RES_DEG,
                                               bbox[0] + c1 * RES_DEG, bbox[3] - r0 * RES_DEG)]
    res["legend"] = {k: "#%02X%02X%02X" % v for k, v in COLORS.items()}
    (root / "products" / "fire_compare.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ("s2",)}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
