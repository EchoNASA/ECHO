# Generated with AI assistance (Claude) — pending human review
"""3D terrain context for the Dance map: Copernicus DEM GLO-30 → static Terrarium tile pyramid.

Why GLO-30: free/no-login (AWS Open Data), ~30 m, stated accuracy < 4 m absolute (LE90) and < 2 m relative at
slopes <= 20 % (< 4 m on steeper slopes). It is also the default reference DEM of NISAR's ISCE3 geocoding/RTC, so
the radar drape is geometrically consistent. It is a surface model (canopy/buildings included) of the 2011–2015
TanDEM-X epoch, not of the radar date; both facts are carried in terrain.json and shown in the UI.

Layout written per AOI under <data_root>/<aoi>/:
  context/dem_glo30.tif            float32 EPSG:4326 crop (AOI bbox + margin), orthometric metres (EGM2008)
  terrain/terrain.json             metadata (version, bounds, zooms, accuracy, attribution, elev range)
  terrain/tiles/{z}/{x}/{y}.png    Terrarium-encoded 256 px tiles: h = R*256 + G + B/256 - 32768

All computation happens offline; serving only copies bytes (see api.py terrain routes).
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import rasterio
from rasterio.merge import merge

GLO30_URL = "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_{tile}_DEM/Copernicus_DSM_COG_10_{tile}_DEM.tif"
# FABDEM V1-2 (Hawker et al. 2022): GLO-30 with forests and buildings removed -> bare-earth DTM. Distributed as 10°
# zips; GDAL reads the needed 1° tiles straight out of the zip over HTTP (range requests), no full download.
FABDEM_ZIP = "https://data.bris.ac.uk/datasets/s5hqmjcdj8yo2ibzi9b4ew3sn/{block}_FABDEM_V1-2.zip"
MARGIN_DEG = 0.05          # terrain beyond the radar bbox so the 3D edge isn't a cliff right at the data edge
MINZOOM, MAXZOOM = 8, 12   # z12 at ~28°N is ~34 m/px ≈ native GLO-30 spacing; MapLibre overzooms beyond
TILE = 256
ATTRIBUTION = ("Copernicus DEM GLO-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, "
               "provided under COPERNICUS by the European Union and ESA")
META = {
    "source": "Copernicus DEM GLO-30 (ESA; TanDEM-X mission)",
    "source_url": "https://registry.opendata.aws/copernicus-dem/",
    "resolution_m": 30,
    "surface_epoch": "2011-2015",
    "surface_type": "DSM (includes tree canopy and buildings)",
    "vertical_datum": "EGM2008 geoid (orthometric heights)",
    "accuracy": "absolute < 4 m (LE90); relative < 2 m at slopes <= 20 %, < 4 m on steeper slopes",
    "relative_accuracy_m": 2.0,
    "license": "Copernicus DEM licence (free, attribution required)",
    "encoding": "terrarium",
    "attribution": ATTRIBUTION,
}
SOURCES = {
    "glo30": {"file": "dem_glo30.tif", "meta": META},
    "fabdem": {"file": "dem_fabdem.tif", "meta": dict(
        META,
        source="FABDEM V1-2 (Copernicus GLO-30 with forests and buildings removed; Hawker et al. 2022)",
        source_url="https://data.bris.ac.uk/data/dataset/s5hqmjcdj8yo2ibzi9b4ew3sn",
        surface_type="bare-earth DTM (tree canopy and buildings removed by machine learning)",
        accuracy=("built on GLO-30 (relative < 2 m on gentle slopes); published validation: mean absolute error "
                  "1.12 m in built-up and 2.88 m in forested areas, vs 1.61 m and 5.15 m for GLO-30"),
        license="CC BY-NC-SA 4.0 (non-commercial)",
        attribution="FABDEM V1-2, Hawker et al. 2022 (CC BY-NC-SA 4.0), derived from " + ATTRIBUTION,
    )},
}


def glo30_tiles(bbox) -> list[str]:
    """1°×1° GLO-30 tile names covering bbox=(lon0, lat0, lon1, lat1). Names use the SW corner."""
    lon0, lat0, lon1, lat1 = bbox
    out = []
    for lat in range(math.floor(lat0), math.floor(lat1 - 1e-9) + 1):
        for lon in range(math.floor(lon0), math.floor(lon1 - 1e-9) + 1):
            ns, ew = ("N" if lat >= 0 else "S"), ("E" if lon >= 0 else "W")
            out.append(f"{ns}{abs(lat):02d}_00_{ew}{abs(lon):03d}_00")
    return out


def padded(bbox, margin=MARGIN_DEG):
    return (bbox[0] - margin, bbox[1] - margin, bbox[2] + margin, bbox[3] + margin)


def fabdem_paths(bbox, zip_template: str = FABDEM_ZIP) -> list[str]:
    """GDAL paths of the FABDEM 1° tiles covering bbox, inside their 10° zip blocks."""
    out = []
    for t in glo30_tiles(bbox):
        ns, lat, ew, lon = t[0], int(t[1:3]), t[7], int(t[8:11])
        la, lo = (lat if ns == "N" else -lat), (lon if ew == "E" else -lon)
        b_la, b_lo = math.floor(la / 10) * 10, math.floor(lo / 10) * 10
        name = lambda a, o: f"{'N' if a >= 0 else 'S'}{abs(a):02d}{'E' if o >= 0 else 'W'}{abs(o):03d}"  # noqa: E731
        block = f"{name(b_la, b_lo)}-{name(b_la + 10, b_lo + 10)}"
        out.append(f"/vsizip//vsicurl/{zip_template.format(block=block)}/{name(la, lo)}_FABDEM_V1-2.tif")
    return out


def fetch_dem(bbox, out_path: Path, url_template: str = GLO30_URL, source: str = "glo30") -> Path:
    """Window-read only the needed part of each source tile over HTTPS and write one float32 GeoTIFF."""
    if source == "fabdem":
        paths = fabdem_paths(bbox)
    else:
        paths = [f"/vsicurl/{url_template.format(tile=t)}" for t in glo30_tiles(bbox)]
    with rasterio.Env(CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".zip,.tif", GDAL_HTTP_MAX_RETRY="4", GDAL_HTTP_RETRY_DELAY="2"):
        srcs = [rasterio.open(p) for p in paths]
        try:
            data, transform = merge(srcs, bounds=bbox, nodata=np.nan, dtype="float32")
        finally:
            for s in srcs:
                s.close()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    profile = {"driver": "GTiff", "dtype": "float32", "count": 1, "height": data.shape[1], "width": data.shape[2],
               "crs": "EPSG:4326", "transform": transform, "nodata": np.nan, "compress": "deflate",
               "tiled": True, "blockxsize": 256, "blockysize": 256}
    with rasterio.open(out_path, "w", **profile) as dst:
        dst.write(data[0:1])
        dst.update_tags(SOURCE=SOURCES[source]["meta"]["source"], TILES=",".join(glo30_tiles(bbox)))
    return out_path


def encode_terrarium(h: np.ndarray) -> np.ndarray:
    """(H, W) metres -> (H, W, 3) uint8. Exact to 1/256 m, range [-32768, 32768)."""
    v = np.clip(np.asarray(h, dtype=np.float64) + 32768.0, 0, 65535.996)
    r = np.floor(v / 256.0)
    g = np.floor(v - r * 256.0)
    b = np.round((v - r * 256.0 - g) * 256.0)
    # rounding B up to 256 must carry into G (and G into R)
    carry = b >= 256
    b[carry] = 0
    g[carry] += 1
    carry = g >= 256
    g[carry] = 0
    r[carry] += 1
    return np.stack([r, g, b], axis=-1).astype(np.uint8)


def decode_terrarium(rgb: np.ndarray) -> np.ndarray:
    rgb = rgb.astype(np.float64)
    return rgb[..., 0] * 256.0 + rgb[..., 1] + rgb[..., 2] / 256.0 - 32768.0


def _fill_nearest(data: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """Replace invalid pixels with the nearest valid value, so tile edges don't drop to sea level."""
    if valid.all() or not valid.any():
        return data
    from scipy.ndimage import distance_transform_edt
    idx = distance_transform_edt(~valid, return_distances=False, return_indices=True)
    return data[tuple(idx)]


def build_tiles(dem_path: Path, out_dir: Path, minzoom=MINZOOM, maxzoom=MAXZOOM) -> dict:
    """Write the Terrarium pyramid for every web-mercator tile touching the DEM. Returns {zoom: count}."""
    import morecantile
    from PIL import Image
    from rio_tiler.io import Reader

    tms = morecantile.tms.get("WebMercatorQuad")
    counts = {}
    with Reader(str(dem_path)) as r:
        west, south, east, north = r.bounds if r.crs.to_epsg() == 4326 else r.geographic_bounds
        for z in range(minzoom, maxzoom + 1):
            n = 0
            for t in tms.tiles(west, south, east, north, [z]):
                img = r.tile(t.x, t.y, t.z, tilesize=TILE, resampling_method="bilinear")
                data = img.data[0].astype(np.float32)
                valid = (img.mask > 0) & np.isfinite(data)
                if not valid.any():
                    continue
                data = _fill_nearest(np.where(valid, data, 0), valid)
                path = out_dir / str(z) / str(t.x) / f"{t.y}.png"
                path.parent.mkdir(parents=True, exist_ok=True)
                Image.fromarray(encode_terrarium(data), "RGB").save(path, optimize=True)
                n += 1
            counts[str(z)] = n  # str keys: identical before and after the terrain.json round-trip
    return counts


def _version(dem_path: Path) -> str:
    h = hashlib.sha256()
    with open(dem_path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    h.update(f"{MINZOOM}-{MAXZOOM}-{TILE}-terrarium".encode())
    return h.hexdigest()[:12]


def build(aoi_dir: Path, bbox, *, fetch: bool = True, source: str = "glo30", max_exaggeration: float = 3.0,
          default_exaggeration: float = 1.0) -> dict:
    """Fetch (unless already present), tile and describe one AOI's terrain. Returns the terrain.json dict.
    source: "glo30" (surface model) or "fabdem" (bare earth; better for flood depth where trees/houses stand).
    default_exaggeration: what 3D opens at. 1 (true scale) wherever relief allows; a flat plain looks like a 2D map
    at 1×, so it opens exaggerated (always labelled on screen)."""
    aoi_dir = Path(aoi_dir)
    dem = aoi_dir / "context" / SOURCES[source]["file"]
    if fetch and not dem.exists():
        fetch_dem(padded(bbox), dem, source=source)
    out = aoi_dir / "terrain"
    tiles_dir = out / "tiles"
    if tiles_dir.exists():
        import shutil
        shutil.rmtree(tiles_dir)
    counts = build_tiles(dem, tiles_dir)
    with rasterio.open(dem) as src:
        a = src.read(1, masked=True)
        b = src.bounds
    meta = dict(SOURCES[source]["meta"], dem_file=dem.name, max_exaggeration=max_exaggeration,
                default_exaggeration=default_exaggeration, version=_version(dem), minzoom=MINZOOM, maxzoom=MAXZOOM, tile_size=TILE,
                bounds=[round(b.left, 6), round(b.bottom, 6), round(b.right, 6), round(b.top, 6)],
                radar_bbox=list(bbox), elev_min_m=round(float(a.min()), 1), elev_max_m=round(float(a.max()), 1),
                tiles=counts, generated_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    (out / "terrain.json").write_text(json.dumps(meta, indent=1))
    return meta


def load_meta(aoi_dir: Path) -> dict | None:
    p = Path(aoi_dir) / "terrain" / "terrain.json"
    return json.loads(p.read_text()) if p.exists() else None


def dem_file(aoi_dir: Path) -> Path:
    """The DEM this AOI's terrain was built from (terrain.json records it); GLO-30 by default."""
    meta = load_meta(aoi_dir)
    return Path(aoi_dir) / "context" / ((meta or {}).get("dem_file") or "dem_glo30.tif")


def elevation_at(aoi_dir: Path, lon: float, lat: float) -> float | None:
    """Exact DEM value (nearest 30 m cell) at a point; None outside coverage or on a void."""
    dem = dem_file(aoi_dir)
    if not dem.exists():
        return None
    with rasterio.open(dem) as src:
        b = src.bounds
        if not (b.left <= lon < b.right and b.bottom < lat <= b.top):
            return None
        row, col = src.index(lon, lat)
        v = src.read(1, window=((row, row + 1), (col, col + 1)))[0, 0]
    return None if not np.isfinite(v) else round(float(v), 1)
