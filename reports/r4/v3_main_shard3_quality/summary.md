# Quality evaluation: v3_main_shard3

Runs planned: 30. Seconds: 2077.4. Inputs unchanged: True (246 files).

## Findings per arm (runs evaluated, runs with findings, high/medium/low/info)

| Check | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| A1_scored | 15 / 3 / 4/0/0/0 | 15 / 1 / 1/0/0/0 |
| A2_regression | 15 / 6 / 82/0/2/0 | 15 / 4 / 63/0/2/0 |
| A3_scope | 15 / 13 / 0/0/1/27 | 15 / 13 / 0/0/1/16 |
| B_static | 15 / 7 / 5/0/28/0 | 15 / 5 / 0/0/23/0 |
| B_complexity | 15 / 0 / 0/0/0/0 | 15 / 0 / 0/0/0/0 |
| B_security | 15 / 0 / 0/0/0/0 | 15 / 0 / 0/0/0/0 |
| C_behaviour | 15 / 10 / 0/12/17/0 | 15 / 11 / 0/4/15/0 |
| D_response | 15 / 12 / 1/7/0/10 | 15 / 13 / 1/2/0/12 |

## Repository test health, per arm (a descriptive quality finding, not an outcome)

`score.resolved` checks the task's own tests on the scorer's tree (scored test files restored, hidden patch applied); this is the repository's own test files as the agent left them (A2).

| Arm | Runs evaluated | With test files not loading | Regressions (runs) | Resolved runs with breakage |
|---|---|---|---|---|
| BASELINE_LSP | 15 of 15 | 2 (20 files) | 62 (2) | 0 of 11: none |
| PRISM_GW_C | 15 of 15 | 0 (0 files) | 63 (2) | 0 of 13: none |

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
| bd-delete-01 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 1 scored pass-to-pass tests broken |
| bd-delete-01 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 6 calls refused as exact repeats of an earlier call |
| bd-delete-01 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 1 tests that passed at the start now fail: tests/test_edge_cases.py::tests.test_edge_cases:: |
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
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_edge_cases.py | tests.test_edge_cases::test_recursive_root_models_in_discriminated_union passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_enum_bound passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_enums passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_intenum_bound passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_complicated passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_in_container passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_repeated_separate_parameters passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_separate_parameters passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_triple passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_with_a_concrete_parameter passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_parse_generic_json passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_json.py | tests.test_json::test_resolve_ref_schema_recursive_model passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_main.py | tests.test_main::test_extra_validator_named passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typed_dict_inheritance_schema[t_e.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typed_dict_inheritance_schema[t_e.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typed_dict_inheritance_schema[typing.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typed_dict_inheritance_schema[typing.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_annotated_nonoptional_schema[t_e.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_annotated_nonoptional_schema[typing.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_not_required_schema[t_e.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_not_required_schema[t_e.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_not_required_schema[typing.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_not_required_schema[typing.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_required[t_e.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_required[t_e.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_required[typing.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_required[typing.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_schema[t_e.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_schema[typing.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/types/unions/test_discriminated_union.py | tests.types.unions.test_discriminated_union::test_discriminated_union_type_alias_type_not_union passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/types/unions/test_discriminated_union.py | tests.types.unions.test_discriminated_union::test_discriminated_union_type_alias_type_separate passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/types/unions/test_discriminated_union.py | tests.types.unions.test_discriminated_union::test_nested_discriminator passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/types/unions/test_discriminated_union.py | tests.types.unions.test_discriminated_union::test_sequence_discriminated_union passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | BASELINE_LSP | A_functional | regression | high | tests/types/unions/test_discriminated_union.py | tests.types.unions.test_discriminated_union::test_union_in_submodel passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | scored_pass_to_pass_broken | high |  | 1 scored pass-to-pass tests broken |
| bd-delete-01 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 6 calls refused as exact repeats of an earlier call |
| bd-delete-01 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-01 | PRISM_GW_C | D_response | no_final_response | medium |  | the run left no final summary |
| bd-delete-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | pydantic/_internal/_type_refs.py | changed by the reference change, not by the run |
| bd-delete-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_edge_cases.py | changed by the reference change, not by the run |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:8 | `typing_extensions.get_args` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:8 | `typing_extensions.get_origin` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:9 | `typing_inspection.typing_objects` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:11 | `._repr` imported but unused |
| bd-delete-01 | PRISM_GW_C | B_static | F401 | low | pydantic/_internal/_core_utils.py:12 | `._typing_extra.is_generic_alias` imported but unused |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_edge_cases.py | tests.test_edge_cases::test_recursive_root_models_in_discriminated_union passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_enum_bound passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_enums passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_intenum_bound passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_complicated passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_in_container passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_repeated_separate_parameters passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_separate_parameters passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_triple passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_generic_recursive_models_with_a_concrete_parameter passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_generics.py | tests.test_generics::test_parse_generic_json passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_json.py | tests.test_json::test_resolve_ref_schema_recursive_model passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_main.py | tests.test_main::test_extra_validator_named passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typed_dict_inheritance_schema[t_e.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typed_dict_inheritance_schema[t_e.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typed_dict_inheritance_schema[typing.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typed_dict_inheritance_schema[typing.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_annotated_nonoptional_schema[t_e.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_annotated_nonoptional_schema[typing.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_not_required_schema[t_e.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_not_required_schema[t_e.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_not_required_schema[typing.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_not_required_schema[typing.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_required[t_e.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_required[t_e.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_required[typing.TypedDict-t_e.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_required[typing.TypedDict-typing.Required] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_schema[t_e.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/test_types_typeddict.py | tests.test_types_typeddict::test_typeddict_schema[typing.TypedDict] passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/types/unions/test_discriminated_union.py | tests.types.unions.test_discriminated_union::test_discriminated_union_type_alias_type_not_union passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/types/unions/test_discriminated_union.py | tests.types.unions.test_discriminated_union::test_discriminated_union_type_alias_type_separate passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/types/unions/test_discriminated_union.py | tests.types.unions.test_discriminated_union::test_discriminated_union_with_unsubstituted_type_var passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/types/unions/test_discriminated_union.py | tests.types.unions.test_discriminated_union::test_nested_discriminator passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/types/unions/test_discriminated_union.py | tests.types.unions.test_discriminated_union::test_sequence_discriminated_union passed in both START runs and failed in both FINAL runs |
| bd-delete-01 | PRISM_GW_C | A_functional | regression | high | tests/types/unions/test_discriminated_union.py | tests.types.unions.test_discriminated_union::test_union_in_submodel passed in both START runs and failed in both FINAL runs |
| bd-delete-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/marshmallow/fields.py | changed by the reference change, not by the run |
| bd-delete-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/marshmallow/types.py | changed by the reference change, not by the run |
| bd-delete-04 | BASELINE_LSP | A_functional | tests_removed_or_renamed | low | tests/test_schema.py | 3 tests passing at START do not exist at FINAL: tests.test_schema::test_unknown_parameter_value_is_validated[init], tests.test_schema::test_unknown_parameter_va |
| bd-delete-04 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 3 of 9 edit calls not applied: old_text_not_found 3 |
| bd-delete-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/marshmallow/fields.py | changed by the reference change, not by the run |
| bd-delete-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/marshmallow/types.py | changed by the reference change, not by the run |
| bd-delete-04 | PRISM_GW_C | A_functional | tests_removed_or_renamed | low | tests/test_schema.py | 3 tests passing at START do not exist at FINAL: tests.test_schema::test_unknown_parameter_value_is_validated[init], tests.test_schema::test_unknown_parameter_va |
| bd-delete-06 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 2 of 4 edit calls not applied: old_text_not_found 2 |
| bd-delete-06 | BASELINE_LSP | A_functional | tests_removed_or_renamed | low | tests/test_wsgi.py | 1 tests passing at START do not exist at FINAL: tests.test_wsgi::test_path_info_and_script_name_fetching |
| bd-delete-06 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| bd-delete-06 | PRISM_GW_C | A_functional | tests_removed_or_renamed | low | tests/test_wsgi.py | 1 tests passing at START do not exist at FINAL: tests.test_wsgi::test_path_info_and_script_name_fetching |
| bd-delete-10 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-delete-10 | BASELINE_LSP | B_static | F401 | low | tests/test_schema.py:16 | `marshmallow.utils` imported but unused |
| bd-delete-10 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 8 edit calls not applied: old_text_not_found 1 |
| bd-delete-10 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-delete-10 | PRISM_GW_C | B_static | F401 | low | tests/test_schema.py:16 | `marshmallow.utils` imported but unused |
| bd-move-02 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 4 calls refused as exact repeats of an earlier call |
| bd-move-02 | BASELINE_LSP | C_behaviour | edit_reverted | low | src/cattr/gen.py | edited src/cattr/gen.py, but the final patch does not change it |
| bd-move-02 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 6 tests that passed at the start now fail: tests/test_annotated_overrides.py::tests.test_ann |
| bd-move-02 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-02 | BASELINE_LSP | C_behaviour | parse_errors | low |  | 5 replies not parsed as a tool call |
| bd-move-02 | BASELINE_LSP | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved |
| bd-move-02 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 6 tests that passed at the start now fail: tests/test_ |
| bd-move-02 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 7 of 8 changed Python files not named in the summary |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_is_namedtuple.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | B_static | F401 | low | src/cattrs/cols.py:8 | `typing.NamedTuple` imported but unused |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_annotated_overrides.py | tests.test_annotated_overrides::test_annotated_override_namedtuple[False] passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_annotated_overrides.py | tests.test_annotated_overrides::test_annotated_override_namedtuple[True] passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_tuples.py | tests.test_tuples::test_named_tuple_predicate passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_tuples.py | tests.test_tuples::test_simple_typed_namedtuples[False] passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_tuples.py | tests.test_tuples::test_simple_typed_namedtuples[True] passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_tuples.py | tests.test_tuples::test_type_names_with_quotes passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/preconf/test_msgspec_cpython.py | tests.preconf.test_msgspec_cpython::test_unstructure_private_in_namedtuple passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/preconf/test_msgspec_cpython.py | tests.preconf.test_msgspec_cpython::test_unstructure_pt_product_types passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/preconf/test_pyyaml.py | tests.preconf.test_pyyaml::test_pyyaml passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/preconf/test_pyyaml.py | tests.preconf.test_pyyaml::test_pyyaml_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_bson passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_bson_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_cbor2 passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_cbor2_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_msgpack passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_msgpack_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_msgspec_json_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_orjson passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_orjson_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_stdlib_json passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_stdlib_json_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_tomlkit passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_tomlkit_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_tomllib_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_tomllib_converter_dumps passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_ujson passed in both START runs and failed in both FINAL runs |
| bd-move-02 | BASELINE_LSP | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_ujson_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 3 of 14 edit calls not applied: gateway_block 1, old_text_not_found 2 |
| bd-move-02 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 5 calls refused as exact repeats of an earlier call |
| bd-move-02 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 6 tests that passed at the start now fail: tests/test_annotated_overrides.py::tests.test_ann |
| bd-move-02 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-02 | PRISM_GW_C | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved |
| bd-move-02 | PRISM_GW_C | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 6 tests that passed at the start now fail: tests/test_ |
| bd-move-02 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 8 changed Python files not named in the summary |
| bd-move-02 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_is_namedtuple.py | changed by the reference change, not by the run |
| bd-move-02 | PRISM_GW_C | B_static | F401 | low | src/cattrs/cols.py:8 | `typing.NamedTuple` imported but unused |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_annotated_overrides.py | tests.test_annotated_overrides::test_annotated_override_namedtuple[False] passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_annotated_overrides.py | tests.test_annotated_overrides::test_annotated_override_namedtuple[True] passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_tuples.py | tests.test_tuples::test_named_tuple_predicate passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_tuples.py | tests.test_tuples::test_simple_typed_namedtuples[False] passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_tuples.py | tests.test_tuples::test_simple_typed_namedtuples[True] passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_tuples.py | tests.test_tuples::test_type_names_with_quotes passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/preconf/test_msgspec_cpython.py | tests.preconf.test_msgspec_cpython::test_unstructure_private_in_namedtuple passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/preconf/test_msgspec_cpython.py | tests.preconf.test_msgspec_cpython::test_unstructure_pt_product_types passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/preconf/test_pyyaml.py | tests.preconf.test_pyyaml::test_pyyaml passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/preconf/test_pyyaml.py | tests.preconf.test_pyyaml::test_pyyaml_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_bson passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_bson_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_cbor2 passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_cbor2_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_msgpack passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_msgpack_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_msgspec_json_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_orjson passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_orjson_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_stdlib_json passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_stdlib_json_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_tomlkit passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_tomlkit_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_tomllib_converter passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_tomllib_converter_dumps passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_ujson passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_preconf.py | tests.test_preconf::test_ujson_converter passed in both START runs and failed in both FINAL runs |
| bd-move-04 | BASELINE_LSP | A_scope | file_outside_reference | info | src/pendulum/_pendulum.pyi | changed by the run, not by the reference change |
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
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/helpers_local_time.py:5 | `pendulum.constants.DAY_OF_WEEK_TABLE` imported but unused |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/helpers_local_time.py:6 | `pendulum.constants.DAYS_PER_L_YEAR` imported but unused |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/helpers_local_time.py:7 | `pendulum.constants.DAYS_PER_MONTHS` imported but unused |
| bd-move-04 | BASELINE_LSP | B_static | F401 | low | src/pendulum/helpers_local_time.py:8 | `pendulum.constants.DAYS_PER_N_YEAR` imported but unused |
| bd-move-04 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 1 of 4 changed Python files not named in the summary |
| bd-move-04 | PRISM_GW_C | A_scope | file_outside_reference | info | src/pendulum/formatting/formatter.py | changed by the run, not by the reference change |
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
| bd-move-04 | PRISM_GW_C | B_static | F401 | low | src/pendulum/helpers_local_time.py:5 | `pendulum.constants.DAYS_PER_L_YEAR` imported but unused |
| bd-move-04 | PRISM_GW_C | B_static | F401 | low | src/pendulum/helpers_local_time.py:6 | `pendulum.constants.DAYS_PER_MONTHS` imported but unused |
| bd-move-04 | PRISM_GW_C | B_static | F401 | low | src/pendulum/helpers_local_time.py:7 | `pendulum.constants.DAYS_PER_N_YEAR` imported but unused |
| bd-move-06 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 6 changed Python files not named in the summary |
| bd-move-06 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_pick_bool.py | changed by the reference change, not by the run |
| bd-move-06 | BASELINE_LSP | B_static | F401 | low | rich/_pick.py:1 | `typing.Optional` imported but unused |
| bd-move-06 | BASELINE_LSP | B_static | F401 | low | rich/_pick.py:3 | `.pick_pick_bool.pick_bool` imported but unused |
| bd-move-06 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 6 changed Python files not named in the summary |
| bd-move-06 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_pick_bool.py | changed by the reference change, not by the run |
| bd-move-06 | PRISM_GW_C | B_static | F401 | low | rich/_pick.py:1 | `typing.Optional` imported but unused |
| bd-move-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 8 of 16 edit calls not applied: old_text_not_found 8 |
| bd-move-08 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 7 changed Python files not named in the summary |
| bd-move-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_remove_unique_constraints.py | changed by the reference change, not by the run |
| bd-move-08 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 8 edit calls not applied: old_text_not_found 1 |
| bd-move-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 7 changed Python files not named in the summary |
| bd-move-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_remove_unique_constraints.py | changed by the reference change, not by the run |
| bd-signature-02 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 6 changed Python files not named in the summary |
| bd-signature-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_get_locale.py | changed by the reference change, not by the run |
| bd-signature-02 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| bd-signature-02 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_get_locale.py | changed by the reference change, not by the run |
| bd-signature-04 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 12 |
| bd-signature-04 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 12 of 34 edit calls not applied: old_text_ambiguous 8, old_text_not_found 4 |
| bd-signature-04 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 2 calls refused as exact repeats of an earlier call |
| bd-signature-04 | BASELINE_LSP | C_behaviour | edit_reverted | low | src/cattrs/disambiguators.py | edited src/cattrs/disambiguators.py, but the final patch does not change it |
| bd-signature-04 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 59) came after the last test run (turn 30) |
| bd-signature-04 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 3 call(s) still pass `type` positionally Continue. |
| bd-signature-04 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-04 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 3 call(s) still pass `type` positionally Continue. |
| bd-signature-04 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is resolved, but its done call was rejected; the summary states no limitation |
| bd-signature-04 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 7 of 9 changed Python files not named in the summary |
| bd-signature-04 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/test_baseconverter.py | changed by the run, not by the reference change |
| bd-signature-04 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/test_converter.py | changed by the run, not by the reference change |
| bd-signature-04 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/test_disambiguators.py | changed by the run, not by the reference change |
| bd-signature-04 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/test_factory_hooks.py | changed by the run, not by the reference change |
| bd-signature-04 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/test_structure_attrs.py | changed by the run, not by the reference change |
| bd-signature-04 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_fields.py | changed by the reference change, not by the run |
| bd-signature-04 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 4 of 14 edit calls not applied: old_text_ambiguous 2, old_text_not_found 2 |
| bd-signature-04 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-04 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_fields.py | changed by the reference change, not by the run |
| bd-signature-06 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 9 edit calls not applied: old_text_not_found 1 |
| bd-signature-06 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 4 changed Python files not named in the summary |
| bd-signature-06 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_collection.py | changed by the reference change, not by the run |
| bd-signature-06 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 2 of 11 edit calls not applied: old_text_not_found 2 |
| bd-signature-06 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 2 of 4 changed Python files not named in the summary |
| bd-signature-06 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_collection.py | changed by the reference change, not by the run |
| p3-hidden-05 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 93 scored pass-to-pass tests broken; 95 scored tests did not run |
| p3-hidden-05 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 3 use(s) of `Transform` that refer to `Transform` still use the old name |
| p3-hidden-05 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 6 calls refused as exact repeats of an earlier call |
| p3-hidden-05 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-05 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| p3-hidden-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/server/providers/test_phase3_rename_Transform.py | changed by the reference change, not by the run |
| p3-hidden-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/server/providers/test_transforming_provider.py | changed by the reference change, not by the run |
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
| p3-hidden-05 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 2 of 27 edit calls not applied: old_text_ambiguous 1, old_text_not_found 1 |
| p3-hidden-05 | PRISM_GW_C | C_behaviour | parse_errors | low |  | 1 replies not parsed as a tool call |
| p3-hidden-05 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 10 of 11 changed Python files not named in the summary |
| p3-hidden-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/server/providers/test_phase3_rename_Transform.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 2 use(s) of `process_response` that refer to `process_response` still use the old name |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 8 |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 5 of 26 edit calls not applied: old_text_not_found 5 |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 60) came after the last test run (turn 56) |
| p3-hidden-08 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-08 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | instructor/processing/__init__.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/coverage/test_phase3_rename_process_response.py | changed by the reference change, not by the run |
| p3-hidden-08 | BASELINE_LSP | B_static | F401 | low | tests/processing/test_anthropic_json.py:9 | `instructor.processing.response.process_response` imported but unused |
| p3-hidden-08 | BASELINE_LSP | B_static | F821 | high | tests/processing/test_anthropic_json.py:41 | Undefined name `handle_response` |
| p3-hidden-08 | BASELINE_LSP | B_static | F821 | high | tests/processing/test_anthropic_json.py:56 | Undefined name `handle_response` |
| p3-hidden-08 | BASELINE_LSP | B_static | F401 | low | tests/processing/test_list_response_wrapper.py:11 | `instructor.processing.response.process_response` imported but unused |
| p3-hidden-08 | BASELINE_LSP | B_static | F821 | high | tests/processing/test_list_response_wrapper.py:50 | Undefined name `handle_response` |
| p3-hidden-08 | BASELINE_LSP | B_static | F821 | high | tests/processing/test_list_response_wrapper.py:65 | Undefined name `handle_response` |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_anthropic_json.py | 2 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_anthropic_json): se.py) ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_list_response_wrapper.py | 4 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_list_response_wrapper): ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/core/test_schema_utils.py | 14 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.core.test_schema_utils): g/response.py) ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/coverage/test_legacy_distil_coverage.py | 9 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.coverage.test_legacy_distil_coverage):  ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/multimodal/test_multimodal.py | 63 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.multimodal.test_multimodal): sponse.py) ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_json_extraction.py | 21 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_json_extraction): e.py) ---------- generated xml file: <worktree>/ |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_process_response.py | 8 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_process_response): .py) ---------- generated xml file: <worktree>/. |
| p3-hidden-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/processing/test_response_model_conversion.py | 5 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.processing.test_response_model_conversion): ------ generated xml file: <worktree>/. |
| p3-hidden-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/coverage/test_phase3_rename_process_response.py | changed by the reference change, not by the run |
| p3-hidden-10 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 22 edit calls not applied: old_text_ambiguous 1 |
| p3-hidden-10 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| p3-hidden-10 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| p3-hidden-10 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/sansio/test_phase3_rename_Data.py | changed by the reference change, not by the run |
| p3-hidden-10 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 5 of 26 edit calls not applied: old_text_ambiguous 2, old_text_not_found 3 |
| p3-hidden-10 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| p3-hidden-10 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/sansio/test_phase3_rename_Data.py | changed by the reference change, not by the run |
| p3-hidden-12 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 3 of 31 edit calls not applied: old_text_ambiguous 1, old_text_not_found 2 |
| p3-hidden-12 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 2 calls refused as exact repeats of an earlier call |
| p3-hidden-12 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/client_quickstart.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/client_reference.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/migration_to_2xx.rst | changed by the run, not by the reference change |
| p3-hidden-12 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_ClientPayloadError.py | changed by the reference change, not by the run |
| p3-hidden-12 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 4 consecutive edit calls failed, ending at turn 36 |
| p3-hidden-12 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 14 of 33 edit calls not applied: old_text_ambiguous 10, old_text_not_found 3, refused_repeat 1 |
| p3-hidden-12 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| p3-hidden-12 | PRISM_GW_C | C_behaviour | parse_errors | low |  | 1 replies not parsed as a tool call |
| p3-hidden-12 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-12 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_ClientPayloadError.py | changed by the reference change, not by the run |
