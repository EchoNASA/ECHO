import json
import re
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from orion.config import BANDS, NATIVE_RES_M, SAR_BANDS, family

S2_BANDS = {"blue": "B02_10m", "green": "B03_10m", "red": "B04_10m",
            "nir": "B08_10m", "swir1": "B11_20m", "swir2": "B12_20m"}
L89 = {"blue": "SR_B2", "green": "SR_B3", "red": "SR_B4", "nir": "SR_B5", "swir1": "SR_B6", "swir2": "SR_B7"}
L457 = {"blue": "SR_B1", "green": "SR_B2", "red": "SR_B3", "nir": "SR_B4", "swir1": "SR_B5", "swir2": "SR_B7"}


@dataclass
class SceneSource:
    product_id: str
    sensor: str
    acq_time: str
    bands: dict
    scale: float
    offset: float
    qa: tuple | None
    native_res_m: float
    modality: str = "optical"          # "optical" | "sar"
    orbit: str | None = None           # SAR: relative orbit + pass, e.g. "R063_ASC"
    units: str = "reflectance"         # SAR generic: "db" | "linear"
    radiometry: str | None = None      # SAR: "sigma0" (ellipsoid) | "gamma0" (terrain-flattened RTC);
                                        # never pair scenes of different radiometry (different backscatter
                                        # convention, ~cos(incidence) apart plus geometric differences)
    sar_cal: dict | None = None        # S1 SAFE: polarization -> calibration xml
    sun_elev: float | None = None
    sun_az: float | None = None
    view_zenith: float | None = None
    cloud_pct: float | None = None
    files: list = field(default_factory=list)

    @property
    def family(self):
        return family(self.sensor)


def _iso(t):
    dt = datetime.fromisoformat(t.strip().replace("Z", "+00:00"))
    if dt.tzinfo is None:  # satellite metadata times without a zone are UTC (e.g. S1 manifest.safe)
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def _one(root, pattern):
    hits = sorted(Path(root).rglob(pattern))
    if not hits:
        raise FileNotFoundError(f"{root}: no file matching {pattern}")
    return str(hits[0])


def _s2_file(root, suffix):
    """Band file of a SAFE: JPEG2000 from Copernicus, COG (.tif) from the Earth Search mirror."""
    for ext in ("jp2", "tif"):
        hits = sorted(Path(root).rglob(f"*_{suffix}.{ext}"))
        if hits:
            return str(hits[0])
    raise FileNotFoundError(f"{root}: no file matching *_{suffix}.jp2 or .tif")


def _xml(path):
    data = Path(path).read_bytes()
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        # Seen from the Earth Search mirror: bytes inside a detailed per-pixel angle grid element
        # overwritten in place with NUL bytes (confirmed source-side corruption, not a transfer glitch:
        # byte-identical on re-download). NUL is illegal in XML text content regardless of cause, so as
        # a LAST-RESORT FALLBACK — never the default path — stripping it can recover a file that is
        # otherwise well-formed. This does NOT make the file trustworthy: any value that fell inside the
        # corrupted span is an unreliable splice, only fields entirely outside it are safe to read. Warn
        # loudly rather than silently accept a repaired-by-luck file.
        if b"\x00" not in data:
            raise
        import warnings
        warnings.warn(f"{path}: XML had NUL bytes and failed to parse; stripping them as a fallback. "
                      "Fields outside the corrupted span are fine; anything inside it is unreliable.",
                      RuntimeWarning, stacklevel=2)
        root = ET.fromstring(data.replace(b"\x00", b""))
    for el in root.iter():
        el.tag = el.tag.split("}")[-1]
    return root


def read_s2_safe(root):
    tl_path, mtd_path = _one(root, "MTD_TL.xml"), _one(root, "MTD_MSIL2A.xml")
    tl, mtd = _xml(tl_path), _xml(mtd_path)
    q = float(mtd.findtext(".//BOA_QUANTIFICATION_VALUE") or 10000)
    offs = [float(e.text) for e in mtd.iter("BOA_ADD_OFFSET")]
    views = [float(e.text) for e in tl.findall(".//Mean_Viewing_Incidence_Angle/ZENITH_ANGLE")]
    cloud = mtd.findtext(".//Cloud_Coverage_Assessment")
    pid = (mtd.findtext(".//PRODUCT_URI") or Path(root).name).removesuffix(".SAFE")
    bands = {k: (_s2_file(root, v), 1) for k, v in S2_BANDS.items()}
    scl = _s2_file(root, "SCL_20m")
    return SceneSource(
        product_id=pid, sensor=pid[:3], acq_time=_iso(tl.findtext(".//SENSING_TIME")),
        bands=bands, scale=1 / q, offset=(offs[0] / q if offs else 0.0), qa=(scl, "s2_scl"),
        native_res_m=NATIVE_RES_M["S2"],
        sun_elev=90 - float(tl.findtext(".//Mean_Sun_Angle/ZENITH_ANGLE")),
        sun_az=float(tl.findtext(".//Mean_Sun_Angle/AZIMUTH_ANGLE")),
        view_zenith=sum(views) / len(views) if views else None,
        cloud_pct=float(cloud) if cloud else None,
        files=[tl_path, mtd_path, scl] + [p for p, _ in bands.values()])


def read_landsat_c2l2(root):
    mtl = _one(root, "*_MTL.txt")
    kv = {}
    for k, v in re.findall(r'^\s*(\w+)\s*=\s*"?([^"\n]*)"?\s*$', Path(mtl).read_text(), re.M):
        kv.setdefault(k, v)
    pid = kv["LANDSAT_PRODUCT_ID"]
    names = L89 if pid[:4] in ("LC08", "LC09") else L457
    bands = {k: (_one(root, f"*_{v}.TIF"), 1) for k, v in names.items()}
    qa = _one(root, "*_QA_PIXEL.TIF")
    return SceneSource(
        product_id=pid, sensor=pid[:4], acq_time=_iso(f'{kv["DATE_ACQUIRED"]}T{kv["SCENE_CENTER_TIME"]}'),
        bands=bands, scale=2.75e-5, offset=-0.2, qa=(qa, "landsat_qa_pixel"),
        native_res_m=NATIVE_RES_M[family(pid[:4])],
        sun_elev=float(kv["SUN_ELEVATION"]), sun_az=float(kv["SUN_AZIMUTH"]), view_zenith=0.0,
        cloud_pct=float(kv["CLOUD_COVER"]) if "CLOUD_COVER" in kv else None,
        files=[mtl, qa] + [p for p, _ in bands.values()])


def read_generic(path):
    path = Path(path)
    side = Path(f"{path}.orion.json")
    if not side.exists():
        raise ValueError(f"{path}: missing sidecar {side.name} (needs sensor, acq_time, bands)")
    m = json.loads(side.read_text())
    missing = [k for k in ("sensor", "acq_time", "bands", "native_res_m") if k not in m]
    if missing:
        raise ValueError(f"{side}: missing keys {missing}")
    modality = m.get("modality", "optical")
    if modality not in ("optical", "sar"):
        raise ValueError(f"{side}: modality must be 'optical' or 'sar', got {modality!r}")
    allowed = BANDS if modality == "optical" else SAR_BANDS
    unknown = set(m["bands"]) - set(allowed)
    if unknown:
        raise ValueError(f"{side}: unknown {modality} band names {sorted(unknown)}; allowed {list(allowed)}")
    units = m.get("units", "reflectance" if modality == "optical" else "db")
    if modality == "sar" and units not in ("db", "linear"):
        raise ValueError(f"{side}: SAR units must be 'db' or 'linear', got {units!r}")
    radiometry = m.get("radiometry")
    if modality == "sar" and radiometry not in ("sigma0", "gamma0"):
        raise ValueError(f"{side}: SAR sidecar must declare radiometry as 'sigma0' or 'gamma0' "
                         f"(never pair scenes of different radiometry), got {radiometry!r}")
    return SceneSource(
        product_id=m.get("product_id", path.stem), sensor=m["sensor"], acq_time=_iso(m["acq_time"]),
        bands={k: (str(path), int(i)) for k, i in m["bands"].items()},
        scale=float(m.get("scale", 1e-4 if modality == "optical" else 1.0)), offset=float(m.get("offset", 0.0)),
        qa=None, native_res_m=float(m["native_res_m"]), modality=modality, orbit=m.get("orbit"), units=units,
        radiometry=radiometry, sun_elev=m.get("sun_elev"), sun_az=m.get("sun_az"), view_zenith=m.get("view_zenith"),
        cloud_pct=m.get("cloud_pct"), files=[str(path), str(side)])


def detect(path):
    p = Path(path)
    if p.suffix.lower() == ".zip":
        dest = p.with_suffix("")
        if not dest.exists():
            with zipfile.ZipFile(p) as z:
                z.extractall(dest)
        p = dest
    if p.is_dir():
        if any(p.rglob("MTD_MSIL2A.xml")):
            return read_s2_safe(p)
        if any(p.rglob("*_MTL.txt")):
            return read_landsat_c2l2(p)
        if any(p.rglob("manifest.safe")) and any(p.rglob("calibration-*.xml")):
            from orion.ingest.sar import read_s1_safe
            return read_s1_safe(p)
        raise ValueError(f"{p}: not a Sentinel-2 L2A SAFE, Landsat C2 L2, or Sentinel-1 GRD folder")
    if p.suffix.lower() in (".tif", ".tiff"):
        return read_generic(p)
    raise ValueError(f"{p}: unsupported input (expected SAFE dir/zip, Landsat folder, or GeoTIFF)")
