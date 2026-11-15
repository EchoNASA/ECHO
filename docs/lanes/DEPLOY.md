# Generated with AI assistance (Codex) — reviewed by Person B
# Person B — synthetic demo and deployment

## Decisions

- Bundle shipping: generate the deterministic synthetic bundle inside the image build with
  `scripts/nisar_make_demo.py --seed 20261114`. `data/` and GeoTIFF files remain ignored and are never committed.
  CI generates and validates the same bundle before the build, then checks the in-image manifest hash against it; the
  manifest contains checksums for every referenced COG and JSON file. A local check confirmed matching manifest hash
  `a5f0671d8a72660188c4ea1403855e0687041517a5f710a39feb1d2cbadb556d` for the generated and image bundles.
- Initial host candidate: Hugging Face Docker Space, port 7860. The Space expects a root file named `Dockerfile`; the
  preview workflow stages `Dockerfile.nisar` under that name. Preview publication remains manual and requires
  repository variable `HF_SPACE_ID` and secret `HF_TOKEN`.
- Current official Spaces docs report default 2 vCPU, 16 GB RAM and 50 GB ephemeral disk; a Docker Space on CPU Basic
  requires a Pro, Team or Enterprise subscription. The measured local image is 830,515,098 bytes (about 792 MiB),
  well below the documented disk capacity but still a material cold-start download. This host cannot be treated as
  free without checking the owner's plan.
- Promotion limitation: a Hugging Face Space rebuilds from source on push, so a source preview does not prove that the
  hosted image is byte-identical to the locally smoke-tested image. No public URL or production promotion is recorded.

## Release source check

- Host documentation checked 2026-11-14: [Spaces overview](https://huggingface.co/docs/hub/spaces-overview),
  [Spaces storage](https://huggingface.co/docs/hub/spaces-storage), and
  [manage Spaces](https://huggingface.co/docs/huggingface_hub/main/guides/manage-spaces).

## Implemented

- B1/B2: deterministic seeded 256×256 synthetic sequence in projected EPSG:32645, numeric two-band HH/HV COGs,
  categorical water, aggregate change/moves, summary, WGS84 event geometry, checksummed v1 bundle and explicit
  synthetic provenance. `--partial` emits raw products without summary/events/change/moves.
- B3: pinned serving-only requirements, allowlisted non-root Python 3.12 image, offline image-build generation,
  port `$PORT`/7860 and `.dockerignore` excluding secrets, native data and deployment artifacts.
- B4/B5: deploy contract tests and GitHub Actions test → generate/validate → build → `--network none` smoke pipeline;
  artifact records commit, manifest hash and image digest.

## Azure real-data startup recovery — 2026-11-15

- Root cause: `orion/nisar/serve.py` constructed the module-level ASGI app synchronously, and real mode called
  `download_real_bundle()` during import. Uvicorn therefore could not bind port 7860 until the full 3.19 GB R2
  bundle had downloaded, checksum-verified, and installed. Azure reported `ActivationFailed` because no process was
  listening during that interval; the 1.3 GB/494-file point was progress before replica termination, not evidence that
  Uvicorn had started.
- Recovery: real R2 loading now runs in one daemon worker after ASGI startup, retries failed attempts with capped
  backoff, and exposes the provider only after `download_real_bundle()` completes verification. `/healthz` stays
  independent; `/readyz` remains 503 until the provider is installed. Local real and demo startup remain eager.
- Local production image built, not published: `echo-nisar-app:20261115-r2-bootstrap`,
  image digest `sha256:e437e58304c70812aab744c4c13110a50520f60116229602421c5b51e22578d4` (871,186,051 bytes).
  An offline smoke confirmed `/healthz` 200 and `/readyz` 503 when R2 was unreachable. No Azure resource, secret,
  R2 object, or GHCR tag was changed.
- AI usage — 2026-11-15 — Codex — deferred R2 initialization, readiness/retry regression test, and production image
  smoke; reviewed by Codex, pending human review.

## Verification

- `UV_CACHE_DIR=/tmp/echo-uv-cache uv run pytest tests/nisar/test_demo.py tests/nisar/test_deploy.py -q` — 5 passed.
- Full required suite stalls on its first existing `tests/nisar/test_api.py::test_aois_lists_test_aoi` request because
  Starlette TestClient does not complete in this shell; the same issue affected a local test-client probe. The new B
  tests exercise registered endpoints directly; Docker HTTP smoke uses a real Uvicorn process over isolated loopback.
- Remaining non-TestClient backend tests: `uv run pytest tests/nisar -m "not slow" -q --ignore=tests/nisar/test_api.py --ignore=tests/nisar/test_api_provider.py --ignore=tests/nisar/test_serve.py --ignore=tests/nisar/test_contract_suite.py` — 61 passed.
- `node --test web/` — 1 passing test file. Docker build passed; isolated HTTP smoke passed for readiness, disclosure,
  AOI/availability, point series, CSV and GeoJSON exports, nontransparent PNG tile, and local MapLibre assets. Image
  size 830,515,098 bytes; runtime UID 10001. The container was built and exercised with `--network none`.
- Local smoke identifiers: image `sha256:ff73fb7aef7489d995745ae899656012fd096071a313b2eed5d7fd6e44637fb6`,
  in-image manifest SHA-256 `a5f0671d8a72660188c4ea1403855e0687041517a5f710a39feb1d2cbadb556d`. A source commit and public URL
  are not recorded because `.git` is read-only here and no hosting account/approval is configured.
- No public preview/rollback rehearsal yet; owner hosting credentials and approval are not present.

## AI usage

- 2026-11-14 — Codex — generator, bundle tests, deployment tests, container, CI, and deployment notes — reviewed by
  Person B pending human review.

## Azure Files R2 resume — 2026-11-15

- Production `ECHO_BUNDLE_ROOT` is `/mnt/echo-persist/echo-real-v1`; `Dockerfile.nisar.prod` creates that mount point
  for local runs and gives it to UID 10001. Azure Container Apps must mount the Azure Files share at
  `/mnt/echo-persist` before the revision starts.
- `download_real_bundle()` keeps the in-progress bundle in
  `/mnt/echo-persist/.echo-real-v1.r2-staging`. Each completed object is moved from a `.part` file only after byte
  size and SHA-256 match the R2 manifest. A later attempt reuses valid files, removes invalid/incomplete files and
  retries them, then atomically installs the complete verified bundle. A matching valid installed bundle is reused;
  when `ECHO_EXPECTED_DATASET_VERSION` is pinned, this cache check can also succeed without contacting R2.
- Local development retains its existing `ECHO_BUNDLE_ROOT` default and does not require an Azure Files mount.
- Storage setup (prepare a file share with enough quota for the old bundle plus staging; 10 GiB minimum recommended):

  ```bash
  az containerapp env storage set \
    --resource-group rg-echo-prod \
    --name env-echo-prod \
    --storage-name echo-persist \
    --storage-type AzureFile \
    --azure-file-account-name "$AZURE_FILE_ACCOUNT" \
    --azure-file-account-key "$AZURE_FILE_KEY" \
    --azure-file-share-name "$AZURE_FILE_SHARE" \
    --access-mode ReadWrite
  ```

- Merge this volume and mount into the existing Container App YAML, preserving its current image, R2 secret
  references, probes, ingress, and scale settings; then apply it with
  `az containerapp update --resource-group rg-echo-prod --name echo-nisar-app --yaml <merged-app.yaml>`:

  ```yaml
  properties:
    template:
      volumes:
        - name: echo-persist
          storageName: echo-persist
          storageType: AzureFile
      containers:
        - name: echo-nisar-app
          env:
            - name: ECHO_BUNDLE_ROOT
              value: /mnt/echo-persist/echo-real-v1
          volumeMounts:
            - volumeName: echo-persist
              mountPath: /mnt/echo-persist
  ```

- AI usage — 2026-11-15 — Codex — resumable Azure Files staging, checksum reuse/redownload, tests, and deploy notes —
  reviewed by Codex, pending human review.

## Handoff blockers

- Person A: the current checked-in frontend still lacks the split brief's `/dataset` bootstrap, `/availability`-driven
  controls, and persistent exact synthetic disclosure. Keep those UI edits in A's lane; after A lands, run the browser
  flow against this image and verify `Demo — synthetic radar-like data. Not NASA observations.` remains visible.
- API owner: the current `serve.py` catches provider startup errors and leaves `app = None`; please make bundle/mode
  validation fail fast at import/startup so a bad release cannot start as a broken ASGI app. Also load and exercise this
  generated bundle with `Bundle.load` and the shared renderer before release.
- API owner: on this checkout, `uv run pytest tests/nisar -m "not slow" -vv -x` stops at the first existing
  `TestClient` request (`test_api.py::test_aois_lists_test_aoi`) without completing. Please reproduce in CI and update
  the API test client/dependency setup so the suite terminates reliably; B's direct endpoint tests and container HTTP
  smoke pass independently.
- Owner must supply the Hugging Face Space and credentials before preview/public release. Verify current hosting limits
  against primary platform documentation at that time.
- Workspace `.git` is read-only, so this lane could not create `work/prototype-demo-deploy` or a task commit.
