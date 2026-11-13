# Dancing with the SARs — Parallel Execution Plan (lanes, agents, models)

> **For agentic workers:** read `AGENTS.md` (repo root) first, then only your lane below and the phase-plan tasks it
> lists. This file decides **who** does **which task**, **when**, in **which worktree**, on **which model**. The phase
> plans (00–05) decide **what** each task builds.

**Goal:** Run the 5 phase plans with 4 coding lanes in parallel plus one integrator, so the stable app on Nepal exists
by H12 and new features land by H30, without merge conflicts.

**Setup:** one build machine (38 GB free, 30 GB RAM, 22 cores). Orchestrator = Claude Opus in the main checkout.
Workers = pi (GPT Plus) agents in herdr terminals and Claude subagents (Sonnet / Haiku), each in its own git worktree
and branch. Any lane can be handed to a human teammate (Gemini, Codex, …) instead — the rules are the same.

> Event rule: nothing here runs before **H0 (Sat Nov 14)**.

---

## 1. Lanes and file ownership (only the owner edits a file)

| Lane | Branch / worktree | Agent (default) | Owns (create/modify) |
|---|---|---|---|
| **E — Integrator** | `main` in `NASAHackathon/` | **Claude Opus** (orchestrator) | `orion/nisar/config.py` (after Wave 0: only E edits it), merges, wiring other lanes' functions into `build.py` / `pack.py` / `cli.py` / `api.py` when the owner is busy, real-data runs (`nisar run`), final review |
| **A — Pipeline core** | `lane-a` in `../nasa-lane-a` | **Claude subagents** (Sonnet implements, Haiku reviews) driven by E with `superpowers:subagent-driven-development` | `orion/nisar/{reader,stack,registry,budget,fetch,cli,stackio,build,pack}.py`, `orion/db.py`, `orion/__main__.py`, `tests/nisar/helpers.py`, their tests |
| **B — App** | `lane-b` in `../nasa-lane-b` | **pi (GPT Plus)** terminal `pi-app`, thinking `high` | `orion/nisar/{style,story,api}.py`, `web/index.html`, `web/common.js`, `web/nisar.js`, `web/chart.js`, `web/style.css`, `Dockerfile.nisar`, `requirements-deploy.txt`, `.dockerignore`, their tests |
| **C — Science modules** | `lane-c` in `../nasa-lane-c` | **pi (GPT Plus)** terminal `pi-science`, thinking `high` | `orion/nisar/{water,change,moves,explain,validate,findings,bands}.py`, their tests |
| **D — Context & extras** | `lane-d` in `../nasa-lane-d` | **pi (GPT Plus)** terminal `pi-context`, thinking `medium` (Haiku subagent for 4.5) | `orion/nisar/context.py`, `web/sonify.js`, `web/sonify.test.mjs`, their tests |

Shared-file rule: if you need a change in a file you don't own, write the request in your lane's `NOTES.md`
(`docs/lanes/<lane>.md`, see §6) and E applies it at the next merge. Never edit another lane's file.

---

## 2. Task → lane → model

Model guide: **Opus** = subtle math/integration; **Sonnet** = normal TDD task; **Haiku** = mechanical, well-specified,
small; **GPT (pi)** = normal TDD task in its own lane. Priorities: P0 stable app, P1 headline features, P2 nice, P3 stretch.

| Task | What | Lane | Model | Priority | Blocked by |
|---|---|---|---|---|---|
| 1.1 | Scaffold + **all** constants (§3) + conftest + `.gitignore` | E | Opus | P0 | — (first thing at H0) |
| 1.2 | GCOV reader (window maths) | A | **Opus** | P0 | 1.1 |
| 1.3 | AOI grid + COG writer | A | Sonnet | P0 | 1.2 |
| 1.4 | Registry (`nisar_scenes`) | A | Sonnet | P0 | 1.3 |
| 1.4a | Disk budget | A | Haiku | P0 | 1.1 |
| 1.5 | ASF search + fetch + fallback | A | Sonnet | P0 | 1.4, 1.4a |
| 1.6 | GUNW coherence | A | Sonnet | P2 | 1.3 |
| 1.7 | Context layers (WorldCover, S2, DSWx, population, Reality Check, RTC-S1 stretch) | D | GPT | P0 | 1.3 merged (needs `Grid`) — pure parts (`worldcover_tiles`, `persons_per_pixel`, `nearest_optical`, `first_clear_optical`) can start after 1.1 |
| 1.8 | CLI (`nisar fetch/ingest/context/du`) | A | Sonnet | P0 | 1.5 (+ D's 1.7 functions for `context`) |
| 2.1 | Stack loading + pixel series | A | Sonnet | P0 | 1.4 |
| 2.2 | Water, flooded veg, people exposed | C | GPT | P0 | 1.1 |
| 2.3 | dB change + season stats | C | GPT | P0 | 1.1 |
| 2.4 | Change events (polygons) | C | GPT | P0 | 1.3 merged (`Grid`) |
| 2.5 | Block-wise build | A | **Opus** | P0 | 2.1 + C's 2.2/2.3/2.4 merged |
| 2.6 | Pack + prune | A | Sonnet | P0 | 2.5 |
| 3.1 | Layer styles + legends | B | GPT | P0 | 1.1 |
| 3.2 | NISAR API (whitelist, downloads, reality) | B | GPT | P0 | 2.6 merged (pack format) |
| 3.3 | Dance tab (ORION look) | B | GPT | P0 | 3.1; mock `summary.json` until 2.6 |
| 3.4 | Story schema + skeleton | B | Haiku | P0 | 1.1 |
| 3.5 | Story view | B | GPT | P0 | 3.2, 3.4 |
| 4.1 | Canopy Peeler data: `bands.py` (C) + build/pack wiring (E) | C + E | GPT / Opus | P1 | research gate: S-band pairs exist |
| 4.2 | Dance Card (`moves.py`) | C | GPT | P1 | 1.1 |
| 4.3 | Driver explainer (`explain.py`) | C | GPT | P1 | 1.1 (thresholds final after H3 gate) |
| 4.2/4.3 wiring | moves/explain into build, pack, series API | E | Opus | P1 | 4.2/4.3 + 2.6 + 3.2 merged |
| 4.4 | UI for moves, Canopy Peeler, explanations | B | GPT | P1 | 4.2/4.3 wiring, 4.1 |
| 4.5 | Play Earth's Melody (`sonify.js`) | D | **Haiku** | P1 | — |
| 4.6 | C → S → L ladder | C (pure) + B (UI) | GPT | P3 | gate + 1.7 RTC-S1 |
| 5.1 | Validation vs DSWx-S1 | C | GPT | P1 | 1.1 (real run needs 2.5) |
| 5.2 | Findings sentences | C | Haiku | P1 | 1.1 |
| 5.3 | Deploy image + HF Space | B | GPT | P0 | 3.2 + one real pack (first deploy H18) |
| 5.4 | Docs, credits, submission, security checklist | humans (P6/P5) + Haiku drafts | Haiku | P0 | content from all lanes |

---

## 3. Wave 0 (H0 → ~H0:45): unblock everyone — Lane E only

Phase 1 Task 1 as written, **plus** these constants in `orion/nisar/config.py` so no lane ever needs to edit it
(values from Phases 1–5; *[R]* = updated by E after the H3 gate):
`WATER_THR_BOUNDS=(-26.0,-15.0)`, `WATER_THR_DEFAULT=-20.0`, `MIN_WATER_SAMPLE=500`, `FV_RISE_DB=3.0`*[R]*,
`FV_CLASSES=(10,20,30,40,90,95)`, `CHANGE_DB=3.0`*[R]*, `MIN_OBS=3`, `MIN_EVENT_PX=25`, `COH_LOW=0.3`*[R]*,
`BLOCK_PX=2048`, `WINDOW_TIMEOUT_S=300`, `MAX_LS_GAP_DAYS=1`, `MIN_OBS_MOVE=6`, `STEADY_AMP_DB=2.0`*[R]*,
`STEP_DB=3.0`*[R]*, `STEP_NOISE_RATIO=2.0`, `MIN_SEG=3`, `CYCLE_DB=3.0`*[R]*, `PULSE_DB=4.0`*[R]*,
`LS_DIFF_DB=3.0`*[R]*, `DSWX_WATER=(1,)`, `DSWX_NODATA=(250,251,252,253,254,255)`,
`POP_SOURCE="GHSL GHS-POP R2023A, epoch 2025, 100 m (CC BY 4.0)"`, plus everything Phase 1 Task 1 lists.
Also create empty `docs/lanes/{a,b,c,d}.md` and commit to `main`. Then create the worktrees (§5).

While E does Wave 0, lane B may start the static UI skeleton (`web/common.js`, two-tab `web/index.html`) and lane D
may start 4.5 (`sonify.js`) — neither depends on Python.

---

## 4. Waves and merge windows

```
        Lane A (Claude subagents)    Lane B (pi-app)          Lane C (pi-science)      Lane D (pi-context)
W0 H0   ─ E: 1.1 + all constants → main; worktrees created ─  web skeleton             4.5 sonify (Haiku)
W1 H1   1.2 reader (Opus)            3.1 styles               2.2 water                1.7 pure parts
        1.4a budget (Haiku)          3.4 story (Haiku)        2.3 change
        1.3 grid/COG                                          4.2 moves
M1 H4   ═══ merge window 1: A(1.2,1.3,1.4a) B(3.1,3.4,skeleton) C(2.2,2.3) D(4.5) → main; all lanes rebase ═══
W2 H4   1.4 registry → 1.5 fetch     3.3 Dance tab on mock    2.4 events (needs Grid)  1.7 network parts
        ▶ E starts REAL fetch nepal_gandak as soon as 1.5 merges (~H5–H6)
        2.1 stackio                                           4.3 explain
M2 H8   ═══ merge window 2: A(1.4,1.5,2.1) C(2.4,4.3,4.2) D(1.7) → main ═══
W3 H8   1.8 CLI, 2.5 build (Opus)    (3.3 polish)             5.2 findings (Haiku)     1.7 reality/population
        2.6 pack + prune                                      5.1 validate
        ▶ E: `nisar run nepal_gandak` → first real pack (~H10)
        3.2 API on real pack (B)
M3 H12  ═══ merge window 3 → ★ STABLE APP ON NEPAL (full suite green, E demos it) ═══
W4 H12  1.6 coherence (P2)           3.5 story view           4.1 bands (if S-band)    4.6 C-band (stretch)
        E: wire moves/explain/bands; `nisar run` tonle_sap → nepal_rasuwa → central_valley → kuttanad
        B: 4.4 UI (Canopy Peeler, moves, explanations), 5.3 deploy at H18
M4 H18, M5 H24, M6 H30 — merge windows; H30 last feature merge
H34     FEATURE FREEZE — only fixes; E final review; humans finish 5.4 and submit by 21:00
```

Merge procedure (E, at each window): in `main`, for each lane branch that is green:
`git merge --no-ff lane-x` → `uv run pytest tests/nisar -m "not slow" -q` (and `node --test web/`) → if red, revert
that merge and tell the lane. Then every lane runs `git rebase main` before continuing.

---

## 5. How to start the lanes (commands for E / the human driver)

```bash
# after Wave 0 is committed on main
cd /home/ash/Projects/NASAHackathon
for l in a b c d; do git worktree add ../nasa-lane-$l -b lane-$l; done
for l in a b c d; do (cd ../nasa-lane-$l && uv sync --quiet); done      # each worktree gets its own .venv

# pi lanes in visible herdr terminals (GPT Plus)
H=~/.local/bin/herdr-core
$H run --bg --name pi-app     --cwd ../nasa-lane-b pi --thinking high
$H run --bg --name pi-science --cwd ../nasa-lane-c pi --thinking high
$H run --bg --name pi-context --cwd ../nasa-lane-d pi --thinking medium
$H send pi-app     "$(cat docs/lanes/prompt-b.txt)"     # prompts: §7
$H wait pi-app --timeout 590; $H read pi-app | tail -40   # check progress
```

Lane A runs inside the orchestrator session: E dispatches one Claude subagent per task with the Agent tool
(`model: "sonnet"` or `"haiku"` per §2, `isolation` = the `../nasa-lane-a` worktree), then a Haiku reviewer per task,
following `superpowers:subagent-driven-development`. Opus does 1.2 and 2.5 itself.

Data note: only E (main checkout) fetches NASA data, into `data/nisar/` (git-ignored, one copy, 20 GB budget). Lanes
test on synthetic fixtures; to see real data, a lane sets `NISAR_DATA=/home/ash/Projects/NASAHackathon/data/nisar`
**read-only** (never run `fetch`, `build`, `pack` or `prune` from a lane).

---

## 6. Lane notes (`docs/lanes/<lane>.md`)

Each lane keeps a short log in its own file (owned by that lane): tasks done (commit hash), tasks in progress,
**requests** for files it doesn't own (exact change wanted), interface questions, AI-usage rows for the private log.
E reads all four at every merge window and applies requests.

---

## 7. Prompt template for pi lanes (save as `docs/lanes/prompt-<lane>.txt`)

```
You are lane <X> of the "Dancing with the SARs" build. Read AGENTS.md first, then
docs/superpowers/plans/2026-11-13-sars-06-parallel-execution.md §1–§2 (your lane only).
Do these tasks in order, one at a time: <task list from §2, e.g. 3.1, 3.4, 3.3>.
For each task: open its phase plan (docs/superpowers/plans/2026-11-13-sars-0<N>-*.md), follow its Files, Interfaces
and Steps exactly (failing test first, then code, then green), commit with the given message, append a line to
docs/lanes/<x>.md. Edit only files your lane owns. If blocked by another lane, write the request in your notes file and
move to your next unblocked task. Stop and report after each task.
```

Per-lane task lists to paste in: **B:** `web skeleton (Phase 3 Task 3 Files: common.js + two-tab index.html only),
3.1, 3.4, 3.3 (mock summary.json), then wait for E: 3.2, 3.5, 4.4, 5.3`. **C:** `2.2, 2.3, 4.2, 2.4 (after M1), 4.3,
5.2, 5.1, then 4.1 pure functions if E says S-band exists`. **D:** `4.5, 1.7 pure functions + tests, 1.7 network
functions (after M1), 4.6 RTC-S1 only if E says so`.

---

## 8. Model budget and when to escalate

- Haiku: 1.4a, 3.4, 4.5, 5.2, all per-task reviews, 5.4 drafts. If a Haiku task fails its tests twice → re-dispatch on
  Sonnet.
- Sonnet / GPT: everything else in lanes A–D. If a task fails review twice or touches an interface used by another
  lane → E (Opus) takes it.
- Opus (E): 1.1, 1.2, 2.5, all wiring, merges, the H3 threshold update, the H12 and H34 reviews.
- pi thinking: `high` for lanes B and C (UI state and numerics), `medium` for D. Raise to `xhigh` only for a stuck task.

## 9. Failure modes this plan prevents

| Risk | Prevention |
|---|---|
| Two lanes edit the same file | Ownership table §1 + requests via lane notes |
| Interface drift (wrong name/signature) | Phase plans' Interfaces blocks are binding; E checks at each merge |
| Lane blocked waiting | Each lane has unblocked work first (mock data, pure functions) |
| Disk blown by parallel fetches | Only E fetches; lanes use synthetic data or read-only `NISAR_DATA` |
| Broken `main` | Merge only green branches; revert on red |
| Agents run before H0 | Wave 0 starts at H0 |
