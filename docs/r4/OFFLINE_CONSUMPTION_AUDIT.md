# Offline consumption audit of the breadth study's 192 runs (2026-12-03)

**Read-only:**
- no model call, no run;
- no frozen artifact, score, task, answer key or configuration changed;
- the breadth verdict stays **INCONCLUSIVE**.

**Inputs:**
- the frozen turn logs `reports/r4/breadth_shard*/*.jsonl`;
- the recorded final states;
- `reports/r4/retrospective_audit/{failure_attribution,run_features}.json`;
- the answer keys (read only);
- scratch clones of the task repositories at each task's start commit.

**Script and data:** `docs/r4/consumption_audit/consumption_audit.py` and `audit.json`. The leakage and turn-use counts
below were computed with inline read-only queries over the same files.

**Labels:**

| Label | Meaning |
|---|---|
| **[F]** | verified count from the recorded data |
| **[A]** | approximation in the measurement |
| **[I]** | interpretation |

All data are harness **V1**. V2's changes (R1, R5 and the others) were not active in these runs.

## Summary

| Question | Answer |
|---|---|
| 1. Are the 28 "seen but unedited" runs a salience problem or skipping? | **Mostly neither: they ran out of turns.** 79% of the files left unfinished had been **edited or read at those lines** (not salience). All 28 hit the 60-turn cap, with **43% of their turns wasted** on refused repeats (33%) and failed edits (10%); in 28 of 28, wasted turns exceeded the places left |
| 2. Would a repository example have shown the right idiom on the 19 "wrong behaviour" runs, and would it leak? | **No verbatim example and no leakage:** no task's distinctive fix exists elsewhere in its repository (only imports and boilerplate). These runs also ran out of turns (18 of 19), with 27% of turns refused repeats. Idea 2's headroom here is **unestablished** |
| 3. Signature changes: shapes missing, ignored or wrong? | **Not missing.** The −0.04 is **one run** lost to 21 failed edits (`bd-signature-05`, PRISM, seed 402). Six of the 7 unresolved signature runs are `bd-signature-07` (a known answer-key defect; 0/3 both arms), whose remaining places were in lines the agent **read and edited** |
| 4. Which feedback forms are followed? | **Generic refusals are almost never followed:** the next call repeats the refused call 85–92% of the time. `stall`: 34%. Place-specific items: ≈ 98–100% (timing confound). One failing test shown is fixed more often than several (PRISM 0.56 vs 0.22; BASELINE 0.64 vs 0.50) |
| 5. Do loops start when the context is crowded? | **No (falsified at this granularity).** Onset at a median of 29% of the window, never above 75%, no stubbing; onset prompts were **not** larger than matched turns in runs that didn't loop |
| 6. What did INJECTED and PRISM_ONLY find? | **Pre-packed context did not help:** INJECTED −0.020 against BASELINE, −0.050 against PRISM, and the most tokens. PRISM_ONLY +0.045, not significant (`harness/experiments/r4/PHASE2_RESULTS.md`, 800 runs) |

**[I] Overall:** the dominant addressable failure is **lost turns**: repeated refused calls, then failed edits. It is not missing information, poor salience, missing idioms or crowded context. Text-only nudges (refusal notes) are ignored about 9 times in 10.

## 1. Salience vs skipping: the 28 `discovered_not_completed` runs

**Operational definitions:**

| Category | Definition | Counts as |
|---|---|---|
| **EDITED** | an applied edit to the file, yet the place was left | skipped (worked there) |
| **READ** | a read whose **shown** range (parsed from the logged output header, cuts included) covered a line with the target name | skipped (examined) |
| **LISTED** | an explicit list item: the gateway's pending places (PRISM), or the baseline's own `find_references` coverage after it queried the target | salience gap |
| **GREP-ONLY** | only in a text-search result; the agent's exact `grep`/`prism_search` replayed on the start tree, first 200 lines as the tool | salience gap |
| **NONE** | no exposure found | — |

**[A] Approximations:**
- a place's lines are taken in the final tree, so earlier edits may shift them;
- greps are replayed on the start tree, not the tree at the moment of the call;
- "LISTED" for the baseline uses the audit's start-state coverage.

**[F] Results** (57 files with places left, 139 places):

| Category | Files | Places |
|---|---|---|
| EDITED | 35 | 79 |
| READ | 10 | 29 |
| LISTED | 4 | 20 |
| GREP-ONLY | 7 | 9 |
| NONE | 1 | 2 |

- **Exposure:** 45 of 57 files (79%) and 108 of 139 places (78%) were edited or read.
- **Arms:** 19 BASELINE_LSP and 9 PRISM_GW_C runs.
- **By arm:** the salience-gap files were mostly baseline grep-only cases: `bd-move-02` seed 401's three preconf modules; `p3-hidden-11`'s test file, twice; `p3-hidden-05`'s `server.py`.

**[F] Where the turns went in these 28 runs** (1,680 turns):

| Turn type | Turns | Share |
|---|---|---|
| refused repeat calls | 554 | 33% |
| applied edits | 431 | 26% |
| reads | 293 | 17% |
| searches | 170 | 10% |
| **failed edits** | 163 | 10% |
| test runs | 34 | 2% |
| other | 26 | 2% |
| parse errors | 9 | 1% |

- **All 28 runs ended at the turn cap.**
- **Wasted turns** (refused + failed edits + parse errors): median 26.5 per run, against a median of **4** remaining places per run.
- In **28 of 28** runs the wasted turns exceeded the remaining places.
- The last exposure to the unfinished files was often at turns 55–60.

**[I] Reading:**
- "Seen but unedited" is overwhelmingly **turn exhaustion**: the agents were still working in those files when time ran out.
- Better salience addresses about 1 in 5 of the files.
- Recovering wasted turns addresses all 28 runs, if recovered turns go to the pending edits. That is not guaranteed.

## 2. The 19 `incorrect_repair` runs: idioms and leakage

**[F] The runs:**
- **Tasks:** `bd-move-02` 5, `bd-delete-05` 4, `bd-delete-07` 3, `bd-delete-08` 3, `bd-move-03` 2, `bd-delete-01` 1, `p3-hidden-11` 1.
- **Arms:** 12 BASELINE_LSP, 7 PRISM_GW_C.
- **Turn cap:** 18 of 19 ended at the cap.
- **Co-occurring causes:**

  | Cause | Runs |
  |---|---|
  | failing tests shown and not fixed (`feedback_not_effective`) | 13 |
  | `premature_done_attempt` | 13 |
  | `tool_use_failure` | 11 |
  | no test run after the last edit | 4 |
  | failing test hidden from the agent | 2 |

- **Turns** (1,102 in total): refused repeats **27%**; applied edits 20%; test runs 4%; failed edits 3%. Median 15 wasted turns per run.

**[F] Leakage and verbatim-idiom check.** For each task, I searched the task's start tree for the answer key's distinctive added lines (≥ 20 characters, not comments, not re-added old lines), outside the files the answer key changes:

| Task | Distinctive new lines | Also present elsewhere |
|---|---|---|
| bd-move-02 | 18 | 1 (`from __future__ import annotations`) |
| bd-delete-05 | 68 | 1 (an import) |
| bd-delete-07 | 36 | 5 (generic parser method signatures in `parser.py`, `snowflake.py`, `clickhouse.py`) |
| bd-delete-08 | 21 | 0 |
| bd-move-03 | 6 | 1 (`from __future__ import annotations`) |
| bd-delete-01 | 125 | 11 (imports and boilerplate) |
| p3-hidden-11 | 22 | 0 |

**[I] Reading:**
- **No answer leakage:** no task's distinctive fix exists elsewhere.
- **No verbatim idiom to anchor on:** only `bd-delete-07` has a structural analogue, the base parser's methods.
- **The failures sit inside loop-heavy, turn-capped runs** with visible test failures left unfixed. Their limit is consumption, not missing examples.
- Whether a *structural* (non-verbatim) example would help needs a judged review per task. Idea 2's headroom on this task set is **not established**.

## 3. Signature changes

| Run | What happened |
|---|---|
| `bd-signature-05`, PRISM, seed 402 | the only signature run PRISM lost relative to baseline (20/24 vs 21/24): 21 failed edits (a streak of 9), no test run, turn cap. Places in `typeddicts.py` were **read and edited** |
| `bd-signature-07`, 6 runs, both arms | a known answer-key defect (9 unrelated `session.error` calls rewritten; `task_scorer_artifact`). The remaining places in `metadata.py`/`dependency_groups.py` were **read at those lines and edited** in every run (PRISM: 2 places never in PRISM's list, untyped receiver, `incomplete_discovery`) |

**[I] Reading:**
- On this task set, call-site shapes were **not missing**: the agents had them in view.
- The family's −0.04 is one run lost to edit mechanics.
- Idea 1 (contract slices) shows **no measurable headroom here**. It could still matter on signature tasks with less visible call sites, which would need new tasks to test.

## 4. Feedback follow-through by form (all 192 runs)

**"Followed":**
- for gate, gateway and test feedback: an edit attempt within the next 3 turns on a file the feedback named (or any edit, if none was named);
- for refusals: the next call differs from the refused call;
- for test failures: "fixed later" means a later test run no longer shows them.

**[F] Results:**

| Form | Arm | n | Followed | Fixed later |
|---|---|---|---|---|
| refusal (generic text) | BASELINE_LSP | 714 | **0.15** | — |
| refusal (generic text) | PRISM_GW_C | 528 | **0.08** | — |
| gateway `stall` (generic plus up to 5 places) | PRISM_GW_C | 277 | 0.34 | — |
| gateway `stall`, one place | PRISM_GW_C | 4 | 0.75 | — |
| gateway worklist, several places | PRISM_GW_C | 794 | 0.99 | — |
| gateway worklist, one place | PRISM_GW_C | 79 | 1.00 | — |
| gateway `exact_fix`, one place | PRISM_GW_C | 54 | 0.98 | — |
| gate rejection, one problem | BASELINE_LSP / PRISM_GW_C | 8 / 8 | 0.50 / 0.50 | — |
| tests, one failure shown | BASELINE_LSP / PRISM_GW_C | 25 / 27 | 0.64 / 0.78 | **0.64 / 0.56** |
| tests, several failures shown | BASELINE_LSP / PRISM_GW_C | 18 / 9 | 0.67 / 0.33 | **0.50 / 0.22** |

**[A] Timing confound:** worklists and `exact_fix` are emitted right after an edit, while the agent is already working in that file. Their near-total follow-through is partly timing. Refusals have no such advantage.

**[I] Reading:**
- **A refused call is re-issued at once 85–92% of the time.** More refusal text is unlikely to help, consistent with the smoke test's 42- and 35-refusal loops under V2's refusal and recovery-note wording.
- An intervention that does not depend on the agent heeding text (re-sampling, V3) is better supported than one that does.
- **For test feedback,** a single failure is fixed more often than several. That supports feedback shaping (one item at a time) for test results. The samples are small.

## 5. Loop onset vs context volume

**[F] The 45 runs with a ≥ 5-refusal streak** (27 BASELINE_LSP, 18 PRISM_GW_C):
- **Onset:** median turn 31; prompt before onset median 5,971 tokens = **29% of the 20,480-token window** (IQR 5,042–7,974); **0** onsets above 75% of the window; **0** stubbed outputs before onset.
- **Against matched control turns** (same arm, turn ± 2, runs without a loop): onset minus control median prompt = **−322 tokens** (IQR −1,652 to +425). The onset prompt was larger in only 19 of 45.
- **Against the run's own previous 10 turns:** median +404 tokens (an ordinarily growing history).
- **What was repeated at onset:** `prism_read` 14, `read_file` 12, `grep` 11, `edit_file` 8.

**[I] Reading:**
- **The context-volume hypothesis is not supported:** loops begin in an uncrowded, unstubbed context.
- They begin mostly on **re-reads and re-searches**.
- Neither context packing (idea 3) nor more pruning is indicated as a loop remedy.

## 6. Prior experiments: INJECTED and PRISM_ONLY

**[F]** From `harness/experiments/r4/PHASE2_RESULTS.md` (20 tasks × 10 seeds × 4 arms = 800 runs):

| Arm | vs BASELINE | 95% CI | Tokens per run |
|---|---|---|---|
| PRISM | +0.030 | −0.070 to +0.155 | 121K |
| INJECTED (PRISM context retrieved by the harness and prepended to the task; `r4/inject.py`) | **−0.020** | −0.135 to +0.120 | **165K**; hit the 300K budget in 11 of 200 runs |
| PRISM_ONLY (PRISM tools without `grep` and `read_file`) | +0.045 | −0.035 to +0.165 | 112K |

INJECTED vs PRISM: −0.050 (−0.135 to +0.030). That study also found "renames fail by running out of turns, not by missing places". This audit finds the same pattern in the breadth study.

**[I]** Pre-packed context has already been tried, cost the most tokens, and did not help. Idea 3 should not be pursued without a mechanism that differs materially from INJECTED.

## 7. Implications for the four ideas and the V3 choice

| Idea | Evidence here | Status **[I]** |
|---|---|---|
| 4. Feedback shaping | refusal text ignored about 9 times in 10; one test failure fixed more often than several; place-specific items followed (timing confounded) | **supported for test and gate feedback; not for loops** (text does not stop loops) |
| 1. Contract slices | signature shapes were in view; −0.04 is one run lost to failed edits | **no headroom on this task set** |
| 2. Pattern anchors | no verbatim analogue, no leakage; the failing runs are turn-capped and loop-heavy | **unestablished**; needs a judged structural-analogue review before building |
| 3. Context envelopes | loops not tied to context volume; INJECTED −0.020 at the most tokens | **not supported** |
| Lost turns (loops, failed edits) | 43% of turns in the 28 runs; 27–33% refused repeats; all capped | **the largest headroom.** Supports the V3 re-sampling candidate (does not rely on heeding text); failed edits are partly addressed by R5, already in V2 and measured by H1 |

**[I] For the controlled-study design** (`docs/r4/NEXT_CONTROLLED_STUDY_DESIGN_PROPOSAL.md`):
- the evidence favours **re-sampling** as the V3 candidate over text-based recovery shaping;
- test-feedback shaping is a reasonable **later** harness candidate.

PRISM's distinct value remains discovery (rename evidence). None of the repair ideas shows established headroom on this task set.

## Limitations

- **V1 data only.** V2 (R1 re-show and note, R5 categories and `edit_lines`) may change the failed-edit and refusal shares; the smoke test suggests loops persist.
- **One model** (devstral-small-2 24B, temperature 0.2). Consumption limits may differ for stronger models.
- **Small samples** for gate feedback and test-failure forms.
- **Associations, not effects.** "Followed" counts are associations with timing confounds; wasted turns ≥ remaining places shows capacity, not that recovered turns would be used well.
- **Output heads:** logged outputs are 300 characters, so place-level line positions are approximate.
