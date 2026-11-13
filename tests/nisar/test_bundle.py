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
