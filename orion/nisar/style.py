# Generated with AI assistance (Codex) — reviewed by Person B
"""Layer styling: what each named layer looks like on the map, and the plain-language legend text that goes with
it. render() never needs the network, the DB, or any heavy library — numpy only."""
import numpy as np

from orion.nisar.moves import MOVES

LAYERS = {
    "hh": {"kind": "gray", "range": (-25.0, 0.0), "per_date": True},
    "hv": {"kind": "gray", "range": (-32.0, -12.0), "per_date": True},
    "water": {"kind": "categorical", "per_date": True},
    "fv": {"kind": "categorical", "per_date": True},
    "burn": {"kind": "categorical", "per_date": True},
    "melt": {"kind": "categorical", "per_date": True},
    "change": {"kind": "categorical", "per_date": False},
    "moves": {"kind": "categorical", "per_date": False},
}

LEGENDS = {
    "hh": {"title": "HH backscatter", "units": "dB", "stops": [[-25, "#000000", "dark"], [0, "#ffffff", "bright"]],
           "explain": "How strongly the radar signal bounces straight back. Smooth water is dark; rough or "
                      "double-bounce surfaces are bright."},
    "hv": {"title": "HV backscatter", "units": "dB", "stops": [[-32, "#000000", "dark"], [-12, "#ffffff", "bright"]],
           "explain": "Cross-polarized return, mostly from scattering inside vegetation canopies. Brighter means "
                      "more leaf/branch volume."},
    "water": {"title": "Open water", "units": "",
              "stops": [[1, "#5E81AC", "water"], [2, "#6E6378", "dark on a slope: likely radar shadow"]],
              "explain": "Smooth open water reflects the radar away like a mirror, so it looks very dark in HH; "
                         "this layer marks those pixels. Where elevation data exists, dark pixels on slopes "
                         "steeper than 10° (where still water can't rest) are shown separately as likely radar "
                         "shadow and are not counted as water, unless an independent map (ESA WorldCover) "
                         "records permanent water there."},
    "fv": {"title": "Flooded vegetation", "units": "", "stops": [[1, "#A3BE8C", "flooded vegetation"]],
           "explain": "Water under plants creates a double bounce (water -> stem -> radar), making HH much "
                      "brighter than in the dry season even though it still looks like forest from above."},
    "burn": {"title": "Possible burn scar", "units": "", "stops": [[1, "#4A2C2A", "HV dropped ≥3 dB vs. earliest pass, on forest"]],
             "explain": "Burned canopy loses its leaves and branches, so cross-polarized (HV) backscatter drops "
                        "(less volume scattering). Counted only on forest/shrub land cover (ESA WorldCover) where that "
                        "layer exists, so curing grass and harvested fields are left out; it still can't tell fire "
                        "apart from logging or storm damage on its own."},
    "melt": {"title": "Wet snow (melting)", "units": "", "stops": [[1, "#5BC0EB", "HH ≥3 dB below dry winter snow"]],
             "explain": "Liquid meltwater in the snowpack absorbs the radar pulse, so wet snow turns dark. Counted only on "
                        "snow and ice (ESA WorldCover), against the average of the dry winter passes. Snow that refreezes "
                        "returns to normal, so this shows where the snow is melting on that pass, not ice lost."},
    "change": {"title": "HH change", "units": "", "stops": [[1, "#D08770", "brighter"], [2, "#5E81AC", "darker"]],
               "explain": "Amber = the surface got brighter between the two dates (often new water under "
                          "vegetation, or a drier/rougher surface). Blue = it got darker (often new open water)."},
    "moves": {"title": "Dance Card: yearly move", "units": "",
              "stops": [[1, "#4C566A", "steady"], [2, "#88C0D0", "pulse"], [3, "#BF616A", "step"],
                        [4, "#A3BE8C", "cycle"], [5, "#B48EAD", "irregular"]],
              "explain": "How this pixel's whole year behaved: steady (little change), pulse (rose and fell back, "
                         "like a flood), step (changed once and stayed changed, like debris or clearing), cycle "
                         "(rose then fell on a crop-like schedule), or irregular (none of the above)."},
}

_CATEGORY_COLOURS = {
    "water": {1: (0x5E, 0x81, 0xAC), 2: (0x6E, 0x63, 0x78)},
    "fv": {1: (0xA3, 0xBE, 0x8C)},
    "burn": {1: (0x4A, 0x2C, 0x2A)},
    "melt": {1: (0x5B, 0xC0, 0xEB)},
    "change": {1: (0xD0, 0x87, 0x70), 2: (0x5E, 0x81, 0xAC)},
    "moves": {i: tuple(int(c[j:j + 2], 16) for j in (1, 3, 5)) for i, c in enumerate(
        ["#000000", "#4C566A", "#88C0D0", "#BF616A", "#A3BE8C", "#B48EAD"]) if i > 0},
}


def _render_gray(data, lo, hi):
    band = data[0]
    u8 = np.round((np.clip(band, lo, hi) - lo) / (hi - lo) * 255)
    u8 = np.nan_to_num(u8, nan=0).astype(np.uint8)
    rgb = np.stack([u8, u8, u8])
    alpha = np.where(np.isfinite(band), 255, 0).astype(np.uint8)
    return rgb, alpha


def _render_categorical(layer, data, only_codes=None):
    codes = data[0]
    colours = _CATEGORY_COLOURS[layer]
    if only_codes is not None:
        colours = {k: v for k, v in colours.items() if k in only_codes}
    rgb = np.zeros((3, *codes.shape), np.uint8)
    alpha = np.zeros(codes.shape, np.uint8)
    for code, (r, g, b) in colours.items():
        m = codes == code
        rgb[0][m], rgb[1][m], rgb[2][m] = r, g, b
        alpha[m] = 255
    return rgb, alpha


DISPLAY_PERCENTILES = (2.0, 98.0)
MIN_DISPLAY_SPAN_DB = 3.0


def display_range(layer, samples):
    """Per-AOI gray stretch: robust percentiles of dB samples pooled across every date, so all dates share
    one scale (per-date stretching would hide real change). Falls back to the fixed range if too few/flat."""
    v = np.asarray(samples, dtype=np.float64).ravel()
    v = v[np.isfinite(v)]
    if v.size < 2:
        return LAYERS[layer]["range"]
    lo, hi = (float(round(x, 1)) for x in np.percentile(v, DISPLAY_PERCENTILES))
    if hi - lo < MIN_DISPLAY_SPAN_DB:
        return LAYERS[layer]["range"]
    return lo, hi


def render(layer, data, mask=None, value_range=None, only_codes=None):
    """data: (bands, H, W) or (H, W). Returns (rgb uint8 (3,H,W), alpha uint8 (H,W)).
    only_codes: categorical layers only; draw just these class codes (e.g. the 3D view drapes only the
    'likely radar shadow' water class because open water is drawn as a 3D surface instead)."""
    if data.ndim == 2:
        data = data[None, ...]
    spec = LAYERS[layer]
    if spec["kind"] == "gray":
        lo, hi = value_range or spec["range"]
        rgb, alpha = _render_gray(data, lo, hi)
    else:
        rgb, alpha = _render_categorical(layer, data, only_codes)
    if mask is not None:
        if mask.ndim == 3:
            mask = mask[0]
        alpha = np.where(mask > 0, alpha, 0).astype(np.uint8)
    return rgb, alpha
