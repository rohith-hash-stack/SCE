# V3 Stage A (mechanism check): results

**What ran.** `kaggle/r4_v3_stage_a_cell.py`, code `2e2acc93`, config sha `34b92c1b76eb…`. That is 6 tasks × 2 arms ×
seed 601 = 12 runs, with V3-S12 (Step 2 on) and `edit_lines` off. Results are in `reports/r4/v3_stage_a/`, with the
cell's summary in `stage_a_check.json`.

**Purpose.** Stage A checks the mechanism only (spec §9.1). It makes no effect claims, and its data are not pooled
with anything.

## Run integrity

- **Completeness:** 12/12 runs scored, 0 infrastructure deaths, 2.2 run-hours in one session.
- **Checks:** environment and raw-template pre-flight passed.
- **Parse errors:** 0.72 % of turns (health log).
- **Parity:** the same harness config in all 12 runs (`line_edit` false, `loop_mask` true). `edit_lines` was offered
  nowhere.

## Triggers and outcomes

| | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| Executed-call triggers | 5 (bd-delete-01: 1, bd-move-02: 4) | 2 (bd-delete-05) |
| Recovered at Step 1 | **5** | **2** |
| Recovered at Step 2 / fallback / cap | 0 / 0 / 0 | 0 / 0 / 0 |
| Broken-reply triggers | 0 | 0 |

- **6 of the 7 recoveries came on the first sample** (temperature 0.7). The 7th took three samples: two were the same
  call, and the third (1.0) was accepted.
- **Overhead:** 1–6 extra samples per run where V3 triggered. Those samples were 2.5–8.8 % of the run's tokens and
  15–39 s of extra time.

**Productive recovery** (§8.3: an applied edit or a new output within 4 turns): 7 of 7. That measure is loose, because
any unseen output counts.

**Recycled waste** (the accepted call or its next 3 turns refused, or a failed edit): **4 of 7**. All are in
`bd-move-02`:
- **Near-duplicate searches (turns 28 and 38).** The accepted re-sample was a grep with a slightly different regex
  (`from\s+\.?cols\s+import\s+\(` → `from\s+\.?cols\s+import`). Its canonical key differs, but the matches are the
  same. The model then repeated the new grep, and V2 refused it on the 3rd attempt.
  - Exact-key matching (§3.1) lets cosmetic variations through.
- **A failed edit (turn 31).** The accepted re-sample was an `edit_file` on a file that does not exist
  (`src/cattrs/gen.py`).
- **Turn 52 (bd-delete-05):** the accepted edit failed ("not found"). The next trigger (turn 53) re-sampled the same
  edit, and that time it applied.

**Clear wins:**
- **`bd-delete-01` BASELINE, turn 28:** the 4th identical read of `_core_utils.py:67–103` was replaced by the deletion
  edit itself. Five more applied edits followed, and the run **resolved**.
  - This is the task and loop of `LOOP_NODES_WITH_CODE.md`'s type-A example, and V2 lost this cell at seed 403.
- **`bd-delete-05` PRISM, turn 53:** a repeated failing edit was replaced by one that applied.

## Required checks against the spec (§9.1, §9.3)

| Check | Result |
|---|---|
| Both arms exercise Step 1 | **met** |
| Both arms exercise Step 2 | **not met**: Step 1 recovered every trigger, so Step 2 was never reached |
| **PRISM dual read mask (`prism_read` + `read_file`) verified in the rendered prompt** (the condition for a BASELINE-only Stage B) | **not met**: no PRISM read loop reached Step 2. The two PRISM triggers were edits |
| Live broken-JSON recovery on `p3-hidden-14` | **did not occur**: both arms resolved without broken replies (0 parse errors). The replay test remains the evidence |
| No discarded sample in the history / none executed (9.3.2–3) | not checked live (no `record_full`). The turn logs show only accepted calls executed; unit tests cover both |
| Predictor precision on fallbacks (9.3.4) | not applicable: 0 fallbacks |
| Parity (9.3.5) | **met** |
| `edit_lines` absent | **met** |

## Descriptive only (one seed, no comparison claimed)

Resolved runs:
- BASELINE 3/6: bd-delete-01, p3-hidden-12, p3-hidden-14;
- PRISM 4/6: bd-move-02, p3-hidden-07, p3-hidden-12, p3-hidden-14.

Every unresolved BASELINE run ended at the 60-turn cap; the unresolved PRISM runs were bd-delete-01 (said done, not
resolved) and bd-delete-05 (turn cap).

## What needs a decision before Stage B

1. **The dual-mask condition is unmet** because Step 1 was never exhausted. The spec says Stage B waits for review.
   Options:
   - **(a)** accept the evidence as it stands: the unit tests and the dry-run through the raw client's real rendering
     showed the dual mask in the rendered tool block;
   - **(b)** add a short live check that exhausts Step 1 on a PRISM read loop. This needs a test-only setting, for
     example re-sampling at 0.2 with the run's own seed, which reproduces the stuck call.
2. **Near-duplicate recycling** (§11's type-A risk, seen here as search variants). Options: keep exact keys and let
   G-4 (recycled share ≤ 0.35) measure it in Stage B; or treat greps with the same matches as one key. 4 of 7 here
   is above G-4's limit, but on one task and one seed.
