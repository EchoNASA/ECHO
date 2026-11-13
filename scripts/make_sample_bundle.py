#!/usr/bin/env python3
# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Build a small, self-consistent NISAR integration bundle for the UI laptop.

Crops the real, scientifically-compatible nepal_gandak cohort (Jul 06/Sep 04/Sep 28/Oct 10 — see
docs/lanes/DATA.md) to a small window, then calls build() on the CROP (not on the full AOI followed by
cropping its outputs) so summary.json/events.geojson/water_*.tif/change.tif all describe exactly the same
area — context.md requires sample rasters, statistics and geometry to describe the same crop.

Output is written outside the repo, as plain data (not Git): the UI laptop gets it by some other transfer
(see docs/lanes/DATA.md), then runs the app with --data-root pointed at it.
"""
import shutil
import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import Window

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from orion.nisar.build import build  # noqa: E402
from orion.nisar.water import water_mask, water_threshold  # noqa: E402

AOI = "nepal_gandak"
DATES = ["2026-07-06", "2026-09-04", "2026-09-28", "2026-10-10"]  # the documented compatible cohort
CROP_PX = 500  # ~10 km square at this AOI's 20 m pixel spacing — small enough to transfer, real enough to show


def main(out_root):
    out_root = Path(out_root)
    src_stack = ROOT / "data" / "nisar" / AOI / "stack"
    track = None
    for p in src_stack.glob("*_*.tif"):
        track = p.stem.rsplit("_", 1)[0]
        break
    if track is None:
        raise SystemExit(f"no stack files found under {src_stack}")

    # Center the crop on the real water signal in the flood-peak date, not an arbitrary corner.
    ref_path = src_stack / f"{track}_{DATES[2].replace('-', '')}.tif"
    with rasterio.open(ref_path) as r:
        hh = r.read(1)
        h, w = r.height, r.width
    mask = water_mask(hh, water_threshold(hh))
    ys, xs = np.where(mask == 1)
    cy, cx = int(ys.mean()), int(xs.mean())
    row0 = max(0, min(h - CROP_PX, cy - CROP_PX // 2))
    col0 = max(0, min(w - CROP_PX, cx - CROP_PX // 2))
    window = Window(col0, row0, CROP_PX, CROP_PX)
    print(f"crop window: rows [{row0}:{row0+CROP_PX}] cols [{col0}:{col0+CROP_PX}] of {h}x{w}")

    dst_stack = out_root / AOI / "stack"
    dst_stack.mkdir(parents=True, exist_ok=True)
    for d in DATES:
        src = src_stack / f"{track}_{d.replace('-', '')}.tif"
        with rasterio.open(src) as r:
            data = r.read(window=window)
            profile = r.profile
            profile.update(height=CROP_PX, width=CROP_PX, transform=r.window_transform(window))
        with rasterio.open(dst_stack / src.name, "w", **profile) as dst:
            dst.write(data)
        print(f"cropped {src.name} -> {(dst_stack / src.name).stat().st_size / 1e6:.2f} MB")

    wc_src = ROOT / "data" / "nisar" / AOI / "context" / "worldcover.tif"
    if wc_src.exists():
        with rasterio.open(wc_src) as r:
            data = r.read(window=window)
            profile = r.profile
            profile.update(height=CROP_PX, width=CROP_PX, transform=r.window_transform(window))
        dst_context = out_root / AOI / "context"
        dst_context.mkdir(parents=True, exist_ok=True)
        with rasterio.open(dst_context / "worldcover.tif", "w", **profile) as dst:
            dst.write(data)
        print(f"cropped worldcover.tif -> {(dst_context / 'worldcover.tif').stat().st_size / 1e6:.2f} MB")
    else:
        print("no worldcover.tif on this machine yet; bundle will omit it (explainer falls back to no-layer)")

    result = build(AOI, data_root=out_root, selected_dates=DATES)
    print("build reason:", result.reason)
    print("summary:", result.summary["water_km2"])
    total = sum(f.stat().st_size for f in out_root.rglob("*") if f.is_file())
    print(f"bundle total size: {total / 1e6:.2f} MB at {out_root}")


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/nisar_sample_bundle")
    if target.exists():
        shutil.rmtree(target)
    main(target)
