# Generated with AI assistance (Claude Code) — reviewed by lane E (orchestrator)
import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.transform import Affine

from orion.nisar.area_synthesis import category_of, sample_regions, synthesize
from orion.nisar.region_story import sample_region


def _story(pulse=None, lasting=None, consistency="neutral", onset=("2026-09-16", "2026-09-28")):
    return {"water_pulse": pulse, "lasting": lasting, "consistency": consistency,
            "onset": {"date_a": onset[0], "date_b": onset[1], "d_hh": -5.0, "d_hv": -4.0}, "landcover": {"Cropland": 0.8}}


FLOOD = {"date": "2026-09-28", "peak": 0.4, "before": 0.0, "drained_by": "2026-10-10"}


def test_category_of():
    assert category_of(_story(pulse=FLOOD)) == "flood_pulse"
    assert category_of(_story(pulse={**FLOOD, "drained_by": None})) == "lasting_water"
    assert category_of(_story(lasting=False)) == "temporary"
    assert category_of(_story(lasting=True)) == "lasting"
    assert category_of(_story()) == "recent"


def _item(idx, area, bbox, story, driver="crop growth"):
    return {"idx": idx, "area_km2": area, "bbox": bbox, "driver": driver, "story": story}


def test_synthesize_aggregates_and_clusters_neighbours():
    items = [
        _item(0, 10.0, [84.00, 27.00, 84.05, 27.05], _story(pulse=FLOOD, consistency="questions")),
        _item(1, 6.0, [84.055, 27.00, 84.10, 27.05], _story(pulse=FLOOD, consistency="questions")),  # touches 0
        _item(2, 3.0, [85.00, 28.00, 85.01, 28.01], _story(pulse=FLOOD, consistency="supports"), "flooding"),  # far
        _item(3, 2.0, [84.00, 27.00, 84.05, 27.05], _story(lasting=True, onset=("2026-07-06", "2026-08-23"))),
    ]
    out = synthesize(items, gap_km=1.0)
    assert out["n_regions"] == 4 and abs(out["area_km2"] - 21.0) < 1e-9
    by = {r["key"]: r for r in out["by_inference"]}
    assert by["flood_pulse"]["n"] == 3 and abs(by["flood_pulse"]["area_km2"] - 19.0) < 1e-9
    assert by["lasting"]["n"] == 1
    assert out["label_check"]["questions"]["n"] == 2 and out["label_check"]["supports"]["n"] == 1
    assert out["by_onset"][0] == {"date_a": "2026-09-16", "date_b": "2026-09-28", "n": 3, "area_km2": 19.0}
    top = out["clusters"][0]
    assert top["category"] == "flood_pulse" and top["n"] == 2 and abs(top["area_km2"] - 16.0) < 1e-9
    assert top["region_idx"][0] == 0 and top["drivers"] == {"crop growth": 16.0}
    assert top["water_date"] == "2026-09-28" and top["drained_by"] == "2026-10-10"
    kinds = {s["kind"] for s in out["statements"]}
    assert {"measured", "hypothesis"} <= kinds
    assert any("2 neighbouring regions" in s["text"] for s in out["statements"] if s["kind"] == "hypothesis")


def test_synthesize_empty():
    out = synthesize([])
    assert out["n_regions"] == 0 and out["clusters"] == [] and out["statements"]


def _write(path, bands, nodata, dtype):
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.stack(bands).astype(dtype)
    with rasterio.open(path, "w", driver="GTiff", dtype=dtype, count=arr.shape[0], height=arr.shape[1],
                       width=arr.shape[2], crs="EPSG:32645", transform=Affine(20, 0, 500000.0, 0, -20, 3100000.0),
                       nodata=nodata) as dst:
        dst.write(arr)


def test_sample_regions_matches_single_region_sampler(tmp_path):
    hh = np.full((40, 40), -20.0); hh[:20, :20] = -10.0
    _write(tmp_path / "s.tif", [hh, hh - 8], float("nan"), "float32")
    w = np.zeros((40, 40)); w[:20, :10] = 1
    _write(tmp_path / "w.tif", [w], 255, "uint8")
    t = Transformer.from_crs("EPSG:32645", "EPSG:4326", always_xy=True)
    def poly(x0, y0, x1, y1):
        return {"type": "Polygon", "coordinates": [[t.transform(x, y) for x, y in
                                                    [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]]]}
    geoms = [poly(500000, 3100000, 500400, 3099600), poly(500400, 3099600, 500800, 3099200)]
    stack, water = {"2026-07-06": tmp_path / "s.tif"}, {"2026-07-06": tmp_path / "w.tif"}
    many = sample_regions(geoms, stack, water, None)
    for g, got in zip(geoms, many):
        one = sample_region(g, stack, water, None)
        assert abs(got["hh"][0] - one["hh"][0]) < 0.1 and abs(got["water"][0] - one["water"][0]) < 0.05
    assert abs(many[0]["water"][0] - 0.5) < 0.05 and abs(many[1]["hh"][0] - -20.0) < 0.1
