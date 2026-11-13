# Rules for every coding agent (Claude, pi/GPT, Gemini, Codex, humans)

Project: NISAR "Dancing with the SARs" app built inside ORION (`orion/nisar/`). Overview: `plan.md`.
Who does what: `docs/superpowers/plans/2026-11-13-sars-06-parallel-execution.md`. What to build: phase plans 00–05 in
the same folder.

1. **Stay in your lane.** Edit only files your lane owns (table in plan 06 §1). Need something elsewhere? Write the
   exact request in `docs/lanes/<lane>.md` and continue with your next unblocked task.
2. **Follow the task exactly.** Use the file paths, function names, signatures and constants from the task's
   *Interfaces* block verbatim — other lanes depend on them. Constants come from `orion/nisar/config.py`; never
   hard-code or add constants (ask lane E).
3. **Test first.** Write the task's failing test, run it (see it fail), implement, run
   `uv run pytest tests/nisar -m "not slow" -q` (and `node --test web/` for JS) until green.
4. **One commit per task**, message from the plan (prefix `nisar:`). Don't push; lane E merges.
5. **No network in code paths you add**, except `orion/nisar/fetch.py` and `orion/nisar/context.py`. Tests never touch
   the network (`tests/conftest.py` blocks sockets).
6. **No data writes from lanes.** Only lane E runs `nisar fetch/build/pack/prune`. Never commit `data/`, `*.h5`,
   `.netrc`, tokens or signed URLs.
7. **Light imports.** `orion/nisar/*` must not import torch, faiss, sklearn or open_clip; import h5py, asf_search and
   earthaccess inside the functions that need them.
8. **UI safety.** No `innerHTML` for data-derived text (use `h()` / `textContent`); API routes look up keys in an index,
   never join user input into paths.
9. **Honesty in output.** Estimates are labelled "estimate"; uncertain explanations say "uncertain"; the C-band step
   says "different satellite"; dates are real acquisition dates.
10. **AI disclosure.** New files you generate start with
    `# Generated with AI assistance (<tool>) — reviewed by <lane/person>` (or `//` in JS). Add a usage row to your
    lane notes; lane E copies it into the private `docs/research/ai_usage_log.md`.
11. **Stop and report** after each task: what you did, test result, commit hash, anything blocked.
