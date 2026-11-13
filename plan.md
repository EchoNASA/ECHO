# NASA Space Apps 2026 — "Dancing with the SARs": project overview

> Challenge: https://www.spaceappschallenge.org/2026/challenges/dancing-with-the-sars/ (full text + R1–R15: `docs/challenge.md`)
> **Event: Sat Nov 14 – Sun Nov 15 2026. Submission closes Sun Nov 15, 23:59 local.** Project name: decided at H0.
> **Detailed plans:** build phases `docs/superpowers/plans/2026-11-13-sars-00-roadmap.md` (+ 01–05) · research plan
> `docs/superpowers/research/2026-11-13-sars-research-plan.md` · gate decisions `docs/research/decisions.md`.
> Earlier drafts (Trend Detective, RIVERDANCE) were dropped in the 2026-11-13 clean restart.

**Scope rule:** this product contains **only the challenge objectives and our new NISAR features**, built on ORION's
backend helpers and ORION's UI look. ORION's old optical features (search, optical change detection, review queue,
discovery, RemoteCLIP/FAISS) were removed from the repo on 2026-11-13; only the reused helpers remain.

---

## 0. Challenge objectives → what we build

| # | Objective (challenge text) | Our answer |
|---|---|---|
| R1 | Pick a study area (hometown welcome) | 4 places on 3 continents (§2); Kerala as the local chapter |
| R2 | Use freely available NISAR data | NISAR L-band GCOV/GUNW (ASF), S-band (ISRO Bhoonidhi) |
| R3 | Track and visualize ≥ 1 type of surface change | Flood pulses, debris deposition, flooded forest, crop cycles |
| R4 | Change-detection maps, time-series animations, dashboards | Change maps, real-date slider with play, flooded-area + people-exposed dashboard, click-a-pixel chart |
| R5 | Polarizations and frequencies | HH / HV / false colour; **Canopy Peeler** S ↔ L slider; C-band step (stretch) |
| R6 | Optical / GIS / ancillary data (population, vegetation type) | Sentinel-2, ESA WorldCover, OPERA water maps, GHSL population |
| R7 | Hypothesize physical drivers | Driver explainer (double bounce, specular, volume) that can say "uncertain" |
| R8 | Human drivers | Kuttanad polder pumping, Central Valley farming, Nepal hydropower and roads in the story |
| R9 | Future NISAR applications | Story chapter 9 + submission text |
| R10 | Storytelling in an interactive medium | Story tab (scroll chapters), 30 s video or ≤ 7 slides |
| R11 | Open source, user-friendly | MIT, public no-login app, plain-language legends |
| R12 | Present findings | Generated findings sentences with dates, km², people |
| R13 | What you see *or don't see* | "What radar can't tell us" box per chapter; outage shown honestly; abstaining explainer |
| R14 | Broad audience → actionable insights | Story for the public; Dance tab + GeoJSON/CSV downloads for managers; Reality Check for non-experts |
| R15 | Personal context | Kerala chapter with a teammate's local knowledge |
| — | "Land **and ice**" polarization question | Story chapter 2 text; `nepal_langtang` ice chapter (stretch) |

Judging: 1–5 on Impact, Creativity, Validity, Relevance (NASA data must be core), Presentation.

---

## 1. Data facts (verified 2026-11-13)

- **NISAR L-band (NASA/ASF):** HDF5 granules (~6–8.5 GB). BETA Oct 2025–Jan 2026 (uncalibrated), PROVISIONAL from
  Jun 17 2026, VALIDATED from Oct 21 2026. **Mission-wide outage Jul 27 – Aug 10 2026.** GCOV = RTC γ0, mostly dual-pol
  HH+HV; some dates quad-pol or single-pol HH. Only the AOI window is read (fsspec block cache), never whole files.
- **NISAR S-band (ISRO):** Bhoonidhi portal (account needed), from Jul 8 2026, India + selected global sites. Same HDF5
  layout (`/science/SSAR`). Availability over our places is checked at the gate.
- **OPERA:** DSWx-S1 water maps (validation), RTC-S1 C-band backscatter (stretch ladder).
- **Context:** Sentinel-2 (Earth Search), ESA WorldCover 2021, GHSL 2025 population (fallback WorldPop).

## 2. Study areas (preview-checked; confirmed at the gate)

| Place | Role | Why |
|---|---|---|
| **Tonle Sap, Cambodia** | Opener | Lake pulse + flooded-forest double bounce — the strongest visual |
| **Nepal: Rasuwa → Gandak** | Primary | Aug 26 rock-ice avalanche debris → Sep 27 record Gandak flood, imaged Sep 28 |
| **Central Valley, California** | US | Full calibrated year, field-by-field crop cycle |
| **Kuttanad, Kerala** | Local | Below-sea-level polders: flooded, pumped, planted |
| *Langtang (Nepal)* | *Stretch* | Ice source of the avalanche; land-vs-ice question |
| *Upper Assam* | *Fallback* | Only if Nepal fails the real-data check |

Evidence: `docs/aoi_event_coverage_2026-11-13.md`, `docs/aoi_previews/`.

## 3. Prior art (GitHub survey, 2026-11-13)

Common elsewhere (table stakes, not our pitch): before/after sliders, timelines, point charts, change maps, flood masks,
burn scars, "uses a foundation model". Not found in the surveyed set: L-band vs S-band comparison, change attribution
with abstention, honest confidence (masks, mode changes, outages), NISAR-vs-Sentinel-1 continuity.
Libraries: `asf_search`, `earthaccess`, rio-tiler; references: ASF `NISAR_Cookbook`, `fastice/nisarhdf` (layout only).

## 4. Product

- **Pipeline (one team machine, ≤ 20 GB on disk):** per place fetch → build → validate → pack → prune; only small uint8
  display packs (~1.5–2 GB total) go to other laptops and the deploy. HPC = network fallback only.
- **App (ORION's UI look, exactly two tabs):**
  - **Dance:** layers (HH, HV, false colour, water, flooded vegetation, change, frequency, moves, context); real-date
    slider with play and the outage gap; swipe; **Reality Check**; **Canopy Peeler**; click-a-pixel chart with
    **Play Earth's Melody**; dashboard (km² + people exposed); GeoJSON/CSV downloads.
  - **Story:** 9 chapters across the four places, each with a "what radar can't tell us" box.

## 5. New features (background list — AI-drafted; the team decides at the gate)

| ID | Feature | What it does |
|---|---|---|
| N1 | **Canopy Peeler** | Slider between NISAR S-band (9 cm) and L-band (24 cm) of the same pass; fade or swipe; "what only L-band sees" difference map; midway = labelled blend. Stretch: C-band (Sentinel-1) step, labelled as a different satellite |
| N2 | **Dance Card** | Each pixel's move — steady, pulse, step, cycle, irregular — with the real date it happened |
| N3 | **Driver explainer** | Physics-rule cause per change with the numbers used, or "uncertain" with the reason |
| N4 | **Play Earth's Melody** | Sonification of a pixel's year (pitch = HH, loudness = HV, clicks = water dates) |
| — | **Reality Check** | Optical image nearest in time to the radar pass (whatever its cloud) vs NISAR, each with its own real date and cloud %, plus "first clear optical view N days later" |
| — | **People exposed** | Estimated people inside the flooded area per date (GHSL; rounded, labelled estimate) |

Options for the gate only (not planned): quad-pol scattering-mechanism map; rhythm gauge for full-year places.

## 6. Team

| Person | Owns |
|---|---|
| P1 (agentic) | Data pipeline: fetch, build, pack/prune (Phases 1–2) |
| P2 (agentic) | App: API, Dance/Story UI, deploy (Phases 3, 5) |
| P3 | Science: radar signatures, explainer rules, validation |
| P4 | Data reality + features: E1 measurements, S-band check, Dance Card, Canopy Peeler data |
| P5 | Story, design, Play Earth's Melody, 30 s video |
| P6 | Lead: accounts, rules, organiser, QA, submission |

## 7. Timeline

Tonight: accounts and reading only (no building — event rule). H0–H3: research sprint + first fetch of Nepal.
H3: decision gate. H12: stable app on Nepal. H12–H30: new features + other places. H18: first deploy. H34: freeze.
Submit by 21:00 Sunday ("Submit for Judging", not draft).

## 8. Open checks (tonight / H0)

1. Earthdata Login (all), Bhoonidhi registration, pick the build machine (≥ 16 GB RAM, ≥ 25 GB free disk).
2. S-band same-pass pairs on Bhoonidhi (Kuttanad first) → Canopy Peeler go/no-go.
3. Organiser: is reusing ORION OK? Are data downloads before H0 OK?
4. Hugging Face Space size limits for ~2 GB of packs.
5. Population source URL + licence (GHSL / WorldPop).
