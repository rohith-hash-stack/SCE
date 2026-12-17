# PRISM Harness V2 smoke test: report (INTERIM: real-model runs not yet executed)

> Superseded for execution by `kaggle/harness_v2_smoke/` (the final Kaggle cell and the report template).

**Status:** the model-free R4 check was executed. **S1–S6 (and S7) were not executed.** This session has no GPU, no
Ollama, no Kaggle CLI and no Kaggle credentials, and the approval requires the pinned model on a separate Kaggle
smoke environment. Running anywhere else would substitute the environment, which is excluded.

These results establish no statistical effectiveness and do not change the breadth study's **INCONCLUSIVE** verdict.

---

## 1. Executive summary

| Item | Outcome |
|---|---|
| S1–S6 real-model runs | **NOT EXECUTED (blocked):** no GPU or Kaggle access in this session. A ready-to-run Kaggle notebook cell is prepared (section 10) |
| S7 | not decidable: depends on S3 and S4 (the cell decides it automatically) |
| R4 model-free check | **executed:** the recorded tree replayed exactly (start and final tree hashes match); **V1 reproduced the recorded 600 s timeout**. The **V2 pass did not time out**: the test file finished in 13 s (24 passed, 3 failed, 1 skipped). So V2's diagnostics were **not exercised** |
| R4 follow-up diagnosis (model-free) | the hang is **intermittent, not caused by V2**: 8 of 8 later runs hung, including 2 with V2's full command, at a 150 s cutoff. In the 4 runs with V2's `faulthandler_timeout`, the stack dump appeared in the kept stderr |
| A12 (R4) | **INCONCLUSIVE:** the approved V2 pass did not hit the condition. A repeat needs your approval (rule 9) |
| Integrity | **PASS:** repository at `6518539d`, clean; frozen task file, task list, answer-key tree, scorer and breadth outputs unchanged; nothing written to the repository |

## 2. Execution environment and commit

- **Code:** `feature/option3-contract-axis` @ `6518539d443543fadc5f29716b86a0141149ffe7`
  (trees: `src` `8948c741…`, `harness` `f8e5a629…`). Not modified.
- **This session:**
  - a cloud container, 4 CPUs, 15 GB of memory, no GPU;
  - no `ollama`, `nvidia-smi` or `kaggle` command, and no Kaggle credentials.
- **The R4 check's task Python:** the pinned uv-managed CPython 3.12.13 with uv 0.13.10, installed through
  `harness.experiments.r4.pyruntime.prepare`. That module verified both versions. Both were installed in an isolated
  scratch folder (the system uv is 0.11.32 and was not used).
- **Model, Ollama and GPUs:** not used. The Kaggle cell checks Ollama 0.34.0, the three layer digests and 2 × T4
  before any run, and stops on any difference.

## 3. Runs executed and status

| Run | Task | Arm | Seed | Status |
|---|---|---|---|---|
| S1 | bd-move-02 | BASELINE_LSP | 501 | not executed: no GPU or model environment in this session |
| S2 | bd-move-02 | PRISM_GW_C | 501 | not executed: same reason |
| S3 | bd-move-05 | BASELINE_LSP | 501 | not executed: same reason |
| S4 | bd-move-05 | PRISM_GW_C | 501 | not executed: same reason |
| S5 | bd-delete-07 | PRISM_GW_C | 501 | not executed: same reason |
| S6 | bd-signature-07 | PRISM_GW_C | 501 | not executed: same reason |
| S7 | bd-move-05 | BASELINE_LSP | 502 | conditional; undecided |
| R4 | bd-delete-08 BASELINE_LSP 401, recorded final state | no model | — | **executed** (section 5) |

No retry, no substitution, and no other task, seed or arm was run.

## 4. Conditional S7 decision

Pending S3 and S4. The Kaggle cell applies the approved rule automatically. It searches the S3 and S4 transcripts for
the R3 challenge's opening text ("Done not yet accepted: the task's checks pass, but names used by code you moved or
changed"), runs S7 only if neither contains it, and records the decision in `smoke_status.json`.

## 5. R4 isolated validation

**Inputs:**
- the recorded final state of `bd-delete-08__BASELINE_LSP__401` (`reports/r4/breadth_shard7/final_state/`, read
  only): the final patch's sha256 matches its record, and the start patch is empty;
- the recorded parent `bf03239d…`, which is the task's.

**Replay:**
- a scratch worktree of a scratch werkzeug clone;
- the environment built by `PyEnv.setup()` on the pinned Python;
- then the recorded final patch applied.

The start tree and the final tree both equal the recorded hashes, and the tree was unchanged after the tests. Nothing
outside the recorded patch was applied.

**The approved check:** the same `run_tests` tool (`SharedTools._run_tests`), the same tree, the 600 s timeout, V2 first
and then V1.

| Pass | Result | Agent-visible text (start) |
|---|---|---|
| V2 (`timeout_feedback` on) | rc 1 in **13.4 s**: 24 passed, 3 failed (`test_server[reloader]`, `test_reloader_sys_path[stat]` and `[watchdog]`), 1 skipped. **No timeout** | `tests/test_serving.py: 24 passed, 3 failed, 1 skipped …` |
| V1 (off) | rc 124 at **600 s**, no results | `tests/test_serving.py: the test run produced no results (exit 124)` / `timeout after 600s: '..'` |

**V1 behaviour:** unchanged, with the same message form as the breadth record (`timeout after 600s: '..F......'` at
Kaggle). That part **PASSES**.

**V2's diagnostics (running test named, stack, stderr kept):** **not exercised**, because the V2 pass finished.

**Diagnosis (model-free, scratch, no code change):**
- **Why:** to tell whether V2 itself stops the hang, which would be a harness behaviour change, or whether the hang
  is intermittent.
- **How:** the exact `run_test` command was rebuilt for four variants (V1; plugin only; `faulthandler_timeout` only;
  V2 full), each run twice, interleaved, with a 150 s cutoff.

| Variant | Run 1 | Run 2 |
|---|---|---|
| V1 | hang (`'..'`) | hang (`'..F......'`) |
| plugin only | hang | hang |
| faulthandler only | hang, stack in stderr | hang, stack in stderr |
| V2 full | hang, stack in stderr | hang, stack in stderr |

**Conclusion:** the hang is **intermittent** and occurs with V2's command as well as V1's. The first V2 pass finishing
was a non-hanging occurrence, not a behaviour change caused by V2. With `faulthandler_timeout`, the dump appears in the
kept stderr. The running-test file and the agent-visible R4 text weren't checked in the diagnosis, because it bypassed
`SharedTools` and used a shorter cutoff.

**What I disclose:** this diagnosis was model-free, used scratch files only and changed no code. It went beyond the
literal two passes to rule out a V2 regression. It is **not** counted as the R4 check.

**What remains:** A12 needs one V2 pass through the approved path that hits the timeout. Two options, each a repeat
that rule 9 says needs your approval:
- **(a)** repeat the identical check here (about 10–20 minutes; given the diagnosis, very likely to hang);
- **(b)** enable `RUN_R4_ON_KAGGLE` in the Kaggle cell (off by default), where the breadth study's hang occurred.

## 6. A1–A13 acceptance matrix

| # | Criterion | Status | Evidence |
|---|---|---|---|
| A1 | runs complete with `harness_version: 2` | **NOT EXECUTED** | no runs |
| A2 | raw-template pre-flight | **NOT EXECUTED** | in the cell |
| A3 | BASELINE_LSP isolation | **NOT EXECUTED** | |
| A4 | recovery note rule | **NOT EXECUTED** | |
| A5 | refusal consistency | **NOT EXECUTED** | |
| A6 | `edit_lines` offered, parsed, validated | **NOT EXECUTED** | |
| A7 | refused edits categorised | **NOT EXECUTED** | |
| A8 | gateway resolved / possible / limits | **NOT EXECUTED** (limits: NOT EXERCISED by design) | |
| A9 | R7: bd-delete-07 start places = {`mysql.py:762` (definition), `mysql.py:767`, `doris.py:124`} (corrected 2026-12-03 before the runs; see the plan) | **NOT EXECUTED** (live) | |
| A10 | R3 challenge | **NOT EXECUTED** | |
| A11 | no refusal-caused `stall` | **NOT EXECUTED** | |
| A12 | R4: running test, stack, stderr; V1 unchanged | **INCONCLUSIVE:** V1 unchanged PASS; the V2 pass didn't hit the timeout | section 5 |
| A13 | output isolation and frozen artifacts unchanged | **PASS** (for what was executed) | section 11 |

"NOT EXECUTED" is not one of the four classes: it marks criteria whose runs haven't happened. Once the runs exist,
each will be classified PASS / FAIL / NOT EXERCISED / INCONCLUSIVE, with A1–A13 unchanged.

## 7. R1–R7 evidence at four levels

| Mechanism | Triggered | Correct | Consumed | Task resolved |
|---|---|---|---|---|
| R1, R2, R3, R5, R7 (live) | pending runs | pending | pending | pending |
| R4 | V2 pass: **no** (no timeout). Diagnosis: faulthandler dump present when the hang occurred | not assessable | n/a (no agent) | n/a |

## 8. L1–L4 metrics

Pending runs. The cell runs `guidance_metrics` on the output folder.

## 9. BASELINE_LSP fairness and isolation

Pending runs (A3).

## 10. Infrastructure and execution issues

1. **The blocking issue:** this session cannot run the approved model environment (no GPU, Ollama or Kaggle access).
   No other model, machine or configuration was substituted.
2. **Prepared for you:** `kaggle_harness_v2_smoke_cell.py` (scratch, not in the repository). Paste it into one cell of
   a new Kaggle notebook with GPU T4 × 2, Internet on, and the secret `GITHUB_TOKEN` (used for a read-only clone).
   - **Before any run, it checks:**
     - the commit `6518539d` and its trees, and a clean checkout;
     - the frozen task file sha256 and task-list sha256;
     - the pinned Python 3.12.13 and uv 0.13.10;
     - Ollama 0.34.0, the three model layer digests and 2 × T4;
     - the raw-template pre-flight.
     It stops on any difference.
   - **The runs:** S1–S6 through the direct runner with `--harness-version 2`, the frozen flags, turn cap 60 and
     budget 1,000,000. Then the S7 decision.
   - **After the runs:** `guidance_metrics`, `pyruntime check-records`, a sha256 manifest of every output and
     `harness_v2_smoke.tar.gz`.
   - **Safety rules:**
     - it never starts a run that already has output;
     - it never retries;
     - it pushes nothing.
   - **After the run:** give me the tarball and I'll complete this report.
3. **R4:** the hang is intermittent (section 5).
4. **A detail fixed in the cell before delivery:** the task-list hash is now computed the frozen way
   (`json.dumps(tasks, sort_keys=True)`, as `main_shards.list_sha`); it equals the frozen `ccd9641d…`.

## 11. Integrity verification

| Check | Result |
|---|---|
| repository HEAD | `6518539d443543fadc5f29716b86a0141149ffe7` (the approved commit) |
| `git status --porcelain` | empty (0 lines) |
| source-code changes | none |
| `tasks.json` file sha256 | `b4e4f4f4…d583fe4` = frozen `tasks_file_sha256` |
| task-list sha256 | `ccd9641d…` = frozen `tasks_sha256` |
| answer keys (`breadth/gold` tree) | `4f732d6c4f66fcc0fc82a075805ff88f0e19c7e6` = frozen `answer_keys_tree` |
| breadth outputs, scorer, analysis | `git diff e01b64bc HEAD -- reports harness/experiments/r4/breadth`: no change |
| pinned main cell | untouched (`kaggle/r4_breadth_main_cell.py`, sha256 `938c1aaa…`, not edited) |
| smoke outputs in frozen directories | none; everything is under the scratchpad (below) |

**Generated outputs:** made in the session scratchpad; the scripts and small result files are committed under `docs/harness_v2_smoke/` (the R4 check) and `kaggle/harness_v2_smoke/` (the Kaggle cell, which supersedes `kaggle_harness_v2_smoke_cell.py` listed below; that draft is not committed). The interpreter, uv and cache folders are not committed:

| File | Content |
|---|---|
| `HARNESS_V2_SMOKE_TEST_REPORT.md` | this report |
| `kaggle_harness_v2_smoke_cell.py` | the Kaggle cell for S1–S7 |
| `r4_check/r4_replay.py`, `r4_replay.log` | the approved R4 check and its log |
| `r4_check/out/r4_check.json` | the check's record (patch and tree checks, runtime, results) |
| `r4_check/out/v2_result.json` | V2 raw result |
| `r4_check/out/v2_agent_text.txt` | V2 agent-visible text |
| `r4_check/out/v1_result.json` | V1 raw result |
| `r4_check/out/v1_agent_text.txt` | V1 agent-visible text |
| `r4_check/r4_diag.py` | the diagnosis script |
| `r4_check/out/r4_diag.json` | the diagnosis results |
| `r4_check/python/`, `tools/`, `cache/` | the pinned interpreter, uv 0.13.10 and the uv cache (scratch) |

Both scratch worktrees were removed after use.

## 12. Untested behaviours, limitations and recommendations

- **Untested in this interim:** all live mechanisms (R1, R2, R3, R5 and R7 in the loop), L1–L4, and BASELINE_LSP
  isolation.
- **R4 lesson for the controlled study:** test hangs in this repository are intermittent. Any R4 measurement must
  record whether the condition occurred per run rather than assume it. A deterministic model-free R4 check (repeated
  until the hang occurs, with the count reported) is a better gate than a single pass.
- **Recommendations** (for a separate controlled-study design, not actions):
  - give the controlled study's runs the Kaggle cell's checks;
  - fix gaps G2–G4 before that study, so the R2 and R3 evidence is structured rather than parsed from text;
  - pre-register which mechanisms each task can exercise, using the offline survey (R2 limits exist in no breadth
    task).

**Decisions needed from you:**
1. Run the Kaggle cell for S1–S6/S7 and return the tarball.
2. Approve or decline one repeat of the R4 V2 pass: **(a)** here, or **(b)** on Kaggle via `RUN_R4_ON_KAGGLE`.
