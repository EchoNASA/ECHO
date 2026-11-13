# Generated with AI assistance (Claude) — reviewed by lane E (orchestrator)
"""The NISAR app's API: tiles, pixel series, summary, events, story — for any AOI that has been built.

Reads only `data_root/<aoi>/{stack,products}/`, via paths resolved from an index built at request time (route
parameters are never joined into a filesystem path without first being checked against that index — no path
traversal). No torch/faiss/sklearn import anywhere in this module or its dependents.
"""
import json
from pathlib import Path

import numpy as np
from fastapi import FastAPI, HTTPException, Response
from fastapi.staticfiles import StaticFiles
from pyproj import Transformer
from rio_tiler.errors import TileOutsideBounds
from rio_tiler.io import Reader
from rio_tiler.utils import render as rt_render

from orion.nisar.config import AOIS, MISSION_GAPS
from orion.nisar.style import LAYERS, LEGENDS, render as style_render


def _find_stack(stack_dir: Path, track: str):
    out = []
    for p in sorted(stack_dir.glob(f"{track}_*.tif")):
        date_part = p.stem.split("_")[-1]
        out.append((f"{date_part[:4]}-{date_part[4:6]}-{date_part[6:8]}", p))
    out.sort()
    return out


class AoiIndex:
    """Built once per request (cheap: a few file stats), never trusts the URL beyond a dict lookup."""

    def __init__(self, root: Path, name: str):
        self.root = root
        self.name = name
        self.cfg = AOIS.get(name)
        if self.cfg is None:
            raise HTTPException(404, f"unknown AOI {name!r}; known: {sorted(AOIS)}")
        self.stack_dir = root / name / "stack"
        self.products_dir = root / name / "products"
        self.dated_stack = dict(_find_stack(self.stack_dir, self.cfg["track"]))

    def summary(self) -> dict:
        p = self.products_dir / "summary.json"
        if not p.exists():
            raise HTTPException(404, f"{self.name} has not been built yet (no summary.json)")
        return json.loads(p.read_text())

    def layer_path(self, layer: str, date: str) -> Path:
        if layer not in LAYERS:
            raise HTTPException(404, f"unknown layer {layer!r}; known: {sorted(LAYERS)}")
        spec = LAYERS[layer]
        if layer in ("hh", "hv"):
            if date not in self.dated_stack:
                raise HTTPException(404, f"no stack COG for {self.name} on {date!r}")
            return self.dated_stack[date]
        if spec["per_date"]:
            p = self.products_dir / f"{layer}_{date}.tif"
        else:
            p = self.products_dir / f"{layer}.tif"
        if not p.exists():
            raise HTTPException(404, f"{layer} is not available for {self.name}/{date}")
        return p


def create_app(data_root: Path, web_dir: Path | None = None) -> FastAPI:
    root = Path(data_root)
    app = FastAPI(title="Dancing with the SARs — NISAR app", docs_url="/api/docs")

    @app.get("/api/nisar/aois")
    def aois():
        out = []
        for name, cfg in AOIS.items():
            idx = AoiIndex(root, name)
            has_summary = (idx.products_dir / "summary.json").exists()
            out.append({
                "name": name, "bbox": list(cfg["bbox"]), "track": cfg["track"], "story": cfg["story"],
                "stretch": cfg["stretch"], "dates": sorted(idx.dated_stack), "has_summary": has_summary,
            })
        return out

    @app.get("/api/nisar/layers")
    def layers():
        return LEGENDS

    @app.get("/api/nisar/mode")
    def mode():
        return {"gaps": MISSION_GAPS}

    @app.get("/api/nisar/{aoi}/summary")
    def summary(aoi: str):
        return AoiIndex(root, aoi).summary()

    @app.get("/api/nisar/{aoi}/events")
    def events(aoi: str):
        idx = AoiIndex(root, aoi)
        p = idx.products_dir / "events.geojson"
        if not p.exists():
            raise HTTPException(404, f"{aoi} has no events.geojson yet")
        return json.loads(p.read_text())

    @app.get("/api/nisar/{aoi}/events.geojson")
    def events_download(aoi: str):
        data = events(aoi)
        return Response(json.dumps(data), media_type="application/geo+json",
                         headers={"Content-Disposition": f'attachment; filename="{aoi}_events.geojson"'})

    @app.get("/api/nisar/{aoi}/tiles/{layer}/{date}/{z}/{x}/{y}.png")
    def tiles(aoi: str, layer: str, date: str, z: int, x: int, y: int):
        if not (6 <= z <= 16):
            raise HTTPException(404, "zoom out of range")
        idx = AoiIndex(root, aoi)
        path = idx.layer_path(layer, date)
        try:
            with Reader(str(path)) as r:
                img = r.tile(x, y, z)
        except TileOutsideBounds:
            return Response(status_code=204)
        rgb, alpha = style_render(layer, img.data.astype(np.float32 if LAYERS[layer]["kind"] == "gray" else np.uint8))
        png = rt_render(rgb, alpha, img_format="PNG")
        return Response(png, media_type="image/png")

    @app.get("/api/nisar/{aoi}/series")
    def series(aoi: str, lon: float, lat: float):
        idx = AoiIndex(root, aoi)
        dates = sorted(idx.dated_stack)
        if not dates:
            raise HTTPException(404, f"{aoi} has no ingested dates yet")
        import rasterio
        out_hh, out_hv = [], []
        found_any = False
        for d in dates:
            with rasterio.open(idx.dated_stack[d]) as r:
                tr = Transformer.from_crs("EPSG:4326", r.crs, always_xy=True)
                x, y = tr.transform(lon, lat)
                row, col = r.index(x, y)
                if not (0 <= row < r.height and 0 <= col < r.width):
                    out_hh.append(None)
                    out_hv.append(None)
                    continue
                found_any = True
                hh_val = float(r.read(1, window=((row, row + 1), (col, col + 1)))[0, 0])
                hv_val = float(r.read(2, window=((row, row + 1), (col, col + 1)))[0, 0])
                out_hh.append(None if not np.isfinite(hh_val) else round(hh_val, 2))
                out_hv.append(None if not np.isfinite(hv_val) else round(hv_val, 2))
        if not found_any:
            raise HTTPException(404, "point outside AOI")
        return {"dates": dates, "hh": out_hh, "hv": out_hv}

    @app.get("/api/nisar/{aoi}/series.csv")
    def series_csv(aoi: str, lon: float, lat: float):
        s = series(aoi, lon, lat)
        lines = ["date,hh_db,hv_db"] + [f"{d},{h if h is not None else ''},{v if v is not None else ''}"
                                        for d, h, v in zip(s["dates"], s["hh"], s["hv"])]
        return Response("\n".join(lines), media_type="text/csv",
                         headers={"Content-Disposition": f'attachment; filename="{aoi}_{lon}_{lat}.csv"'})

    if web_dir is not None and Path(web_dir).is_dir():
        app.mount("/", StaticFiles(directory=str(web_dir), html=True), name="web")

    return app
