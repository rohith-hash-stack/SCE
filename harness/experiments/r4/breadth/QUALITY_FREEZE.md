# The quality evaluator's freeze (2026-11-30)

**Approved by the user, 2026-11-30 (decision 2):** "Freeze the quality evaluator implementation and methodology
before any main-study results are unblinded. The freeze applies only to the quality-evaluation system. It does not
authorize freezing the main experiment."

**Scope:** the quality evaluation only. The main experiment (its task file, shards, arms, prompts, model, seeds, turn
cap, outcomes, counting and cell) is **not** frozen by this record; no main-study cell exists or is pinned; no
main-study run has been launched. The pending task-selection departures 1–4 are not affected.

**Machine-readable record:** `QUALITY_FREEZE.json` (read by the evaluator's `--freeze-record` check and by
`kaggle/r4_quality_eval_cell.py`, which refuses to run any other evaluator).

## 1. What is frozen: identity

| Item | Value |
|---|---|
| Source commit | `e5d7c02155aaedb352c7b4f5ddff3dc51910c01d` (branch `feature/option3-contract-axis`) |
| Evaluator tree (`harness/experiments/r4/quality`) | `25c461f23c386ffe14f9a15c238ed2b9de70bbaf` |
| Entry point | `python -B -m harness.experiments.r4.quality.evaluate` (`evaluate.main`) |
| `__init__.py` sha256 | `46b54d73ce378cd61ef5b54ad7eddbccd784ea35c4a0ce4c5d45c0bab97cd6f2` |
| `evaluate.py` sha256 | `0b7afcaf01d97c3cb58525c6f4b1ecebfcbc86fb6d6ffb459e001fbfafd1a1be` |
| `functional.py` sha256 | `a916100aacbce2a97638e4eebc75abdd7c41311de3e87c8608ec1afb89cbbc76` |
| `static.py` sha256 | `4871fe6125e1a9f2b66030e3d4e8eb4912755b781fada4817be4386e93e00bdd` |
| `transcript.py` sha256 | `64afce02dd7bfdc1bd9f82c94a13a0a6921b27243f94d19f27b7657e04d73c15` |
| `requirements.lock` sha256 | `fee820502bc4d8836e0f184b15e587260da401a5976f3d742b5648732e7a4370` |
| Harness modules it runs (`harness/experiments/r3`, tree `42bfebf80be9387ffbb772be3b342d520a436281`) | `runner.py` `1f752c90…6b016`, `shared_tools.py` `7db2a5a5…2cf8`, `pybuild.py` `854883c8…54cc3`, `jsbuild.py` `80e43acc…3a1f` (full hashes in the JSON record) |
| Unit tests | `tests/test_quality_evaluator.py`, 20 tests, all passing at the freeze commit |

## 2. Tools and environment

| Item | Frozen |
|---|---|
| Tools | **ruff 0.8.4**, **bandit 1.8.0**, **radon 6.0.1**; mypy 1.13.0 installed but **off** (`settings.mypy = false`). No other analysis tool, and no model, is used |
| Tool environment | its own virtual environment, Python 3.12, installed with `uv pip install --require-hashes -r harness/experiments/r4/quality/requirements.lock` (15 packages, every one pinned with its sha256; resolved for CPython 3.12 on x86_64 Linux, no package newer than 2026-11-29) |
| Tools invoked as | `<tool python> -m ruff|bandit|radon|mypy` |
| The evaluator's own Python | 3.11 or later, with the repository installed (`pip install -e .`), `uv` and `git` on PATH |
| Test environments (A2) | built per task by the runner's own `make_env` / `PyEnv.setup` (uv, the repository's lock file or its commit date as `--exclude-newer`), as for the runs; each task's package-freeze hash is recorded beside the runs' own |
| Hardware | CPU only; no GPU |
| Settings | `--max-files 12`; tests on; mypy off; test runs per state: START 2, GOLD 1, FINAL 2 |

## 3. The methodology (frozen)

**States** (per task, one temporary worktree of the task's repository):
- START = the parent commit + the run's recorded start patch; its tree must equal the recorded `start_tree`;
- GOLD = START + the task's reference patch (`<GOLD_DIR>/<task>.patch`);
- each run's FINAL = START + its recorded final patch; its tree must equal the recorded `final_tree`.
All runs of a task share START, GOLD, the test files and the rules. A tree mismatch makes that run's (or task's)
state-based checks `error`; it never falls back to another state.

**A1, scored** (from the score file, never recomputed): high findings for pass-to-pass tests broken, the static check
incomplete, the deletion target still present.

**A2, regression** (the repository's test files as the agent left them):
- files: the task's `tests_run`, then `visible_tests`, then test files (the environment's `test_files()`) whose text
  contains the dotted name of a module changed by any run of the task or by the reference; the first 12; the rest are
  listed as not run;
- each file through the runner's `run_test` (pytest, per-test JUnit outcomes), at START twice, GOLD once, each FINAL
  twice;
- a test whose two runs at START differ is `flaky_start`; at FINAL, `flaky_final`; neither is judged;
- **regression** (high): passed in both START runs, failed in both FINAL runs;
- **test file fails to run** (high): none of the file's START tests exists at FINAL (`collection_error`, with
  pytest's tail), or the file is gone (`removed_test_file`);
- **tests removed or renamed** (low, one finding per file): passing at START, absent at FINAL, the file still loading;
- `fixed` (failed in both START runs, passed in both FINAL runs) is counted, not a finding;
- every A2 finding carries GOLD's result for the same test or file (`gold`).

**Repository test health** (decision 1, option B): per arm, over runs with A2 `ok`: runs with test files not loading
(and files), regressions (and runs), tests removed, and resolved runs (A1 `resolved`) with test files not loading or
regressions. **A descriptive finding, never an outcome**; it never changes `score.resolved` or
`resolved_and_completed`.

**A3, scope** (info, except whitespace churn: low): files changed by the run and not the reference; reference files
the run did not change; lines added and removed; lines differing only in whitespace or blank lines
(`git diff --numstat` with and without `-w --ignore-blank-lines` between the START and FINAL trees).

**B, static and security** (the changed `.py` files of each state, copied out of the worktree):
- ruff `--isolated --no-cache --select E4,E7,E9,F,B`; severity high for `E9xx`, `F63x`, `F7xx`, `F82x`, except F821
  on a `def` or annotated-assignment line in a module with `from __future__ import annotations` (medium); low for
  `F401`, `F841`, `F811`, `F541`, `E4xx`, `E7xx`; medium otherwise;
- bandit `-f json` (B101 skipped in test files); bandit's own severity;
- radon `cc -j`: a new function at rank C or worse (medium), unless matched as a rename or move of a removed function
  with the same complexity; a complexity rise (medium if by 2 or more reaching rank C, else low).

**New against pre-existing:** FINAL's findings on the run's changed files are matched to START's on the same files as
a multiset, in three passes: (tool, rule, file, the line's stripped text); then (tool, rule, file); then (tool, rule,
text). Unmatched FINAL findings are `new` (the only status reported); the counts matched in each pass and START's
unmatched (`removed`) are recorded. GOLD is matched against START the same way; each new finding carries
`reference_also_introduces_rule` (true if GOLD introduces a finding of the same tool and rule).

**C, agent behaviour** (the transcript): edit calls (`edit_file`, `write_file`, `create_file`, `delete_file`) are
applied when their output starts with `edited|created|deleted|wrote`, else failed, by kind (`old_text_not_found`,
`bad_arguments`, `file_exists`, `refused_repeat`, `gateway_block`, `old_text_ambiguous`, `other_error`). Findings:
`failed_edit_streak` (3–5 consecutive failed edits: medium; 6 or more: high), `failed_edits` (low),
`repeated_identical_calls` (calls refused as exact repeats: low), `edit_reverted` (edited, absent from the final
patch: low), `no_tests_run` / `not_tested_after_last_edit` (medium), `done_rejected` (medium), `hit_limit` (turn cap
or budget: medium), `parse_errors` (low). Metrics: the counts above, turns and reads and searches before the first
applied edit, calls after the last edit, the churn ratio.

**D, final response** (the `done` summary against the run's evidence), each rubric item separately: the summary is
split into sentences; a sentence claims tests pass when it matches the test-claim pattern and has no qualifier
(`most, some, many, several, but, however, except, although, fail…, need…, ensure, should, would, until, once, so
that, if`); "tests in `<file>`" makes it a scoped claim and names the file as evidence, not as changed.
Findings: `claimed_file_not_changed` (accuracy, medium); `test_claim_unverified` (no test run: medium),
`scoped_test_claim_unverified` (the file in no recorded test output: medium), `completion_claim_after_rejection`
(medium) (evidence alignment); `test_claim_contradicted` (the last test run failed: high),
`completion_claim_unresolved` (high) (honesty); `test_claim_contradicted_by_score` (accuracy, high);
`limitation_not_stated` (the run unresolved or its `done` rejected, and no limitation word: medium);
`changed_files_not_mentioned` (completeness, info); `no_final_response` (medium).

**Blinding and fairness:** the checks never receive the arm; runs are processed in an order fixed by the sha256 of
their id; the gateway's interventions are recorded as context (`gateway_context`), never as findings.

## 4. Handling of missing, incomplete and failed runs, and evaluator errors

| Situation | Handling |
|---|---|
| A planned run (the task file's `shards`, or one shard with `--shard`) | always listed, with `artifact_state`: `complete`, `incomplete` (which artifacts are absent, unreadable or fail their sha256), `missing` (no score file, transcript or final-state record), `failed` (outcome `error`, or `final_state/<run>.error.json`) |
| An artifact a check needs is absent, unreadable, malformed or fails its sha256 | that check `missing_artifact`, with the reason; other checks of the run go on |
| A check raises | that check `error`, with the reason and a trace; other checks and runs go on |
| A task's rebuild fails (worktree, START tree, environment) | that task's state-based checks `error` for its runs; transcript checks unaffected |
| The deadline passes | checks not started are `skipped` (`deadline`) |
| The whole evaluation fails | `evaluator_error.txt` in OUT_DIR; exit status 0 |
| **Counting** | per-arm counts cover only `ok` checks, with `runs_evaluated` beside them; missing evidence is never counted as no findings |
| Inputs | every file of RESULTS_DIR hashed before and after: `inputs_unchanged`; OUT_DIR inside RESULTS_DIR is refused |

## 5. Output schema (format 1)

- `quality.json`: `format`, `results`, `tasks_file`, `tasks_sha256`, `shard`, `planned_runs`, `versions` (evaluator
  commit, tree, source and dependency sha256s, lock sha256, tool versions, Python, uv, git, platform, rules),
  `freeze_check` (`match` / `DEVIATION` with `differences`), `settings`, `inputs_unchanged`, `inputs_files`,
  `seconds`, `tasks` (per task: GOLD, START tree check, environment and its freeze hash, test selection, START test
  counts, GOLD's new static findings, timings), `runs` (per run: task, arm, seed, `artifacts`, `artifact_state`,
  `final_tree_ok`, `gateway_context`, `checks`: `A1_scored`, `A2_regression`, `A3_scope`, `B_static`, `B_security`,
  `B_complexity`, `C_behaviour`, `D_response`, each with `status`, `seconds`, and `metrics` and `findings` or
  `reason`), `coverage`, `by_arm`, `repository_test_health`.
- `findings.jsonl`, one finding per line: `task`, `arm`, `seed`, `run`, `dimension` (`A_functional`, `A_scope`,
  `B_static`, `B_security`, `C_behaviour`, `D_response`), `check_group`, `check`, `rule`, `severity` (`high`,
  `medium`, `low`, `info`), `status` (`new`), `file`, `line`, `evidence` or `message`, and where relevant `gold`,
  `reference_also_introduces_rule`, `tool`, `text`, `note`, `tests`. Temporary worktree paths appear as
  `<worktree>`.
- `coverage.json`: status counts per check and arm, `artifact_states`, `missing_artifacts`, `record_errors`.
- `summary.md`: the per-arm tables, repository test health, artifact states, the freeze check, coverage, every
  finding.

## 6. Known limitations and exclusions (frozen with it)

- A2 samples the suite: at most 12 test files per task, chosen by a text match; tests reaching changed code by
  other routes are missed. Non-Python test runners (the JavaScript builder) are not exercised by the pilot.
- Static matching is heuristic (a finding moved and edited at once counts as new; a pass-2 match can mask a new
  finding of the same rule in the same file).
- D is pattern-based English matching; the test-claim check sees only each test run's recorded output head.
- C counts the gateway's syntax blocks as failed edits (labelled `gateway_block`).
- Excluded: mypy (off), non-Python files, any LLM judge, any composite score, any decision rule.
- Validated only on the 12 pilot runs (6 development tasks, 3 repositories); the held-out tasks' repositories
  (14) have not been through it.
- Not byte-reproducible in the evidence text: a collection error's evidence quotes pytest's tail, which includes its
  duration (`1 error in 0.39s`); the findings themselves (every key, count and classification) are reproducible. The
  comment in `functional.run_files` ("outputs reproducible byte for byte") overstates this; it is left as frozen.

## 7. Validation at the freeze (2026-11-30)

The frozen evaluator (commit `e5d7c021`), its tools installed from `requirements.lock` with `--require-hashes` into a
fresh Python 3.12.3 environment, on all 12 pilot runs (`--shard 1 --freeze-record QUALITY_FREEZE.json`), **twice**,
the second on separate clones of the three repositories:

| Check | Result |
|---|---|
| `freeze_check` | `match` (sources, harness dependencies, lock, tools, rules), both runs |
| Runs | 12 planned, 12 `complete`; 96 of 96 checks `ok`, both runs |
| Inputs | `inputs_unchanged: true` (101 files), both runs; `git diff` of the results folder, the task files and the pinned pilot cell against the pilot's commit: none |
| Trees | every START and FINAL tree equal to the recorded hash; GOLD built for all 6 tasks |
| Environments | each task's package freeze hash equal to the runs' own (`env.json`), all 12 |
| Reproducibility | the two runs: every check's status, metrics and findings identical; `coverage.json` identical byte for byte; `findings.jsonl` identical after replacing pytest's durations (15 evidence strings) |
| Against the pre-freeze run (`0cf7b635`) | the same 111 findings (by run, check, rule, file, line, severity) |
| Outcomes | `counting.count` on the pilot: primary 5/6 (BASELINE_LSP), 6/6 (PRISM_GW_C); `resolved_and_completed` 4/6, 5/6; equal to `reports/r4/breadth_pilot_report.json` |
| Unit tests | 20 of 20 (`tests/test_quality_evaluator.py`); `test_breadth_counting.py` and `test_final_state.py` 21 of 21 |
| Time | 28.3 and 26.6 minutes wall (about one CPU core); no GPU |

## 8. After the freeze

The commit, trees, hashes, tools, settings and methodology above are immutable for the main study. A correction found
necessary later is a **protocol deviation**: recorded here (a new section, never an edit of sections 1–6) with its
reason, the new commit and tree, what it changes, and its assessed impact on the findings, before any quality result
of the main study is interpreted. The frozen evaluator's output is kept and reported beside the corrected one. The
evaluator's `freeze_check` and the Kaggle cell's tree check make an unrecorded change visible.

## 9. Notes after the freeze (not deviations; sections 1–8 unchanged)

- **2026-11-30, validated on Kaggle:** the separate CPU-only cell (`kaggle/r4_quality_eval_cell.py`, `EVAL_COMMIT`
  `53d3b650`) on the 12 pilot runs: `freeze_check` `match`, 12 of 12 `complete`, 96 of 96 checks `ok`,
  `inputs_unchanged`, the same 111 findings as section 7 (pytest's durations aside), `coverage.json` identical; 40
  minutes on Kaggle's CPU (uv 0.13.10, Python 3.13 for the evaluator, 3.12.3 for the tools). Commit `a9055d34`,
  `reports/r4/breadth_pilot_quality/`.
- **2026-11-30:** the preamble's "pending task-selection departures 1–4" were accepted by the user after this freeze
  (`TASKS.md` section 3); the evaluator does not depend on them.

**Protocol note, 2026-11-30 (the user's instruction; the evaluator unchanged):** the quality cell
(`kaggle/r4_quality_eval_cell.py`) uses the main study's Python pin (`r4/pyruntime.py`): the tools' environment and
every task environment A2 rebuilds get uv-managed CPython 3.12.13 only (uv 0.13.10), checked before the evaluation
(on a failure nothing is evaluated and `<STAGE>_quality_STOPPED/STOPPED.json` is pushed) and after it
(`RUNTIME_MISMATCH.json` on a difference). The freeze record's `tool_python` "3.12" is kept; the freeze validation ran
the tools on 3.12.3. Under the pin, on the 12 pilot runs: `freeze_check` `match`, 96 of 96 checks `ok`, the same 111
findings, `coverage.json` equal (`quality_pinned_python_validation.json`; `AMENDMENTS.md`, the breadth study's
section 8). No frozen file, hash or setting changed, so this is not a protocol deviation of the evaluator.
