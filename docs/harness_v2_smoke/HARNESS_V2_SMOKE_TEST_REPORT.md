# PRISM Harness V2 smoke test: report

**Scope:** the approved plan (`HARNESS_V2_SMOKE_TEST_PLAN.md`, with the pre-run A9 correction). The model ran on
Kaggle, at code `6518539d`, with `--harness-version 2`. Results are in `reports/harness_v2_smoke/` on
`feature/option3-contract-axis`.

These are integration smoke tests: one run per condition. They establish **no statistical effectiveness**, no task
resolution is attributed to any mechanism, and the breadth study's **INCONCLUSIVE** verdict is **unchanged**.

## 1. Executive summary

| Item | Result |
|---|---|
| Runs | **7 of 7 complete:** S1–S6, plus S7, because neither S3 nor S4 showed the R3 challenge |
| Unconditional criteria (A1, A2, A3, A9, A12, A13; A6 "offered") | **all PASS** |
| Conditional criteria | none FAIL; some sub-parts NOT EXERCISED (section 6) |
| **Smoke result** | **PASS:** every mechanism ran end to end with the real model, delivered correct information where checkable, and caused no harness failure |
| Behaviour to note (not a criterion) | in S5 and S2 the agent sent one identical call again and again: refused 42 and 35 times in a row. The refusals, the one re-show and the recovery note all fired as designed, but the agent did not change course. This is an input for the controlled study, not a smoke failure |

**Sessions:**
1. **Session 1:** every setup check passed, and the R4 repeat passed. All six runs failed at the runner's `index`
   stage, before any model call, because my cell lacked the breadth cell's tokenizer step.
2. **Fix, with your approval:** the cell gained the tokenizer step, plus one re-run for runs that failed before the
   loop. A model-free dry check showed all six configurations reach the model loop.
3. **Session 2:** the seven runs reported here. The six session-1 failures are kept in `runs/attempts/<run>.1/`.

## 2. Execution environment (from `environment.json` and `smoke_status.json`)

| Item | Expected | Recorded |
|---|---|---|
| commit / trees | `6518539d443543fadc5f29716b86a0141149ffe7` | equal (`code_commit` check ok) |
| task file / task list / answer keys | `b4e4f4f4…` / `ccd9641d…` / `4f732d6c…` | equal |
| Python / uv | 3.12.13 / 0.13.10 | equal; `pyruntime check-records`: 7 runs checked, 0 mismatches |
| tokenizer | sha256 `c0382117…` | equal |
| Ollama / model layers | 0.34.0 / three frozen digests | equal |
| GPUs | 2 × T4 | equal |
| flags / turn cap / budget | frozen flags + `--harness-version 2` / 60 / 1,000,000 | as specified |
| raw-tool pre-flight | exit 0 | exit 0 |

All 14 setup checks returned ok.

## 3. Runs

| Run | Task / arm / seed | End | Turns | Tokens | Wall min | Resolved (scorer) |
|---|---|---|---|---|---|---|
| S1 | bd-move-02 / BASELINE_LSP / 501 | turn cap | 60 | 303,751 | 7.3 | no |
| S2 | bd-move-02 / PRISM_GW_C / 501 | turn cap | 60 | 605,057 | 9.0 | no |
| S3 | bd-move-05 / BASELINE_LSP / 501 | done | 22 | 73,504 | 3.0 | yes |
| S4 | bd-move-05 / PRISM_GW_C / 501 | done | 22 | 122,545 | 4.7 | yes |
| S5 | bd-delete-07 / PRISM_GW_C / 501 | turn cap | 60 | 477,491 | 24.0 | no |
| S6 | bd-signature-07 / PRISM_GW_C / 501 | turn cap | 60 | 552,349 | 7.7 | no |
| S7 | bd-move-05 / BASELINE_LSP / 502 | done | 22 | 114,713 | 4.3 | yes |

**Common to all seven:**
- runner exit 0;
- `harness_version: 2`;
- the turn-1 prompt hash equals the rebuilt V2 system prompt (which includes `edit_lines`);
- 0 parse errors.

Resolution is the unchanged scorer's verdict, reported only, never attributed.

## 4. Conditional S7 decision

The rule was applied as approved:
- the S3 turn log has no challenge;
- the S4 turn log has no challenge;
- therefore S7 was run.

## 5. R4 (model-free; from the repeat in session 1)

| Field | Value |
|---|---|
| replayed tree | final patch sha, start tree and final tree all equal the record; tree unchanged after the tests |
| timed out | yes, 600 s (rc 124) |
| running test named | `tests/test_serving.py::test_reloader_sys_path[stat]` |
| stack (repository frames, innermost last) | `test_serving.py:134` → `conftest.py:240 start_dev_server` → `conftest.py:115 __enter__` → `conftest.py:198 wait_ready` |
| stderr kept | yes (the stack comes from the faulthandler dump in the kept stderr) |
| V1 unchanged | yes (first R4 check, cloud container) |

The agent-visible text began: "tests/test_serving.py: the test run produced no results (exit 124): it was stopped
after 600s while running `tests/test_serving.py::test_reloader_sys_path[stat]` / where that test was (innermost
last): …".

## 6. A1–A13 acceptance matrix (definitions unchanged; A9 as corrected before the runs)

| # | Criterion | Class | Evidence |
|---|---|---|---|
| A1 | runs complete, files present, `harness_version: 2` | **PASS** | 7 of 7: summary, turn log, score, final state; version 2 in every summary |
| A2 | raw-tool pre-flight, both arms | **PASS** | `preflight.json`, exit 0 |
| A3 | BASELINE_LSP: no PRISM text; shared tools equal | **PASS** | see the scope note below the table |
| A4 | recovery note under its rule, ≤ 1 per episode, identical text across arms | **PASS** (cross-arm identity **NOT EXERCISED**) | 4 notes in 4 episodes (S5 t19, S2 t23, S6 t52, t58), each at the episode's 2nd refusal (`trigger: refusals`), one per episode. No note fired in a BASELINE_LSP run: S1's 4 refusals were 4 separate one-refusal episodes, below the threshold, which is correct |
| A5 | no refusal points to an absent answer; ≤ 1 re-show per answer | **PASS** | V1 wording ("Its answer is in your history") 0 times in all runs; each answer re-shown at most once; later refusals point to the re-show turn ("Its answer is shown in full at turn 18, above"); prompt stubbing occurred only in S2 at turns 58–60, after the last refusal (turn 57) |
| A6 | `edit_lines` offered; calls parsed; wrong expected text refused with a category, file unchanged | **PASS** | see the detail note below the table |
| A7 | every refused edit has a category | **PASS** | 11 refused edits: `[stale]` 5, `[mismatch]` 5, `[differs]` 1 (edit_file). See the tooling note below |
| A8 | gateway wording; possible references listed separately, never counted; `done` blocking unchanged | **PASS** (limits **NOT EXERCISED** by design) | see the detail note below the table |
| A9 | bd-delete-07 start places = {`mysql.py:762`, `mysql.py:767`, `doris.py:124`} | **PASS** | S5 `gateway.start_places` is exactly this set (V1: 762 and 767 only) |
| A10 | challenge only after checks pass and a finding exists; once per finding set; neutral; repeated `done` accepted | **PASS** (repeat-with-same-findings and cross-arm identity **NOT EXERCISED**) | see the detail note below the table |
| A11 | no refusal-caused `stall` | **PASS** | see the detail note below the table |
| A12 | R4: running test, stack, stderr; V1 unchanged | **PASS** | section 5 |
| A13 | outputs isolated; checkout clean; frozen hashes unchanged | **PASS** | see the detail note below the table |

**Detail notes:**

- **A3:** S1, S3 and S7 had 0 hits in replies, output heads, gate messages and gateway records. No PRISM tool was
  called. The V2 system prompt is PRISM-free, verified exactly. The first seven tools are identical across arms.
  - *Scope:* only 300-character output heads are logged.
  - *Not exercised:* the fairness change to `run_shell` (no git history), since no `run_shell` call was made.
- **A6:**
  - *Offered:* in all 7 runs (prompt hash).
  - *Parsed:* 98 `edit_lines` calls through the raw-tool path with 0 parse errors. This closes gap G2 in practice.
  - *Refused correctly:* every wrong or outdated expected text was refused with `[stale]` or `[mismatch]` and the
    message "not changed".
  - *File unchanged:* that rests on the tool's own report and the unit tests. It cannot be checked independently per
    turn from the logs (`refresh` is not recorded for these calls).
- **A7 tooling note:** `[mismatch]` is `edit_lines`'s own expected-text category, which the extractor's list omitted.
  The raw heads were checked.
- **A8:**
  - "resolved place(s)" appears in every gateway run (S2 10, S4 10, S5 3, S6 16 heads).
  - S6: "1 of 14 resolved place(s) … 2 possible reference(s) PRISM could not confirm (not counted above …)".
  - With 2 possible references open and 0 resolved places pending, the gateway did not block `done`. S6's two
    rejections came from the task's own checks.
- **A10:**
  - S7, turn 20: one challenge, after "the task's checks pass", with no PRISM terms. Its finding was real: the agent
    had copied `ColorTriplet` into `rich/color_blend_rgb.py`, rebinding it from `rich.color_triplet.ColorTriplet`.
  - S3 and S4: no challenge, and their final states have no binding finding (offline check), so nothing was missed.
  - S1 and S2: their final states do have findings, but they never passed the task's checks, so the challenge is
    correctly unreachable there.
- **A11:**
  - S2: 36 refusals and 7 `stall`s, all at the gateway's 5-calls-without-an-applied-edit cadence (turns 25, 30, …,
    55). That is not the refusal trigger, which R1 switched off. In V1, e.g. `bd-delete-01`, the refusal trigger
    fired `stall` on every refusal.
  - S5: 42 refusals and 0 stalls after turn 5.
  - S6: 0.
- **A13:**
  - the checkout stayed at `6518539d` with an empty `git status`;
  - no new files under `reports/` or the breadth folder;
  - the frozen hashes are equal;
  - all 91 pushed files are under `reports/harness_v2_smoke/`;
  - 0 files removed for secrets, and a token scan found nothing.

## 7. R1–R7 at four levels

| Mechanism | Run | 1 Triggered | 2 Correct | 3 Consumed (logged next actions) | 4 Resolved (scorer; not attributed) |
|---|---|---|---|---|---|
| R1 refusal + re-show | S5 | yes (42 refusals, t18–t59; re-show at t18) | yes (points to t18; answer pinned; no stubbing) | **no:** the same `prism_read` of `mysql.py:767-778` was repeated to turn 59 | no |
| R1 recovery note | S5 | yes (t19) | yes (episode rule) | **no** (`recovered: 0`) | no |
| R1 recovery note | S2 | yes (t23) | yes | **no:** the identical `edit_lines` call was refused 35 times in a row | no |
| R1 recovery note | S6 | yes (t52, t58) | yes | partly: after t52 the agent changed action (`recovered: 1`); after t58, no | no |
| R1 gateway stall | S2 | stall yes; refusal trigger no | yes (5-call cadence only) | stall followed 1 of 8 times (L1) | no |
| R2 resolved / possible | S6 | yes (2 possible, 14 resolved) | yes (separate, not counted, reasons given) | not observable: possible references are listed, not acted on in the logged heads | no |
| R2 resolved / possible | S5, S2, S4 | wording yes; possible 0 | yes | — | S4 yes; S2, S5 no |
| R3 binding challenge | S7 | yes (t20) | yes (real rebinding; S3 and S4 have none) | **yes:** next action replaced the copied class with `from .color_triplet import ColorTriplet`, then `done` was accepted (t22) | yes |
| R4 timeout diagnostics | R4 repeat | yes | yes (test, stack) | n/a (no agent) | n/a |
| R5 `edit_lines` / feedback | all | 98 calls; 11 refusals | yes (categories, line numbers) | mixed: after `[stale]` the agent re-read the lines (S1 t12 → t13 `read_file` 65–75); in S2 one identical edit was refused 35 times in a row | — |
| R7 discovery | S5 | yes (`doris.py:124` among start places) | yes (the Doris reference) | **yes:** read `doris.py:115-135` (t4), edited `doris.py` 123–125 (t10) | no (2 tests failing at `done`, t60) |

## 8. L1–L4 (`evidence/guidance_metrics.json`, window 3, 54 gateway messages)

| Type | n | L1 next action new | L2 state changed | L3 pending decreased | L4 validation improved |
|---|---|---|---|---|---|
| worklist | 40 | 30 / 39 | 32 / 39 | 22 / 31 | 1 / 4 |
| stall | 8 | 1 / 8 | 2 / 8 | 1 / 8 | — |
| suggest_tool | 4 | 4 / 4 | 3 / 4 | 3 / 4 | — |
| search_augment | 1 | 1 / 1 | 1 / 1 | — | — |
| block_syntax | 1 | 1 / 1 | 1 / 1 | 1 / 1 | — |

Descriptive only (one run per condition). 7 of 8 stalls fell inside a refusal episode
(`refused_repeat_in_window`).

## 9. BASELINE_LSP fairness and isolation

- **Clean:** S1, S3 and S7 show no PRISM text in their prompts, replies, logged outputs, gate messages or gateway
  records, and no PRISM tool calls. The R3 challenge text in S7 is neutral.
- **Scope:** logged content only (300-character output heads).
- **Not exercised:** the `run_shell` fairness change.

## 10. Infrastructure and execution issues

1. **Session 1:** all runs failed before the model loop because the tokenizer step was missing. It was fixed, and
   the failed attempts are kept.
2. **Pipeline:** the evidence extractor's category list omitted `[mismatch]` (raw heads checked; no effect on any
   class).
3. **Measurement:** the extractor's `gateway_stall_on_refusal_turns` measures co-occurrence. The cause was settled
   from the gateway's trigger code and the stall cadence (A11).

None affected a run.

## 11. Untested behaviours and limitations

- **R2:** known limits and the "defined only in subclasses" reason are NOT EXERCISED (no breadth task has them).
- **R3:** a repeated `done` with unchanged findings, and the challenge in PRISM_GW_C, are NOT EXERCISED.
- **R1:** the recovery note in BASELINE_LSP is NOT EXERCISED.
- **Fairness:** `run_shell` git history is NOT EXERCISED.
- **R5:** an `edit_lines` refusal leaving the file unchanged is verified by the unit tests and the tool's report
  only.
- **Evidence limits:** logs keep 300-character output heads and no prompts after turn 1. The runs are one per
  condition at temperature 0.2.

## 12. Recommendations for a separate controlled-study design (proposals, not actions)

1. **Repetition loops are the main open behaviour.** In S5 and S2 one identical call was refused 42 and 35 times in a
   row. The refusals, the re-show and the note all worked, yet the agent did not change course. Before
   measuring R1, decide whether the study measures R1 as is or tests a stronger intervention, as a pre-registered
   arm.
2. **Pre-register which mechanisms each task can exercise,** from the offline survey and this smoke test: R2
   possible references exist in only 3 of 32 tasks; the R3 challenge needs a resolved move with a rebinding.
3. **Fix the evidence gaps before the study, so the evidence is structured:**
   - log the structured binding findings and the gateway's possible and limit lists (G3, G4);
   - add `[mismatch]` to the extractor;
   - record per-edit file hashes so "unchanged" is checkable;
   - optionally record full outputs for a sample.
4. **Report R4 per run** (condition occurred or not). The hang is intermittent.
5. **Keep V2 opt-in** until the study's result; never pool smoke runs with the breadth study.

## 13. Integrity verification

| Check | Result |
|---|---|
| checkout HEAD during the runs | `6518539d…` (approved) |
| checkout `git status` / new files in `reports/` or `breadth/` | empty / none |
| task file, task list, answer-key tree | frozen values |
| files pushed outside `reports/harness_v2_smoke/` | none (91 files, all inside; guard never triggered) |
| secrets | 0 removed; token scan of the pushed folder: none |
| R1–R7 code, harness default, frozen artifacts | unchanged by the smoke work |

**Branch:** the branch itself moved only by the smoke-results commits, my script and doc commits, and one
breadth_shard2 log push (`de1460f6`) that predates the smoke runs.
