# Menu study: pre-registered plan (2026-12-09)

> **Amendment 1 (2026-12-10, `AMENDMENT_1.md`):** a second pin (code `727926d3`) fixes two PRISM bugs found in
> wave 1, lists text mentions in the live worklist, and replaces long code dumps with `file:line` outlines (a
> hypothesis wave 1 tests). Wave 1 is re-run on it into `reports/r4/menu_main_p2_shard1..2`; the first runs are a
> pilot. Where this file and the amendment differ, the amendment holds.

**Approved:** by the user, 2026-12-09. The task file was chosen first ("Let's go with Option 1: `tasks_v4.json`").
Then the plan: "Approved—go ahead with this plan: 1. Seeds confirmed: Use 901, 902, 903 (Wave 1 on 901, Wave 2 on
902–903). 2. Commit & generate Wave 1 only … 3. Checkpoint before Wave 2 …".

**Fixed before any run:** this file, `plan.json` (sha256 `78c25a2df3ee…`), `make_plan.py`, `analysis.py` and
`wave1_check.py` are committed together. That commit is the code pin of every run of both waves. Its `src` and
`harness` trees are those of `fce29198`, the reviewed PRISM_GW_M implementation and its offline replay
(`docs/r4/MENU_REPLAY.md`):
- `src` `d71e22c0…`;
- `harness` `3b87fa0f…`.

`make_plan.py`, `analysis.py` and the Kaggle cell each check those trees.

## 1. Question

**With the 3-tool PRISM menu, editable references, text mentions, the slim `prism_change_context` and the live
worklist (PRISM_GW_M), does PRISM resolve more multi-file change tasks than the IDE-style baseline (BASELINE_LSP)?**

The task set is `tasks_v4.json`, in which uses inside templates, `.pyi` stubs and code inside strings count.

## 2. Arms and harness

| Arm | Tools |
|---|---|
| **BASELINE_LSP** | the shared tools (read, grep, edit, run tests, done) plus an IDE agent's: language-server Find All References, semantic search, ast-grep, a read-only shell. Unchanged since V3. |
| **PRISM_GW_M** | the shared tools plus PRISM's 3-tool menu (`prism_change_context`, `prism_find_references`, `prism_read_code`) and PRISM's gateway: worklist, `done` block, exact fix, and the live worklist at the end of the prompt |

**Harness: version 3 (`--harness-version 3`) for both arms**, as in the V3 main study:
- V2's fixes;
- `edit_lines` off;
- loop breaker Step 1 only.

The shared harness is untouched in this round: the 6-output compaction and the double tool listing are unchanged.

**Everything else is as in the V3 main study:**
- the model `devstral-small-2:24b-instruct-2512-q4_K_M` and its pinned layers;
- Ollama 0.34.0 and its environment, on 2 × T4;
- Python 3.12.13 / uv 0.13.10, and the tokenizer;
- the flags `--ledger --phase1 --raw-tools --feedback --guards --edit-fix --gateway-families --record-final`;
- turn cap 60; budget 1,000,000 tokens;
- the raw-template pre-flight, which renders both arms; it was checked offline to render PRISM_GW_M's menu;
- the shard health check.

## 3. Tasks, seeds, plan

**Tasks:** `harness/experiments/r4/breadth/tasks_v4.json`.
- File sha256: `c4aaa233…`.
- Task list sha256: `fc84e680…`. The file's own `tasks_sha256` field is copied from `tasks.json` and is not used.
- It holds the breadth tasks minus `bd-signature-07` and `bd-delete-07` (`docs/r4/TASK_FLAGS.md`), so **30 tasks**:

  | Family | Tasks |
  |---|---|
  | hidden renames | 8 |
  | signature | 7 |
  | move | 8 |
  | delete | 7 |

- **Changed from `tasks.json`:**
  - the 16 rename/move prompts say that uses in templates, stubs and code inside strings must be updated, and that
    documentation is optional;
  - p3-hidden-07 has 6 required text places, checked by the grader (`score.text_places_check`, part of
    `resolved`), and its broken answer-key tests are fixed (`docs/r4/TASK_FLAGS.md`).

**Seeds: 901, 902, 903.** They are new, and disjoint from every earlier seed:
- V3 main 801–803;
- breadth 401–403;
- Stage A/B 601–602;
- Phase 2 42–51.

**Runs: 30 tasks × 3 seeds × 2 arms = 180.**

**Blocks:** each (task, seed) block runs both arms back to back in one session. The arm order alternates from
block to block within a shard, and the starting arm alternates by shard.

**Two waves, 6 shards of 15 blocks (30 runs).** All 6 shards are fixed now in `plan.json`.

| Shard | Wave | Seed | Runs | Families (delete / move / signature / hidden) | Est. hours |
|---|---|---|---|---|---|
| 1 | 1 | 901 | 30 | 4 / 4 / 3 / 4 | 3.6 |
| 2 | 1 | 901 | 30 | 3 / 4 / 4 / 4 | 3.0 |
| 3 | 2 | 902 | 30 | 4 / 4 / 3 / 4 | 3.6 |
| 4 | 2 | 903 | 30 | 4 / 4 / 3 / 4 | 3.6 |
| 5 | 2 | 902 | 30 | 3 / 4 / 4 / 4 | 3.0 |
| 6 | 2 | 903 | 30 | 3 / 4 / 4 / 4 | 3.0 |

- **Wave 1:** the 30 tasks, sorted and dealt round robin into shards 1–2. It covers every task once.
- **Wave 2:** the 60 blocks, sorted by task then seed and dealt round robin into shards 3–6, so a task's two seeds
  run in different sessions.
- **Hour estimates:** V3's measured times for the same tasks, plus session setup. V3's shards ran 2.3–4.6 h.

**The wave gate:** the Kaggle cell committed with this plan accepts only shards 1 and 2. Wave 2's cell is generated
only after the user has seen the wave 1 checkpoint (§4.2) and approved. It differs from wave 1's cell only in the
shards it accepts.

**Seeds do not reproduce runs:** every run is an independent draw.

## 4. Data handling

### 4.1 Results, counting, crashes, health

**Results:** `reports/r4/menu_main_shard<K>/`.

**Counting rule** (`breadth/counting.py`, unchanged):
- every planned run counts once, at its last permitted attempt;
- an error or a missing run counts as not resolved;
- the sensitivity analysis leaves those out.

**Crashes:**
- An infrastructure crash leaves an error record and is re-run on the same pin.
- A *harness bug* gets its own pin, recorded with its diff; only the crashed runs are re-run.

**Health, per shard:** at most 2 infrastructure deaths, and parse errors under 2% of turns. A failing shard stops
and is reported.

### 4.2 Wave 1 checkpoint (`wave1_check.py`, descriptive; it never enters the verdict)

| Check | Pass when |
|---|---|
| 1. Health | both shards pass the health rule |
| 2. Completeness and crashes | 60/60 scored; no last attempt exited with an error; no STOPPED shard; 0 infrastructure deaths for PRISM_GW_M |
| 3. PRISM_GW_M budget | tokens per turn within ±15% of the replay's 6,998, and 0 cut tool outputs (0 cut `prism_change_context` answers) |
| 4. p3-hidden-07 | the grader's text-place check ran on both arms' final trees, against the 6 required places |

**Also reported:**
- solved runs per arm and per family;
- run endings;
- tokens per run;
- PRISM_GW_M's tool calls;
- how many of the 6 text places each arm updated.

**A failed check is reported with its cause before anything else is run.** Seed 901's solve rates are descriptive
and never decide whether wave 2 runs.

## 5. Analysis (`analysis.py`, committed now and applied as written after both waves)

### 5.1 Primary

The V3 main study's analysis, with the treatment arm PRISM_GW_M:
- **Outcome:** `score.resolved`.
- **Per-task difference:** d_t = PRISM_GW_M's resolved share − BASELINE_LSP's, deduplicated by identical
  transcripts.
- **Estimate:** the mean over the 30 tasks, with a 95% percentile bootstrap CI over tasks (10,000 resamples).

### 5.2 Decision rule (unchanged)

| Verdict | Rule |
|---|---|
| **GO** | mean d ≥ +0.10 **and** the CI's lower bound > 0 |
| **NO-GO** | the CI's upper bound < +0.10 |
| **INCONCLUSIVE** | anything else, with the number of tasks a decisive test would need |

**Sensitivity analyses:**
- **Undeduplicated:** if its verdict differs, both are reported and the verdict is left to the user.
- **Mixed model:** `resolved ~ arm + (1 + arm | task)`, reported beside the verdict, never deciding.

### 5.3 Descriptive only (never in the decision)

- per family, per seed and per arm resolution; run endings; turns;
- tokens per turn and per run, and cut tool outputs, per arm;
- loop and edit-quality metrics per arm (`docs/r4/quality_comparison/compare.py`);
- loop-breaker telemetry;
- the cause of each unresolved run;
- p3-hidden-07's text places per arm;
- solved-and-clean and out-of-scope edits by kind, with the quality evaluation, if the user asks for it.

**Context, not a comparison:** the same 30 task ids in `v3_main` (seeds 801–803):
- BASELINE_LSP 72/90 and PRISM_GW_C 77/90 there;
- on the frozen `tasks.json`, with a different PRISM arm and different seeds.

**Not claimed:**
- Nothing about PRISM_GW_M against PRISM_GW_C: there is no PRISM_GW_C arm in this study.
- Nothing on the excluded tasks.

## 6. Afterwards

- **After wave 1 (shards 1–2):**
  - run `python -B docs/r4/main_menu/wave1_check.py`;
  - report its summary to the user;
  - wait for approval of wave 2.
- **After all 6 shards:**
  - run `python -B docs/r4/main_menu/analysis.py`;
  - write `docs/r4/main_menu/REPORT.md`.
