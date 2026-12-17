# Study plan (draft for approval): R vs BASELINE_LSP, and T vs R

**Status: plan only.** Nothing here has been run on a GPU, and nothing will be until the user approves this plan and
its pin. The frozen R4 records are untouched.

## Summary

| Item | Proposal |
|---|---|
| Main competitor | **BASELINE_LSP**, unchanged since V3 |
| Comparison 1 | **R vs BASELINE_LSP** on `tasks_v4.json` (30 multi-file change tasks; every one runnable: 180 / 180 scored in the confirmation study) |
| Comparison 2 | **T vs R** on the benchmark's **27 gradable bug-fix tasks** (a commit test that fails on the parent and passes on the commit, environment builds on both sides) |
| Unit of analysis | a (task, seed) pair: both arms, same seed, same pin |
| Primary test | **exact two-sided McNemar**, α = 0.05, on solved / not solved, one test per comparison; no other test decides |
| Power at the confirmation study's rates (R vs BASELINE_LSP, 3 seeds = 90 pairs) | **0.31**. 80% needs **255 pairs**: 9 seeds × 30 tasks = 270 pairs gives 0.83 |
| Power for T vs R (27 tasks) | unknown effect. With 3 seeds (81 pairs), about 80% only if T wins 85% of 20% discordant pairs (net +0.14: 0.79). At 6 seeds (162 pairs): net +0.10 at 20% discordance gives 0.78 |
| Recommendation | Run **comparison 2 first**: it is cheaper, and it is where the offline evidence for T is. Size comparison 1 at 9 seeds, or run only its hidden-rename family as a confirmatory test (below) |

## 1. Arms

| Arm | What it is | Code |
|---|---|---|
| BASELINE_LSP | the shared tools plus an IDE agent's (language-server references, semantic search, ast-grep, a read-only shell) | unchanged since V3 |
| PRISM_GW_R | the 3-tool menu, the gateway with the live worklist, F1–F5, D3, and Phase 1: W1 routing, W2 lazy set-up, W3 incremental index, the static guardrail, delta status, compact references, the honest impact line | `docs/r4/phase1/PHASE1_VERIFY.md`, Option A |
| PRISM_GW_T | R plus the retrieval packet: BM25 best chunk per file (4,000 tokens) in front of the task; after a failing `run_tests`, `T_combined` (BM25 with the traceback's identifiers and 3 slice definitions, 30 lines, 1,000 tokens) | `docs/r4/phase3/ARM_T.md` |

**Harness:** as the confirmation study, for all arms:

- harness version 3, turn cap 60, budget 1,000,000 tokens;
- the flags `--ledger --phase1 --raw-tools --feedback --guards --edit-fix --gateway-families --record-final`;
- the same model, Ollama build and 2 × T4 layout.

**The pin.**

- One commit is frozen before any run. Its `src` and `harness` trees are hashed in the plan, as in the confirmation
  study.
- The memory fix (`MEMORY_FIX.md`) is in that pin. It does not change any index: identical on 14 repositories.
- **The tree budget is 16 MB (`PRISM_TREE_BUDGET_MB`, the default)**, chosen by the user and fixed for all arms.
  - **No task in either comparison exceeds it.** The 2 pydantic-ai tasks of `tasks_v4.json` (p3-hidden-09 and -14)
    are at commit `5f5a9eac51`: 298 indexed files and 3.7 MB of Python, not the 64 MB checkout the memory
    measurement used. The 27 bug-fix tasks include no pydantic-ai task.
  - **Checked at that commit:**
    - lean and eager indexes are identical;
    - the build takes 17.1 s vs 16.3 s eager, with no file parsed again;
    - peak RSS during the build is 380 MB;
    - an incremental re-index of one edit takes 6.3 s, measured after dropping every tree, so in a run, where the
      trees stay held, it is no slower;
    - records: `reports/task_general/phase3/rss_pydantic_ai_task_commit_5f5a9eac51.json`.
  - **The harness has no per-tool timeout.**
    - Tool calls, the static guard's re-index included, run synchronously in the agent loop.
    - The only time limits are:
      - the model call (`OllamaChat.timeout`, 900 s, which does not include tool time);
      - the test runner's per-file timeout (`pybuild.TEST_TIMEOUT`, 600 s, which does not include indexing);
      - the Kaggle session's deadline, after which no new run starts.
    - The +22% / 2.3× cost measured on the 64 MB checkout would not trip any of them. On the study's tasks it does
      not arise.

## 2. Tasks: which have runnable test suites

### Comparison 1: `tasks_v4.json` (30 tasks)

| Family | Tasks | Runnable | Evidence |
|---|---|---|---|
| hidden renames | 8 | 8 | confirmation study: 180 / 180 runs scored, 0 errors; each task has visible tests (passing at start) and a hidden fail-to-pass / pass-to-pass set |
| signature | 7 | 7 | as above |
| move | 8 | 8 | as above |
| delete | 7 | 7 | as above (scored by `target_absent` plus the tests) |

`run_tests` fails in these tasks only after an edit breaks something, since the visible tests pass at the start. T's
failure packet would rarely fire on them. That is why T is compared on bug-fix tasks.

### Comparison 2: the 108-instance benchmark (`reports/task_general/instances.jsonl`)

**How it was checked** (`harness/experiments/task_general/suites.py`; records in
`reports/task_general/phase3/suites.jsonl`):

- **The environment:** `r3/pybuild.py`'s builder, the R3/R4 one, on both sides.
- **Commit side:** the commit's tests on the commit's source must pass. Bug-fix tasks run only the test functions the
  commit added or changed.
- **Parent side:** the commit's tests on the parent's source must fail. For bug-fix tasks this reuses
  `tracebacks.jsonl`.

| Track | Instances | Environment builds | Passes on the commit | Fails on the parent | **Gradable** |
|---|---|---|---|---|---|
| bug-fix | 45 | 40 | 36 | 31 | **27** (all with a real traceback) |
| feature | 26 | 21 | 11 | 15 | **10** |
| field | 37 | – | – | – | **0**: the commit carries no test files |

**Why the rest are not gradable:**

- **Bug-fix (18):**
  - 5 environments do not build: 3 pydantic need uv ≥ 0.13, 2 werkzeug fail to build or resolve.
  - 9 tests do not fail on the parent: 4 `passes_at_parent`, 5 that exit with a non-test error.
  - 4 tests fail on the parent but stop at a collection error on the commit (exit 2): cattrs `3d070824` and 3
    scrapy.
- **Feature (16):**
  - 5 environments do not build: 3 marshmallow `setup.py` resolutions, 1 rich, 1 werkzeug.
  - 5 have commit tests that pytest cannot run on either side (exit 4: a usage or path error).
  - 5 fail on the parent but do not pass on the commit (exit 2 or 1).
  - 1 passes on both sides.

**Proposed pool for T vs R: the 27 gradable bug-fix tasks** (13 repositories).

- **Prompt:** the commit's subject, plus the failing test's id. The agent runs the visible test, gets a traceback,
  and T's failure packet fires.
- **Hidden tests:** the commit's test changes. Scoring is the confirmation study's: fail-to-pass and pass-to-pass.
- **The 10 gradable feature tasks** are kept as a secondary, descriptive set, outside the decision. T's packet there
  is the start packet only.
- **Still to do before the pin:** building these 27 tasks as `tasks_bugfix_v1.json`, with each task's start state,
  visible test and hidden patch, and a dry run on CPU of each task's gate. No GPU is needed for either.

## 3. Primary analysis (pre-registered)

**Per comparison:**

- **Pairs.** n pairs (task, seed). Each arm's run is solved or not (`score.resolved`, as in the confirmation study).
- **Counts.** b = only arm A solves; c = only arm B solves.
- **Test.** The exact two-sided McNemar test (binomial on b + c, p = 1/2), α = 0.05. Comparison 1: A = BASELINE_LSP,
  B = R. Comparison 2: A = R, B = T.
- **Decision.**
  - **B better:** p < 0.05 and c > b.
  - **A better:** p < 0.05 and b > c.
  - **No difference shown:** otherwise. This is not "equal": the plan reports the paired difference (c − b) / n
    with its exact 95% CI.
- **The two comparisons** are tested separately at 0.05 each. They answer different questions on different tasks.
  The report gives both p-values and does not combine them.

**Sensitivity analyses** (reported, never deciding):

1. **Task-clustered.** Pairs of one task share its difficulty, so McNemar's independence is optimistic. Also report:
   - the confirmation study's statistic: the mean over tasks of d_t (B's solved share − A's), with a 95% task-level
     bootstrap CI (10,000 resamples, seed 0);
   - a task-level sign test.
2. **Solved and completed** (`done` called) as the outcome.
3. **Per family** (comparison 1) or **per repository** (comparison 2), descriptive.

**Stopping.**

- There is no interim test of the outcome.
- A wave gate checks integrity only: pin, configuration, errors and health. The confirmation study's gate is reused.
- A run lost to infrastructure is re-run on the same seed. An agent failure is a result.

## 4. Power check (pre-registered, `docs/r4/phase3/power.py`)

**Method.** Exact power of the two-sided exact McNemar test at α = 0.05. The number of discordant pairs is binomial
(n, p10 + p01), and the split is binomial. No simulation, so the numbers are deterministic.

### Comparison 1: R vs BASELINE_LSP

**Planning values:** the confirmation study's PRISM_GW_N vs BASELINE_LSP pairs (seeds 904–906, 90 pairs):

- 72 both solved;
- 6 neither;
- **3 only BASELINE_LSP, 9 only N**: p10 = 0.033, p01 = 0.100.

R is N plus Phase 1, so these are the best available guess for R.

| Pairs (seeds × 30) | 90 (3) | 120 (4) | 150 (5) | 180 (6) | 240 (8) | 270 (9) | 300 (10) |
|---|---|---|---|---|---|---|---|
| Power | 0.31 | 0.44 | 0.54 | 0.63 | 0.78 | 0.83 | 0.87 |

**Reading:**

- **A 3-seed study of R vs BASELINE_LSP is underpowered: about 1 in 3 at the observed rates.** That is exactly the
  confirmation study's outcome: 9 vs 3, p = 0.15, inconclusive.
- **For 80%: 9 seeds**, 270 pairs, 540 runs. At the confirmation study's 3.6–6.1 h per 30-run shard, that is about
  65–110 shard-hours.
- **The concentrated alternative.** The whole observed effect sits in the hidden-rename family: 9 vs 0 over 24 pairs.
  A confirmatory test on that family alone, with fresh seeds, has power 0.93 at 24 pairs (3 seeds) if the effect
  holds.
  - This hypothesis was formed after seeing the data, so it must be labelled as such.
  - It answers a narrower question: does R win on hidden renames.
- **Saving the baseline runs.** BASELINE_LSP's frozen runs on seeds 904–906 could stand in as its runs only if its
  code path is byte-identical in the new pin. Since `c7f91626`, the harness diff touches only the PRISM arms' lists
  and branches. Even so, this needs a check before it is relied on: 6 re-runs, one per shard, compared by transcript
  hashes. Otherwise both arms are run.

### Comparison 2: T vs R

There is no paired data yet, so the table below is a grid.

| Discordant share | T wins (of discordant) | Net gain | 81 pairs (3 seeds) | 108 (4) | 162 (6) | n for 80% |
|---|---|---|---|---|---|---|
| 0.10 | 0.75 | +0.05 | 0.18 | 0.27 | 0.44 | 340 |
| 0.10 | 0.85 | +0.07 | 0.38 | 0.56 | 0.79 | 170 |
| 0.15 | 0.75 | +0.075 | 0.31 | 0.44 | 0.64 | 225 |
| 0.15 | 0.85 | +0.105 | 0.63 | 0.79 | 0.94 | 115 |
| 0.20 | 0.75 | +0.10 | 0.44 | 0.58 | 0.78 | 170 |
| 0.20 | 0.85 | +0.14 | 0.79 | 0.91 | 0.99 | 85 |
| 0.30 | 0.75 | +0.15 | 0.64 | 0.78 | 0.94 | 115 |

Exact values from `power.py`, stored in `reports/task_general/phase3/power.json`, with the full grid there.

**Reading:**

- **What the offline evidence supports.** T's packet changes 4K recall on 2 of 31 traceback tasks against BM25 with
  the traceback, and on 5 of 31 against `T_switch`.
- **What that implies for the effect.** A task-success effect of +0.10 or more would need the packet to matter far
  more often than recall suggests. A realistic plan is **6 seeds (162 pairs)**, powered at about 0.8 for a net gain
  of +0.10 at 20% discordance. Smaller effects will not be detected, and the report must say so.
- **A cheaper first step, if wanted.** A 3-seed pilot (81 pairs, about 162 runs) to measure the discordant share,
  then a pre-registered n.
  - The pilot's pairs are then **not** part of the confirmatory test.
  - Its outcome is not tested.

## 5. What is fixed before any run

The following are committed together, and that commit is the pin:

1. this plan;
2. `power.py` with the final n;
3. `plan.json` (tasks, seeds, shards, arm order);
4. the analysis script, the exact McNemar test plus the sensitivity analyses;
5. the task file for comparison 2.

**Seeds:** new and disjoint from every earlier seed (901–906, 801–803, 401–403, 601–602, 42–51).

**Layout:** the confirmation study's. Both arms of a block run back to back in one session, and the arm order
alternates within and across shards.

## 6. Files

- `docs/r4/phase3/power.py`: the power check, deterministic (`python docs/r4/phase3/power.py`).
- `harness/experiments/task_general/suites.py` and `reports/task_general/phase3/suites.jsonl`: which tasks are
  gradable.
- The confirmation study's pairs (read-only): `reports/r4/confirm_shard1..6/*.score.json`.

## 7. Housekeeping before the pin (not blocking)

- **Untrack the compiled `.pyc` files.** Some `__pycache__/*.pyc` files are tracked, and every test run rewrites
  them. Remove them from the index (`git rm --cached`) and ignore them, in a commit of their own.
- **The Django index-cache hit is slow.** It rebuilds `ImportRoots` once per file during rehydration; queued
  separately. This happens with the old code too and does not affect the study's tasks.
