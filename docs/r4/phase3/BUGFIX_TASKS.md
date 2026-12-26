# The bug-fix task file for T vs R (`tasks_bugfix_v1.json`)

Built and checked locally. No model, Kaggle or GPU hours were used. The frozen R4 records are untouched.

## Summary

| Check | Result |
|---|---|
| Tasks built | **27 of 27** gradable bug-fix instances (`suites.jsonl`), from 12 repositories |
| The developer's fix scores resolved (`runner.score`) | **27 / 27** |
| The unchanged start scores resolved | **0 / 27** |
| The done gate accepts the fix / accepts the unchanged start | **27 / 27** / **0 / 27** |
| Fail-to-pass tests | 178 in all, median 3 per task. 12 flaky tests dropped (one marshmallow task) |
| Leakage: the prompt, the start `run_tests` answer, both T packets and the packet corpus contain no line the fix added and no commit-message line; the fix is not in the start's git history | **27 / 27 clean** |
| Overlap with the 31 traceback tasks of `ARM_T.md` | **27 of 27** (every gradable bug-fix task had a traceback) |
| The start `run_tests` answer shows a traceback / T's failure packet carries slice definitions | 25 / 27 and 20 / 27 |
| Peak RSS of the arm's index build (lean, 16 MB budget) | median 216 MB, **max 1,144 MB** (fastmcp) |
| Visible tests at the start, one `run_tests` | median 2.3 s, 26 of 27 under 30 s; **one outlier: aiohttp `34cd9bed`, 483 s** |
| Files | `harness/experiments/r4/bugfix/tasks_bugfix_v1.json` (sha256 `823d88d8…`), `provenance.json`; `reports/task_general/phase3/bugfix_gate.jsonl`, `bugfix_summary.json` |

## 1. The format

Built by `harness/experiments/r4/bugfix_tasks.py` in the harness's own task format (family `bugfix`).

- **Start state:**
  - The parent commit, with the commit's **test-file** changes applied (`start_patch`).
  - The failing tests are therefore in the working tree. They are the visible tests (`visible_tests` = `tests_run`).
- **Scoring** (as the feature family):
  - There is no hidden patch.
  - `restore_scored_tests` puts the test files back to their start version before scoring, so editing a test
    cannot pass it.
  - Fail-to-pass and pass-to-pass come from the R3/R4 gate (`r3/gate.py` `gate_one`): each test file runs 3 times
    at the start and 3 times with the commit's files, and flaky tests are dropped.
  - `runner.score` must call the developer's patch resolved and the unchanged start unresolved.
- **Harness changes.** `bugfix` joins `feature` in three places, so its test files are restored at scoring and in
  the done gate, and the progress ledger states its goal the same way:
  - `runner.score`;
  - `done_gate.check`;
  - `progress_ledger`.

  No `tasks_v4` task has either family, so comparison 1 is unaffected.
- **Prompt: a fixed template.**
  - It names the failing test ids (up to 12) and asks for a source fix that keeps the other tests in those files
    passing.
  - It carries no commit message, PR text, diff or hint at the fix.
  - The commit subject is kept out of the task file, in `provenance.json`.

## 2. Leakage check

The check runs on each task's start state, through arm T's own code path. It builds:

- a working index;
- the tool layer;
- `ToolLayer.task_packet()`;
- the start `run_tests` answer (`SharedTools._run_tests`, what the agent sees);
- `ToolLayer.failure_packet(answer)`.

**What is checked.** None of these may contain the things below. Neither may the packet corpus (the non-test files a
packet can show).

- **A line the fix added.** A `+` line of the source diff, at least 20 characters, not a comment, and present nowhere
  in the parent's Python files. Lines the commit's own test changes add are excluded: they are part of the visible
  failing test, such as the import of a not-yet-existing helper in litestar `081f2cf9`.
- **A line of the commit message**, at least 20 characters, or its subject.

The fix commit must also not be an ancestor of the start state.

**Results:**

- **All 27 tasks are clean.**
- **Where the fix-line check is vacuous.** For 2 tasks (arrow `016fb9eb`, pendulum `754ed58a`) every line the fix
  added is short or already exists elsewhere in the parent. There the fix-line check has nothing to look for; the
  message check still runs.
- **One flag that was not a leak.** The first pass flagged litestar `081f2cf9`. Its new test imports
  `build_exclude_bypass`, the helper the fix adds, so that import line is in the visible test file, in the
  `run_tests` traceback, and in the fix. It is the failing test itself, not a leak. The rule above now excludes the
  start state's own test lines, and the recorded checks were re-filtered with it (`bugfix_tasks.refilter`).

**What T sees, by construction:**

- the task packet queries with the prompt's words (test ids only);
- the failure packet queries with the prompt plus the `run_tests` answer;
- both rank the start state's own non-test files;
- no git data enters either.

## 3. Costs for the Kaggle plan

| Task | Index peak RSS | Index build | One `run_tests` at the start |
|---|---|---|---|
| fastmcp (3 tasks) | 1,142–1,144 MB | 59–65 s | 4–8 s |
| sqlglot (2) | 643 MB | 141–142 s | 1–5 s |
| litestar (2), aiohttp (3), instructor (3) | 394–474 MB | 12–18 s | 1–28 s, and aiohttp `34cd9bed` 483 s |
| the other 14 | 133–216 MB | 2–7 s | ≤ 6 s |

**Memory.** Nothing comes near Kaggle's host RAM. The index stays under 1.2 GB on every task, and the confirmation
study ran repositories this size on the same machines.

**One costly task: aiohttp `34cd9bed`.** Its bug is a hang: the failing tests block until pytest's per-file timeout.

- Every `run_tests` on it costs about 8 minutes until the agent fixes the bug, in both arms.
- **Excluded (2026-12-20)** from the primary set on pre-registered cost grounds, before any model run. This leaves
  **26 tasks** in v1.
- The task stays in `tasks_bugfix_v1.json`, unchanged for provenance (sha256 `823d88d8…`).
- The exclusion and its reason are recorded in `harness/experiments/r4/bugfix/exclusions_v1.json`.
- v2 applies the same cost rule as a fixed cutoff for every task: the first `run_tests` at the start must finish in
  60 s or less (`BUGFIX_TASKS_V2.md`).
- v2 is built: 81 tasks (cap of 7 per repo; 127 accepted), containing all 26 non-excluded v1 tasks unchanged.
