# Quality evaluation: breadth_pilot

Runs planned: 12. Seconds: 2420.9. Inputs unchanged: True (101 files).

## Findings per arm (runs evaluated, runs with findings, high/medium/low/info)

| Check | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| A1_scored | 6 / 1 / 2/0/0/0 | 6 / 0 / 0/0/0/0 |
| A2_regression | 6 / 2 / 14/0/0/0 | 6 / 1 / 15/0/1/0 |
| A3_scope | 6 / 5 / 0/0/1/20 | 6 / 5 / 0/0/0/9 |
| B_static | 6 / 3 / 0/1/4/0 | 6 / 3 / 7/0/4/0 |
| B_complexity | 6 / 1 / 0/0/2/0 | 6 / 1 / 0/0/1/0 |
| B_security | 6 / 0 / 0/0/0/0 | 6 / 1 / 0/0/1/0 |
| C_behaviour | 6 / 4 / 2/6/7/0 | 6 / 1 / 0/4/1/0 |
| D_response | 6 / 4 / 0/1/0/3 | 6 / 5 / 0/0/0/5 |

## Repository test health, per arm (a descriptive quality finding, not an outcome)

`score.resolved` checks the task's own tests on the scorer's tree (scored test files restored, hidden patch applied); this is the repository's own test files as the agent left them (A2).

| Arm | Runs evaluated | With test files not loading | Regressions (runs) | Resolved runs with breakage |
|---|---|---|---|---|
| BASELINE_LSP | 6 of 6 | 2 (14 files) | 0 (0) | 1 of 5: r4s-delete-09__BASELINE_LSP__400 |
| PRISM_GW_C | 6 of 6 | 1 (1 files) | 14 (1) | 1 of 6: r4s-delete-09__PRISM_GW_C__400 |

## Run artifacts (complete / incomplete / missing / failed)

- BASELINE_LSP: {'complete': 6}
- PRISM_GW_C: {'complete': 6}
- freeze check: match 

## Coverage (status counts per arm)

- A1_scored: BASELINE_LSP: {'ok': 6}; PRISM_GW_C: {'ok': 6}
- C_behaviour: BASELINE_LSP: {'ok': 6}; PRISM_GW_C: {'ok': 6}
- D_response: BASELINE_LSP: {'ok': 6}; PRISM_GW_C: {'ok': 6}
- A3_scope: BASELINE_LSP: {'ok': 6}; PRISM_GW_C: {'ok': 6}
- B_static: BASELINE_LSP: {'ok': 6}; PRISM_GW_C: {'ok': 6}
- B_security: BASELINE_LSP: {'ok': 6}; PRISM_GW_C: {'ok': 6}
- B_complexity: BASELINE_LSP: {'ok': 6}; PRISM_GW_C: {'ok': 6}
- A2_regression: BASELINE_LSP: {'ok': 6}; PRISM_GW_C: {'ok': 6}

## Findings

| Task | Arm | Dim | Check | Sev | File | Evidence |
|---|---|---|---|---|---|---|
| p2-move-01 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| p2-move-01 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 5 changed Python files not named in the summary |
| p2-move-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_iter_spider_classes.py | changed by the reference change, not by the run |
| p2-move-01 | BASELINE_LSP | B_static | F401 | low | scrapy/utils/spider.py:13 | `types.ModuleType` imported but unused |
| p2-move-01 | BASELINE_LSP | B_static | F821 | medium | scrapy/utils/spider_iter_spider_classes.py:9 | Undefined name `Iterable` |
| p2-move-01 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 5 changed Python files not named in the summary |
| p2-move-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_iter_spider_classes.py | changed by the reference change, not by the run |
| p2-move-01 | PRISM_GW_C | B_static | F401 | low | scrapy/utils/spider.py:13 | `types.ModuleType` imported but unused |
| p2-signature-01 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| p2-signature-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_parse_dict_header.py | changed by the reference change, not by the run |
| p2-signature-01 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| p2-signature-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_parse_dict_header.py | changed by the reference change, not by the run |
| p3-hidden-03 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 315 scored pass-to-pass tests broken; 321 scored tests did not run |
| p3-hidden-03 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 1 use(s) of `from_header` that refer to `Range.from_header` still use the old name |
| p3-hidden-03 | BASELINE_LSP | C_behaviour | failed_edit_streak | high |  | 26 consecutive edit calls failed, ending at turn 42 |
| p3-hidden-03 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 26 of 30 edit calls not applied: old_text_not_found 2, refused_repeat 24 |
| p3-hidden-03 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 43 calls refused as exact repeats of an earlier call |
| p3-hidden-03 | BASELINE_LSP | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| p3-hidden-03 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 15 use(s) of `from_header` that refer to `Range.from_header` still use the old name - test f |
| p3-hidden-03 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/sansio/request.py | changed by the reference change, not by the run |
| p3-hidden-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_datastructures.py | changed by the reference change, not by the run |
| p3-hidden-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_http.py | changed by the reference change, not by the run |
| p3-hidden-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_from_header.py | changed by the reference change, not by the run |
| p3-hidden-03 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_datastructures.py | 100 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_datastructures): rom_header'. Did you mean: 'to_header'? =================== |
| p3-hidden-03 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_http.py | 121 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_http): rom_header'. Did you mean: 'to_header'? =========================== s |
| p3-hidden-03 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_apply_range.py | 19 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_apply_range): rom_header'. Did you mean: 'to_header'? ======================= |
| p3-hidden-03 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_wrappers.py | 81 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_wrappers): rom_header'. Did you mean: 'to_header'? ========================== |
| p3-hidden-03 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/sansio/test_request.py | 15 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.sansio.test_request): rom_header'. Did you mean: 'to_header'? ==================== |
| p3-hidden-03 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_apply_conditions.py | 26 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_apply_conditions): rom_header'. Did you mean: 'to_header'? ================== |
| p3-hidden-03 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_send_file.py | 31 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_send_file): rom_header'. Did you mean: 'to_header'? ========================= |
| p3-hidden-03 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_utils.py | 36 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_utils): rom_header'. Did you mean: 'to_header'? =========================== s |
| p3-hidden-03 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 5 changed Python files not named in the summary |
| p3-hidden-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_from_header.py | changed by the reference change, not by the run |
| p3-hidden-15 | BASELINE_LSP | C_behaviour | failed_edit_streak | high |  | 12 consecutive edit calls failed, ending at turn 57 |
| p3-hidden-15 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 17 of 40 edit calls not applied: old_text_not_found 7, refused_repeat 10 |
| p3-hidden-15 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 11 calls refused as exact repeats of an earlier call |
| p3-hidden-15 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 7 of 9 changed Python files not named in the summary |
| p3-hidden-15 | BASELINE_LSP | A_scope | file_outside_reference | info | litestar/connection/base.py | changed by the run, not by the reference change |
| p3-hidden-15 | BASELINE_LSP | A_scope | file_outside_reference | info | litestar/middleware/session/client_side.py | changed by the run, not by the reference change |
| p3-hidden-15 | BASELINE_LSP | A_scope | file_outside_reference | info | litestar/security/session_auth/middleware.py | changed by the run, not by the reference change |
| p3-hidden-15 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/unit/test_middleware/test_session/test_phase3_rename_SessionMiddleware.py | changed by the reference change, not by the run |
| p3-hidden-15 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-15 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/unit/test_middleware/test_session/test_phase3_rename_SessionMiddleware.py | changed by the reference change, not by the run |
| r4s-delete-08 | BASELINE_LSP | B_static | F401 | low | src/werkzeug/_internal.py:7 | `wsgiref.types` imported but unused |
| r4s-delete-08 | BASELINE_LSP | B_static | F401 | low | src/werkzeug/_internal.py:10 | `.wrappers.request.Request` imported but unused |
| r4s-delete-08 | BASELINE_LSP | B_static | complexity_increase | low | src/werkzeug/exceptions.py:162 | HTTPException.get_response: complexity 6 -> 7 (rank B -> B) |
| r4s-delete-08 | BASELINE_LSP | B_static | complexity_increase | low | src/werkzeug/test.py:1231 | run_wsgi_app: complexity 8 -> 9 (rank B -> B) |
| r4s-delete-08 | PRISM_GW_C | B_static | F401 | low | src/werkzeug/_internal.py:7 | `wsgiref.types` imported but unused |
| r4s-delete-08 | PRISM_GW_C | B_static | F401 | low | src/werkzeug/_internal.py:10 | `.wrappers.request.Request` imported but unused |
| r4s-delete-08 | PRISM_GW_C | B_security | B101 | low | src/werkzeug/exceptions.py:186 | Use of assert detected. The enclosed code will be removed when compiling to optimised byte code. |
| r4s-delete-08 | PRISM_GW_C | B_static | complexity_increase | low | src/werkzeug/exceptions.py:162 | HTTPException.get_response: complexity 6 -> 7 (rank B -> B) |
| r4s-delete-09 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 6 edit calls not applied: file_exists 1 |
| r4s-delete-09 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 33 calls refused as exact repeats of an earlier call |
| r4s-delete-09 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 16) came after the last test run (turn 8) |
| r4s-delete-09 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - test file tests/unit/test_kwargs/test_param_markers.py now fails to load or run - test file  |
| r4s-delete-09 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| r4s-delete-09 | BASELINE_LSP | D_response | scoped_test_claim_unverified | medium | tests/unit/test_typing.py | the summary says the tests in tests/unit/test_typing.py pass; no test run's recorded output names it (the recorded output is only its head) |
| r4s-delete-09 | BASELINE_LSP | A_scope | reference_file_not_changed | info | litestar/_signature/utils.py | changed by the reference change, not by the run |
| r4s-delete-09 | BASELINE_LSP | A_scope | reference_file_not_changed | info | litestar/dto/dataclass_dto.py | changed by the reference change, not by the run |
| r4s-delete-09 | BASELINE_LSP | A_scope | reference_file_not_changed | info | litestar/typing.py | changed by the reference change, not by the run |
| r4s-delete-09 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/unit/test_kwargs/test_param_markers.py | changed by the reference change, not by the run |
| r4s-delete-09 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/unit/test_kwargs/test_reserved_kwargs_injection.py | changed by the reference change, not by the run |
| r4s-delete-09 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/unit/test_openapi/test_parameters.py | changed by the reference change, not by the run |
| r4s-delete-09 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/unit/test_params.py | changed by the reference change, not by the run |
| r4s-delete-09 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/unit/test_plugins/test_base.py | changed by the reference change, not by the run |
| r4s-delete-09 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/unit/test_signature/test_validation.py | changed by the reference change, not by the run |
| r4s-delete-09 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/unit/test_typing.py | changed by the reference change, not by the run |
| r4s-delete-09 | BASELINE_LSP | A_scope | whitespace_churn | low |  | 1 changed lines differ only in whitespace or blank lines |
| r4s-delete-09 | BASELINE_LSP | B_static | F401 | low | litestar/params.py:35 | `litestar.utils.deprecated` imported but unused |
| r4s-delete-09 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/unit/test_kwargs/test_param_markers.py | 25 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.unit.test_kwargs.test_param_markers): e 'Dependency' from 'litestar.params' (<work |
| r4s-delete-09 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/unit/test_kwargs/test_reserved_kwargs_injection.py | 49 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.unit.test_kwargs.test_reserved_kwargs_injection): y' from 'litestar.params' (<work |
| r4s-delete-09 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/unit/test_openapi/test_parameters.py | 23 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.unit.test_openapi.test_parameters): ame 'Dependency' from 'litestar.params' (<work |
| r4s-delete-09 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/unit/test_params.py | 33 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.unit.test_params): : cannot import name 'Dependency' from 'litestar.params' (<work |
| r4s-delete-09 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/unit/test_plugins/test_base.py | 14 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.unit.test_plugins.test_base): port name 'Dependency' from 'litestar.params' (<work |
| r4s-delete-09 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/unit/test_signature/test_validation.py | 13 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.unit.test_signature.test_validation): e 'Dependency' from 'litestar.params' (<work |
| r4s-delete-09 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 5 consecutive edit calls failed, ending at turn 59 |
| r4s-delete-09 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 9 of 31 edit calls not applied: bad_arguments 1, gateway_block 5, old_text_not_found 3 |
| r4s-delete-09 | PRISM_GW_C | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 52) came after the last test run (turn 44) |
| r4s-delete-09 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - test file tests/unit/test_plugins/test_base.py now fails to load or run - 14 tests that pass |
| r4s-delete-09 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| r4s-delete-09 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| r4s-delete-09 | PRISM_GW_C | A_scope | reference_file_not_changed | info | litestar/_signature/utils.py | changed by the reference change, not by the run |
| r4s-delete-09 | PRISM_GW_C | A_scope | reference_file_not_changed | info | litestar/dto/dataclass_dto.py | changed by the reference change, not by the run |
| r4s-delete-09 | PRISM_GW_C | A_scope | reference_file_not_changed | info | litestar/typing.py | changed by the reference change, not by the run |
| r4s-delete-09 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/unit/test_plugins/test_base.py | changed by the reference change, not by the run |
| r4s-delete-09 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/unit/test_typing.py | changed by the reference change, not by the run |
| r4s-delete-09 | PRISM_GW_C | B_static | F401 | low | litestar/params.py:36 | `litestar.utils.deprecated` imported but unused |
| r4s-delete-09 | PRISM_GW_C | B_static | F821 | high | tests/unit/test_kwargs/test_reserved_kwargs_injection.py:353 | Undefined name `Empty` |
| r4s-delete-09 | PRISM_GW_C | B_static | F821 | high | tests/unit/test_openapi/test_parameters.py:212 | Undefined name `Empty` |
| r4s-delete-09 | PRISM_GW_C | B_static | F821 | high | tests/unit/test_openapi/test_parameters.py:237 | Undefined name `Empty` |
| r4s-delete-09 | PRISM_GW_C | B_static | F821 | high | tests/unit/test_params.py:70 | Undefined name `Empty` |
| r4s-delete-09 | PRISM_GW_C | B_static | F821 | high | tests/unit/test_params.py:90 | Undefined name `Empty` |
| r4s-delete-09 | PRISM_GW_C | B_static | F821 | high | tests/unit/test_signature/test_validation.py:55 | Undefined name `Empty` |
| r4s-delete-09 | PRISM_GW_C | B_static | F821 | high | tests/unit/test_signature/test_validation.py:71 | Undefined name `Empty` |
| r4s-delete-09 | PRISM_GW_C | A_functional | tests_removed_or_renamed | low | tests/unit/test_kwargs/test_param_markers.py | 1 tests passing at START do not exist at FINAL: tests.unit.test_kwargs.test_param_markers::test_deprecated_dependency_marker |
| r4s-delete-09 | PRISM_GW_C | A_functional | regression | high | tests/unit/test_kwargs/test_reserved_kwargs_injection.py | tests.unit.test_kwargs.test_reserved_kwargs_injection::test_data_kwarg_in_dependency[delete-DELETE-204] passed in both START runs and failed in both FINAL runs |
| r4s-delete-09 | PRISM_GW_C | A_functional | regression | high | tests/unit/test_kwargs/test_reserved_kwargs_injection.py | tests.unit.test_kwargs.test_reserved_kwargs_injection::test_data_kwarg_in_dependency[patch-PATCH-200] passed in both START runs and failed in both FINAL runs |
| r4s-delete-09 | PRISM_GW_C | A_functional | regression | high | tests/unit/test_kwargs/test_reserved_kwargs_injection.py | tests.unit.test_kwargs.test_reserved_kwargs_injection::test_data_kwarg_in_dependency[post-POST-201] passed in both START runs and failed in both FINAL runs |
| r4s-delete-09 | PRISM_GW_C | A_functional | regression | high | tests/unit/test_kwargs/test_reserved_kwargs_injection.py | tests.unit.test_kwargs.test_reserved_kwargs_injection::test_data_kwarg_in_dependency[put-PUT-200] passed in both START runs and failed in both FINAL runs |
| r4s-delete-09 | PRISM_GW_C | A_functional | regression | high | tests/unit/test_openapi/test_parameters.py | tests.unit.test_openapi.test_parameters::test_dependency_not_in_doc_params_if_not_provided passed in both START runs and failed in both FINAL runs |
| r4s-delete-09 | PRISM_GW_C | A_functional | regression | high | tests/unit/test_openapi/test_parameters.py | tests.unit.test_openapi.test_parameters::test_dependency_params_in_docs_if_dependency_provided_deprecated passed in both START runs and failed in both FINAL run |
| r4s-delete-09 | PRISM_GW_C | A_functional | regression | high | tests/unit/test_params.py | tests.unit.test_params::test_dependency_default_is_not_treated_as_query_parameter passed in both START runs and failed in both FINAL runs |
| r4s-delete-09 | PRISM_GW_C | A_functional | regression | high | tests/unit/test_params.py | tests.unit.test_params::test_dependency_defaults_deprecated[13] passed in both START runs and failed in both FINAL runs |
| r4s-delete-09 | PRISM_GW_C | A_functional | regression | high | tests/unit/test_params.py | tests.unit.test_params::test_dependency_defaults_deprecated[None] passed in both START runs and failed in both FINAL runs |
| r4s-delete-09 | PRISM_GW_C | A_functional | regression | high | tests/unit/test_params.py | tests.unit.test_params::test_dependency_skip_validation_deprecated passed in both START runs and failed in both FINAL runs |
| r4s-delete-09 | PRISM_GW_C | A_functional | regression | high | tests/unit/test_params.py | tests.unit.test_params::test_parsing_of_dependency_as_annotated_deprecated passed in both START runs and failed in both FINAL runs |
| r4s-delete-09 | PRISM_GW_C | A_functional | regression | high | tests/unit/test_params.py | tests.unit.test_params::test_parsing_of_dependency_as_default passed in both START runs and failed in both FINAL runs |
| r4s-delete-09 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/unit/test_plugins/test_base.py | 14 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.unit.test_plugins.test_base): port name 'Dependency' from 'litestar.params' (<work |
| r4s-delete-09 | PRISM_GW_C | A_functional | regression | high | tests/unit/test_signature/test_validation.py | tests.unit.test_signature.test_validation::test_dependency_validation_failure_raises_500 passed in both START runs and failed in both FINAL runs |
| r4s-delete-09 | PRISM_GW_C | A_functional | regression | high | tests/unit/test_signature/test_validation.py | tests.unit.test_signature.test_validation::test_validation_failure_raises_400 passed in both START runs and failed in both FINAL runs |
