# NISAR candidate-event acquisition audit

Query timestamp (UTC): 2026-11-13T08:59:46.872021+00:00

## Scope, definitions and limitations
- This is an ASF catalogue/temporal-coverage audit, not confirmation that these named events occurred on the supplied dates, or that any raster contains a detectable impact. Event dates/coordinates are supplied by the task and have not been independently verified.
- The task supplies only start/end dates, not a separate event_peak_end. I use its supplied end date as event_peak_end; inclusive day intervals in UTC.
- Each point was queried anonymously using dataset=NISAR, processingLevel=GCOV, intersectsWith=POINT(lon lat), output=geojson. GCOV queries cover the entire indexed record. The displayed date lists cover [start−60 days, end+60 days]. Exact replay URLs and output=count cross-checks are in results/events/queries.json.
- All 18 GeoJSON responses match the corresponding ASF output=count result (no observed truncation). Counts are catalogue granules, NOT unique acquisitions: PR/UR copies, processing versions and mode variants may duplicate dates. Distinct dates are also counted below.
- Track/frame key TTTA_FFF = zero-padded pathNumber + A/D flight direction + frameNumber; tracks and frames are never merged for a before/after comparison.
- Maturity is read from collectionName: BETA, PROVISIONAL, or the unsuffixed validated collection; UR identifies productionConfiguration=UR, an urgent-response stream, NOT a maturity level. UR is kept separate and never alone treated as a calibrated side. CRIDs are shown to expose processing differences.
- For each track, LAST before and FIRST on/after use acquisition calendar dates, not publication/processing dates. If a date has multiple versions, prefer VALIDATED, then PROVISIONAL, then BETA, then UR; prefer production P CRID to experimental X when otherwise tied.
- CLEAN = a same-track/frame pre-start and on/after-start pair, gap ≤12 calendar days, both PROVISIONAL/VALIDATED. PARTIAL = a pair exists but fails that condition. MISSED = no onset-bracketing pair. CLEAN is only the requested metadata criterion: it is not proof of scientific suitability; peak coverage and polarization/mode stability are separately reported.
- GUNW queries, for the three flagged candidates only, use the expanded event window. ASF temporal intersection can return an interferogram whose reference/secondary interval overlaps the query bounds; these are counts of returned GUNW granules, not necessarily event-straddling interferograms. Their actual date pairs are listed below.
- Footprint intersects a point does not establish valid pixels, full debris/burn/flood coverage, coherence, correct event timing, or calibrated inter-mode comparability. Confirm masks, QA, common frequency/channel, geometry and CRID before analysis. DHDH, QPDH and SHSH are filename polarization-mode codes, not interchangeable measurements.
- General NISAR context: https://nisar-docs.asf.alaska.edu/availability-overview documents the 2026-07-27..2026-08-10 mission data gap, provisional/validated releases, and calibration cautions. Validated L0–L2 covers acquisitions from 2026-10-21; do not retroactively call earlier provisional files validated.

## Per-event, per-track inventory

### 1. Jorhat
- Point: `94.21, 26.75`; supplied event/peak interval: **2026-07-19..2026-08-10**; expanded inventory: **2026-05-20..2026-10-09**.
- GCOV whole-record total: **32 granules**, 23 distinct UTC dates across tracks; indexed extent: 2026-06-16..2026-11-07.
- [Replay GCOV query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%2894.21+26.75%29&output=geojson).
- GUNW: not queried (not requested for this candidate).

#### 040A_015
- GCOV whole-record count: **17 granules / 12 distinct dates**. Expanded-window GCOV: **11 granules**.
- LAST before start: **2026-07-10 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-07-22 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-07-22**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-16 PROVISIONAL/DHDH [P05023]
  - 2026-06-28 PROVISIONAL/DHDH [P05023]
  - 2026-07-10 PROVISIONAL/DHDH [P05023]
  - 2026-07-10 UR/DHDH [P05023]
  - 2026-07-22 PROVISIONAL/DHDH [P05023]
  - 2026-07-22 UR/DHDH [P05023]
  - 2026-08-15 PROVISIONAL/DHDH [P05023]
  - 2026-08-27 PROVISIONAL/DHDH [P05023]
  - 2026-09-08 PROVISIONAL/DHDH [P05023]
  - 2026-09-20 PROVISIONAL/DHDH [P05023]
  - 2026-10-02 PROVISIONAL/DHDH [P05023]

#### 163D_075
- GCOV whole-record count: **15 granules / 11 distinct dates**. Expanded-window GCOV: **9 granules**.
- LAST before start: **2026-07-07 PROVISIONAL/QPDH (P05023)**; FIRST on/after start: **2026-07-19 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-07-19**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- **Polarization MODE CHANGE across pair**: compare only a demonstrably common frequency/channel after checking bandwidth, RTC and quality; do not subtract unlike polarizations.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-25 PROVISIONAL/DHDH [P05023]
  - 2026-07-07 PROVISIONAL/QPDH [P05023]
  - 2026-07-19 PROVISIONAL/DHDH [P05023]
  - 2026-08-12 PROVISIONAL/DHDH [P05023]
  - 2026-08-24 PROVISIONAL/QPDH [P05023]
  - 2026-09-05 PROVISIONAL/DHDH [P05023] ×2
  - 2026-09-17 PROVISIONAL/QPDH [P05023]
  - 2026-09-29 PROVISIONAL/DHDH [P05023]

**Interpretation:** the three nearby Assam points return identical track/frame acquisition inventories, not three independent demonstrations. The Jul 10→Jul 22 ascending pair is a calibrated same-mode 12-day pair; the Jul 19 descending pass is also inside the supplied event interval but changes QPDH→DHDH mode.

### 2. Sivasagar
- Point: `94.64, 26.98`; supplied event/peak interval: **2026-07-19..2026-08-10**; expanded inventory: **2026-05-20..2026-10-09**.
- GCOV whole-record total: **32 granules**, 23 distinct UTC dates across tracks; indexed extent: 2026-06-16..2026-11-07.
- [Replay GCOV query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%2894.64+26.98%29&output=geojson).
- GUNW: not queried (not requested for this candidate).

#### 040A_015
- GCOV whole-record count: **17 granules / 12 distinct dates**. Expanded-window GCOV: **11 granules**.
- LAST before start: **2026-07-10 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-07-22 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-07-22**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-16 PROVISIONAL/DHDH [P05023]
  - 2026-06-28 PROVISIONAL/DHDH [P05023]
  - 2026-07-10 PROVISIONAL/DHDH [P05023]
  - 2026-07-10 UR/DHDH [P05023]
  - 2026-07-22 PROVISIONAL/DHDH [P05023]
  - 2026-07-22 UR/DHDH [P05023]
  - 2026-08-15 PROVISIONAL/DHDH [P05023]
  - 2026-08-27 PROVISIONAL/DHDH [P05023]
  - 2026-09-08 PROVISIONAL/DHDH [P05023]
  - 2026-09-20 PROVISIONAL/DHDH [P05023]
  - 2026-10-02 PROVISIONAL/DHDH [P05023]

#### 163D_075
- GCOV whole-record count: **15 granules / 11 distinct dates**. Expanded-window GCOV: **9 granules**.
- LAST before start: **2026-07-07 PROVISIONAL/QPDH (P05023)**; FIRST on/after start: **2026-07-19 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-07-19**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- **Polarization MODE CHANGE across pair**: compare only a demonstrably common frequency/channel after checking bandwidth, RTC and quality; do not subtract unlike polarizations.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-25 PROVISIONAL/DHDH [P05023]
  - 2026-07-07 PROVISIONAL/QPDH [P05023]
  - 2026-07-19 PROVISIONAL/DHDH [P05023]
  - 2026-08-12 PROVISIONAL/DHDH [P05023]
  - 2026-08-24 PROVISIONAL/QPDH [P05023]
  - 2026-09-05 PROVISIONAL/DHDH [P05023] ×2
  - 2026-09-17 PROVISIONAL/QPDH [P05023]
  - 2026-09-29 PROVISIONAL/DHDH [P05023]

**Interpretation:** the three nearby Assam points return identical track/frame acquisition inventories, not three independent demonstrations. The Jul 10→Jul 22 ascending pair is a calibrated same-mode 12-day pair; the Jul 19 descending pass is also inside the supplied event interval but changes QPDH→DHDH mode.

### 3. Golaghat
- Point: `93.97, 26.52`; supplied event/peak interval: **2026-07-19..2026-08-10**; expanded inventory: **2026-05-20..2026-10-09**.
- GCOV whole-record total: **32 granules**, 23 distinct UTC dates across tracks; indexed extent: 2026-06-16..2026-11-07.
- [Replay GCOV query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%2893.97+26.52%29&output=geojson).
- GUNW: not queried (not requested for this candidate).

#### 040A_015
- GCOV whole-record count: **17 granules / 12 distinct dates**. Expanded-window GCOV: **11 granules**.
- LAST before start: **2026-07-10 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-07-22 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-07-22**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-16 PROVISIONAL/DHDH [P05023]
  - 2026-06-28 PROVISIONAL/DHDH [P05023]
  - 2026-07-10 PROVISIONAL/DHDH [P05023]
  - 2026-07-10 UR/DHDH [P05023]
  - 2026-07-22 PROVISIONAL/DHDH [P05023]
  - 2026-07-22 UR/DHDH [P05023]
  - 2026-08-15 PROVISIONAL/DHDH [P05023]
  - 2026-08-27 PROVISIONAL/DHDH [P05023]
  - 2026-09-08 PROVISIONAL/DHDH [P05023]
  - 2026-09-20 PROVISIONAL/DHDH [P05023]
  - 2026-10-02 PROVISIONAL/DHDH [P05023]

#### 163D_075
- GCOV whole-record count: **15 granules / 11 distinct dates**. Expanded-window GCOV: **9 granules**.
- LAST before start: **2026-07-07 PROVISIONAL/QPDH (P05023)**; FIRST on/after start: **2026-07-19 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-07-19**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- **Polarization MODE CHANGE across pair**: compare only a demonstrably common frequency/channel after checking bandwidth, RTC and quality; do not subtract unlike polarizations.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-25 PROVISIONAL/DHDH [P05023]
  - 2026-07-07 PROVISIONAL/QPDH [P05023]
  - 2026-07-19 PROVISIONAL/DHDH [P05023]
  - 2026-08-12 PROVISIONAL/DHDH [P05023]
  - 2026-08-24 PROVISIONAL/QPDH [P05023]
  - 2026-09-05 PROVISIONAL/DHDH [P05023] ×2
  - 2026-09-17 PROVISIONAL/QPDH [P05023]
  - 2026-09-29 PROVISIONAL/DHDH [P05023]

**Interpretation:** the three nearby Assam points return identical track/frame acquisition inventories, not three independent demonstrations. The Jul 10→Jul 22 ascending pair is a calibrated same-mode 12-day pair; the Jul 19 descending pass is also inside the supplied event interval but changes QPDH→DHDH mode.

### 4. Kuttanad
- Point: `76.4, 9.45`; supplied event/peak interval: **2026-08-01..2026-08-15**; expanded inventory: **2026-06-02..2026-10-14**.
- GCOV whole-record total: **32 granules**, 25 distinct UTC dates across tracks; indexed extent: 2025-11-18..2026-11-10.
- [Replay GCOV query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%2876.4+9.45%29&output=geojson).
- GUNW: not queried (not requested for this candidate).

#### 077D_084
- GCOV whole-record count: **20 granules / 13 distinct dates**. Expanded-window GCOV: **13 granules**.
- LAST before start: **2026-07-25 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-08-18 PROVISIONAL/DHDH (P05023)**; gap: **24 days**.
- Date(s) within event/peak interval: **NONE**. Calibrated both sides: **YES**. Temporal verdict: **PARTIAL**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-19 PROVISIONAL/DHDH [P05023]
  - 2026-07-01 PROVISIONAL/DHDH [P05023]
  - 2026-07-13 PROVISIONAL/DHDH [P05023]
  - 2026-07-25 PROVISIONAL/DHDH [P05023]
  - 2026-08-18 PROVISIONAL/DHDH [P05023]
  - 2026-08-30 PROVISIONAL/DVNA [P05023]
  - 2026-08-30 PROVISIONAL/QPDH [P05023]
  - 2026-09-11 PROVISIONAL/DVNA [P05023]
  - 2026-09-11 PROVISIONAL/QPDH [P05023]
  - 2026-09-23 PROVISIONAL/DVNA [P05023]
  - 2026-09-23 PROVISIONAL/QPDH [P05023]
  - 2026-10-05 PROVISIONAL/DVNA [P05023]
  - 2026-10-05 PROVISIONAL/QPDH [P05023]

#### 113A_006
- GCOV whole-record count: **12 granules / 12 distinct dates**. Expanded-window GCOV: **7 granules**.
- LAST before start: **2026-07-04 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-08-21 PROVISIONAL/DHDH (P05023)**; gap: **48 days**.
- Date(s) within event/peak interval: **NONE**. Calibrated both sides: **YES**. Temporal verdict: **PARTIAL**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-22 PROVISIONAL/DHDH [P05023]
  - 2026-07-04 PROVISIONAL/DHDH [P05023]
  - 2026-08-21 PROVISIONAL/DHDH [P05023]
  - 2026-09-02 PROVISIONAL/DHDH [P05023]
  - 2026-09-14 PROVISIONAL/DHDH [P05023]
  - 2026-09-26 PROVISIONAL/DHDH [P05023]
  - 2026-10-08 PROVISIONAL/DHDH [P05023]

**Interpretation:** both tracks miss the entire supplied Aug 1–15 flood/peak interval. The best available Jul 25→Aug 18 pair is PARTIAL (24 days), useful only if flood persistence or a lasting impact is independently confirmed; not a peak-flood capture.

### 5. Rasuwa Syaphrubesi
- Point: `85.37, 28.16`; supplied event/peak interval: **2026-08-26..2026-09-05**; expanded inventory: **2026-06-27..2026-11-04**.
- GCOV whole-record total: **65 granules**, 45 distinct UTC dates across tracks; indexed extent: 2025-11-25..2026-11-11.
- [Replay GCOV query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%2885.37+28.16%29&output=geojson).
- GUNW expanded-window total: **30 granules**; [replay query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GUNW&intersectsWith=POINT%2885.37+28.16%29&output=geojson&start=2026-06-27T00%3A00%3A00Z&end=2026-11-04T23%3A59%3A59Z).

#### 048D_074
- GCOV whole-record count: **20 granules / 16 distinct dates**. Expanded-window GCOV: **13 granules**.
- LAST before start: **2026-08-16 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-08-28 PROVISIONAL/QPDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-08-28**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- **Polarization MODE CHANGE across pair**: compare only a demonstrably common frequency/channel after checking bandwidth, RTC and quality; do not subtract unlike polarizations.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-29 PROVISIONAL/DHDH [P05023]
  - 2026-07-11 PROVISIONAL/QPDH [P05023]
  - 2026-07-23 PROVISIONAL/DHDH [P05023]
  - 2026-08-16 PROVISIONAL/DHDH [P05023]
  - 2026-08-28 PROVISIONAL/QPDH [P05023]
  - 2026-08-28 UR/QPDH [P05023]
  - 2026-09-09 PROVISIONAL/DHDH [P05023]
  - 2026-09-09 UR/DHDH [P05023]
  - 2026-09-21 PROVISIONAL/QPDH [P05023]
  - 2026-09-21 UR/QPDH [P05023]
  - 2026-10-03 PROVISIONAL/DHDH [P05023]
  - 2026-10-15 PROVISIONAL/QPDH [P05023]
  - 2026-10-27 VALIDATED/DHDH [P05036]
- GUNW expanded-window count on this track/frame: **11**.
- GUNW reference→secondary acquisition date pairs:
  - 2026-06-29 → 2026-07-11: PROVISIONAL/SH [P05023]
  - 2026-07-11 → 2026-07-23: PROVISIONAL/SH [P05023]
  - 2026-07-23 → 2026-08-16: PROVISIONAL/SH [P05023]
  - 2026-08-16 → 2026-08-28: PROVISIONAL/SH [P05023] **straddles event start**
  - 2026-08-16 → 2026-08-28: UR/SH [P05023] **straddles event start**
  - 2026-08-28 → 2026-09-09: PROVISIONAL/SH [P05023]
  - 2026-08-28 → 2026-09-09: UR/SH [P05023]
  - 2026-09-09 → 2026-09-21: PROVISIONAL/SH [P05023]
  - 2026-09-09 → 2026-09-21: UR/SH [P05023]
  - 2026-09-21 → 2026-10-03: PROVISIONAL/SH [P05023]
  - 2026-10-03 → 2026-10-15: PROVISIONAL/SH [P05023]

#### 098A_016
- GCOV whole-record count: **45 granules / 29 distinct dates**. Expanded-window GCOV: **20 granules**.
- LAST before start: **2026-08-19 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-08-31 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-08-31**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-07-02 PROVISIONAL/DHDH [P05023]
  - 2026-07-02 PROVISIONAL/DHDH [X05026]
  - 2026-07-14 PROVISIONAL/DHDH [P05023]
  - 2026-07-14 PROVISIONAL/DHDH [X05026]
  - 2026-07-26 PROVISIONAL/DHDH [P05023]
  - 2026-07-26 PROVISIONAL/DHDH [X05026]
  - 2026-08-19 PROVISIONAL/DHDH [P05023]
  - 2026-08-19 PROVISIONAL/DHDH [X05026]
  - 2026-08-31 PROVISIONAL/DHDH [P05023]
  - 2026-08-31 PROVISIONAL/DHDH [X05026]
  - 2026-08-31 UR/DHDH [P05023]
  - 2026-09-12 PROVISIONAL/DHDH [P05023]
  - 2026-09-12 PROVISIONAL/DHDH [X05026]
  - 2026-09-12 UR/DHDH [P05023]
  - 2026-09-24 PROVISIONAL/DHDH [P05023]
  - 2026-09-24 UR/DHDH [P05023]
  - 2026-10-06 PROVISIONAL/DHDH [P05023]
  - 2026-10-18 PROVISIONAL/DHDH [P05023]
  - 2026-10-30 UR/DHDH [P05023]
  - 2026-10-30 VALIDATED/DHDH [P05036]
- GUNW expanded-window count on this track/frame: **19**.
- GUNW reference→secondary acquisition date pairs:
  - 2026-06-20 → 2026-07-02: PROVISIONAL/SH [P05023]
  - 2026-06-20 → 2026-07-02: PROVISIONAL/SH [X05026]
  - 2026-07-02 → 2026-07-14: PROVISIONAL/SH [P05023]
  - 2026-07-02 → 2026-07-14: PROVISIONAL/SH [X05026]
  - 2026-07-14 → 2026-07-26: PROVISIONAL/SH [P05023]
  - 2026-07-14 → 2026-07-26: PROVISIONAL/SH [X05026]
  - 2026-07-26 → 2026-08-19: PROVISIONAL/SH [P05023]
  - 2026-07-26 → 2026-08-19: PROVISIONAL/SH [X05026]
  - 2026-08-19 → 2026-08-31: PROVISIONAL/SH [P05023] **straddles event start**
  - 2026-08-19 → 2026-08-31: PROVISIONAL/SH [X05026] **straddles event start**
  - 2026-08-19 → 2026-08-31: UR/SH [P05023] **straddles event start**
  - 2026-08-31 → 2026-09-12: PROVISIONAL/SH [P05023]
  - 2026-08-31 → 2026-09-12: PROVISIONAL/SH [X05026]
  - 2026-08-31 → 2026-09-12: UR/SH [P05023]
  - 2026-09-12 → 2026-09-24: PROVISIONAL/SH [P05023]
  - 2026-09-12 → 2026-09-24: UR/SH [P05023]
  - 2026-09-24 → 2026-10-06: PROVISIONAL/SH [P05023]
  - 2026-10-06 → 2026-10-18: PROVISIONAL/SH [P05023]
  - 2026-10-18 → 2026-10-30: UR/SH [P05023]

**Interpretation:** CLEAN acquisition timing does not guarantee detection of a narrow debris corridor. Check valid-pixel masks at the river and GUNW coherence/connected components in steep terrain; a positive GUNW count alone is not evidence of usable displacement.

### 6. Trishuli Betrawati
- Point: `85.18, 27.97`; supplied event/peak interval: **2026-08-26..2026-09-05**; expanded inventory: **2026-06-27..2026-11-04**.
- GCOV whole-record total: **109 granules**, 59 distinct UTC dates across tracks; indexed extent: 2025-11-20..2026-11-11.
- [Replay GCOV query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%2885.18+27.97%29&output=geojson).
- GUNW expanded-window total: **51 granules**; [replay query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GUNW&intersectsWith=POINT%2885.18+27.97%29&output=geojson&start=2026-06-27T00%3A00%3A00Z&end=2026-11-04T23%3A59%3A59Z).

#### 048D_074
- GCOV whole-record count: **20 granules / 16 distinct dates**. Expanded-window GCOV: **13 granules**.
- LAST before start: **2026-08-16 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-08-28 PROVISIONAL/QPDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-08-28**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- **Polarization MODE CHANGE across pair**: compare only a demonstrably common frequency/channel after checking bandwidth, RTC and quality; do not subtract unlike polarizations.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-29 PROVISIONAL/DHDH [P05023]
  - 2026-07-11 PROVISIONAL/QPDH [P05023]
  - 2026-07-23 PROVISIONAL/DHDH [P05023]
  - 2026-08-16 PROVISIONAL/DHDH [P05023]
  - 2026-08-28 PROVISIONAL/QPDH [P05023]
  - 2026-08-28 UR/QPDH [P05023]
  - 2026-09-09 PROVISIONAL/DHDH [P05023]
  - 2026-09-09 UR/DHDH [P05023]
  - 2026-09-21 PROVISIONAL/QPDH [P05023]
  - 2026-09-21 UR/QPDH [P05023]
  - 2026-10-03 PROVISIONAL/DHDH [P05023]
  - 2026-10-15 PROVISIONAL/QPDH [P05023]
  - 2026-10-27 VALIDATED/DHDH [P05036]
- GUNW expanded-window count on this track/frame: **11**.
- GUNW reference→secondary acquisition date pairs:
  - 2026-06-29 → 2026-07-11: PROVISIONAL/SH [P05023]
  - 2026-07-11 → 2026-07-23: PROVISIONAL/SH [P05023]
  - 2026-07-23 → 2026-08-16: PROVISIONAL/SH [P05023]
  - 2026-08-16 → 2026-08-28: PROVISIONAL/SH [P05023] **straddles event start**
  - 2026-08-16 → 2026-08-28: UR/SH [P05023] **straddles event start**
  - 2026-08-28 → 2026-09-09: PROVISIONAL/SH [P05023]
  - 2026-08-28 → 2026-09-09: UR/SH [P05023]
  - 2026-09-09 → 2026-09-21: PROVISIONAL/SH [P05023]
  - 2026-09-09 → 2026-09-21: UR/SH [P05023]
  - 2026-09-21 → 2026-10-03: PROVISIONAL/SH [P05023]
  - 2026-10-03 → 2026-10-15: PROVISIONAL/SH [P05023]

#### 048D_075
- GCOV whole-record count: **29 granules / 16 distinct dates**. Expanded-window GCOV: **20 granules**.
- LAST before start: **2026-08-16 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-08-28 PROVISIONAL/QPDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-08-28**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- **Polarization MODE CHANGE across pair**: compare only a demonstrably common frequency/channel after checking bandwidth, RTC and quality; do not subtract unlike polarizations.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-29 PROVISIONAL/DHDH [P05023] ×2
  - 2026-07-11 PROVISIONAL/DHDH [P05023]
  - 2026-07-11 PROVISIONAL/QPDH [P05023]
  - 2026-07-23 PROVISIONAL/DHDH [P05023]
  - 2026-08-16 PROVISIONAL/DHDH [P05023]
  - 2026-08-28 PROVISIONAL/QPDH [P05023]
  - 2026-08-28 UR/QPDH [P05023]
  - 2026-09-09 PROVISIONAL/DHDH [P05023] ×2
  - 2026-09-09 UR/DHDH [P05023] ×2
  - 2026-09-21 PROVISIONAL/QPDH [P05023]
  - 2026-09-21 UR/QPDH [P05023]
  - 2026-10-03 PROVISIONAL/DHDH [P05023] ×2
  - 2026-10-15 PROVISIONAL/DHDH [P05023]
  - 2026-10-15 PROVISIONAL/QPDH [P05023]
  - 2026-10-27 UR/DHDH [P05036]
  - 2026-10-27 VALIDATED/DHDH [P05036]
- GUNW expanded-window count on this track/frame: **12**.
- GUNW reference→secondary acquisition date pairs:
  - 2026-06-29 → 2026-07-11: PROVISIONAL/SH [P05023]
  - 2026-07-11 → 2026-07-23: PROVISIONAL/SH [P05023]
  - 2026-07-23 → 2026-08-16: PROVISIONAL/SH [P05023]
  - 2026-08-16 → 2026-08-28: PROVISIONAL/SH [P05023] **straddles event start**
  - 2026-08-16 → 2026-08-28: UR/SH [P05023] **straddles event start**
  - 2026-08-28 → 2026-09-09: PROVISIONAL/SH [P05023]
  - 2026-08-28 → 2026-09-09: UR/SH [P05023]
  - 2026-09-09 → 2026-09-21: PROVISIONAL/SH [P05023]
  - 2026-09-09 → 2026-09-21: UR/SH [P05023]
  - 2026-09-09 → 2026-10-03: PROVISIONAL/SH [P05023]
  - 2026-09-21 → 2026-10-03: PROVISIONAL/SH [P05023]
  - 2026-10-03 → 2026-10-15: PROVISIONAL/SH [P05023]

#### 098A_016
- GCOV whole-record count: **45 granules / 29 distinct dates**. Expanded-window GCOV: **20 granules**.
- LAST before start: **2026-08-19 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-08-31 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-08-31**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-07-02 PROVISIONAL/DHDH [P05023]
  - 2026-07-02 PROVISIONAL/DHDH [X05026]
  - 2026-07-14 PROVISIONAL/DHDH [P05023]
  - 2026-07-14 PROVISIONAL/DHDH [X05026]
  - 2026-07-26 PROVISIONAL/DHDH [P05023]
  - 2026-07-26 PROVISIONAL/DHDH [X05026]
  - 2026-08-19 PROVISIONAL/DHDH [P05023]
  - 2026-08-19 PROVISIONAL/DHDH [X05026]
  - 2026-08-31 PROVISIONAL/DHDH [P05023]
  - 2026-08-31 PROVISIONAL/DHDH [X05026]
  - 2026-08-31 UR/DHDH [P05023]
  - 2026-09-12 PROVISIONAL/DHDH [P05023]
  - 2026-09-12 PROVISIONAL/DHDH [X05026]
  - 2026-09-12 UR/DHDH [P05023]
  - 2026-09-24 PROVISIONAL/DHDH [P05023]
  - 2026-09-24 UR/DHDH [P05023]
  - 2026-10-06 PROVISIONAL/DHDH [P05023]
  - 2026-10-18 PROVISIONAL/DHDH [P05023]
  - 2026-10-30 UR/DHDH [P05023]
  - 2026-10-30 VALIDATED/DHDH [P05036]
- GUNW expanded-window count on this track/frame: **19**.
- GUNW reference→secondary acquisition date pairs:
  - 2026-06-20 → 2026-07-02: PROVISIONAL/SH [P05023]
  - 2026-06-20 → 2026-07-02: PROVISIONAL/SH [X05026]
  - 2026-07-02 → 2026-07-14: PROVISIONAL/SH [P05023]
  - 2026-07-02 → 2026-07-14: PROVISIONAL/SH [X05026]
  - 2026-07-14 → 2026-07-26: PROVISIONAL/SH [P05023]
  - 2026-07-14 → 2026-07-26: PROVISIONAL/SH [X05026]
  - 2026-07-26 → 2026-08-19: PROVISIONAL/SH [P05023]
  - 2026-07-26 → 2026-08-19: PROVISIONAL/SH [X05026]
  - 2026-08-19 → 2026-08-31: PROVISIONAL/SH [P05023] **straddles event start**
  - 2026-08-19 → 2026-08-31: PROVISIONAL/SH [X05026] **straddles event start**
  - 2026-08-19 → 2026-08-31: UR/SH [P05023] **straddles event start**
  - 2026-08-31 → 2026-09-12: PROVISIONAL/SH [P05023]
  - 2026-08-31 → 2026-09-12: PROVISIONAL/SH [X05026]
  - 2026-08-31 → 2026-09-12: UR/SH [P05023]
  - 2026-09-12 → 2026-09-24: PROVISIONAL/SH [P05023]
  - 2026-09-12 → 2026-09-24: UR/SH [P05023]
  - 2026-09-24 → 2026-10-06: PROVISIONAL/SH [P05023]
  - 2026-10-06 → 2026-10-18: PROVISIONAL/SH [P05023]
  - 2026-10-18 → 2026-10-30: UR/SH [P05023]

#### 149D_074
- GCOV whole-record count: **15 granules / 14 distinct dates**. Expanded-window GCOV: **11 granules**.
- LAST before start: **2026-08-23 PROVISIONAL/QPDH (P05023)**; FIRST on/after start: **2026-09-04 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-09-04**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- **Polarization MODE CHANGE across pair**: compare only a demonstrably common frequency/channel after checking bandwidth, RTC and quality; do not subtract unlike polarizations.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-07-06 PROVISIONAL/QPDH [P05023]
  - 2026-07-18 PROVISIONAL/DHDH [P05023]
  - 2026-08-11 PROVISIONAL/DHDH [P05023]
  - 2026-08-23 PROVISIONAL/QPDH [P05023]
  - 2026-09-04 PROVISIONAL/DHDH [P05023]
  - 2026-09-16 PROVISIONAL/QPDH [P05023]
  - 2026-09-28 PROVISIONAL/DHDH [P05023]
  - 2026-10-10 PROVISIONAL/QPDH [P05023]
  - 2026-10-22 VALIDATED/DHDH [P05036]
  - 2026-11-03 UR/QPDH [P05023]
  - 2026-11-03 VALIDATED/QPDH [P05036]
- GUNW expanded-window count on this track/frame: **9**.
- GUNW reference→secondary acquisition date pairs:
  - 2026-06-24 → 2026-07-06: PROVISIONAL/SH [P05023]
  - 2026-07-06 → 2026-07-18: PROVISIONAL/SH [P05023]
  - 2026-07-18 → 2026-08-11: PROVISIONAL/SH [P05023]
  - 2026-08-11 → 2026-08-23: PROVISIONAL/SH [P05023]
  - 2026-08-23 → 2026-09-04: PROVISIONAL/SH [P05023] **straddles event start**
  - 2026-09-04 → 2026-09-16: PROVISIONAL/SH [P05023]
  - 2026-09-16 → 2026-09-28: PROVISIONAL/SH [P05023]
  - 2026-09-28 → 2026-10-10: PROVISIONAL/SH [P05023]
  - 2026-10-22 → 2026-11-03: UR/SH [P05023]

**Interpretation:** CLEAN acquisition timing does not guarantee detection of a narrow debris corridor. Check valid-pixel masks at the river and GUNW coherence/connected components in steep terrain; a positive GUNW count alone is not evidence of usable displacement.

### 7. La Guaira
- Point: `-66.93, 10.6`; supplied event/peak interval: **2026-06-24..2026-06-30**; expanded inventory: **2026-04-25..2026-08-29**.
- GCOV whole-record total: **53 granules**, 49 distinct UTC dates across tracks; indexed extent: 2025-11-02..2026-11-01.
- [Replay GCOV query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%28-66.93+10.6%29&output=geojson).
- GUNW expanded-window total: **22 granules**; [replay query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GUNW&intersectsWith=POINT%28-66.93+10.6%29&output=geojson&start=2026-04-25T00%3A00%3A00Z&end=2026-08-29T23%3A59%3A59Z).

#### 061A_007
- GCOV whole-record count: **26 granules / 23 distinct dates**. Expanded-window GCOV: **13 granules**.
- LAST before start: **2026-06-18 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-06-30 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-06-30**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-05-01 PROVISIONAL/DHDH [P05023]
  - 2026-05-13 PROVISIONAL/DHDH [P05023]
  - 2026-05-25 PROVISIONAL/DHDH [P05023]
  - 2026-06-06 PROVISIONAL/DHDH [P05023]
  - 2026-06-18 PROVISIONAL/DHDH [P05023] ×2
  - 2026-06-30 PROVISIONAL/DHDH [P05023]
  - 2026-07-12 PROVISIONAL/DHDH [P05023]
  - 2026-07-12 UR/DHDH [P05023]
  - 2026-07-24 PROVISIONAL/DHDH [P05023]
  - 2026-07-24 UR/DHDH [P05023]
  - 2026-08-17 PROVISIONAL/DHDH [P05023]
  - 2026-08-29 PROVISIONAL/DHDH [P05023]
- GUNW expanded-window count on this track/frame: **13**.
- GUNW reference→secondary acquisition date pairs:
  - 2026-04-19 → 2026-05-01: PROVISIONAL/SH [P05023]
  - 2026-05-01 → 2026-05-13: PROVISIONAL/SH [P05023]
  - 2026-05-13 → 2026-05-25: PROVISIONAL/SH [P05023]
  - 2026-05-25 → 2026-06-06: PROVISIONAL/SH [P05023]
  - 2026-06-06 → 2026-06-18: PROVISIONAL/SH [P05023]
  - 2026-06-18 → 2026-06-30: PROVISIONAL/SH [P05023] **straddles event start**
  - 2026-06-30 → 2026-07-12: PROVISIONAL/SH [P05023]
  - 2026-06-30 → 2026-07-12: UR/SH [P05023]
  - 2026-07-12 → 2026-07-24: PROVISIONAL/SH [P05023]
  - 2026-07-12 → 2026-07-24: UR/SH [P05023]
  - 2026-07-24 → 2026-08-17: PROVISIONAL/SH [P05023]
  - 2026-08-17 → 2026-08-29: PROVISIONAL/SH [P05023]
  - 2026-08-29 → 2026-09-10: PROVISIONAL/SH [P05023]

#### 126D_083
- GCOV whole-record count: **27 granules / 26 distinct dates**. Expanded-window GCOV: **9 granules**.
- LAST before start: **2026-06-22 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-07-04 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **NONE**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-05-05 PROVISIONAL/DHDH [P05023]
  - 2026-05-17 PROVISIONAL/DHDH [P05023]
  - 2026-05-29 PROVISIONAL/DHDH [P05023]
  - 2026-06-10 PROVISIONAL/DHDH [P05023]
  - 2026-06-22 PROVISIONAL/DHDH [P05023] ×2
  - 2026-07-04 PROVISIONAL/DHDH [P05023]
  - 2026-07-16 PROVISIONAL/DHDH [P05023]
  - 2026-08-21 PROVISIONAL/DHDH [P05023]
- GUNW expanded-window count on this track/frame: **9**.
- GUNW reference→secondary acquisition date pairs:
  - 2026-04-23 → 2026-05-05: PROVISIONAL/SH [P05023]
  - 2026-05-05 → 2026-05-17: PROVISIONAL/SH [P05023]
  - 2026-05-17 → 2026-05-29: PROVISIONAL/SH [P05023]
  - 2026-05-29 → 2026-06-10: PROVISIONAL/SH [P05023]
  - 2026-06-10 → 2026-06-22: PROVISIONAL/SH [P05023]
  - 2026-06-22 → 2026-07-04: PROVISIONAL/SH [P05023] **straddles event start**
  - 2026-07-04 → 2026-07-16: PROVISIONAL/SH [P05023]
  - 2026-07-16 → 2026-08-21: PROVISIONAL/SH [P05023]
  - 2026-08-21 → 2026-09-02: PROVISIONAL/SH [P05023]

### 8. Little Giant Fire
- Point: `-120.85, 47.7`; supplied event/peak interval: **2026-07-16..2026-08-20**; expanded inventory: **2026-05-17..2026-10-19**.
- GCOV whole-record total: **55 granules**, 38 distinct UTC dates across tracks; indexed extent: 2025-10-17..2026-10-24.
- [Replay GCOV query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%28-120.85+47.7%29&output=geojson).
- GUNW: not queried (not requested for this candidate).

#### 005A_026
- GCOV whole-record count: **14 granules / 14 distinct dates**. Expanded-window GCOV: **9 granules**.
- LAST before start: **2026-07-08 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-07-20 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-07-20, 2026-08-13**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-26 PROVISIONAL/DHDH [P05023]
  - 2026-07-08 PROVISIONAL/DHDH [P05023]
  - 2026-07-20 PROVISIONAL/DHDH [P05023]
  - 2026-08-13 PROVISIONAL/DHDH [P05023]
  - 2026-08-25 PROVISIONAL/DHDH [P05023]
  - 2026-09-06 PROVISIONAL/DHDH [P05023]
  - 2026-09-18 PROVISIONAL/DHDH [P05023]
  - 2026-09-30 PROVISIONAL/DHDH [P05023]
  - 2026-10-12 PROVISIONAL/DHDH [P05023]

#### 071D_064
- GCOV whole-record count: **14 granules / 13 distinct dates**. Expanded-window GCOV: **11 granules**.
- LAST before start: **2026-07-13 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-07-25 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-07-25, 2026-08-18**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-19 PROVISIONAL/DHDH [P05023]
  - 2026-07-01 PROVISIONAL/DHDH [P05023]
  - 2026-07-13 PROVISIONAL/DHDH [P05023]
  - 2026-07-13 UR/DHDH [P05023]
  - 2026-07-25 PROVISIONAL/DHDH [P05023]
  - 2026-08-18 PROVISIONAL/DHDH [P05023]
  - 2026-08-30 PROVISIONAL/DHDH [P05023]
  - 2026-09-11 PROVISIONAL/DHDH [P05023]
  - 2026-09-23 PROVISIONAL/DHDH [P05023]
  - 2026-10-05 PROVISIONAL/DHDH [P05023]
  - 2026-10-17 PROVISIONAL/DHDH [P05023]

#### 106A_025
- GCOV whole-record count: **7 granules / 7 distinct dates**. Expanded-window GCOV: **5 granules**.
- LAST before start: **2026-07-15 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-09-01 PROVISIONAL/DHDH (P05023)**; gap: **48 days**.
- Date(s) within event/peak interval: **NONE**. Calibrated both sides: **YES**. Temporal verdict: **PARTIAL**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-07-15 PROVISIONAL/DHDH [P05023]
  - 2026-09-01 PROVISIONAL/DHDH [P05023]
  - 2026-09-13 PROVISIONAL/DHDH [P05023]
  - 2026-09-25 PROVISIONAL/DHDH [P05023]
  - 2026-10-07 PROVISIONAL/DHDH [P05023]

#### 172D_064
- GCOV whole-record count: **20 granules / 17 distinct dates**. Expanded-window GCOV: **12 granules**.
- LAST before start: **2026-07-08 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-07-20 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-07-20, 2026-08-13**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-26 PROVISIONAL/DHDH [P05023]
  - 2026-07-08 PROVISIONAL/DHDH [P05023]
  - 2026-07-08 UR/DHDH [P05023]
  - 2026-07-20 PROVISIONAL/DHDH [P05023]
  - 2026-07-20 UR/DHDH [P05023]
  - 2026-08-13 PROVISIONAL/DHDH [P05023]
  - 2026-08-25 PROVISIONAL/DHDH [P05023]
  - 2026-09-06 PROVISIONAL/DHDH [P05023] ×2
  - 2026-09-18 PROVISIONAL/DHDH [P05023]
  - 2026-09-30 PROVISIONAL/DHDH [P05023]
  - 2026-10-12 PROVISIONAL/DHDH [P05023]

### 9. Big Grass Fire
- Point: `-117.3, 42.9`; supplied event/peak interval: **2026-07-23..2026-08-20**; expanded inventory: **2026-05-24..2026-10-19**.
- GCOV whole-record total: **60 granules**, 58 distinct UTC dates across tracks; indexed extent: 2025-10-17..2026-10-27.
- [Replay GCOV query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%28-117.3+42.9%29&output=geojson).
- GUNW: not queried (not requested for this candidate).

#### 005A_023
- GCOV whole-record count: **14 granules / 13 distinct dates**. Expanded-window GCOV: **9 granules**.
- LAST before start: **2026-07-20 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-08-13 PROVISIONAL/DHDH (P05023)**; gap: **24 days**.
- Date(s) within event/peak interval: **2026-08-13**. Calibrated both sides: **YES**. Temporal verdict: **PARTIAL**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-26 PROVISIONAL/DHDH [P05023]
  - 2026-07-08 PROVISIONAL/DHDH [P05023]
  - 2026-07-20 PROVISIONAL/DHDH [P05023]
  - 2026-08-13 PROVISIONAL/DHDH [P05023]
  - 2026-08-25 PROVISIONAL/DHDH [P05023]
  - 2026-09-06 PROVISIONAL/DHDH [P05023] ×2
  - 2026-09-30 PROVISIONAL/DHDH [P05023]
  - 2026-10-12 PROVISIONAL/DHDH [P05023]

#### 042D_067
- GCOV whole-record count: **19 granules / 18 distinct dates**. Expanded-window GCOV: **11 granules**.
- LAST before start: **2026-07-11 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-07-23 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-07-23, 2026-08-16**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-17 PROVISIONAL/DHDH [P05023]
  - 2026-06-29 PROVISIONAL/DHDH [P05023]
  - 2026-07-11 PROVISIONAL/DHDH [P05023]
  - 2026-07-11 UR/DHDH [P05023]
  - 2026-07-23 PROVISIONAL/DHDH [P05023]
  - 2026-08-16 PROVISIONAL/DHDH [P05023]
  - 2026-08-28 PROVISIONAL/DHDH [P05023]
  - 2026-09-09 PROVISIONAL/DHDH [P05023]
  - 2026-09-21 PROVISIONAL/DHDH [P05023]
  - 2026-10-03 PROVISIONAL/DHDH [P05023]
  - 2026-10-15 PROVISIONAL/DHDH [P05023]

#### 077A_023
- GCOV whole-record count: **14 granules / 14 distinct dates**. Expanded-window GCOV: **10 granules**.
- LAST before start: **2026-07-13 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-07-25 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-07-25, 2026-08-18**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-19 PROVISIONAL/DHDH [P05023]
  - 2026-07-01 PROVISIONAL/DHDH [P05023]
  - 2026-07-13 PROVISIONAL/DHDH [P05023]
  - 2026-07-25 PROVISIONAL/DHDH [P05023]
  - 2026-08-18 PROVISIONAL/DHDH [P05023]
  - 2026-08-30 PROVISIONAL/DHDH [P05023]
  - 2026-09-11 PROVISIONAL/DHDH [P05023]
  - 2026-09-23 PROVISIONAL/DHDH [P05023]
  - 2026-10-05 PROVISIONAL/DHDH [P05023]
  - 2026-10-17 PROVISIONAL/DHDH [P05023]

#### 114D_067
- GCOV whole-record count: **13 granules / 13 distinct dates**. Expanded-window GCOV: **8 granules**.
- LAST before start: **2026-07-16 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-08-21 PROVISIONAL/DHDH (P05023)**; gap: **36 days**.
- Date(s) within event/peak interval: **NONE**. Calibrated both sides: **YES**. Temporal verdict: **PARTIAL**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-22 PROVISIONAL/DHDH [P05023]
  - 2026-07-04 PROVISIONAL/DHDH [P05023]
  - 2026-07-16 PROVISIONAL/DHDH [P05023]
  - 2026-08-21 PROVISIONAL/DHDH [P05023]
  - 2026-09-02 PROVISIONAL/DHDH [P05023]
  - 2026-09-14 PROVISIONAL/DHDH [P05023]
  - 2026-09-26 PROVISIONAL/DHDH [P05023]
  - 2026-10-08 PROVISIONAL/DHDH [P05023]

### 10. Spokane fires
- Point: `-117.45, 47.7`; supplied event/peak interval: **2026-09-01..2026-09-05**; expanded inventory: **2026-07-03..2026-11-04**.
- GCOV whole-record total: **75 granules**, 49 distinct UTC dates across tracks; indexed extent: 2025-10-27..2026-10-27.
- [Replay GCOV query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%28-117.45+47.7%29&output=geojson).
- GUNW: not queried (not requested for this candidate).

#### 042D_064
- GCOV whole-record count: **2 granules / 2 distinct dates**. Expanded-window GCOV: **1 granules**.
- LAST before start: **2026-06-29 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-09-09 PROVISIONAL/DHDH (P05023)**; gap: **72 days**.
- Date(s) within event/peak interval: **NONE**. Calibrated both sides: **YES**. Temporal verdict: **PARTIAL**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-09-09 PROVISIONAL/DHDH [P05023]

#### 042D_065
- GCOV whole-record count: **18 granules / 18 distinct dates**. Expanded-window GCOV: **9 granules**.
- LAST before start: **2026-08-28 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-09-09 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **NONE**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-07-11 PROVISIONAL/DHDH [P05023]
  - 2026-07-23 PROVISIONAL/DHDH [P05023]
  - 2026-08-16 PROVISIONAL/DHDH [P05023]
  - 2026-08-28 PROVISIONAL/DHDH [P05023]
  - 2026-09-09 PROVISIONAL/DHDH [P05023]
  - 2026-09-21 PROVISIONAL/DHDH [P05023]
  - 2026-10-03 PROVISIONAL/DHDH [P05023]
  - 2026-10-15 PROVISIONAL/DHDH [P05023]
  - 2026-10-27 VALIDATED/DHDH [P05036]

#### 077A_025
- GCOV whole-record count: **11 granules / 11 distinct dates**. Expanded-window GCOV: **6 granules**.
- LAST before start: **2026-08-30 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-10-05 PROVISIONAL/DHDH (P05023)**; gap: **36 days**.
- Date(s) within event/peak interval: **NONE**. Calibrated both sides: **YES**. Temporal verdict: **PARTIAL**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-07-13 PROVISIONAL/DHDH [P05023]
  - 2026-07-25 PROVISIONAL/DHDH [P05023]
  - 2026-08-18 PROVISIONAL/DHDH [P05023]
  - 2026-08-30 PROVISIONAL/DHDH [P05023]
  - 2026-10-05 PROVISIONAL/DHDH [P05023]
  - 2026-10-17 PROVISIONAL/DHDH [P05023]

#### 077A_026
- GCOV whole-record count: **14 granules / 14 distinct dates**. Expanded-window GCOV: **8 granules**.
- LAST before start: **2026-08-30 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-09-11 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **NONE**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-07-13 PROVISIONAL/DHDH [P05023]
  - 2026-07-25 PROVISIONAL/DHDH [P05023]
  - 2026-08-18 PROVISIONAL/DHDH [P05023]
  - 2026-08-30 PROVISIONAL/DHDH [P05023]
  - 2026-09-11 PROVISIONAL/DHDH [P05023]
  - 2026-09-23 PROVISIONAL/DHDH [P05023]
  - 2026-10-05 PROVISIONAL/DHDH [P05023]
  - 2026-10-17 PROVISIONAL/DHDH [P05023]

#### 143D_064
- GCOV whole-record count: **16 granules / 16 distinct dates**. Expanded-window GCOV: **7 granules**.
- LAST before start: **2026-08-23 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-09-04 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-09-04**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-07-06 PROVISIONAL/DHDH [P05023]
  - 2026-07-18 PROVISIONAL/DHDH [P05023]
  - 2026-08-11 PROVISIONAL/DHDH [P05023]
  - 2026-08-23 PROVISIONAL/DHDH [P05023]
  - 2026-09-04 PROVISIONAL/DHDH [P05023]
  - 2026-09-16 PROVISIONAL/DHDH [P05023]
  - 2026-10-10 PROVISIONAL/DHDH [P05023]

#### 149A_026
- GCOV whole-record count: **14 granules / 14 distinct dates**. Expanded-window GCOV: **8 granules**.
- LAST before start: **2026-08-23 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-09-04 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-09-04**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-07-06 PROVISIONAL/DHDH [P05023]
  - 2026-07-18 PROVISIONAL/DHDH [P05023]
  - 2026-08-11 PROVISIONAL/DHDH [P05023]
  - 2026-08-23 PROVISIONAL/DHDH [P05023]
  - 2026-09-04 PROVISIONAL/DHDH [P05023]
  - 2026-09-16 PROVISIONAL/DHDH [P05023]
  - 2026-09-28 PROVISIONAL/DHDH [P05023]
  - 2026-10-10 PROVISIONAL/DHDH [P05023]

### 11. Tonle Sap
- Point: `104.0, 12.9`; supplied event/peak interval: **2026-09-01..2026-10-10**; expanded inventory: **2026-07-03..2026-12-09**.
- GCOV whole-record total: **21 granules**, 21 distinct UTC dates across tracks; indexed extent: 2026-06-19..2026-11-03.
- [Replay GCOV query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%28104.0+12.9%29&output=geojson).
- GUNW: not queried (not requested for this candidate).

#### 083A_008
- GCOV whole-record count: **11 granules / 11 distinct dates**. Expanded-window GCOV: **9 granules**.
- LAST before start: **2026-08-30 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-09-11 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-09-11, 2026-09-23, 2026-10-05**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-07-13 PROVISIONAL/DHDH [P05023]
  - 2026-07-25 PROVISIONAL/DHDH [P05023]
  - 2026-08-18 PROVISIONAL/DHDH [P05023]
  - 2026-08-30 PROVISIONAL/DHDH [P05023]
  - 2026-09-11 PROVISIONAL/DHDH [P05023]
  - 2026-09-23 PROVISIONAL/DHDH [P05023]
  - 2026-10-05 PROVISIONAL/DHDH [P05023]
  - 2026-10-17 PROVISIONAL/DHDH [P05023]
  - 2026-10-29 VALIDATED/DHDH [P05036]

#### 148D_082
- GCOV whole-record count: **10 granules / 10 distinct dates**. Expanded-window GCOV: **9 granules**.
- LAST before start: **2026-08-23 PROVISIONAL/SHSH (P05023)**; FIRST on/after start: **2026-09-04 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-09-04, 2026-09-16, 2026-09-28, 2026-10-10**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- **Polarization MODE CHANGE across pair**: compare only a demonstrably common frequency/channel after checking bandwidth, RTC and quality; do not subtract unlike polarizations.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-07-06 PROVISIONAL/SHSH [P05023]
  - 2026-07-18 PROVISIONAL/DHDH [P05023]
  - 2026-08-11 PROVISIONAL/DHDH [P05023]
  - 2026-08-23 PROVISIONAL/SHSH [P05023]
  - 2026-09-04 PROVISIONAL/DHDH [P05023]
  - 2026-09-16 PROVISIONAL/SHSH [P05023]
  - 2026-09-28 PROVISIONAL/DHDH [P05023]
  - 2026-10-10 PROVISIONAL/SHSH [P05023]
  - 2026-11-03 VALIDATED/SHSH [P05036]

### 12. Battambang
- Point: `103.2, 13.1`; supplied event/peak interval: **2026-09-01..2026-10-10**; expanded inventory: **2026-07-03..2026-12-09**.
- GCOV whole-record total: **22 granules**, 11 distinct UTC dates across tracks; indexed extent: 2026-06-19..2026-10-29.
- [Replay GCOV query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%28103.2+13.1%29&output=geojson).
- GUNW: not queried (not requested for this candidate).

#### 076D_082
- GCOV whole-record count: **11 granules / 11 distinct dates**. Expanded-window GCOV: **9 granules**.
- LAST before start: **2026-08-30 PROVISIONAL/SHSH (P05023)**; FIRST on/after start: **2026-09-11 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-09-11, 2026-09-23, 2026-10-05**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- **Polarization MODE CHANGE across pair**: compare only a demonstrably common frequency/channel after checking bandwidth, RTC and quality; do not subtract unlike polarizations.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-07-13 PROVISIONAL/SHSH [P05023]
  - 2026-07-25 PROVISIONAL/DHDH [P05023]
  - 2026-08-18 PROVISIONAL/DHDH [P05023]
  - 2026-08-30 PROVISIONAL/SHSH [P05023]
  - 2026-09-11 PROVISIONAL/DHDH [P05023]
  - 2026-09-23 PROVISIONAL/SHSH [P05023]
  - 2026-10-05 PROVISIONAL/DHDH [P05023]
  - 2026-10-17 PROVISIONAL/SHSH [P05023]
  - 2026-10-29 VALIDATED/DHDH [P05036]

#### 083A_008
- GCOV whole-record count: **11 granules / 11 distinct dates**. Expanded-window GCOV: **9 granules**.
- LAST before start: **2026-08-30 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-09-11 PROVISIONAL/DHDH (P05023)**; gap: **12 days**.
- Date(s) within event/peak interval: **2026-09-11, 2026-09-23, 2026-10-05**. Calibrated both sides: **YES**. Temporal verdict: **CLEAN**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-07-13 PROVISIONAL/DHDH [P05023]
  - 2026-07-25 PROVISIONAL/DHDH [P05023]
  - 2026-08-18 PROVISIONAL/DHDH [P05023]
  - 2026-08-30 PROVISIONAL/DHDH [P05023]
  - 2026-09-11 PROVISIONAL/DHDH [P05023]
  - 2026-09-23 PROVISIONAL/DHDH [P05023]
  - 2026-10-05 PROVISIONAL/DHDH [P05023]
  - 2026-10-17 PROVISIONAL/DHDH [P05023]
  - 2026-10-29 VALIDATED/DHDH [P05036]

### 13. Central Luzon Pampanga
- Point: `120.7, 15.0`; supplied event/peak interval: **2026-08-01..2026-09-14**; expanded inventory: **2026-06-02..2026-11-13**.
- GCOV whole-record total: **41 granules**, 21 distinct UTC dates across tracks; indexed extent: 2026-06-23..2026-11-02.
- [Replay GCOV query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%28120.7+15.0%29&output=geojson).
- GUNW: not queried (not requested for this candidate).

#### 032D_081
- GCOV whole-record count: **10 granules / 10 distinct dates**. Expanded-window GCOV: **10 granules**.
- LAST before start: **2026-07-22 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-08-15 PROVISIONAL/DHDH (P05023)**; gap: **24 days**.
- Date(s) within event/peak interval: **2026-08-15, 2026-08-27, 2026-09-08**. Calibrated both sides: **YES**. Temporal verdict: **PARTIAL**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-28 PROVISIONAL/DHDH [P05023]
  - 2026-07-10 PROVISIONAL/DHDH [P05023]
  - 2026-07-22 PROVISIONAL/DHDH [P05023]
  - 2026-08-15 PROVISIONAL/DHDH [P05023]
  - 2026-08-27 PROVISIONAL/DHDH [P05023]
  - 2026-09-08 PROVISIONAL/DHDH [P05023]
  - 2026-09-20 PROVISIONAL/DHDH [P05023]
  - 2026-10-02 PROVISIONAL/DHDH [P05023]
  - 2026-10-14 PROVISIONAL/DHDH [P05023]
  - 2026-10-26 VALIDATED/DHDH [P05036]

#### 133D_081
- GCOV whole-record count: **20 granules / 10 distinct dates**. Expanded-window GCOV: **20 granules**.
- LAST before start: **2026-07-17 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-08-10 PROVISIONAL/DHDH (P05023)**; gap: **24 days**.
- Date(s) within event/peak interval: **2026-08-10, 2026-08-22, 2026-09-03**. Calibrated both sides: **YES**. Temporal verdict: **PARTIAL**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-23 PROVISIONAL/DHDH [P05023] ×2
  - 2026-07-05 PROVISIONAL/DHDH [P05023]
  - 2026-07-05 PROVISIONAL/SHSH [P05023]
  - 2026-07-17 PROVISIONAL/DHDH [P05023] ×2
  - 2026-08-10 PROVISIONAL/DHDH [P05023] ×2
  - 2026-08-22 PROVISIONAL/DHDH [P05023]
  - 2026-08-22 PROVISIONAL/SHSH [P05023]
  - 2026-09-03 PROVISIONAL/DHDH [P05023] ×2
  - 2026-09-15 PROVISIONAL/DHDH [P05023]
  - 2026-09-15 PROVISIONAL/SHSH [P05023]
  - 2026-09-27 PROVISIONAL/DHDH [P05023] ×2
  - 2026-10-09 PROVISIONAL/DHDH [P05023]
  - 2026-10-09 PROVISIONAL/SHSH [P05023]
  - 2026-10-21 PROVISIONAL/DHDH [P05023] ×2

#### 140A_009
- GCOV whole-record count: **11 granules / 11 distinct dates**. Expanded-window GCOV: **11 granules**.
- LAST before start: **2026-07-17 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-08-10 PROVISIONAL/DHDH (P05023)**; gap: **24 days**.
- Date(s) within event/peak interval: **2026-08-10, 2026-08-22, 2026-09-03**. Calibrated both sides: **YES**. Temporal verdict: **PARTIAL**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-23 PROVISIONAL/DHDH [P05023]
  - 2026-07-05 PROVISIONAL/DHDH [P05023]
  - 2026-07-17 PROVISIONAL/DHDH [P05023]
  - 2026-08-10 PROVISIONAL/DHDH [P05023]
  - 2026-08-22 PROVISIONAL/DHDH [P05023]
  - 2026-09-03 PROVISIONAL/DHDH [P05023]
  - 2026-09-15 PROVISIONAL/DHDH [P05023]
  - 2026-09-27 PROVISIONAL/DHDH [P05023]
  - 2026-10-09 PROVISIONAL/DHDH [P05023]
  - 2026-10-21 VALIDATED/DHDH [P05036]
  - 2026-11-02 VALIDATED/DHDH [P05036]

### 14. Odisha Balasore
- Point: `86.93, 21.5`; supplied event/peak interval: **2026-08-09..2026-09-25**; expanded inventory: **2026-06-10..2026-11-24**.
- GCOV whole-record total: **42 granules**, 37 distinct UTC dates across tracks; indexed extent: 2025-11-28..2026-11-11.
- [Replay GCOV query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%2886.93+21.5%29&output=geojson).
- GUNW: not queried (not requested for this candidate).

#### 098A_012
- GCOV whole-record count: **28 granules / 24 distinct dates**. Expanded-window GCOV: **16 granules**.
- LAST before start: **2026-07-26 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-08-19 PROVISIONAL/DHDH (P05023)**; gap: **24 days**.
- Date(s) within event/peak interval: **2026-08-19, 2026-08-31, 2026-09-12, 2026-09-24**. Calibrated both sides: **YES**. Temporal verdict: **PARTIAL**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-20 PROVISIONAL/DHDH [P05023]
  - 2026-07-02 PROVISIONAL/DHDH [P05023]
  - 2026-07-14 PROVISIONAL/DHDH [P05023]
  - 2026-07-26 PROVISIONAL/DHDH [P05023]
  - 2026-08-19 PROVISIONAL/DHDH [P05023]
  - 2026-08-31 PROVISIONAL/DHDH [P05023]
  - 2026-08-31 UR/DHDH [P05023]
  - 2026-09-12 PROVISIONAL/DHDH [P05023]
  - 2026-09-12 UR/DHDH [P05023]
  - 2026-09-24 PROVISIONAL/DHDH [P05023]
  - 2026-09-24 UR/DHDH [P05023]
  - 2026-10-06 PROVISIONAL/DHDH [P05023]
  - 2026-10-18 PROVISIONAL/DHDH [P05023]
  - 2026-10-30 UR/DHDH [P05023]
  - 2026-10-30 VALIDATED/DHDH [P05036]
  - 2026-11-11 UR/DHDH [P05036]

#### 120D_078
- GCOV whole-record count: **14 granules / 13 distinct dates**. Expanded-window GCOV: **10 granules**.
- LAST before start: **2026-07-16 PROVISIONAL/DHDH (P05023)**; FIRST on/after start: **2026-08-21 PROVISIONAL/QPDH (P05023)**; gap: **36 days**.
- Date(s) within event/peak interval: **2026-08-21, 2026-09-02, 2026-09-14**. Calibrated both sides: **YES**. Temporal verdict: **PARTIAL**.
- **Polarization MODE CHANGE across pair**: compare only a demonstrably common frequency/channel after checking bandwidth, RTC and quality; do not subtract unlike polarizations.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-07-04 PROVISIONAL/DHDH [P05023]
  - 2026-07-16 PROVISIONAL/DHDH [P05023]
  - 2026-08-21 PROVISIONAL/QPDH [P05023]
  - 2026-09-02 PROVISIONAL/QPDH [P05023]
  - 2026-09-14 PROVISIONAL/QPDH [P05023]
  - 2026-09-26 PROVISIONAL/QPDH [P05023]
  - 2026-10-08 PROVISIONAL/DHDH [P05023]
  - 2026-10-20 PROVISIONAL/DHDH [P05023]
  - 2026-11-01 UR/DHDH [P05023]
  - 2026-11-01 VALIDATED/DHDH [P05036]

### 15. Krasheninnikov
- Point: `159.75, 54.59`; supplied event/peak interval: **2025-12-01..2026-08-31**; expanded inventory: **2025-10-02..2026-10-30**.
- GCOV whole-record total: **45 granules**, 45 distinct UTC dates across tracks; indexed extent: 2026-06-18..2026-11-02.
- [Replay GCOV query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%28159.75+54.59%29&output=geojson).
- GUNW: not queried (not requested for this candidate).

#### 008A_029
- GCOV whole-record count: **10 granules / 10 distinct dates**. Expanded-window GCOV: **10 granules**.
- LAST before start: **NONE in whole indexed record**; FIRST on/after start: **2026-06-26 PROVISIONAL/DHDH (P05023)**; gap: **N/A days**.
- Date(s) within event/peak interval: **2026-06-26, 2026-07-08, 2026-07-20, 2026-08-13, 2026-08-25**. Calibrated both sides: **NO**. Temporal verdict: **MISSED**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-26 PROVISIONAL/DHDH [P05023]
  - 2026-07-08 PROVISIONAL/DHDH [P05023]
  - 2026-07-20 PROVISIONAL/DHDH [P05023]
  - 2026-08-13 PROVISIONAL/DHDH [P05023]
  - 2026-08-25 PROVISIONAL/DHDH [P05023]
  - 2026-09-06 PROVISIONAL/DHDH [P05023]
  - 2026-09-18 PROVISIONAL/DHDH [P05023]
  - 2026-09-30 PROVISIONAL/DHDH [P05023]
  - 2026-10-12 PROVISIONAL/DHDH [P05023]
  - 2026-10-24 VALIDATED/DHDH [P05036]

#### 060D_061
- GCOV whole-record count: **11 granules / 11 distinct dates**. Expanded-window GCOV: **11 granules**.
- LAST before start: **NONE in whole indexed record**; FIRST on/after start: **2026-06-18 PROVISIONAL/DHDH (P05023)**; gap: **N/A days**.
- Date(s) within event/peak interval: **2026-06-18, 2026-06-30, 2026-07-12, 2026-07-24, 2026-08-17, 2026-08-29**. Calibrated both sides: **NO**. Temporal verdict: **MISSED**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-18 PROVISIONAL/DHDH [P05023]
  - 2026-06-30 PROVISIONAL/DHDH [P05023]
  - 2026-07-12 PROVISIONAL/DHDH [P05023]
  - 2026-07-24 PROVISIONAL/DHDH [P05023]
  - 2026-08-17 PROVISIONAL/DHDH [P05023]
  - 2026-08-29 PROVISIONAL/DHDH [P05023]
  - 2026-09-10 PROVISIONAL/DHDH [P05023]
  - 2026-09-22 PROVISIONAL/DHDH [P05023]
  - 2026-10-04 PROVISIONAL/DHDH [P05023]
  - 2026-10-16 PROVISIONAL/DHDH [P05023]
  - 2026-10-28 VALIDATED/DHDH [P05036]

#### 080A_029
- GCOV whole-record count: **1 granules / 1 distinct dates**. Expanded-window GCOV: **1 granules**.
- LAST before start: **NONE in whole indexed record**; FIRST on/after start: **2026-09-23 PROVISIONAL/DHDH (P05023)**; gap: **N/A days**.
- Date(s) within event/peak interval: **NONE**. Calibrated both sides: **NO**. Temporal verdict: **MISSED**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-09-23 PROVISIONAL/DHDH [P05023]

#### 080A_030
- GCOV whole-record count: **1 granules / 1 distinct dates**. Expanded-window GCOV: **1 granules**.
- LAST before start: **NONE in whole indexed record**; FIRST on/after start: **2026-10-29 VALIDATED/DHDH (P05036)**; gap: **N/A days**.
- Date(s) within event/peak interval: **NONE**. Calibrated both sides: **NO**. Temporal verdict: **MISSED**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-10-29 VALIDATED/DHDH [P05036]

#### 109A_029
- GCOV whole-record count: **11 granules / 11 distinct dates**. Expanded-window GCOV: **10 granules**.
- LAST before start: **NONE in whole indexed record**; FIRST on/after start: **2026-06-21 PROVISIONAL/DHDH (P05023)**; gap: **N/A days**.
- Date(s) within event/peak interval: **2026-06-21, 2026-07-03, 2026-07-15, 2026-07-27, 2026-08-20**. Calibrated both sides: **NO**. Temporal verdict: **MISSED**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-21 PROVISIONAL/DHDH [P05023]
  - 2026-07-03 PROVISIONAL/DHDH [P05023]
  - 2026-07-15 PROVISIONAL/DHDH [P05023]
  - 2026-07-27 PROVISIONAL/DHDH [P05023]
  - 2026-08-20 PROVISIONAL/DHDH [P05023]
  - 2026-09-01 PROVISIONAL/DHDH [P05023]
  - 2026-09-13 PROVISIONAL/DHDH [P05023]
  - 2026-09-25 PROVISIONAL/DHDH [P05023]
  - 2026-10-07 PROVISIONAL/DHDH [P05023]
  - 2026-10-19 PROVISIONAL/DHDH [P05023]

#### 132D_061
- GCOV whole-record count: **11 granules / 11 distinct dates**. Expanded-window GCOV: **10 granules**.
- LAST before start: **NONE in whole indexed record**; FIRST on/after start: **2026-06-23 PROVISIONAL/DHDH (P05023)**; gap: **N/A days**.
- Date(s) within event/peak interval: **2026-06-23, 2026-07-05, 2026-07-17, 2026-08-10, 2026-08-22**. Calibrated both sides: **NO**. Temporal verdict: **MISSED**.
- ALL GCOV dates/variants in expanded window (date maturity/polarization-code [CRID], ×N means N catalogue granules):
  - 2026-06-23 PROVISIONAL/DHDH [P05023]
  - 2026-07-05 PROVISIONAL/DHDH [P05023]
  - 2026-07-17 PROVISIONAL/DHDH [P05023]
  - 2026-08-10 PROVISIONAL/DHDH [P05023]
  - 2026-08-22 PROVISIONAL/DHDH [P05023]
  - 2026-09-03 PROVISIONAL/DHDH [P05023]
  - 2026-09-15 PROVISIONAL/DHDH [P05023]
  - 2026-09-27 PROVISIONAL/DHDH [P05023]
  - 2026-10-09 PROVISIONAL/DHDH [P05023]
  - 2026-10-21 PROVISIONAL/DHDH [P05023]

**Interpretation:** the requested Dec 1, 2025 onset has no pre-event GCOV baseline at this point in the indexed record. MISSED refers to onset bracketing, not the whole lava-flow time-series application: Jun–Aug 2026 acquisitions can still support within-event backscatter analysis. A separate, independently verified lava-emplacement date could yield a different pair.

## Final ranking (catalogue timing, not verified event science)

| Event | Best track/frame | Before date | After / peak date | Gap days | Calibrated both sides? | Verdict |
|---|---|---|---|---:|---|---|
| Big Grass Fire | 042D_067 | 2026-07-11 | 2026-07-23 (inside) | 12 | Yes (PROVISIONAL ×2) | CLEAN |
| Jorhat | 040A_015 | 2026-07-10 | 2026-07-22 (inside) | 12 | Yes (PROVISIONAL ×2) | CLEAN |
| Sivasagar | 040A_015 | 2026-07-10 | 2026-07-22 (inside) | 12 | Yes (PROVISIONAL ×2) | CLEAN |
| Golaghat | 040A_015 | 2026-07-10 | 2026-07-22 (inside) | 12 | Yes (PROVISIONAL ×2) | CLEAN |
| Spokane fires | 143D_064 | 2026-08-23 | 2026-09-04 (inside) | 12 | Yes (PROVISIONAL ×2) | CLEAN |
| Little Giant Fire | 172D_064 | 2026-07-08 | 2026-07-20 (inside) | 12 | Yes (PROVISIONAL ×2) | CLEAN |
| Rasuwa Syaphrubesi | 098A_016 | 2026-08-19 | 2026-08-31 (inside) | 12 | Yes (PROVISIONAL ×2) | CLEAN |
| Trishuli Betrawati | 098A_016 | 2026-08-19 | 2026-08-31 (inside) | 12 | Yes (PROVISIONAL ×2) | CLEAN |
| La Guaira | 061A_007 | 2026-06-18 | 2026-06-30 (inside) | 12 | Yes (PROVISIONAL ×2) | CLEAN |
| Tonle Sap | 083A_008 | 2026-08-30 | 2026-09-11 (inside) | 12 | Yes (PROVISIONAL ×2) | CLEAN |
| Battambang | 083A_008 | 2026-08-30 | 2026-09-11 (inside) | 12 | Yes (PROVISIONAL ×2) | CLEAN |
| Central Luzon Pampanga | 133D_081 | 2026-07-17 | 2026-08-10 (inside) | 24 | Yes (PROVISIONAL ×2) | PARTIAL |
| Odisha Balasore | 098A_012 | 2026-07-26 | 2026-08-19 (inside) | 24 | Yes (PROVISIONAL ×2) | PARTIAL |
| Kuttanad | 077D_084 | 2026-07-25 | 2026-08-18 (after peak) | 24 | Yes (PROVISIONAL ×2) | PARTIAL |
| Krasheninnikov | 060D_061 | NONE | 2026-06-18 (inside) | — | No | MISSED |

Ranking prioritizes CLEAN, then peak coverage and earlier on/after-start capture; ties retain candidate order. Best track within each event also favors unchanged polarization-mode code. PROVISIONAL ×2 means the selected before and after are both provisional—not two copies of one date.

## Reproducibility files
- `events_query.py`: query definitions and curl requests; `events_report.py`: aggregation/ranking rules.
- `results/events/queries.json`: exact URLs, timestamp and independent count endpoint responses.
- `results/events/NN_GCOV.geojson`: complete whole-record GCOV metadata for candidate NN; `NN_GUNW.geojson`: GUNW expanded-window results where requested.
- `results/events/NN_metadata.json`: compact per-granule dates, mode, maturity, CRID, filename, collection and track/frame; includes individual duplicates omitted only by ×N shorthand above.
