# Confirmation study: pre-registered plan (2026-12-13)

**Approved:** by the user, 2026-12-13: "Approved—let's freeze commit `c7f91626` and set up the pre-registered
confirmation study on fresh seeds `904, 905, 906` across all 30 tasks."
- "Re-run `BASELINE_LSP` on seeds `904–906` as well (180 runs total: 90 `BASELINE_LSP` + 90 PRISM)."
- "label this frozen `c7f91626` arm `PRISM_GW_O` (or keep the pin clearly distinct in the plan and reports) so pilot
  and confirmation logs stay completely separate."
- "Write and commit the pre-registered study plan (`tasks_v4.json`, seeds `904–906`, same 6-shard layout and
  `GO / NO-GO` rule), run the dry-run pin/hash checks, and generate the Wave 1 Kaggle cell."

**Fixed before any run:** this file, `plan.json` (sha256 `8088955a4eb3…`), `make_plan.py`, `analysis.py` and
`wave1_check.py` are committed together. That commit is the code pin of every run of both waves.
- Its `src` and `harness` trees are those of `c7f91626`:
  - `src` `79f2d80e…`;
  - `harness` `9ec76821…`.
- `make_plan.py`, `analysis.py` and the cells each check those trees.

## 1. Question

**Does PRISM_GW_N resolve more multi-file change tasks than BASELINE_LSP on `tasks_v4.json`?**

PRISM_GW_N is the menu arm with the loop fixes F1-F5 (`docs/r4/main_menu/LOOP_AUDIT.md`, `LOOPFIX_VERIFY.md`), frozen
at `c7f91626`.

## 2. Arms, naming and harness

| Arm | What it is |
|---|---|
| **BASELINE_LSP** | the shared tools plus an IDE agent's (language-server references, semantic search, ast-grep, a read-only shell). Unchanged since V3. |
| **PRISM_GW_N** | PRISM's 3-tool menu, the gateway with the live worklist, and F1-F5 (failed-edit recovery; pre-edit snapshot and self-edit checklist with the removed code inline; the numeric-repeat hold-back; high fan-out compaction above 40 references; unresolved-call candidates on a rejected `done`). Its prompt and tool definitions are byte-identical to PRISM_GW_M's. |

**Naming.** The runner knows the arm as `PRISM_GW_N`. Giving it a new name (the user's `PRISM_GW_O`) would change the
code, so the pin could no longer be `c7f91626`. The pin is therefore kept distinct instead, as the user allowed:
- **The study:** called `confirm`; every record names commit `c7f91626` (`progress.json`'s `code` field holds this
  plan's pin, whose trees are `c7f91626`'s).
- **Its results:** only in `reports/r4/confirm_shard1..6/`.
- **The pilot's runs** (same arm name, commit `1a0498ee`) stay in `reports/r4/pilot_n/`. They never enter this study.

**Harness version 3 for both arms**, with everything else as in the menu study:
- the model `devstral-small-2:24b-instruct-2512-q4_K_M` and its pinned layers;
- Ollama 0.34.0 on 2 × T4;
- Python 3.12.13 / uv 0.13.10;
- the tokenizer;
- the flags `--ledger --phase1 --raw-tools --feedback --guards --edit-fix --gateway-families --record-final`;
- turn cap 60; budget 1,000,000 tokens;
- the raw-template pre-flight; the shard health check.

## 3. Tasks, seeds, plan

**Tasks:** `harness/experiments/r4/breadth/tasks_v4.json` (file sha256 `c4aaa233…`, task list sha256 `fc84e680…`),
the menu study's 30:

| Family | Tasks |
|---|---|
| hidden renames | 8 |
| signature | 7 |
| move | 8 |
| delete | 7 |

**Seeds: 904, 905, 906.** They are new, and disjoint from every earlier seed:
- the menu study and the pilot: 901–903;
- V3 main 801–803;
- breadth 401–403;
- Stage A/B 601–602;
- Phase 2 42–51.

**Runs:** 30 × 3 × 2 = **180**, and both arms run on the same seeds.

**Layout: the menu study's.**
- 90 (task, seed) blocks, each running both arms back to back in one session.
- The arm order alternates within a shard, and the starting arm alternates by shard.
- 6 shards of 15 blocks (30 runs) each:

| Shard | Wave | Seed |
|---|---|---|
| 1, 2 | 1 | 904 (the 30 tasks, round robin) |
| 3, 5 | 2 | 905 |
| 4, 6 | 2 | 906 |

**The wave gate.** The wave 1 cell accepts only shards 1-2. Wave 2's cell is generated only after the user has seen the
wave 1 checkpoint (§4.2) and approved.

**Expected time:** about 5 hours of runs per shard (the menu study's shards ran 4.2–7.1 h).

## 4. Data handling

### 4.1 Results, counting, crashes, health

These are as in the menu study:
- **Results:** `reports/r4/confirm_shard<K>/`.
- **Counting rule** (`breadth/counting.py`): every planned run counts once, at its last permitted attempt; an error
  or a missing run counts as not resolved.
- **Crashes:**
  - an infrastructure crash is re-run on the same pin;
  - a harness bug gets its own pin and amendment, and only the crashed runs are re-run.
- **Health, per shard:** at most 2 infrastructure deaths, and parse errors under 2% of turns. A failing shard stops.

### 4.2 Wave 1 checkpoint (`wave1_check.py`, descriptive; it never enters the verdict)

| Check | Pass when |
|---|---|
| 1. Health | both shards pass |
| 2. Completeness and crashes | 60/60 scored, no failed last attempt, no STOPPED shard, 0 infrastructure deaths for PRISM_GW_N |
| 3. Budget | PRISM_GW_N's tokens per turn within ±15% of the replay's 7,701, and 0 cut tool outputs |
| 4. p3-hidden-07 | the grader's text-place check ran on both arms (6 required places) |

**Also reported:**
- solved runs per arm and family;
- run endings;
- tokens per run;
- PRISM_GW_N's tool calls;
- pointer follow-through;
- how often each loop fix's note fired.

## 5. Analysis (`analysis.py`, committed now and applied as written after both waves)

### 5.1 Primary

The menu study's analysis, with the treatment arm PRISM_GW_N:
- **Outcome:** `score.resolved`.
- **Per-task difference:** d_t = PRISM_GW_N's resolved share − BASELINE_LSP's, deduplicated by identical transcripts.
- **Estimate:** the mean over the 30 tasks, with a 95% percentile bootstrap CI over tasks (10,000 resamples).

### 5.2 Decision rule (unchanged)

| Verdict | Rule |
|---|---|
| **GO** | mean d ≥ +0.10 **and** the CI's lower bound > 0 |
| **NO-GO** | the CI's upper bound < +0.10 |
| **INCONCLUSIVE** | anything else, with the number of tasks a decisive test would need |

**Sensitivity analyses:**
- **Undeduplicated:** if its verdict differs, both are reported and the verdict is left to the user.
- **Mixed model:** reported beside the verdict, never deciding.

### 5.3 Descriptive only (never in the decision)

- per family, per seed and per arm;
- tokens per turn and per run, cut outputs;
- loop and edit-quality metrics;
- loop-breaker telemetry;
- the cause of each unresolved run;
- the loop fixes' notes;
- **as context, not a comparison:** the menu study on the same 30 tasks (seeds 901–903): BASELINE_LSP 74/90,
  PRISM_GW_M 76/90, verdict INCONCLUSIVE (d = +0.022, CI [−0.111, +0.156]).

**Not claimed:**
- Nothing about PRISM_GW_N against PRISM_GW_M: there is no PRISM_GW_M arm here.
- The pilot (`reports/r4/pilot_n`) is not part of this study: it was run on a subset selected for PRISM_GW_M's losses,
  at an earlier commit.

## 6. Afterwards

- **After wave 1:**
  - run `python -B docs/r4/confirm/wave1_check.py`;
  - report its summary;
  - wait for approval of wave 2.
- **After all 6 shards:**
  - run `python -B docs/r4/confirm/analysis.py`;
  - write `docs/r4/confirm/REPORT.md`.
