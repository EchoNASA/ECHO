# Generated with AI assistance (Claude Code) — reviewed by lane E (orchestrator)
"""Monthly open-water area from Sentinel-2 (a different satellite) for AOIs where radar cannot count water.

  PYTHONPATH=. uv run python scripts/nisar_optical_water.py lake_poopo

For each month spanning the AOI's analysis dates, the clearest Sentinel-2 L2A scene (Earth Search on AWS, window
reads) on a ~110 m grid; water = MNDWI > 0 AND NDWI > 0 on cloud-free pixels. The second test removes bright salt
crust, which also has MNDWI > 0 (measured on Lake Poopó: 725 km² of "water" on 2026-10-19 with MNDWI alone, 13 km²
with both). Months under 90% cloud-free are skipped. Writes products/optical_water.json.
"""
import json
import sys
from pathlib import Path

import numpy as np
import rasterio

sys.path.insert(0, str(Path(__file__).parent))
from nisar_build_checkpoints import CLEAR_SCL, nd, read_band, stac_items  # noqa: E402

from orion.nisar.config import AOIS, data_root  # noqa: E402

GRID_DEG, CLEAR_MIN = 0.001, 0.9


def month_windows(first, last):
    y, m = int(first[:4]), int(first[5:7])
    while f"{y:04d}-{m:02d}" <= last[:7]:
        nxt = (y + (m == 12), m % 12 + 1)
        yield f"{y:04d}-{m:02d}-01", f"{nxt[0]:04d}-{nxt[1]:02d}-01"
        y, m = nxt


def main(aoi):
    bbox = list(AOIS[aoi]["bbox"])
    dates = AOIS[aoi]["analysis_dates"]
    shape = (int(round((bbox[3] - bbox[1]) / GRID_DEG)), int(round((bbox[2] - bbox[0]) / GRID_DEG)))
    px = (GRID_DEG * 111.32) ** 2 * np.cos(np.radians((bbox[1] + bbox[3]) / 2))
    series = {}
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif"):
        for w0, w1 in month_windows(dates[0], dates[-1]):
            by = {}
            for it in stac_items(bbox, w0, w1):
                by.setdefault(it["properties"]["datetime"][:10], []).append(it)
            ranked = sorted(by.items(), key=lambda kv: np.mean([i["properties"]["eo:cloud_cover"] for i in kv[1]]))
            for d, its in ranked[:3]:
                if d >= w1:
                    continue
                band = {b: np.nanmean(np.stack([read_band(i, b, bbox, shape) for i in its]), 0) for b in ("green", "nir", "swir16")}
                clear = np.isin(np.stack([read_band(i, "scl", bbox, shape) for i in its]), CLEAR_SCL).any(0)
                clear &= np.isfinite(band["green"])
                if clear.mean() < CLEAR_MIN:
                    continue
                water = clear & (nd(band["green"], band["swir16"]) > 0) & (nd(band["green"], band["nir"]) > 0)
                series[d] = {"water_km2": round(float(water.sum() * px), 1), "clear_pct": round(100 * float(clear.mean()), 1),
                             "scenes": [i["id"] for i in its]}
                print(d, series[d]["water_km2"], "km2", series[d]["clear_pct"], "% clear", flush=True)
                break
    out = {"source": "Sentinel-2 L2A (Element 84 Earth Search on AWS); a different satellite from NISAR",
           "rule": "MNDWI > 0 and NDWI > 0 on cloud-free pixels (excludes bright salt crust)", "grid_deg": GRID_DEG,
           "series": dict(sorted(series.items()))}
    path = data_root() / aoi / "products" / "optical_water.json"
    path.write_text(json.dumps(out, indent=1))
    print(path)


if __name__ == "__main__":
    main(sys.argv[1])
