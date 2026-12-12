# Breadth main study: quality evaluation of all 8 shards (2026-12-02)

**Descriptive only.** The frozen quality evaluator (tree `25c461f2`, `QUALITY_FREEZE.md`) on all 192 main-study runs,
BASELINE_LSP and PRISM_GW_C, in one Kaggle CPU session (`SHARD_IDS = [1..8]`, 6.8 h; session summary
`reports/r4/breadth_quality_sessions/20261201T185136Z/`). Per shard: `reports/r4/breadth_shard<K>_quality/` (quality.json,
findings.jsonl, coverage.json, summary.md, cell_run.json). Consolidated by `harness/experiments/r4/breadth/quality_summary.py`
(counts only) into `summary.json` here. **No composite or quality score;** nothing here changes or reinterprets the primary
outcome (`breadth_main_analysis/REPORT.md`), which was complete before these results were read.

**Coverage caveat:** the evaluator was validated on the pilot's 12 runs in **3 of the 14 repositories**; on the other 11 it
is unvalidated, and A2 samples at most 12 test files per task. These results do not establish repository-wide quality.

## 1. Completeness and integrity

| Shard | Complete | Freeze check | Inputs unchanged | Planned runs | Tools' Python | Checks ok / error | Minutes |
|---|---|---|---|---|---|---|---|
| 1 | yes | match | True (190 files) | 24 | 3.12.13 | 192 / 0 | 84 |
| 2 | yes | match | True (190 files) | 24 | 3.12.13 | 191 / 1 | 82 |
| 3 | yes | match | True (190 files) | 24 | 3.12.13 | 192 / 0 | 24 |
| 4 | yes | match | True (190 files) | 24 | 3.12.13 | 191 / 1 | 52 |
| 5 | yes | match | True (190 files) | 24 | 3.12.13 | 192 / 0 | 43 |
| 6 | yes | match | True (190 files) | 24 | 3.12.13 | 192 / 0 | 18 |
| 7 | yes | match | True (190 files) | 24 | 3.12.13 | 192 / 0 | 89 |
| 8 | yes | match | True (190 files) | 24 | 3.12.13 | 192 / 0 | 12 |

Every shard: evaluator tree `25c461f2`, ruff 0.8.4, bandit 1.8.0, radon 6.0.1, mypy 1.13.0 (off, as frozen), uv 0.13.10;
every task's environment built, START tree equal to the recorded one, GOLD built; every run's artifacts complete and FINAL
tree rebuilt. 1,534 of 1,536 checks `ok`; no check skipped at the deadline. **Missing evidence (2 checks):** B_security
(bandit) could not parse a file the agent left with a syntax error, in `bd-move-02__BASELINE_LSP__401`
(`src/cattrs/converters.py`, shard 2) and `bd-delete-05__BASELINE_LSP__402` (`src/packaging/specifiers.py`, shard 4); their
other checks are complete (the syntax errors themselves appear as ruff E999).

## 2. Findings per arm and check (runs with findings / runs evaluated; findings by severity high-medium-low-info)

| Check | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| A1 scored tests and static check | 29/96 runs; 32 (32-0-0-0) | 18/96 runs; 20 (20-0-0-0) |
| A2 wider test regression (pytest) | 38/96 runs; 1277 (1272-0-5-0) | 26/96 runs; 960 (958-0-2-0) |
| A3 scope | 91/96 runs; 238 (0-0-6-232) | 90/96 runs; 155 (0-0-4-151) |
| B ruff (new) | 41/96 runs; 193 (72-11-110-0) | 27/96 runs; 86 (4-0-82-0) |
| B bandit (new) | 0/94 runs; 0 (0-0-0-0) | 0/96 runs; 0 (0-0-0-0) |
| B radon (new) | 4/96 runs; 8 (0-0-8-0) | 2/96 runs; 5 (0-0-5-0) |
| C agent behaviour | 65/96 runs; 200 (7-93-100-0) | 53/96 runs; 129 (4-55-70-0) |
| D final response | 85/96 runs; 115 (9-45-0-61) | 82/96 runs; 92 (5-23-0-64) |

## 3. Code quality and security (FINAL against START on the analysed files; matched as a multiset)

| Tool | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| ruff | START 407, FINAL 598; pre-existing kept 405, removed/resolved 2, **new 193** in 41 runs | START 390, FINAL 476; pre-existing kept 390, removed/resolved 0, **new 86** in 27 runs |
| ruff new, by rule | F401 108, F821 72, E999 9, F822 2, F811 2 | F401 82, F821 4 |
| ruff new that the reference also introduces | 72 (all F401) | 61 (all F401) |
| bandit | START 631, FINAL 631; pre-existing kept 631, removed/resolved 0, **new 0** in 0 runs (94 runs; 2 not parsed) | START 528, FINAL 528; pre-existing kept 528, removed/resolved 0, **new 0** in 0 runs |
| radon | 8 complexity increases in 4 runs (low) | 5 in 2 runs (low) |

- **New undefined names (ruff F821, high):** BASELINE_LSP 72, concentrated in hidden-dependency renames left incomplete
  (p3-hidden-07 36, -10 14, -08 12, -05 6); PRISM_GW_C 4. **New syntax errors (E999):** BASELINE_LSP 9 (bd-delete-05 7,
  bd-move-02 2), PRISM_GW_C 0.
- **New unused imports (F401, low):** 108 and 82; 72 and 61 of them the reference solution introduces as well (a deletion or
  move leaves an import unused). Without those: BASELINE_LSP 121 new ruff findings, PRISM_GW_C 25.
- **Bandit:** no new security finding in either arm; every pre-existing one was kept (none removed). **Resolved findings:**
  ruff 2 (BASELINE_LSP), otherwise none; the tasks are refactorings, not clean-ups.

## 4. Tests (A2: the selected test files at START twice, GOLD once, each FINAL twice)

| | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| Test results compared | 44344 | 50620 |
| Test files run | 684 | 684 |
| Regressions (passed in both START runs, failed in both FINAL runs) | 1186 | 915 |
| Runs with regressions | 22 | 17 |
| … of which the reference passes | 1099 | 828 |
| … of which the reference also fails | 87 | 87 |
| Test files that ran at START and do not load at FINAL | 86 | 43 |
| Runs with test files not loading | 13 | 8 |
| Passing tests removed or renamed | 11 | 4 |
| Tests fixed (failed at START, pass at FINAL) | 0 | 0 |
| Flaky at START (counted, not judged) | 12 | 12 |

Regressions are concentrated: the largest affected runs hold [514, 338, 40, 37] (BASELINE_LSP) and
[341, 338, 32, 29] (PRISM_GW_C) of them; counts of runs are the steadier comparison. Where the
reference also fails a test, the regression follows from the task itself.

## 5. Repository test breakage, by arm (test files not loading, or regressions; separate from resolution)

| | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| Runs with repository test breakage | 33/96 | 24/96 |
| Resolved runs with breakage | 6/64 | 7/75 |
| Unresolved runs with breakage | 27/32 | 17/21 |
| Tasks with breakage in any run | 17 | 11 |

Resolved runs with breakage: BASELINE_LSP bd-delete-01__BASELINE_LSP__403, bd-delete-06__BASELINE_LSP__402, bd-move-05__BASELINE_LSP__401, bd-signature-04__BASELINE_LSP__401, bd-signature-04__BASELINE_LSP__402, bd-signature-04__BASELINE_LSP__403; PRISM_GW_C bd-delete-04__PRISM_GW_C__401, bd-delete-06__PRISM_GW_C__402, bd-delete-06__PRISM_GW_C__403, bd-move-05__PRISM_GW_C__401, p3-hidden-07__PRISM_GW_C__401, p3-hidden-07__PRISM_GW_C__402, p3-hidden-07__PRISM_GW_C__403.
`score.resolved` runs only the task's own tests (and restores test files), so a resolved run can still break other tests:
this is reported as quality, never as an outcome (decision 6).

## 6. Scope, agent behaviour and final responses

| | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| A1: static check incomplete / scored pass-to-pass broken | 18 / 14 | 7 / 12 |
| A3: runs changing files outside the reference's | 26 | 1 |
| A3: median lines added / removed | 17.5 / 17.0 | 15.0 / 16.0 |
| C: edits (failed) | 1658 (356) | 1310 (265) |
| C: runs hitting the turn cap | 38 | 22 |
| C: repeated identical calls refused | 718 | 531 |
| C: `done` rejected | 26 | 18 |
| C: runs tested after their last edit / runs never running tests | 74 / 10 | 86 / 7 |
| D: no final response | 17 | 11 |
| D: completion claimed while unresolved / after a rejection | 7 / 8 | 4 / 5 |
| D: test claim contradicted by the score | 2 | 1 |
| D: changed files not mentioned (info) | 61 | 64 |

## 7. START, reference (GOLD) and FINAL

New findings are FINAL against START; for each, the evaluator records whether the reference solution introduces the same
rule (ruff) or fails the same test (A2). The reference solutions themselves, against START, introduce 38 new ruff findings
over the 32 tasks (F401 18, B009 20) and no bandit finding; 87 regressions in each arm fail with the reference too. A3
compares changed files with the reference's: BASELINE_LSP leaves 153 reference files unchanged (107 of them test files),
PRISM_GW_C 150 (98 test files); BASELINE_LSP changes files outside the reference in 26 runs, PRISM_GW_C in 1.

## 8. Exploratory only: resolution and repository test breakage

| | Resolved, no breakage | Resolved, breakage | Unresolved, breakage | Unresolved, no breakage |
|---|---|---|---|---|
| BASELINE_LSP | 58 | 6 | 27 | 5 |
| PRISM_GW_C | 68 | 7 | 17 | 4 |

Breakage goes mostly with unresolved runs (an unfinished refactoring leaves imports or names broken). Not a test, not
pre-registered; it changes nothing in the primary result.

## 9. Limitations (frozen with the evaluator, `QUALITY_FREEZE.md` section 6)

- Validated on 3 of the 14 repositories; A2 samples at most 12 test files per task by a text match; mypy off.
- Static matching is heuristic; D is pattern-based English matching; no LLM judge; no composite score.
- Two bandit checks could not run (section 1). Evidence texts quoting pytest's durations are not byte-reproducible.
- Regression counts are dominated by a few runs; repository-wide effects outside the sampled test files are not seen.
