# PRISM Harness V2: real-model smoke-test plan (proposal, for review)

**Status:** proposal only. No agent run, experiment, code change, configuration change or merge was made in preparing
it. Inspected at `feature/option3-contract-axis` @ `6518539d`. The supporting analysis is read-only: the recorded
breadth runs, plus one offline PRISM index survey with no model, written only to the scratchpad.

**What a smoke test can and cannot show:** whether the R1–R7 mechanisms work end to end with the real model. It
establishes no effectiveness, and its results are never pooled with the breadth study's 192 runs.

---

## 1. Executive summary

- **Size:** **6 real-model runs on 4 breadth tasks** (plus one conditional and one optional), plus **1 model-free R4 check**. One Kaggle GPU session (2 × T4)
  of about 2–2.5 hours.
- **Task choice:** each task was chosen from the recorded breadth runs because it reliably produced the condition
  the mechanism needs:
  - **R1 and R5: `bd-move-02`**, both arms. Each of its 6 recorded runs had repeated-call refusals (two or more each)
    and failed edits, and all 6 hit the 60-turn limit.
  - **R3: `bd-move-05`**, both arms. Its recorded runs called `done` at turns 15–26, with tests passing. In 3 of 6 the
    offline binding check found a real rebinding (`ColorTriplet`), so the challenge can fire with turns left for the
    agent to respond.
  - **R7 and R2 resolved references: `bd-delete-07`**, PRISM_GW_C. All 3 recorded runs stopped at turns 9–10 with the
    task unresolved, after PRISM listed 1 reference; after R7 it lists 2.
  - **R2 possible references: `bd-signature-07`** (packaging), PRISM_GW_C. An offline survey of all 32 starting states at the current head found only three tasks where PRISM reports possible references: `bd-signature-07` with 13 resolved and 2 possible (the mixed case R2 must keep apart), and `bd-signature-03` and `bd-delete-03` with 0 resolved and 4 and 2 possible. **No task produces a known-limit entry**, so R2's limits part cannot be exercised by any breadth task and stays covered by unit tests only.
- **R4:** no breadth task reliably times out. In 192 runs, only one hit a test timeout during the run
  (`bd-delete-08`, BASELINE_LSP, seed 401). I therefore propose a separate model-free check. It replays a final state
  the agent itself recorded, in which `tests/test_serving.py` hangs (reproduced by the quality evaluator in 3 runs),
  through the V2 test runner. Nothing is invented and no application code is touched.
- **Arms:** BASELINE_LSP and PRISM_GW_C, the breadth study's two arms. PRISM_LSP is not recommended (section 3).
- **No V1/V2 re-runs:** the recorded breadth runs serve as the descriptive V1 reference.
- **Four integration gaps found** (section 2.3), none blocking:
  1. The breadth batch driver cannot pass `--harness-version`.
  2. The raw-template pre-flight checks only the V1 tool list, without `edit_lines`.
  3. The R3 findings are not logged in structured form.
  4. The gateway summary does not count possible references and limits.

---

## 2. Current implementation and CLI verification

### 2.1 How the breadth study ran (verified from the code)

| Layer | What it is | V2 support |
|---|---|---|
| `kaggle/r4_breadth_main_cell.py` | the pinned main cell (commit `394b44f3`, shards 1–8). Sets up Ollama 0.34.0, the model and Python 3.12.13; calls the batch driver once per block | **must not be used or edited**: it is pinned to the frozen commit, writes to `reports/r4/breadth_shard<k>`, and has no harness version |
| `harness.experiments.r3.pilot_run` | the batch driver: `TASKS OUT NAME=CLONE --cache-py --cache-js --base-url --seeds --turn-cap --versions … [flags]`; runs one `runner` process per run | **no `--harness-version` option** (its `extra` list doesn't forward it) |
| `harness.experiments.r3.runner` | one run: `TASK_JSON ARM SEED --clone --out --cache [flags] --harness-version {1,2}` | **yes**: `--harness-version 2` (default 1) |

The frozen configuration: model `devstral-small-2:24b-instruct-2512-q4_K_M` with three pinned layer digests; Ollama
0.34.0; 2 × T4; turn cap 60; `R3_BUDGET_TOKENS=1000000`. The flags were
`--ledger --phase1 --raw-tools --feedback --guards --edit-fix --gateway-families --record-final`. Each task
environment uses uv-managed CPython 3.12.13 (uv 0.13.10, `r4/pyruntime.py`).

### 2.2 What `--harness-version 2` switches on (`harness/experiments/r3/harness_version.py`, `runner.py`)

| Switch | Arms | Where it shows in the outputs |
|---|---|---|
| R1 refusal consistency (answer re-shown once and pinned) | all | `.jsonl` turn records: `"refused": true`, `"reshow": true`; output text "Its answer is repeated below once" |
| R1 recovery note | all | `.jsonl`: `"recovery_note": true` on the turn; `.json` summary: `recovery` (episodes, notes, recoveries) |
| R1 gateway `stall` not fired on refusals | gateway arms | `.json` `gateway.by_type` (`stall` count) |
| R2 uncertainty report | **gateway arms only** (`gateway.uncertainty=True`); the `prism_find_references` output also lists reasons and limits in PRISM arms | the gateway message text in `.jsonl` ("resolved place(s)", the possible references with reasons, the limits) |
| R3 binding check at `done` | all (every breadth task has `done_gate`) | `.jsonl`: the `done` turn's `gate.message` (truncated to 1,500 characters), `accepted: false` |
| R4 timeout feedback | all | the `run_tests` output: the running test's id and stack |
| R5 edit feedback and `edit_lines` | all | `.jsonl`: `tool: "edit_lines"`; refusal categories `[stale]` / `[not contiguous]` / `[differs]` in outputs |
| Fairness: no git history | BASELINE_LSP `run_shell` | the `run_shell` output for `git log/show` |
| R7 graph | **every PRISM arm, any harness version** (the index, schema 13) | the gateway's `places` and `start_places` in `.json` |
| Run record | all | `.json` summary: `"harness_version": 2` (written only when not 1) |

### 2.3 Integration gaps found (not fixed; each needs your decision)

| # | Gap | Effect on the smoke test | Options |
|---|---|---|---|
| G1 | `pilot_run` (the batch driver) doesn't forward `--harness-version` | the breadth driver can't run V2 | **recommended:** call `runner` directly per run (section 6), with no code change. Alternative: a one-line forwarding change (code change, separate approval) |
| G2 | `raw_preflight` builds the V1 tool list and system prompt (`native_tools(version, guards)`, no `line_edit`) | the pre-flight can't confirm that `edit_lines` is rendered and parsed through the raw devstral template | **recommended:** run the pre-flight as is (it still checks everything else), and treat "an `edit_lines` call parsed correctly in a real run" as an explicit acceptance item (A6). Alternative: extend the pre-flight (code change) |
| G3 | the R3 findings (`DoneGate.last_binding`) are not written to the run log; only the gate message text is | evidence must be read from the message text | parse the message (section 7). Alternative: log the structured findings (code change) |
| G4 | the gateway's `finish()` summary has no count of possible references or limits | R2 evidence must come from the message text | parse the `.jsonl` gateway messages (section 7) |

**Not a gap but important:** R7 is a change to PRISM's graph, not a harness switch. A PRISM arm run at the current
head with `--harness-version 1` is therefore **not** the breadth study's V1 behaviour. A same-head V1 run would not
reproduce the frozen condition, which is another reason not to propose V1 re-runs.

---

## 3. Proposed task and arm allocation

### 3.1 Evidence used for the selection (recorded breadth runs, 3 seeds per arm)

| Task | Arm | Resolved | Hit 60-turn limit | Runs with ≥ 2 refusals | Runs with a failed edit | Loop min / run | k tokens / run |
|---|---|---|---|---|---|---|---|
| bd-move-02 | BASELINE_LSP | 0/3 | 3/3 | 3/3 | 3/3 (19 failed edits) | 6.1 | 339 |
| bd-move-02 | PRISM_GW_C | 0/3 | 3/3 | 3/3 | 3/3 (15) | 8.1 | 490 |
| bd-move-05 | BASELINE_LSP | 3/3 | 0/3 | 0/3 | 2/3 | 2.9 | 92 |
| bd-move-05 | PRISM_GW_C | 3/3 | 0/3 | 0/3 | 2/3 | 1.9 | 68 |
| bd-delete-07 | PRISM_GW_C | 0/3 | 0/3 (stopped at turns 9–10) | 0/3 | 2/3 | 1.5 | 35 |
| bd-signature-07 | PRISM_GW_C | 0/3 | 3/3 | 3/3 | 3/3 (14) | 8.7 | 496 |
| bd-delete-03 (optional) | PRISM_GW_C | 3/3 | 0/3 | 0/3 | 0/3 | 1.2 | 42 |

Offline survey of PRISM's reference answers at the start state of all 32 tasks (current head, no model, scratchpad only): possible references only in `bd-signature-07` (13 resolved + 2 possible), `bd-signature-03` (0 + 4) and `bd-delete-03` (0 + 2), all with the reason "receiver type unknown; matched by name"; **known limits: none in any task**; `bd-delete-07`: 2 resolved, 0 possible.

R3 findings in the recorded runs: the offline binding check, run on each recorded final state, found something in all
6 `bd-move-02` runs. However, the gate rejected those runs first for failing tests, and the binding check runs only
when nothing else fails (`done_gate.check`). Their `done` also came at turns 59–60, leaving no turns to respond. It
found a **confirmed** `ColorTriplet` rebinding in 3 of 6 `bd-move-05` runs (`BASELINE_LSP` 401 and 402,
`PRISM_GW_C` 401), all accepted at turns 15–26.

### 3.2 The allocation (7 runs)

| # | Task | Repository / family | Arm | Behaviours targeted | Why this task | Observable in one run? |
|---|---|---|---|---|---|---|
| S1 | bd-move-02 | cattrs / move | BASELINE_LSP | R1 (refusal consistency, recovery note), R5 (edit feedback, `edit_lines`), fairness (no git history) | refusal episodes in 6/6 and failed edits in 6/6 recorded runs | **likely** for R1 and the R5 feedback; `edit_lines` use is the agent's choice (possible, not certain) |
| S2 | bd-move-02 | cattrs / move | PRISM_GW_C | R1 in the gateway arm (no `stall` on refusals; same neutral note), R5, R2 wording ("resolved place(s)") | same; the gateway's `stall` fired on every refusal in V1 | likely, as S1 |
| S3 | bd-move-05 | rich / move | BASELINE_LSP | R3 binding challenge and the agent's response; no PRISM text in BASELINE_LSP | done at turns 19–26 with tests passing; confirmed finding in 2/3 recorded BASELINE runs | **about 50%**: depends on the agent making the same move |
| S4 | bd-move-05 | rich / move | PRISM_GW_C | R3 in the gateway arm (the gate runs after the gateway; same neutral text) | confirmed finding in 1/3 recorded GW runs | about 33–50% |
| S5 | bd-delete-07 | sqlglot / delete | PRISM_GW_C | R7 in a live run (2 resolved places), R2 resolved / possible / limits | the R7 case: before, PRISM listed 1 place and the agent stopped early | **certain** for R7's place count (deterministic index); the agent's response is not |
| S6 | bd-signature-07 | packaging / signature | PRISM_GW_C | R2: 13 resolved and 2 possible references reported separately; the possible ones never counted or presented as confirmed | the only task with both resolved and possible references at the start; the gateway engages in every recorded run (turn cap 3/3, `done` blocked) | **certain** that the gateway reports the 2 possible references (deterministic index); whether the agent acts on them is not |
| S8 (optional) | bd-delete-03 | fastmcp / delete | PRISM_GW_C | R2 edge case: 0 resolved, 2 possible (formerly "0 of N place(s)" with the possible ones dropped) | cheap (≈ 1–2 min) and the only clean 0-resolved case | certain for the report |
| S7 | bd-move-05 | rich / move | BASELINE_LSP, **second seed** | R3 again, if S3 didn't trigger | raises the chance of seeing R3 in BASELINE_LSP once from ~50% to ~75% | **conditional**: run only if neither S3 nor S4 showed the challenge |

So 6 runs are planned, plus 1 conditional (S7) and 1 optional (S8). The R4 check (section 5) needs no model.

### 3.3 Arm choices

- **BASELINE_LSP** is needed for:
  - R1, R3 and R5, which are shared-harness changes and must behave the same in every arm;
  - the isolation check: no PRISM text may reach BASELINE_LSP.
- **PRISM_GW_C** is the only arm where R2's gateway report and the R1 gateway change act.
- **PRISM_LSP: not recommended.** It wasn't an arm of the breadth study, so there's no recorded reference for it. It
  differs from PRISM_GW_C only in having no gateway, and its V2 code paths (shared harness, PRISM tools with reasons
  and limits) are all exercised by S2 and S5/S6. If you want it covered anyway, add one run of S5's task in
  PRISM_LSP (≈ 2 minutes): it would show the `prism_find_references` uncertainty output without the gateway.

### 3.4 V1 / V2 comparison

Not proposed. The recorded breadth runs (same model, flags, turn cap and tasks, at `394b44f3`) are the V1 reference,
used descriptively only.

A same-seed V1 re-run on the current head would cost one run per pair and add little:
- V2's system prompt differs from turn 1 (the `edit_lines` documentation), so the two runs diverge immediately and a
  shared seed pairs nothing;
- R7 also changes PRISM arms in V1 (section 2.3).

If a comparison is wanted later, it belongs in the controlled study, with its own seeds and sample size.

---

## 4. R1–R5 behaviour coverage matrix

| Requirement | Selected task | Arm | Expected evidence | Acceptance criterion |
|---|---|---|---|---|
| R1 no-progress detection and recovery note | bd-move-02 (S1, S2) | BASELINE_LSP, PRISM_GW_C | `.jsonl` `recovery_note: true` on a turn; `.json` `recovery` summary; the note's text | the note appears **at most once per episode**, only after 6 calls without new information or 2 refusals; the text is identical in both arms and names action kinds only (no PRISM tool names in BASELINE_LSP) |
| R1 refusal consistency | bd-move-02 (S1, S2) | both | `refused` / `reshow` turn flags; the re-shown answer once; later refusals point to that turn | no refusal says an answer is "in your history" unless that turn is still in the prompt (checked against the compaction record); at most one re-show per episode |
| R1 gateway `stall` | bd-move-02 (S2) | PRISM_GW_C | `gateway.by_type.stall` | no `stall` intervention fired by a refusal (V1 S2-equivalent recorded runs: one on every refusal) |
| R2 resolved vs possible vs limits | bd-delete-07 (S5), bd-signature-07 (S6), bd-delete-03 (S8, optional); wording also in S2 | PRISM_GW_C | gateway messages: "N of M resolved place(s)"; possible references listed with reasons; limits named | possible references never counted in "resolved" and never presented as confirmed; completion unchanged (the gateway still blocks `done` only on resolved places); the counts equal the offline survey's for the same start state |
| R7 nested classes (live) | bd-delete-07 (S5) | PRISM_GW_C | `.json` `gateway.places` / `start_places` | start places = {`mysql.py:762` (definition), `mysql.py:767`, `doris.py:124`}: 2 resolved references including the Doris override, plus the definition (V1 recorded: 762, 767). Corrected 2026-12-03 before the runs (was "2 resolved places", ambiguous) |
| R5 edit feedback | bd-move-02 (S1, S2) | both | refused edits carry `[stale]`, `[not contiguous]` or `[differs]` with line and character | every refused `edit_file` / `edit_lines` has a category; none says only "not found" |
| R5 `edit_lines` | bd-move-02 (S1, S2); any run | both | `edit_lines` in the tool list (system prompt / native tools); calls in `.jsonl`; results | **offered:** in every V2 run's tool list. **Parsed:** any call the model makes is read as a valid call through `--raw-tools` (gap G2). **Validation:** a mismatched expected text is refused with a category and changes nothing |
| R3 binding challenge | bd-move-05 (S3, S4, S7) | both | the `done` turn's gate message with the binding finding; the next turns | the challenge appears only when the tests pass and a finding exists; once per finding set; the same neutral text in both arms; a second `done` with the same findings is accepted |
| R4 timeout diagnostics | recorded final state of bd-delete-08 (section 5) | harness integration, no model | `run_tests` output | names `tests/test_serving.py::<test>` that was running, and shows its stack (repository frames) |
| Isolation | every BASELINE_LSP run | BASELINE_LSP | prompts and tool outputs in `.jsonl` | zero occurrences of `prism`, `PRISM`, `gateway`, `possible reference`, `resolved place` |

---

## 5. Timeout diagnostic (R4) validation approach

**Why not a breadth task:** a test timeout depends on what the agent does. In 192 recorded runs, one run saw a
timeout during the run (`bd-delete-08`, BASELINE_LSP, seed 401, `tests/test_serving.py`, twice). The quality
evaluator found the same file hanging at the **final state** of 3 runs (`bd-delete-08` BASELINE_LSP 401, PRISM_GW_C
401 and 402). A live smoke run therefore has a small chance of exercising R4 and costs 19–27 minutes. Adding a hang to
a task would invent a condition, which is excluded.

**Proposed isolated check (no model, no agent, CPU only, about 15 minutes):**
1. In a scratch directory, separate from `reports/`, make a worktree of a werkzeug clone at `bd-delete-08`'s commit.
   Apply the run's recorded `start.patch`, then its recorded `final.patch`
   (`reports/r4/breadth_shard7/final_state/bd-delete-08__BASELINE_LSP__401.*`, read-only).
2. Build its environment with the pinned Python 3.12.13 (`pybuild`, as the runner does).
3. Run `tests/test_serving.py` through the V2 test path (`SharedTools` with `timeout_feedback=True`; the 600 s file
   timeout unchanged).
4. Record the output. Then run the same through V1 (`timeout_feedback=False`) on the same tree as the reference: the
   recorded V1 output was `timeout after 600s: '..F......'`.

**Pass:**
- the V2 output names the test that was running;
- it shows a stack with at least one repository frame;
- it keeps stderr;
- V1's output is unchanged.

The tree is the agent's own recorded edit, nothing is invented, and no application code is modified. This needs a
short script, written to the scratchpad only. If you'd rather avoid even that, the fallback is the existing
`tests/test_r4_timeout_feedback.py`, which already runs real pytest hangs, and R4 is then marked NOT EXERCISED in the
live smoke test.

---

## 6. Exact proposed execution commands (not executed)

**Where:** a new Kaggle notebook with GPU T4 × 2, the same hardware as the breadth study. This container has no GPU
and no Ollama. The pinned main cell is **not** used or modified.

### 6.1 Environment (as the main cell does it, re-typed for the smoke notebook)

```bash
# code at the reviewed commit (read-only use of the repository)
git clone -q -b feature/option3-contract-axis https://github.com/rohith-hash-stack/SCE.git /kaggle/working/SCE
cd /kaggle/working/SCE && git checkout -q 6518539d
pip install -q -e . tokenizers "uv==0.13.10" packaging "pyflakes==3.2.0" "jedi==0.19.2" "ast-grep-cli==0.39.6"

# Ollama 0.34.0 and the pinned model (check the three layer digests against MAIN_FREEZE_PACKAGE.json before use)
curl -L https://github.com/ollama/ollama/releases/download/v0.34.0/ollama-linux-amd64.tar.zst -o /tmp/ollama.tar.zst
tar -I zstd -xf /tmp/ollama.tar.zst -C /usr/local
OLLAMA_HOST=127.0.0.1:11434 CUDA_VISIBLE_DEVICES=0,1 OLLAMA_KEEP_ALIVE=4h OLLAMA_NUM_PARALLEL=1 \
  OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q8_0 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_CONTEXT_LENGTH=20480 \
  nohup ollama serve > /kaggle/working/ollama.log 2>&1 &
ollama pull devstral-small-2:24b-instruct-2512-q4_K_M

# the pinned task Python, as the breadth study (r4/pyruntime.py: install, then restrict uv to it)
python -B -m harness.experiments.r4.pyruntime prepare /tmp/v2smoke/python --out /kaggle/working/harness_v2_smoke/python_runtime.json
# (pyruntime's documented CLI: installs 3.12.13 and verifies uv 0.13.10 and the interpreter; stops otherwise)
```

### 6.2 Run variables

```bash
SCE=/kaggle/working/SCE
OUT=/kaggle/working/harness_v2_smoke          # never under reports/r4/, never a breadth_* name
CACHE=/tmp/v2smoke/cache/py                   # all 32 tasks are Python
MODEL=devstral-small-2:24b-instruct-2512-q4_K_M
FLAGS="--model $MODEL --ledger --phase1 --raw-tools --feedback --guards --edit-fix --gateway-families --record-final"
export R3_BUDGET_TOKENS=1000000 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$SCE:$SCE/src
export UV_PYTHON_INSTALL_DIR=/tmp/v2smoke/python UV_MANAGED_PYTHON=1 UV_PYTHON_DOWNLOADS=never
mkdir -p $OUT/tasks && echo "harness v2 smoke test; NOT breadth-study data; code 6518539d" > $OUT/NOT_BREADTH_DATA.txt
```

### 6.3 Pre-flight (unchanged module; checks the V1 tool list only, gap G2)

```bash
python -B -m harness.experiments.r4.raw_preflight --base-url http://127.0.0.1:11434 --model $MODEL \
  --out $OUT/preflight.json --versions BASELINE_LSP PRISM_GW_C --guards
```

### 6.4 Per-task inputs (read-only extraction from the frozen task file; the file isn't modified)

```bash
for T in bd-move-02 bd-move-05 bd-delete-07 bd-signature-07 bd-delete-03; do
  python -c "import json,sys; t={x['id']:x for x in json.load(open('$SCE/harness/experiments/r4/breadth/tasks.json'))['tasks']}['$T']; json.dump(t, open('$OUT/tasks/$T.json','w'))"
done
# clones: one per repository, from tasks.json's repo_urls, into /tmp/v2smoke/repos/<repo> (as the cell's fetch())
```

### 6.5 The runs (seed 501: new, not used by the pilot (400) or the main study (401–403))

```bash
R="python -B -m harness.experiments.r3.runner"
C=/tmp/v2smoke/repos
B="--out $OUT --cache $CACHE --base-url http://127.0.0.1:11434 --turn-cap 60 $FLAGS --harness-version 2"
$R $OUT/tasks/bd-move-02.json   BASELINE_LSP 501 --clone $C/cattrs  $B    # S1
$R $OUT/tasks/bd-move-02.json   PRISM_GW_C   501 --clone $C/cattrs  $B    # S2
$R $OUT/tasks/bd-move-05.json   BASELINE_LSP 501 --clone $C/rich    $B    # S3
$R $OUT/tasks/bd-move-05.json   PRISM_GW_C   501 --clone $C/rich    $B    # S4
$R $OUT/tasks/bd-delete-07.json PRISM_GW_C   501 --clone $C/sqlglot $B    # S5
$R $OUT/tasks/bd-signature-07.json PRISM_GW_C 501 --clone $C/packaging $B  # S6
$R $OUT/tasks/bd-delete-03.json PRISM_GW_C   501 --clone $C/fastmcp $B    # S8 (optional)
# S7, only if neither S3 nor S4 showed the R3 challenge:
$R $OUT/tasks/bd-move-05.json   BASELINE_LSP 502 --clone $C/rich    $B
```

Each run writes `$OUT/<task>__<arm>__<seed>.json`, `.jsonl`, `.score.json` and `$OUT/final_state/`. The run ids carry
seed 501/502, the folder is distinct, and the summary carries `"harness_version": 2`. These are three independent
markers that keep the files apart from the breadth study's.

### 6.6 After the runs (offline)

```bash
python -B -m harness.experiments.r4.guidance_metrics $OUT --out $OUT/guidance_metrics.json      # L1-L4
python -B -m harness.experiments.r4.pyruntime check-records $OUT $OUT/python_runtime.json        # every run on 3.12.13
```

The extraction script in section 7 is a scratch script, proposed for writing after approval.

**Results location:** kept in the Kaggle output, or pushed to a new path such as `reports/harness_v2_smoke/`. That
path is gitignored, like every `reports/` path, and would be added only on your decision. Never under
`reports/r4/breadth_*`, and never read by `counting.py`, `main_analysis.py` or the quality evaluator.

---

## 7. Expected evidence and logging requirements

For every run, one row with:

| Field | Source |
|---|---|
| task, arm, seed, harness version, model, code commit | `.json` summary (`harness_version`); the notebook's recorded commit and model digest |
| turns, ending, tokens, seconds | `.json` (`turns`, `end`, `used_tokens`, `seconds`) |
| recovery notes: count, turns, episode lengths, recovered within 4 calls | `.jsonl` `recovery_note`; `.json` `recovery` |
| refusals, re-shows, repeated calls | `.jsonl` `refused`, `reshow`; repeated (tool, args) pairs |
| resolved / possible reference counts, limits | gateway messages in `.jsonl` (gap G4); `.json` `gateway.places`, `start_places` |
| `edit_lines`: offered / called / applied / refused (category) | system prompt (first turn) and tools; `.jsonl` |
| failed edits by category | `.jsonl` outputs (`[stale]`, `[not contiguous]`, `[differs]`) |
| R3 challenge: turn, findings (from the message text, gap G3), the agent's next 3 actions, the second `done` | `.jsonl` `gate` on `done` turns |
| timeout diagnostics | `run_tests` outputs; the separate R4 check's output |
| L1–L4 | `guidance_metrics` |
| errors, parse errors, stubbed turns, crashes | `.json` (`parse_errors`, `turns_stubbed`, `outputs_cut`), the process exit code, stderr |
| task outcome | `.score.json` `resolved` (the unchanged scorer) |
| isolation | for BASELINE_LSP runs: a scan of every prompt and output for PRISM text |

Each mechanism is reported at four separate levels. None implies the next:

1. **Triggered:** the mechanism fired, for example a note was emitted or a challenge was shown.
2. **Correct:** its content was right, for example the counts match the offline survey, the finding is real, and the
   category matches the actual edit mismatch.
3. **Consumed:** the agent's next actions show it read the information, for example it re-read the file named, edited
   the import named, or used `edit_lines` after a `[stale]`. This is judged descriptively from the next ≤ 4 turns.
4. **Task resolved:** `.score.json`. This is reported, never attributed to a mechanism.

---

## 8. Objective acceptance criteria

Each item is classified **PASS**, **FAIL**, **NOT EXERCISED** or **INCONCLUSIVE**. An item can be FAIL only if the
condition that triggers it occurred, or if it is unconditional.

| # | Criterion | Unconditional? | FAIL if |
|---|---|---|---|
| A1 | every run starts, completes (any ending except `error`), writes `.json` / `.jsonl` / `.score.json`, and records `harness_version: 2` | yes | a crash, a missing file, or a missing or wrong version |
| A2 | the raw-template pre-flight passes for both arms | yes | exit ≠ 0 |
| A3 | BASELINE_LSP: no PRISM text in any prompt or output; its tool list matches PRISM_GW_C's shared tools | yes | any occurrence |
| A4 | the recovery note fires only under its rule (6 calls without new information, or 2 refusals), at most once per episode, with identical text across arms | conditional on an episode | a note without an episode, two in one episode, or arm-specific text |
| A5 | refusal consistency: no refusal points to an answer no longer in the prompt; at most one re-show per episode | conditional on a refusal | either violated |
| A6 | `edit_lines` is offered in every V2 run; any call is parsed as a valid call; a wrong expected text is refused with a category and leaves the file unchanged | offered: yes; the rest conditional | not offered; a call misparsed; a refused edit that changed the file |
| A7 | every refused edit has a category | conditional | an uncategorised refusal |
| A8 | gateway (S2, S5, S6): "resolved place(s)" wording; possible references listed separately with reasons; never counted in N of M; `done` blocking unchanged | conditional on possible references for listing; wording unconditional in gateway runs | possible references counted or called confirmed; wording missing |
| A9 | R7 (S5): `bd-delete-07` gateway start places = exactly {`mysql.py:762` (definition), `mysql.py:767`, `doris.py:124`} (the definition + 2 resolved references; V1 recorded: 762 and 767 only). **Corrected 2026-12-03, before the smoke runs (user decision):** previously "= 2", an error: that 2 was the V1 gateway count, not the R7 count | yes (deterministic) | any other set |
| A10 | R3: a challenge only after the tests pass and a finding exists; once per finding set; neutral text (no PRISM terms); a repeated `done` with the same findings is accepted | conditional on a finding | challenge without a finding, a repeat, or PRISM text |
| A11 | no `stall` intervention caused by a refusal in PRISM_GW_C | conditional on a refusal | any |
| A12 | R4 isolated check: running test named, stack shown, stderr kept; V1 unchanged | yes (if the check is approved) | any missing |
| A13 | outputs only in the smoke folder; `git status` clean for `reports/r4/`, `harness/experiments/r4/breadth/`, the task file and answer keys (sha256 as frozen) | yes | any change |

**The smoke test passes** when all unconditional items PASS, and no conditional item is FAIL. NOT EXERCISED items are
listed. They do not fail the test, but each is carried into the controlled study's design as untested.

---

## 9. Risks, limitations and untested behaviours

- **One run per condition.** Behaviour is stochastic (temperature 0.2). Firing or not firing in one run says
  nothing about rates.
- **R3 depends on the agent repeating a rebinding move:** about 50% per run, from the recorded runs. The conditional
  S7 limits this risk, but R3 in PRISM_GW_C may remain NOT EXERCISED.
- **R4 is not observed in a live loop** under this plan. The isolated check covers the mechanism, not the agent's
  reaction to the report.
- **`edit_lines` adoption is the agent's choice.** Its validation path may go unobserved if the model never calls it.
  Its parsing through `--raw-tools` is not pre-flighted (G2), so the first real call is the first test.
- **R2:** possible references occur in only 3 of 32 tasks, all with one reason ("receiver type unknown"); the other reason ("defined only in subclasses") and **known limits (no task has an unresolved base in the target's hierarchy)** cannot be exercised on this task set and stay covered only by `tests/test_r2_uncertainty.py` and `tests/test_r7_nested_classes.py`. A8's limits part is therefore NOT EXERCISED by design.
- **R1's thresholds (6 / 2 / 4) are untuned.** The smoke test checks their logic, not their values.
- **Kaggle variability:** model download and environment builds can take 20–40 minutes, and a session can be cut;
  each run is independent and can be re-run.
- **Not covered by design:**
  - JavaScript (all 32 tasks are Python; R4's JavaScript path is unchanged anyway);
  - PRISM_LSP (unless added);
  - V1/V2 differences;
  - effectiveness of any kind.

---

## 10. Estimated execution cost

Based on the breadth study's recorded loop times and token use for the same tasks and arms. V2 may lengthen runs:
re-shown answers and notes add tokens.

| Run | Recorded loop time (mean) | Recorded tokens (mean) | Planning estimate |
|---|---|---|---|
| S1 bd-move-02 BASELINE_LSP | 6.1 min | 339 k | ≤ 10 min |
| S2 bd-move-02 PRISM_GW_C | 8.1 min | 490 k | ≤ 12 min |
| S3 bd-move-05 BASELINE_LSP | 2.9 min | 92 k | ≤ 5 min |
| S4 bd-move-05 PRISM_GW_C | 1.9 min | 68 k | ≤ 5 min |
| S5 bd-delete-07 PRISM_GW_C | 1.5 min | 35 k | ≤ 8 min (with 2 places it may run longer) |
| S6 bd-signature-07 PRISM_GW_C | 8.7 min | 496 k | ≤ 12 min |
| S8 bd-delete-03 PRISM_GW_C (optional) | 1.2 min | 42 k | ≤ 4 min |
| S7 (conditional) | 2.9 min | 92 k | ≤ 5 min |
| Environment builds (uv installs per run) | — | — | ~2–5 min per run |
| Session setup (Ollama, model pull, Python pin) | — | — | 20–40 min |
| R4 isolated check | — | none | ~15 min, CPU only |

**Total:** about 2–2.5 hours of one Kaggle GPU session and about 1.5–2 M model tokens, all local (Ollama, no API
cost). Analysis is offline, about 1 hour.

---

## 11. Approval checklist for the next stage

Nothing below is started until you approve it explicitly.

- [ ] **1. The allocation:** S1–S6, conditional S7, optional S8, BASELINE_LSP and PRISM_GW_C, seed 501 (502 for S7). Add
  PRISM_LSP? (default: no)
- [ ] **2. Execution route:** a new, separate Kaggle smoke notebook calling `runner` directly (G1, no code change).
  The pinned main cell is not used.
- [ ] **3. Gaps G2–G4:** accept as is, with evidence read from message text (recommended), or approve small logging /
  pre-flight changes first (each a separate code change, tests and commit).
- [ ] **4. The R4 isolated check:** replay of `bd-delete-08` BASELINE_LSP 401's recorded final state through V1 and
  V2, CPU only, with a scratch script; or the fallback (R4 = NOT EXERCISED in this smoke test).
- [ ] **5. Output location:** Kaggle output only, or pushed to a new `reports/harness_v2_smoke/` path (force-added).
  Never under `reports/r4/breadth_*`.
- [ ] **6. Acceptance criteria A1–A13** and the four-level reporting.
- [ ] **7. Launching the 6 (or 7) real-model runs.** This is the step that crosses the "no agent runs" boundary.
- [ ] **8. After the runs:** the smoke report (PASS / FAIL / NOT EXERCISED / INCONCLUSIVE per item), then a
  separate decision on the controlled study's design.

**Unchanged by this plan:**
- the breadth study's tasks, answer keys, scoring, configuration, outputs and INCONCLUSIVE verdict;
- V2 stays opt-in (default 1);
- nothing is merged.

---

## Correction to A9 (2026-12-03, before any smoke run; user decision)

A model-free dry check of the runner (every pre-model stage, then a refused model connection; no model exists in the
container) showed the R7 gateway start places for `bd-delete-07` as `mysql.py:762`, `mysql.py:767`, `doris.py:124`.
The recorded V1 runs (seeds 401-403) list `mysql.py:762`, `mysql.py:767`. A9 said "= 2": that number came from the
V1 gateway record (`n_gateway` in the offline survey), not from R7, while the investigation itself said "2 resolved
references (was 1)"; the gateway's list also holds the definition line the delete task removes. A9 now names the
exact expected set. No other criterion changed.
