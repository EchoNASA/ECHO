# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Fetch ESA WorldCover (10 m, 2021, public AWS Open Data, no credentials) for one AOI, resampled onto that
AOI's exact stack grid so build.py can read it pixel-aligned with hh/hv.

Network-only module, per AGENTS.md rule 5 (orion/nisar/fetch.py and orion/nisar/context.py are the two
exceptions). Download-extract-delete: stage whichever 3x3-degree tiles the AOI's bbox touches, reproject the
mosaic onto the stack grid with nearest-neighbor (the data is categorical), write one small uint8 GeoTIFF,
delete the staged tiles.
"""
import math
from pathlib import Path

import requests

from orion.nisar.config import aoi as get_aoi, data_root as default_data_root

WORLDCOVER_BASE = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map"


def _tile_name(lat0, lon0):
    lat_letter = "N" if lat0 >= 0 else "S"
    lon_letter = "E" if lon0 >= 0 else "W"
    return f"{lat_letter}{abs(int(lat0)):02d}{lon_letter}{abs(int(lon0)):03d}"


def _tiles_for_bbox(bbox):
    """3x3-degree WorldCover tile corners (lat0, lon0) covering (lon0, lat0, lon1, lat1)."""
    lon0, lat0, lon1, lat1 = bbox
    lat_starts = range(int(math.floor(lat0 / 3) * 3), int(math.floor(lat1 / 3) * 3) + 1, 3)
    lon_starts = range(int(math.floor(lon0 / 3) * 3), int(math.floor(lon1 / 3) * 3) + 1, 3)
    return [(la, lo) for la in lat_starts for lo in lon_starts]


def _download(url, dest, n_parts=6):
    """Parallel range-request download: measured ~5x aggregate throughput over a single connection on this
    network for this S3 bucket specifically (other hosts were not throttled this way) — a single stream would
    take over an hour per ~120 MB tile here."""
    import concurrent.futures

    size = int(requests.head(url, timeout=30).headers["Content-Length"])
    bounds = [round(size * i / n_parts) for i in range(n_parts + 1)]
    tmp = dest.with_suffix(dest.suffix + ".part")
    with open(tmp, "wb") as f:
        f.truncate(size)

    def fetch_part(start, end):
        with requests.get(url, headers={"Range": f"bytes={start}-{end - 1}"}, stream=True, timeout=300) as r:
            r.raise_for_status()
            with open(tmp, "r+b") as f:
                f.seek(start)
                for chunk in r.iter_content(chunk_size=1 << 20):
                    f.write(chunk)

    with concurrent.futures.ThreadPoolExecutor(n_parts) as ex:
        futures = [ex.submit(fetch_part, bounds[i], bounds[i + 1]) for i in range(n_parts)]
        for fut in futures:
            fut.result()
    tmp.rename(dest)


def fetch_worldcover(aoi_name, data_root=None, scratch_dir=None):
    """Download+reproject ESA WorldCover onto <aoi>'s stack grid; write data/nisar/<aoi>/context/worldcover.tif.
    Returns the written path, or None if the AOI has no stack COG yet (nothing to align the grid to)."""
    import rasterio
    from rasterio.merge import merge
    from rasterio.warp import Resampling, reproject

    root = Path(data_root) if data_root is not None else default_data_root()
    cfg = get_aoi(aoi_name)
    stack_dir = root / aoi_name / "stack"
    ref_path = next(iter(sorted(stack_dir.glob(f"{cfg['track']}_*.tif"))), None)
    if ref_path is None:
        return None
    with rasterio.open(ref_path) as r:
        dst_transform, dst_crs, dst_shape = r.transform, r.crs, (r.height, r.width)

    scratch = Path(scratch_dir) if scratch_dir is not None else root / "_scratch"
    scratch.mkdir(parents=True, exist_ok=True)
    tiles = _tiles_for_bbox(cfg["bbox"])
    staged = []
    try:
        for lat0, lon0 in tiles:
            name = _tile_name(lat0, lon0)
            dest = scratch / f"worldcover_{name}.tif"
            if not dest.exists():
                _download(f"{WORLDCOVER_BASE}/ESA_WorldCover_10m_2021_v200_{name}_Map.tif", dest)
            staged.append(dest)

        srcs = [rasterio.open(p) for p in staged]
        try:
            mosaic, mosaic_transform = merge(srcs)
        finally:
            for s in srcs:
                s.close()

        out = root / aoi_name / "context" / "worldcover.tif"
        out.parent.mkdir(parents=True, exist_ok=True)
        dest_arr = __import__("numpy").zeros(dst_shape, "uint8")
        reproject(source=mosaic[0], destination=dest_arr, src_transform=mosaic_transform, src_crs="EPSG:4326",
                  dst_transform=dst_transform, dst_crs=dst_crs, resampling=Resampling.nearest)
        with rasterio.open(out, "w", driver="GTiff", dtype="uint8", count=1, height=dst_shape[0],
                           width=dst_shape[1], crs=dst_crs, transform=dst_transform, nodata=0) as dst:
            dst.write(dest_arr[None])
        return out
    finally:
        for p in staged:
            p.unlink(missing_ok=True)  # always delete staged raw tiles, success or failure
