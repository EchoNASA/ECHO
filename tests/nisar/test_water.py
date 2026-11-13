# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
import numpy as np

from orion.nisar.water import water_mask, water_threshold


def bimodal():
    a = np.full((100, 100), -8.0, np.float32)
    a[:, :40] = -24.0
    rng = np.random.default_rng(0)
    return a + rng.normal(0, 0.8, a.shape).astype(np.float32)


def test_threshold_between_modes():
    assert -22 < water_threshold(bimodal()) < -10


def test_no_water_scene_falls_back_to_bounds():
    land = np.random.default_rng(1).normal(-8, 1, (100, 100)).astype(np.float32)
    t = water_threshold(land)
    assert t <= -15.0  # WATER_THR_BOUNDS upper bound; no invented split
    assert (water_mask(land, t) == 1).mean() < 0.01


def test_nodata_never_classified_as_water():
    a = bimodal()
    a[0:10] = np.nan
    m = water_mask(a, water_threshold(a))
    assert (m[0:10] == 255).all()
    assert set(np.unique(m[10:])) <= {0, 1}


def test_small_sample_uses_default_threshold():
    tiny = np.array([[-10.0, -12.0], [np.nan, -11.0]], np.float32)
    assert water_threshold(tiny) == -20.0  # WATER_THR_DEFAULT, below MIN_WATER_SAMPLE
