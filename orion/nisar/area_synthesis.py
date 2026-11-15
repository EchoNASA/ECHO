# Generated with AI assistance (Claude Code) — reviewed by lane E (orchestrator)
"""Area synthesis: run every significant region's full-season timeline (region_story.story) and add them up —
area by inferred outcome, by change window, how often the timeline supports or questions the single-pair driver
label, and clusters of neighbouring regions that changed in the same window with the same outcome.
sample_regions() reads each raster once (decimated) so hundreds of regions take seconds, not minutes."""
import math
from collections import defaultdict

import numpy as np

from orion.nisar.region_story import WORLDCOVER_NAMES, _window_and_mask

CATEGORY_LABELS = {
    # "Water" here is the water-mask layer's brightness threshold (orion.nisar.water), not a confirmed flood --
    # the same dark-pixel classification also fires on burn scar, shadow or bare soil. These labels describe
    # what was measured (the mask's share rising/falling), not what caused it; that's the driver/hypothesis's job.
    "flood_pulse": "Water-mask share rose then fell (came and went)",
    "lasting_water": "Water-mask share rose and stayed",
    "temporary": "Temporary change (came back)",
    "lasting": "Lasting change",
    "recent": "Too recent to judge",
}
SYNTH_MAX_DIM = 1500  # decimate each raster so its longer side is at most this many pixels
TOP_CLUSTERS = 6


class _Grid:
    """Just enough of a rasterio dataset (crs/transform/size/window_transform) for _window_and_mask."""

    def __init__(self, crs, transform, height, width):
        self.crs, self.transform, self.height, self.width = crs, transform, height, width

    def window_transform(self, win):
        from rasterio.windows import transform as win_transform
        return win_transform(win, self.transform)


def decimation(height, width, max_dim=SYNTH_MAX_DIM):
    return max(1, math.ceil(max(height, width) / max_dim))


def _read_decimated(path, bands, max_dim):
    import rasterio
    from rasterio.transform import Affine

    with rasterio.open(path) as r:
        f = decimation(r.height, r.width, max_dim)
        h, w = math.ceil(r.height / f), math.ceil(r.width / f)
        data = r.read(bands, out_shape=(len(bands), h, w))
        grid = _Grid(r.crs, r.transform * Affine.scale(r.width / w, r.height / h), h, w)
    return data, grid


def _masks(geoms, grid, cache):
    """Window+mask per geometry, built once per distinct grid (analysed passes and their water masks share one)."""
    key = (str(grid.crs), tuple(grid.transform)[:6], grid.height, grid.width)
    if key not in cache:
        cache[key] = [_window_and_mask(grid, g) for g in geoms]
    return cache[key]


def _region_values(arr, wm):
    win, mask = wm
    if win is None:
        return np.empty(0)
    r0, c0 = int(win.row_off), int(win.col_off)
    return arr[r0:r0 + int(win.height), c0:c0 + int(win.width)][mask]


def sample_regions(geoms, stack_paths, water_paths=None, worldcover_path=None, max_dim=SYNTH_MAX_DIM):
    """Like region_story.sample_region for many GeoJSON (EPSG:4326) geometries at once, on decimated rasters."""
    dates = sorted(stack_paths)
    out = [{"dates": dates, "hh": [], "hv": [], "water": [], "landcover": None} for _ in geoms]
    cache = {}
    for d in dates:
        data, grid = _read_decimated(stack_paths[d], [1, 2], max_dim)
        data = data.astype(np.float64)
        wms = _masks(geoms, grid, cache)
        for o, wm in zip(out, wms):
            for key, band in (("hh", 0), ("hv", 1)):
                v = _region_values(data[band], wm)
                v = v[np.isfinite(v)]
                o[key].append(round(float(10 * np.log10(np.mean(10 ** (v / 10)))), 2) if v.size else None)
        wp = (water_paths or {}).get(d)
        if wp is None:
            for o in out:
                o["water"].append(None)
            continue
        wdata, wgrid = _read_decimated(wp, [1], max_dim)
        for o, wm in zip(out, _masks(geoms, wgrid, cache)):
            w = _region_values(wdata[0], wm)
            w = w[w != 255]
            o["water"].append(round(float((w == 1).mean()), 3) if w.size else None)
    if worldcover_path is not None:
        lc, lgrid = _read_decimated(worldcover_path, [1], max_dim)
        for o, wm in zip(out, _masks(geoms, lgrid, cache)):
            v = _region_values(lc[0], wm)
            v = v[np.isin(v, list(WORLDCOVER_NAMES))]
            if v.size:
                codes, counts = np.unique(v, return_counts=True)
                o["landcover"] = {WORLDCOVER_NAMES[int(c)]: round(float(n) / v.size, 3)
                                  for c, n in sorted(zip(codes, counts), key=lambda x: -x[1])}
    return out


def category_of(story):
    pulse = story.get("water_pulse")
    if pulse:
        return "flood_pulse" if pulse.get("drained_by") else "lasting_water"
    lasting = story.get("lasting")
    return "recent" if lasting is None else ("lasting" if lasting else "temporary")


def _near(a, b, gap_km):
    lat = math.radians((a[1] + a[3] + b[1] + b[3]) / 4)
    dy = gap_km / 111.32
    dx = gap_km / (111.32 * max(0.1, math.cos(lat)))
    return not (a[2] + dx < b[0] or b[2] + dx < a[0] or a[3] + dy < b[1] or b[3] + dy < a[1])


def _r(x):
    return round(float(x), 3)


def synthesize(items, gap_km=1.0, min_area_km2=0.5):
    """items: [{idx, area_km2, bbox [w,s,e,n] (EPSG:4326), driver, story}] -> area-level synthesis dict."""
    out = {"n_regions": len(items), "area_km2": _r(sum(i["area_km2"] for i in items)), "min_area_km2": min_area_km2,
           "by_inference": [], "label_check": {}, "by_onset": [], "clusters": [], "statements": []}
    say = lambda kind, text: out["statements"].append({"kind": kind, "text": text})  # noqa: E731
    if not items:
        say("measured", f"No change regions of at least {min_area_km2} km² to combine for this area.")
        return out

    cat = {i["idx"]: category_of(i["story"]) for i in items}
    agg = defaultdict(lambda: [0, 0.0])
    for i in items:
        agg[cat[i["idx"]]][0] += 1
        agg[cat[i["idx"]]][1] += i["area_km2"]
    out["by_inference"] = [{"key": k, "label": CATEGORY_LABELS[k], "n": n, "area_km2": _r(a)}
                           for k, (n, a) in sorted(agg.items(), key=lambda kv: -kv[1][1])]

    check = {k: [0, 0.0] for k in ("supports", "questions", "neutral")}
    for i in items:
        c = check.get(i["story"].get("consistency"), check["neutral"])
        c[0] += 1
        c[1] += i["area_km2"]
    out["label_check"] = {k: {"n": n, "area_km2": _r(a)} for k, (n, a) in check.items()}

    windows = defaultdict(lambda: [0, 0.0])
    for i in items:
        o = i["story"].get("onset") or {}
        if o.get("date_a") and o.get("date_b"):
            windows[(o["date_a"], o["date_b"])][0] += 1
            windows[(o["date_a"], o["date_b"])][1] += i["area_km2"]
    out["by_onset"] = [{"date_a": a, "date_b": b, "n": n, "area_km2": _r(ar)}
                       for (a, b), (n, ar) in sorted(windows.items(), key=lambda kv: -kv[1][1])]

    # union-find over regions sharing outcome + change window whose outlines lie within gap_km of each other
    parent = list(range(len(items)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    key = [(cat[i["idx"]], (i["story"].get("onset") or {}).get("date_a"), (i["story"].get("onset") or {}).get("date_b"))
           for i in items]
    for a in range(len(items)):
        for b in range(a + 1, len(items)):
            if key[a] == key[b] and _near(items[a]["bbox"], items[b]["bbox"], gap_km):
                parent[find(a)] = find(b)
    groups = defaultdict(list)
    for n in range(len(items)):
        groups[find(n)].append(items[n])
    clusters = []
    for members in groups.values():
        members.sort(key=lambda i: -i["area_km2"])
        first = members[0]["story"]
        k = category_of(first)
        bb = [min(m["bbox"][0] for m in members), min(m["bbox"][1] for m in members),
              max(m["bbox"][2] for m in members), max(m["bbox"][3] for m in members)]
        drivers, lcs, pulses = defaultdict(float), defaultdict(float), defaultdict(float)
        for m in members:
            drivers[m["driver"]] += m["area_km2"]
            top_lc = next(iter((m["story"].get("landcover") or {}).items()), None)
            if top_lc:
                lcs[top_lc[0]] += m["area_km2"]
            p = m["story"].get("water_pulse")
            if p:
                pulses[(p["date"], p.get("drained_by"))] += m["area_km2"]
        pulse = max(pulses, key=pulses.get) if pulses else (None, None)
        onset = first.get("onset") or {}
        clusters.append({
            "category": k, "label": CATEGORY_LABELS[k], "date_a": onset.get("date_a"), "date_b": onset.get("date_b"),
            "n": len(members), "area_km2": _r(sum(m["area_km2"] for m in members)), "bbox": [_r(x) for x in bb],
            "center": [_r((bb[0] + bb[2]) / 2), _r((bb[1] + bb[3]) / 2)],
            "drivers": {d: _r(a) for d, a in sorted(drivers.items(), key=lambda kv: -kv[1])},
            "landcover": max(lcs, key=lcs.get) if lcs else None,
            "water_date": pulse[0], "drained_by": pulse[1],
            "region_idx": [m["idx"] for m in members[:5]],
        })
    clusters.sort(key=lambda c: -c["area_km2"])
    out["clusters"] = clusters[:TOP_CLUSTERS]

    parts = [f"{r['area_km2']:.1f} km² {r['label'].split(' (')[0].lower()}" for r in out["by_inference"][:3]]
    say("measured", f"Combining the full-season timelines of {out['n_regions']} change regions of at least "
                    f"{min_area_km2} km² ({out['area_km2']:.1f} km² in total): {', '.join(parts)}.")
    if out["by_onset"]:
        w = out["by_onset"][0]
        say("measured", f"Most of that area first changed in the {w['date_a']} → {w['date_b']} window: "
                        f"{w['area_km2']:.1f} km² across {w['n']} regions.")
    q, s = out["label_check"]["questions"], out["label_check"]["supports"]
    if q["n"] or s["n"]:
        say("measured", f"The full timeline questions the single-pair driver label for {q['n']} regions "
                        f"({q['area_km2']:.1f} km²) and supports it for {s['n']} ({s['area_km2']:.1f} km²).")
    for c in out["clusters"][:2]:
        if c["n"] < 2:
            continue
        where = f"around {c['center'][1]:.2f}°N {c['center'][0]:.2f}°E"
        lc = f", mostly {c['landcover'].lower()}" if c["landcover"] else ""
        if c["category"] == "flood_pulse":
            say("hypothesis", f"{c['n']} neighbouring regions ({c['area_km2']:.1f} km²{lc}) {where} all show the "
                              f"water-mask share rising on {c['water_date']} and falling back by {c['drained_by']}: "
                              f"consistent with one connected event rather than {c['n']} separate ones -- a flood is "
                              f"one explanation, but the same dark/bright pulse can come from burn scar, shadow or "
                              f"bare soil (see the Open water layer's own caveat). Uncertain — neighbourhood is "
                              f"judged from region outlines, not from terrain or river flow.")
        else:
            say("hypothesis", f"{c['n']} neighbouring regions ({c['area_km2']:.1f} km²{lc}) {where} share the same "
                              f"change window ({c['date_a']} → {c['date_b']}) and outcome ({c['label'].split(' (')[0].lower()}): "
                              f"likely one process acting across that ground. Uncertain.")
    return out
