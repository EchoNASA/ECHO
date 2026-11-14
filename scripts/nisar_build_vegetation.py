# Generated with AI assistance (Claude) — pending human review
"""Build the 3D vegetation layer for AOIs with bare-earth terrain (offline; ~2-10 min per AOI, mostly download).

  1. Meta/WRI 1 m canopy height over the AOI -> 38 m cells (tree cover, canopy top height)   context/canopy_meta.tif
  2. Cross-check against UMD GLAD 2019 forest height (independent, NASA GEDI-calibrated)      context/canopy_meta.json
  3. Tree-block mesh on the bare-earth terrain; heights only if step 2 agrees                 products/veg3d/

  PYTHONPATH=. uv run python scripts/nisar_build_vegetation.py nepal_gandak nepal_rasuwa
  PYTHONPATH=. uv run python scripts/nisar_make_real_bundle.py --output-root data/nisar

Needs the AOI's terrain built from FABDEM first (scripts/nisar_build_terrain.py): stacking trees on a surface model
(GLO-30) would count the canopy twice.
"""
import json
import sys
import time

from orion.nisar import vegetation as veg
from orion.nisar.config import AOIS, data_root


def main(names, refetch=False):
    for name in names:
        aoi_dir, bbox = data_root() / name, AOIS[name]["bbox"]
        t0 = time.time()
        if refetch or not veg.canopy_path(aoi_dir).exists():
            info = veg.fetch_canopy(aoi_dir, bbox, log=lambda m: None)
            print(f"{name}: canopy {info['shape']} cells of {info['cell_m']:.1f} m from {info['tiles']} in {time.time() - t0:.0f}s")
        cross = veg.cross_check(aoi_dir, bbox)
        veg.write_meta(aoi_dir, {"cross_check": cross})
        print(f"{name}: cross-check vs GLAD {json.dumps(cross)}")
        idx = veg.build_mesh(aoi_dir)
        print(f"{name}: mesh v{idx['version']} {idx['vertices']} vertices, {idx['cell_m']} m cells, "
              f"{idx['drawn_km2']} km² of trees, heights shown: {idx['heights_shown']} ({idx['heights_reason']})")


if __name__ == "__main__":
    args = sys.argv[1:]
    main([a for a in args if not a.startswith("--")] or ["nepal_gandak", "nepal_rasuwa"], refetch="--refetch" in args)
