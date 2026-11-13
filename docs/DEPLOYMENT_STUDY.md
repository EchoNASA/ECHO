# Deployment study: Earth-observation and NASA Space Apps applications

**Scope:** a reusable deployment framework, applied to this repository’s ORION code and proposed RIVERDANCE NISAR application.

**Status:** architecture study and implementation roadmap—not a claim that deployment infrastructure or the proposed NISAR pipeline already exists. Repository observations below come from source inspection, not runtime benchmarking. Provider offerings, prices, quotas, and challenge data availability must be verified when selecting a host; this study does not independently verify the coverage claims in `plan.md`.

## 1. Executive recommendation

Deploy a **versioned scientific data product with an interactive viewer**, not an internet-facing copy of a research workstation.

For the initial public release:

1. Download and process selected satellite acquisitions on a laptop, institutional workstation, or allocated research compute.
2. Publish a small, validated, immutable release containing map layers, statistics, provenance, and explanatory content.
3. Serve the viewer from a static website host.
4. Add a small, read-only API only for interactions that genuinely cannot be served from those artifacts.
5. Keep ingestion, model training, full-scene processing, and administrative review out of the public request path.
6. Keep a static fallback and a tested local presentation kit.

**No AWS account is required.** A GitHub account and a suitable static hosting account can be sufficient for a bounded release. A hosted Python service, large data store, or arbitrary-area analysis adds requirements; those are separate decisions, not prerequisites for every project.

For this repository specifically, **uploading `web/` to a static host will not deploy the current application**: its frontend calls FastAPI for tiles, search, review, and detection. Choose either a deliberate static-export adaptation or a hardened container deployment.

### Recommended deployment tiers

| Tier | User capability | Infrastructure | Recommended use |
|---|---|---|---|
| A: published explorer | Explore curated locations, dates, charts, and findings | Static site + versioned assets | Default hackathon deliverable |
| B: read-only service | Dynamic raster tiles, bounded point queries, optional search | Site + container API + durable assets | When Tier A cannot support a core interaction |
| C: analysis platform | Submit new AOIs/date ranges and run analysis | API + durable queue + workers + metadata DB + object storage | Post-hackathon development |

Do not implement Tier C merely to make the deployment appear sophisticated. The public experience and scientific credibility matter more than the number of services.

## 2. What deployment actually includes

A deployable scientific application has at least six independently managed parts:

| Part | Examples | Deployment concern |
|---|---|---|
| Interface | Map, timeline, charts, story | Browser compatibility, accessibility, load speed |
| Application service | Point query, search, saved review | Authentication, limits, concurrency, uptime |
| Scientific pipeline | Calibration-aware conversion, masking, change analysis | Reproducibility, resource demand, validation |
| Data products | COGs, tiles, GeoJSON, time-series arrays | Storage, transfer, versioning, integrity |
| State | Jobs, user decisions, audit events | Persistence, backups, migration |
| Operations | Builds, logs, alerts, ownership | Recovery, cost control, maintenance |

A website can be healthy while its science is wrong, or its scientific files can be correct while its map is unusable. Deployment acceptance must test both.

### Terms used here

- **Static hosting:** serves prebuilt files; it does not execute Python API endpoints.
- **Container host:** runs a packaged application process with specified memory, CPU, and startup behavior.
- **Object storage:** stores files addressed by keys/URLs; it is not a normal filesystem or SQLite disk.
- **CDN:** caches public content closer to visitors, reducing origin load and latency.
- **Worker:** executes a background task independently of an HTTP request.
- **Ephemeral disk:** may disappear when an instance restarts, sleeps, or is replaced.
- **Release:** an identified, compatible set of code, assets, metadata, and processing provenance.

## 3. Repository assessment: what exists and what must change

Reviewed: `README.md`, `pyproject.toml`, `uv.lock` presence, `run.sh`, `orion/api.py`, `orion/config.py`, `orion/db.py`, `web/app.js`, and the architecture sections of `plan.md`.

| Observation | Deployment implication | Required action |
|---|---|---|
| Plain HTML/CSS/JS frontend with vendored MapLibre | No React/Vite build is inherently required | Publish files directly for a static adaptation; do not invent a Node build |
| FastAPI serves frontend and `/api/*` | Current app expects a same-origin Python backend | Preserve same-origin routing or explicitly configure API URLs and CORS |
| Scene tiles are generated through `rio-tiler` | Viewing maps consumes server CPU and raster I/O | Cache/version tiles or pre-render the bounded demo |
| `load_state()` initializes encoder and indexes | Even a map-only deployment can load unnecessary ML dependencies | Create a lightweight viewer mode or separate service |
| Detection runs inside `/api/detect` | Heavy work occupies the HTTP request | Disable publicly for the demo; use jobs for future analysis |
| A shared process lock wraps many handlers, including tiles and detection | One long operation can delay unrelated requests | Benchmark; separate work rather than blindly adding workers |
| SQLite and FAISS files hold local state | Ephemeral hosting can lose changes; replicas can diverge | Immutable snapshots for read-only use; durable disk for one writer |
| SQLite stores raster file paths | Moving the DB alone can break all map reads | Rebase paths or preserve the layout; validate every referenced file |
| `ORION_HOME` changes data, models, and web roots together | Mounting only data under a new root can hide web/model files | Preserve the full root layout or refactor independent paths |
| Review/judgement/detection routes lack an authentication layer in `api.py` | A public visitor could mutate shared state or trigger work | Remove, deny, or authenticate those routes server-side |
| Analyst identity is supplied by the client | It is not a verified identity | Derive identity from authentication when accountability matters |
| Python 3.12 and heavyweight geospatial/ML dependencies | Small free containers may fail build, startup, or memory limits | Test target Linux architecture and peak resident memory |
| `faiss-gpu` is declared | CPU-only packaging and available wheels need verification | Test locked installation on the target; define a tested CPU variant if necessary |
| `run.sh` installs dependencies and may download 605 MB model weights | Startup depends on external downloads and can exceed startup limits | Install at build time; pin and verify model artifacts |
| Current settings/pipeline emphasize Sentinel imagery and Mumbai | Hosting the current code does not implement the NISAR proposal | Treat NISAR ingestion and viewer changes as separate delivery work |
| `run.sh verify` expects a test directory not present in the inspected root | A test command alone is not evidence of release readiness | Add runnable deployment tests and a tiny fixture dataset |

**Conclusion:** current ORION is a useful local application, not yet an unrestricted public service. A curated read-only NISAR viewer is the safest and smallest first public target.

## 4. Define requirements before selecting a provider

Create a one-page deployment brief with explicit answers:

| Question | Suggested starting answer for this project |
|---|---|
| Who visits? | Judges, educators, researchers, public visitors |
| What can anonymous users do? | Read findings, explore a bounded map, switch dates, inspect evidence |
| Can they upload data or start expensive work? | No in the initial release |
| Geographic scope? | One verified primary AOI; a contrast AOI only after the first is complete |
| Temporal scope? | A fixed set of available, scientifically comparable dates |
| Freshness? | Published snapshot, with processing and acquisition timestamps visible |
| Scientific claim? | Surface-change evidence and hypotheses, not an operational warning service |
| Availability period? | Entire judging window plus an agreed retention period |
| Maximum spend? | Explicit team-approved amount; start with zero recurring spend if feasible |
| Required interaction? | Map/date selector, before/after view, legend, charts, provenance |
| Owner after the event? | Named person and backup maintainer |

“No account required for visitors” does not mean “no accounts required for maintainers.” Hosting, source control, and authenticated source-data access may each need accounts. Do not promise a permanent public service without an owner.

### Example service objectives—not measured promises

- First useful map within 5 seconds on an agreed ordinary connection, measured from a cold browser cache.
- Cached tiles at p95 below 500 ms; bounded point queries at p95 below 2 seconds.
- No failed requests in a short, scripted 20-visitor demo load test, excluding deliberately invalid requests.
- No upstream NASA/ASF authentication or acquisition needed during ordinary viewing.
- Recover a frozen demo release within 30 minutes; lose no immutable published artifacts.
- For mutable analyst state, initially target at most 24 hours of data loss and a 4-hour restoration window.

Record device, network, dataset size, test script, and actual results. Change the targets if the measured workload requires it.

## 5. Reference architectures

### 5.1 Tier A: static scientific explorer

```text
Authenticated source archive
          |
          v
Laptop / institutional compute
 discovery -> subset -> processing -> QA -> release manifest
          |
          v
Immutable public release files ------> static hosting / asset store
                                                   |
                                                   v
                                            CDN -> browser
```

Suitable outputs:

- Pre-rendered XYZ raster tiles for a bounded AOI and zoom range.
- Small JSON time series for selected places or grid cells.
- GeoJSON change polygons for small feature collections.
- Vector tiles for larger feature collections.
- Story content, legends, quality masks, metadata, and thumbnails.

For arbitrary per-pixel queries, decide whether a compatible browser raster reader is practical, whether a bounded grid is acceptable, or whether Tier B is necessary. A handful of point JSON files does **not** implement arbitrary pixel access.

**Advantages:** few moving parts, predictable presentation, no Python service to sleep or crash, no public processing abuse.

**Limitations:** fixed data; pre-generated tile storage can grow rapidly; current API-dependent UI must be adapted. Interactive does not mean live computation.

### 5.2 Tier B: curated data with a read-only API

```text
Browser -> HTTPS origin / reverse proxy
              |                    |
              v                    v
         static viewer        read-only API
                                    |
                             allowlisted release
                               /           \
                       COG assets       statistics/index

Separate offline pipeline -> validated new release -> controlled activation
```

Use a container API for dynamic COG tiles or bounded time-series queries. Keep public API processes independent of ingestion and model training.

Possible configurations:

- One container serving both static files and API: simplest origin and routing.
- Static host plus separately hosted API: better frontend availability, but additional CORS and service-health concerns.
- Institution-managed Linux host with TLS reverse proxy: useful if an administrator and durable resources are actually available.

For an inexpensive initial container, benchmark a **CPU-only viewer** before assuming a GPU is needed. Raster display and basic statistics usually do not require a GPU. ML search may have different requirements.

### 5.3 Tier C: user-submitted analysis

```text
Browser -> authenticated API -> metadata DB
                       |
                       v
                  durable queue -> worker(s) -> versioned object storage
                       ^              |
                       |--------------|
                           job updates
```

Proposed contract:

1. `POST /jobs` validates AOI, dates, product eligibility, and quota; returns `202` and a job ID.
2. `GET /jobs/{id}` returns queued/running/succeeded/failed/cancelled status.
3. Worker obtains source credentials privately and executes the pipeline.
4. Results become visible only after validation and a completed manifest.
5. The viewer loads the result release; it does not wait on a long HTTP request.

Required safeguards:

- Maximum AOI area, date span, scene count, output pixels, runtime, and simultaneous jobs.
- Per-user quotas and a global spending/concurrency ceiling.
- Idempotency keys based on normalized request, input versions, and processing version.
- Retry with backoff for transient failures; no retries for invalid science inputs.
- Worker leases/heartbeats so abandoned jobs can be recovered safely.
- At-least-once delivery handled without duplicate publication or billing-heavy duplicate work.
- A cancellation path and cleanup for partial outputs.
- Durable state outside worker-local temporary disk.

Do not deploy Redis, PostgreSQL, Kubernetes, or a GPU cluster until their responsibility is real. A single durable worker can be an appropriate first implementation.

## 6. Scientific data deployment strategy

### 6.1 Separate four data classes

| Class | Example | Policy |
|---|---|---|
| Source | Original HDF5/GeoTIFF products | Private working cache where appropriate; retain identifiers and checksums |
| Intermediate | Reprojected arrays, temporary masks | Recomputable; cleanup/retention policy |
| Analysis | Calibrated subsets, change scores, quality flags | Versioned and reproducible |
| Presentation | Tiles, simplified polygons, chart JSON | Public, compressed, optimized for interaction |

Do not commit multi-gigabyte scenes to the application Git repository. Git LFS is not automatically a cost-free public raster delivery service.

### 6.2 Select the right serving format

| Format | Appropriate use | Caution |
|---|---|---|
| COG | Large rasters, windowed reads, dynamic tiles | Needs overviews, range requests, compatible reader, and correct CORS for browser access |
| XYZ PNG/WebP | Predictable, bounded raster viewer | Tile count multiplies by dates, layers, and zoom levels; preserve meaningful transparency |
| PMTiles | Packaged vector/raster tiles with compatible client integration | Requires byte-range support; confirm encoding and viewer support |
| GeoJSON | Small boundaries, events, annotated findings | Large files block parsing/rendering; simplify or tile large collections |
| JSON | Small chart series and manifests | Not suitable for dumping a full pixel cube into browser memory |
| Zarr | Chunked multidimensional analysis/time series | Chunk layout and request count matter; not automatically supported by MapLibre |
| SQLite | Single-node metadata or frozen snapshot | Not a multiwriter object-store database |

A COG is not directly interchangeable with an XYZ tile URL in a MapLibre raster source. Use a compatible client integration or a tile service such as a restricted rio-tiler/TiTiler-based API.

For Zarr, benchmark the actual access pattern: a layout efficient for full-date maps may be poor for reading one pixel across all dates. Consider separate small point-query artifacts rather than one format for every interaction.

### 6.3 Preserve meaning, not just pixels

Each release should record:

- Product IDs and source collections; acquisition timestamps and processing timestamps.
- Product maturity/calibration status, orbit/direction, polarization, frequency, and relevant quality flags.
- CRS, resolution, extent, nodata convention, units, and radiometric quantity.
- Processing parameters, masks, threshold choices, resampling, software commit, and model hashes if applicable.
- Which date pairs are comparable and which are excluded.
- Data gaps and reasons for missing measurements.
- Licensing/attribution and known limitations.

For SAR, avoid treating all numerical differences as physical change. Preserve calibration and geometry distinctions. Beta/provisional/validated labels, when present in source metadata, must remain visible. Cross-frequency comparisons need scientific justification; a hosted difference map alone is not validation.

Never silently replace missing observations with zeros or interpolate gaps as if acquisitions existed. Keep visualization stretch consistent across dates when visual comparison depends on intensity.

### 6.4 Release structure

Example layout, proposed rather than currently implemented:

```text
releases/<release-id>/
  manifest.json
  provenance.json
  checksums.sha256
  catalog.json
  layers/<layer-id>/<date>/...
  timeseries/...
  events.geojson
  story.json
  qa/summary.json
current.json
```

Manifest essentials:

```json
{
  "schema_version": "1",
  "release_id": "demo-v1",
  "code_commit": "<full-commit-sha>",
  "created_at": "<UTC-timestamp>",
  "aoi": {"bbox": [72.0, 18.0, 73.0, 19.0], "crs": "EPSG:4326"},
  "layers": [],
  "sources": [],
  "limitations": [],
  "checksums": "checksums.sha256"
}
```

The coordinates above are illustrative, not a selected NISAR study area. Define layer metadata and reject incomplete manifests before publishing. STAC is a useful interoperable catalog option when the collection grows; it is not necessary to build a full catalog service for one demo.

Upload artifacts first, verify them, then update `current.json`. Never overwrite data files in a release already referenced by visitors. Keep the previous release for rollback.

## 7. Capacity planning: measure before renting compute

### 7.1 Raster size estimate

For an AOI approximately 50 km × 50 km at 20 m spacing:

```text
width = 50,000 / 20 = 2,500 pixels
pixels/date = 2,500 × 2,500 = 6.25 million
2 float32 bands/date = 6.25M × 2 × 4 bytes = 50 MB
24 dates = 1.2 GB uncompressed base arrays
```

This excludes quality bands, derived layers, overviews, intermediates, and source products. Compression depends on the data. A single working array is not peak memory: masks, copies, reprojection buffers, libraries, and concurrent requests add overhead.

### 7.2 Tile and transfer estimate

```text
total tile count = sum(covered tiles at each zoom) × dates × layers
stored tile bytes ≈ tile count × measured average encoded tile size
monthly transfer ≈ visits × transferred bytes per visit
```

If a measured visit transfers 15 MB, then 1,000 visits transfer about 15 GB and 10,000 visits about 150 GB. CDN caching can reduce origin transfer, but users still receive bytes and provider accounting varies. Account for aggressive timeline playback and repeated layer changes.

A full-world pyramid grows approximately fourfold per additional zoom level; a bounded AOI has a different count. Count actual intersecting tiles before generating them. Restrict map bounds and maximum zoom to scientifically useful scales.

### 7.3 Benchmark worksheet

Run this with a representative small dataset before choosing a plan:

| Measurement | Record |
|---|---|
| Target runtime | OS, architecture, Python version, dependency lock hash |
| Container build | Duration and image size |
| Application startup | Cold/warm startup time and external dependencies |
| Memory | Idle RSS, peak tile-request RSS, peak search RSS, peak processing RSS |
| Storage | Models, working cache, artifacts, DB, backup, temporary headroom |
| Tile test | Cold/warm p50 and p95 latency; error rate; requests/second |
| Interaction test | Date switching, point query, map pan under concurrent visitors |
| Browser test | Initial transfer, first useful map, memory on ordinary laptop/mobile |
| Recovery test | Restart, missing cache, failed dependency, previous-release restore |

Size from measured peak demand with explicit headroom, not a generic “2 GB is enough.” Multiple API workers can duplicate model memory and do not fix unsynchronized local indexes.

## 8. Hosting options without AWS

The following are candidate categories, not verified offers or guaranteed free entitlements.

| Option | Good fit | Questions to verify |
|---|---|---|
| GitHub Pages | Small static explorer | Published size, file limits, bandwidth policies, deployment workflow, base-path behavior |
| Cloudflare Pages / Netlify / Vercel | Static viewer with CDN | Asset limits, bandwidth, request quotas, account/payment requirements, overage behavior |
| Hugging Face Docker Space | Demonstration Python/container service | Current CPU/RAM, sleeping behavior, storage persistence, port contract, image size |
| Hugging Face dataset repository | Versioned public scientific artifacts where permitted | Redistribution terms, quotas, anonymous delivery behavior, range requests, rate limits |
| Render / Railway / similar container platform | Small API | Actual free/trial availability, sleep, RAM, persistent volume, egress, recurring price |
| University/research server | Processing or an institution-supported API | Written permission, public ingress, firewall, TLS, quotas, uptime owner, retention |
| Small rented Linux VM | Stable single-node service | Monthly cap, patching responsibility, backups, disk, transfer, firewall |
| Object store with CDN | Larger immutable artifacts | Storage/GET/egress pricing, public access policy, range/CORS support, spend controls |

GitHub Releases and dataset repositories may be useful distribution channels, but they are not automatically appropriate high-request-count tile CDNs. Test redirects, caching, range behavior, terms, and actual browser access.

### Selection scorecard

Eliminate any host that fails a hard requirement, then score remaining options:

| Criterion | Suggested weight |
|---|---:|
| Fits measured memory, storage, startup, and request demand | 25% |
| Reliability during judging, including wake-up behavior | 20% |
| Predictable affordable cost | 20% |
| Simple setup and maintenance for this team | 15% |
| Portable artifacts and easy exit/export | 10% |
| Security, accounts, backups, and recovery support | 10% |

A free tier with long sleep/wake behavior may be worse for a live demonstration than a static viewer. A paid VM may be worse than institutional hosting if nobody can maintain it.

### Account and ownership checklist

- Team-controlled repository; at least two maintainers.
- Hosting owner and recovery contact; MFA enabled.
- Confirm whether payment details are needed even for the selected tier.
- Provider subdomain initially; custom domain optional.
- Source-data account credentials held only by authorized maintainers.
- Document resource ownership, spend approval, and teardown date.
- Do not share passwords in chat or commit `.env`/`.netrc` files.

## 9. Cost model and budget controls

Use a worksheet rather than a headline “free hosting” claim:

```text
monthly cost = frontend
             + API instance-hours × instance rate
             + worker-hours × worker rate
             + stored GB-month × storage rate
             + request charges
             + billable outbound GB × egress rate
             + persistent disk / database / backups
             + optional domain / monitoring
```

A continuously running instance has roughly 730 hours per average month. A worker needed only for a release should not run continuously.

### Illustrative arithmetic—not provider quotes

Assume storage is $0.02/GB-month, outbound transfer is $0.09/GB, and a small API is $10/month:

- 10 GB stored: $0.20/month.
- 100 GB billable transfer: $9/month.
- API: $10/month.
- Subtotal: $19.20/month before requests, backups, taxes, and other charges.

At 1 TB of billable outbound transfer, the same assumed transfer rate alone is about $90. Actual providers may include transfer or price it differently. Publicly available NASA data does not make your hosting/egress free.

### Budget profiles

- **Zero-recurring-budget demo:** local processing, small public static artifacts, provider subdomain, within verified free quotas. Reduce scope if it does not fit.
- **Low-budget curated service:** CPU API plus compact data; obtain a current quote after benchmarking.
- **On-demand platform:** per-job budget, quotas, durable services, abuse controls, and an explicit operating sponsor.

Controls:

- Set usage notifications and spending limits where supported; notifications alone are not hard caps.
- Restrict output sizes, tile zooms, upload dimensions, and public compute.
- Cache immutable results and deduplicate analysis.
- Expire intermediates, incomplete uploads, abandoned jobs, and old test releases.
- Keep processing close to source data when permitted and economically useful; verify archive-specific access restrictions before assuming cross-cloud access is cheap.
- Make disabling compute possible without taking down the public story/map.

## 10. Packaging and environment reproducibility

### Viewer container

A deployable container should:

1. Use a tested Linux/Python base image, ideally pinned by digest for a release.
2. Install dependencies from the locked environment during build, not on every boot.
3. Separate lightweight serving dependencies from training/indexing dependencies where possible.
4. Run as a non-root user with a read-only application filesystem where practical.
5. Read its port from the platform contract and bind to `0.0.0.0` inside the container.
6. Load a known release and fail readiness if required artifacts are missing or incompatible.
7. Avoid browser-launch logic and sample downloads from `run.sh` at startup.
8. Expose liveness/readiness endpoints that do not trigger expensive model inference.
9. Log to stdout/stderr and stop gracefully on termination.
10. Store persistent state on explicitly durable storage, not the container layer.

Do not simply add multiple Uvicorn workers to this repository: each process has its own lock, encoder, and in-memory index. Review database writes and index synchronization before enabling multiprocess or multi-instance mutation.

### Path portability

Resolve artifact paths relative to a release root rather than a developer’s home directory. Before startup, validate:

- Every DB/catalog raster reference exists and is readable.
- CRS and band metadata match the asset.
- Model/index versions agree.
- The static frontend directory is present.
- Writable directories are limited and correctly permissioned.

For the current code, a dedicated configuration split such as `DATA_DIR`, `MODEL_DIR`, and `WEB_DIR` would be clearer than using `ORION_HOME` for all three. This is proposed work, not an existing setting.

### Model delivery

If semantic search is not needed, do not load RemoteCLIP merely to display a map. If it is needed, package/cache the exact approved weights, record checksum and license, measure load time and RAM, and use trusted serialized artifacts. Never load arbitrary user-provided model files.

## 11. Networking, caching, and public delivery

### Routing

Prefer one public origin where practical:

```text
https://<app>/          -> static viewer
https://<app>/api/...   -> API
https://<app>/assets/... -> immutable data or CDN
```

If frontend and API have different origins, allow only intended frontend origins for credentialed requests. CORS is a browser access control, not API authentication or abuse protection.

On subpath hosting such as a project site, root-relative `/api/...` and asset URLs may point to the wrong location. Test the actual deployed URL, not just localhost.

### Cache policy

- Versioned tiles/assets: long cache lifetime, for example `public, max-age=31536000, immutable`.
- Release pointer and HTML: short cache or revalidation so updates are discoverable.
- Cache keys include release, layer, date, coordinates, and rendering parameters.
- Never publicly cache user-private results or authenticated mutation responses.
- Include data version in any service-worker cache, if a service worker is introduced.

Do not alter an immutable URL when correcting science. Publish a new release and explain the correction.

### Large-asset compatibility checks

For remotely read COGs or PMTiles, verify a real byte-range response rather than relying only on an `Accept-Ranges` header:

```bash
# Replace with a public artifact URL from the selected release.
curl -sS -D - -o /dev/null -H 'Range: bytes=0-1023' 'https://<assets>/<artifact>'
```

Expect a valid `206 Partial Content` and `Content-Range` for a satisfiable range. Test appropriate `Access-Control-Allow-Origin`, exposed headers required by the client, content type, redirects, and absence of unexpected full-file content encoding. Confirm in the browser network panel that a map interaction does not download an entire large asset.

Basemaps, fonts, and external chart libraries are also dependencies. Preserve attribution and verify their licensing and service policies; do not treat public community tile servers as unlimited infrastructure.

## 12. Security and abuse resistance

### Threat model

| Risk | Example | Minimum mitigation |
|---|---|---|
| Credential leak | Earthdata token in JS, logs, image layer, or Git | Secret store/local private config; scan artifacts and history |
| Compute abuse | Repeated `/api/detect` calls | Disable publicly or require auth, quotas, and background jobs |
| Shared-state corruption | Anonymous review changes findings | Separate public read-only view from authenticated review |
| Oversized input | Huge AOI, `k`, date range, image dimensions | Strict bounds and request-size/pixel limits |
| SSRF | Tile endpoint accepts arbitrary remote raster URLs | Resolve allowlisted dataset IDs; block arbitrary URL fetching |
| Malicious upload | Decompression bomb, malformed raster/archive | Disable if unnecessary; sandbox parsing and enforce limits |
| Exposed service | Database/admin ports reachable publicly | TLS ingress only; firewall internal ports |
| Supply-chain issue | Unpinned scripts or untrusted model serialization | Locked dependencies, provenance, scans, trusted artifacts |
| Information leakage | Detailed errors reveal filesystem or secrets | Sanitized public errors, private operational logs |

For the current API, hiding buttons is insufficient. Server-side remove or deny mutation and heavy-processing routes in public mode. Assess `/api/export` too: exporting may also write audit state and can be abused through large ID lists.

Validate longitude/latitude ranges, bbox order, supported AOI bounds, valid dates, supported layers, tile zoom, result count, and maximum query length. Return explicit error responses rather than silently expanding the job.

For authenticated future features: use a maintained identity provider or framework, enforce authorization on every job/result, protect cookie-authenticated mutations against CSRF, and derive analyst identity server-side.

Minimize analytics and logs containing exact user-selected locations. Public source imagery does not make user activity non-sensitive.

## 13. CI/CD and release management

CI/CD means automated checks and controlled publication, not automatically running the entire science pipeline on every commit.

### Separate three workflows

**Code CI:**

- Install the locked test environment.
- Run syntax/lint checks and unit tests.
- Exercise API and frontend against a tiny fixture dataset.
- Check manifest schema and path portability.
- Scan for secrets and vulnerable dependencies where tooling is available.
- Build the runtime image if applicable.

**Data release pipeline:**

- Explicitly select inputs and parameters.
- Execute processing on suitable compute, not necessarily a CI runner.
- Validate units, masks, comparisons, bounds, statistics, and provenance.
- Produce checksums and an immutable release manifest.
- Upload to a staging prefix and validate from the public-serving path.

**Deployment workflow:**

- Deploy code to a preview/staging target.
- Verify the intended data release is compatible.
- Run browser/API smoke checks.
- Require maintainer approval before activating the public release.
- Record code commit, image digest if any, data release ID, and operator.

Treat the deployed unit as **(code version, data version, schema version)**. A successful code rollback is not enough if it still points to incompatible data.

### Release promotion and rollback

1. Publish release `R2` without changing `R1`.
2. Validate all required artifacts and at least one tile/chart per supported layer/date.
3. Test with a clean browser cache and an anonymous session.
4. Activate `R2` through the release pointer or deploy configuration.
5. Monitor failures and latency.
6. On regression, restore the known compatible code/data pair for `R1`.

For mutable DB schema changes, back up first and plan backward compatibility or a maintenance window. Do not assume a code revert reverses database migration.

## 14. Persistence, backup, and disaster recovery

### Distinguish reproducible from irreplaceable

- Source identifiers and processing configuration may let you recompute artifacts, but recomputation can take hours and source access may change.
- Analyst review, job history, and user annotations may not be reproducible.
- Git stores source code; it does not back up hosted databases, uploaded data, or account access.

For Tier A, keep the release bundle and checksums in two independent locations, such as the public host and a team-held archive. Preserve a portable copy that does not depend on one host’s proprietary deployment state.

For a single-node mutable SQLite deployment, use the SQLite backup API or another consistent snapshot method. Do not blindly copy a database while it is being written. Preserve DB, index, and model/data version relationships together; rebuild indexes from authoritative records when possible.

For multiple replicas or substantial concurrent writes, migrate mutable metadata to a suitable shared database and explicitly solve index synchronization. Do not put a live SQLite DB in an object bucket and call that persistence.

### Required recovery drill

On a clean directory or replacement instance:

1. Retrieve the last known-good release and verify checksums.
2. Restore configuration without exposing secrets.
3. Start the application using documented commands.
4. Verify map, date switching, chart values, provenance, and exports.
5. Record elapsed restoration time and any manual steps.

A backup is not proven until restoration succeeds.

## 15. Observability and operating procedures

### Minimum telemetry

- External availability check for the public page and one representative data request.
- HTTP latency/error rates, separated by tiles, metadata, and point queries.
- CPU, resident memory, disk use, and container restarts.
- Startup duration and readiness failures.
- Storage and outbound transfer usage.
- For Tier C: queue depth, oldest job age, failures, retries, runtime, and output size.
- Data freshness and active release ID displayed in both UI and operational logs.

Log request/job ID, release ID, duration, response status, and sanitized failure category. Avoid credentials, full uploads, and unnecessary precise user locations.

### Operational runbooks

| Symptom | First actions | Safe fallback |
|---|---|---|
| Public map blank | Check asset URLs, CORS, path prefix, tile status, layer bounds | Activate previous release |
| API unavailable | Inspect readiness/startup logs, memory limit, missing assets | Link to static curated viewer |
| Requests very slow | Check global lock contention, cold reads, cache behavior | Disable expensive interactions |
| Restart loses data | Confirm ephemeral vs persistent path | Restore known snapshot; stop writes |
| Provider quota near limit | Inspect transfer and request hotspots | Cap zoom/layers, disable compute, use budget-approved alternative |
| Source archive down | Do not block viewing on fresh downloads | Serve last release with freshness notice |
| Scientific error found | Preserve evidence, label/retract affected result | Roll back and publish correction |
| Secret exposed | Revoke/rotate first, inspect access, purge exposed deployment artifacts | Keep only secret-free viewer online |

Assign a primary and backup responder. A metric with nobody responsible for it is not an operational plan.

## 16. Deployment validation and acceptance gates

### Gate A: scientific correctness

- All displayed dates and products exist in the release catalog.
- CRS, nodata, units, polarization, and calibration metadata are correct.
- Map and chart values agree with independent sample checks.
- Change pairs satisfy the documented comparability criteria.
- Missing data, quality exclusions, uncertainty, and hypotheses are visible.
- Area calculations use an appropriate method/CRS; display values are not derived naively from degrees.

### Gate B: functional correctness

- Public URL works without maintainer cookies or authentication.
- Timeline, before/after comparison, layer selector, legend, and point/chart interaction work.
- Unsupported locations/dates produce an understandable empty state.
- Shareable view links, if offered, survive reload.
- Attribution, methodology, source links, and project repository are discoverable.
- Keyboard controls and readable contrast support the core story; information is not conveyed by color alone.

### Gate C: engineering reliability

- Cold-start and concurrency tests pass agreed targets.
- Browser does not unexpectedly download full large rasters.
- No credentials appear in bundles, requests, logs, or published artifacts.
- Unauthorized mutations and excessive requests are rejected.
- Container restart and release rollback have been tested.
- Hosted data remains present after restart/redeploy.
- Public version does not require a developer’s absolute local file paths.

### Gate D: handover

- Two maintainers can redeploy and access the account recovery process.
- Budget, expiry, owner, and fallback URL are recorded.
- README has live URL, local reproduction, dataset scope, and limitations.
- Local demo kit is tested without internet; a short walkthrough recording is available.
- Code/data/model licenses and challenge submission rules have been reviewed.

## 17. Proposed implementation roadmap for this repository

This is a dependency-ordered backlog, not an assertion that all tasks fit the remaining hackathon time.

### Phase 1: freeze the deployment contract

**Owners:** application lead + science lead.

- Choose Tier A or B based on one required end-to-end interaction.
- Confirm one available NISAR AOI/date pair before expanding scope.
- Define release schema, units, layer names, quality flags, and allowed bounds.
- Decide whether arbitrary-pixel queries and semantic search are essential.
- Set budget and select fallback strategy.

**Exit:** a tiny representative dataset loads in a proposed viewer path.

### Phase 2: create the minimal serving artifact

**Tier A:** implement an exporter for tiles/metadata/charts and adapt `web/app.js` away from runtime API dependencies. Remove or replace unsupported live search/review/detect controls. Verify actual static-host URL and base path.

**Tier B:** implement a lightweight read-only app/state loader, add health/readiness, enforce query limits, preserve same-origin routing where practical, and package tested dependencies in a container. Make the asset layout portable.

**Exit:** the application starts from a clean environment without fetching source scenes or unneeded model weights.

### Phase 3: stage data and infrastructure

- Produce the curated release, checksums, and provenance.
- Configure public read access only to approved artifacts.
- Configure TLS, caching, range/CORS behavior, and account security.
- Measure cold startup, peak memory, storage, transfer, and user interactions.
- Confirm the provider will retain the app through the judging period.

**Exit:** an anonymous external visitor can complete the core story.

### Phase 4: validate and promote

- Run acceptance gates A–D.
- Verify actual map values against local reference samples.
- Test rollback and restart.
- Tag code and record matching data release.
- Freeze the presentation version before judging rather than deploying untested last-minute changes.

**Exit:** shareable URL, backup release, local kit, owners, and operating notes.

### Phase 5: grow only on evidence

- Add scheduled ingestion if freshness matters.
- Add durable background jobs if arbitrary user analysis is required.
- Add authenticated review if shared annotations are valuable.
- Introduce shared DB/index infrastructure only when concurrency requires it.
- Scale or cache tile serving based on measured bottlenecks.

**Exit:** new capabilities have explicit operational ownership and a funded resource model.

### Suggested files to create in later implementation

```text
deploy/
  Dockerfile                 # Tier B only
  README.md                  # exact provider/runtime instructions
scripts/
  build_release.py
  validate_release.py
  smoke_deployment.py
tests/
  fixtures/tiny_release/
  test_release_contract.py
  test_public_api_limits.py  # Tier B only
```

These files are proposed, not generated by this study. Their exact names may change with the implementation.

## 18. Decision register

| Decision | Initial recommendation | Revisit when |
|---|---|---|
| Processing location | Laptop/institutional compute, separate from viewing | Fresh user-submitted jobs become required |
| Public data | Immutable curated release | New acquisitions pass validation |
| Hosting tier | Tier A if required interactions fit; otherwise lightweight Tier B | Measured requirements exceed the tier |
| Public mutations | Disabled | Authentication and durable state are implemented |
| GPU | Not required for basic viewer | Benchmarked model inference justifies it |
| Metadata DB | Static catalog or frozen snapshot | Concurrent writes/jobs become required |
| Raster delivery | Bounded tiles or COG service after testing | Tile count, transfer, or latency warrants change |
| User accounts | None for reading | Private results or authorized writes are needed |
| Custom domain | Optional | Long-term ownership and branding justify it |
| Orchestration | No Kubernetes initially | A real operational need and maintainer capacity exist |

### Open questions before procurement

1. What is the measured size of the selected NISAR subset and final release?
2. Does the first version need arbitrary point time series or only curated locations?
3. Must existing ORION semantic search remain public?
4. Which institution resources are permitted and available beyond the event?
5. Which candidate host fits measured memory, range access, persistence, and retention requirements?
6. Who owns maintenance and the allowed monthly spend after judging?
7. Which artifacts are legally redistributable under their source/model/basemap licenses?
8. Which NISAR collection versions and source access methods are actually available at implementation time?

## 19. Reusable checklist for other NASA-style projects

The same framework applies to climate dashboards, disaster maps, astronomy explorers, biodiversity tools, and scientific ML demonstrations:

- [ ] Define user interactions before selecting infrastructure.
- [ ] Separate expensive analysis from public viewing.
- [ ] Publish data artifacts with code/version/provenance compatibility.
- [ ] Choose file formats for actual access patterns.
- [ ] Benchmark a representative workload on the target environment.
- [ ] Verify hosting terms, quotas, persistence, bandwidth, and account requirements.
- [ ] Keep credentials and administrative operations out of public code paths.
- [ ] Bound all public work and implement cost controls.
- [ ] Test scientific values as well as page availability.
- [ ] Make release promotion and rollback explicit.
- [ ] Restore a backup in a clean environment before relying on it.
- [ ] Assign owners and an end-of-life plan.
- [ ] Ship a fallback that preserves the scientific story.

## 20. References and verification sources

Use primary documentation during implementation. These are starting points, not evidence that any particular current free plan or dataset capability has been verified in this study.

### Project evidence

- [`../README.md`](../README.md): existing local run workflow and resource expectations.
- [`../plan.md`](../plan.md): proposed RIVERDANCE scope and offline-precompute design.
- [`../orion/api.py`](../orion/api.py): current endpoint behavior, state loading, and locking.
- [`../orion/config.py`](../orion/config.py): data/model/web paths and scientific settings.
- [`../orion/db.py`](../orion/db.py): SQLite schema and connection handling.
- [`../web/app.js`](../web/app.js): same-origin API and dynamic raster tile dependencies.
- [`../pyproject.toml`](../pyproject.toml), [`../run.sh`](../run.sh): runtime dependencies and first-run downloads.

### Data and geospatial infrastructure

- Challenge: https://www.spaceappschallenge.org/2026/challenges/dancing-with-the-sars/
- NASA Earthdata: https://www.earthdata.nasa.gov/
- ASF documentation: https://docs.asf.alaska.edu/
- GDAL COG driver: https://gdal.org/en/stable/drivers/raster/cog.html
- STAC specification: https://stacspec.org/
- TiTiler: https://developmentseed.org/titiler/
- PMTiles: https://docs.protomaps.com/pmtiles/
- Zarr: https://zarr.readthedocs.io/

### Hosting and operational implementation

- GitHub Pages: https://docs.github.com/en/pages
- Cloudflare Pages: https://developers.cloudflare.com/pages/
- Netlify: https://docs.netlify.com/
- Vercel: https://vercel.com/docs
- Hugging Face Spaces: https://huggingface.co/docs/hub/spaces-overview
- Hugging Face Docker Spaces: https://huggingface.co/docs/hub/spaces-sdks-docker
- Render: https://render.com/docs
- Railway: https://docs.railway.com/
- FastAPI deployment concepts: https://fastapi.tiangolo.com/deployment/concepts/
- SQLite backup API: https://www.sqlite.org/backup.html
- OWASP API Security: https://owasp.org/www-project-api-security/

## Final recommendation

For RIVERDANCE, deploy a curated, scientifically documented NISAR release with a reliable public explorer. Choose static hosting if its required interactions can be implemented from artifacts; otherwise deploy a small read-only Python service and keep heavy processing elsewhere. Do not expose the existing mutable ORION service unchanged.

For NASA-style projects generally, the durable principle is: **publish a reproducible result, serve the minimum necessary computation, and design for failure, cost, and handover—not just the first successful deploy.**
