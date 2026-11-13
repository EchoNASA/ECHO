# Dancing with the SARs — Phase 5: Validation, Findings, Deploy & Submission Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prove the maps are believable (agreement with OPERA DSWx-S1 and Sentinel-2), turn products into stated
findings with numbers, deploy a public no-login app, and produce every submission field (≤ 30 s video or ≤ 7 slides,
references, SI disclosure) before the deadline.

**Architecture:** `orion/nisar/validate.py` compares our water masks with OPERA DSWx-S1 on the nearest date;
`orion/nisar/findings.py` turns `summary.json` + `events.geojson` + `validation.json` into plain sentences reused by the
story, README and submission. Deployment = Docker image with `orion/nisar/` + `web/` + `deploy/data/` on a Hugging Face
Space (free CPU). Docs live in `docs/`.

**Tech Stack:** numpy, rasterio; Docker; Hugging Face Spaces; Markdown.

**Spec:** roadmap; `docs/challenge.md` R9, R11, R12, R15 + event rules; `docs/spaceapps_rules_2026.md`.

## Global Constraints

See roadmap. Phase-specific:
- Validation numbers are labelled "agreement with OPERA DSWx-S1 (C-band, a different sensor)" — never "accuracy".
- The image installs only: `fastapi uvicorn rasterio rio-tiler numpy scipy scikit-image pyproj` (+ stdlib; scipy and
  scikit-image because `orion.nisar` reuses `orion.ingest.sar` / `orion.change.gate`). No torch, faiss, h5py,
  asf_search, earthaccess.
- Deployed data = `data/nisar/packs/` only (≈ 1.5–2 GB for 5 AOIs, uint8, 20/40 m). `nisar pack` warns above 2 GB.
  P6 checks the current Hugging Face Space storage/LFS limits at H0; if the packs don't fit, host `packs/` in a public
  HF Dataset and set `NISAR_PACKS_URL` so the NISAR app reads COGs by HTTP range (still our own hosting, no NASA calls).
- Validation and findings run on the **build machine before `prune`** (they need full-res water masks); their JSON outputs are
  copied into the pack. `nisar run <aoi>` order becomes fetch → build → validate → findings → pack → prune.
- Submission deadline: **Sun Nov 15 23:59 local**; target submit by **21:00**. Feature freeze H34.

## Review Focus (this phase)

1. No DSWx date within 6 days → that date is skipped with a reason, not compared to a far date. Test: Task 1
   `test_nearest_respects_max_days`.
2. Nodata in either map is excluded from agreement. Test: Task 1 `test_agreement_ignores_nodata`.
3. Findings never cite BETA dates or numbers from an empty product. Test: Task 2 `test_findings_skip_beta_and_empty`.
4. The deployed app imports nothing heavy and works offline. Tests: Phase 3 Task 2 `test_app_is_light`, Task 3
   `test_app_serves_packs_only` + `docker run --network none`.
6. No secret, signed URL or raw granule is ever committed or baked into the image. Task 4 security checklist.
5. Every submission field is filled and every link opens without login. Task 4 checklist.

## File Structure

```
orion/nisar/validate.py   nearest(), agreement(), validate()
orion/nisar/findings.py   findings()
orion/nisar/cli.py   + `validate`, `findings` subcommands
Dockerfile.nisar  requirements-deploy.txt  .dockerignore
docs/CREDITS.md  docs/SUBMISSION.md  docs/DEMO_SCRIPT.md  README.md (new "Dancing with the SARs" section on top)
tests/nisar/test_validate.py test_findings.py test_deploy.py
```

---

### Task 1: Agreement with OPERA DSWx-S1

**Files:**
- Create: `orion/nisar/validate.py`, `tests/nisar/test_validate.py`; Modify: `orion/nisar/config.py`, `orion/nisar/cli.py`

**Interfaces:**
- Consumes: `products/<pid>/water/<date>.tif`, `context/dswx_<YYYYMMDD>.tif` (Phase 1 Task 7).
- Produces:
  ```python
  DSWX_WATER = (1,)        # config; verified codes recorded in docs/research/decisions.md (Phase 1 Task 7)
  DSWX_NODATA = (250, 251, 252, 253, 254, 255)   # config; verify against the product spec
  nearest(date: str, candidates: list[str], max_days: int = 6) -> str | None
  agreement(ours: np.ndarray, ref: np.ndarray) -> dict
      # ours uint8 (1/0/255), ref DSWx codes; -> {"iou", "precision", "recall", "n"} over pixels valid in both;
      # all None when n == 0
  validate(aoi_dir: Path, pid: str) -> list[dict]     # writes products/<pid>/validation.json; one row per our date:
      # {"date", "dswx_date" | None, "iou", "precision", "recall", "n", "reason" | None}
  ```
  CLI: `nisar validate <aoi> --product <pid>` prints a table; `nisar run` calls it before `pack` (see constraints).

- [ ] **Step 1: Failing tests**
```python
import numpy as np
from orion.nisar.validate import nearest, agreement

def test_nearest_respects_max_days():
    assert nearest("2026-08-15", ["2026-08-10", "2026-08-30"]) == "2026-08-10"
    assert nearest("2026-08-15", ["2026-08-01", "2026-08-30"]) is None

def test_agreement_ignores_nodata():
    ours = np.array([1, 1, 0, 0, 255, 1], np.uint8)
    ref = np.array([1, 0, 0, 1, 1, 255], np.uint8)
    a = agreement(ours, ref)
    assert a["n"] == 4 and a["precision"] == 0.5 and a["recall"] == 0.5 and abs(a["iou"] - 1 / 3) < 1e-9

def test_agreement_empty():
    assert agreement(np.array([255], np.uint8), np.array([1], np.uint8))["iou"] is None
```
- [ ] **Step 2: Run → FAIL.** - [ ] **Step 3: Implement.** - [ ] **Step 4: Run → PASS (3).**
- [ ] **Step 5: Real run (P3, by H20):** `python -m orion nisar validate nepal_gandak --product NISAR_L_149D_075`. Expect lower agreement under
  vegetation (L-band sees flooded forest that C-band DSWx misses) — that difference is a *finding* for the story,
  not a bug. Write 3 bullet observations into `docs/research/decisions.md`.
- [ ] **Step 6: Commit** — `git commit -m "nisar: agreement with OPERA DSWx-S1"`

---

### Task 2: Findings generator

**Files:**
- Create: `orion/nisar/findings.py`, `tests/nisar/test_findings.py`; Modify: `orion/nisar/cli.py`

**Interfaces:**
- Produces: `findings(summary: dict, events: dict, validation: list[dict] | None = None) -> list[str]`, in this
  order, each only if its data exists and is non-BETA:
  1. f"Open water peaked on {date}: {km2:.1f} km², {ratio:.1f}× the {dry_date} level."
  2. f"{fv_km2:.1f} km² of vegetation stood in water on {date} (flooded forest/grass/crops seen by L-band)."
  3. Top 3 events by area: f"{area:.2f} km² {driver} between {date_a} and {date_b} ({mechanism})" — `uncertain`
     events are reported as f"… unexplained change ({cant_tell})".
  3b. Exposure (only if `exposed_pop` exists): f"About {round(n, -2):,.0f} people lived inside the area under water on
     {date} (estimate from GHSL 2025 population)." — rounded to hundreds, always called an estimate.
  4. Moves share (if `moves` stats in summary): f"{pct:.0f}% of the area danced a seasonal pulse; {pct2:.0f}% changed
     for good (step)."
  5. Validation: f"Our water maps agreed with OPERA DSWx-S1 (Sentinel-1) at IoU {median:.2f} on {n} dates; most
     disagreement was under vegetation." (the "under vegetation" clause only if `fv_km2` > 0)
  CLI: `findings <aoi> --product <pid>` prints them and writes `products/<pid>/findings.json`.
  (`moves_pct` comes from Phase 4 Task 2; skip sentence 4 when it is absent.)

- [ ] **Step 1: Failing tests** `test_findings_exposure_rounded_and_labelled` (exposed_pop [120, 15430, 900] → sentence
  contains "15,400 people" and "estimate"), `test_findings_peak_and_ratio` (synthetic summary with water_km2 [1, 10, 3], dry ref
  date with 2 → sentence 1 says 5.0×), `test_findings_skip_beta_and_empty` (BETA peak date ignored; `fv_km2` None →
  no sentence 2), `test_uncertain_event_reported_with_cant_tell`.
- [ ] **Step 2: Run → FAIL.** - [ ] **Step 3: Implement.** - [ ] **Step 4: Run → PASS (4).**
- [ ] **Step 5:** P5 copies the real findings into `story.json` chapters 3–6 and the submission summary.
- [ ] **Step 6: Commit** — `git commit -m "nisar: findings sentences"`

---

### Task 3: Deploy the NISAR app (Docker → Hugging Face Space)

**Files:**
- Create: `Dockerfile.nisar`, `requirements-deploy.txt`, `.dockerignore`, `tests/nisar/test_deploy.py`

**Interfaces:**
- Consumes: `create_app`, module-level `orion.nisar.api:app` (Phase 3 Task 2), `data/nisar/packs/` (Phase 2 Task 6).
- `requirements-deploy.txt`: `fastapi uvicorn rasterio rio-tiler numpy scipy scikit-image pyproj` (pinned to the
  versions in `uv.lock`).
- `Dockerfile.nisar`: `python:3.12-slim`; `pip install -r requirements-deploy.txt`; `COPY orion/ /app/orion/`,
  `COPY web/ /app/web/`, `COPY data/nisar/packs/ /app/data/nisar/packs/`; `ENV NISAR_DATA=/app/data/nisar
  ORION_HOME=/app`; non-root `USER 1000`; `CMD uvicorn orion.nisar.api:app --host 0.0.0.0 --port 7860`.
- `.dockerignore`: `data/**` except `data/nisar/packs/**`, `models/`, `*.h5`, `.netrc`, `.git`, `deploy/`, `tests/`.

- [ ] **Step 1: Failing test** — `tests/nisar/test_deploy.py`
```python
from fastapi.testclient import TestClient

def test_app_serves_packs_only(tmp_path, monkeypatch, packed_aoi):    # fixture from tests/nisar/test_api.py
    from orion.nisar.api import create_app
    c = TestClient(create_app(packed_aoi))
    assert c.get("/api/nisar/aois").status_code == 200
    assert c.get("/api/scenes").status_code == 404              # old ORION routes are not part of this product
```
- [ ] **Step 2: Run → FAIL → implement anything missing → PASS.**
- [ ] **Step 3: Build + run locally with no network:**
  `docker build -f Dockerfile.nisar -t orion-nisar . && docker run --rm -p 7860:7860 --network none orion-nisar`,
  then `curl -s localhost:7860/api/nisar/aois` → the 5 AOIs; open http://localhost:7860 → Dance + Story tabs only.
  `docker image ls orion-nisar` → note the size in `docs/research/decisions.md`.
- [ ] **Step 4: Publish (P6, first at H18, final at H34):** a separate HF Space repo (Docker SDK) containing
  `Dockerfile.nisar`, `orion/`, `web/` and `data/nisar/packs/` tracked with Git LFS (`*.tif`), or the HF-Dataset
  fallback (constraints). This repo keeps ignoring `data/`. Open the public URL in a private window — no
  login, tiles load, story scrolls.
- [ ] **Step 5: Commit** — `git commit -m "nisar: app deploy image"`

---

### Task 4: Docs, credits, submission pack

**Files:**
- Create: `docs/CREDITS.md`, `docs/SUBMISSION.md`, `docs/DEMO_SCRIPT.md`; Modify: `README.md`, `LICENSE` (MIT, if absent)

Content requirements (checklist = the verification):
- [ ] **README** top section: what it is (2 lines), live URL, screenshot/GIF, how to run (`uv run python -m orion nisar
  fetch|build|serve`), data sources, licence, "built during NASA Space Apps 2026 (Nov 14–15)" and what pre-existing
  ORION code was reused.
- [ ] **CREDITS.md**: NASA/JPL NISAR + ASF DAAC (with dataset DOIs/short names used), ISRO/NRSC Bhoonidhi S-band,
  OPERA DSWx-S1 (PO.DAAC), OPERA RTC-S1 (if the C-band ladder ships), GHSL GHS-POP 2025 or WorldPop (CC BY 4.0), ESA WorldCover 2021 (CC-BY 4.0), Copernicus Sentinel-2 (Earth Search), ORION repo URL +
  licence, `fastice/nisarhdf` (layout reference only), libraries; every photo/media credit from the story.
- [ ] **SUBMISSION.md** — one heading per form field, filled: Project Name; High-Level Project Summary (≤ 150 words,
  uses 2 findings); Link to Project Demo; Link to Final Project; Detailed Project Description (what, how, benefits,
  tools, R1–R15 mapping as a table); **Use of Super Intelligence** (which tools, for what, which files carry the AI
  header comment); NASA Data (list); Space Agency Partner Data (ISRO) & Other References.
- [ ] **DEMO_SCRIPT.md** — choose ONE: 30 s video shot list (0–5 s Tonle Sap breathing animation with the flooded
  forest lighting up; 5–10 s the Canopy Peeler sweeping S → L and revealing water under the trees (if S-band
  shipped) — otherwise the Reality Check (clouded optical vs radar, real dates); 10–15 s Nepal: debris step + Gandak
  flood the day after the peak, click a
  pixel → chart + move + sound; 15–25 s driver explanation incl. an abstention; 25–30 s title + URL), English
  subtitles; OR ≤ 7 slides (title, problem, data, method, 2 findings, novelty, future applications R9). AI-generated
  imagery watermarked; no NASA logos in generated media.
- [ ] Future applications (R9) paragraph: e.g. debris-flow / glacial-hazard watch for Himalayan valleys
  (Rasuwa-type events), flood-under-canopy alerts (Tonle Sap, Chitwan), polder water management for Kuttanad,
  field-level crop calendars for insurance (Central Valley), L+S biomass monitoring; and what the app does not cover
  yet: deforestation/fire, earthquake and subsidence motion (GUNW), soil moisture (NISAR SME2) — present in story
  chapter 9 and SUBMISSION.md.
- [ ] **Security checklist (P6 + P2, before every publish):**
  - `git grep -nE "urs\.earthdata|password|Signature=|Key-Pair-Id|Authorization|token" -- . ':!docs/superpowers'`
    returns nothing; `git ls-files | grep -E "\.h5$|\.netrc|^data/"` returns only `data/nisar/packs/**` (if LFS).
  - `.netrc` exists only on the build machine / HPC (`chmod 600`), never in the repo or the image; no HF write token in the repo or the image (`docker history`).
  - NISAR app: runs as non-root, `--network none` works, no CORS middleware, zoom clamp + path-whitelist tests green.
  - `uv run pytest tests/nisar -q` green on the commit being deployed.
- [ ] **Final check (P6, by 21:00 Sun):** every link opens in a private window; form submitted with
  "Submit for Judging" (not draft); screenshot of the confirmation in `docs/`.
- [ ] Commit — `git commit -m "nisar: docs, credits, submission pack"`

## Phase exit check

Public URL works without login and without network calls; `docs/SUBMISSION.md` complete; project submitted.
