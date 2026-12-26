# Quality evaluation: breadth_shard8

Runs planned: 24. Seconds: 699.9. Inputs unchanged: True (190 files).

## Findings per arm (runs evaluated, runs with findings, high/medium/low/info)

| Check | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| A1_scored | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| A2_regression | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| A3_scope | 12 / 9 / 0/0/0/24 | 12 / 9 / 0/0/0/9 |
| B_static | 12 / 5 / 0/0/5/0 | 12 / 3 / 0/0/3/0 |
| B_complexity | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| B_security | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| C_behaviour | 12 / 10 / 1/8/14/0 | 12 / 8 / 0/5/8/0 |
| D_response | 12 / 11 / 0/1/0/10 | 12 / 12 / 0/0/0/12 |

## Repository test health, per arm (a descriptive quality finding, not an outcome)

`score.resolved` checks the task's own tests on the scorer's tree (scored test files restored, hidden patch applied); this is the repository's own test files as the agent left them (A2).

| Arm | Runs evaluated | With test files not loading | Regressions (runs) | Resolved runs with breakage |
|---|---|---|---|---|
| BASELINE_LSP | 12 of 12 | 0 (0 files) | 0 (0) | 0 of 12: none |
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
- B_security: BASELINE_LSP: {'ok': 12}; PRISM_GW_C: {'ok': 12}
- B_complexity: BASELINE_LSP: {'ok': 12}; PRISM_GW_C: {'ok': 12}
- A2_regression: BASELINE_LSP: {'ok': 12}; PRISM_GW_C: {'ok': 12}

## Findings

| Task | Arm | Dim | Check | Sev | File | Evidence |
|---|---|---|---|---|---|---|
| bd-delete-10 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-delete-10 | BASELINE_LSP | B_static | F401 | low | tests/test_schema.py:16 | `marshmallow.utils` imported but unused |
| bd-delete-10 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 18 |
| bd-delete-10 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 3 of 9 edit calls not applied: old_text_not_found 3 |
| bd-delete-10 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-delete-10 | BASELINE_LSP | B_static | F401 | low | tests/test_schema.py:16 | `marshmallow.utils` imported but unused |
| bd-delete-10 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-delete-10 | BASELINE_LSP | B_static | F401 | low | tests/test_schema.py:16 | `marshmallow.utils` imported but unused |
| bd-delete-10 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 10 |
| bd-delete-10 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 3 of 10 edit calls not applied: old_text_not_found 3 |
| bd-delete-10 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-delete-10 | PRISM_GW_C | B_static | F401 | low | tests/test_schema.py:16 | `marshmallow.utils` imported but unused |
| bd-delete-10 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-delete-10 | PRISM_GW_C | B_static | F401 | low | tests/test_schema.py:16 | `marshmallow.utils` imported but unused |
| bd-delete-10 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 8 edit calls not applied: old_text_not_found 1 |
| bd-delete-10 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-delete-10 | PRISM_GW_C | B_static | F401 | low | tests/test_schema.py:16 | `marshmallow.utils` imported but unused |
| bd-move-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 5 of 12 edit calls not applied: old_text_not_found 5 |
| bd-move-08 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 7 changed Python files not named in the summary |
| bd-move-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_remove_unique_constraints.py | changed by the reference change, not by the run |
| bd-move-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 5 of 12 edit calls not applied: old_text_not_found 5 |
| bd-move-08 | BASELINE_LSP | C_behaviour | parse_errors | low |  | 2 replies not parsed as a tool call |
| bd-move-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_remove_unique_constraints.py | changed by the reference change, not by the run |
| bd-move-08 | BASELINE_LSP | B_static | F401 | low | sqlglot/transforms_remove_unique_constraints.py:3 | `typing` imported but unused |
| bd-move-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 3 of 10 edit calls not applied: old_text_not_found 3 |
| bd-move-08 | BASELINE_LSP | C_behaviour | parse_errors | low |  | 4 replies not parsed as a tool call |
| bd-move-08 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 5 of 7 changed Python files not named in the summary |
| bd-move-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_remove_unique_constraints.py | changed by the reference change, not by the run |
| bd-move-08 | BASELINE_LSP | B_static | F401 | low | sqlglot/transforms_remove_unique_constraints.py:3 | `typing` imported but unused |
| bd-move-08 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 8 |
| bd-move-08 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 5 of 12 edit calls not applied: gateway_block 4, old_text_not_found 1 |
| bd-move-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 7 changed Python files not named in the summary |
| bd-move-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_remove_unique_constraints.py | changed by the reference change, not by the run |
| bd-move-08 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 8 |
| bd-move-08 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 3 of 10 edit calls not applied: gateway_block 2, old_text_not_found 1 |
| bd-move-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 7 changed Python files not named in the summary |
| bd-move-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_remove_unique_constraints.py | changed by the reference change, not by the run |
| bd-move-08 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 8 |
| bd-move-08 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 3 of 10 edit calls not applied: gateway_block 2, old_text_not_found 1 |
| bd-move-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 7 changed Python files not named in the summary |
| bd-move-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_remove_unique_constraints.py | changed by the reference change, not by the run |
| bd-signature-08 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 11 |
| bd-signature-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 4 of 13 edit calls not applied: old_text_ambiguous 2, old_text_not_found 2 |
| bd-signature-08 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 4 changed Python files not named in the summary |
| bd-signature-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_finalize.py | changed by the reference change, not by the run |
| bd-signature-08 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 5 consecutive edit calls failed, ending at turn 14 |
| bd-signature-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 7 of 16 edit calls not applied: old_text_ambiguous 4, old_text_not_found 3 |
| bd-signature-08 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 4 changed Python files not named in the summary |
| bd-signature-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_finalize.py | changed by the reference change, not by the run |
| bd-signature-08 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 5 consecutive edit calls failed, ending at turn 13 |
| bd-signature-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 6 of 15 edit calls not applied: old_text_ambiguous 5, old_text_not_found 1 |
| bd-signature-08 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_finalize.py | changed by the reference change, not by the run |
| bd-signature-08 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 2 of 10 edit calls not applied: old_text_ambiguous 1, old_text_not_found 1 |
| bd-signature-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 2 of 4 changed Python files not named in the summary |
| bd-signature-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_finalize.py | changed by the reference change, not by the run |
| bd-signature-08 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 9 edit calls not applied: old_text_ambiguous 1 |
| bd-signature-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 2 of 4 changed Python files not named in the summary |
| bd-signature-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_finalize.py | changed by the reference change, not by the run |
| bd-signature-08 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 5 consecutive edit calls failed, ending at turn 13 |
| bd-signature-08 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 6 of 14 edit calls not applied: old_text_ambiguous 3, old_text_not_found 3 |
| bd-signature-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 2 of 4 changed Python files not named in the summary |
| bd-signature-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_finalize.py | changed by the reference change, not by the run |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 4 consecutive edit calls failed, ending at turn 57 |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 12 of 45 edit calls not applied: old_text_ambiguous 2, old_text_not_found 8, refused_repeat 2 |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 2 calls refused as exact repeats of an earlier call |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-14 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/api/format_prompt.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/changelog.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/evals.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/examples/slack-lead-qualifier.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/graph.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_format_as_xml.py | changed by the reference change, not by the run |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 4 of 39 edit calls not applied: old_text_not_found 4 |
| p3-hidden-14 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/api/format_prompt.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/changelog.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/evals.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/examples/slack-lead-qualifier.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/graph.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_format_as_xml.py | changed by the reference change, not by the run |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | failed_edit_streak | high |  | 12 consecutive edit calls failed, ending at turn 59 |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 20 of 47 edit calls not applied: old_text_not_found 10, refused_repeat 10 |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 10 calls refused as exact repeats of an earlier call |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| p3-hidden-14 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 6 of 6 changed Python files not named in the summary |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/api/format_prompt.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/changelog.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/evals.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/examples/slack-lead-qualifier.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/graph.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_format_as_xml.py | changed by the reference change, not by the run |
| p3-hidden-14 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-14 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_format_as_xml.py | changed by the reference change, not by the run |
| p3-hidden-14 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-14 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_format_as_xml.py | changed by the reference change, not by the run |
| p3-hidden-14 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-14 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_format_as_xml.py | changed by the reference change, not by the run |
