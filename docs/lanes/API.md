# API Lane Notes (Worker 2)

Status: **Implemented and verified — plan audit complete, all §8 A1–A5 gaps fixed.**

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

4. **`orion/nisar/api.py`** — full §8 A1–A5 implementation:
   - Wired `DatasetProvider` into FastAPI with provider injection (`create_app(..., provider=)`).
   - `GET /api/nisar/dataset`: Returns dataset mode, version, and synthetic disclosure (§4.2).
   - `GET /api/nisar/{aoi}/availability`: Full layer catalogue including `hh`, `hv`, `water`, `change`, `moves`, `fv` with explicit reasons (§4.3).
   - `GET /healthz`: Always `{"status": "ok"}` (§4.4).
   - `GET /readyz`: Returns 503 JSON when provider fails to load, 200 when ready (§4.4).
   - Fixed HV band selection (`indexes=asset.band`) and alpha mask handling (`style_render(..., mask=img.mask)`).
   - Categorical tile resampling uses nearest-neighbor; gray layers use bilinear (§5).
   - `X-Echo-Dataset-Version`, `X-Echo-Data-Mode`, `Cache-Control: no-store` on ALL responses including errors/attachments (§4.4).
   - Demo mode CSV exports use `{aoi}_demo_{lon}_{lat}.csv` filename (§4.4).
   - `events.geojson` attachment includes top-level `echo:mode` and `echo:dataset_version` provenance foreign members (§4.4).
   - `LegacyDirectoryProvider` for backward compatibility with unbundled local folders.

5. **`orion/nisar/serve.py`**:
   - Lightweight production entry point for Uvicorn (`orion.nisar.serve:app`).
   - Validates `ECHO_BUNDLE_ROOT` and ensures `ECHO_DATA_MODE` matches manifest mode at startup.
   - Zero imports of heavy processing/ML libraries (`h5py`, `torch`, `faiss`, `asf_search`).

## Verification Results

- Backend tests: **93 passed** (`uv run pytest tests/nisar -q`)
- Frontend tests: **5 passed in ~91ms** (`node --test web/nisar-ui.test.cjs`)

## AI Usage

- Generated with AI assistance (Gemini) — reviewed by API lane
- Files: `contracts.py`, `bundle.py`, `providers.py`, `api.py` (rewritten), `serve.py`, `test_contracts.py`, `test_bundle.py`, `test_providers.py`, `test_api_provider.py`, `test_serve.py`, `test_contract_suite.py`
