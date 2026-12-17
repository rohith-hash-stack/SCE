# Quality evaluation: v3_main_shard4

Runs planned: 30. Seconds: 3716.6. Inputs unchanged: True (246 files).

## Findings per arm (runs evaluated, runs with findings, high/medium/low/info)

| Check | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| A1_scored | 15 / 3 / 4/0/0/0 | 15 / 3 / 4/0/0/0 |
| A2_regression | 15 / 2 / 52/0/0/0 | 15 / 3 / 180/0/0/0 |
| A3_scope | 15 / 15 / 0/0/3/41 | 15 / 15 / 0/0/1/27 |
| B_static | 15 / 4 / 1/2/5/0 | 15 / 3 / 0/0/4/0 |
| B_complexity | 15 / 2 / 0/1/5/0 | 15 / 1 / 0/2/2/0 |
| B_security | 15 / 0 / 0/0/0/0 | 15 / 0 / 0/0/0/0 |
| C_behaviour | 15 / 12 / 2/14/18/0 | 15 / 9 / 0/8/11/0 |
| D_response | 15 / 13 / 0/5/0/9 | 15 / 13 / 0/3/0/10 |

## Repository test health, per arm (a descriptive quality finding, not an outcome)

`score.resolved` checks the task's own tests on the scorer's tree (scored test files restored, hidden patch applied); this is the repository's own test files as the agent left them (A2).

| Arm | Runs evaluated | With test files not loading | Regressions (runs) | Resolved runs with breakage |
|---|---|---|---|---|
| BASELINE_LSP | 15 of 15 | 0 (0 files) | 52 (2) | 0 of 12: none |
| PRISM_GW_C | 15 of 15 | 0 (0 files) | 180 (3) | 1 of 12: p3-hidden-07__PRISM_GW_C__801 |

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
| bd-delete-03 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 18 calls refused as exact repeats of an earlier call |
| bd-delete-03 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-03 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| bd-delete-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| bd-delete-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/utilities/http.py | changed by the reference change, not by the run |
| bd-delete-03 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 12 calls refused as exact repeats of an earlier call |
| bd-delete-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| bd-delete-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/fastmcp/utilities/http.py | changed by the reference change, not by the run |
| bd-delete-05 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 25 scored pass-to-pass tests broken |
| bd-delete-05 | BASELINE_LSP | C_behaviour | failed_edit_streak | high |  | 6 consecutive edit calls failed, ending at turn 56 |
| bd-delete-05 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 11 of 23 edit calls not applied: old_text_not_found 10, refused_repeat 1 |
| bd-delete-05 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| bd-delete-05 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 25 tests that passed at the start now fail: tests/test_specifiers.py::tests.test_specifiers. |
| bd-delete-05 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-05 | BASELINE_LSP | C_behaviour | parse_errors | low |  | 1 replies not parsed as a tool call |
| bd-delete-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_specifiers.py | changed by the reference change, not by the run |
| bd-delete-05 | BASELINE_LSP | A_scope | whitespace_churn | low |  | 14 changed lines differ only in whitespace or blank lines |
| bd-delete-05 | BASELINE_LSP | B_static | complexity_increase | medium | src/packaging/_ranges.py:464 | filter_by_ranges: complexity 44 -> 56 (rank F -> F) |
| bd-delete-05 | BASELINE_LSP | B_static | complexity_increase | low | src/packaging/specifiers.py:386 | Specifier._get_spec_version: complexity 4 -> 5 (rank A -> A) |
| bd-delete-05 | BASELINE_LSP | B_static | complexity_increase | low | src/packaging/specifiers.py:621 | Specifier.contains: complexity 9 -> 10 (rank B -> B) |
| bd-delete-05 | BASELINE_LSP | B_static | complexity_increase | low | src/packaging/specifiers.py:751 | _apply_prereleases_filter: complexity 7 -> 8 (rank B -> B) |
| bd-delete-05 | BASELINE_LSP | B_static | complexity_increase | low | src/packaging/specifiers.py:1349 | _pep440_filter_prereleases: complexity 9 -> 10 (rank B -> B) |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestIsUnsatisfiable::test_satisfiable[===FOOBAR,===foobar] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestIsUnsatisfiable::test_satisfiable[===FooBar,===FOOBAR] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestIsUnsatisfiable::test_satisfiable[===foobar] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestIsUnsatisfiable::test_satisfiable_prereleases_false[===foobar] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestIsUnsatisfiable::test_unsatisfiable_prereleases_false[===1.0.dev0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestIsUnsatisfiable::test_unsatisfiable_prereleases_false[===1.0a1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_contains_arbitrary_equality_contains[foobar-===foobar-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[False-versions1-expected1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[False-versions4-expected4] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[False-versions7-expected7] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[None-versions0-expected0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[None-versions3-expected3] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[None-versions6-expected6] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[True-versions2-expected2] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[True-versions5-expected5] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[True-versions8-expected8] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_ordering_with_arbitrary[versions0-expected0] passed in both START runs and failed in both FINAL run |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifierset_filter_with_key[False-expected_indexes2] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifierset_filter_with_key[None-expected_indexes0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[-False-None-input16-expected16] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[-False-None-input20-expected20] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[-None-False-input12-expected12] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[-None-None-input0-expected0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers::test_filter_arbitrary_constructor_prereleases_false_skips_pre passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers::test_filter_arbitrary_with_prereleases_false_skips_pre passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | scored_pass_to_pass_broken | high |  | 131 scored pass-to-pass tests broken |
| bd-delete-05 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 3 of 12 edit calls not applied: old_text_not_found 3 |
| bd-delete-05 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 5 calls refused as exact repeats of an earlier call |
| bd-delete-05 | PRISM_GW_C | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 60) came after the last test run (turn 56) |
| bd-delete-05 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-05 | PRISM_GW_C | D_response | no_final_response | medium |  | the run left no final summary |
| bd-delete-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/packaging/_ranges.py | changed by the reference change, not by the run |
| bd-delete-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_specifiers.py | changed by the reference change, not by the run |
| bd-delete-05 | PRISM_GW_C | A_scope | whitespace_churn | low |  | 4 changed lines differ only in whitespace or blank lines |
| bd-delete-05 | PRISM_GW_C | B_static | complexity_increase | low | src/packaging/specifiers.py:618 | Specifier.contains: complexity 9 -> 10 (rank B -> B) |
| bd-delete-05 | PRISM_GW_C | B_static | complexity_increase | medium | src/packaging/specifiers.py:1166 | SpecifierSet.contains: complexity 20 -> 22 (rank C -> D) |
| bd-delete-05 | PRISM_GW_C | B_static | complexity_increase | low | src/packaging/specifiers.py:748 | _apply_prereleases_filter: complexity 7 -> 8 (rank B -> B) |
| bd-delete-05 | PRISM_GW_C | B_static | complexity_increase | medium | src/packaging/specifiers.py:1339 | _pep440_filter_prereleases: complexity 9 -> 12 (rank B -> C) |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestIsUnsatisfiable::test_satisfiable[===FOOBAR,===foobar] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestIsUnsatisfiable::test_satisfiable[===FooBar,===FOOBAR] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestIsUnsatisfiable::test_satisfiable[===foobar] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestIsUnsatisfiable::test_satisfiable_prereleases_false[===foobar] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestIsUnsatisfiable::test_unsatisfiable_prereleases_false[===1.0.dev0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestIsUnsatisfiable::test_unsatisfiable_prereleases_false[===1.0a1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_comparison_ignores_local[1.0.0+local-!=1.0.0-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_comparison_ignores_local[1.0.0+local-<1.0.0-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_comparison_ignores_local[1.0.0+local-<=1.0.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_comparison_ignores_local[1.0.0+local-==1.0.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_comparison_ignores_local[1.0.0+local->1.0.0-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_comparison_ignores_local[1.0.0+local->=1.0.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_contains_arbitrary_equality_normalization[===1.01-version5-False] passed in both START runs and failed in both FINA |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_contains_arbitrary_equality_normalization[===1.1-version4-True] passed in both START runs and failed in both FINAL  |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_contains_arbitrary_equality_normalization[===1.a1-version10-False] passed in both START runs and failed in both FIN |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_contains_arbitrary_equality_normalization[===1a1-version11-True] passed in both START runs and failed in both FINAL |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_contains_arbitrary_equality_normalization[>=1.0,===1.01-version16-False] passed in both START runs and failed in bo |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_contains_arbitrary_equality_normalization[>=1.0,===1.1-version15-True] passed in both START runs and failed in both |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0.1+local] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0.1.dev1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0.1.post1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0.1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0.1a1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0.dev0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0.dev456+local] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0.dev456] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0.post0.dev0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0.post0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0.post456+local] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0.post456.dev34] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0.post456] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0a0.post0.dev0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0a0.post0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0a0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0a1+local] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0a1.dev1+local] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0a1.dev1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0a1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0b0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0b1.dev456] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0b2-346] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0b2.post345.dev456] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0b2.post345] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0b2] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0c1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0rc0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0rc1.dev1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.0rc2] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.1.dev1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.2+0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.2+1.1.0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.2+1.1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.2+1.abc] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.2+123456] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.2+123] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.2+1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.2+2] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.2+a] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.2+abc] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.2+abcdef] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.2+def] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.2.r32+123456] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1!1.2.rev33+123456] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0.1+local] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0.1.dev1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0.1.post1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0.1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0.1a1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0.dev0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0.dev456+local] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0.dev456] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0.post0.dev0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0.post0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0.post456+local] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0.post456.dev34] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0.post456] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0a0.post0.dev0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0a0.post0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0a0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0a1+local] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0a1.dev1+local] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0a1.dev1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0a1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0b0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0b1.dev456] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0b2-346] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0b2.post345.dev456] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0b2.post345] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0b2] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0c1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0rc0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0rc1.dev1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.0rc2] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.1.dev1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.2+0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.2+1.1.0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.2+1.1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.2+1.abc] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.2+123456] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.2+123] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.2+1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.2+2] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.2+a] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.2+abc] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.2+abcdef] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.2+def] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.2.r32+123456] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier[1.2.rev33+123456] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[False-versions7-expected7] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifierset_filter_with_key[False-expected_indexes2] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_contains_prereleases passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[-False-None-input16-expected16] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[-False-None-input20-expected20] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[-None-False-input12-expected12] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_prereleases_explicit[False-None-1.0.dev1-False-True-] passed in both START runs and failed in both FINAL  |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_prereleases_explicit[False-True-1.0.dev1-False-True-] passed in both START runs and failed in both FINAL  |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_prereleases_explicit[False-True-1.0.post1.dev1-False-True-] passed in both START runs and failed in both  |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_prereleases_explicit[None-False-2.0a1-True-False-] passed in both START runs and failed in both FINAL run |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_prereleases_explicit[None-True-1.0.dev1-True-True-] passed in both START runs and failed in both FINAL ru |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_prereleases_explicit[None-True-1.0.dev4-True-True-] passed in both START runs and failed in both FINAL ru |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_prereleases_explicit[None-True-1.0a1-True-True-] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_prereleases_explicit[None-True-1.0b2-True-True-] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_prereleases_explicit[None-True-1.0rc3-True-True-] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_prereleases_explicit[None-True-2.0b1-True-True-] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_prereleases_explicit[True-False-1.0.dev1-True-False-] passed in both START runs and failed in both FINAL  |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_prereleases_explicit[True-False-1.0rc1-True-False-] passed in both START runs and failed in both FINAL ru |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_prereleases_explicit[True-None-1.0.dev1-True-True-] passed in both START runs and failed in both FINAL ru |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers::test_filter_arbitrary_constructor_prereleases_false_skips_pre passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers::test_filter_arbitrary_with_prereleases_false_skips_pre passed in both START runs and failed in both FINAL runs |
| bd-delete-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 2 of 8 edit calls not applied: old_text_not_found 2 |
| bd-delete-08 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 7 calls refused as exact repeats of an earlier call |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/datastructures/cache_control.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/debug/tbtools.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/middleware/shared_data.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/routing/matcher.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/serving.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/sansio/test_request.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_datastructures.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_debug.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_security.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | whitespace_churn | low |  | 32 changed lines differ only in whitespace or blank lines |
| bd-delete-08 | BASELINE_LSP | B_static | complexity_increase | low | src/werkzeug/_reloader.py:172 | ReloaderLoop: complexity 2 -> 4 (rank A -> A) |
| bd-delete-08 | PRISM_GW_C | A_functional | scored_pass_to_pass_broken | high |  | 3 scored pass-to-pass tests broken |
| bd-delete-08 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 8 calls refused as exact repeats of an earlier call |
| bd-delete-08 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-08 | PRISM_GW_C | D_response | no_final_response | medium |  | the run left no final summary |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/datastructures/cache_control.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/debug/tbtools.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/middleware/shared_data.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/routing/matcher.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/werkzeug/serving.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/sansio/test_request.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_datastructures.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_debug.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_security.py | changed by the reference change, not by the run |
| bd-move-01 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 5 changed Python files not named in the summary |
| bd-move-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_raise_error.py | changed by the reference change, not by the run |
| bd-move-01 | BASELINE_LSP | B_static | F401 | low | src/cattrs/fns.py:3 | `typing.NoReturn` imported but unused |
| bd-move-01 | BASELINE_LSP | B_static | F401 | low | src/cattrs/fns.py:6 | `.errors.StructureHandlerNotFoundError` imported but unused |
| bd-move-01 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 5 changed Python files not named in the summary |
| bd-move-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_raise_error.py | changed by the reference change, not by the run |
| bd-move-01 | PRISM_GW_C | B_static | F401 | low | src/cattrs/fns.py:3 | `typing.NoReturn` imported but unused |
| bd-move-01 | PRISM_GW_C | B_static | F401 | low | src/cattrs/fns.py:6 | `.errors.StructureHandlerNotFoundError` imported but unused |
| bd-move-03 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 6 edit calls not applied: old_text_not_found 1 |
| bd-move-03 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 1 of 4 changed Python files not named in the summary |
| bd-move-03 | BASELINE_LSP | A_scope | file_outside_reference | info | src/pendulum/parsing/iso8601.py | changed by the run, not by the reference change |
| bd-move-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_week_day.py | changed by the reference change, not by the run |
| bd-move-03 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:10 | `pendulum.constants.DAY_OF_WEEK_TABLE` imported but unused |
| bd-move-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_week_day.py | changed by the reference change, not by the run |
| bd-move-03 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:10 | `pendulum.constants.DAY_OF_WEEK_TABLE` imported but unused |
| bd-move-05 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 10 edit calls not applied: old_text_not_found 1 |
| bd-move-05 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 23) came after the last test run (turn 19) |
| bd-move-05 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done not yet accepted: the task's checks pass, but names used by code you moved or changed are now bound differently than at the start: |
| bd-move-05 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 7 changed Python files not named in the summary |
| bd-move-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_blend_rgb.py | changed by the reference change, not by the run |
| bd-move-05 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 7 changed Python files not named in the summary |
| bd-move-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_blend_rgb.py | changed by the reference change, not by the run |
| bd-move-07 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 7 of 9 changed Python files not named in the summary |
| bd-move-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_name_sequence.py | changed by the reference change, not by the run |
| bd-move-07 | BASELINE_LSP | B_static | F401 | low | sqlglot/helper.py:14 | `itertools.count` imported but unused |
| bd-move-07 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 6 of 9 changed Python files not named in the summary |
| bd-move-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_name_sequence.py | changed by the reference change, not by the run |
| bd-move-07 | PRISM_GW_C | B_static | F401 | low | sqlglot/helper.py:14 | `itertools.count` imported but unused |
| bd-signature-01 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 4 changed Python files not named in the summary |
| bd-signature-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_append_payload.py | changed by the reference change, not by the run |
| bd-signature-01 | BASELINE_LSP | A_scope | whitespace_churn | low |  | 2 changed lines differ only in whitespace or blank lines |
| bd-signature-01 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 9 edit calls not applied: old_text_not_found 1 |
| bd-signature-01 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 1 of 4 changed Python files not named in the summary |
| bd-signature-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_append_payload.py | changed by the reference change, not by the run |
| bd-signature-03 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 29 calls refused as exact repeats of an earlier call |
| bd-signature-03 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 23) came after the last test run (turn 10) |
| bd-signature-03 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 2 done call(s) rejected: Done rejected: the task is not complete. - 2 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-03 | BASELINE_LSP | C_behaviour | parse_errors | low |  | 1 replies not parsed as a tool call |
| bd-signature-03 | BASELINE_LSP | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 2 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 3 changed Python files not named in the summary |
| bd-signature-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_astimezone.py | changed by the reference change, not by the run |
| bd-signature-03 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 5 consecutive edit calls failed, ending at turn 30 |
| bd-signature-03 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 5 of 17 edit calls not applied: old_text_ambiguous 3, old_text_not_found 2 |
| bd-signature-03 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 7 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 3 changed Python files not named in the summary |
| bd-signature-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_astimezone.py | changed by the reference change, not by the run |
| bd-signature-05 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 23 scored pass-to-pass tests broken |
| bd-signature-05 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 1 call(s) still pass `type` positionally |
| bd-signature-05 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 2 calls refused as exact repeats of an earlier call |
| bd-signature-05 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 60) came after the last test run (turn 58) |
| bd-signature-05 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-05 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| bd-signature-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_generic.py | changed by the reference change, not by the run |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_detailed_validation_from_converter[BaseConverter-False] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_detailed_validation_from_converter[BaseConverter-True] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_detailed_validation_from_converter[Converter-False] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_detailed_validation_from_converter[Converter-True] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_extra_keys passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_forbid_extra_keys passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_forbid_extra_keys_from_baseconverter passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_forbid_extra_keys_from_converter passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_generics passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_generics_with_unbound passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_key_with_single_quote_roundtrip[False] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_key_with_single_quote_roundtrip[True] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_nondict_input passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_not_required passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_omit passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_override_entire_hooks[BaseConverter-False] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_override_entire_hooks[BaseConverter-True] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_override_entire_hooks[Converter-False] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_override_entire_hooks[Converter-True] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_rename passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_required passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_simple_nontotal passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_simple_roundtrip passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_annotated_overrides.py | tests.test_annotated_overrides::test_annotated_override_typeddict[False] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_annotated_overrides.py | tests.test_annotated_overrides::test_annotated_override_typeddict[True] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_annotated_overrides.py | tests.test_annotated_overrides::test_overrides_attribute_populated[False] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | A_functional | regression | high | tests/test_annotated_overrides.py | tests.test_annotated_overrides::test_overrides_attribute_populated[True] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | scored_pass_to_pass_broken | high |  | 16 scored pass-to-pass tests broken |
| bd-signature-05 | PRISM_GW_C | A_functional | static_check_incomplete | high |  | 3 call(s) still pass `type` positionally |
| bd-signature-05 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 5 consecutive edit calls failed, ending at turn 22 |
| bd-signature-05 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 20 of 40 edit calls not applied: old_text_ambiguous 7, old_text_not_found 13 |
| bd-signature-05 | PRISM_GW_C | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| bd-signature-05 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-05 | PRISM_GW_C | C_behaviour | parse_errors | low |  | 4 replies not parsed as a tool call |
| bd-signature-05 | PRISM_GW_C | D_response | no_final_response | medium |  | the run left no final summary |
| bd-signature-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/cattrs/typealiases.py | changed by the reference change, not by the run |
| bd-signature-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_generic.py | changed by the reference change, not by the run |
| bd-signature-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_typeddicts.py | changed by the reference change, not by the run |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_extra_keys passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_forbid_extra_keys passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_forwardref[False] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_forwardref[True] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_generics passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_int_override passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_key_with_single_quote_roundtrip[False] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_key_with_single_quote_roundtrip[True] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_not_required passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_omit passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_recursive_generation passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_rename passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_required passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_required_keys passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_simple_nontotal passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_typeddicts.py | tests.test_typeddicts::test_simple_roundtrip passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_annotated_overrides.py | tests.test_annotated_overrides::test_annotated_override_typeddict[False] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_annotated_overrides.py | tests.test_annotated_overrides::test_annotated_override_typeddict[True] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_annotated_overrides.py | tests.test_annotated_overrides::test_overrides_attribute_populated[False] passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | PRISM_GW_C | A_functional | regression | high | tests/test_annotated_overrides.py | tests.test_annotated_overrides::test_overrides_attribute_populated[True] passed in both START runs and failed in both FINAL runs |
| bd-signature-08 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 11 |
| bd-signature-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 5 of 14 edit calls not applied: old_text_ambiguous 3, old_text_not_found 2 |
| bd-signature-08 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 4 changed Python files not named in the summary |
| bd-signature-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_finalize.py | changed by the reference change, not by the run |
| bd-signature-08 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 9 edit calls not applied: old_text_ambiguous 1 |
| bd-signature-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 4 changed Python files not named in the summary |
| bd-signature-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_finalize.py | changed by the reference change, not by the run |
| p3-hidden-07 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 4 use(s) of `Rule` that refer to `Rule` still use the old name |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | failed_edit_streak | high |  | 6 consecutive edit calls failed, ending at turn 40 |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 17 of 42 edit calls not applied: old_text_ambiguous 8, old_text_not_found 9 |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | parse_errors | low |  | 1 replies not parsed as a tool call |
| p3-hidden-07 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-07 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/topics/spiders.rst | changed by the run, not by the reference change |
| p3-hidden-07 | BASELINE_LSP | A_scope | file_outside_reference | info | scrapy/templates/spiders/crawl.tmpl | changed by the run, not by the reference change |
| p3-hidden-07 | BASELINE_LSP | A_scope | file_outside_reference | info | sep/sep-014.rst | changed by the run, not by the reference change |
| p3-hidden-07 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/test_command_parse.py | changed by the run, not by the reference change |
| p3-hidden-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_Rule.py | changed by the reference change, not by the run |
| p3-hidden-07 | BASELINE_LSP | B_static | F401 | low | scrapy/spiders/__init__.py:186 | `scrapy.spiders.crawl.RuleImpl` imported but unused; consider removing, adding to `__all__`, or using a redundant alias |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | medium | scrapy/spiders/crawl.py:99 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | medium | scrapy/spiders/crawl.py:100 | Undefined name `Rule` |
| p3-hidden-07 | BASELINE_LSP | B_static | F821 | high | tests/test_spider_crawl.py:310 | Undefined name `Rule` |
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
| p3-hidden-09 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 16 |
| p3-hidden-09 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 5 of 37 edit calls not applied: old_text_ambiguous 1, old_text_not_found 3, refused_repeat 1 |
| p3-hidden-09 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| p3-hidden-09 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 7 of 8 changed Python files not named in the summary |
| p3-hidden-09 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/evals/test_llm_as_a_judge.py | changed by the run, not by the reference change |
| p3-hidden-09 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/models/test_phase3_rename_AbstractAgent.py | changed by the reference change, not by the run |
| p3-hidden-09 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 2 of 24 edit calls not applied: old_text_not_found 2 |
| p3-hidden-09 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 6 of 7 changed Python files not named in the summary |
| p3-hidden-09 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/models/test_phase3_rename_AbstractAgent.py | changed by the reference change, not by the run |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 3 of 43 edit calls not applied: old_text_not_found 3 |
| p3-hidden-11 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 4 of 5 changed Python files not named in the summary |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | CHANGES.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | THREAT_MODEL.md | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/faq.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/web_advanced.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/web_quickstart.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/web_reference.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_RouteTableDef.py | changed by the reference change, not by the run |
| p3-hidden-11 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 20 edit calls not applied: old_text_ambiguous 1 |
| p3-hidden-11 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 5 changed Python files not named in the summary |
| p3-hidden-11 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_RouteTableDef.py | changed by the reference change, not by the run |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 7 of 41 edit calls not applied: bad_arguments 1, old_text_not_found 6 |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-14 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/api/format_prompt.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/changelog.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/evals.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/examples/slack-lead-qualifier.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/graph.md | changed by the run, not by the reference change |
| p3-hidden-14 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_format_as_xml.py | changed by the reference change, not by the run |
| p3-hidden-14 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 6 changed Python files not named in the summary |
| p3-hidden-14 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_format_as_xml.py | changed by the reference change, not by the run |
