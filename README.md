# Dancing with the SARs — NASA Space Apps 2026

An open-source, interactive app that uses **NISAR** radar data (NASA–ISRO) to show how Earth's surface "dances":
flood pulses, debris from a Himalayan ice-rock collapse, flooded forests, and crop cycles — with the physics behind
each change and an honest "what radar can't tell us" for each place.

Challenge: [Dancing with the SARs](https://www.spaceappschallenge.org/2026/challenges/dancing-with-the-sars/)
(NASA Space Apps Challenge, Nov 14–15 2026). Project name to be decided by the team at kickoff.

## Status

Planning complete; implementation starts at the hackathon (H0, Sat Nov 14 2026). Nothing in `orion/nisar/` exists yet.

## Where things are

| Path | What |
|---|---|
| `plan.md` | One-page project overview: objectives → features, study areas, team, timeline |
| `docs/challenge.md` | Challenge text and requirements R1–R15 |
| `docs/superpowers/plans/` | Build plan: roadmap + 5 phase plans (test-first tasks) |
| `docs/superpowers/research/` | Research plan for the 4-person research team (H0–H3 gate) |
| `docs/research/decisions.md` | Gate decisions and thresholds (filled at the event) |
| `docs/aoi_event_coverage_2026-11-13.md`, `docs/nisar_coverage_2026-11-13.md`, `docs/aoi_previews/` | Study-area data checks |
| `docs/spaceapps_rules_2026.md` | Event rules relevant to us |
| `docs/DEPLOYMENT_STUDY.md`, `docs/research/student_mode_novelty_study.md` | Supporting studies |
| `orion/` | Reused ORION helpers: config, SQLite DB, hash-chained ledger, SAR/tiling utilities, change-mask components, Sentinel-2 search |
| `web/` | ORION's UI look (styles, vendored MapLibre) — the Dance and Story tabs are built on it |

## Setup

```bash
uv sync                      # Python 3.12, see pyproject.toml
uv run python -m orion -h    # CLI host; `orion nisar …` commands are added during the event
```

NISAR data needs a free [Earthdata Login](https://urs.earthdata.nasa.gov/) in `~/.netrc` (never commit it).

## Credits

Builds on ORION (earlier team project; only its generic helpers and UI look are reused). Data: NASA/JPL & ISRO NISAR
(ASF DAAC, ISRO Bhoonidhi), OPERA, ESA WorldCover, Copernicus Sentinel-2, GHSL. Planning documents were drafted with AI
assistance (Claude, GPT); usage is logged privately for the submission's SI field.
