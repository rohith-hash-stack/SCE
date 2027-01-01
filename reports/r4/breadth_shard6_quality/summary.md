# Quality evaluation: breadth_shard6

Runs planned: 24. Seconds: 1100.5. Inputs unchanged: True (190 files).

## Findings per arm (runs evaluated, runs with findings, high/medium/low/info)

| Check | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| A1_scored | 12 / 5 / 5/0/0/0 | 12 / 3 / 3/0/0/0 |
| A2_regression | 12 / 4 / 17/0/0/0 | 12 / 0 / 0/0/0/0 |
| A3_scope | 12 / 12 / 0/0/1/33 | 12 / 12 / 0/0/0/18 |
| B_static | 12 / 3 / 0/0/6/0 | 12 / 3 / 0/0/3/0 |
| B_complexity | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| B_security | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| C_behaviour | 12 / 6 / 0/9/7/0 | 12 / 5 / 0/1/6/0 |
| D_response | 12 / 12 / 1/5/0/7 | 12 / 12 / 1/2/0/9 |

## Repository test health, per arm (a descriptive quality finding, not an outcome)

`score.resolved` checks the task's own tests on the scorer's tree (scored test files restored, hidden patch applied); this is the repository's own test files as the agent left them (A2).

| Arm | Runs evaluated | With test files not loading | Regressions (runs) | Resolved runs with breakage |
|---|---|---|---|---|
| BASELINE_LSP | 12 of 12 | 0 (0 files) | 17 (4) | 0 of 6: none |
| PRISM_GW_C | 12 of 12 | 0 (0 files) | 0 (0) | 0 of 9: none |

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
| bd-delete-07 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 1 scored pass-to-pass tests broken |
| bd-delete-07 | BASELINE_LSP | D_response | test_claim_contradicted_by_score | high |  | the summary says tests pass; scoring found 1 previously passing tests broken |
| bd-delete-07 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
| bd-delete-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | sqlglot/dialects/starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/dialects/test_starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | BASELINE_LSP | A_scope | whitespace_churn | low |  | 2 changed lines differ only in whitespace or blank lines |
| bd-delete-07 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 2 scored pass-to-pass tests broken |
| bd-delete-07 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 31 calls refused as exact repeats of an earlier call |
| bd-delete-07 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 2 tests that passed at the start now fail: tests/dialects/test_mysql.py::tests.dialects.test |
| bd-delete-07 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-07 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 2 changed Python files not named in the summary |
| bd-delete-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | sqlglot/dialects/starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/dialects/test_starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | BASELINE_LSP | A_functional | regression | high | tests/dialects/test_mysql.py | tests.dialects.test_mysql.TestMySQL::test_ddl passed in both START runs and failed in both FINAL runs |
| bd-delete-07 | BASELINE_LSP | A_functional | regression | high | tests/dialects/test_starrocks.py | tests.dialects.test_starrocks.TestStarrocks::test_partition passed in both START runs and failed in both FINAL runs |
| bd-delete-07 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 2 scored pass-to-pass tests broken |
| bd-delete-07 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 37 calls refused as exact repeats of an earlier call |
| bd-delete-07 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 2 tests that passed at the start now fail: tests/dialects/test_mysql.py::tests.dialects.test |
| bd-delete-07 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-07 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
| bd-delete-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | sqlglot/dialects/starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/dialects/test_starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | BASELINE_LSP | A_functional | regression | high | tests/dialects/test_mysql.py | tests.dialects.test_mysql.TestMySQL::test_ddl passed in both START runs and failed in both FINAL runs |
| bd-delete-07 | BASELINE_LSP | A_functional | regression | high | tests/dialects/test_starrocks.py | tests.dialects.test_starrocks.TestStarrocks::test_partition passed in both START runs and failed in both FINAL runs |
| bd-delete-07 | PRISM_GW_C | A_functional | scored_pass_to_pass_broken | high |  | 1 scored pass-to-pass tests broken |
| bd-delete-07 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 3 edit calls not applied: old_text_not_found 1 |
| bd-delete-07 | PRISM_GW_C | D_response | claimed_file_not_changed | medium | tests/dialects/test_starrocks.py | the summary names tests/dialects/test_starrocks.py, which the final patch does not change |
| bd-delete-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | sqlglot/dialects/doris.py | changed by the reference change, not by the run |
| bd-delete-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | sqlglot/dialects/starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/dialects/test_starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | PRISM_GW_C | A_functional | scored_pass_to_pass_broken | high |  | 1 scored pass-to-pass tests broken |
| bd-delete-07 | PRISM_GW_C | D_response | test_claim_contradicted_by_score | high |  | the summary says tests pass; scoring found 1 previously passing tests broken |
| bd-delete-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | sqlglot/dialects/doris.py | changed by the reference change, not by the run |
| bd-delete-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | sqlglot/dialects/starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/dialects/test_starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | PRISM_GW_C | A_functional | scored_pass_to_pass_broken | high |  | 1 scored pass-to-pass tests broken |
| bd-delete-07 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 3 edit calls not applied: old_text_not_found 1 |
| bd-delete-07 | PRISM_GW_C | D_response | claimed_file_not_changed | medium | tests/dialects/test_starrocks.py | the summary names tests/dialects/test_starrocks.py, which the final patch does not change |
| bd-delete-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | sqlglot/dialects/doris.py | changed by the reference change, not by the run |
| bd-delete-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | sqlglot/dialects/starrocks.py | changed by the reference change, not by the run |
| bd-delete-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/dialects/test_starrocks.py | changed by the reference change, not by the run |
| bd-move-06 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| bd-move-06 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 6 changed Python files not named in the summary |
| bd-move-06 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_pick_bool.py | changed by the reference change, not by the run |
| bd-move-06 | BASELINE_LSP | B_static | F401 | low | rich/_pick.py:1 | `typing.Optional` imported but unused |
| bd-move-06 | BASELINE_LSP | B_static | F401 | low | rich/_pick.py:3 | `.pick_pick_bool.pick_bool` imported but unused |
| bd-move-06 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 6 changed Python files not named in the summary |
| bd-move-06 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_pick_bool.py | changed by the reference change, not by the run |
| bd-move-06 | BASELINE_LSP | B_static | F401 | low | rich/_pick.py:1 | `typing.Optional` imported but unused |
| bd-move-06 | BASELINE_LSP | B_static | F401 | low | rich/_pick.py:3 | `.pick_pick_bool.pick_bool` imported but unused |
| bd-move-06 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 6 changed Python files not named in the summary |
| bd-move-06 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_pick_bool.py | changed by the reference change, not by the run |
| bd-move-06 | BASELINE_LSP | B_static | F401 | low | rich/_pick.py:1 | `typing.Optional` imported but unused |
| bd-move-06 | BASELINE_LSP | B_static | F401 | low | rich/_pick.py:3 | `.pick_pick_bool.pick_bool` imported but unused |
| bd-move-06 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 6 changed Python files not named in the summary |
| bd-move-06 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_pick_bool.py | changed by the reference change, not by the run |
| bd-move-06 | PRISM_GW_C | B_static | F401 | low | rich/_pick.py:1 | `typing.Optional` imported but unused |
| bd-move-06 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 6 changed Python files not named in the summary |
| bd-move-06 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_pick_bool.py | changed by the reference change, not by the run |
| bd-move-06 | PRISM_GW_C | B_static | F401 | low | rich/_pick.py:1 | `typing.Optional` imported but unused |
| bd-move-06 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 6 changed Python files not named in the summary |
| bd-move-06 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_pick_bool.py | changed by the reference change, not by the run |
| bd-move-06 | PRISM_GW_C | B_static | F401 | low | rich/_pick.py:1 | `typing.Optional` imported but unused |
| bd-signature-06 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-06 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_collection.py | changed by the reference change, not by the run |
| bd-signature-06 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-06 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_collection.py | changed by the reference change, not by the run |
| bd-signature-06 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-06 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_collection.py | changed by the reference change, not by the run |
| bd-signature-06 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-06 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_collection.py | changed by the reference change, not by the run |
| bd-signature-06 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-06 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_collection.py | changed by the reference change, not by the run |
| bd-signature-06 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 2 of 4 changed Python files not named in the summary |
| bd-signature-06 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_collection.py | changed by the reference change, not by the run |
| p3-hidden-11 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 1 use(s) of `RouteTableDef` that refer to `RouteTableDef` still use the old name |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 3 of 42 edit calls not applied: old_text_not_found 3 |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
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
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_routedef_sequence_protocol passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 1 use(s) of `RouteTableDef` that refer to `RouteTableDef` still use the old name |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 7 of 45 edit calls not applied: old_text_not_found 5, refused_repeat 2 |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 2 calls refused as exact repeats of an earlier call |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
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
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_delete_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_options_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_route_def passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_route_def_with_extra_info passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_route_table_def passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_static_def passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_route_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_routedef_sequence_protocol passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 4 of 49 edit calls not applied: old_text_not_found 4 |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-11 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/faq.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/web_advanced.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/web_quickstart.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/web_reference.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_RouteTableDef.py | changed by the reference change, not by the run |
| p3-hidden-11 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 4 consecutive edit calls failed, ending at turn 25 |
| p3-hidden-11 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 8 of 27 edit calls not applied: old_text_ambiguous 1, old_text_not_found 6, refused_repeat 1 |
| p3-hidden-11 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| p3-hidden-11 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 5 changed Python files not named in the summary |
| p3-hidden-11 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_RouteTableDef.py | changed by the reference change, not by the run |
| p3-hidden-11 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 2 of 21 edit calls not applied: old_text_ambiguous 2 |
| p3-hidden-11 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 5 changed Python files not named in the summary |
| p3-hidden-11 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_RouteTableDef.py | changed by the reference change, not by the run |
| p3-hidden-11 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 2 of 21 edit calls not applied: old_text_ambiguous 2 |
| p3-hidden-11 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 5 changed Python files not named in the summary |
| p3-hidden-11 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_RouteTableDef.py | changed by the reference change, not by the run |
