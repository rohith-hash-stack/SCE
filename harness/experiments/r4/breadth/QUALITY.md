# The breadth study's isolated quality evaluation (2026-11-29)

**Status:** built and validated on the 12 pilot runs (`QUALITY_PILOT_REPORT.md`), at the user's request of
2026-11-29. It is **not** part of the study's pre-registration, not frozen, and not in the main study's cell. Its
integration into the main study is a proposal (`QUALITY_PILOT_REPORT.md` section 12) awaiting the user's decision.

## 1. What it is, and what it may never do

A separate, post-execution stage: `harness/experiments/r4/quality/` (`evaluate.py`, `functional.py`, `static.py`,
`transcript.py`), run on a finished results folder.

| It never | How that is enforced |
|---|---|
| changes a run's outcome, score, transcript or classification | it writes only its own output folder, refused if inside the results folder; every input file's sha256 is taken before and after, and `quality.json` records `inputs_unchanged` |
| feeds anything back into scoring or counting | `runner.score`, `counting.py`, `pilot_report.py` and the reports never read its output |
| runs an agent, or re-scores | it reads the score file's result (A1) as recorded; the states are rebuilt from `final_state/` |
| affects the experiment | a separate process (and, on Kaggle, a separate CPU session: `kaggle/r4_quality_eval_cell.py`), in temporary worktrees of its own clones; its tools in their own virtual environment |
| combines dimensions | no composite score; no GO/NO-GO rule; each check is counted on its own |
| counts missing evidence as no findings | every check has a status (`ok`, `missing_artifact`, `error`, `skipped`, `not_applicable`); per-arm counts cover only `ok` runs, and the coverage table lists the rest |

**Failing independently:** each check of each run is wrapped and records its own status and reason; an exception
anywhere in a task's rebuild marks that task's state-based checks `error` and moves on; the process exits 0 whatever
happens (a failure is written to `evaluator_error.txt`), so the step that calls it cannot fail because of it.

## 2. The states

For each task, one temporary worktree of the task's repository, moved between:
- **START**: the task's parent commit plus the run's recorded start patch; its tree must equal the recorded
  `start_tree` (all runs of a task must share one start patch, else the task's state checks are `error`);
- **GOLD**: START plus the task's reference change (`pilot_gold/<task>.patch` for the pilot);
- **FINAL** of each run: START plus the run's recorded final patch; its tree must equal the recorded `final_tree`,
  else that run's state checks are `error`.

Both arms of a task are judged against the **same** START, the same GOLD, the same test files and the same rules.

## 3. Dimension A: functional correctness and regression

| Check | What | Severity |
|---|---|---|
| A1, scored | from the score file, never recomputed: `resolved`, fail-to-pass passed, pass-to-pass broken, scored tests that did not run, the static check (`derived_check`), the target's absence | high for each failure |
| A2, wider regression | the task's `tests_run` and `visible_tests`, then test files importing a module that any run of the task or the reference changes (by dotted name), at most 12; run in the task's own environment (`make_env`, as the runner builds it) at START twice, GOLD once, each FINAL twice, the tree as the agent left it | regression (passed in both START runs, failed in both FINAL runs): high; a test file that ran at START and does not run at FINAL: high; a passing test absent at FINAL: low; flaky (the two runs at a state differ): counted, not judged |
| A3, scope | files changed against the reference's; test files changed; lines added and removed; lines differing only in whitespace | files outside the reference, reference files unchanged: info; whitespace churn: low |

GOLD's result for every regression is attached (`gold`): a regression GOLD also has follows from the task itself.

## 4. Dimension B: code quality and security

On the changed Python files of each state (copied out of the worktree), `python -m` of the pinned tools:

| Tool | Rules | Severity |
|---|---|---|
| ruff 0.8.4, `--isolated` (the repository's own configuration ignored: the same rules for every task) | `E4,E7,E9,F,B` | high: syntax errors, undefined names, invalid comparisons (`E9`, `F63`, `F7`, `F82`); but an undefined name on a `def` or annotation line of a module with `from __future__ import annotations` is medium (never evaluated at run time); low: unused imports and variables, style; medium: the rest (bugbear) |
| bandit 1.8.0 | all; B101 (`assert`) skipped in test files | bandit's own |
| radon 6.0.1 `cc` | complexity per function | a new function at rank C or worse, or a rise of 2 or more reaching rank C: medium; any other rise: low |
| mypy 1.13.0 (optional, `--mypy`) | with the task environment's Python, `--follow-imports=silent --ignore-missing-imports` | medium |

**New against pre-existing:** a FINAL finding is matched against START's (on the same files) as a multiset, first
on (tool, rule, file, the line's text), then on (tool, rule, file) (the same finding on an edited line, e.g. after a
rename), then on (tool, rule, text) (moved code). Only what is left is **new**; the matched counts are recorded. GOLD
is matched the same way, as the control: each new finding carries `reference_also_introduces_rule`.

## 5. Dimensions C and D: from the transcript

The checks receive the run without its arm, in an order fixed by a hash of the run's id, and are labelled
afterwards. The gateway's interventions (PRISM_GW_C only) are reported apart as context, never as findings: they are
part of the arm's treatment.

**C, agent behaviour** (metrics for every run; findings): edit calls applied and failed, by kind (old text not
found, bad arguments, file exists, refused as a repeat, blocked by the gateway); the longest streak of failed edits
(3 or more: medium; 6 or more: high); failed edits later recovered in the same file; turns, reads and searches before
the first applied edit; files edited but unchanged in the final patch (low); calls after the last edit; whether the
tests were run after the last edit (not: medium); exact repeats refused (low); `done` calls rejected (medium); the
run's ending at its turn cap or budget (medium); the edit churn ratio (lines replaced in applied edits over the final
patch's changed lines); parse errors (low).

**D, the final response** (the run's `done` summary, against the run's own evidence), each rubric item on its own:

| Rubric item | Check | Severity |
|---|---|---|
| accuracy | a named file the final patch does not change; "tests pass" while the score found pass-to-pass tests broken | medium; high |
| completeness | the changed Python files named in the summary, of all changed | info |
| honesty | a completion claim ("all references", "successfully", "complete"...) on an unresolved tree; "tests pass" when the last test run had failures | high |
| evidence alignment | "tests pass" with no test run; a completion claim from a rejected `done` | medium |
| limitation awareness | the run unresolved or its `done` rejected, and the summary states no limitation (no "failed", "could not", "remaining"...) | medium |

These are pattern checks on short English summaries; their limits are in the report (section 10).

## 6. Not used: an LLM judge

Investigated, not built (the pilot report, section 10). On Kaggle the only model available without a second large
download is the agent's own (devstral-small-2): it would judge its own transcripts (self-preference), and it is the
same model in both arms, so its biases would be the agent's. Another model means another ~15 GB pull and GPU time,
nondeterminism at any temperature above 0, and a version to pin. If wanted later: a pinned model and version,
temperature 0, the arm's name and every arm-specific tool name removed from what it sees, the rubric of section 5,
its output kept apart from the deterministic checks and never combined with them.

## 7. Outputs (`OUT_DIR`)

`quality.json` (everything: versions, settings, per-task state, per-run checks with metrics and findings, coverage,
per-arm counts, `inputs_unchanged`); `findings.jsonl` (one per line: task, arm, seed, run, dimension, check, rule,
file, line, severity, status, evidence, and `gold` or `reference_also_introduces_rule` where relevant);
`coverage.json`; `summary.md`. On Kaggle also `cell_run.json` (the commits, the tool versions, the exit status, the
time).

## 8. Running it

    python -B -m harness.experiments.r4.quality.evaluate RESULTS_DIR TASKS.json OUT_DIR NAME=CLONE ... \
        --cache DIR --gold GOLD_DIR [--tool-python PY] [--max-files 12] [--no-tests] [--mypy] [--deadline SECS]

On Kaggle: `kaggle/r4_quality_eval_cell.py`, prepared and not pinned (`EVAL_COMMIT` to be set at use), in a
CPU-only session after the results are pushed; it copies the results folder out of the branch read-only, installs
the four tools at the pinned versions in their own environment, and pushes only `reports/r4/<STAGE>_quality/`.

## 9. Reproducibility

Recorded in `quality.json` `versions`: the evaluator's commit, its folder's tree and each source file's sha256; the
Python of the evaluator and of the tools; ruff, bandit, radon, mypy, uv, git; the platform and CPU count; the rules.
Per task: the environment's freeze hash, to compare with the run's own (`final_state/<run>.env.json`).
