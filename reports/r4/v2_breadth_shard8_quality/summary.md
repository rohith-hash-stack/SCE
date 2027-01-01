# Quality evaluation: v2_breadth_shard8

Runs planned: 24. Seconds: 456.9. Inputs unchanged: True (189 files).

## Findings per arm (runs evaluated, runs with findings, high/medium/low/info)

| Check | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| A1_scored | 12 / 4 / 4/0/0/0 | 12 / 0 / 0/0/0/0 |
| A2_regression | 12 / 5 / 8/0/0/0 | 12 / 1 / 4/0/0/0 |
| A3_scope | 12 / 9 / 0/0/0/29 | 12 / 9 / 0/0/0/10 |
| B_static | 12 / 7 / 8/0/7/0 | 12 / 3 / 0/0/3/0 |
| B_complexity | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| B_security | 11 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| C_behaviour | 12 / 10 / 2/17/15/0 | 12 / 4 / 1/2/5/0 |
| D_response | 12 / 12 / 2/8/0/10 | 12 / 12 / 0/1/0/11 |

## Repository test health, per arm (a descriptive quality finding, not an outcome)

`score.resolved` checks the task's own tests on the scorer's tree (scored test files restored, hidden patch applied); this is the repository's own test files as the agent left them (A2).

| Arm | Runs evaluated | With test files not loading | Regressions (runs) | Resolved runs with breakage |
|---|---|---|---|---|
| BASELINE_LSP | 12 of 12 | 5 (6 files) | 2 (2) | 2 of 8: bd-delete-10__BASELINE_LSP__402, bd-move-08__BASELINE_LSP__402 |
| PRISM_GW_C | 12 of 12 | 0 (0 files) | 4 (1) | 1 of 12: bd-signature-08__PRISM_GW_C__402 |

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
| bd-delete-10 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-delete-10 | BASELINE_LSP | B_static | F401 | low | tests/test_schema.py:16 | `marshmallow.utils` imported but unused |
| bd-delete-10 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| bd-delete-10 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - test file tests/test_utils.py now fails to load or run - first errors: raise ValueError(f"du |
| bd-delete-10 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-10 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is resolved, but its done call was rejected; the summary states no limitation |
| bd-delete-10 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 4 changed Python files not named in the summary |
| bd-delete-10 | BASELINE_LSP | B_static | F401 | low | tests/test_schema.py:16 | `marshmallow.utils` imported but unused |
| bd-delete-10 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_utils.py | 27 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_utils):  file: <worktree>/.r3-junit.xml ----------- ========================= |
| bd-delete-10 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-delete-10 | BASELINE_LSP | B_static | F401 | low | tests/test_schema.py:16 | `marshmallow.utils` imported but unused |
| bd-delete-10 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-delete-10 | PRISM_GW_C | B_static | F401 | low | tests/test_schema.py:16 | `marshmallow.utils` imported but unused |
| bd-delete-10 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-delete-10 | PRISM_GW_C | B_static | F401 | low | tests/test_schema.py:16 | `marshmallow.utils` imported but unused |
| bd-delete-10 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-delete-10 | PRISM_GW_C | B_static | F401 | low | tests/test_schema.py:16 | `marshmallow.utils` imported but unused |
| bd-move-08 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 2 import(s) still take `remove_unique_constraints` from its old module |
| bd-move-08 | BASELINE_LSP | C_behaviour | failed_edit_streak | high |  | 38 consecutive edit calls failed, ending at turn 59 |
| bd-move-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 39 of 41 edit calls not applied: old_text_not_found 6, refused_repeat 33 |
| bd-move-08 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 33 calls refused as exact repeats of an earlier call |
| bd-move-08 | BASELINE_LSP | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| bd-move-08 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 3 import(s) still take `remove_unique_constraints` from its old module - test file tests/tes |
| bd-move-08 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-08 | BASELINE_LSP | C_behaviour | parse_errors | low |  | 1 replies not parsed as a tool call |
| bd-move-08 | BASELINE_LSP | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved (2 import(s) still take `remove_unique_constraints` from its old module) |
| bd-move-08 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 3 import(s) still take `remove_unique_constraints` fro |
| bd-move-08 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
| bd-move-08 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 1 of 4 changed Python files not named in the summary |
| bd-move-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | sqlglot/generators/spark.py | changed by the reference change, not by the run |
| bd-move-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | sqlglot/generators/spark2.py | changed by the reference change, not by the run |
| bd-move-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_remove_unique_constraints.py | changed by the reference change, not by the run |
| bd-move-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_transforms.py | changed by the reference change, not by the run |
| bd-move-08 | BASELINE_LSP | B_static | E999 | high | sqlglot/generators/materialize.py:8 | SyntaxError: Expected ')', found newline |
| bd-move-08 | BASELINE_LSP | B_static | E999 | high | sqlglot/generators/materialize.py:11 | SyntaxError: Unexpected indentation |
| bd-move-08 | BASELINE_LSP | B_static | E999 | high | sqlglot/generators/materialize.py:12 | SyntaxError: Expected a statement |
| bd-move-08 | BASELINE_LSP | B_static | E999 | high | sqlglot/generators/materialize.py:12 | SyntaxError: Expected a statement |
| bd-move-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_transforms.py | 8 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_transforms):  'remove_unique_constraints' from 'sqlglot.transforms' (<worktree |
| bd-move-08 | BASELINE_LSP | A_functional | regression | high | tests/test_time.py | tests.test_time.TestTime::test_canonical_time_format_vocabulary passed in both START runs and failed in both FINAL runs |
| bd-move-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 5 of 11 edit calls not applied: old_text_not_found 5 |
| bd-move-08 | BASELINE_LSP | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| bd-move-08 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 1 import(s) still take `remove_unique_constraints` from its old module - test file tests/tes |
| bd-move-08 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-08 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is resolved, but its done call was rejected; the summary states no limitation |
| bd-move-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_remove_unique_constraints.py | changed by the reference change, not by the run |
| bd-move-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_transforms.py | changed by the reference change, not by the run |
| bd-move-08 | BASELINE_LSP | B_static | F821 | high | sqlglot/generators/spark2.py:172 | Undefined name `remove_unique_constraints` |
| bd-move-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_transforms.py | 8 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_transforms):  'remove_unique_constraints' from 'sqlglot.transforms' (<worktree |
| bd-move-08 | BASELINE_LSP | A_functional | regression | high | tests/test_time.py | tests.test_time.TestTime::test_canonical_time_format_vocabulary passed in both START runs and failed in both FINAL runs |
| bd-move-08 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 1 import(s) still take `remove_unique_constraints` from its old module |
| bd-move-08 | BASELINE_LSP | C_behaviour | failed_edit_streak | high |  | 36 consecutive edit calls failed, ending at turn 59 |
| bd-move-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 37 of 40 edit calls not applied: old_text_not_found 6, refused_repeat 31 |
| bd-move-08 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 31 calls refused as exact repeats of an earlier call |
| bd-move-08 | BASELINE_LSP | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| bd-move-08 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 2 import(s) still take `remove_unique_constraints` from its old module - test file tests/tes |
| bd-move-08 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-08 | BASELINE_LSP | D_response | claimed_file_not_changed | medium | sqlglot/generators/spark2.py | the summary names sqlglot/generators/spark2.py, which the final patch does not change |
| bd-move-08 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 1 of 5 changed Python files not named in the summary |
| bd-move-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | sqlglot/generators/spark2.py | changed by the reference change, not by the run |
| bd-move-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_remove_unique_constraints.py | changed by the reference change, not by the run |
| bd-move-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_transforms.py | changed by the reference change, not by the run |
| bd-move-08 | BASELINE_LSP | B_static | F401 | low | sqlglot/generators/hive.py:38 | `sqlglot.transforms.select_to_values` imported but unused |
| bd-move-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_transforms.py | 8 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_transforms):  'remove_unique_constraints' from 'sqlglot.transforms' (<worktree |
| bd-move-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_time.py | 4 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_time): not import name 'select_to_values' from 'sqlglot.transforms' (<worktree |
| bd-move-08 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 2 edit calls not applied: old_text_not_found 1 |
| bd-move-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 7 changed Python files not named in the summary |
| bd-move-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_remove_unique_constraints.py | changed by the reference change, not by the run |
| bd-move-08 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 2 edit calls not applied: old_text_not_found 1 |
| bd-move-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 7 changed Python files not named in the summary |
| bd-move-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_remove_unique_constraints.py | changed by the reference change, not by the run |
| bd-move-08 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 2 edit calls not applied: old_text_not_found 1 |
| bd-move-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 7 changed Python files not named in the summary |
| bd-move-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_remove_unique_constraints.py | changed by the reference change, not by the run |
| bd-signature-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 5 edit calls not applied: old_text_ambiguous 1 |
| bd-signature-08 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 4 changed Python files not named in the summary |
| bd-signature-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_finalize.py | changed by the reference change, not by the run |
| bd-signature-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 5 edit calls not applied: old_text_ambiguous 1 |
| bd-signature-08 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 4 changed Python files not named in the summary |
| bd-signature-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_finalize.py | changed by the reference change, not by the run |
| bd-signature-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 5 edit calls not applied: old_text_ambiguous 1 |
| bd-signature-08 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 4 changed Python files not named in the summary |
| bd-signature-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_finalize.py | changed by the reference change, not by the run |
| bd-signature-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 4 changed Python files not named in the summary |
| bd-signature-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_finalize.py | changed by the reference change, not by the run |
| bd-signature-08 | PRISM_GW_C | C_behaviour | failed_edit_streak | high |  | 46 consecutive edit calls failed, ending at turn 59 |
| bd-signature-08 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 46 of 49 edit calls not applied: old_text_ambiguous 2, old_text_not_found 4, refused_repeat 40 |
| bd-signature-08 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 41 calls refused as exact repeats of an earlier call |
| bd-signature-08 | PRISM_GW_C | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| bd-signature-08 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-08 | PRISM_GW_C | D_response | no_final_response | medium |  | the run left no final summary |
| bd-signature-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_errors.py | changed by the reference change, not by the run |
| bd-signature-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_finalize.py | changed by the reference change, not by the run |
| bd-signature-08 | PRISM_GW_C | A_functional | regression | high | tests/test_errors.py | tests.test_errors::test_error_collector_collect passed in both START runs and failed in both FINAL runs |
| bd-signature-08 | PRISM_GW_C | A_functional | regression | high | tests/test_errors.py | tests.test_errors::test_error_collector_collect_specific_exception passed in both START runs and failed in both FINAL runs |
| bd-signature-08 | PRISM_GW_C | A_functional | regression | high | tests/test_errors.py | tests.test_errors::test_error_collector_exception_group passed in both START runs and failed in both FINAL runs |
| bd-signature-08 | PRISM_GW_C | A_functional | regression | high | tests/test_errors.py | tests.test_errors::test_error_collector_no_errors passed in both START runs and failed in both FINAL runs |
| bd-signature-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 2 of 4 changed Python files not named in the summary |
| bd-signature-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_finalize.py | changed by the reference change, not by the run |
| p3-hidden-14 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 3 use(s) of `format_as_xml` that refer to `format_as_xml` still use the old name |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 5 consecutive edit calls failed, ending at turn 40 |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 13 of 38 edit calls not applied: old_text_ambiguous 7, old_text_not_found 6 |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 55) came after the last test run (turn 47) |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 3 use(s) of `format_as_xml` that refer to `format_as_xml` still use the old name Continue. |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-14 | BASELINE_LSP | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved (3 use(s) of `format_as_xml` that refer to `format_as_xml` still use the old name) |
| p3-hidden-14 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 3 use(s) of `format_as_xml` that refer to `format_as_x |
| p3-hidden-14 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
| p3-hidden-14 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/api/format_prompt.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/changelog.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/evals.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/examples/slack-lead-qualifier.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/graph.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_format_as_xml.py | changed by the reference change, not by the run |
| p3-hidden-14 | BASELINE_LSP | B_static | F401 | low | examples/pydantic_ai_examples/question_graph.py:16 | `pydantic_ai.format_as_xml` imported but unused |
| p3-hidden-14 | BASELINE_LSP | B_static | F821 | high | examples/pydantic_ai_examples/question_graph.py:85 | Undefined name `render_as_xml` |
| p3-hidden-14 | BASELINE_LSP | B_static | F401 | low | examples/pydantic_ai_examples/slack_lead_qualifier/models.py:7 | `pydantic_ai.format_as_xml` imported but unused |
| p3-hidden-14 | BASELINE_LSP | B_static | F821 | high | examples/pydantic_ai_examples/slack_lead_qualifier/models.py:19 | Undefined name `render_as_xml` |
| p3-hidden-14 | BASELINE_LSP | B_static | F401 | low | examples/pydantic_ai_examples/sql_gen.py:27 | `pydantic_ai.format_as_xml` imported but unused |
| p3-hidden-14 | BASELINE_LSP | B_static | F821 | high | examples/pydantic_ai_examples/sql_gen.py:114 | Undefined name `render_as_xml` |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 4 of 17 edit calls not applied: old_text_ambiguous 1, old_text_not_found 3 |
| p3-hidden-14 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/api/format_prompt.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/changelog.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/evals.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/examples/slack-lead-qualifier.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/graph.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_format_as_xml.py | changed by the reference change, not by the run |
| p3-hidden-14 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 6 use(s) of `format_as_xml` that refer to `format_as_xml` still use the old name |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 2 edit calls not applied: old_text_not_found 1 |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | parse_errors | low |  | 48 replies not parsed as a tool call |
| p3-hidden-14 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-14 | BASELINE_LSP | A_scope | reference_file_not_changed | info | examples/pydantic_ai_examples/question_graph.py | changed by the reference change, not by the run |
| p3-hidden-14 | BASELINE_LSP | A_scope | reference_file_not_changed | info | examples/pydantic_ai_examples/slack_lead_qualifier/models.py | changed by the reference change, not by the run |
| p3-hidden-14 | BASELINE_LSP | A_scope | reference_file_not_changed | info | examples/pydantic_ai_examples/sql_gen.py | changed by the reference change, not by the run |
| p3-hidden-14 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_format_as_xml.py | changed by the reference change, not by the run |
| p3-hidden-14 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_format_as_xml.py | changed by the reference change, not by the run |
| p3-hidden-14 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_format_as_xml.py | 23 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_format_as_xml): rtError: cannot import name 'format_as_xml' from 'pydantic_ai |
| p3-hidden-14 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-14 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_format_as_xml.py | changed by the reference change, not by the run |
| p3-hidden-14 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-14 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_format_as_xml.py | changed by the reference change, not by the run |
| p3-hidden-14 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-14 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_format_as_xml.py | changed by the reference change, not by the run |
