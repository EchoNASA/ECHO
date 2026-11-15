# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""Full NISAR app config: AOIs, thresholds, disk budget.

GCOV mask semantics, verified 2026-11-13 against a real downloaded granule's HDF5 attributes (not guessed):
  mask == 0   -> "at least one radar sample in the averaging set is partially focused or invalid"
  mask == 255 -> "GCOV pixels outside of the radar acquisition extent" (the dataset's _FillValue)
  mask >= 1   -> valid (subswath number)

Per-AOI granule manifests (one JSON per AOI, {date: {url, granule_id, maturity, size_bytes, mode}}) were built from
a live ASF search on 2026-11-13, deduplicated to the smallest/production-CRID variant per date, and are loaded from
orion/nisar/manifests/<aoi>.json rather than hardcoded here.
"""
import json
import os
from pathlib import Path

import orion.config as ocfg

NISAR_DATA = Path(os.environ.get("NISAR_DATA", ocfg.DATA / "nisar"))
MANIFEST_DIR = Path(__file__).resolve().parent / "manifests"


def data_root() -> Path:
    """Read NISAR_DATA at call time so tests/scripts can monkeypatch it."""
    return NISAR_DATA


GCOV_MASK_INVALID = (0, 255)
DB_CLIP = (-35.0, 10.0)
SPECKLE_PX = 5
NISAR_BUDGET_GB = 20
MISSION_GAPS = [("2026-07-27", "2026-08-10", "NISAR mission data outage")]

# Full-year or event-window study areas. bbox = (lon0, lat0, lon1, lat1). "track" is the primary track whose
# manifest lives in manifests/<key>.json (the one being fetched in this build); "stretch" AOIs are cut first.
AOIS = {
    "nepal_gandak": {
        # 2026-09-16 was excluded here from the start with no documented reason; it's a QPDH_A/config-2005
        # product, same grid-config as the DHDH_M dates (confirmed against real files, see
        # docs/lanes/DATA.md) -- almost certainly excluded by the same over-conservative "different
        # polarization label = incompatible" assumption that build.py's mode check used to make, now fixed.
        # Re-included 2026-11-14.
        # analysis_dates: the one compatible cohort (catalogue config 2005, 20 m grid, production CRID P05023)
        # per docs/lanes/DATA.md Task 5 -- build() uses it as its default selection, since the full manifest
        # mixes configs 2005 and 4005 and cannot be stacked. dry_ref is informational only (no code reads it);
        # note 2026-10-22 is a config-4005 date OUTSIDE the analysis cohort, so it is not a usable in-cohort
        # dry reference.
        "bbox": (83.80, 26.85, 84.60, 27.60), "track": "149D_075", "exclude_dates": [],
        "analysis_dates": ["2026-07-06", "2026-08-23", "2026-09-04", "2026-09-16", "2026-09-28", "2026-10-10"],
        "dry_ref": ("2026-10-22",), "display_res_m": 40, "stretch": False,
        "story": "Record Gandak/Narayani flood; peak Sep 27, imaged Sep 28",
        "checkpoints": [],  # filled below (GANDAK_CHECKPOINTS)
    },
    "nepal_rasuwa": {
        "bbox": (85.15, 27.90, 85.50, 28.25), "track": "098A_016", "exclude_dates": [],
        "analysis_dates": ["2026-06-20", "2026-07-02", "2026-07-14", "2026-07-26", "2026-08-19",
                           "2026-08-31", "2026-09-12", "2026-09-24", "2026-10-06", "2026-10-18"],
        "dry_ref": ("2026-05-27",), "display_res_m": 20, "stretch": False,
        "story": "Aug 26 rock-ice avalanche debris down the Bhote Koshi valley",
    },
    "tonle_sap": {
        "bbox": (103.55, 12.35, 104.55, 13.25), "track": "083A_008", "exclude_dates": [],
        "dry_ref": ("2026-07-13",), "display_res_m": 40, "stretch": False,
        "story": "Lake pulse + flooded-forest double bounce (opener)",
    },
    "central_valley": {
        "bbox": (-120.00, 35.85, -119.30, 36.35), "track": "034A_020", "exclude_dates": [],
        "dry_ref": (), "display_res_m": 20, "stretch": True,
        "story": "Full calibrated year, field-by-field crop cycle",
    },
    "kuttanad": {
        "bbox": (76.25, 9.25, 76.60, 9.75), "track": "077D_084", "exclude_dates": [],
        "dry_ref": (), "display_res_m": 20, "stretch": True,
        "story": "Below-sea-level polders: flooded, pumped, planted",
    },
    # Manifests built from a live ASF search on 2026-11-14 (same convention as the header docstring);
    # tracks picked as the densest cohort intersecting each bbox. "stretch": new, not yet in the core demo.
    "haylibubbi_volcano": {
        "water_rules": False, "water_rules_why": "bare rock, lava and sand are radar-dark",
        # Track 165D_082 is the densest cohort over this AOI but is single-pol (SHSH, HHHH only, no HVHV) --
        # reader.py requires HVHV, so 172A_008 (dual-pol DHDH) is used instead.
        "bbox": (40.55, 13.15, 40.95, 13.55), "track": "172A_008", "exclude_dates": [],
        "dry_ref": ("2025-11-09",), "display_res_m": 20, "stretch": True,
        "story": "Hayli Gubbi (Afar, Ethiopia) erupted Nov 23 2025, its first in ~12,000 years; "
                 "dike-driven crustal deformation",
        # Only 4 of the 28 available dates were fetched (a representative sample); all 4 share one grid/config.
        "analysis_dates": ["2025-11-10", "2025-11-22", "2025-12-04", "2026-10-24"],
    },
    "khumbu_glacier": {
        "water_rules": False, "water_rules_why": "wet snow is radar-dark",
        "bbox": (86.75, 27.90, 87.05, 28.10), "track": "048D_074", "exclude_dates": [],
        "dry_ref": ("2025-11-25",), "display_res_m": 20, "stretch": True,
        "story": "Khumbu Glacier (Everest region, Nepal) seasonal flow and melt, 2025-2026",
        # Only 4 of the 16 available dates were fetched (a representative sample); all 4 share one grid/config.
        "analysis_dates": ["2025-11-25", "2026-07-11", "2026-09-21", "2026-11-08"],
    },
    "lake_poopo": {
        "store_min_event_km2": 0.25,  # store regions >= 25 ha (counts and totals still include all)
        # Altiplano, Bolivia. Track 118A frame 168, one cohort (config 2005, CRID P05023); 2026-11-01 is P05036 and
        # left out like Gandak/Rasuwa's newer-baseline passes.
        "bbox": (-67.35, -19.20, -66.75, -18.40), "track": "118A_168", "exclude_dates": [],
        "analysis_dates": ["2025-11-06", "2025-12-12", "2025-12-24", "2026-01-05", "2026-01-17", "2026-01-29",
                          "2026-02-10", "2026-02-22", "2026-03-06", "2026-03-18", "2026-04-11", "2026-04-23",
                          "2026-05-05", "2026-05-17", "2026-05-29", "2026-06-10", "2026-06-22", "2026-07-04",
                          "2026-07-16", "2026-08-21", "2026-09-02", "2026-09-14", "2026-09-26", "2026-10-08",
                          "2026-10-20"],
        "dry_ref": ("2026-10-20",), "display_res_m": 20, "stretch": True,
        # Wind-roughened shallow water is radar-BRIGHT on windy passes and dark on calm ones, and dry salt crust is
        # radar-dark too, so the dark = water rule fails here; lake area comes from Sentinel-2 (optical_water.json).
        "water_rules": False, "water_rules_why": "wind-roughened shallow water is radar-bright on windy passes and "
                                                  "dark on calm ones, and dry salt crust is radar-dark too",
        "story": "Lake Poopó (Bolivia), the country's second-largest lake, shrinking pass by pass through 2026",
    },
    "vatnajokull": {
        "store_min_event_km2": 0.25,  # store regions >= 25 ha (counts and totals still include all)
        # Southern Vatnajökull, Iceland (Skeiðarárjökull, Breiðamerkurjökull, Jökulsárlón). Track 053D frame 056,
        # evening passes (~21:07 UTC), one cohort (config 4005 resampled to 20 m, CRID P05023); 2026-10-27 is P05036.
        "bbox": (-17.45, 63.85, -16.05, 64.30), "track": "053D_056", "exclude_dates": [],
        "analysis_dates": ["2025-11-01", "2025-11-13", "2025-11-25", "2025-12-07", "2025-12-19", "2025-12-31",
                          "2026-01-12", "2026-01-24", "2026-02-05", "2026-02-17", "2026-03-01", "2026-03-25",
                          "2026-04-06", "2026-04-18", "2026-04-30", "2026-05-12", "2026-05-24", "2026-06-05",
                          "2026-06-17", "2026-06-29", "2026-07-11", "2026-07-23", "2026-08-16", "2026-08-28",
                          "2026-09-09", "2026-09-21", "2026-10-03", "2026-10-15"],
        "dry_ref": ("2026-01-24",), "display_res_m": 20, "stretch": True,
        "water_rules": False, "water_rules_why": "wet snow is radar-dark (shown in the wet-snow layer instead)",
        # dry winter snow reference for the wet-snow (melt) layer
        "melt_ref": ["2025-12-19", "2025-12-31", "2026-01-12", "2026-01-24", "2026-02-05"],
        "story": "Southern Vatnajökull (Iceland): the melt season on Iceland's largest ice cap, pass by pass",
    },
    "crosswhite_fire": {
        "water_rules": False, "water_rules_why": "dry grassland and shadow are radar-dark",
        # Ochoco National Forest, Oregon; real wildfire ignited 2026-07-16. Single NISAR frame (106A_024),
        # confirmed by real footprint geometry to fully contain this bbox -- no cross-frame mosaic needed.
        # 2026-09-13 excluded: HH/HV both jumped +2-3 dB nearly UNIFORMLY across the whole scene (checked
        # per-quadrant, <0.2 dB variation) -- a real fire can't brighten an entire ~2280 km^2 frame evenly;
        # this is a radiometric calibration anomaly on that one pass, not real backscatter change.
        "bbox": (-120.60, 44.50, -119.90, 45.15), "track": "106A_024", "exclude_dates": ["2026-09-13"],
        "analysis_dates": ["2026-06-21", "2026-07-03", "2026-07-15", "2026-07-27", "2026-08-20",
                           "2026-09-01", "2026-09-25", "2026-10-07", "2026-10-19"],
        "dry_ref": ("2026-06-21",), "display_res_m": 20, "stretch": True,
        "story": "Crosswhite Fire (Ochoco NF, Oregon) ignited Jul 16 2026; real forest biomass loss",
    },
}


# Flood check points for nepal_gandak: places where the NISAR preview images and Sentinel-2 suggested new water
# around the Sep 27 2026 peak. The "evidence" numbers are rough estimates from browse previews / optical MNDWI.
# "real_check" records one later check against the real 20 m GCOV stack and the app's own water layer
# (2026-11-14): HH at the pin on 2026-09-04 vs 2026-09-28, and the water share of the box on the same dates.
# status: "supported" = pin HH dropped >= CHECK_DROP_DB and box water share rose; "not_confirmed" otherwise.
# Single-pixel values carry ~1-2 dB speckle; the water layer used was built before the 2026-11-14 code fixes.
_CP_SOURCE = ("NISAR GCOV browse previews (track 149D) + Sentinel-2 L2A MNDWI; "
              "checked against the real GCOV stack on 2026-11-14")
CHECK_DROP_DB = 3.0
_CP_CHECK = {
    "water_dates": ["2026-09-04", "2026-09-28"],
    "change_pair": ["2026-09-16", "2026-09-28"],
    "recovery_date": "2026-10-10",
    "expect": "HH about 4–6 dB lower on 2026-09-28 than 2026-09-04, back up on 2026-10-10 "
              "(rough estimate from preview images)",
}


def _real_check(pin_dhh_db, water_pct_before, water_pct_after):
    ok = pin_dhh_db <= -CHECK_DROP_DB and water_pct_after > water_pct_before
    return {
        "checked_on": "2026-11-14", "pin_dhh_db": pin_dhh_db,
        "water_pct": [water_pct_before, water_pct_after], "result": "supported" if ok else "not_confirmed",
    }


def _checkpoint(cp_id, rank, name, country, bbox, point, dark_km2, drop_pct, s2_before_km2, s2_after_km2,
                after_clear_pct, note, real_check):
    return {
        "id": cp_id, "rank": rank, "name": name, "country": country, "bbox": list(bbox), "point": list(point),
        "status": real_check["result"], "source": _CP_SOURCE, "real_check": real_check,
        "evidence": {
            "nisar_dark_km2": dark_km2, "nisar_drop_pct": drop_pct,
            "s2_before": {"date": "2026-09-21", "water_km2": s2_before_km2},
            "s2_after": {"date": "2026-10-01", "water_km2": s2_after_km2},
            "s2_after_clear_pct": after_clear_pct, "note": note,
        },
        "check": {k: (list(v) if isinstance(v, list) else v) for k, v in _CP_CHECK.items()},
    }


GANDAK_CHECKPOINTS = [
    _checkpoint("gandak-cp1", 1, "Below Valmikinagar barrage (Madanpur/Sidhaw)", "India (Bihar)",
                [83.92, 27.16, 84.00, 27.24], [83.969, 27.233], 18.2, 53, 8.6, 18.7, 68,
                "Best optical confirmation", _real_check(2.8, 25.3, 28.5)),
    _checkpoint("gandak-cp2", 2, "Gandak west of Piprasi", "India (Bihar)",
                [83.97, 27.075, 84.05, 27.155], [83.987, 27.143], 37.3, 38, 1.7, 5.0, 38,
                "Strong radar darkening; partly cloudy after-scene", _real_check(-1.8, 7.2, 10.8)),
    _checkpoint("gandak-cp3", 3, "Gandak near Jogapatti", "India (Bihar)",
                [84.20, 26.85, 84.28, 26.93], [84.250, 26.907], 43.8, 52, 1.3, 5.6, 24,
                "Strongest radar signal; cloudy after-scene", _real_check(-5.0, 9.3, 39.8)),
    _checkpoint("gandak-cp4", 4, "Gandak near Madhubani (Bagaha)", "India (Bihar)",
                [84.08, 26.995, 84.16, 27.075], [84.133, 27.008], 30.4, 44, 2.6, 6.0, 16,
                "Weak optical confirmation (mostly cloud)", _real_check(-5.1, 18.5, 31.4)),
    _checkpoint("gandak-cp5", 5, "East-bank fields south of Bagaha", "India (Bihar)",
                [84.17, 26.945, 84.25, 27.025], [84.176, 27.008], 35.6, 39, 0.9, 4.7, 34,
                "Optical confirmation uncertain (haze)", _real_check(-6.3, 2.1, 12.7)),
]
AOIS["nepal_gandak"]["checkpoints"] = GANDAK_CHECKPOINTS


def checkpoints(name: str, root=None) -> list:
    """Check points for an AOI ([] for unknown AOIs or none), as fresh copies. When `root` is given and
    <root>/<name>/products/checkpoints.json exists (scripts/nisar_build_checkpoints.py: radar vs Sentinel-2),
    that file wins; otherwise the curated list in this module."""
    import copy
    if name not in AOIS:
        return []
    if root is not None:
        path = Path(root) / name / "products" / "checkpoints.json"
        if path.exists():
            return json.loads(path.read_text())
    return copy.deepcopy(AOIS[name].get("checkpoints", []))


def aoi(name: str) -> dict:
    if name not in AOIS:
        raise KeyError(f"unknown AOI {name!r}; known: {sorted(AOIS)}")
    return AOIS[name]


def manifest(name: str) -> dict:
    """{"track": str, "dates": {date: {url, granule_id, maturity, size_bytes, mode}}}; {} if none saved yet."""
    path = MANIFEST_DIR / f"{name}.json"
    if not path.exists():
        return {"track": AOIS[name]["track"], "dates": {}}
    return json.loads(path.read_text())


# Water threshold (Otsu, clipped so a unimodal/no-water scene can't invent a split).
WATER_THR_BOUNDS = (-26.0, -15.0)
WATER_THR_DEFAULT = -20.0
MIN_WATER_SAMPLE = 500
FV_RISE_DB = 3.0
FV_CLASSES = (10, 20, 30, 40, 90, 95)  # ESA WorldCover: trees, shrub, grass, cropland, herb. wetland, mangroves

CHANGE_DB = 3.0
MIN_OBS = 3
MIN_EVENT_PX = 25  # ~1 ha at 20 m
BLOCK_PX = 2048

# Dance Card (moves.py)
MIN_OBS_MOVE = 6
STEADY_AMP_DB = 2.0
STEP_DB = 3.0
SNOW_ICE_CLASS = 70  # ESA WorldCover 'snow and ice' (wet-snow / melt layer)
STEP_NOISE_RATIO = 2.0
MIN_SEG = 3
CYCLE_DB = 3.0
PULSE_DB = 4.0

# Driver explainer (explain.py)
COH_LOW = 0.3

POP_SOURCE = "GHSL GHS-POP R2023A, epoch 2025, 100 m (CC BY 4.0)"
