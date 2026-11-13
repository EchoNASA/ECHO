# Dancing with the SARs — Roadmap (index of phase plans)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement each phase plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extend ORION into an open-source, interactive NISAR app that turns radar time series over four study areas
into explainable maps of how the surface "dances" (water pulses, debris steps, crop cycles), compares polarizations
and NISAR's two frequencies with a **wavelength slider** (S-band 9 cm ↔ L-band 24 cm), estimates how many people lived
inside flooded areas, lets managers download the results, states a physical driver for each change or says "uncertain", and tells
the findings as a story. It must satisfy R1–R15 in `docs/challenge.md`.

**Architecture:** NISAR support is added **inside ORION** as the subpackage `orion/nisar/`. It reuses ORION's `db`
(one SQLite DB, one schema: a new `nisar_scenes` table next to `scenes`), the hash-chained `ledger`,
`ingest.sar.despeckle/to_db`, `ingest.tiler.utm_epsg`, `ingest.ingest.sha256_files`, `ingest.earthsearch.search`,
`change.gate.components`, the CLI (`python -m orion nisar …` subcommands registered in `orion/__main__.py`) and ORION's **UI look**
(header, tab bar, styles, vendored MapLibre, `h()`/`api()` helpers). **Product scope = the challenge objectives + our
new NISAR features only:** the served UI has exactly two tabs, **Dance** and **Story**; ORION's old optical features
(Search, Change, Review, Discover, RemoteCLIP/FAISS) are not part of this product — their code and model weights were
**removed** in the 2026-11-13 repo cleanup (fresh git history); only the ORION helpers listed above remain. NISAR GCOV HDF5 granules
are read **window-only** for the AOI, converted to γ0 dB, despeckled and written as one 2-band COG per date on one
20 m UTM grid per AOI. An offline `build` step precomputes products; a `pack` step writes a small uint8 **display pack**;
a `prune` step frees full-resolution files so the fetch/build machine — **the team's own build machine** (one laptop or
desktop with ≥ 16 GB RAM and ≥ 25 GB free disk) — never holds more than **20 GB** of NISAR data. The HPC is a backup
only for the download-extract-delete fallback (its network can move whole granules; venue Wi-Fi cannot). The NISAR app is `orion/nisar/api.py create_app(packs_root)`: a small torch-free FastAPI app that serves the Dance +
Story UI from display packs — the same app runs locally (`python -m orion nisar serve`) and in the public deploy.

**Tech Stack:** Python 3.12, uv; numpy, scipy, scikit-image, rasterio, rio-tiler, FastAPI (already in ORION); new:
`h5py`, `asf_search`, `earthaccess` (fetch only). Front end: ORION's vanilla JS + vendored MapLibre, Web Audio API.
pytest. `orion/nisar/` imports no torch / open_clip / faiss / sklearn at module level.

**Spec:** `docs/challenge.md` (R1–R15, event rules) + `plan.md` (objectives map, data facts, study areas, features N1–N4, team roles) +
`docs/aoi_event_coverage_2026-11-13.md`, `docs/aoi_previews/` (verified dates + preview checks) +
`docs/research/decisions.md` (research gate output; plan: `docs/superpowers/research/2026-11-13-sars-research-plan.md`).

> **Event rule gate:** no task below is executed before Sat Nov 14 2026 (H0). The research plan's H0–H3 gate must sign
> off the AOIs, the novelty shortlist and the *[R-decision]* thresholds before Phase 4 starts.

## Phase plans

| # | Plan | Delivers | Requirements | Owner |
|---|---|---|---|---|
| 1 | `2026-11-13-sars-01-foundation-ingest.md` | `orion/nisar/` scaffold + config, `nisar_scenes` table, socket-guarded tests, GCOV/GUNW reader (L + S), AOI grid + per-date COGs, registry, **disk budget**, ASF fetch (window read → download-extract-delete fallback), context layers (incl. **population**, stretch C-band), CLI | R1, R2, R5, R6 | lane A (Claude) + E; 1.7 lane D |
| 2 | `2026-11-13-sars-02-change-analytics.md` | stack reader, water + flooded vegetation, **people exposed**, frequency, dB change, season stats, events, block-wise `build`, **display `pack` + `prune`** | R3, R5, R12 | lane A (Claude) + lane C (pure modules) |
| 3 | `2026-11-13-sars-03-api-ui.md` | NISAR app (whitelisted paths, packs only) in ORION's UI look with only Dance + Story tabs; Dance: layers, real-date slider, swipe, **Reality Check** (cloudy optical vs radar), chart, dashboard with exposure, **GeoJSON/CSV downloads**; Story tab | R4, R10, R13, R14 | lane B (pi) |
| 4 | `2026-11-13-sars-04-novelty.md` | N1 **Canopy Peeler** wavelength slider (S ↔ L fade/swipe + difference; stretch C → S → L ladder), N2 Dance Card, N3 driver explainer with abstention, N4 sonification (**Play Earth's Melody**) | R5, R7, R8, R13 | lane C (pi) + lane B UI + lane D (sonify); E wiring |
| 5 | `2026-11-13-sars-05-validate-deploy-submit.md` | agreement vs OPERA DSWx-S1, findings, NISAR-app Docker deploy, security checklist, docs, submission | R9, R11, R12, R15 | lane C (5.1, 5.2) + lane B (5.3) + humans (5.4) |
| 6 | `2026-11-13-sars-06-parallel-execution.md` | **How to run phases 1–5 in parallel**: lanes A–E, file ownership, task → lane → model, waves and merge windows, herdr/pi commands, prompts | — | lane E (orchestrator) |

Stretches live inside the phase plans (C → S → L ladder, `nepal_langtang` ice, rhythm/other ideas only via the gate).
ORION's old optical/semantic-search features are out of scope.

Parallelism: see plan 06 — four coding lanes (A Claude subagents, B/C/D pi agents) plus integrator E, merge windows
at H4, H8, H12, then every 6 h; stable app on Nepal at H12. Rules for every agent: `AGENTS.md`.

## Study areas (from the 2026-11-13 coverage + preview checks; the H3 gate confirms)

| Key | Role | bbox (lon0, lat0, lon1, lat1) | Track(s) (calibrated dates) | Story | Known caveats |
|---|---|---|---|---|---|
| `nepal_gandak` | **Primary** (with Rasuwa) | 83.80, 26.85, 84.60, 27.60 | `149D_075` (11), `026A_015` | Record Gandak/Narayani flood, peak Sep 27; NISAR **Sep 28** | Sep 16 preview has stripe artifacts → `exclude_dates`; quad-pol ↔ dual-pol mode switches |
| `nepal_rasuwa` | Primary (upstream) | 85.15, 27.90, 85.50, 28.25 | `098A_016` (28, full year), `048D_074` | Aug 26 rock-ice avalanche → Bhote Koshi/Trishuli debris | steep terrain: layover/shadow; river brightening already before event |
| `tonle_sap` | **Opener** (strongest visual) | 103.55, 12.35, 104.55, 13.25 *[R: crop to lake + NW floodplain]* | `083A_008` (11, all dual-pol) | Lake pulse + flooded-forest double bounce; Sep 2026 floods | largest area (~27 Mpx) → block-wise build; 40 m display |
| `central_valley` | **US** | -120.00, 35.85, -119.30, 36.35 | `034A_020` (27, full year) | Field-by-field crop cycle; (stretch: subsidence) | preview check only; crop calendar context needed |
| `kuttanad` | **Local** chapter | 76.25, 9.25, 76.60, 9.75 | `077D_084` (12) | Below-sea-level polders: flood → pumping → puncha rice (human driver); best bet for the S-band wavelength slider (India) | Aug 1–15 flood peak inside NISAR outage; 20 MHz vs 40 MHz modes |
| `nepal_langtang` | *Stretch*: ice | 85.30, 28.15, 85.65, 28.40 | `098A_016` (28, full year) | Where the Aug 26 ice-rock mass came from; land-vs-ice polarization answer | steep terrain; kept only if its mask check passes |

Mission-wide outage **2026-07-27 → 2026-08-10** (no NISAR acquisitions): shown on every slider and in the story.
Cut order if time runs short: `kuttanad` → `central_valley` → `nepal_rasuwa`. Never cut `nepal_gandak` or `tonle_sap`.
Fallback AOI if Nepal fails the H1–H3 real-data check: Upper Assam (`040A_015`, Jul 10 → Jul 22 pair verified in preview).

## Storage lifecycle (20 GB ceiling on the build machine)

```
per AOI, one at a time:                                            peak on disk (worst case)
  fetch   window read per granule  ──(slow?)──▶ download ≤8.5 GB → cut window → delete      ≤ 8.5 GB scratch
  stack   float32 hh/hv COG per date                                 ≤ 2.2 GB (tonle_sap)
  build   products (block-wise)                                      ≤ 5.6 GB (tonle_sap)
  pack    uint8 display COGs (+40 m for large AOIs) → packs/<aoi>/   ≈ 0.2–0.6 GB per AOI
  prune   delete stack/ + products/ float layers of that AOI, keep pack + summary
```
`orion/nisar/budget.py` enforces it: every write path calls `ensure_room(bytes_needed)` first, which raises
`BudgetExceeded` naming the largest prunable directories. Worst case = Tonle Sap full-res (≈ 7.8 GB) + one scratch
granule (≤ 8.5 GB) + finished packs (≈ 2 GB) ≈ **18 GB**. Only `packs/` (≈ 1.5–2 GB total) is copied to laptops and
the deploy. Full-resolution layers can be rebuilt from the ledger-recorded granule IDs at any time.

## Data & accounts: what the humans must provide

| # | Item | Why | Where it goes | Needed by |
|---|---|---|---|---|
| D1 | Earthdata Login → `~/.netrc` **on the build machine** (and the HPC if the fallback is used) (`chmod 600`; `machine urs.earthdata.nasa.gov login … password …`) | NISAR L-band, OPERA | home dir, never in repo | Phase 1 Task 5 |
| D2 | Bhoonidhi account; S-band **GCOV** for Nepal + Kuttanad on dates within 1 day of an L-band date | N1 | `data/raw/nisar_s/<aoi>/` (counts toward budget) | Phase 4 Task 1 |
| D3 | AOI sign-off + *[R-decision]* thresholds from the gate | everything | `orion/nisar/config.py` | Phase 1 Task 1 / Phase 4 |
| D4 | Story text, photos, personal context (P5, P3) | R10, R15 | `data/nisar/<aoi>/story.json`, `web/media/` | Phase 3 Task 4 |
| D5 | Build machine → other laptops/deploy transfer for `packs/` (rsync, USB, or HF Dataset) | demo + deploy | `data/nisar/packs/` | Phase 5 Task 3 |
| D7 | Population source URL + licence verified (GHSL 2025 100 m, fallback WorldPop) | exposure | `docs/research/decisions.md` | Phase 1 Task 7 |
| D6 | Which machine is the build machine (≥ 16 GB RAM, ≥ 25 GB free, wired/stable internet if possible) | fetch + build | — | H0 |

## Global Constraints

- Python `==3.12.*`. `orion/nisar/*` imports no torch / open_clip / faiss / sklearn (they are no longer dependencies).
  Remaining ORION modules: `config`, `db`, `ledger`, `qa`, `ingest/{sar,tiler,ingest,sources,earthsearch}`,
  `change/gate`, a minimal `__main__`.
- NISAR analysis grid: one UTM zone per AOI from `orion.ingest.tiler.utm_epsg(center)`, **20 m**, north-up. This is a
  documented exception to ORION's 10 m optical grid; display packs may be 40 m for `tonle_sap` and `nepal_gandak`.
- Backscatter is NISAR GCOV **γ0 (RTC)**, float32 dB in analysis files (NaN nodata, clipped `[-35, 10]`), uint8 in
  display packs (`round((dB + 35) / 45 * 254) + 1`, 0 = nodata). Never mixed with σ0 or optical arrays.
- Pixel-level comparison only within one `(sensor, track)` stack. L vs S only through N1 on same-pass pairs
  (|Δt| ≤ 1 day). Dates listed in an AOI's `exclude_dates` never enter a stack.
- Imaging-mode changes (40 MHz ↔ 20 MHz, dual ↔ quad ↔ single-pol) are allowed inside a stack, but every product uses
  only polarizations present on all dates it compares, and the date pair is flagged `mode_change` in `summary.json`
  and in event explanations.
- NISAR thresholds live in `orion/nisar/config.py` (the NISAR counterpart of `orion/config.py`), read at call time.
- **Disk:** `NISAR_BUDGET_GB = 20` for everything under `config.NISAR_DATA` plus scratch; enforced by
  `budget.ensure_room` before every write; at most **one** raw granule on disk at any time.
- Nodata, layover/shadow and outside-footprint pixels never count as water, change, a move or a driver.
- Every test runs with sockets blocked (`tests/conftest.py`). Only `orion/nisar/fetch.py` and `orion/nisar/context.py`
  touch the network, only from the CLI.
- **Security:** URL path parameters (`aoi`, `pid`, `layer`, `date`) are looked up in an index built at startup; they are
  never joined into file paths. Tile zoom is clamped to `[6, 16]`. No `innerHTML` in `web/` for data-derived text.
  Secrets only in `~/.netrc` / env; signed browse URLs and tokens never committed.
- The NISAR app (local and deployed) makes no outbound calls, needs no secrets, and reads only `packs/`.
- Reality Check never claims simultaneity: optical and radar images always show their own real acquisition date/time.
- Every data source and reused code is listed in `docs/CREDITS.md`; AI-generated files carry
  `# Generated with AI assistance (Claude/GPT) — reviewed by <name>`.
- BETA-maturity granules are labelled "uncalibrated (BETA)" wherever they appear and excluded from numbers.
- People-exposed numbers are always rounded (hundreds) and called an "estimate" with the population source named.
- Wavelength slider: midway positions are labelled a blend; the C-band step (stretch) is always labelled as a
  different satellite with its real date.

## Review Focus (cross-phase; each line has a pinning test in the named task)

1. **AOI not covered / zero granules / one date:** readable `reason`, never a 500 or an empty "no change" map. →
   Phase 1 Task 3 `test_aoi_outside_granule_returns_none`, Phase 2 Task 5 `test_build_single_date_reason`, Phase 3
   Task 2 `test_series_outside_aoi_404`.
2. **Disk budget:** a fetch or build that would exceed 20 GB stops *before* writing, names what to prune, and leaves no
   partial raw granule behind. → Phase 1 Task 4a `test_ensure_room_refuses_and_names_dirs`, Phase 1 Task 5
   `test_fallback_deletes_raw_even_on_error`.
3. **Path traversal / unknown keys** in API routes → 404, never a file read outside `packs/`. → Phase 3 Task 2
   `test_path_traversal_rejected`.
4. **Nodata / layover** never becomes water, change, a move or a driver. → Phase 2 Task 2 `test_nodata_never_water`,
   Task 3 `test_nodata_never_changes`, Phase 4 Task 2 `test_short_series_is_nodata`.
5. **Mixed tracks, bands, maturities or excluded dates** are refused or filtered, never pooled. → Phase 2 Task 1
   `test_stack_refuses_mixed_tracks`, `test_exclude_dates_dropped`, Phase 4 Task 1 `test_pairs_only_same_pass`.
6. **Mode change between dates** (single-pol HH-only date in a dual-pol stack) never produces an HV product for that
   pair. → Phase 2 Task 5 `test_build_skips_missing_pol_and_flags_mode_change`.
7. **Ambiguous radar evidence** → `driver="uncertain"` with the reason. → Phase 4 Task 3
   `test_ambiguous_cropland_rise_abstains`.
8. **The Jul 27 – Aug 10 outage** is visible on the slider and never interpolated. → Phase 4 Task 2
   `test_change_date_uses_real_dates`, Phase 3 Task 3 manual check 3.
9. **Zero runtime network** (tests and the NISAR app). → Phase 1 Task 1 `test_network_is_blocked`, Phase 5 Task 3
   `docker run --network none`.
10. **No S-band for an AOI** shows the wavelength slider disabled with the reason, never a blank or a fake image. →
   Phase 4 Task 4 manual check. **Population sum preserved** when resampling. → Phase 1 Task 7
   `test_population_sum_preserved`.

## Risk & vulnerability register (owner checks at each stand-up)

| # | Risk / vulnerability | Likelihood → impact | Mitigation in the plans | Owner |
|---|---|---|---|---|
| V1 | Window reads too slow on the build machine's network | M → H | start fetch at H0; per-granule fallback = download-extract-delete; if many granules need it, run `nisar run` on the HPC (≈ 7 GB per granule over the network) and copy back only `packs/` | P1 |
| V2 | Preview-based AOI choice doesn't hold in calibrated dB | M → H | research E1 at H1–H3 with kill rule; Assam fallback ready | P4 |
| V3 | Disk fills on the build machine mid-fetch | M → M | `budget.ensure_room` + per-AOI `prune` | P1 |
| V13 | Build machine is also someone's dev laptop: RAM/CPU contention, sleep/Wi-Fi drops kill a long fetch | M → M | dedicate one machine; `nisar fetch` is resumable (registry skips ingested granules); run under `tmux`/`nohup`, power plugged in, sleep disabled | P1 |
| V4 | Tonle Sap doesn't fit RAM | M → M | block-wise build (2048-px row blocks) | P1 |
| V5 | S-band not released for our AOIs / not same-pass | H → M | P4 checks Bhoonidhi at the gate (Kuttanad most likely); slider shows a disabled reason; C → L ladder (stretch) works without S-band | P4 |
| V14 | Population numbers over-read as precise / wrong source resolution | M → M | sum-preserving resample test, rounded "estimate" wording, source named | P3 |
| V6 | GCOV mask semantics wrong → layover counted as change | M → H | verify `mask` attributes on a real file (Phase 1 Task 2 Step 6) before any build | P1 |
| V7 | Path traversal through tile/series routes | L → H | index-lookup only + test | P2 |
| V8 | XSS through story/event text | L → M | text nodes only + `test_web_has_no_innerhtml` | P2 |
| V9 | Earthdata credentials or signed URLs committed | M → H | `.gitignore` (`.netrc`, `data/`, `*.h5`), pre-commit grep in Phase 5 Task 4 | P6 |
| V10 | Event rules: pre-H0 work / AI-generated idea / missing disclosure | M → H | gate after H0, team-owned idea, SI-log, CREDITS (Phase 5 Task 4) | P6 |
| V11 | Corrupted / partial download | L → M | verify ASF `md5sum` before extracting (Phase 1 Task 5) | P1 |
| V12 | Deploy image pulls torch via old ORION modules | M → M | NISAR app imports only `orion.nisar.*` + reused helpers; `test_app_is_light` | P2 |

## Execution notes

- Each phase is its own plan; a phase's tests must pass before its outputs are consumed.
- `@pytest.mark.slow` tests need real granules and skip when absent. Fast suite: `uv run pytest tests/nisar -m "not slow"`.
- Commits: one per task, prefix `nisar:`; feature branch `nisar`, merge to `main` at H12, H24, H34.
- Processing order on the build machine (each AOI: fetch → build → validate → pack → prune): `nepal_gandak`, `tonle_sap`, `nepal_rasuwa`,
  `central_valley`, `kuttanad`.
- Timebox: Phases 1–3 by **H12** (stable pipeline demoable on `nepal_gandak`). Phase 4 H12–H30. First deploy H18,
  final H34. Feature freeze H34.
