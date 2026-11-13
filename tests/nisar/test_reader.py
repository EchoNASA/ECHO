# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Unit tests for orion.nisar.reader using a tiny synthetic GCOV-layout HDF5 (no network).

Layout and mask/fill-value semantics copied from a real downloaded granule's HDF5 attributes
(science/LSAR/GCOV/grids/frequencyA), not guessed. See reader.py module docstring for the inspection notes.
"""
import h5py
import numpy as np
import pytest

from orion.nisar.reader import read_gcov


def make_gcov(path, epsg=32648, x0=400000.0, y0=1414080.0, dx=20.0, shape=(40, 50),
              hh=0.01, hv=0.002, mask=None, track=83, frame=8, direction="Ascending",
              start="2026-08-30T22:36:33.000000000"):
    """Minimal synthetic GCOV matching the real layout: science/LSAR/{identification,GCOV/grids/frequencyA/*}."""
    rows, cols = shape
    hh_arr = np.full(shape, hh, np.float32) if np.isscalar(hh) else hh.astype(np.float32)
    hv_arr = np.full(shape, hv, np.float32) if np.isscalar(hv) else hv.astype(np.float32)
    mask_arr = np.ones(shape, np.uint8) if mask is None else mask.astype(np.uint8)
    xs = (x0 + dx / 2 + dx * np.arange(cols)).astype(np.float64)
    ys = (y0 - dx / 2 - dx * np.arange(rows)).astype(np.float64)  # descending, like the real product
    with h5py.File(path, "w") as f:
        g = f.create_group("science/LSAR/GCOV/grids/frequencyA")
        d = g.create_dataset("HHHH", data=hh_arr)
        d.attrs["_FillValue"] = np.nan
        d2 = g.create_dataset("HVHV", data=hv_arr)
        d2.attrs["_FillValue"] = np.nan
        m = g.create_dataset("mask", data=mask_arr)
        m.attrs["_FillValue"] = 255
        g.create_dataset("xCoordinates", data=xs)
        g.create_dataset("yCoordinates", data=ys)
        proj = g.create_dataset("projection", data=np.uint32(epsg))
        proj.attrs["epsg_code"] = epsg
        ident = f.create_group("science/LSAR/identification")
        ident.create_dataset("trackNumber", data=np.uint32(track))
        ident.create_dataset("frameNumber", data=np.uint32(frame))
        ident.create_dataset("orbitPassDirection", data=np.bytes_(direction))
        ident.create_dataset("zeroDopplerStartTime", data=np.bytes_(start))
    return path


def bbox_of(x0, y0, x1, y1, epsg=32648):
    from pyproj import Transformer
    t = Transformer.from_crs(epsg, 4326, always_xy=True)
    a, b = t.transform(x0, y0)
    c, d = t.transform(x1, y1)
    return (min(a, c), min(b, d), max(a, c), max(b, d))


def test_reads_window_and_metadata(tmp_path):
    p = make_gcov(tmp_path / "g.h5")
    bbox = bbox_of(400400, 1413800, 400900, 1414000)
    g = read_gcov(p, bbox)
    assert g.track == "083A_008" and g.epsg == 32648
    assert g.acq_time.startswith("2026-08-30T22:36:33") and g.acq_time.endswith("Z")
    h, w = g.data["hh"].shape
    assert 5 <= h <= 15 and 15 <= w <= 30  # a real sub-window, not the whole 40x50 grid
    assert np.allclose(g.data["hh"], 0.01) and np.allclose(g.data["hv"], 0.002)


def test_mask_and_nonpositive_and_nan_become_nan(tmp_path):
    hh = np.full((40, 50), 0.01, np.float32)
    hh[0:10, :] = 0.0          # non-positive power -> invalid
    hh[:, 0:10] = np.nan       # explicit NaN fill -> invalid
    mask = np.ones((40, 50), np.uint8)
    mask[10:20, :] = 0          # "partially focused or invalid" per the real mask description
    mask[20:30, :] = 255        # "outside radar acquisition extent" (the real _FillValue)
    p = make_gcov(tmp_path / "m.h5", hh=hh, mask=mask)
    bbox = bbox_of(400000, 1413280, 401000, 1414080)  # covers the whole 40x50 grid
    g = read_gcov(p, bbox)
    full = g.data["hh"]
    assert np.isnan(full[0:10, :]).all()             # non-positive power
    assert np.isnan(full[:, 0:10]).all()              # explicit NaN
    assert np.isnan(full[10:20, 10:]).all()           # mask == 0
    assert np.isnan(full[20:30, 10:]).all()           # mask == 255
    assert np.isfinite(full[30:, 10:]).all()          # untouched region stays valid


def test_bbox_outside_grid_returns_none(tmp_path):
    p = make_gcov(tmp_path / "o.h5")
    far = (10.0, 10.0, 10.1, 10.1)
    assert read_gcov(p, far) is None


def test_descending_and_different_track(tmp_path):
    p = make_gcov(tmp_path / "d.h5", track=61, frame=132, direction="Descending")
    bbox = bbox_of(400400, 1413800, 400900, 1414000)
    g = read_gcov(p, bbox)
    assert g.track == "061D_132"
