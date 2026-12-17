# V3 main breadth study: pre-registered plan (2026-12-07)

**Approved:** by the user, 2026-12-07 ("I approve Option 1 (Main breadth study) ... Write the main-study plan (tasks,
seeds, setups, success criteria). Build the Kaggle cells."). This is the G2 approval for this study.

**Fixed before any run:** this file, `plan.json` (sha256 `5669a4ef7a57…`), `make_plan.py` and `analysis.py` are
committed together. That commit is the code pin of every run.

## 1. Question

**With the improved harness, does PRISM (PRISM_GW_C) resolve more multi-file change tasks than the IDE-style baseline
(BASELINE_LSP)?**

## 2. Arms and harness

| Arm | Tools |
|---|---|
| **BASELINE_LSP** | the shared tools (read, grep, edit, run tests, done) plus an IDE agent's: language-server Find All References, semantic search, ast-grep, a read-only shell |
| **PRISM_GW_C** | the shared tools plus PRISM's tools and PRISM's gateway (worklist, `done` block, exact fix) |

**Harness: version 3 (`--harness-version 3`) for both arms, and nothing else.** That means:
- **V2's fixes:** R1 refusal consistency and recovery note; R2 (PRISM arm); R3 binding check at `done`; R4 timeout
  feedback; R5 edit feedback; no git history;
- **`edit_lines` off:** V3's base (`V3_LOOP_BREAKER_SPEC.md` §2a, from the V2 regression);
- **the V3 loop breaker, Step 1 only:** re-sampling and pruning of repeated calls and of repeated broken replies.
  Step 2 (`loop_mask`) is off; it was dropped permanently.

**Everything else is as in the V2 breadth study:**
- the model `devstral-small-2:24b-instruct-2512-q4_K_M` and its pinned layers;
- Ollama 0.34.0 and its environment, on 2 × T4;
- Python 3.12.13 / uv 0.13.10, and the tokenizer;
- the flags `--ledger --phase1 --raw-tools --feedback --guards --edit-fix --gateway-families --record-final`;
- turn cap 60; budget 1,000,000 tokens;
- the raw-template pre-flight and the shard health check.

**Code pin:** the commit that adds this file:
- `src` tree `8948c741…`, unchanged since the breadth study;
- `harness` tree `03118c3c…`: V3 plus the `lsp_tools` position fix used in Stage B's re-run.

## 3. Tasks, seeds, plan

**Tasks:** the frozen breadth task file (`harness/experiments/r4/breadth/tasks.json`, sha `b4e4f4f4…`), minus the two
answer-key defects in `docs/r4/TASK_FLAGS.md` (`bd-signature-07`, `bd-delete-07`). That leaves **30 tasks**:

| Family | Tasks |
|---|---|
| hidden renames | 8 |
| signature | 7 |
| move | 8 |
| delete | 7 |

**Seeds: 801, 802, 803.** They are new, and disjoint from every earlier seed (breadth 401–403, Stage A/B 601–602,
Phase 2 42–51).

**Runs: 30 tasks × 3 seeds × 2 arms = 180.**

**Blocks:** each (task, seed) block runs both arms back to back in one session.
- The arm order alternates from block to block within a shard, and the starting arm alternates by shard.
- So across the study, each arm goes first in half of the blocks (`make_plan.py`).

**Shards: 6 of 15 blocks (30 runs) each.**
- Blocks are dealt round robin from the (task, seed) list, so a task's three seeds run in three different sessions.
- Expected time: about 3–4.5 h per shard, at 6–9 minutes per run.
- The shards can run in parallel.

**Seeds do not reproduce runs** (Stage B): every run is an independent draw. The design does not rely on pairing.

## 4. Data handling

**Results:** `reports/r4/v3_main_shard<K>/`, one flat folder per shard, as in the V2 breadth study.

**The counting rule** (`breadth/counting.py`, unchanged):
- every planned run counts once, at its last permitted attempt;
- a run that errors or is missing counts as not resolved;
- the sensitivity analysis leaves those out.

**Crashes:**
- An infrastructure crash leaves an error record and is re-run on the same pin. The runner's attempts rule keeps the
  earlier files.
- If a *harness bug* crashes runs (as `lsp_tools` did in Stage B), the fix gets its own pin. It is recorded in the
  report with its diff, and only the crashed runs are re-run.

**Health, per shard** (as before): no more than 2 infrastructure deaths, and parse errors under 2% of turns. A failing
shard stops and is reported; it is not silently re-run.

## 5. Analysis (`analysis.py`, committed now and applied as written)

### 5.1 Primary
- **Outcome:** `score.resolved`.
- **Per-task difference:** d_t = PRISM_GW_C's resolved share − BASELINE_LSP's.
- **Deduplication:** identical transcripts within a task and arm count once, as in the breadth study. Given Stage B's
  non-determinism, little deduplication is expected.
- **Estimate:** the mean of d_t over the **30 tasks**, with a 95% percentile bootstrap CI over tasks (10,000
  resamples; the breadth study's `bootstrap_ci`).

### 5.2 Decision rule (the breadth study's, unchanged)

| Verdict | Rule |
|---|---|
| **GO** | mean d ≥ +0.10 **and** the CI's lower bound > 0 |
| **NO-GO** | the CI's upper bound < +0.10 |
| **INCONCLUSIVE** | anything else, with the number of tasks a decisive test would need |

**Sensitivity analyses:**
- **Undeduplicated:** if its verdict differs from the deduplicated one, both are reported and the verdict is left to
  the user.
- **Mixed model:** `resolved ~ arm + (1 + arm | task)`, reported beside the verdict, never deciding.

### 5.3 Descriptive only (never in the decision)
- per family, per seed and per arm resolution; run endings; turns and tokens;
- loop and edit-quality metrics per arm, by `docs/r4/quality_comparison/compare.py`'s definitions:
  - refused turns, loop-lost turns, runs with ≥ 5 refusals;
  - failed-edit rate, syntax-breaking edits, parse errors;
- V3 loop-breaker telemetry per arm: triggers, Step 1 recoveries, fallbacks, broken triggers, extra samples;
- the cause of each unresolved run (`compare.py`'s classes);
- **context, not a comparison:** the same 30 tasks in `v2_breadth` (harness V2, seeds 401–403). V2 on these tasks:
  BASELINE 57/90, PRISM 76/90, which the rule would call GO (d = +0.21, CI [+0.07, +0.37]). That is post hoc, on a
  different harness and different seeds.

**Not claimed:**
- No claim about V3's own effect: there is no V2 arm in this study; Stage B covers that.
- No claim on the excluded tasks.

## 6. Afterwards

**After all 6 shards:**
- run `python -B docs/r4/main_v3/analysis.py`;
- write `docs/r4/main_v3/REPORT.md`;
- run the quality evaluation locally, as for V2 (`docs/r4/v2_report/quality_local.py`, descriptive), if the user asks
  for it.

**Not part of this study:** the filtered post-edit R3 candidate and the contract-push idea
(`OFFLINE_R3_REPLAY.md`, `PUSH_ARCHITECTURE_ASSESSMENT.md`) wait until this study has reported.
