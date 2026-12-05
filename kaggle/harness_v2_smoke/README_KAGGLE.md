# Harness V2 smoke test on Kaggle: how to run it

**What runs:**
- S1–S6;
- S7 only if neither S3 nor S4 shows the R3 binding challenge (decided by the cell);
- one model-free R4 V2 repeat on the recorded `bd-delete-08` final state.

Nothing else. Not breadth-study data. Results are pushed to `reports/harness_v2_smoke/` on the branch. The breadth study's INCONCLUSIVE verdict is unchanged.

## 1. Files

| File | Use |
|---|---|
| **`harness_v2_smoke_cell.py`** | **the only file you upload or paste**: one self-contained Kaggle cell |
| `smoke_evidence.py` | the evidence extractor (already embedded verbatim in the cell; kept separately for offline review) |
| `cell_header.py`, `cell_main.py`, `build_cell.py` | the cell's sources; `python build_cell.py` rebuilds the cell |
| `validation/` | the local validations (section 7) and their outputs |
| `HARNESS_V2_SMOKE_TEST_REPORT_TEMPLATE.md` | the report to fill from the archive |

The plan, the interim report and the first R4 check's evidence are in `docs/harness_v2_smoke/`.

## 2. Kaggle settings (once)

1. **Create a new notebook.** Do not reuse the breadth-study notebooks or the pinned main cell.
2. **Session options → Accelerator: GPU T4 x2.** The cell stops unless it sees exactly two T4s.
3. **Session options → Internet: On.** Phone verification is required for internet.
4. **Add-ons → Secrets → Add secret:**
   - name `GITHUB_TOKEN`;
   - value: a GitHub token of the `rohith-hash-stack` account with **read and write (contents)** access to the SCE
     repository: the cell pushes its results to the branch;
   - **tick the checkbox to attach it to this notebook**.

   The cell reads it through `kaggle_secrets`. It is never printed, placed in a URL or command, or written to disk:
   git gets it through environment-only configuration. The archive is scanned for it before packing.
5. **Persistence:** none needed. Outputs go to `/kaggle/working/`.

## 3. Manual execution sequence

1. Open the notebook with the settings above.
2. Paste the **whole** `harness_v2_smoke_cell.py` into **one** code cell. Edit nothing.
3. Run the cell. The steps print `[ok]` or `[FAIL]` lines:

   | Step | What | Stops if |
   |---|---|---|
   | [1] | 2 × T4, internet, `GITHUB_TOKEN` present, token belongs to `rohith-hash-stack` | any differs |
   | [2] | clone; commit `6518539d443543fadc5f29716b86a0141149ffe7`, `src` and `harness` trees, clean checkout; frozen task-file sha256, task-list sha256 and answer-key tree | any differs |
   | [3] | packages; uv 0.13.10 and CPython 3.12.13 (`pyruntime.prepare`, which verifies both) | not pinned |
   | [3b] | the Qwen2.5 tokenizer the runner needs (`R3_TOKENIZER`): the breadth cell's npm tarball, sha256 `c0382117…` | sha differs |
   | [4] | Ollama 0.34.0 served; model pulled; its three layer digests equal the frozen ones | any differs |
   | [5] | the raw-tool pre-flight (`raw_preflight`, both arms) | exit ≠ 0 |
   | [6] | S1 → S6 (each ~5–15 min); the S7 decision; S7 if due | Ollama not answering before a run (no run is started) |
   | [7] | R4: one V2 pass on `tests/test_serving.py` (~15 min if it hangs) | — |
   | [8] | evidence, L1–L4, per-run Python check, integrity, manifest, archive | — |

4. **Expected time:** 2–3 hours, including 20–40 minutes of setup and model download.
5. **Pushes to GitHub (user decision, replacing "Kaggle only"):** results go to branch
   `feature/option3-contract-axis` under **`reports/harness_v2_smoke/`** only:
   - once after the setup checks pass;
   - every 15 minutes while a run is in progress;
   - after each run and after the R4 repeat;
   - at the end, or when the cell stops on a failed check.

   Before every push, the cell checks that only files under `reports/harness_v2_smoke/` are staged, and refuses the
   push otherwise. Files containing the token are never pushed. A rejected push (the branch moved) is fetched and
   pushed again on top; a run is never retried.
6. **If the session is cut or the cell stops:** run the same cell again, in this or a **new** session.
   - It first restores `reports/harness_v2_smoke/` from the branch, never overwriting files the session already has.
   - A run with **any** existing output, restored or local, is **skipped**: never re-run, never overwritten.
   - A run that was cut mid-way therefore stays incomplete (its last checkpoint) and is reported as such. No automatic
     retry ever happens.
   - **The one approved exception** (user decision after the first Kaggle session, where all six runs failed before
     the model loop because this cell lacked the tokenizer step): a run whose **only** output is an error record from
     a stage **before the model loop** (`start state`, `environment`, `index`, `injection`, `snapshot`, `gateway`) and
     that was **never re-run** is handed back to the runner **once**. The runner moves the failed attempt to
     `runs/attempts/<run>.1/` (its own rule, `attempts.prepare`: `rerun`), so nothing is overwritten or lost. A run
     that reached the loop, or was already re-run once, is always skipped.
7. Every stop still writes `smoke_status.json` (`stopped`, `problems`) and the archive, and pushes them, so the cause
   can be reviewed.

## 4. Expected output structure

```
/kaggle/working/harness_v2_smoke.tar.gz        <- download this
/kaggle/working/harness_v2_smoke/
  NOT_BREADTH_DATA.txt
  smoke_status.json          setup checks (ok/detail), per-run rc and time, S7 decision, R4 summary, integrity, problems
  environment.json           commit, trees, model, layer digests, Ollama, GPUs, Python runtime, flags, turn cap, budget
  python_runtime.json        the verified pinned runtime (uv 0.13.10, CPython 3.12.13)
  preflight.json             the raw-tool pre-flight
  MANIFEST.json              every file: sha256 and bytes; files removed for containing a secret (should be none)
  tasks/<task>.json          copies of the frozen task definitions (the task file itself is only read)
  runs/                      the runner's outputs, one set per run:
    <task>__<arm>__<seed>.json        summary (harness_version: 2, recovery, gateway: places, start_places)
    <task>__<arm>__<seed>.jsonl       turn log
    <task>__<arm>__<seed>.score.json  the unchanged scorer
    final_state/<run>.env.json|.final.json|.final.patch|.start.patch
  logs/                      setup.log, preflight.log, ollama.log, S1_<run>.log ... S7_<run>.log, r4.log,
                             guidance_metrics.log, python_check_records.log
  r4_repeat/                 r4_repeat.json (timed_out, running_test, stack, trees), v2_result.json, v2_agent_text.txt
  evidence/                  evidence.json (per run, every R1-R7 fact), evidence_summary.md, guidance_metrics.json
```

The archive holds no repository checkout, no model, no interpreter and no environment files. Secrets are scanned for
and removed if found (the manifest lists any removal).

## 5. Download

When the cell prints `=== DONE ===`, the results are on the branch: `git pull` and look in
`reports/harness_v2_smoke/`, or just tell me the run finished and I will fetch them. The same files are also in
`/kaggle/working/harness_v2_smoke.tar.gz` (Output panel) as a backup. The archive itself is not pushed.
**Save Version → Save & Run All (Commit)** is recommended: it runs in the background, even with the browser closed.

## 6. What the cell guarantees (by construction)

- **The approved configuration only:**
  - `--harness-version 2` on every run;
  - the direct runner (`python -B -m harness.experiments.r3.runner TASK ARM SEED --clone --out --cache --base-url
    --turn-cap 60` plus the frozen flags `--model devstral-small-2:24b-instruct-2512-q4_K_M --ledger --phase1
    --raw-tools --feedback --guards --edit-fix --gateway-families --record-final`);
  - `R3_BUDGET_TOKENS=1000000`;
  - seeds 501, and 502 for S7.
- **No substitution:** every pinned value is checked, and the cell stops on any difference.
- **No retries or overwrites:** a run with existing output is skipped, and the R4 repeat is skipped if
  `r4_repeat.json` exists.
- **Read-only code checkout:** the checkout at `6518539d` is never changed. Pushes go through a separate worktree and
  commit only `reports/harness_v2_smoke/` (refused otherwise). The integrity check records the checkout's
  `git status`, new files under `reports/` and `harness/experiments/r4/breadth/`, and the frozen hashes.
- **R4 is isolated:** its outputs are in `r4_repeat/`, its worktree is in `/tmp`, and it is removed afterwards.

## 7. Validated locally (no model, no Kaggle, no runs)

| # | Check | Result |
|---|---|---|
| 1 | The cell parses; the evidence module is embedded verbatim; no token-like literal in the source | pass |
| 2 | pyflakes: no undefined names (one harmless duplicate `import sys`) | pass |
| 3 | The commit, `src` and `harness` trees in the cell equal `git rev-parse` at `6518539d` | pass |
| 4 | The frozen task-file sha256, task-list sha256 (`json.dumps(tasks, sort_keys=True)`, as `main_shards.list_sha`) and answer-key tree equal `MAIN_FREEZE_PACKAGE.json` | pass |
| 5 | The model, Ollama version, layer digests, Ollama settings, flags, turn cap and budget equal the frozen main cell's | pass (copied, compared) |
| 6 | The runner, `raw_preflight`, `pyruntime` (`prepare`, `check-records`) and `guidance_metrics` command lines match their argparse definitions at `6518539d` | pass |
| 7 | Sandbox test of the cell's own functions (`validation/test_cell_logic.py`): redaction; skip-existing (no run started); S7 input (challenge, no challenge, missing log = undecidable, so S7 is not run); integrity on the real checkout (HEAD approved, porcelain empty, no new files in reports/breadth, frozen hashes); secret-containing file removed and not archived; manifest; archive | 11 / 11 pass |
| 8 | Evidence extractor on 24 recorded **V1** breadth runs (read-only): turn-1 prompt rebuilt exactly (24 / 24 `prompt_sha` match with the V1 prompt, 0 with V2); V1's refusal wording and uncategorised edit failures detected; BASELINE_LSP isolation 0 hits; Python 3.12.13 read from every run | pass |
| 9 | Evidence extractor on a **synthetic** V2-shaped log (`validation/test_evidence_v2_shape.py`; clearly not a run): every branch (V2 prompt verified, edit_lines offered, re-show once, recovery note, `[stale]` edit_lines refusal with no file change, R3 challenge with finding, next actions and accepted second done, R2 possible and limits counts, resolved wording, stall-on-refusal, isolation) | 13 / 13 pass |
| 9b | Push and restore (`validation/test_push_restore.py`) against a throwaway local bare repository (never GitHub): only `reports/harness_v2_smoke/` committed, the frozen file untouched; a secret-containing file never pushed; a push after the branch moved lands on top and keeps the other commit; "nothing new" handled; a new session restores without overwriting its own files, keeps the earlier status under its own name, and skips the restored run | 13 / 13 pass |
| 9c | The re-run rule (`validation/test_rerun_rule.py`): an index-stage error alone is re-run once; a loop or scoring error, a turn log, a final-state record or an earlier re-run each block it | 8 / 8 pass |
| 9d | The tokenizer: downloaded from the same URL, sha256 equal to the frozen value, extracted at `package/models/tokenizer.json`, opened by `tokenizers.Tokenizer.from_file` (as `ToolLayer`) | pass |
| 10 | The R4 path (`PyEnv` + `SharedTools._run_tests` on the replayed tree with the pinned Python) | executed earlier in the cloud container (the approved first R4 check) |
| 11 | Repository after all of the above | `6518539d`, `git status` empty |

**Not validated locally (needs Kaggle):**
- the GPU, Ollama and model pull;
- the `kaggle_secrets` read;
- git authentication through environment configuration against the private repository (clone and push);
- the runs themselves.

## 8. Known limits of the evidence (documented, not fixed: code changes are out of scope)

- **Partial logs:** the turn log keeps only the first 300 characters of each tool output, and the full prompts are not
  logged (`record_full` has no CLI flag). The extractor proves the turn-1 system prompt exactly through `prompt_sha`.
  Later gateway text and full outputs are visible only in their first 300 characters, and the BASELINE_LSP isolation
  scan covers what is logged.
- **R2 counts** come from the per-turn gateway records (`possible_open`, `limits`), which are structured.
- **R3 findings** come from the gate message (≤ 1,500 characters).
- **G2:** the pre-flight checks the V1 tool list only. The first real `edit_lines` call is the parsing test.
- **A11 may be NOT EXERCISED:** in the recorded V1 `bd-move-02` PRISM_GW_C runs the gateway never issued `stall`, on
  refusals or otherwise. The plan's sentence "the gateway's stall fired on every refusal in V1" holds for other tasks
  (e.g. `bd-delete-01`), not this one.
