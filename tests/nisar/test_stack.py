# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
import numpy as np
import rasterio

from orion.nisar.reader import Granule
from orion.nisar.stack import write_date
from rasterio.transform import Affine


def fake_granule(hh=-10.0, hv=-16.0, shape=(20, 30), epsg=32648, track="083A_008", acq="2026-08-30T22:36:33Z"):
    """hh/hv given in dB; converted to linear power here (matching what read_gcov would hand off downstream —
    actually reader.py already converts to dB-ready linear power, so write_date does the log10 itself; build the
    Granule with LINEAR power, as read_gcov produces)."""
    hh_lin = np.full(shape, 10 ** (hh / 10), np.float32)
    hv_lin = np.full(shape, 10 ** (hv / 10), np.float32)
    return Granule(track=track, epsg=epsg, acq_time=acq,
                   transform=Affine(20, 0, 400000.0, 0, -20, 1414080.0),
                   data={"hh": hh_lin, "hv": hv_lin})


def test_write_date_db_values_and_cog(tmp_path):
    g = fake_granule(hh=-10.0, hv=-16.0)
    out = write_date(g, tmp_path / "stack", speckle_px=1)
    assert out.name == "083A_008_20260830.tif"
    with rasterio.open(out) as r:
        assert r.count == 2 and r.descriptions == ("hh", "hv")
        hh, hv = r.read(1), r.read(2)
    assert np.allclose(np.nanmedian(hh), -10.0, atol=0.1)
    assert np.allclose(np.nanmedian(hv), -16.0, atol=0.1)


def test_write_date_nodata_is_nan(tmp_path):
    g = fake_granule()
    g.data["hh"][0:5, :] = np.nan
    out = write_date(g, tmp_path / "stack", speckle_px=1)
    with rasterio.open(out) as r:
        hh = r.read(1)
        assert np.isnan(hh[0:5, :]).all()


def test_write_date_speckle_filters(tmp_path):
    rng = np.random.default_rng(0)
    noisy = (10 ** (-10.0 / 10)) * (1 + 0.3 * rng.standard_normal((40, 40))).astype(np.float32)
    noisy = np.clip(noisy, 1e-6, None)
    g = fake_granule(shape=(40, 40))
    g.data["hh"] = noisy
    out_raw = write_date(g, tmp_path / "raw", speckle_px=1)
    g2 = fake_granule(shape=(40, 40))
    g2.data["hh"] = noisy
    out_filt = write_date(g2, tmp_path / "filt", speckle_px=5)
    with rasterio.open(out_raw) as r:
        raw_std = np.nanstd(r.read(1))
    with rasterio.open(out_filt) as r:
        filt_std = np.nanstd(r.read(1))
    assert filt_std < raw_std  # despeckling reduces variance


def test_write_date_default_speckle_comes_from_config():
    import inspect

    from orion.nisar.config import SPECKLE_PX
    assert inspect.signature(write_date).parameters["speckle_px"].default == SPECKLE_PX
