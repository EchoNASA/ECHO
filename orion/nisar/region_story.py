# Generated with AI assistance (Claude Code) — reviewed by lane E (orchestrator)
"""How one change region unfolded over every analysed pass: region-average HH/HV and open-water fraction per
date, land cover, the Dance Card move of the average series, and plain sentences tagged measured / reported /
hypothesis. sample_region() does the raster I/O; story() is pure and never invents a number it wasn't given."""
import datetime
import math

import numpy as np

from orion.nisar.config import CHANGE_DB, MIN_OBS_MOVE
from orion.nisar.moves import MOVES, classify

WORLDCOVER_NAMES = {10: "Tree cover", 20: "Shrubland", 30: "Grassland", 40: "Cropland", 50: "Built-up",
                    60: "Bare / sparse vegetation", 70: "Snow and ice", 80: "Permanent water bodies",
                    90: "Herbaceous wetland", 95: "Mangroves", 100: "Moss and lichen"}
WATER_DRIVERS = {"flooding", "water receding", "flooded vegetation"}


def _window_and_mask(r, geometry):
    from rasterio.features import bounds, geometry_mask
    from rasterio.warp import transform_geom
    from rasterio.windows import Window, from_bounds

    g = transform_geom("EPSG:4326", r.crs, geometry)
    raw = from_bounds(*bounds(g), transform=r.transform)
    col0, row0 = math.floor(raw.col_off), math.floor(raw.row_off)
    win = Window(col0, row0, math.ceil(raw.col_off + raw.width) - col0, math.ceil(raw.row_off + raw.height) - row0)
    try:
        win = win.intersection(Window(0, 0, r.width, r.height))
    except Exception:  # rasterio raises WindowError when the region is off this raster
        return None, None
    if win.width < 1 or win.height < 1:
        return None, None
    mask = geometry_mask([g], out_shape=(int(win.height), int(win.width)), transform=r.window_transform(win),
                         invert=True, all_touched=True)
    return win, mask


def sample_region(geometry, stack_paths, water_paths=None, worldcover_path=None):
    """geometry: GeoJSON in EPSG:4326. stack_paths / water_paths: {date: path}. Returns region means per date
    (HH/HV averaged in linear power, then back to dB) and the land-cover share of the region."""
    import rasterio

    dates = sorted(stack_paths)
    hh, hv, water = [], [], []
    for d in dates:
        with rasterio.open(stack_paths[d]) as r:
            win, mask = _window_and_mask(r, geometry)
            vals = r.read([1, 2], window=win).astype(np.float64) if win is not None else None
        for out, band in ((hh, 0), (hv, 1)):
            v = vals[band][mask] if vals is not None else np.empty(0)
            v = v[np.isfinite(v)]
            out.append(round(float(10 * np.log10(np.mean(10 ** (v / 10)))), 2) if v.size else None)
        wp = (water_paths or {}).get(d)
        if wp is None:
            water.append(None)
            continue
        with rasterio.open(wp) as r:
            win, mask = _window_and_mask(r, geometry)
            w = r.read(1, window=win)[mask] if win is not None else np.empty(0)
        w = w[w != 255]
        water.append(round(float((w == 1).mean()), 3) if w.size else None)

    landcover = None
    if worldcover_path is not None:
        with rasterio.open(worldcover_path) as r:
            win, mask = _window_and_mask(r, geometry)
            lc = r.read(1, window=win)[mask] if win is not None else np.empty(0)
        lc = lc[np.isin(lc, list(WORLDCOVER_NAMES))]
        if lc.size:
            codes, counts = np.unique(lc, return_counts=True)
            landcover = {WORLDCOVER_NAMES[int(c)]: round(float(n) / lc.size, 3)
                         for c, n in sorted(zip(codes, counts), key=lambda x: -x[1])}
    return {"dates": dates, "hh": hh, "hv": hv, "water": water, "landcover": landcover}


def _num(x):
    return x is not None and isinstance(x, (int, float)) and math.isfinite(x)


def _days(a, b):
    return (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days


WATER_PULSE_FRAC = 0.15  # share of the region newly detected as open water on one pass to count as inundation
PASSING = {"flooding": "a passing flood", "water receding": "a receding flood",
           "flooded vegetation": "a passing flood under vegetation"}


def _water_pulse(dates, water):
    """Largest one-pass rise in open-water share >= WATER_PULSE_FRAC; drained_by = first later pass back below
    the halfway point (None if still flooded at the last pass)."""
    wv = [(i, w) for i, w in enumerate(water or []) if _num(w)]
    best = None
    for (i0, w0), (i1, w1) in zip(wv, wv[1:]):
        if w1 - w0 >= WATER_PULSE_FRAC and (best is None or w1 - w0 > best[2] - best[1]):
            best = (i1, w0, w1)
    if best is None:
        return None
    i1, w0, w1 = best
    drained = next((dates[i] for i, w in wv if i > i1 and w <= w0 + (w1 - w0) / 2), None)
    return {"date": dates[i1], "peak": round(w1, 3), "before": round(w0, 3), "drained_by": drained}


def story(dates, hh, hv, water=None, landcover=None, explanation=None, detected=None):
    """dates: ISO strings; hh/hv: region-mean dB per date (None/NaN = missing); water: open-water share per date
    or None; landcover: {class name: share}; explanation: the region's explain.py result; detected: the
    (date_a, date_b) pass pair the change detector flagged this region on."""
    driver = (explanation or {}).get("driver") or "uncertain"
    idx = [i for i, v in enumerate(hh) if _num(v)]
    out = {"dates": list(dates), "hh": list(hh), "hv": list(hv), "water": list(water) if water else None,
           "landcover": landcover, "move": None, "onset": None, "lasting": None, "water_pulse": None,
           "consistency": "neutral", "statements": []}
    say = lambda kind, text: out["statements"].append({"kind": kind, "text": text})  # noqa: E731

    if landcover:
        top = [f"{round(share * 100)}% {name.lower()}" for name, share in list(landcover.items())[:2] if share >= 0.1]
        if top:
            say("reported", f"Land cover in this region (ESA WorldCover): {', '.join(top)}.")
    if detected and all(detected):
        label = f" and labelled '{driver}'" if driver != "uncertain" else ""
        say("measured", f"The change detector flagged this region between {detected[0]} and {detected[1]}{label} "
                        f"from that one pair of passes; the timeline below uses every analysed pass.")
    if len(idx) < 2:
        say("measured", "Fewer than two passes cover this region, so its timeline can't be described.")
        return out

    steps = [(a, b) for a, b in zip(idx, idx[1:])]
    big = [(a, b) for a, b in steps if abs(hh[b] - hh[a]) >= CHANGE_DB]
    a, b = big[0] if big else max(steps, key=lambda s: abs(hh[s[1]] - hh[s[0]]))
    d_hh = round(hh[b] - hh[a], 2)
    d_hv = round(hv[b] - hv[a], 2) if _num(hv[a]) and _num(hv[b]) else None
    out["onset"] = {"date_a": dates[a], "date_b": dates[b], "d_hh": d_hh, "d_hv": d_hv}
    hv_txt = f", HV {'rose' if d_hv >= 0 else 'fell'} {abs(d_hv):.1f} dB" if d_hv is not None else ""
    say("measured", f"The region's average HH {'rose' if d_hh >= 0 else 'fell'} {abs(d_hh):.1f} dB between "
                    f"{dates[a]} and {dates[b]}{hv_txt} ({_days(dates[a], dates[b])}-day window; the change "
                    f"happened some time inside it).")

    last = idx[-1]
    if b == last:
        say("measured", "That change shows up on the last analysed pass, so it's too early to say whether it lasts.")
    else:
        settled = hh[last] - hh[a]
        out["lasting"] = abs(settled) >= CHANGE_DB
        if out["lasting"]:
            say("measured", f"By {dates[last]} HH was still {abs(settled):.1f} dB "
                            f"{'above' if settled > 0 else 'below'} its level before the change — it persisted.")
        else:
            back = next(dates[i] for i in idx if i > b and abs(hh[i] - hh[a]) < CHANGE_DB)
            say("measured", f"HH was back within {CHANGE_DB:.0f} dB of its earlier level by {back} "
                            f"({_days(dates[b], back)} days later) — the change did not last.")

    pulse = out["water_pulse"] = _water_pulse(dates, water)
    if pulse:
        drained = (f", and it had drained by {pulse['drained_by']}" if pulse["drained_by"]
                   else ", and it was still there on the last analysed pass")
        say("measured", f"Radar-detected open water jumped from {round(pulse['before'] * 100)}% to "
                        f"{round(pulse['peak'] * 100)}% of the region on {pulse['date']}{drained}.")

    if len(idx) >= MIN_OBS_MOVE:
        cube = lambda s: np.array([s[i] if _num(s[i]) else np.nan for i in range(len(dates))], np.float32)[:, None, None]  # noqa: E731
        code, _ = classify(cube(hh), cube(hv), tuple(dates))
        if code[0, 0] > 0:
            move = out["move"] = MOVES[int(code[0, 0])]
            say("measured", f"Across the whole season the region's average behaves as {'an' if move[0] in 'aeiou' else 'a'} "
                            f"'{move}' (Dance Card classification of this region's mean series).")

    lasting, move = out["lasting"], out["move"]
    temporary = lasting is False or move in ("pulse", "cycle")
    if pulse and pulse["drained_by"]:
        days = _days(pulse["date"], pulse["drained_by"])
        # "Open water" here is the water-mask's brightness threshold, not a confirmed flood -- the same dark-
        # pixel rise/fall also fires on burn scar, shadow or bare soil, so this stays a hypothesis either way.
        text = (f"A water-mask pulse fits the timeline best: the mask rose on {pulse['date']} and fell back "
                f"within about {days} days, while HH dropped the way smooth water (or ash/char, or shadow) "
                f"reflects radar away.")
        if driver in WATER_DRIVERS:
            out["consistency"] = "supports"
        elif driver != "uncertain":
            out["consistency"] = "questions"
            pair = f"the {detected[0]} → {detected[1]} pair" if detected and all(detected) else "a single pair of passes"
            text += (f" The '{driver}' label came from {pair} alone; the full timeline points to this pulse on "
                     f"{pulse['date']} instead or as well -- flooding is one explanation (the label may be the "
                     f"land recovering as water drained), burn scar or shadow are others.")
        say("hypothesis", text + " Wet fields or paddies can look similar too.")
    elif pulse:
        say("hypothesis", f"The water mask rose on {pulse['date']} and stayed up: an ongoing flood, a new channel, "
                          f"a filled reservoir, or (outside wetland contexts) burn scar/shadow are all possible. "
                          f"Uncertain.")
        if driver in WATER_DRIVERS:
            out["consistency"] = "supports"
    elif driver in WATER_DRIVERS:
        if temporary:
            out["consistency"] = "supports"
            say("hypothesis", f"A {driver} explanation fits the timing: the signal came and went, as seasonal "
                              f"inundation that drains would.")
        elif lasting:
            out["consistency"] = "questions"
            say("hypothesis", f"The change persisted, which fits {PASSING[driver]} poorly — a lasting change "
                              f"(new channel, sediment, reservoir or land-use change) is also possible. Uncertain.")
    elif driver in ("crop growth", "harvest"):
        if temporary:
            out["consistency"] = "supports"
            say("hypothesis", "A crop-season explanation fits: the vegetation signal rose and fell within the season.")
        elif lasting:
            say("hypothesis", f"The {driver} label rests on one pair of passes; the change persisted, which a "
                              f"single crop season may not explain. Uncertain.")
    elif driver == "biomass loss":
        if lasting:
            out["consistency"] = "supports"
            say("hypothesis", "Lasting canopy loss (clearing, landslide, fire or storm) fits: the signal stayed low.")
        elif lasting is False:
            out["consistency"] = "questions"
            say("hypothesis", "The signal recovered, which permanent canopy loss would not do. Uncertain.")
    else:
        if d_hh > 0 and temporary and (d_hv is None or d_hv < d_hh / 2):
            say("hypothesis", "Uncertain: a temporary HH rise with little HV change is the pattern of water "
                              "under vegetation (double bounce), but wet soil or crops can mimic it.")
        elif lasting and abs(d_hh) >= CHANGE_DB:
            say("hypothesis", "Uncertain: a lasting brightness change without open water may be debris, a "
                              "landslide, construction or land-use change; radar alone can't say which.")
        else:
            say("hypothesis", "Uncertain: the timing doesn't point clearly to one cause.")
    return out
