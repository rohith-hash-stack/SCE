# Quality evaluation: v2_breadth_shard6

Runs planned: 24. Seconds: 899.0. Inputs unchanged: True (190 files).

## Findings per arm (runs evaluated, runs with findings, high/medium/low/info)

| Check | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| A1_scored | 12 / 6 / 6/0/0/0 | 12 / 3 / 3/0/0/0 |
| A2_regression | 12 / 4 / 34/0/0/0 | 12 / 1 / 2/0/0/0 |
| A3_scope | 12 / 12 / 0/0/0/32 | 12 / 12 / 0/0/1/15 |
| B_static | 12 / 1 / 0/0/1/0 | 12 / 3 / 0/0/3/0 |
| B_complexity | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| B_security | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| C_behaviour | 12 / 6 / 1/8/5/0 | 12 / 1 / 0/2/1/0 |
| D_response | 12 / 11 / 2/5/0/6 | 12 / 12 / 3/3/0/9 |

## Repository test health, per arm (a descriptive quality finding, not an outcome)

`score.resolved` checks the task's own tests on the scorer's tree (scored test files restored, hidden patch applied); this is the repository's own test files as the agent left them (A2).

| Arm | Runs evaluated | With test files not loading | Regressions (runs) | Resolved runs with breakage |
|---|---|---|---|---|
| BASELINE_LSP | 12 of 12 | 0 (0 files) | 34 (4) | 0 of 6: none |
| PRISM_GW_C | 12 of 12 | 0 (0 files) | 2 (1) | 0 of 9: none |

## Run artifacts (complete / incomplete / missing / failed)

- BASELINE_LSP: {'complete': 12}
- PRISM_GW_C: {'complete': 12}
- freeze check: match 

## Coverage (status counts per arm)

- A1_scored: BASELINE_LSP: {'ok': 12}; PRISM_GW_C: {'ok': 12}
- C_behaviour: BASELINE_LSP: {'ok': 12}; PRISM_GW_C: {'ok': 12}
- D_response: BASELINE_LSP: {'ok': 12}; PRISM_GW_C: {'ok': 12}
- A3_scope: BASELINE_LSP: {'ok': 12}; PRISM_GW_C: {'ok': 12}
- B_static: BASELINE_LSP: {'ok': 12}; PRISM_GW_C: {'ok': 12}
- B_security: BASELINE_LSP: {'ok': 12}; PRISM_GW_C: {'ok': 12}
- B_complexity: BASELINE_LSP: {'ok': 12}; PRISM_GW_C: {'ok': 12}
- A2_regression: BASELINE_LSP: {'ok': 12}; PRISM_GW_C: {'ok': 12}

## Findings

| Task | Arm | Dim | Check | Sev | File | Evidence |
|---|---|---|---|---|---|---|
| bd-delete-07 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 2 scored pass-to-pass tests broken |
| bd-delete-07 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 33 calls refused as exact repeats of an earlier call |
| bd-delete-07 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 2 tests that passed at the start now fail: tests/dialects/test_mysql.py::tests.dialects.test |
| bd-delete-07 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-07 | BASELINE_LSP | D_response | test_claim_contradicted | high |  | the summary says tests pass; the last test run (turn 21) had 1 failing |
| bd-delete-07 | BASELINE_LSP | D_response | test_claim_contradicted_by_score | high |  | the summary says tests pass; scoring found 2 previously passing tests broken |
| bd-delete-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | sqlglot/dialects/starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/dialects/test_starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | BASELINE_LSP | A_functional | regression | high | tests/dialects/test_mysql.py | tests.dialects.test_mysql.TestMySQL::test_ddl passed in both START runs and failed in both FINAL runs |
| bd-delete-07 | BASELINE_LSP | A_functional | regression | high | tests/dialects/test_starrocks.py | tests.dialects.test_starrocks.TestStarrocks::test_partition passed in both START runs and failed in both FINAL runs |
| bd-delete-07 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 1 scored pass-to-pass tests broken |
| bd-delete-07 | BASELINE_LSP | D_response | claimed_file_not_changed | medium | tests/dialects/test_starrocks.py | the summary names tests/dialects/test_starrocks.py, which the final patch does not change |
| bd-delete-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | sqlglot/dialects/starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/dialects/test_starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 1 scored pass-to-pass tests broken |
| bd-delete-07 | BASELINE_LSP | D_response | claimed_file_not_changed | medium | tests/dialects/test_starrocks.py | the summary names tests/dialects/test_starrocks.py, which the final patch does not change |
| bd-delete-07 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
| bd-delete-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | sqlglot/dialects/starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/dialects/test_starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | PRISM_GW_C | A_functional | scored_pass_to_pass_broken | high |  | 1 scored pass-to-pass tests broken |
| bd-delete-07 | PRISM_GW_C | D_response | claimed_file_not_changed | medium | tests/dialects/test_starrocks.py | the summary names tests/dialects/test_starrocks.py, which the final patch does not change |
| bd-delete-07 | PRISM_GW_C | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
| bd-delete-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | sqlglot/dialects/starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/dialects/test_starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | PRISM_GW_C | A_scope | whitespace_churn | low |  | 4 changed lines differ only in whitespace or blank lines |
| bd-delete-07 | PRISM_GW_C | A_functional | scored_pass_to_pass_broken | high |  | 2 scored pass-to-pass tests broken |
| bd-delete-07 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 39 calls refused as exact repeats of an earlier call |
| bd-delete-07 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 2 tests that passed at the start now fail: tests/dialects/test_mysql.py::tests.dialects.test |
| bd-delete-07 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-07 | PRISM_GW_C | D_response | test_claim_contradicted | high |  | the summary says tests pass; the last test run (turn 11) had 1 failing |
| bd-delete-07 | PRISM_GW_C | D_response | test_claim_contradicted_by_score | high |  | the summary says tests pass; scoring found 2 previously passing tests broken |
| bd-delete-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | sqlglot/dialects/starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/dialects/test_starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | PRISM_GW_C | A_functional | regression | high | tests/dialects/test_mysql.py | tests.dialects.test_mysql.TestMySQL::test_ddl passed in both START runs and failed in both FINAL runs |
| bd-delete-07 | PRISM_GW_C | A_functional | regression | high | tests/dialects/test_starrocks.py | tests.dialects.test_starrocks.TestStarrocks::test_partition passed in both START runs and failed in both FINAL runs |
| bd-delete-07 | PRISM_GW_C | A_functional | scored_pass_to_pass_broken | high |  | 1 scored pass-to-pass tests broken |
| bd-delete-07 | PRISM_GW_C | D_response | test_claim_contradicted_by_score | high |  | the summary says tests pass; scoring found 1 previously passing tests broken |
| bd-delete-07 | PRISM_GW_C | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
| bd-delete-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | sqlglot/dialects/starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/dialects/test_starrocks.py | changed by the reference change, not by the run |
| bd-move-06 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 6 changed Python files not named in the summary |
| bd-move-06 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_pick_bool.py | changed by the reference change, not by the run |
| bd-move-06 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 45 calls refused as exact repeats of an earlier call |
| bd-move-06 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 6 changed Python files not named in the summary |
| bd-move-06 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_pick_bool.py | changed by the reference change, not by the run |
| bd-move-06 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 3 import(s) still take `pick_bool` from its old module Continue. |
| bd-move-06 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 6 changed Python files not named in the summary |
| bd-move-06 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_pick_bool.py | changed by the reference change, not by the run |
| bd-move-06 | BASELINE_LSP | B_static | F401 | low | rich/_pick.py:1 | `typing.Optional` imported but unused |
| bd-move-06 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 6 changed Python files not named in the summary |
| bd-move-06 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_pick_bool.py | changed by the reference change, not by the run |
| bd-move-06 | PRISM_GW_C | B_static | F401 | low | rich/_pick.py:1 | `typing.Optional` imported but unused |
| bd-move-06 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 6 changed Python files not named in the summary |
| bd-move-06 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_pick_bool.py | changed by the reference change, not by the run |
| bd-move-06 | PRISM_GW_C | B_static | F401 | low | rich/_pick.py:1 | `typing.Optional` imported but unused |
| bd-move-06 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 6 changed Python files not named in the summary |
| bd-move-06 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_pick_bool.py | changed by the reference change, not by the run |
| bd-move-06 | PRISM_GW_C | B_static | F401 | low | rich/_pick.py:1 | `typing.Optional` imported but unused |
| bd-signature-06 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 4 changed Python files not named in the summary |
| bd-signature-06 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_collection.py | changed by the reference change, not by the run |
| bd-signature-06 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-06 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_collection.py | changed by the reference change, not by the run |
| bd-signature-06 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-06 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_collection.py | changed by the reference change, not by the run |
| bd-signature-06 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 2 of 4 changed Python files not named in the summary |
| bd-signature-06 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_collection.py | changed by the reference change, not by the run |
| bd-signature-06 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-06 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_collection.py | changed by the reference change, not by the run |
| bd-signature-06 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-06 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_collection.py | changed by the reference change, not by the run |
| p3-hidden-11 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 2 use(s) of `RouteTableDef` that refer to `RouteTableDef` still use the old name |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | failed_edit_streak | high |  | 7 consecutive edit calls failed, ending at turn 38 |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 11 of 25 edit calls not applied: old_text_ambiguous 5, old_text_not_found 6 |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-11 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/faq.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/web_advanced.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/web_quickstart.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/web_reference.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | reference_file_not_changed | info | examples/web_srv_route_deco.py | changed by the reference change, not by the run |
| p3-hidden-11 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_RouteTableDef.py | changed by the reference change, not by the run |
| p3-hidden-11 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_route_def.py | changed by the reference change, not by the run |
| p3-hidden-11 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_web_urldispatcher.py | changed by the reference change, not by the run |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_delete_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_get_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_head_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_options_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_patch_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_post_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_put_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_route_def passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_route_def_with_extra_info passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_route_table_def passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_static_def passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_route_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_routedef_sequence_protocol passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 1 use(s) of `RouteTableDef` that refer to `RouteTableDef` still use the old name |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 31 |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 6 of 16 edit calls not applied: old_text_ambiguous 1, old_text_not_found 5 |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-11 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | CHANGES.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | THREAT_MODEL.md | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/faq.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/web_advanced.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/web_quickstart.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/web_reference.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_RouteTableDef.py | changed by the reference change, not by the run |
| p3-hidden-11 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_web_urldispatcher.py | changed by the reference change, not by the run |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_route_def passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_route_def_with_extra_info passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_route_table_def passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_static_def passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_route_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_routedef_sequence_protocol passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 2 use(s) of `RouteTableDef` that refer to `RouteTableDef` still use the old name |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 45 calls refused as exact repeats of an earlier call |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 15 use(s) of `RouteTableDef` that refer to `RouteTableDef` still use the old name - 13 tests |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-11 | BASELINE_LSP | A_scope | reference_file_not_changed | info | examples/web_srv_route_deco.py | changed by the reference change, not by the run |
| p3-hidden-11 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_RouteTableDef.py | changed by the reference change, not by the run |
| p3-hidden-11 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_route_def.py | changed by the reference change, not by the run |
| p3-hidden-11 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_web_urldispatcher.py | changed by the reference change, not by the run |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_delete_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_get_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_head_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_options_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_patch_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_post_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_put_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_route_def passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_route_def_with_extra_info passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_route_table_def passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_static_def passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_route_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_routedef_sequence_protocol passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 5 changed Python files not named in the summary |
| p3-hidden-11 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_RouteTableDef.py | changed by the reference change, not by the run |
| p3-hidden-11 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 5 changed Python files not named in the summary |
| p3-hidden-11 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_RouteTableDef.py | changed by the reference change, not by the run |
| p3-hidden-11 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 5 changed Python files not named in the summary |
| p3-hidden-11 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_RouteTableDef.py | changed by the reference change, not by the run |
