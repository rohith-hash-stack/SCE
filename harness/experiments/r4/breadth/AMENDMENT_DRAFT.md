# The breadth study's amendment: the working draft (2026-11-29); frozen 2026-11-30 in `AMENDMENTS.md`

**Status:** **frozen on the user's approval, 2026-11-30**, as the breadth study's section of `AMENDMENTS.md`, which is
the frozen text where it and this draft differ (with the shard plan, the answer keys' sha256, the Python pin and the
admission re-run). The main cell is not pinned and no main-study run has been launched.

**Written since the pilot:** the pilot's results and the seed and ceiling decisions (section 4). **Still to write at the
freeze:** the pinned environment and the main-study cell; the final task file (with its `shards`) and its sha256
(`MAIN_FREEZE_PACKAGE.md` section 5).

## 1. Decisions already made by the user (2026-11-29)

| Decision | Detail | Where |
|---|---|---|
| Thresholds | **GO:** mean gain ≥ +0.10 and the 95% CI's lower bound > 0. **NO-GO:** the CI's upper bound < +0.10. **Inconclusive:** anything else | `DESIGN.md` section 8 |
| Departure 5 | delete tasks whose reference change binds the target's name again are excluded; bd-delete-02 replaced by bd-delete-10 | `TASKS.md` section 3 |
| Departure 6 | the rename prompts name the target by its kind (6 classes, 2 functions) | `TASKS.md` section 3 |
| Departure 1 (2026-11-30) | signature and move tasks exclude the six Phase 2 repositories (werkzeug, litestar, fastmcp, pydantic-ai, instructor, scrapy), keeping their targets unseen | `TASKS.md` section 3 |
| Departure 2 (2026-11-30) | signature and move tasks taken in `derive_tasks`' fixed order: repositories alphabetically, grep precision within each, not one precision order across the family | `TASKS.md` section 3 |
| Departure 3 (2026-11-30) | delete tasks taken by `gate_families`' seeded draw, seed 4401 (the delete miner records no grep precision) | `TASKS.md` section 3 |
| Departure 4 (2026-11-30) | task ids `bd-signature-NN`, `bd-move-NN`, `bd-delete-NN` (the tools reused Phase 2's and the sanity runs' ids) | `TASKS.md` section 3 |
| Gateway coverage | the narrower tracking on tasks such as bd-signature-03 is accepted; the final report documents gateway-tracked places against the static check's, neither hidden nor overstated | `GATEWAY.md` section 5 |
| Turn cap | 60 for both arms; every execution limit identical in both | `DESIGN.md` section 3 |
| The pilot | 6 development tasks × 2 arms × 1 seed | `PILOT.md` |
| **Final-state recording** | every run's final patch and tree hashes recorded, both arms, before the pilot is pinned (section 2) | `FINAL_STATE.md` |

## 1b. Decisions of 2026-11-29: the final-state record's limits (`FINAL_STATE.md` sections 7 and 9) and the primary outcome

| # | Decision | Implemented |
|---|---|---|
| 1 | Accepted: a per-run environment record, `final_state/<run>.env.json` (Python, **uv's version**, platform, install steps, `uv pip freeze`). uv is **not pinned**; its version is recorded. *Since 2026-11-30 (Option 1): the main and quality cells pin uv 0.13.10 and the task environments' Python to uv-managed CPython 3.12.13; the record adds `python_base_executable` (`AMENDMENTS.md` section 5a)* | `r4/final_state.py`, `r4/pyruntime.py` |
| 2 | Accepted: earlier attempts kept in `OUT/attempts/<run>.<n>/`, never overwritten or deleted | `r3/attempts.py` |
| 3 | Accepted: a run resumed after its loop is scored on its recorded final state, or refused; never on its start state | `r3/attempts.py`, `r3/runner.py` |
| 4 | Accepted: the primary counting rule (section 3) | `breadth/counting.py` |
| 5 | **Accepted (2026-11-29): Option A, test-based primary resolution.** The primary outcome is `score.resolved` on the run's final tree; an accepted `done` is not required. The secondary `resolved_and_completed` (`score.resolved` and an accepted `done`) and each arm's run endings are reported beside it, never in the primary count. Decision 4's counting rule unchanged | `breadth/DESIGN.md` sections 7–8, `breadth/counting.py`, `breadth/pilot_report.py` |
| 6 | **Accepted (2026-11-30): repository test breakage, option B.** The repository's own test suite after a run (the quality evaluation's A2: test files that no longer load, regressions, tests removed) is reported as a **separate descriptive quality finding, per arm**. No new outcome (no "resolved and the repository's tests load"); `score.resolved` and `resolved_and_completed` unchanged. Task-specific hidden-test resolution and the health of the repository's original suite are reported as distinct things. Pilot quality results are descriptive only (one seed per task and arm) | `breadth/QUALITY.md` section 3, `breadth/QUALITY_PILOT_REPORT.md` |
| 8 | **Accepted (2026-11-30): the pilot's ceiling effect**, as a pilot limitation (section 4). The 32 held-out tasks are kept; no task selection or definition changes because of the 6 development tasks | section 4; `DESIGN.md` section 10 |
| 9 | **Accepted (2026-11-30): 3 seeds** (401, 402, 403): 32 tasks × 2 arms × 3 = 192 runs, 8 shards of 24, as the pre-registered seed rule selected; the power assumptions unchanged | section 4; `DESIGN.md` sections 6 and 8 |
| 7 | **Accepted (2026-11-30): the quality evaluator is frozen before any main-study result is unblinded.** The freeze covers the quality evaluation only (its code, tool lock, rules, settings and methodology), not the main experiment; a later correction is a protocol deviation, recorded with its reason and assessed impact before results are interpreted | `breadth/QUALITY_FREEZE.md`, `breadth/QUALITY_FREEZE.json` |

## 2. Final-state recording, for a later secondary evaluation

**What:** `--record-final`, in both arms, writes each run's start patch, final patch and their tree hashes to
`OUT/final_state/` after the agent's loop ends (`r4/final_state.py`; `breadth/FINAL_STATE.md`).

**Why:** the runner discards each worktree after scoring. The offline quality evaluation the user has asked to
consider (functional regressions beyond the scored tests, scope, newly introduced static, type, lint and security
findings, execution quality) needs the code each run left behind, compared with its start. Rebuilding it from
transcripts would depend on replaying every tool exactly.

**What it does not change:**
- what the model sees, or anything during the run: the record is made after the loop, through a temporary index,
  outside the worktree;
- the primary outcome (task resolution), the score files and the analyses, which never read `final_state/`;
- either arm more than the other: the flag is the same in both.

**Validated before the pilot's cell is pinned** (`FINAL_STATE.md` section 5): unit tests; the same 30 dry runs with
and without the record (score files and summaries identical; transcripts identical apart from a run-to-run difference
in failing test output that a no-record control reproduces); every record rebuilt to its recorded trees and re-scored
to its recorded score.

**The quality evaluation** was designed separately, with exactly the same criteria for both arms, measuring newly
introduced problems only, with no combined score, as a secondary, descriptive evaluation; built and validated on the
pilot's development data (`QUALITY.md`, `QUALITY_PILOT_REPORT.md`); and **frozen** (decision 7, `QUALITY_FREEZE.md`)
before any main-study result exists. It is not an outcome and enters no analysis of section 3 or `DESIGN.md`
section 8. No quality result is ever shown to either arm during a run. Its integration into the main study's
workflow (a separate CPU-only stage after each shard) is prepared, not pinned.

## 3. Counting runs in the primary analysis (accepted by the user, 2026-11-29)

**The unit:** the planned runs, the task file's `shards` (task, seed, arm): 192 in the main study. **Each counts exactly
once,** at its last permitted attempt (`breadth/counting.py`).

| A planned run | Primary (resolved?) | Sensitivity analysis |
|---|---|---|
| has a score file, outcome not `error` | the score's `resolved` | the same |
| outcome `error` (the model call failed inside the loop) | **not resolved** | left out |
| no score file after the permitted re-run: an infrastructure death, a session cut, a refused resume, never started | **not resolved** | left out |

The same rule in both arms.

**Attempts and retries:**
- **The permitted attempts:** the first, and one re-run: the cell's existing re-run of a run without a score file when
  the cell is run again. **No automatic retry exists or is added.**
- A re-run's earlier attempt is kept in `attempts/<run>.<n>/` (`rerun`); a third model attempt is listed as a protocol
  deviation, and its result still counts.
- A **resume** (a run whose loop finished, scored from its recorded final state after its scoring stopped) is not a
  new attempt: the loop is not run again. Resumed runs are listed (`resumed` in the score file).

**Reported with the primary result:** per arm, the runs scored, `error` and missing, each with its reason; the re-runs,
resumes and deviations; the tasks left out of the sensitivity analysis because no run of an arm remained.

**The per-task difference** is computed as `DESIGN.md` section 8 states, from these per-run values: in the primary
analysis over each arm's planned runs; in the sensitivity analysis over the runs left in.

**Resolution: what counts as resolved** (decision 5, Option A, accepted by the user 2026-11-29). The question was
open until then and is recorded here as it was settled:
- **The primary outcome is `score.resolved`** (`DESIGN.md` section 7): the final tree passes every scored test, with the
  target absent for a deletion and the static check complete for a rename, signature or move task. **An accepted
  `done` is not required.** Each planned run is counted under the rule above: an `error` or still-missing run is not
  resolved, whatever its tree.
- **The secondary `resolved_and_completed`** is `score.resolved` **and** a `done` the runner accepted (the runner's own
  `outcome == "resolved"`, R3's convention). Reported per arm and task beside the primary, with each arm's run endings
  (done accepted, turn cap, budget, `stuck_done`, error, missing); it never enters the primary count or d_t.

**Why the two are reported separately:**
- **Comparability.** `score.resolved` is the definition every R4 pre-registration used (Phase 2, Phase 3, POC 1 and
  POC 2, through `rebaseline_report.go_no_go`). Requiring `done` would have changed POC 2's PRISM_LSP verdict: 3 hidden
  solves against BASELINE_LSP's 2, not 6.
- **The research question** is whether PRISM raises task resolution, i.e. a correct repository. Knowing when to stop
  is a second construct, measured by the secondary.
- **An unintended bias against PRISM_GW_C under the other definition.** A `done` must pass the done gate in every arm,
  and in PRISM_GW_C also the gateway, which tracks places in test files. The scorer replaces the scored test files with
  the developer's before scoring (`restore_scored_tests`), in 27 of the 32 tasks' visible test files, while the gate
  and the gateway see the agent's own (23 tasks have gateway places in test files). So a correct tree can have its
  `done` refused for places the scorer never checks, more often in the arm with the extra check.
- **How often they differ.** A resolved tree without an accepted `done`: 13 of 45 POC 2 runs (all at the turn cap),
  178 of 800 in Phase 2, 1 of 80 in Phase 3b. An accepted `done` on a tree that is not resolved: 26 of 700 in the
  re-baseline, none since Phase 2.

**What did not change:** `runner.score` and `runner.outcome`; the counting rule (decision 4); the tasks, the arms, the
model settings, the flags and the limits.

## 4. The pilot's results and the decisions taken on them (user, 2026-11-30)

**The pilot** (`PILOT.md`; `reports/r4/breadth_pilot_report.json`, code `562e977b`): 6 development tasks × 2 arms ×
seed 400 = 12 runs, 12 of 12 with score files; health passed (0 infrastructure deaths, 0 parse errors); 6.1 minutes a
run (1.22 run hours). Development tasks: they never count toward the primary result.

| | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| `score.resolved` (primary, counting rule) | 5 of 6 | 6 of 6 |
| `resolved_and_completed` (secondary) | 4 of 6 | 5 of 6 |

**The ceiling effect (decision 8, accepted as a pilot limitation).** 5 of the 6 development tasks were resolved by
both arms (p3-hidden-15, p2-signature-01, p2-move-01, r4s-delete-08, r4s-delete-09; only p3-hidden-03 differed), so
the pilot could distinguish the arms on one task at most. This is an observation about six development tasks, already
run in earlier phases, with one seed; it is **not** evidence that the main study will show the same ceiling, nor an
estimate of the effect size or of the main study's outcome. **The 32 held-out tasks are kept unchanged:** no task is
reselected or redefined because of the pilot, which would make the selection depend on observed outcomes. The
held-out tasks span 4 families and 14 repositories, none run by any model, and are intended to give the broader
differentiation the pilot could not; whether they do is for the main study to show, and the per-family results and
the share of tasks with the same outcome in both arms will be reported.

**The seeds (decision 9).** The pre-registered rule (`PILOT.md` section 4; `DESIGN.md` section 8): `dup` = 0.056
(Phase 3b's runs of p3-hidden-15 and p3-hidden-03 in the two arms: 2 repeated transcripts in 36 runs after each
group's first). Power of 32 tasks × 3 seeds at delta 1.2, sd_task 1.5 (4,000 simulated studies, rng seed 20261129):
**0.885** (sd_effect 0.5) and **0.806** (sd_effect 1.0); both ≥ 0.80, so the rule selects **3 seeds**. The 0.806 is
about one simulation standard error above the threshold. The sensitivity at sd_task 2.0, not part of the rule, gives
0.756–0.842 with 3 seeds and 0.894–0.96 with 5: five seeds would add power under higher variance, but the sensitivity
does not override the pre-registered rule. **Retained: 3 seeds (401, 402, 403), 32 tasks × 2 arms × 3 = 192 runs,
8 shards of 24.** The power assumptions are unchanged.

**The quality evaluation of the pilot** (`QUALITY_PILOT_REPORT.md`; decisions 6 and 7): descriptive only.
