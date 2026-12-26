# V2 breadth run: BASELINE vs PRISM, against V1

**Scope.** The frozen V2 harness, run on the V1 breadth design: 32 tasks × {BASELINE_LSP, PRISM_GW_C} × seeds
401–403 = 192 runs, on 8 Kaggle shards (`kaggle/r4_v2_breadth_cell.py`).

**Pinned configuration**

| Item | Value |
|---|---|
| Code | `6518539d` (trees: src `8948c741`, harness `f8e5a629`) |
| Configuration sha | `f5ebbe4d…af67a` |
| Model | `devstral-small-2:24b-instruct-2512-q4_K_M` |
| Tools | raw tools |
| Sampling | temperature 0.2 |
| Limits | 60-turn cap, 1M-token budget, `NUM_CTX` 20480 |

**What was held fixed.** V2's code, prompts and harness parameters were not changed, and no V3 code ran.

**Comparison.** V1 is the frozen breadth run (`394b44f3`, `reports/r4/breadth_shard1..8/`): the same 192
task × arm × seed cells.

**Analysis code.** `docs/r4/v2_report/v2_report.py` reuses the frozen analysis modules unchanged and only redirects
their input and output paths:
- `main_analysis.py` for resolution;
- `retrospective/run_features.py` and `attribution.py` for causes;
- the loop metrics of `LOOP_NODES_WITH_CODE.md` for loops.

Re-run on V1, the same pipeline reproduces all 192 frozen V1 primary causes with 0 differences
(`docs/r4/v2_report/v1_check.json`).

**Outputs**

| Output | Path |
|---|---|
| Resolution analysis | `docs/r4/v2_report/main_analysis/` |
| Cause attribution | `docs/r4/v2_report/attribution/` |
| Loop metrics (V1 and V2) | `docs/r4/v2_report/loops.json` |

## 0. Run integrity

- **Completeness.** All 192 runs are scored: 96 per arm, 0 errors, 0 missing, 0 protocol deviations, 0 resumed runs.
  Infrastructure deaths: 0 in every shard.
- **Shard 8 failed its health check.** Parse errors were **6.0 %** of turns (49 of 846) against the 2 % limit.
  - 48 of the 49 come from one run, `p3-hidden-14__BASELINE_LSP__403`. From turn 8 to turn 60, the model kept emitting
    the same `edit_lines` / `edit_file` call with broken JSON quoting: an unescaped `"` inside a docstring code fence
    (`{title="format_as_xml_example.py" lint="skip"}`). The run ended stuck.
  - V1's run in that cell had 0 parse errors.
  - Across all 192 V2 runs the rate is 0.83 % (61 of 7,306 turns), or 0.18 % without that run.
  - The failure is model behaviour, not infrastructure, and the shard was **accepted as-is by decision**.
  - The cell stopped before writing `progress.json`. For the frozen integrity check, the analysis uses a `progress.json`
    built from the shard's own `environment.jsonl`: same commit `6518539d`, config `f5ebbe4d…`. It is recorded in
    `main_analysis/synthesized_progress.json`; the results folder itself was not written.
- **Shard 7 ran in two Kaggle sessions at once.** One of them was started by mistake in place of shard 8. Both ran the
  pinned config; their final states differ only on the 6 `bd-delete-08` runs both executed. All 6 outcomes are the
  same in both (5 stuck, `PRISM_GW_C__403` resolved). The branch head (the later session's 24/24) is used.
- **Parse errors by arm**

  | Arm | V1 | V2 |
  |---|---|---|
  | BASELINE | 8 / 3,801 turns | 59 / 4,129 turns |
  | PRISM | 14 / 2,839 turns | 2 / 3,177 turns |

## 1. Resolution: overall and per family

Counts are resolved runs out of 24 per family and out of 96 per arm. d = the paired task-level difference in resolved
share, PRISM − BASELINE, deduplicated, with a 95 % CI.

**By family**

| Family | BASELINE V1 → V2 (Δ) | PRISM V1 → V2 (Δ) | d (V1) | d (V2) |
|---|---|---|---|---|
| rename_hidden | 9 → 6 (−3) | 21 → **24** (+3) | +0.50 [0.08, 0.83] | **+0.75 [0.50, 0.96]** |
| signature | 21 → 20 (−1) | 20 → 18 (−2) | −0.04 [−0.13, 0.00] | −0.08 [−0.21, 0.00] |
| move | 19 → 19 (0) | 21 → 21 (0) | +0.08 [0.00, 0.25] | +0.08 [0.00, 0.25] |
| delete | 15 → 12 (−3) | 13 → 13 (0) | −0.08 [−0.17, 0.00] | +0.04 [0.00, 0.13] |

**Overall**

| | V1 | V2 | Δ |
|---|---|---|---|
| BASELINE resolved | 64 / 96 | 57 / 96 | **−7** |
| PRISM resolved | 75 / 96 | 76 / 96 | **+1** |
| Paired d (primary) | +0.115 [−0.010, 0.250] | **+0.198 [0.063, 0.333]** | +0.083 |
| Frozen decision rule | INCONCLUSIVE | **GO** | |
| Tasks with d > 0 / d < 0 / d = 0 | 7 / 4 / 21 | 9 / 2 / 21 | |
| Resolved-and-completed: BASELINE / PRISM | 57 / 71 | 45 / 71 | −12 / 0 |
| Tasks never resolved: BASELINE / PRISM | 7 / 6 | 11 / 5 | |
| Mean turns: BASELINE / PRISM | 39.6 / 29.6 | 43.0 / 33.1 | +3.4 / +3.5 |

The secondary outcome is resolved-and-completed (descriptive only): V2 d = +0.271 [0.115, 0.427].

**What this means.** The gap between the arms widened, from +11 runs to +19, and the frozen rule now returns GO. But
almost all of the widening is **BASELINE getting worse under V2**: 7 fewer resolved, and 12 fewer
resolved-and-completed.
- The losses are in rename_hidden (−3) and delete (−3).
- PRISM is flat overall (+1). It gained 3 in rename_hidden, where it now resolves 24/24, and lost 2 in signature.

V2 did not lift either arm's overall resolution rate; it held PRISM and hurt BASELINE.

## 2. Surviving loops (types A–D) and R5's effect on B/C

**Definitions.**
- **Wasted turn:** a refused repeat (`loop_refused`) or a failed edit.
- **Looping run:** one whose longest unbroken wasted streak is at least 5.
- **Loop type:** taken from that longest streak, first that applies:
  - C, broken file or no-op edit;
  - B, failing edit;
  - A, re-reading;
  - D, search.

**Loop types**

| | BASELINE V1 | BASELINE V2 | PRISM V1 | PRISM V2 | All V1 | All V2 |
|---|---|---|---|---|---|---|
| Looping runs | 27 | **36** | 18 | **22** | 45 | **58** |
| A (re-read) | 8 | 10 | 15 | 19 | 23 | 29 |
| B (failing edit) | 4 | 8 | 3 | 1 | 7 | 9 |
| C (broken file / no-op edit) | 2 | 1 | 0 | 0 | 2 | 1 |
| D (search) | 13 | 17 | 0 | 2 | 13 | 19 |
| Wasted turns | 971 | 1,230 | 701 | 876 | 1,672 | 2,106 |

**Longest wasted streak in looping runs**

| | V1 | V2 |
|---|---|---|
| BASELINE, median / max | 19 / 41 | 21.5 / 45 |
| PRISM, median / max | 27 / 42 | 32.5 / 48 |
| All, median / max | **21 / 42** | **28 / 48** |

**How much R5 removed B and C: it did not.**
- B + C looping runs went from 9 to 10 overall:
  - BASELINE 6 → 9 (B 4 → 8, C 2 → 1);
  - PRISM 3 → 1.
- Only C (broken file) fell, from 2 to 1.
- R5 changed *which* edit fails, not *how often*:

  | Edit outcome | BASELINE V1 → V2 | PRISM V1 → V2 |
  |---|---|---|
  | Edit calls | 1,658 → 1,722 | 1,310 → 1,346 |
  | `edit_file` "text … not found" | 176 → 80 | 112 → 28 |
  | `edit_file` "occurs N times" | 71 → 35 | 58 → 21 |
  | `edit_lines` mismatch + stale (new in V2) | — → 151 | — → 171 |
  | Gateway "not applied" | 0 → 0 | 22 → 33 |
  | **Failed, excluding refused repeats** | **253 (15.3 %) → 270 (15.7 %)** | **192 (14.7 %) → 253 (18.8 %)** |
  | Refused repeated edits | 103 → 232 | 73 → 43 |

**A new loop shape outside A–D.** It is the shard-8 run in section 0: 48 consecutive turns of the same malformed (unparsable)
tool call. Those turns are neither refused nor failed edits, so the A–D definition does not count them as wasted. One
other V2 run, `bd-delete-01__BASELINE_LSP__402`, had 6 parse errors. V1 had no run with 5 or more.

**What survived.** Every loop type survived, and the loops got longer and more frequent:
- re-reading (A) dominates PRISM: 19 of its 22 looping runs;
- search (D) dominates BASELINE: 17 of 36;
- failing edits (B) doubled in BASELINE.

## 3. Repeating the same call right after a refusal

For every refused turn: is the next turn the identical call (same tool and arguments)? Counts are same-call next /
refusals.

| Tool | BASELINE V1 | BASELINE V2 | PRISM V1 | PRISM V2 |
|---|---|---|---|---|
| **All tools** | 610/714 **85.4 %** | 847/955 **88.7 %** | 488/528 **92.4 %** | 599/654 **91.6 %** |
| `prism_read` | — | — | 417/444 93.9 % | 496/542 91.5 % |
| `read_file` | 236/276 85.5 % | 167/212 78.8 % | 10/11 90.9 % | 17/20 85.0 % |
| `grep` | 308/336 91.7 % | 468/510 91.8 % | 0/1 | 47/49 95.9 % |
| `edit_file` | 66/101 65.3 % | 122/134 91.0 % | 61/72 84.7 % | 39/40 97.5 % |
| `edit_lines` (new in V2) | — | 90/97 92.8 % | — | 0/3 |
| `run_tests` | 0/1 | 0/2 | — | — |

V2's refusal (R1's re-shown pinned answer) did not break the repeat. The immediate-repeat rate stayed in V1's 85–92 %
band: 88.7 % for BASELINE and 91.6 % for PRISM. Refusals rose as well: 714 → 955 for BASELINE and 528 → 654 for PRISM.

Repeats after an `edit_file` refusal rose sharply: 65 % → 91 % for BASELINE and 85 % → 98 % for PRISM. Only
BASELINE's `read_file` improved, by about 7 points.

## 4. Turn-cap exhaustion among unresolved runs

These are unresolved runs that hit the 60-turn cap, by primary cause (frozen attribution):
- **seen but unedited** = `discovered_not_completed`: every site was found, and the edits were never completed;
- **wrong behaviour** = `incorrect_repair`;
- **other** = `incomplete_discovery` and `task_scorer_artifact`.

| | BASELINE V1 | BASELINE V2 | PRISM V1 | PRISM V2 | All V1 | All V2 |
|---|---|---|---|---|---|---|
| Unresolved runs | 32 | 39 | 21 | 20 | 53 | 59 |
| … hit the 60-turn cap | 31 | **36** | 18 | 18 | 49 | **54** |
| Seen but unedited | 19 | **31** | 9 | 10 | 28 | **41** |
| Wrong behaviour | 11 | 5 | 7 | 5 | 18 | 10 |
| Other | 1 | 0 | 2 | 3 | 3 | 3 |
| Longest wasted streak in these runs, median / max | 11 / 41 | 18 / 45 | 20.5 / 42 | 21 / 47 | 16 / 42 | 19.5 / 47 |

The turn cap now ends 54 of the 59 unresolved runs. **"Seen but unedited" is the dominant failure and grew**: from 28
to 41, of which BASELINE went from 19 to 31. "Wrong behaviour" fell from 18 to 10. V2 runs fail less by editing
wrongly and more by running out of turns after finding everything, with the turns spent in loops.

## 5. Quality evaluation

The frozen evaluator (`394b44f3`, quality tree `25c461f2`) was run locally, not on Kaggle, for all 8 shards
(`docs/r4/v2_report/quality_local.py`, the same freeze checks).

| Shards | Result |
|---|---|
| 1, 2, 5, 6, 7 | 192/192 `ok` each |
| 3 | 191 `ok` + 1 `error` |
| 4 | 191 `ok` + 1 `error` |
| 8 | 191 `ok` + 1 `error` (health waiver recorded in its `cell_run.json`) |

All 8 evaluations are complete. The three errors are bandit failing to parse a file the agent left with a syntax
error:
- `bd-signature-03__BASELINE_LSP__401`: `tests/test_factory.py`;
- `bd-delete-05__BASELINE_LSP__401`: `src/packaging/specifiers.py`;
- `bd-move-08__BASELINE_LSP__401`: `sqlglot/generators/materialize.py`.

The quality metrics do not feed items 1–4.

## 6. What this means for the V3 scope

These are facts for the scoping decision, not a recommendation.
- **The loop is the binding constraint.** Most unresolved runs (54 of 59) end at the turn cap, mostly after every site
  has been seen (41), with longer wasted streaks than V1 (median 28 against 21 in looping runs).
- **Refusing does not change the next call**, at 88–92 % across both arms and most tools. A refusal message alone does
  not steer the model. This is the premise of V3's Step 1, which re-samples rather than re-prompting.
- **Edit loops (B) are not fixed by R5.** `edit_lines` moved failures from "not found" to "mismatch/stale", and the
  repeat rate after an edit refusal is 91–98 %. Step 2's tool masking would apply here.
- **A new failure: malformed-call streaks.** One run spent 52 turns emitting the same unparsable call. V3's trigger
  keys on executed calls, so as written it would not see this streak.
- **The V2 arm gap (GO) comes from BASELINE regressing,** not from PRISM improving. Any V3 pilot should report each
  arm's change from V2, not only the paired d.

## Addendum: what drove the BASELINE regression (read-only check)

**The net −7 is 11 runs lost and 4 gained.** These are BASELINE (task, seed) cells resolved in V1 and not in V2, against
cells resolved only in V2. PRISM lost 3 and gained 4. All 11 lost runs ended at the 60-turn cap.

**The 11 lost runs, by what consumed their turns** (from the V2 turn logs):

| Mechanism | Runs | Evidence |
|---|---|---|
| **R5 `edit_lines` started the trouble** | 5 | `bd-move-08` 401: two applied `edit_lines` edits broke the file (turns 9, 17), and then the same `edit_file` was refused 33 times. `bd-move-08` 403: 7 failed `edit_lines`, then 31 refused `edit_file` repeats. `p3-hidden-10` 401: an `edit_lines` broke the file (turn 15), then 22 refused greps. `bd-delete-08` 402: an off-by-one `edit_lines` was rejected `[stale]`, then a 57-line deletion moved the code; the agent then re-read the *old* line range 265–280 and was refused 41 times. In V1 this cell finished in 13 turns with text-based `edit_file`. `bd-delete-01` 403: `[stale]` `edit_lines`, then a read loop |
| Broken-JSON loop | 1 | `p3-hidden-14` 403: 48 unparsable replies (section 0) |
| Already near the cap in V1 | 5 | `bd-delete-08` 403 and `p3-hidden-14` 401 hit the cap in V1 too. `p3-hidden-05` 402 and `p3-hidden-09` 402 needed 57 and 52 turns in V1. `bd-signature-05` 401 has no loop in V2 (24 applied edits) and simply ran out of turns. Small per-turn slowdowns tip these over |

**The three candidate causes:**
- **R5 (`edit_lines`): the main driver.**
  - BASELINE applied edits that left a file unparsable rose from **19 to 43**; **35** of the 43 were `edit_lines`.
  - Its new error kinds add 151 failed edits: 78 `[mismatch]` and 73 `[stale]`.
  - Line-number editing also leaves the agent navigating by line numbers that shift after its own edits (the
    `bd-delete-08` read loop).
- **R1 (refusal that re-shows the answer): sustains loops, does not start them.**
  - In every lost run, the first refusal comes after the trouble has already begun (turn 11 or later).
  - V2's first refusal re-shows the previous answer. For a failed edit, that answer is the same error text with the
    nearest-lines excerpt, and later refusals point back to it. The next prompt therefore differs very little.
  - After an `edit_file` refusal, the agent repeated the identical call 122 of 135 times (V1: 66 of 103). A refusal turn
    costs about 1.8 times V1's tokens (for example `bd-delete-08` 403: 187 against 103 tokens per refusal).
  - This raises how long a loop lasts. It is not why one begins.
- **Compaction at the 20,480-token window: no evidence.**
  - BASELINE prompts in V2: median 5,106 tokens (V1: 4,644), maximum 18,320. Only 17 turns in all 96 runs were
    trimmed by the window (V1: 0).
  - Summarised old outputs did rise, from 1.51 to 1.93 per turn, but no lost run shows a loop starting at a
    summarised read.

**Implication for Stage A** (for the decision, not a recommendation):
- Trimming R1 would mainly shorten loops, which V3's re-sampling and pruning also target.
- It would not remove the R5 effect, which acts before the first refusal.
- A cleaner comparison would separate the two: for example V3 on V2 as-is, against V3 on V2 with `edit_lines`
  disabled. That choice is yours.
