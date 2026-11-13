# Handoff — lane E (orchestrator), 2026-11-13 ~20:10

Claude is about to run out of context/tokens. This is a **deliberate break point**: code is being
pushed to GitHub now so work can continue from a different laptop. Read this fully before
touching anything.

## Machine-local state that does NOT travel with git
- `data/nisar/` (downloaded/built NISAR products) is gitignored on purpose (AGENTS.md rule 6: no
  data writes from lanes, never commit `data/`). **It will not be on the other laptop.** You must
  either re-run the download there, or manually copy `data/nisar/nepal_gandak/` over by some
  other means (scp/drive) if you want to skip re-downloading ~54 GB.
- `.netrc` (Earthdata Login credentials) is also gitignored and will not transfer. The other
  laptop needs its own `.netrc` with EDL credentials before any download will work.
- The download script has been copied from the session-local scratchpad into the repo at
  `scripts/nisar_fetch_all.py` (paths made relative to the repo root, scratch dir moved to
  `data/_scratch/`, which is gitignored like the rest of `data/`) so it travels with git. The
  original scratch copy at
  `/tmp/claude-1000/-home-ash-Projects-NASAHackathon/95d02656-efbf-44f2-8d34-9e6aec736257/pilot_scratch/fetch_all.py`
  is still what's actually running right now on THIS machine (PID ~557252/557258 at last check —
  verify with `ps aux | grep fetch_all`); it is safe to just let it keep running there, or kill it
  and use `scripts/nisar_fetch_all.py` instead (same logic, resumable either way since it skips
  any date whose stack COG already exists in `data/nisar/<aoi>/stack/`). On the OTHER laptop, run
  `uv run python3 scripts/nisar_fetch_all.py` after creating `.netrc` there.

## Status update: the build rerun HUNG and was killed
The `build('nepal_gandak')` rerun (meant to verify the `change.py` perf fix on real data) was
still at 99.8% CPU after **21 minutes** on only 3 real dates (08-23, 09-28, 10-10) — far beyond
the 1.0s synthetic benchmark for the same pixel count. It was killed (SIGKILL, exit 137) to reach
this break point rather than left running. **This is a real unresolved issue**, not a benign
slow-down:
- `data/nisar/nepal_gandak/products/` already has `change.tif` and 3 `water_*.tif` files written
  (from the fast part of `build()`), so the hang is confirmed to be in the code *after* the
  per-date water loop and the change-event loop — i.e. somewhere in the Dance Card step
  (`orion/nisar/moves.py::classify()`, called from `build.py`'s `if len(dates) >= 2:` block).
  `moves.tif` was NOT written, confirming `classify()` never returned.
- Suspects to check first on the next laptop: `np.nanpercentile`/`np.nanmedian` calls in
  `moves.py` over the full (T,H,W) cube can be surprisingly slow for large H×W even with small T
  — profile `_best_split`, the cycle-detection loop, and the `amp = np.maximum(p(hh,95)-p(hh,5), ...)`
  line specifically with `time.time()` prints bracketing each, on the real 3-date cube, before
  assuming it's the same class of bug as the already-fixed `events()` issue.
- Do not re-run this inline/blocking next time — wrap it with a timeout or run it with periodic
  progress prints so a hang is visible immediately instead of discovered 20 minutes later.

## Hard constraint — do not violate
**Do NOT start the `nepal_rasuwa` download (~199 GB).** User explicitly said: "Only do the 54gb
Nepal Gundwak one and continue everything else continue. Don't do the 200 gb one now." Only
`nepal_gandak` (~54 GB) may download. If `fetch_all.py`'s `__main__` ever gets edited back to loop
over both AOIs, revert it to `for name in ("nepal_gandak",):` only.

## What's running right now
1. **Background download** (started as PID 557252, may have changed — check with
   `ps aux | grep fetch_all`): script at
   `/tmp/claude-1000/-home-ash-Projects-NASAHackathon/95d02656-efbf-44f2-8d34-9e6aec736257/pilot_scratch/fetch_all.py`,
   log at `.../pilot_scratch/fetch_all.log` in the same dir. As of last check it had completed
   4 of 11 gandak dates (2026-09-28, 2026-08-23, 2026-10-10, 2026-06-24, 2026-07-06) and was
   downloading 2026-07-18. **Let it keep running** — it's resumable and skips completed dates, so
   it's safe to leave alone or restart. Do not touch `nepal_rasuwa`.
2. **Build rerun**: `uv run python3 -c "from orion.nisar.build import build; r = build('nepal_gandak'); ..."`
   was launched in background (task id `b32baylox` in Claude's harness — not restartable by pi,
   just check `/tmp/claude-1000/-home-ash-Projects-NASAHackathon/cbe30bca-2d23-45ab-b3de-e84faf29b003/tasks/b32baylox.output`).
   It only printed a benign `RuntimeWarning: All-NaN slice encountered` (expected for pixels with
   no valid water-season data across all dates — not a bug) and has NOT yet printed a result. It
   may still be running (real multi-million-pixel array work on more dates than before) or it may
   be stuck. **If you have your own shell**, just rerun it yourself once download coverage is
   good enough:
   ```bash
   cd /home/ash/Projects/NASAHackathon
   uv run python3 -c "
   import time
   from orion.nisar.build import build
   t0 = time.time()
   r = build('nepal_gandak')
   print('took', round(time.time()-t0,1), 's')
   print('out_dir', r.out_dir)
   print('reason', r.reason)
   if r.summary:
       print('dates', r.summary['dates'])
       print('water_km2', r.summary['water_km2'])
       print('n_events', r.summary['n_events'])
       print('moves_pct', r.summary['moves_pct'])
   "
   ```
   If it hangs for more than ~2 minutes on the real 11-date stack, that's a new perf issue worth
   profiling (the known O(n_components × H × W) bug in `orion/nisar/change.py::events()` was
   already fixed this session — see git-less diff in that file, verified via
   `tests/nisar/test_change.py` + a synthetic benchmark: 17.3M px / ~2000 components in 1.0s).
3. **Stale server**: a uvicorn process (PID 480830, started 18:48) is still bound to port 8000
   serving an OLD `orion/nisar/api.py`. Claude Code's permission system explicitly blocked
   `pkill -f uvicorn` ("[Interfere With Workloads]") — don't fight that; either ask the user to
   kill it, or just start a fresh verification server on a different port, e.g.:
   ```bash
   uv run uvicorn orion.nisar.api:create_app --factory --port 8010
   ```
   (adjust factory args / data_root per `orion/nisar/api.py`'s actual signature — read it first.)

## Known real gap (not yet fixed)
`orion/nisar/build.py` loads `context/worldcover.tif` if present but currently passes
`worldcover=None` into every `Evidence(...)` object before calling `explain()`. This means the
land-cover-dependent explainer rules (flooded vegetation, biomass loss, crop growth, harvest) can
never fire on real output yet, even once a worldcover layer exists. No `context/worldcover.tif`
has been fetched for `nepal_gandak` yet either, so `reason_parts` will always include "no
WorldCover layer: ...". Fixing this means: for each event's centroid pixel (or polygon mean),
look up the worldcover value per-event and set `Evidence.worldcover=` that value, inside the loop
in `build.py` where `Evidence(...)` is currently constructed with `worldcover=None`.

## Everything else that's done and verified this session
- `orion/nisar/change.py` — events() perf-fixed (vectorized ndimage.mean + single-pass shapes()).
- `orion/nisar/moves.py` — Dance Card classifier, 6/6 tests pass.
- `orion/nisar/explain.py` — driver explainer, 9/9 tests pass (two rule-conflict bugs fixed).
- `orion/nisar/build.py` — generalized multi-date/multi-AOI orchestrator.
- `orion/nisar/style.py`, `orion/nisar/api.py`, `orion/nisar/findings.py` — all tested, all pass.
- Full frontend (`web/index.html`, `web/common.js`, `web/nisar.js`, `web/chart.js`, `web/style.css`,
  `web/nisar-ui.test.cjs`) built by pi earlier — see `docs/lanes/B.md` for pi's own notes on what
  it built and verified (node tests pass, no innerHTML, two tabs only).
- Manifests for both Nepal AOIs exist at `orion/nisar/manifests/nepal_gandak.json` /
  `nepal_rasuwa.json` (rasuwa manifest exists but must stay unused for downloading).

## Next steps in order
1. Let gandak download finish (check log tail for "nepal_gandak complete").
2. Re-run `build('nepal_gandak')` to completion, confirm `summary.json` / `events.geojson` /
   `moves.tif` look sane (non-empty dates, water_km2 per date, moves_pct sums ~100%).
3. Start a fresh server on an unused port (not 8000) and manually check the real UI against real
   tiles/series/events for `nepal_gandak`.
4. Optionally: fix the `worldcover=None` gap in `build.py` if time allows (needs a real
   `context/worldcover.tif` fetched for nepal_gandak first — check if `orion/nisar/context.py`
   already has a fetcher for this).
5. Do NOT start `nepal_rasuwa` download without a fresh, explicit instruction from the user.
6. Report back to the user when gandak-scoped work is verified end-to-end: files changed,
   commands run, output locations/disk usage, tests run, what's real-data-verified vs not.
