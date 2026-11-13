# Generated with AI assistance (Codex) — reviewed by Person B
"""Dataset provider implementations for NISAR.

Provides:
- BundleProvider: Shared base implementing DatasetProvider over a validated in-memory Bundle.
- DemoProvider: Strict provider enforcing mode='demo' and synthetic=True.
- RealProvider: Strict provider enforcing mode='real' and synthetic=False.
"""
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pyproj
import rasterio

from orion.nisar.bundle import Bundle
from orion.nisar.contracts import (
    DatasetProvider,
    InvalidBundle,
    PointOutsideCoverage,
    RasterAsset,
    UnavailableProduct,
    UnknownAoi,
)
from orion.nisar.style import LEGENDS


class BundleProvider:
    """Base provider that serves data from a validated in-memory Bundle."""

    def __init__(self, bundle: Bundle):
        self.bundle = bundle
        self._aoi_names = {rec["name"] for rec in self.bundle.aoi_records}

    @classmethod
    def from_root(cls, root: Path | str, verify_checksums: bool = True) -> "BundleProvider":
        bundle = Bundle.load(root, verify_checksums=verify_checksums)
        return cls(bundle)

    def dataset(self) -> Dict[str, Any]:
        return self.bundle.metadata.to_dict()

    def aois(self) -> List[Dict[str, Any]]:
        return list(self.bundle.aoi_records)

    def legends(self) -> Dict[str, Any]:
        return dict(LEGENDS)

    def mission_gaps(self) -> List[List[str]]:
        return list(self.bundle.manifest.get("mission_gaps", []))

    def availability(self, aoi: str) -> Dict[str, Any]:
        if aoi not in self._aoi_names:
            raise UnknownAoi(f"Unknown AOI: {aoi}")
        return dict(self.bundle.availability_map[aoi])

    def summary(self, aoi: str) -> Dict[str, Any]:
        if aoi not in self._aoi_names:
            raise UnknownAoi(f"Unknown AOI: {aoi}")
        if aoi not in self.bundle.summaries:
            raise UnavailableProduct(f"Summary for AOI '{aoi}' has not been built")
        return dict(self.bundle.summaries[aoi])

    def events(self, aoi: str) -> Dict[str, Any]:
        if aoi not in self._aoi_names:
            raise UnknownAoi(f"Unknown AOI: {aoi}")
        if aoi not in self.bundle.events_geojson:
            raise UnavailableProduct(f"Events for AOI '{aoi}' have not been built")
        return dict(self.bundle.events_geojson[aoi])

    def raster(self, aoi: str, layer: str, date: Optional[str] = None) -> RasterAsset:
        if aoi not in self._aoi_names:
            raise UnknownAoi(f"Unknown AOI: {aoi}")
        effective_date = None if layer in ("change", "moves") else date
        key = (aoi, layer, effective_date)
        if key not in self.bundle.assets:
            raise UnavailableProduct(f"Layer '{layer}' (date={date}) unavailable for AOI '{aoi}'")
        return self.bundle.assets[key]

    def series(self, aoi: str, lon: float, lat: float) -> Dict[str, Any]:
        if aoi not in self._aoi_names:
            raise UnknownAoi(f"Unknown AOI: {aoi}")

        aoi_rec = next(r for r in self.bundle.aoi_records if r["name"] == aoi)
        dates = sorted(aoi_rec.get("dates", []))
        if not dates:
            raise UnavailableProduct(f"AOI '{aoi}' has no ingested dates")

        out_hh: List[Optional[float]] = []
        out_hv: List[Optional[float]] = []
        found_any = False

        for d in dates:
            hh_key = (aoi, "hh", d)
            hv_key = (aoi, "hv", d)
            if hh_key not in self.bundle.assets:
                out_hh.append(None)
                out_hv.append(None)
                continue

            hh_asset = self.bundle.assets[hh_key]
            hv_asset = self.bundle.assets.get(hv_key, hh_asset)

            with rasterio.open(hh_asset.path) as r:
                tr = pyproj.Transformer.from_crs("EPSG:4326", r.crs, always_xy=True)
                x, y = tr.transform(lon, lat)
                row, col = r.index(x, y)
                if not (0 <= row < r.height and 0 <= col < r.width):
                    out_hh.append(None)
                    out_hv.append(None)
                    continue

                found_any = True
                hh_val = float(r.read(hh_asset.band, window=((row, row + 1), (col, col + 1)))[0, 0])
                hv_val = float(r.read(hv_asset.band, window=((row, row + 1), (col, col + 1)))[0, 0])

                out_hh.append(None if not np.isfinite(hh_val) else round(hh_val, 2))
                out_hv.append(None if not np.isfinite(hv_val) else round(hv_val, 2))

        if not found_any:
            raise PointOutsideCoverage(f"Coordinates ({lon}, {lat}) are outside coverage for '{aoi}'")

        return {"dates": dates, "hh": out_hh, "hv": out_hv}


class DemoProvider(BundleProvider):
    """Provider enforcing that the underlying bundle is strictly synthetic demo data."""

    def __init__(self, bundle: Bundle):
        if bundle.metadata.mode != "demo" or not bundle.metadata.synthetic:
            raise InvalidBundle("DemoProvider requires bundle with mode='demo' and synthetic=True")
        super().__init__(bundle)


class RealProvider(BundleProvider):
    """Provider enforcing that the underlying bundle is real observation data."""

    def __init__(self, bundle: Bundle):
        if bundle.metadata.mode != "real" or bundle.metadata.synthetic:
            raise InvalidBundle("RealProvider requires bundle with mode='real' and synthetic=False")
        super().__init__(bundle)
