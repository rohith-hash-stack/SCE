# Quality evaluation: breadth_shard1

Runs planned: 24. Seconds: 5045.7. Inputs unchanged: True (190 files).

## Findings per arm (runs evaluated, runs with findings, high/medium/low/info)

| Check | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| A1_scored | 12 / 4 / 6/0/0/0 | 12 / 3 / 3/0/0/0 |
| A2_regression | 12 / 5 / 579/0/0/0 | 12 / 3 / 27/0/0/0 |
| A3_scope | 12 / 12 / 0/0/1/21 | 12 / 12 / 0/0/0/22 |
| B_static | 12 / 7 / 3/5/24/0 | 12 / 6 / 2/0/22/0 |
| B_complexity | 12 / 1 / 0/0/1/0 | 12 / 0 / 0/0/0/0 |
| B_security | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| C_behaviour | 12 / 5 / 0/7/5/0 | 12 / 7 / 0/6/7/0 |
| D_response | 12 / 12 / 0/5/0/9 | 12 / 12 / 0/3/0/9 |

## Repository test health, per arm (a descriptive quality finding, not an outcome)

`score.resolved` checks the task's own tests on the scorer's tree (scored test files restored, hidden patch applied); this is the repository's own test files as the agent left them (A2).

| Arm | Runs evaluated | With test files not loading | Regressions (runs) | Resolved runs with breakage |
|---|---|---|---|---|
| BASELINE_LSP | 12 of 12 | 4 (36 files) | 543 (2) | 1 of 8: bd-delete-01__BASELINE_LSP__403 |
| PRISM_GW_C | 12 of 12 | 3 (27 files) | 0 (0) | 0 of 9: none |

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
| bd-delete-01 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 200 scored pass-to-pass tests broken; 200 scored tests did not run |
| bd-delete-01 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 14 calls refused as exact repeats of an earlier call |
| bd-delete-01 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 44) came after the last test run (turn 42) |
| bd-delete-01 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - test file tests/test_edge_cases.py now fails to load or run - first errors: E   ImportError: |
| bd-delete-01 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-01 | BASELINE_LSP | D_response | claimed_file_not_changed | medium | tests/test_edge_cases.py | the summary names tests/test_edge_cases.py, which the final patch does not change |
| bd-delete-01 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
| bd-delete-01 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-delete-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | pydantic/_internal/_type_refs.py | changed by the reference change, not by the run |
| bd-delete-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_edge_cases.py | changed by the reference change, not by the run |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:8 | `typing_extensions.get_args` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:8 | `typing_extensions.get_origin` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:9 | `typing_inspection.typing_objects` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:11 | `._repr` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:12 | `._typing_extra.is_generic_alias` imported but unused |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_edge_cases.py | 199 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_edge_cases): ^^^^^^^^^^^^^^^^^^ tests/test_edge_cases.py:33: in <module>     |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_base_config_custom_init_signature passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_base_config_custom_init_signature_with_no_var_kw passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_base_config_does_not_use_reserved_word passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_base_config_extra_allow_conflict_custom_signature passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_base_config_extra_allow_conflict_twice passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_base_config_extra_allow_no_conflict passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_base_config_parse_model_with_strict_config_disabled passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_base_config_private_attribute_intersection_with_extra_field passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_base_config_properly_converted_to_dict passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_base_config_use_field_name passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_finite_float_config passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_immutable_copy_with_frozen passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_namedtuple_arbitrary_type passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_str_strip_whitespace[False-  123  -  123  ] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_str_strip_whitespace[True-  123  -123] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_str_strip_whitespace[True-  123\t\n-123] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_str_to_lower[False-ABCDefG-ABCDefG] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_str_to_lower[True-ABCDefG-abcdefg] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_str_to_upper[False-ABCDefG-ABCDefG] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_str_to_upper[True-ABCDefG-ABCDEFG] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_validate_by_name_config[False-False-bar-expectation2] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_validate_by_name_config[False-False-bar_-expectation3] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_validate_by_name_config[False-True-bar-expectation0] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_validate_by_name_config[False-True-bar_-expectation1] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_validate_by_name_config[True-False-bar-expectation6] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_validate_by_name_config[True-False-bar_-expectation7] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_validate_by_name_config[True-True-bar-expectation4] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config.TestsBaseConfig::test_validate_by_name_config[True-True-bar_-expectation5] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_dataclass_defer_build[False] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_dataclass_defer_build[True] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_inf_nan_disabled[Decimal-Inf] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_inf_nan_disabled[Decimal-NaN] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_inf_nan_disabled[float-Inf] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_inf_nan_disabled[float-NaN] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_inf_nan_enabled[Decimal-Inf] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_inf_nan_enabled[Decimal-NaN] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_inf_nan_enabled[float-Inf] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_inf_nan_enabled[float-NaN] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_inheritance_with_annotations passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_is_not_inherited_in_model_fields passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_key_deprecation passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_model_defer_build[False] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_model_defer_build[True] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_model_defer_build_nested[False] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_model_defer_build_nested[True] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_model_defer_build_ser_first passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_model_type_adapter_defer_build[False] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_model_type_adapter_defer_build[True] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_config_validation_error_cause passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_dataclass_allows_model_config_as_model_field passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_dataclass_defer_build_override_on_rebuild_dataclass passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_defer_build_json_schema passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_dynamic_default passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_empty_config_with_annotations passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_generate_schema_deprecation_warning passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_hide_input_in_errors[config0-type=string_type, input_value=123, input_type=int] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_hide_input_in_errors[config1-type=string_type, input_value=123, input_type=int] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_hide_input_in_errors[config2-type=string_type] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_invalid_extra passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_json_encoders_model passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_multiple_inheritance_config passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_partial_creation_with_defer_build passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_populate_by_name_still_effective passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_user_error_on_alias_settings passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_with_config_disallowed_with_model passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_with_config_keyword_argument_deprecated passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_config.py | tests.test_config::test_with_config_kwargs passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_decorators.py | tests.test_decorators::test_decorator_info_not_mutated passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_decorators.py | tests.test_decorators::test_plain_class_not_mutated passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_alongside_concrete_generics passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_arguments_count_validation passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_cache_keys_are_hashable passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_caches_get_cleaned_up passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_caches_get_cleaned_up_with_aliased_parametrized_bases passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_child_schema passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_circular_generic_refs_get_cleaned_up passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_classvar passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_complex_nesting passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_config_is_inherited passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_construct_generic_model_with_validation passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_construct_other_generic_model_with_validation passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_cover_cache passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_custom_generic_naming passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_custom_schema passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_custom_sequence_behavior passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_deep_generic passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_deep_generic_with_inner_typevar passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_deep_generic_with_multiple_inheritance passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_deep_generic_with_multiple_typevars passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_deep_generic_with_referenced_generic passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_deep_generic_with_referenced_inner_generic passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_default_argument passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_default_argument_for_typevar passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_double_parameterize_error passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_double_typevar_substitution passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_enum_generic passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_annotated passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_any_or_never passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_config passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_enum passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_enum_bound passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_enums passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_field passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_intenum_bound passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_literal passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_model_caching_detect_order_of_union_args_basic passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_model_from_function_pickle_fail passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_model_pickle passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_model_pickle_different_module passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_model_redefined_without_cache_fail passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_name passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_namedtuple passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_none passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursion_contextvar passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_complicated passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_in_container passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_parametrized passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_parametrized_with_model passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_parametrized_with_model_subclass passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_repeated_separate_parameters passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_separate_parameters passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_triple passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_with_a_concrete_parameter passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_subclass passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_subclass_of_concrete_generic passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_subclass_with_extra_type passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_subclass_with_extra_type_requires_all_params passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_subclass_with_extra_type_with_hint_message passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_subclass_with_partial_application passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_with_allow_extra passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_with_callable passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_with_not_required_in_typed_dict passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_with_partial_callable passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_with_referenced_generic_type_1 passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_with_referenced_generic_type_bound passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_with_referenced_generic_type_constraints passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_with_referenced_generic_union_type_bound passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_with_referenced_nested_typevar passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_with_user_defined_generic_field passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generics_parameterization_not_hashable passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generics_reused passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generics_work_with_many_parametrized_base_models passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_iter_contained_typevars passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_methods_are_inherited passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_multi_inheritance_generic_binding passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_multi_inheritance_generic_defaults passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_multilevel_generic_binding passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_multiple_specification passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_must_inherit_from_generic passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_nested passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_nested_identity_parameterization passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_no_generic_base passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_non_generic_field passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_optional_value passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_parameter_count passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_parametrize_with_basemodel passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_paramspec_is_usable passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_parent_field_parametrization passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_parse_generic_json passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_partial_specification passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_partial_specification_instantiation passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_partial_specification_instantiation_bounded passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_partial_specification_name passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_partial_specification_with_inner_typevar passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_replace_types passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_replace_types_with_user_defined_generic_type_field passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_required_value passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_revalidation_against_any passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_revalidation_with_basic_inference passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_revalidation_without_explicit_parametrization passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_reverse_order_generic_hashability passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_serialize_typevars_default_and_bound_with_user_model passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_serialize_unsubstituted_typevars_bound passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_serialize_unsubstituted_typevars_bound_default_supported passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_serialize_unsubstituted_typevars_variants[constraint] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_serialize_unsubstituted_typevars_variants[default] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_slots_forwarded_from_generic_class passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_subclass_can_be_genericized passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_type_var_default_referencing_other_type_var passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_typevar_parametrization passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_typevars_default_model_validation_error passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_value_validation passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_internal.py | tests.test_internal::test_core_schema_with_deeply_nested_schema_with_multiple_references_gets_inlined[False] passed in both START runs and failed in both FINAL  |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_internal.py | tests.test_internal::test_core_schema_with_deeply_nested_schema_with_multiple_references_gets_inlined[True] passed in both START runs and failed in both FINAL r |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_internal.py | tests.test_internal::test_core_schema_with_different_reference_depths_gets_inlined[False] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_internal.py | tests.test_internal::test_core_schema_with_different_reference_depths_gets_inlined[True] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_internal.py | tests.test_internal::test_core_schema_with_model_used_in_multiple_places[False] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_internal.py | tests.test_internal::test_core_schema_with_model_used_in_multiple_places[True] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_json.py | 60 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_json): ^^^^^^^^^^^^^^^^^^^^^^^^ tests/test_json.py:19: in <module>     from p |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_allow_extra passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_allow_extra_from_attributes[allow] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_allow_extra_from_attributes[forbid] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_allow_extra_from_attributes[ignore] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_allow_extra_repr passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_annotated_final passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_any passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_arbitrary_type_allowed_validation_fails passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_arbitrary_type_allowed_validation_success passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_arbitrary_types_not_allowed passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_assign_extra_no_validate passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_assign_extra_validate passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_bare_type_type_validation_fails[Type] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_bare_type_type_validation_fails[type] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_bare_type_type_validation_success[Type] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_bare_type_type_validation_success[type] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_base_config_type_hinting passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_class_kwargs_config passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_class_kwargs_config_and_attr_conflict passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_class_var passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_comparing passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_custom_init_subclass_params passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_custom_protected_namespace passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_customize_type_constraints_order passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_deeper_recursive_model passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_copy passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_called_once passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_called_once_2 passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_field passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_not_called_union_ok[dataclass] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_not_called_union_ok[model] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_not_called_union_ok[typed_dict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_parse passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_validate_children passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_validated_data_arg passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_validated_data_arg_not_required passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_validated_data_not_called_if_input_validation_error[dataclass] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_validated_data_not_called_if_input_validation_error[model] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_validated_data_not_called_if_input_validation_error[typed_dict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_validated_data_not_called_if_missing_value_validation_error[dataclass] passed in both START runs and failed in both FINAL  |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_validated_data_not_called_if_missing_value_validation_error[model] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_validated_data_not_called_if_missing_value_validation_error[typed_dict] passed in both START runs and failed in both FINAL |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_validated_data_not_called_if_validate_default_validation_error[dataclass] passed in both START runs and failed in both FIN |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_validated_data_not_called_if_validate_default_validation_error[model] passed in both START runs and failed in both FINAL r |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_factory_validated_data_not_called_if_validate_default_validation_error[typed_dict] passed in both START runs and failed in both FI |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_default_hash_function_overrides_default_hash_function passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_deferred_core_schema[False] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_deferred_core_schema[True] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_del_model_attr passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_del_model_attr_error passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_del_model_attr_with_private_attrs passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_del_model_attr_with_private_attrs_error passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_del_model_attr_with_private_attrs_twice_error passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_deprecated_annotated_final_field_decl_with_default_val[no-arg] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_deprecated_annotated_final_field_decl_with_default_val[with-arg] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_deprecated_final_field_decl_with_default_val[no-arg] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_deprecated_final_field_decl_with_default_val[with-arg] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_dict_exclude_unset_populated_by_alias passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_dict_exclude_unset_populated_by_alias_with_extra passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_dict_with_extra_keys passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_dir_fields passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_enum_raw passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_enum_values[Foo.FOO] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_enum_values[foo] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_equality_delegation passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_exclude_defaults passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_exclude_unset_dict passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_exclude_unset_recursive passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_extra_allowed passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_extra_behavior_not_a_dict passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_extra_broken_via_pydantic_extra_interference passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_extra_equality passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_extra_equality_runtime_override passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_extra_generic_class passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_extra_generic_class_subclass passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_extra_ignored passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_extra_validator_field passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_extra_validator_keys passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_extra_validator_named passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_extra_validator_scalar passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_field_by_default_is_not_frozen passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_field_exclude passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_field_exclude_if passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_field_name_deprecated_method_name passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_field_order passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_field_order_is_preserved_with_extra passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_fields_set passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_final_field_reassignment passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_forbidden_extra_fails passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_forbidden_extra_success passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_from_attributes_attributeerror_subclass passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_frozen_field passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_frozen_field_decl_without_default_val[field-no-arg] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_frozen_field_decl_without_default_val[field-with-arg] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_frozen_field_decl_without_default_val[none-no-arg] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_frozen_field_decl_without_default_val[none-with-arg] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_frozen_field_with_validate_assignment passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_frozen_model passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_frozen_model_cached_property passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_frozen_with_hashable_fields_are_hashable passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_frozen_with_unhashable_fields_are_not_hashable passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_get_core_schema_return_new_ref passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_get_core_schema_unpacks_refs_for_source_type passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_hash_function_empty_model passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_hash_function_give_different_result_for_different_object passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_hash_function_works_when_instance_dict_modified passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_hash_method_is_inherited_for_frozen_models passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_help passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_ignored_types passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_inherited_class_vars passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_inherited_model_field_copy passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_literal_enum_values passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_literal_use_enum_values_multi_type[enum-StrFoo.FOO] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_literal_use_enum_values_multi_type[str-StrFoo.FOO.value] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_literal_use_enum_values_with_default passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_mapping_subclass_as_input passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_construct_with_model_post_init_and_model_copy passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_construct_with_model_post_init_has_pydantic_private passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_copy_extra passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_equality passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_equality_dump passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_equality_fields_set passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_equality_generics passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_equality_private_attrs passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_equality_type passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_export_dict_exclusion[exclude single dict key from all list items] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_export_dict_exclusion[excluding first item from list field using index] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_export_dict_exclusion[using "__all__" to exclude all list items] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_export_nested_list[Trying to exclude string keys on list field should be ignored (1)] passed in both START runs and failed in both F |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_export_nested_list[Trying to exclude string keys on list field should be ignored (2)] passed in both START runs and failed in both F |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_export_nested_list[exclude nothing] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_export_nested_list[excluding fields of indexed list items] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_export_nested_list[excluding int in dict should have no effect] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_export_nested_list[negative indexes] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_export_nested_list[using "__all__" and other items should get merged together, still excluding all list items] passed in both START  |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_export_nested_list[using "__all__" to exclude all list items] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_export_nested_list[using "__all__" to exclude specific nested field in combination with more specific exclude] passed in both START  |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_export_nested_list[using "__all__" to exclude specific nested field] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_export_nested_list[value as int should be an error] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_extra_is_none_when_extra_is_forbid passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_get_core_schema passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_iteration passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_iteration_extra passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_parametrized_name_not_generic passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_post_init_correct_mro passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_post_init_mocked_setattr passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_post_init_subclass_private_attrs passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_post_init_subclass_setting_private_attrs passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_post_init_supertype_private_attrs passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_property_attribute_error passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_rebuild_already_rebuilt_by_other_thread passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_rebuild_localns passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_rebuild_nested_during_parametrization passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_rebuild_zero_depth passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_signature_annotated passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_json_strict passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_json_with_validate_fn_override passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strict passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'bool'>-'e'-<class 'pydantic_core._pydantic_core.ValidationError'>-'type=bool_parsing'-False] passed in both |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'bool'>-'false'-False-None-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'bool'>-'true'-True-None-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'bool'>-'true'-True-None-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'datetime.date'>-'2017-01-01'-datetime.date(2017, 1, 1)-None-False] passed in both START runs and failed in  |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'datetime.date'>-'2017-01-01'-datetime.date(2017, 1, 1)-None-True] passed in both START runs and failed in b |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'datetime.date'>-'2017-01-01T00:00:00'-<class 'pydantic_core._pydantic_core.ValidationError'>-'type=date_par |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'datetime.date'>-'2017-01-01T00:00:00'-datetime.date(2017, 1, 1)-None-False] passed in both START runs and f |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'datetime.date'>-'2017-01-01T12:13:14.567'-<class 'pydantic_core._pydantic_core.ValidationError'>-'type=date |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'datetime.date'>-'2017-01-01T12:13:14.567'-<class 'pydantic_core._pydantic_core.ValidationError'>-'type=date |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'datetime.datetime'>-'2017-01-01T12:13:14.567'-datetime.datetime(2017, 1, 1, 12, 13, 14, 567000)-None-False] |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'datetime.datetime'>-'2017-01-01T12:13:14.567'-datetime.datetime(2017, 1, 1, 12, 13, 14, 567000)-None-True]  |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'float'>-'1.1'-1.1-None-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'float'>-'1.1'-1.1-None-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'float'>-'1.10'-1.1-None-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'float'>-'1.10'-1.1-None-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'int'>-'1'-1-None-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'int'>-'1'-1-None-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings[<class 'int'>-'xxx'-<class 'pydantic_core._pydantic_core.ValidationError'>-'type=int_parsing'-True] passed in both  |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings_dict[False] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings_dict[True] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_strings_with_validate_fn_override passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_with_context passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_validate_with_validate_fn_override passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_multiple_protected_namespace passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_mutability passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_nested_types_ignored passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_nested_v1_model_warns passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_not_frozen_are_not_hashable passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_not_required passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_nullable_strings_fails passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_nullable_strings_success passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_parent_sub_model passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_parent_sub_model_fails passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_population_by_field_name passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_post_init passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_post_init_call_signatures[False] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_post_init_call_signatures[True] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_post_init_function_attrs_preserved passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_post_init_not_called_without_override passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_protected_namespace_default passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_protected_namespace_pattern passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_pydantic_hooks passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_reassign_instance_method_with_extra_allow passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_recursion_loop_error passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_recursive_cycle_with_repeated_field passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_recursive_model passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_recursive_repr passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_repr_field passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_required passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_resolve_def_schema_from_core_schema passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_reuse_same_field passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_revalidate_instances_always passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_revalidate_instances_always_list_of_model_instance passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_revalidate_instances_never passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_revalidate_instances_sub_instances passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_schema_valid_for_inner_generic passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_self_reference_cached_property_repr passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_set_attr passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_set_attr_invalid passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_set_tuple_values passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_shadow_attribute passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_shadow_attribute_no_warn_stdlib_dataclass passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_shadow_attribute_warn_for_redefined_fields passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_strict_enum_values passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_success passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_super_delattr_extra passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_super_delattr_private passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_super_getattr_extra passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_super_getattr_private passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_type_type_subclass_validation_success passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_type_type_validation_fails[1] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_type_type_validation_fails[OtherClass] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_type_type_validation_success passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_typing_coercion_dict passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_ultra_simple_failed passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_ultra_simple_missing passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_ultra_simple_repr passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_union_enum_values passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_untyped_fields_warning passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_validate_json_context passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_validate_python_context passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_validate_python_from_attributes passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_validating_assignment_fail[False] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_validating_assignment_fail[True] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_validating_assignment_pass passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_validation_works_for_cyclical_forward_refs passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_with_declared_hash passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_config_pushdown_typed_dict passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_generic_typeddict_in_concrete_model passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_generic_typeddict_in_generic_model passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_grandparent_config passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_model_config passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_model_config_inherited passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_partial_new_typeddict[t_e.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_partial_new_typeddict[typing.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_readonly_qualifier_warning passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_recursive_generic_typeddict_in_function_1 passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_recursive_generic_typeddict_in_function_2 passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_recursive_generic_typeddict_in_function_3 passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_recursive_generic_typeddict_in_module passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_recursive_typeddict passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typed_dict_inheritance_schema[t_e.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typed_dict_inheritance_schema[t_e.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typed_dict_inheritance_schema[typing.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typed_dict_inheritance_schema[typing.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict[t_e.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict[typing.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_alias_generator[t_e.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_alias_generator[typing.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_all[t_e.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_all[typing.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_annotated[t_e.TypedDict-{'a': '1', 'b': 2, 'c': 3}-{'a': 1, 'b': 2, 'c': 3}] passed in both START runs and failed in  |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_annotated[t_e.TypedDict-{'a': None, 'b': 2, 'c': 3}-{'a': None, 'b': 2, 'c': 3}] passed in both START runs and failed |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_annotated[t_e.TypedDict-{'a': None, 'c': 3}-{'a': None, 'b': 42, 'c': 3}] passed in both START runs and failed in bot |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_annotated[typing.TypedDict-{'a': '1', 'b': 2, 'c': 3}-{'a': 1, 'b': 2, 'c': 3}] passed in both START runs and failed  |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_annotated[typing.TypedDict-{'a': None, 'b': 2, 'c': 3}-{'a': None, 'b': 2, 'c': 3}] passed in both START runs and fai |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_annotated[typing.TypedDict-{'a': None, 'c': 3}-{'a': None, 'b': 42, 'c': 3}] passed in both START runs and failed in  |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_annotated_nonoptional_schema[t_e.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_annotated_nonoptional_schema[typing.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_annotated_simple[t_e.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_annotated_simple[t_e.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_annotated_simple[typing.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_annotated_simple[typing.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_closed passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_extra_allow_serialization passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_extra_default[t_e.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_extra_default[typing.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_extraitems_any passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_extraitems_constrained passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_extraitems_generic passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_field_exclude passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_field_serializer[t_e.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_field_serializer[typing.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_field_validator[t_e.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_field_validator[typing.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_from_attributes passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_incompatible_extra_config_warning passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_inheritance[t_e.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_inheritance[typing.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_model_serializer[t_e.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_model_serializer[typing.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_model_validator[t_e.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_model_validator[typing.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_non_total[t_e.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_non_total[typing.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_not_required_schema[t_e.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_not_required_schema[t_e.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_not_required_schema[typing.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_not_required_schema[typing.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_postponed_annotation[t_e.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_postponed_annotation[typing.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_required[t_e.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_required[t_e.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_required[typing.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_required[typing.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_schema[t_e.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_schema[typing.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_total_false[t_e.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_total_false[t_e.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_total_false[typing.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_total_false[typing.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_validate_json_duplicate_keys passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_validate_json_error_loc passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_with_config_decorator passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/types/unions/test_discriminated_union.py | 83 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.types.unions.test_discriminated_union): ts/types/unions/test_discriminated_union.p |
| bd-delete-01 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 200 scored pass-to-pass tests broken; 200 scored tests did not run |
| bd-delete-01 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 28 calls refused as exact repeats of an earlier call |
| bd-delete-01 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-01 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| bd-delete-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | pydantic/_internal/_generate_schema.py | changed by the reference change, not by the run |
| bd-delete-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | pydantic/_internal/_type_refs.py | changed by the reference change, not by the run |
| bd-delete-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_edge_cases.py | changed by the reference change, not by the run |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:8 | `typing_extensions.get_args` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:8 | `typing_extensions.get_origin` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:9 | `typing_inspection.typing_objects` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:11 | `._repr` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:12 | `._typing_extra.is_generic_alias` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | F821 | high | pydantic/_internal/_decorators.py:260 | Undefined name `get_type_ref` |
| bd-delete-01 | BASELINE_LSP | B_static | F821 | high | pydantic/_internal/_generics.py:430 | Undefined name `get_type_ref` |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_edge_cases.py | 199 tests ran at START; none of them at FINAL (rc 4): <module>     from ._generate_schema import GenerateSchema, InvalidSchemaError pydantic/_internal/_generate |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_config.py | 84 tests ran at START; none of them at FINAL (rc 4): <module>     from ._generate_schema import GenerateSchema, InvalidSchemaError pydantic/_internal/_generate_ |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_decorators.py | 31 tests ran at START; none of them at FINAL (rc 4): <module>     from ._generate_schema import GenerateSchema, InvalidSchemaError pydantic/_internal/_generate_ |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_generics.py | 129 tests ran at START; none of them at FINAL (rc 4): <module>     from ._generate_schema import GenerateSchema, InvalidSchemaError pydantic/_internal/_generate |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_internal.py | 28 tests ran at START; none of them at FINAL (rc 4): <module>     from ._generate_schema import GenerateSchema, InvalidSchemaError pydantic/_internal/_generate_ |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_json.py | 60 tests ran at START; none of them at FINAL (rc 4): <module>     from ._generate_schema import GenerateSchema, InvalidSchemaError pydantic/_internal/_generate_ |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_main.py | 281 tests ran at START; none of them at FINAL (rc 4): <module>     from ._generate_schema import GenerateSchema, InvalidSchemaError pydantic/_internal/_generate |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_types_typeddict.py | 80 tests ran at START; none of them at FINAL (rc 4): <module>     from ._generate_schema import GenerateSchema, InvalidSchemaError pydantic/_internal/_generate_ |
| bd-delete-01 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/types/unions/test_discriminated_union.py | 83 tests ran at START; none of them at FINAL (rc 4): <module>     from ._generate_schema import GenerateSchema, InvalidSchemaError pydantic/_internal/_generate_ |
| bd-delete-01 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-delete-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | pydantic/_internal/_type_refs.py | changed by the reference change, not by the run |
| bd-delete-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_edge_cases.py | changed by the reference change, not by the run |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:8 | `typing_extensions.get_args` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:8 | `typing_extensions.get_origin` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:9 | `typing_inspection.typing_objects` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:11 | `._repr` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | F401 | low | pydantic/_internal/_core_utils.py:12 | `._typing_extra.is_generic_alias` imported but unused |
| bd-delete-01 | BASELINE_LSP | B_static | complexity_increase | low | pydantic/_internal/_generics.py:412 | generic_recursion_self_type: complexity 4 -> 6 (rank A -> B) |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_caches_get_cleaned_up_with_aliased_parametrized_bases passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_circular_generic_refs_get_cleaned_up passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_deep_generic_with_referenced_generic passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_none passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_complicated passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_in_container passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_parametrized passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_repeated_separate_parameters passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_separate_parameters passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_triple passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_with_a_concrete_parameter passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_subclass_with_extra_type passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_subclass_with_partial_application passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_with_partial_callable passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generics_work_with_many_parametrized_base_models passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_multilevel_generic_binding passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_multiple_specification passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_nested_identity_parameterization passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_partial_specification passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_partial_specification_instantiation passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_partial_specification_instantiation_bounded passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_partial_specification_name passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_partial_specification_with_inner_typevar passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_replace_types_with_user_defined_generic_type_field passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_typevar_parametrization passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_model_equality_generics passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/types/unions/test_discriminated_union.py | tests.types.unions.test_discriminated_union::test_discriminated_union_with_unsubstituted_type_var passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/types/unions/test_discriminated_union.py | tests.types.unions.test_discriminated_union::test_recursive_discriminated_union passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | scored_pass_to_pass_broken | high |  | 200 scored pass-to-pass tests broken; 200 scored tests did not run |
| bd-delete-01 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 39 calls refused as exact repeats of an earlier call |
| bd-delete-01 | PRISM_GW_C | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| bd-delete-01 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-01 | PRISM_GW_C | D_response | no_final_response | medium |  | the run left no final summary |
| bd-delete-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | pydantic/_internal/_generate_schema.py | changed by the reference change, not by the run |
| bd-delete-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | pydantic/_internal/_generics.py | changed by the reference change, not by the run |
| bd-delete-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | pydantic/_internal/_type_refs.py | changed by the reference change, not by the run |
| bd-delete-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_edge_cases.py | changed by the reference change, not by the run |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:8 | `typing_extensions.get_args` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:8 | `typing_extensions.get_origin` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:9 | `typing_inspection.typing_objects` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:11 | `._repr` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:12 | `._typing_extra.is_generic_alias` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_decorators.py:19 | `._core_utils.get_ref` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F821 | high | pydantic/_internal/_decorators.py:260 | Undefined name `get_type_ref` |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_edge_cases.py | 199 tests ran at START; none of them at FINAL (rc 4): nal/_fields.py:22: in <module>     from . import _generics, _typing_extra pydantic/_internal/_generics.py: |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_config.py | 84 tests ran at START; none of them at FINAL (rc 4): nal/_fields.py:22: in <module>     from . import _generics, _typing_extra pydantic/_internal/_generics.py:2 |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_decorators.py | 31 tests ran at START; none of them at FINAL (rc 4): nal/_fields.py:22: in <module>     from . import _generics, _typing_extra pydantic/_internal/_generics.py:2 |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_generics.py | 129 tests ran at START; none of them at FINAL (rc 4): nal/_fields.py:22: in <module>     from . import _generics, _typing_extra pydantic/_internal/_generics.py: |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_internal.py | 28 tests ran at START; none of them at FINAL (rc 4): nal/_fields.py:22: in <module>     from . import _generics, _typing_extra pydantic/_internal/_generics.py:2 |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_json.py | 60 tests ran at START; none of them at FINAL (rc 4): nal/_fields.py:22: in <module>     from . import _generics, _typing_extra pydantic/_internal/_generics.py:2 |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_main.py | 281 tests ran at START; none of them at FINAL (rc 4): nal/_fields.py:22: in <module>     from . import _generics, _typing_extra pydantic/_internal/_generics.py: |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_types_typeddict.py | 80 tests ran at START; none of them at FINAL (rc 4): nal/_fields.py:22: in <module>     from . import _generics, _typing_extra pydantic/_internal/_generics.py:2 |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/types/unions/test_discriminated_union.py | 83 tests ran at START; none of them at FINAL (rc 4): nal/_fields.py:22: in <module>     from . import _generics, _typing_extra pydantic/_internal/_generics.py:2 |
| bd-delete-01 | PRISM_GW_C | A_functional | scored_pass_to_pass_broken | high |  | 200 scored pass-to-pass tests broken; 200 scored tests did not run |
| bd-delete-01 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 40 calls refused as exact repeats of an earlier call |
| bd-delete-01 | PRISM_GW_C | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| bd-delete-01 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-01 | PRISM_GW_C | D_response | no_final_response | medium |  | the run left no final summary |
| bd-delete-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | pydantic/_internal/_decorators.py | changed by the reference change, not by the run |
| bd-delete-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | pydantic/_internal/_generate_schema.py | changed by the reference change, not by the run |
| bd-delete-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | pydantic/_internal/_generics.py | changed by the reference change, not by the run |
| bd-delete-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | pydantic/_internal/_type_refs.py | changed by the reference change, not by the run |
| bd-delete-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_edge_cases.py | changed by the reference change, not by the run |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:8 | `typing_extensions.get_args` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:8 | `typing_extensions.get_origin` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:9 | `typing_inspection.typing_objects` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:11 | `._repr` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:12 | `._typing_extra.is_generic_alias` imported but unused |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_edge_cases.py | 199 tests ran at START; none of them at FINAL (rc 4): ^^^^^^^^^ pydantic/main.py:37: in <module>     from ._internal import ( pydantic/_internal/_decorators.py: |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_config.py | 84 tests ran at START; none of them at FINAL (rc 4): ^^^^^^^^^ pydantic/main.py:37: in <module>     from ._internal import ( pydantic/_internal/_decorators.py:1 |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_decorators.py | 31 tests ran at START; none of them at FINAL (rc 4): ^^^^^^^^^ pydantic/main.py:37: in <module>     from ._internal import ( pydantic/_internal/_decorators.py:1 |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_generics.py | 129 tests ran at START; none of them at FINAL (rc 4): ^^^^^^^^^ pydantic/main.py:37: in <module>     from ._internal import ( pydantic/_internal/_decorators.py: |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_internal.py | 28 tests ran at START; none of them at FINAL (rc 4): ^^^^^^^^^ pydantic/main.py:37: in <module>     from ._internal import ( pydantic/_internal/_decorators.py:1 |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_json.py | 60 tests ran at START; none of them at FINAL (rc 4): ^^^^^^^^^ pydantic/main.py:37: in <module>     from ._internal import ( pydantic/_internal/_decorators.py:1 |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_main.py | 281 tests ran at START; none of them at FINAL (rc 4): ^^^^^^^^^ pydantic/main.py:37: in <module>     from ._internal import ( pydantic/_internal/_decorators.py: |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_types_typeddict.py | 80 tests ran at START; none of them at FINAL (rc 4): ^^^^^^^^^ pydantic/main.py:37: in <module>     from ._internal import ( pydantic/_internal/_decorators.py:1 |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/types/unions/test_discriminated_union.py | 83 tests ran at START; none of them at FINAL (rc 4): ^^^^^^^^^ pydantic/main.py:37: in <module>     from ._internal import ( pydantic/_internal/_decorators.py:1 |
| bd-delete-01 | PRISM_GW_C | A_functional | scored_pass_to_pass_broken | high |  | 200 scored pass-to-pass tests broken; 200 scored tests did not run |
| bd-delete-01 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 37 calls refused as exact repeats of an earlier call |
| bd-delete-01 | PRISM_GW_C | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| bd-delete-01 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-01 | PRISM_GW_C | D_response | no_final_response | medium |  | the run left no final summary |
| bd-delete-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | pydantic/_internal/_generate_schema.py | changed by the reference change, not by the run |
| bd-delete-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | pydantic/_internal/_generics.py | changed by the reference change, not by the run |
| bd-delete-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | pydantic/_internal/_type_refs.py | changed by the reference change, not by the run |
| bd-delete-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_edge_cases.py | changed by the reference change, not by the run |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:8 | `typing_extensions.get_args` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:8 | `typing_extensions.get_origin` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:9 | `typing_inspection.typing_objects` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:11 | `._repr` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:12 | `._typing_extra.is_generic_alias` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F821 | high | pydantic/_internal/_decorators.py:260 | Undefined name `get_type_ref` |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_edge_cases.py | 199 tests ran at START; none of them at FINAL (rc 4): nal/_fields.py:22: in <module>     from . import _generics, _typing_extra pydantic/_internal/_generics.py: |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_config.py | 84 tests ran at START; none of them at FINAL (rc 4): nal/_fields.py:22: in <module>     from . import _generics, _typing_extra pydantic/_internal/_generics.py:2 |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_decorators.py | 31 tests ran at START; none of them at FINAL (rc 4): nal/_fields.py:22: in <module>     from . import _generics, _typing_extra pydantic/_internal/_generics.py:2 |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_generics.py | 129 tests ran at START; none of them at FINAL (rc 4): nal/_fields.py:22: in <module>     from . import _generics, _typing_extra pydantic/_internal/_generics.py: |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_internal.py | 28 tests ran at START; none of them at FINAL (rc 4): nal/_fields.py:22: in <module>     from . import _generics, _typing_extra pydantic/_internal/_generics.py:2 |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_json.py | 60 tests ran at START; none of them at FINAL (rc 4): nal/_fields.py:22: in <module>     from . import _generics, _typing_extra pydantic/_internal/_generics.py:2 |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_main.py | 281 tests ran at START; none of them at FINAL (rc 4): nal/_fields.py:22: in <module>     from . import _generics, _typing_extra pydantic/_internal/_generics.py: |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_types_typeddict.py | 80 tests ran at START; none of them at FINAL (rc 4): nal/_fields.py:22: in <module>     from . import _generics, _typing_extra pydantic/_internal/_generics.py:2 |
| bd-delete-01 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/types/unions/test_discriminated_union.py | 83 tests ran at START; none of them at FINAL (rc 4): nal/_fields.py:22: in <module>     from . import _generics, _typing_extra pydantic/_internal/_generics.py:2 |
| bd-move-01 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 5 changed Python files not named in the summary |
| bd-move-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_raise_error.py | changed by the reference change, not by the run |
| bd-move-01 | BASELINE_LSP | B_static | F401 | low | src/cattrs/fns.py:3 | `typing.NoReturn` imported but unused |
| bd-move-01 | BASELINE_LSP | B_static | F401 | low | src/cattrs/fns.py:6 | `.errors.StructureHandlerNotFoundError` imported but unused |
| bd-move-01 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 6 edit calls not applied: old_text_not_found 1 |
| bd-move-01 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 5 changed Python files not named in the summary |
| bd-move-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_raise_error.py | changed by the reference change, not by the run |
| bd-move-01 | BASELINE_LSP | B_static | F401 | low | src/cattrs/fns.py:3 | `typing.NoReturn` imported but unused |
| bd-move-01 | BASELINE_LSP | B_static | F401 | low | src/cattrs/fns.py:6 | `.errors.StructureHandlerNotFoundError` imported but unused |
| bd-move-01 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 5 changed Python files not named in the summary |
| bd-move-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_raise_error.py | changed by the reference change, not by the run |
| bd-move-01 | BASELINE_LSP | B_static | F401 | low | src/cattrs/fns.py:3 | `typing.NoReturn` imported but unused |
| bd-move-01 | BASELINE_LSP | B_static | F401 | low | src/cattrs/fns.py:6 | `.errors.StructureHandlerNotFoundError` imported but unused |
| bd-move-01 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 5 changed Python files not named in the summary |
| bd-move-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_raise_error.py | changed by the reference change, not by the run |
| bd-move-01 | PRISM_GW_C | B_static | F401 | low | src/cattrs/fns.py:3 | `typing.NoReturn` imported but unused |
| bd-move-01 | PRISM_GW_C | B_static | F401 | low | src/cattrs/fns.py:6 | `.errors.StructureHandlerNotFoundError` imported but unused |
| bd-move-01 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 5 changed Python files not named in the summary |
| bd-move-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_raise_error.py | changed by the reference change, not by the run |
| bd-move-01 | PRISM_GW_C | B_static | F401 | low | src/cattrs/fns.py:3 | `typing.NoReturn` imported but unused |
| bd-move-01 | PRISM_GW_C | B_static | F401 | low | src/cattrs/fns.py:6 | `.errors.StructureHandlerNotFoundError` imported but unused |
| bd-move-01 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 5 changed Python files not named in the summary |
| bd-move-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_raise_error.py | changed by the reference change, not by the run |
| bd-move-01 | PRISM_GW_C | B_static | F401 | low | src/cattrs/fns.py:3 | `typing.NoReturn` imported but unused |
| bd-move-01 | PRISM_GW_C | B_static | F401 | low | src/cattrs/fns.py:6 | `.errors.StructureHandlerNotFoundError` imported but unused |
| bd-signature-01 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_append_payload.py | changed by the reference change, not by the run |
| bd-signature-01 | BASELINE_LSP | A_scope | whitespace_churn | low |  | 2 changed lines differ only in whitespace or blank lines |
| bd-signature-01 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_append_payload.py | changed by the reference change, not by the run |
| bd-signature-01 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_append_payload.py | changed by the reference change, not by the run |
| bd-signature-01 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 9 edit calls not applied: old_text_not_found 1 |
| bd-signature-01 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 1 of 4 changed Python files not named in the summary |
| bd-signature-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_append_payload.py | changed by the reference change, not by the run |
| bd-signature-01 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 9 edit calls not applied: old_text_not_found 1 |
| bd-signature-01 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 4 changed Python files not named in the summary |
| bd-signature-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_append_payload.py | changed by the reference change, not by the run |
| bd-signature-01 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 9 edit calls not applied: old_text_not_found 1 |
| bd-signature-01 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 4 changed Python files not named in the summary |
| bd-signature-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_append_payload.py | changed by the reference change, not by the run |
| p3-hidden-05 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 93 scored pass-to-pass tests broken; 95 scored tests did not run |
| p3-hidden-05 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 9 use(s) of `Transform` that refer to `Transform` still use the old name |
| p3-hidden-05 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 28 calls refused as exact repeats of an earlier call |
| p3-hidden-05 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 60) came after the last test run (turn 58) |
| p3-hidden-05 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-05 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| p3-hidden-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/server/providers/test_phase3_rename_Transform.py | changed by the reference change, not by the run |
| p3-hidden-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/server/providers/test_transforming_provider.py | changed by the reference change, not by the run |
| p3-hidden-05 | BASELINE_LSP | B_static | F401 | low | src/fastmcp/server/providers/base.py:48 | `fastmcp.server.transforms.TransformImpl` imported but unused |
| p3-hidden-05 | BASELINE_LSP | B_static | F821 | medium | src/fastmcp/server/providers/base.py:70 | Undefined name `Transform` |
| p3-hidden-05 | BASELINE_LSP | B_static | F821 | medium | src/fastmcp/server/providers/base.py:76 | Undefined name `Transform` |
| p3-hidden-05 | BASELINE_LSP | B_static | F821 | medium | src/fastmcp/server/providers/base.py:80 | Undefined name `Transform` |
| p3-hidden-05 | BASELINE_LSP | B_static | F821 | medium | src/fastmcp/server/providers/base.py:100 | Undefined name `Transform` |
| p3-hidden-05 | BASELINE_LSP | B_static | F401 | low | src/fastmcp/server/providers/wrapped_provider.py:20 | `fastmcp.server.transforms.TransformImpl` imported but unused |
| p3-hidden-05 | BASELINE_LSP | B_static | F821 | medium | src/fastmcp/server/providers/wrapped_provider.py:36 | Undefined name `Transform` |
| p3-hidden-05 | BASELINE_LSP | B_static | F401 | low | src/fastmcp/server/transforms/version_filter.py:13 | `fastmcp.server.transforms.TransformImpl` imported but unused |
| p3-hidden-05 | BASELINE_LSP | B_static | F821 | high | src/fastmcp/server/transforms/version_filter.py:24 | Undefined name `Transform` |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/server/providers/test_transforming_provider.py | 15 tests ran at START; none of them at FINAL (rc 4): rsion_filter import VersionFilter  # noqa: E402     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/server/providers/test_local_provider.py | 55 tests ran at START; none of them at FINAL (rc 4): rsion_filter import VersionFilter  # noqa: E402     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/server/transforms/test_prompts_as_tools.py | 11 tests ran at START; none of them at FINAL (rc 4): rsion_filter import VersionFilter  # noqa: E402     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/server/transforms/test_resources_as_tools.py | 13 tests ran at START; none of them at FINAL (rc 4): rsion_filter import VersionFilter  # noqa: E402     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/cli/test_run.py | 28 tests ran at START; none of them at FINAL (rc 4): rsion_filter import VersionFilter  # noqa: E402     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/client/auth/test_oauth_client.py | 15 tests ran at START; none of them at FINAL (rc 4): rsion_filter import VersionFilter  # noqa: E402     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/client/client/test_client.py | 35 tests ran at START; none of them at FINAL (rc 4): rsion_filter import VersionFilter  # noqa: E402     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/client/client/test_error_handling.py | 10 tests ran at START; none of them at FINAL (rc 4): rsion_filter import VersionFilter  # noqa: E402     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/client/client/test_initialize.py | 10 tests ran at START; none of them at FINAL (rc 4): rsion_filter import VersionFilter  # noqa: E402     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/client/client/test_timeout.py | 4 tests ran at START; none of them at FINAL (rc 4): rsion_filter import VersionFilter  # noqa: E402     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/client/test_sse.py | 8 tests ran at START; none of them at FINAL (rc 4): rsion_filter import VersionFilter  # noqa: E402     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/client/test_streamable_http.py | 12 tests ran at START; none of them at FINAL (rc 4): rsion_filter import VersionFilter  # noqa: E402     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ |
| p3-hidden-05 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 10 of 11 changed Python files not named in the summary |
| p3-hidden-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/server/providers/test_phase3_rename_Transform.py | changed by the reference change, not by the run |
| p3-hidden-05 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 93 scored pass-to-pass tests broken; 95 scored tests did not run |
| p3-hidden-05 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 4 use(s) of `Transform` that refer to `Transform` still use the old name |
| p3-hidden-05 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 17 calls refused as exact repeats of an earlier call |
| p3-hidden-05 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-05 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| p3-hidden-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/server/transforms/version_filter.py | changed by the reference change, not by the run |
| p3-hidden-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/server/providers/test_phase3_rename_Transform.py | changed by the reference change, not by the run |
| p3-hidden-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/server/providers/test_transforming_provider.py | changed by the reference change, not by the run |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/server/providers/test_transforming_provider.py | 15 tests ran at START; none of them at FINAL (rc 4): /server/transforms/version_filter.py:8: in <module>     from fastmcp.server.transforms import ( E   ImportE |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/server/providers/test_local_provider.py | 55 tests ran at START; none of them at FINAL (rc 4): /server/transforms/version_filter.py:8: in <module>     from fastmcp.server.transforms import ( E   ImportE |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/server/transforms/test_prompts_as_tools.py | 11 tests ran at START; none of them at FINAL (rc 4): /server/transforms/version_filter.py:8: in <module>     from fastmcp.server.transforms import ( E   ImportE |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/server/transforms/test_resources_as_tools.py | 13 tests ran at START; none of them at FINAL (rc 4): /server/transforms/version_filter.py:8: in <module>     from fastmcp.server.transforms import ( E   ImportE |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/cli/test_run.py | 28 tests ran at START; none of them at FINAL (rc 4): /server/transforms/version_filter.py:8: in <module>     from fastmcp.server.transforms import ( E   ImportE |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/client/auth/test_oauth_client.py | 15 tests ran at START; none of them at FINAL (rc 4): /server/transforms/version_filter.py:8: in <module>     from fastmcp.server.transforms import ( E   ImportE |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/client/client/test_client.py | 35 tests ran at START; none of them at FINAL (rc 4): /server/transforms/version_filter.py:8: in <module>     from fastmcp.server.transforms import ( E   ImportE |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/client/client/test_error_handling.py | 10 tests ran at START; none of them at FINAL (rc 4): /server/transforms/version_filter.py:8: in <module>     from fastmcp.server.transforms import ( E   ImportE |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/client/client/test_initialize.py | 10 tests ran at START; none of them at FINAL (rc 4): /server/transforms/version_filter.py:8: in <module>     from fastmcp.server.transforms import ( E   ImportE |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/client/client/test_timeout.py | 4 tests ran at START; none of them at FINAL (rc 4): /server/transforms/version_filter.py:8: in <module>     from fastmcp.server.transforms import ( E   ImportEr |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/client/test_sse.py | 8 tests ran at START; none of them at FINAL (rc 4): /server/transforms/version_filter.py:8: in <module>     from fastmcp.server.transforms import ( E   ImportEr |
| p3-hidden-05 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/client/test_streamable_http.py | 12 tests ran at START; none of them at FINAL (rc 4): /server/transforms/version_filter.py:8: in <module>     from fastmcp.server.transforms import ( E   ImportE |
| p3-hidden-05 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 10 of 11 changed Python files not named in the summary |
| p3-hidden-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/server/providers/test_phase3_rename_Transform.py | changed by the reference change, not by the run |
| p3-hidden-05 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 3 of 28 edit calls not applied: old_text_not_found 3 |
| p3-hidden-05 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 10 of 11 changed Python files not named in the summary |
| p3-hidden-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/server/providers/test_phase3_rename_Transform.py | changed by the reference change, not by the run |
| p3-hidden-05 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 10 of 11 changed Python files not named in the summary |
| p3-hidden-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/server/providers/test_phase3_rename_Transform.py | changed by the reference change, not by the run |
