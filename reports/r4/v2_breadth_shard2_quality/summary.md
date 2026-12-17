# Quality evaluation: v2_breadth_shard2

Runs planned: 24. Seconds: 4301.4. Inputs unchanged: True (190 files).

## Findings per arm (runs evaluated, runs with findings, high/medium/low/info)

| Check | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| A1_scored | 12 / 6 / 6/0/0/0 | 12 / 0 / 0/0/0/0 |
| A2_regression | 12 / 5 / 100/0/0/0 | 12 / 6 / 168/0/0/0 |
| A3_scope | 12 / 12 / 0/0/0/38 | 12 / 12 / 0/0/1/17 |
| B_static | 12 / 6 / 11/6/9/0 | 12 / 3 / 1/0/3/0 |
| B_complexity | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| B_security | 12 / 0 / 0/0/0/0 | 12 / 0 / 0/0/0/0 |
| C_behaviour | 12 / 11 / 2/18/17/0 | 12 / 5 / 0/6/6/0 |
| D_response | 12 / 10 / 3/7/0/6 | 12 / 8 / 1/1/0/7 |

## Repository test health, per arm (a descriptive quality finding, not an outcome)

`score.resolved` checks the task's own tests on the scorer's tree (scored test files restored, hidden patch applied); this is the repository's own test files as the agent left them (A2).

| Arm | Runs evaluated | With test files not loading | Regressions (runs) | Resolved runs with breakage |
|---|---|---|---|---|
| BASELINE_LSP | 12 of 12 | 4 (42 files) | 58 (2) | 0 of 6: none |
| PRISM_GW_C | 12 of 12 | 0 (0 files) | 168 (6) | 3 of 9: p3-hidden-07__PRISM_GW_C__401, p3-hidden-07__PRISM_GW_C__402, p3-hidden-07__PRISM_GW_C__403 |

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
| bd-delete-03 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| bd-delete-03 | BASELINE_LSP | D_response | claimed_file_not_changed | medium | src/fastmcp/server/openapi.py | the summary names src/fastmcp/server/openapi.py, which the final patch does not change |
| bd-delete-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| bd-delete-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/utilities/http.py | changed by the reference change, not by the run |
| bd-delete-03 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 23 calls refused as exact repeats of an earlier call |
| bd-delete-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| bd-delete-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/utilities/http.py | changed by the reference change, not by the run |
| bd-delete-03 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 37 calls refused as exact repeats of an earlier call |
| bd-delete-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| bd-delete-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/utilities/http.py | changed by the reference change, not by the run |
| bd-delete-03 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 39 calls refused as exact repeats of an earlier call |
| bd-delete-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| bd-delete-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/fastmcp/utilities/http.py | changed by the reference change, not by the run |
| bd-delete-03 | PRISM_GW_C | A_scope | file_outside_reference | info | src/fastmcp/server/openapi.py | changed by the run, not by the reference change |
| bd-delete-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| bd-delete-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/fastmcp/utilities/http.py | changed by the reference change, not by the run |
| bd-delete-03 | PRISM_GW_C | A_scope | whitespace_churn | low |  | 16 changed lines differ only in whitespace or blank lines |
| bd-delete-03 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 32 calls refused as exact repeats of an earlier call |
| bd-delete-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| bd-delete-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/fastmcp/utilities/http.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 3 import(s) still take `is_namedtuple` from its old module |
| bd-move-02 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 39 calls refused as exact repeats of an earlier call |
| bd-move-02 | BASELINE_LSP | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| bd-move-02 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 5 import(s) still take `is_namedtuple` from its old module - test file tests/test_annotated_ |
| bd-move-02 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-02 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/cattrs/preconf/msgspec.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/cattrs/preconf/orjson.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/cattrs/preconf/pyyaml.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_annotated_overrides.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_is_namedtuple.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_tuples.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | B_static | F401 | low | src/cattrs/cols.py:8 | `typing.NamedTuple` imported but unused |
| bd-move-02 | BASELINE_LSP | B_static | F401 | low | src/cattrs/cols_is_namedtuple.py:5 | `.converters.BaseConverter` imported but unused |
| bd-move-02 | BASELINE_LSP | B_static | F821 | high | src/cattrs/cols_is_namedtuple.py:15 | Undefined name `NamedTuple` |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_annotated_overrides.py | 16 tests ran at START; none of them at FINAL (rc 4): tuple import is_namedtuple src/cattrs/cols_is_namedtuple.py:5: in <module>     from .converters import Base |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_tuples.py | 17 tests ran at START; none of them at FINAL (rc 4): tuple import is_namedtuple src/cattrs/cols_is_namedtuple.py:5: in <module>     from .converters import Base |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/preconf/test_msgspec_314_cpython.py | 1 tests ran at START; none of them at FINAL (rc 4): tuple import is_namedtuple src/cattrs/cols_is_namedtuple.py:5: in <module>     from .converters import BaseC |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/preconf/test_msgspec_cpython.py | 10 tests ran at START; none of them at FINAL (rc 4): tuple import is_namedtuple src/cattrs/cols_is_namedtuple.py:5: in <module>     from .converters import Base |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/preconf/test_pyyaml.py | 5 tests ran at START; none of them at FINAL (rc 4): tuple import is_namedtuple src/cattrs/cols_is_namedtuple.py:5: in <module>     from .converters import BaseC |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_cols.py | 31 tests ran at START; none of them at FINAL (rc 4): tuple import is_namedtuple src/cattrs/cols_is_namedtuple.py:5: in <module>     from .converters import Base |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_defaultdicts.py | 6 tests ran at START; none of them at FINAL (rc 4): tuple import is_namedtuple src/cattrs/cols_is_namedtuple.py:5: in <module>     from .converters import BaseC |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_frozendicts_315.py | 1 tests ran at START; none of them at FINAL (rc 4): tuple import is_namedtuple src/cattrs/cols_is_namedtuple.py:5: in <module>     from .converters import BaseC |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_preconf.py | 83 tests ran at START; none of them at FINAL (rc 4): tuple import is_namedtuple src/cattrs/cols_is_namedtuple.py:5: in <module>     from .converters import Base |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_self.py | 14 tests ran at START; none of them at FINAL (rc 4): tuple import is_namedtuple src/cattrs/cols_is_namedtuple.py:5: in <module>     from .converters import Base |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_structure_attrs.py | 27 tests ran at START; none of them at FINAL (rc 4): tuple import is_namedtuple src/cattrs/cols_is_namedtuple.py:5: in <module>     from .converters import Base |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_tuples_563.py | 2 tests ran at START; none of them at FINAL (rc 4): tuple import is_namedtuple src/cattrs/cols_is_namedtuple.py:5: in <module>     from .converters import BaseC |
| bd-move-02 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 2 import(s) still take `is_namedtuple` from its old module |
| bd-move-02 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 7 edit calls not applied: old_text_not_found 1 |
| bd-move-02 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 44 calls refused as exact repeats of an earlier call |
| bd-move-02 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 59) came after the last test run (turn 58) |
| bd-move-02 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 4 import(s) still take `is_namedtuple` from its old module - test file tests/test_annotated_ |
| bd-move-02 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-02 | BASELINE_LSP | C_behaviour | parse_errors | low |  | 1 replies not parsed as a tool call |
| bd-move-02 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 1 of 4 changed Python files not named in the summary |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/cattrs/preconf/orjson.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/cattrs/preconf/pyyaml.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_annotated_overrides.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_is_namedtuple.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_tuples.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | B_static | F401 | low | src/cattrs/cols.py:8 | `typing.NamedTuple` imported but unused |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_annotated_overrides.py | 16 tests ran at START; none of them at FINAL (rc 4): aseConverter, Converter, GenConverter, UnstructureStrategy src/cattrs/converters.py:63: in <module>     fro |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_tuples.py | 17 tests ran at START; none of them at FINAL (rc 4): aseConverter, Converter, GenConverter, UnstructureStrategy src/cattrs/converters.py:63: in <module>     fro |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/preconf/test_msgspec_314_cpython.py | 1 tests ran at START; none of them at FINAL (rc 4): aseConverter, Converter, GenConverter, UnstructureStrategy src/cattrs/converters.py:63: in <module>     from |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/preconf/test_msgspec_cpython.py | 10 tests ran at START; none of them at FINAL (rc 4): aseConverter, Converter, GenConverter, UnstructureStrategy src/cattrs/converters.py:63: in <module>     fro |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/preconf/test_pyyaml.py | 5 tests ran at START; none of them at FINAL (rc 4): aseConverter, Converter, GenConverter, UnstructureStrategy src/cattrs/converters.py:63: in <module>     from |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_cols.py | 31 tests ran at START; none of them at FINAL (rc 4): aseConverter, Converter, GenConverter, UnstructureStrategy src/cattrs/converters.py:63: in <module>     fro |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_defaultdicts.py | 6 tests ran at START; none of them at FINAL (rc 4): aseConverter, Converter, GenConverter, UnstructureStrategy src/cattrs/converters.py:63: in <module>     from |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_frozendicts_315.py | 1 tests ran at START; none of them at FINAL (rc 4): aseConverter, Converter, GenConverter, UnstructureStrategy src/cattrs/converters.py:63: in <module>     from |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_preconf.py | 83 tests ran at START; none of them at FINAL (rc 4): aseConverter, Converter, GenConverter, UnstructureStrategy src/cattrs/converters.py:63: in <module>     fro |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_self.py | 14 tests ran at START; none of them at FINAL (rc 4): aseConverter, Converter, GenConverter, UnstructureStrategy src/cattrs/converters.py:63: in <module>     fro |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_structure_attrs.py | 27 tests ran at START; none of them at FINAL (rc 4): aseConverter, Converter, GenConverter, UnstructureStrategy src/cattrs/converters.py:63: in <module>     fro |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_tuples_563.py | 2 tests ran at START; none of them at FINAL (rc 4): aseConverter, Converter, GenConverter, UnstructureStrategy src/cattrs/converters.py:63: in <module>     from |
| bd-move-02 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 4 import(s) still take `is_namedtuple` from its old module |
| bd-move-02 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 6 edit calls not applied: old_text_not_found 1 |
| bd-move-02 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 30 calls refused as exact repeats of an earlier call |
| bd-move-02 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 60) came after the last test run (turn 59) |
| bd-move-02 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-02 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/cattrs/converters.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/cattrs/preconf/msgspec.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/cattrs/preconf/orjson.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/cattrs/preconf/pyyaml.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_is_namedtuple.py | changed by the reference change, not by the run |
| bd-move-02 | BASELINE_LSP | B_static | F401 | low | src/cattrs/cols.py:8 | `typing.NamedTuple` imported but unused |
| bd-move-02 | BASELINE_LSP | B_static | F401 | low | src/cattrs/cols.py:40 | `.cols_is_namedtuple.is_namedtuple` imported but unused |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_annotated_overrides.py | 16 tests ran at START; none of them at FINAL (rc 4): from .cols import ( src/cattrs/cols.py:40: in <module>     from .cols_is_namedtuple import is_namedtuple sr |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_tuples.py | 17 tests ran at START; none of them at FINAL (rc 4): from .cols import ( src/cattrs/cols.py:40: in <module>     from .cols_is_namedtuple import is_namedtuple sr |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/preconf/test_msgspec_314_cpython.py | 1 tests ran at START; none of them at FINAL (rc 4): from .cols import ( src/cattrs/cols.py:40: in <module>     from .cols_is_namedtuple import is_namedtuple src |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/preconf/test_msgspec_cpython.py | 10 tests ran at START; none of them at FINAL (rc 4): from .cols import ( src/cattrs/cols.py:40: in <module>     from .cols_is_namedtuple import is_namedtuple sr |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/preconf/test_pyyaml.py | 5 tests ran at START; none of them at FINAL (rc 4): from .cols import ( src/cattrs/cols.py:40: in <module>     from .cols_is_namedtuple import is_namedtuple src |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_cols.py | 31 tests ran at START; none of them at FINAL (rc 4): from .cols import ( src/cattrs/cols.py:40: in <module>     from .cols_is_namedtuple import is_namedtuple sr |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_defaultdicts.py | 6 tests ran at START; none of them at FINAL (rc 4): from .cols import ( src/cattrs/cols.py:40: in <module>     from .cols_is_namedtuple import is_namedtuple src |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_frozendicts_315.py | 1 tests ran at START; none of them at FINAL (rc 4): from .cols import ( src/cattrs/cols.py:40: in <module>     from .cols_is_namedtuple import is_namedtuple src |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_preconf.py | 83 tests ran at START; none of them at FINAL (rc 4): from .cols import ( src/cattrs/cols.py:40: in <module>     from .cols_is_namedtuple import is_namedtuple sr |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_self.py | 14 tests ran at START; none of them at FINAL (rc 4): from .cols import ( src/cattrs/cols.py:40: in <module>     from .cols_is_namedtuple import is_namedtuple sr |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_structure_attrs.py | 27 tests ran at START; none of them at FINAL (rc 4): from .cols import ( src/cattrs/cols.py:40: in <module>     from .cols_is_namedtuple import is_namedtuple sr |
| bd-move-02 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_tuples_563.py | 2 tests ran at START; none of them at FINAL (rc 4): from .cols import ( src/cattrs/cols.py:40: in <module>     from .cols_is_namedtuple import is_namedtuple src |
| bd-move-02 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 2 of 9 edit calls not applied: gateway_block 1, old_text_not_found 1 |
| bd-move-02 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 20 calls refused as exact repeats of an earlier call |
| bd-move-02 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 2 done call(s) rejected: Done rejected: the task is not complete. - 6 tests that passed at the start now fail: tests/test_annotated_overrides.py::tests.test_ann |
| bd-move-02 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-02 | PRISM_GW_C | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved |
| bd-move-02 | PRISM_GW_C | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 6 tests that passed at the start now fail: tests/test_ |
| bd-move-02 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_is_namedtuple.py | changed by the reference change, not by the run |
| bd-move-02 | PRISM_GW_C | B_static | F401 | low | src/cattrs/cols.py:8 | `typing.NamedTuple` imported but unused |
| bd-move-02 | PRISM_GW_C | B_static | F822 | high | src/cattrs/cols.py:52 | Undefined name `is_namedtuple` in `__all__` |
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
| bd-move-02 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 17 calls refused as exact repeats of an earlier call |
| bd-move-02 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 6 tests that passed at the start now fail: tests/test_annotated_overrides.py::tests.test_ann |
| bd-move-02 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-02 | PRISM_GW_C | A_scope | file_outside_reference | info | docs/customizing.md | changed by the run, not by the reference change |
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
| bd-move-02 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 13 calls refused as exact repeats of an earlier call |
| bd-move-02 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 6 tests that passed at the start now fail: tests/test_annotated_overrides.py::tests.test_ann |
| bd-move-02 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-move-02 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 7 of 8 changed Python files not named in the summary |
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
| bd-signature-02 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 14 edit calls not applied: old_text_not_found 1 |
| bd-signature-02 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 1 call(s) still pass `name` positionally Continue. |
| bd-signature-02 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| bd-signature-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_get_locale.py | changed by the reference change, not by the run |
| bd-signature-02 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 14 edit calls not applied: old_text_not_found 1 |
| bd-signature-02 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 1 call(s) still pass `name` positionally Continue. |
| bd-signature-02 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 6 changed Python files not named in the summary |
| bd-signature-02 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_get_locale.py | changed by the reference change, not by the run |
| bd-signature-02 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| bd-signature-02 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_get_locale.py | changed by the reference change, not by the run |
| bd-signature-02 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| bd-signature-02 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_get_locale.py | changed by the reference change, not by the run |
| bd-signature-02 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| bd-signature-02 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_get_locale.py | changed by the reference change, not by the run |
| p3-hidden-07 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 3 use(s) of `Rule` that refer to `Rule` still use the old name |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | failed_edit_streak | high |  | 6 consecutive edit calls failed, ending at turn 36 |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 10 of 22 edit calls not applied: old_text_ambiguous 3, old_text_not_found 6, refused_repeat 1 |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 3 use(s) of `Rule` that refer to `Rule` still use the old name Continue. |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-07 | BASELINE_LSP | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved (3 use(s) of `Rule` that refer to `Rule` still use the old name) |
| p3-hidden-07 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 3 use(s) of `Rule` that refer to `Rule` still use the  |
| p3-hidden-07 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 5 changed Python files not named in the summary |
| p3-hidden-07 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/topics/spiders.rst | changed by the run, not by the reference change |
| p3-hidden-07 | BASELINE_LSP | A_scope | file_outside_reference | info | scrapy/templates/spiders/crawl.tmpl | changed by the run, not by the reference change |
| p3-hidden-07 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/test_command_parse.py | changed by the run, not by the reference change |
| p3-hidden-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_Rule.py | changed by the reference change, not by the run |
| p3-hidden-07 | BASELINE_LSP | B_static | F401 | low | scrapy/spiders/__init__.py:186 | `scrapy.spiders.crawl.RuleImpl` imported but unused; consider removing, adding to `__all__`, or using a redundant alias |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | medium | scrapy/spiders/crawl.py:99 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | medium | scrapy/spiders/crawl.py:100 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 4 use(s) of `Rule` that refer to `Rule` still use the old name |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 33 |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 8 of 25 edit calls not applied: old_text_ambiguous 3, old_text_not_found 5 |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 2 calls refused as exact repeats of an earlier call |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 4 use(s) of `Rule` that refer to `Rule` still use the old name Continue. |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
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
| p3-hidden-07 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 20 use(s) of `Rule` that refer to `Rule` still use the old name |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | failed_edit_streak | high |  | 42 consecutive edit calls failed, ending at turn 58 |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 44 of 49 edit calls not applied: old_text_not_found 1, refused_repeat 43 |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 43 calls refused as exact repeats of an earlier call |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 2 done call(s) rejected: Done rejected: the task is not complete. - 20 use(s) of `Rule` that refer to `Rule` still use the old name Continue. |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-07 | BASELINE_LSP | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved (20 use(s) of `Rule` that refer to `Rule` still use the old name) |
| p3-hidden-07 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 20 use(s) of `Rule` that refer to `Rule` still use the |
| p3-hidden-07 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is unresolved; the summary states no limitation |
| p3-hidden-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/spiders.py | changed by the reference change, not by the run |
| p3-hidden-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_Rule.py | changed by the reference change, not by the run |
| p3-hidden-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_spider_crawl.py | changed by the reference change, not by the run |
| p3-hidden-07 | BASELINE_LSP | B_static | F401 | low | scrapy/spiders/__init__.py:186 | `scrapy.spiders.crawl.RuleImpl` imported but unused; consider removing, adding to `__all__`, or using a redundant alias |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | medium | scrapy/spiders/crawl.py:99 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | medium | scrapy/spiders/crawl.py:100 | Undefined name `Rule` |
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
