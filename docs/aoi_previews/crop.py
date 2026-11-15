"""Fetch NISAR GCOV LATLON browse PNG + KML for chosen dates, crop to bbox, make a labelled montage.

Georeferencing: the granule footprint's 4 corners correspond to the 4 corners of the PNG's VALID (non-transparent /
non-black) area, not to the PNG's full extent (an earlier version mapped the footprint bounding box onto the whole
PNG, which mis-placed crops by ~15 km). footprint_mapper() finds the valid-area corners and fits a bilinear map
from the 4 footprint (lon, lat) corners onto them.
"""
import json, sys, pathlib
import numpy as np
from PIL import Image, ImageDraw


def _valid_mask(im):
    """True where the browse PNG has data: alpha > 0 if it has an alpha channel, else any non-zero channel."""
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        return np.asarray(im.convert("RGBA"))[..., 3] > 0
    return np.asarray(im.convert("RGB")).max(axis=2) > 0


def footprint_mapper(ring, im):
    """ring: footprint polygon [[lon, lat], ...] (4 distinct corners, maybe closed). im: the browse PIL image.
    Returns lonlat_to_px(lon, lat) -> (x, y) image pixel coordinates (floats)."""
    corners = []
    for c in ring:
        c = (float(c[0]), float(c[1]))
        if c not in corners:
            corners.append(c)
    if len(corners) != 4:
        raise ValueError(f"expected a 4-corner footprint, got {len(corners)} distinct points")
    valid = _valid_mask(im)
    ys, xs = np.nonzero(valid)
    if xs.size == 0:
        raise ValueError("browse image has no valid (non-transparent) pixels")
    H, W = valid.shape
    lons = np.array([c[0] for c in corners]); lats = np.array([c[1] for c in corners])
    # Rough image-space position of each footprint corner (naive bbox mapping) -- used ONLY for the direction of
    # each corner from the centre; the actual pixel corner is the valid pixel furthest along that direction.
    rx = (lons - lons.min()) / (np.ptp(lons) or 1) * W
    ry = (lats.max() - lats) / (np.ptp(lats) or 1) * H
    cx, cy = rx.mean(), ry.mean()
    px_corners = []
    for x_r, y_r in zip(rx, ry):
        d = np.array([x_r - cx, y_r - cy]); d /= (np.hypot(*d) or 1)
        k = int(np.argmax((xs - xs.mean()) * d[0] + (ys - ys.mean()) * d[1]))
        px_corners.append((xs[k] + 0.5, ys[k] + 0.5))
    # Bilinear fit: x = a0 + a1*lon + a2*lat + a3*lon*lat (and the same for y), exact through 4 corners.
    A = np.column_stack([np.ones(4), lons, lats, lons * lats])
    ax = np.linalg.solve(A, np.array([p[0] for p in px_corners]))
    ay = np.linalg.solve(A, np.array([p[1] for p in px_corners]))

    def lonlat_to_px(lon, lat):
        v = np.array([1.0, lon, lat, lon * lat])
        return float(v @ ax), float(v @ ay)
    return lonlat_to_px


def crop_bbox(im, to_px, bbox):
    """Pixel box (x0, y0, x1, y1) enclosing the lon/lat bbox's 4 corners under to_px."""
    pts = [to_px(lon, lat) for lon in (bbox[0], bbox[2]) for lat in (bbox[1], bbox[3])]
    return (int(min(p[0] for p in pts)), int(min(p[1] for p in pts)),
            int(max(p[0] for p in pts)), int(max(p[1] for p in pts)))


if __name__ == "__main__":
    import requests
    geo, track_path, bbox, dates, out = sys.argv[1], int(sys.argv[2]), [float(v) for v in sys.argv[3].split(",")], sys.argv[4].split(","), sys.argv[5]
    d = json.load(open(geo))
    here = pathlib.Path(out).parent
    tiles = []
    for date in dates:
        cands = [f for f in d["features"] if f["properties"]["startTime"][:10] == date and f["properties"]["pathNumber"] == track_path
                 and f["properties"]["productionConfiguration"] != "UR"]
        if not cands:
            print("no granule", date); continue
        p = cands[0]["properties"]
        png = [u for u in p["browse"] if u.endswith("_LATLON.png")][0]
        ring = cands[0]["geometry"]["coordinates"][0]
        cache = here / (p["fileID"] + ".png")
        if not cache.exists():
            cache.write_bytes(requests.get(png, timeout=300).content)
        raw = Image.open(cache)
        to_px = footprint_mapper(ring, raw)
        im = raw.convert("RGB")
        x0, y0, x1, y1 = crop_bbox(im, to_px, bbox)
        c = im.crop((x0, y0, x1, y1)).resize((520, int(520 * (y1 - y0) / (x1 - x0))))
        ImageDraw.Draw(c).rectangle((0, 0, 180, 22), fill="black")
        ImageDraw.Draw(c).text((5, 5), f"{date} {p['collectionName'].split('_')[3] if 'PROVISIONAL' in p['collectionName'] else 'VAL'}", fill="yellow")
        tiles.append(c)
        print(date, p["fileID"][:60], (x0, y0, x1, y1), im.size)
    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    w, h = tiles[0].size
    m = Image.new("RGB", (w * cols, h * rows), "white")
    for i, t in enumerate(tiles):
        m.paste(t, ((i % cols) * w, (i // cols) * h))
    m.save(out)
    print("saved", out, m.size)
