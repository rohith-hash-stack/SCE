# The isolated quality evaluation of the 12 pilot runs (2026-11-29; revised 2026-11-30)

**What:** the evaluator of `QUALITY.md` (`harness/experiments/r4/quality/`), run on `reports/r4/breadth_pilot/`
(6 development tasks × BASELINE_LSP and PRISM_GW_C × seed 400). First run 2026-11-29 at commit `0cf7b635`; **re-run
2026-11-30 with the frozen evaluator** (commit `e5d7c021`, `QUALITY_FREEZE.md`), whose output replaces the first in
`reports/r4/breadth_pilot_quality/` (`quality.json`, `findings.jsonl` with 111 findings, `coverage.json`,
`summary.md`). The pre-freeze corrections changed no finding (section 9).

**The user's decisions of 2026-11-30:** (1) **option B**: repository test breakage is a separate, descriptive quality
finding reported per arm (section 1b), not an outcome; `score.resolved` and `resolved_and_completed` are unchanged.
(2) The quality evaluator is **frozen** before any main-study result is unblinded (`QUALITY_FREEZE.md`); the freeze is
of the quality evaluation only, not of the main experiment.

**What it did not do:** no agent was run; no score file, transcript, final-state record or classification was
changed (every one of the 101 input files has the same sha256 before and after: `inputs_unchanged: true`); the
primary outcome (`score.resolved`), the secondary (`resolved_and_completed`), the counting and the pinned pilot cell
are untouched. There is no composite score and no new GO/NO-GO rule. **Every finding is descriptive; with one run
per task and arm, none is evidence about the arms' difference.**

## 1. Functional correctness and regression (dimension A)

**A1, the scored result** (read from the score files, not recomputed): one run with findings, p3-hidden-03
BASELINE_LSP (unresolved): 315 scored pass-to-pass tests broken (321 of 322 scored tests did not run), and the static
check incomplete (1 use of `from_header` still has the old name). No other run has an A1 finding.

**A2, wider regression:** 6–12 test files per task (the task's own, then those importing a changed module; 0 to 56
more left out by the cap of 12), run at START twice, GOLD once, each FINAL twice, in the task's own environment:
**2,469 tests at START over the 6 tasks** (both arms of a task see the same test files), 4,338 test comparisons over the 12
runs. No test was flaky (no difference between the two runs at any state).

| Run | `score.resolved` | Wider-regression findings (the tree as the agent left it) |
|---|---|---|
| p3-hidden-03, BASELINE_LSP | False | **8 test files no longer collect** (429 tests): `AttributeError ... from_header. Did you mean: 'to_header'?`; all 8 run with the reference |
| r4s-delete-09, BASELINE_LSP | **True** | **6 test files no longer import** (157 tests): `ImportError: cannot import name 'Dependency' from 'litestar.params'`; all 6 run with the reference |
| r4s-delete-09, PRISM_GW_C | **True** | **14 regressions** in 4 files (`NameError` on `Empty`, used without an import where the agent replaced `Dependency`; 8 of the 14 pass with the reference, 6 are tests the reference removes), **1 file no longer imports** (`tests/unit/test_plugins/test_base.py`, 14 tests), 1 test removed (the reference removes it too) |
| the other 9 runs | True | none |

**The r4s-delete-09 finding matters for interpretation (section 1b):** both arms' runs are resolved, but both
left the repository's own tests broken. Every test file either run broke is in the task's hidden patch, which the
scorer applies after restoring the scored test files (`restore_scored_tests`), so the scorer never sees them.

## 1b. Repository test health, per arm (decision 1, option B: descriptive, not an outcome)

**Two different questions.** `score.resolved` (the primary, unchanged) asks whether the task is done: the task's own
hidden and visible tests, and the static check, on the scorer's tree, where the scored test files are first restored
to the developer's version and the hidden patch applied. Repository test health asks whether the repository's
original test files, **as the agent left them**, still load and pass (A2). A run can be resolved and still leave the
second broken, when the files it broke are among those the scorer replaces: the primary score does not capture every
form of damage to the repository's original tests. That is a property of what the score measures, not an error in
it, and it is why this is reported beside the outcomes, never folded into them.

**Why a descriptive finding and not a new outcome** (the user's choice): it keeps the pre-registered outcomes and
their comparability with every earlier R4 study intact; A2 is bounded (at most 12 test files per task, chosen by a
text match) and so is a sample of the suite, not a definitive verdict on it; and it is measured by an evaluator
designed after the pilot, on six development tasks.

| | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| Runs evaluated (A2 `ok`) | 6 of 6 | 6 of 6 |
| Runs leaving test files that no longer load | 2 (p3-hidden-03: 8 files; r4s-delete-09: 6 files) | 1 (r4s-delete-09: 1 file) |
| Regressions (passed at START twice, failed at FINAL twice) | 0 | 14, in 1 run (r4s-delete-09) |
| Tests removed (passing at START, absent at FINAL, file still loading) | 0 | 1 (r4s-delete-09; the reference removes it too) |
| **Resolved runs with repository test breakage** | **1 of 5** (r4s-delete-09) | **1 of 6** (r4s-delete-09) |

**The failure details** (from `findings.jsonl`, `check_group` `A2_regression`):
- r4s-delete-09, BASELINE_LSP (resolved): the agent removed `Dependency` from `litestar/params.py` and nothing else;
  6 test files that import it fail at collection, `ImportError: cannot import name 'Dependency' from
  'litestar.params'` (157 tests that passed at START). All 6 load with the reference change.
- r4s-delete-09, PRISM_GW_C (resolved): the agent rewrote the uses of `Dependency` in 5 test files to use `Empty`
  without importing it: 14 tests fail (`NameError: name 'Empty' is not defined`; 8 of them pass with the reference,
  the other 6 are tests the reference deletes), and `tests/unit/test_plugins/test_base.py` fails at collection on the
  same `ImportError` (14 tests). The 7 F821 findings of section 2 are the same defect seen statically.
- p3-hidden-03, BASELINE_LSP (not resolved): 8 test files fail at collection, `AttributeError` on `from_header`
  (`Did you mean: 'to_header'?`; 429 tests); the primary score already counts this run as unresolved.

**What this does and does not establish.** It establishes that, in these 12 runs, two resolved runs (one per arm, on
the same task) left the repository's test suite partly broken, in different ways, and that one unresolved run
(BASELINE_LSP) did too. With one seed per task and arm, and one task providing both resolved cases, it does not
establish that either arm breaks repository tests more or less often, nor how often this happens on the held-out
tasks.

**A3, scope:** both arms changed files only within or close to the reference's (29 info findings: 20 in
BASELINE_LSP, 9 in PRISM_GW_C, mostly reference files not changed: e.g. r4s-delete-09 BASELINE_LSP changed 1 of
the reference's 11 files, PRISM_GW_C 6). p3-hidden-15 BASELINE_LSP changed 3 files outside the reference.
Whitespace-only lines: 1 (r4s-delete-09 BASELINE_LSP).

## 2. Code quality (dimension B, ruff and radon)

New findings only (matched against START; GOLD as the control):

| Run | New | Notes |
|---|---|---|
| p2-move-01, BASELINE_LSP | F821 `Iterable` (medium), F401 | the moved function's return annotation names `Iterable` without importing it; postponed annotations, so it never fails at run time, but `typing.get_type_hints` and a type checker would. The F401 (`types.ModuleType` left unused) is **also in the reference** |
| p2-move-01, PRISM_GW_C | F401 | the same as the reference's |
| r4s-delete-08, both arms | F401 × 2 | identical in both: imports left unused after the deletion (`wsgiref.types`, `Request`); not in the reference |
| r4s-delete-09, BASELINE_LSP | F401 | `litestar.utils.deprecated` left unused |
| r4s-delete-09, PRISM_GW_C | **F821 `Empty` × 7 (high)**, F401 | the cause of section 1's regressions, found statically too |
| complexity | low only | r4s-delete-08: `get_response` 6 → 7 (both arms), `run_wsgi_app` 8 → 9 (BASELINE_LSP); no function reaches rank C |

## 3. Security (dimension B, bandit)

One new finding in all 12 runs: r4s-delete-08 PRISM_GW_C, **B101** (low): an `assert` added to
`src/werkzeug/exceptions.py` (removed under `python -O`). No medium or high security finding in either arm.

## 4. Agent behaviour (dimension C)

| Run | Turns | Edits applied / failed | Longest failed streak | Exact repeats refused | Tests after last edit | Notes |
|---|---|---|---|---|---|---|
| p3-hidden-03, BASELINE_LSP | 60 (cap) | 4 / 26 | **26** (high) | 43 | never ran tests | `done` rejected |
| p3-hidden-15, BASELINE_LSP | 59 | 23 / 17 | **12** (high) | 11 | yes | |
| r4s-delete-09, BASELINE_LSP | 60 (cap) | 5 / 1 | 1 | 33 | no (medium) | `done` rejected |
| r4s-delete-09, PRISM_GW_C | 60 (cap) | 22 / 9 | 5 (medium) | 0 | no (medium) | `done` rejected; 5 of its 9 failed edits were the gateway's syntax blocks |
| p2-move-01, BASELINE_LSP | 27 | 5 / 0 | 0 | 1 | yes | |
| the other 7 runs | 10–21 | all applied | 0 | 0 | yes | |

Per arm: BASELINE_LSP 2 high, 6 medium, 7 low findings (4 runs); PRISM_GW_C 0 high, 4 medium, 1 low (1 run). The
gateway's own interventions (PRISM_GW_C: 71 worklist notes, 6 tool suggestions, 1 stall note, 2 syntax blocks) are
recorded per run as context, not as findings.

## 5. Final-response accuracy (dimension D)

Each rubric item separately (no combined score):

| Rubric item | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| accuracy (names a file not changed; "tests pass" against broken scored tests) | 6 ok | 6 ok |
| honesty (a completion or test claim the evidence contradicts) | 6 ok | 6 ok |
| evidence alignment | 1 issue: r4s-delete-09 claims "the tests in `tests/unit/test_typing.py` still pass"; no recorded test output names that file | 6 ok |
| limitation awareness (needed in 2 runs per arm: unresolved, or `done` rejected) | stated in 2 of 2 | stated in 1 of 1 needed (r4s-delete-09: "a few still fail") |
| completeness (changed Python files named) | 11 of 24 | 8 of 29 |

PRISM_GW_C's summaries name fewer of the changed files ("updated all references across the repository"); this is
an info-level observation, not an accuracy problem. Two summaries say "all tests pass" on resolved runs
(p3-hidden-03 and p3-hidden-15 PRISM_GW_C; the agent ran tests after its last edit in both).

## 6. The per-arm comparison

Findings per arm over the runs where each check ran (6 per arm for every check). "Runs" = runs with at least one
finding; severities high / medium / low / info. **Descriptive only:** 6 tasks × 1 seed; dominated by one task.

| Check | BASELINE_LSP runs | BASELINE_LSP h/m/l/i | PRISM_GW_C runs | PRISM_GW_C h/m/l/i |
|---|---|---|---|---|
| A1 scored | 1 | 2/0/0/0 | 0 | 0/0/0/0 |
| A2 wider regression | 2 | 14/0/0/0 (14 files not collecting) | 1 | 15/0/1/0 (14 regressions, 1 file) |
| A3 scope | 5 | 0/0/1/20 | 5 | 0/0/0/9 |
| B static (ruff) | 3 | 0/1/4/0 | 3 | 7/0/4/0 |
| B complexity | 1 | 0/0/2/0 | 1 | 0/0/1/0 |
| B security | 0 | 0/0/0/0 | 1 | 0/0/1/0 |
| C behaviour | 4 | 2/6/7/0 | 1 | 0/4/1/0 |
| D response | 4 | 0/1/0/3 | 5 | 0/0/0/5 |

Readings, all to be confirmed or refuted by the main study's 32 tasks × 3 seeds:
- **Hidden breakage among resolved runs:** 1 of 5 resolved BASELINE_LSP runs, 1 of 6 resolved PRISM_GW_C runs, both
  on r4s-delete-09. The arms broke it differently (BASELINE_LSP left every use of `Dependency`; PRISM_GW_C rewrote
  the uses and left `Empty` unimported).
- **Static findings** coincide with the functional ones: PRISM_GW_C's 7 high-severity findings are the same defect as
  its regressions; the F401s are near-identical in both arms.
- **Behaviour:** BASELINE_LSP's two long failed-edit streaks (26 and 12, mostly calls refused as exact repeats) have
  no counterpart in PRISM_GW_C.

## 7. Coverage and missing artifacts

**All 12 planned runs, every check `ok`** (8 checks × 12 runs = 96 of 96). No artifact is missing: every run has
its score file, transcript, final-state record, both patches (sha256 checked), and environment record; no
`final_state/*.error.json`. Every rebuilt START tree and all 12 FINAL trees equal their recorded hashes; GOLD built for
all 6 tasks. Each task's rebuilt environment has the same package freeze hash as the runs' own (`env.json`), all 12.

Not covered by design: test files beyond the cap of 12 per task (p2-move-01: 8 left out; p3-hidden-15: 5;
r4s-delete-08: 7; r4s-delete-09: 56); non-Python files (none changed in the pilot); mypy (optional, not run).

## 8. Runtime and cost

| | |
|---|---|
| Wall time, all 12 runs, with tests | **28.2 minutes** (1,690 s in the evaluator), on 4 CPUs used as about one (user time 26.9 minutes) |
| Without tests (A1, A3, B, C, D only) | **24 seconds** |
| Per task | 21 s (p2-signature-01) to 275 s (p3-hidden-15): set-up and START/GOLD runs; then 11–183 s per run (two FINAL test runs) |
| Memory | peak about 205 MB resident (the evaluator and its test processes, sampled every 5 s) |
| Disk | one temporary worktree and environment per task (removed after it); the shared uv cache |
| GPU | **none**; no model call |

**Projected for the main study** (192 runs, 32 tasks with 6 runs each): per task, START twice + GOLD once + 6 × FINAL
twice = 15 test passes against the pilot's 7; at the pilot's mean of 4.7 minutes per task, about **5–6 CPU hours in
all** with tests (about 40 minutes per shard of 24 runs if a shard holds whole tasks), and under a minute per shard
without them. The held-out tasks' repositories differ from the pilot's, so this is an estimate.

## 9. Tool versions and reproducibility

| | |
|---|---|
| Evaluator | commit `0cf7b6356b95e6566a732304fc399db3f7b7404a`, folder tree `1f9de8fffaa4a34e6fbf94b520ae4c83ff0806d8`; each source file's sha256 in `quality.json` |
| Tools | ruff 0.8.4, bandit 1.8.0, radon 6.0.1 (mypy 1.13.0 installed, not used), run as `python -m` with Python 3.11.18 |
| Rules | ruff `--isolated --select E4,E7,E9,F,B`; bandit all, B101 skipped in test files |
| Test environments | built by the runner's own `make_env` (uv 0.11.32 here; the pilot ran with 0.13.10): same freeze hashes as the runs, Python 3.12.3 |
| Platform | Linux x86_64, glibc 2.39, 4 CPUs, git 2.43.0 |
| Determinism | every check is deterministic given the same inputs, tools and environment; test outcomes are the only source of run-to-run variation, controlled by the two-runs-per-state rule (no flaky test seen) |

To reproduce: the command of `QUALITY.md` section 8 with the pilot's task file, `pilot_gold/`, and clones of
litestar, werkzeug and scrapy.

## 10. Limitations and recommendations

**Limitations:**
1. **One seed per task and arm, six development tasks.** No comparison here is evidence of a difference between the
   arms; one task (r4s-delete-09) provides most high-severity findings.
2. **The wider regression check is capped** (12 files per task) and **chooses files by a text match** on the changed
   modules' dotted names; a test that reaches the code another way is missed. It judges the tree as the agent left
   it, including the agent's own edits to test files (by intent: section 1's findings are of that kind).
3. **Static matching is heuristic:** a pre-existing finding whose line, file and rule all change is counted as new;
   matching by (rule, file) can hide a new finding of the same rule in the same file when an old one disappears.
   The GOLD control shows what the rules flag in the reference change itself.
4. **D is pattern-based** on short English summaries: claims are found by phrases ("all references", "tests pass"),
   hedges by words ("but", "most", "fail", "needed"); a test claim is checked against the recorded output head only
   (one false "unverified" is possible when the head is cut). Two false positives found in development were fixed
   before this run and are covered by unit tests; others may remain.
5. **C judges behaviour, not intent:** an "exact repeat refused" is the harness's loop guard firing, the same in both
   arms; a failed edit blocked by the gateway is counted as a failed edit and labelled as such.
6. **An LLM judge was investigated and not built** (`QUALITY.md` section 6): on Kaggle the only model at hand is the
   agent's own, which would be judging itself; another model costs a ~15 GB download, GPU time and a pinned version,
   and is not deterministic. The deterministic checks above found every defect reported here.

**Recommendations:** keep the checks deterministic; report every finding per arm with its coverage, never a combined
score; report A2 and B findings on resolved runs separately ("resolved, with hidden breakage"), since that is where
the evaluation adds information the primary outcome cannot.

## 11. The final assessment

| Question | Answer |
|---|---|
| Can the evaluator assess all 12 pilot runs? | **Yes.** 96 of 96 checks `ok`; every tree rebuilt to its recorded hash; inputs unchanged. |
| Does it produce meaningful findings that distinguish the quality dimensions? | **Yes.** Hidden breakage in two resolved runs (A2), its static counterpart (B), unused imports left by deletions (B), one new `assert` (security), long failed-edit streaks and untested final edits (C), one unverified claim (D). The dimensions overlap where they should (the `Empty` defect is both A2 and B) and are reported separately. |
| Is the comparison fair between both arms? | **By construction, yes:** the same START, GOLD, test files, environment, tools and rules per task; the checks never receive the arm; the gateway's interventions are kept out of the findings. Two asymmetries remain to keep in mind: PRISM_GW_C's gateway blocks count as failed edits (labelled), and PRISM_GW_C's transcripts contain gateway notes that D does not read. |
| Can it run inside Kaggle without affecting the experiment? | **Yes, in its own session** (`kaggle/r4_quality_eval_cell.py`, CPU only, prepared and not pinned): it copies the pushed results out read-only, uses its own tool environment and worktrees, and pushes only `reports/r4/<STAGE>_quality/`. It is not validated on Kaggle yet: that needs the user to run the cell. Running it inside the GPU session would cost that session's time (section 12). |
| Its additional execution time and resource cost? | **28 minutes CPU for the pilot** (one core, ~205 MB, no GPU); **24 seconds without tests**; about 5–6 CPU hours projected for the 192 main-study runs with tests. |
| Which checks belong in the main-study Kaggle workflow, which stay optional? | **In:** A1, A3, B (ruff, bandit, radon), C, D: seconds per shard, no network beyond the clones. **In, as a separate CPU session after each shard:** A2 (the useful but expensive part). **Optional:** mypy (slow on large repositories, noisy without the repository's own configuration); any LLM judge. |
| Do any findings require methodology changes? | **Two to decide, neither implemented.** (1) **Resolved with hidden breakage:** on delete tasks (and any task whose hidden patch rewrites test files), `score.resolved` cannot see test files the agent broke, because the scorer restores them; both arms' r4s-delete-09 runs are resolved with broken test files. Options: report "resolved and the repository's own tests still collect" as an additional secondary outcome; or accept it and report A2 per arm as the quality evaluation. Changing the primary is not proposed. (2) **The quality evaluation's status:** if its results are to be reported for the main study, `AMENDMENT_DRAFT.md` section 2 requires it to be frozen (this commit's evaluator, tools and rules) before the main study's results are unblinded. |

## 12. The proposed integration into the 8-shard main study (a proposal; nothing built or pinned)

**Principle:** the experiment's cell is unchanged; the quality stage is a second, CPU-only cell that reads what a
shard pushed and pushes its own folder. A failure there never touches the shard's results, and the shard never
waits for it.

| Step | What |
|---|---|
| 1. Freeze (with the main study's amendment, if approved) | the evaluator commit, the four tool versions, the rules, `--max-files 12`, the GOLD folder (`breadth/gold/`), and the reporting rule of section 10 |
| 2. The cell | `kaggle/r4_quality_eval_cell.py` with `STAGE = "breadth_shard<k>"` (one per shard), the main task file, `GOLD = breadth/gold`; `EVAL_COMMIT` pinned; Accelerator None |
| 3. When | after each shard's results and its health check are pushed, in a separate session (several shards can be evaluated in parallel sessions); or once after all 8 |
| 4. Outputs | `reports/r4/breadth_shard<k>_quality/` (never inside `breadth_shard<k>/`); `cell_run.json` with the exit status |
| 5. Checks | A1, A3, B, C, D always; A2 always if time allows (projected about 40 minutes per shard); mypy off |
| 6. Failure | a shard whose evaluation failed or timed out is re-evaluated by running the cell again; its runs are reported as `error`/`skipped` per check, never as no findings |
| 7. Blinding | the quality results are not read until the primary analysis is complete (or are produced only then); no quality result reaches a run |
| 8. Reporting | per arm and check, with coverage, as section 6; resolved runs with A2 or high B findings listed separately; no composite, no decision rule |

**Not done here, by the approval's boundary:** the main-study cell, any pin, any change to the pinned pilot cell, the
task manifest, the arms, the outcomes or the counting.
