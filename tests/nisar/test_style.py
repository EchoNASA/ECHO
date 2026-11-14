# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
import numpy as np

from orion.nisar.style import LAYERS, LEGENDS, render


def test_gray_endpoints():
    rgb, a = render("hh", np.array([[[-25.0, 0.0, -12.5]]], np.float32))
    assert rgb[0, 0].tolist() == [0, 255, 128]
    assert (a == 255).all()


def test_render_nodata_transparent():
    _, a = render("hh", np.array([[[np.nan, -10.0]]], np.float32))
    assert a.tolist() == [[0, 255]]
    _, a2 = render("water", np.array([[[255, 1, 0]]], np.uint8))
    assert a2.tolist() == [[0, 255, 0]]


def test_categorical_colour():
    rgb, _ = render("water", np.array([[[1]]], np.uint8))
    assert rgb[:, 0, 0].tolist() == [0x5E, 0x81, 0xAC]


def test_every_layer_has_legend():
    assert set(LAYERS) <= set(LEGENDS) and all(LEGENDS[k]["explain"] for k in LEGENDS)


def test_moves_categorical_has_five_colours():
    rgb, a = render("moves", np.array([[[0, 1, 2, 3, 4, 5]]], np.uint8))
    assert a.tolist() == [[0, 255, 255, 255, 255, 255]]


def test_gray_value_range_override():
    rgb, _ = render("hh", np.array([[[-10.0, -5.0, -7.5]]], np.float32), value_range=(-10.0, -5.0))
    assert rgb[0, 0].tolist() == [0, 255, 128]


def test_display_range_uses_robust_percentiles():
    from orion.nisar.style import display_range
    samples = np.concatenate([np.linspace(-15.0, -1.0, 1000), [np.nan, -60.0, 30.0]]).astype(np.float32)
    lo, hi = display_range("hh", samples)
    assert -15.0 <= lo < -14.0 and -2.0 < hi <= -1.0


def test_display_range_falls_back_when_degenerate():
    from orion.nisar.style import display_range
    assert display_range("hh", np.full(100, -10.0, np.float32)) == LAYERS["hh"]["range"]
    assert display_range("hv", np.array([], np.float32)) == LAYERS["hv"]["range"]
