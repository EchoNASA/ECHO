# Generated with AI assistance (Claude Code) — reviewed by lane E (orchestrator)
"""Check points for every place: where NISAR saw the strongest change, does a real optical satellite (Sentinel-2,
a different satellite) see it too?

For each AOI: pick up to N boxes (~2 km) where the radar change for the AOI's event window is densest (spread out,
non-overlapping), measure the radar change there, then read the clearest Sentinel-2 L2A scene before and after
(Earth Search STAC on AWS, public COGs, window reads only) and measure the optical index that fits the event:

  flood     MNDWI water share                (Gandak: the curated check points in config.py are reused)
  burn      dNBR burn severity (USGS classes) (Crosswhite Fire)
  debris    NDVI loss                        (Rasuwa)
  eruption  visible-brightness change        (Hayli Gubbi)
  snow      NDSI snow share                  (Khumbu)

A box is "supported" when the optical change covers >= 30% of its clear pixels, "partial" at 15-30%,
"not_confirmed" when the scene is clear but shows less, "unclear" when cloud hides most of it. Writes products/checkpoints.json and
before/after PNGs (Sentinel-2 and NISAR, same box) under products/checkpoints/.

  PYTHONPATH=. uv run python scripts/nisar_build_checkpoints.py [aoi ...]
"""
import json
import math
import sys
import time
import urllib.parse
import urllib.request
from datetime import date

import numpy as np
import rasterio
from PIL import Image
from rasterio.enums import Resampling
from rasterio.warp import transform_bounds, transform as warp_transform
from rasterio.windows import from_bounds

from orion.nisar.change import db_change
from orion.nisar.config import AOIS, STEP_DB, checkpoints as config_checkpoints, data_root
from orion.nisar.explain import FOREST_CLASSES

STAC = "https://earth-search.aws.element84.com/v1/search"
UA = {"User-Agent": "ECHO-NISAR-SpaceApps2026/1.0 (hackathon research app)"}
BOX_KM, N_POINTS, MIN_SEP_KM, PNG = 2.0, 5, 6.0, 256
OPTICAL_SHARE, OPTICAL_STRONG = 0.15, 0.30  # optical change on >= 30% of clear pixels: seen; 15-30%: partly
CLEAR_MIN = 0.4       # below 40% clear pixels (either scene) the optical check is "unclear"
CLEAR_SCL = (4, 5, 6, 7, 11)  # vegetation, bare, water, unclassified, snow; excludes cloud, shadow, defective

PLAN = {
    "nepal_gandak": {"kind": "flood", "pair": ("2026-09-16", "2026-09-28"), "layer": "hh",
                     "s2": (("2026-09-10", "2026-09-26"), ("2026-09-28", "2026-10-08"))},
    "crosswhite_fire": {"kind": "burn", "pair": ("2026-07-15", "2026-10-19"), "layer": "hv",
                        "s2": (("2026-06-25", "2026-07-15"), ("2026-10-10", "2026-10-25"))},
    "nepal_rasuwa": {"kind": "debris", "pair": ("2026-08-19", "2026-08-31"), "layer": "hh",
                     "s2": (("2026-08-01", "2026-08-25"), ("2026-09-15", "2026-10-15"))},
    "haylibubbi_volcano": {"kind": "eruption", "pair": ("2025-11-22", "2025-12-04"), "layer": "hh",
                           "s2": (("2025-11-05", "2025-11-22"), ("2025-12-01", "2025-12-20"))},  # after: plume gone
    "khumbu_glacier": {"kind": "snow", "pair": ("2025-11-25", "2026-07-11"), "layer": "hh",
                       "s2": (("2025-11-10", "2025-12-15"), ("2026-06-01", "2026-07-25"))},
    "lake_poopo": {"kind": "drying", "pair": ("2025-11-06", "2026-10-20"), "layer": "hh",
                   "s2": (("2025-10-25", "2025-11-25"), ("2026-10-01", "2026-10-31"))},
    # pair "auto-melt": last dry-winter reference pass -> the pass with the most wet snow (from summary.json)
    "vatnajokull": {"kind": "melt", "pair": "auto-melt", "layer": "hh",
                    "s2": (("2026-03-20", "2026-05-15"), ("2026-07-01", "2026-08-31"))},
}
INDEX = {"flood": "MNDWI water", "burn": "dNBR burn severity", "debris": "NDVI (green vegetation)",
         "eruption": "visible brightness (relative change)", "snow": "NDSI snow cover",
         "drying": "MNDWI + NDWI water (salt excluded)", "melt": "visible albedo (relative drop)"}


# ---------------------------------------------------------------- radar side
def _stack(aoi, d):
    cfg = AOIS[aoi]
    return data_root() / aoi / "stack" / f"{cfg['track']}_{d.replace('-', '')}.tif"


def radar_mask(aoi, plan):
    """Per-pixel 'radar saw it' mask for the AOI's event window, plus the arrays used to describe a box."""
    a, b = plan["pair"]
    with rasterio.open(_stack(aoi, a)) as r:
        hh_a, hv_a, grid = r.read(1), r.read(2), (r.transform, r.crs, r.height, r.width)
    with rasterio.open(_stack(aoi, b)) as r:
        hh_b, hv_b = r.read(1), r.read(2)
    d_hh, d_hv = db_change(hh_a, hh_b), db_change(hv_a, hv_b)
    if plan["kind"] == "burn":
        with rasterio.open(data_root() / aoi / "context" / "worldcover.tif") as r:
            forest = np.isin(r.read(1), FOREST_CLASSES)
        mask = forest & (d_hv <= -STEP_DB)
    elif plan["kind"] == "flood":
        mask = d_hh <= -STEP_DB
    elif plan["kind"] == "drying" and not AOIS[aoi].get("water_rules", True):
        mask = np.abs(d_hh) >= STEP_DB  # radar can't count water here (wind-bright lake, dark salt): any change
    elif plan["kind"] == "drying":  # water at the start, none at the end (the app's own water masks)
        prod = data_root() / aoi / "products"
        with rasterio.open(prod / f"water_{a}.tif") as ra, rasterio.open(prod / f"water_{b}.tif") as rb:
            mask = (ra.read(1) == 1) & (rb.read(1) == 0)
    elif plan["kind"] == "melt":  # wet snow on the peak-melt pass (the app's melt layer)
        with rasterio.open(data_root() / aoi / "products" / f"melt_{b}.tif") as r:
            mask = r.read(1) == 1
    else:
        mask = np.abs(d_hh) >= STEP_DB
    valid = np.isfinite(d_hh) & np.isfinite(d_hv)
    return mask & valid, valid, d_hh, d_hv, grid


def pick_boxes(mask, valid, grid, n=N_POINTS):
    """Greedy: densest BOX_KM blocks of the radar mask, at least MIN_SEP_KM apart."""
    transform = grid[0]
    px = abs(transform.a)
    k = max(1, int(round(BOX_KM * 1000 / px)))
    h, w = (mask.shape[0] // k) * k, (mask.shape[1] // k) * k
    frac = mask[:h, :w].reshape(h // k, k, w // k, k).mean(axis=(1, 3))
    ok = valid[:h, :w].reshape(h // k, k, w // k, k).mean(axis=(1, 3)) > 0.8  # mostly inside the swath
    frac = np.where(ok, frac, -1)
    sep = MIN_SEP_KM / BOX_KM
    chosen = []
    for idx in np.argsort(frac, axis=None)[::-1]:
        i, j = divmod(int(idx), frac.shape[1])
        if frac[i, j] <= 0.02:
            break
        if all(math.hypot(i - ci, j - cj) >= sep for ci, cj, _ in chosen):
            chosen.append((i, j, float(frac[i, j])))
        if len(chosen) == n:
            break
    out = []
    for i, j, f in chosen:
        r0, c0 = i * k, j * k
        x0, y0 = transform * (c0, r0)
        x1, y1 = transform * (c0 + k, r0 + k)
        b = transform_bounds(grid[1], "EPSG:4326", min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
        out.append({"bbox": [round(v, 4) for v in b], "rows": (r0, r0 + k), "cols": (c0, c0 + k), "radar_share": f})
    return out


def box_slices(bbox, grid):
    transform, crs, h, w = grid
    xs, ys = warp_transform("EPSG:4326", crs, [bbox[0], bbox[2]], [bbox[1], bbox[3]])
    win = from_bounds(min(xs), min(ys), max(xs), max(ys), transform)
    r0, c0 = max(0, int(win.row_off)), max(0, int(win.col_off))
    return slice(r0, min(h, r0 + int(math.ceil(win.height)))), slice(c0, min(w, c0 + int(math.ceil(win.width))))


def radar_pngs(aoi, dates, layer, sl, paths):
    """Before/after NISAR crops of one box with ONE shared 2-98 % stretch, so brightness is comparable."""
    band = 1 if layer == "hh" else 2
    arrs = []
    for d in dates:
        with rasterio.open(_stack(aoi, d)) as r:
            arrs.append(r.read(band, window=((sl[0].start, sl[0].stop), (sl[1].start, sl[1].stop))))
    both = np.concatenate([x[np.isfinite(x)] for x in arrs])
    lo, hi = (np.percentile(both, [2, 98]) if both.size else (-25, 0))
    for x, path in zip(arrs, paths):
        g = np.clip((np.nan_to_num(x, nan=lo) - lo) / max(hi - lo, 1e-6), 0, 1)
        Image.fromarray((g * 255).astype(np.uint8)).resize((PNG, PNG), Image.BILINEAR).save(path)


# ---------------------------------------------------------------- optical side
def stac_items(bbox, start, end):
    body = json.dumps({"collections": ["sentinel-2-l2a"], "bbox": bbox, "limit": 50,
                       "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z", "query": {"eo:cloud_cover": {"lt": 80}},
                       "sortby": [{"field": "properties.eo:cloud_cover", "direction": "asc"}]}).encode()
    req = urllib.request.Request(STAC, body, {"Content-Type": "application/json", **UA})
    return json.load(urllib.request.urlopen(req, timeout=90))["features"]


def read_band(item, name, bbox, shape):
    asset = item["assets"][name]
    rb = (asset.get("raster:bands") or [{}])[0]
    scale, offset = rb.get("scale", 1.0), rb.get("offset", 0.0)
    with rasterio.open(asset["href"]) as r:
        b = transform_bounds("EPSG:4326", r.crs, *bbox)
        win = from_bounds(*b, r.transform)
        a = r.read(1, window=win, out_shape=shape, boundless=True, fill_value=0,
                   resampling=Resampling.nearest if name == "scl" else Resampling.bilinear)
    if name == "scl":
        return a
    # Earth Search lists offset -0.1 for processing baseline >= 04.00, but its files already have it applied
    # (item property earthsearch:boa_offset_applied); applying it again made forest NIR fall below red.
    if item["properties"].get("earthsearch:boa_offset_applied"):
        offset = 0.0
    return np.where(a == 0, np.nan, a * scale + offset)


BANDS = {"drying": ("green", "swir16"), "melt": ("red", "green", "blue"), "flood": ("green", "swir16"), "burn": ("nir", "swir22"), "debris": ("nir", "red"),
         "eruption": ("red", "green", "blue"), "snow": ("green", "swir16")}


def scene(items, bbox, kind, shape=(200, 200)):
    """Clearest scene over this box among the window's items (tries the 6 least-cloudy tiles)."""
    best = None
    for it in items[:6]:
        try:
            scl = read_band(it, "scl", bbox, shape)
        except Exception:
            continue
        clear = np.isin(scl, CLEAR_SCL)
        if best is None or clear.mean() > best[1].mean():
            best = (it, clear)
        if clear.mean() > 0.9:
            break
    if best is None:
        return None
    it, clear = best
    bands = {n: read_band(it, n, bbox, shape) for n in set(BANDS[kind]) | {"red", "green", "blue", "nir", "swir22"}}
    return {"date": it["properties"]["datetime"][:10], "id": it["id"], "clear": clear, **bands}


def nd(a, b):
    with np.errstate(invalid="ignore", divide="ignore"):
        return (a - b) / (a + b)


def optical_change(kind, pre, post):
    clear = pre["clear"] & post["clear"]
    out = {"clear_pct": round(100 * float(clear.mean()), 1)}
    if kind == "burn":
        d = nd(pre["nir"], pre["swir22"]) - nd(post["nir"], post["swir22"])  # dNBR = NBR_pre - NBR_post
        v = d[clear & np.isfinite(d)]
        out.update(index_before=None, index_after=None, median=round(float(np.median(v)), 3) if v.size else None,
                   changed_pct=round(100 * float((v >= 0.1).mean()), 1) if v.size else None,
                   moderate_pct=round(100 * float((v >= 0.27).mean()), 1) if v.size else None)
        return out
    if kind in ("flood", "snow", "drying"):
        if kind == "drying":  # MNDWI > 0 alone also counts bright salt crust; NDWI > 0 removes it
            f = (lambda s: (nd(s["green"], s["swir16"]) > 0) & (nd(s["green"], s["nir"]) > 0))
        else:
            f = (lambda s: nd(s["green"], s["swir16"]) >= (0.4 if kind == "snow" else 0.0))
        a, b = f(pre), f(post)
        out.update(index_before=round(100 * float(a[clear].mean()), 1) if clear.any() else None,
                   index_after=round(100 * float(b[clear].mean()), 1) if clear.any() else None,
                   changed_pct=round(100 * float((a != b)[clear].mean()), 1) if clear.any() else None)
        return out
    if kind == "debris":
        a, b = nd(pre["nir"], pre["red"]), nd(post["nir"], post["red"])
        d = (b - a)[clear & np.isfinite(a) & np.isfinite(b)]
        out.update(index_before=round(float(np.nanmedian(a[clear])), 3) if clear.any() else None,
                   index_after=round(float(np.nanmedian(b[clear])), 3) if clear.any() else None,
                   median=round(float(np.median(d)), 3) if d.size else None,
                   changed_pct=round(100 * float((d <= -0.2).mean()), 1) if d.size else None)
        return out
    a = (pre["red"] + pre["green"] + pre["blue"]) / 3   # eruption: visible brightness (ash darkens, fresh deposits differ)
    b = (post["red"] + post["green"] + post["blue"]) / 3
    d = (b - a)[clear & np.isfinite(a) & np.isfinite(b)]
    ok = clear & np.isfinite(a) & np.isfinite(b) & (a > 0.01)
    rel = np.abs(b - a)[ok] / a[ok]  # relative change: an ash blanket evens out dark lava and pale sand alike
    if kind == "melt":  # melt: only darkening counts (wet snow and bare ice reflect less light than dry snow)
        rel = ((a - b)[ok] / a[ok]).clip(min=0)
    cv = lambda x: round(float(np.nanstd(x[ok]) / np.nanmean(x[ok])), 3) if ok.any() else None  # noqa: E731
    out.update(index_before=round(float(np.nanmedian(a[clear])), 3) if clear.any() else None,
               index_after=round(float(np.nanmedian(b[clear])), 3) if clear.any() else None,
               median=round(float(np.median(d)), 3) if d.size else None,
               contrast_before=cv(a), contrast_after=cv(b),
               changed_pct=round(100 * float((rel >= 0.25).mean()), 1) if rel.size else None)
    return out


def optical_png(s, kind, path):
    if kind == "burn":   # SWIR false colour: burned ground shows red-brown, healthy forest green
        rgb, hi = (s["swir22"], s["nir"], s["red"]), 0.45
    elif kind in ("snow", "melt"):  # bright snow: a 0.3 stretch saturates it to white
        rgb, hi = (s["red"], s["green"], s["blue"]), 1.0
    else:
        rgb, hi = (s["red"], s["green"], s["blue"]), 0.3
    arr = np.dstack([np.clip(np.nan_to_num(c) / hi, 0, 1) ** 0.8 for c in rgb])
    Image.fromarray((arr * 255).astype(np.uint8)).resize((PNG, PNG), Image.BILINEAR).save(path)


# ---------------------------------------------------------------- naming
def place_name(lon, lat):
    """Nearest named place from OpenStreetMap Nominatim (1 request/s, per its usage policy); None on failure."""
    q = urllib.parse.urlencode({"lat": lat, "lon": lon, "format": "jsonv2", "zoom": 14, "accept-language": "en"})
    try:
        time.sleep(1.1)
        d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://nominatim.openstreetmap.org/reverse?{q}", headers=UA), timeout=30))
    except Exception:
        return None, None
    a = d.get("address", {})
    name = next((a[k] for k in ("village", "hamlet", "town", "suburb", "neighbourhood", "locality", "natural",
                                "peak", "glacier", "isolated_dwelling") if a.get(k)), None)
    region = ", ".join(x for x in (a.get("county") or a.get("state_district"), a.get("state"), a.get("country")) if x)
    return name, region


# ---------------------------------------------------------------- per AOI
VERDICT = {"supported": "Sentinel-2 sees it too", "partial": "Sentinel-2 sees part of it", "not_confirmed": "Sentinel-2 does not see it", "unclear": "Too cloudy to tell"}


def verdict(kind, opt):
    if opt is None or opt["clear_pct"] < 100 * CLEAR_MIN or opt.get("changed_pct") is None:
        return "unclear"
    if opt["changed_pct"] >= 100 * OPTICAL_STRONG:
        return "supported"
    return "partial" if opt["changed_pct"] >= 100 * OPTICAL_SHARE else "not_confirmed"


def resolve_pair(aoi, plan):
    if plan["pair"] != "auto-melt":
        return tuple(plan["pair"])
    summary = json.loads((data_root() / aoi / "products" / "summary.json").read_text())
    melt = summary["melt_km2"]
    return AOIS[aoi]["melt_ref"][-1], max(melt, key=melt.get)


def build(aoi):
    plan = dict(PLAN[aoi])
    plan["pair"] = resolve_pair(aoi, plan)
    kind, (a, b), layer = plan["kind"], plan["pair"], plan["layer"]
    mask, valid, d_hh, d_hv, grid = radar_mask(aoi, plan)
    px_km2 = abs(grid[0].a * grid[0].e) / 1e6
    if kind == "flood":  # Gandak: keep the curated, already real-checked boxes; add the optical side + images
        boxes = [{"bbox": c["bbox"], "curated": c} for c in config_checkpoints(aoi)]
    else:
        boxes = pick_boxes(mask, valid, grid)
    out_dir = data_root() / aoi / "products" / "checkpoints"
    out_dir.mkdir(parents=True, exist_ok=True)
    (w0, w1), (v0, v1) = plan["s2"]
    cps = []
    for n, box in enumerate(boxes, 1):
        bbox = box["bbox"]
        sl = box_slices(bbox, grid)
        m, vv = mask[sl], valid[sl]
        cp_id = box["curated"]["id"] if "curated" in box else f"{aoi.split('_')[0]}-cp{n}"
        radar = {"date_a": a, "date_b": b, "layer": layer,
                 "dhh_db": round(float(np.nanmedian(d_hh[sl])), 2), "dhv_db": round(float(np.nanmedian(d_hv[sl])), 2),
                 "changed_pct": round(100 * float(m.sum()) / max(1, int(vv.sum())), 1),
                 "changed_km2": round(float(m.sum()) * px_km2, 2)}
        center = [round((bbox[0] + bbox[2]) / 2, 4), round((bbox[1] + bbox[3]) / 2, 4)]
        point = list(box["curated"]["point"]) if "curated" in box else center
        pre = scene(stac_items(bbox, w0, w1), bbox, kind)
        post = scene(stac_items(bbox, v0, v1), bbox, kind)
        opt = optical_change(kind, pre, post) if pre and post else None
        if opt:
            opt.update(index=INDEX[kind], before={"date": pre["date"], "scene": pre["id"]},
                       after={"date": post["date"], "scene": post["id"]})
        images = {}
        for key, s in (("s2_before", pre), ("s2_after", post)):
            if s:
                optical_png(s, kind, out_dir / f"{cp_id}_{key}.png"); images[key] = s["date"]
        radar_pngs(aoi, (a, b), layer, sl, [out_dir / f"{cp_id}_radar_before.png", out_dir / f"{cp_id}_radar_after.png"])
        images.update(radar_before=a, radar_after=b)
        if "curated" in box:
            cp = dict(box["curated"])
        else:
            name, region = place_name(*point)
            ll = f"{abs(point[1]):.2f}°{'N' if point[1] >= 0 else 'S'} {abs(point[0]):.2f}°{'E' if point[0] >= 0 else 'W'}"
            cp = {"id": cp_id, "rank": n, "name": f"Near {name}" if name else ll, "country": region or "",
                  "bbox": bbox, "point": point,
                  "check": {"change_pair": [a, b], "expect": ""}}
            cp["status"] = verdict(kind, opt)
            cp["source"] = (f"Picked automatically: the {BOX_KM:.0f} km boxes where NISAR's change mask for {a} → {b} is "
                            f"densest; optical check from Sentinel-2 L2A (Earth Search, AWS)")
        cp.update(kind=kind, radar=radar, optical=opt, images=images,
                  optical_verdict=verdict(kind, opt), optical_label=VERDICT[verdict(kind, opt)])
        cps.append(cp)
        print(f"  {cp_id}: {cp['name']} radar {radar['changed_pct']}% | optical {opt and opt.get('changed_pct')}% "
              f"clear {opt and opt['clear_pct']}% -> {cp['status']}", flush=True)
    (data_root() / aoi / "products" / "checkpoints.json").write_text(json.dumps(cps, indent=1))
    return cps


if __name__ == "__main__":
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif"):
        for name in sys.argv[1:] or list(PLAN):
            print(name, date.today(), flush=True)
            build(name)
