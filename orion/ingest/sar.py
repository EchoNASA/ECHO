from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import Resampling, reproject
from rasterio.warp import transform as warp_transform
from rasterio.windows import Window
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import map_coordinates, uniform_filter

from orion import config
from orion import qa as Q
from orion.ingest.sources import SceneSource, _iso, _one, _xml
from orion.ingest.tiler import _write_cog, target_grid


def read_s1_safe(root):
    root = Path(root)
    manifest = _one(root, "manifest.safe")
    man = _xml(manifest)
    meas, cal = {}, {}
    for pol in config.SAR_BANDS:
        m, c = sorted(root.rglob(f"*-{pol}-*.tiff")), sorted(root.rglob(f"calibration-*-{pol}-*.xml"))
        if m and c:
            meas[pol], cal[pol] = str(m[0]), str(c[0])
    if not meas:
        raise ValueError(f"{root}: no VV/VH measurement + calibration pair found")
    pid = root.name.removesuffix(".SAFE").removesuffix(".safe")
    rel, pas = int(man.findtext(".//relativeOrbitNumber")), man.findtext(".//pass").strip().upper()
    return SceneSource(
        product_id=pid, sensor=pid[:3], acq_time=_iso(man.findtext(".//startTime")),
        bands={p: (f, 1) for p, f in meas.items()}, scale=1.0, offset=0.0, qa=None,
        native_res_m=config.NATIVE_RES_M["S1"], modality="sar", orbit=f"R{rel:03d}_{pas[:3]}", units="dn",
        radiometry="sigma0", sar_cal=cal, files=[manifest, *meas.values(), *cal.values()])


def _terms(x, y, order):
    return np.stack([x ** i * y ** j for i in range(order + 1) for j in range(order + 1 - i)], -1)


def fit_gcp_poly(gcps, order=3):
    lon, lat = np.array([g.x for g in gcps]), np.array([g.y for g in gcps])
    row, col = np.array([g.row for g in gcps]), np.array([g.col for g in gcps])
    origin = (lon.mean(), lat.mean())
    A = _terms(lon - origin[0], lat - origin[1], order)
    cr, cc = np.linalg.lstsq(A, row, rcond=None)[0], np.linalg.lstsq(A, col, rcond=None)[0]
    resid = float(max(np.abs(A @ cr - row).max(), np.abs(A @ cc - col).max()))
    return (origin, cr, cc, order), resid


def eval_poly(poly, lon, lat):
    origin, cr, cc, order = poly
    A = _terms(np.asarray(lon, float) - origin[0], np.asarray(lat, float) - origin[1], order)
    return A @ cr, A @ cc


def read_cal_lut(xml_path):
    vecs = _xml(xml_path).findall(".//calibrationVector")
    lines = np.array([float(v.findtext("line")) for v in vecs])
    pixels = np.array(vecs[0].findtext("pixel").split(), float)
    a = np.array([np.array(v.findtext("sigmaNought").split(), float) for v in vecs])
    return RegularGridInterpolator((lines, pixels), a, bounds_error=False, fill_value=None)


def despeckle(lin, size):
    ok = np.isfinite(lin)
    num = uniform_filter(np.where(ok, lin, 0.0), size)
    den = uniform_filter(ok.astype(np.float64), size)
    return np.where(ok, num / np.maximum(den, 1e-9), np.nan)


def to_db(lin):
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(lin > 0, 10 * np.log10(lin), np.nan).astype(np.float32)


def _geocode_s1(meas, cal, crs, transform, w, h, chunk=256):
    """σ0 (linear) on the analysis grid: GCP polynomial + bilinear DN² and LUT sampling. No terrain correction."""
    lut = read_cal_lut(cal)
    out = np.full((h, w), np.nan, np.float32)
    with rasterio.open(meas) as s:
        gcps, gcrs = s.gcps
        poly, resid = fit_gcp_poly(gcps)
        cols = np.arange(w) + 0.5
        for r0 in range(0, h, chunk):
            rows = np.arange(r0, min(r0 + chunk, h)) + 0.5
            cc, rr = np.meshgrid(cols, rows)
            xs, ys = transform @ (cc, rr)
            lon, lat = warp_transform(crs, gcrs, xs.ravel(), ys.ravel())
            srow, scol = eval_poly(poly, lon, lat)
            ri, ci = srow - 0.5, scol - 0.5                    # GCP corner convention → array index
            ok = (ri >= 0) & (ri <= s.height - 1) & (ci >= 0) & (ci <= s.width - 1)
            if not ok.any():
                continue
            r_lo, c_lo = int(ri[ok].min()), int(ci[ok].min())
            r_hi, c_hi = min(int(ri[ok].max()) + 2, s.height), min(int(ci[ok].max()) + 2, s.width)
            dn = s.read(1, window=Window(c_lo, r_lo, c_hi - c_lo, r_hi - r_lo)).astype(np.float64)
            inten = map_coordinates(dn * dn, [ri[ok] - r_lo, ci[ok] - c_lo], order=1, mode="nearest")
            sig = inten / lut(np.column_stack([ri[ok], ci[ok]])) ** 2
            vals = np.full(ri.shape, np.nan)
            vals[ok] = np.where(inten > 0, sig, np.nan)
            out[r0:r0 + len(rows)] = vals.reshape(len(rows), w)
    return out, resid


def _warp_generic(path, bidx, crs, transform, w, h):
    a = np.full((h, w), np.nan, np.float32)
    with rasterio.open(path) as s:
        reproject(rasterio.band(s, bidx), a, src_nodata=s.nodata, dst_transform=transform, dst_crs=crs,
                  dst_nodata=np.nan, resampling=Resampling.bilinear)
    return a


def write_sar_scene(src, out_dir, aoi=None):
    first, _ = next(iter(src.bands.values()))
    with rasterio.open(first) as r:
        if src.sar_cal:
            gcps, gcrs = r.gcps
            xs, ys = [g.x for g in gcps], [g.y for g in gcps]
            grid = target_grid(gcrs, (min(xs), min(ys), max(xs), max(ys)), aoi)
        else:
            grid = target_grid(r.crs, r.bounds, aoi)
    if grid is None:
        return None
    crs, transform, w, h = grid
    stack = np.full((len(config.SAR_BANDS), h, w), np.nan, np.float32)
    for i, pol in enumerate(config.SAR_BANDS):
        if pol not in src.bands:
            continue
        path, bidx = src.bands[pol]
        if src.sar_cal:
            lin, resid = _geocode_s1(path, src.sar_cal[pol], crs, transform, w, h)
            if resid > config.SAR_GCP_MAX_RESID_PX:
                raise ValueError(f"{src.product_id}: GCP polynomial residual {resid:.2f} px "
                                 f"> {config.SAR_GCP_MAX_RESID_PX}; refusing to geocode")
            stack[i] = to_db(despeckle(lin, config.SAR_SPECKLE_PX))
        else:
            a = _warp_generic(path, bidx, crs, transform, w, h)
            stack[i] = a if src.units == "db" else to_db(a)
    qa = np.where(np.isfinite(stack).any(0), Q.CLEAR, Q.NODATA).astype(np.uint8)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cog, qa_path = out_dir / f"{src.product_id}.tif", out_dir / f"{src.product_id}_qa.tif"
    _write_cog(cog, stack, crs, transform, float("nan"), "average")
    _write_cog(qa_path, qa[None], crs, transform, Q.NODATA, "nearest")
    return cog, qa_path, crs, transform, qa
