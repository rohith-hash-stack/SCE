# The breadth study's amendment: DRAFT, not frozen (2026-11-29)

**Status:** a draft. It becomes the breadth study's section of `AMENDMENTS.md` only with the user's explicit approval,
after the pilot's report. Nothing here is frozen; the main study (192 runs) is not authorized.

**Sections still to write after the pilot:** the pilot's results; the seed decision (`PILOT.md` section 4); the pinned
environment and the cell; the final task file's sha256 at the freeze.

## 1. Decisions already made by the user (2026-11-29)

| Decision | Detail | Where |
|---|---|---|
| Thresholds | **GO:** mean gain ≥ +0.10 and the 95% CI's lower bound > 0. **NO-GO:** the CI's upper bound < +0.10. **Inconclusive:** anything else | `DESIGN.md` section 8 |
| Departure 5 | delete tasks whose reference change binds the target's name again are excluded; bd-delete-02 replaced by bd-delete-10 | `TASKS.md` section 3 |
| Departure 6 | the rename prompts name the target by its kind (6 classes, 2 functions) | `TASKS.md` section 3 |
| Gateway coverage | the narrower tracking on tasks such as bd-signature-03 is accepted; the final report documents gateway-tracked places against the static check's, neither hidden nor overstated | `GATEWAY.md` section 5 |
| Turn cap | 60 for both arms; every execution limit identical in both | `DESIGN.md` section 3 |
| The pilot | 6 development tasks × 2 arms × 1 seed | `PILOT.md` |
| **Final-state recording** | every run's final patch and tree hashes recorded, both arms, before the pilot is pinned (section 2) | `FINAL_STATE.md` |

## 1b. Decisions of 2026-11-29 on the final-state record's limits (`FINAL_STATE.md` sections 7 and 9)

| # | Decision | Implemented |
|---|---|---|
| 1 | Accepted: a per-run environment record, `final_state/<run>.env.json` (Python, **uv's version**, platform, install steps, `uv pip freeze`). uv is **not pinned**; its version is recorded | `r4/final_state.py` |
| 2 | Accepted: earlier attempts kept in `OUT/attempts/<run>.<n>/`, never overwritten or deleted | `r3/attempts.py` |
| 3 | Accepted: a run resumed after its loop is scored on its recorded final state, or refused; never on its start state | `r3/attempts.py`, `r3/runner.py` |
| 4 | Accepted: the primary counting rule (section 3) | `breadth/counting.py` |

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

**The quality evaluation itself is not part of this study's pre-registration yet.** It will be designed separately,
with exactly the same criteria for both arms, measuring newly introduced problems only, with no combined score, as a
secondary evaluation; built and validated on development data; and frozen before the main study's results are
unblinded. No quality result is ever shown to either arm during a run.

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

**For the user's decision before the freeze (not changed here):** `DESIGN.md` section 7 names the primary outcome as
`score.resolved`; the runner's `outcome` counts a run as resolved only if it also called `done`. They differ for a
run whose tests pass but which did not end with `done` (blocked by the gateway, or at the turn cap): one of the
pilot's admission dry runs (r4s-delete-09's half-done script, `score.resolved` true, outcome `stuck`) is such a case.
`counting.py` follows `DESIGN.md` as written.
