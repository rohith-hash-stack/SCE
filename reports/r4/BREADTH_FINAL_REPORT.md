# PRISM breadth study: final research report (2026-12-02)

PRISM_GW_C (PRISM's tools and gateway) against BASELINE_LSP (an IDE-agent baseline), 32 held-out refactoring tasks in 14
repositories, 3 seeds, 192 runs, devstral-small-2 24B. Pre-registered and frozen in `harness/experiments/r4/AMENDMENTS.md`
(the breadth study's sections 1-16). Sources: `reports/r4/breadth_main_analysis/` (primary analysis) and
`reports/r4/breadth_quality_summary/` (quality evaluation). **Verified** marks results computed from the recorded data;
**Interpretation** marks judgement.

## 1. Executive summary

- **Verified:** all 192 planned runs completed and were scored (0 errors, 0 missing, 0 retries), all on the pinned code,
  configuration and Python 3.12.13.
- **Verified, the frozen decision: INCONCLUSIVE.** Mean per-task difference in resolution (PRISM_GW_C − BASELINE_LSP) =
  **+0.115**, 95% bootstrap CI **[-0.010, +0.250]**. The mean clears +0.10, but the lower bound does not
  clear 0 (no GO) and the upper bound is not below +0.10 (no NO-GO). About 46 tasks would be needed for a decisive
  result if this effect held.
- **Verified:** runs resolved 64/96 (BASELINE_LSP) and 75/96 (PRISM_GW_C); the difference comes almost entirely
  from the hidden-dependency renames (family mean d +0.50); the other three families are near zero.
- **Verified, quality (descriptive):** all 8 shard evaluations complete with the frozen evaluator (1,534 of 1,536 checks).
  PRISM_GW_C left fewer new static problems (ruff new: 86 against 193; undefined names 4 against 72; syntax
  errors 0 against 9) and repository test breakage in fewer runs (24 against 33); no new security finding
  in either arm. Validated on 3 of the 14 repositories only.
- **Interpretation:** PRISM_GW_C shows a promising but statistically unconfirmed advantage, carried by one family; the
  study, sized for a mean gain near +0.20, cannot decide an effect of this size.

## 2. Main-study execution validation (verified)

| Item | Result |
|---|---|
| Runs | 192/192 scored: 8 shards × 24, one Kaggle session each; every planned task × arm × seed exactly once, in the frozen order |
| Failures | 0 `error`, 0 missing, 0 retries or resumes, 0 STOPPED, 0 protocol deviations; health checks passed (0 infrastructure deaths; parse errors 0-0.93% of turns) |
| Code and configuration | commit `394b44f39ad291c37b35affcb9de7396954092dc`, configuration `a874099875733b998c694bd9fe0852242929687c46c342b5ea9e618dd014d105`, in every shard |
| Python | every task environment uv-managed CPython 3.12.13 (192 of 192 environment records); checked before the runs and after every block |
| Frozen inputs | task file `b4e4f4f4be8e50d870ee2f499a48402bffb8c15d94f459fd35950c746d583fe4`, task list `ccd9641d…`, 32 answer keys (tree `4f732d6c4f66fcc0fc82a075805ff88f0e19c7e6`): unchanged; Kaggle's commits touched only the results folders |

## 3. Primary outcome and statistical decision (verified)

Outcome `score.resolved`; d_t = PRISM_GW_C's resolved share − BASELINE_LSP's, per task; mean over the 32 tasks; 95%
percentile bootstrap over tasks, 10,000 resamples (`main_analysis.py`, committed in `958fb0bf` before it read the data).

| | Value |
|---|---|
| Mean d | +0.115 |
| 95% CI | [-0.010, +0.250] |
| Tasks with d > 0 / < 0 / = 0 | 7 / 4 / 21 |
| Runs resolved, BASELINE_LSP / PRISM_GW_C | 64/96 / 75/96 |
| Tasks resolved at least once | 25 / 26 of 32 |
| Tasks resolved in every distinct transcript | 18 / 24 of 32 |
| Tasks never resolved | 7 / 6 of 32 |
| **Decision (frozen rule)** | **INCONCLUSIVE** |

Identical transcripts within a task and arm counted once (9 repeats: 2 and 7); the undeduplicated estimate is identical, so
the choice did not matter. Per-task table: `reports/r4/breadth_main_analysis/per_task.csv`.

## 4. Secondary outcome (verified; descriptive)

`resolved_and_completed` (resolved and an accepted `done`): 57/96 and 71/96. Mean d +0.146,
95% CI [+0.000, +0.302]. Not part of the decision.

| Ending | BASELINE_LSP runs (resolved) | PRISM_GW_C runs (resolved) |
|---|---|---|
| done_accepted | 58 (57) | 74 (71) |
| turn_cap | 38 (7) | 22 (4) |

No run ended at the budget, `stuck_done`, an error or missing.

## 5. Task-family analysis (verified; descriptive, never in the decision)

| Family | Resolved B / P (of 24) | Mean d [95% CI over 8 tasks] | Secondary mean d |
|---|---|---|---|
| Hidden-dependency renames | 9 / 21 | +0.500 [+0.083, +0.833] | +0.583 |
| Signature changes | 21 / 20 | -0.042 [-0.125, +0.000] | +0.042 |
| Module/file moves | 19 / 21 | +0.083 [+0.000, +0.250] | +0.083 |
| Deletions | 15 / 13 | -0.083 [-0.167, +0.000] | -0.125 |

Table: `reports/r4/breadth_main_analysis/per_family.csv`. No family-level test was pre-registered.

## 6. Supporting statistical analysis (verified)

- **Mixed-effects logistic regression** `resolved ~ arm + (1 + arm | task)`: **not estimable**. The pre-declared
  maximum-likelihood fit converged at the boundary (task SDs 24.6 and 23.3 on the log-odds scale; coefficients at
  the optimiser's limits), because most tasks are resolved in all or none of an arm's runs. Its odds ratio is not
  interpretable; the decision rests on the task-level bootstrap, as frozen.
- **Undeduplicated sensitivity:** identical estimate and verdict. **Counting-rule sensitivity** (errors and missing runs
  left out): identical, as there are none.
- **Descriptive:** mean turns 39.6 and 29.6; mean tokens 198,983 and 215,803; resolved by
  seed 21/22/21 and 25/24/26; the gateway intervened 1508 times; `edit_fixes` 5 and 59.

## 7. Quality evaluation results (verified; descriptive)

Full report: `reports/r4/breadth_quality_summary/QUALITY_REPORT.md`. All 8 shards complete, freeze check `match`, inputs
unchanged, tools on Python 3.12.13; 2 of 1,536 checks could not run (bandit on two files left with syntax errors, both
BASELINE_LSP).

| | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| ruff: new findings (runs) | 193 (41) | 86 (27) |
| ruff: new undefined names F821 / syntax errors E999 | 72 / 9 | 4 / 0 |
| ruff: new F401 the reference also introduces | 72 of 108 | 61 of 82 |
| ruff: pre-existing kept / resolved | 405 / 2 | 390 / 0 |
| bandit: new findings | 0 | 0 |
| radon: complexity increases (runs) | 8 (4) | 5 (2) |
| pytest: runs with regressions / regressions | 22 / 1186 | 17 / 915 |
| pytest: runs with test files not loading / files | 13 / 86 | 8 / 43 |
| C: edits failed of edits | 356 of 1658 | 265 of 1310 |
| A3: runs changing files outside the reference | 26 | 1 |
| D: completion claimed while unresolved | 7 | 4 |

## 8. Repository test health by arm (verified; descriptive, not an outcome)

| | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| Runs with repository test breakage | 33/96 | 24/96 |
| Resolved runs with breakage | 6/64 | 7/75 |
| Regressions the reference also fails | 87 | 87 |

Exploratory only: breakage occurs mostly in unresolved runs (27 of 33 and 17 of 24 breakage runs).

## 9. Quality evaluator coverage and limitations

- **Validated on 3 of the 14 repositories** (the pilot's); unvalidated on the other 11. The results do not establish
  repository-wide quality.
- A2 samples at most 12 test files per task by a text match; mypy is off (frozen); static matching is heuristic; the
  final-response checks are pattern-based; no LLM judge; no composite score.
- Regression counts are dominated by a few runs (the largest: 514 and 341); runs-with counts are the steadier comparison.
- 2 missing bandit checks (section 7).

## 10. Experimental validity and remaining limitations

- **Power:** sized for a mean gain near +0.20 (power about 0.85); near +0.13 the design's power was about 0.55, so an
  effect of the observed size (+0.115) was expected to come out inconclusive often. The verdict reflects the study's
  resolution; it is not evidence of no effect.
- **Ceiling and floor:** 21 of 32 tasks have d = 0, most at 3/3 or 0/3 in both arms; this is why the mixed model is not
  estimable and why the CI is wide.
- **Heterogeneity:** the effect is concentrated in hidden-dependency renames (the family PRISM was developed on, Phases 3-3b),
  near zero elsewhere, slightly negative in deletions; families were not tested.
- **Seeds:** 3 per task at temperature 0.2 are not independent; identical transcripts were counted once.
- **Scope:** one model, Python only, 14 repositories; the PRISM arm was chosen on Phase 3b data (hence held-out tasks).
- **Environment:** the pilot ran on Python 3.12.3, the main study on 3.12.13 (pinned after `bd-signature-01`'s answer key
  was shown to depend on it).
- **Analysis choices fixed after the freeze but before reading the data** (`main_analysis.py` docstring): deduplication as
  the primary (it changed nothing), the bootstrap's seed, the mixed model's estimation method, the tasks-needed rule.

## 11. Final research conclusion

**The frozen decision is INCONCLUSIVE** (mean d +0.115, 95% CI [-0.010, +0.250]): the breadth study neither confirms
a practically meaningful gain from PRISM_GW_C across task families (no GO) nor rules one out (no NO-GO).

**Interpretation:** the point estimate favours PRISM_GW_C and its gain is concentrated in hidden-dependency renames, where
it is large; signature changes, moves and deletions show no gain. Its runs also left fewer new static problems and less
repository test breakage (descriptive, 3-of-14-repository validation). A decisive answer on breadth would need roughly
46 tasks at this effect size, or a family-specific question pre-registered as such. Nothing in this report changes
the frozen primary outcome or decision.
