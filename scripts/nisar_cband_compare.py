# Generated with AI assistance (Claude Code) — reviewed by lane E (orchestrator)
"""Different frequency, same ground: compare NISAR L-band HV with Sentinel-1 C-band VH (a different satellite) over
one AOI's possible burn scar. Uses NASA OPERA RTC-S1 (Sentinel-1 backscatter, already terrain-corrected, 30 m),
for two Sentinel-1 passes chosen to bracket the same window as two NISAR passes.

  PYTHONPATH=. uv run python scripts/nisar_cband_compare.py crosswhite_fire 2026-07-13 2026-10-17 115

Writes data/nisar/<aoi>/products/cband_compare.json (served at /api/nisar/<aoi>/cband). Needs ~/.netrc with an
Earthdata Login. Downloads only the VH GeoTIFFs (~10 MB per burst) into data/nisar/_scratch, deleted afterwards.
"""
import json
import subprocess
from datetime import date as D
import sys
import urllib.request

import numpy as np
import rasterio
from rasterio.warp import Resampling, reproject

from orion.nisar.change import db_change
from orion.nisar.config import STEP_DB, aoi as get_aoi, data_root
from orion.nisar.explain import FOREST_CLASSES

SEARCH = ("https://api.daac.asf.alaska.edu/services/search/param?dataset=OPERA-S1&processingLevel=RTC"
          "&bbox={bbox}&start={d}T00:00:00Z&end={d}T23:59:59Z&relativeOrbit={orbit}&output=geojson&maxResults=100")


def vh_urls(bbox, date, orbit):
    with urllib.request.urlopen(SEARCH.format(bbox=",".join(map(str, bbox)), d=date, orbit=orbit), timeout=60) as r:
        feats = json.load(r)["features"]
    urls = [u for f in feats for u in f["properties"].get("additionalUrls", []) if u.endswith("_VH.tif")]
    if not urls:
        sys.exit(f"no OPERA RTC-S1 VH bursts for {date} on relative orbit {orbit}")
    return sorted(set(urls))


def fetch(url, dest, cookies):
    if not dest.exists():
        subprocess.run(["curl", "--netrc", "-c", str(cookies), "-b", str(cookies), "-L", "--location-trusted",
                        "--retry", "3", "-sf", "-o", str(dest), url], check=True, timeout=900)
    return dest


def mosaic_on_grid(paths, transform, crs, shape):
    """Mean linear power of every burst that covers a pixel, on the NISAR stack grid (bursts overlap)."""
    total, count = np.zeros(shape, np.float64), np.zeros(shape, np.uint16)
    for p in paths:
        out = np.full(shape, np.nan, np.float32)
        with rasterio.open(p) as src:
            reproject(rasterio.band(src, 1), out, dst_transform=transform, dst_crs=crs, resampling=Resampling.average,
                      src_nodata=src.nodata, dst_nodata=np.nan)
        ok = np.isfinite(out) & (out > 0)
        total[ok] += out[ok]
        count[ok] += 1
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(count > 0, 10 * np.log10(total / np.maximum(count, 1)), np.nan)


def summarize(d_l, d_c, burn, forest):
    """Numbers for the Story: how C-band behaved where L-band says forest volume was lost, and on other forest."""
    both = np.isfinite(d_l) & np.isfinite(d_c)
    b, f = burn & both, forest & ~burn & both
    px = lambda m: int(m.sum())  # noqa: E731
    med = lambda a, m: round(float(np.median(a[m])), 2) if m.any() else None  # noqa: E731
    return {
        "burn_px": px(b), "forest_px": px(f),
        "l_hv_median_db_burn": med(d_l, b), "c_vh_median_db_burn": med(d_c, b),
        "l_hv_median_db_forest": med(d_l, f), "c_vh_median_db_forest": med(d_c, f),
        "c_vh_drop_share_burn": round(float((d_c[b] <= -STEP_DB).mean()), 3) if b.any() else None,
        "c_vh_drop_share_forest": round(float((d_c[f] <= -STEP_DB).mean()), 3) if f.any() else None,
    }


def main(aoi_name, c_before, c_after, orbit):
    cfg = get_aoi(aoi_name)
    root = data_root() / aoi_name
    dates = cfg["analysis_dates"]
    near = lambda c: min(dates, key=lambda d: abs((D.fromisoformat(d) - D.fromisoformat(c)).days))  # noqa: E731
    l_before, l_after = near(c_before), near(c_after)
    stack = {d: root / "stack" / f"{cfg['track']}_{d.replace('-', '')}.tif" for d in (l_before, l_after)}
    with rasterio.open(stack[l_before]) as r:
        transform, crs, shape = r.transform, r.crs, (r.height, r.width)
        hv_a = r.read(2)
    with rasterio.open(stack[l_after]) as r:
        hv_b = r.read(2)
    with rasterio.open(root / "context" / "worldcover.tif") as r:
        wc = r.read(1)
    forest = np.isin(wc, FOREST_CLASSES)
    d_l = db_change(hv_a, hv_b)
    burn = forest & (d_l <= -STEP_DB)

    scratch = data_root() / "_scratch"
    scratch.mkdir(parents=True, exist_ok=True)
    cookies = scratch / "cookies_cband.txt"
    staged, vh = [], {}
    try:
        for d in (c_before, c_after):
            paths = [fetch(u, scratch / u.rsplit("/", 1)[1], cookies) for u in vh_urls(cfg["bbox"], d, orbit)]
            staged += paths
            vh[d] = mosaic_on_grid(paths, transform, crs, shape)
    finally:
        for p in staged:
            p.unlink(missing_ok=True)
    out = {
        "c_band": {"satellite": "Sentinel-1 (a different satellite)", "product": "NASA OPERA RTC-S1, VH, 30 m",
                   "wavelength_cm": 5.6, "dates": [c_before, c_after], "relative_orbit": int(orbit)},
        "l_band": {"satellite": "NISAR", "product": "L2 GCOV, HV", "wavelength_cm": 24, "dates": [l_before, l_after]},
        "burn_rule": f"forest/shrub (ESA WorldCover) where NISAR HV fell >= {STEP_DB} dB",
        **summarize(d_l, vh[c_after] - vh[c_before], burn, forest),
    }
    px_km2 = abs(transform.a * transform.e) / 1e6
    out["burn_km2"] = round(out["burn_px"] * px_km2, 2)
    (root / "products" / "cband_compare.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main(*sys.argv[1:5])
