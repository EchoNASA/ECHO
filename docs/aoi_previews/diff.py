"""Crop two cached LATLON browse PNGs to a bbox; show before | after | darkening map (after much darker = likely new water).

Georeferenced with crop.footprint_mapper (footprint corners -> corners of the PNG's valid area), so both dates'
crops cover the same ground even when their valid areas sit differently inside the PNG.
"""
import json, sys, pathlib, numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from crop import crop_bbox, footprint_mapper  # noqa: E402

geo, path, bbox, a, b, out = sys.argv[1], int(sys.argv[2]), [float(v) for v in sys.argv[3].split(",")], sys.argv[4], sys.argv[5], sys.argv[6]
d = json.load(open(geo)); here = pathlib.Path(out).parent
def crop(date):
    f = [f for f in d["features"] if f["properties"]["startTime"][:10] == date and f["properties"]["pathNumber"] == path
         and f["properties"]["productionConfiguration"] != "UR"][0]
    raw = Image.open(here / (f["properties"]["fileID"] + ".png"))
    to_px = footprint_mapper(f["geometry"]["coordinates"][0], raw)
    im = raw.convert("RGB")
    return np.asarray(im.crop(crop_bbox(im, to_px, bbox)), np.float32)
A, B = crop(a), crop(b)
h = min(A.shape[0], B.shape[0]); w = min(A.shape[1], B.shape[1]); A, B = A[:h, :w], B[:h, :w]
la, lb = A.mean(2), B.mean(2)
dark = np.clip((la - lb) / 80, 0, 1)          # brightness drop
diff = np.where((dark > 0.5)[..., None], np.array([30, 90, 255]), np.array([235, 235, 235]))
m = np.concatenate([A, B, diff], 1).astype(np.uint8)
Image.fromarray(m).resize((m.shape[1] * 2, m.shape[0] * 2)).save(out)
print("darkened fraction", round(float((dark > 0.5).mean()), 3), "saved", out)
