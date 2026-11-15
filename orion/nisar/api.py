# Generated with AI assistance (Codex) — reviewed by Person B
"""FastAPI REST application for the NISAR surface change app.

Provides tiles, pixel time-series, summaries, events, and dataset capabilities
backed by a pluggable DatasetProvider (DemoProvider, RealProvider, or legacy directory).
"""
import json
import logging
import math
import threading
import re
from pathlib import Path
from typing import Optional

import numpy as np
from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import pyproj
import rasterio
from rio_tiler.errors import TileOutsideBounds
from rio_tiler.io import Reader
from rio_tiler.utils import render as rt_render

from orion.nisar.config import AOIS, MISSION_GAPS, checkpoints as aoi_checkpoints
from orion.nisar.contracts import (
    DatasetProvider,
    PointOutsideCoverage,
    RasterAsset,
    UnavailableProduct,
    UnknownAoi,
)
from orion.nisar.providers import BundleProvider
from orion.nisar.area_synthesis import decimation, sample_regions, synthesize
from orion.nisar.region_story import sample_region, story as region_story
from rasterio.features import bounds as rio_bounds
from orion.nisar.style import LAYERS, LEGENDS, display_range as style_display_range, render as style_render
from orion.nisar.terrain import elevation_at as terrain_elevation, load_meta as terrain_meta
from orion.nisar.vegetation import load_index as veg_index
from orion.nisar.water3d import load_index as water3d_index


log = logging.getLogger(__name__)
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SYNTH_MIN_AREA_KM2 = 0.5  # same floor as the map's default outline filter (web/nisar.js SIGNIFICANT_AREA_KM2)
SYNTH_MAX_REGIONS = 1000


def _find_stack(stack_dir: Path, track: str):
    out = []
    if stack_dir.exists():
        for p in sorted(stack_dir.glob(f"{track}_*.tif")):
            date_part = p.stem.split("_")[-1]
            out.append((f"{date_part[:4]}-{date_part[4:6]}-{date_part[6:8]}", p))
    out.sort()
    return out


class LegacyDirectoryProvider:
    """Adapts legacy unbundled data_root/<aoi>/{stack,products} layout to DatasetProvider."""

    def __init__(self, root: Path):
        self.root = Path(root)

    def dataset(self) -> dict:
        return {
            "schema_version": 1,
            "dataset_id": "echo-legacy",
            "dataset_version": "legacy-unbundled",
            "mode": "real",
            "synthetic": False,
            "title": "Local observation data",
            "disclosure": "Local unbundled NISAR outputs.",
            "provenance_url": None,
        }

    def aois(self) -> list:
        out = []
        for name, cfg in AOIS.items():
            stack_dir = self.root / name / "stack"
            dated = _find_stack(stack_dir, cfg["track"])
            has_summary = (self.root / name / "products" / "summary.json").exists()
            out.append({
                "name": name,
                "bbox": cfg["bbox"],
                "track": cfg["track"],
                "story": cfg["story"],
                "stretch": cfg["stretch"],
                "dates": [d for d, _ in dated],
                "has_summary": has_summary,
                "checkpoints": aoi_checkpoints(name, self.root),
            })
        return out

    @staticmethod
    def _product_index(products_dir: Path, layer: str) -> dict:
        """{ISO date: path} for products_dir/<layer>_<YYYY-MM-DD>.tif files that actually exist. raster() looks
        a requested date up in this index instead of joining URL input into a filesystem path (AGENTS rule 8)."""
        out = {}
        if products_dir.exists():
            for p in products_dir.glob(f"{layer}_*.tif"):
                suffix = p.stem[len(layer) + 1:]
                if _ISO_DATE.match(suffix):
                    out[suffix] = p
        return out

    def legends(self) -> dict:
        return dict(LEGENDS)

    def mission_gaps(self) -> list:
        return list(MISSION_GAPS)

    def availability(self, aoi: str) -> dict:
        if aoi not in AOIS:
            raise UnknownAoi(f"unknown AOI {aoi!r}")
        cfg = AOIS[aoi]
        stack_dir = self.root / aoi / "stack"
        dated = [d for d, _ in _find_stack(stack_dir, cfg["track"])]
        products_dir = self.root / aoi / "products"
        has_summary = (products_dir / "summary.json").exists()
        has_events = (products_dir / "events.geojson").exists()

        water_dates = sorted(set(dated) & set(self._product_index(products_dir, "water")))
        has_change = (products_dir / "change.tif").exists()
        change_pair = (None, None)
        if has_change and has_summary:
            try:
                last = (json.loads((products_dir / "summary.json").read_text()).get("changes") or [])[-1]
                change_pair = (last["date_a"], last["date_b"])
            except (ValueError, LookupError, TypeError):
                change_pair = (None, None)
        has_moves = (products_dir / "moves.tif").exists()

        return {
            "aoi": aoi,
            "dataset_version": "legacy-unbundled",
            "status": "ready" if has_summary else ("partial" if dated else "empty"),
            "raw_dates": dated,
            "analysis_dates": dated,
            "comparison_groups": [],
            "layers": {
                "hh": {"per_date": True, "dates": dated, "reason": None if dated else "No data"},
                "hv": {"per_date": True, "dates": dated, "reason": None if dated else "No data"},
                "water": {"per_date": True, "dates": water_dates, "reason": None if water_dates else "Not built"},
                "change": {
                    "per_date": False,
                    "available": has_change,
                    "date_a": change_pair[0],
                    "date_b": change_pair[1],
                    "reason": None if has_change else "Not built",
                },
                "moves": {
                    "per_date": False,
                    "available": has_moves,
                    "reason": None if has_moves else "Not built",
                },
                "fv": {
                    "per_date": True,
                    "dates": [],
                    "available": False,
                    "reason": "Flood vulnerability not generated for legacy unbundled data",
                },
            },
            "summary_available": has_summary,
            "events_available": has_events,
            "limitations": [],
        }

    def summary(self, aoi: str) -> dict:
        if aoi not in AOIS:
            raise UnknownAoi(f"unknown AOI {aoi!r}")
        p = self.root / aoi / "products" / "summary.json"
        if not p.exists():
            raise UnavailableProduct(f"{aoi} has not been built yet (no summary.json)")
        return json.loads(p.read_text())

    def events(self, aoi: str) -> dict:
        if aoi not in AOIS:
            raise UnknownAoi(f"unknown AOI {aoi!r}")
        p = self.root / aoi / "products" / "events.geojson"
        if not p.exists():
            raise UnavailableProduct(f"{aoi} has no events.geojson yet")
        return json.loads(p.read_text())

    def raster(self, aoi: str, layer: str, date: Optional[str] = None) -> RasterAsset:
        if aoi not in AOIS:
            raise UnknownAoi(f"unknown AOI {aoi!r}")
        if layer not in LAYERS:
            raise UnavailableProduct(f"unknown layer {layer!r}; known: {sorted(LAYERS)}")

        cfg = AOIS[aoi]
        spec = LAYERS[layer]
        stack_dir = self.root / aoi / "stack"
        products_dir = self.root / aoi / "products"
        dated = dict(_find_stack(stack_dir, cfg["track"]))

        if layer in ("hh", "hv"):
            if not date or date not in dated:
                raise UnavailableProduct(f"no stack COG for {aoi} on {date!r}")
            return RasterAsset(
                path=dated[date],
                band=1 if layer == "hh" else 2,
                kind="gray",
                encoding="gamma0_db_float32",
                nodata=float("nan"),
            )

        if spec["per_date"]:
            # Never join the URL's date into a path: only dates already present in the index are servable.
            p = self._product_index(products_dir, layer).get(date) if isinstance(date, str) else None
        else:
            p = products_dir / f"{layer}.tif"
        if p is None or not p.exists():
            raise UnavailableProduct(f"{layer} is not available for {aoi} on the requested date")
        return RasterAsset(
            path=p,
            band=1,
            kind="categorical",
            encoding="category_uint8",
            nodata=0,
        )

    def series(self, aoi: str, lon: float, lat: float) -> dict:
        if aoi not in AOIS:
            raise UnknownAoi(f"unknown AOI {aoi!r}")
        cfg = AOIS[aoi]
        stack_dir = self.root / aoi / "stack"
        dated = dict(_find_stack(stack_dir, cfg["track"]))
        dates = sorted(dated)
        if not dates:
            raise UnavailableProduct(f"{aoi} has no ingested dates yet")

        out_hh, out_hv = [], []
        found_any = False
        for d in dates:
            with rasterio.open(dated[d]) as r:
                tr = pyproj.Transformer.from_crs("EPSG:4326", r.crs, always_xy=True)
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
            raise PointOutsideCoverage("point outside AOI")
        return {"dates": dates, "hh": out_hh, "hv": out_hv}


def create_app(
    data_root: Optional[Path | str] = None,
    web_dir: Optional[Path | str] = None,
    *,
    provider: Optional[DatasetProvider] = None,
    lifespan=None,
) -> FastAPI:
    """Create FastAPI application backed by a DatasetProvider."""
    if provider is None:
        if data_root is None:
            raise ValueError("Either provider or data_root must be supplied")
        root_path = Path(data_root)
        if (root_path / "bundle.json").exists():
            provider = BundleProvider.from_root(root_path)
        else:
            provider = LegacyDirectoryProvider(root_path)

    app = FastAPI(
        title="Dancing with the SARs — NISAR app",
        docs_url="/api/docs",
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def add_dataset_headers(request, call_next):
        response = await call_next(request)
        try:
            meta = provider.dataset()
            if "dataset_version" in meta:
                response.headers["X-Echo-Dataset-Version"] = str(meta["dataset_version"])
            if "mode" in meta:
                response.headers["X-Echo-Data-Mode"] = str(meta["mode"])
        except Exception:
            pass
        # MVP rule: no-store everywhere, except responses whose URL is content-versioned and that opt in by
        # setting their own immutable Cache-Control (terrain tiles; see terrain_tile below).
        if "immutable" not in response.headers.get("Cache-Control", ""):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/healthz")
    def healthz():
        return {"status": "ok"}

    @app.get("/readyz")
    def readyz():
        try:
            meta = provider.dataset()
            return {
                "status": "ready",
                "dataset_id": meta.get("dataset_id"),
                "dataset_version": meta.get("dataset_version"),
                "mode": meta.get("mode"),
            }
        except Exception:
            log.exception("readyz: dataset metadata unavailable")
            return JSONResponse(
                status_code=503,
                content={"status": "unavailable", "detail": "dataset unavailable"},
            )

    @app.get("/api/nisar/dataset")
    def dataset():
        return provider.dataset()

    @app.get("/api/nisar/aois")
    def aois():
        return provider.aois()

    @app.get("/api/nisar/layers")
    def layers():
        return provider.legends()

    @app.get("/api/nisar/mode")
    def mode():
        return {"gaps": provider.mission_gaps()}

    ranges: dict = {}
    ranges_lock = threading.Lock()

    def gray_ranges(aoi: str) -> dict:
        """{'hh': (lo, hi), 'hv': (lo, hi)} pooled over every date's stack, decimated; computed once per AOI."""
        with ranges_lock:
            if aoi in ranges:
                return ranges[aoi]
            record = next((a for a in provider.aois() if a.get("name") == aoi), None)
            if record is None:
                raise UnknownAoi(f"unknown AOI {aoi!r}")
            samples = {"hh": [], "hv": []}
            coverage = {}
            for date in record.get("dates") or []:
                for layer in samples:
                    try:
                        asset = provider.raster(aoi, layer, date)
                    except UnavailableProduct:
                        continue
                    with rasterio.open(asset.path) as r:
                        step = max(1, max(r.height, r.width) // 512)
                        band = r.read(asset.band, out_shape=(max(1, r.height // step), max(1, r.width // step)))
                    samples[layer].append(band.ravel())
                    if layer == "hh":
                        coverage[date] = float(np.isfinite(band).mean())
            out = {layer: list(style_display_range(layer, np.concatenate(v) if v else np.empty(0)))
                   for layer, v in samples.items()}
            try:
                analysed = set(provider.summary(aoi).get("dates") or [])
            except UnavailableProduct:
                analysed = set()
            pool = {d: c for d, c in coverage.items() if d in analysed} or coverage
            # whole-period layers need a backdrop that covers the AOI; the first pass may be a partial swath
            out["base_date"] = max(sorted(pool), key=pool.get) if pool else None
            ranges[aoi] = out
            return out

    @app.get("/api/nisar/{aoi}/display-range")
    def display_range(aoi: str):
        try:
            return gray_ranges(aoi)
        except UnknownAoi:
            raise HTTPException(404, f"unknown AOI {aoi!r}")

    events_cache: dict = {}
    stories: dict = {}
    syntheses: dict = {}
    synth_lock = threading.Lock()

    def region_inputs(aoi: str):
        """(features, {date: stack path}, {date: water path}, worldcover path|None) over the analysed passes."""
        try:
            if aoi not in events_cache:
                events_cache[aoi] = provider.events(aoi).get("features", [])
            feats = events_cache[aoi]
            try:
                summary = provider.summary(aoi)
            except UnavailableProduct:
                summary = {}
            dates = sorted(summary.get("dates") or [])
            water_rules = summary.get("water_rules", True)  # off: radar-dark is mostly not water there
        except UnknownAoi:
            raise HTTPException(404, f"unknown AOI {aoi!r}")
        except UnavailableProduct as e:
            raise HTTPException(404, str(e))
        stack, water = {}, {}
        for d in dates:
            try:
                stack[d] = provider.raster(aoi, "hh", d).path
            except UnavailableProduct:
                continue
            try:
                if water_rules:
                    water[d] = provider.raster(aoi, "water", d).path
            except UnavailableProduct:
                pass
        worldcover = None
        if stack:
            p = Path(next(iter(stack.values()))).parent.parent / "context" / "worldcover.tif"
            worldcover = p if p.exists() else None
        return feats, stack, water, worldcover

    def explanation_of(props: dict):
        e = props.get("explanation")
        return json.loads(e) if isinstance(e, str) else e

    @app.get("/api/nisar/{aoi}/regions/{idx}/story")
    def region_story_route(aoi: str, idx: int):
        """How region idx (index into this AOI's events.geojson features) unfolded across every analysed pass."""
        if (aoi, idx) in stories:
            return stories[(aoi, idx)]
        feats, stack, water, worldcover = region_inputs(aoi)
        if not (0 <= idx < len(feats)):
            raise HTTPException(404, "no such region")
        if not stack:
            raise HTTPException(404, "no analysed passes for this region")
        feature = feats[idx]
        props = feature.get("properties") or {}
        sampled = sample_region(feature["geometry"], stack, water, worldcover)
        out = region_story(sampled["dates"], sampled["hh"], sampled["hv"], sampled["water"] if water else None,
                           sampled["landcover"], explanation_of(props),
                           detected=(props.get("date_a"), props.get("date_b")))
        stories[(aoi, idx)] = out
        return out

    @app.get("/api/nisar/{aoi}/synthesis")
    def area_synthesis_route(aoi: str):
        """Every significant region's full-season timeline, added up across the AOI (see area_synthesis.py)."""
        with synth_lock:
            if aoi in syntheses:
                return syntheses[aoi]
            feats, stack, water, worldcover = region_inputs(aoi)
            if not stack:
                raise HTTPException(404, "no analysed passes for this area")
            chosen = sorted((i for i, f in enumerate(feats)
                             if ((f.get("properties") or {}).get("area_km2") or 0) >= SYNTH_MIN_AREA_KM2),
                            key=lambda i: -feats[i]["properties"]["area_km2"])[:SYNTH_MAX_REGIONS]
            geoms = [feats[i]["geometry"] for i in chosen]
            sampled = sample_regions(geoms, stack, water, worldcover)
            items = []
            for i, smp in zip(chosen, sampled):
                props = feats[i].get("properties") or {}
                explanation = explanation_of(props) or {}
                st = region_story(smp["dates"], smp["hh"], smp["hv"], smp["water"] if water else None,
                                  smp["landcover"], explanation, detected=(props.get("date_a"), props.get("date_b")))
                items.append({"idx": i, "area_km2": float(props["area_km2"]), "bbox": list(rio_bounds(feats[i]["geometry"])),
                              "driver": explanation.get("driver") or "uncertain", "story": st})
            out = synthesize(items, min_area_km2=SYNTH_MIN_AREA_KM2)
            with rasterio.open(next(iter(stack.values()))) as r:
                out["resolution_m"] = round(abs(r.transform.a) * decimation(r.height, r.width), 1)
            out["n_regions_total"] = len(feats)
            syntheses[aoi] = out
            return out

    @app.get("/api/nisar/{aoi}/availability")
    def availability(aoi: str):
        try:
            return provider.availability(aoi)
        except UnknownAoi:
            raise HTTPException(404, f"unknown AOI {aoi!r}")

    @app.get("/api/nisar/{aoi}/summary")
    def summary(aoi: str):
        try:
            return provider.summary(aoi)
        except UnknownAoi:
            raise HTTPException(404, f"unknown AOI {aoi!r}")
        except UnavailableProduct as e:
            raise HTTPException(404, str(e))

    @app.get("/api/nisar/{aoi}/events")
    def events(aoi: str):
        try:
            return provider.events(aoi)
        except UnknownAoi:
            raise HTTPException(404, f"unknown AOI {aoi!r}")
        except UnavailableProduct as e:
            raise HTTPException(404, str(e))

    @app.get("/api/nisar/{aoi}/events.geojson")
    def events_download(aoi: str):
        try:
            data = provider.events(aoi)
        except UnknownAoi:
            raise HTTPException(404, f"unknown AOI {aoi!r}")
        except UnavailableProduct as e:
            raise HTTPException(404, str(e))
        # Inject top-level provenance foreign members (§4.4)
        try:
            meta = provider.dataset()
            data = dict(data)
            data["echo:mode"] = meta.get("mode")
            data["echo:dataset_version"] = meta.get("dataset_version")
        except Exception:
            pass
        return Response(
            json.dumps(data),
            media_type="application/geo+json",
            headers={"Content-Disposition": f'attachment; filename="{aoi}_events.geojson"'}
        )

    @app.get("/api/nisar/{aoi}/tiles/{layer}/{date}/{z}/{x}/{y}.png")
    def tiles(aoi: str, layer: str, date: str, z: int, x: int, y: int, codes: Optional[str] = None):
        only_codes = None
        if codes is not None:
            try:
                only_codes = {int(c) for c in codes.split(",") if c != ""}
            except ValueError:
                raise HTTPException(422, "codes must be comma-separated integers")
        if layer not in LAYERS:
            raise HTTPException(404, f"unknown layer {layer!r}; known: {sorted(LAYERS)}")
        if not (6 <= z <= 16):
            raise HTTPException(404, "zoom out of range")
        max_tile = 1 << z
        if not (0 <= x < max_tile and 0 <= y < max_tile):
            raise HTTPException(422, "tile coordinates out of bounds")

        try:
            asset = provider.raster(aoi, layer, date)
        except UnknownAoi:
            raise HTTPException(404, f"unknown AOI {aoi!r}")
        except UnavailableProduct as e:
            raise HTTPException(404, str(e))

        try:
            with Reader(str(asset.path)) as r:
                # Use nearest-neighbor for categorical layers to avoid interpolating
                # discrete class codes; use bilinear for continuous gray (dB) layers.
                resampling = "nearest" if asset.kind == "categorical" else "bilinear"
                img = r.tile(x, y, z, indexes=asset.band, resampling_method=resampling)
        except TileOutsideBounds:
            return Response(status_code=204)
        except Exception:
            log.exception("tile rendering failed for %s/%s/%s/%s/%s/%s", aoi, layer, date, z, x, y)
            raise HTTPException(500, "tile rendering error")

        data_slice = img.data[0] if img.data.ndim == 3 else img.data
        kind_type = np.float32 if asset.kind == "gray" else np.uint8
        value_range = tuple(gray_ranges(aoi)[layer]) if asset.kind == "gray" else None
        rgb, alpha = style_render(layer, data_slice.astype(kind_type), mask=img.mask, value_range=value_range,
                                  only_codes=only_codes if asset.kind == "categorical" else None)
        png = rt_render(rgb, alpha, img_format="PNG")
        return Response(png, media_type="image/png")

    @app.get("/api/nisar/{aoi}/series")
    def series(aoi: str, lon: float, lat: float):
        if not (math.isfinite(lon) and math.isfinite(lat)):
            raise HTTPException(422, "coordinates must be finite numbers")
        try:
            return provider.series(aoi, lon, lat)
        except UnknownAoi:
            raise HTTPException(404, f"unknown AOI {aoi!r}")
        except PointOutsideCoverage:
            raise HTTPException(404, "point outside AOI")
        except UnavailableProduct as e:
            raise HTTPException(404, str(e))

    @app.get("/api/nisar/{aoi}/series.csv")
    def series_csv(aoi: str, lon: float, lat: float):
        s = series(aoi, lon, lat)
        lines = ["date,hh_db,hv_db"] + [
            f"{d},{h if h is not None else ''},{v if v is not None else ''}"
            for d, h, v in zip(s["dates"], s["hh"], s["hv"])
        ]
        try:
            mode = provider.dataset().get("mode", "real")
        except Exception:
            mode = "real"
        prefix = f"{aoi}_demo" if mode == "demo" else aoi
        return Response(
            "\n".join(lines),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{prefix}_{lon}_{lat}.csv"'}
        )

    # ---- 3D terrain (precomputed offline by orion/nisar/terrain.py; serving only copies bytes) ----
    data_dir = getattr(getattr(provider, "bundle", None), "root", None) or getattr(provider, "root", None)

    def terrain_dir(aoi: str) -> Path:
        names = {a.get("name") for a in provider.aois()}
        if aoi not in names or data_dir is None:
            raise HTTPException(404, f"unknown AOI {aoi!r}")
        return Path(data_dir) / aoi

    @app.get("/api/nisar/{aoi}/terrain")
    def terrain(aoi: str):
        meta = terrain_meta(terrain_dir(aoi))
        if meta is None:
            raise HTTPException(404, f"no 3D terrain built for {aoi!r}")
        out = dict(meta)
        out["tiles_url"] = f"/api/nisar/{aoi}/terrain/{meta['version']}/{{z}}/{{x}}/{{y}}.png"
        return out

    @app.get("/api/nisar/{aoi}/terrain/point")
    def terrain_point(aoi: str, lon: float, lat: float):
        if not (math.isfinite(lon) and math.isfinite(lat)):
            raise HTTPException(422, "coordinates must be finite numbers")
        d = terrain_dir(aoi)
        meta = terrain_meta(d)
        if meta is None:
            raise HTTPException(404, f"no 3D terrain built for {aoi!r}")
        elev = terrain_elevation(d, lon, lat)
        if elev is None:
            raise HTTPException(404, "point outside terrain coverage")
        return {"lon": lon, "lat": lat, "elevation_m": elev, "source": meta["source"],
                "surface_epoch": meta["surface_epoch"], "accuracy": meta["accuracy"]}

    @app.get("/api/nisar/{aoi}/terrain/{version}/{z}/{x}/{y}.png")
    def terrain_tile(aoi: str, version: str, z: int, x: int, y: int):
        d = terrain_dir(aoi)
        meta = terrain_meta(d)
        if meta is None or version != meta["version"]:
            raise HTTPException(404, "unknown terrain version")
        path = d / "terrain" / "tiles" / str(z) / str(x) / f"{y}.png"
        if not path.is_file():
            # outside coverage: MapLibre treats a missing DEM tile as "no terrain here"
            raise HTTPException(404, "no terrain tile")
        return Response(path.read_bytes(), media_type="image/png",
                        headers={"Cache-Control": "public, max-age=31536000, immutable"})

    # ---- 3D water surfaces (precomputed offline by orion/nisar/water3d.py) ----
    @app.get("/api/nisar/{aoi}/water3d")
    def water3d(aoi: str):
        idx = water3d_index(terrain_dir(aoi))
        if idx is None:
            raise HTTPException(404, f"no 3D water built for {aoi!r}")
        out = dict(idx)
        out["bin_url"] = f"/api/nisar/{aoi}/water3d/{idx['version']}/{{date}}.bin"
        return out

    @app.get("/api/nisar/{aoi}/water3d/{version}/{date}.bin")
    def water3d_bin(aoi: str, version: str, date: str):
        d = terrain_dir(aoi)
        idx = water3d_index(d)
        if idx is None or version != idx["version"] or date not in idx["dates"]:
            raise HTTPException(404, "unknown 3D water version or date")
        path = d / "products" / "water3d" / idx["dates"][date]["file"]
        headers = {"Cache-Control": "public, max-age=31536000, immutable"}
        if idx.get("encoding") == "gzip":
            headers["Content-Encoding"] = "gzip"  # stored pre-compressed; the browser inflates it transparently
        return Response(path.read_bytes(), media_type="application/octet-stream", headers=headers)

    # ---- 3D vegetation (tree blocks from measured canopy height; precomputed by orion/nisar/vegetation.py) ----
    @app.get("/api/nisar/{aoi}/vegetation")
    def vegetation(aoi: str):
        idx = veg_index(terrain_dir(aoi))
        if idx is None:
            raise HTTPException(404, f"no 3D vegetation built for {aoi!r}")
        out = dict(idx)
        out["bin_url"] = f"/api/nisar/{aoi}/vegetation/{idx['version']}.bin"
        return out

    @app.get("/api/nisar/{aoi}/vegetation/{version}.bin")
    def vegetation_bin(aoi: str, version: str):
        d = terrain_dir(aoi)
        idx = veg_index(d)
        if idx is None or version != idx["version"]:
            raise HTTPException(404, "unknown vegetation version")
        return Response((d / "products" / "veg3d" / idx["file"]).read_bytes(), media_type="application/octet-stream",
                        headers={"Cache-Control": "public, max-age=31536000, immutable", "Content-Encoding": "gzip"})

    # ---- Different frequency, same ground (scripts/nisar_cband_compare.py: NISAR L-band vs Sentinel-1 C-band) ----
    @app.get("/api/nisar/{aoi}/cband")
    def cband(aoi: str):
        path = terrain_dir(aoi) / "products" / "cband_compare.json"
        return json.loads(path.read_text()) if path.exists() else None  # null, not 404: absence is normal

    # ---- Whole-fire comparison (scripts/nisar_fire_compare.py): NISAR burn mask vs Sentinel-2 dNBR ----
    FIRE_IMAGES = ("s2_before", "s2_after", "agreement")

    @app.get("/api/nisar/{aoi}/fire-compare")
    def fire_compare(aoi: str):
        path = terrain_dir(aoi) / "products" / "fire_compare.json"
        return json.loads(path.read_text()) if path.exists() else None  # null, not 404: absence is normal

    @app.get("/api/nisar/{aoi}/optical-water")
    def optical_water(aoi: str):
        """Monthly Sentinel-2 open-water area (scripts/nisar_optical_water.py), for areas where radar can't count water."""
        path = terrain_dir(aoi) / "products" / "optical_water.json"
        return json.loads(path.read_text()) if path.exists() else None  # null, not 404: absence is normal

    @app.get("/api/nisar/{aoi}/fire-compare/{image}.png")
    def fire_compare_image(aoi: str, image: str):
        path = terrain_dir(aoi) / "products" / "fire_compare" / f"{image}.png"
        if image not in FIRE_IMAGES or not path.exists():
            raise HTTPException(404, "unknown fire comparison image")
        return Response(path.read_bytes(), media_type="image/png", headers={"Cache-Control": "public, max-age=3600"})

    # ---- Check point images (scripts/nisar_build_checkpoints.py): Sentinel-2 and NISAR crops of each box ----
    CP_IMAGES = ("s2_before", "s2_after", "radar_before", "radar_after")

    @app.get("/api/nisar/{aoi}/checkpoints/{cp_id}/{image}.png")
    def checkpoint_image(aoi: str, cp_id: str, image: str):
        d = terrain_dir(aoi)
        ids = {c.get("id") for c in aoi_checkpoints(aoi, d.parent)}
        if cp_id not in ids or image not in CP_IMAGES:
            raise HTTPException(404, "unknown check point image")
        path = d / "products" / "checkpoints" / f"{cp_id}_{image}.png"
        if not path.exists():
            raise HTTPException(404, "image not built")
        return Response(path.read_bytes(), media_type="image/png", headers={"Cache-Control": "public, max-age=3600"})

    if web_dir is not None and Path(web_dir).is_dir():
        app.mount("/", StaticFiles(directory=str(web_dir), html=True), name="web")

    return app
