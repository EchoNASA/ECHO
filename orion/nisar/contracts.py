# Generated with AI assistance (Codex) — reviewed by Person B
"""Transport-neutral domain protocols, data transfer objects, and exceptions
for NISAR dataset providers.

Defines the contract between data providers (DemoProvider, RealProvider)
and consumer layers (FastAPI HTTP endpoints, CLI export tools).
This module contains zero FastAPI, network, or external processing dependencies.
"""
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable


# =============================================================================
# Provider Domain Exceptions
# =============================================================================

class ProviderError(Exception):
    """Base exception for all dataset provider failures."""
    pass


class UnknownAoi(ProviderError):
    """Raised when an requested AOI identifier is not recognized by the provider."""
    pass


class UnavailableProduct(ProviderError):
    """Raised when an AOI exists, but the requested product, layer, or date is not available."""
    pass


class PointOutsideCoverage(ProviderError):
    """Raised when queried geographic coordinates lie outside the raster coverage bounds."""
    pass


class InvalidBundle(ProviderError):
    """Raised when a bundle manifest or its referenced files fail structure, checksum, or integrity checks."""
    pass


# =============================================================================
# Domain Data Transfer Objects
# =============================================================================

@dataclass(frozen=True)
class RasterAsset:
    """Represents a validated, single-band accessible raster asset on disk."""
    path: Path
    band: int                  # 1-based raster band index (e.g. HH=1, HV=2)
    kind: str                  # "gray" (continuous backscatter dB) or "categorical" (class index)
    encoding: str              # "gamma0_db_float32" or "category_uint8"
    nodata: Optional[float | int] = None


@dataclass(frozen=True)
class DatasetMetadata:
    """Metadata describing the active dataset bundle and provenance."""
    schema_version: int
    dataset_id: str
    dataset_version: str       # SHA-256 hash of the canonical bundle manifest
    mode: str                  # "demo" or "real"
    synthetic: bool            # True if synthetic, False for real observations
    title: str
    disclosure: str
    provenance_url: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "dataset_id": self.dataset_id,
            "dataset_version": self.dataset_version,
            "mode": self.mode,
            "synthetic": self.synthetic,
            "title": self.title,
            "disclosure": self.disclosure,
            "provenance_url": self.provenance_url,
        }


# =============================================================================
# DatasetProvider Protocol
# =============================================================================

@runtime_checkable
class DatasetProvider(Protocol):
    """Abstract interface defining required provider behaviors."""

    def dataset(self) -> Dict[str, Any]:
        """Return dataset-level metadata and disclosures."""
        ...

    def aois(self) -> List[Dict[str, Any]]:
        """Return list of available AOI records: {name, bbox, track, story, stretch, dates, has_summary,
        checkpoints}. `checkpoints` is a list ([] when none) of flood check points from config.AOIS[name]
        ["checkpoints"]: {id, rank, name, country, bbox [lon0, lat0, lon1, lat1], point [lon, lat],
        status "candidate", source, evidence {nisar_dark_km2, nisar_drop_pct, s2_before {date, water_km2},
        s2_after {date, water_km2}, s2_after_clear_pct, note}, check {water_dates, change_pair, recovery_date,
        expect}} -- candidates to check, not verified findings."""
        ...

    def legends(self) -> Dict[str, Any]:
        """Return color maps, units, and stop values for visualization layers."""
        ...

    def mission_gaps(self) -> List[List[str]]:
        """Return known mission outage intervals [start_date, end_date, reason]."""
        ...

    def availability(self, aoi: str) -> Dict[str, Any]:
        """Return layer, cohort, and product availability for a specific AOI."""
        ...

    def summary(self, aoi: str) -> Dict[str, Any]:
        """Return the precomputed summary for an AOI; raises UnavailableProduct if not built."""
        ...

    def events(self, aoi: str) -> Dict[str, Any]:
        """Return GeoJSON FeatureCollection of change events; raises UnavailableProduct if unbuilt."""
        ...

    def series(self, aoi: str, lon: float, lat: float) -> Dict[str, Any]:
        """Return {'dates': [...], 'hh': [...], 'hv': [...]} sampled at (lon, lat).
        Raises PointOutsideCoverage if point is outside all raster extents.
        """
        ...

    def raster(self, aoi: str, layer: str, date: Optional[str] = None) -> RasterAsset:
        """Resolve a RasterAsset on disk for an AOI, layer, and optional date.
        Raises UnknownAoi or UnavailableProduct if not found.
        """
        ...
