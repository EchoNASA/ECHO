# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Write a Granule's window straight to a 2-band (hh, hv) gamma0-dB COG.

The GCOV grid is already a well-formed UTM product grid at native 20 m spacing (verified on the real Tonle Sap
granule, EPSG:32648), so for this single-track pilot there is no reprojection step — the window's own CRS/transform
from reader.read_gcov is used as-is. Reuses ORION's despeckle/to_db (orion.ingest.sar) and COG writer
(orion.ingest.tiler._write_cog).
"""
from pathlib import Path

import numpy as np

import rasterio

from orion.config import TILE_PX
from orion.ingest.sar import despeckle, to_db
from orion.nisar.config import SPECKLE_PX


def write_date(granule, out_dir, speckle_px=SPECKLE_PX):
    """granule.data holds LINEAR power (hh, hv), NaN = invalid (from reader.read_gcov). Writes
    out_dir/<track>_<YYYYMMDD>.tif, 2 bands "hh","hv", float32 dB, NaN nodata. Returns the path.

    Writes directly with band descriptions set at creation (same driver/compression as ORION's
    orion.ingest.tiler._write_cog, which can't be reused as-is here: COG-layout files refuse to be reopened for a
    metadata-only update, so descriptions must be set before the dataset is closed)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    date = granule.acq_time[:10].replace("-", "")
    path = out_dir / f"{granule.track}_{date}.tif"

    hh_db = to_db(despeckle(granule.data["hh"], speckle_px))
    hv_db = to_db(despeckle(granule.data["hv"], speckle_px))
    stack = np.stack([hh_db, hv_db]).astype(np.float32)

    with rasterio.open(path, "w", driver="COG", dtype=stack.dtype, count=2,
                       height=stack.shape[1], width=stack.shape[2], crs=f"EPSG:{granule.epsg}",
                       transform=granule.transform, nodata=float("nan"), compress="DEFLATE",
                       blocksize=TILE_PX, overview_resampling="average") as dst:
        dst.write(stack)
        dst.descriptions = ("hh", "hv")

    return path
