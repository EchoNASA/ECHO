# Generated with AI assistance (Codex) — reviewed by Person B
"""Consistency checks for the generated synthetic serving bundle."""
import json

import numpy as np
import rasterio

from orion.nisar.bundle import Bundle
from scripts.nisar_make_demo import make_demo


def test_seed_reproduces_manifest_summary_and_raster_arrays(tmp_path):
    first = make_demo(tmp_path / "first", seed=17)
    second = make_demo(tmp_path / "second", seed=17)

    m1 = json.loads((first / "bundle.json").read_text())
    m2 = json.loads((second / "bundle.json").read_text())
    for manifest in (m1, m2):
        for entry in manifest["files"].values():
            entry.pop("sha256")
            entry.pop("bytes")
    assert m1 == m2
    b1, b2 = Bundle.load(first), Bundle.load(second)
    assert b1.summaries == b2.summaries
    for date in b1.aoi_records[0]["dates"]:
        p1 = b1.assets[("demo_synthetic", "hh", date)].path
        p2 = b2.assets[("demo_synthetic", "hh", date)].path
        with rasterio.open(p1) as a, rasterio.open(p2) as b:
            np.testing.assert_array_equal(a.read(), b.read())


def test_demo_statistics_match_rasters_and_event_geometry(tmp_path):
    root = make_demo(tmp_path / "demo", seed=4)
    bundle = Bundle.load(root)
    aoi = bundle.aoi_records[0]
    summary = bundle.summaries[aoi["name"]]
    latest = aoi["dates"][-1]
    water = bundle.assets[(aoi["name"], "water", latest)]
    with rasterio.open(water.path) as src:
        categories = src.read(1)
        pixel_area = abs(src.transform.a * src.transform.e - src.transform.b * src.transform.d)
    expected_km2 = float(np.count_nonzero(categories == 1) * pixel_area / 1_000_000)
    assert summary["water_km2"][latest] == expected_km2
    change_asset = bundle.assets[(aoi["name"], "change", None)]
    with rasterio.open(change_asset.path) as src:
        change_codes = src.read(1)
        pixel_area = abs(src.transform.a * src.transform.e - src.transform.b * src.transform.d)
    latest_pair = summary["changes"][-1]
    assert latest_pair["date_a"] == aoi["dates"][-2]
    assert latest_pair["date_b"] == latest
    assert latest_pair["inc_km2"] == float(np.count_nonzero(change_codes == 1) * pixel_area / 1_000_000)
    assert latest_pair["dec_km2"] == float(np.count_nonzero(change_codes == 2) * pixel_area / 1_000_000)
    events = bundle.events_geojson[aoi["name"]]
    assert events["type"] == "FeatureCollection"
    assert events["features"]
    assert events["features"][0]["geometry"]["type"] in {"Polygon", "MultiPolygon"}
    assert events["features"][0]["properties"]["area_km2"] == expected_km2
    assert events["features"][0]["properties"]["date_b"] == latest
    assert summary["changes"][-1]["date_b"] == latest

    missing_visit_date = aoi["dates"][4]
    hh_path = bundle.assets[(aoi["name"], "hh", missing_visit_date)].path
    with rasterio.open(hh_path) as src:
        assert np.isnan(src.read(1)[40, 40])
        assert np.isfinite(src.read(1)[39, 40])
    assert summary["moves_pct"]["steady"] + summary["moves_pct"]["step"] == 100.0


def test_partial_demo_has_raw_bands_but_no_derived_files(tmp_path):
    root = make_demo(tmp_path / "partial", seed=4, partial=True)
    bundle = Bundle.load(root)
    aoi = bundle.aoi_records[0]
    assert aoi["has_summary"] is False
    assert bundle.availability_map[aoi["name"]]["summary_available"] is False
    assert bundle.availability_map[aoi["name"]]["events_available"] is False
    assert all((aoi["name"], band, aoi["dates"][0]) in bundle.assets for band in ("hh", "hv"))
    assert not bundle.summaries and not bundle.events_geojson


def test_demo_bbox_matches_raster_extent_and_center_has_data(tmp_path):
    from rasterio.warp import transform_bounds

    from orion.nisar.providers import DemoProvider

    root = make_demo(tmp_path / "demo", seed=4)
    provider = DemoProvider(Bundle.load(root))
    aoi = provider.aois()[0]
    assert aoi["name"] == "demo_synthetic" and "fictional" in aoi["story"].lower()
    assert aoi["checkpoints"] == []
    hh = provider.bundle.assets[(aoi["name"], "hh", aoi["dates"][0])]
    with rasterio.open(hh.path) as src:
        expected = transform_bounds(src.crs, "EPSG:4326", *src.bounds, densify_pts=21)
    assert aoi["bbox"] == [round(v, 6) for v in expected]
    lon0, lat0, lon1, lat1 = aoi["bbox"]
    # Points well inside the advertised bbox (not just one hand-picked spot) must be on-raster.
    for fx in (0.1, 0.5, 0.9):
        for fy in (0.1, 0.5, 0.9):
            series = provider.series(aoi["name"], lon0 + fx * (lon1 - lon0), lat0 + fy * (lat1 - lat0))
            assert any(v is not None for v in series["hh"])


def test_demo_event_and_layer_contract_matches_real_build(tmp_path):
    root = make_demo(tmp_path / "demo", seed=4)
    bundle = Bundle.load(root)
    name = bundle.aoi_records[0]["name"]
    props = bundle.events_geojson[name]["features"][0]["properties"]
    expl = props["explanation"]
    assert isinstance(expl["because"], list) and all(isinstance(b, str) for b in expl["because"])
    assert isinstance(expl["cant_tell"], list) and all(isinstance(c, str) for c in expl["cant_tell"])
    assert props["spans_gap"] is False
    lon0, lat0, lon1, lat1 = bundle.aoi_records[0]["bbox"]
    assert lon0 <= props["cx"] <= lon1 and lat0 <= props["cy"] <= lat1
    layers = bundle.availability_map[name]["layers"]
    assert layers["fv"]["per_date"] is True
    assert layers["change"]["date_a"] and layers["change"]["date_b"]
    assert all("spans_gap" in c for c in bundle.summaries[name]["changes"])
