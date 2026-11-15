# ECHO · Dancing with the SARs (NASA Space Apps 2026)

An open-source, interactive app that uses **NISAR** L-band radar (NASA–ISRO) to show how Earth's surface changes
over a season, in seven real places on five continents, through cloud, smoke and night:

| # | Place | What changed | NISAR passes |
|---|---|---|---|
| 1 | Gandak / Narayani river, Nepal–India | Monsoon flood, flooded vegetation, crop cycles | 11 (6 analysed) |
| 2 | Rasuwa, Nepal | Rock-ice avalanche / debris, radar shadow in a Himalayan valley | 10 |
| 3 | Crosswhite Fire, Oregon, USA | Forest canopy loss after a wildfire (HV drop) | 10 (9 analysed) |
| 4 | Hayli Gubbi, Ethiopia | Surface change across the Nov 2025 eruption | 4 |
| 5 | Khumbu Glacier, Nepal | Seasonal snow and ice change below Everest | 4 |
| 6 | Lake Poopó, Bolivia | A shallow Altiplano lake shrinking through 2026 (open water lost) | 25 |
| 7 | Southern Vatnajökull, Iceland | The melt season on Iceland's largest ice cap (wet-snow layer) | 28 |

Challenge: [Dancing with the SARs](https://www.spaceappschallenge.org/2026/challenges/dancing-with-the-sars/).

## What's in the app

- **Dance tab**: a map that plays every pass in order (HH, HV, water mask, flooded vegetation, possible burn scar,
  wet snow (melt), change, per-pixel "Dance Card" moves), a side-by-side compare of two dates, change regions with a proposed driver
  and its evidence, a click-anywhere brightness time series (CSV download), and a **3D terrain view** for all seven
  places (bare-earth FABDEM), with 3D water surfaces and measured tree heights in Gandak, Rasuwa and Crosswhite.
- **Story tab**: how radar sees change (six physical rules, each linked to a layer); one chapter per place, with a
  real before/after swipe, the season's numbers, proposed natural and human drivers, the full-season synthesis, and
  what radar *cannot* tell us there; check points in every place where NISAR's change is compared with real Sentinel-2
  images and measurements (and, for the wildfire, the whole burn); then cross-place sections on natural vs human drivers, limits, what NISAR makes
  possible next, and every data source.

Every sentence on the Story tab is tagged **Measured** (computed from NISAR), **Reported** (linked source) or
**Hypothesis** (our reading, could be wrong). Driver labels come from deterministic physics rules
(`orion/nisar/explain.py`), never from a language model; anything the rules can't decide stays "uncertain".

## Run it

```bash
uv sync                                    # Python 3.12
ECHO_BUNDLE_ROOT=data/nisar ECHO_DATA_MODE=real ECHO_REAL_SOURCE=local ECHO_WEB_DIR=web \
  uv run uvicorn orion.nisar.serve:app --host 127.0.0.1 --port 8020
# open http://127.0.0.1:8020/
```

`data/` is not in git. To rebuild it you need a free [Earthdata Login](https://urs.earthdata.nasa.gov/) in
`~/.netrc` (never commit it), then for each place:

```bash
export PYTHONPATH=.
uv run python scripts/nisar_fetch_all.py                     # NISAR L2 GCOV from ASF DAAC -> data/nisar/<aoi>/stack
uv run python -c "from orion.nisar.context import fetch_worldcover; fetch_worldcover('<aoi>')"
uv run python scripts/nisar_build_terrain.py <aoi>           # FABDEM + WorldCover water/snow for the shadow screen
uv run python -c "from orion.nisar.build import build; build('<aoi>')"   # water, change, drivers, burn, moves
uv run python -c "from orion.nisar import water3d; water3d.build('data/nisar/<aoi>')"
uv run python scripts/nisar_build_vegetation.py <aoi>        # canopy height, cross-checked against UMD GLAD
uv run python scripts/nisar_make_real_bundle.py --output-root data/nisar
uv run python scripts/nisar_build_checkpoints.py <aoi>       # check points: NISAR vs Sentinel-2 (no login)
```

Tests: `uv run pytest tests/nisar -m "not slow" -q` and `node --test web/`.

## Deploy (about 3.2 GB of data, 0.8 GB image)

```bash
PYTHONPATH=. uv run python scripts/nisar_slim_deploy.py data/nisar data/deploy/nisar   # 10.5 GB -> 3.2 GB
docker build -f Dockerfile.real -t echo-real .
docker run -d -p 7860:7860 -v "$PWD/data/deploy/nisar:/opt/echo/data/nisar:ro" echo-real
```

Production (`Dockerfile.nisar.prod`, published by `.github/workflows/nisar-production.yml`) downloads the same bundle
from a private Cloudflare R2 bucket at startup (`R2_ENDPOINT_URL`, `R2_BUCKET`, `R2_ACCESS_KEY_ID`,
`R2_SECRET_ACCESS_KEY`) and verifies every checksum before serving. Upload only the files registered in
`data/deploy/nisar/bundle.json` (plus `bundle.json` itself). Real mode without R2 refuses to start unless
`ECHO_REAL_SOURCE=local` is set explicitly (local runs and `Dockerfile.real`).

The slim copy stores the radar stacks at 20 m (the app's display resolution) and compresses every layer; all
findings, check points and comparisons were computed at full resolution beforehand and are unchanged. Any host
with ~4 GB free disk and 2 GB RAM works (no GPU, no outbound network). To move it, copy `data/deploy/nisar`
(e.g. `rsync -a data/deploy/nisar server:echo-data/`) and point the `-v` mount at it.

## Where things are

| Path | What |
|---|---|
| `orion/nisar/` | Pipeline (reader, stack, water, change, explain, moves, build, findings, terrain, water3d, vegetation) and the FastAPI app (`api.py`) |
| `orion/nisar/config.py` | Study areas, analysis cohorts, thresholds (single source of truth) |
| `web/` | The app: `nisar.js` (Dance + Story), `story_content.js` (Story copy; numbers are never hard-coded there), `common.js` |
| `scripts/` | Fetch, terrain, vegetation and bundle builders |
| `docs/challenge.md` | Challenge text and requirements R1–R15 |
| `docs/plans/` | 3D terrain design and measured results |

## Data (all free and open)

NISAR L2 GCOV (NASA–ISRO, via ASF DAAC) is the measurement. Context only: ESA WorldCover 2021, FABDEM (Univ. of
Bristol), Copernicus DEM GLO-30, Copernicus Sentinel-2 L2A (independent optical check: `scripts/nisar_build_checkpoints.py`
for every place's check points, `scripts/nisar_fire_compare.py` for the whole fire), NASA OPERA RTC-S1 (Sentinel-1 C-band, for the wildfire's L-vs-C comparison:
`scripts/nisar_cband_compare.py`), Meta/WRI canopy height, UMD GLAD forest height 2019. Place names © OpenStreetMap
contributors.

## Credits

Builds on ORION (an earlier team project: generic helpers and UI look). Code and documents were written with AI
assistance (Claude Code, pi/GPT) and reviewed by the team; usage is logged for the submission's AI disclosure.
