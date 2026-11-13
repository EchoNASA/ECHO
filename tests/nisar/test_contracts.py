from pathlib import Path
import pytest

from orion.nisar.contracts import (
    DatasetMetadata,
    DatasetProvider,
    InvalidBundle,
    PointOutsideCoverage,
    ProviderError,
    RasterAsset,
    UnavailableProduct,
    UnknownAoi,
)


def test_raster_asset_immutability():
    asset = RasterAsset(
        path=Path("/tmp/test.tif"),
        band=1,
        kind="gray",
        encoding="gamma0_db_float32",
        nodata=-9999.0,
    )
    assert asset.band == 1
    assert asset.kind == "gray"
    assert asset.encoding == "gamma0_db_float32"
    with pytest.raises(Exception):
        asset.band = 2  # Frozen


def test_dataset_metadata_dict():
    meta = DatasetMetadata(
        schema_version=1,
        dataset_id="echo-demo-v1",
        dataset_version="abc123hash",
        mode="demo",
        synthetic=True,
        title="Synthetic Demo",
        disclosure="Not real NASA data",
        provenance_url=None,
    )
    d = meta.to_dict()
    assert d["schema_version"] == 1
    assert d["mode"] == "demo"
    assert d["synthetic"] is True
    assert d["dataset_version"] == "abc123hash"


def test_exception_hierarchy():
    assert issubclass(UnknownAoi, ProviderError)
    assert issubclass(UnavailableProduct, ProviderError)
    assert issubclass(PointOutsideCoverage, ProviderError)
    assert issubclass(InvalidBundle, ProviderError)

    with pytest.raises(ProviderError):
        raise UnknownAoi("test_aoi")


def test_protocol_implementation_typecheck():
    class DummyProvider:
        def dataset(self):
            return {}

        def aois(self):
            return []

        def legends(self):
            return {}

        def mission_gaps(self):
            return []

        def availability(self, aoi: str):
            return {}

        def summary(self, aoi: str):
            return {}

        def events(self, aoi: str):
            return {}

        def series(self, aoi: str, lon: float, lat: float):
            return {}

        def raster(self, aoi: str, layer: str, date: str | None = None):
            return RasterAsset(Path("x"), 1, "gray", "gamma0_db_float32")

    provider = DummyProvider()
    assert isinstance(provider, DatasetProvider)
