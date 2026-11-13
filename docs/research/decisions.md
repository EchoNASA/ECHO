# Research decisions — Dancing with the SARs

> Filled during the event by P3–P6 (see `docs/superpowers/research/2026-11-13-sars-research-plan.md`).
> Build plans read every *[R-decision]* value from here. Signed at the H3 gate.

## 1. Gate decisions (H3)

| Decision | Value | Why | Owner |
|---|---|---|---|
| AOI(s) + bbox | | | |
| Tracks | | | |
| Dry-reference dates | | | |
| Change types told (1–3) | | | |
| Primary polarization / band per change | | | |
| Novelty must-have ×2 | | | |
| Novelty stretch ×1 | | | |
| Cut ideas (+ reason) | | | |
| Personas ×2 | | | |
| Demo format (30 s video / ≤ 7 slides) | | | |
| Wavelength slider: S-band same-pass pairs found? (AOI, dates) | | | |
| C → S → L ladder (stretch) kept? | | | |
| Population source (GHSL 2025 / WorldPop) + licence (D7) | | | |
| `nepal_langtang` ice stretch kept? (mask check) | | | |

Thresholds (→ `dance/config.py`):

| Constant | Start value | Decided value | Evidence (experiment #) |
|---|---|---|---|
| WATER_THR_BOUNDS | (-26, -15) | | |
| FV_RISE_DB | 3.0 | | |
| CHANGE_DB | 3.0 | | |
| COH_LOW | 0.3 | | |
| STEADY_AMP_DB | 2.0 | | |
| STEP_DB | 3.0 | | |
| PULSE_DB | 4.0 | | |
| CYCLE_DB | 3.0 | | |
| LS_DIFF_DB | 3.0 | | |
| SPECKLE_PX | 5 | | |

Signed: _____ _____ _____ _____ _____ _____

### AOI candidates going into the gate (pre-researched 2026-11-13; preview-checked only)

| Key | Role | Evidence so far | Gate check (E1/E5/E7) | Keep? |
|---|---|---|---|---|
| nepal_gandak | primary | NISAR Sep 28, 1 day after record peak; flood visible in preview | | |
| nepal_rasuwa | primary (upstream) | debris brightening Aug 19 → Aug 31 in preview; steep terrain | mask share < 30 %? | |
| tonle_sap | opener | lake pulse + flooded-forest ring very clear in preview | | |
| central_valley | US | full calibrated year, field flips visible | | |
| kuttanad | local | polder-by-polder changes visible; Aug peak in outage | | |
| (fallback) upper_assam | — | Jul 10 → Jul 22 darkening visible | only if Nepal fails | |

Storage rule agreed: the build machine (own system; HPC only as fallback) holds ≤ 20 GB of NISAR data at a time (fetch → build → validate → pack → prune per AOI).

## 2. Signature table (Track A)

| Change | ΔHH | ΔHV | Coherence | L vs S | Confounders | Source |
|---|---|---|---|---|---|---|
| Open-water flood | | | | | | |
| Flooded vegetation | | | | | | |
| Erosion / deposition | | | | | | |
| Crop growth | | | | | | |
| Harvest | | | | | | |
| Forest loss / fire | | | | | | |
| Urban | | | | | | |

N3 rule review (keep / change / drop + reason):

What radar can't tell us here (R13):

## 3. Data sheet (Track B)

- L-band dates per track:
- S-band same-pass pairs (L date ↔ S date):
- GCOV mask values + meaning (from file attributes):
- GUNW coherence dataset path:
- DSWx-S1 WTR codes:
- Fetch path chosen (window read / full download) + timing:
- Measured dB (median / p5 / p95):

| Class | Date | HH | HV | n px |
|---|---|---|---|---|

## 4. People, place & story (Track C)

- Personal connections checked:
- Personas:
- Local context (with links):
- Story arc (8 chapters, 1 line each):

## 5. Competition & judging (Track D)

- Closest existing projects and their bar:
- Past winners' patterns:
- Judging checklist:
- Organiser answers (ORION reuse, pre-H0 downloads):

## 6. Experiment log

| # | Done | Numbers | Decision |
|---|---|---|---|

## SI-log (for the submission's "Use of Super Intelligence" field)

| When | Tool | Used for | Files / outputs |
|---|---|---|---|
| 2026-11-13 | Claude Code | Research summary, data availability checks, plan documents (`plan.md`, `docs/superpowers/**`) | planning docs only |
| 2026-11-13 | pi (GPT) | GitHub survey, NISAR coverage counts, rules lookup | `docs/nisar_coverage_2026-11-13.md`, `docs/spaceapps_rules_2026.md` |
