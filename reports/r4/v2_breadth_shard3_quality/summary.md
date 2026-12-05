# Quality evaluation: v2_breadth_shard3

Runs planned: 24. Seconds: 1018.6. Inputs unchanged: True (190 files).

## Findings per arm (runs evaluated, runs with findings, high/medium/low/info)

| Check | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| A1_scored | 12 / 3 / 3/0/0/0 | 12 / 0 / 0/0/0/0 |
| A2_regression | 12 / 7 / 25/0/3/0 | 12 / 3 / 0/0/3/0 |
| A3_scope | 12 / 12 / 0/0/0/30 | 12 / 12 / 0/0/0/18 |
| B_static | 12 / 5 / 15/0/6/0 | 12 / 3 / 0/0/4/0 |
| B_complexity | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| B_security | 11 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| C_behaviour | 12 / 8 / 0/14/8/0 | 12 / 4 / 0/6/4/0 |
| D_response | 12 / 7 / 1/7/0/4 | 12 / 6 / 0/3/0/5 |

## Repository test health, per arm (a descriptive quality finding, not an outcome)

`score.resolved` checks the task's own tests on the scorer's tree (scored test files restored, hidden patch applied); this is the repository's own test files as the agent left them (A2).

| Arm | Runs evaluated | With test files not loading | Regressions (runs) | Resolved runs with breakage |
|---|---|---|---|---|
| BASELINE_LSP | 12 of 12 | 4 (25 files) | 0 (0) | 1 of 9: bd-signature-03__BASELINE_LSP__401 |
| PRISM_GW_C | 12 of 12 | 0 (0 files) | 0 (0) | 0 of 12: none |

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
- B_security: BASELINE_LSP: {'ok': 11, 'error': 1}; PRISM_GW_C: {'ok': 12}
- B_complexity: BASELINE_LSP: {'ok': 12}; PRISM_GW_C: {'ok': 12}
- A2_regression: BASELINE_LSP: {'ok': 12}; PRISM_GW_C: {'ok': 12}

## Findings

| Task | Arm | Dim | Check | Sev | File | Evidence |
|---|---|---|---|---|---|---|
| bd-delete-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/marshmallow/fields.py | changed by the reference change, not by the run |
| bd-delete-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/marshmallow/types.py | changed by the reference change, not by the run |
| bd-delete-04 | BASELINE_LSP | A_functional | tests_removed_or_renamed | low | tests/test_schema.py | 3 tests passing at START do not exist at FINAL: tests.test_schema::test_unknown_parameter_value_is_validated[init], tests.test_schema::test_unknown_parameter_va |
| bd-delete-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/marshmallow/fields.py | changed by the reference change, not by the run |
| bd-delete-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/marshmallow/types.py | changed by the reference change, not by the run |
| bd-delete-04 | BASELINE_LSP | A_functional | tests_removed_or_renamed | low | tests/test_schema.py | 3 tests passing at START do not exist at FINAL: tests.test_schema::test_unknown_parameter_value_is_validated[init], tests.test_schema::test_unknown_parameter_va |
| bd-delete-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/marshmallow/fields.py | changed by the reference change, not by the run |
| bd-delete-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/marshmallow/types.py | changed by the reference change, not by the run |
| bd-delete-04 | BASELINE_LSP | A_functional | tests_removed_or_renamed | low | tests/test_schema.py | 3 tests passing at START do not exist at FINAL: tests.test_schema::test_unknown_parameter_value_is_validated[init], tests.test_schema::test_unknown_parameter_va |
| bd-delete-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/marshmallow/fields.py | changed by the reference change, not by the run |
| bd-delete-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/marshmallow/types.py | changed by the reference change, not by the run |
| bd-delete-04 | PRISM_GW_C | A_functional | tests_removed_or_renamed | low | tests/test_schema.py | 3 tests passing at START do not exist at FINAL: tests.test_schema::test_unknown_parameter_value_is_validated[init], tests.test_schema::test_unknown_parameter_va |
| bd-delete-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/marshmallow/fields.py | changed by the reference change, not by the run |
| bd-delete-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/marshmallow/types.py | changed by the reference change, not by the run |
| bd-delete-04 | PRISM_GW_C | A_functional | tests_removed_or_renamed | low | tests/test_schema.py | 3 tests passing at START do not exist at FINAL: tests.test_schema::test_unknown_parameter_value_is_validated[init], tests.test_schema::test_unknown_parameter_va |
| bd-delete-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/marshmallow/fields.py | changed by the reference change, not by the run |
| bd-delete-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/marshmallow/types.py | changed by the reference change, not by the run |
| bd-delete-04 | PRISM_GW_C | A_functional | tests_removed_or_renamed | low | tests/test_schema.py | 3 tests passing at START do not exist at FINAL: tests.test_schema::test_unknown_parameter_value_is_validated[init], tests.test_schema::test_unknown_parameter_va |
| bd-move-03 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| bd-move-03 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 2 done call(s) rejected: Done not yet accepted: the task's checks pass, but names used by code you moved or changed are now bound differently than at the start: |
| bd-move-03 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 1 of 5 changed Python files not named in the summary |
| bd-move-03 | BASELINE_LSP | A_scope | file_outside_reference | info | src/pendulum/parsing/iso8601.py | changed by the run, not by the reference change |
| bd-move-03 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/test_helpers.py | changed by the run, not by the reference change |
| bd-move-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_week_day.py | changed by the reference change, not by the run |
| bd-move-03 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:10 | `pendulum.constants.DAY_OF_WEEK_TABLE` imported but unused |
| bd-move-03 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done not yet accepted: the task's checks pass, but names used by code you moved or changed are now bound differently than at the start: |
| bd-move-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_week_day.py | changed by the reference change, not by the run |
| bd-move-03 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:10 | `pendulum.constants.DAY_OF_WEEK_TABLE` imported but unused |
| bd-move-03 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:11 | `pendulum.helpers_week_day.week_day` imported but unused |
| bd-move-03 | BASELINE_LSP | B_static | F821 | high | src/pendulum/_helpers.py:68 | Undefined name `w` |
| bd-move-03 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done not yet accepted: the task's checks pass, but names used by code you moved or changed are now bound differently than at the start: |
| bd-move-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_week_day.py | changed by the reference change, not by the run |
| bd-move-03 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:10 | `pendulum.constants.DAY_OF_WEEK_TABLE` imported but unused |
| bd-move-03 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:11 | `pendulum.helpers_week_day.week_day` imported but unused |
| bd-move-03 | BASELINE_LSP | B_static | F821 | high | src/pendulum/_helpers.py:68 | Undefined name `w` |
| bd-move-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_week_day.py | changed by the reference change, not by the run |
| bd-move-03 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:10 | `pendulum.constants.DAY_OF_WEEK_TABLE` imported but unused |
| bd-move-03 | PRISM_GW_C | B_static | F401 | low | src/pendulum/helpers_week_day.py:1 | `typing.cast` imported but unused |
| bd-move-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_week_day.py | changed by the reference change, not by the run |
| bd-move-03 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:10 | `pendulum.constants.DAY_OF_WEEK_TABLE` imported but unused |
| bd-move-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_week_day.py | changed by the reference change, not by the run |
| bd-move-03 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:10 | `pendulum.constants.DAY_OF_WEEK_TABLE` imported but unused |
| bd-signature-03 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 30 calls refused as exact repeats of an earlier call |
| bd-signature-03 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - test file tests/test_factory.py now fails to load or run - first errors: E     File "/tmp/r3 |
| bd-signature-03 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-03 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - test file tests/test_factory.py now fails to load or r |
| bd-signature-03 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is resolved, but its done call was rejected; the summary states no limitation |
| bd-signature-03 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 3 changed Python files not named in the summary |
| bd-signature-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_astimezone.py | changed by the reference change, not by the run |
| bd-signature-03 | BASELINE_LSP | B_static | E999 | high | tests/test_factory.py:84 | SyntaxError: Expected a statement |
| bd-signature-03 | BASELINE_LSP | B_static | E999 | high | tests/test_factory.py:84 | SyntaxError: Expected a statement |
| bd-signature-03 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_factory.py | 49 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_factory): e>/.r3-junit.xml ----------- =========================== short test |
| bd-signature-03 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 3 changed Python files not named in the summary |
| bd-signature-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_astimezone.py | changed by the reference change, not by the run |
| bd-signature-03 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 44 calls refused as exact repeats of an earlier call |
| bd-signature-03 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 5 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-03 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 5 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 2 changed Python files not named in the summary |
| bd-signature-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_factory.py | changed by the reference change, not by the run |
| bd-signature-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_astimezone.py | changed by the reference change, not by the run |
| bd-signature-03 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 37 calls refused as exact repeats of an earlier call |
| bd-signature-03 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 2 done call(s) rejected: Done rejected: the task is not complete. - 5 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-03 | PRISM_GW_C | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 5 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 1 of 2 changed Python files not named in the summary |
| bd-signature-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_factory.py | changed by the reference change, not by the run |
| bd-signature-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_astimezone.py | changed by the reference change, not by the run |
| bd-signature-03 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 21 calls refused as exact repeats of an earlier call |
| bd-signature-03 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 3 done call(s) rejected: Done rejected: the task is not complete. - 5 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-03 | PRISM_GW_C | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 5 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_factory.py | changed by the reference change, not by the run |
| bd-signature-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_astimezone.py | changed by the reference change, not by the run |
| bd-signature-03 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 28 calls refused as exact repeats of an earlier call |
| bd-signature-03 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 3 done call(s) rejected: Done rejected: the task is not complete. - 5 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-03 | PRISM_GW_C | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 5 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 2 of 2 changed Python files not named in the summary |
| bd-signature-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_factory.py | changed by the reference change, not by the run |
| bd-signature-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_astimezone.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 4 use(s) of `process_response` that refer to `process_response` still use the old name |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 23 |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 3 of 3 edit calls not applied: old_text_not_found 3 |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 20 calls refused as exact repeats of an earlier call |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 22 use(s) of `process_response` that refer to `process_response` still use the old name - te |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | parse_errors | low |  | 2 replies not parsed as a tool call |
| p3-hidden-08 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | instructor/processing/__init__.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/coverage/test_core_response_coverage.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/coverage/test_phase3_rename_process_response.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/processing/test_anthropic_json.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/processing/test_list_response_wrapper.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/v2/test_security_regressions.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/coverage/test_core_response_coverage.py | 23 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.coverage.test_core_response_coverage):  ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_anthropic_json.py | 2 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_anthropic_json): se.py) ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_list_response_wrapper.py | 4 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_list_response_wrapper): ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/core/test_schema_utils.py | 14 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.core.test_schema_utils): g/response.py) ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/coverage/test_legacy_distil_coverage.py | 9 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.coverage.test_legacy_distil_coverage):  ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/multimodal/test_multimodal.py | 63 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.multimodal.test_multimodal): sponse.py) ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_json_extraction.py | 21 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_json_extraction): e.py) ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_process_response.py | 8 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_process_response): .py) ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 4 use(s) of `process_response` that refer to `process_response` still use the old name |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 41 calls refused as exact repeats of an earlier call |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 22 use(s) of `process_response` that refer to `process_response` still use the old name - te |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-08 | BASELINE_LSP | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved (4 use(s) of `process_response` that refer to `process_response` still use the old nam |
| p3-hidden-08 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 22 use(s) of `process_response` that refer to `process |
| p3-hidden-08 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | instructor/processing/__init__.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/coverage/test_core_response_coverage.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/coverage/test_phase3_rename_process_response.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/processing/test_anthropic_json.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/processing/test_list_response_wrapper.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/v2/test_security_regressions.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/coverage/test_core_response_coverage.py | 23 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.coverage.test_core_response_coverage):  ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_anthropic_json.py | 2 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_anthropic_json): se.py) ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_list_response_wrapper.py | 4 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_list_response_wrapper): ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/core/test_schema_utils.py | 14 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.core.test_schema_utils): g/response.py) ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/coverage/test_legacy_distil_coverage.py | 9 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.coverage.test_legacy_distil_coverage):  ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/multimodal/test_multimodal.py | 63 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.multimodal.test_multimodal): sponse.py) ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_json_extraction.py | 21 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_json_extraction): e.py) ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_process_response.py | 8 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_process_response): .py) ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 2 use(s) of `process_response` that refer to `process_response` still use the old name |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 5 edit calls not applied: old_text_ambiguous 1 |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-08 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-08 | BASELINE_LSP | A_scope | file_outside_reference | info | instructor/v2/core/function_calls.py | changed by the run, not by the reference change |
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
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/coverage/test_core_response_coverage.py | 23 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.coverage.test_core_response_coverage):  ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_anthropic_json.py | 2 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_anthropic_json): se.py) ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_list_response_wrapper.py | 4 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_list_response_wrapper): ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/core/test_schema_utils.py | 14 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.core.test_schema_utils): g/response.py) ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/coverage/test_legacy_distil_coverage.py | 9 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.coverage.test_legacy_distil_coverage):  ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/multimodal/test_multimodal.py | 63 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.multimodal.test_multimodal): sponse.py) ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_json_extraction.py | 21 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_json_extraction): e.py) ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_process_response.py | 8 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_process_response): .py) ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 6 of 19 edit calls not applied: old_text_not_found 6 |
| p3-hidden-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/coverage/test_phase3_rename_process_response.py | changed by the reference change, not by the run |
| p3-hidden-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/coverage/test_phase3_rename_process_response.py | changed by the reference change, not by the run |
| p3-hidden-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/coverage/test_phase3_rename_process_response.py | changed by the reference change, not by the run |
