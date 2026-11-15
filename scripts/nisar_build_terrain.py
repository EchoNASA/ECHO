# Generated with AI assistance (Claude) — pending human review
"""Build the terrain context for selected AOIs (offline step; ~5 min per AOI on a laptop, mostly download):
  1. Copernicus DEM GLO-30 crop + Terrarium tile pyramid for the 3D view          (orion/nisar/terrain.py)
  2. ESA WorldCover 2021 permanent-water mask for the water-mask terrain screen    (orion/nisar/water_screen.py)
Afterwards re-run the AOI build (writes the slope-screened water masks), build the 3D water meshes, and refresh
the bundle manifest (checksums change):

  PYTHONPATH=. uv run python scripts/nisar_build_terrain.py nepal_rasuwa
  PYTHONPATH=. uv run python -c "from orion.nisar.build import build; build('nepal_rasuwa')"
  PYTHONPATH=. uv run python -c "from orion.nisar import water3d; water3d.build('data/nisar/nepal_rasuwa')"
  PYTHONPATH=. uv run python scripts/nisar_make_real_bundle.py --output-root data/nisar

Only AOIs where 3D is both accurate and explanatory should be built — see docs/plans/2026-11-14-3d-terrain.md.
"""
import sys
import time

from orion.nisar.config import AOIS, data_root
from orion.nisar.terrain import build, padded
from orion.nisar.water_screen import fetch_permanent_water, permanent_water_path

# Approved in the 3D plan §3. Rasuwa: mountains, GLO-30 surface model is right (and is what NISAR geocodes with).
# Gandak: flat floodplain where trees and villages would bias the ground high and the flood depth low, so the
# bare-earth FABDEM is used. The plain drops only ~1 m per km, so at true scale it is indistinguishable from a 2D
# map: it opens at 10× (labelled), and goes up to 25× so 1-3 m levees, old channels and hollows can be seen.
# Both draw bare earth (FABDEM) since vegetation is drawn as its own layer of measured tree heights: on a surface
# model (GLO-30) the canopy is already in the ground, so trees would be counted twice. Rasuwa keeps GLO-30 in
# context/ for the radar-shadow slope screen (the surface NISAR geocodes against).
TERRAIN_AOIS = {
    "nepal_rasuwa": {"source": "fabdem", "max_exaggeration": 3.0},
    "nepal_gandak": {"source": "fabdem", "max_exaggeration": 25.0, "default_exaggeration": 10.0},
    # Ochoco NF (Oregon): real forested hills, not a flat plain, so true scale already reads as relief (like
    # Rasuwa) -- and terrain is explanatory here specifically because it shows the burned forest edge against
    # the ground, not just a flat extent map.
    "crosswhite_fire": {"source": "fabdem", "max_exaggeration": 3.0},
    # Khumbu: ~3 km of relief in the scene; 3D separates the glacier tongue in its valley from the slopes that
    # radar-shadow it. Hayli Gubbi: a low shield in the Afar rift (a few hundred metres of relief over ~40 km),
    # so true scale reads flat; opens at 3× (labelled) to show the edifice and the rift around it.
    "khumbu_glacier": {"source": "fabdem", "max_exaggeration": 3.0},
    "haylibubbi_volcano": {"source": "fabdem", "max_exaggeration": 10.0, "default_exaggeration": 3.0},
    # Vatnajökull: ice cap and outlet glaciers from sea level to ~2,000 m; 3D shows the melt zone climbing the ice.
    # Lake Poopó: a shallow lake on a flat 3,700 m plateau, so it opens exaggerated (labelled) like Gandak.
    "vatnajokull": {"source": "fabdem", "max_exaggeration": 3.0},
    "lake_poopo": {"source": "fabdem", "max_exaggeration": 25.0, "default_exaggeration": 8.0},
}


def main(names):
    for name in names or sorted(TERRAIN_AOIS):
        if name not in TERRAIN_AOIS:
            sys.exit(f"{name}: not approved for 3D (see docs/plans/2026-11-14-3d-terrain.md §3)")
        aoi_dir, bbox = data_root() / name, AOIS[name]["bbox"]
        t0 = time.time()
        meta = build(aoi_dir, bbox, **TERRAIN_AOIS[name])
        print(f"{name}: terrain v{meta['version']} elev {meta['elev_min_m']}–{meta['elev_max_m']} m, "
              f"tiles {meta['tiles']} in {time.time() - t0:.1f}s")
        if not permanent_water_path(aoi_dir).exists():
            t0 = time.time()
            fetch_permanent_water(aoi_dir, padded(bbox))
            print(f"{name}: WorldCover permanent water in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main(sys.argv[1:])
