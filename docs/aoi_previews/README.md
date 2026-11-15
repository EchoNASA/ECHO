# Study-area preview checks (2026-11-13)

Visual evidence used to choose the study areas. Each montage crops NISAR's own public GCOV **browse images**
(`*_LATLON.png`, no login needed) to the study area for several dates. These are preview images with their own colour
stretch — a visual check only, not calibrated measurements (the research gate confirms with real dB values).

| File | Place / track | Result |
|---|---|---|
| `tonle_083A.jpg` | Tonle Sap, 083A | Lake swells; flooded-forest ring turns bright — **pass** |
| `gandak_149D.jpg`, `gandak_diff.jpg` | Gandak/Narayani, 149D | Wide dark floodplain on Sep 28, back by Oct 10/22 — **pass** (Sep 16 has stripe artifacts) |
| `nepal_098A.jpg` | Rasuwa / Bhote Koshi, 098A | Valley floor brightens after Aug 26 — **pass** (steep terrain) |
| `budhi_098A.jpg` | Budhi Gandaki, 098A | No visible change at this scale — dropped |
| `cv_034A.jpg` | Central Valley, 034A | Field-by-field changes — **pass** |
| `kuttanad_077D.jpg`, `kole_077D.jpg` | Kuttanad, Kole wetlands (Kerala), 077D | Polder-by-polder changes — **pass** (Aug peak in outage) |
| `assam_040A.jpg`, `assam_jul_diff.jpg`, `assam_control_diff.jpg` | Upper Assam, 040A | Jul 10 → Jul 22 darkening vs noisy control — fallback |
| `texas_134A.jpg`, `giant_005A.jpg`, `biggrass_042D.jpg` | Texas flood, WA/OR fires | Not distinguishable from controls — dropped |

`pi_kerala.md`: full NISAR inventory for 11 Kerala sites.

Reproduce: query ASF (`https://api.daac.asf.alaska.edu/services/search/param?dataset=NISAR&processingLevel=GCOV&intersectsWith=POINT(lon%20lat)&output=geojson`)
into a GeoJSON file, then
`uv run --with requests --with pillow python crop.py <geojson> <pathNumber> <lon0,lat0,lon1,lat1> <date,date,...> out.png`
(and `diff.py <geojson> <pathNumber> <bbox> <before> <after> out.png` for a darkening map). Footprint bounds are
approximate (taken from the granule polygon).

Note (2026-11-14): the images above were made with an older crop.py/diff.py that stretched the footprint's bounding
box over the whole PNG; the footprint actually matches the PNG's valid (non-transparent) area, so those crops are
mis-placed by roughly 15 km. The scripts now map the 4 footprint corners onto the valid-area corners; the images
have not been regenerated yet.
