# Quality evaluation: v2_breadth_shard7

Runs planned: 24. Seconds: 4616.4. Inputs unchanged: True (192 files).

## Findings per arm (runs evaluated, runs with findings, high/medium/low/info)

| Check | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| A1_scored | 12 / 6 / 6/0/0/0 | 12 / 5 / 5/0/0/0 |
| A2_regression | 12 / 6 / 64/0/0/0 | 12 / 4 / 36/0/0/0 |
| A3_scope | 12 / 12 / 0/0/0/53 | 12 / 12 / 0/0/0/40 |
| B_static | 12 / 5 / 1/0/4/0 | 12 / 4 / 1/0/3/0 |
| B_complexity | 12 / 0 / 0/0/0/0 | 12 / 1 / 0/1/1/0 |
| B_security | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| C_behaviour | 12 / 9 / 0/16/13/0 | 12 / 8 / 1/9/9/0 |
| D_response | 12 / 11 / 3/7/0/6 | 12 / 11 / 4/4/0/9 |

## Repository test health, per arm (a descriptive quality finding, not an outcome)

`score.resolved` checks the task's own tests on the scorer's tree (scored test files restored, hidden patch applied); this is the repository's own test files as the agent left them (A2).

| Arm | Runs evaluated | With test files not loading | Regressions (runs) | Resolved runs with breakage |
|---|---|---|---|---|
| BASELINE_LSP | 12 of 12 | 3 (3 files) | 61 (3) | 0 of 6: none |
| PRISM_GW_C | 12 of 12 | 2 (2 files) | 34 (2) | 0 of 7: none |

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
| bd-delete-08 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 3 scored pass-to-pass tests broken |
| bd-delete-08 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 17 calls refused as exact repeats of an earlier call |
| bd-delete-08 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - test file tests/test_serving.py now fails to load or run Continue. |
| bd-delete-08 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/datastructures/cache_control.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/debug/tbtools.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/middleware/shared_data.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/routing/matcher.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/serving.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/sansio/test_request.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_datastructures.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_debug.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_security.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_serving.py | 28 tests ran at START; none of them at FINAL (rc 124): timeout after 600s: '..' |
| bd-delete-08 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 27 scored pass-to-pass tests broken; 27 scored tests did not run |
| bd-delete-08 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 41 calls refused as exact repeats of an earlier call |
| bd-delete-08 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - test file tests/test_serving.py now fails to load or run - first errors: E   ImportError: ca |
| bd-delete-08 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-08 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/datastructures/cache_control.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/debug/tbtools.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/middleware/shared_data.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/routing/matcher.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/serving.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/sansio/test_request.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_datastructures.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_debug.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_security.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_serving.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | B_static | F821 | high | src/werkzeug/_reloader.py:215 | Undefined name `_get_args_for_reloading` |
| bd-delete-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_serving.py | 28 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_serving): e '_get_args_for_reloading' from 'werkzeug._reloader' (<worktree>/s |
| bd-delete-08 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 27 scored pass-to-pass tests broken; 27 scored tests did not run |
| bd-delete-08 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 13 calls refused as exact repeats of an earlier call |
| bd-delete-08 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - test file tests/test_serving.py now fails to load or run Continue. |
| bd-delete-08 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-08 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/datastructures/cache_control.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/debug/tbtools.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/middleware/shared_data.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/routing/matcher.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/serving.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/sansio/test_request.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_datastructures.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_debug.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_security.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | B_static | F401 | low | tests/test_serving.py:11 | `sys` imported but unused |
| bd-delete-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_serving.py | 28 tests ran at START; none of them at FINAL (rc 124): timeout after 600s: '..' |
| bd-delete-08 | PRISM_GW_C | A_functional | scored_pass_to_pass_broken | high |  | 3 scored pass-to-pass tests broken |
| bd-delete-08 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 41 calls refused as exact repeats of an earlier call |
| bd-delete-08 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 3 tests that passed at the start now fail: tests/test_serving.py::tests.test_serving::test_r |
| bd-delete-08 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-08 | PRISM_GW_C | D_response | test_claim_contradicted_by_score | high |  | the summary says tests pass; scoring found 3 previously passing tests broken |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/datastructures/cache_control.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/debug/tbtools.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/middleware/shared_data.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/routing/matcher.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/serving.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/sansio/test_request.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_datastructures.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_debug.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_security.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_serving.py | 28 tests ran at START; none of them at FINAL (rc 124): timeout after 600s: '..F......' |
| bd-delete-08 | PRISM_GW_C | A_functional | scored_pass_to_pass_broken | high |  | 27 scored pass-to-pass tests broken; 27 scored tests did not run |
| bd-delete-08 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 47 calls refused as exact repeats of an earlier call |
| bd-delete-08 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-08 | PRISM_GW_C | D_response | no_final_response | medium |  | the run left no final summary |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/datastructures/cache_control.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/debug/tbtools.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/middleware/shared_data.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/routing/matcher.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/serving.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/sansio/test_request.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_datastructures.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_debug.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_security.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_serving.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | B_static | F821 | high | src/werkzeug/_reloader.py:215 | Undefined name `_get_args_for_reloading` |
| bd-delete-08 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_serving.py | 28 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_serving): e '_get_args_for_reloading' from 'werkzeug._reloader' (<worktree>/s |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/datastructures/cache_control.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/debug/tbtools.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/middleware/shared_data.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/routing/matcher.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/serving.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/sansio/test_request.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_datastructures.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_debug.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_security.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | B_static | complexity_increase | low | src/werkzeug/_reloader.py:171 | ReloaderLoop: complexity 2 -> 4 (rank A -> A) |
| bd-delete-08 | PRISM_GW_C | B_static | complexity_increase | medium | src/werkzeug/_reloader.py:209 | ReloaderLoop.restart_with_reloader: complexity 3 -> 16 (rank A -> C) |
| bd-move-07 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 7 of 9 changed Python files not named in the summary |
| bd-move-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_name_sequence.py | changed by the reference change, not by the run |
| bd-move-07 | BASELINE_LSP | B_static | F401 | low | sqlglot/helper.py:14 | `itertools.count` imported but unused |
| bd-move-07 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 6 of 9 changed Python files not named in the summary |
| bd-move-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_name_sequence.py | changed by the reference change, not by the run |
| bd-move-07 | BASELINE_LSP | B_static | F401 | low | sqlglot/helper.py:14 | `itertools.count` imported but unused |
| bd-move-07 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 7 of 9 changed Python files not named in the summary |
| bd-move-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_name_sequence.py | changed by the reference change, not by the run |
| bd-move-07 | BASELINE_LSP | B_static | F401 | low | sqlglot/helper.py:14 | `itertools.count` imported but unused |
| bd-move-07 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 7 of 9 changed Python files not named in the summary |
| bd-move-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_name_sequence.py | changed by the reference change, not by the run |
| bd-move-07 | PRISM_GW_C | B_static | F401 | low | sqlglot/helper.py:14 | `itertools.count` imported but unused |
| bd-move-07 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 6 of 9 changed Python files not named in the summary |
| bd-move-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_name_sequence.py | changed by the reference change, not by the run |
| bd-move-07 | PRISM_GW_C | B_static | F401 | low | sqlglot/helper.py:14 | `itertools.count` imported but unused |
| bd-move-07 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 7 of 9 changed Python files not named in the summary |
| bd-move-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_name_sequence.py | changed by the reference change, not by the run |
| bd-move-07 | PRISM_GW_C | B_static | F401 | low | sqlglot/helper.py:14 | `itertools.count` imported but unused |
| bd-signature-07 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 5 call(s) still pass `error` positionally |
| bd-signature-07 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 4 edit calls not applied: old_text_ambiguous 1 |
| bd-signature-07 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 23 calls refused as exact repeats of an earlier call |
| bd-signature-07 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 2 done call(s) rejected: Done rejected: the task is not complete. - 5 call(s) still pass `error` positionally Continue. |
| bd-signature-07 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-07 | BASELINE_LSP | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved (5 call(s) still pass `error` positionally) |
| bd-signature-07 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 5 call(s) still pass `error` positionally Continue. |
| bd-signature-07 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 5 changed Python files not named in the summary |
| bd-signature-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_error.py | changed by the reference change, not by the run |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_cyclic_include passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_cyclic_include_accessed_repeatedly_on_resolver_instance passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_cyclic_include_many_steps passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_cyclic_include_ring_under_root passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_cyclic_include_self passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_duplicate_normalized_name passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_malformed_group_entries_are_not_cached_on_resolver_instance[item0-InvalidDependencyGroupObject-Invalid dependency group item: |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_non_list_data passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_non_str_data passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_resolution_can_capture_multiple_errors_at_once passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_resolution_collects_invalid_requirement_with_sibling_errors passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_resolver_init_catches_normalization_conflict passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_unknown_object_shape[item0] passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_unknown_object_shape[item1] passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_unknown_object_shape[item2] passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 5 call(s) still pass `error` positionally |
| bd-signature-07 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 4 edit calls not applied: old_text_ambiguous 1 |
| bd-signature-07 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 21 calls refused as exact repeats of an earlier call |
| bd-signature-07 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 2 done call(s) rejected: Done rejected: the task is not complete. - 5 call(s) still pass `error` positionally Continue. |
| bd-signature-07 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-07 | BASELINE_LSP | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved (5 call(s) still pass `error` positionally) |
| bd-signature-07 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 5 call(s) still pass `error` positionally Continue. |
| bd-signature-07 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 5 of 5 changed Python files not named in the summary |
| bd-signature-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_error.py | changed by the reference change, not by the run |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_cyclic_include passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_cyclic_include_accessed_repeatedly_on_resolver_instance passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_cyclic_include_many_steps passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_cyclic_include_ring_under_root passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_cyclic_include_self passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_duplicate_normalized_name passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_malformed_group_entries_are_not_cached_on_resolver_instance[item0-InvalidDependencyGroupObject-Invalid dependency group item: |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_non_list_data passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_non_str_data passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_resolution_can_capture_multiple_errors_at_once passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_resolution_collects_invalid_requirement_with_sibling_errors passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_resolver_init_catches_normalization_conflict passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_unknown_object_shape[item0] passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_unknown_object_shape[item1] passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_unknown_object_shape[item2] passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 17 call(s) still pass `error` positionally |
| bd-signature-07 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 37 calls refused as exact repeats of an earlier call |
| bd-signature-07 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 19 call(s) still pass `error` positionally - 2 tests that passed at the start now fail: test |
| bd-signature-07 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-07 | BASELINE_LSP | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved (17 call(s) still pass `error` positionally) |
| bd-signature-07 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 19 call(s) still pass `error` positionally - 2 tests t |
| bd-signature-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | noxfile.py | changed by the reference change, not by the run |
| bd-signature-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/packaging/metadata.py | changed by the reference change, not by the run |
| bd-signature-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_errors.py | changed by the reference change, not by the run |
| bd-signature-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_error.py | changed by the reference change, not by the run |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_errors.py | tests.test_errors::test_error_collector_collect passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_errors.py | tests.test_errors::test_error_collector_on_exit passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_duplicate_normalized_name passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_malformed_group_entries_are_not_cached_on_resolver_instance[item1-TypeError-include-group value is not a string] passed in bo |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_non_unexpected_item_type passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_dependency_groups.py | tests.test_dependency_groups::test_resolver_init_catches_normalization_conflict passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_collects_required_fields_after_unparsed_known_header passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_collects_unknown_and_invalid_fields passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_collects_unparsed_and_invalid_fields passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_collects_unparsed_field_with_valid_raw_metadata passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_deduplicates_unparsed_required_fields[Metadata-Version: 2.6\nMetadata-Version: 2.5\nName: packaging\nVersion:  |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_deduplicates_unparsed_required_fields[Metadata-Version: 2.6\nName: packaging\nName: packaging-copy\nVersion: 1 |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_deduplicates_unparsed_required_fields[Metadata-Version: 2.6\nName: packaging\nVersion: 1.0\nVersion: 2.0\n-ver |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_empty_metadata_uses_from_email_error_message passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_keeps_non_metadata_validation_errors passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_unparsed passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_unparsed_valid_field_name passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_validate passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_wraps_description_content_type_parse_errors[text/plain; a}b] passed in both START runs and failed in both FINA |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_wraps_description_content_type_parse_errors[text/plain; charset="unterminated] passed in both START runs and f |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_wraps_description_content_type_parse_errors[text/plain; x*] passed in both START runs and failed in both FINAL |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_wraps_description_content_type_parse_errors[text/plain; {b}] passed in both START runs and failed in both FINA |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_wraps_description_content_type_parse_errors[text/plain\n folded] passed in both START runs and failed in both  |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_raw_validate passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_metadata_version_field_introduction_mismatch[1.0] passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_metadata_version_field_introduction_mismatch[1.1] passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_metadata_version_field_introduction_mismatch[1.2] passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_metadata_version_field_introduction_mismatch[2.1] passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_raw_validate_unrecognized_field passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_required_fields_missing[name] passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | BASELINE_LSP | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_required_fields_missing[version] passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | static_check_incomplete | high |  | 11 call(s) still pass `error` positionally |
| bd-signature-07 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 8 calls refused as exact repeats of an earlier call |
| bd-signature-07 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 2 done call(s) rejected: Done rejected: the task is not complete. - 11 call(s) still pass `error` positionally Continue. |
| bd-signature-07 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-07 | PRISM_GW_C | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved (11 call(s) still pass `error` positionally) |
| bd-signature-07 | PRISM_GW_C | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 11 call(s) still pass `error` positionally Continue. |
| bd-signature-07 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | noxfile.py | changed by the reference change, not by the run |
| bd-signature-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_error.py | changed by the reference change, not by the run |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_collects_required_fields_after_unparsed_known_header passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_collects_unknown_and_invalid_fields passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_collects_unparsed_and_invalid_fields passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_collects_unparsed_field_with_valid_raw_metadata passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_deduplicates_unparsed_required_fields[Metadata-Version: 2.6\nMetadata-Version: 2.5\nName: packaging\nVersion:  |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_deduplicates_unparsed_required_fields[Metadata-Version: 2.6\nName: packaging\nName: packaging-copy\nVersion: 1 |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_deduplicates_unparsed_required_fields[Metadata-Version: 2.6\nName: packaging\nVersion: 1.0\nVersion: 2.0\n-ver |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_empty_metadata_uses_from_email_error_message passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_keeps_non_metadata_validation_errors passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_unparsed passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_unparsed_valid_field_name passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_validate passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_wraps_description_content_type_parse_errors[text/plain; a}b] passed in both START runs and failed in both FINA |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_wraps_description_content_type_parse_errors[text/plain; charset="unterminated] passed in both START runs and f |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_wraps_description_content_type_parse_errors[text/plain; x*] passed in both START runs and failed in both FINAL |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_wraps_description_content_type_parse_errors[text/plain; {b}] passed in both START runs and failed in both FINA |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_wraps_description_content_type_parse_errors[text/plain\n folded] passed in both START runs and failed in both  |
| bd-signature-07 | PRISM_GW_C | A_functional | static_check_incomplete | high |  | 9 call(s) still pass `error` positionally |
| bd-signature-07 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 2 calls refused as exact repeats of an earlier call |
| bd-signature-07 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 3 done call(s) rejected: Done rejected: the task is not complete. - 9 call(s) still pass `error` positionally Continue. |
| bd-signature-07 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-07 | PRISM_GW_C | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved (9 call(s) still pass `error` positionally) |
| bd-signature-07 | PRISM_GW_C | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 9 call(s) still pass `error` positionally Continue. |
| bd-signature-07 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | noxfile.py | changed by the reference change, not by the run |
| bd-signature-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_error.py | changed by the reference change, not by the run |
| bd-signature-07 | PRISM_GW_C | A_functional | static_check_incomplete | high |  | 11 call(s) still pass `error` positionally |
| bd-signature-07 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 22 calls refused as exact repeats of an earlier call |
| bd-signature-07 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 2 done call(s) rejected: Done rejected: the task is not complete. - 11 call(s) still pass `error` positionally Continue. |
| bd-signature-07 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-07 | PRISM_GW_C | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved (11 call(s) still pass `error` positionally) |
| bd-signature-07 | PRISM_GW_C | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 11 call(s) still pass `error` positionally Continue. |
| bd-signature-07 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | noxfile.py | changed by the reference change, not by the run |
| bd-signature-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_error.py | changed by the reference change, not by the run |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_collects_required_fields_after_unparsed_known_header passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_collects_unknown_and_invalid_fields passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_collects_unparsed_and_invalid_fields passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_collects_unparsed_field_with_valid_raw_metadata passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_deduplicates_unparsed_required_fields[Metadata-Version: 2.6\nMetadata-Version: 2.5\nName: packaging\nVersion:  |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_deduplicates_unparsed_required_fields[Metadata-Version: 2.6\nName: packaging\nName: packaging-copy\nVersion: 1 |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_deduplicates_unparsed_required_fields[Metadata-Version: 2.6\nName: packaging\nVersion: 1.0\nVersion: 2.0\n-ver |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_empty_metadata_uses_from_email_error_message passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_keeps_non_metadata_validation_errors passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_unparsed passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_unparsed_valid_field_name passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_validate passed in both START runs and failed in both FINAL runs |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_wraps_description_content_type_parse_errors[text/plain; a}b] passed in both START runs and failed in both FINA |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_wraps_description_content_type_parse_errors[text/plain; charset="unterminated] passed in both START runs and f |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_wraps_description_content_type_parse_errors[text/plain; x*] passed in both START runs and failed in both FINAL |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_wraps_description_content_type_parse_errors[text/plain; {b}] passed in both START runs and failed in both FINA |
| bd-signature-07 | PRISM_GW_C | A_functional | regression | high | tests/test_metadata.py | tests.test_metadata.TestMetadata::test_from_email_wraps_description_content_type_parse_errors[text/plain\n folded] passed in both START runs and failed in both  |
| p3-hidden-12 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 19 edit calls not applied: old_text_ambiguous 1 |
| p3-hidden-12 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/client_quickstart.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/client_reference.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/migration_to_2xx.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_ClientPayloadError.py | changed by the reference change, not by the run |
| p3-hidden-12 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 23 |
| p3-hidden-12 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 4 of 21 edit calls not applied: old_text_ambiguous 1, old_text_not_found 3 |
| p3-hidden-12 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 12 calls refused as exact repeats of an earlier call |
| p3-hidden-12 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-12 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | CHANGES.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | CHANGES/12195.bugfix.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/client_quickstart.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/client_reference.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/migration_to_2xx.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_ClientPayloadError.py | changed by the reference change, not by the run |
| p3-hidden-12 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 23 |
| p3-hidden-12 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 4 of 21 edit calls not applied: old_text_ambiguous 1, old_text_not_found 3 |
| p3-hidden-12 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 13 calls refused as exact repeats of an earlier call |
| p3-hidden-12 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-12 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | CHANGES.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | CHANGES/12195.bugfix.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/client_quickstart.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/client_reference.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/migration_to_2xx.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_ClientPayloadError.py | changed by the reference change, not by the run |
| p3-hidden-12 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 8 of 27 edit calls not applied: old_text_ambiguous 2, old_text_not_found 6 |
| p3-hidden-12 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-12 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_ClientPayloadError.py | changed by the reference change, not by the run |
| p3-hidden-12 | PRISM_GW_C | C_behaviour | failed_edit_streak | high |  | 6 consecutive edit calls failed, ending at turn 35 |
| p3-hidden-12 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 8 of 20 edit calls not applied: old_text_ambiguous 5, old_text_not_found 3 |
| p3-hidden-12 | PRISM_GW_C | C_behaviour | parse_errors | low |  | 1 replies not parsed as a tool call |
| p3-hidden-12 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-12 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_ClientPayloadError.py | changed by the reference change, not by the run |
| p3-hidden-12 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 2 of 12 edit calls not applied: old_text_ambiguous 2 |
| p3-hidden-12 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-12 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_ClientPayloadError.py | changed by the reference change, not by the run |
