import hashlib
import time
from datetime import datetime, timezone

from orion import ledger
from orion.config import BANDS, SAR_BANDS
from orion.ingest.tiler import cells, write_scene


def sha256_files(paths):
    h = hashlib.sha256()
    for p in sorted(map(str, paths)):
        with open(p, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
    return h.hexdigest()


def ingest(conn, src, out_dir, aoi=None, analyst="system"):
    if conn.execute("SELECT 1 FROM scenes WHERE product_id = ?", (src.product_id,)).fetchone():
        return None
    t0 = time.perf_counter()
    res = write_scene(src, out_dir, aoi)
    if res is None:
        return None
    cog, qa_path, crs, transform, qa = res
    sha = sha256_files(src.files)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    order = SAR_BANDS if src.modality == "sar" else BANDS
    with conn:
        sid = conn.execute(
            "INSERT INTO scenes(product_id, sensor, family, modality, native_res_m, orbit, radiometry, acq_time, "
            "crs, sun_elev, sun_az, view_zenith, cloud_pct, bands, cog_path, qa_path, source_sha256, ingested_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (src.product_id, src.sensor, src.family, src.modality, src.native_res_m, src.orbit, src.radiometry,
             src.acq_time, crs, src.sun_elev, src.sun_az, src.view_zenith, src.cloud_pct,
             ",".join(b for b in order if b in src.bands), str(cog), str(qa_path), sha, now),
        ).lastrowid
        n = 0
        for c in cells(crs, transform, qa):
            tid = conn.execute(
                "INSERT INTO tiles(scene_id, cell, px_row, px_col, minx, miny, maxx, maxy, valid_frac) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (sid, c["cell"], c["px_row"], c["px_col"], c["minx"], c["miny"], c["maxx"], c["maxy"],
                 c["valid_frac"])).lastrowid
            conn.execute("INSERT INTO tiles_rtree VALUES (?,?,?,?,?)",
                         (tid, c["minx"], c["maxx"], c["miny"], c["maxy"]))
            n += 1
        ledger.append(conn, "ingest", analyst, {
            "product_id": src.product_id, "sensor": src.sensor, "modality": src.modality,
            "native_res_m": src.native_res_m, "source_sha256": sha,
            "tiles": n, "seconds": round(time.perf_counter() - t0, 2)})
    return sid
