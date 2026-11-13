# Generated with AI assistance (Codex) — reviewed by Person B
"""Shared bundle manifest validator and index loader for prepared NISAR datasets.

Loads and validates local dataset bundles (both synthetic demo and real bundles),
enforcing path containment, manifest schema, SHA-256 file checksums,
and coordinate/asset metadata.
"""
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from orion.nisar.contracts import DatasetMetadata, InvalidBundle, RasterAsset


def compute_dataset_version(manifest: Dict[str, Any]) -> str:
    """Compute canonical SHA-256 hash of the bundle manifest."""
    canonical = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def compute_file_sha256(path: Path) -> str:
    """Compute SHA-256 hash of a file on disk."""
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()


def _check_contained_path(root: Path, relative_str: str) -> Path:
    """Ensure a relative path stays strictly within the bundle root."""
    if not relative_str:
        raise InvalidBundle("Empty path encountered in manifest")
    p = Path(relative_str)
    if p.is_absolute():
        raise InvalidBundle(f"Absolute paths not permitted in bundle: {relative_str}")
    if ".." in p.parts:
        raise InvalidBundle(f"Parent directory traversal (..) forbidden: {relative_str}")
    resolved = (root / p).resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError:
        raise InvalidBundle(f"Path escapes bundle root boundary: {relative_str}")
    return resolved


class Bundle:
    """Represents an in-memory validated NISAR dataset bundle."""

    def __init__(
        self,
        root: Path,
        manifest: Dict[str, Any],
        provenance: Dict[str, Any],
        metadata: DatasetMetadata,
        aoi_records: List[Dict[str, Any]],
        availability_map: Dict[str, Dict[str, Any]],
        assets: Dict[Tuple[str, str, Optional[str]], RasterAsset],
        summaries: Dict[str, Dict[str, Any]],
        events_geojson: Dict[str, Dict[str, Any]],
    ):
        self.root = root
        self.manifest = manifest
        self.provenance = provenance
        self.metadata = metadata
        self.aoi_records = aoi_records
        self.availability_map = availability_map
        self.assets = assets
        self.summaries = summaries
        self.events_geojson = events_geojson

    @classmethod
    def load(cls, bundle_root: Path | str, verify_checksums: bool = True) -> "Bundle":
        """Load and thoroughly validate a dataset bundle from disk.

        Raises InvalidBundle if manifest is malformed, files are missing,
        or checksums do not match.
        """
        root = Path(bundle_root).resolve()
        if not root.exists() or not root.is_dir():
            raise InvalidBundle(f"Bundle directory does not exist: {root}")

        manifest_path = root / "bundle.json"
        if not manifest_path.exists():
            raise InvalidBundle(f"Missing bundle.json at {manifest_path}")

        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception as e:
            raise InvalidBundle(f"bundle.json is not valid JSON: {e}")

        # Check top-level required fields
        required_fields = [
            "schema_version", "dataset_id", "mode", "synthetic",
            "title", "disclosure", "provenance_path", "files", "aois"
        ]
        for f in required_fields:
            if f not in manifest:
                raise InvalidBundle(f"bundle.json missing required field: {f}")

        if manifest["schema_version"] != 1:
            raise InvalidBundle(f"Unsupported schema_version: {manifest['schema_version']} (expected 1)")

        mode = manifest["mode"]
        if mode not in ("demo", "real"):
            raise InvalidBundle(f"Invalid mode in bundle: {mode!r} (must be 'demo' or 'real')")

        synthetic = bool(manifest["synthetic"])
        if mode == "demo" and not synthetic:
            raise InvalidBundle("Mode 'demo' requires synthetic: true")
        if mode == "real" and synthetic:
            raise InvalidBundle("Mode 'real' requires synthetic: false")

        dataset_version = compute_dataset_version(manifest)

        # Load provenance
        provenance_path = _check_contained_path(root, manifest["provenance_path"])
        if not provenance_path.exists():
            raise InvalidBundle(f"Provenance file not found: {provenance_path}")
        try:
            provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
        except Exception as e:
            raise InvalidBundle(f"provenance.json is not valid JSON: {e}")

        # Validate file registry & checksums
        files_registry = manifest.get("files", {})
        if verify_checksums:
            for rel_path, meta in files_registry.items():
                target_path = _check_contained_path(root, rel_path)
                if not target_path.exists():
                    raise InvalidBundle(f"Registered file missing from bundle: {rel_path}")
                expected_sha = meta.get("sha256")
                if expected_sha:
                    actual_sha = compute_file_sha256(target_path)
                    if actual_sha.lower() != expected_sha.lower():
                        raise InvalidBundle(f"Checksum mismatch for {rel_path}: expected {expected_sha}, got {actual_sha}")

        # Validate AOIs and Assets
        raw_aois = manifest.get("aois")
        if not isinstance(raw_aois, list):
            raise InvalidBundle("'aois' in bundle.json must be a list")

        aoi_records: List[Dict[str, Any]] = []
        availability_map: Dict[str, Dict[str, Any]] = {}
        assets: Dict[Tuple[str, str, Optional[str]], RasterAsset] = {}
        summaries: Dict[str, Dict[str, Any]] = {}
        events_geojson: Dict[str, Dict[str, Any]] = {}

        seen_aoi_names = set()
        for aoi_item in raw_aois:
            name = aoi_item.get("name")
            if not name:
                raise InvalidBundle("AOI missing 'name' attribute")
            if name in seen_aoi_names:
                raise InvalidBundle(f"Duplicate AOI definition: {name}")
            seen_aoi_names.add(name)

            # Public record (stripped of internal asset arrays and paths)
            public_record = {
                "name": name,
                "bbox": aoi_item.get("bbox", [0, 0, 0, 0]),
                "track": aoi_item.get("track", ""),
                "story": aoi_item.get("story", ""),
                "stretch": aoi_item.get("stretch", False),
                "dates": aoi_item.get("dates", []),
                "has_summary": aoi_item.get("has_summary", False),
            }
            aoi_records.append(public_record)

            # Availability
            raw_avail = aoi_item.get("availability", {})
            avail = dict(raw_avail)
            avail["aoi"] = name
            avail["dataset_version"] = dataset_version
            availability_map[name] = avail

            # Summary if present
            summary_rel = aoi_item.get("summary_path")
            if summary_rel:
                sum_path = _check_contained_path(root, summary_rel)
                if sum_path.exists():
                    try:
                        summaries[name] = json.loads(sum_path.read_text(encoding="utf-8"))
                    except Exception as e:
                        raise InvalidBundle(f"Failed to parse summary for {name}: {e}")

            # Events GeoJSON if present
            events_rel = aoi_item.get("events_path")
            if events_rel:
                ev_path = _check_contained_path(root, events_rel)
                if ev_path.exists():
                    try:
                        events_geojson[name] = json.loads(ev_path.read_text(encoding="utf-8"))
                    except Exception as e:
                        raise InvalidBundle(f"Failed to parse events.geojson for {name}: {e}")

            # Register assets
            for raw_asset in aoi_item.get("assets", []):
                layer = raw_asset.get("layer")
                date = raw_asset.get("date")  # Can be None for aggregate layers
                asset_rel = raw_asset.get("path")
                band = raw_asset.get("band", 1)
                kind = raw_asset.get("kind", "gray")
                encoding = raw_asset.get("encoding", "gamma0_db_float32")
                nodata = raw_asset.get("nodata")
                nodata_is_nan = raw_asset.get("nodata_is_nan", False)
                if nodata_is_nan:
                    nodata = float("nan")

                if not layer or not asset_rel:
                    raise InvalidBundle(f"Asset for AOI {name} missing 'layer' or 'path'")

                resolved_asset_path = _check_contained_path(root, asset_rel)
                if not resolved_asset_path.exists():
                    raise InvalidBundle(f"Asset file does not exist: {resolved_asset_path}")

                key = (name, layer, date)
                if key in assets:
                    raise InvalidBundle(f"Duplicate asset registered for ({name}, {layer}, {date})")

                assets[key] = RasterAsset(
                    path=resolved_asset_path,
                    band=int(band),
                    kind=str(kind),
                    encoding=str(encoding),
                    nodata=nodata,
                )

        metadata = DatasetMetadata(
            schema_version=manifest["schema_version"],
            dataset_id=manifest["dataset_id"],
            dataset_version=dataset_version,
            mode=mode,
            synthetic=synthetic,
            title=manifest.get("title", ""),
            disclosure=manifest.get("disclosure", ""),
            provenance_url=manifest.get("provenance_url"),
        )

        return cls(
            root=root,
            manifest=manifest,
            provenance=provenance,
            metadata=metadata,
            aoi_records=aoi_records,
            availability_map=availability_map,
            assets=assets,
            summaries=summaries,
            events_geojson=events_geojson,
        )
