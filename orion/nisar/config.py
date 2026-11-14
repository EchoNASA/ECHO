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
        "bbox": (83.80, 26.85, 84.60, 27.60), "track": "149D_075", "exclude_dates": [],
        "dry_ref": ("2026-10-22",), "display_res_m": 40, "stretch": False,
        "story": "Record Gandak/Narayani flood; peak Sep 27, imaged Sep 28",
    },
    "nepal_rasuwa": {
        "bbox": (85.15, 27.90, 85.50, 28.25), "track": "098A_016", "exclude_dates": [],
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
        # Track 165D_082 is the densest cohort over this AOI but is single-pol (SHSH, HHHH only, no HVHV) --
        # reader.py requires HVHV, so 172A_008 (dual-pol DHDH) is used instead.
        "bbox": (40.55, 13.15, 40.95, 13.55), "track": "172A_008", "exclude_dates": [],
        "dry_ref": ("2025-11-09",), "display_res_m": 20, "stretch": True,
        "story": "Hayli Gubbi (Afar, Ethiopia) erupted Nov 23 2025, its first in ~12,000 years; "
                 "dike-driven crustal deformation",
    },
    "khumbu_glacier": {
        "bbox": (86.75, 27.90, 87.05, 28.10), "track": "048D_074", "exclude_dates": [],
        "dry_ref": ("2025-11-25",), "display_res_m": 20, "stretch": True,
        "story": "Khumbu Glacier (Everest region, Nepal) seasonal flow and melt, 2025-2026",
    },
    "crosswhite_fire": {
        # Ochoco National Forest, Oregon; real wildfire ignited 2026-07-16. Single NISAR frame (106A_024),
        # confirmed by real footprint geometry to fully contain this bbox -- no cross-frame mosaic needed.
        # 2026-09-13 excluded: HH/HV both jumped +2-3 dB nearly UNIFORMLY across the whole scene (checked
        # per-quadrant, <0.2 dB variation) -- a real fire can't brighten an entire ~2280 km^2 frame evenly;
        # this is a radiometric calibration anomaly on that one pass, not real backscatter change.
        "bbox": (-120.60, 44.50, -119.90, 45.15), "track": "106A_024", "exclude_dates": ["2026-09-13"],
        "dry_ref": ("2026-06-21",), "display_res_m": 20, "stretch": True,
        "story": "Crosswhite Fire (Ochoco NF, Oregon) ignited Jul 16 2026; real forest biomass loss",
    },
}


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
STEP_NOISE_RATIO = 2.0
MIN_SEG = 3
CYCLE_DB = 3.0
PULSE_DB = 4.0

# Driver explainer (explain.py)
COH_LOW = 0.3

POP_SOURCE = "GHSL GHS-POP R2023A, epoch 2025, 100 m (CC BY 4.0)"
