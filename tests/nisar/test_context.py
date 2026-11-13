# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Pure tiling-math tests for context.py (no network): ESA WorldCover 3x3-degree tile selection/naming,
including the negative lon/lat (W/S) case other AOIs in config.py use."""
from orion.nisar.context import _tile_name, _tiles_for_bbox


def test_tiles_for_nepal_gandak_bbox():
    tiles = _tiles_for_bbox((83.80, 26.85, 84.60, 27.60))
    assert sorted(_tile_name(la, lo) for la, lo in tiles) == ["N24E081", "N24E084", "N27E081", "N27E084"]


def test_tiles_for_negative_lon_lat_bbox():
    tiles = _tiles_for_bbox((-120.00, 35.85, -119.30, 36.35))
    assert sorted(_tile_name(la, lo) for la, lo in tiles) == ["N33W120", "N36W120"]
