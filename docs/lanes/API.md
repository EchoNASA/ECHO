# API Lane Notes (Worker 2)

Status: **Implemented and verified with unit tests.**

Branch: `work/prototype-api`

## Implemented Deliverables

1. **`orion/nisar/contracts.py`**:
   - `RasterAsset`: Immutable representation of a readable raster layer on disk (`path`, `band`, `kind`, `encoding`, `nodata`).
   - `DatasetMetadata`: Dataset-level metadata (`schema_version`, `dataset_id`, `dataset_version`, `mode`, `synthetic`, `title`, `disclosure`, `provenance_url`).
   - `DatasetProvider`: `@runtime_checkable` Protocol specifying the provider interface (`dataset`, `aois`, `legends`, `mission_gaps`, `availability`, `summary`, `events`, `series`, `raster`).
   - Domain exceptions: `UnknownAoi`, `UnavailableProduct`, `PointOutsideCoverage`, `InvalidBundle`.

2. **`orion/nisar/bundle.py`**:
   - `compute_dataset_version`: Deterministic SHA-256 hash of canonical UTF-8 JSON manifest.
   - `Bundle.load`: Validates manifest schema, path containment (prevents directory traversal `..` or escaping root), file SHA-256 checksums, and asset coordinates/bands.

3. **`orion/nisar/providers.py`**:
   - `BundleProvider`: Shared implementation over an in-memory validated `Bundle`.
   - `DemoProvider`: Enforces `mode="demo"` and `synthetic=True`.
   - `RealProvider`: Enforces `mode="real"` and `synthetic=False`.

4. **`orion/nisar/api.py`**:
   - Wired `DatasetProvider` into FastAPI.
   - Added `GET /api/nisar/dataset`: Returns dataset mode, version, and synthetic disclosure.
   - Added `GET /api/nisar/{aoi}/availability`: Informs frontend of layer readiness and comparison cohorts.
   - Added `GET /healthz` and `GET /readyz`: Container lifecycle checks.
   - Fixed HV band selection (`indexes=asset.band`) and alpha mask handling (`style_render(..., mask=img.mask)`).
   - Added `X-Echo-Dataset-Version`, `X-Echo-Data-Mode`, and `Cache-Control: no-store` response headers.
   - Added `LegacyDirectoryProvider` for backward compatibility with unbundled local folders.

5. **`orion/nisar/serve.py`**:
   - Lightweight production entry point for Uvicorn (`orion.nisar.serve:app`).
   - Validates `ECHO_BUNDLE_ROOT` and ensures `ECHO_DATA_MODE` matches manifest mode at startup.
   - Zero imports of heavy processing/ML libraries (`h5py`, `torch`, `faiss`, `asf_search`).

## Verification Results

- Backend tests: **72 passed in 2.68s** (`uv run pytest -q`)
- Frontend tests: **5 passed in 91ms** (`node --test web/nisar-ui.test.cjs`)
