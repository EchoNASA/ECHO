# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
from orion.nisar.moves import MOVES, classify_series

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
