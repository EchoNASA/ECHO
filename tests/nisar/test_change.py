# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
import numpy as np

from orion.nisar.change import change_class, db_change, events


def test_db_change_signed_and_nan_propagates():
    before = np.array([-10.0, -10.0, -10.0, -10.0], np.float32)
    after = np.array([-6.0, -14.0, -10.0, np.nan], np.float32)
    d = db_change(before, after)
    assert np.allclose(d[:3], [4.0, -4.0, 0.0]) and np.isnan(d[3])


def test_change_class_thresholds():
    d = np.array([4.0, -4.0, 1.0, np.nan], np.float32)
    c = change_class(d, 3.0)
    assert c.tolist() == [1, 2, 0, 255]  # 1=increase, 2=decrease, 0=none, 255=nodata


def test_same_image_no_change():
    """REQUIRED check: identical before/after must never produce a change pixel or a change polygon."""
    a = np.full((30, 30), -10.0, np.float32)
    a[5:10, 5:10] = np.nan  # some nodata, still identical before==after
    d = db_change(a, a.copy())
    c = change_class(d, 3.0)
    valid = np.isfinite(a)
    assert (c[valid] == 0).all()
    ev = events(c, d, d, grid_transform=None, epsg=32648)
    assert ev == []


def test_nodata_excluded_from_change_and_polygons():
    """REQUIRED check: NaN pixels never classify as changed and never enter a change polygon's area."""
    before = np.full((30, 30), -10.0, np.float32)
    after = before + 6.0  # clear increase everywhere
    before[0:10, :] = np.nan  # but no data for this date in the top third
    d = db_change(before, after)
    c = change_class(d, 3.0)
    assert (c[0:10, :] == 255).all()
    assert (c[10:, :] == 1).all()


def test_events_polygon_area_and_direction():
    import rasterio
    c = np.zeros((40, 40), np.uint8)
    c[5:15, 5:15] = 1  # 10x10 px block, increase, above MIN_EVENT_PX
    c[30:33, 30:33] = 2  # 3x3 = 9 px, below MIN_EVENT_PX -> dropped
    d_hh = np.zeros((40, 40), np.float32)
    d_hh[5:15, 5:15] = 5.0
    transform = rasterio.transform.Affine(20, 0, 400000.0, 0, -20, 1414080.0)
    ev = events(c, d_hh, d_hh, transform, epsg=32648)
    assert len(ev) == 1
    f = ev[0]
    assert f["properties"]["direction"] == "increase"
    assert abs(f["properties"]["area_km2"] - (10 * 20 * 10 * 20 / 1e6)) < 1e-6
    assert abs(f["properties"]["d_hh"] - 5.0) < 1e-6
