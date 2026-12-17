# Delete ablation: dry-run checks on the Kaggle cell

**Cell:** `kaggle/r4_delete_ablation_cell.py`, pinned to commit `8cfe0951`. Its code trees are `aa300ac0`'s:
- src `e42685ce`
- harness `3c147bb2`

**Plan:** `plan.json` sha `d63a1f23…`.

**Config sha:** `247b2f66…`.

No GPU and no Kaggle job were used. Every check below ran locally against the pinned commit.

| # | Check | Result |
|---|---|---|
| 0 | The cell parses | ok |
| 1 | The pinned commit is on `origin/feature/option3-contract-axis`; its `src` and `harness` trees are the cell's; `plan.json` and `tasks_v4.json` at the pin have the cell's sha256 | all ok |
| 2 | The config sha computed by the cell equals the pinned `STUDY_CONFIG_SHA` (the same for both shards) | ok (`247b2f664350…`) |
| 3 | The cell's own gate and task/plan checks, run on a worktree of the pin, with `SHARD_ID` = None, 0, 1, 2, 3 | None, 0 and 3 abort ("set SHARD_ID to one of (1, 2)"). Shard 1: 20 runs, 10 blocks, first block bd-delete-03/906 (PRISM_GW_P → BASELINE_LSP). Shard 2: 22 runs, 11 blocks, first block bd-delete-01/904 (BASELINE_LSP → PRISM_GW_P). The arm order alternates within each shard. |
| 4 | The two shards together | 42 distinct runs = 7 Delete tasks × seeds 904–906 × 2 arms; 10 of 21 blocks start with PRISM_GW_P |
| 5 | A changed config (arm PRISM_GW_N in place of PRISM_GW_P) | the cell aborts on the config sha before doing anything |
| 6 | Raw-template pre-flight cases at the pin | BASELINE_LSP and PRISM_GW_P, 2 cases each. PRISM_GW_P's messages and system prompt are byte-identical to PRISM_GW_N's (checked separately). |
| 7 | Arm wiring at the pin | `PRISM_GW_P` is in `loop.ARMS`, `GW_ARMS`, `MENU_ARMS` and `runner.HISTORY_ARMS`; `run_task` calls `delete_packet_gateway`; the runner's command line accepts it |
| 8 | End to end, without a model | bd-delete-06/904 was run through `runner.run_task` with arm `PRISM_GW_P` and a scripted model replaying the confirmation run's replies: 13/13 turns, `version` PRISM_GW_P, end `done`, Delete packet at turn 7 (trigger `call site`) |
| 9 | `analysis.py` on simulated results | Shards 1–2 were built from the confirmation study's Delete runs, PRISM_GW_N copied as PRISM_GW_P. Integrity ok, verdict UNCLEAR (R_P 13, R_B 15, R_N 13), the cell table filled, mechanism 0/21. That 0/21 is expected: those logs predate the packet. |

**Not checked offline** (they need Kaggle):
- the GPU check;
- the Ollama version and the model layers;
- the uv-managed Python;
- the pre-flight against the live model;
- the push.

These are the confirmation study's code, unchanged.

**Expected time:** about 4.7 h (shard 1) and 4.6 h (shard 2), plus 20–30 min of set-up each. The estimate uses the confirmation study's times on the same cells, with PRISM_GW_N as the proxy for PRISM_GW_P.

## Full test suite on the pinned code

**First run:** `pytest -n 4 tests`, 1 h 21 min: 3,854 passed, 4 failed, 62 skipped, 17 xfailed.

| Failure | Cause | Now |
|---|---|---|
| `test_prism_history.py::test_runner_constructs_the_snapshot_in_the_prism_arms_only` | **Real, caused by this change.** The test pins the tuple of PRISM arms that build the deletion-history snapshot, and `PRISM_GW_P` is now in it. | Test updated, passes. Only `tests/` changed: the pinned `src` and `harness` trees, and so the cell's pin, are unaffected. |
| `test_nlq_p1.py::test_planned_run_on_the_gold_set` | Its worker was killed for lack of memory (4 workers). | Passes when run alone (with the whole of `test_prism_history.py`: 18 passed, 1 xfailed). |
| `test_index_cache_consistency.py::test_cache_write_then_cache_hit_matches_fresh_build` | Its worker was killed for lack of memory. | Passes when run alone. |
| `test_index_cache_decorated_parity.py::test_real_django_decorated_symbol_survives_warm_rebuild` | Known flaky; it also failed in the PRISM_GW_N full suite (`LOOPFIX_VERIFY.md`). | Unrelated to this change. |
