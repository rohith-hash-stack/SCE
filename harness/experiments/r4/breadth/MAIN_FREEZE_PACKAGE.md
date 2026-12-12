# The breadth study's main-study freeze package (prepared 2026-11-30; FROZEN 2026-11-30)

**Status: FROZEN (2026-11-30)** on the user's approvals (the freeze and its four resolutions; the Python pin, Option 1;
and the authorization to complete the preparation and record the freeze once every validation passed). The frozen
text is `AMENDMENTS.md`, the breadth study's section; the final hashes and the validation are in section 6 below.
**The main cell (`kaggle/r4_breadth_main_cell.py`) is NOT pinned, and no main-study run has been launched**: each
needs the user's separate approval. Sections 1–5 are the package as prepared for the decision, kept as they were
(their "to be", "proposal" and "not started" describe that moment). Machine-readable companion:
`MAIN_FREEZE_PACKAGE.json` (the design values, the 32 answer keys' sha256, the shards, the Python pin, the cells'
hashes).

## 1. The design to be frozen (as documented and decided)

| Item | Value | Decided | Where |
|---|---|---|---|
| Tasks | 32 held out: rename_hidden 8, signature 8, move 8, delete 8; 14 repositories; none run by any model; no overlap with the pilot's development tasks | design 2026-11-28; admitted | `TASKS.md`, `DESIGN.md` 5 |
| Task file | `tasks.json`, `tasks_sha256` `ccd9641d46a05977c5997c41deb2faeb098680d319c780589ab8c9b45d9e4b93` (over the task list); file sha256 `14e02934…5afca8be`; last changed in `0bc6c7e6` | 2026-11-28 | `TASKS.md` |
| Task selection | the design's rule, with departures 1–6 | departures 5–6: 2026-11-29; **1–4: 2026-11-30** | `TASKS.md` 3, `AMENDMENT_DRAFT.md` 1 |
| Arms | BASELINE_LSP; PRISM_GW_C with `--gateway-families` | design | `DESIGN.md` 4 |
| Model and runtime | devstral-small-2 `24b-instruct-2512-q4_K_M`, its three pinned layer digests; Ollama 0.34.0; 2 × T4; temperature 0.2 | design (as Phase 3b) | `DESIGN.md` 3, `PILOT.md` 7 |
| Flags, both arms | `--ledger --phase1 --raw-tools --feedback --guards --edit-fix --gateway-families --record-final` (`--gateway-families` acts in PRISM_GW_C only) | design; final-state recording 2026-11-29 | `DESIGN.md` 3, `FINAL_STATE.md` |
| Limits, both arms | turn cap 60; budget 1,000,000 tokens | 2026-11-29 | `DESIGN.md` 3 |
| Seeds | **3: 401, 402, 403** | **2026-11-30** (the pre-registered rule's result) | `AMENDMENT_DRAFT.md` 4, `DESIGN.md` 8 |
| Runs | 32 × 2 × 3 = **192**; **8 shards of 24** (4 tasks × 2 arms × 3 seeds); arm order alternating within each task-and-seed block, each arm first in half the blocks | design | `DESIGN.md` 6 |
| Primary outcome | `score.resolved`, each planned run counted once at its last permitted attempt; `error` or missing = not resolved | 2026-11-29 (Option A; counting rule) | `DESIGN.md` 7–8, `AMENDMENT_DRAFT.md` 1b, 3; `counting.py` |
| Secondary outcome | `resolved_and_completed` (resolved and a `done` the runner accepted), with each arm's run endings; never in the primary | 2026-11-29 | same |
| Analysis | per-task d_t; mean over 32 tasks with a 95% percentile bootstrap CI (10,000 resamples); mixed-effects logistic regression beside it; identical transcripts counted once | design | `DESIGN.md` 8 |
| Decision rule | **GO:** mean d ≥ +0.10 and the 95% CI's lower bound > 0. **NO-GO:** the CI's upper bound < +0.10. **Inconclusive:** anything else | 2026-11-29 | `DESIGN.md` 8, `AMENDMENT_DRAFT.md` 1 |
| Pilot ceiling effect | a pilot limitation; the 32 held-out tasks kept unchanged | **2026-11-30** | `AMENDMENT_DRAFT.md` 4 |
| Repository test breakage | a separate, descriptive quality finding per arm; not an outcome | 2026-11-30 | `QUALITY.md` 3, `AMENDMENT_DRAFT.md` 1b (6) |
| Quality evaluation | frozen: commit `e5d7c021`, tree `25c461f2…`; separate, CPU-only, after each shard, never feeding back into runs, scores or classifications | 2026-11-30 | `QUALITY_FREEZE.md`, `.json`; `kaggle/r4_quality_eval_cell.py` |

## 2. Verification (2026-11-30)

| # | Check | Result |
|---|---|---|
| 1 | The manifest's sha256 recomputed from `tasks.json`'s task list | **equal** to the recorded `ccd9641d…`; `TASKS.md` records the same |
| 2 | Task definitions and answer keys unchanged | `tasks.json` and `gold/` last changed in `0bc6c7e6` (tasks v3, departure 5); nothing since. 32 answer keys, one per task, no extras. **24 of 32** match the manifest's own `gold_patch_sha`; **the 8 delete tasks have no `gold_patch_sha` in the manifest** (discrepancy 4), so theirs are checked by git history only; all 32 sha256 are listed in the JSON companion |
| 3 | Task-selection decisions recorded | departures 1–6 accepted (`TASKS.md` 3; `AMENDMENT_DRAFT.md` 1). Checked against the manifest: no signature or move task in the six Phase 2 repositories (departure 1); at most 2 tasks per repository per family; the derived and delete ids are `bd-signature-NN`, `bd-move-NN`, `bd-delete-NN` (departure 4; the renames keep Phase 3's ids `p3-hidden-NN`, as the design's source); every prompt states 60 turns |
| 4 | Arms, model, flags, seeds, turn cap and run count across the documents | consistent in `DESIGN.md` 3, 4, 6, 8, `PILOT.md` 2, 7, `AMENDMENT_DRAFT.md` 1, 4 and the pinned pilot cell (whose flags, model, limits and arms the main study keeps; its seed 400 and 12 runs are the pilot's own). `DESIGN.md`'s cost line updated with the pilot's measured 6.1 minutes a run |
| 5 | The quality evaluator frozen | `HEAD:harness/experiments/r4/quality` = `25c461f23c386ffe14f9a15c238ed2b9de70bbaf`, the frozen tree; no change to it or to `harness/experiments/r3` since `e5d7c021` |
| 6 | The quality workflow separate | a separate cell, Accelerator None; it reads the pushed results read-only and writes only `reports/r4/<STAGE>_quality/`; the scorer, `counting.py` and the reports never read its output; validated on Kaggle (`a9055d34`: `freeze_check` `match`, `inputs_unchanged`) |
| 7 | Evidence references | the pilot: `reports/r4/breadth_pilot/` (12 runs, code `562e977b`), `reports/r4/breadth_pilot_report.json`; the quality evaluation: local validation `c03b698d`, Kaggle `a9055d34`. Re-counting the pilot gives the report's 5/6 and 6/6 (primary), 4/6 and 5/6 (secondary) |
| 8 | Run-time code since the pilot's pinned commit `562e977b` | `src/` unchanged; under `harness/`, only documentation and the new quality package changed: the agent, runner, tools, scorer and counting the pilot ran are the ones the main study would run |

## 3. Discrepancies and open items for the user (none resolved silently)

1. **The task file has no shards.** `tasks.json` has no `design`, `arms`, `seeds`, `expected_runs` or `shards` (the
   pilot's file has them). The main cell needs them. Adding them changes the task *file*, not the task list or its
   `tasks_sha256`; it is a freeze step (section 5).
2. **The assignment of tasks to shards is not yet a written rule.** `DESIGN.md` section 6 fixes each shard as
   4 tasks × 2 arms × 3 seeds and the arm-order rule, but not which 4 tasks. **For the user's decision** (a proposal,
   not applied): shard k (1–8) takes the k-th task of each family in manifest order (one rename, one signature, one
   move, one delete), so every shard spans all four families; within a shard, 12 task-and-seed blocks, each running
   both arms, the arms' order alternating so that each arm runs first in 6 of the 12.
3. **The 32 tasks' admission dry runs predate later harness changes.** The 160 of 160 (`admission/dry_runs.json`)
   ran on 2026-11-28 (`dc00a214`); the final-state recording, environment record, attempts and resume rules and the
   counting module came after (`853e4af3`, `0fbed655`, `31206352`). The pilot's 30 dry runs were repeated on the newer
   code and gave identical score files, but the 32 held-out tasks were not. **Recommended before pinning** (CPU only,
   no model): re-run the same 160 dry runs on the code to be pinned and require identical outcomes.
4. **The 8 delete tasks have no `gold_patch_sha` in the manifest.** Their answer keys are unchanged in git since
   `0bc6c7e6`; the package records their sha256 (JSON companion). Recommended: record all 32 answer keys' sha256 in
   the frozen amendment rather than change the manifest.
5. **`DESIGN.md` section 5's selection rule** ("grep's precision lowest first … across a family") is the design's
   wording; what was done differs by departures 2–3, which are recorded and accepted. Not changed in `DESIGN.md`
   section 5; the departures are cited there by `TASKS.md` section 3.
6. **Not a discrepancy, for awareness:** the 0.806 power is about one simulation standard error (0.0063) above 0.80;
   the rule is applied as pre-registered (decision 9).

### 3a. The task environments' Python (user's Option 1, 2026-11-30; implemented; frozen with the rest, section 6)

`r3/pybuild.py` asks uv for `-p 3.12`, which took the system 3.12.3 on Kaggle and here, or a uv-managed 3.12 when
one was present; `bd-signature-01`'s answer key failed on 3.12.3 (`test_body_part_reader_payload_write`, a
`unittest.mock` difference) and resolved on 3.12.13. The main study now pins exactly uv-managed CPython 3.12.13 (uv
0.13.10), fail-closed, for every run in both arms, by `r4/pyruntime.py` (uv's discovery restricted through the runs'
environment; `pybuild.py` and every other quality-freeze dependency unchanged). The main cell checks the runtime
before any run and each run's environment record after every block (`final_state.py` now records
`python_base_executable`). Validation: the 160 admission dry runs re-run under the pin all pass with the same
outcome and turns as `admission/dry_runs.json`, every run on the pinned interpreter
(`admission/dry_runs_pinned_python.json`). Open: whether the quality cell's A2 re-builds use the same pin.

## 4. What the freeze would fix (once approved)

The amendment (`AMENDMENT_DRAFT.md`, sections 1–4, with sections 1 and 2 of this package) copied into `AMENDMENTS.md`
as the breadth study's section; the task file with its shards and its file sha256; the 32 answer keys' sha256; the
code commit and its `src` and `harness` trees; the main cell's configuration sha256; the quality evaluator's freeze
record (already frozen) referenced.

## 5. The steps after the user approves the freeze (not started)

Each step below is a proposal; steps 1–5 need the freeze approval, step 6 the pin approval, step 7 the run approval.

1. **Decide items 2 and 3 above** (the shard assignment rule; whether to re-run the 160 admission dry runs).
2. **Write the shards into the task file** by a script committed with it (as `pilot_tasks.py` did): `design`
   `breadth_main`, `arms`, `seeds` [401, 402, 403], `expected_runs` 192, `shards` "1"–"8" of 24 runs each; check that
   the task list's sha256 is still `ccd9641d…`, and record the file's new sha256.
3. **If approved, re-run the 160 admission dry runs** on the code to be pinned; require the same outcomes.
4. **Write the frozen amendment** into `AMENDMENTS.md`, with the task file's sha256, the 32 answer keys' sha256 and
   the code commit and trees.
5. **Build the main cell** from the pinned pilot cell (`kaggle/r4_breadth_pilot_cell.py`) with only the main study's
   values changed: `SHARD_ID` 1–8 (one session each), `N_SHARDS` 8, `RUNS_PER_SHARD` 24, the stage and results folder
   (e.g. `reports/r4/breadth_shard<k>`), the task file and its sha256; validate that it parses and that its own task
   checks pass for every shard; present it for review.
6. **Pin the cell** (the commit, trees, task sha256), with the user's approval.
7. **The user runs the 8 shards** on Kaggle (GPU T4 × 2). After each shard's results and health check are pushed,
   the user may run the separate quality cell with `STAGE` = that shard's results folder, `TASKS` =
   `harness/experiments/r4/breadth/tasks.json`, `GOLD` = `harness/experiments/r4/breadth/gold`, `SHARD` = the shard's
   key; its results are not read until the primary analysis is complete.
8. **The frozen analysis** (`DESIGN.md` 8), the report, the quality evaluation reported per arm and dimension beside
   it, never in it.

## 6. The freeze, recorded (2026-11-30)

The frozen text is `AMENDMENTS.md`, the breadth study's section (sections 1–14). Validation before it was recorded:

| Check | Result |
|---|---|
| Admission dry runs, under the Python pin | 160 of 160 `ok`; none missing, extra or duplicated; outcome, `ok` and turns identical to 28 November for all 160; every run on the pinned interpreter, both arms (`admission/dry_runs_pinned_python.json`) |
| `bd-signature-01` | its answer key resolves in both arms (14 and 11 turns), as on 28 November |
| Quality evaluator freeze | sources, harness dependencies (`r3/pybuild.py`, `runner.py`, `shared_tools.py`, `jsbuild.py`), lock and rules equal to `QUALITY_FREEZE.json`; tree `25c461f2…`; its 20 unit tests pass |
| Quality cell under the pin | `freeze_check` `match`; 12 of 12 pilot runs, 96 of 96 checks; the same 111 findings; `coverage.json` equal; runtime gate passes pinned, stops with a 3.12.3 beside it (`quality_pinned_python_validation.json`, `quality_cell_check.py`) |
| Eight shards and the main cell (`main_preflight.py`, `main_preflight_report.json`) | 32 tasks, 4 families of 8; 32 answer keys equal; 192 runs, 24 per shard, every task × seed × arm once; shard k the k-th task of each family; 12 blocks per shard, arms alternating (48 first each); the cell's own shard code gives the plan for every SHARD_ID; model, flags, turn cap 60, budget 1,000,000, seeds, Python 3.12.13 and uv 0.13.10 as frozen; the runtime check before any run; the per-run check after every block and on restored runs, passing the 160 admission records and stopping on a 3.12.3 or a missing record; every pre-run stop pushes a `STOPPED` note; a cut-off shard resumes with no run started twice |

**Final hashes:** in `AMENDMENTS.md` section 14 and `MAIN_FREEZE_PACKAGE.json` (`tasks_sha256`, `tasks_file_sha256`,
`answer_keys`, `answer_keys_tree`, `shards`, `python_runtime`, `main_cell`, `quality_cell`, `code_trees_at_freeze`).
**Not done, by the approval's boundary:** pinning the main cell, and launching any of the 192 runs.
