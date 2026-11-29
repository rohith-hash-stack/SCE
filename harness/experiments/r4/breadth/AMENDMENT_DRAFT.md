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

## 1b. Decisions pending (`FINAL_STATE.md` section 7)

| # | Question | Proposal | Status |
|---|---|---|---|
| 1 | A per-run environment record | `final_state/<run>.env.json` (Python, uv, platform, install steps, `uv pip freeze`), recording only; optionally pin uv in the cell | for the user, before pinning |
| 2 | Earlier attempts of a re-run run | kept in `OUT/attempts/<run>.<n>/`, never overwritten or deleted; recording only | for the user, before pinning |
| 3 | A run resumed after its loop finished but before its score file | scored on its recorded final state, never on the start state; with no record, an error | for the user, before pinning |
| 4 | How `error` and missing runs count in the primary | each planned run once, at its last attempt; `error` or missing = not resolved, both arms; at most the existing one re-run; a sensitivity analysis without them | for the user, before the freeze |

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
