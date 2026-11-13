<!-- Generated with AI assistance (pi/GPT) — human review pending -->
# ECHO: parallel UX, API, synthetic demo and deployment plan

**Status:** proposed implementation plan; not a claim that providers, demo data or deployment already exist.

**Read first:** `AGENTS.md`, `context.md`, then this plan.

**Owners:** three workers on the prototype, plus the existing data/engine worker on the processing laptop.

**Design source of truth:** the user-approved Claude Design UX. Integrate that design; do not commission another redesign.

## 1. Can demo data really be replaced by real outputs?

**Yes, conditionally.** It becomes a controlled data-source switch if both datasets satisfy the same schemas, layer semantics, units, availability rules and contract tests. It is not safe to promise an effortless switch before those gates pass.

We will build ONE frontend, ONE FastAPI API and ONE prepared-bundle reader. Demo and real providers identify provenance differently, but use the same serving/rendering path. They must not be independently implemented pretend backends.

```text
Claude Design UX -> existing vanilla JS / MapLibre frontend
                                 |
                         /api/nisar contract
                                 |
                     DatasetProvider interface
                       /                  \
           DemoProvider                RealProvider
           synthetic bundle            validated real bundle
                       \                  /
                    shared bundle reader + raster renderer

Separate processing laptop:
NASA downloads -> compatible-cohort processing -> validation -> bundle exporter
                                                        |
                                       offline transfer/publication
                                                        |
                                      deployed RealProvider
```

No download, Earthdata login, processing job, training or real-time scientific classification occurs inside HTTP requests. Demo is not a fallback when real processing fails. A real deployment with missing data must report missing data, never secretly return synthetic results.

### Existing state and blockers

- `web/` already has Dance/Story, MapLibre swipe/timeline, HH/HV chart, events and exports. The user says a newer Claude Design UX exists: worker 1 must obtain its actual files/link before replacing markup.
- `orion/nisar/api.py::create_app(data_root, web_dir=None)` currently serves native float32 stacks and products directly. It is NOT yet a portable-pack/provider implementation.
- Existing `/mode` means mission gaps. It does NOT mean demo/real.
- Current tile code styles `img.data` without selecting HV band 2 or explicitly applying the reader mask: worker 2 must test/fix both, not replicate them into the new provider.
- Frontend currently gates raw maps, playback and point sampling on a summary. Remove that gate; summaries are optional for raw exploration.
- Existing fixtures returned 204 tiles: suitable for some UI tests, NOT a visually complete deployed demo.
- Gandak has ten downloaded non-excluded dates, but mixed 10/20 m grids, modes and releases. Do not build one invalid series from all ten. The processing worker owns that correction.
- A prospective same-mode/maturity/CRID subset has only four dates. Real temporal classification may be unavailable even if the synthetic demo demonstrates it.
- Current processing branch is `work/nepal-data-backend`; classifier fix is committed as `b07cbf5`. New build-safety tests are in progress locally. Do not copy its working tree or assume the entire branch passes until that worker reports.

## 2. Decisions and kickoff gate (all three workers, before parallel implementation)

The owner/integrator approves this interface plan and records amendments in `docs/lanes/PROTOTYPE_DECISIONS.md`. This task explicitly reassigns the older lane-B API/deployment ownership; do not apply the old table in a way that gives two people `api.py`.

Freeze these decisions in a short kickoff:

1. Obtain the Claude Design export/screenshots and identify which files/assets are authoritative. Audit font/icon licensing and remote CDN dependencies. Do not guess at missing design details.
2. Confirm the MVP is existing Dance + Story. Optional original-plan features are out unless separately approved: optical Reality Check, S-band comparison, full guided-story schema, sonification, live processing UI.
3. Approve the additions `/dataset`, `/{aoi}/availability`, `/healthz`, `/readyz` and optional app-factory dependency injection below.
4. Approve bundle schema version 1 and whether the first small prototype uses native float32 dB COGs.
5. Approve the host. The original phase-5 plan targets **Hugging Face Docker Spaces**, port 7860. Use that as the first candidate, verify current limits, and change host only with owner approval. Do not assume free-tier quotas or storage limits.
6. Assign one integrator to merge PRs and deploy. Workers push only their authorized topic branches, never directly to main.

### Important original-plan packaging distinction

The final phase plan proposes compact uint8 display packs. The current API reads float32 dB stacks. For a SMALL demo/real integration sample, native float32 COGs are a proposed, explicit interim choice: they preserve numeric units and reuse existing code. Do not silently call this the finished uint8 pack implementation.

If the final release needs quantized packs, require manifest encoding/scale/offset, nodata and explicit reconstruction tests; preserve numeric chart data separately or decode samples correctly. Never show uint8 brightness codes as dB. Unsupported encodings fail validation rather than producing plausible wrong charts.

## 3. Exact three-person ownership

| Worker | Role | Owns | Must not edit |
|---|---|---|---|
| 1 | UX integration | `web/**`, `docs/lanes/UI.md`, optional checked-in design handoff under `docs/design/` | Python, data generation, Docker, dependency locks |
| 2 | API + data-source boundary | `orion/nisar/api.py`, new `contracts.py`, `providers.py`, `bundle.py`, `serve.py`, serving-only fixes in `style.py`; `tests/nisar/test_api.py`, new contract/provider/bundle tests; `docs/lanes/API.md`; approved contract snapshots | `web/`, scientific algorithms, demo generator, deployment files |
| 3 | Synthetic data + deployment + release QA | `scripts/nisar_make_demo.py`, `Dockerfile.nisar`, `requirements-deploy.txt`, `.dockerignore`, deployment CI files, `tests/nisar/test_demo.py`, `test_deploy.py`, `docs/lanes/DEPLOY.md` | UX runtime files, API/provider modules, scientific algorithms |

**Processing worker (this laptop), not one of the three:** owns `reader.py`, `stack.py`, `water.py`, `change.py`, `moves.py`, `explain.py`, `build.py`, manifests, download script, processing tests and `docs/lanes/DATA.md`. It produces real data and requests API changes through worker 2.

**Integrator only:** shared `config.py`, `pyproject.toml`, `uv.lock`, root `context.md`, shared README and final submission documents. Workers submit dependency requests; do not race lockfile updates. Worker 3 can pin already approved runtime versions in `requirements-deploy.txt`.

Generated rasters and bundles go under ignored `data/`. Never commit them just because they are synthetic. Commit deterministic generation code and small textual contract examples. Do not broaden `.gitignore` to admit real imagery/secrets.

## 4. Stable HTTP contract

Worker 2 freezes examples and response validation early so workers 1/3 can proceed independently. Existing successful response keys remain backward-compatible; new fields are additive.

### 4.1 Existing routes retained

All below use `/api/nisar` prefix:

| Method/path | Success | Missing/outside/error |
|---|---|---|
| `GET /aois` | Array of AOI records | Empty array allowed |
| `GET /layers` | Existing legend object keyed by layer | Descriptive catalogue, NOT proof a layer exists |
| `GET /mode` | `{gaps:[[start,end,reason],...]}` | Remains mission context only |
| `GET /{aoi}/summary` | Existing summary schema | 404 when unbuilt; raw exploration still works |
| `GET /{aoi}/events` | GeoJSON FeatureCollection | 404 unavailable; empty collection means computed with no events |
| `GET /{aoi}/events.geojson` | Same features, attachment | Same availability behavior |
| `GET /{aoi}/series?lon=&lat=` | `{dates,hh,hv}` | 404 outside raster footprint/no acquisitions; null samples where masked |
| `GET /{aoi}/series.csv?lon=&lat=` | `date,hh_db,hv_db` CSV attachment | Same point semantics as JSON |
| `GET /{aoi}/tiles/{layer}/{date}/{z}/{x}/{y}.png` | RGBA PNG, XYZ/Web Mercator | 204 outside asset bounds, 404 unavailable layer/date/zoom |

AOI legacy keys: `{name,bbox,track,story,stretch,dates,has_summary}`. WGS84 bbox order is west,south,east,north. `dates` lists ingested raw dates; it does not imply all pairs are scientifically comparable.

Summary legacy keys: `{aoi,track,dates,water_km2,changes,n_events,moves_pct,reason,gaps}`. `water_km2` is date-keyed; change entries are `{date_a,date_b,inc_km2,dec_km2}`. Moves values are percentages of eligible valid pixels, not probabilities. No eligible pixels -> empty `moves_pct` and a reason, not an all-zero pie chart.

Event properties retain `direction,area_km2,d_hh,d_hv,cx,cy,date_a,date_b,explanation`. `cx/cy` are WGS84 lon/lat; geometry is WGS84. Explanation retains `{driver,mechanism,confidence,because,cant_tell}`. Confidence is heuristic 0..1, NOT calibrated statistical confidence. Area units km², radar units gamma-zero dB. JSON never contains NaN/Infinity.

### 4.2 New dataset metadata (worker 2 owns, worker 1 consumes)

`GET /api/nisar/dataset` example:

```json
{
  "schema_version": 1,
  "dataset_id": "echo-demo-v1",
  "dataset_version": "sha256-of-validated-bundle-manifest",
  "mode": "demo",
  "synthetic": true,
  "title": "Synthetic surface-change demonstration",
  "disclosure": "Synthetic radar-like fields; not NASA observations or verified events.",
  "provenance_url": null
}
```

Real mode requires `synthetic:false` and honest source/processing provenance in its bundle. `mode=real` means NISAR-derived, NOT independently validated accuracy. Include separate validation status/limitations in provenance. Do not label partially verified data scientifically validated just to remove a demo banner.

Worker 1 must display unavailable/unknown provenance if this request fails; never infer real mode from a missing flag. One deployment serves one immutable dataset version. No per-request public toggle between roots or user-supplied local paths.

### 4.3 New per-AOI capabilities

`GET /api/nisar/{aoi}/availability` example:

```json
{
  "aoi": "nepal_gandak",
  "dataset_version": "sha256-of-validated-bundle-manifest",
  "status": "partial",
  "raw_dates": ["2026-09-04", "2026-09-28"],
  "analysis_dates": ["2026-09-04", "2026-09-28"],
  "comparison_groups": [
    {"id":"cohort-1", "dates":["2026-09-04","2026-09-28"], "label":"Compatible provisional DHDH_M cohort"}
  ],
  "layers": {
    "hh": {"per_date":true, "dates":["2026-09-04","2026-09-28"], "reason":null},
    "hv": {"per_date":true, "dates":["2026-09-04","2026-09-28"], "reason":null},
    "water": {"per_date":true, "dates":[], "reason":"Not built"},
    "change": {"per_date":false, "available":false, "date_a":null, "date_b":null, "reason":"Not built"},
    "moves": {"per_date":false, "available":false, "reason":"Fewer than six eligible observations"}
  },
  "summary_available":false,
  "events_available":false,
  "limitations":["Illustrative response; replace values from bundle metadata."]
}
```

Allowed status: `ready`, `partial`, `empty`. Unavailable `fv` must also have an explicit reason if exposed by the catalogue. Dates sorted/unique, analysis dates a subset of raw dates. Each aggregate layer supplies its real period/pair where applicable. Unknown AOI -> 404. Do not advertise missing files. Do not infer comparison compatibility solely from shared track/array shape.

Frontend may permit visually browsing differing native raw grids, but must warn/block quantitative comparison outside approved comparison groups. Pixel charts spanning incompatible cohorts need segmentation/warnings, not one unqualified continuous story.

### 4.4 Operational endpoints and error rules

- `GET /healthz`: process alive, no secret paths or credentials.
- `GET /readyz`: active bundle validated and serving dependencies usable; 503 otherwise. Partial processing is not a readiness failure if raw exploration is deliberately supported.
- User errors retain `{detail: string}`; 422 for malformed/nonfinite coordinates/date/XYZ types, 404 for valid-but-unavailable resources. Validate `0 <= x,y < 2**z`; current supported zoom range is 6..16.
- Corrupt advertised assets are operator errors, not fake 204/no-data. Log diagnostics server-side without exposing local filesystem paths; return generic 5xx.
- Every API response, PNG and export includes `X-Echo-Dataset-Version` and `X-Echo-Data-Mode`. GeoJSON can include top-level provenance foreign members. Keep existing CSV columns unchanged; use a clearly synthetic demo filename, response headers and persistent UI/export warning. Do not insert nonstandard CSV comment lines silently.
- MVP API/tile responses use `Cache-Control: no-store`. This avoids stale demo tiles being mistaken for real data at cutover. Long-lived caching requires versioned URLs later; headers alone do not prevent cache collisions.
- JSON `null` means missing observation. 404 summary means unavailable product. Empty FeatureCollection means computed result with zero regions. These states are not interchangeable.

## 5. Python data-source interface (worker 2)

Put transport-neutral DTOs/protocols in `orion/nisar/contracts.py`. No FastAPI, processing engine, network or credentials in this module. Use stdlib dataclasses/typing; add no dependency just to represent this interface.

Proposed signatures to freeze at kickoff:

```python
@dataclass(frozen=True)
class RasterAsset:
    path: Path                # resolved and containment-checked at bundle load
    band: int                 # HH=1, HV=2 for current two-band stacks
    kind: str                 # "gray" or "categorical"
    encoding: str             # v1 serving supports "gamma0_db_float32" / "category_uint8"
    nodata: float | int | None

class DatasetProvider(Protocol):
    def dataset(self) -> dict: ...
    def aois(self) -> list[dict]: ...
    def legends(self) -> dict: ...
    def mission_gaps(self) -> list[list[str]]: ...
    def availability(self, aoi: str) -> dict: ...
    def summary(self, aoi: str) -> dict: ...
    def events(self, aoi: str) -> dict: ...
    def series(self, aoi: str, lon: float, lat: float) -> dict: ...
    def raster(self, aoi: str, layer: str, date: str) -> RasterAsset: ...
```

Define `UnknownAoi`, `UnavailableProduct`, `PointOutsideCoverage`, `InvalidBundle` as provider-domain exceptions. HTTP adaptation belongs in `api.py`, not in the generator or scientific engine. Method results are JSON-compatible data matching section 4; immutable provider metadata must not be mutated by request handlers.

### Provider implementation

- `bundle.py`: shared validated manifest/index loader and prepared-raster reader.
- `providers.py`: `BundleProvider` shared implementation; thin `DemoProvider` and `RealProvider` enforce declared provenance/encoding constraints rather than duplicate serving logic.
- Provider loads metadata once on startup, not by scanning arbitrary roots for each request. It resolves AOI/layer/date through allowlisted manifest entries. Bundle AOIs come from its manifest, NOT the global processing `AOIS` dictionary; worker 3 can use clearly synthetic IDs without editing shared config.
- `DemoProvider` requires `mode=demo` and synthetic provenance on every AOI. `RealProvider` rejects synthetic bundles and requires source/provenance records. Do not allow a deployment environment flag to relabel a synthetic manifest as real.
- Tile rendering remains one API/shared serving path. Read `RasterAsset.band`; HV must not accidentally use HH. Combine native data validity with rio-tiler/GDAL coverage mask. Categorical resampling must be nearest-neighbor; gray layer interpolation must not create valid values across masked regions.
- Series samples the same manifest raster/band/mask as tiles, in native numeric dB before styling. A point inside the raster with all dates masked returns arrays of nulls; a point outside every raster footprint is 404.
- Existing legacy factory remains callable: `create_app(data_root, web_dir=None, *, provider=None)`. Injected provider takes precedence and is immutable for the process lifetime. Preserve legacy tests via a clearly isolated directory adapter while migrating; never require legacy roots in deployment. Do not invent a fake manifest on the fly to disguise mixed native datasets.
- `serve.py` is the lightweight launch module: validates `ECHO_BUNDLE_ROOT` and selected `ECHO_DATA_MODE` (`demo`/`real`), constructs provider, serves `web/`. Environment mode must match manifest mode or startup fails. No automatic network calls/data generation at startup.
- Keep import graph lightweight: serving must not import `build`, `reader`, h5py, torch, sklearn, faiss, earthaccess or asf_search. Reuse static layer definitions without importing a processing pipeline.

## 6. Bundle format and handoff (workers 2 and 3 agree; engine worker exports)

Bundle root layout, relative paths only:

```text
data/<dataset-id>/
  bundle.json
  provenance.json
  aois/<aoi>/
    stack/<date>.tif             # small georeferenced two-band float32 dB COG
    products/water_<date>.tif    # optional categorical
    products/change.tif         # optional latest documented pair
    products/moves.tif          # optional; minimum-observation rules apply
    products/summary.json       # optional
    products/events.geojson     # optional
```

`bundle.json` required fields:
- `schema_version:1`, `dataset_id`, `mode`, `synthetic`, title/disclosure, `provenance_path`.
- `files`: relative path -> `{sha256,bytes}` for EVERY referenced asset, including JSON/provenance. Manifest itself is excluded to avoid circular hashing.
- `aois`: records with existing public AOI keys, explicit availability/comparison groups, summary/events paths or null, and an asset table.
- Asset entry: `{layer,date,path,band,kind,encoding,nodata}` plus actual CRS/shape/transform/resolution metadata. JSON encodes NaN nodata as null plus an explicit `nodata_is_nan:true` flag, never literal NaN.
- Aggregate asset date is null; lookup ignores URL date only for the documented aggregate layers. Record `date_a/date_b` or observation period in availability.
- `dataset_version` is computed by the loader from canonical UTF-8 JSON serialization of the manifest (sorted keys, compact separators); do not embed its own hash in itself. Ship a separate manifest checksum in release records.

Exact v1 manifest key names to freeze: top-level `schema_version`, `dataset_id`, `mode`, `synthetic`, `title`, `disclosure`, `provenance_path`, `mission_gaps`, `files`, `aois`. `aois` is an ARRAY. Each AOI entry contains the legacy public keys plus `availability`, `assets` (ARRAY), `summary_path` and `events_path` (relative strings or null). Public `/aois` strips internal paths/assets. `availability` is the section-4.3 object without `dataset_version`; the loader injects the computed version at response time. The root loader returns that same version for every AOI.

Example asset lookup (illustrative values, not a complete valid manifest):

```json
{
  "layer":"hv",
  "date":"2026-09-28",
  "path":"aois/demo_river/stack/2026-09-28.tif",
  "band":2,
  "kind":"gray",
  "encoding":"gamma0_db_float32",
  "nodata":null,
  "nodata_is_nan":true,
  "crs":"EPSG:32644",
  "shape":[256,256],
  "transform":[20,0,776380,0,-20,3058080],
  "resolution_m":[20,20]
}
```

Affine order is `(a,b,c,d,e,f)` in rasterio convention, NOT GDAL geotransform order. Grid metadata describes that exact asset. v1 uses metric projected grids; reject geographic/nonmetric grids for pixel-area calculations rather than treating degrees as meters. The sample's coordinates/dates are synthetic illustrative inputs, not asserted acquisitions.

`provenance.json` must contain `synthetic`, source/generator identification, processing/generator version, parameters/seed or source acquisition IDs, exclusions, cohort justification where applicable, validation status and limitations. Synthetic provenance must explicitly say no NASA observations were used. Real provenance must distinguish catalogue-associated metadata from metadata actually verified in source files; do not pretend deleted raw files were rechecked.

Validator must reject:
- Absolute/`..` paths, symlinks escaping root, duplicate AOI/layer/date keys, unknown schema/encoding.
- Missing assets, checksum mismatch, invalid band numbers, missing CRS, inconsistent declared grid metadata.
- Fake layer availability, mismatched dates/series arrays, nonfinite JSON numbers, mode/provenance conflicts.
- Derived comparison outputs without a documented compatible input cohort. A partial raw-only bundle is allowed if its unsupported products have explicit reasons.

Do not generalize v1 to arbitrary remote URLs. Initial demo/sample bundles are small and local read-only. If final packs exceed hosting limits, coordinate a separate HTTP-range/object-storage design and validate it; do not fetch NASA data from the hosted server.

## 7. Worker 1 — detailed UX integration tasks

### U1: preserve and map the Claude Design
- Obtain source files/screenshots; record which approved visual states exist.
- Map design components to existing DOM, application state and API data.
- Reuse current vanilla modules and vendored MapLibre; do not introduce a new frontend framework merely because the design export uses one. If faithful integration truly requires that, obtain explicit owner approval first.
- Produce a small design-to-data checklist in `docs/lanes/UI.md`: component, route/field, loading/empty/error/ready state.

### U2: bootstrap and provenance
- Load `/dataset`, `/aois`, `/layers`, `/mode`; load selected AOI availability independently of summary.
- Persistent yellow/amber demo banner: **Demo — synthetic radar-like data. Not NASA observations.** Never remove for a screenshot intended to show demo results.
- Real mode shows dataset version and source/limitations access, not a false "validated" badge.
- If metadata cannot be loaded: explicit error/unknown state; no silent switch to hardcoded demo JSON.
- Attribution for synthetic tiles must say synthetic demonstration; do not imply NASA/ISRO supplied the invented pixels. Mention the application's intended NISAR source separately.

### U3: Dance data behavior
- AOI list/camera from API bbox; no fixed Gandak coordinates baked into a demo-only layout.
- Date labels/tick spacing use actual dates; playable acquisitions only. Use capability dates when changing layers and stop playback during AOI/layer changes.
- HH/HV and point sampling work without summary. Derived layers unavailable -> disabled with reason, not repeated 404 tile requests.
- Distinguish primary/compare dates and aggregate change pair. Only approved comparison groups support unqualified quantitative comparison.
- Chart: numeric dB, real elapsed-time x axis, null breaks, highlighted selected date, raw/source-cohort caveat when necessary.
- Summaries/events reflect analysis dates, not blindly every raw date. Keep raw-coverage and derived-analysis periods visibly distinguishable.
- Event explanation: observed delta first, suggested mechanism second, limitations visible; uncertain driver has dashed outline and no confident fill.

### U4: Story and exports
- Use existing cards/findings, not a new speculative story schema.
- Synthetic scenarios labelled fictional. Real context needs cited references and must not infer causation between Nepal events.
- Export links use real API attachment endpoints. Put source mode/version next to download controls; demo filenames/metadata must stay synthetic off-platform.

### U5: tests and handoff
- Test ready, partial/no-summary, empty, missing derived layers, all-null series, outside point, API failure, rapid AOI changes, legend switch, swipe, playback and Story navigation.
- Verify keyboard navigation, readable focus/error states and 375px layout without horizontal overflow.
- Use local text fixtures while worker 2 is coding; after integration test the actual provider. Browser tests need actual synthetic PNGs, not only 204 stubs.
- Commit frontend-only changes; document any API change request rather than editing Python.

## 8. Worker 2 — API/interface implementation order

### A1: contract first (unblocks both other workers)
- Commit `contracts.py`, small JSON examples/schema checks and initial failing provider contract tests.
- Publish the endpoint additions, bundle layout and expected generator output before broad refactoring.
- Confirm request status/error semantics and factory compatibility.

### A2: bundle validator and shared reader
- Validate path containment, JSON, checksums, grid/bands, provenance and availability.
- Unit tests use tiny temp-directory rasters, no network and no real processing build.
- Build provider tests from hand-written tiny assets first; do not wait for worker 3's polished generator.

### A3: adapt existing API
- Delegate data lookup to injected provider while retaining successful response shapes.
- Fix HV band selection, alpha/nodata and XYZ validation with regression tests.
- Keep all routes before the static `/` mount. A static frontend must not swallow API/health requests.
- Implement CSV/GeoJSON from the same provider data as JSON routes; mode/version headers apply to errors/attachments too where a dataset is active.

### A4: serving launch and readiness
- Add the proposed `orion.nisar.serve:app` entry point only after tests verify safe startup and manifest-mode match.
- No live network or processing imports. Configuration errors fail clearly; do not bind an apparently healthy empty server over a corrupt bundle.

### A5: common contract suite
Run the same tests against DemoProvider and RealProvider using a tiny local real-format fixture (clearly test-generated; this is schema verification, NOT real scientific validation). Then run them against the actual engine bundle when available.

Required tests:
- Metadata/disclosure, AOI/availability/summary consistency.
- HH/HV sampled numeric values differ as expected and match selected bands.
- Actual in-bounds PNG with nonzero alpha; outside tile 204; masked pixels transparent; categorical codes are not interpolated.
- Point JSON and CSV agree; no NaN JSON; outside vs all-masked distinction.
- Events and GeoJSON export agree; summary absent does not block raw endpoints.
- Unknown keys/path traversal, symlink escape, bad manifest/checksum, invalid coordinates/XYZ.
- No real-mode automatic demo fallback; no unsafe public filesystem selector.
- Health/readiness, no-store/version headers, no heavy serving imports.

## 9. Worker 3 — deterministic synthetic dataset and deployment

### M1: generator, independent of the real engine
Create `scripts/nisar_make_demo.py` with a fixed seed and explicit output root. Offline only. Do not call the current full Gandak `build()`; its bottleneck and science work must not block the prototype.

One SMALL AOI is enough initially. Suggested synthetic grid: 256x256 or 512x512, projected metric CRS and realistic georeferenced bounds. Use 8-12 invented, explicitly synthetic visit dates with at least one intentional gap. Dates are scenario metadata, not claims of actual NISAR acquisitions.

Generate deterministic spatial features:
- Radar-like smooth background with seeded texture.
- A dark water-like region that expands/contracts across dates.
- A persistent brightening/darkening patch.
- A cross-polarized vegetation-like hump.
- A masked stripe/edge and at least one point with a missing visit.

Write native numeric HH/HV dB COGs; derive styled map PNGs through the API's shared renderer, not precolored pictures disconnected from sampling. Produce categorical masks and matching statistics/events. Define invented pattern classes directly from the generator's scenario geometry; do not claim they validate the scientific classifier. Unavailable fv may simply remain unavailable.

### M2: consistency tests
- Same seed/settings -> same generated numeric arrays, normalized manifest content and summary values; exclude timestamps/random IDs. Byte-for-byte COG identity is not required across GDAL versions.
- Water km² computed from valid categorical pixels and projected pixel area; event area from the actual mask/geometry; series from generated raster samples.
- Latest change map and summary pair agree. Synthetic temporal classes/percentages share the same eligible mask.
- GeoJSON is WGS84; masks are preserved; dataset is clearly synthetic in manifest/provenance and output attachment names.
- Include a partial-processing fixture where summary/events/moves are absent but HH/HV exist. Do not manufacture readiness by filling unavailable products with empty JSON.
- Ask worker 2 to validate final bundle against the shared loader before deployment.

### M3: container and dependency audit
- Follow original Hugging Face Docker Spaces direction unless owner changes it. Respect port 7860/configured `PORT`, listen on `0.0.0.0`.
- Use Python 3.12 and pin runtime packages to approved tested versions. No torch/faiss/sklearn/h5py/earthaccess/asf_search in the serving image.
- Explicit COPY allowlist: minimal serving package files, `web/`, approved small generated bundle. Ensure required package init/config imports work in isolation; copying the entire ORION tree and hoping heavy modules stay unused is insufficient.
- Since raster bundles are gitignored, provide a reproducible build-context staging command. Generate the small demo before image build in CI; copy only that bundle. Docker build/start must not contact NASA or download data.
- `.dockerignore` excludes `.git`, `.netrc`, cookies, `.env`, raw `*.h5`, native local `data/`, models, scratchpads and private logs. A deliberate staging path such as `deploy/staging/bundle/` is generated and ignored; include only its approved contents in the context. Do not accidentally exclude the staged demo and ship an empty image.
- The approved Claude Design assets must be local/licensed or explicitly permitted dependencies. Verify no fonts/scripts/basemaps unexpectedly require third-party network.
- Start the API through worker 2's tested serving entry point; do not deploy a nonexistent `api:app` target.

### M4: local/offline smoke test
After worker 2 implements `serve.py`, intended launch is:

```bash
ECHO_DATA_MODE=demo ECHO_BUNDLE_ROOT=data/echo-demo-v1 \
  uv run uvicorn orion.nisar.serve:app --host 127.0.0.1 --port 8010
```

This is a TARGET command, not a claim that `serve.py` exists today. Confirm actual CLI flags with its owner.

Test container with `--network none` and port mapping. Verify `/`, `/api/nisar/dataset`, AOIs/availability, at least one nonblank tile, one pixel query, both exports, partial-data case and readiness. Browser assets must work offline. Inspect image/context for secrets and large accidental payloads.

### M5: deploy preview, release and rollback
- Public demo URL first. Visible synthetic disclosure on every screen and next to result/export controls.
- CI: unit/contract tests -> deterministic demo generation -> bundle validation -> image build -> smoke -> preview publication. Publication requires owner's hosting credentials/approval; do not invent a public URL or bypass an unavailable account.
- Record code commit, manifest hash/dataset version, image tag/digest, host URL and smoke results.
- Promote the SAME tested image/bundle to public release when possible; do not rebuild with different files silently.
- Keep previous known-good image and dataset. Rollback restores BOTH together.
- Do not partially replace files under a running provider. Publish a complete new immutable bundle/image and restart/switch the service. A simple restart with an acknowledged brief interruption is acceptable; do not promise zero downtime on an unverified free tier.
- Test the PUBLIC URL in a clean browser without login, not just localhost. Verify headers/demo banner and external-resource behavior.

## 10. Parallel schedule and dependencies

| Stage | Worker 1 UX | Worker 2 API | Worker 3 demo/deploy | Processing laptop |
|---|---|---|---|---|
| Kickoff | Get Claude Design, map states | Freeze contract/bundle | Verify host/tooling, fixture spec | Verify cohort/performance |
| Wave 1 | Integrate design with JSON fixtures | Protocol + tiny loader tests | Generate deterministic arrays + draft container | Fix build safety |
| Gate A | Agree field names/states | Publish reviewed interfaces/examples | Confirm generator can emit bundle | Confirm export requirements |
| Wave 2 | Use new metadata/capabilities | Shared reader + routes + serving | Finish bundle + container + smoke | Build compatible real cohort |
| Gate B | Browser flow with actual synthetic PNGs | Contract suite green | Validate demo, preview deploy | Supply small sample if ready |
| Wave 3 | Polish and mobile/accessibility | Adapter fixes only | Public demo QA and rollback | Export real sample/bundle |
| Gate C | Same UI on real sample | Same contracts on real sample | Staging real-data smoke | Scientific checks/provenance |
| Release | Final public journey | Version/error checks | Publish approved real release | Confirm limitations/signoff |

Workers do not need to wait for the engine to deploy the synthetic prototype. The real release DOES wait for data validation; never hide an incomplete engine behind realistic-looking synthetic results.

## 11. Mandatory cutover rehearsal: proof that replacement is safe

Before claiming "we can simply replace the data", complete this drill:

1. Pin frontend/API commit and demo dataset version. Pass browser/contract suite.
2. Export one small real Gandak bundle with matching rasters, series, summary/events and explicit unavailable capabilities.
3. Run shared bundle validator/checksums and engine-specific scientific checks. API schema tests alone cannot establish physical validity.
4. Start staging with `RealProvider` and that bundle. **Do not modify frontend source to make it work.** If a general UI bug is discovered, fix it and rerun BOTH demo and real suites before freezing again.
5. Verify HV vs HH, map placement, native point samples, masks, areas, dates/pairs, layer availability and export provenance.
6. Confirm no demo banner on real data but real limitations/source remain visible. Confirm demo deployment still says synthetic.
7. Verify caches cannot serve old synthetic tiles after cutover. MVP no-store policy applies to all dynamic data responses.
8. Deploy complete approved real bundle/image, verify public URL, and rehearse rollback to the previous complete release.

**Pass criterion:** same frozen UI/API code, different validated bundle/provider configuration, correct provenance and capability-driven behavior. A more limited real dataset must show fewer available features honestly—not fake equivalent results.

## 12. Branches, commits and progress reporting

Three independent topic branches from the latest clean shared main:

```text
work/prototype-ux
work/prototype-api
work/prototype-demo-deploy
```

Engine remains `work/nepal-data-backend`. Do not branch prototype work from unfinished engine changes. If this plan is initially available only on the engine branch, the integrator can cherry-pick its DOCUMENT-ONLY commit onto main first; never merge unfinished processing tests merely to distribute a plan.

- Use focused `nisar:` commits, test-first per `AGENTS.md`, no direct main pushes, no force pushes.
- Merge API contract/DTO first, then provider implementation, then generator/deploy and UX integration. Integrator chooses order if PRs overlap; do not race merge operations.
- Each lane notes: files changed, commands/tests, screenshots/URL if any, expected API changes, blockers, code+dataset versions and AI disclosure.
- Worker 1: `node --test web/`; worker 2/3: relevant pytest plus full `uv run pytest tests/nisar -m 'not slow' -q` on their integration base. Full checks must pass on the actual release commit, not merely earlier independent branches.
- Integrator updates context and final attribution. Commit public documentation, not private AI logs/data/credentials.

## 13. Paste-ready assignments

### Person 1 — integrate the already-designed UX

> Read AGENTS.md, context.md and docs/PROTOTYPE_PARALLEL_PLAN.md. You own worker 1 only. Obtain the user-approved Claude Design source before visual changes; preserve that UX and integrate it into the existing vanilla Dance/Story application. Do not rebuild a different app. Work on work/prototype-ux and edit web/ plus your UI lane notes only. Use the frozen API, add provenance/capability-driven states, remove summary gating for raw exploration, and test with actual synthetic tiles once available. Do not download imagery or edit Python. Coordinate missing interface details with worker 2. Report tests, screenshots, limitations and AI usage.

### Person 2 — API and provider boundary

> Read AGENTS.md, context.md and docs/PROTOTYPE_PARALLEL_PLAN.md. You own worker 2 only, on work/prototype-api. Freeze DTOs/JSON examples and bundle schema first to unblock others. Implement shared validated bundle reading, thin DemoProvider/RealProvider, injected API, metadata/capabilities, lightweight serving and contract tests. Preserve existing route shapes/factory use. Fix HV band selection, mask handling and lookup validation with failing tests. No network, scientific algorithm changes, frontend edits or automatic demo fallback. Coordinate generator requirements with worker 3 and real export requirements with the engine worker. Report interface changes/tests/AI usage.

### Person 3 — synthetic dataset and deployment

> Read AGENTS.md, context.md and docs/PROTOTYPE_PARALLEL_PLAN.md. You own worker 3 only, on work/prototype-demo-deploy. Generate a small deterministic georeferenced synthetic dataset with matching numeric rasters, series, summaries and polygons using worker 2's bundle contract; do not invoke the unfinished real-data engine. Preserve masks and disclose synthetic origin everywhere. Build a minimal offline-serving container, verify native raster dependencies and use the original Hugging Face Docker Spaces direction unless the owner changes it. Deploy only with owner credentials/approval. Test actual PNGs, browser flow, exports, partial data, secrets exclusion and rollback; document public URL and pinned code/data versions. Do not edit API or frontend files, download NASA data or claim demo scientific validity.

## 14. Owner's immediate checklist

- [ ] Give worker 1 the actual Claude Design files/link, not just the statement that a design exists.
- [ ] Approve this contract/schema/ownership plan; nominate the integrator.
- [ ] Start the three branches from the same clean shared main after distributing this document.
- [ ] Give worker 3 hosting-account access through a secure mechanism, never through Git/chat logs.
- [ ] Ask worker 2 for the first interface/example commit before anyone invents mock fields.
- [ ] Keep this laptop focused on the real engine. No more downloads are needed for the existing non-excluded Gandak manifest; Rasuwa remains prohibited.
- [ ] Accept the deployed synthetic prototype first, then demand the cutover rehearsal before calling the real product integrated.
