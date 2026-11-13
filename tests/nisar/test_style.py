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
