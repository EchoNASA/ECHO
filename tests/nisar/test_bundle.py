import json
import pytest

from orion.nisar.bundle import Bundle, compute_dataset_version, compute_file_sha256
from orion.nisar.contracts import InvalidBundle


@pytest.fixture
def minimal_valid_bundle(tmp_path):
    bundle_dir = tmp_path / "test_bundle"
    bundle_dir.mkdir()

    # Create dummy asset file
    aoi_dir = bundle_dir / "aois" / "test_aoi" / "stack"
    aoi_dir.mkdir(parents=True)
    tif_path = aoi_dir / "2026-09-28.tif"
    tif_path.write_bytes(b"dummy_geotiff_data")
    tif_sha = compute_file_sha256(tif_path)

    # Create provenance.json
    prov_path = bundle_dir / "provenance.json"
    prov_data = {
        "synthetic": True,
        "generator": "test_generator",
        "version": "1.0",
        "limitations": ["unit test fixture"],
    }
    prov_path.write_text(json.dumps(prov_data))
    prov_sha = compute_file_sha256(prov_path)

    # Create bundle.json
    manifest = {
        "schema_version": 1,
        "dataset_id": "test-dataset",
        "mode": "demo",
        "synthetic": True,
        "title": "Test Title",
        "disclosure": "Test Disclosure",
        "provenance_path": "provenance.json",
        "mission_gaps": [["2026-07-27", "2026-08-10", "Outage"]],
        "files": {
            "provenance.json": {"sha256": prov_sha, "bytes": len(prov_path.read_bytes())},
            "aois/test_aoi/stack/2026-09-28.tif": {"sha256": tif_sha, "bytes": len(tif_path.read_bytes())},
        },
        "aois": [
            {
                "name": "test_aoi",
                "bbox": [83.8, 26.8, 84.6, 27.6],
                "track": "149D_075",
                "story": "Test Story",
                "stretch": False,
                "dates": ["2026-09-28"],
                "has_summary": False,
                "availability": {
                    "status": "ready",
                    "raw_dates": ["2026-09-28"],
                    "analysis_dates": ["2026-09-28"],
                    "comparison_groups": [],
                    "layers": {
                        "hh": {"per_date": True, "dates": ["2026-09-28"], "reason": None},
                        "hv": {"per_date": True, "dates": ["2026-09-28"], "reason": None},
                    },
                    "summary_available": False,
                    "events_available": False,
                    "limitations": [],
                },
                "assets": [
                    {
                        "layer": "hh",
                        "date": "2026-09-28",
                        "path": "aois/test_aoi/stack/2026-09-28.tif",
                        "band": 1,
                        "kind": "gray",
                        "encoding": "gamma0_db_float32",
                        "nodata": None,
                        "nodata_is_nan": True,
                    },
                    {
                        "layer": "hv",
                        "date": "2026-09-28",
                        "path": "aois/test_aoi/stack/2026-09-28.tif",
                        "band": 2,
                        "kind": "gray",
                        "encoding": "gamma0_db_float32",
                        "nodata": None,
                        "nodata_is_nan": True,
                    },
                ],
            }
        ],
    }
    (bundle_dir / "bundle.json").write_text(json.dumps(manifest))
    return bundle_dir, manifest


def test_bundle_load_success(minimal_valid_bundle):
    bundle_dir, manifest = minimal_valid_bundle
    bundle = Bundle.load(bundle_dir)

    assert bundle.metadata.dataset_id == "test-dataset"
    assert bundle.metadata.mode == "demo"
    assert bundle.metadata.synthetic is True
    assert bundle.metadata.dataset_version == compute_dataset_version(manifest)

    # Check AOI records
    assert len(bundle.aoi_records) == 1
    assert bundle.aoi_records[0]["name"] == "test_aoi"
    # Ensure raw assets array is stripped from public record
    assert "assets" not in bundle.aoi_records[0]

    # Check availability
    avail = bundle.availability_map["test_aoi"]
    assert avail["status"] == "ready"
    assert avail["dataset_version"] == bundle.metadata.dataset_version

    # Check registered assets
    hh_asset = bundle.assets[("test_aoi", "hh", "2026-09-28")]
    assert hh_asset.band == 1
    assert hh_asset.path.name == "2026-09-28.tif"
    hv_asset = bundle.assets[("test_aoi", "hv", "2026-09-28")]
    assert hv_asset.band == 2


def test_bundle_rejects_missing_directory(tmp_path):
    with pytest.raises(InvalidBundle, match="does not exist"):
        Bundle.load(tmp_path / "nonexistent")


def test_bundle_rejects_missing_manifest(tmp_path):
    d = tmp_path / "empty"
    d.mkdir()
    with pytest.raises(InvalidBundle, match="Missing bundle.json"):
        Bundle.load(d)


def test_bundle_rejects_path_traversal(minimal_valid_bundle):
    bundle_dir, manifest = minimal_valid_bundle
    manifest["provenance_path"] = "../secret.json"
    (bundle_dir / "bundle.json").write_text(json.dumps(manifest))

    with pytest.raises(InvalidBundle, match="Parent directory traversal"):
        Bundle.load(bundle_dir)


def test_bundle_rejects_checksum_mismatch(minimal_valid_bundle):
    bundle_dir, manifest = minimal_valid_bundle
    manifest["files"]["provenance.json"]["sha256"] = "0000000000000000000000000000000000000000000000000000000000000000"
    (bundle_dir / "bundle.json").write_text(json.dumps(manifest))

    with pytest.raises(InvalidBundle, match="Checksum mismatch"):
        Bundle.load(bundle_dir)


def test_bundle_rejects_mode_conflict(minimal_valid_bundle):
    bundle_dir, manifest = minimal_valid_bundle
    manifest["synthetic"] = False  # mode=demo requires synthetic=True
    (bundle_dir / "bundle.json").write_text(json.dumps(manifest))

    with pytest.raises(InvalidBundle, match="Mode 'demo' requires synthetic: true"):
        Bundle.load(bundle_dir)


def _write_json(bundle_dir, manifest, rel, payload, register=True):
    p = bundle_dir / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload))
    if register:
        manifest["files"][rel] = {"sha256": compute_file_sha256(p), "bytes": p.stat().st_size}


def test_bundle_rejects_unregistered_summary_events_and_assets(minimal_valid_bundle):
    bundle_dir, manifest = minimal_valid_bundle
    aoi = manifest["aois"][0]
    _write_json(bundle_dir, manifest, "aois/test_aoi/products/summary.json", {"aoi": "test_aoi"}, register=False)
    aoi["summary_path"] = "aois/test_aoi/products/summary.json"
    (bundle_dir / "bundle.json").write_text(json.dumps(manifest))
    with pytest.raises(InvalidBundle, match="not registered"):
        Bundle.load(bundle_dir)
    with pytest.raises(InvalidBundle, match="not registered"):
        Bundle.load(bundle_dir, verify_checksums=False)

    _write_json(bundle_dir, manifest, "aois/test_aoi/products/summary.json", {"aoi": "test_aoi"})
    _write_json(bundle_dir, manifest, "aois/test_aoi/products/events.geojson",
                {"type": "FeatureCollection", "features": []}, register=False)
    aoi["events_path"] = "aois/test_aoi/products/events.geojson"
    (bundle_dir / "bundle.json").write_text(json.dumps(manifest))
    with pytest.raises(InvalidBundle, match="not registered"):
        Bundle.load(bundle_dir)

    _write_json(bundle_dir, manifest, "aois/test_aoi/products/events.geojson",
                {"type": "FeatureCollection", "features": []})
    (bundle_dir / "bundle.json").write_text(json.dumps(manifest))
    assert Bundle.load(bundle_dir).summaries["test_aoi"] == {"aoi": "test_aoi"}

    del manifest["files"]["aois/test_aoi/stack/2026-09-28.tif"]
    (bundle_dir / "bundle.json").write_text(json.dumps(manifest))
    with pytest.raises(InvalidBundle, match="not registered"):
        Bundle.load(bundle_dir)


def test_bundle_rejects_registered_file_without_checksum(minimal_valid_bundle):
    bundle_dir, manifest = minimal_valid_bundle
    manifest["files"]["provenance.json"].pop("sha256")
    (bundle_dir / "bundle.json").write_text(json.dumps(manifest))
    with pytest.raises(InvalidBundle, match="sha256"):
        Bundle.load(bundle_dir, verify_checksums=False)


@pytest.mark.parametrize("flag,field", [("summary_available", "summary_path"),
                                        ("events_available", "events_path")])
def test_bundle_rejects_advertised_but_missing_summary_or_events(minimal_valid_bundle, flag, field):
    bundle_dir, manifest = minimal_valid_bundle
    manifest["aois"][0]["availability"][flag] = True
    (bundle_dir / "bundle.json").write_text(json.dumps(manifest))
    with pytest.raises(InvalidBundle, match=flag):
        Bundle.load(bundle_dir)
    manifest["aois"][0][field] = "aois/test_aoi/products/missing.json"
    manifest["files"]["aois/test_aoi/products/missing.json"] = {"sha256": "0" * 64}
    (bundle_dir / "bundle.json").write_text(json.dumps(manifest))
    with pytest.raises(InvalidBundle, match="missing"):
        Bundle.load(bundle_dir)


def _tiny_gandak_root(tmp_path, dates):
    import numpy as np
    import rasterio
    from rasterio.transform import Affine

    stack_dir = tmp_path / "nisar" / "nepal_gandak" / "stack"
    stack_dir.mkdir(parents=True)
    for i, d in enumerate(dates):
        hh = np.full((30, 30), -8.0, np.float32)
        hh[:, :3] = -25.0
        if d == "2026-09-28":
            hh[10:20, 10:20] = -24.0
        stack = np.stack([hh, np.full((30, 30), -18.0, np.float32)])
        with rasterio.open(stack_dir / f"149D_075_{d.replace('-', '')}.tif", "w", driver="GTiff",
                           dtype="float32", count=2, height=30, width=30, crs="EPSG:32644",
                           transform=Affine(20, 0, 300000.0, 0, -20, 3010000.0), nodata=float("nan")) as dst:
            dst.write(stack)
    return tmp_path / "nisar"


def test_real_bundle_packs_only_the_configured_cohort(tmp_path):
    from orion.nisar.build import build
    from orion.nisar.config import aoi
    from scripts.nisar_make_real_bundle import make_real_bundle

    cohort = aoi("nepal_gandak")["analysis_dates"]
    data = _tiny_gandak_root(tmp_path, cohort + ["2026-10-22"])  # 10-22 is config 4005: raw only
    build("nepal_gandak", data_root=data)  # no selected_dates: defaults to the configured cohort
    bundle = Bundle.load(make_real_bundle(tmp_path, data))
    avail = bundle.availability_map["nepal_gandak"]
    assert avail["analysis_dates"] == cohort
    assert avail["layers"]["fv"]["per_date"] is True
    assert (avail["layers"]["change"]["date_a"], avail["layers"]["change"]["date_b"]) == tuple(cohort[-2:])
    assert bundle.summaries["nepal_gandak"]["provenance"]["selected_dates"] == cohort


def test_real_bundle_refuses_products_built_from_another_cohort(tmp_path):
    from orion.nisar.build import build
    from orion.nisar.config import aoi
    from scripts.nisar_make_real_bundle import make_real_bundle

    cohort = aoi("nepal_gandak")["analysis_dates"]
    data = _tiny_gandak_root(tmp_path, cohort)
    build("nepal_gandak", data_root=data, selected_dates=cohort[:-1])
    with pytest.raises(ValueError, match="analysis cohort"):
        make_real_bundle(tmp_path, data)


def test_served_extras_registered_but_never_hidden_files_or_granules(tmp_path):
    """3D tiles, check points and comparisons must be registered (the R2 loader downloads only registered files);
    a saved Earthdata login cookie, *.h5 granules and _tmp leftovers must never be."""
    from scripts.nisar_make_real_bundle import served_extras
    aoi = tmp_path / "x_aoi"
    for rel in ("terrain/terrain.json", "terrain/tiles/9/1/2.png", "products/checkpoints.json",
                "products/checkpoints/x-cp1_s2_after.png", "products/fire_compare/agreement.png",
                "products/cband_compare.json", "context/worldcover.tif",
                ".urs_cookies", "context/.urs_cookies", "context/_tmp.h5", "products/water3d/_tmp/a.bin",
                "products/summary.json"):
        (aoi / rel).parent.mkdir(parents=True, exist_ok=True)
        (aoi / rel).write_bytes(b"x")
    got = served_extras(aoi, tmp_path)
    assert got == {f"x_aoi/{r}" for r in ("terrain/terrain.json", "terrain/tiles/9/1/2.png", "products/checkpoints.json",
                                          "products/checkpoints/x-cp1_s2_after.png", "products/fire_compare/agreement.png",
                                          "products/cband_compare.json", "context/worldcover.tif")}
