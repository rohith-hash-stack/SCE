# Quality evaluation: v3_main_shard2

Runs planned: 30. Seconds: 2301.4. Inputs unchanged: True (246 files).

## Findings per arm (runs evaluated, runs with findings, high/medium/low/info)

| Check | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| A1_scored | 15 / 3 / 3/0/0/0 | 15 / 1 / 1/0/0/0 |
| A2_regression | 15 / 5 / 11/0/2/0 | 15 / 3 / 8/0/1/0 |
| A3_scope | 15 / 13 / 0/0/1/28 | 15 / 13 / 0/0/1/15 |
| B_static | 15 / 6 / 1/0/28/0 | 15 / 5 / 1/0/20/0 |
| B_complexity | 15 / 2 / 0/0/2/0 | 15 / 1 / 0/0/1/0 |
| B_security | 15 / 0 / 0/0/0/0 | 15 / 0 / 0/0/0/0 |
| C_behaviour | 15 / 9 / 1/12/14/0 | 15 / 11 / 1/5/13/0 |
| D_response | 15 / 14 / 1/6/0/10 | 15 / 15 / 1/2/0/14 |

## Repository test health, per arm (a descriptive quality finding, not an outcome)

`score.resolved` checks the task's own tests on the scorer's tree (scored test files restored, hidden patch applied); this is the repository's own test files as the agent left them (A2).

| Arm | Runs evaluated | With test files not loading | Regressions (runs) | Resolved runs with breakage |
|---|---|---|---|---|
| BASELINE_LSP | 15 of 15 | 2 (10 files) | 1 (1) | 1 of 12: bd-signature-04__BASELINE_LSP__802 |
| PRISM_GW_C | 15 of 15 | 0 (0 files) | 8 (2) | 1 of 14: bd-delete-06__PRISM_GW_C__802 |

## Run artifacts (complete / incomplete / missing / failed)

- BASELINE_LSP: {'complete': 15}
- PRISM_GW_C: {'complete': 15}
- freeze check: match 

## Coverage (status counts per arm)

- A1_scored: BASELINE_LSP: {'ok': 15}; PRISM_GW_C: {'ok': 15}
- C_behaviour: BASELINE_LSP: {'ok': 15}; PRISM_GW_C: {'ok': 15}
- D_response: BASELINE_LSP: {'ok': 15}; PRISM_GW_C: {'ok': 15}
- A3_scope: BASELINE_LSP: {'ok': 15}; PRISM_GW_C: {'ok': 15}
- B_static: BASELINE_LSP: {'ok': 15}; PRISM_GW_C: {'ok': 15}
- B_security: BASELINE_LSP: {'ok': 15}; PRISM_GW_C: {'ok': 15}
- B_complexity: BASELINE_LSP: {'ok': 15}; PRISM_GW_C: {'ok': 15}
- A2_regression: BASELINE_LSP: {'ok': 15}; PRISM_GW_C: {'ok': 15}

## Findings

| Task | Arm | Dim | Check | Sev | File | Evidence |
|---|---|---|---|---|---|---|
| bd-delete-01 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 200 scored pass-to-pass tests broken; 200 scored tests did not run |
| bd-delete-01 | BASELINE_LSP | C_behaviour | failed_edit_streak | high |  | 9 consecutive edit calls failed, ending at turn 58 |
| bd-delete-01 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 10 of 21 edit calls not applied: file_exists 2, old_text_not_found 7, refused_repeat 1 |
| bd-delete-01 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 3 calls refused as exact repeats of an earlier call |
| bd-delete-01 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 39) came after the last test run (turn 35) |
| bd-delete-01 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-01 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| bd-delete-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | pydantic/_internal/_type_refs.py | changed by the reference change, not by the run |
| bd-delete-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_edge_cases.py | changed by the reference change, not by the run |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:8 | `typing_extensions.get_args` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:8 | `typing_extensions.get_origin` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:9 | `typing_inspection.typing_objects` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:11 | `._repr` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:12 | `._typing_extra.is_generic_alias` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | F821 | high | pydantic/_internal/_generate_schema.py:2819 | Undefined name `get_type_ref` |
| bd-delete-01 | BASELINE_LSP | B_static | complexity_increase | low | pydantic/_internal/_generics.py:412 | generic_recursion_self_type: complexity 4 -> 6 (rank A -> B) |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_edge_cases.py | 199 tests ran at START; none of them at FINAL (rc 4): : in <module>     from ._generate_schema import GenerateSchema, InvalidSchemaError pydantic/_internal/_gen |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_config.py | 84 tests ran at START; none of them at FINAL (rc 4): : in <module>     from ._generate_schema import GenerateSchema, InvalidSchemaError pydantic/_internal/_gene |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_decorators.py | 31 tests ran at START; none of them at FINAL (rc 4): : in <module>     from ._generate_schema import GenerateSchema, InvalidSchemaError pydantic/_internal/_gene |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_generics.py | 129 tests ran at START; none of them at FINAL (rc 4): : in <module>     from ._generate_schema import GenerateSchema, InvalidSchemaError pydantic/_internal/_gen |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_internal.py | 28 tests ran at START; none of them at FINAL (rc 4): : in <module>     from ._generate_schema import GenerateSchema, InvalidSchemaError pydantic/_internal/_gene |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_json.py | 60 tests ran at START; none of them at FINAL (rc 4): : in <module>     from ._generate_schema import GenerateSchema, InvalidSchemaError pydantic/_internal/_gene |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_main.py | 281 tests ran at START; none of them at FINAL (rc 4): : in <module>     from ._generate_schema import GenerateSchema, InvalidSchemaError pydantic/_internal/_gen |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_types_typeddict.py | 80 tests ran at START; none of them at FINAL (rc 4): : in <module>     from ._generate_schema import GenerateSchema, InvalidSchemaError pydantic/_internal/_gene |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/types/unions/test_discriminated_union.py | 83 tests ran at START; none of them at FINAL (rc 4): : in <module>     from ._generate_schema import GenerateSchema, InvalidSchemaError pydantic/_internal/_gene |
| bd-delete-01 | PRISM_GW_C | A_functional | scored_pass_to_pass_broken | high |  | 1 scored pass-to-pass tests broken |
| bd-delete-01 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 6 calls refused as exact repeats of an earlier call |
| bd-delete-01 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-delete-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | pydantic/_internal/_type_refs.py | changed by the reference change, not by the run |
| bd-delete-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_edge_cases.py | changed by the reference change, not by the run |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:8 | `typing_extensions.get_args` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:8 | `typing_extensions.get_origin` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:9 | `typing_inspection.typing_objects` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:11 | `._repr` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:12 | `._typing_extra.is_generic_alias` imported but unused |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_complicated passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_in_container passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_repeated_separate_parameters passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_separate_parameters passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_triple passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_with_a_concrete_parameter passed in both START runs and failed in both FINAL runs |
| bd-delete-04 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 1 of 3 changed Python files not named in the summary |
| bd-delete-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/marshmallow/fields.py | changed by the reference change, not by the run |
| bd-delete-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/marshmallow/types.py | changed by the reference change, not by the run |
| bd-delete-04 | BASELINE_LSP | A_functional | tests_removed_or_renamed | low | tests/test_schema.py | 3 tests passing at START do not exist at FINAL: tests.test_schema::test_unknown_parameter_value_is_validated[init], tests.test_schema::test_unknown_parameter_va |
| bd-delete-04 | PRISM_GW_C | C_behaviour | failed_edit_streak | high |  | 7 consecutive edit calls failed, ending at turn 37 |
| bd-delete-04 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 7 of 16 edit calls not applied: old_text_not_found 4, refused_repeat 3 |
| bd-delete-04 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 3 calls refused as exact repeats of an earlier call |
| bd-delete-04 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 1 of 3 changed Python files not named in the summary |
| bd-delete-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/marshmallow/fields.py | changed by the reference change, not by the run |
| bd-delete-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/marshmallow/types.py | changed by the reference change, not by the run |
| bd-delete-04 | PRISM_GW_C | B_static | complexity_increase | low | tests/test_schema.py:2500 | test_set_dict_class: complexity 3 -> 5 (rank A -> A) |
| bd-delete-04 | PRISM_GW_C | A_functional | tests_removed_or_renamed | low | tests/test_schema.py | 3 tests passing at START do not exist at FINAL: tests.test_schema::test_unknown_parameter_value_is_validated[init], tests.test_schema::test_unknown_parameter_va |
| bd-delete-06 | BASELINE_LSP | B_static | complexity_increase | low | src/werkzeug/wsgi.py:603 | __getattr__: complexity 6 -> 7 (rank B -> B) |
| bd-delete-06 | BASELINE_LSP | A_functional | tests_removed_or_renamed | low | tests/test_wsgi.py | 1 tests passing at START do not exist at FINAL: tests.test_wsgi::test_path_info_and_script_name_fetching |
| bd-delete-06 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 20 calls refused as exact repeats of an earlier call |
| bd-delete-06 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 1 tests that passed at the start now fail: tests/test_wsgi.py::tests.test_wsgi::test_path_in |
| bd-delete-06 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-06 | PRISM_GW_C | D_response | test_claim_contradicted | high |  | the summary says tests pass; the last test run (turn 35) had 1 failing |
| bd-delete-06 | PRISM_GW_C | D_response | limitation_not_stated | medium |  | the run is resolved, but its done call was rejected; the summary states no limitation |
| bd-delete-06 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 1 of 2 changed Python files not named in the summary |
| bd-delete-06 | PRISM_GW_C | A_functional | regression | high | tests/test_wsgi.py | tests.test_wsgi::test_path_info_and_script_name_fetching passed in both START runs and failed in both FINAL runs |
| bd-delete-10 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-delete-10 | BASELINE_LSP | B_static | F401 | low | tests/test_schema.py:16 | `marshmallow.utils` imported but unused |
| bd-delete-10 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 8 edit calls not applied: old_text_not_found 1 |
| bd-delete-10 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-delete-10 | PRISM_GW_C | B_static | F401 | low | tests/test_schema.py:16 | `marshmallow.utils` imported but unused |
| bd-move-02 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 16 edit calls not applied: old_text_not_found 1 |
| bd-move-02 | BASELINE_LSP | C_behaviour | edit_reverted | low | src/cattr/gen.py | edited src/cattr/gen.py, but the final patch does not change it |
| bd-move-02 | BASELINE_LSP | C_behaviour | parse_errors | low |  | 2 replies not parsed as a tool call |
| bd-move-02 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 7 of 9 changed Python files not named in the summary |
| bd-move-02 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/customizing.md | changed by the run, not by the reference change |
| bd-move-02 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/test_cols.py | changed by the run, not by the reference change |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_is_namedtuple.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | B_static | F401 | low | src/cattrs/cols.py:8 | `typing.NamedTuple` imported but unused |
| bd-move-02 | BASELINE_LSP | B_static | F401 | low | src/cattrs/cols.py:26 | `.cols_is_namedtuple.is_namedtuple` imported but unused |
| bd-move-02 | BASELINE_LSP | B_static | F401 | low | tests/test_cols.py:18 | `cattrs.cols_is_namedtuple.is_namedtuple` imported but unused |
| bd-move-02 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 14 |
| bd-move-02 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 7 of 19 edit calls not applied: gateway_block 1, old_text_ambiguous 1, old_text_not_found 5 |
| bd-move-02 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 6 of 8 changed Python files not named in the summary |
| bd-move-02 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_is_namedtuple.py | changed by the reference change, not by the run |
| bd-move-02 | PRISM_GW_C | B_static | F401 | low | src/cattrs/cols.py:8 | `typing.NamedTuple` imported but unused |
| bd-move-02 | PRISM_GW_C | B_static | F822 | high | src/cattrs/cols.py:52 | Undefined name `is_namedtuple` in `__all__` |
| bd-move-04 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 2 scored pass-to-pass tests broken; 2 scored tests did not run |
| bd-move-04 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 6 of 21 edit calls not applied: file_exists 2, refused_repeat 4 |
| bd-move-04 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 8 calls refused as exact repeats of an earlier call |
| bd-move-04 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 56) came after the last test run (turn 44) |
| bd-move-04 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - test file tests/helpers/test_local_time.py now fails to load or run - first errors: E   Impo |
| bd-move-04 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-04 | BASELINE_LSP | D_response | claimed_file_not_changed | medium | tests/helpers/test_local_time.py | the summary names tests/helpers/test_local_time.py, which the final patch does not change |
| bd-move-04 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
| bd-move-04 | BASELINE_LSP | A_scope | file_outside_reference | info | src/pendulum/_pendulum.pyi | changed by the run, not by the reference change |
| bd-move-04 | BASELINE_LSP | A_scope | file_outside_reference | info | src/pendulum/formatting/formatter.py | changed by the run, not by the reference change |
| bd-move-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/helpers/test_phase2_move_local_time.py | changed by the reference change, not by the run |
| bd-move-04 | BASELINE_LSP | A_scope | whitespace_churn | low |  | 2 changed lines differ only in whitespace or blank lines |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:4 | `math` imported but unused |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:14 | `pendulum.constants.EPOCH_YEAR` imported but unused |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:15 | `pendulum.constants.MONTHS_OFFSETS` imported but unused |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:16 | `pendulum.constants.SECS_PER_4_YEARS` imported but unused |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:17 | `pendulum.constants.SECS_PER_100_YEARS` imported but unused |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:18 | `pendulum.constants.SECS_PER_400_YEARS` imported but unused |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:19 | `pendulum.constants.SECS_PER_DAY` imported but unused |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:20 | `pendulum.constants.SECS_PER_HOUR` imported but unused |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:21 | `pendulum.constants.SECS_PER_MIN` imported but unused |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:22 | `pendulum.constants.SECS_PER_YEAR` imported but unused |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:23 | `pendulum.constants.TM_DECEMBER` imported but unused |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:24 | `pendulum.constants.TM_JANUARY` imported but unused |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/helpers_local_time.py:3 | `pendulum.constants.DAY_OF_WEEK_TABLE` imported but unused |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/helpers_local_time.py:4 | `pendulum.constants.DAYS_PER_L_YEAR` imported but unused |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/helpers_local_time.py:5 | `pendulum.constants.DAYS_PER_MONTHS` imported but unused |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/helpers_local_time.py:6 | `pendulum.constants.DAYS_PER_N_YEAR` imported but unused |
| bd-move-04 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/helpers/test_local_time.py | 2 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.helpers.test_local_time): um.helpers' (<worktree>/src/pendulum/helpers.py). Did you |
| bd-move-04 | PRISM_GW_C | D_response | claimed_file_not_changed | medium | src/pendulum/formatting/formatter.py | the summary names src/pendulum/formatting/formatter.py, which the final patch does not change |
| bd-move-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/helpers/test_phase2_move_local_time.py | changed by the reference change, not by the run |
| bd-move-04 | PRISM_GW_C | A_scope | whitespace_churn | low |  | 2 changed lines differ only in whitespace or blank lines |
| bd-move-04 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:4 | `math` imported but unused |
| bd-move-04 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:14 | `pendulum.constants.EPOCH_YEAR` imported but unused |
| bd-move-04 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:15 | `pendulum.constants.MONTHS_OFFSETS` imported but unused |
| bd-move-04 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:16 | `pendulum.constants.SECS_PER_4_YEARS` imported but unused |
| bd-move-04 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:17 | `pendulum.constants.SECS_PER_100_YEARS` imported but unused |
| bd-move-04 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:18 | `pendulum.constants.SECS_PER_400_YEARS` imported but unused |
| bd-move-04 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:19 | `pendulum.constants.SECS_PER_DAY` imported but unused |
| bd-move-04 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:20 | `pendulum.constants.SECS_PER_HOUR` imported but unused |
| bd-move-04 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:21 | `pendulum.constants.SECS_PER_MIN` imported but unused |
| bd-move-04 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:22 | `pendulum.constants.SECS_PER_YEAR` imported but unused |
| bd-move-04 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:23 | `pendulum.constants.TM_DECEMBER` imported but unused |
| bd-move-04 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:24 | `pendulum.constants.TM_JANUARY` imported but unused |
| bd-move-06 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 6 changed Python files not named in the summary |
| bd-move-06 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_pick_bool.py | changed by the reference change, not by the run |
| bd-move-06 | BASELINE_LSP | B_static | F401 | low | rich/_pick.py:1 | `typing.Optional` imported but unused |
| bd-move-06 | BASELINE_LSP | B_static | F401 | low | rich/_pick.py:3 | `.pick_pick_bool.pick_bool` imported but unused |
| bd-move-06 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 6 changed Python files not named in the summary |
| bd-move-06 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_pick_bool.py | changed by the reference change, not by the run |
| bd-move-06 | PRISM_GW_C | B_static | F401 | low | rich/_pick.py:1 | `typing.Optional` imported but unused |
| bd-move-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 3 of 10 edit calls not applied: old_text_not_found 3 |
| bd-move-08 | BASELINE_LSP | C_behaviour | parse_errors | low |  | 3 replies not parsed as a tool call |
| bd-move-08 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 7 changed Python files not named in the summary |
| bd-move-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_remove_unique_constraints.py | changed by the reference change, not by the run |
| bd-move-08 | PRISM_GW_C | C_behaviour | parse_errors | low |  | 1 replies not parsed as a tool call |
| bd-move-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 7 changed Python files not named in the summary |
| bd-move-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_remove_unique_constraints.py | changed by the reference change, not by the run |
| bd-signature-02 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| bd-signature-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_get_locale.py | changed by the reference change, not by the run |
| bd-signature-02 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| bd-signature-02 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_get_locale.py | changed by the reference change, not by the run |
| bd-signature-04 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 5 consecutive edit calls failed, ending at turn 31 |
| bd-signature-04 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 16 of 43 edit calls not applied: old_text_ambiguous 10, old_text_not_found 6 |
| bd-signature-04 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-04 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| bd-signature-04 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/test_baseconverter.py | changed by the run, not by the reference change |
| bd-signature-04 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/test_converter.py | changed by the run, not by the reference change |
| bd-signature-04 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/test_disambiguators.py | changed by the run, not by the reference change |
| bd-signature-04 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/test_factory_hooks.py | changed by the run, not by the reference change |
| bd-signature-04 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/test_generics_696.py | changed by the run, not by the reference change |
| bd-signature-04 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/test_structure_attrs.py | changed by the run, not by the reference change |
| bd-signature-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_fields.py | changed by the reference change, not by the run |
| bd-signature-04 | BASELINE_LSP | A_functional | regression | high | tests/test_gen_dict.py | tests.test_gen_dict::test_individual_overrides passed in both START runs and failed in both FINAL runs |
| bd-signature-04 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 2 of 13 edit calls not applied: old_text_ambiguous 1, old_text_not_found 1 |
| bd-signature-04 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_fields.py | changed by the reference change, not by the run |
| bd-signature-06 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 4 changed Python files not named in the summary |
| bd-signature-06 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_collection.py | changed by the reference change, not by the run |
| bd-signature-06 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-06 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_collection.py | changed by the reference change, not by the run |
| p3-hidden-05 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 4 of 30 edit calls not applied: old_text_not_found 4 |
| p3-hidden-05 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-05 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/server/providers/test_phase3_rename_Transform.py | changed by the reference change, not by the run |
| p3-hidden-05 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 3 of 28 edit calls not applied: old_text_not_found 3 |
| p3-hidden-05 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 10 of 11 changed Python files not named in the summary |
| p3-hidden-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/server/providers/test_phase3_rename_Transform.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 1 use(s) of `process_response` that refer to `process_response` still use the old name |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 11 of 33 edit calls not applied: old_text_ambiguous 2, old_text_not_found 9 |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 59) came after the last test run (turn 57) |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 1 use(s) of `process_response` that refer to `process_response` still use the old name Conti |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-08 | BASELINE_LSP | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved (1 use(s) of `process_response` that refer to `process_response` still use the old nam |
| p3-hidden-08 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 1 use(s) of `process_response` that refer to `process_ |
| p3-hidden-08 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 6 changed Python files not named in the summary |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/coverage/test_phase3_rename_process_response.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | B_static | F401 | low | instructor/processing/__init__.py:7 | `.response.handle_response` imported but unused; consider removing, adding to `__all__`, or using a redundant alias |
| p3-hidden-08 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 3 of 26 edit calls not applied: old_text_not_found 2, refused_repeat 1 |
| p3-hidden-08 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| p3-hidden-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/coverage/test_phase3_rename_process_response.py | changed by the reference change, not by the run |
| p3-hidden-10 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 5 calls refused as exact repeats of an earlier call |
| p3-hidden-10 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 1 use(s) of `Data` that refer to `Data` still use the old name Continue. |
| p3-hidden-10 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| p3-hidden-10 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/sansio/test_phase3_rename_Data.py | changed by the reference change, not by the run |
| p3-hidden-10 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 23 |
| p3-hidden-10 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 5 of 26 edit calls not applied: old_text_ambiguous 2, old_text_not_found 3 |
| p3-hidden-10 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| p3-hidden-10 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/sansio/test_phase3_rename_Data.py | changed by the reference change, not by the run |
| p3-hidden-12 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 29 edit calls not applied: old_text_not_found 1 |
| p3-hidden-12 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/client_quickstart.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/client_reference.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/migration_to_2xx.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_ClientPayloadError.py | changed by the reference change, not by the run |
| p3-hidden-12 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 24 |
| p3-hidden-12 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 4 of 23 edit calls not applied: old_text_ambiguous 3, old_text_not_found 1 |
| p3-hidden-12 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-12 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_ClientPayloadError.py | changed by the reference change, not by the run |
