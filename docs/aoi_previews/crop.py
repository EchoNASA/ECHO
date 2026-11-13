"""Fetch NISAR GCOV LATLON browse PNG + KML for chosen dates, crop to bbox, make a labelled montage."""
import json, re, sys, io, pathlib, requests
from PIL import Image, ImageDraw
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
    ring = cands[0]["geometry"]["coordinates"][0]   # ponytail: footprint bbox ~ LATLON png extent; verify by eye
    xs, ys = [c[0] for c in ring], [c[1] for c in ring]
    box = {"north": max(ys), "south": min(ys), "east": max(xs), "west": min(xs)}
    cache = here / (p["fileID"] + ".png")
    if not cache.exists():
        cache.write_bytes(requests.get(png, timeout=300).content)
    im = Image.open(cache).convert("RGB")
    W, H = im.size
    x0 = (bbox[0] - box["west"]) / (box["east"] - box["west"]) * W
    x1 = (bbox[2] - box["west"]) / (box["east"] - box["west"]) * W
    y0 = (box["north"] - bbox[3]) / (box["north"] - box["south"]) * H
    y1 = (box["north"] - bbox[1]) / (box["north"] - box["south"]) * H
    c = im.crop((int(x0), int(y0), int(x1), int(y1))).resize((520, int(520 * (y1 - y0) / (x1 - x0))))
    ImageDraw.Draw(c).rectangle((0, 0, 180, 22), fill="black")
    ImageDraw.Draw(c).text((5, 5), f"{date} {p['collectionName'].split('_')[3] if 'PROVISIONAL' in p['collectionName'] else 'VAL'}", fill="yellow")
    tiles.append(c)
    print(date, p["fileID"][:60], box, W, H)
cols = 4
rows = (len(tiles) + cols - 1) // cols
w, h = tiles[0].size
m = Image.new("RGB", (w * cols, h * rows), "white")
for i, t in enumerate(tiles):
    m.paste(t, ((i % cols) * w, (i // cols) * h))
m.save(out)
print("saved", out, m.size)
