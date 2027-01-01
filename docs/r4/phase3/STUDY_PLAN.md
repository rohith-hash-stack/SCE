# Study plan (draft for approval): R vs BASELINE_LSP, and T vs R

**Status: plan only.** Nothing here has been run on a GPU, and nothing will be until the user approves this plan and
its pin. The frozen R4 records are untouched.

## Summary

| Item | Proposal |
|---|---|
| Main competitor | **BASELINE_LSP**, unchanged since V3 |
| Comparison 1 | **R vs BASELINE_LSP** on `tasks_v4.json` (30 multi-file change tasks; every one runnable: 180 / 180 scored in the confirmation study) |
| Comparison 2 | **T vs R** on the **bug-fix task file** `tasks_bugfix_v1.json`: 27 tasks built and validated (`BUGFIX_TASKS.md`); 26 recommended for the primary, leaving out one whose start tests hang for 8 minutes |
| Unit of analysis | **the task**. Each task runs under both arms on the same S seeds; d_t = its paired win-rate difference |
| Primary test | **task-level paired permutation (sign-flip) test** on d_t, two-sided, α = 0.05 (`clustered.py`) |
| Reported with it, never deciding | Obuchowski and Durkalski cluster-adjusted McNemar; the paired difference with a clustered SE (Miller 2024); the naive (task, seed) McNemar, descriptive only |
| Within-task correlation | observed ICC of discordance **0.44** in the confirmation study. The naive McNemar's type-I error there is 0.12 (3 seeds) to 0.33 (9 seeds); the primary's stays at 0.03–0.04 |
| Power, T vs R, 27 tasks (26 is within simulation noise), ICC 0.44 | net +0.10: **0.25 / 0.33 / 0.36** at 3 / 6 / 9 seeds; net +0.14: 0.50 / 0.62 / 0.67. Seeds buy little; tasks buy power |
| Power, R vs BASELINE_LSP, 30 tasks, ICC 0.44 | **0.16 / 0.24 / 0.28** at 3 / 6 / 9 seeds, at the confirmation study's rates |
| **Pinned design (2026-12-21)** | **Option C, §8:** T vs R on all **127** accepted v2 bug-fix tasks × **1 seed** (907), 14 shards of ≤ 10 pairs over 3 Kaggle weeks. One deciding test: the task-level sign flip on resolved, run once on all 127 |
| Update (v2 pool) | `tasks_bugfix_v2.json`: **81 tasks** (127 with no per-repo cap) supersedes the 26-task plan below for comparison 2. At K = 1, power is 0.44 / 0.80 at +10 / +14 pp (81 tasks) and 0.68 / 0.95 (127 tasks); see `BUGFIX_TASKS_V2.md` §5 |
| Recommendation (v1 pool) | Comparison 2 at **3 seeds** on 26 tasks (78 blocks, **7 shards of ≤ 12 blocks, about 33 GPU-hours**), reported as powered only for large effects. Grow the task pool before spending seeds. Comparison 1 is not worth running on `tasks_v4` alone at any seed count |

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

**The pool for T vs R: `harness/experiments/r4/bugfix/tasks_bugfix_v1.json`**, built and checked in
`docs/r4/phase3/BUGFIX_TASKS.md`. 27 tasks from 12 repositories.

- **Every task gates cleanly:**
  - the developer's fix scores resolved, and the unchanged start does not;
  - the done gate accepts the fix and rejects the start;
  - flaky tests are dropped.
- **Prompt:** a fixed template naming only the failing test ids. There is no commit message, PR text or diff; the
  subject is kept in `provenance.json`, outside the task file.
- **Leakage: none in all 27.** T's two packets, the prompt, the start `run_tests` answer and the packet corpus
  contain no line the fix added and no commit-message line. The fix is not in the start's git history.
- **Overlap with `ARM_T.md`'s 31 traceback tasks:** all 27.
- **Primary set: 26 tasks** (recommended). aiohttp `34cd9bed` is left out on cost alone, before any run: its bug
  is a hang, and every `run_tests` on it takes about 8 minutes until it is fixed.
- **The 10 gradable feature tasks** stay outside the decision. T's packet there is the start packet only, and the
  power check below shows they would lower power if T does nothing on them.

## 3. Primary analysis (pre-registered): the task is the unit

Repeated seeds of one task are not independent bugs. In the confirmation study, whether the two arms disagreed on a
(task, seed) pair has an intra-task correlation (ICC) of **0.44**, and "only N solves" one of **0.64**. Six of
N's 9 wins came from two tasks that N solved on every seed and BASELINE_LSP on none. So no test that treats the
K × S pairs as independent may decide.

**Per comparison** (arm A vs arm B; comparison 1: A = BASELINE_LSP, B = R; comparison 2: A = R, B = T):

- **Per task.** Each task t is run under both arms on the same S seeds. Each run is solved or not
  (`score.resolved`, as in the confirmation study).
  - b_t = seeds where only A solved;
  - c_t = seeds where only B solved;
  - **d_t = (c_t − b_t) / S**, the task's paired win-rate difference.
- **Primary test: the task-level paired permutation test** (`docs/r4/phase3/clustered.py` `sign_flip_test`).
  - The statistic is |Σ_t d_t|, computed against every sign flip of the tasks' d_t.
  - It is exact (full enumeration) when at most 20 tasks have d_t ≠ 0; otherwise 200,000 random flips, seed 0.
  - Two-sided, α = 0.05. It is valid at any within-task correlation, since tasks are the exchangeable units.
- **Decision.**
  - **B better:** p < 0.05 and Σ d_t > 0.
  - **A better:** p < 0.05 and Σ d_t < 0.
  - **No difference shown:** otherwise. This is not "equal".
- **Reported with the primary, never deciding:**
  - **Cluster-adjusted McNemar tests:** Obuchowski (1998) and Durkalski et al. (2003). Durkalski's statistic is the
    large-sample form of the primary.
  - **The paired difference in solve rate, with a clustered standard error** (Miller 2024, "Adding error bars to
    evals": the per-pair differences summed within each task) and its 95% CI, next to the naive SE. Their ratio is
    the design effect.
  - **The naive exact McNemar test** on all K × S pairs, labelled secondary and descriptive. It is shown so the cost
    of clustering is visible; it never decides.
- **The two comparisons** are tested separately at 0.05 each. They answer different questions on different tasks.

**Applied to the confirmation study as a check of the code** (PRISM_GW_N vs BASELINE_LSP, 30 tasks × 3 seeds,
`tests/test_phase3_plan.py`):

| Test | Result |
|---|---|
| Primary: task-level sign flip (exact, 8 tasks with d_t ≠ 0) | p = **0.344** |
| Obuchowski / Durkalski | p = 0.217 / 0.221 |
| Paired difference, clustered SE (Miller) | +0.067, SE 0.053 (naive 0.038), 95% CI [−0.037, +0.171] |
| Naive exact McNemar (9 vs 3) | p = 0.146 |

The clustered CI matches the confirmation study's task-level bootstrap CI ([−0.033, +0.178]), and the naive SE is
about 30% too small.

**Other sensitivity analyses** (reported, never deciding):

1. **Solved and completed** (`done` called) as the outcome, with the same primary test.
2. **Per family** (comparison 1) or **per repository** (comparison 2), descriptive.

**Stopping.**

- There is no interim test of the outcome.
- A wave gate checks integrity only: pin, configuration, errors and health. The confirmation study's gate is reused.
- A run lost to infrastructure is re-run on the same seed. An agent failure is a result.

### 3b. Secondary metrics (pre-registered, descriptive, never deciding)

Binary resolved / unresolved can hide differences in editing quality and safety. These are reported per arm, with
the per-task paired difference and its clustered SE (`clustered.clustered_se` applied to per-run values). They are
computed the same way for both arms, from the run records and final states the harness already writes
(`--record-final`).

| # | Metric | Definition | Source |
|---|---|---|---|
| 1 | **New static errors left in the final repository** | Problems the static guard (`prism.gateway.static_guard`) finds in the final tree that are not in the start tree: syntax errors, broken imports, arity mismatches, undefined names, anywhere in the repository. Run **offline after the run, on both arms alike**: BASELINE never sees the guard in-loop, so this measures the final repository, not the arm's tooling. Reported as the count per run and as the share of **resolved** runs with ≥ 1 open error | `final_state/<run>.final.patch` over the start tree |
| 2 | **Failed edit calls per run** | `edit_file` / `edit_lines` calls answered with an error: text not found, ambiguous match, parse rejection | the turn log |
| 3 | **Turns and tokens** | turns to `done` (or the cap); prompt tokens and total tokens per run | the run record (`turns`, `used_tokens`, per-turn `prompt_tokens`) |
| 4 | **Self-inflicted `run_tests` failures** | `run_tests` answers with a failing or unparsed test file after the run's first applied edit, in a file that passed at the start. Per run, and runs that later reach a clean `run_tests` (recovered). Bug-fix tasks: tests other than the listed failing ones | the turn log and the task's start results |
| 5 | **Wall-clock per run** | the run's `seconds` (loop only), and set-up plus scoring time separately | the run record |

For R4's 222 trajectories, metric 4 was 51 BASELINE vs 36 PRISM runs, and metric 1 on resolved runs was 2 / 91 vs
0 / 95 (`FAIRNESS_AND_BENCHMARK_AUDIT.md` §1b). These are context, not predictions.

## 4. Power check with within-task clustering (pre-registered, `docs/r4/phase3/power.py`)

**Model** (simulation, seeded, 4,000 replicates per cell; the full grid is in
`reports/task_general/phase3/power_clustered.json`):

- **Per task.** Each task draws its own probabilities of "only A", "only B" and "concordant" from a Dirichlet
  around the planning values, with concentration (1 − ρ)/ρ, so that each indicator has ICC ρ.
- **Per seed.** Each seed draws its outcome from the task's probabilities.
- **The ICC grid:** ρ ∈ {0, 0.1, 0.2, 0.44, 0.6}. 0.44 is the confirmation study's.
- **The tests:** the primary (2,000 flips per replicate), Obuchowski, and the naive McNemar.

### Type-I error (no effect, 20% discordance, 27 tasks)

| Seeds | ICC 0 | ICC 0.2 | ICC 0.44 | ICC 0.6 |
|---|---|---|---|---|
| 3 | primary 0.026 · Obuchowski 0.067 · naive 0.028 | 0.028 · 0.063 · 0.064 | 0.032 · 0.065 · **0.117** | 0.025 · 0.058 · **0.143** |
| 6 | 0.033 · 0.063 · 0.029 | 0.037 · 0.060 · **0.127** | 0.032 · 0.054 · **0.242** | 0.034 · 0.057 · **0.301** |
| 9 | 0.029 · 0.053 · 0.033 | 0.038 · 0.059 · **0.197** | 0.038 · 0.056 · **0.327** | 0.040 · 0.058 · **0.392** |

**Reading:**

- **The naive test fails under clustering.** At the observed ICC and 6 seeds it would declare a difference that
  does not exist 24% of the time, and it gets worse with more seeds.
- **The primary holds its level** (0.025–0.040) at every ICC.
- **Obuchowski is slightly liberal** with 27 tasks (0.053–0.067). That is why it is reported rather than primary.

### Comparison 2: T vs R, 27 bug-fix tasks: power of the primary (Obuchowski in brackets)

| Effect (discordance, share T wins, net) | Seeds | ICC 0 | ICC 0.2 | **ICC 0.44** | ICC 0.6 |
|---|---|---|---|---|---|
| 0.15, 75%, +0.075 | 3 | 0.28 (0.46) | 0.21 (0.36) | **0.17** (0.29) | 0.11 (0.24) |
| | 6 | 0.62 (0.74) | 0.37 (0.46) | **0.24** (0.32) | 0.18 (0.26) |
| | 9 | 0.80 (0.87) | 0.44 (0.52) | **0.26** (0.32) | 0.21 (0.27) |
| 0.20, 75%, +0.10 | 3 | 0.40 (0.56) | 0.31 (0.45) | **0.25** (0.36) | 0.20 (0.30) |
| | 6 | 0.75 (0.83) | 0.49 (0.57) | **0.33** (0.41) | 0.26 (0.33) |
| | 9 | 0.91 (0.95) | 0.55 (0.63) | **0.36** (0.42) | 0.30 (0.36) |
| 0.20, 85%, +0.14 | 3 | 0.75 (0.87) | 0.63 (0.75) | **0.50** (0.64) | 0.42 (0.56) |
| | 6 | 0.98 (0.99) | 0.82 (0.87) | **0.62** (0.70) | 0.52 (0.61) |
| | 9 | 1.00 (1.00) | 0.88 (0.91) | **0.67** (0.72) | 0.55 (0.62) |
| 0.30, 75%, +0.15 | 3 | 0.61 (0.73) | 0.47 (0.59) | **0.39** (0.49) | 0.33 (0.43) |
| | 6 | 0.91 (0.94) | 0.66 (0.73) | **0.46** (0.53) | 0.39 (0.47) |
| | 9 | 0.99 (0.99) | 0.74 (0.80) | **0.51** (0.57) | 0.42 (0.47) |

**Reading:**

- **With 27 tasks, more seeds buy little once outcomes cluster.**
  - At ICC 0.44, going from 3 to 9 seeds raises power for a +0.10 effect only from 0.25 to 0.36.
  - The earlier naive figure (0.78 at 6 seeds) assumed independent pairs.
- **80% power is reachable on 27 tasks only for large, spread effects:** net +0.14 at ICC ≤ 0.2 with 6 or more
  seeds.
- **At the observed ICC no seed count reaches 80%.**
- **Recommendation for comparison 2:**
  - run **3 seeds** (81 blocks, the cheapest design);
  - pre-register the primary;
  - report the result as powered only for large effects.
  - Adding seeds beyond 3 costs runs for little power. Adding tasks is what helps (table below).

### What more tasks would buy (ICC 0.44 and 0.2; primary test)

| Net effect | ICC | Seeds | 27 tasks | 40 | 60 | 80 | 120 |
|---|---|---|---|---|---|---|---|
| +0.10 | 0.44 | 3 | 0.24 | 0.37 | 0.57 | 0.71 | 0.87 |
| +0.10 | 0.44 | 6 | 0.32 | 0.45 | 0.65 | 0.80 | 0.93 |
| +0.10 | 0.2 | 3 | 0.31 | 0.50 | 0.68 | 0.81 | 0.95 |
| +0.14 | 0.44 | 3 | 0.51 | 0.70 | 0.88 | 0.96 | 1.00 |
| +0.14 | 0.2 | 3 | 0.61 | 0.82 | 0.96 | 0.99 | 1.00 |

At the same run count, 80 tasks × 3 seeds (240 blocks) reaches 0.71 for +0.10. That is twice the power of 27 tasks
× 9 seeds (243 blocks, 0.36).

### The 10 gradable feature tasks

They would make 37 tasks.

| +0.10 at 20% discordance | 3 seeds, ICC 0.2 | 6 seeds, ICC 0.2 | 3 seeds, ICC 0.44 | 6 seeds, ICC 0.44 |
|---|---|---|---|---|
| 27 bug-fix tasks | 0.31 | 0.49 | 0.25 | 0.33 |
| 37, the same effect on the 10 | 0.44 | 0.62 | 0.35 | 0.43 |
| 37, no effect on the 10 | 0.24 | 0.35 | 0.20 | 0.25 |

**Reading:**

- **The effect on the feature tasks is the open question.** T's packet on a feature task is the start packet only:
  no traceback, so no slice.
- **Phase 2.5 suggests it is small.** BM25 already reaches feature gold files about as well as anything PRISM adds.
- **If T does nothing on them, they lower the primary's power.**
- **So they stay outside the decision.** They are run, if at all, as a separate descriptive set.

### Comparison 1: R vs BASELINE_LSP, 30 tasks, confirmation-study rates (p10 = 3/90, p01 = 9/90)

| Seeds | ICC 0 | ICC 0.2 | **ICC 0.44** | ICC 0.6 |
|---|---|---|---|---|
| 3 | 0.28 (Obuchowski 0.44) | 0.22 (0.36) | **0.16** (0.28) | 0.12 (0.24) |
| 6 | 0.59 (0.71) | 0.38 (0.47) | **0.24** (0.31) | 0.18 (0.25) |
| 9 | 0.81 (0.88) | 0.43 (0.50) | **0.28** (0.33) | 0.20 (0.25) |

**Reading:**

- **Recomputed with clustering, R vs BASELINE_LSP on `tasks_v4` is badly underpowered** at any affordable seed
  count: 0.16–0.28 at the observed ICC.
- **The earlier "9 seeds → 0.83" figure was the naive test's**, and does not hold.
- **The hidden-rename confirmatory alternative** (8 tasks) is decided by tasks, not seeds: with 8 tasks the sign-flip
  test cannot reach p < 0.05 unless at least 6 of them favour R and almost none favour BASELINE_LSP (6 of 6 the same
  way: p = 2/2⁶ = 0.031).
- **More tasks are needed** for either reading.

## 4b. Kaggle sizing for comparison 2 (T vs R)

**Pace, from the confirmation study.**

- PRISM_GW_N's runs took 10.0 min mean, 4.9 median, 23.6 at the 90th percentile and 80 at most (loop time).
- Set-up, scoring and pre-flight added about 2 min per run: 30-run shards took 3.6–6.1 h against 2.8–5.0 h of loop
  time.
- R and T are both PRISM arms, so a (task, seed) block of R + T costs about **25 min**. That allows about +10% for
  T's packets, which add up to 4,000 prompt tokens at the start and after a failure.

**Shard size: 12 blocks (24 runs).**

- Expected about 5 h per shard.
- The confirmation study's slowest shard ran 1.25× its mean, which gives about 6.3 h.
- Even if every block ran at N's 90th percentile, 12 blocks take about 10.2 h. That is still inside Kaggle's 12-hour
  session. The session deadline (no new run after it) is kept as the confirmation study's.

| Seeds | Blocks (26 tasks) | Runs | Shards (≤ 12 blocks) | GPU-hours (≈ 25 min per block) |
|---|---|---|---|---|
| **3** | **78** | 156 | **7** | **≈ 33**: about 28 at 22 min per block, 45 if blocks run 35% slower than estimated |
| 6 | 156 | 312 | 13 | ≈ 65 |
| 9 | 234 | 468 | 20 | ≈ 98 |

**Memory.** The index's peak stays at or under 1.2 GB on every task (fastmcp is the largest), so the host RAM is not
the constraint (`BUGFIX_TASKS.md` §3).

## 4c. Fixed budgets: tasks × seeds for the same number of runs

**Setup.** The same simulation (`power.py` `fixed_budget`), at 20% discordance.

- A budget of B (task, seed) pairs is split as M tasks × K seeds.
- N_eff = M·K / (1 + (K − 1)·ICC) is the design-effect sample size.
- Power is the primary test's: the task-level sign flip, exact when at most 20 tasks differ, here 2,000 flips per
  replicate.

| Budget | K | M tasks | ICC | N_eff | +8 pp | +10 pp | +12 pp | +14 pp |
|---|---|---|---|---|---|---|---|---|
| **78 pairs** (~33 GPU-h, ~1 Kaggle week) | **1** | **78** | any | 78.0 | 0.26–0.27 | 0.42 | 0.60 | 0.75–0.78 |
| | 2 | 39 | 0.25 / 0.44 / 0.60 | 62.4 / 54.2 / 48.8 | 0.23 / 0.19 / 0.17 | 0.34 / 0.29 / 0.26 | 0.49 / 0.45 / 0.39 | 0.66 / 0.61 / 0.56 |
| | 3 | 26 | 0.25 / 0.44 / 0.60 | 52.0 / 41.5 / 35.5 | 0.18 / 0.15 / 0.13 | 0.29 / 0.23 / 0.20 | 0.41 / 0.34 / 0.28 | 0.57 / 0.46 / 0.39 |
| **156 pairs** (~65 GPU-h, ~2 Kaggle weeks) | **1** | **156** | any | 156.0 | 0.54 | 0.76–0.77 | 0.92 | 0.98 |
| | 2 | 78 | 0.25 / 0.44 / 0.60 | 124.8 / 108.3 / 97.5 | 0.46 / 0.41 / 0.38 | 0.67 / 0.61 / 0.56 | 0.84 / 0.79 / 0.75 | 0.96 / 0.92 / 0.90 |
| | 3 | 52 | 0.25 / 0.44 / 0.60 | 104.0 / 83.0 / 70.9 | 0.39 / 0.34 / 0.28 | 0.60 / 0.50 / 0.44 | 0.77 / 0.67 / 0.61 | 0.90 / 0.83 / 0.75 |

With K = 1 the ICC cannot matter: each task contributes one pair. The ranges are simulation noise (4,000
replicates, ±0.015).

**Reading:**

- **At a fixed budget, fewer seeds and more tasks always win.** The design effect only costs once K > 1.
- **The catch is the task supply.** 78 pairs at K = 1 needs 78 validated tasks, and 156 pairs at K = 1 needs 156.
  The bug-fix pool is the limit. v2 has 81 tasks (127 with no per-repo cap), with K = 1 / K = 2 shard plans in
  `BUGFIX_TASKS_V2.md` §5.
- **K = 1:**
  - highest N_eff and power per run;
  - no direct estimate of a task's run-to-run flakiness: whether a task is "won" by T or by sampling noise cannot be
    told apart per task, only across tasks;
  - the primary test stays valid, since the sign flip needs no within-task replicate;
  - the ICC itself cannot be estimated, so the clustered SE reduces to the per-task SE.
- **K = 2:**
  - costs N_eff (54 vs 78 at ICC 0.44 for 78 pairs);
  - keeps a within-task stability signal: whether the two seeds agree;
  - lets the study estimate the ICC for the next plan, and report per-task consistency.
- **Recommendation, once the pool allows:**
  - **K = 1 on as many validated tasks as the budget covers**, for the decision;
  - plus a small pre-registered K = 2 subset (the first 20 tasks by a seeded draw), reported only for flakiness and
    ICC, never in the primary test.

## 5. What is fixed before any run

The following are committed together, and that commit is the pin:

1. this plan;
2. `power.py` and `clustered.py` (the primary test and the tests reported with it), with the final S;
3. `plan.json` (tasks, seeds, shards, arm order);
4. the analysis script, calling `clustered.analyse` on each comparison's pairs;
5. `tasks_bugfix_v1.json` (sha256 `823d88d8…`) and the list of tasks in the primary set.
6. For Option C (§8): `tasks_bugfix_v2_all.json` (127 tasks), `tasks_bugfix_v2.json` (the capped 81) and
   `plan_option_c.json` (shards, seed, arm order), all in `harness/experiments/r4/bugfix/`.

**Seeds:** new and disjoint from every earlier seed (901–906, 801–803, 401–403, 601–602, 42–51).

**Layout:** the confirmation study's. Both arms of a block run back to back in one session, and the arm order
alternates within and across shards.

## 6. Files

- `docs/r4/phase3/clustered.py`: the primary task-level sign-flip test, Obuchowski, Durkalski, the clustered SE,
  and the naive McNemar.
- `docs/r4/phase3/power.py`: the clustered power simulation (seeded); output in
  `reports/task_general/phase3/power_clustered.json`.
- `docs/r4/phase3/BUGFIX_TASKS.md`, `harness/experiments/r4/bugfix_tasks.py`,
  `harness/experiments/r4/bugfix/tasks_bugfix_v1.json`: the bug-fix task file and its checks.
- `harness/experiments/task_general/suites.py` and `reports/task_general/phase3/suites.jsonl`: which tasks are
  gradable.
- `tests/test_phase3_plan.py`: the tests applied to the confirmation study's pairs, and the prompt template.
- The confirmation study's pairs (read-only): `reports/r4/confirm_shard1..6/*.score.json`.

## 7. Housekeeping

- **Done:** the 8 tracked `.pyc` files are untracked (`84c9fbde`). `.gitignore` already listed `__pycache__/` and
  `*.pyc`.
- **Open, separate:** a Django index-cache hit rebuilds `ImportRoots` once per file, and takes about 43 minutes in
  the test suite. It happens with the old code too and does not affect the study's tasks.

## 8. Comparison 2 pinned: Option C (127 tasks × 1 seed)

**Design.**

- Arms: **R vs T** (`PRISM_GW_R`, `PRISM_GW_T`), unchanged.
- Tasks: all **127** accepted v2 bug-fix tasks (`tasks_bugfix_v2_all.json`, sha256 `13b9c8ac…`).
- One seed, **907**, new and disjoint from every earlier seed. 127 (task, seed) pairs, 254 runs.
- BASELINE_LSP is not in comparison 2.

**Primary (the only deciding test).**

- The task-level paired permutation (sign-flip) test of §3, on `resolved`, two-sided, α = 0.05, over all 127 tasks.
- With one seed, d_t is −1, 0 or +1 per task.
- It is run once, after all 14 shards. There is **no test after the capped 81** (shards 1–9) and no stopping early
  for any reason other than infrastructure.
- A run lost to infrastructure is re-run on the same seed. An agent failure is a result.

**Sensitivity analyses (reported, never deciding).**

1. **The capped 81** (`tasks_bugfix_v2.json`): the same test on that subset.
2. **Leave one repository out:** the primary's Σ d_t recomputed 15 times, each without one repository. Reported as how
   many of the 15 keep the full set's sign, and the repository whose removal moves it most.
3. **Repository-clustered paired SE:** `clustered.clustered_se` with b, c and n summed per repository (15 clusters),
   next to the task-level SE.
   - With 15 clusters, of very unequal size (1–14 tasks), the normal CI is optimistic.
   - It is reported as a check of how much tasks within a repository move together, not as a test.

**Secondary metrics.** The five metrics of §3b, both arms alike:

1. new static errors left in the final repository (offline static guard), per run and as the share of resolved runs;
2. failed edit calls;
3. turns and tokens;
4. self-inflicted `run_tests` failures and recoveries;
5. wall-clock (loop, and set-up plus scoring).

**Descriptive splits of the primary's d_t** (counts of T-only and R-only solves in each cell):

- **Slice-injected vs BM25-only:** whether T's failure packet carried at least one slice definition
  (`v2_meta.failure_packet_slice_files > 0`). 88 vs 39 tasks.
- **Name-hint level**, prompt label: exact 59, partial 52, none 16. Also by the first `run_tests` label.
- **Traceback** in the first `run_tests` answer: 112 vs 15.

**Shards** (`plan_option_c.json`, built by `harness/experiments/r4/bugfix_shards.py`):

| Week | Shards | Group | Pairs | Expected GPU-h | +35% slower |
|---|---|---|---|---|---|
| 1 | 1–5 | capped 81 | 45 | 21.3 | 27.8 |
| 2 | 6–9, 10 | capped 81 (6–9), then reserve (10) | 45 | 21.3 | 27.8 |
| 3 | 11–14 | reserve 46 | 37 | 17.4 | 22.8 |
| **Total** | **14** | | **127** | **59.9** | **78.4** |

**Shard size: ≤ 10 pairs.** 13 shards have 9 pairs and one has 10.

- Pace: 25 min per R + T pair on average. A slowest-decile pair is 55 min: N's 90th-percentile run of 25.6 min,
  doubled, plus 4 min for bug-fix environment set-up.
- 30 min of fixed overhead per session: install, model download and load. **This is an assumption:** the confirmation
  study's records do not time model load.
- A 9-pair shard takes about 4.3 h expected, and 8.8 h if every pair ran at the slowest-decile pace. The 10-pair shard
  takes 9.7 h at that pace. Both are under the 12 h session limit.
- 12 pairs would reach 11.5 h at that pace, too close to the limit.

**Order and allocation.**

- The capped 81 fill shards 1–9; the reserve 46 fill shards 10–14.
- Within each group, tasks are dealt to shards in a snake order by start `run_tests` seconds, slowest first, with ties
  broken by a shuffle seeded at 907. Slow tasks and repositories spread across shards: no shard holds more than 3
  tasks from one repository.
- The arm order alternates within a shard and across shards.

**Budget.** About 60 GPU-h expected, which is over 2 Kaggle weeks at 30 GPU-h, hence 3 weeks of ≤ 28 GPU-h. Each week
fits even if pairs run 35% slower. Earlier estimates without session overhead said 52.9 GPU-h and 2 weeks.

**Power** (`power.py` `v2_pool`, 20% discordance): 0.68 at +10 pp, 0.95 at +14 pp. This treats tasks as independent;
repository-level correlation would lower it (sensitivity analyses 2 and 3).
