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
from orion.nisar.config import checkpoints as aoi_checkpoints
from orion.nisar.contracts import (
    DatasetProvider,
    InvalidBundle,
    PointOutsideCoverage,
    RasterAsset,
    UnavailableProduct,
    UnknownAoi,
)
from orion.nisar.style import LEGENDS


_OUTSIDE = object()


def _sample_asset(asset: RasterAsset, lon: float, lat: float):
    """Value (dB rounded to 0.01, or None for nodata) of `asset` at lon/lat, read from that asset's own file and
    band; _OUTSIDE if the point falls off that raster."""
    with rasterio.open(asset.path) as r:
        tr = pyproj.Transformer.from_crs("EPSG:4326", r.crs, always_xy=True)
        x, y = tr.transform(lon, lat)
        row, col = r.index(x, y)
        if not (0 <= row < r.height and 0 <= col < r.width):
            return _OUTSIDE
        val = float(r.read(asset.band, window=((row, row + 1), (col, col + 1)))[0, 0])
    return round(val, 2) if np.isfinite(val) else None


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
        # Flood check points live in config.py (curated, not packed into bundles); merged by AOI name so both
        # demo and real bundles expose the same optional field ([] when none, e.g. the synthetic demo AOI).
        out = []
        for rec in self.bundle.aoi_records:
            rec = dict(rec)
            rec["checkpoints"] = aoi_checkpoints(rec["name"], getattr(self.bundle, "root", None))
            out.append(rec)
        return out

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

            hh_val = _sample_asset(self.bundle.assets[hh_key], lon, lat)
            if hh_val is _OUTSIDE:
                out_hh.append(None)
                out_hv.append(None)
                continue
            found_any = True
            out_hh.append(hh_val)
            # HV comes from the hv asset's own file/band; never fall back to HH values labelled as "hv".
            hv_asset = self.bundle.assets.get(hv_key)
            hv_val = _sample_asset(hv_asset, lon, lat) if hv_asset is not None else None
            out_hv.append(None if hv_val is _OUTSIDE else hv_val)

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
