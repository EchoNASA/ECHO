import math
import os
import subprocess
from pathlib import Path

ROOT = Path(os.environ.get("ORION_HOME", Path(__file__).resolve().parent.parent))
DATA = ROOT / "data"
RAW = DATA / "raw"
COG_DIR = DATA / "cog"
MODELS = ROOT / "models"
DB_PATH = DATA / "orion.sqlite"
TILE_INDEX = DATA / "tiles.faiss"
CHANGE_INDEX = DATA / "changes.faiss"
CLIP_CKPT = MODELS / "RemoteCLIP-ViT-B-32.pt"
CD_CKPT = MODELS / "siamdiff_oscd.pt"
WEB = ROOT / "web"

# common analysis grid (10 m is the ANALYSIS spacing, not every sensor's native resolution)
BANDS = ("blue", "green", "red", "nir", "swir1", "swir2")
SAR_BANDS = ("vv", "vh")
RES = 10
TILE_PX = 256
GRID = RES * TILE_PX
MUMBAI_AOI = (72.75, 18.88, 73.10, 19.30)

# sensors: native resolution per family; min mappable change = MIN_CHANGE_NATIVE_PX native pixels
NATIVE_RES_M = {"S2": 10.0, "L89": 30.0, "L7": 30.0, "L5": 30.0, "S1": 20.0}
MIN_CHANGE_NATIVE_PX = 4

# SAR (Sentinel-1)
SAR_SPECKLE_PX = 5
SAR_LOGRATIO_DB = 3.0
SAR_MAX_GAP_DAYS = 24
SAR_GCP_MAX_RESID_PX = 1.0

# organiser evaluation interface
CASE_PX = 64
CASE_CONF_MIN = 0.5

# retrieval
TEXT_PREFIX = "a satellite image of "
ROCCHIO = (1.0, 0.75, 0.25)
EMBED_BATCH_SIZE = 64


# change detection (CVA_FLOOR and STAGE_B_MIN are overwritten by Phase 3 Task 5 tuning)
CVA_FLOOR = 0.12
STAGE_B_MIN = 0.65
MIN_COMPONENT_PX = 4
MIN_CLEAR_FRAC = 0.7
S2_MAX_NODATA_PCT = 20.0  # Earth Search s2:nodata_pixel_percentage; rejects edge-of-swath slivers at select time
MIN_PAIR_GAP_DAYS = 30
AFTER_WINDOW_DAYS = 90
STAGE_B_CONTEXT_PX = 32
MAX_COREG_SHIFT_PX = 5
PIF_QUANTILE = 0.3
RING_PX = 5
HOT_THRESH = 0.02
SUPPRESS = {
    "cloud_nodata": 0.3, "snow": 0.3, "shadow": 0.3,
    "illum_angle_deg": 2.0, "illum_sun_deg": 10.0,
    "edge_frac": 0.8, "coreg_error": 0.5,
}
# prior confidence = sigmoid(bias + sum(w * feature)); replaced progressively by the learned reranker
PRIOR = {
    "bias": -2.0, "stage_a": 0.8, "stage_b": 4.0, "cloud": -6.0, "shadow": -4.0, "snow": -4.0,
    "haze": -3.0, "nodata": -4.0, "d_sun_elev": -0.05, "d_view": -0.05, "season_gap": -0.01, "spectral_angle": 0.1,
    "edge_frac": -2.0, "coreg_error": -3.0, "pif_r2": 1.0, "log_area": 0.3, "sar_support": 0.3,
}

# change typing (spectral-index rules)
VEG_NDVI = 0.3
WATER_DELTA = 0.2
ROAD_ELONGATION = 4.0
VEG_DELTA = -0.15
ZERO_SHOT_MARGIN = 0.02
ZERO_SHOT_PROMPTS = {
    "construction": "a satellite image of new buildings and construction sites",
    "clearance": "a satellite image of cleared bare land",
}

# timeline
USABLE_REGION_FRAC = 0.8
CHANGED_PIX_FRAC = 0.5
EVENT_RATIO = 1.2

# discovery
HDBSCAN_MIN_CLUSTER = 10
CLUSTER_ASSIGN_COS = 0.9
CLUSTER_VOCAB = (
    "water body", "dense urban area", "mangrove forest", "cropland", "forest", "bare land",
    "industrial area", "port with ships", "airport", "highway", "informal settlement",
    "construction site", "wetland", "beach", "park with trees", "railway yard",
)

# review
RERANK_MIN_REVIEWS = 8
RERANK_SHRINK = 20


def code_version():
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                             capture_output=True, text=True, check=True)
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def family(sensor):
    """Sensor family: pixel-level (CVA) comparison is only allowed within one family."""
    if sensor.startswith("S2"):
        return "S2"
    if sensor.startswith("S1"):
        return "S1"
    if sensor in ("LC08", "LC09"):
        return "L89"
    if sensor == "LE07":
        return "L7"
    if sensor in ("LT04", "LT05"):
        return "L5"
    return sensor  # generic sources: the sidecar's sensor name is its own family


def min_change_px(*native_res_m):
    """Minimum mappable change, in analysis pixels, for a pair (uses the coarser native resolution)."""
    return max(MIN_COMPONENT_PX, math.ceil(MIN_CHANGE_NATIVE_PX * (max(native_res_m) / RES) ** 2))
