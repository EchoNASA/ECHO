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


def test_six_date_two_date_dip_is_pulse():
    hh = [-10, -10, -22, -22, -10, -10]
    assert classify_series(hh, [-18.0] * 6, D[:6]) == ("pulse", D[2])


def test_seven_date_two_date_dip_is_pulse():
    hh = [-10, -10, -10, -22, -22, -10, -10]
    assert classify_series(hh, [-18.0] * 7, D[:7]) == ("pulse", D[3])


def test_move_limits_reports_impossible_cycle_for_short_series():
    from orion.nisar.moves import move_limits

    assert any("cycle" in r for r in move_limits(6))
    assert not any("cycle" in r for r in move_limits(12))
    assert move_limits(12) == []


def test_event_date_is_correct_across_new_year():
    dates = ["2025-11-10", "2025-11-22", "2025-12-04", "2025-12-16", "2025-12-28",
             "2026-01-09", "2026-01-21", "2026-02-02", "2026-02-14", "2026-02-26"]
    hh = [-8] * 5 + [-20] * 5
    assert classify_series(hh, [-16] * 5 + [-26] * 5, dates) == ("step", "2026-01-09")
    hh = [-10, -10, -10, -10, -10, -10, -22, -10, -10, -10]
    assert classify_series(hh, [-18.0] * 10, dates) == ("pulse", "2026-01-21")


def test_row_blocked_classification_matches_unblocked(monkeypatch):
    import orion.nisar.moves as moves_mod

    rng = np.random.default_rng(7)
    T, H, W = 12, 11, 5
    hh = rng.normal(-12, 4, (T, H, W)).astype(np.float32)
    hv = rng.normal(-20, 4, (T, H, W)).astype(np.float32)
    hh[3:6, 2:5, 1] -= 12          # some pulses
    hh[6:, 6:9, 2] -= 10           # some steps
    hh[:, 10, 4] = np.nan          # nodata pixel
    hh[2, 0, 0] = np.nan
    monkeypatch.setattr(moves_mod, "BLOCK_PX", 10_000)
    codes_full, when_full = classify(hh, hv, D)
    monkeypatch.setattr(moves_mod, "BLOCK_PX", 3)
    codes_blk, when_blk = classify(hh, hv, D)
    np.testing.assert_array_equal(codes_full, codes_blk)
    np.testing.assert_array_equal(when_full, when_blk)
    assert len(set(codes_full.ravel().tolist())) > 2
