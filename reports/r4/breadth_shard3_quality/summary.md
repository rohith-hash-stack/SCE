# Quality evaluation: breadth_shard3

Runs planned: 24. Seconds: 1436.3. Inputs unchanged: True (190 files).

## Findings per arm (runs evaluated, runs with findings, high/medium/low/info)

| Check | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| A1_scored | 12 / 5 / 5/0/0/0 | 12 / 0 / 0/0/0/0 |
| A2_regression | 12 / 6 / 11/0/3/0 | 12 / 2 / 1/0/1/0 |
| A3_scope | 12 / 12 / 0/0/0/20 | 12 / 12 / 0/0/0/15 |
| B_static | 12 / 7 / 12/0/9/0 | 12 / 3 / 0/0/3/0 |
| B_complexity | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| B_security | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| C_behaviour | 12 / 8 / 0/17/17/0 | 12 / 6 / 0/10/7/0 |
| D_response | 12 / 10 / 2/7/0/7 | 12 / 6 / 0/2/0/5 |

## Repository test health, per arm (a descriptive quality finding, not an outcome)

`score.resolved` checks the task's own tests on the scorer's tree (scored test files restored, hidden patch applied); this is the repository's own test files as the agent left them (A2).

| Arm | Runs evaluated | With test files not loading | Regressions (runs) | Resolved runs with breakage |
|---|---|---|---|---|
| BASELINE_LSP | 12 of 12 | 3 (11 files) | 0 (0) | 0 of 7: none |
| PRISM_GW_C | 12 of 12 | 1 (1 files) | 0 (0) | 1 of 12: bd-delete-04__PRISM_GW_C__401 |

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
| bd-delete-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/marshmallow/fields.py | changed by the reference change, not by the run |
| bd-delete-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/marshmallow/types.py | changed by the reference change, not by the run |
| bd-delete-04 | BASELINE_LSP | B_static | F401 | low | src/marshmallow/schema.py:38 | `marshmallow.utils._UNKNOWN_VALUES` imported but unused |
| bd-delete-04 | BASELINE_LSP | A_functional | tests_removed_or_renamed | low | tests/test_schema.py | 3 tests passing at START do not exist at FINAL: tests.test_schema::test_unknown_parameter_value_is_validated[init], tests.test_schema::test_unknown_parameter_va |
| bd-delete-04 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 1 of 3 changed Python files not named in the summary |
| bd-delete-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/marshmallow/fields.py | changed by the reference change, not by the run |
| bd-delete-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/marshmallow/types.py | changed by the reference change, not by the run |
| bd-delete-04 | BASELINE_LSP | A_functional | tests_removed_or_renamed | low | tests/test_schema.py | 3 tests passing at START do not exist at FINAL: tests.test_schema::test_unknown_parameter_value_is_validated[init], tests.test_schema::test_unknown_parameter_va |
| bd-delete-04 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 1 of 3 changed Python files not named in the summary |
| bd-delete-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/marshmallow/fields.py | changed by the reference change, not by the run |
| bd-delete-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/marshmallow/types.py | changed by the reference change, not by the run |
| bd-delete-04 | BASELINE_LSP | A_functional | tests_removed_or_renamed | low | tests/test_schema.py | 3 tests passing at START do not exist at FINAL: tests.test_schema::test_unknown_parameter_value_is_validated[init], tests.test_schema::test_unknown_parameter_va |
| bd-delete-04 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 36 calls refused as exact repeats of an earlier call |
| bd-delete-04 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - test file tests/test_schema.py now fails to load or run Continue. |
| bd-delete-04 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-04 | PRISM_GW_C | D_response | limitation_not_stated | medium |  | the run is resolved, but its done call was rejected; the summary states no limitation |
| bd-delete-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/marshmallow/fields.py | changed by the reference change, not by the run |
| bd-delete-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/marshmallow/types.py | changed by the reference change, not by the run |
| bd-delete-04 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_schema.py | 204 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_schema): e: <worktree>/.r3-junit.xml ----------- =========================== |
| bd-delete-04 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 2 of 8 edit calls not applied: old_text_not_found 2 |
| bd-delete-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/marshmallow/fields.py | changed by the reference change, not by the run |
| bd-delete-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/marshmallow/types.py | changed by the reference change, not by the run |
| bd-delete-04 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 7 edit calls not applied: old_text_ambiguous 1 |
| bd-delete-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/marshmallow/fields.py | changed by the reference change, not by the run |
| bd-delete-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/marshmallow/types.py | changed by the reference change, not by the run |
| bd-delete-04 | PRISM_GW_C | A_functional | tests_removed_or_renamed | low | tests/test_schema.py | 3 tests passing at START do not exist at FINAL: tests.test_schema::test_unknown_parameter_value_is_validated[init], tests.test_schema::test_unknown_parameter_va |
| bd-move-03 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 18 scored pass-to-pass tests broken; 18 scored tests did not run |
| bd-move-03 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 9 edit calls not applied: old_text_not_found 1 |
| bd-move-03 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 31 calls refused as exact repeats of an earlier call |
| bd-move-03 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 26) came after the last test run (turn 17) |
| bd-move-03 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - test file tests/test_helpers.py now fails to load or run - first errors: E   ImportError: ca |
| bd-move-03 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-03 | BASELINE_LSP | D_response | claimed_file_not_changed | medium | test_helpers.py | the summary names test_helpers.py, which the final patch does not change |
| bd-move-03 | BASELINE_LSP | A_scope | file_outside_reference | info | src/pendulum/_pendulum.pyi | changed by the run, not by the reference change |
| bd-move-03 | BASELINE_LSP | A_scope | file_outside_reference | info | src/pendulum/parsing/iso8601.py | changed by the run, not by the reference change |
| bd-move-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_week_day.py | changed by the reference change, not by the run |
| bd-move-03 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:10 | `pendulum.constants.DAY_OF_WEEK_TABLE` imported but unused |
| bd-move-03 | BASELINE_LSP | B_static | F401 | low | src/pendulum/helpers.py:53 | `pendulum.helpers_week_day.week_day` imported but unused |
| bd-move-03 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_helpers.py | 18 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_helpers): _day' from 'pendulum.helpers' (<worktree>/src/pendulum/helpers.py). |
| bd-move-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_week_day.py | changed by the reference change, not by the run |
| bd-move-03 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:10 | `pendulum.constants.DAY_OF_WEEK_TABLE` imported but unused |
| bd-move-03 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 18 scored pass-to-pass tests broken; 18 scored tests did not run |
| bd-move-03 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 4 consecutive edit calls failed, ending at turn 39 |
| bd-move-03 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 6 of 33 edit calls not applied: old_text_not_found 2, refused_repeat 4 |
| bd-move-03 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 4 calls refused as exact repeats of an earlier call |
| bd-move-03 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 59) came after the last test run (turn 15) |
| bd-move-03 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-03 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| bd-move-03 | BASELINE_LSP | A_scope | file_outside_reference | info | src/pendulum/_pendulum.pyi | changed by the run, not by the reference change |
| bd-move-03 | BASELINE_LSP | A_scope | file_outside_reference | info | src/pendulum/parsing/iso8601.py | changed by the run, not by the reference change |
| bd-move-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_week_day.py | changed by the reference change, not by the run |
| bd-move-03 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:10 | `pendulum.constants.DAY_OF_WEEK_TABLE` imported but unused |
| bd-move-03 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_helpers.py | 18 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_helpers): _day' from 'pendulum.helpers' (<worktree>/src/pendulum/helpers.py). |
| bd-move-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_week_day.py | changed by the reference change, not by the run |
| bd-move-03 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:10 | `pendulum.constants.DAY_OF_WEEK_TABLE` imported but unused |
| bd-move-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_week_day.py | changed by the reference change, not by the run |
| bd-move-03 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:10 | `pendulum.constants.DAY_OF_WEEK_TABLE` imported but unused |
| bd-move-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_week_day.py | changed by the reference change, not by the run |
| bd-move-03 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:10 | `pendulum.constants.DAY_OF_WEEK_TABLE` imported but unused |
| bd-signature-03 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 22 edit calls not applied: old_text_ambiguous 1 |
| bd-signature-03 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| bd-signature-03 | BASELINE_LSP | C_behaviour | edit_reverted | low | arrow/factory.py | edited arrow/factory.py, but the final patch does not change it |
| bd-signature-03 | BASELINE_LSP | C_behaviour | edit_reverted | low | arrow/parser.py | edited arrow/parser.py, but the final patch does not change it |
| bd-signature-03 | BASELINE_LSP | C_behaviour | edit_reverted | low | tests/test_parser.py | edited tests/test_parser.py, but the final patch does not change it |
| bd-signature-03 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 5 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 3 changed Python files not named in the summary |
| bd-signature-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_astimezone.py | changed by the reference change, not by the run |
| bd-signature-03 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 18 edit calls not applied: old_text_not_found 1 |
| bd-signature-03 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 5 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 3 changed Python files not named in the summary |
| bd-signature-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_astimezone.py | changed by the reference change, not by the run |
| bd-signature-03 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 3 of 17 edit calls not applied: bad_arguments 2, refused_repeat 1 |
| bd-signature-03 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| bd-signature-03 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 3 changed Python files not named in the summary |
| bd-signature-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_astimezone.py | changed by the reference change, not by the run |
| bd-signature-03 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 4 consecutive edit calls failed, ending at turn 30 |
| bd-signature-03 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 9 of 21 edit calls not applied: old_text_ambiguous 5, old_text_not_found 4 |
| bd-signature-03 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 6 calls refused as exact repeats of an earlier call |
| bd-signature-03 | PRISM_GW_C | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 41) came after the last test run (turn 13) |
| bd-signature-03 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 7 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-03 | PRISM_GW_C | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 7 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 2 of 3 changed Python files not named in the summary |
| bd-signature-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_astimezone.py | changed by the reference change, not by the run |
| bd-signature-03 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 33 |
| bd-signature-03 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 6 of 21 edit calls not applied: old_text_ambiguous 3, old_text_not_found 3 |
| bd-signature-03 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 7 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_astimezone.py | changed by the reference change, not by the run |
| bd-signature-03 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 34 |
| bd-signature-03 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 5 of 18 edit calls not applied: old_text_ambiguous 2, old_text_not_found 3 |
| bd-signature-03 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 7 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 2 of 3 changed Python files not named in the summary |
| bd-signature-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_astimezone.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 3 use(s) of `process_response` that refer to `process_response` still use the old name |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 10 of 31 edit calls not applied: old_text_not_found 10 |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 60) came after the last test run (turn 50) |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-08 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | instructor/processing/__init__.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/coverage/test_phase3_rename_process_response.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | B_static | F401 | low | tests/coverage/test_core_response_coverage.py:24 | `instructor.v2.core.response.process_response` imported but unused |
| p3-hidden-08 | BASELINE_LSP | B_static | F821 | high | tests/coverage/test_core_response_coverage.py:169 | Undefined name `handle_response` |
| p3-hidden-08 | BASELINE_LSP | B_static | F821 | high | tests/coverage/test_core_response_coverage.py:177 | Undefined name `handle_response` |
| p3-hidden-08 | BASELINE_LSP | B_static | F821 | high | tests/coverage/test_core_response_coverage.py:195 | Undefined name `handle_response` |
| p3-hidden-08 | BASELINE_LSP | B_static | F821 | high | tests/coverage/test_core_response_coverage.py:208 | Undefined name `handle_response` |
| p3-hidden-08 | BASELINE_LSP | B_static | F821 | high | tests/coverage/test_core_response_coverage.py:236 | Undefined name `handle_response` |
| p3-hidden-08 | BASELINE_LSP | B_static | F821 | high | tests/coverage/test_core_response_coverage.py:271 | Undefined name `handle_response` |
| p3-hidden-08 | BASELINE_LSP | B_static | F821 | high | tests/coverage/test_core_response_coverage.py:292 | Undefined name `handle_response` |
| p3-hidden-08 | BASELINE_LSP | B_static | F821 | high | tests/coverage/test_core_response_coverage.py:336 | Undefined name `handle_response` |
| p3-hidden-08 | BASELINE_LSP | B_static | F821 | high | tests/coverage/test_core_response_coverage.py:379 | Undefined name `handle_response` |
| p3-hidden-08 | BASELINE_LSP | B_static | F821 | high | tests/coverage/test_core_response_coverage.py:415 | Undefined name `handle_response` |
| p3-hidden-08 | BASELINE_LSP | B_static | F821 | high | tests/coverage/test_core_response_coverage.py:451 | Undefined name `handle_response` |
| p3-hidden-08 | BASELINE_LSP | B_static | F401 | low | tests/v2/test_security_regressions.py:368 | `instructor.v2.core.response.process_response` imported but unused |
| p3-hidden-08 | BASELINE_LSP | B_static | F821 | high | tests/v2/test_security_regressions.py:392 | Undefined name `handle_response` |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/coverage/test_core_response_coverage.py | 23 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.coverage.test_core_response_coverage):  ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_anthropic_json.py | 2 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_anthropic_json): se.py) ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_list_response_wrapper.py | 4 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_list_response_wrapper): ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/core/test_schema_utils.py | 14 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.core.test_schema_utils): g/response.py) ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/coverage/test_legacy_distil_coverage.py | 9 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.coverage.test_legacy_distil_coverage):  ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/multimodal/test_multimodal.py | 63 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.multimodal.test_multimodal): sponse.py) ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_json_extraction.py | 21 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_json_extraction): e.py) ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_process_response.py | 8 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_process_response): .py) ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_response_model_conversion.py | 5 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_response_model_conversion): ------ generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 1 use(s) of `process_response` that refer to `process_response` still use the old name |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 12 of 35 edit calls not applied: old_text_ambiguous 5, old_text_not_found 6, refused_repeat 1 |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 60) came after the last test run (turn 55) |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 1 use(s) of `process_response` that refer to `process_response` still use the old name Conti |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-08 | BASELINE_LSP | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved (1 use(s) of `process_response` that refer to `process_response` still use the old nam |
| p3-hidden-08 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 1 use(s) of `process_response` that refer to `process_ |
| p3-hidden-08 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
| p3-hidden-08 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/coverage/test_phase3_rename_process_response.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | B_static | F401 | low | instructor/processing/__init__.py:7 | `.response.handle_response` imported but unused; consider removing, adding to `__all__`, or using a redundant alias |
| p3-hidden-08 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 1 use(s) of `process_response` that refer to `process_response` still use the old name |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 35 |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 13 of 37 edit calls not applied: old_text_ambiguous 3, old_text_not_found 10 |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 59) came after the last test run (turn 50) |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 2 use(s) of `process_response` that refer to `process_response` still use the old name Conti |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-08 | BASELINE_LSP | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved (1 use(s) of `process_response` that refer to `process_response` still use the old nam |
| p3-hidden-08 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 2 use(s) of `process_response` that refer to `process_ |
| p3-hidden-08 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
| p3-hidden-08 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/coverage/test_phase3_rename_process_response.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | B_static | F401 | low | instructor/processing/__init__.py:7 | `.response.handle_response` imported but unused; consider removing, adding to `__all__`, or using a redundant alias |
| p3-hidden-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/coverage/test_phase3_rename_process_response.py | changed by the reference change, not by the run |
| p3-hidden-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/coverage/test_phase3_rename_process_response.py | changed by the reference change, not by the run |
| p3-hidden-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/coverage/test_phase3_rename_process_response.py | changed by the reference change, not by the run |
