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

## Fix — 2026-11-14: serve.py fail-fast on bad bundle

Person B (deploy lane) flagged in `docs/lanes/DEPLOY.md` that `serve.py`'s module-level `app`
construction swallowed every startup exception (`except Exception: pass`), leaving `app = None`
on a corrupt bundle or mode mismatch instead of crashing — violating plan §5/§8-A4 ("do not bind
an apparently healthy empty server over a corrupt bundle"). Confirmed and fixed:

- `serve.py`: removed the blanket `try/except`; eager construction now raises straight through
  unless `ECHO_LAZY_SERVE=1` is explicitly set (the existing opt-out, now actually load-bearing).
  `Dockerfile.nisar` never sets that flag, so a bad bundle now crashes the container at boot.
- `tests/nisar/test_serve.py`: added `test_serve_eager_startup_fails_fast_on_bad_bundle`
  (subprocess import with a missing bundle root, asserts nonzero exit + error text). Updated
  `test_serve_lightweight_imports` to pass `ECHO_LAZY_SERVE=1` explicitly rather than relying on
  the swallow for a clean import, and set `ECHO_LAZY_SERVE` as a module-level default so this
  file's own `from orion.nisar.serve import create_serving_app` doesn't eagerly build the app at
  collection time.
- `tests/nisar/test_deploy.py`: this file's `test_startup_rejects_mode_mismatch` did a function-local
  `from orion.nisar.serve import create_serving_app` *after* setting a mismatched
  `ECHO_DATA_MODE=real` env var. That only passed because `orion.nisar.serve` was already cached
  in `sys.modules` from `test_serve.py`'s collection-time import; running `test_deploy.py` alone
  made the fail-fast exception fire on the bare import statement, outside the `pytest.raises`
  block, so the test errored. Fixed by setting `ECHO_LAZY_SERVE=1` at the top of that file too, so
  it's correct standalone. This is a Deploy-lane test file — flagging here since it was a direct
  consequence of this fix, not an independent change to that lane's ownership.

Full suite re-verified: `uv run pytest tests/nisar -m "not slow" -q` → 99 passed (was 93, +5 from
Deploy lane's `test_demo.py`/`test_deploy.py`, +1 new fail-fast test). `node --test web/` → 5 passed.
`uv run pytest tests/nisar/test_deploy.py -q` in isolation → 2 passed (previously errored).

## Open requests to other lanes

- **UI lane** (`web/nisar.js::initMaps`): still sets the literal `[84.2, 27.3]`/`zoom: 7` as the
  map's initial center before `fitArea()` overrides it from `aoi.bbox` on the same tick. Plan §7/U3
  asked to remove the hardcoded coordinate outright, not override it a moment later. Cosmetic —
  never visible to the user — but worth a follow-up cleanup commit in the UX lane.
- **Deploy lane** (`.github/workflows/nisar-deploy.yml`): triggers on `push: branches:
  [work/prototype-demo-deploy]`, a branch that was never created (per this repo's read-only `.git`
  constraint noted in `docs/lanes/DEPLOY.md`). As committed, this workflow's push trigger will not
  fire from the actual merge path; only `pull_request`/`workflow_dispatch` will. Needs the trigger
  branch name reconciled with whatever branch actually lands, or owner sign-off to rely on PR-only
  triggering.

## Verification Results

- Backend tests: **99 passed** (`uv run pytest tests/nisar -m "not slow" -q`)
- Frontend tests: **5 passed in ~91ms** (`node --test web/nisar-ui.test.cjs`)

## AI Usage

- Generated with AI assistance (Gemini) — reviewed by API lane
- Files: `contracts.py`, `bundle.py`, `providers.py`, `api.py` (rewritten), `serve.py`, `test_contracts.py`, `test_bundle.py`, `test_providers.py`, `test_api_provider.py`, `test_serve.py`, `test_contract_suite.py`
- 2026-11-14 fix (Claude Sonnet 5, Claude Code) — `serve.py` fail-fast + `test_serve.py`/`test_deploy.py` fixes — reviewed by API lane

## 2026-11-14 (work/integration): visibility fixes + region "How it unfolded"

- `GET /api/nisar/{aoi}/display-range` → `{"hh": [lo, hi], "hv": [lo, hi], "base_date": d}`: per-AOI 2–98th
  percentile stretch pooled over all dates (tiles + legend), plus the best-coverage analysed pass for backdrops.
- `GET /api/nisar/{aoi}/regions/{idx}/story` → `orion/nisar/region_story.py` (new): region-mean HH/HV/water per
  analysed pass, WorldCover share, Dance Card move of the mean series, tagged statements, supports/questions.
- New constants outside config.py (lane E to relocate if wanted): `style.DISPLAY_PERCENTILES`,
  `style.MIN_DISPLAY_SPAN_DB`, `region_story.WATER_PULSE_FRAC`, `nisar.js HH_UNDERLAY_OPACITY`.
- Not done: `events.geojson` is 33 MB for Gandak (~15 s first load); Haylibubbi's 551 km² "open water" is almost
  certainly dark lava/smooth ground caught by the water threshold — needs a science decision.
- AI usage: Claude Opus 5.5 (Claude Code) — `region_story.py`, `test_region_story.py`, edits to `api.py`,
  `style.py`, `web/nisar.js`, `web/style.css`, tests — reviewed by API lane / pending human review.
- `GET /api/nisar/{aoi}/synthesis` → `orion/nisar/area_synthesis.py` (new): all regions ≥ 0.5 km² (cap 1000) sampled
  from decimated rasters (masks built once per grid: Gandak 38 s → 2.2 s), each run through `region_story.story`,
  aggregated by outcome / onset window / label check, union-find clusters (same outcome + window, outlines within
  1 km). New constants: `api.SYNTH_MIN_AREA_KM2`, `api.SYNTH_MAX_REGIONS`, `area_synthesis.SYNTH_MAX_DIM`,
  `TOP_CLUSTERS`. AI usage: Claude Opus 5.5 (Claude Code) — `area_synthesis.py`, `test_area_synthesis.py`.
