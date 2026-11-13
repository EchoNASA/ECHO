# Kerala NISAR whole-record inventory (non-UR)

Query completed UTC: 2026-11-13T09:29:37.188026+00:00

## Method and interpretation
- Public anonymous ASF API; dataset=NISAR, processingLevel=GCOV for all 11 points and GUNW for points 5, 6, 7. Whole record, no temporal filter. Exact requests, UTC timestamps, raw results and independent output=count responses are retained in results/kerala/. All returned counts match the count endpoint.
- productionConfiguration=UR is excluded from every inventory/statistic/browse selection below. Maturity is determined from collectionName, not guessed from acquisition dates or CRID. BETA and PROVISIONAL collection suffixes identify those maturities; unsuffixed versioned GCOV/GUNW collections identify VALIDATED.
- TTTA_FFF = zero-padded pathNumber, A/D flight direction, zero-padded frameNumber. Distinct acquisition dates are UTC startTime calendar dates. Multiple versions/modes on one date are shown as separate variants, but count as ONE calibrated date.
- Calibrated means catalogue maturity PROVISIONAL or VALIDATED, not an independent validation of the raster. Months covered and gaps use calibrated dates only, and include all calendar months between first and last calibrated date. A covered month may have only one acquisition.
- Best track is selected by most distinct calibrated GCOV dates, then most calibrated months, then consistent mode, all-true jointObservation, and track name. The summary mode/joint flags are evaluated on CALIBRATED dates/variants only. Each track also reports these flags across its full non-UR record including BETA.
- GUNW is a two-acquisition product: its inventory date is the reference/startTime date; reference→secondary pairs are shown explicitly. Its calibrated-date count is the number of distinct reference dates, not all dates from both endpoints, and is kept separate from GCOV.
- The expected outage check is inclusive UTC calendar dates 2026-07-27..2026-08-10. A pass on a boundary day is flagged, not automatically declared erroneous: the published outage uses exact timestamps (2026-07-27T22:03:25Z..2026-08-10T00:55:27Z).
- Spatial query is point-footprint intersection only: frameCoverage is product metadata, not proof of valid pixels at the point. No downloads, visual impact interpretation, event verification or repo changes were performed.
- ASF API: https://api.daac.asf.alaska.edu/services/search/param ; release/outage context: https://nisar-docs.asf.alaska.edu/availability-overview

## Full per-point, per-track inventory

### 1. Kuttanad — POINT(76.4 9.45)

#### GCOV
- Returned 32 granules; excluded 3 UR; retained **29 non-UR granules** across 2 track/frames. [Replay whole-record query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%2876.4+9.45%29&output=geojson).

##### 077D_084
- Non-UR granules: 17; distinct dates (all maturities): 13; **calibrated dates: 12**.
- First/last calibrated: **2026-06-19 .. 2026-11-10**. Months covered (6): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11. Month gaps: **NONE**.
- Calibrated mode consistent: False; calibrated jointObservation all true: False. Whole-record modes (including BETA): DHDH, DVNA, QPDH; whole-record jointObservation all true: False.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2026-01-14 | BETA; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-19 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Partial; CRID=P05023 |
| 2026-07-01 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Partial; CRID=P05023 |
| 2026-07-13 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-25 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-18 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-30 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-11 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-23 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-05 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-17 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-29 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |
| 2026-11-10 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |

##### 113A_006
- Non-UR granules: 12; distinct dates (all maturities): 12; **calibrated dates: 8**.
- First/last calibrated: **2026-06-22 .. 2026-10-20**. Months covered (5): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): DHDH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-11-18 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-11-30 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05010 |
| 2025-12-24 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-01-05 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-22 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-04 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-21 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-02 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-14 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-08 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-20 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |

### 2. Vembanad-Kochi — POINT(76.3 9.85)

#### GCOV
- Returned 32 granules; excluded 3 UR; retained **29 non-UR granules** across 2 track/frames. [Replay whole-record query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%2876.3+9.85%29&output=geojson).

##### 077D_084
- Non-UR granules: 17; distinct dates (all maturities): 13; **calibrated dates: 12**.
- First/last calibrated: **2026-06-19 .. 2026-11-10**. Months covered (6): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11. Month gaps: **NONE**.
- Calibrated mode consistent: False; calibrated jointObservation all true: False. Whole-record modes (including BETA): DHDH, DVNA, QPDH; whole-record jointObservation all true: False.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2026-01-14 | BETA; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-19 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Partial; CRID=P05023 |
| 2026-07-01 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Partial; CRID=P05023 |
| 2026-07-13 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-25 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-18 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-30 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-11 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-23 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-05 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-17 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-29 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |
| 2026-11-10 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |

##### 113A_006
- Non-UR granules: 12; distinct dates (all maturities): 12; **calibrated dates: 8**.
- First/last calibrated: **2026-06-22 .. 2026-10-20**. Months covered (5): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): DHDH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-11-18 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-11-30 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05010 |
| 2025-12-24 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-01-05 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-22 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-04 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-21 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-02 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-14 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-08 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-20 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |

### 3. Kole-wetlands-Thrissur — POINT(76.1 10.5)

#### GCOV
- Returned 40 granules; excluded 5 UR; retained **35 non-UR granules** across 3 track/frames. [Replay whole-record query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%2876.1+10.5%29&output=geojson).

##### 005D_083
- Non-UR granules: 11; distinct dates (all maturities): 6; **calibrated dates: 5**.
- First/last calibrated: **2026-06-26 .. 2026-11-05**. Months covered (3): 2026-06, 2026-09, 2026-11. Month gaps: **2026-07, 2026-08, 2026-10**.
- Calibrated mode consistent: False; calibrated jointObservation all true: True. Whole-record modes (including BETA): DHDH, DVDV, DVNA, QPDH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-12-16 | BETA; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Partial; CRID=X05009 |
| 2026-06-26 | PROVISIONAL; DVDV; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 |
| 2026-09-06 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 ×2<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 ×2 |
| 2026-09-18 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 |
| 2026-09-30 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 |
| 2026-11-05 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Partial; CRID=P05036 |

##### 077D_083
- Non-UR granules: 12; distinct dates (all maturities): 12; **calibrated dates: 11**.
- First/last calibrated: **2026-06-19 .. 2026-11-10**. Months covered (6): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11. Month gaps: **NONE**.
- Calibrated mode consistent: False; calibrated jointObservation all true: False. Whole-record modes (including BETA): DHDH, QPDH; whole-record jointObservation all true: False.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2026-01-14 | BETA; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-19 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Full; CRID=P05023 |
| 2026-07-01 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Full; CRID=P05023 |
| 2026-07-13 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-25 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-18 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-11 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-23 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-05 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-17 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-29 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |
| 2026-11-10 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |

##### 113A_007
- Non-UR granules: 12; distinct dates (all maturities): 12; **calibrated dates: 8**.
- First/last calibrated: **2026-06-22 .. 2026-10-20**. Months covered (5): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): DHDH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-11-18 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-11-30 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05010 |
| 2025-12-24 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-01-05 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-22 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-04 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-21 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-02 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-14 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-08 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-20 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |

### 4. Idukki-reservoir — POINT(76.95 9.8)

#### GCOV
- Returned 40 granules; excluded 4 UR; retained **36 non-UR granules** across 3 track/frames. [Replay whole-record query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%2876.95+9.8%29&output=geojson).

##### 012A_007
- Non-UR granules: 16; distinct dates (all maturities): 16; **calibrated dates: 11**.
- First/last calibrated: **2026-06-27 .. 2026-11-06**. Months covered (6): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): DHDH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-11-23 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-12-05 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-12-17 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-12-29 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-01-10 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-27 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-09 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-21 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-14 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-07 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-19 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-01 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-13 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-25 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |
| 2026-11-06 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |

##### 077D_083
- Non-UR granules: 3; distinct dates (all maturities): 3; **calibrated dates: 3**.
- First/last calibrated: **2026-07-01 .. 2026-09-23**. Months covered (2): 2026-07, 2026-09. Month gaps: **2026-08**.
- Calibrated mode consistent: False; calibrated jointObservation all true: False. Whole-record modes (including BETA): DHDH, QPDH; whole-record jointObservation all true: False.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2026-07-01 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Full; CRID=P05023 |
| 2026-09-11 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-23 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |

##### 077D_084
- Non-UR granules: 17; distinct dates (all maturities): 13; **calibrated dates: 12**.
- First/last calibrated: **2026-06-19 .. 2026-11-10**. Months covered (6): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11. Month gaps: **NONE**.
- Calibrated mode consistent: False; calibrated jointObservation all true: False. Whole-record modes (including BETA): DHDH, DVNA, QPDH; whole-record jointObservation all true: False.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2026-01-14 | BETA; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-19 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Partial; CRID=P05023 |
| 2026-07-01 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Partial; CRID=P05023 |
| 2026-07-13 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-25 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-18 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-30 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-11 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-23 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-05 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-17 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-29 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |
| 2026-11-10 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |

### 5. Wayanad-Chooralmala — POINT(76.14 11.49)

#### GCOV
- Returned 63 granules; excluded 6 UR; retained **57 non-UR granules** across 5 track/frames. [Replay whole-record query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%2876.14+11.49%29&output=geojson).

##### 005D_083
- Non-UR granules: 15; distinct dates (all maturities): 10; **calibrated dates: 9**.
- First/last calibrated: **2026-06-26 .. 2026-11-05**. Months covered (6): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11. Month gaps: **NONE**.
- Calibrated mode consistent: False; calibrated jointObservation all true: False. Whole-record modes (including BETA): DHDH, DVNA, QPDH; whole-record jointObservation all true: False.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-12-16 | BETA; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Partial; CRID=X05009 |
| 2026-06-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Partial; CRID=P05023 |
| 2026-07-08 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 |
| 2026-07-20 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 |
| 2026-08-13 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 |
| 2026-09-06 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 ×2<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 ×2 |
| 2026-09-18 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 |
| 2026-09-30 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 |
| 2026-10-24 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Partial; CRID=P05036 |
| 2026-11-05 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Partial; CRID=P05036 |

##### 012A_007
- Non-UR granules: 16; distinct dates (all maturities): 16; **calibrated dates: 11**.
- First/last calibrated: **2026-06-27 .. 2026-11-06**. Months covered (6): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): DHDH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-11-23 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-12-05 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-12-17 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-12-29 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-01-10 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-27 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-09 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-21 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-14 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-07 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-19 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-01 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-13 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-25 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |
| 2026-11-06 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |

##### 012A_008
- Non-UR granules: 4; distinct dates (all maturities): 4; **calibrated dates: 2**.
- First/last calibrated: **2026-07-21 .. 2026-10-25**. Months covered (2): 2026-07, 2026-10. Month gaps: **2026-08, 2026-09**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): DHDH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-12-05 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-12-29 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-07-21 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-25 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |

##### 077D_083
- Non-UR granules: 10; distinct dates (all maturities): 10; **calibrated dates: 9**.
- First/last calibrated: **2026-06-19 .. 2026-11-10**. Months covered (6): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11. Month gaps: **NONE**.
- Calibrated mode consistent: False; calibrated jointObservation all true: False. Whole-record modes (including BETA): DHDH, QPDH; whole-record jointObservation all true: False.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2026-01-14 | BETA; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-19 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Full; CRID=P05023 |
| 2026-07-01 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Full; CRID=P05023 |
| 2026-07-13 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-25 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-18 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-23 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-17 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-29 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |
| 2026-11-10 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |

##### 113A_007
- Non-UR granules: 12; distinct dates (all maturities): 12; **calibrated dates: 8**.
- First/last calibrated: **2026-06-22 .. 2026-10-20**. Months covered (5): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): DHDH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-11-18 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-11-30 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05010 |
| 2025-12-24 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-01-05 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-22 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-04 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-21 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-02 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-14 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-08 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-20 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |

#### GUNW
- Returned 41 granules; excluded 2 UR; retained **39 non-UR granules** across 5 track/frames. [Replay whole-record query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GUNW&intersectsWith=POINT%2876.14+11.49%29&output=geojson).

##### 005D_083
- Non-UR granules: 7; distinct dates (all maturities): 5; **calibrated dates: 5**.
- First/last calibrated: **2026-06-26 .. 2026-09-18**. Months covered (3): 2026-06, 2026-07, 2026-09. Month gaps: **2026-08**.
- Calibrated mode consistent: False; calibrated jointObservation all true: True. Whole-record modes (including BETA): SH, SV; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2026-06-26 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Partial; CRID=P05023; pair=2026-06-26 → 2026-07-08 |
| 2026-07-08 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Partial; CRID=P05023; pair=2026-07-08 → 2026-07-20 |
| 2026-07-20 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Partial; CRID=P05023; pair=2026-07-20 → 2026-08-13 |
| 2026-09-06 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Partial; CRID=P05023; pair=2026-09-06 → 2026-09-18<br>PROVISIONAL; SV; mainBandPolarization=["VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-06 → 2026-09-18 |
| 2026-09-18 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Partial; CRID=P05023; pair=2026-09-18 → 2026-09-30<br>PROVISIONAL; SV; mainBandPolarization=["VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-18 → 2026-09-30 |

##### 012A_007
- Non-UR granules: 12; distinct dates (all maturities): 12; **calibrated dates: 8**.
- First/last calibrated: **2026-06-27 .. 2026-10-01**. Months covered (5): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): SH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-11-23 | BETA; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=X05010; pair=2025-11-23 → 2025-12-05 |
| 2025-12-05 | BETA; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=X05010; pair=2025-12-05 → 2025-12-17 |
| 2025-12-17 | BETA; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=X05010; pair=2025-12-17 → 2025-12-29 |
| 2025-12-29 | BETA; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=X05010; pair=2025-12-29 → 2026-01-10 |
| 2026-06-27 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-06-27 → 2026-07-09 |
| 2026-07-09 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-07-09 → 2026-07-21 |
| 2026-07-21 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-07-21 → 2026-08-14 |
| 2026-08-14 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-08-14 → 2026-08-26 |
| 2026-08-26 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-08-26 → 2026-09-07 |
| 2026-09-07 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-07 → 2026-09-19 |
| 2026-09-19 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-19 → 2026-10-01 |
| 2026-10-01 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-10-01 → 2026-10-13 |

##### 012A_008
- Non-UR granules: 3; distinct dates (all maturities): 3; **calibrated dates: 1**.
- First/last calibrated: **2026-07-21 .. 2026-07-21**. Months covered (1): 2026-07. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): SH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-12-05 | BETA; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=X05010; pair=2025-12-05 → 2025-12-17 |
| 2025-12-29 | BETA; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=X05010; pair=2025-12-29 → 2026-01-10 |
| 2026-07-21 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-07-21 → 2026-08-14 |

##### 077D_083
- Non-UR granules: 7; distinct dates (all maturities): 7; **calibrated dates: 7**.
- First/last calibrated: **2026-06-19 .. 2026-09-23**. Months covered (4): 2026-06, 2026-07, 2026-08, 2026-09. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: False. Whole-record modes (including BETA): SH; whole-record jointObservation all true: False.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2026-06-19 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=false; frameCoverage=Full; CRID=P05023; pair=2026-06-19 → 2026-07-01 |
| 2026-07-01 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-07-01 → 2026-07-13 |
| 2026-07-13 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-07-13 → 2026-07-25 |
| 2026-07-25 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-07-25 → 2026-08-18 |
| 2026-08-18 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-08-18 → 2026-08-30 |
| 2026-08-30 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-08-30 → 2026-09-11 |
| 2026-09-23 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-23 → 2026-10-05 |

##### 113A_007
- Non-UR granules: 10; distinct dates (all maturities): 9; **calibrated dates: 7**.
- First/last calibrated: **2026-06-22 .. 2026-10-08**. Months covered (5): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): SH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-11-18 | BETA; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=X05010; pair=2025-11-18 → 2025-11-30<br>BETA; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=X05010; pair=2025-11-18 → 2025-12-24 |
| 2025-12-24 | BETA; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=X05010; pair=2025-12-24 → 2026-01-05 |
| 2026-06-22 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-06-22 → 2026-07-04 |
| 2026-07-04 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-07-04 → 2026-08-21 |
| 2026-08-21 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-08-21 → 2026-09-02 |
| 2026-09-02 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-02 → 2026-09-14 |
| 2026-09-14 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-14 → 2026-09-26 |
| 2026-09-26 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-26 → 2026-10-08 |
| 2026-10-08 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-10-08 → 2026-10-20 |

### 6. Munnar — POINT(77.06 10.09)

#### GCOV
- Returned 32 granules; excluded 4 UR; retained **28 non-UR granules** across 2 track/frames. [Replay whole-record query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%2877.06+10.09%29&output=geojson).

##### 012A_007
- Non-UR granules: 16; distinct dates (all maturities): 16; **calibrated dates: 11**.
- First/last calibrated: **2026-06-27 .. 2026-11-06**. Months covered (6): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): DHDH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-11-23 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-12-05 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-12-17 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-12-29 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-01-10 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-27 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-09 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-21 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-14 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-07 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-19 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-01 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-13 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-25 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |
| 2026-11-06 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |

##### 077D_083
- Non-UR granules: 12; distinct dates (all maturities): 12; **calibrated dates: 11**.
- First/last calibrated: **2026-06-19 .. 2026-11-10**. Months covered (6): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11. Month gaps: **NONE**.
- Calibrated mode consistent: False; calibrated jointObservation all true: False. Whole-record modes (including BETA): DHDH, QPDH; whole-record jointObservation all true: False.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2026-01-14 | BETA; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-19 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Full; CRID=P05023 |
| 2026-07-01 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Full; CRID=P05023 |
| 2026-07-13 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-25 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-18 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-11 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-23 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-05 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-17 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-29 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |
| 2026-11-10 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |

#### GUNW
- Returned 22 granules; excluded 1 UR; retained **21 non-UR granules** across 2 track/frames. [Replay whole-record query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GUNW&intersectsWith=POINT%2877.06+10.09%29&output=geojson).

##### 012A_007
- Non-UR granules: 12; distinct dates (all maturities): 12; **calibrated dates: 8**.
- First/last calibrated: **2026-06-27 .. 2026-10-01**. Months covered (5): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): SH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-11-23 | BETA; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=X05010; pair=2025-11-23 → 2025-12-05 |
| 2025-12-05 | BETA; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=X05010; pair=2025-12-05 → 2025-12-17 |
| 2025-12-17 | BETA; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=X05010; pair=2025-12-17 → 2025-12-29 |
| 2025-12-29 | BETA; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=X05010; pair=2025-12-29 → 2026-01-10 |
| 2026-06-27 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-06-27 → 2026-07-09 |
| 2026-07-09 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-07-09 → 2026-07-21 |
| 2026-07-21 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-07-21 → 2026-08-14 |
| 2026-08-14 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-08-14 → 2026-08-26 |
| 2026-08-26 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-08-26 → 2026-09-07 |
| 2026-09-07 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-07 → 2026-09-19 |
| 2026-09-19 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-19 → 2026-10-01 |
| 2026-10-01 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-10-01 → 2026-10-13 |

##### 077D_083
- Non-UR granules: 9; distinct dates (all maturities): 9; **calibrated dates: 9**.
- First/last calibrated: **2026-06-19 .. 2026-10-05**. Months covered (5): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: False. Whole-record modes (including BETA): SH; whole-record jointObservation all true: False.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2026-06-19 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=false; frameCoverage=Full; CRID=P05023; pair=2026-06-19 → 2026-07-01 |
| 2026-07-01 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-07-01 → 2026-07-13 |
| 2026-07-13 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-07-13 → 2026-07-25 |
| 2026-07-25 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-07-25 → 2026-08-18 |
| 2026-08-18 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-08-18 → 2026-08-30 |
| 2026-08-30 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-08-30 → 2026-09-11 |
| 2026-09-11 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-11 → 2026-09-23 |
| 2026-09-23 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-23 → 2026-10-05 |
| 2026-10-05 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-10-05 → 2026-10-17 |

### 7. Vilangad-Kozhikode — POINT(75.67 11.73)

#### GCOV
- Returned 37 granules; excluded 3 UR; retained **34 non-UR granules** across 3 track/frames. [Replay whole-record query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%2875.67+11.73%29&output=geojson).

##### 005D_082
- Non-UR granules: 7; distinct dates (all maturities): 7; **calibrated dates: 6**.
- First/last calibrated: **2026-06-26 .. 2026-11-05**. Months covered (4): 2026-06, 2026-08, 2026-09, 2026-11. Month gaps: **2026-07, 2026-10**.
- Calibrated mode consistent: False; calibrated jointObservation all true: False. Whole-record modes (including BETA): DHDH, QPDH; whole-record jointObservation all true: False.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-12-16 | BETA; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Full; CRID=P05023 |
| 2026-08-25 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-06 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-18 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-30 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-11-05 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |

##### 005D_083
- Non-UR granules: 15; distinct dates (all maturities): 10; **calibrated dates: 9**.
- First/last calibrated: **2026-06-26 .. 2026-11-05**. Months covered (6): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11. Month gaps: **NONE**.
- Calibrated mode consistent: False; calibrated jointObservation all true: False. Whole-record modes (including BETA): DHDH, DVNA, QPDH; whole-record jointObservation all true: False.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-12-16 | BETA; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Partial; CRID=X05009 |
| 2026-06-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Partial; CRID=P05023 |
| 2026-07-08 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 |
| 2026-07-20 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 |
| 2026-08-13 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 |
| 2026-09-06 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 ×2<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 ×2 |
| 2026-09-18 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 |
| 2026-09-30 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 |
| 2026-10-24 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Partial; CRID=P05036 |
| 2026-11-05 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Partial; CRID=P05036 |

##### 113A_007
- Non-UR granules: 12; distinct dates (all maturities): 12; **calibrated dates: 8**.
- First/last calibrated: **2026-06-22 .. 2026-10-20**. Months covered (5): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): DHDH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-11-18 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-11-30 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05010 |
| 2025-12-24 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-01-05 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-22 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-04 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-21 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-02 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-14 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-08 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-20 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |

#### GUNW
- Returned 24 granules; excluded 2 UR; retained **22 non-UR granules** across 3 track/frames. [Replay whole-record query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GUNW&intersectsWith=POINT%2875.67+11.73%29&output=geojson).

##### 005D_082
- Non-UR granules: 5; distinct dates (all maturities): 4; **calibrated dates: 4**.
- First/last calibrated: **2026-06-26 .. 2026-09-18**. Months covered (3): 2026-06, 2026-08, 2026-09. Month gaps: **2026-07**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): SH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2026-06-26 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-06-26 → 2026-07-08 |
| 2026-08-25 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-08-25 → 2026-09-06 ×2 |
| 2026-09-06 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-06 → 2026-09-18 |
| 2026-09-18 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-18 → 2026-09-30 |

##### 005D_083
- Non-UR granules: 7; distinct dates (all maturities): 5; **calibrated dates: 5**.
- First/last calibrated: **2026-06-26 .. 2026-09-18**. Months covered (3): 2026-06, 2026-07, 2026-09. Month gaps: **2026-08**.
- Calibrated mode consistent: False; calibrated jointObservation all true: True. Whole-record modes (including BETA): SH, SV; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2026-06-26 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Partial; CRID=P05023; pair=2026-06-26 → 2026-07-08 |
| 2026-07-08 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Partial; CRID=P05023; pair=2026-07-08 → 2026-07-20 |
| 2026-07-20 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Partial; CRID=P05023; pair=2026-07-20 → 2026-08-13 |
| 2026-09-06 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Partial; CRID=P05023; pair=2026-09-06 → 2026-09-18<br>PROVISIONAL; SV; mainBandPolarization=["VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-06 → 2026-09-18 |
| 2026-09-18 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Partial; CRID=P05023; pair=2026-09-18 → 2026-09-30<br>PROVISIONAL; SV; mainBandPolarization=["VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-18 → 2026-09-30 |

##### 113A_007
- Non-UR granules: 10; distinct dates (all maturities): 9; **calibrated dates: 7**.
- First/last calibrated: **2026-06-22 .. 2026-10-08**. Months covered (5): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): SH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-11-18 | BETA; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=X05010; pair=2025-11-18 → 2025-11-30<br>BETA; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=X05010; pair=2025-11-18 → 2025-12-24 |
| 2025-12-24 | BETA; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=X05010; pair=2025-12-24 → 2026-01-05 |
| 2026-06-22 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-06-22 → 2026-07-04 |
| 2026-07-04 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-07-04 → 2026-08-21 |
| 2026-08-21 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-08-21 → 2026-09-02 |
| 2026-09-02 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-02 → 2026-09-14 |
| 2026-09-14 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-14 → 2026-09-26 |
| 2026-09-26 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-09-26 → 2026-10-08 |
| 2026-10-08 | PROVISIONAL; SH; mainBandPolarization=["HH"]; jointObservation=true; frameCoverage=Full; CRID=P05023; pair=2026-10-08 → 2026-10-20 |

### 8. Trivandrum-coast — POINT(76.92 8.47)

#### GCOV
- Returned 47 granules; excluded 4 UR; retained **43 non-UR granules** across 3 track/frames. [Replay whole-record query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%2876.92+8.47%29&output=geojson).

##### 012A_006
- Non-UR granules: 16; distinct dates (all maturities): 16; **calibrated dates: 11**.
- First/last calibrated: **2026-06-27 .. 2026-11-06**. Months covered (6): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): DHDH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-11-23 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-12-05 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-12-17 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-12-29 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-01-10 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-27 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-09 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-21 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-14 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-07 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-19 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-01 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-13 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-25 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |
| 2026-11-06 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |

##### 077D_084
- Non-UR granules: 15; distinct dates (all maturities): 11; **calibrated dates: 10**.
- First/last calibrated: **2026-07-13 .. 2026-11-10**. Months covered (5): 2026-07, 2026-08, 2026-09, 2026-10, 2026-11. Month gaps: **NONE**.
- Calibrated mode consistent: False; calibrated jointObservation all true: True. Whole-record modes (including BETA): DHDH, DVNA, QPDH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2026-01-14 | BETA; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-07-13 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-25 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-18 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-30 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-11 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-23 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-05 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-17 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-29 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |
| 2026-11-10 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |

##### 113A_006
- Non-UR granules: 12; distinct dates (all maturities): 12; **calibrated dates: 8**.
- First/last calibrated: **2026-06-22 .. 2026-10-20**. Months covered (5): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): DHDH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-11-18 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-11-30 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05010 |
| 2025-12-24 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-01-05 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-22 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-04 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-21 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-02 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-14 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-08 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-20 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |

### 9. Periyar-Aluva — POINT(76.35 10.11)

#### GCOV
- Returned 31 granules; excluded 5 UR; retained **26 non-UR granules** across 4 track/frames. [Replay whole-record query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%2876.35+10.11%29&output=geojson).

##### 077D_083
- Non-UR granules: 12; distinct dates (all maturities): 12; **calibrated dates: 11**.
- First/last calibrated: **2026-06-19 .. 2026-11-10**. Months covered (6): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11. Month gaps: **NONE**.
- Calibrated mode consistent: False; calibrated jointObservation all true: False. Whole-record modes (including BETA): DHDH, QPDH; whole-record jointObservation all true: False.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2026-01-14 | BETA; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-19 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Full; CRID=P05023 |
| 2026-07-01 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Full; CRID=P05023 |
| 2026-07-13 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-25 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-18 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-11 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-23 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-05 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-17 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-29 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |
| 2026-11-10 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |

##### 077D_084
- Non-UR granules: 1; distinct dates (all maturities): 1; **calibrated dates: 1**.
- First/last calibrated: **2026-10-29 .. 2026-10-29**. Months covered (1): 2026-10. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): DHDH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2026-10-29 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |

##### 113A_006
- Non-UR granules: 1; distinct dates (all maturities): 1; **calibrated dates: 1**.
- First/last calibrated: **2026-07-04 .. 2026-07-04**. Months covered (1): 2026-07. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): DHDH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2026-07-04 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |

##### 113A_007
- Non-UR granules: 12; distinct dates (all maturities): 12; **calibrated dates: 8**.
- First/last calibrated: **2026-06-22 .. 2026-10-20**. Months covered (5): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): DHDH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-11-18 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-11-30 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05010 |
| 2025-12-24 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-01-05 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-22 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-04 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-21 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-02 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-14 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-08 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-20 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |

### 10. Banasura-Sagar — POINT(75.95 11.67)

#### GCOV
- Returned 37 granules; excluded 3 UR; retained **34 non-UR granules** across 3 track/frames. [Replay whole-record query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%2875.95+11.67%29&output=geojson).

##### 005D_082
- Non-UR granules: 7; distinct dates (all maturities): 7; **calibrated dates: 6**.
- First/last calibrated: **2026-06-26 .. 2026-11-05**. Months covered (4): 2026-06, 2026-08, 2026-09, 2026-11. Month gaps: **2026-07, 2026-10**.
- Calibrated mode consistent: False; calibrated jointObservation all true: False. Whole-record modes (including BETA): DHDH, QPDH; whole-record jointObservation all true: False.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-12-16 | BETA; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Full; CRID=P05023 |
| 2026-08-25 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-06 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-18 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-30 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-11-05 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |

##### 005D_083
- Non-UR granules: 15; distinct dates (all maturities): 10; **calibrated dates: 9**.
- First/last calibrated: **2026-06-26 .. 2026-11-05**. Months covered (6): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11. Month gaps: **NONE**.
- Calibrated mode consistent: False; calibrated jointObservation all true: False. Whole-record modes (including BETA): DHDH, DVNA, QPDH; whole-record jointObservation all true: False.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-12-16 | BETA; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Partial; CRID=X05009 |
| 2026-06-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Partial; CRID=P05023 |
| 2026-07-08 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 |
| 2026-07-20 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 |
| 2026-08-13 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 |
| 2026-09-06 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 ×2<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 ×2 |
| 2026-09-18 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 |
| 2026-09-30 | PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023<br>PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Partial; CRID=P05023 |
| 2026-10-24 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Partial; CRID=P05036 |
| 2026-11-05 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Partial; CRID=P05036 |

##### 113A_007
- Non-UR granules: 12; distinct dates (all maturities): 12; **calibrated dates: 8**.
- First/last calibrated: **2026-06-22 .. 2026-10-20**. Months covered (5): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): DHDH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-11-18 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-11-30 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05010 |
| 2025-12-24 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-01-05 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-22 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-04 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-21 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-02 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-14 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-08 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-20 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |

### 11. Kasaragod — POINT(75.0 12.4)

#### GCOV
- Returned 24 granules; excluded 1 UR; retained **23 non-UR granules** across 2 track/frames. [Replay whole-record query](https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT%2875.0+12.4%29&output=geojson).

##### 005D_082
- Non-UR granules: 11; distinct dates (all maturities): 11; **calibrated dates: 10**.
- First/last calibrated: **2026-06-26 .. 2026-11-05**. Months covered (6): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11. Month gaps: **NONE**.
- Calibrated mode consistent: False; calibrated jointObservation all true: False. Whole-record modes (including BETA): DHDH, QPDH; whole-record jointObservation all true: False.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-12-16 | BETA; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Full; CRID=P05023 |
| 2026-07-08 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-20 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-13 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-25 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-06 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-18 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-30 | PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-24 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |
| 2026-11-05 | VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036 |

##### 113A_008
- Non-UR granules: 12; distinct dates (all maturities): 12; **calibrated dates: 8**.
- First/last calibrated: **2026-06-22 .. 2026-10-20**. Months covered (5): 2026-06, 2026-07, 2026-08, 2026-09, 2026-10. Month gaps: **NONE**.
- Calibrated mode consistent: True; calibrated jointObservation all true: True. Whole-record modes (including BETA): DHDH; whole-record jointObservation all true: True.
- Outage-calendar-window acquisitions: NONE.

| Distinct date | Maturity / mode / main polarization / joint / coverage / CRID variants |
|---|---|
| 2025-11-18 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2025-11-30 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05010 |
| 2025-12-24 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-01-05 | BETA; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=X05009 |
| 2026-06-22 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-07-04 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-08-21 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-02 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-14 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-09-26 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-08 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |
| 2026-10-20 | PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023 |

## Summary — best GCOV track (calibrated dates only)

| Point | Best track/frame | N calibrated dates | Span | Modes consistent? | jointObservation all true? | Months covered |
|---|---|---:|---|---|---|---|
| Kuttanad | 077D_084 | 12 | 2026-06-19 .. 2026-11-10 | No | No | 6: 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11 |
| Vembanad-Kochi | 077D_084 | 12 | 2026-06-19 .. 2026-11-10 | No | No | 6: 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11 |
| Kole-wetlands-Thrissur | 077D_083 | 11 | 2026-06-19 .. 2026-11-10 | No | No | 6: 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11 |
| Idukki-reservoir | 077D_084 | 12 | 2026-06-19 .. 2026-11-10 | No | No | 6: 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11 |
| Wayanad-Chooralmala | 012A_007 | 11 | 2026-06-27 .. 2026-11-06 | Yes | Yes | 6: 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11 |
| Munnar | 012A_007 | 11 | 2026-06-27 .. 2026-11-06 | Yes | Yes | 6: 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11 |
| Vilangad-Kozhikode | 005D_083 | 9 | 2026-06-26 .. 2026-11-05 | No | No | 6: 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11 |
| Trivandrum-coast | 012A_006 | 11 | 2026-06-27 .. 2026-11-06 | Yes | Yes | 6: 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11 |
| Periyar-Aluva | 077D_083 | 11 | 2026-06-19 .. 2026-11-10 | No | No | 6: 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11 |
| Banasura-Sagar | 005D_083 | 9 | 2026-06-26 .. 2026-11-05 | No | No | 6: 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11 |
| Kasaragod | 005D_082 | 10 | 2026-06-26 .. 2026-11-05 | No | No | 6: 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11 |

## Requested LATLON browse PNGs — non-UR best GCOV track

Nearest means minimum absolute UTC calendar-day difference, preferring an earlier date if equidistant. Search is over the entire non-UR best-track record; PROVISIONAL/VALIDATED is preferred over BETA when selecting a version of the same date, and P CRIDs over X CRIDs. Each row explicitly reports actual date and offset; an exact-date product is never implied when absent.

### 1. Kuttanad — 077D_084
- Requested **2026-06-20** → actual **2026-06-19** (nearest, -1 days); PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Partial; CRID=P05023; product `NISAR_L2_PR_GCOV_023_077_D_084_4005_DHDH_A_20260619T132029_20260619T132049_P05023_N_P_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_023_077_D_084_4005_DHDH_A_20260619T132029_20260619T132049_P05023_N_P_J_001/NISAR_L2_PR_GCOV_023_077_D_084_4005_DHDH_A_20260619T132029_20260619T132049_P05023_N_P_J_001_LATLON.png
- Requested **2026-07-25** → actual **2026-07-25** (EXACT); PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; product `NISAR_L2_PR_GCOV_026_077_D_084_4005_DHDH_A_20260725T132027_20260725T132100_P05023_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_026_077_D_084_4005_DHDH_A_20260725T132027_20260725T132100_P05023_N_F_J_001/NISAR_L2_PR_GCOV_026_077_D_084_4005_DHDH_A_20260725T132027_20260725T132100_P05023_N_F_J_001_LATLON.png
- Requested **2026-08-18** → actual **2026-08-18** (EXACT); PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; product `NISAR_L2_PR_GCOV_028_077_D_084_4005_DHDH_A_20260818T132026_20260818T132059_P05023_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_028_077_D_084_4005_DHDH_A_20260818T132026_20260818T132059_P05023_N_F_J_001/NISAR_L2_PR_GCOV_028_077_D_084_4005_DHDH_A_20260818T132026_20260818T132059_P05023_N_F_J_001_LATLON.png
- Requested **2026-09-11** → actual **2026-09-11** (EXACT); PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; product `NISAR_L2_PR_GCOV_030_077_D_084_2000_DVNA_M_20260911T132026_20260911T132100_P05023_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_030_077_D_084_2000_DVNA_M_20260911T132026_20260911T132100_P05023_N_F_J_001/NISAR_L2_PR_GCOV_030_077_D_084_2000_DVNA_M_20260911T132026_20260911T132100_P05023_N_F_J_001_LATLON.png
- Requested **2026-10-05** → actual **2026-10-05** (EXACT); PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; product `NISAR_L2_PR_GCOV_032_077_D_084_2000_DVNA_M_20261005T132026_20261005T132100_P05023_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_032_077_D_084_2000_DVNA_M_20261005T132026_20261005T132100_P05023_N_F_J_001/NISAR_L2_PR_GCOV_032_077_D_084_2000_DVNA_M_20261005T132026_20261005T132100_P05023_N_F_J_001_LATLON.png
- Requested **2026-10-29** → actual **2026-10-29** (EXACT); VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036; product `NISAR_L2_PR_GCOV_034_077_D_084_4005_DHDH_A_20261029T132026_20261029T132100_P05036_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_V1/NISAR_L2_PR_GCOV_034_077_D_084_4005_DHDH_A_20261029T132026_20261029T132100_P05036_N_F_J_001/NISAR_L2_PR_GCOV_034_077_D_084_4005_DHDH_A_20261029T132026_20261029T132100_P05036_N_F_J_001_LATLON.png
- Requested **2026-11-10** → actual **2026-11-10** (EXACT); VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036; product `NISAR_L2_PR_GCOV_035_077_D_084_4005_DHDH_A_20261110T132027_20261110T132100_P05036_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_V1/NISAR_L2_PR_GCOV_035_077_D_084_4005_DHDH_A_20261110T132027_20261110T132100_P05036_N_F_J_001/NISAR_L2_PR_GCOV_035_077_D_084_4005_DHDH_A_20261110T132027_20261110T132100_P05036_N_F_J_001_LATLON.png

### 3. Kole-wetlands-Thrissur — 077D_083
- Requested **2026-06-20** → actual **2026-06-19** (nearest, -1 days); PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Full; CRID=P05023; product `NISAR_L2_PR_GCOV_023_077_D_083_4005_DHDH_A_20260619T131956_20260619T132030_P05023_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_023_077_D_083_4005_DHDH_A_20260619T131956_20260619T132030_P05023_N_F_J_001/NISAR_L2_PR_GCOV_023_077_D_083_4005_DHDH_A_20260619T131956_20260619T132030_P05023_N_F_J_001_LATLON.png
- Requested **2026-07-25** → actual **2026-07-25** (EXACT); PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; product `NISAR_L2_PR_GCOV_026_077_D_083_4005_DHDH_A_20260725T131954_20260725T132028_P05023_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_026_077_D_083_4005_DHDH_A_20260725T131954_20260725T132028_P05023_N_F_J_001/NISAR_L2_PR_GCOV_026_077_D_083_4005_DHDH_A_20260725T131954_20260725T132028_P05023_N_F_J_001_LATLON.png
- Requested **2026-08-18** → actual **2026-08-18** (EXACT); PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; product `NISAR_L2_PR_GCOV_028_077_D_083_4005_DHDH_A_20260818T131953_20260818T132027_P05023_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_028_077_D_083_4005_DHDH_A_20260818T131953_20260818T132027_P05023_N_F_J_001/NISAR_L2_PR_GCOV_028_077_D_083_4005_DHDH_A_20260818T131953_20260818T132027_P05023_N_F_J_001_LATLON.png
- Requested **2026-09-11** → actual **2026-09-11** (EXACT); PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; product `NISAR_L2_PR_GCOV_030_077_D_083_2005_QPDH_A_20260911T131952_20260911T132027_P05023_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_030_077_D_083_2005_QPDH_A_20260911T131952_20260911T132027_P05023_N_F_J_001/NISAR_L2_PR_GCOV_030_077_D_083_2005_QPDH_A_20260911T131952_20260911T132027_P05023_N_F_J_001_LATLON.png
- Requested **2026-10-05** → actual **2026-10-05** (EXACT); PROVISIONAL; QPDH; mainBandPolarization=["HH", "HV", "VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; product `NISAR_L2_PR_GCOV_032_077_D_083_2005_QPDH_A_20261005T131952_20261005T132027_P05023_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_032_077_D_083_2005_QPDH_A_20261005T131952_20261005T132027_P05023_N_F_J_001/NISAR_L2_PR_GCOV_032_077_D_083_2005_QPDH_A_20261005T131952_20261005T132027_P05023_N_F_J_001_LATLON.png
- Requested **2026-10-29** → actual **2026-10-29** (EXACT); VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036; product `NISAR_L2_PR_GCOV_034_077_D_083_4005_DHDH_A_20261029T131953_20261029T132027_P05036_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_V1/NISAR_L2_PR_GCOV_034_077_D_083_4005_DHDH_A_20261029T131953_20261029T132027_P05036_N_F_J_001/NISAR_L2_PR_GCOV_034_077_D_083_4005_DHDH_A_20261029T131953_20261029T132027_P05036_N_F_J_001_LATLON.png
- Requested **2026-11-10** → actual **2026-11-10** (EXACT); VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036; product `NISAR_L2_PR_GCOV_035_077_D_083_4005_DHDH_A_20261110T131953_20261110T132028_P05036_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_V1/NISAR_L2_PR_GCOV_035_077_D_083_4005_DHDH_A_20261110T131953_20261110T132028_P05036_N_F_J_001/NISAR_L2_PR_GCOV_035_077_D_083_4005_DHDH_A_20261110T131953_20261110T132028_P05036_N_F_J_001_LATLON.png

### 4. Idukki-reservoir — 077D_084
- Requested **2026-06-20** → actual **2026-06-19** (nearest, -1 days); PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=false; frameCoverage=Partial; CRID=P05023; product `NISAR_L2_PR_GCOV_023_077_D_084_4005_DHDH_A_20260619T132029_20260619T132049_P05023_N_P_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_023_077_D_084_4005_DHDH_A_20260619T132029_20260619T132049_P05023_N_P_J_001/NISAR_L2_PR_GCOV_023_077_D_084_4005_DHDH_A_20260619T132029_20260619T132049_P05023_N_P_J_001_LATLON.png
- Requested **2026-07-25** → actual **2026-07-25** (EXACT); PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; product `NISAR_L2_PR_GCOV_026_077_D_084_4005_DHDH_A_20260725T132027_20260725T132100_P05023_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_026_077_D_084_4005_DHDH_A_20260725T132027_20260725T132100_P05023_N_F_J_001/NISAR_L2_PR_GCOV_026_077_D_084_4005_DHDH_A_20260725T132027_20260725T132100_P05023_N_F_J_001_LATLON.png
- Requested **2026-08-18** → actual **2026-08-18** (EXACT); PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; product `NISAR_L2_PR_GCOV_028_077_D_084_4005_DHDH_A_20260818T132026_20260818T132059_P05023_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_028_077_D_084_4005_DHDH_A_20260818T132026_20260818T132059_P05023_N_F_J_001/NISAR_L2_PR_GCOV_028_077_D_084_4005_DHDH_A_20260818T132026_20260818T132059_P05023_N_F_J_001_LATLON.png
- Requested **2026-09-11** → actual **2026-09-11** (EXACT); PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; product `NISAR_L2_PR_GCOV_030_077_D_084_2000_DVNA_M_20260911T132026_20260911T132100_P05023_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_030_077_D_084_2000_DVNA_M_20260911T132026_20260911T132100_P05023_N_F_J_001/NISAR_L2_PR_GCOV_030_077_D_084_2000_DVNA_M_20260911T132026_20260911T132100_P05023_N_F_J_001_LATLON.png
- Requested **2026-10-05** → actual **2026-10-05** (EXACT); PROVISIONAL; DVNA; mainBandPolarization=["VH", "VV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; product `NISAR_L2_PR_GCOV_032_077_D_084_2000_DVNA_M_20261005T132026_20261005T132100_P05023_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_032_077_D_084_2000_DVNA_M_20261005T132026_20261005T132100_P05023_N_F_J_001/NISAR_L2_PR_GCOV_032_077_D_084_2000_DVNA_M_20261005T132026_20261005T132100_P05023_N_F_J_001_LATLON.png
- Requested **2026-10-29** → actual **2026-10-29** (EXACT); VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036; product `NISAR_L2_PR_GCOV_034_077_D_084_4005_DHDH_A_20261029T132026_20261029T132100_P05036_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_V1/NISAR_L2_PR_GCOV_034_077_D_084_4005_DHDH_A_20261029T132026_20261029T132100_P05036_N_F_J_001/NISAR_L2_PR_GCOV_034_077_D_084_4005_DHDH_A_20261029T132026_20261029T132100_P05036_N_F_J_001_LATLON.png
- Requested **2026-11-10** → actual **2026-11-10** (EXACT); VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036; product `NISAR_L2_PR_GCOV_035_077_D_084_4005_DHDH_A_20261110T132027_20261110T132100_P05036_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_V1/NISAR_L2_PR_GCOV_035_077_D_084_4005_DHDH_A_20261110T132027_20261110T132100_P05036_N_F_J_001/NISAR_L2_PR_GCOV_035_077_D_084_4005_DHDH_A_20261110T132027_20261110T132100_P05036_N_F_J_001_LATLON.png

### 5. Wayanad-Chooralmala — 012A_007
- Requested **2026-06-20** → actual **2026-06-27** (nearest, +7 days); PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; product `NISAR_L2_PR_GCOV_024_012_A_007_4005_DHDH_A_20260627T002415_20260627T002450_P05023_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_024_012_A_007_4005_DHDH_A_20260627T002415_20260627T002450_P05023_N_F_J_001/NISAR_L2_PR_GCOV_024_012_A_007_4005_DHDH_A_20260627T002415_20260627T002450_P05023_N_F_J_001_LATLON.png
- Requested **2026-07-25** → actual **2026-07-21** (nearest, -4 days); PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; product `NISAR_L2_PR_GCOV_026_012_A_007_4005_DHDH_A_20260721T002414_20260721T002448_P05023_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_026_012_A_007_4005_DHDH_A_20260721T002414_20260721T002448_P05023_N_F_J_001/NISAR_L2_PR_GCOV_026_012_A_007_4005_DHDH_A_20260721T002414_20260721T002448_P05023_N_F_J_001_LATLON.png
- Requested **2026-08-18** → actual **2026-08-14** (nearest, -4 days); PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; product `NISAR_L2_PR_GCOV_028_012_A_007_4005_DHDH_A_20260814T002413_20260814T002447_P05023_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_028_012_A_007_4005_DHDH_A_20260814T002413_20260814T002447_P05023_N_F_J_001/NISAR_L2_PR_GCOV_028_012_A_007_4005_DHDH_A_20260814T002413_20260814T002447_P05023_N_F_J_001_LATLON.png
- Requested **2026-09-11** → actual **2026-09-07** (nearest, -4 days); PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; product `NISAR_L2_PR_GCOV_030_012_A_007_4005_DHDH_A_20260907T002412_20260907T002447_P05023_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_030_012_A_007_4005_DHDH_A_20260907T002412_20260907T002447_P05023_N_F_J_001/NISAR_L2_PR_GCOV_030_012_A_007_4005_DHDH_A_20260907T002412_20260907T002447_P05023_N_F_J_001_LATLON.png
- Requested **2026-10-05** → actual **2026-10-01** (nearest, -4 days); PROVISIONAL; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05023; product `NISAR_L2_PR_GCOV_032_012_A_007_4005_DHDH_A_20261001T002412_20261001T002447_P05023_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_PROVISIONAL_V1/NISAR_L2_PR_GCOV_032_012_A_007_4005_DHDH_A_20261001T002412_20261001T002447_P05023_N_F_J_001/NISAR_L2_PR_GCOV_032_012_A_007_4005_DHDH_A_20261001T002412_20261001T002447_P05023_N_F_J_001_LATLON.png
- Requested **2026-10-29** → actual **2026-10-25** (nearest, -4 days); VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036; product `NISAR_L2_PR_GCOV_034_012_A_007_4005_DHDH_A_20261025T002413_20261025T002447_P05036_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_V1/NISAR_L2_PR_GCOV_034_012_A_007_4005_DHDH_A_20261025T002413_20261025T002447_P05036_N_F_J_001/NISAR_L2_PR_GCOV_034_012_A_007_4005_DHDH_A_20261025T002413_20261025T002447_P05036_N_F_J_001_LATLON.png
- Requested **2026-11-10** → actual **2026-11-06** (nearest, -4 days); VALIDATED; DHDH; mainBandPolarization=["HH", "HV"]; jointObservation=true; frameCoverage=Full; CRID=P05036; product `NISAR_L2_PR_GCOV_035_012_A_007_4005_DHDH_A_20261106T002413_20261106T002448_P05036_N_F_J_001`:
  - https://nisar.asf.earthdatacloud.nasa.gov/BROWSE/NISAR_L2_GCOV_V1/NISAR_L2_PR_GCOV_035_012_A_007_4005_DHDH_A_20261106T002413_20261106T002448_P05036_N_F_J_001/NISAR_L2_PR_GCOV_035_012_A_007_4005_DHDH_A_20261106T002413_20261106T002448_P05036_N_F_J_001_LATLON.png
