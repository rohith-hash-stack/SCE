# Quality evaluation: v2_breadth_shard5

Runs planned: 24. Seconds: 1888.1. Inputs unchanged: True (190 files).

## Findings per arm (runs evaluated, runs with findings, high/medium/low/info)

| Check | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| A1_scored | 12 / 4 / 5/0/0/0 | 12 / 2 / 2/0/0/0 |
| A2_regression | 12 / 7 / 92/0/1/0 | 12 / 6 / 20/0/2/0 |
| A3_scope | 12 / 9 / 0/0/0/10 | 12 / 9 / 0/0/0/14 |
| B_static | 12 / 6 / 21/0/5/0 | 12 / 1 / 0/0/1/0 |
| B_complexity | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| B_security | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| C_behaviour | 12 / 9 / 0/15/6/0 | 12 / 9 / 0/6/6/0 |
| D_response | 12 / 12 / 3/13/0/9 | 12 / 9 / 0/3/0/6 |

## Repository test health, per arm (a descriptive quality finding, not an outcome)

`score.resolved` checks the task's own tests on the scorer's tree (scored test files restored, hidden patch applied); this is the repository's own test files as the agent left them (A2).

| Arm | Runs evaluated | With test files not loading | Regressions (runs) | Resolved runs with breakage |
|---|---|---|---|---|
| BASELINE_LSP | 12 of 12 | 1 (12 files) | 80 (5) | 2 of 8: bd-delete-06__BASELINE_LSP__402, bd-delete-06__BASELINE_LSP__403 |
| PRISM_GW_C | 12 of 12 | 0 (0 files) | 20 (4) | 2 of 10: bd-move-05__PRISM_GW_C__403, bd-signature-05__PRISM_GW_C__402 |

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
| bd-delete-06 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 1 of 2 changed Python files not named in the summary |
| bd-delete-06 | BASELINE_LSP | A_functional | tests_removed_or_renamed | low | tests/test_wsgi.py | 1 tests passing at START do not exist at FINAL: tests.test_wsgi::test_path_info_and_script_name_fetching |
| bd-delete-06 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 12 calls refused as exact repeats of an earlier call |
| bd-delete-06 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-06 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| bd-delete-06 | BASELINE_LSP | A_functional | regression | high | tests/test_wsgi.py | tests.test_wsgi::test_path_info_and_script_name_fetching passed in both START runs and failed in both FINAL runs |
| bd-delete-06 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 9 calls refused as exact repeats of an earlier call |
| bd-delete-06 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-06 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| bd-delete-06 | BASELINE_LSP | A_functional | regression | high | tests/test_wsgi.py | tests.test_wsgi::test_path_info_and_script_name_fetching passed in both START runs and failed in both FINAL runs |
| bd-delete-06 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 48 calls refused as exact repeats of an earlier call |
| bd-delete-06 | PRISM_GW_C | A_functional | tests_removed_or_renamed | low | tests/test_wsgi.py | 1 tests passing at START do not exist at FINAL: tests.test_wsgi::test_path_info_and_script_name_fetching |
| bd-delete-06 | PRISM_GW_C | A_functional | tests_removed_or_renamed | low | tests/test_wsgi.py | 1 tests passing at START do not exist at FINAL: tests.test_wsgi::test_path_info_and_script_name_fetching |
| bd-move-05 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 22) came after the last test run (turn 20) |
| bd-move-05 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done not yet accepted: the task's checks pass, but names used by code you moved or changed are now bound differently than at the start: |
| bd-move-05 | BASELINE_LSP | C_behaviour | parse_errors | low |  | 1 replies not parsed as a tool call |
| bd-move-05 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 7 changed Python files not named in the summary |
| bd-move-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_blend_rgb.py | changed by the reference change, not by the run |
| bd-move-05 | BASELINE_LSP | B_static | F401 | low | rich/color_blend_rgb.py:1 | `typing.NamedTuple` imported but unused |
| bd-move-05 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 18) came after the last test run (turn 15) |
| bd-move-05 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done not yet accepted: the task's checks pass, but names used by code you moved or changed are now bound differently than at the start: |
| bd-move-05 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 7 changed Python files not named in the summary |
| bd-move-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_blend_rgb.py | changed by the reference change, not by the run |
| bd-move-05 | BASELINE_LSP | B_static | F401 | low | rich/color_blend_rgb.py:1 | `typing.NamedTuple` imported but unused |
| bd-move-05 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 22) came after the last test run (turn 20) |
| bd-move-05 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done not yet accepted: the task's checks pass, but names used by code you moved or changed are now bound differently than at the start: |
| bd-move-05 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 5 of 7 changed Python files not named in the summary |
| bd-move-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_blend_rgb.py | changed by the reference change, not by the run |
| bd-move-05 | BASELINE_LSP | B_static | F401 | low | rich/color_blend_rgb.py:1 | `typing.NamedTuple` imported but unused |
| bd-move-05 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 7 changed Python files not named in the summary |
| bd-move-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_blend_rgb.py | changed by the reference change, not by the run |
| bd-move-05 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done not yet accepted: the task's checks pass, but names used by code you moved or changed are now bound differently than at the start: |
| bd-move-05 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 7 changed Python files not named in the summary |
| bd-move-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_blend_rgb.py | changed by the reference change, not by the run |
| bd-move-05 | PRISM_GW_C | B_static | F401 | low | rich/color_blend_rgb.py:1 | `typing.NamedTuple` imported but unused |
| bd-move-05 | PRISM_GW_C | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 22) came after the last test run (turn 20) |
| bd-move-05 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done not yet accepted: the task's checks pass, but names used by code you moved or changed are now bound differently than at the start: |
| bd-move-05 | PRISM_GW_C | C_behaviour | parse_errors | low |  | 1 replies not parsed as a tool call |
| bd-move-05 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 7 changed Python files not named in the summary |
| bd-move-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_blend_rgb.py | changed by the reference change, not by the run |
| bd-move-05 | PRISM_GW_C | A_functional | regression | high | tests/test_bar.py | test_bar::test_pulse passed in both START runs and failed in both FINAL runs |
| bd-move-05 | PRISM_GW_C | A_functional | regression | high | tests/test_card.py | test_card::test_card_render passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 1 call(s) still pass `type` positionally |
| bd-signature-05 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 1 call(s) still pass `type` positionally Continue. |
| bd-signature-05 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-05 | BASELINE_LSP | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved (1 call(s) still pass `type` positionally) |
| bd-signature-05 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 1 call(s) still pass `type` positionally Continue. |
| bd-signature-05 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
| bd-signature-05 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 5 of 8 changed Python files not named in the summary |
| bd-signature-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_generic.py | changed by the reference change, not by the run |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/strategies/test_include_subclasses.py | tests.strategies.test_include_subclasses::test_parents_with_generics[False] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/strategies/test_include_subclasses.py | tests.strategies.test_include_subclasses::test_parents_with_generics[True] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/strategies/test_include_subclasses.py | tests.strategies.test_include_subclasses::test_parents_with_generics_tagged_union[False] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/strategies/test_include_subclasses.py | tests.strategies.test_include_subclasses::test_parents_with_generics_tagged_union[True] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 7 of 8 changed Python files not named in the summary |
| bd-signature-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_generic.py | changed by the reference change, not by the run |
| bd-signature-05 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 5 of 8 changed Python files not named in the summary |
| bd-signature-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_generic.py | changed by the reference change, not by the run |
| bd-signature-05 | PRISM_GW_C | A_functional | static_check_incomplete | high |  | 1 call(s) still pass `type` positionally |
| bd-signature-05 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 2 calls refused as exact repeats of an earlier call |
| bd-signature-05 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-05 | PRISM_GW_C | D_response | no_final_response | medium |  | the run left no final summary |
| bd-signature-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/cattrs/typealiases.py | changed by the reference change, not by the run |
| bd-signature-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_generic.py | changed by the reference change, not by the run |
| bd-signature-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_typeddicts.py | changed by the reference change, not by the run |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_generics passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_int_override passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_omit passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_rename passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_simple_nontotal passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_simple_roundtrip passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-05 | PRISM_GW_C | D_response | no_final_response | medium |  | the run left no final summary |
| bd-signature-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_generic.py | changed by the reference change, not by the run |
| bd-signature-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_typeddicts.py | changed by the reference change, not by the run |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_generics passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_int_override passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_omit passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_rename passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_simple_nontotal passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_simple_roundtrip passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | static_check_incomplete | high |  | 1 call(s) still pass `type` positionally |
| bd-signature-05 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-05 | PRISM_GW_C | D_response | no_final_response | medium |  | the run left no final summary |
| bd-signature-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/cattrs/typealiases.py | changed by the reference change, not by the run |
| bd-signature-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_generic.py | changed by the reference change, not by the run |
| bd-signature-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_typeddicts.py | changed by the reference change, not by the run |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_generics passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_int_override passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_omit passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_rename passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_simple_nontotal passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_simple_roundtrip passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 3 use(s) of `Data` that refer to `Data` still use the old name |
| p3-hidden-10 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 22 calls refused as exact repeats of an earlier call |
| p3-hidden-10 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 7 use(s) of `Data` that refer to `Data` still use the old name - 21 tests that passed at the |
| p3-hidden-10 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-10 | BASELINE_LSP | D_response | claimed_file_not_changed | medium | tests/middleware/test_dispatcher.py | the summary names tests/middleware/test_dispatcher.py, which the final patch does not change |
| p3-hidden-10 | BASELINE_LSP | D_response | claimed_file_not_changed | medium | tests/middleware/test_http_proxy.py | the summary names tests/middleware/test_http_proxy.py, which the final patch does not change |
| p3-hidden-10 | BASELINE_LSP | D_response | claimed_file_not_changed | medium | tests/middleware/test_lint.py | the summary names tests/middleware/test_lint.py, which the final patch does not change |
| p3-hidden-10 | BASELINE_LSP | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved (3 use(s) of `Data` that refer to `Data` still use the old name) |
| p3-hidden-10 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 7 use(s) of `Data` that refer to `Data` still use the  |
| p3-hidden-10 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 4 changed Python files not named in the summary |
| p3-hidden-10 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/sansio/test_phase3_rename_Data.py | changed by the reference change, not by the run |
| p3-hidden-10 | BASELINE_LSP | B_static | F401 | low | src/werkzeug/formparser.py:17 | `.sansio.multipart.DataImpl` imported but unused |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | src/werkzeug/formparser.py:446 | Undefined name `Data` |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | src/werkzeug/sansio/multipart.py:325 | Undefined name `Data` |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | src/werkzeug/sansio/multipart.py:331 | Undefined name `Data` |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | tests/sansio/test_multipart.py:87 | Undefined name `Data` |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | tests/sansio/test_multipart.py:123 | Undefined name `Data` |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | tests/sansio/test_multipart.py:125 | Undefined name `Data` |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | tests/sansio/test_multipart.py:129 | Undefined name `Data` |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_chunked_boundaries passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[-A\n\r] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[-A\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[-A\r\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[-A\r] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[-A] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[-\n\r] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[-\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[-\r\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[-\r] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[\r\n--foo-A\n\r] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[\r\n--foo-A\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[\r\n--foo-A\r\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[\r\n--foo-A\r] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[\r\n--foo-A] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[\r\n--foo-\n\r] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[\r\n--foo-\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[\r\n--foo-\r\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[\r\n--foo-\r] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_simple passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_empty_field passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestFormParser::test_chunk_split_on_line_break_before_epilogue passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestFormParser::test_limiting passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestFormParser::test_parse_form_post_data_trailing_CR passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_basic passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_empty_multipart passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_extra_newline passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_failures passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_file_no_content_type passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_headers passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_ie7_unc_path passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_nonstandard_line_endings[\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_nonstandard_line_endings[\r\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_nonstandard_line_endings[\r] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_premature_end_of_file passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPartParser::test_file_rfc2231_filename_continuations passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser::test_multipart_max_form_memory_size passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 11 scored pass-to-pass tests broken; 32 scored tests did not run |
| p3-hidden-10 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 4 use(s) of `Data` that refer to `Data` still use the old name |
| p3-hidden-10 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 32 calls refused as exact repeats of an earlier call |
| p3-hidden-10 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-10 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-10 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/formparser.py | changed by the reference change, not by the run |
| p3-hidden-10 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/sansio/test_phase3_rename_Data.py | changed by the reference change, not by the run |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | src/werkzeug/sansio/multipart.py:325 | Undefined name `Data` |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | src/werkzeug/sansio/multipart.py:331 | Undefined name `Data` |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | tests/sansio/test_multipart.py:39 | Undefined name `DataImpl` |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | tests/sansio/test_multipart.py:47 | Undefined name `DataImpl` |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | tests/sansio/test_multipart.py:106 | Undefined name `DataImpl` |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | tests/sansio/test_multipart.py:165 | Undefined name `DataImpl` |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | tests/sansio/test_multipart.py:175 | Undefined name `DataImpl` |
| p3-hidden-10 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/sansio/test_multipart.py | 21 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.sansio.test_multipart): ata' from 'werkzeug.sansio.multipart' (<worktree>/src/werk |
| p3-hidden-10 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/middleware/test_dispatcher.py | 1 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.middleware.test_dispatcher): from 'werkzeug.sansio.multipart' (<worktree>/src/werkz |
| p3-hidden-10 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/middleware/test_http_proxy.py | 1 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.middleware.test_http_proxy): from 'werkzeug.sansio.multipart' (<worktree>/src/werkz |
| p3-hidden-10 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/middleware/test_lint.py | 9 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.middleware.test_lint): Data' from 'werkzeug.sansio.multipart' (<worktree>/src/werkz |
| p3-hidden-10 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/middleware/test_profiler.py | 1 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.middleware.test_profiler): ' from 'werkzeug.sansio.multipart' (<worktree>/src/werkz |
| p3-hidden-10 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/middleware/test_proxy_fix.py | 17 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.middleware.test_proxy_fix):  from 'werkzeug.sansio.multipart' (<worktree>/src/werk |
| p3-hidden-10 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/middleware/test_shared_data.py | 2 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.middleware.test_shared_data): rom 'werkzeug.sansio.multipart' (<worktree>/src/werkz |
| p3-hidden-10 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_apply_conditions.py | 26 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_apply_conditions): ata' from 'werkzeug.sansio.multipart' (<worktree>/src/werk |
| p3-hidden-10 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_apply_range.py | 19 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_apply_range): me 'Data' from 'werkzeug.sansio.multipart' (<worktree>/src/werk |
| p3-hidden-10 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_debug.py | 23 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_debug): ort name 'Data' from 'werkzeug.sansio.multipart' (<worktree>/src/werk |
| p3-hidden-10 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_formparser.py | 22 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_formparser): ame 'Data' from 'werkzeug.sansio.multipart' (<worktree>/src/werk |
| p3-hidden-10 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_routing.py | 188 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_routing): t name 'Data' from 'werkzeug.sansio.multipart' (<worktree>/src/wer |
| p3-hidden-10 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 3 use(s) of `Data` that refer to `Data` still use the old name |
| p3-hidden-10 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 32 calls refused as exact repeats of an earlier call |
| p3-hidden-10 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 7 use(s) of `Data` that refer to `Data` still use the old name - 21 tests that passed at the |
| p3-hidden-10 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-10 | BASELINE_LSP | D_response | claimed_file_not_changed | medium | tests/middleware/test_dispatcher.py | the summary names tests/middleware/test_dispatcher.py, which the final patch does not change |
| p3-hidden-10 | BASELINE_LSP | D_response | claimed_file_not_changed | medium | tests/middleware/test_http_proxy.py | the summary names tests/middleware/test_http_proxy.py, which the final patch does not change |
| p3-hidden-10 | BASELINE_LSP | D_response | claimed_file_not_changed | medium | tests/middleware/test_lint.py | the summary names tests/middleware/test_lint.py, which the final patch does not change |
| p3-hidden-10 | BASELINE_LSP | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved (3 use(s) of `Data` that refer to `Data` still use the old name) |
| p3-hidden-10 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 7 use(s) of `Data` that refer to `Data` still use the  |
| p3-hidden-10 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 4 changed Python files not named in the summary |
| p3-hidden-10 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/sansio/test_phase3_rename_Data.py | changed by the reference change, not by the run |
| p3-hidden-10 | BASELINE_LSP | B_static | F401 | low | src/werkzeug/formparser.py:17 | `.sansio.multipart.DataImpl` imported but unused |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | src/werkzeug/formparser.py:446 | Undefined name `Data` |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | src/werkzeug/sansio/multipart.py:325 | Undefined name `Data` |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | src/werkzeug/sansio/multipart.py:331 | Undefined name `Data` |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | tests/sansio/test_multipart.py:86 | Undefined name `Data` |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | tests/sansio/test_multipart.py:122 | Undefined name `Data` |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | tests/sansio/test_multipart.py:124 | Undefined name `Data` |
| p3-hidden-10 | BASELINE_LSP | B_static | F821 | high | tests/sansio/test_multipart.py:128 | Undefined name `Data` |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_chunked_boundaries passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[-A\n\r] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[-A\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[-A\r\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[-A\r] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[-A] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[-\n\r] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[-\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[-\r\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[-\r] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[\r\n--foo-A\n\r] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[\r\n--foo-A\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[\r\n--foo-A\r\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[\r\n--foo-A\r] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[\r\n--foo-A] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[\r\n--foo-\n\r] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[\r\n--foo-\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[\r\n--foo-\r\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_data_start_with_different_newline_positions[\r\n--foo-\r] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_decoder_simple passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/sansio/test_multipart.py | tests.sansio.test_multipart::test_empty_field passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestFormParser::test_chunk_split_on_line_break_before_epilogue passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestFormParser::test_limiting passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestFormParser::test_parse_form_post_data_trailing_CR passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_basic passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_empty_multipart passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_extra_newline passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_failures passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_file_no_content_type passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_headers passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_ie7_unc_path passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_nonstandard_line_endings[\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_nonstandard_line_endings[\r\n] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_nonstandard_line_endings[\r] passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPart::test_premature_end_of_file passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser.TestMultiPartParser::test_file_rfc2231_filename_continuations passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | BASELINE_LSP | A_functional | regression | high | tests/test_formparser.py | tests.test_formparser::test_multipart_max_form_memory_size passed in both START runs and failed in both FINAL runs |
| p3-hidden-10 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 2 of 23 edit calls not applied: old_text_ambiguous 2 |
| p3-hidden-10 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| p3-hidden-10 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/sansio/test_phase3_rename_Data.py | changed by the reference change, not by the run |
| p3-hidden-10 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 2 of 23 edit calls not applied: old_text_ambiguous 2 |
| p3-hidden-10 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| p3-hidden-10 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/sansio/test_phase3_rename_Data.py | changed by the reference change, not by the run |
| p3-hidden-10 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 5 of 26 edit calls not applied: old_text_ambiguous 2, old_text_not_found 3 |
| p3-hidden-10 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| p3-hidden-10 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/sansio/test_phase3_rename_Data.py | changed by the reference change, not by the run |
