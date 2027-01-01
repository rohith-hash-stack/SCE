# Quality evaluation: breadth_shard2

Runs planned: 24. Seconds: 4930.4. Inputs unchanged: True (190 files).

## Findings per arm (runs evaluated, runs with findings, high/medium/low/info)

| Check | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| A1_scored | 12 / 4 / 4/0/0/0 | 12 / 0 / 0/0/0/0 |
| A2_regression | 12 / 6 / 144/0/0/0 | 12 / 6 / 150/0/0/0 |
| A3_scope | 12 / 12 / 0/0/0/37 | 12 / 12 / 0/0/0/15 |
| B_static | 12 / 6 / 33/6/11/0 | 12 / 3 / 1/0/4/0 |
| B_complexity | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| B_security | 11 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| C_behaviour | 12 / 6 / 2/12/14/0 | 12 / 5 / 0/8/8/0 |
| D_response | 12 / 8 / 1/7/0/5 | 12 / 9 / 1/2/0/8 |

## Repository test health, per arm (a descriptive quality finding, not an outcome)

`score.resolved` checks the task's own tests on the scorer's tree (scored test files restored, hidden patch applied); this is the repository's own test files as the agent left them (A2).

| Arm | Runs evaluated | With test files not loading | Regressions (runs) | Resolved runs with breakage |
|---|---|---|---|---|
| BASELINE_LSP | 12 of 12 | 3 (30 files) | 114 (4) | 0 of 6: none |
| PRISM_GW_C | 12 of 12 | 1 (3 files) | 147 (6) | 3 of 9: p3-hidden-07__PRISM_GW_C__401, p3-hidden-07__PRISM_GW_C__402, p3-hidden-07__PRISM_GW_C__403 |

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
| bd-delete-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| bd-delete-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/utilities/http.py | changed by the reference change, not by the run |
| bd-delete-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| bd-delete-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/utilities/http.py | changed by the reference change, not by the run |
| bd-delete-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| bd-delete-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/utilities/http.py | changed by the reference change, not by the run |
| bd-delete-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| bd-delete-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/fastmcp/utilities/http.py | changed by the reference change, not by the run |
| bd-delete-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| bd-delete-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/fastmcp/utilities/http.py | changed by the reference change, not by the run |
| bd-delete-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| bd-delete-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/fastmcp/utilities/http.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 3 import(s) still take `is_namedtuple` from its old module |
| bd-move-02 | BASELINE_LSP | C_behaviour | failed_edit_streak | high |  | 14 consecutive edit calls failed, ending at turn 59 |
| bd-move-02 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 15 of 24 edit calls not applied: old_text_not_found 1, refused_repeat 14 |
| bd-move-02 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 36 calls refused as exact repeats of an earlier call |
| bd-move-02 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 5 import(s) still take `is_namedtuple` from its old module - test file tests/test_annotated_ |
| bd-move-02 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-02 | BASELINE_LSP | C_behaviour | parse_errors | low |  | 1 replies not parsed as a tool call |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/cattrs/preconf/msgspec.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/cattrs/preconf/orjson.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/cattrs/preconf/pyyaml.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_annotated_overrides.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_is_namedtuple.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_tuples.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | B_static | F401 | low | src/cattrs/cols.py:8 | `typing.NamedTuple` imported but unused |
| bd-move-02 | BASELINE_LSP | B_static | F822 | high | src/cattrs/cols.py:52 | Undefined name `is_namedtuple` in `__all__` |
| bd-move-02 | BASELINE_LSP | B_static | E999 | high | src/cattrs/converters.py:76 | SyntaxError: Expected a statement |
| bd-move-02 | BASELINE_LSP | B_static | E999 | high | src/cattrs/converters.py:76 | SyntaxError: Expected a statement |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_annotated_overrides.py | 16 tests ran at START; none of them at FINAL (rc 4): odule>     from .converters import BaseConverter, Converter, GenConverter, UnstructureStrategy E     File " |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_tuples.py | 17 tests ran at START; none of them at FINAL (rc 4): odule>     from .converters import BaseConverter, Converter, GenConverter, UnstructureStrategy E     File " |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/preconf/test_msgspec_314_cpython.py | 1 tests ran at START; none of them at FINAL (rc 4): odule>     from .converters import BaseConverter, Converter, GenConverter, UnstructureStrategy E     File "< |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/preconf/test_msgspec_cpython.py | 10 tests ran at START; none of them at FINAL (rc 4): odule>     from .converters import BaseConverter, Converter, GenConverter, UnstructureStrategy E     File " |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/preconf/test_pyyaml.py | 5 tests ran at START; none of them at FINAL (rc 4): odule>     from .converters import BaseConverter, Converter, GenConverter, UnstructureStrategy E     File "< |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_cols.py | 31 tests ran at START; none of them at FINAL (rc 4): odule>     from .converters import BaseConverter, Converter, GenConverter, UnstructureStrategy E     File " |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_defaultdicts.py | 6 tests ran at START; none of them at FINAL (rc 4): odule>     from .converters import BaseConverter, Converter, GenConverter, UnstructureStrategy E     File "< |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_frozendicts_315.py | 1 tests ran at START; none of them at FINAL (rc 4): odule>     from .converters import BaseConverter, Converter, GenConverter, UnstructureStrategy E     File "< |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_preconf.py | 83 tests ran at START; none of them at FINAL (rc 4): odule>     from .converters import BaseConverter, Converter, GenConverter, UnstructureStrategy E     File " |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_self.py | 14 tests ran at START; none of them at FINAL (rc 4): odule>     from .converters import BaseConverter, Converter, GenConverter, UnstructureStrategy E     File " |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_structure_attrs.py | 27 tests ran at START; none of them at FINAL (rc 4): odule>     from .converters import BaseConverter, Converter, GenConverter, UnstructureStrategy E     File " |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_tuples_563.py | 2 tests ran at START; none of them at FINAL (rc 4): odule>     from .converters import BaseConverter, Converter, GenConverter, UnstructureStrategy E     File "< |
| bd-move-02 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 2 of 14 edit calls not applied: old_text_not_found 2 |
| bd-move-02 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 31 calls refused as exact repeats of an earlier call |
| bd-move-02 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 60) came after the last test run (turn 59) |
| bd-move-02 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-02 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_annotated_overrides.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_is_namedtuple.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_tuples.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | B_static | F401 | low | src/cattrs/cols.py:8 | `typing.NamedTuple` imported but unused |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_annotated_overrides.py | 16 tests ran at START; none of them at FINAL (rc 4): UnstructureStrategy src/cattrs/converters.py:76: in <module>     from .cols_is_namedtuple import is_namedtu |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_tuples.py | 17 tests ran at START; none of them at FINAL (rc 4): UnstructureStrategy src/cattrs/converters.py:76: in <module>     from .cols_is_namedtuple import is_namedtu |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/preconf/test_msgspec_314_cpython.py | 1 tests ran at START; none of them at FINAL (rc 4): UnstructureStrategy src/cattrs/converters.py:76: in <module>     from .cols_is_namedtuple import is_namedtup |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/preconf/test_msgspec_cpython.py | 10 tests ran at START; none of them at FINAL (rc 4): UnstructureStrategy src/cattrs/converters.py:76: in <module>     from .cols_is_namedtuple import is_namedtu |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/preconf/test_pyyaml.py | 5 tests ran at START; none of them at FINAL (rc 4): UnstructureStrategy src/cattrs/converters.py:76: in <module>     from .cols_is_namedtuple import is_namedtup |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_cols.py | 31 tests ran at START; none of them at FINAL (rc 4): UnstructureStrategy src/cattrs/converters.py:76: in <module>     from .cols_is_namedtuple import is_namedtu |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_defaultdicts.py | 6 tests ran at START; none of them at FINAL (rc 4): UnstructureStrategy src/cattrs/converters.py:76: in <module>     from .cols_is_namedtuple import is_namedtup |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_frozendicts_315.py | 1 tests ran at START; none of them at FINAL (rc 4): UnstructureStrategy src/cattrs/converters.py:76: in <module>     from .cols_is_namedtuple import is_namedtup |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_preconf.py | 83 tests ran at START; none of them at FINAL (rc 4): UnstructureStrategy src/cattrs/converters.py:76: in <module>     from .cols_is_namedtuple import is_namedtu |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_self.py | 14 tests ran at START; none of them at FINAL (rc 4): UnstructureStrategy src/cattrs/converters.py:76: in <module>     from .cols_is_namedtuple import is_namedtu |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_structure_attrs.py | 27 tests ran at START; none of them at FINAL (rc 4): UnstructureStrategy src/cattrs/converters.py:76: in <module>     from .cols_is_namedtuple import is_namedtu |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_tuples_563.py | 2 tests ran at START; none of them at FINAL (rc 4): UnstructureStrategy src/cattrs/converters.py:76: in <module>     from .cols_is_namedtuple import is_namedtup |
| bd-move-02 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 2 of 16 edit calls not applied: old_text_not_found 2 |
| bd-move-02 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 3 calls refused as exact repeats of an earlier call |
| bd-move-02 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 6 tests that passed at the start now fail: tests/test_annotated_overrides.py::tests.test_ann |
| bd-move-02 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-02 | BASELINE_LSP | C_behaviour | parse_errors | low |  | 1 replies not parsed as a tool call |
| bd-move-02 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 6 of 8 changed Python files not named in the summary |
| bd-move-02 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/customizing.md | changed by the run, not by the reference change |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_is_namedtuple.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | B_static | F401 | low | src/cattrs/cols.py:8 | `typing.NamedTuple` imported but unused |
| bd-move-02 | BASELINE_LSP | B_static | F401 | low | src/cattrs/cols.py:25 | `.cols_is_namedtuple.is_namedtuple` imported but unused |
| bd-move-02 | BASELINE_LSP | B_static | F811 | low | src/cattrs/converters.py:78 | Redefinition of unused `create_default_dis_func` from line 77 |
| bd-move-02 | BASELINE_LSP | B_static | F811 | low | src/cattrs/converters.py:78 | Redefinition of unused `is_supported_union` from line 77 |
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
| bd-move-02 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 4 consecutive edit calls failed, ending at turn 10 |
| bd-move-02 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 6 of 16 edit calls not applied: gateway_block 5, old_text_not_found 1 |
| bd-move-02 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 18 calls refused as exact repeats of an earlier call |
| bd-move-02 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 6 tests that passed at the start now fail: tests/test_annotated_overrides.py::tests.test_ann |
| bd-move-02 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-02 | PRISM_GW_C | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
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
| bd-move-02 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 3 of 16 edit calls not applied: gateway_block 1, old_text_not_found 2 |
| bd-move-02 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 17 calls refused as exact repeats of an earlier call |
| bd-move-02 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 6 tests that passed at the start now fail: tests/test_annotated_overrides.py::tests.test_ann |
| bd-move-02 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-02 | PRISM_GW_C | C_behaviour | parse_errors | low |  | 2 replies not parsed as a tool call |
| bd-move-02 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 7 of 8 changed Python files not named in the summary |
| bd-move-02 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_is_namedtuple.py | changed by the reference change, not by the run |
| bd-move-02 | PRISM_GW_C | B_static | F401 | low | src/cattrs/cols.py:8 | `typing.NamedTuple` imported but unused |
| bd-move-02 | PRISM_GW_C | B_static | F401 | low | src/cattrs/preconf/msgspec.py:30 | `..cols_is_namedtuple.is_nnamedtuple` imported but unused |
| bd-move-02 | PRISM_GW_C | B_static | F821 | high | src/cattrs/preconf/msgspec.py:141 | Undefined name `is_namedtuple` |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_annotated_overrides.py | tests.test_annotated_overrides::test_annotated_override_namedtuple[False] passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_annotated_overrides.py | tests.test_annotated_overrides::test_annotated_override_namedtuple[True] passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_tuples.py | tests.test_tuples::test_named_tuple_predicate passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_tuples.py | tests.test_tuples::test_simple_typed_namedtuples[False] passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_tuples.py | tests.test_tuples::test_simple_typed_namedtuples[True] passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | regression | high | tests/test_tuples.py | tests.test_tuples::test_type_names_with_quotes passed in both START runs and failed in both FINAL runs |
| bd-move-02 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/preconf/test_msgspec_cpython.py | 10 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.preconf.test_msgspec_cpython): : https://docs.pytest.org/en/stable/how-to/capture- |
| bd-move-02 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/preconf/test_pyyaml.py | 5 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.preconf.test_pyyaml):   -- Docs: https://docs.pytest.org/en/stable/how-to/capture-w |
| bd-move-02 | PRISM_GW_C | A_functional | test_file_fails_to_run | high | tests/test_preconf.py | 83 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_preconf): ey}\n")  -- Docs: https://docs.pytest.org/en/stable/how-to/capture- |
| bd-move-02 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 6 of 16 edit calls not applied: gateway_block 4, old_text_not_found 2 |
| bd-move-02 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 13 calls refused as exact repeats of an earlier call |
| bd-move-02 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 6 tests that passed at the start now fail: tests/test_annotated_overrides.py::tests.test_ann |
| bd-move-02 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-02 | PRISM_GW_C | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved |
| bd-move-02 | PRISM_GW_C | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 6 tests that passed at the start now fail: tests/test_ |
| bd-move-02 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 6 of 8 changed Python files not named in the summary |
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
| bd-signature-02 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| bd-signature-02 | BASELINE_LSP | A_scope | file_outside_reference | info | CHANGELOG.rst | changed by the run, not by the reference change |
| bd-signature-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_get_locale.py | changed by the reference change, not by the run |
| bd-signature-02 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 6 changed Python files not named in the summary |
| bd-signature-02 | BASELINE_LSP | A_scope | file_outside_reference | info | CHANGELOG.rst | changed by the run, not by the reference change |
| bd-signature-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_get_locale.py | changed by the reference change, not by the run |
| bd-signature-02 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| bd-signature-02 | BASELINE_LSP | A_scope | file_outside_reference | info | CHANGELOG.rst | changed by the run, not by the reference change |
| bd-signature-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_get_locale.py | changed by the reference change, not by the run |
| bd-signature-02 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 1 call(s) still pass `name` positionally Continue. |
| bd-signature-02 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| bd-signature-02 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_get_locale.py | changed by the reference change, not by the run |
| bd-signature-02 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| bd-signature-02 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_get_locale.py | changed by the reference change, not by the run |
| bd-signature-02 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 15 edit calls not applied: old_text_not_found 1 |
| bd-signature-02 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| bd-signature-02 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_get_locale.py | changed by the reference change, not by the run |
| p3-hidden-07 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 4 use(s) of `Rule` that refer to `Rule` still use the old name |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 4 of 31 edit calls not applied: old_text_ambiguous 1, old_text_not_found 3 |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 16 calls refused as exact repeats of an earlier call |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 4 use(s) of `Rule` that refer to `Rule` still use the old name Continue. |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-07 | BASELINE_LSP | D_response | claimed_file_not_changed | medium | tests/test_downloadermiddleware_downloadtimeout.py | the summary names tests/test_downloadermiddleware_downloadtimeout.py, which the final patch does not change |
| p3-hidden-07 | BASELINE_LSP | D_response | claimed_file_not_changed | medium | tests/test_downloadermiddleware_httpauth.py | the summary names tests/test_downloadermiddleware_httpauth.py, which the final patch does not change |
| p3-hidden-07 | BASELINE_LSP | D_response | claimed_file_not_changed | medium | tests/test_downloadermiddleware_httpcache.py | the summary names tests/test_downloadermiddleware_httpcache.py, which the final patch does not change |
| p3-hidden-07 | BASELINE_LSP | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved (4 use(s) of `Rule` that refer to `Rule` still use the old name) |
| p3-hidden-07 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 4 use(s) of `Rule` that refer to `Rule` still use the  |
| p3-hidden-07 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 5 changed Python files not named in the summary |
| p3-hidden-07 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/topics/spiders.rst | changed by the run, not by the reference change |
| p3-hidden-07 | BASELINE_LSP | A_scope | file_outside_reference | info | scrapy/templates/spiders/crawl.tmpl | changed by the run, not by the reference change |
| p3-hidden-07 | BASELINE_LSP | A_scope | file_outside_reference | info | sep/sep-014.rst | changed by the run, not by the reference change |
| p3-hidden-07 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/test_command_parse.py | changed by the run, not by the reference change |
| p3-hidden-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_Rule.py | changed by the reference change, not by the run |
| p3-hidden-07 | BASELINE_LSP | B_static | F401 | low | scrapy/spiders/__init__.py:186 | `scrapy.spiders.crawl.RuleImpl` imported but unused; consider removing, adding to `__all__`, or using a redundant alias |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | medium | scrapy/spiders/crawl.py:99 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | medium | scrapy/spiders/crawl.py:100 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F401 | low | tests/test_spider_crawl.py:13 | `scrapy.spiders.Rule` imported but unused |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:46 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:66 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:89 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:112 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:139 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:165 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:193 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:217 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:310 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:332 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncgen_parse_exc passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncgen_parse_loop passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncio_parse passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncio_parse_items_list passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncio_parse_items_single_element passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_bad_arguments[args0] passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_bad_arguments[args1] passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_bad_arguments[args2] passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_matching_rule_callback_set passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_matching_rule_default_callback passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_missing_callback passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_no_matching_rule passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_not_exists_with_not_matched_url passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_legacy_item_processor passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_no_reactor passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_output_flag passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_parse_items passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_parse_items_no_callback_passed passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_pipelines passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_request_with_cb_kwargs passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_request_with_meta passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_request_without_meta passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_retry_response_request passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_retry_response_request_with_custom_callback passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_spider_arguments passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_spider_found_by_url passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_spider_with_no_rules_attribute passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_unknown_spider passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_wrong_callback_passed passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 12 use(s) of `Rule` that refer to `Rule` still use the old name |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | failed_edit_streak | high |  | 21 consecutive edit calls failed, ending at turn 60 |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 25 of 43 edit calls not applied: old_text_ambiguous 2, old_text_not_found 4, refused_repeat 19 |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 19 calls refused as exact repeats of an earlier call |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-07 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-07 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/topics/spiders.rst | changed by the run, not by the reference change |
| p3-hidden-07 | BASELINE_LSP | A_scope | file_outside_reference | info | scrapy/templates/spiders/crawl.tmpl | changed by the run, not by the reference change |
| p3-hidden-07 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/test_command_parse.py | changed by the run, not by the reference change |
| p3-hidden-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_Rule.py | changed by the reference change, not by the run |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | medium | scrapy/spiders/crawl.py:99 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | medium | scrapy/spiders/crawl.py:100 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F401 | low | tests/test_spider_crawl.py:13 | `scrapy.spiders.RuleImpl` imported but unused |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:46 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:66 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:89 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:112 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:139 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:165 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:193 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:217 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:310 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:332 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncgen_parse_exc passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncgen_parse_loop passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncio_parse passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncio_parse_items_list passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncio_parse_items_single_element passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_bad_arguments[args0] passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_bad_arguments[args1] passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_bad_arguments[args2] passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_matching_rule_callback_set passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_matching_rule_default_callback passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_missing_callback passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_no_matching_rule passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_not_exists_with_not_matched_url passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_legacy_item_processor passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_no_reactor passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_output_flag passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_parse_items passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_parse_items_no_callback_passed passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_pipelines passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_request_with_cb_kwargs passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_request_with_meta passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_request_without_meta passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_retry_response_request passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_retry_response_request_with_custom_callback passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_spider_arguments passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_spider_found_by_url passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_spider_with_no_rules_attribute passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_unknown_spider passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_wrong_callback_passed passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 10 use(s) of `Rule` that refer to `Rule` still use the old name |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 5 consecutive edit calls failed, ending at turn 50 |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 19 of 37 edit calls not applied: old_text_ambiguous 8, old_text_not_found 7, refused_repeat 4 |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 4 calls refused as exact repeats of an earlier call |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-07 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-07 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/topics/spiders.rst | changed by the run, not by the reference change |
| p3-hidden-07 | BASELINE_LSP | A_scope | file_outside_reference | info | scrapy/templates/spiders/crawl.tmpl | changed by the run, not by the reference change |
| p3-hidden-07 | BASELINE_LSP | A_scope | file_outside_reference | info | sep/sep-014.rst | changed by the run, not by the reference change |
| p3-hidden-07 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/test_command_parse.py | changed by the run, not by the reference change |
| p3-hidden-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_Rule.py | changed by the reference change, not by the run |
| p3-hidden-07 | BASELINE_LSP | B_static | F401 | low | scrapy/spiders/__init__.py:186 | `scrapy.spiders.crawl.RuleImpl` imported but unused; consider removing, adding to `__all__`, or using a redundant alias |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | medium | scrapy/spiders/crawl.py:99 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | medium | scrapy/spiders/crawl.py:100 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F401 | low | tests/spiders.py:21 | `scrapy.spiders.crawl.Rule` imported but unused |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/spiders.py:481 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/spiders.py:509 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/spiders.py:525 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/spiders.py:541 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/spiders.py:586 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:46 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:66 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:89 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:139 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:332 | Undefined name `RuleImpl` |
| p3-hidden-07 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_closespider.py | 7 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_closespider): !!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!! |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncgen_parse_exc passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncgen_parse_loop passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncio_parse passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncio_parse_items_list passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncio_parse_items_single_element passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_bad_arguments[args0] passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_bad_arguments[args1] passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_bad_arguments[args2] passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_matching_rule_callback_set passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_matching_rule_default_callback passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_missing_callback passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_no_matching_rule passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_not_exists_with_not_matched_url passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_legacy_item_processor passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_no_reactor passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_output_flag passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_parse_items passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_parse_items_no_callback_passed passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_pipelines passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_request_with_cb_kwargs passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_request_with_meta passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_request_without_meta passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_retry_response_request passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_retry_response_request_with_custom_callback passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_spider_arguments passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_spider_found_by_url passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_spider_with_no_rules_attribute passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_unknown_spider passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_wrong_callback_passed passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_command_runspider.py | 58 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_command_runspider): !!!!!!! Interrupted: 1 error during collection !!!!!!!!!! |
| p3-hidden-07 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_core_scraper.py | 1 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_core_scraper): !!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!! |
| p3-hidden-07 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_crawl.py | 63 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_crawl): !!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!! 4 |
| p3-hidden-07 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_crawler.py | 49 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_crawler): !!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!! |
| p3-hidden-07 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_crawler_runners.py | 29 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_crawler_runners): !!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!! |
| p3-hidden-07 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| p3-hidden-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_Rule.py | changed by the reference change, not by the run |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncgen_parse_exc passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncgen_parse_loop passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncio_parse passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncio_parse_items_list passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncio_parse_items_single_element passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_bad_arguments[args0] passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_bad_arguments[args1] passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_bad_arguments[args2] passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_matching_rule_callback_set passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_matching_rule_default_callback passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_missing_callback passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_no_matching_rule passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_not_exists_with_not_matched_url passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_legacy_item_processor passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_no_reactor passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_output_flag passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_parse_items passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_parse_items_no_callback_passed passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_pipelines passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_request_with_cb_kwargs passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_request_with_meta passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_request_without_meta passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_retry_response_request passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_retry_response_request_with_custom_callback passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_spider_arguments passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_spider_found_by_url passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_spider_with_no_rules_attribute passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_unknown_spider passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_wrong_callback_passed passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| p3-hidden-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_Rule.py | changed by the reference change, not by the run |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncgen_parse_exc passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncgen_parse_loop passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncio_parse passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncio_parse_items_list passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncio_parse_items_single_element passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_bad_arguments[args0] passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_bad_arguments[args1] passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_bad_arguments[args2] passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_matching_rule_callback_set passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_matching_rule_default_callback passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_missing_callback passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_no_matching_rule passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_not_exists_with_not_matched_url passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_legacy_item_processor passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_no_reactor passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_output_flag passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_parse_items passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_parse_items_no_callback_passed passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_pipelines passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_request_with_cb_kwargs passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_request_with_meta passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_request_without_meta passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_retry_response_request passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_retry_response_request_with_custom_callback passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_spider_arguments passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_spider_found_by_url passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_spider_with_no_rules_attribute passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_unknown_spider passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_wrong_callback_passed passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| p3-hidden-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_Rule.py | changed by the reference change, not by the run |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncgen_parse_exc passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncgen_parse_loop passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncio_parse passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncio_parse_items_list passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_async_def_asyncio_parse_items_single_element passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_bad_arguments[args0] passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_bad_arguments[args1] passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_bad_arguments[args2] passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_matching_rule_callback_set passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_matching_rule_default_callback passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_missing_callback passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_no_matching_rule passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_crawlspider_not_exists_with_not_matched_url passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_legacy_item_processor passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_no_reactor passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_output_flag passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_parse_items passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_parse_items_no_callback_passed passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_pipelines passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_request_with_cb_kwargs passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_request_with_meta passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_request_without_meta passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_retry_response_request passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_retry_response_request_with_custom_callback passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_spider_arguments passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_spider_found_by_url passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_spider_with_no_rules_attribute passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_unknown_spider passed in both START runs and failed in both FINAL runs |
| p3-hidden-07 | PRISM_GW_C | A_functional | regression | high | tests/test_command_parse.py | tests.test_command_parse.TestParseCommand::test_wrong_callback_passed passed in both START runs and failed in both FINAL runs |
