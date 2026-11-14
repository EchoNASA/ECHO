---
name: nisar-2d-to-3d
description: Convert a NISAR 2D map area (an AOI in data/nisar) into the accurate 3D view - bare-earth terrain, terrain-screened water, 3D water surfaces (shoreline FwDET, or NASA SWOT measured levels), and measured tree heights - with the accuracy gates that decide what may be drawn. Use when adding 3D to a new AOI, rebuilding one after new NISAR passes, adding SWOT/GEDI data, or changing any of orion/nisar/{terrain,water_screen,water3d,swot,vegetation}.py or the 3D code in web/nisar.js.
---

# NISAR 2D → 3D

The full design, data sources and measured results are in `docs/plans/2026-11-15-nisar-2d-to-3d.md`. Read it
before changing the method. This skill covers the procedure and the rules that keep the 3D view honest.

## The one rule

NISAR is the measurement. Every height comes from a named, published dataset with a stated accuracy. A height is
drawn only when it beats that accuracy, or when an independent source agrees with it. Otherwise the view draws less
and the legend says why. Never fill a gap with a plausible-looking number.

## 0. Is this AOI eligible?

Decide first, and write the decision in the plan doc's place table:
- **Accurate?** The elevation model's error (±2 m relative, ±4 m absolute) must be small next to the signal. In
  mountains it always is. On a floodplain, flood depth is about the same size as the error, so depth needs SWOT.
- **Explanatory?** 3D must show something 2D cannot. Examples: a valley floor versus a slope, radar shadow, a
  flood filling a hollow, a forest edge.
- **Data present?** The NISAR water/change products must exist for the AOI (`orion.nisar.build`).

If the AOI is not eligible, keep it 2D. The 3D button disables itself with a reason when there is no terrain.json.

## 1. Terrain (bare earth)

1. Add the AOI to `TERRAIN_AOIS` in `scripts/nisar_build_terrain.py`:
   - `source: "fabdem"` (always bare earth now, because trees are a separate layer);
   - `max_exaggeration` (3 for mountains, about 25 for plains);
   - `default_exaggeration` (1 = true scale; above 1 only where 1× looks like a flat 2D map).
2. Run: `PYTHONPATH=. uv run python scripts/nisar_build_terrain.py <aoi>`. This reads FABDEM out of the Bristol
   zip over HTTP and fetches ESA WorldCover permanent water and snow.
3. Also keep `context/dem_glo30.tif` (`terrain.fetch_dem(..., source="glo30")`). The radar-shadow slope screen
   uses GLO-30 because NISAR geocodes against that surface (`water_screen.dem_path` prefers it).

## 2. Water mask, screened for radar shadow

`PYTHONPATH=. uv run python -c "from orion.nisar.build import build; build('<aoi>')"`

Dark pixels on slopes over 10° that are not WorldCover permanent water become class 2, "dark on a slope: likely
radar shadow". They are shown on the map but never counted. Check the summary's `dark_on_slope_km2`: if most of
the "water" disappears, it was shadow (Rasuwa: 86 %).

## 3. 3D water surfaces

1. **Optional but decisive on flat ground: NASA SWOT.** Search Earthdata for `SWOT_L2_HR_Raster_100m_D`
   granules within ±3 days of the NISAR passes. Ask the user to download them (Earthdata login) into
   `data/nisar/<aoi>/context/swot/`. The files are read offline, and h5py is imported lazily (the API must not
   import it).
2. Run: `PYTHONPATH=. uv run python -c "from orion.nisar import water3d; water3d.build('data/nisar/<aoi>')"`
3. Read `products/water3d/index.json`:
   - per pass: `new_water_depth.resolved` (FwDET);
   - `swot.new_water_depth` (measured);
   - `swot.fwdet_level_error_m`: the method error, which goes in the plan doc.

## 4. Vegetation

1. Run: `PYTHONPATH=. uv run python scripts/nisar_build_vegetation.py <aoi>`. It reads the Meta/WRI 1 m canopy
   height over the AOI (rows only, about 0.5 GB per tile), takes the canopy top (95th percentile) per 38 m cell,
   cross-checks against UMD GLAD 2019 (GEDI-calibrated) and builds the tree mesh.
2. Heights are drawn only if the two maps agree on the median forest top within 5 m
   (`vegetation.HEIGHT_AGREE_M`). Otherwise the view draws forest extent only and asks for NASA GEDI L2A to
   decide.

## 5. Publish and verify

1. Refresh the bundle: `PYTHONPATH=. uv run python scripts/nisar_make_real_bundle.py --output-root data/nisar`
2. Run the tests: `uv run pytest tests/nisar -q` (all must pass).
3. Check in the browser. Use Playwright through `uv run --with playwright` and Edge with SwiftShader; see the plan
   doc's acceptance list. Confirm that:
   - 3D opens at the AOI's default exaggeration, and the label is right;
   - water sits on the terrain (no floating sheets, nothing buried);
   - legends show sources, dates and errors;
   - the Trees toggle works;
   - there are no console errors except the known 404 for passes without a water product.
4. Write the per-AOI numbers into the plan doc: water screened, SWOT depth stats, FwDET error, canopy agreement.

## Pitfalls already paid for

- **Camera elevation:** the custom-layer matrix lacks the terrain's `-transform.elevation` translation. Use
  `z = h·exag·perMeter + (lift·exag − camElev)·perMeter`, with perMeter taken at the map centre's latitude.
- **easeTo:** call it with `freezeElevation: true`, or the camera stays at elevation 0 inside the mountains.
- **Datums:** GLO-30, FABDEM and SWOT are all EGM2008 orthometric heights, so they can be subtracted directly. A
  source on the WGS84 ellipsoid (raw GEDI elevations) must be converted first.
- **Surface vs bare earth:** trees on GLO-30 are counted twice. `vegetation.build_mesh` refuses a non-bare terrain.
- **Like-for-like heights:** compare canopy *top* (p95, or RH95/RH98) with lidar products. A mean over tree pixels
  reads metres lower.
- **Time gaps:** a flood moves metres in days. SWOT is used only within 3 days and labelled "N days later". On a
  falling flood the depth is a lower bound.
- **Mesh codes:** depth −1 (not measured) and −2 (not resolvable) must never be averaged with real depths at shared
  corners (`water3d.mesh`).
- **Payload:** meshes are gzipped and served with `Content-Encoding: gzip` and versioned immutable URLs; keep
  roughly 250 k cells per mesh at most.
- **Heavy imports:** `orion.nisar.api` must not import h5py or other heavy modules (contract test).
- **Data stays out of git:** everything under `data/` is gitignored. Credentials (`.netrc`) never enter the repo.
