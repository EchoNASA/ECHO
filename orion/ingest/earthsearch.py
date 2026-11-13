"""Anonymous Sentinel-2 L2A download from Element84 Earth Search (AWS Open Data copy of Copernicus data).

Each item is written as a SAFE-like folder that `sources.read_s2_safe` reads unchanged: band COGs under
GRANULE/<granule>/IMG_DATA/R10m|R20m, the real granule metadata as MTD_TL.xml, and an MTD_MSIL2A.xml
synthesized from the STAC item (product URI, quantification, BOA offset, cloud cover). The STAC item is
kept next to it as provenance.
"""
import json
from pathlib import Path

import requests

from orion import config

SEARCH_URL = "https://earth-search.aws.element84.com/v1/search"
ASSETS = {"blue": "B02_10m", "green": "B03_10m", "red": "B04_10m", "nir": "B08_10m",
          "swir16": "B11_20m", "swir22": "B12_20m", "scl": "SCL_20m"}

MTD_L2A = """<?xml version="1.0" encoding="UTF-8"?>
<!-- synthesized by ORION from Earth Search STAC item {id}; pixel values as served by the mirror -->
<Level-2A_User_Product>
 <General_Info><Product_Info><PRODUCT_URI>{uri}</PRODUCT_URI>
  <Product_Image_Characteristics>
   <QUANTIFICATION_VALUES_LIST><BOA_QUANTIFICATION_VALUE>10000</BOA_QUANTIFICATION_VALUE></QUANTIFICATION_VALUES_LIST>
   <BOA_ADD_OFFSET_VALUES_LIST><BOA_ADD_OFFSET band_id="0">{offset}</BOA_ADD_OFFSET></BOA_ADD_OFFSET_VALUES_LIST>
  </Product_Image_Characteristics></Product_Info></General_Info>
 <Quality_Indicators_Info><Cloud_Coverage_Assessment>{cloud}</Cloud_Coverage_Assessment></Quality_Indicators_Info>
</Level-2A_User_Product>
"""


def tile_of(item):
    p = item["properties"]
    return f"{p['mgrs:utm_zone']}{p['mgrs:latitude_band']}{p['mgrs:grid_square']}"


def boa_offset(item):
    """DN offset still to apply. Earth Search sets earthsearch:boa_offset_applied when the -1000 is already
    baked into the pixels (verified on open-sea pixels: applying it again gives negative reflectance)."""
    if item["properties"].get("earthsearch:boa_offset_applied"):
        return 0
    bands = item["assets"]["red"].get("raster:bands") or [{}]
    return round(bands[0].get("offset", 0.0) * 10000)


def search(bbox, start, end, max_cloud=10, session=requests):
    body = {"collections": ["sentinel-2-l2a"], "bbox": list(bbox), "limit": 100,
            "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z", "query": {"eo:cloud_cover": {"lte": max_cloud}}}
    url, items = SEARCH_URL, []
    while True:
        r = session.post(url, json=body, timeout=60)
        r.raise_for_status()
        page = r.json()
        items += page["features"]
        nxt = next((link for link in page.get("links", []) if link.get("rel") == "next"), None)
        if nxt is None:
            return items
        url, body = nxt["href"], {**body, **nxt.get("body", {})}


def _dedupe(items):
    """Earth Search can list more than one STAC entry for the same tile+date: the original processing and
    a later ESA reprocessing to a newer baseline (different s2:sequence, near-identical footprint). Keep
    one per (tile, date): the newest baseline (highest sequence), matching cdse.dedupe()'s convention."""
    best = {}
    for i in items:
        key = (tile_of(i), i["properties"]["datetime"][:10])
        seq = int(i["properties"].get("s2:sequence", 0))  # real items carry this as a string
        if key not in best or seq > best[key][0]:
            best[key] = (seq, i)
    return [i for _, i in best.values()]


def select(items, months, per_year, tile=None):
    by_year = {}
    for i in _dedupe(items):
        day = i["properties"]["datetime"][:10]
        if tile and tile_of(i) != tile:
            continue
        # eo:cloud_cover is computed over whatever pixels the item HAS, not the tile: a relative-orbit
        # slice that only clips the tile edge can report 0% cloud while being ~97% nodata. Reject it
        # before ranking by cloud, using the coverage the item itself reports.
        if i["properties"].get("s2:nodata_pixel_percentage", 0.0) > config.S2_MAX_NODATA_PCT:
            continue
        if int(day[5:7]) in months:
            by_year.setdefault(day[:4], []).append(i)
    out = [i for xs in by_year.values() for i in sorted(xs, key=lambda i: i["properties"]["eo:cloud_cover"])[:per_year]]
    return sorted(out, key=lambda i: i["properties"]["datetime"])


def _fetch(get, href, dest):
    if dest.exists():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    with get(href, stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(tmp, "wb") as out:
            for chunk in r.iter_content(1 << 20):
                out.write(chunk)
    tmp.rename(dest)


def download(item, out_root, get=requests.get):
    p = item["properties"]
    uri = p["s2:product_uri"]
    safe = Path(out_root) / uri
    date, tile = uri.split("_")[2], tile_of(item)
    # the local folder name is cosmetic (sources.py finds files by recursive glob); fall back to the
    # item id when s2:granule_id is absent (seen on newer acquisitions, e.g. S2C, with no duplicate entry)
    g = safe / "GRANULE" / p.get("s2:granule_id", item["id"])
    _fetch(get, item["assets"]["granule_metadata"]["href"], g / "MTD_TL.xml")
    for key, suffix in ASSETS.items():
        _fetch(get, item["assets"][key]["href"], g / "IMG_DATA" / f"R{suffix[-3:]}" / f"T{tile}_{date}_{suffix}.tif")
    mtd = safe / "MTD_MSIL2A.xml"
    if not mtd.exists():
        mtd.write_text(MTD_L2A.format(id=item["id"], uri=uri, offset=boa_offset(item), cloud=p["eo:cloud_cover"]))
        (safe / "stac_item.json").write_text(json.dumps(item, indent=1))
    return safe
