import json
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from orion.nisar.bundle import Bundle, compute_file_sha256
from orion.nisar.contracts import (
    DatasetProvider,
    InvalidBundle,
    PointOutsideCoverage,
    UnavailableProduct,
    UnknownAoi,
)
from orion.nisar.providers import DemoProvider, RealProvider


@pytest.fixture
def sample_demo_bundle(tmp_path):
    root = tmp_path / "sample_demo"
    root.mkdir()

    # Create real GeoTIFF with 2 bands (HH and HV)
    aoi_stack = root / "aois" / "sample_aoi" / "stack"
    aoi_stack.mkdir(parents=True)
    tif_path = aoi_stack / "2026-09-28.tif"

    transform = from_origin(84.0, 27.5, 0.001, 0.001)
    with rasterio.open(
        tif_path,
        "w",
        driver="GTiff",
        height=10,
        width=10,
        count=2,
        dtype=np.float32,
        crs="EPSG:4326",
        transform=transform,
        nodata=-9999.0,
    ) as dst:
        hh = np.full((10, 10), -12.5, dtype=np.float32)
        hv = np.full((10, 10), -21.0, dtype=np.float32)
        dst.write(hh, 1)
        dst.write(hv, 2)

    tif_sha = compute_file_sha256(tif_path)

    # Provenance
    prov_path = root / "provenance.json"
    prov_data = {"synthetic": True, "generator": "demo", "version": "1.0", "limitations": []}
    prov_path.write_text(json.dumps(prov_data))
    prov_sha = compute_file_sha256(prov_path)

    manifest = {
        "schema_version": 1,
        "dataset_id": "sample-demo-v1",
        "mode": "demo",
        "synthetic": True,
        "title": "Demo Title",
        "disclosure": "Demo Disclosure",
        "provenance_path": "provenance.json",
        "mission_gaps": [["2026-07-27", "2026-08-10", "Outage"]],
        "files": {
            "provenance.json": {"sha256": prov_sha, "bytes": len(prov_path.read_bytes())},
            "aois/sample_aoi/stack/2026-09-28.tif": {"sha256": tif_sha, "bytes": len(tif_path.read_bytes())},
        },
        "aois": [
            {
                "name": "sample_aoi",
                "bbox": [84.0, 27.49, 84.01, 27.5],
                "track": "149D_075",
                "story": "Demo Story",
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
                        "path": "aois/sample_aoi/stack/2026-09-28.tif",
                        "band": 1,
                        "kind": "gray",
                        "encoding": "gamma0_db_float32",
                    },
                    {
                        "layer": "hv",
                        "date": "2026-09-28",
                        "path": "aois/sample_aoi/stack/2026-09-28.tif",
                        "band": 2,
                        "kind": "gray",
                        "encoding": "gamma0_db_float32",
                    },
                ],
            }
        ],
    }
    (root / "bundle.json").write_text(json.dumps(manifest))
    return root


def test_demo_provider_protocol_compliance(sample_demo_bundle):
    bundle = Bundle.load(sample_demo_bundle)
    provider = DemoProvider(bundle)

    assert isinstance(provider, DatasetProvider)
    ds = provider.dataset()
    assert ds["mode"] == "demo"
    assert ds["synthetic"] is True

    aois = provider.aois()
    assert len(aois) == 1
    assert aois[0]["name"] == "sample_aoi"

    avail = provider.availability("sample_aoi")
    assert avail["status"] == "ready"


def test_demo_provider_rejects_real_mode(sample_demo_bundle):
    bundle = Bundle.load(sample_demo_bundle)
    # Manually tamper bundle metadata to simulate real mode
    bundle.metadata = bundle.metadata.__class__(
        schema_version=1,
        dataset_id="x",
        dataset_version="y",
        mode="real",
        synthetic=False,
        title="t",
        disclosure="d",
    )
    with pytest.raises(InvalidBundle, match="DemoProvider requires bundle with mode='demo'"):
        DemoProvider(bundle)


def test_real_provider_rejects_demo_mode(sample_demo_bundle):
    bundle = Bundle.load(sample_demo_bundle)
    with pytest.raises(InvalidBundle, match="RealProvider requires bundle with mode='real'"):
        RealProvider(bundle)


def test_provider_raster_resolution(sample_demo_bundle):
    provider = DemoProvider.from_root(sample_demo_bundle)

    asset_hh = provider.raster("sample_aoi", "hh", "2026-09-28")
    assert asset_hh.band == 1
    asset_hv = provider.raster("sample_aoi", "hv", "2026-09-28")
    assert asset_hv.band == 2

    with pytest.raises(UnknownAoi):
        provider.raster("nonexistent_aoi", "hh", "2026-09-28")

    with pytest.raises(UnavailableProduct):
        provider.raster("sample_aoi", "water", "2026-09-28")


def test_provider_series_sampling(sample_demo_bundle):
    provider = DemoProvider.from_root(sample_demo_bundle)

    # Point inside raster (origin is 84.0, 27.5; raster extends to 84.01, 27.49)
    res = provider.series("sample_aoi", lon=84.005, lat=27.495)
    assert res["dates"] == ["2026-09-28"]
    assert res["hh"] == [-12.5]
    assert res["hv"] == [-21.0]

    # Point completely outside raster
    with pytest.raises(PointOutsideCoverage):
        provider.series("sample_aoi", lon=90.0, lat=10.0)


def _rewrite_manifest(root, mutate):
    manifest = json.loads((root / "bundle.json").read_text())
    mutate(manifest)
    (root / "bundle.json").write_text(json.dumps(manifest))


def test_series_hv_is_none_when_hv_asset_missing(sample_demo_bundle):
    _rewrite_manifest(sample_demo_bundle, lambda m: m["aois"][0].__setitem__(
        "assets", [a for a in m["aois"][0]["assets"] if a["layer"] != "hv"]))
    res = DemoProvider.from_root(sample_demo_bundle).series("sample_aoi", lon=84.005, lat=27.495)
    assert res["hh"] == [-12.5] and res["hv"] == [None]  # never HH values relabelled as "hv"


def test_series_reads_hv_from_its_own_file(sample_demo_bundle):
    hv_path = sample_demo_bundle / "aois" / "sample_aoi" / "stack" / "hv_2026-09-28.tif"
    with rasterio.open(hv_path, "w", driver="GTiff", height=10, width=10, count=1, dtype=np.float32,
                       crs="EPSG:4326", transform=from_origin(84.0, 27.5, 0.001, 0.001)) as dst:
        dst.write(np.full((10, 10), -27.25, np.float32), 1)
    rel = "aois/sample_aoi/stack/hv_2026-09-28.tif"

    def mutate(m):
        m["files"][rel] = {"sha256": compute_file_sha256(hv_path)}
        for a in m["aois"][0]["assets"]:
            if a["layer"] == "hv":
                a["path"], a["band"] = rel, 1
    _rewrite_manifest(sample_demo_bundle, mutate)
    res = DemoProvider.from_root(sample_demo_bundle).series("sample_aoi", lon=84.005, lat=27.495)
    assert res["hh"] == [-12.5] and res["hv"] == [-27.25]
