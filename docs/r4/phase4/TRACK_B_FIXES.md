# Track B: post-sweep fixes (branch `track-b/post-sweep-fixes`, from `01debb68`)

All work here is 0-GPU: unit tests plus offline replay of the logged `sweep_v2_final` runs. Every change that alters
what an agent sees is behind a switch that is **off by default**, so the pinned PRISM_GW_U and BASE_IDE are unchanged.
The sweep cells still refuse any checkout whose `src/` / `harness/` trees differ from their pins, so no sweep can run
this code by accident. The audits are in `reports/.../sweep_v2_analysis/PATCH_QUALITY.md` and `ROOT_CAUSE_132.md`.

| # | Change | Where | Switch (default) |
|---|---|---|---|
| 1 | Check 4: gate messages timed to their `done` call | `smoke_audit.retime_gate_texts` | none (audit only) |
| 2 | Family gateway started on the pre-edit text | `UGateway` | `pre_edit_start` (False) |
| 3 | Note a new package that shadows a same-named module | `post_edit_checks.package_shadow`, `UGateway` | `package_shadow_check` (False) |
| 4 | Finish signal | `finish_signal.py`, `UGateway`, `NeutralFinishGateway`, `phase_b.run` | `finish_signal` (None) |
| 5 | Newly introduced F401 / F822 note | `post_edit_checks.new_hygiene_issues`, `UGateway` | `hygiene_guard` (False) |

## 1. Check 4 (audit only)

- **The bug.** The harness log's turn counter moves only inside the gateway wrapper, so every BASE_IDE gate message was
  logged at turn 0.
- **The fix.** The audit now gives each gate message the turn of the `done` call that received it, matched in order.
- **Result.** Re-audit of all 432 runs: Check 4 passes on every seed. `bd-move-01-na` and `v2-move-15` BASE 912
  clear. No real leak. Check 5's only flag is still `v2-delete-11` PRISM 912, fixed by switch 2.

## 2. `pre_edit_start`

- **The bug.**
  - At turn 18 of `v2-delete-11` PRISM 912, an edit removed the `cleanup_group` line from `resolve_dependency`'s
    multi-line header, with the wrong indentation.
  - It was applied with the harness's whitespace fix, so the change was found only after the edit.
  - The signature gateway was then started on the post-edit file, where `cleanup_group` is no longer positional, so
    it logged `target_unresolved`.
- **The fix.** The family gateway reads the committing edit's pre-edit text while it starts, as the module doc already
  described.
- **Real replay** on a litestar clone (`gateway_replay --fixes [--pre-edit-start] --until 19`):
  - switch off: `target_unresolved`, as logged;
  - switch on: `resolve_dependency` committed as a signature target at turn 18.
- **Parity.** 4 other litestar PRISM runs were replayed in full with the switch off and on: `v2-delete-11` 911 / 913,
  `v2-move-07` 912 and `v2-rename-11` 912.
  - Off and on give the same targets and the same blocks.
  - The switch-off replay matches the targets the sweep logged.
  - A run through all 18 litestar PRISM runs exceeded its 50-minute limit before writing output.

## 3. `package_shadow_check`

- **The bug.** `bd-move-08-na` was not a missing re-export. Both PRISM runs (and BASE 911) created
  `sqlglot/transforms/__init__.py`, empty, next to `sqlglot/transforms.py`. Python imports the package, so every
  `from sqlglot.transforms import …` broke with an `ImportError`.
- **Re-exports are already tracked.** The move gateway already lists `from .old import name` in a package
  `__init__.py` as a place; a test now pins that.
- **Offline scan** of all 432 final patches: the check fires on exactly those 3 runs, all failures, and on no other
  run.

## 4. `finish_signal`

- **The message.** "Note: <why>. If your change is complete, run the tests and then call `done`; if not, continue."
  It is sent at most twice per run and never after a `done`.
- **Fair trigger for both arms: `settle`.** It needs at least 1 applied edit of a non-scratch file, then 5 turns with
  no applied edit. It reads only the loop's own record of tool calls, so it is identical for BASE_IDE
  (`NeutralFinishGateway`) and PRISM_GW_U (`UGateway(finish_signal="settle")`).
- **PRISM-only trigger: `places`.** It fires when every committed target has 0 pending places. Using it on PRISM only
  confounds an A/B; it belongs to the PRISM treatment.
- **Delivery.** `harness/experiments/r3` is frozen, so the note goes through the gateway `status()` tail the loop
  already shows each turn. Side effect: giving BASE a gateway makes the loop strip a `confirm` argument from tool calls.

**Offline replay** (counterfactual only up to the fire). "At a ready state" means no applied edit followed the fire
and the final state passes both the hidden tests and the structural check.

| | BASE, settle | PRISM, settle | PRISM, places |
|---|---|---|---|
| Runs fired / 216 | 88 | 65 | 156 |
| Fired at a ready state in an unresolved run (would unlock) | **8** (of the 11 ready turn-cap runs) | **8** (7 of the 10 ready) | 3 |
| Fired at an incomplete final state (false trigger; the run failed anyway) | 21 | 22 | 34 |
| Fired before further needed edits in a run that resolved (early-stop risk) | 11 | 6 | **24** |
| Mean first fire turn | 34 | 33 | 22 |

- **Use `settle` in both arms.** `places` fires too early: every tracked place is done long before the tests pass.
- **`v2-delete-12`** (0 / 6 in the sweep): `settle` fires at a ready state in 5 of its 6 runs.
- **The done gate still protects.** A nudged `done` on a failing state is still checked by the neutral done gate.

## 5. `hygiene_guard`

- **What it reports.** New F401 outside `__init__.py`, and F822, compared with the file before the run's first edit.
- **Skipped.** Pre-existing issues (matched by code and name), re-exports (`x as x`, `__all__`, `__init__.py` F401),
  modules with a module-level `__getattr__`, and implicit submodules.
- **F822 in `__init__.py`** is checked directly: pyflakes, like ruff outside preview, skips it.
- **Offline, all 131 passing runs.** It flags exactly the runs ruff flags: 25 / 25 BASE and 40 / 40 PRISM, with
  0 extra, 0 missed and the same files.

## Deferred

- **A delete-family reminder** for the runs whose tests pass but whose target is still defined (`v2-delete-23`,
  `bd-delete-03`, `v2-delete-22`, `bd-delete-04`, `v2-delete-20`) needs its own commit and design.
  - Anything that names the target leaks it in a no-anchor study.
  - A neutral form ("a definition your edits emptied or stopped using is still defined") has no trigger in the logs
    yet, and these runs' tests pass, so only the structural check would back it.
- **`derived_checks.module_names`** strips only `src.` / `lib.`, so it misses layouts such as `pydantic_ai_slim/`
  (`v2-move-12`: 0 sites). That is scoring code of the pinned sweep, left as is; fix it before any re-scoring.
