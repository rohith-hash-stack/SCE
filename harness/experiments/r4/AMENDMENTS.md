# R4 amendments

## R4-SANITY-2 (2026-11-11): Verification at done

**Status:** approved by the user (2026-11-11). A protocol change, applied to both arms with shared wording. It is a
development change in the sanity phase, not a pre-registered test, and goes into R4's pre-registration before the
main run.

**What changes:**
- **From the second sanity run on, a `done` call is accepted only if a gate verifies the task's goal** against the
  working tree. The gate uses checks the model could make itself (`done_gate.py`):

  | Family | Check |
  |---|---|
  | every family | at least one file changed |
  | delete | the target is no longer defined in its file, and no visible test that passed at the start (3 runs, flaky dropped) now fails. Deleted tests do not count |
  | feature | the listed fail-to-pass tests pass and the visible pass-to-pass tests still pass, with the test files restored to their start version for the check |
  | Family B | no new failure among the visible tests |

  The gate never uses the hidden scoring tests or PRISM's output.
- **A rejected done returns specific feedback.** It says what is still unmet: the target and its line, failing test
  names and the first error lines. It never lists call sites (user decision C1: listing them would shrink the
  PRISM-vs-baseline comparison; if ever added, grep-derived only). A rejected done counts as a turn.
- **Three rejected dones in a row** with no applied edit between them end the run as **`stuck_done`**. It counts as
  unresolved and is reported separately.
- **The task message states the gate and its checks** (`sanity_gate_tasks.gate_paragraph`). Both arms get the same
  gate, wording and limits.
- **Scoring is unchanged except for one thing.** The scored test files are restored to their start version before the
  hidden patch is applied: the files the hidden patch touches and, for feature, the task's test files. This fixes the
  first run's delete scorer bug, where the hidden patch did not apply over the agent's test edits.
- **A new counter, "gate accepted, scorer unresolved"** (user addition), measures how lenient the gate is
  (`sanity_report.gate_counts`).

**Why:** in the first sanity run, 25 of 37 failed runs ended with an accepted `done` while the goal was unmet. The
example is r4s-delete-02: done after 1 of 5 edits, with the target still defined and 58 tests failing. The protocol
intended `done` to mean "complete", but the model used it to stop. The gate enforces that intent.

**Not changed:**
- R3a's results;
- the turn cap (28), the window rule and the budget;
- the task prompts otherwise. In particular, the delete prompt still names the target by its index name: the
  explicitness fixes stay parked.
- The 12 runs that ended without calling done (edit-failure loops) are a separate problem; the edit-error fixes are
  parked until this run is read.

**Build check (before the run):** each task's developer change must pass the gate, and the unchanged start must not
(`sanity_gate_tasks.py`). For delete, the developer change is the source and test changes; for feature, the source
changes.

### Expectations, recorded before the second sanity run (user, 2026-11-11)

| Measure | Expected |
|---|---|
| Early done | near zero. **Accepted** early dones are near zero by construction; **attempted** early dones (rejected) are reported too |
| `stuck_done` | a new outcome; it will appear |
| Loop rate on the first run's 12 edit-loop runs | about unchanged: the gate does not help runs that never call done |
| Solve rate | uncertain |

**If the solve rate holds flat,** the edit-error fixes (currently parked) are the next step.

## R4-SANITY-3 (2026-11-11): explicit tool messages, the delete prompt, and the gate's no-change message

**Status:** approved by the user (2026-11-11), from `SANITY2_RESULTS.md`'s fixes 1–4. Both arms, shared wording.
Development changes in the sanity phase. The turn cap, budget, seeds and gate logic are unchanged, apart from fix 1.

**The fixes:**
1. **The gate's no-change message** (`done_gate.py`): when no file has changed, a delete task's rejection also states
   the target's status ("… is still defined in FILE at line N"). It is a fact, not an instruction, and stays within
   the approved scope: the target and its line, no call sites.
2. **Edit errors that help** (`r3/shared_tools.py`, `explicit=True`):
   - "not found" shows the closest lines in the file, numbered as `read_file` shows them;
   - "occurs N times" gives the line numbers of the matches;
   - an empty `old` on an existing file is explained ("an empty `old` only creates a new file; give the exact lines to
     replace").
3. **An honest cut read:** a `read_file` that hits the 4,000-token cap shows only whole lines and says so, in its
   header and at its end: "lines 1–212 of 3265 shown (cut at 4,000 tokens); continue with start=213".
4. **The delete prompt** (root cause R1, `sanity3_tasks.py`): the target is named as written in the code, with its
   kind and its start line, e.g. "Remove the method `_generate_definitions` of class `GenerateJsonSchema` from
   `pydantic/json_schema.py` (it is defined at line 377)". The gate paragraph and the gate's messages use the same
   name.

**Held:** PRISM's "not found" hints (R7), for the PRISM tool work.

**Tasks:** `sanity/tasks_v3.json`, the second run's 20 tasks with `explicit_tools` and the delete prompts above. The
tasks' gate check still holds, because the checks themselves are unchanged.

### Expectations, recorded before the third sanity run (user, 2026-11-11)

"Sanity 3 expectations: (1) Loop rate drops (target <30%). (2) Applied edits rise to ≥60%. (3) Solve rate rises above
Sanity 2's 2 delete / 0 feature. If applied edits rise but solves don't, the binding constraint becomes task
difficulty — next step is difficulty calibration or model change. If applied edits don't rise, the edit-error fixes
are wrong — next step is diagnosis. If solves rise, pipeline is validated for R4. Note: if zod/pydantic solve, the
prompt fix is likely the primary driver — the gate's status message shouldn't be doing the finding."

**To report when it lands:**
- the applied-edit rate (target ≥60%) and the loop rate (target <30%);
- the solve rate per family, the `stuck_done` count and the gate-leniency counter;
- for zod and pydantic: solved via the prompt fix, the gate fix, or both. This is read from the turn logs: whether
  the first edit to the target came before or after a rejection that stated the target's line;
- any new failure modes.

**Decisions, as recorded:**
- **Solves rise:** the R4 pipeline is validated. Next are R4's remaining prerequisites: the upstream check's false
  alarms, `prism_check_changes`, and R4's pre-registration.
- **Applied edits rise, solves don't:** task difficulty. Next is difficulty calibration or a model change, not more
  tool fixes.
- **Applied edits don't rise:** diagnosis before any more iterations.

## R4-SANITY-4 (2026-11-12): the three harness bugs fixed; thinking + planning tested first

**Status:** approved by the user (2026-11-12). Both arms, shared wording. Same 20 tasks (`tasks_v3.json`), seed 42,
turn cap 28; the gate stays active.

**Bug fixes** (all from `SANITY3_RESULTS.md`):
1. **The indentation message** (`r3/shared_tools.py`): when `old` matches once apart from whitespace, the error shows
   the file's own lines there, numbered as `read_file` shows them, so the indentation can be copied. Before, it only
   said "copy the indentation exactly".
2. **The gate and vanished tests** (`done_gate.py`): a start-passing test that did not run counts as deleted by the
   model only if the model changed that test file and the test's name is gone from it. Otherwise it is a regression
   ("N tests that passed at the start did not run …"), and done is rejected. Sanity 3's zod case: one of the suite's
   two copies stopped running after a syntax error. Vitest's "Transform failed … ERROR:" lines are now quoted.
3. **Vanished tests are visible to the model** (`run_tests`): a file whose start-passing tests (delete:
   `visible_start_pass`; feature: the listed tests) did not run, or whose test count fell since an earlier run in the
   same task, gets a warning: "N tests in this file that ran at the start did not run now …".

**The configuration:**
- **Qwen3-14B (`qwen3:14b-q8_0`)** with thinking on (answer limit 12,288 tokens, thinking included; the prompt window
  unchanged) and the plan field (`--plan`). Passed to every run via `pilot_run` (`--model --think --plan
  --answer-tokens`).
- **40 runs,** about 13–28 GPU-hours, 2–3 sessions.
- **No current-model runs and no comparison runs** unless this configuration fails.
- **The optional attribution run** (thinking without planning) is not run.

### Expectations, recorded before the run (user, 2026-11-12)

"Testing thinking+planning config first. (1) Edit rate target ≥78% (thinking alone was 78% on old harness; planning
should be neutral or slightly worse). (2) Solve rate target ≥3 of 20. (3) If <60% edits → planning is actively
hurting, revert to thinking-without-planning. (4) If edits ≥78% and solves ≥4 → this config goes to R4 directly,
comparison optional. (5) If edits ≥60% but solves <4 → model can edit but tasks too hard; next is difficulty
calibration, not model config. (6) If edits <50% → bugs weren't the only problem; think again."

**Measures:**
- **Edit rate** = applied / attempted `edit_file` calls, over all 40 runs; the "solve rate" counts tasks solved, per arm.
- **Rules (3) and (6) overlap below 50%.** Both are reported.

**To report:**
- the edit rate (target ≥78%), the solve rate per family (target ≥3 of 20), the loop rate;
- false dones: the gate should catch all, and the "gate accepted, scorer unresolved" count is reported;
- actual GPU-hours;
- a per-task breakdown of what failed and why;
- the comparison with the planning test's 78% edit rate on the old harness.

### Addition before the run (user, 2026-11-12): the per-turn progress summary (ledger)

- **What it is** (`progress_ledger.py`): every turn after the first, the harness appends a short summary (~200
  tokens) to the newest message. It is rebuilt from tool results each turn, never written by the model, so it
  survives the window rule. It has seven deterministic items (user, 2026-11-12):
  1. the turn number (N of 28);
  2. the files read so far, with the line ranges shown;
  3. the edits applied (file:line, and what changed, e.g. "replaced 7 lines with 1");
  4. the edits failed (the count, and the last 3 with turn, file and reason);
  5. the latest test result against the start state, per file: "M of the N tests that ran at the start pass now; K
     fail or did not run". It comes from the model's own last `run_tests`;
  6. task progress: for delete, the target still defined, at which line (the gate's file check); for feature, how
     many listed tests still fail (tests in files not yet run are counted apart);
  7. a one-line reminder of the goal.
- **What it never does:** run tests by itself, name callers or places to fix, or use the hidden tests. It is the same
  in both arms.
- **Why:** the model loses its earlier results once outputs are stubbed, and its earlier thinking is never kept (the
  thinking run called its own edits "the user has already tried that"). A self-written summary would carry its false
  beliefs forward ("Removed the method and its usages" after 1 of 5 edits applied); a harness-built one cannot.
- **Attribution caveat:** sanity 4 now changes three things against sanity 3: the model with thinking, the plan field
  and the ledger (plus the bug fixes). Its result tells whether this configuration works, not which part helps. Per
  the decision above, there are no comparison runs unless it fails.
- **Also reported:** how often a turn's plan contradicts the ledger's facts, for example planning an edit that is
  already applied, or claiming tests pass after a failing run.

## Post-Sanity-4 ablation plan (pre-registered 2026-11-12, while sanity 4 runs, before any of its results were seen)

Recorded verbatim (user, 2026-11-12):

"Post-Sanity-4 ablation plan (conditional on S4 outcome):
- If S4 fails all thresholds: no ablation, return to diagnosis.
- If S4 passes: run A4 first (bugs + summary, current model, no thinking/planning, 40 runs, ~3.5 hrs).
  - A4 passes → R4 on A4 config. Skip thinking entirely. Best outcome — 4–8× cheaper.
  - A4 fails → run A1 (bugs + planning + summary, current model, no thinking, 40 runs, ~3.5 hrs).
  - A1 passes → R4 on A1. Skip thinking.
  - A1 fails → thinking essential. Run A2 (bugs + thinking + summary, no planning) and A3 (bugs + thinking + planning,
    no summary). R4 on minimal winning config.
- Pass = edit rate ≥78% + solves ≥4 of 20 + loops <30%. Same as S4.
- All configs use fixed harness, same 20 tasks, seed 42.
- The order is fixed: A4 → A1 → A2/A3. Not reordered after seeing S4 results."

**Why pre-registered:** to prevent post-hoc ordering bias. Looking at S4 first invites testing "the variable that
looks good"; a fixed order removes that.

**The configurations, in terms of the harness flags** (all with the fixed harness, the gate, `tasks_v3.json`, both
arms, seed 42, turn cap 28):

| Config | Model | `--think` | `--plan` | `--ledger` |
|---|---|---|---|---|
| S4 (running) | qwen3:14b-q8_0 | on | yes | yes |
| A4 | qwen2.5-coder:14b-instruct-q8_0 (the current model) | — | no | yes |
| A1 | qwen2.5-coder:14b-instruct-q8_0 | — | yes | yes |
| A2 | qwen3:14b-q8_0 | on | no | yes |
| A3 | qwen3:14b-q8_0 | on | yes | no |

**Measures,** as defined for S4: the edit rate is applied / attempted `edit_file` calls over all 40 runs; "solves"
counts tasks resolved out of 20, per arm; the loop rate is the share of runs with a loop (R3's `turn_flags` rule).

**Open, flagged before the results (not resolved here):** the plan defines "S4 passes" (all three thresholds) and "S4
fails all thresholds", but not a partial result, for example edits ≥78% and loops <30% but solves <4. S4's own
recorded rules give a reading for some of those cases (rule (5): edits ≥60% with solves <4 means task difficulty).
Which branch a partial S4 result takes is for the user to decide, ideally before the S4 results are read.

## Phase 0: model capability check, pre-registered (2026-11-13, before any Phase 0 run)

**Status:**
- **Approved by the user** (2026-11-12/13). Phase 0 runs in the cloud environment, launched by the assistant, with
  three checkpoints at which it pauses for the user's go-ahead.
- **Paused** until the user upgrades the Groq plan or confirms another provider. The account's limit for
  `openai/gpt-oss-120b` is 8,000 tokens per minute (from Groq's rate-limit headers, 2026-11-13). That is below one
  agent turn's prompt, which triggers stop condition (a) below.

**Question:** a capability claim, not a PRISM claim. Can this model complete the sanity tasks on the fixed harness?

**Protocol:**
- **Model:** `openai/gpt-oss-120b`, reasoning effort `medium`.
  - Provider: Groq, or the one the user confirms. The provider and model ID are recorded per call.
  - Seed 42 is passed and recorded, though the provider may not honour it.
- **Client** (Phase 0a, `r3/loop.OpenAIChat`):
  - the tools as native function schemas (`--native-tools`; `r3/loop.native_tools`): one schema table, the same for
    both arms; the model's call is mapped back to the loop's text format; `tool_choice` required, no parallel calls;
  - JSON mode off. Groq's JSON mode returned `json_validate_failed` with an empty generation in the 0a smoke test;
  - answer limit 8,192 tokens, reasoning included; 300 s per call;
  - up to 3 retries on HTTP 429/5xx, waiting for Retry-After; retries are not turns.
- **Run endings:**
  - a call that still fails after its retries ends the run as an infrastructure death;
  - a provider-refused tool call (HTTP 400 `tool_use_failed`) is a bad reply that costs the model its turn.
- **Harness:** the fixed sanity-4 harness without the plan field:
  - the gate (R4-SANITY-2) and the three bug fixes (R4-SANITY-4);
  - the explicit tool messages and the delete prompt (R4-SANITY-3);
  - the progress summary (ledger) on;
  - the full-prompt and full-output hashes in every turn record (Phase 0b, committed before any Phase 0 run).

  Turn cap 28; window and budget unchanged.
- **Tasks:** `sanity/tasks_v3.json`, the same 20 tasks, both arms: 40 runs.

**Measurements:**
1. infrastructure deaths;
2. parse errors per turn, with provider-refused tool calls counted apart;
3. edit rate: applied non-churn edits over attempted, with churn (re-edits of the same lines with no test run in
   between) reported separately;
4. false dones: gate rejections, `stuck_done`, and what follows a rejection;
5. tests run after the last edit and before done;
6. solves per family per arm;
7. loop rate: R3's rule, plus churn;
8. gate accepted, scorer unresolved;
9. tokens, dollars and wall time per run, and the rate-limit headers.

**Pass bar (all four):**
- ≤ 2 of 40 infrastructure deaths;
- parse errors < 2% of turns;
- ≥ 4 of 20 tasks solved in at least one arm;
- a non-churn edit rate ≥ 60%.

**Readings:**
- **Pass:** go to Phase 1.
- **Infrastructure fail:** fix the client or limits and re-run; nothing about capability is concluded.
- **Infrastructure fine, 0–1 solves:** the ceiling check (gpt-oss-120b at `high` effort, BASELINE arm, the 20
  tasks).
  - If it also solves ≤ 1, the tasks are the limit, and task validity is next.
  - If it passes, the next decision is effort or model size.
- **2–3 solves:** pre-declared as not a pass. Reported; the user decides.

**Rate limits (user, 2026-11-12):**
- **Serial without approval** if the pilot shows parallel lanes are throttled.
- **Stop and report** if:
  - (a) a single call exceeds the per-minute limit;
  - (b) the projected serial time is over 12 hours;
  - (c) the projected tokens exceed the daily cap.
- **(b) and (c)** are the user's decisions (upgrade the tier, or spread the run over days).

**Checkpoints (user, 2026-11-13), each a pause for the user's go-ahead:**
1. 0a and 0b ready, before the pilot.
2. After the 2-run pilot: rate limits, anomalies, projected serial time and tokens.
3. After 10 of 40 runs: infrastructure deaths, parse errors, the edit rate so far, surprises.

### Phase 0b: "identical" for replays (user, 2026-11-12)

"'Identical' means same Python version, same installed package versions (recorded in the replay record), same OS,
same environment variables. Comparison across machines is out of scope."

**How the replay tool applies it** (`harness/experiments/r4/replay.py`):
- **The environment record:** every replay writes `replay.json`, with Python version and implementation, OS and
  machine, every package with its version, environment variable names and one hash of their values (secret-looking
  values left out), and the code commit.
- **Different environments:** two replays whose records differ compare as `not_comparable`, with the differences
  listed.
- **Within one environment:** each turn's tool, arguments, prompt, output and gate decision are compared, then the
  outcome and the scores per test ID.
- **The results:**
  - `identical`: byte for byte;
  - `identical_normalized`: equal once per-run temporary worktree paths and test timings are masked, since these
    differ between any two runs;
  - `different`: the first difference is given.

## Phase 0 on a local model (in force 2026-11-15, before the pilot)

**Status:**
- **Drafted** 2026-11-13; **finalized** 2026-11-15, when the user confirmed devstral-small-2 after the ornith
  diagnostic (`MODEL_CAPABILITY_TEST.md` §10.1). That confirmation overrides the diagnostic's pre-registered rule; see
  "Override" below.
- **The Phase 0 model is variant A, devstral-small-2.** Variant B (ornith) was not taken; it is kept below as a
  record.
- **Everything in "Phase 0: model capability check" above stands** unless changed here.

**Model change:**
- **From:** `openai/gpt-oss-120b` (Groq, reasoning effort `medium`).
- **To (variant A):** `devstral-small-2:24b-instruct-2512-q4_K_M`. Ollama 0.34.0 on Kaggle 2× T4, one lane split
  across both GPUs, flash attention, q8_0 KV cache.

**Rationale:**
- **Groq is unviable.** It caps `openai/gpt-oss-120b` at 8,000 tokens per minute for this account (from Groq's
  rate-limit headers, 2026-11-13). That is below one agent turn's prompt, so stop condition (a) above holds for every
  run.
- **A local model is the only available path.**
- **Why devstral-small-2** (capability test, `MODEL_CAPABILITY_TEST.md` §9):
  - it fits 2× T4 at `num_ctx` 20,480 (17.2 GB, 100% on GPU);
  - it completed a ~16K-token prompt with a 500-token answer (12.1 tok/s generation, 399 tok/s prompt);
  - it solved the 10-turn tool loop in 5 turns;
  - it is built for agentic coding;
  - it has no thinking mode (qwen3.8 with thinking on is estimated at 27–33 h for 40 runs; with it off, 4–6 h).

**Client:** `r3/loop.OllamaChat` (the client of every Kaggle round) replaces Phase 0a's `OpenAIChat`:
- `format: "json"` (the capability test's mode, which devstral passed);
- the `think` field is not sent;
- 4,096 answer tokens; 900 s per call;
- a call that fails is an infrastructure death;
- no retries; there is no rate limit.

The native-tool client (Phase 0a) is not used.

**Unchanged:**
- the harness (the sanity-4 fixes, the gate, explicit tool messages, the ledger on, no plan field, the Phase 0b
  hashes);
- the 20 tasks of `sanity/tasks_v3.json`, both arms, 40 runs;
- turn cap 28; the window and budget;
- the nine measurements, except that dollars become GPU-hours.

**Pass bar, unchanged (all four):**
- ≤ 2 of 40 infrastructure deaths;
- parse errors < 2% of turns;
- ≥ 4 of 20 tasks solved in at least one arm;
- a non-churn edit rate ≥ 60%.

**Claim wording:** "With devstral-small-2, the fixed harness solves ≥ 4 of 20."
- **The claim is about this model on this harness.** It says nothing about PRISM versus BASELINE, and nothing about
  other models.

**Comparability caveat:**
- **Every earlier round failed** with other models (Qwen2.5-Coder-14B, Qwen3-14B), so no result is being compared.
- **This tests whether the harness plus a capable model can solve at all.**
- **A model change has always meant partial comparability with earlier rounds.** It does again here.

**Context gap:**
- **What the capability test verified:** single calls at ~16K tokens, and a short tool loop whose prompts stayed under
  1,100 tokens.
- **What it did not verify:** a multi-turn loop at 16K-token prompts.
- **How Phase 0 checks it:** its first 10 runs (checkpoint 3) are where any degradation would appear. For each turn,
  checkpoint 3 reports parse errors, edit applies and answer quality against prompt size.

**Readings, changed:**
- **The ceiling check is not available.** gpt-oss-120b at `high` effort was to be the ceiling check after 0–1 solves,
  and it runs on Groq.
  - **If Phase 0 has 0–1 solves with infrastructure fine: accept the finding** (user's decision, 2026-11-15,
    recorded before the pilot).
    - **No ceiling check is run.** The result is reported as: "with devstral-small-2, the fixed harness solves 0–1
      of 20".
    - **Task validity is examined next,** as the pre-registration's "tasks are the limit" branch.
    - **Not chosen:** qwen3.8 with thinking on (BASELINE arm, ~13–17 h), a paid Groq tier for gpt-oss-120b at
      `high`, or deciding at the results (that risked post-hoc rationalization).
- **The rate-limit stop rules** (a) and (c) do not apply.
- **Rule (b) becomes:** stop and report if the projected time exceeds two Kaggle sessions.

**Where and how it runs:**
- **Where:** on Kaggle, not the cloud environment. The model needs the GPUs. The user runs the cell
  `kaggle/r4_phase0_cell.py`; the assistant analyses the pushed results.
- **The checkpoints become the cell's stages,** each followed by the user's go-ahead:
  1. 0a/0b ready (done);
  2. `STAGE = "pilot"`: 1 task, both arms (2 runs);
  3. `STAGE = "first10"`: 5 tasks (one per family in turn), 10 runs;
  4. `STAGE = "all"`: the remaining 30 runs.
- **Finished runs are kept** across stages and sessions.

**Variant B (ornith): not taken** (override below). Recorded as drafted:
- **Model:** `ornith:35b-q4_K_M`, `think` off.
- **Client:** `OllamaChat` with JSON mode off (`--no-json-format`); the loop parses the JSON object out of free text.
  - **If the diagnostic instead shows tool-protocol interference** (it passes only with native tool calls): a native
    Ollama tool path in `OllamaChat` must be built and tested before variant B can run. That is a further change.
- **Claim wording:** "With ornith-35B, the fixed harness solves ≥ 4 of 20."
- **Provisional:** ornith's origin is unverified, so the claim stays provisional until Phase 0 shows it working.
- **Speed:** 4.5× faster generation (54.6 tok/s) and 3.3× faster prompt processing (1,336 tok/s) than devstral, on
  the same test rig.
- **Everything else as in variant A.**

### Override of the ornith diagnostic's rule (user, 2026-11-15)

**The user's decision, verbatim:**

"The pre-registered rule returned 'JSON-mode interference confirmed' (ornith: json 1/3, free 2/3). Override
decision: keep devstral. Rationale: the diagnostic shows the actual cause is a call-shape habit — path at top level
instead of under args — not JSON mode. Free mode still failed 1/3 (seed 43, 10/10 turns, fenced JSON, no
constraint). JSON mode amplifies but doesn't cause. If ornith runs with JSON off, expected ~27 failures across 80
runs from this bug alone, confounding Phase 0's interpretation. Devstral passed 9/9 in all modes with no call-format
issues. The rule's label matches but its intent doesn't — the rule was designed to distinguish 'JSON mode is
fixable' from 'model is broken,' and this is a third case neither branch anticipated. This is the only override of
this pre-registration; future rules must distinguish 'label matches' from 'intent matches.'"

**Assistant's note on the arithmetic,** which leaves the decision unchanged:
- **Phase 0 has 40 runs** (20 tasks × 2 arms).
- **At free mode's observed rate** (1 of 3 runs stuck on this bug), the expectation is about 13 affected runs, not
  27 of 80.
- **The rate rests on n = 3 on a toy rig.** The harness's error message for the bug is more informative
  (`bad arguments for read_file: ... missing ... 'path'`), so the real rate in Phase 0 is unknown.
- **The confound argument holds at either figure.**

**The evidence:** `MODEL_CAPABILITY_TEST.md` §10.1.

**For future pre-registered decision rules:** each branch states the intent it serves, not only its label. A
result that matches a branch's label but not its intent goes to the user, not to the branch's action.

### Deferred to Phase 1: ornith with native tool calling (not built)

- **Why consider it:** ornith passed 3/3 with native tool calling, where the schema carries the argument structure.
  It is 4.5× faster at generation and 3.3× faster at prompt processing than devstral.
- **What it needs:** a native Ollama tool path in `r3/loop.OllamaChat`, with tests, and its own amendment.
- **When:** a future option for Phase 1, if ornith's speed becomes valuable. Nothing is built now.

### Phase 0 scoring: the primary score and a secondary, diagnostic score (user, 2026-11-15; before the first10 stage)

**Recorded:** after the pilot (checkpoint 2), before any of the first10 stage's 8 further runs exist.

**Primary (official) score:** strict, unchanged.
- **The rule:** each task's fail-to-pass and pass-to-pass tests exactly as in `sanity/tasks_v3.json`.
- **Pre-existing failures count:** a run broken only by a test that was already failing counts as unresolved. delete-01
  is the example.
- **The pass bar and the claim use only this score.**

**Secondary (diagnostic) score:** the runs re-scored with each task's pre-existing failures set aside.
- **What it tells us:** whether the model would have solved the task if the task were not broken.
- **It never changes the pass bar or the claim.** It is reported next to the primary score.

**The set-aside list, per task:**
- **Which tests:** the task's pass-to-pass tests that are not `passed` in a scored run that left the repository
  unchanged (empty `agent_files`) on the Kaggle run environment.
  - **With several such runs:** their intersection.
- **Where it comes from:** only runs made before Phase 0 (sanity 1–4), or a dedicated start-state scoring run. Never
  the tests a Phase 0 run broke.
- **Without such a run:** the secondary score equals the primary until a start-state run measures the list.
- **Otherwise the same as the primary:** a delete task also needs its target absent; a feature task needs its
  fail-to-pass tests passing.

**The lists for the first10 tasks, fixed now** (evidence: `PHASE0_RESULTS.md`, "Task validity, first10 batch"):

| Task | Set aside | Evidence |
|---|---|---|
| delete-01 (zod) | 1 test: `recursive-types.test.ts::recursive type with \`id\` meta` (its duplicate ID, prefixed with the file path, passes and stays scored) | 4 unchanged runs (sanity 1 and 2, both arms), all with exactly this test failed |
| delete-02 (instructor) | 57 tests in `tests/v2/test_request_local_streaming.py` | 2 unchanged runs (sanity 2 PRISM, sanity 3 BASELINE), identical 57-test sets |
| feature-01 (hono) | none | 4 unchanged runs, 0 pass-to-pass failures |
| feature-02 (litestar) | none | 4 unchanged runs, 0 pass-to-pass failures |
| delete-03 (pydantic-ai) | **not established**: no unchanged run exists. Secondary = primary until a start-state run is made | – |

**The other 15 tasks:** the same rule. Their lists are fixed before the `all` stage's results are read.

**The lists for the other 15 tasks, fixed 2026-11-15, after checkpoint 3 and before any `all`-stage run:**
- **Same rule:** unchanged runs from sanity 1–4 only.

| Tasks | Unchanged runs | Set aside |
|---|---|---|
| delete-06, delete-09, delete-10, feature-03 … feature-10 (11 tasks) | 2–6 each | **none**: 0 pass-to-pass failures in every unchanged run |
| delete-04 (hono), delete-05 (multidict), delete-07 (scrapy), delete-08 (werkzeug) | **0** | **not established**: secondary = primary unless a start-state scoring run is made before the `all` results are read |

- **Flagged, not set aside:** three of the four unestablished tasks have pass-to-pass tests broken in every earlier
  (edited) run:
  - delete-04: 4 tests;
  - delete-05: 13 tests;
  - delete-07: 10 tests;
  - delete-08: 0 tests.
- **Two explanations remain:** these may be pre-existing failures like delete-01's and delete-02's, or the
  unavoidable fallout of every agent's deletion.
- **Only a start-state run can tell them apart.** Without one, they stay scored.

### Before the `all` stage (user, 2026-11-15)

- **Start-state scoring is skipped for now.** It affects only the secondary score.
  - **Why:** the full 40-run dataset comes first.
  - **When it would run:** after the final results, only if the primary result is borderline, to explain the gap.
- **The three flagged tasks** (delete-04, -05, -07) **stay scored strictly** in both readings.
- **No change mid-run:** not to the harness, and not to the 300,000-token run budget.
- **Budget endings are tracked per run.** If the budget is a major factor across the 40 runs, the final report
  records it as a known limitation of this model on this harness.

### After Phase 0 (user, 2026-11-15)

- **Phase 0 passed:** 7 of 20 solved.
- **The start-state check is skipped.** The secondary reading stays as recorded.
- **Broken tasks are a known issue for future task mining:** delete-01, -02 confirmed; delete-04, -05, -07 flagged.
  The list is in `PHASE1_PLAN.md` §8.
- **Phase 1:** planning only (`PHASE1_PLAN.md`); nothing built yet.

### Phase 1 decisions (user, 2026-11-15)

1. **Budget accounting is unchanged.** Every prompt token counts, for comparability with earlier rounds. Prompt size
   is reduced by compaction (pointers and summaries), not by changing the counting.
2. **PRISM symbols:** a clearer error message only. File paths are not accepted. Whether the message alone changes
   the model's behaviour is seen first.
3. **The comparison's target is a 10–15% relative improvement in solve rate.** No new task mining before the
   re-baseline.
4. **Seed noise (H5) is measured after the harness fixes,** on the harness the comparison will use.
5. **Go-ahead for steps 1a–1d** (no model calls). Built and tested locally; reported in `PHASE1_BUILD.md` before any
   Kaggle cell.

**Assistant's note on decision 3:** this is a size calculation, recorded so the comparison's design is settled before
any run.
- **What the target means:** on Phase 0's BASELINE rate (6 of 20 tasks, 30%), a 10–15% relative gain is 3–4.5
  percentage points (30% → 33–34.5%).
- **What detecting it takes:** at α = 0.05 and 80% power, a two-proportion test needs about 1,700 runs per arm for
  4.5 points, and about 3,800 for 3 points. A paired design (the same tasks and seeds in both arms) lowers this, but
  it stays in the thousands of runs.
- **What that costs:** at 6 minutes a run, that is hundreds of GPU-hours, against 4 hours for Phase 0.
- **The design question for after the re-baseline:**
  - **(a)** a larger effect as the confirmatory target, for example 30% → 45%;
  - **(b)** a cheaper outcome measure with less noise than solve rate, such as tests passing per task;
  - **(c)** more tasks.

## Phase 1: the primary metric changes to "share of target tests passed" (user, 2026-11-15)

**The decision:** solve rate needs too many runs for a 10–15% relative effect. From the re-baseline on, the primary
metric is the share of each task's target tests passed. Solve rate becomes a secondary metric.

**The exact definition (approved by the user, 2026-11-15):**
- **Each run gets a score from 0 to 1.** The score is 1 exactly when the run is resolved.
- **A feature task:**

  score = (fail-to-pass tests passing ÷ fail-to-pass tests) × (pass-to-pass tests still passing ÷ pass-to-pass tests).

  Without the second factor, a run could pass the new tests by breaking the old ones.
- **A delete task:** score = 0 if the target is still defined; otherwise, the share of pass-to-pass tests still
  passing.
  - **Why the target condition:** a delete task names no fail-to-pass tests, and doing nothing keeps 100% of the
    pass-to-pass tests.
  - **"Still passing":** in the scorer's sense. A test the agent deleted is not counted.
- **Strict lists, as for the primary solve score.** delete-01's and delete-02's pre-existing failures keep those
  tasks below 1. The secondary set-aside reading applies to the score too.
- **Unit of analysis:** the task, as the mean of its runs' scores, paired across arms.

**The size of the comparison:**
- **Still to be set,** from the within-task, across-seed variance that step 1e part B measures.
- **What the continuous score adds:** partial progress counts. Phase 0's feature-06 PRISM (15 of 41 target tests)
  scores 0.37, where solve rate gives it 0.
- **Not a guarantee:** a smaller required sample is expected, not certain.

## Phase 1 step 1e: degeneration check and seed noise (pre-registered 2026-11-15, before the run)

**Approved by the user (2026-11-15).**
- **Model:** devstral-small-2:24b-instruct-2512-q4_K_M.
- **Where:** one Kaggle session, about 3–4 h, in the cell `kaggle/r4_phase1e_cell.py`.
- **Code:** pinned in the cell, with every Phase 1 build step at that commit.

### Part A: do the trailing-off parse errors go away?

**The material:** the 17 Phase 0 turns whose reply trailed off: delete-05 PRISM, turns 18–21, 24 and 27; feature-08
PRISM, turns 8, 15 and 19–27.

**Rebuilding the prompts:** each turn's prompt is rebuilt by the replay tool (`r4/degeneration_check.py`), from the
recorded replies and real tools.
- **The fidelity check:** every earlier tool output is byte-identical to Phase 0's, except `run_tests` outputs. Those
  carry per-run temporary paths and must match Phase 0's logged head.
- **Checked locally on delete-05:** 6 of 6 target turns pass.
- **A turn that fails the fidelity check** is reported and excluded from the comparison.

**The two conditions:** each turn is sent 10 times (seeds 42–51) in each.

| | Harness | Client |
|---|---|---|
| **before** | Phase 0 | `OllamaChat` as in Phase 0 |
| **after** | `--phase1`: hygiene + compaction, the same trajectory | `OllamaChat(stream_cut=True)` |

340 calls in all.

**Recorded per call:**
- a valid tool call or not;
- a degenerate tail (over 400 characters) or not;
- cut;
- repaired;
- seconds;
- answer tokens.

**Expectations, recorded before the run:**
1. **before** reproduces the problem: a parse-error rate of at least 30% over its 170 calls. If it does not, the
   problem was not reproduced and nothing is concluded about the fix.
2. **after**, the main criterion:
   - every degenerate tail is cut (no call returns over 400 characters of tail);
   - the parse-error rate is at most a quarter of before's.
3. **The feature-08 shape** (`args` complete, the final brace missing) should end up valid, repaired.
   - **The delete-05 shape** (escaped newlines inside a string) cannot be repaired. Its calls can stay parse errors,
     but the reply sent back into the history is cut to 400 characters. So "gone" is expected for the first shape
     only; the second becomes cheap, not absent.
4. **after's mean seconds per call is below before's.**

**Limit:** the trajectory is Phase 0's.
- **In a live Phase 1 run,** an earlier repaired reply would change everything after it.
- **What part A isolates:** the reply given a fixed history.

### Part B: seed noise on the Phase 1 harness (H5)

**The runs:** the 4 tasks whose arms disagreed in Phase 0 (delete-06, delete-09, feature-05, feature-09) × seeds 42,
43 and 44 × both arms = 24 runs.
- **Settings:** `--phase1`; turn cap 28; ledger on; gate on; budget unchanged (every prompt token counts).

**Reported:**
- **Per task and arm:**
  - solves out of 3;
  - the continuous score (mean and spread across seeds);
  - endings;
  - budget endings;
  - parse errors;
  - compaction counts;
  - re-reads of compacted reads.
- **Per arm:** the share of PRISM output in the prompt.

**Readings, recorded before the run:**
- **H5 is supported (the Phase 0 discordance was noise)** if either holds:
  - for at least 3 of the 4 tasks, an arm's outcome differs across its own seeds, with solves 1 or 2 of 3;
  - the arm that won a task in Phase 0 does not win it on solves across the 3 seeds.
- **Otherwise the discordance is treated as real,** and the diagnosis's H1 (PRISM output volume) is followed up first.
- **The across-seed variance of the continuous score sizes the re-baseline comparison.** No PRISM-versus-BASELINE
  claim is made from 4 tasks.
- **Also checked:** whether compaction caused extra re-reads or stale edits against Phase 0. This is descriptive;
  there is no bar.

**No change mid-run.** Results go to `reports/r4/phase1e`.

**Step 1e launched by the user on Kaggle (2026-11-15)** with `kaggle/r4_phase1e_cell.py` (code `9e46c23c`).

## Phase 1 step 1f: the reply format (pre-registered 2026-11-15, before the run)

**Why:**
- **Step 1e part A:** the cut-off fix did not meet its criterion. The broken replies are short, stop inside a JSON
  string, and come back from Ollama with no stop reason or token counts.
- **The user's reading** (Mistral's documentation): devstral is a function-calling model. Forcing JSON mode keeps it
  from its native tool format.
- **Confirmed from Ollama's registry:** devstral-small-2's chat template renders tools as `[AVAILABLE_TOOLS]`, calls
  as `[TOOL_CALLS]name[ARGS]{...}`, and results as `[TOOL_RESULTS]` (the `tool` role).
- **Not established:** the server-side reason replies stop. This step saves Ollama's log to check it.

**Built (no model calls; tests pass):**
- **`OllamaChat(tools=native_tools(version))`:**
  - Ollama native tool calling, with JSON mode off;
  - the loop's text history is framed natively (`native_messages`): a call becomes `tool_calls`, its output becomes a
    `tool` message;
  - the first call comes back as the loop's text, as `OpenAIChat` does;
  - the same schemas in both arms.
- **The runner:** `--native-tools` now applies to Ollama.
- **Free-text mode:** already `--no-json-format`.

**The check:** `kaggle/r4_phase1f_cell.py`.
- **The prompts:** step 1e's 17 turns, rebuilt the same way (7 faithful to Phase 0).
- **The calls:** 10 per turn (seeds 42–51), under 4 conditions:

| Condition | Prompts | Reply format |
|---|---|---|
| `before` | Phase 0 | JSON mode |
| `free` | Phase 0 | JSON mode off |
| `native` | Phase 0 | native tools |
| `native_p1` | Phase 1 (hygiene + compaction) | native tools |

**Decision rule, recorded before the run:**
- **The primary comparison:** parse-error rate per condition, paired on the same prompts. It is reported on all 17
  turns, and separately on the 7 faithful ones.
- **A format replaces JSON mode for the re-baseline** if its parse-error rate is:
  - at most 5% over all 17 turns;
  - below `before`'s on both the 17 turns and the 7 faithful ones.
- **If both qualify, `native` is preferred** (the model's own format), unless `free` is lower by more than 5 points.
- **If neither qualifies:** JSON mode stays, with the step 1c history cut (which stops the repeats), and the server log
  decides what is tried next.
- **Also reported:** whether a valid reply calls a tool from the arm's list, and seconds per call.

### Override of the step 1f rule: native tool calling adopted (user, 2026-11-16)

**The user's decision:**
- **What was overridden:** the pre-registered 5% bar. The rule's intent was to find a format that fixes the cut-off
  problem, and the drop from 70% to 8.8% (native tools with the Phase 1 harness, all 17 turns) meets it.
- **The new default:** native tool calling with the Phase 1 harness.
- **Evidence:** `PHASE1F_RESULTS.md`.

**Not established:** the cut-off's server-side cause. JSON mode is ruled out: free text fails as often.

**Added at the user's direction, both arms (withdrawn the same day, before any run; see "No prompt changes" below):**
the native-mode system prompt (`loop.SYSTEM_NATIVE`) said "each turn, call exactly one of the given tools; never reply
in prose". The format reminder after an invalid reply says the same
(`FORMAT_REMINDER_NATIVE`).
- **Tested:** in unit tests only. The re-baseline's first wave is its first contact with the model, and the wave-1
  health check covers it.
- **The rule from the earlier override applied:** a result matching a rule's label but not its intent went to the
  user, who decided.

## Phase 1 re-baseline: PRISM against BASELINE (pre-registered 2026-11-16, before any run)

**Approved by the user (2026-11-16).**

**The design:**
- the 20 tasks of `sanity/tasks_v3.json` (sha `a187478c…`) × seeds 42–51 × both arms = **400 runs**;
- devstral-small-2:24b-instruct-2512-q4_K_M on Kaggle 2× T4;
- cell `kaggle/r4_rebaseline_cell.py`;
- results in `reports/r4/rebaseline`.

**The harness, fixed for the whole run:**
- native tool calling (`--native-tools`), with **no prompt change**: the system prompt and the format reminder are
  Phase 0's, in both arms (see "No prompt changes" below);
- `--phase1` (history hygiene and compaction);
- ledger on, gate on, no plan field;
- turn cap 28; budget 300,000 tokens (every prompt token counts, as decided).

**The order:** waves of one seed over all 20 tasks (40 runs, about 4 h).
- **If the run stops early,** the completed waves form a balanced design.
- **The analysis then uses the complete waves only,** and says so.

**Primary metric:** the approved continuous score (amendment "the primary metric changes").
- **Feature:** (fail-to-pass passing share) × (pass-to-pass passing share).
- **Delete:** 0 with the target present; else the pass-to-pass passing share.
- **Strict lists.**
- **Code:** `harness/experiments/r4/rebaseline_report.py`, fixed in this commit.

**Primary analysis:**
- **The unit:** per task, each arm's mean score over the 10 seeds, and the paired difference d = PRISM − BASELINE
  over the 20 tasks.
- **The test:** the two-sided Wilcoxon signed-rank test on d (zero differences dropped), at α = 0.05.
- **Also reported:**
  - the mean difference with a 95% bootstrap interval (tasks resampled);
  - the paired t-test;
  - the tasks favouring each arm.

**Readings, recorded before the run:**
- **PRISM is better on these 20 tasks** if the Wilcoxon test gives p < 0.05 with mean d > 0.
- **BASELINE is better** if p < 0.05 with mean d < 0.
- **No detectable difference** otherwise. The bootstrap interval is then reported as the range of effects the data
  allow.
  - **The design can detect** a difference of about 0.08 (about 15% relative), from step 1e's spread. That was
    estimated on 4 unstable tasks, so it is approximate.
- **Every claim is limited** to these 20 tasks and this model. The tasks include the known broken ones (delete-01,
  delete-02, with pre-existing failures), scored strictly.

**Secondary:**
- **Solve rate per arm:** all runs, and tasks solved at least once. McNemar's exact test on the task-seed pairs.
- **The set-aside score:** delete-01's 1 test and delete-02's 57 tests set aside.
- **Per family.**
- **Process:**
  - infrastructure deaths;
  - parse errors per turn;
  - endings (done / turn cap / budget / stuck);
  - tokens per run;
  - PRISM output tokens per run;
  - failed edits per turn (step 1e's possible compaction side-effect).

**Stop rules:**
- **The wave-1 health check:** the cell stops for review if wave 1 (seed 42, 40 runs) has more than 2 infrastructure
  deaths, or parse errors at 2% of its turns or more.
- **Otherwise no change of any kind mid-run.** A stop at a session limit is not a change.

**Cost:** about 40 GPU-hours, or 4 Kaggle sessions. Kaggle's weekly GPU quota (about 30 hours) means this likely
spans two weeks.

### No prompt changes for native tool calling (user, 2026-11-16, before any re-baseline run)

**The user's decision:**
- **The strict line is removed** ("call exactly one of the given tools; never reply in prose"), from the system prompt
  and from the format reminder.
- **Why:** prompt-engineering one behaviour is brittle and would not generalise across tasks or models. The harness
  should be robust without it.
- **The formatting errors are left to** native tool calling and the Phase 1 history cut.
- **The residual failure rate is accepted** (8.8% of calls in step 1f, against JSON mode's 70%).

**The result:**
- **No prompt text was changed in either arm.** The system prompt (`loop.SYSTEM`) and the format reminder
  (`loop.FORMAT_REMINDER`) are Phase 0's, byte for byte.
- **What does differ is the client's framing:**
  - Ollama's `tools` field;
  - past calls sent back as native calls and their outputs as `tool` messages;
  - JSON mode off.
- **This is exactly the configuration step 1f measured** (`native_p1`, 8.8%).

**In the code:**
- `SYSTEM_NATIVE`, `FORMAT_REMINDER_NATIVE` and the loop's `native` switch are removed.
- A test pins that native tool calling adds no prompt text.
- The re-baseline cell's smoke test uses a plain request ("Use the read_file tool to read the file a.py.") and no
  system prompt.


### Re-baseline wave 1 stopped; restart with the raw tool path (user, 2026-11-16)

**What happened:** wave 1 (seed 42, 40 runs, code `a1d8d0dc`) was stopped by the pre-registered health check.
- **Parse errors:** 7.1% of turns, against the 2% bar. Infrastructure deaths: 0.
- **The cause** (`REBASELINE_WAVE1_STOP.md`): all 76 were empty replies. Ollama's tool parser discards a `[TOOL_CALLS]`
  reply it cannot complete, and `Parser.Content()` returns "" for that tag. The model's output was lost.
- **The wave-1 runs are kept** in `reports/r4/rebaseline` as a record. They are **not part of the re-baseline:** the
  harness changes.

**The user's decision: Option A, the raw tool path** (`--raw-tools`, `harness/experiments/r3/mistral_raw.py`).
- **The prompt:** the harness renders devstral-small-2's Ollama template itself, from the registry template and the
  same native message list. The JSON it prints is reproduced as Go writes it.
- **The call:** the harness calls `/api/generate` with `raw: true`.
- **The parsing:** the harness parses `[TOOL_CALLS]name[ARGS]{...}` itself. A malformed call becomes a visible parse
  error with its text, so nothing is discarded unseen.
- **No prompt wording changes.** Everything else in the re-baseline pre-registration stands.

**The gate before any run** (`r4/raw_preflight.py`):
- **The check:** the same messages (each arm's real system prompt; past calls whose arguments contain `<`, `>`, `&`,
  quotes and newlines; tool outputs; a reminder) go to Ollama's `/api/chat` and to the raw path.
- **The bar:** the prompt token counts must be equal, or the cell stops.
- **Also recorded:** whether the two give the same first call.

**The restart:**
- **From wave 1,** under a new pin, with results in `reports/r4/rebaseline2`.
- **The wave-1 health check stands as pre-registered:** stop if more than 2 infrastructure deaths, or parse errors at
  2% or more.

**Added at the user's request: turn efficiency** (descriptive, no test; `rebaseline_report.turn_efficiency`).
- **Per run:**
  - turns by kind (PRISM calls; exploration with `read_file`/`grep`/`list_dir`/`related_code`; edits applied and
    failed; test runs; parse errors);
  - the turn of the first applied edit;
  - turns between a PRISM call and the next applied edit;
  - model seconds per turn and per run;
  - mean prompt tokens.
- **Reported:** per arm, per task paired, and for solved runs only.

**Assistant's note on the premise** (`turns 20–28 because of PRISM`): it does not hold.
- **Both arms take that many turns.** Phase 0: 25 per run in each arm. Wave 1: PRISM 544 turns over 20 runs,
  BASELINE 527.
- **Wave-1 turn efficiency** (broken client, so indicative only):
  - per run, PRISM made 1.8 PRISM calls, 14.2 exploration turns, 1.7 applied and 5.4 failed edits;
  - BASELINE made 15.6 exploration turns, 2.4 applied and 5.3 failed edits;
  - model seconds per turn: 25.7 against 21.8 (PRISM's prompts are about 13% larger).
- **So in both arms the turns go to exploration and failed edits,** not to PRISM output. The re-baseline's turn
  efficiency will test this properly.

### Post-PRISM behaviour metric (user, 2026-11-16, after the re-baseline cell was launched, before any of its results were read)

**Analysis only:** `rebaseline_report.post_prism`, descriptive, no test. The pinned run is unchanged; the cell's own
`report.json` comes from the pinned script, so this metric is computed from the pushed turn logs afterwards.

**Per PRISM call, the next action:**
- an edit;
- another PRISM call;
- a `grep` for the same symbol;
- a `read_file` of the file PRISM named;
- something else.

The last two named actions count as a "post-PRISM search".

**Per run:** the turn of the first PRISM call, the exploration turns before it, and whether PRISM is called at all.

**Limit:** logs keep each output's first 300 characters, so only the target symbol and its file are checked; callers
PRISM lists further down are not.

**The historical distinction, checked against the repository:**
- **R1/R2 were single-shot:** one prompt, one answer, no tools in either arm (`harness/experiments/r1/README.md`,
  `r2/run.py`).
- **The harness did the retrieval up front:** PRISM's context in one arm, file, grep or BM25 context of the same size
  in the other.
- **Neither arm searched,** so PRISM was not replacing the model's search. It was one retrieval method against
  another, chosen by the harness.
- **Since R3, PRISM is an optional tool** the model must choose to call, next to `read_file` and `grep`.

**What the existing logs show** (descriptive; Phase 0 and wave 1, PRISM arm, 20 runs each):

| | Phase 0 | Wave 1 |
|---|---|---|
| Runs that never call PRISM | 3 | 4 |
| First PRISM call (mean turn) | 9.1 | 7.9 |
| Exploration turns before it | 7.8 | 6.2 |
| PRISM calls | 38 | 36 |
| Next action an edit | 32% | 6% |
| Next action another PRISM call | 29% | 33% |
| Next action a post-PRISM search | 13% | 19% |

**Reading:**
- **The model mostly explores on its own first** and calls PRISM late, if at all.
- **A same-target search right after PRISM is a minority** of what follows a call.
- **Most turns of exploration happen before any PRISM call,** not after it.
- **A `read_file` before an edit is often required anyway:** `edit_file` needs the file's exact text.

**What this does not change:** the re-baseline. It measures PRISM as an optional tool in an agent loop, as designed
and pre-registered.

**A different question, for later:** "PRISM as the context source" (R1/R2's setting) would need a different design.
For example, an arm that gets PRISM's context for the task's target in the first message.

## Phase 1 re-baseline, 3 arms (pre-registered 2026-11-16, before any run of this design)

**Approved by the user (2026-11-16):**
- **The question:** an agentic-tool arm and an upfront-context arm, each compared with the baseline.
- **This supersedes the two-arm design** above. Everything not changed here stands:
  - the harness: the raw tool path with its pre-flight gate, `--phase1`, ledger, gate, turn cap 28, budget 300,000
    with every prompt token counting, no prompt changes;
  - the tasks, the 10 seeds, the continuous primary metric and its strict lists;
  - the secondary readings and the turn-efficiency and post-PRISM metrics;
  - the wave-1 health check.

**The arms (versions):**

| Arm | Version | Tools | Task message |
|---|---|---|---|
| 1 | `BASELINE` | shared tools + `related_code` | the task |
| 2 | `PRISM` | shared tools + the five PRISM tools; the agent chooses when to call them | the task |
| 3 | `INJECTED` | **BASELINE's**: same tools, same system prompt | PRISM's context for the task, then the task |

**What Arm 3 gets** (`harness/experiments/r4/inject.py`): the retrieval runs once, before the first turn, through the
same `ToolLayer` call Arm 2's tools use, with the same 4,000-token cap.
- **The query uses only what the agent is told:**
  - **delete:** `prism_change_context` on the target the prompt names, as PRISM's dotted symbol. If PRISM cannot
    resolve it, `prism_ask` with the target's name and file.
  - **feature:** `prism_ask` with the feature description from the prompt (first 400 characters).
- **The block** is headed "Context from the code index (PRISM), retrieved for this task before you started:" and
  ends with a `---` line before the task. This label is the only text Arm 3 adds.
- **Recorded per run:** the tool, the query, any fallback or error, and the size in tokens.
- **Checked locally:**
  - delete-09 (litestar): `prism_change_context` on `litestar.params.Dependency`;
  - feature-04 (typer): `prism_ask`;
  - each about 1.3K tokens.
- **Its cost:** the block sits in the task message, which the window rule always keeps, so it is re-sent every turn.
  At about 1.3K tokens over 28 turns that is about 36K of the 300K budget, and up to about 112K at the 4K cap. This is
  part of what Arm 3 measures, as in R1/R2, where the whole prompt was the context.

**Primary analysis** (`rebaseline_report.py`, fixed in this commit):
- **The comparisons:** per task, each arm's mean score over the 10 seeds, then two paired comparisons over the 20
  tasks:
  - **H-tool:** `PRISM` − `BASELINE` ("does the tool help?");
  - **H-inject:** `INJECTED` − `BASELINE` ("does injected context help?").
- **The test for each:** the two-sided Wilcoxon signed-rank test, with p-values Holm-adjusted over the two
  comparisons (family-wise α = 0.05).
- **Reported for each:** the mean difference with a 95% bootstrap interval, the paired t-test, the tasks favouring each
  arm, the set-aside score, and McNemar's test on solves.
- **Descriptive only:** `INJECTED` − `PRISM`.

**Readings, recorded before the run, per comparison:**
- **The arm is better than BASELINE on these 20 tasks** if the Holm-adjusted p < 0.05 with the mean difference > 0.
- **The arm is worse** if the Holm-adjusted p < 0.05 with the mean difference < 0.
- **No detectable difference** otherwise, with the interval reported.
- **The detectable difference** is about 0.08–0.09 (about 15–17% relative), slightly larger than the two-arm design's
  because of the Holm correction. As before, it was estimated on step 1e's 4 tasks.
- **Every claim is limited** to these 20 tasks and this model.

**The order:** waves of one seed over all 20 tasks and the 3 arms. Each wave is 60 runs, about 6 h. Within a task the
arms run BASELINE, PRISM, INJECTED.
- **The wave-1 health check** (seed 42, 60 runs) stops the cell for review if there are more than 2 infrastructure
  deaths, or parse errors at 2% of turns or more.

**Cost:** 600 runs, about 60 GPU-hours, or 6 Kaggle sessions. With Kaggle's weekly quota of about 30 hours, that is
about two weeks or more.

**Results:** `reports/r4/rebaseline3`.
- **Not part of this design:** the stopped wave-1 runs in `reports/r4/rebaseline`, and any runs of the two-arm cell in
  `reports/r4/rebaseline2`.

### The 3-arm cell's pre-flight stopped it; two rendering fixes (2026-11-17, before any run)

**What the pre-flight found** on Kaggle (`reports/r4/rebaseline3/preflight.json`, code `12b0f9c8`). It worked as
designed and stopped the cell before any run:
1. **Prompt token counts 1–2 short** (raw against `/api/chat`): PRISM cases −2, BASELINE cases −1.
2. **Calls not recognised:** `/api/generate` drops the special tokens from its text, so a call came back as
   `read_file{"path": "src/a.ts"}`, without `[TOOL_CALLS]`/`[ARGS]`. The parser would have made every call a parse
   error.

**How fix 1 was found:**
- **The setup:** Ollama v0.34.0 run locally (CPU), with devstral-small-2's registry template on a small model
  (`smollm2:135m`).
- **What it showed:** both endpoints send the engine prompts of identical length, yet the token counts differ. Tool by
  tool, only `read_file` and `prism_new_function_context` differed: the two tools whose parameter names are not
  already in alphabetical order with the property that tips the tokenisation.
- **The cause:** Ollama writes **parameter property names sorted alphabetically**, and keeps **call arguments in
  their original order**.
- **The check:** with that rule, the raw and chat token counts match on all 12 tools and all 4 pre-flight cases.

**The fixes** (`harness/experiments/r3/mistral_raw.py`):
1. **Rendering:** property names are sorted when rendering tools; arguments are unchanged.
2. **Parsing:** `parse_raw(text, names)` also reads `name{...}`, where `name` is one of the arm's tool names directly
   followed by a JSON object, as well as the tagged form. A known name followed by invalid JSON is a visible parse
   error.

**The pre-flight is stricter:** wherever `/api/chat` returns a call, the raw path must parse the same call (same
prompt and seed), as well as matching the token counts. This checks the parser on the real model.

**Nothing else changes** in the 3-arm pre-registration. The cell is re-pinned, and results still go to
`reports/r4/rebaseline3` (it holds only the pre-flight file).

### 3-arm wave 1 stopped by the health check: a harness parser bug (2026-11-17)

**What happened:**
- **The pre-flight passed** (token counts and calls matched in all 4 cases).
- **Wave 1 then ran** (seed 42, 60 runs, code `3f4bcafd`), with no infrastructure deaths.
- **The health check stopped the cell:** parse errors at 11.0% of turns (161 of 1,459), against the 2% bar.

**The cause was in the harness, not the model.**
- **The replies:** 155 of the 161 were prose followed by a valid call, written as the model does: "…Let me continue
  reading the file.read_file{"path": …}".
- **The parser:** the untagged-call rule in `mistral_raw.parse_raw` refused a tool name directly after a `.`, which
  was meant to keep out dotted names such as `pkg.read_file`. The full stop ending the prose matched that rule.
- **Ollama's own parser** (the `native` path that step 1f measured) reads these replies as calls.
- **The fix:** the name may now follow any non-word character. A test pins the prose-then-call form.
- **Checked on wave 1's own replies:** the 155 parse as calls to tools in the arm's own list. The 6 left are 5
  malformed `edit_file` calls (unterminated strings, 4 of them at or near the answer limit) and 1 other. That is
  0.4% of turns.

**Wave 1 is not used.**
- **Why:** each misread call cost its run a turn and a format reminder, so the trajectories are not the harness's.
- **Kept as a record** in `reports/r4/rebaseline3`.
- **The 3-arm design restarts from wave 1** under a new pin, with results in `reports/r4/rebaseline4`.
- **Nothing else changes,** the health check included.

### Smoke test before the 3-arm re-baseline (user, 2026-11-17)

**Why:** Kaggle's execution queue is long, so a short cell (`kaggle/r4_smoke_test.py`) first shows that the full
cell's plumbing works.

**What it runs:**
- **Scope:** one task (`r4s-feature-02`, litestar), seed 42, the three arms: 3 runs.
- **Turn cap:** 12, for time; the full run keeps 28.
- **Unchanged from the full cell:** the same code, the same pre-flight gate (token counts and calls), the raw tool
  path, `--phase1`, ledger and gate.
- **Then:** the analysis script on the 3 runs. Its output is printed: per run, per task, process, turn efficiency,
  post-PRISM and injection.
- **The paired tests need at least two tasks,** so they show as `null` here.

**Not part of any result.** Results go to `reports/r4/smoke3`. The 3-arm pre-registration is unchanged.

### A sixth PRISM tool, `prism_read_code` (user, 2026-11-17, before the 600-run launch)

**Why** (the smoke test's PRISM run, `reports/r4/smoke3`, traced in `harness/experiments/r4/SMOKE3_FORENSICS.md`):
- **`prism_ask` returns no code:** the turn-1 answer was 1,308 tokens of ranked names, locations and score legs.
- **The agent read the files itself:**
  - 6 `read_file` calls and 1 `list_dir` before its first edit;
  - the code `prism_change_context` serves drops blank lines and has no line numbers, so it cannot be copied into
    `edit_file` either.
- **Its first edit failed:**
  - **The cause:** `old` held a docstring the file does not have ("Create HTML response content for an exception."
    against the real "Given an exception, produces its traceback in HTML.").
  - **Why:** by turn 10, compaction had reduced the whole-file read of turn 2 to a one-line summary (rule 4, more
    than 6 outputs back), so the agent wrote `old` from memory.
  - **The cost:** 2 turns and about 106 s of model time.

**What the tool does** (`ToolLayer._prism_read_code`, `harness/experiments/r3/tools.py`):
- **Input:** `{"symbol": str}`, any of what `prism_ask` / `prism_change_context` return:
  - a qualified name (`hits[].qname`). A partial name that exactly one indexed symbol ends with resolves as
    `prism_change_context` resolves it (`_resolve_seed_or_raise`). An unknown or ambiguous name is an error that
    lists the candidates.
  - a location `path:line` (`hits[].location`): the innermost indexed definition containing that line.
  - a file path: the whole file.
- **Output:**
  - a header (`path (lines a-b of N: `qname`, kind)`), then every line of the definition, decorators included,
    exactly as the file holds it, blank lines and indentation kept;
  - each line numbered as `read_file` numbers it (the number, a tab, the text).
- **The bytes are the shadow's** (R3-5: what PRISM may show). For a file the agent has not left unparsable, they are
  the working file's current bytes.
- **The same `ToolLayer.call` path as the other PRISM tools:** refresh, the gated-file notice, the 4,000-token cap.
- **Compaction treats it as an index tool** (rule 4: its first lines once old), as it treats the other `prism_*`
  tools. The read-specific rules (superseded, stale) stay `read_file`'s.
- **Description in the tool list** (descriptive only, no instruction on when to use it): "The exact code of a symbol,
  a location (path:line) or a file that prism_ask or prism_change_context named, with line numbers."
- **Nothing else changes:** `prism_change_context` and the other PRISM tools are unchanged; no prompt wording is
  added.

**The arms after this change:**
- **Arm 2 (`PRISM`):** shared tools + six PRISM tools.
- **Arm 3 (`INJECTED`): unchanged, without `prism_read_code`.**
  - **Why:** Arm 3 is defined as BASELINE's tools with PRISM's context prepended once ("does injected context
    help?"). An agent-callable PRISM tool there would make it a second tool arm and blur H-inject.
  - **Its injected block is also unchanged** (the `prism_ask` / `prism_change_context` answer).
  - **The user may override this before the launch.**
- **Arm 1 (`BASELINE`):** unchanged.

**Checked before the re-pin:**
- **On the smoke task's commit** (litestar `6e432d0d6b4a`):
  - `create_html_response_content` returns lines 128-160 exactly, including line 129's real docstring;
  - the location `_debug_response.py:59` from `prism_ask` returns `create_line_html`;
  - a template path returns the whole file;
  - `get` returns the ambiguity error with its 19 candidates.
- **Tests:** `tests/test_prism_read_code.py` covers:
  - exact lines with blank lines;
  - decorators;
  - partial names, locations, files;
  - errors, including a path outside the repository;
  - a file edited after indexing;
  - the tool in the PRISM arm only.
- **Template rendering** (local Ollama v0.34.0, devstral's template): raw and `/api/chat` token counts match in all 4
  pre-flight cases with the new tool list. The Kaggle pre-flight gate checks this again on the real model.

**A change to Arm 2's tools, so a new pin:**
- **The smoke test runs again first:** results to `reports/r4/smoke4`.
- **Then the 600-run cell:** results to `reports/r4/rebaseline5`. `reports/r4/rebaseline4` holds no runs of this
  design.
- **The rest of the 3-arm pre-registration stands:** the tasks, the seeds, the metric, the comparisons, the
  readings, the health check.

### Arm 3 gets the PRISM tools (user, 2026-11-17, before any run of the 3-arm design)

**The user's correction:** "For any arm, in any turn, the AI has the freedom to use PRISM tools. It is a PRISM
experiment."
- **Why it matters:** without the tools, Arm 3 is the baseline with a larger prompt, and it cannot refresh its map
  of the code as the code changes.
- **This supersedes** the previous amendment's "Arm 3 unchanged, without `prism_read_code`", and the 3-arm table's
  "BASELINE's" tools for Arm 3.

**The arms:**

| Arm | Version | Tools | System prompt | Task message |
|---|---|---|---|---|
| 1 | `BASELINE` | shared tools + `related_code`; no PRISM tools | BASELINE's | the task |
| 2 | `PRISM` (optional PRISM) | shared tools + the six PRISM tools | PRISM's | the task |
| 3 | `INJECTED` (injected PRISM) | shared tools + the six PRISM tools | PRISM's | PRISM's context for the task, then the task |

**What changed:**
- **The code:** `loop.PRISM_ARMS = ("PRISM", "INJECTED")`. The tool list, the system prompt, the native tool
  schemas and the allowed tools follow it.
- **Arms 2 and 3 now differ only in the injected block.**
- **The block is unchanged** (`r4/inject.py`: the same retrieval, label and cap).

**What the comparisons now read:**
- **H-tool** (`PRISM` − `BASELINE`): "do the PRISM tools help?"
- **H-inject** (`INJECTED` − `BASELINE`): "do the PRISM tools, plus PRISM's context up front, help?"
- **`INJECTED` − `PRISM`** (descriptive): the effect of the up-front context when the tools are there either way.
- **Unchanged:** the tests, the Holm correction, the readings, the health check, the tasks and seeds.

**The post-PRISM metric** is now also reported for `INJECTED` (`post_prism_by_arm`). `post_prism` stays PRISM's.

**Pre-flight:** Arm 3's prompt is Arm 2's (the same system prompt and tool list) with a longer task message. The
pre-flight's PRISM cases therefore cover Arm 3's tool rendering.

**Re-pinned:** the smoke test and the 600-run cell, at the same code. Results still go to `reports/r4/smoke4` and
`reports/r4/rebaseline5`; neither holds any run.

### The smoke-4 pre-flight stopped the cell: its call check read replies more narrowly than a run (2026-11-17)

**What it found** (`reports/r4/smoke4/preflight.json`, code `e045bcb6`):
- **Token counts:** raw and `/api/chat` matched in all 4 cases. The rendering, including the six-tool PRISM list, is
  right.
- **Calls:** one case did not match, "PRISM: two calls and a reminder".
  - **The reply:** devstral wrote the call in the harness's JSON format,
    `{"tool":"read_file","args":{"path":"src/a.ts"}}`, as the case's history shows earlier calls.
  - **`/api/chat`** read it as a `read_file` call.
  - **The pre-flight** counted a raw call only when `parse_raw` found the `name{...}` form, so it saw none.

**A run would have executed that call:**
- `OllamaRawChat` returns `parse_raw`'s text unchanged when it finds no `name{...}` call.
- The loop's `parse_call` then reads the JSON format, as it always has.
- So the mismatch was in the pre-flight's own reading, not in the harness.

**The fix** (`raw_preflight.py`):
- **The raw reply is read as a run reads it:** `parse_raw`, then `parse_call`.
- **The gate is otherwise unchanged:** equal token counts in every case, and wherever `/api/chat` returns a call, the
  same call.
- **Checked:**
  - the stopped pre-flight's 4 replies all match under the fixed check;
  - a test pins the JSON-format case;
  - the local Ollama pre-flight passes.

**Nothing in the design changes.** Both cells are re-pinned. Results still go to `reports/r4/smoke4` (the cell
overwrites `preflight.json`; the stopped one stays in git history) and `reports/r4/rebaseline5`.

### A descriptive code-review score (user, 2026-11-18, before the 3-arm launch)

**Why:** the review of one task's 28-turn runs (feature-02, `rebaseline3`, a voided wave):
- **BASELINE's code crashed** every HTML debug page: `sys.exc_info()` with no `import sys`.
- **PRISM's** put the traceback into the page unescaped.
- **INJECTED's** was close to the developer's.

Tests alone do not show this kind of difference.

**What it is** (`harness/experiments/r4/code_review.py`):
- **When it runs:** at scoring time, in `runner.run_task`, before `score` applies the hidden tests.
- **Deterministic:** no model is called.
- **What it looks at:** the agent's changes to source files (`.py`, JS/TS, `.html`, `.css`; test files left out),
  against the start state and against the developer's change (the task's commit).

| Check | Applies when | Value |
|---|---|---|
| No new undefined names | a Python file changed | 0/1: no name used but never defined or imported (`pyflakes` 3.2.0) that the start state's file did not already have |
| No new syntax errors | a source file changed | 0/1: no changed file that parsed at the start fails to parse now (`ast`; tree-sitter for JS/TS) |
| Helper reuse | the developer's added code calls a function defined in the repository before and after the change | share of those the agent's added code calls |
| Escaping kept | the developer's added code calls an escaping/sanitising function | 0/1: the agent's added code calls one |
| API match | the developer's added code calls other APIs (built-ins and its own new functions left out) | share the agent's added code calls |
| No regressions | always (from the scorer) | 0/1: no pass-to-pass test broken |

**The review score:**
- **Per run:** the mean of the checks that apply, in [0, 1].
- **A run that changed no source file** is not reviewed (every check is "not applicable").
- **Calls are read** from added lines by one regular expression, the same in every arm.

**Reported** (`rebaseline_report.code_review`):
- per arm: each check's mean and the number of runs it applies to, and the review score;
- the same for solved runs only;
- per task, the paired differences of the mean review score for the three arm pairs.

**Descriptive only:**
- no test;
- not part of the primary metric, the comparisons or their readings.

**Limits, recorded before any data:**
- **Checks 3–5 measure agreement with one correct solution,** not correctness. For example, API match counts a
  fallback the developer also wrote as much as the main call: it scores PRISM's `document.execCommand` copy above
  INJECTED's `navigator.clipboard.writeText`.
- **Undefined names are checked for Python only.**

**Checked:**
- **On the three feature-02 runs above:** BASELINE 0.40, PRISM 0.77, INJECTED 0.90.
  - BASELINE: `sys` flagged, helper not reused, a regression.
  - PRISM: escaping missing.
- **On multidict and typer runs:** a delete's own target is not counted as a helper, and runs with no source change
  are not reviewed.
- **Tests:** `tests/test_code_review.py`.

**The cells install `pyflakes==3.2.0`.** Both cells are re-pinned. Results stay in `reports/r4/rebaseline5` (no runs
yet).

### Seed shards (user, 2026-11-18, after wave 1, before any further run)

**Why:**
- **Runs take longer than estimated:** wave 1 averaged about 9 minutes a run, so the 600 runs need about 91
  GPU-hours, not about 60.
- **A Kaggle session stops at 12 hours.**
- **One session at a time would take about 3 weeks.** Shards let several sessions run at once.

**The change** (`kaggle/r4_rebaseline_cell.py`):
- **One shard = one seed.** `SHARD_ID` (1–10), at the top of the cell, selects seed `41 + SHARD_ID` (1 → 42, …,
  10 → 51).
  - **One cell run:** that seed's 60 runs (20 tasks × 3 arms).
  - **Results:** `reports/r4/rebaseline5_seed<SEED>`.
- **Parallel shards:**
  - each pushes only its own folder;
  - a push rejected because another shard pushed first is retried on the new head, up to 10 times, with waits
    staggered by shard.
- **Resume:** running the same `SHARD_ID` again restores that seed's folder and skips every finished run (as before).
- **Health check, per shard:** when a shard's 60 runs are done, the same check runs on its seed (infrastructure deaths
  ≤ 2, parse errors < 2% of turns). On failure, the cell pushes, says which shard failed, and stops.

**The analysis:**
- `rebaseline_report.py` accepts a glob (or a comma-separated list) of results folders and merges them:
  `'reports/r4/rebaseline5_seed*'`.
- **A run found in two folders stops the report,** so nothing is counted twice.
- **The pre-registered analysis runs on all shards merged.** Each shard's own `report.json` is a progress view only.

**Unchanged:** the design (20 tasks × 10 seeds × 3 arms), the arms, the harness, the metric, the tests, the readings.
- **The code the runs use is unchanged:** since `fed054b3`, the only change under `src/` and `harness/` is
  `rebaseline_report.py`.
- **So runs from `fed054b3` and from the new pin are the same experiment.**

**Existing runs moved, not repeated:**
- **Seed 42:** all 60 runs from `reports/r4/rebaseline5` → `reports/r4/rebaseline5_seed42`, with:
  - the wave-1 health check (passed: 0 deaths, 0.52% parse errors);
  - the pre-flight;
  - the `runs_*.log` files, which also hold seed 43's first runs.
- **Seed 43:** its 8 finished runs → `reports/r4/rebaseline5_seed43`.
- **`pilot_runs.jsonl`:** split by seed.
- **Dropped:** the partial log of the run cut off by the session limit (`r4s-delete-03__INJECTED__43`; it reruns
  from the start) and a leftover per-repository task file.
- **Shard 1 (seed 42) is therefore complete;** shard 2 (seed 43) continues from 8 of 60.

## Phase 2 changes to what the arms see (recorded 2026-11-20; not in force for any run yet)

The Phase 2 work (`PHASE2_PLAN.md`) changes the agent's tool answers. None of the 600 re-baseline runs used it. A run
on the new code is a new experiment and needs its own pre-registration, written before it starts; this entry lists
what that run would inherit.

1. **C1–C3, harness feedback, all arms** (`--feedback`; `harness/experiments/r3/feedback.py`):
   - an edit that leaves a file unparseable is applied and warned about;
   - a failing test run shows its first real error;
   - a repeated identical call with an identical answer gets a note.

   It is off unless `--feedback` is given.
2. **Pass 2d, the reference graph** (`fc602f09`): PRISM records imports, `__all__`, type use, isinstance/except,
   decorators, values and attribute reads. Before B10 this changed no tool answer: the main graph was untouched.
3. **B10, the tools show the references** (`301db5a9`):
   - `prism_change_context` (section 4) and `prism_blast_radius` list a symbol's uses other than calls, labelled by
     kind, with files and lines;
   - **arms affected:** PRISM and INJECTED (INJECTED's injected change context included); BASELINE has no PRISM
     tools.

   Measured (`harness/experiments/graph_coverage/PROGRESS.md`): 27% → 61% of sampled uses shown to the agent.
4. **Grouped listing** (`58309494`):
   - when a symbol's dependents exceed their share of the answer, the nearest are listed in full and the rest
     grouped by file;
   - an anchor whose code exceeds its share is given as an outline.

   Shown: 61% → 63%. Arms affected: PRISM and INJECTED.
5. **Bug fix: PRISM's test-file rule** (`prism.scanner.entrypoint_gate.is_test_file`):
   - **`spec/` directories:** they counted as test code in every language. Now only for JS/TS/Ruby files.
   - **Modules named `test.py`/`tests.py`:** they counted as test code by name. Now only when their code is test
     code (a `test*` function, a `TestCase` subclass, a pytest/unittest import).
   - **What was hidden:** with tests left out (the harness), production code such as litestar's
     `litestar/openapi/spec` and werkzeug's `werkzeug/test.py` was hidden from the agent's tool answers.
   - **Arms affected:**
     - every arm's PRISM tools (PRISM, INJECTED);
     - wherever PRISM decides what is test code.

     It changes no task, test or metric.
6. **Variable-type tracking in the reference pass** (`6a20ee91`):
   - **What it adds:** uses through a typed variable (`self.client.send`, an annotated parameter, a module-level
     instance) are linked with call resolution's own resolver, clean resolutions only.
   - **Measured** (with a corrected benchmark, `harness/experiments/graph_coverage/PROGRESS.md`): shown to the
     agent 74.1% → 77.3% of sampled production uses.
   - **Arms affected:** PRISM and INJECTED.
7. **Phase D, PRISM search and read:**
   - **`prism_search`:** `grep` over the working files. Each hit is labelled with what it is (import, definition,
     call, type annotation, decorator, base class, isinstance, except, string, comment), the definition it is in, and
     its file's kind (test, docs, config, template). Labels come from the current text.
   - **`prism_read`:** `read_file`'s exact output, plus a footer with the file's kind and the definitions in the lines
     shown.
   - **Arms affected:** both tools are added to the PRISM and INJECTED arms' tool lists, which changes their prompts.
   - **A new arm, `PRISM_ONLY`:** PRISM's tools without `grep` or `read_file`. It is available
     (`runner.py`/`pilot_run.py`) and runs only under its own pre-registration.
   - **Known wording:** the shared tools' edit-error messages refer to "the line numbers read_file shows". In
     PRISM_ONLY those are `prism_read`'s, which are numbered the same way.

## Phase 2, 4 arms (pre-registered 2026-11-21, before any run of this design)

The user's decisions (2026-11-21): derived tasks; 20 tasks × 10 seeds × 4 arms = 800 runs; PRISM_ONLY as the fourth
arm; sharded by seed; a smoke test first.

**What is in force for this design:** every change in "Phase 2 changes to what the arms see" above (items 1–7).
- The C1–C3 harness feedback, for every arm (`--feedback`).
- PRISM's reference graph, with variable-type tracking and the test-file rule fix.
- The tools' labelled other uses and the grouped listing.
- `prism_search` and `prism_read` in every PRISM arm.
- Otherwise the Phase 1 harness as in the 3-arm re-baseline: native tool calls read by the harness (`--raw-tools`),
  hygiene and compaction (`--phase1`), the progress ledger, the done gate, turn cap 28, budget 300,000 tokens,
  devstral-small-2 (`devstral-small-2:24b-instruct-2512-q4_K_M`, Ollama 0.34.0).

**Arms:**

| Arm | Tools | Context |
|---|---|---|
| BASELINE | shared tools (`read_file`, `list_dir`, `grep`, `edit_file`, `run_tests`, `done`) + `related_code` | none |
| PRISM | shared tools + PRISM's 8 tools (`prism_search`, `prism_read` among them) | none |
| INJECTED | as PRISM | PRISM's change context for the target (derived and delete tasks) or `prism_ask` on the feature description, retrieved before the first turn (`r4/inject.py`) |
| PRISM_ONLY | as PRISM, without `grep` and `read_file` | none |

**Tasks** (`harness/experiments/r4/phase2/tasks.json`; `TASKS.md`; sha256 `62c83aea7f26…`, in the file):
- **15 derived:** 5 rename, 5 signature change (a parameter made keyword-only), 5 module move.
  - Each target is used from 3–10 other files (PRISM's graphs ∪ the graph-coverage benchmark's reading).
  - Each task was validated in its repository's environment and scored end to end (`derive_scoring_check.py`): the
    answer key is resolved and accepted by the done gate; the unchanged start is neither.
- **5 controls:** the 5 tasks of the re-baseline every arm solved most often (`r4s-delete-10`, `-08`, `-09`,
  `r4s-feature-02`, `r4s-delete-05`), unchanged.

**Seeds:** 42–51, one shard each (`SHARD_ID` 1–10 → seed 41 + `SHARD_ID`), 80 runs per shard, in
`reports/r4/phase2_seed<SEED>`.

**Primary metric:** each run's score in [0, 1], 1 exactly when the run is resolved.
- derived task: 0 if the static completeness check fails (`r4/derived_checks.py`), else (fail-to-pass passing /
  fail-to-pass) × (pass-to-pass passing / pass-to-pass);
- delete and feature (the controls): as in the re-baseline.

**Primary analysis** (`rebaseline_report`, design `phase2`, chosen by the task file):
- Per task, the mean score over its 10 seeds in each arm.
- Three paired comparisons over the 20 tasks, each against BASELINE: PRISM − BASELINE, INJECTED − BASELINE,
  PRISM_ONLY − BASELINE.
- The pre-registered test: the Wilcoxon signed-rank test, two-sided, zero differences dropped, at α 0.05,
  Holm-corrected over the three.
- Also reported: the mean difference with a 95% bootstrap interval (tasks resampled, 10,000 draws, fixed seed), the
  paired t-test, the tasks favouring each arm.

**Descriptive (no test):**
- INJECTED − PRISM and PRISM_ONLY − PRISM.
- The same comparisons on the 15 derived tasks alone and on the 5 controls alone (`subsets`).
- Per family.
- Solve rates and McNemar's exact test on task-seed pairs.
- Process: infrastructure deaths, parse errors, endings, tokens, PRISM output share, compaction, failed edits.
- Turn efficiency: `prism_search` and `prism_read` count as PRISM calls.
- Post-PRISM behaviour, for the three PRISM arms.
- The code review. Its checks against the developer's change do not apply to derived tasks: the answer key is
  mechanical, not a commit.

**Readings fixed now:**
- **What a significant effect means:** a positive PRISM_ONLY − BASELINE means PRISM's tools can stand in for `grep`
  and `read_file` on these tasks; a negative one, that they cannot (yet).
- **What the subsets mean:** a positive effect on the derived tasks with none on the controls is the hypothesis
  Phase 2 was built for. A negative effect on the controls means PRISM costs something on easy tasks.

**Health check, per shard** (as the re-baseline's):
- **The limits:** at most 2 infrastructure deaths of its 80 runs, and parse errors below 2% of its turns.
- **On failure:** the cell pushes, reports the shard as failed, and stops.

**Smoke test first** (`kaggle/r4_phase2_smoke_cell.py`):
- **What runs:** 4 tasks (`p2-rename-02`, `p2-signature-02`, `p2-move-05`, `r4s-delete-05`) × 4 arms × seed 42 =
  16 runs, in `reports/r4/phase2_smoke`.
- **What it checks:** that the 4th arm, the new tasks, the generated tests and the static check work on Kaggle.
- **Its results are not part of the 800 runs.**
- **It passes when:**
  - all 16 runs end and are scored;
  - no infrastructure death;
  - parse errors below 2% of turns;
  - every derived run's score records the static check;
  - INJECTED's retrieval returns no error;
  - each derived task's environment sets up.
- **Before any shard:** the results are reported back to the user.

**Fixed for the run:** the code commit and its `src`/`harness` trees are pinned in both cells (`r4/phase2_cell.py`).

**Smoke test, first attempt (2026-11-21): stopped by the raw-template pre-flight, before any run.**
- **What it found:**
  - the prompt token counts matched in all 4 cases, so the harness renders the template exactly as Ollama does;
  - in one case ("PRISM: task only") the two paths' replies diverged inside an argument (`"src/a.object"` against
    `"src/a.ts"`), with the same tool and identical prompts. At temperature 0.2 the two paths batch the same prompt
    differently, and a near-tie token flipped. It is a choice of the model, not a misreading by the harness. The
    case passed in the re-baseline; Phase 2's PRISM prompt lists two more tools.
- **Change** (`r4/raw_preflight.py`, before any run of this design):
  - the pre-flight samples greedily;
  - wherever `/api/chat` returns a call, the raw reply must be read as a call to the same tool whose argument values
    are all in the raw reply's own text (`call_read_ok`, which catches a parser fault);
  - equal argument values are recorded (`args_match`), not required;
  - the token-count check is unchanged.
- **The runs are unchanged** (temperature 0.2).

**Smoke test, second attempt (2026-11-21): the full cell ran instead.**
- **What ran:** shard 1 (seed 42, 80 runs, `reports/r4/phase2_seed42`), started instead of the smoke cell. Same code
  commit (`ecdf23e0`), tasks and settings: it is a shard of the pre-registered design, not a different experiment.
- **Its first runs stand in for the smoke test.** The smoke criteria are checked on them before any other shard
  starts. At 54 of 80 runs (read from its checkpoints, outcomes not analysed):
  - no infrastructure death;
  - parse errors 5 of 1,287 turns (0.4%);
  - INJECTED's retrieval: no error;
  - every derived run's score records the static check;
  - the pre-flight passed.
- **One observation, recorded before any analysis:** the control `r4s-delete-09` (litestar) reached the turn cap in
  all four arms, where the re-baseline solved it 28 times in 30. The turn logs show steady progress (edits to the
  tests that use the removed function), not a crash. It is examined after the shard, before shards 2–10.

**Shard 1 complete (2026-11-21), the smoke criteria met:**
- 80 of 80 runs ended and were scored, in 6.9 hours.
- Health check passed: 0 infrastructure deaths; parse errors 1.07% of turns.
- The pre-flight passed; INJECTED's retrieval had no error; every derived run records the static check; every
  derived task's environment set up.

**The `r4s-delete-09` observation was a misreading** (corrected before any analysis):
- In both the re-baseline and here, every run of it reaches the turn cap without calling done, and its final tree
  scores resolved (target absent, every scored test passing). The re-baseline's "28 of 30 solved" counts those trees.
- So nothing changed. The note above compared the run's ending ("stuck") with the re-baseline's solve count, which
  measures something else.

**Shards 2–10 may start.** Shard 1's own `report.json` is a progress view only; the pre-registered analysis runs on
all 10 shards merged.

**Phase 2 analysed (2026-11-22): `PHASE2_RESULTS.md`.**
- **Pre-registered primary result:** no arm differs from BASELINE (Holm p = 1.0 for all three).
- **A task-construction error found after the analysis:** `p2-rename-04`'s answer key also renamed unrelated `find`
  calls, so the task scores 0 in every arm. It is a tie, and leaving it out changes no primary p-value.
  `PHASE2_RESULTS.md` reports it; the pre-registered analysis is not altered.

## Phase 3, hidden dependencies, two stages (pre-registered 2026-11-22, before any run of this design)

The user's decisions (2026-11-22): a proof of concept of 45 runs whose only output is a go/no-go verdict, then a
confirmatory stage of 225 runs; 3 arms (INJECTED dropped); 2-3 easy controls, `r4s-delete-05` among them; real code
only, at most 12 places to fix per task, answer keys from PRISM's resolved uses rather than token matching. This
section, the go/no-go rule above all, is fixed before any Phase 3 run, POC included.

**Why Phase 3:** in Phase 2, every place a derived task had to change contained the target's unique name, so `grep`
found all of them (recall 100%), and no arm differed from BASELINE. Phase 3's tasks rename a method whose name other
objects share, so that grep cannot tell the places from the look-alikes.

**What is in force:** everything in force for "Phase 2, 4 arms", plus one tool change made since (commit `c208936c`,
the delete-05 fix): `prism_read_code` and `prism_change_context` show a definition's enclosing `if`/`else`, `try`,
`with`, loop or `match` block (up to 40 lines), and say which branch it is in and whether it is that branch's only
statement. Phase 2's runs of `r4s-delete-05` deleted the two lines `prism_read_code` showed and left an empty `else:`.
Turn cap 28, budget 300,000 tokens, devstral-small-2, as in Phase 2.

**Arms:** BASELINE, PRISM, PRISM_ONLY, exactly as in Phase 2.

**Tasks: hidden-dependency renames** (`r4/hidden_scout.py`, `r4/hidden_tasks.py`; family `rename_hidden`):
- **The target:** a production method whose simple name other code also uses (other classes' methods, attributes,
  keywords), in the repositories and at the revisions of Phase 2.
- **The places:** the calls PRISM resolves to it, recorded site by site while PRISM builds its graph, plus the
  non-call uses in PRISM's reference graph. A candidate is dropped when PRISM's reading is not unambiguous:
  - a guessed (tentative) call into it, an override in either direction, or an edge no recorded place explains;
  - a reference-graph line with more or fewer uses of the name than the edge counts;
  - the name in any string literal (a `getattr` PRISM does not read).
  2-12 places outside the definition, in 2+ files besides its own, at least one in production code.
- **The answer key** renames the definition and each place at its line and column, and nothing else.
- **Validated in the repository's environment, as Phase 2's derived tasks were:**
  - the scored tests pass at the start, 3 runs;
  - the answer key passes them, a generated hidden test and the static check, 3 runs, nothing flaky;
  - the start fails the check and at least one test;
  - **new:** renaming the definition alone fails at least one scored test, so the places are live code;
  - end to end through the runner's scorer and the done gate (`derive_scoring_check.py`).
- **Methods of classes with a base from outside the repository** are dropped (a rename may stop overriding the
  library's method), as in Phase 2, except for `ABC`, `Generic` and `Protocol`, which define no such method (added
  2026-11-22 during mining, before any run).
- **The scored tests:** up to 4 test files: those with a place, then those naming the method's class, then those
  importing a changed module. A file is used only if every test in it passes at the start; one failing for reasons of
  its own (the network, in the mining sandbox) is skipped rather than rejecting the candidate (added 2026-11-22
  during mining, before any run).
- **A known bias, stated now:** a candidate whose answer key fails the tests (PRISM missed a place the tests
  exercise) is rejected. The task set therefore holds only targets PRISM resolves completely enough for the tests.
  The rejections are counted and reported as a measurement of PRISM's recall, never hidden.
- **The static check** (`derived_checks.py`, kind `rename_sites`): in every file, every scope (the enclosing
  definitions) and every receiver (`self.conn` in `self.conn.close`), the uses of the old name must be exactly as
  many as in the answer key. More is a place still to rename; fewer is a look-alike renamed or removed. The done gate
  gives counts only, never where.
- **The prompt** names the method, its file and line and the new name. It says that other functions, methods and
  attributes with the same name belong to other objects and must stay unchanged.
- **Recorded per task** (`probes`): what the definition-only rename and the grep-and-replace rename (every token of the
  name in every file that has it) do to the scored tests and to the static check.

**Controls:** `r4s-delete-05` (the check on the fix above), `r4s-delete-08` and `r4s-delete-10`. Every arm solved the
last two in all 10 of Phase 2's seeds. All three are unchanged.

**Task selection, fixed now:** the validated hidden tasks are ranked by grep's precision (files with a place / files
`git grep -w` finds the name in), lowest first; ties go to the most look-alikes, then the repository, then the name.
- **POC (5 tasks):** the top 4, at most one per repository, plus `r4s-delete-05`.
- **Confirmatory (15 tasks):** the POC's 4, then the next 8 in the same ranking with at most 2 per repository (3 if
  fewer than 12 qualify), plus the 3 controls.

**Seeds:**
- POC: 42, 43, 44 (5 tasks × 3 arms × 3 seeds = 45 runs), one shard per seed, in `reports/r4/phase3_poc_seed<SEED>`.
- Confirmatory: 101-105 (15 × 3 × 5 = 225 runs), one shard per seed, in `reports/r4/phase3_seed<SEED>`.
- The POC's runs never enter the confirmatory analysis.

**Primary metric:** each run's score in [0, 1], as in Phase 2: a hidden task scores 0 if the static check fails,
else (fail-to-pass passing / fail-to-pass) × (pass-to-pass passing / pass-to-pass). A run is solved when it is resolved.

**POC go/no-go rule** (`rebaseline_report.go_no_go`; task file `"stage": "poc"`; constants `GO_MIN_EXTRA_SOLVES = 3`,
`GO_MAX_TASKS_LOST = 1`, `GO_MAX_DEAD = 2`). On the 4 hidden tasks, 12 runs per arm:
- **GO** when both hold:
  1. at most 2 of the 45 runs are missing or died on infrastructure;
  2. PRISM or PRISM_ONLY solves at least 3 more of its 12 hidden runs than BASELINE solves of its 12, and BASELINE's
     mean score is higher than that arm's on at most 1 of the 4 hidden tasks.
- **NO-GO** otherwise: the confirmatory stage is not run as registered here. The POC is reported, and any redesign
  is a new amendment.
- **Not a test, and nothing else is read:** no p-value is computed for the decision. `r4s-delete-05`'s result is
  reported (did the fix work?) but does not enter the verdict. Neither does the verdict rest on any other number.

**Confirmatory analysis** (`rebaseline_report`, design `phase3`):
- **The data:** per task, the mean score over its 5 seeds in each arm.
- **Primary, on the 12 hidden tasks:** PRISM − BASELINE and PRISM_ONLY − BASELINE, the Wilcoxon signed-rank test,
  two-sided, zero differences dropped, α 0.05, Holm-corrected over the two.
- **Also reported:** the mean difference with a 95% bootstrap interval, the paired t-test, the tasks favouring each
  arm, and McNemar's exact test on task-seed solves.
- **Descriptive:**
  - PRISM_ONLY − PRISM;
  - the same comparisons on the 3 controls (`subsets`);
  - process, turn efficiency and post-PRISM behaviour, as in Phase 2;
  - per task, whether a failed run missed places or renamed look-alikes (the check's two counts).

**Readings fixed now:**
- **A significant positive PRISM − BASELINE on the hidden tasks:** PRISM's resolved uses help where grep's matches
  mislead.
- **Neither arm significant:** on these tasks devstral-small-2 does as well with grep and reading. The task-set bias
  above makes that the stronger negative result.
- **A negative effect on the controls:** PRISM costs something on easy tasks.

**Health check, per shard:** at most 2 infrastructure deaths of the shard's runs, and parse errors below 2% of its
turns. If a shard fails, the cell pushes, reports it as failed, and stops.

**Fixed for the runs:** the code commit and its `src`/`harness` trees, and the sha256 of the task list, pinned in the
cells.

### Phase 3 amendment 1: the LSP-enabled baseline (2026-11-22, before any Phase 3 run)

**The user's decision:** "Baseline should be like Copilot/Claude, using LSP, not just grep." PRISM is compared against
an agent with a language server's reference search, not against grep alone.

**The arm:** BASELINE_LSP replaces BASELINE in both Phase 3 stages. It is BASELINE's tools (the shared tools and
`related_code`) plus `find_references`:
- the language server's Find All References (`r3/lsp_tools.py`), backed by jedi 0.19.2 (the engine of
  jedi-language-server and multilspy's Python default), pinned in the cell;
- it resolves a dotted name or a `path:line[:column]`, and returns every place in the project whose name infers to
  that definition, as `path:line:column: <line>`, up to 200 lines;
- it reads the working tree as it is now, edits included, as a language server reads the editor's buffers;
- its output is not summarised and not padded: it is what the server returns, rendered as text.

The arm name `BASELINE` keeps its Phase 1/2 meaning. PRISM and PRISM_ONLY are unchanged and do not get
`find_references`. The comparisons become PRISM − BASELINE_LSP and PRISM_ONLY − BASELINE_LSP. The go/no-go rule
compares against BASELINE_LSP.

**A second reader in mining:** a hidden task is kept only if jedi's references to the definition are exactly PRISM's
places, by file and line (`hidden_tasks.jedi_agreement`).

**Measured before any run, on the 23 validated candidates:**
- **jedi agreed with PRISM on 22 of 23.**
- **On the 23rd (scrapy `ResponseTypes.from_args`), jedi found a call PRISM missed:**
  `scrapy/utils/_download_handlers.py:105`, `responsetypes.responsetypes.from_args(...)`. That answer key was
  incomplete, and the scored tests did not exercise the missed call. The task is dropped.
- **`find_references`' answers:** 378-1,836 characters (mean 855) for 3-11 references, 0.1-3.9 s.
- **One task (`ContentSecurityPolicy.to_header`), the first call's output:**

  | Arm | First call | Tokens |
  |---|---|---|
  | BASELINE_LSP | `find_references` | 166 |
  | PRISM | `prism_change_context` | 1,706 |
  | PRISM_ONLY | `prism_search` | 3,410 |

**What this means for the design (recorded now, before any data):** on these tasks the LSP baseline sees exactly the
places the answer key holds, at a tenth of the tokens of PRISM's change context. A correctness gap like Phase 2's
`p2-signature-02` is not expected, and the token premise (an LSP floods the context) does not hold at 3-12
references. Whether the go/no-go rule or the primary metric changes is the user's decision. Until the user amends
it, the rule above stands unchanged.

### Phase 3 amendment 2: an IDE agent's baseline, PRISM's own references (2026-11-22, before any Phase 3 run)

**The user's decisions:** the baseline should have what Claude Code, Cursor and Copilot have (semantic search, AST
search, a shell, a language server's references). The PRISM arms get PRISM's own equivalents, never the baseline's
tools: in Phase 1 the agent preferred the standard tools whenever both were offered, and bypassed PRISM.

**Phase 3's arms** (`r3/loop.py` `PHASE3_ARMS`; these replace amendment 1's):

| Arm | Tools |
|---|---|
| BASELINE_LSP | the shared tools (`read_file`, `list_dir`, `grep`, `edit_file`, `run_tests`, `done`), plus `find_references` (jedi 0.19.2), `semantic_search` (BM25 over code chunks), `ast_search` (ast-grep 0.39.6) and `run_shell` (read-only) |
| PRISM_LSP | the shared tools and PRISM's tools, `prism_find_references` among them; no language server, semantic search, ast-grep or shell |
| PRISM_ONLY | PRISM's tools with `prism_find_references`; without `grep` and `read_file` (as in Phase 2) |

- `related_code` (BM25 over functions) is dropped from BASELINE_LSP: `semantic_search` covers it.
- Phase 2's arms (BASELINE, PRISM, INJECTED, PRISM_ONLY as run) are unchanged at their pinned commit.

**`prism_find_references`** (`r3/tools.py`):
- **The places:** every place PRISM's graph resolves to the definition:
  - calls and instantiations at each call's own line and column. The builder now records every call's position on
    its graph edge (`sites`, `prism.graph.concrete_builder._note_call_site`; index schema 10). Before this, an edge
    stood for all of a caller's calls to a callee;
  - the reference graph's labelled uses (import, `__all__`, type annotation, subclass, isinstance, decorator,
    value, ...);
  - overrides in both directions.
- **Each place:** labelled with its kind and the definition it is in, grouped by file, production before tests.
- **Possible references, listed apart for the agent to check:** calls PRISM matched only by name (receiver type
  unknown, newly marked `via="name_match"` on the edge) and guessed calls (`TENTATIVE_CALL`). A language server
  leaves these out silently.
- **The footer:** how many other uses of the same name belong to other objects.
- **On the edited tree:** it reads the edited tree as PRISM's other tools do, through the WorkingIndex refresh.

**The baseline's new tools** (`r3/baseline_tools.py`, the working tree as it is now):
- **`semantic_search`:** BM25 over Python functions, methods, classes and module code, and 40-line windows of
  other text files, with split identifiers; the top 10 chunks. An embedding model was ruled out: it would be
  downloaded and run on CPU every run, beside the GPU model.
- **`ast_search`:** ast-grep patterns over Python files; up to 100 matches.
- **`run_shell`:** an allow-list of read-only commands joined by `|`, `&&`, `;`. Redirection, substitution,
  background jobs, writing or program-running options (`find -exec/-delete`, `git -c`, `rg --pre`, `sort -o`,
  `awk system`) and any command not on the list are refused. 20 s per call, 200 lines.

**Dry run** (`ContentSecurityPolicy.to_header`, the answer key replayed through the real runner): resolved in all
three arms. The first calls' output tokens:
- `find_references` 166, `semantic_search` 1,290, `ast_search` 1,554, `run_shell` 37;
- `prism_find_references` 287, `prism_change_context` 1,706, `prism_search` 3,410.

### Phase 3 amendment 3: large fan-out tasks, the run's size, the pre-run audit (2026-11-22, before any Phase 3 run)

**The user's decision:** tasks with 15-30 references across several files, where a reference search's size and
quality matter. This replaces the 2-12 place hidden-dependency tasks. Those were mined, but jedi found all their
places too, so they could not tell an LSP agent from PRISM.

**The tasks** (`hidden_scout.py --places 15-30 --min-files 3 --kinds method,function,class`, then `hidden_tasks.py`):
- **The target:** a production method, function or class with 15-30 places in 3+ files besides its own.
- **The places:** calls and instantiations at each call site, imports (exact columns), `__all__` strings, subclass
  bases, and the reference graph's other uses.
- **Dropped when:** a call was guessed or matched by name only, an edge is not accounted for, or a string names it
  that PRISM does not resolve.
- **Every Phase 3 validation check applies, plus:**
  - jedi's references must equal PRISM's places (`__all__` strings aside);
  - renaming the definition alone must fail a scored test;
  - the end-to-end scoring check.
- **Per repository:** at most 3 tasks, at most 15 tried.

**Mining, measured** (65 candidates tried in 10 repositories; typer and multidict gave none):

| Outcome | Candidates |
|---|---|
| Valid tasks | 21 |
| PRISM's places and jedi's references differ | 31 |
| No test file using it passes at the start | 10 |
| The answer key fails the tests | 3 |

- **Of the 31 disagreements:**
  - PRISM found places jedi did not, 23;
  - jedi found places PRISM did not, 7;
  - both, 1.
- **Measured against the other reader** (a disagreement means one reader missed a place, not which one was right):
  PRISM missed places on 8 of 65 targets (12%), jedi on 24 of 65 (37%).
- **The end-to-end check dropped 1 of the 21:** werkzeug `send_file`, whose tests put absolute paths in their IDs,
  so they cannot be matched in another working copy.

**The run's size:**
- turn cap 60 (was 28): up to 30 places, each an `edit_file`;
- token budget 1,000,000 prompt tokens (`R3_BUDGET_TOKENS`, set in the Phase 3 cell; default unchanged).

**Fixed before any run** (found by the mining and by the user's harness audit):
- **PRISM:**
  - every call's position is kept on its edge (`sites`);
  - a call matched by name only is marked `via="name_match"`;
  - reference edges keep up to 64 lines (was 5);
  - an import or `__all__` entry spanning several lines keeps the name's own line (was the statement's first line:
    632 references in instructor alone were mis-cited);
  - index schema 12.
- **The static check:** it ignores the task's generated hidden test (`derived.ignore`), so its string of the old
  name counts in neither the done gate's tree nor the scorer's. Before this, the answer key failed one or the other.
  String uses of the name (`__all__`) are counted.
- **Compaction** summarises BASELINE_LSP's IDE tools like PRISM's (first 12 lines when old). Before, only the
  baseline's outputs would have been re-sent in full.
- **The pre-flight** renders the cell's own three arms with their exact tool lists (it rendered PRISM and BASELINE).
- **The report** counts every tool's calls and output tokens, an `ide` turn kind, and the reference tools' and all
  index-side tools' output tokens per arm.
- **Tests:**
  - goldens for `prism_find_references`, `prism_search`, `prism_read` and `prism_read_code`;
  - the test-file rule through the tools;
  - C1-C3 log fields in every arm;
  - the new tools in the report and in compaction.

### Phase 3 pre-run audit: the 17 failing tests (2026-11-22, before any Phase 3 run)

**Method:** the full suite had 17 failures, and all 17 also fail at `f12a681a`, the code of every Phase 2 run (run
with that commit's own `src`). So none came from the Phase 3 changes. Each was traced to its cause; the user chose
to fix those that bear on the run and to mark the rest with their cause, never silently.

| Tests | Cause | Handling |
|---|---|---|
| 6 packer tests (`budget_exceeded` ×2, `pipeline_preservation`, `progressive_seed_degradation`, `redundancy_elimination`, `runtime_tracer`) | budgets calibrated with PRISM's over-counting fallback tokenizer; with tiktoken's exact counts the same budgets admit more | pinned to the fallback (`tests/conftest.py` `fallback_tokenizer`): they pass |
| `benchmark` compression @4000 | real: 38% compression, under the 45% target | strict xfail, tracked defect |
| `benchmark` budget @2000 | real: a 2000-token pack renders 2029 tokens (the 0.92 safety margin is calibrated with the fallback) | strict xfail, tracked defect. Every tool output is cut at 4000 tokens, so no run sees it |
| `query_to_evidence` ×3, `nlq_p1` ×2 | stale snapshots of the October evaluations: the reference graph (Phase B) and `8d0b7756` (bounded container-stub trials, verified by bisection from a passing commit) changed what is requested and stubbed | strict xfail until those evaluations are re-run |
| `two_pass_root_imports` ×4 | the express corpus here was never `npm install`ed (`node_modules/etag` missing) | skipped when it is missing |

None of these changes PRISM's behaviour in a run: the packer, the NLQ planner and the context package are exactly
the Phase 2 code.

**Also fixed before the run:**
- **The go/no-go verdict:** each POC shard runs one seed and reports alone. A report without all the stage's seeds
  (`seeds` in the task file: 42-44) says INCOMPLETE, not NO-GO. The verdict is the merged analysis's.
- **The dry run of the 4 POC tasks:** the answer key replayed through the runner resolves in all 3 arms (18-26 turns,
  under the 60-turn cap), and the unchanged start is rejected by the done gate (`stuck_done`) for each task.

### Phase 3 POC: shard 2's failed health check (decided 2026-11-23, after all 45 runs, before any outcome was read)

- **What happened:** all 45 POC runs finished and none died on infrastructure. Shard 2 (seed 43) failed its health
  check with parse errors on 5.7% of its turns (40 of 698), above the 2% limit. 38 of the 40 come from one run,
  `p3-hidden-04 × PRISM_LSP × 43`: after an `edit_file` call missing an argument, the model's replies stopped being
  readable tool calls. Shards 1 and 3 passed (0.1% and 1.6%).
- **The pre-registration** says a failed shard is reported and the cell stops; it does not say how the shard counts
  in the verdict.
- **The user's decision, before any outcome was read:** keep all 45 runs as they are. The broken run counts as
  whatever it scored. No run is repeated or dropped. The verdict is computed by `rebaseline_report.go_no_go` on all
  three shards merged, and shard 2's health-check failure is reported beside it.

## Phase 3, POC 2: harness guards for every arm and PRISM's gateway (pre-registered 2026-11-23, before any run of this design)

**The user's decisions (2026-11-23, after POC 1's NO-GO and its failure investigation, `PHASE3_POC_RESULTS.md`):**
"Go with option 1, both layers on fresh tasks". Layer 1 is a set of harness guards that every arm gets. Layer 2 is a
gateway that is part of PRISM, not of the harness: on each turn it checks the call the agent is about to make, says
which tool to use, and supplies the graph's knowledge. Its effect is measured on its own: "Gateway intervention
effectiveness. Record: How many times the gateway intervened. How many incorrect tool calls it prevented. How many
incorrect edits it prevented. How many times its guidance was ignored. Whether each intervention contributed to
successful task completion. This will help distinguish actual PRISM improvements from improvements caused by
additional guidance."

**What this changes in the framing:** PRISM_LSP stays what Phase 3 tested, a suite of tools the agent must choose to
call (pull). PRISM_GW adds the gateway, which volunteers PRISM's graph on every turn and can refuse a call (push).
PRISM_GW − PRISM_LSP is the gateway's own effect; PRISM_LSP − BASELINE_LSP is the tools' effect.

**Layer 1: the guards** (`--guards`, every arm alike, commit `2f26d119`; each answers one of POC 1's failures):
- **Loop breaker** (the litestar run that read `link.py:1-10` 29 times):
  - the third identical call (same tool, same arguments) that would get the identical answer again is not answered;
  - the agent gets "not answered again: you made this exact call at turns …", logged as `loop_refused`;
  - a different answer in between starts the count again.
- **Reference lists kept whole** (the fastmcp runs: compaction cut PRISM's 30-line list to 12, and line 305 was output
  line 13): compaction never summarises `find_references` or `prism_find_references` outputs. The window rule still
  applies to them.
- **`edit_file(occurrence=k)`** (the pydantic runs, whose edits of repeated code were refused again and again): when
  `old` occurs several times, `occurrence` picks the k-th in file order. Overlapping occurrences are refused.
  - The refusal of an ambiguous edit says so, as it already listed the occurrences' lines.
  - The only prompt change: `edit_file`'s line in the tool list gains the `occurrence` argument, in every arm.

**Layer 2: the gateway** (`src/prism/gateway/gateway.py`; arm PRISM_GW only). It sees every call before it runs and
every answer after. It knows the task's target from the prompt (`infer_target`) and, from PRISM's graph on the start
tree, every place that uses it (exactly `prism_find_references`' places). It also knows every other line where the
name is a code token (look-alikes). Tracked lines follow edits (a `difflib` line map per applied edit).

A place is **pending** while its line still holds more uses of the name than its look-alike uses. A look-alike is
**changed** when its line holds fewer name tokens than at the start, or was deleted.

| intervention | when | what the agent is told | blocks |
|---|---|---|---|
| `suggest_tool` | after the first call, and after a search for the name before `prism_find_references` was asked (at most 2) | how many places and look-alikes; that `prism_find_references` lists each | no |
| `search_augment` | a search whose hits include tracked lines | which hits are the target's places, which belong to other objects (listed) | no |
| `wrong_target` | a PRISM query about another object of the same name | that it is not the task's target | no |
| `worklist` | after every applied edit to a Python file | the places still pending (up to 12 listed), look-alikes changed | no |
| `stall` | 5 calls without an applied edit while places are pending, or a loop refusal | the next 5 pending places | no |
| `block_lookalike` | an edit that would change a look-alike | not applied; the lines and why | yes |
| `block_syntax` | an edit that would leave a Python file that parsed unparseable (an emptied branch) | not applied; why | yes |
| `block_done` | `done` while places are pending or look-alikes changed | not accepted; what is left | yes |

- **Overrides:** a block is overridden by sending the same call again with `"confirm": true`. The harness removes
  `confirm` before the tool runs.
- **Prompt:** PRISM_GW's system prompt and tool schemas are exactly PRISM_LSP's (tested). The gateway speaks only
  inside answers, each message starting "PRISM gateway:".
- **Which tasks:** only a rename says that every use must change. On any other task (the control, a deletion, whose
  real fix leaves uses that its tests drop) the gateway makes only the syntax check.
  - Found while validating on `r4s-delete-09`'s real commit: without this rule, the gateway would have refused `done`
    on the correct fix.

**The measurement, per intervention** (`gateway.finish()` in every PRISM_GW run's summary; aggregated by
`rebaseline_report.gateway_effectiveness`; `WINDOW = 3` calls):
- **Intervened:** every intervention, by type, counted once (a block repeated for the same call counts as one).
- **Incorrect tool calls prevented:** `block_done` not overridden.
- **Incorrect edits prevented:** `block_lookalike` and `block_syntax` not overridden. A block counts as prevented when
  no override follows within `WINDOW` calls, or before the run ends.
- **Guidance ignored:**
  - blocks overridden;
  - `suggest_tool` / `wrong_target` not followed by `prism_find_references` on the target within `WINDOW` calls;
  - `worklist` / `stall` not followed within `WINDOW` calls by an applied edit that lowers the pending count;
  - `search_augment` whose listed look-alikes were later changed.
- **Contributed to success:** an intervention prevented or followed, whose named places are correct in the final tree
  (`places_ok`, or it named none), in a run that was solved.
- **Also reported:**
  - the solve rate of PRISM_GW runs that acted on at least one intervention, against those that acted on none;
  - per task, the interventions and contributions;
  - the gateway's message characters per run.

  These are descriptive, not causal.
- **For every arm:** loop refusals per run (`process.loop_refused_per_run`).

**Validated before any run:**
- the full suite;
- 17 gateway tests, among them the agent loop end to end with blocks and overrides;
- 14 guard tests and 2 report tests;
- the existing goldens: `prism_find_references`' output is byte-identical after `reference_places` was extracted for
  the gateway;
- a dry run of the gateway on all 20 Phase 3 candidates' answer keys (`phase2_dryrun --arms PRISM_GW --guards`): each
  must end resolved, with nothing pending, no look-alike changed and no block;
- `r4s-delete-09`'s real commit.

**Arms** (`loop.POC2_ARMS`), every one with `--guards`:
- BASELINE_LSP, PRISM_LSP: as in POC 1;
- PRISM_GW: PRISM_LSP plus the gateway.

PRISM_ONLY is dropped.

**Tasks: fresh** (`phase3_poc2_tasks.py` → `phase3/poc2.json`):
- **The hidden tasks:** the candidates no Phase 3 run has seen, i.e. in neither `poc.json` nor `tasks.json` (8 of the
  20). They are ranked by Phase 3's rule (`rank_key`): the top 4, at most one per repository:
  - `p3-hidden-06` (fastmcp, `get_access_token`);
  - `p3-hidden-13` (aiohttp, `WebSocketResponse.send_bytes`, 23 look-alikes);
  - `p3-hidden-15` (litestar, `SessionMiddleware`);
  - `p3-hidden-16` (pydantic-ai, `ToolReturn`).
- **The control:** `r4s-delete-09` (litestar, remove `Dependency`), a Python control that Phase 3 neither ran nor
  studied. The confirmatory set's tasks and controls stay unseen.
- **One correction:** each prompt's "You have 28 turns in total" now says 60.
  - **A defect found after POC 1:** Phase 3's task files kept Phase 2's sentence after amendment 3 raised the cap to
    60. POC 1's agents were told 28 in the task, while the progress ledger said "turn N of 60" on every turn.
  - `tasks.json` (confirmatory) has the same sentence and needs the same correction before any use.

**Run settings:** seeds 201, 202, 203: 5 tasks × 3 arms × 3 seeds = 45 runs, one shard per seed, in
`reports/r4/phase3_poc2_seed<SEED>`. Otherwise as POC 1: devstral-small-2, `--raw-tools --phase1 --ledger --feedback`,
turn cap 60, budget 1,000,000, the done gate, and the same health check.

**Go/no-go** (`rebaseline_report.go_no_go`, design `poc2`, `go_arms` PRISM_LSP and PRISM_GW; the constants
unchanged):
- **GO** when at most 2 runs are missing or dead, and PRISM_LSP or PRISM_GW solves at least 3 more of its 12 hidden
  runs than BASELINE_LSP, with BASELINE_LSP's mean score higher on at most 1 of the 4 hidden tasks.
- **NO-GO** otherwise.
- **What GO means:** a confirmatory stage with these arms, proposed as its own amendment. The registered confirmatory
  stage has other arms.
- **Not in the verdict, reported beside it:**
  - PRISM_GW − PRISM_LSP in solved runs (the gateway's own effect);
  - the gateway-effectiveness record above;
  - the control.

**Readings fixed now:**
- **PRISM_GW > PRISM_LSP, with interventions that contributed:** the graph's knowledge helps when delivered, and the
  pull design left it unused.
- **PRISM_GW > PRISM_LSP, with contributions only from `block_syntax` or `stall`:** the gain is guidance that needs no
  graph, which a non-PRISM gateway could give the baseline.
- **PRISM_LSP > BASELINE_LSP with the guards:** POC 1's tie came from the harness failures the guards remove.
- **No difference:** neither the tools nor the gateway help devstral-small-2 on these tasks.

**A limit, stated now:** the gateway's places come from the same PRISM data the answer keys were built from. Its
`block_done` and `worklist` tell the agent where the remaining places are, which the done gate never does.
PRISM_GW − BASELINE_LSP therefore measures "PRISM's graph, delivered", not "the tools, chosen".

The cleaner control for "guidance alone" would be the same gateway running on the language server's references for
BASELINE_LSP. It is not in this POC.

**Fixed for the runs:** the code commit, its `src`/`harness` trees and `poc2.json`'s sha256, pinned in
`kaggle/r4_phase3_poc2_cell.py`.

### POC 2 amendment 1: PRISM's historical references for the deletion control (decided 2026-11-23, before any POC 2 run)

**The user's decisions (2026-11-23):**
- **Tasks:** "Option A — Keep POC 2 as configured. Enable historical dependency recovery for delete-09 only. Report the
  results descriptively, without claiming correctness improvements or using this task as evidence of general
  deletion-recovery effectiveness."
- **Scope:** "Deletion tasks only — Do not change rename-task behaviour."
- **Delivery:** "Pull only — Implement historical fallback through `prism_find_references`. Do not introduce automatic
  push notifications."

**The gap:** the PRISM arms' index is rebuilt from the current tree before every PRISM call (`WorkingIndex._build`).
Once the agent deletes a definition, PRISM's graph no longer has it, and `prism_find_references` answers "PRISM
resolves nothing" about the deleted name.

**The capability** (`src/prism/history.py`, `HistoricalGraph`):
- **The snapshot:** at the start of a run, after the start index is built, the PRISM arms keep:
  - that index (the builder object, which later rebuilds replace and never change);
  - the text of every indexed file at the start.

  A fingerprint (sha256 over the graph's nodes and edges and the files' hashes) is taken at capture and checked at
  every read. A changed snapshot is an error, never an answer.
- **The fallback:** `prism_find_references(symbol)` first asks the current graph, exactly as before. Only when the
  symbol does not resolve there, and does resolve in the snapshot, it answers from the snapshot. The answer is
  labelled as a historical answer, and each place's current state is given separately:
  - **no longer present:** the place's line (followed through the edits by a line diff of the start text against the
    current file) is gone or no longer holds the name;
  - **still references the name (not verified):** the name is still on that line; this does not say it is broken;
  - **confirmed broken:** the name is still there and the current code shows it cannot work: an import of the name
    from the module that defined it while that module no longer defines it, or an undefined name in its file
    (pyflakes), or a file that no longer parses (`ast`).

  Look-alikes (other objects' uses of the name) are counted, never listed, as in the current answer. Current
  references are what the tool's ordinary answer lists; that answer is unchanged.
- **Scope:** built only for PRISM_LSP and PRISM_GW, only on deletion tasks (`family == "delete"`). In POC 2 that is
  `r4s-delete-09` alone. On rename tasks nothing changes: no snapshot is built, and the tool answers exactly as
  pre-registered.
- **Pull only:** nothing is added to any answer unless the agent calls `prism_find_references`. No tool, prompt or
  schema changes. The tool's description is unchanged.
- **The gateway is unchanged.** It never reads the snapshot. On deletion tasks it still makes only the syntax check.
- **BASELINE_LSP never gets the snapshot or anything derived from it.** It discovers and repairs dependencies with
  its own tools, as pre-registered.
- **No answer-key information:** the snapshot is the start-state index every PRISM arm already builds. No task field
  (answer key, hidden patch, hidden tests, places, gold files, scoring data) is read.

**Coverage, checked before implementation** (`r4s-delete-09`'s start tree; `Dependency` in `litestar/params.py`):
- **PRISM:** 21 places, namely the definition, the `__all__` string, and 19 uses in 5 test files.
- **jedi:** 20 references, all among PRISM's 21. PRISM's extra one is the `__all__` string.
- **Neither:** 15 more lines with the word, which are the look-alike `litestar.di.Dependency` (a class), docstrings,
  warning strings, and one test's `match=` text.
- **Production code:** apart from `__all__`, no production code uses the target.

**Recorded per run** (turn log `history`, run summary `history`):
- the snapshot's capture time, size, and fingerprint time;
- per historical read: its time, the places returned and their statuses;
- at the end of the run, each historical place's status;
- the run's outcome, from the scorer as before.

**How it is reported, and what is not claimed:**
- **Descriptive only:** the 6 runs (1 task × 3 seeds × 2 PRISM arms). It is not evidence of deletion-recovery
  effectiveness, and no correctness improvement is claimed. Three reasons:
  - `r4s-delete-09` is a control outside the go/no-go;
  - every arm solved it in 10 of 10 Phase 2 runs;
  - the scorer restores and replaces the 5 test files that hold 19 of its 21 places (`runner.score`, the hidden
    patch), so the agent's repairs there never reach the score.
- **What is reported:** how often the fallback was used, what it returned, and the places' end states.
- **Nothing else changes:** the go/no-go, the task list and its sha256, the seeds, the turn cap, the budget, the
  arms' prompts, and the evaluation.

**Correction (the user, 2026-11-23, before any POC 2 run):** "BASELINE_LSP must not construct or retain the
historical dependency snapshot, even for end-state measurement."
- **The snapshot:** constructed only in PRISM_LSP and PRISM_GW runs (`runner.HISTORY_ARMS`), on deletion tasks. It is
  released when the agent's run ends. BASELINE_LSP's run never constructs or holds one.
- **The end-state measurement** ("at the end of the run, each historical place's status" above) is a separate process
  after the run (`r4/history_eval.py`), the same for all three arms:
  - its inputs are only two git trees: the run's start state, and the agent's tree when the run ended (captured before
    the review and the scorer change it);
  - it builds PRISM's start index in its own process, finds the target (`must_be_absent`, read only there) and its
    start-state places, and gives each place's state in the final tree;
  - its record (`history_eval` in the run's score file) is written after the run, and no agent ever sees it.
- **The PRISM arms' in-run record** (`history`) keeps only the snapshot's costs, its fingerprint check, and the
  targets the agent asked about.

## Phase 3b: the whitespace root cause, arms A, C, E and BASELINE_LSP (pre-registered 2026-11-26, before any run of this design)

**Status:**
- Copied from `phase3b/AMENDMENT_DRAFT.md` (as committed in `f5b379ec`) on the user's approval (2026-11-26). Only this
  heading and status block are new, and the draft's section headings are one level lower; the text is unchanged.
- The design is built and verified (`phase3b/IMPLEMENTATION.md`; full suite 3562 passed, 0 failed).
- The user approved the amendment and the pinned cell. **The 80 runs await the user's separate approval to launch.**

**Basis, as the user decided (2026-11-26):**
- option 1: arms A, C, E and BASELINE_LSP;
- the approved 80 runs, with 15 seeds per arm on the primary task;
- p2-rename-04 excluded;
- the recovery task's turn sentence corrected;
- the deletion-only historical answers left unchanged;
- the edit fix offline only;
- arm C's mechanics as below;
- a trigger per target place.

### 1. Question

Does showing PRISM's source lines with their own indentation (E) reduce failed, unrecovered edits on the task where
POC 2's PRISM runs got stuck (p3-hidden-15)? And, descriptively, how does an exact replacement after a refused edit
(C) compare?

### 2. Arms

All arms run on one code commit, the devstral-small-2 24B model, and POC 2's flags
(`--ledger --phase1 --raw-tools --feedback --guards`), turn cap 60, budget 1M.

| Arm | Configuration | What differs from A |
|---|---|---|
| **A** | PRISM_GW, exactly as in POC 2 | nothing: its tools, gateway decisions, messages and flags are POC 2's |
| **C** | PRISM_GW + exact replacement after a refused edit | the gateway's message after a refused `edit_file` (below) |
| **E** | PRISM_GW + indentation kept in PRISM's source lines | leading whitespace of the source lines PRISM prints (below) |
| **BASELINE_LSP** | as in POC 2 | (the non-PRISM reference; neither change reaches it) |

**C and E are never combined.**

**Neither C nor E changes:**
- reference discovery, order, labels, counts or truncation;
- the gateway's decisions;
- the edit tool;
- `read_file` or `prism_read`;
- the prompts;
- the deletion-only historical answers.

**E, precisely:**
- **Where:** in `prism_find_references` (rows and possible references), `prism_search` (rows) and the gateway's
  messages that quote a source line.
- **The change:** each source line is printed with its own leading spaces and tabs, instead of `.strip()`. Trailing
  whitespace is still removed.
- **Layout:** unchanged. The line follows the existing `: ` separator.
- **Length caps:** counted on the text after the indentation.
- **Rows:** each listed place stays one row; no lines are added.

**C, precisely** (rename tasks, since the gateway acts only there; `Gateway(exact_fix=True)`):
- **When:** after an `edit_file` call that the edit tool refused (any `error`), or that the loop breaker refused as a
  repeat, in a file that has places still pending.
- **Which place qualifies:**
  - every use of the name on its line is the target's (no look-alike use to keep);
  - its whole line occurs exactly once in the file, so the `old` it gives matches once;
  - the task's new name is known (from the prompt's "to `NEW`").
- **Which place is named:**
  - the qualifying place nearest the line the tool's error names ("at line N" / "from line N");
  - for a loop refusal, the one nearest the place its last note for the same call named;
  - with no line, a note only if exactly one place qualifies;
  - **two qualifying places equally near: no note** (ambiguous).
- **The note:**
  - it comes after the tool's own error and after every other gateway message;
  - it gives the file's exact line as `old` and the same line with every use of the old name renamed as `new`,
    both JSON-quoted so the indentation is explicit.
- **Message type:** actionable correction (`warning_type`).
- **Recorded per note:** the refusal, the refused text, the place, the given `old` and `new`, and the model's
  response:
  - `exact`: its next applied edit sent that text;
  - `different`: the place was fixed by other text;
  - `none`.
- **Guidance only:** no file is changed, and no other gateway decision depends on it.
- **Why C is descriptive:** its text necessarily carries the right indentation, so C overlaps E's cause. It is
  compared with A descriptively only.

### 3. Tasks, seeds and runs

**p2-rename-04 failed admission and is excluded** (section 9; no replacement is mined).

| Task | Role | Seeds | Runs (4 arms) |
|---|---|---|---|
| p3-hidden-15 (litestar) | primary: the stuck-run task | 301–315 | 60 |
| p3-hidden-03 (werkzeug) | recovery (not a stuck-run case) | 301–305 | 20 |
| **Total** | | | **80 runs, about 12.7 GPU hours** |

- **Shards:** 5. Shard k holds seeds 3k−2 to 3k of p3-hidden-15 and seed k of p3-hidden-03, so 16 runs per shard
  (`phase3b_tasks.shard_order`; written into `phase3/phase3b.json`).

**Order within a shard:**
- Each task-and-seed block runs every arm, and the arms' order rotates by one from block to block.
- **Verified:** over the 80 runs, each arm holds each position in its block exactly 5 times.

**Task text:**
- p3-hidden-15 is POC 2's task, unchanged.
- p3-hidden-03 is copied from `phase3/poc.json`. One change is made, identical in every arm: "You have 28 turns in
  total" becomes "You have 60 turns in total". This is the correction POC 2 made, by the same function.
  - **Verified:** it is the only field that differs, at that one place.
- One task file serves every arm. Its sha256 is pinned in the cell.

### 4. Outcome definitions (frozen)

**Target places:** the task's recorded `places`, plus the definition's line.
- **Checked:** this equals the start-side lines that the answer key changes and that contain the old name:
  - p3-hidden-15: 16 lines;
  - p3-hidden-03: 17 lines;
  - the two rules differ only by the definition line.
- It is read after the run, for analysis only.

**Reconstruction:** after each run, the file state after every turn is rebuilt from the task's start tree by
replaying the run's own `edit_file` calls through the same edit tool. Nothing is added to the run.

**Trigger** (per target place; every place recorded separately): the first `edit_file` request whose text does not
match the file, refused as "not found" (whitespace-only or not), and that the tool locates at that place. The location is the line the tool's error
names (whitespace match or closest lines). Requests that cannot be located are counted separately.

**Recovery:** within the next 5 model turns after the trigger, the place's line (followed through later edits by a
line diff) no longer has the old name at the listed column(s) and has the new name there.

**Places with no trigger:** prevention outcomes (`no_mismatch`), recorded with their final state, never as missing.

**Run-level failure (primary outcome):** a run **fails** if any target place's trigger is not recovered within
5 turns. A run with no trigger, or with every trigger recovered, does not fail. Defined in every arm.

**Recovery mechanism** (per recovered trigger, first that applies):
1. automatic edit-tool correction (structurally 0 online: no arm has the edit fix);
2. gateway-provided correction: a C message was shown between trigger and recovery, and the recovering call's
   `old` and `new` equal its text exactly;
3. model correction after refusal: the model's own later edit recovered it;
4. other (a multi-line edit covering the place, or a file rewrite).

### 5. The analysis (frozen)

**The single test:** on p3-hidden-15, arm A against arm E, run-level failure, two-sided Fisher exact test,
α = 0.05, unpaired.

**Identical transcripts:**
- Within an arm and task, runs whose sequences of (tool, arguments) are identical are one observation.
- The test uses the deduplicated counts, and the report states n per arm before and after.
- The undeduplicated test is reported beside it as a sensitivity check, never instead of it.

**Descriptive only** (no p-value, or one labelled descriptive):
- C against A;
- E against C;
- every arm against BASELINE_LSP;
- the recovery tasks;
- resolved counts, turns and tokens;
- triggers per run and per 100 edits;
- whitespace mismatches per 100 edits;
- failed edit attempts per run;
- loop-breaker refusals;
- turns to recovery;
- recovery mechanisms.

**Limits stated in the report:**
- The test is small. At 15 runs per arm (fewer, if identical transcripts are collapsed), simulated power is:
  - 0.85 for a large effect (failure rate 0.67 → 0.10);
  - 0.61 for 0.67 → 0.20;
  - 0.30 for 0.67 → 0.33.
  - Examples: 9/15 against 2/15 gives p = 0.021; 9/15 against 3/15 gives p = 0.060.
- A's failure rate is estimated from 6 POC 2 runs, and is unknown at this commit.
- A non-significant result is not evidence that E has no effect.
- POC 2's runs are not a control: arm A is run alongside.

### 6. Ledger and instrumentation (analysis-side; nothing shown to the model changes)

**Per edit request:**
- run, turn, file, located place;
- text sent, source text at that line, text applied;
- whether the match was unique;
- the intended change present after the turn (from the reconstruction).

**Per gateway message:**
- type: **problem description** (pending-places worklist, stall, done block) or **actionable correction** (C);
- for C: whether the model's next edit was the exact text, different text at that place, or unrelated.

**Separation:** the gateway analysis and the edit-tool analysis are separate tables.

**Per solve:**
- whether the gateway intervened;
- whether the model followed it;
- whether the place was already right before the message;
- solves with no intervention counted separately.

### 7. The edit-tool fix (offline replay; no Kaggle arm)

**Inputs:** every recorded `edit_file` call the tool refused with a whitespace-only mismatch:
- 586 in all: 512 under the current message, 74 under the older one;
- the two messages are reported separately.
- (The earlier figure of about 485 was a rougher classification.)

**The file state at each call:**
1. the task's start commit;
2. its `start_patch` and `after_index_patch`;
3. the run's earlier applied edits, in order.
4. **Check:** each rebuilt state must show the line the recorded error showed. **All 586 do.**

**The rule, as replayed** (`phase3b_edit_replay.py`, v2):
- **Applies only when:**
  - `old` and `new` are each one line, one trailing newline aside;
  - and `old` with its leading whitespace removed equals exactly one whole line of the file with its leading
    whitespace removed.
- **What is applied:**
  - that line (and its newline, if `old` ended with one) is replaced by `new`, with `new`'s leading whitespace
    replaced by the file line's own;
  - an empty `new` deletes the line.
- **Refused, never applied:**
  - several matching lines (ambiguous);
  - a part of a line, or more than leading whitespace different (out of scope);
  - anything multi-line.

**v1, the rule as first pinned, mishandled two cases. The first replay showed them; this is disclosed, not tuned:**
- **Deletion:** an empty `new` left the line's indentation behind, instead of deleting the line (4 events).
- **Trailing newlines:** "one line" stripped every trailing newline, so an `old` followed by many blank lines
  counted as one line (2 events).
- v2 fixes exactly these two cases, and nothing else changed. Both passes are kept (`IMPLEMENTATION.md`).

**Judged on the whole resulting file:**
- **intended:** it equals the file the run's own later edit of that line produced, or, failing that, the answer
  key's line;
- **unintended:** it differs;
- **undetermined:** neither exists.
- **Also reported:** whether the file still parses, single-line against multi-line, and a variant that writes `new`
  as given (no re-basing).

### 8. Environment

**Pinned and checked at the start of every shard:**
- the Ollama version;
- the model digest (devstral-small-2:24b-instruct-2512-q4_K_M, as in POC 2);
- the GPU type (T4 x2);
- the cell configuration.

**Records:** each shard records them, and a shard that differs stops before its first run.

### 9. Admission of the recovery tasks (run 2026-11-26, at the current code = `d769d27c`'s harness)

**Checks:**
- the scoring check (`derive_scoring_check`): gold resolves, empty does not, the gate accepts gold and rejects empty;
- POC 2's dry run (`phase2_dryrun --guards`): gold replay and empty script through BASELINE_LSP, PRISM_LSP and
  PRISM_GW.

**Results** (details in `ADMISSION.md`):
- **p3-hidden-03 is admitted.** Every check passes. In PRISM_GW the gateway infers the target and lists 17 places,
  with 0 blocks.
- **p2-rename-04 is excluded.** The gold replay through PRISM_GW (arm A) ends `stuck_done`, with 16 gold edits
  refused. Two causes:
  - 13 are genuine `tree.find(...)` test calls whose receiver PRISM cannot type, so the gateway refuses them as
    look-alikes;
  - 4 are the answer key's own renames of `str.find` and `soup.find`, which are not the target.

### 10. Before the cell is pinned (tests; all must pass)

1. **A is POC 2:**
   - With C and E off, every PRISM tool answer and gateway message is byte-identical to `d769d27c`'s on the same
     inputs.
   - This is checked by replaying the tool calls of the 15 POC 2 PRISM_GW transcripts against their recorded
     `output_sha`, plus the gold replays.
   - The test environment's own outputs (`run_tests`, a gate-checked `done`) are compared apart, against the same
     calls replayed locally on `d769d27c`.
2. **E is formatting only:** on the same inputs, E's outputs equal A's once only the leading whitespace of each
   printed source line is removed.
3. **C adds only its message:** C's outputs equal A's with C's added message removed. C's message appears only after
   a refused edit.
4. **The deletion answers are unchanged:** historical answers are byte-identical with E and C on or off.
5. **The prompts:** every arm receives the same task file (one sha256). The recovery tasks differ from their sources
   only by the turn sentence.
6. **BASELINE_LSP is unaffected:** its tool answers are byte-identical with any switch.
7. **Replay sanity:**
   - gold replay resolves in every arm;
   - the empty script is unresolved or stuck.

### Phase 3b note 1: the pinned environment values and the shard checks (recorded 2026-11-26, before any run)

A separate note on how the cell carries out section 8 and its shards; the amendment above is unchanged.

**The model digest:**
- Section 8 says "as in POC 2", but POC 2's cell never recorded the model's digest. It checked only the tag.
- The cell therefore pins what the Ollama registry serves for `devstral-small-2:24b-instruct-2512-q4_K_M` today
  (manifest fetched 2026-11-26):
  - weights `sha256:c580819bed79…`;
  - template `sha256:580f051b6624…`;
  - params `sha256:e0daf17ff83e…`.
- **Whether these are the bytes POC 2 ran cannot be shown.** That is one more reason arm A is run alongside rather
  than compared with POC 2 (section 5).

**Checked at the start of every shard, before its first run** (a mismatch stops the shard; recorded in
`environment.json`):
- Ollama's server version is 0.34.0;
- the pulled model's manifest has exactly the three layers above;
- the GPUs are 2 × T4;
- the cell configuration: code commit, source trees, task-file sha256, flags, turn cap and budget.

**Unchanged from POC 2's cell:**
- the raw-template pre-flight, for all 4 arms;
- the health check after a shard's runs: more than 2 infrastructure deaths, or parse errors at 2% of turns, fail it.

**No per-shard outcome report:** the cell runs no outcome analysis, so results stay blinded until all 80 runs are in.
The frozen analysis (`phase3b_analysis.py`) is run once, on all shards merged.


## The breadth study: 32 held-out tasks, BASELINE_LSP against PRISM_GW_C (frozen 2026-11-30, before any run of this design)

**Status:**
- **Frozen on the user's approval (2026-11-30):** "I explicitly approve the main-study freeze", with the four
  resolutions of `breadth/MAIN_FREEZE_PACKAGE.md` section 3; the Python pin (section 5a, "Option 1"); and the
  authorization to complete the preparation and record the formal freeze once every validation succeeds within the
  approved design. Recorded after all of them passed (section 14). Written from `breadth/AMENDMENT_DRAFT.md` (decisions,
  counting, the pilot) and `breadth/DESIGN.md` (the design), which remain the working documents; where they and this
  section differ, this section is the frozen one.
- **Not authorized by the freeze:** pinning the main-study cell, and launching any of the 192 runs. Each needs the
  user's separate approval. The cell (`kaggle/r4_breadth_main_cell.py`) is prepared for review, not pinned.
- **No model has run any of the 32 tasks.**

### 1. Question and primary hypothesis

Does PRISM (its tools and its gateway, `PRISM_GW_C`) raise task resolution against an IDE-agent baseline
(`BASELINE_LSP`) across task families and repositories it was not tuned on (`breadth/DESIGN.md` sections 1–2)?

### 2. The task manifest (frozen)

| Item | Frozen value |
|---|---|
| File | `harness/experiments/r4/breadth/tasks.json` |
| **Task list sha256** (`tasks_sha256`: sha256 of `json.dumps(tasks, sort_keys=True)`) | `ccd9641d46a05977c5997c41deb2faeb098680d319c780589ab8c9b45d9e4b93` (unchanged since `0bc6c7e6`) |
| **File sha256** (the bytes of the file, with the run plan of section 4) | `b4e4f4f4be8e50d870ee2f499a48402bffb8c15d94f459fd35950c746d583fe4` |
| Tasks | 32: rename (`rename_hidden`) 8, signature 8, move 8, delete 8; 14 repositories (aiohttp, arrow, cattrs, fastmcp, instructor, marshmallow, packaging, pendulum, pydantic, pydantic-ai, rich, scrapy, sqlglot, werkzeug); at most 2 per repository per family |
| Prompts | each task's `prompt` in the file (every one states 60 turns; renames name the target by its kind); the system prompt and tools are the code's (section 5), unchanged |
| Held out | none run by any model in any phase; no overlap with the pilot's development tasks |
| Selection | `DESIGN.md` section 5's rule with departures 1–6 (section 9), all accepted by the user |

### 3. The answer keys (frozen)

**Algorithm:** sha256 of each file's bytes. **Files:** `harness/experiments/r4/breadth/gold/<id>.patch`, one per
task, 32 in all (git tree `4f732d6c4f66fcc0fc82a075805ff88f0e19c7e6`); used only by the admission dry runs, never
given to a run. The manifest's own `gold_patch_sha` field (24 tasks; absent for the 8 deletes) is left as it is; this
table is the reference for all 32.

| # | Task | Family | Repository | Answer key (`gold/<id>.patch`) sha256 |
|---|---|---|---|---|
| 1 | p3-hidden-05 | rename | fastmcp | `49130df3e1ca5beebee4c5b510ca859b16db5ef00fb5338d505534ab78c4658e` |
| 2 | p3-hidden-07 | rename | scrapy | `21adcaea1a75c9aefef455532da3ac53630ed2f3bac8979f95b22ab50192dd89` |
| 3 | p3-hidden-08 | rename | instructor | `9260050a9d4c2e9703ba70fc0d25e3674908ff12f7c8e24c077a5ab8ad0b29f5` |
| 4 | p3-hidden-09 | rename | pydantic-ai | `1c53ce390274aff5486d8b4ada639f3259c6ca7506ac0348c30de307457db380` |
| 5 | p3-hidden-10 | rename | werkzeug | `180d488d6a39011b08c2569f411dadffbdabb0cf74100a64aec18052609418e5` |
| 6 | p3-hidden-11 | rename | aiohttp | `b37430347ba3bfc394ec57f1dfb2f3862ea57134dad42b037a5e019431fbb259` |
| 7 | p3-hidden-12 | rename | aiohttp | `a2ffc2ca322d0ab72b1853fd4efbf9092570784ddf77a446f36c454a7222838a` |
| 8 | p3-hidden-14 | rename | pydantic-ai | `2253e342b9394b342567575673d594e89f8c2b837ad17979f56c71d897b125ef` |
| 9 | bd-signature-01 | signature | aiohttp | `3e76888f26c1340a3e77097ff4b6c4d2405967ecaf4a11fe13cbc3c51bf15f91` |
| 10 | bd-signature-02 | signature | arrow | `1e67e2a590dba141892b12d18e96e2365c950d067553a8bc7abec79365036e4b` |
| 11 | bd-signature-03 | signature | arrow | `a9ada454c545168f6e53c002e11d4c0a2f0af1f97904551cdef61ca985ce7450` |
| 12 | bd-signature-04 | signature | cattrs | `54d6cdbc883c239e5f15567c965b6eaa6fc272c37c4a6cb096be0fb7ca4d4c66` |
| 13 | bd-signature-05 | signature | cattrs | `620dc8db5e1369cc4a2e1a2ea0dd0bf70b76122caf9e7f07ea28ccb535db3581` |
| 14 | bd-move-01 | move | cattrs | `3851752a7e6faa6da84ee418658674cb591bbf886653a0d6c9c784b11abc2ff1` |
| 15 | bd-move-02 | move | cattrs | `e9ff8c326b5d36f309341cdc465185dc0a855b63b6b43e88fd57a214a5f4ded1` |
| 16 | bd-signature-06 | signature | marshmallow | `6baa64a8311786e7a3038ba994228c80518301a72509e94ad00a1c043e75f448` |
| 17 | bd-signature-07 | signature | packaging | `9ed0a260e32168a51042b99a45b515e9e80c6097e17893c7b3d017d86d37776c` |
| 18 | bd-signature-08 | signature | packaging | `43267d3ad94e5e3472457ae362ae9a85f95390869f1ea9d1d8191dbd356b4325` |
| 19 | bd-move-03 | move | pendulum | `e9e81e3b97af40462ecefcefabc119ff5e143873f9f9c3d843c0eb9732d7e613` |
| 20 | bd-move-04 | move | pendulum | `b02d3b5ed51cca5f265a469942759473274ebdba64f8df39ad5ae5e1508d4d83` |
| 21 | bd-move-05 | move | rich | `2f9f7f1d5d5892612717d7f1a6c60174272e5702e8022c076aa61dccf2b72508` |
| 22 | bd-move-06 | move | rich | `bb2e66de794e1acb509586edb8eabc01fd4d349f76eb2b4f794f6ee0468e338f` |
| 23 | bd-move-07 | move | sqlglot | `aacff9030758b637acb4862f650a7980f1c2d0c0f7309ce5b24152de5a0077ba` |
| 24 | bd-move-08 | move | sqlglot | `0d3e66a3f92ff2ae7a48f6d60dbc8dc4c28ab7d594c9fcce98d72a574110d297` |
| 25 | bd-delete-01 | delete | pydantic | `4d17bcced44b49039055d2c5036379417b7ff6fb5261b78b0133b8315e284998` |
| 26 | bd-delete-03 | delete | fastmcp | `9538f5e08188ff4d41b0ddbd48c5d74623e6e1b7699a9e61b890497edfd0e053` |
| 27 | bd-delete-04 | delete | marshmallow | `d48e16b7025400cdcc34043e16847ef9642bb4fb59c032d7f32e08abaca189d8` |
| 28 | bd-delete-05 | delete | packaging | `2ffaa01656c212f0ffec2795138a749684a816f07ff085f00c8c6bb79d357fdc` |
| 29 | bd-delete-06 | delete | werkzeug | `da2e27638035a677d7ad308a8e4da331eabcdf3f33d8fb4def54056f00ac0a12` |
| 30 | bd-delete-07 | delete | sqlglot | `803c915fc7ea7f5b18990a6a948c49c4e2ed155d27c5077be154fd38997c637f` |
| 31 | bd-delete-08 | delete | werkzeug | `c0122b5db96b0a7587fde9cdc68ba9b02c5b18a055d1241f05ee77ec89f30683` |
| 32 | bd-delete-10 | delete | marshmallow | `4fd564d08b552f0bc6856c7e1ab9e292178d0fa696a6d8fc79af9187d2346667` |
**Verification:** `sha256sum harness/experiments/r4/breadth/gold/*.patch` against this table (or
`breadth/MAIN_FREEZE_PACKAGE.json` `answer_keys`); the 24 manifest `gold_patch_sha` values equal theirs. Checked at
the freeze: 32 of 32 equal.

### 4. The run plan (frozen)

**32 tasks × 2 arms × 3 seeds (401, 402, 403) = 192 runs; 8 shards of 24.** Written into the task file by
`breadth/main_shards.py` (committed; `--check` re-derives it and compares; a re-run gives the same bytes):
- shard k (1–8) takes the k-th task of each family, families in the order rename, signature, move, delete, each
  family's tasks in the task list's order;
- within a shard, 12 blocks (each task with seed 401, 402, 403 in turn), each block running both arms once;
- the first arm alternates by block (BASELINE_LSP in blocks 1, 3, …, 11; PRISM_GW_C in 2, 4, …, 12): each arm first in
  6 of a shard's blocks, 48 of the study's 96.

| Shard | Rename | Signature | Move | Delete | Runs |
|---|---|---|---|---|---|
| 1 | p3-hidden-05 (fastmcp) | bd-signature-01 (aiohttp) | bd-move-01 (cattrs) | bd-delete-01 (pydantic) | 24 |
| 2 | p3-hidden-07 (scrapy) | bd-signature-02 (arrow) | bd-move-02 (cattrs) | bd-delete-03 (fastmcp) | 24 |
| 3 | p3-hidden-08 (instructor) | bd-signature-03 (arrow) | bd-move-03 (pendulum) | bd-delete-04 (marshmallow) | 24 |
| 4 | p3-hidden-09 (pydantic-ai) | bd-signature-04 (cattrs) | bd-move-04 (pendulum) | bd-delete-05 (packaging) | 24 |
| 5 | p3-hidden-10 (werkzeug) | bd-signature-05 (cattrs) | bd-move-05 (rich) | bd-delete-06 (werkzeug) | 24 |
| 6 | p3-hidden-11 (aiohttp) | bd-signature-06 (marshmallow) | bd-move-06 (rich) | bd-delete-07 (sqlglot) | 24 |
| 7 | p3-hidden-12 (aiohttp) | bd-signature-07 (packaging) | bd-move-07 (sqlglot) | bd-delete-08 (werkzeug) | 24 |
| 8 | p3-hidden-14 (pydantic-ai) | bd-signature-08 (packaging) | bd-move-08 (sqlglot) | bd-delete-10 (marshmallow) | 24 |
Each shard's results go to their own folder, `reports/r4/breadth_shard<k>/`.

### 5. Arms, model and execution (frozen)

| Item | Frozen value |
|---|---|
| Arms | `BASELINE_LSP`: the shared tools, jedi `find_references`, BM25 `semantic_search`, ast-grep, read-only shell, no PRISM. `PRISM_GW_C`: PRISM's tools, its gateway on every family, the gateway's exact-text note after a refused edit (renames) |
| Model | `devstral-small-2:24b-instruct-2512-q4_K_M`; layers model `sha256:c580819b…af7807`, template `sha256:580f051b…26b026`, params `sha256:e0daf17f…22ddb` (full digests in the cell); temperature 0.2 |
| Runtime | Ollama 0.34.0; 2 × T4; `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_FLASH_ATTENTION=1`, `OLLAMA_KV_CACHE_TYPE=q8_0`, `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_CONTEXT_LENGTH=20480`; the raw-template pre-flight before any run |
| Flags, both arms | `--ledger --phase1 --raw-tools --feedback --guards --edit-fix --gateway-families --record-final` (`--gateway-families` acts in PRISM_GW_C only; `--record-final` records only) |
| Limits, both arms | turn cap 60; budget 1,000,000 tokens |
| Task environments' Python | **exactly uv-managed CPython 3.12.13** (uv 0.13.10), fail-closed, both arms (section 5a) |
| Tokenizer | `@lenml/tokenizer-qwen2_5` 3.7.2, sha256 `c0382117…ce87539` |
| Code | the agent, tools, runner and scorer as run in the pilot: `src` tree `2467f0e97ba9d40a55785e91d8467fc8b0256110` and `harness/experiments/r3` tree `42bfebf80be9387ffbb772be3b342d520a436281`, both unchanged since the pilot's pinned commit `562e977b`; the exact commit and its `src` and `harness` trees are recorded when the cell is pinned |
| Recording | each run's start and final patches and trees, its environment record (`final_state/`); earlier attempts kept (`attempts/`); a resumed run scored on its recorded final state or refused (`FINAL_STATE.md`) |
| Health | per shard: more than 2 infrastructure deaths, or parse errors at 2% of turns or more, fail |

### 5a. The task environments' Python (the user's Option 1, 2026-11-30)

**Why:** the environment builder (`r3/pybuild.py`) asks uv for `-p 3.12`, and uv takes the first 3.12 it finds: the
system 3.12.3 on Kaggle (the pilot's records) and in the admission container, or a uv-managed 3.12 once one is present.
The same task could then run on different interpreters, and `bd-signature-01`'s answer key passes on one and fails on
the other (section 11).

**What:** `harness/experiments/r4/pyruntime.py` installs CPython 3.12.13 with uv 0.13.10 into a directory of the
study's own and restricts uv's discovery for every process a run starts (`UV_PYTHON_INSTALL_DIR` that directory,
`UV_MANAGED_PYTHON=1`, `UV_PYTHON_DOWNLOADS=never`; `UV_PYTHON`, `UV_SYSTEM_PYTHON`, `UV_NO_MANAGED_PYTHON`,
`UV_PYTHON_PREFERENCE` removed). pybuild's `-p 3.12` then resolves to 3.12.13 only; 3.12.3, 3.11, 3.13 and 3.10 are
refused, so an environment that would need another Python fails rather than falls back. **`pybuild.py` is not
changed** (it is a dependency of the frozen quality evaluator).

**Checked, fail-closed:** before any run of a shard (the main cell): uv's version; the install holding only
3.12.13; `uv python find 3.12` inside it; a probe environment on 3.12.13 whose interpreter is inside it (its binary's
sha256 recorded: `021044895e95be79dc2f110367607e684119afbc8ce75f6f0eec94844e0acec7`, build "3.12.13 (main, Aug 7 2026,
02:25:39) [Clang 22.1.3]"); every other version refused. Any failure: a `STOPPED` push and no run. After every block,
and for runs restored from an earlier session: each finished run's environment record (`final_state/<run>.env.json`,
which now also records `python_base_executable`) must show that interpreter; otherwise the shard stops.
`python_runtime.jsonl` in each shard's folder records every check.

**Not pinned by it:** the harness process itself (Kaggle's own Python); the pilot ran on 3.12.3 (a difference between
the pilot and the main study, recorded here).

### 6. Outcomes (frozen)

- **Primary: `score.resolved`** on the run's final tree (every scored test passes; the target absent for a delete;
  the static check complete for a rename, signature or move). An accepted `done` is not required.
- **Counting:** every planned run counts exactly once, at its last permitted attempt (the first, and the cell's one
  re-run of a run without a score file); an `error` or still-missing run is **not resolved**; the sensitivity analysis
  leaves those out (`breadth/counting.py`; `AMENDMENT_DRAFT.md` section 3).
- **Secondary: `resolved_and_completed`**: `score.resolved` and a `done` the runner accepted; reported with each
  arm's run endings (done accepted, turn cap, budget, `stuck_done`, error, missing); never in the primary or in d_t.

### 7. Analysis and decision rule (frozen)

- Per task: d_t = PRISM_GW_C's resolved runs / its planned runs − BASELINE_LSP's, likewise (resolved / 3 each).
- **The estimate:** the mean of d_t over the 32 tasks, with a 95% percentile bootstrap CI over tasks (10,000
  resamples). Beside it: a mixed-effects logistic regression `resolved ~ arm + (1 + arm | task)` (odds ratio, 95% CI).
  Identical transcripts within a task and arm count once; n reported before and after.
- **GO:** mean d ≥ +0.10 and the 95% CI's lower bound > 0. **NO-GO:** the CI's upper bound < +0.10. **Inconclusive:**
  anything else (the report states the number of tasks a decisive test would need).
- Reported beside it, never in it: per family; the secondary; the run endings; `edit_fixes` per arm; the gateway's
  interventions; the share of tasks with the same outcome in both arms.

### 8. The quality evaluation (frozen separately; descriptive)

The frozen evaluator: commit `e5d7c02155aaedb352c7b4f5ddff3dc51910c01d`, tree
`25c461f23c386ffe14f9a15c238ed2b9de70bbaf` (`breadth/QUALITY_FREEZE.md`, `.json`), run per shard by the separate,
CPU-only `kaggle/r4_quality_eval_cell.py` on the pushed results; it never changes a run, a score or a classification.
**Repository test breakage** (test files that no longer load, regressions) is a **separate descriptive quality
finding, per arm**, not an outcome. Quality results are not read until the primary analysis is complete.

**Protocol note (2026-11-30, the user's instruction; not a change to the evaluator):** the quality cell uses the same
Python pin as the runs (section 5a): the tools' environment and every task environment A2 rebuilds through
`r3/pybuild.py` get uv-managed CPython 3.12.13 only; the cell checks the runtime before the evaluation (on a failure it
evaluates nothing and pushes only `<STAGE>_quality_STOPPED/STOPPED.json`), and after it (the interpreter unchanged;
`quality.json`'s `tool_python_version` 3.12.13; otherwise `RUNTIME_MISMATCH.json`). The frozen evaluator's code, lock,
tools, rules and settings are unchanged, and `freeze_check` still matches. The freeze record's `tool_python` is "3.12";
the evaluator's freeze validation ran its tools on 3.12.3. **Validated under the pin (2026-11-30;** `breadth/quality_pinned_python_validation.json`**):** the frozen evaluator
on the 12 pilot runs, its tools and A2's rebuilds on 3.12.13: `freeze_check` `match`; 12 of 12 runs, 96 of 96 checks
`ok`; inputs unchanged (101 files); every task environment built, its package freeze hash equal to the Kaggle freeze
validation's; the same 111 findings (by run, check, rule, file, line, severity), `coverage.json` equal,
`findings.jsonl` equal after replacing pytest's durations; the only differences, in 3 A2 checks, are the evidence
text's window around pytest's duration (`QUALITY_FREEZE.md` section 6). The evaluator's 20 unit tests pass. The
cell's runtime gate itself, executed as written (`breadth/quality_cell_check.py`): passes with the pinned install
(the tools' environment on 3.12.13), stops with a 3.12.3 beside it (nothing built, `STOPPED.json`). Not a protocol
deviation of the evaluator: its sources, dependencies, lock, tools, rules and settings are the frozen ones.

### 9. The decisions (all accepted by the user)

| # | Decision | Date |
|---|---|---|
| Departure 1 | signature and move exclude the six Phase 2 repositories (werkzeug, litestar, fastmcp, pydantic-ai, instructor, scrapy) | 2026-11-30 |
| Departure 2 | signature and move in `derive_tasks`' fixed order: repositories alphabetically, grep precision within each | 2026-11-30 |
| Departure 3 | delete by `gate_families`' seeded draw, seed 4401 | 2026-11-30 |
| Departure 4 | ids `bd-signature-NN`, `bd-move-NN`, `bd-delete-NN` (renames keep Phase 3's `p3-hidden-NN`) | 2026-11-30 |
| Departure 5 | a delete whose reference change binds the target's name again is excluded; bd-delete-02 replaced by bd-delete-10 | 2026-11-29 |
| Departure 6 | rename prompts name the target by its kind (6 classes, 2 functions) | 2026-11-29 |
| Thresholds | GO / NO-GO / inconclusive as section 7 | 2026-11-29 |
| Turn cap | 60, both arms; every limit identical | 2026-11-29 |
| Gateway coverage | the gateway's narrower tracking on some tasks accepted, reported as it is | 2026-11-29 |
| 1 | the per-run environment record (uv's version recorded, not pinned; since Option 1, uv 0.13.10 and Python 3.12.13 are pinned in the cell, section 5a) | 2026-11-29 |
| 2 | earlier attempts kept in `attempts/` | 2026-11-29 |
| 3 | a resumed run scored on its recorded final state, or refused | 2026-11-29 |
| 4 | the counting rule (section 6) | 2026-11-29 |
| 5 | Option A: the primary is `score.resolved`; `resolved_and_completed` secondary | 2026-11-29 |
| 6 | repository test breakage: a separate descriptive quality finding per arm (option B) | 2026-11-30 |
| 7 | the quality evaluator frozen before any main-study result is unblinded | 2026-11-30 |
| 8 | the pilot's ceiling effect: a pilot limitation; the 32 tasks kept | 2026-11-30 |
| 9 | 3 seeds (401–403), 192 runs, 8 shards of 24, by the pre-registered seed rule | 2026-11-30 |
| Option 1 | the task environments' Python pinned to uv-managed CPython 3.12.13, fail-closed, in the main cell and (protocol note) the quality cell (sections 5a, 8) | 2026-11-30 |
| Freeze resolutions | the shard rule (section 4); the 160 admission dry runs re-run on the current code (section 11); the 32 answer-key sha256 recorded here (section 3); the shard plan written into the task file by a committed script, the task list's sha256 kept | 2026-11-30 |

### 10. Evidence: the pilot and the quality evaluation

- **The pilot** (`breadth/PILOT.md`; `reports/r4/breadth_pilot/`, code `562e977b`, cell pinned `0c108cf6`): 6
  development tasks × 2 arms × seed 400, 12 of 12; health passed; 6.1 minutes a run. Primary 5/6 (BASELINE_LSP), 6/6
  (PRISM_GW_C); secondary 4/6, 5/6. 5 of 6 tasks the same in both arms (the ceiling effect, decision 8). The seed
  rule: `dup` 0.056, power 0.885 and 0.806 at delta 1.2: 3 seeds (decision 9). Report:
  `reports/r4/breadth_pilot_report.json`. Development tasks: never in the primary result.
- **The quality evaluation of the pilot** (`breadth/QUALITY_PILOT_REPORT.md`): the frozen evaluator, locally twice
  (`c03b698d`) and on Kaggle (`a9055d34`): 12 of 12 runs complete, 96 of 96 checks, `freeze_check` match, inputs
  unchanged, the same 111 findings. Descriptive only: one resolved run per arm (r4s-delete-09) left repository test
  files broken.

### 11. Admission dry runs, re-run at the freeze

**Re-run on the code to be pinned, with the Python pin (section 5a), 2026-11-30: 160 of 160 pass, identical to
28 November.** The same 160 dry runs as `admission/dry_runs.json` (32 tasks: each arm's answer key, BASELINE_LSP and
PRISM_GW_C with an empty script, PRISM_GW_C with a partial script; no model), on the uv-managed CPython 3.12.13:

| Check | Result |
|---|---|
| Combinations | 160 expected, 160 run; none missing, extra or duplicated |
| Pass | 160 of 160 `ok` |
| Against 28 November (`admission/dry_runs.json`) | outcome, `ok` and turns equal for all 160 (0 differences); the answer key resolves for all 32 tasks in both arms |
| Interpreter | every run's environment record: Python 3.12.13, the managed build's `sys.version`, its executable in the pinned install (`pyruntime check-records`: 160 checked, 0 mismatches); the same in both arms (64 BASELINE_LSP, 96 PRISM_GW_C records) |
| Evidence | `breadth/admission/dry_runs_pinned_python.json` (the runtime record, the comparison, every run) |

**An earlier re-run, before the pin (2026-11-30), is the reason for it:** 158 of 160 identical; `bd-signature-01`'s
answer key failed in both arms (`stuck_done`, 16 and 13 turns instead of resolved at 14 and 11), because its
pass-to-pass test `test_body_part_reader_payload_write` fails on the system CPython 3.12.3 that uv chose and passes
on 3.12.13 (a `unittest.mock` difference; dependency versions ruled out). No task definition, answer key or admission
decision was changed; the environment was (section 5a, the user's Option 1).

### 12. Known limitations and exclusions

- Python only; one model (devstral-small-2); temperature 0.2, so seeds can repeat a transcript (counted once).
- The PRISM arm was chosen from Phase 3b's data: the reason the tasks are held out.
- The power analysis assumes sd_task 1.5 and sd_effect 0.5–1.0 and ignores correlation between seeds; 0.806 is about
  one simulation standard error above 0.80; the study is sized for a large mean gain (about +0.2); a small one may come
  out inconclusive.
- The pilot's ceiling effect (decision 8) may or may not recur on the held-out tasks.
- `score.resolved` does not see damage to test files the scorer restores (decision 6): reported as quality, not
  outcome.
- The gateway tracks fewer places on some tasks than the static check (accepted; reported per task).
- The quality evaluator's limits (`QUALITY_FREEZE.md` section 6); validated on 3 of the 14 repositories.
- The Python pin: the managed 3.12.13 build is the one in uv 0.13.10's download list, fetched once per Kaggle session
  (a failed download stops the shard before any run); only the task environments (and the quality tools) are pinned,
  not the harness process; the pilot ran on 3.12.3. A finished run whose environment record could not be written
  stops its shard (its interpreter cannot be shown); that needs the user's decision.
- Families are not balanced in difficulty; the primary weighs tasks equally; per-family results are descriptive.
- Excluded: arms A, E and PRISM_LSP; a second model; JavaScript tasks; any composite quality score.

### 13. After the freeze

Nothing above changes for this study. A change found necessary before or during the runs is a protocol deviation:
recorded in a new subsection here with its reason, what it changes and its assessed impact, before any result is
interpreted.

### 14. The freeze record (2026-11-30)

Recorded after every validation passed: the 160 admission dry runs under the pin (section 11); the quality evaluator
under the pin (section 8); the pre-flight of all 8 shards and of the main cell (`breadth/main_preflight.py`; report
`breadth/main_preflight_report.json`: the task file, the 32 answer keys and the shards against this section; the
cell's configuration; the cell's own task-and-shard code executed for every SHARD_ID; its order of operations; its
per-run interpreter check executed on the 160 admission records, and stopping on a 3.12.3 record and on a missing one;
a cut-off and resumed shard with no run started twice).

| Item | Frozen value |
|---|---|
| Task list sha256 | `ccd9641d46a05977c5997c41deb2faeb098680d319c780589ab8c9b45d9e4b93` |
| Task file sha256 | `b4e4f4f4be8e50d870ee2f499a48402bffb8c15d94f459fd35950c746d583fe4` |
| Answer keys | 32, sha256 in section 3; git tree `4f732d6c4f66fcc0fc82a075805ff88f0e19c7e6` |
| Shards | section 4; `breadth/main_shards.py` |
| `src` tree | `2467f0e97ba9d40a55785e91d8467fc8b0256110` (unchanged since the pilot) |
| `harness/experiments/r3` tree | `42bfebf80be9387ffbb772be3b342d520a436281` (unchanged since the pilot) |
| Quality evaluator tree | `25c461f23c386ffe14f9a15c238ed2b9de70bbaf` (the frozen one) |
| Python | uv-managed CPython 3.12.13 (uv 0.13.10), executable sha256 `021044895e95be79dc2f110367607e684119afbc8ce75f6f0eec94844e0acec7` |
| Main cell | `kaggle/r4_breadth_main_cell.py`, file sha256 `3a736c09a0484a8583b29917c5e47dbda6c48138614a2ee57199dde90d29c958`; **not pinned** (`CODE_COMMIT`, `CODE_TREES` = `SET_AT_PIN`) |
| Main cell configuration sha256 | `f7f4ec22370bf69bb8f224a2e1dd9e8c70ca65908523a8451eee3d3e3671e132` as frozen (code unset); without the code commit and trees `8ef151d3e343dfcede2db9eb9debccf6dab905744444c634848edbb9f4f63113`, which pinning must leave unchanged |
| Quality cell | `kaggle/r4_quality_eval_cell.py`, file sha256 `87114f32dff09a47e034fa9b29a4d00aeca20b0bc8b0db854617dcbb48a812d4`; not pinned (`EVAL_COMMIT` set at use) |

The exact code commit and its `src` and `harness` trees are recorded when the user approves pinning the main cell;
pinning sets only `CODE_COMMIT` and `CODE_TREES`. **The main cell is not pinned, and none of the 192 runs has been
launched;** each needs the user's separate approval.

### 15. The pin (2026-11-30)

**On the user's approval** ("I approve pinning the formal main-study Kaggle cell and executing Shard 1 only"): the
main cell is pinned to the frozen commit. Pinning set only `CODE_COMMIT` and `CODE_TREES` (and the cell's status
comment); every frozen value is unchanged (`breadth/main_preflight.py`: the commit's own copy of the cell differs
from the pinned one by the pin only; the task file, the Python pin, the shard rule and the final-state recorder are
byte-identical at the commit).

| Item | Value |
|---|---|
| `CODE_COMMIT` | `394b44f39ad291c37b35affcb9de7396954092dc` |
| `CODE_TREES` | `src` `2467f0e97ba9d40a55785e91d8467fc8b0256110`; `harness` `dc853d16b2b6cc0052ff191743bf4f88b8a78651` |
| Configuration sha256, pinned | `a874099875733b998c694bd9fe0852242929687c46c342b5ea9e618dd014d105` |
| Configuration sha256 without the code (frozen, section 14) | `8ef151d3e343dfcede2db9eb9debccf6dab905744444c634848edbb9f4f63113`, unchanged |
| Approved to run | **shard 1 only** (24 runs); shards 2–8 each need the user's separate approval, after the review of shard 1 |

### 16. The quality cell, prepared for the main study (2026-12-01; not a change to the evaluator)

**On the user's instruction** ("Prepare the Quality Evaluator Kaggle Cell for the PRISM Breadth Main Study";
preparation and validation only, not approved to run). `kaggle/r4_quality_eval_cell.py` (file sha256 at the freeze
`87114f32dff09a47e034fa9b29a4d00aeca20b0bc8b0db854617dcbb48a812d4`, now
`20d8db2a5e2cae8daa98ed88db3217f00d6d9710643f6ac1d07bddde36bcecf0`) is changed around the frozen evaluator only:
- **one session per shard:** `SHARD_ID` (1–8) sets `STAGE` `breadth_shard<K>`, the frozen `tasks.json` and `gold/`, and
  `--shard K`; output `reports/r4/breadth_shard<K>_quality/`; only the shard's repositories are cloned;
- `EVAL_COMMIT` the main study's frozen commit `394b44f3`: its `harness/experiments/r4/quality` tree is the frozen
  `25c461f2` (the same as at `e5d7c021`, which lacks the Python pin), and its `r3` tree the frozen `42bfebf8`;
- **before anything is evaluated** (otherwise the cell stops, nothing pushed): the shard complete (24/24 at the pinned
  commit and configuration, every planned score file, the health check passed, no `STOPPED.json`); the task file and
  answer keys on the branch the frozen ones; no complete evaluation of the shard already pushed;
- **before the evaluation, with a pushed STOPPED note on failure:** the Python pin (section 8's protocol note); the
  tools' frozen versions; the evaluator's own `freeze_check` giving `match`;
- **after it:** `cell_run.json` `evaluation_complete` and `incomplete_reasons` (evaluator error, deadline-skipped checks,
  freeze or runtime difference, changed inputs, planned runs not 24); an earlier incomplete attempt kept in
  `previous_attempts/<n>/`; a complete evaluation never repeated or overwritten.

Unchanged: the evaluator's code, lock, tools, rules, settings (`max_files` 12, tests on, mypy off, the deadline of 3 hours),
methodology and outputs; the outcomes. Validated without evaluating any main-study shard
(`tests/test_quality_main_cell.py`; `breadth/quality_cell_check.py`, both modes). Running it needs the user's approval,
after all 8 shards are complete and validated.

**Grouped (2026-12-01, the user's question "Can we group shards for quality evaluation in kaggle script?"; still not
approved to run):** the cell takes `SHARD_IDS`, a group of shards evaluated one after another in one session (file
sha256 now `edad88c860d77d3d105b0ffecfba07613fb26762538f188640fb52b5b20537bc`). The one-time set-up (the evaluator, task-file and answer-key checks, the Python pin, the tools,
the freeze check) runs once; before it, the cell lists which shards of the group can be evaluated and stops if none
can. Each shard is then handled on its own, exactly as above: skipped if not ready or already complete; started only
if the session (11.5 h) has its limit left (the frozen 3-hour deadline + 30 minutes), otherwise it and the rest are
listed as not started; the Python runtime verified again before it (on a difference: its STOPPED note, and the group
stops); evaluated, judged complete or not, and pushed to its own folder before the next. A session summary goes to
`reports/r4/breadth_quality_sessions/<time>/`. The evaluator, its settings and its outputs are unchanged.
