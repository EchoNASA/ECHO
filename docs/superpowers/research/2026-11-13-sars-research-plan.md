# Dancing with the SARs — Research Plan (4 people)

**Who:** P3 (science lead), P4 (data & novelty engineer), P5 (story & users), P6 (PM, competition & judging).
P1/P2 build the stable pipeline in parallel (`docs/superpowers/plans/2026-11-13-sars-00-roadmap.md`).

**Goal:** Before novelty code starts, the team owns a clear, defensible answer to five questions:
1. **Where and what?** Final AOI, the 1–3 types of change we tell, and why this place (personal connection?).
2. **What does the radar actually show there?** Measured dB signatures per surface, per polarization and band.
3. **What is new?** A novelty shortlist that no surveyed project already does, scored against the judging criteria.
4. **For whom?** Which audiences, what "actionable insight" means for each, and the story arc.
5. **What can't radar tell us?** The honest limits, which become part of the product (R13).

**Starting point (pre-researched 2026-11-13, see `docs/aoi_event_coverage_2026-11-13.md`, `docs/aoi_previews/`):**
five candidate study areas — `nepal_gandak` + `nepal_rasuwa` (primary), `tonle_sap` (opener), `central_valley` (US),
`kuttanad` (local). They passed a **preview-image** check only; the gate must confirm them on calibrated dB numbers
(E1, E5) or switch to the fallback (Upper Assam). This list was compiled with AI help as data research; the team still
owns the idea and the final choice (rules below).

**Output:** `docs/research/decisions.md` (template exists) signed off at the **H3 decision gate**. The build plans
read thresholds and choices from it (*[R-decision]* items).

**Rules that shape this plan** (`docs/spaceapps_rules_2026.md`):
- Nothing is built before Sat Nov 14 (H0). Tonight is reading only.
- *"SI should not be used to come up with your idea of how to solve the challenge."* → **The team generates and
  chooses ideas itself.** AI (Claude, GPT/pi, Gemini) may be used for lookups, summarising papers, checking facts and
  writing code later — not for proposing or picking the idea. Log every AI use in `docs/research/ai_usage_log.md` (git-ignored) for the
  submission's SI field.
- `plan.md` §5 (N1–N4, Reality Check, people exposed) was AI-drafted background. Treat it like any other prior-art input: the team brainstorms
  **first** (Step 2 below, without looking at it), then compares.

---

## 1. Timeline

| When | What | Who |
|---|---|---|
| **Tonight (Nov 13)** | Accounts (Earthdata, Bhoonidhi). Individual reading from §6 for your track (≤ 2 h). Note questions, no ideas doc yet. | all 4 |
| **H0–H0:30** | Kickoff with whole team: rules recap, AOI shortlist, roles, this plan. | all 6 |
| **H0:30–H1:00** | **Silent brainstorm** (Step 2): each person alone writes ≥ 5 idea cards. | P3–P6 |
| **H1–H2:30** | Four research tracks in parallel (§2), each with a time-boxed experiment (§4). | P3–P6 |
| **H2:30–H3** | Tracks write their section of `decisions.md`; P6 prepares the scoring sheet. | P3–P6 |
| **H3–H4** | **Decision gate** (§5) with P1/P2 present (15 min feasibility check). | all 6 |
| H4–H30 | Research turns into support: thresholds tuning (P3/P4), validation (P3), story (P5), judging/QA (P6). | P3–P6 |
| H12, H24 | Checkpoints: re-score novelty against what actually works; cut what isn't landing. | all 6 |

---

## 2. Novelty hunting method (team, H0:30–H1 and gate)

**Step 1 — Know the instrument's unique moves (inventory, 10 min, P3 leads).** Write what NISAR has that most SAR
apps don't: L-band (24 cm) penetration; **simultaneous S-band (9 cm)** over India; 12-day repeat from both
ascending and descending passes (≈ 6 days); dual-pol HH+HV everywhere, quad-pol at some sites; analysis-ready GCOV
(terrain-corrected); GUNW coherence + deformation; GOFF ice/surface velocity; free and global; first-year data, so
almost nobody has built on it yet.

**Step 2 — Silent brainstorm (30 min, individually, no AI, no `plan.md` §5).** Each person writes ≥ 5 cards:
*"For <audience>, show <change> at <place> using <NISAR capability>, so they can <action>."* Then read all cards
aloud, cluster on a board.

**Step 3 — Crossing (15 min).** Grid of `capability × gap × audience`. Gaps come from the GitHub survey
(`plan.md` §3: before/after sliders, timelines and flood masks are common; L+S comparison, change attribution with
abstention, honest confidence and NISAR-vs-Sentinel-1 continuity are missing). An idea is a candidate only if it sits
on at least one NISAR-unique capability **and** one gap.

**Step 4 — The Sentinel-1 test.** For each candidate ask: *"Could a team do this in 48 h with free Sentinel-1 instead?"*
If yes, it is not novel *for NISAR* — keep it only as table stakes.

**Step 5 — Compare with the background list.** Only now open `plan.md` §5. Merge duplicates, keep what the team still
believes in, add what the brainstorm found that the list missed.

**Step 6 — Score (at the gate).** For each shortlisted idea, 1–5 per judging criterion plus build facts:

| Idea | Impact | Creativity | Validity | Relevance (NASA data core) | Presentation | Hours to build | Risk (data/tech) | Total |
|---|---|---|---|---|---|---|---|---|

Kill criteria: needs data we can't get by H6; > 12 build-hours; validity rests on a guess we can't check; only a
specialist can understand the output.

---

## 3. Research tracks

### Track A — Physics & signatures (P3)

**Question:** For each change type at our AOI, what should HH, HV, HV/HH, coherence and L–S difference do, and what
else could produce the same signal (confounders)?

Work:
1. From the NISAR white papers (flood/wetlands, agriculture, ecosystems), the ARSET NISAR training and the Earthdata
   SAR primer (§6), fill the **signature table** in `decisions.md` §2: rows = open-water flood, flooded vegetation,
   river erosion/deposition, crop growth, harvest, forest loss/fire, urban; columns = expected ΔHH, ΔHV, coherence,
   L vs S, confounders (wind-roughened water, wet soil, crop structure, look-angle differences between tracks).
2. Decide **which polarization or ratio** best shows each change — **on land and on ice** (the challenge asks both):
   e.g. HV for vegetation volume, HH for double bounce and open water, and for ice/snow the wet-snow darkening and
   crevasse/rough-ice brightening. This becomes story chapter 2 text, and chapter 8b if `nepal_langtang` is kept.
3. Review the N3 rule table in the Phase 4 plan against your table; mark each rule *keep / change / drop* with the
   reason and a citation.

Deliverable: signature table + rule review + list of "what radar can't tell us" statements for the story (R13).

### Track B — Data reality & measurements (P4)

**Question:** Does the real data look like the physics says, and what thresholds does it support?

Work (needs one or two GCOV granules; at H0 start a window read, or download one whole granule with Vertex):
1. Confirm tracks/dates per AOI (`docs/aoi_event_coverage_2026-11-13.md`, `docs/aoi_previews/pi_kerala.md`) and
   **check S-band on Bhoonidhi** for `nepal_gandak`, `nepal_rasuwa` and `kuttanad`: list S-band GCOV dates within 1 day
   of an L-band date, and find out what ASF's `jointObservation=true` flag means. **This is the go/no-go for the
   wavelength slider** (Kuttanad is the most likely place to have S-band; check it first). No pairs anywhere → the
   slider ships disabled with its reason, and the C → L ladder (stretch) becomes the frequency story.
   Also confirm on one real Gandak file that the Sep 16 granule is really striped (keep it in `exclude_dates` if so).
2. Open one monsoon date and one November date in QGIS (≥ 4.2 reads NISAR HDF5; else rename `.h5`→`.nc`). Check the
   `mask` layer values and attributes; record them (Phase 1 Task 2 Step 6 needs this).
3. **Experiment E1** (§4): measure dB statistics on hand-drawn polygons (Gandak floodplain Sep 28 vs Oct 22; Tonle
   Sap flooded-forest ring Jul 13 vs Oct 5; Bhote Koshi valley floor Aug 19 vs Aug 31; one Kuttanad polder Aug 18 vs
   Nov 10; one Central Valley field across 6 dates).
4. Check the GCOV `mask` layer over `nepal_rasuwa`: what share of the Bhote Koshi corridor is layover/shadow? If more
   than 30 %, Rasuwa becomes a "what radar can't see" chapter only.
5. Time the first `python -m orion nisar run nepal_gandak` on the build machine (E7: fetch speed, peak disk via `nisar du`) and
   tell P1 whether window reads or the download-extract-delete fallback should be the default.

Deliverable: data sheet in `decisions.md` §3 (dates, S-band pairs, mask semantics, measured dB per class, fetch path)
and proposed thresholds for `WATER_THR_BOUNDS`, `FV_RISE_DB`, `CHANGE_DB`, `STEADY_AMP_DB`, `PULSE_DB`, `CYCLE_DB`.

### Track C — People, place & story (P5)

**Question:** Who needs this, what decision would it help, and what story makes a judge remember it in 30 seconds?

Work:
1. **Personal connection:** ask every teammate where they are from or have lived; Kerala is already in as the local
   chapter — find the teammate (or contact) who can speak to Kuttanad / Alappuzha life (R15). Any other hometown with
   good coverage can replace `central_valley` or `kuttanad` at the gate.
2. **Personas** (one paragraph each, what they would do with the map): district flood officer, farmer / crop
   insurer, park ranger (Kaziranga), teacher / student, journalist, scientist. Pick **2 primary** personas.
3. Local context per AOI, with sources (R8, credibility): Nepal — Aug 26 Rasuwa rock-ice avalanche (Langtang Lirung,
   1,450+ dead), Sep 27 Gandak record gauge (Devghat 11.94 m), Oct 11 Budhi Gandaki mudflow (ICIMOD/WMO "cascading
   hazards"); Tonle Sap — flood-pulse ecology, Sep 2026 Battambang floods; Kuttanad — below-sea-level polders,
   Thanneermukkom bund, Thottappally spillway, AC road, 2023 IIT Madras report, puncha calendar; Central Valley — crop
   calendar, groundwater/subsidence.
4. Draft the **story arc** using the 8-chapter skeleton in the Phase 3 plan (Task 4); one sentence per chapter.
5. Decide the demo format: 30 s video or ≤ 7 slides (rules allow one or the other).

Deliverable: `decisions.md` §4 (personas, local context with links, story arc, demo format).

### Track D — Competition, judging & novelty audit (P6)

**Question:** What have others already done, how will judges score us, and is our idea really different?

Work:
1. Read the GitHub survey (`plan.md` §3, full table in this repo's history/pi output) and skim 3–5 of the closest
   repos (e.g. `ASFOpenSARlab/NISAR_Cookbook`, `pixelpawnshop/sar-sentinel-1-change-detection`,
   `opera-adt/distmetrics`). Note what each does well — that is the bar for our table stakes.
2. Look at past Space Apps global winners in Earth-observation challenges (spaceappschallenge.org project pages):
   what made them win (story? live data? a clear user?).
3. Translate the 5 judging criteria into concrete checks for our project (e.g. Relevance = "NISAR data is the core
   layer in every view").
4. Organise the gate: build the scoring sheet (§2 Step 6), keep time, record decisions.
5. Ask the local organiser about ORION reuse and pre-H0 downloads (if not already answered).

Deliverable: `decisions.md` §5 (competitor notes, judging checklist), the filled scoring sheet, organiser answers.

---

## 4. Quick experiments (time-boxed, each has a pass/fail)

| # | Experiment | Owner | Time | Pass means |
|---|---|---|---|---|
| E1 | dB stats (median, p5, p95 of HH, HV) on the Track B polygons (5 AOIs, 2 dates each) | P4 | 60 min | Water HH separable from land by ≥ 5 dB (Gandak, Tonle); flooded-forest HH rise ≥ 3 dB (Tonle); debris change ≥ 3 dB (Rasuwa) → thresholds proposed; an AOI failing its check is cut or demoted |
| E2 | Speckle: std of HH in a uniform field, raw vs 5×5 mean filter | P4 | 15 min | Filtered std ≤ 1 dB → `SPECKLE_PX = 5` ok, else 7 |
| E3 | L vs S on one same-pass pair (Kuttanad first): mean L−S HH over flooded vegetation vs open water vs town | P4 (+P3) | 30 min | L−S over flooded vegetation ≥ 3 dB higher than over open water → the wavelength slider has a visible story |
| E8 | Population layer: download/verify GHSL 2025 (or WorldPop) for `nepal_gandak`; sum within the AOI vs a published district figure | P6 | 20 min | same order of magnitude → exposure numbers ship as "estimate" |
| E4 | Visual check: NISAR water vs OPERA DSWx-S1 vs Sentinel-2 on one date (Gandak Sep 28 / Oct 1) | P3 | 30 min | Same main water bodies; differences explainable (canopy, wind) |
| E7 | Disk + time dry run: `nisar run nepal_gandak` on the build machine | P1 (+P4) | 45 min | peak `nisar du` < 20 GB, run < 45 min; else switch fetch mode or shrink bboxes |
| E5 | 5 hand-picked pixels per expected move (pulse, step, cycle, steady): plot HH/HV series | P3 + P4 | 30 min | Each shape visible by eye → N2 thresholds plausible |
| E6 | Hallway test (H24): show the app to 2 non-experts for 2 min | P5 | 20 min | They can say what blue/dark means and what changed, unprompted |

Every experiment writes 3 lines into `decisions.md` §6: what was done, numbers, decision.

---

## 5. Decision gate (H3, 60 min, all 6)

Agenda:
1. (10 min) Track A + B: signatures vs measurements — do they agree? Thresholds accepted.
2. (10 min) Track C: AOI + personal connection, 2 personas, story arc.
3. (10 min) Track D: competition bar, judging checklist.
4. (20 min) Score the novelty shortlist (§2 Step 6); P1/P2 give hour estimates; pick **2 must-have + 1 stretch**.
5. (10 min) Fill `decisions.md` §1 and sign it (names). Thresholds go to P1 as a config change.

Gate outputs (required before Phase 4 starts):
- [ ] Final AOI(s), tracks and dry-reference dates
- [ ] Change types we tell (1–3) and the primary polarization/band for each
- [ ] Novelty: must-have ×2, stretch ×1, cut list with reasons
- [ ] Thresholds for every *[R-decision]* constant
- [ ] Personas ×2, story arc, demo format
- [ ] Open risks + owner (e.g. "S-band pairs missing → fallback L vs Sentinel-1 RTC, owner P4")

---

## 6. Reading list (from the challenge Resources tab + found sources)

Core (everyone, 30 min): Earthdata **Intro to SAR**
(https://www.earthdata.nasa.gov/learn/earth-observation-data-basics/sar); **NISAR StoryMaps**
(https://nisar.jpl.nasa.gov/applications/arcgis-storymaps/).

| Track | Read |
|---|---|
| A | NISAR Applications white papers (https://nisar.jpl.nasa.gov/applications/societal-benefit/) — floods, wetlands, agriculture, forests; ARSET NISAR trainings (https://appliedsciences.nasa.gov/get-involved/training); UAVSAR postcards for false-colour intuition (https://uavsar.jpl.nasa.gov/education/postcards.html) |
| B | NISAR Data User Guide (https://nisar-docs.asf.alaska.edu/) — products, HDF5 format, earthaccess/asf_search, Harmony; ASF NISAR_Cookbook (GitHub); Bhoonidhi NISAR page (https://bhoonidhi.nrsc.gov.in/NISAR/NisarProducts.html); OPERA DSWx/DIST product pages |
| C | NISAR societal-benefit pages; ICIMOD/WMO and ReliefWeb on the 2026 Nepal floods; NASA Earth Observatory "Rains Swamp the Gandak River"; Tonle Sap flood-pulse literature; Kuttanad news (The Hindu, Onmanorama, Aug 2026) and the IIT Madras report; past Space Apps winners |
| D | `plan.md` §3 + pi's GitHub survey; Space Apps Judging & Awards guide and Project Submission guide (https://www.spaceappschallenge.org/resources/) |

Partner data (optional): CSA SAR Python tutorial (https://github.com/asc-csa/Synthetic_Aperture_Radar_Tutorial),
RCM/RADARSAT-1, CONAE SAOCOM (L-band; registration).

---

## 7. Questions bank (to understand the problem in depth)

Physics: Why is open water dark but flooded forest bright? Why is HV a vegetation-volume signal? How deep into a
canopy do 24 cm vs 9 cm waves go? What does wind do to water backscatter? Why do ascending and descending passes
look different (look angle, layover)? What does low coherence mean physically?

Data: Which dates are calibrated (BETA vs PROVISIONAL vs VALIDATED)? What is in the GCOV `mask`? How large is one
granule, and how long does a window read take here? Are S-band and L-band pixels co-registered on the same grid?
What exactly do DSWx-S1 water codes mean?

Users & story: Who in Nepal/Bihar decides on flood response along the Gandak, and what map would they need on day 1
after the peak? What would a Kuttanad padasekharam committee do with a polder-by-polder water map? What would
a farmer do with a crop-cycle map? What does "actionable insight" mean for a teacher? What can't the radar tell us,
and how do we say it without losing trust?

Novelty & judging: What would a NASA judge find new about NISAR in our app in 30 seconds? Which part could only be
done with NISAR? What makes our numbers believable (validation)?

---

## 8. Working agreements

- One shared doc: `docs/research/decisions.md` (in git; P6 merges). Chat for quick questions, the doc for anything
  decided.
- Stand-ups: H3 (gate), H8, H12, H18, H24, H30 — 10 minutes, each person: done / next / blocked.
- Research → build hand-off is a **number or a sentence in `decisions.md`**, never "we discussed it". P1/P2 only
  change config values that appear there.
- Small lookups can be delegated to pi (GPT) in the herdr pane; log the use in `docs/research/ai_usage_log.md`.
