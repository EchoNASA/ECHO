# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Window-only reader for a NISAR L2 GCOV granule's frequencyA grid.

Layout and semantics below were read directly off a real downloaded granule's HDF5 attributes on 2026-11-13
(NISAR_L2_PR_GCOV_029_083_A_008_..._20260830..._P05023..., Tonle Sap pilot), not guessed:

  science/LSAR/GCOV/grids/frequencyA/
    HHHH, HVHV      float32, units "1" (linear power), _FillValue = nan, valid_min = 0.0
    mask            uint8,  _FillValue = 255 ("outside radar acquisition extent");
                            value 0 = "at least one radar sample ... partially focused or invalid";
                            value >= 1 = valid subswath number
    xCoordinates    float64 (cols,), ascending, pixel-centre UTM easting, 20 m spacing
    yCoordinates    float64 (rows,), DESCENDING, pixel-centre UTM northing, -20 m spacing
    projection      scalar uint32 dataset; attrs["epsg_code"] is the real CRS (e.g. 32648 for this granule)
  science/LSAR/identification/
    trackNumber, frameNumber    uint, orbitPassDirection bytes ("Ascending"/"Descending")
    zeroDopplerStartTime        bytes, e.g. b"2026-08-30T22:36:33.000000000"

So: invalid/nodata pixel = isnan(power) OR power <= 0 OR mask == 0 OR mask == 255.
"""
from dataclasses import dataclass, field

import numpy as np
from pyproj import Transformer
from rasterio.transform import Affine

from orion.nisar.config import GCOV_MASK_INVALID


@dataclass
class Granule:
    track: str              # f"{trackNumber:03d}{'A' if Ascending else 'D'}_{frameNumber:03d}"
    epsg: int
    acq_time: str            # ISO-8601 UTC with "Z"
    transform: Affine        # of the returned window (pixel-corner, north-up)
    data: dict = field(default_factory=dict)   # "hh" / "hv" -> float32 (H, W), NaN = invalid


def _decode(ds_scalar) -> str:
    v = ds_scalar[()]
    return v.decode() if isinstance(v, bytes) else str(v)


def read_gcov(path, bbox) -> "Granule | None":
    """path: local filesystem path to a GCOV .h5. bbox: (lon0, lat0, lon1, lat1) in EPSG:4326.
    Returns None if bbox does not intersect the granule's UTM grid at all."""
    import h5py  # heavy optional dependency: imported only where needed (AGENTS rule 7)

    with h5py.File(path, "r") as f:
        fa = f["science/LSAR/GCOV/grids/frequencyA"]
        ident = f["science/LSAR/identification"]
        epsg = int(fa["projection"].attrs["epsg_code"])

        xs = fa["xCoordinates"][:]
        ys = fa["yCoordinates"][:]  # descending

        to_utm = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
        corners = [to_utm.transform(lon, lat) for lon, lat in
                   ((bbox[0], bbox[1]), (bbox[2], bbox[3]), (bbox[0], bbox[3]), (bbox[2], bbox[1]))]
        xmin = min(c[0] for c in corners)
        xmax = max(c[0] for c in corners)
        ymin = min(c[1] for c in corners)
        ymax = max(c[1] for c in corners)

        c0, c1 = int(np.searchsorted(xs, xmin)), int(np.searchsorted(xs, xmax))
        r0, r1 = int(np.searchsorted(-ys, -ymax)), int(np.searchsorted(-ys, -ymin))
        c0, c1 = max(c0, 0), min(c1, len(xs))
        r0, r1 = max(r0, 0), min(r1, len(ys))
        if c1 <= c0 or r1 <= r0:
            return None

        hh = fa["HHHH"][r0:r1, c0:c1].astype(np.float32)
        hv = fa["HVHV"][r0:r1, c0:c1].astype(np.float32)
        mask = fa["mask"][r0:r1, c0:c1]

        bad_mask = np.isin(mask, GCOV_MASK_INVALID)
        invalid = ~np.isfinite(hh) | (hh <= 0) | bad_mask
        hh = np.where(invalid, np.nan, hh).astype(np.float32)
        invalid_hv = ~np.isfinite(hv) | (hv <= 0) | bad_mask
        hv = np.where(invalid_hv, np.nan, hv).astype(np.float32)

        dx = float(xs[1] - xs[0]) if len(xs) > 1 else 20.0
        dy = float(ys[1] - ys[0]) if len(ys) > 1 else -20.0  # negative (descending)
        # transform of the window's pixel CORNER at (r0, c0): pixel centres are xs/ys, so the corner is half a
        # pixel before the first centre in this window.
        x_origin = xs[c0] - dx / 2
        y_origin = ys[r0] - dy / 2  # dy is negative, so this is the top (north) edge
        transform = Affine(dx, 0, x_origin, 0, dy, y_origin)

        track_dir = "A" if _decode(ident["orbitPassDirection"]).lower().startswith("a") else "D"
        track = f"{int(ident['trackNumber'][()]):03d}{track_dir}_{int(ident['frameNumber'][()]):03d}"
        acq = _decode(ident["zeroDopplerStartTime"])
        # whole seconds, normalised to end in Z (UTC)
        acq_time = acq.split(".")[0] + "Z"

        return Granule(track=track, epsg=epsg, acq_time=acq_time, transform=transform,
                       data={"hh": hh, "hv": hv})
