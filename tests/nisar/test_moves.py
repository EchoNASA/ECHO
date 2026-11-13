# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
import numpy as np
import pytest

from orion.nisar.moves import MOVES, classify, classify_series

D = [f"2026-{m:02d}-{d:02d}" for m, d in
     [(6, 16), (6, 28), (7, 10), (7, 22), (8, 15), (8, 27), (9, 8), (9, 20), (10, 2), (10, 14), (10, 26), (11, 7)]]


def test_steady():
    assert classify_series([-10 + 0.3 * (i % 2) for i in range(12)], [-18.0] * 12, D)[0] == "steady"


def test_pulse_flood():
    hh = [-10, -10, -11, -22, -24, -23, -15, -11, -10, -10, -10, -10]
    assert classify_series(hh, [-18.0] * 12, D) == ("pulse", "2026-08-15")


def test_step_debris_or_clearing():
    hh = [-8] * 6 + [-20] * 6
    assert classify_series(hh, [-16] * 6 + [-26] * 6, D) == ("step", "2026-09-08")


def test_cycle_crop():
    hv = [-24, -23, -20, -17, -14, -13, -14, -18, -22, -24, -24, -24]
    assert classify_series([-10.0] * 12, hv, D)[0] == "cycle"


def test_short_series_is_nodata():
    assert classify_series([-10.0] * 5, [-18.0] * 5, D[:5]) == ("nodata", None)


def test_moves_tuple_has_nodata_first():
    assert MOVES[0] == "nodata"


def test_short_cube_returns_before_expensive_reductions(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("insufficient observations must return before reductions")

    monkeypatch.setattr(np, "nanpercentile", forbidden)
    monkeypatch.setattr("orion.nisar.moves._best_split", forbidden)
    codes, when = classify(np.zeros((3, 4, 5)), np.zeros((3, 4, 5)), D[:3])
    assert not codes.any()
    assert np.isnan(when).all()


def test_nodata_pixels_do_not_crash_other_pixels():
    hh = np.full((12, 1, 2), np.nan, np.float32)
    hv = hh.copy()
    hh[:, 0, 0], hv[:, 0, 0] = -10, -18
    codes, when = classify(hh, hv, D)
    np.testing.assert_array_equal(codes, [[1, 0]])
    assert np.isnan(when).all()


def test_percentiles_match_numpy_with_missing_values():
    from orion.nisar.moves import _percentile

    cube = np.random.default_rng(42).normal(size=(12, 3, 4)).astype(np.float32)
    cube[::2, 1, 2] = np.nan
    cube[:, 0, 0] = np.nan
    for q in (5, 50, 95):
        with np.errstate(invalid="ignore"):
            expected = np.nanpercentile(cube, q, axis=0)
        np.testing.assert_allclose(_percentile(cube, q), expected, rtol=1e-6, atol=1e-6, equal_nan=True)


def test_input_shapes_and_dates_are_checked():
    with pytest.raises(ValueError, match="shape|dates"):
        classify(np.zeros((6, 2, 2)), np.zeros((6, 2, 3)), D[:6])
