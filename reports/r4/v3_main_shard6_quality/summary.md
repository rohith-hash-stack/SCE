# Quality evaluation: v3_main_shard6

Runs planned: 30. Seconds: 2955.2. Inputs unchanged: True (246 files).

## Findings per arm (runs evaluated, runs with findings, high/medium/low/info)

| Check | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| A1_scored | 15 / 3 / 3/0/0/0 | 15 / 2 / 2/0/0/0 |
| A2_regression | 15 / 5 / 81/0/0/0 | 15 / 3 / 340/0/0/0 |
| A3_scope | 15 / 15 / 0/0/1/45 | 15 / 15 / 0/0/0/26 |
| B_static | 15 / 5 / 10/2/14/0 | 15 / 4 / 0/0/5/0 |
| B_complexity | 15 / 1 / 0/4/3/0 | 15 / 1 / 0/1/3/0 |
| B_security | 15 / 0 / 0/0/0/0 | 15 / 0 / 0/0/0/0 |
| C_behaviour | 15 / 11 / 2/16/15/0 | 15 / 8 / 0/8/11/0 |
| D_response | 15 / 14 / 1/6/0/9 | 15 / 11 / 4/1/0/10 |

## Repository test health, per arm (a descriptive quality finding, not an outcome)

`score.resolved` checks the task's own tests on the scorer's tree (scored test files restored, hidden patch applied); this is the repository's own test files as the agent left them (A2).

| Arm | Runs evaluated | With test files not loading | Regressions (runs) | Resolved runs with breakage |
|---|---|---|---|---|
| BASELINE_LSP | 15 of 15 | 2 (7 files) | 74 (4) | 2 of 12: bd-move-05__BASELINE_LSP__803, bd-signature-08__BASELINE_LSP__803 |
| PRISM_GW_C | 15 of 15 | 0 (0 files) | 340 (3) | 1 of 13: p3-hidden-07__PRISM_GW_C__803 |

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
| bd-delete-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| bd-delete-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/fastmcp/utilities/http.py | changed by the reference change, not by the run |
| bd-delete-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/fastmcp/server/server.py | changed by the reference change, not by the run |
| bd-delete-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/fastmcp/utilities/http.py | changed by the reference change, not by the run |
| bd-delete-05 | BASELINE_LSP | A_functional | scored_pass_to_pass_broken | high |  | 35 scored pass-to-pass tests broken |
| bd-delete-05 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 4 consecutive edit calls failed, ending at turn 45 |
| bd-delete-05 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 9 of 21 edit calls not applied: old_text_not_found 9 |
| bd-delete-05 | BASELINE_LSP | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| bd-delete-05 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-05 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| bd-delete-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_specifiers.py | changed by the reference change, not by the run |
| bd-delete-05 | BASELINE_LSP | A_scope | whitespace_churn | low |  | 6 changed lines differ only in whitespace or blank lines |
| bd-delete-05 | BASELINE_LSP | B_static | complexity_increase | medium | src/packaging/_ranges.py:464 | filter_by_ranges: complexity 44 -> 56 (rank F -> F) |
| bd-delete-05 | BASELINE_LSP | B_static | complexity_increase | low | src/packaging/specifiers.py:386 | Specifier._get_spec_version: complexity 4 -> 5 (rank A -> A) |
| bd-delete-05 | BASELINE_LSP | B_static | complexity_increase | low | src/packaging/specifiers.py:621 | Specifier.contains: complexity 9 -> 10 (rank B -> B) |
| bd-delete-05 | BASELINE_LSP | B_static | complexity_increase | medium | src/packaging/specifiers.py:1115 | SpecifierSet._check_arbitrary_unsatisfiable: complexity 14 -> 16 (rank C -> C) |
| bd-delete-05 | BASELINE_LSP | B_static | complexity_increase | medium | src/packaging/specifiers.py:1181 | SpecifierSet.contains: complexity 20 -> 22 (rank C -> D) |
| bd-delete-05 | BASELINE_LSP | B_static | complexity_increase | low | src/packaging/specifiers.py:751 | _apply_prereleases_filter: complexity 7 -> 10 (rank B -> B) |
| bd-delete-05 | BASELINE_LSP | B_static | complexity_increase | medium | src/packaging/specifiers.py:1356 | _pep440_filter_prereleases: complexity 9 -> 12 (rank B -> C) |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestIsUnsatisfiable::test_satisfiable_prereleases_false[===foobar] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_arbitrary_equality[LOLWAT-===lolwat-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_arbitrary_equality[LoLWaT-===lOlwAt-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_arbitrary_equality[foobar-===foobar-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_arbitrary_equality[lolwat-===LOLWAT-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_arbitrary_equality[lolwat-===LoLWaT-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifier_filter[===foobar-False-False-input39-expected39] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifier_filter[===foobar-False-None-input37-expected37] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifier_filter[===foobar-None-False-input35-expected35] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifier_filter[===foobar-None-None-input18-expected18] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifier_filter[===foobar-None-None-input22-expected22] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_contains_arbitrary_equality_contains[foobar-===foobar-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[False-versions1-expected1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[False-versions4-expected4] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[False-versions7-expected7] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[None-versions0-expected0] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[None-versions3-expected3] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[None-versions6-expected6] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_ordering_with_arbitrary[versions0-expected0] passed in both START runs and failed in both FINAL run |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_ordering_with_arbitrary[versions1-expected1] passed in both START runs and failed in both FINAL run |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_ordering_with_arbitrary[versions2-expected2] passed in both START runs and failed in both FINAL run |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[-False-None-input41-expected41] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[-False-None-input44-expected44] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[-None-False-input40-expected40] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[-None-False-input43-expected43] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[-None-None-input39-expected39] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[-None-None-input42-expected42] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[===foobar,===foobar-None-None-input68-expected68] passed in both START runs and failed in both FIN |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[===foobar-False-False-input67-expected67] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[===foobar-False-None-input65-expected65] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[===foobar-None-False-input63-expected63] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[===foobar-None-None-input45-expected45] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[===foobar-None-None-input53-expected53] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers::test_filter_arbitrary_pep440_unparsable_buffer_flush passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | BASELINE_LSP | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers::test_filter_arbitrary_unparsable_uses_key passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | scored_pass_to_pass_broken | high |  | 310 scored pass-to-pass tests broken |
| bd-delete-05 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 4 of 16 edit calls not applied: old_text_not_found 3, refused_repeat 1 |
| bd-delete-05 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 8 calls refused as exact repeats of an earlier call |
| bd-delete-05 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done rejected: the task is not complete. - 310 tests that passed at the start now fail: tests/test_specifiers.py::tests.test_specifiers |
| bd-delete-05 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | src/packaging/_ranges.py | changed by the reference change, not by the run |
| bd-delete-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_specifiers.py | changed by the reference change, not by the run |
| bd-delete-05 | PRISM_GW_C | B_static | complexity_increase | low | src/packaging/specifiers.py:1105 | SpecifierSet._check_arbitrary_unsatisfiable: complexity 14 -> 15 (rank C -> C) |
| bd-delete-05 | PRISM_GW_C | B_static | complexity_increase | low | src/packaging/specifiers.py:1168 | SpecifierSet.contains: complexity 20 -> 21 (rank C -> D) |
| bd-delete-05 | PRISM_GW_C | B_static | complexity_increase | low | src/packaging/specifiers.py:745 | _apply_prereleases_filter: complexity 7 -> 10 (rank B -> B) |
| bd-delete-05 | PRISM_GW_C | B_static | complexity_increase | medium | src/packaging/specifiers.py:1340 | _pep440_filter_prereleases: complexity 9 -> 11 (rank B -> C) |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestIsUnsatisfiable::test_satisfiable_prereleases_false[===foobar] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifier_filter[===foobar-False-False-input39-expected39] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifier_filter[===foobar-False-None-input37-expected37] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifier_filter[===foobar-None-False-input35-expected35] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[0!2-==2.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1-<2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1-<=2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1->2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1->=2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1-~=1.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0+local->1.0.dev1-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0-!=2!1.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0-<2!0.1-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0-<=2!0.1-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0-==2!1.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0-==2!1.0-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0-==2!1.0.0.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0-~=2!1.0-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0.1-~=1.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0.dev1+local->1.0.dev1-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0.dev2+local->1.0.dev1-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0.post1+local->1.0.post1-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0.post1.dev1+local->1.0.post1.dev1-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0.post1.dev2+local->1.0.post1.dev1-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0.post2+local->1.0.post1-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0a1+local->1.0a1-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0a1.dev1+local->1.0a1.dev1-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0a1.dev2+local->1.0a1.dev1-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0a2+local->1.0a1-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0b1+local->1.0b1-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0b2+local->1.0b1-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0rc1+local->1.0rc1-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.0rc2+local->1.0rc1-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.1-~=1.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.1-~=1.0a1-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.1.0-~=1.0.0-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.1.post1-~=1.0.0-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[1.9999999-~=1.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2!1.0-!=1.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2!1.0-!=2!1.0-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2!1.0-==1.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2!1.0-==1.0-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2!1.0-==1.0.0.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2!1.0-==2!1.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2!1.0-==2!1.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2!1.0->2.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2!1.0->=2.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2!1.0-~=1.0-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2!1.0-~=2!1.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2!1.0.0-==2!1.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2!1.0.0-==2!1.0.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2!1.0.0-==2!1.0.0.0.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2-!=2.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2-!=2.0.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2-!=2.0.0.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2-==0!2.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2-==2.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2-==2.0.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2-==2.0.0.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0+deadbeef-!=2+deadbeef-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0+deadbeef-!=2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0+deadbeef-!=2.0+deadbeef-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0+deadbeef-!=2.0-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0+deadbeef-!=2.0.0+deadbeef-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0+deadbeef-!=2.0.0-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0+deadbeef-==2+deadbeef-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0+deadbeef-==2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0+deadbeef-==2.0+deadbeef-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0+deadbeef-==2.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0+deadbeef-==2.0.0+deadbeef-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0+deadbeef-==2.0.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0+deadbeef.0-!=2.0.0+deadbeef.00-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0+deadbeef.0-==2.0.0+deadbeef.00-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0+local.version->2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0-!=2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0-!=2.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0-!=2.0+deadbeef-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0-!=2.0-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0-!=2.0.0-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0-!=3.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0-<2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0-<2.1-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0-<=2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0-<=2.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0-<=2.0.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0-==2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0-==2.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0-==2.0+deadbeef-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0-==2.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0-==2.0.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0-==3.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0->2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0->=2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0->=2.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0->=2.0.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0-~=1.0-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.0-!=2.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.0-==2.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.0.0-!=2.0.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.0.0-==2.0.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.1-!=2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.1-!=2.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.1-!=2.0.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.1->2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.5->2.0dev-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.dev0-<2.1-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.dev1-<2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.dev1-<=2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.dev1->2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.dev1->=2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.post1-<=2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.post1->2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.post1->=2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.post1.dev1-<=2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.post1.dev1->2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0.post1.dev1->=2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0a1-<2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0a1-<=2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0a1->2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0a1->=2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0a1.dev1-<=2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0a1.dev1->=2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0a1.post1-<2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0a1.post1->2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0b1-<2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0b1-<=2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0b1->2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0b1->=2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0b1.dev1->2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0b1.post1-<=2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0b1.post1->=2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0b2.dev1-<2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0c1-<2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0c1-<=2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0c1->2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0c1->=2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0c1.post1.dev1-<2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0c1.post1.dev1-<=2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0c1.post1.dev1->2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0c1.post1.dev1->=2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0rc1-<2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0rc1-<=2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0rc1->2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.0rc1->=2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.1+local.version-==2.1.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.1+local.version->2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.1-!=2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.1-!=2.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.1-!=2.0.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.1-==2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.1-==2.0-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.1-==2.0.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.1-==2.0.0-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.1->2.0-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.1.0.0-!=2.0.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.1.0.0-==2.0.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.1.post1->2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.dev1-!=2.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.dev1-==2.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.post1-<2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2.post1.dev1-<2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2022.01.01-~=2022.01.01-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2a1-!=2.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2a1-==2.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2a1.post1-!=2.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2a1.post1-==2.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2b1-!=2.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2b1-==2.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2b1.dev1-!=2.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2b1.dev1-==2.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2c1-!=2.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2c1-==2.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2c1.post1.dev1-!=2.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2c1.post1.dev1-!=2.0.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2c1.post1.dev1-==2.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2c1.post1.dev1-==2.0.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2rc1-!=2.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2rc1-!=2.0.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2rc1-==2.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[2rc1-==2.0.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[3-!=2.0.0.*-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[3-<2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[3-<=2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[3-==2.0.0.*-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[3->2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[3->=2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[3.0.0a7-<3.0.0a8-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[3.0.0a7-<=3.0.0a8-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[3.0.0a8->3.0.0a7-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[3.0.0a8->=3.0.0a7-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[4.1.0a2.dev1234+local->4.1.0a2.dev1234-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifier::test_specifiers[4.1.0a2.dev1235+local->4.1.0a2.dev1234-True] passed in both START runs and failed in both FINAL runs |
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
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[False-versions1-expected1] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[False-versions4-expected4] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_empty_specifier_arbitrary_string[False-versions7-expected7] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[-False-None-input41-expected41] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[-False-None-input44-expected44] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[-None-False-input40-expected40] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[-None-False-input43-expected43] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[===foobar-False-False-input67-expected67] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[===foobar-False-None-input65-expected65] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers.TestSpecifierSet::test_specifier_filter[===foobar-None-False-input63-expected63] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers::test_boundary_closure_short_release[!=1.2.3-2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers::test_boundary_closure_short_release[<=1.2.3-2-False] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers::test_boundary_closure_short_release[>1.2.3-2-True] passed in both START runs and failed in both FINAL runs |
| bd-delete-05 | PRISM_GW_C | A_functional | regression | high | tests/test_specifiers.py | tests.test_specifiers::test_specifier_filter_with_version_iterable_warms_then_reuses_cache passed in both START runs and failed in both FINAL runs |
| bd-delete-08 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 9 calls refused as exact repeats of an earlier call |
| bd-delete-08 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 2 done call(s) rejected: Done rejected: the task is not complete. - 2 tests that passed at the start now fail: tests/test_serving.py::tests.test_serving::test_e |
| bd-delete-08 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-delete-08 | BASELINE_LSP | D_response | limitation_not_stated | medium |  | the run is resolved, but its done call was rejected; the summary states no limitation |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/datastructures/cache_control.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/debug/tbtools.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/middleware/shared_data.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/routing/matcher.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | src/werkzeug/serving.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/sansio/test_request.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_datastructures.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_debug.py | changed by the reference change, not by the run |
| bd-delete-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_security.py | changed by the reference change, not by the run |
| bd-delete-08 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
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
| bd-move-01 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 2 of 5 changed Python files not named in the summary |
| bd-move-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_raise_error.py | changed by the reference change, not by the run |
| bd-move-01 | PRISM_GW_C | B_static | F401 | low | src/cattrs/fns.py:3 | `typing.NoReturn` imported but unused |
| bd-move-01 | PRISM_GW_C | B_static | F401 | low | src/cattrs/fns.py:6 | `.errors.StructureHandlerNotFoundError` imported but unused |
| bd-move-03 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 8 edit calls not applied: old_text_not_found 1 |
| bd-move-03 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 1 of 4 changed Python files not named in the summary |
| bd-move-03 | BASELINE_LSP | A_scope | file_outside_reference | info | src/pendulum/_pendulum.pyi | changed by the run, not by the reference change |
| bd-move-03 | BASELINE_LSP | A_scope | file_outside_reference | info | src/pendulum/parsing/iso8601.py | changed by the run, not by the reference change |
| bd-move-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_week_day.py | changed by the reference change, not by the run |
| bd-move-03 | BASELINE_LSP | B_static | F401 | low | src/pendulum/_helpers.py:10 | `pendulum.constants.DAY_OF_WEEK_TABLE` imported but unused |
| bd-move-03 | BASELINE_LSP | B_static | F401 | low | src/pendulum/helpers.py:53 | `pendulum.helpers_week_day.week_day` imported but unused |
| bd-move-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_week_day.py | changed by the reference change, not by the run |
| bd-move-03 | PRISM_GW_C | B_static | F401 | low | src/pendulum/_helpers.py:10 | `pendulum.constants.DAY_OF_WEEK_TABLE` imported but unused |
| bd-move-05 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 10 edit calls not applied: old_text_not_found 1 |
| bd-move-05 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done not yet accepted: the task's checks pass, but names used by code you moved or changed are now bound differently than at the start: |
| bd-move-05 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 5 of 7 changed Python files not named in the summary |
| bd-move-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_blend_rgb.py | changed by the reference change, not by the run |
| bd-move-05 | BASELINE_LSP | A_functional | regression | high | tests/test_bar.py | test_bar::test_pulse passed in both START runs and failed in both FINAL runs |
| bd-move-05 | BASELINE_LSP | A_functional | regression | high | tests/test_card.py | test_card::test_card_render passed in both START runs and failed in both FINAL runs |
| bd-move-05 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 2 of 14 edit calls not applied: gateway_block 2 |
| bd-move-05 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 1 done call(s) rejected: Done not yet accepted: the task's checks pass, but names used by code you moved or changed are now bound differently than at the start: |
| bd-move-05 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 5 of 7 changed Python files not named in the summary |
| bd-move-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_blend_rgb.py | changed by the reference change, not by the run |
| bd-move-05 | PRISM_GW_C | B_static | F401 | low | rich/color_blend_rgb.py:1 | `typing.Tuple` imported but unused |
| bd-move-07 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 6 of 9 changed Python files not named in the summary |
| bd-move-07 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_move_name_sequence.py | changed by the reference change, not by the run |
| bd-move-07 | BASELINE_LSP | B_static | F401 | low | sqlglot/helper.py:14 | `itertools.count` imported but unused |
| bd-move-07 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 6 of 9 changed Python files not named in the summary |
| bd-move-07 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_move_name_sequence.py | changed by the reference change, not by the run |
| bd-move-07 | PRISM_GW_C | B_static | F401 | low | sqlglot/helper.py:14 | `itertools.count` imported but unused |
| bd-signature-01 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-01 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_append_payload.py | changed by the reference change, not by the run |
| bd-signature-01 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 4 changed Python files not named in the summary |
| bd-signature-01 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_append_payload.py | changed by the reference change, not by the run |
| bd-signature-03 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 1 of 16 edit calls not applied: old_text_ambiguous 1 |
| bd-signature-03 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 3 of 3 changed Python files not named in the summary |
| bd-signature-03 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_astimezone.py | changed by the reference change, not by the run |
| bd-signature-03 | PRISM_GW_C | A_functional | scored_pass_to_pass_broken | high |  | 1 scored pass-to-pass tests broken |
| bd-signature-03 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 4 consecutive edit calls failed, ending at turn 43 |
| bd-signature-03 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 7 of 17 edit calls not applied: old_text_ambiguous 5, old_text_not_found 2 |
| bd-signature-03 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 12 calls refused as exact repeats of an earlier call |
| bd-signature-03 | PRISM_GW_C | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 60) came after the last test run (turn 55) |
| bd-signature-03 | PRISM_GW_C | C_behaviour | done_rejected | medium |  | 2 done call(s) rejected: Done rejected: the task is not complete. - 5 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | PRISM_GW_C | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| bd-signature-03 | PRISM_GW_C | D_response | test_claim_contradicted | high |  | the summary says tests pass; the last test run (turn 55) had 2 failing |
| bd-signature-03 | PRISM_GW_C | D_response | test_claim_contradicted_by_score | high |  | the summary says tests pass; scoring found 1 previously passing tests broken |
| bd-signature-03 | PRISM_GW_C | D_response | completion_claim_unresolved | high |  | the summary claims the change is complete; the final tree is not resolved |
| bd-signature-03 | PRISM_GW_C | D_response | completion_claim_after_rejection | medium |  | the summary claims completion, but its done call was rejected: Done rejected: the task is not complete. - 5 call(s) still pass `tz` positionally Continue. |
| bd-signature-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_factory.py | changed by the reference change, not by the run |
| bd-signature-03 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_astimezone.py | changed by the reference change, not by the run |
| bd-signature-03 | PRISM_GW_C | A_functional | regression | high | tests/test_arrow.py | tests.test_arrow.TestTestArrowFactory::test_fromtimestamp passed in both START runs and failed in both FINAL runs |
| bd-signature-05 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 4 of 29 edit calls not applied: old_text_ambiguous 3, other_error 1 |
| bd-signature-05 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 7 of 8 changed Python files not named in the summary |
| bd-signature-05 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_generic.py | changed by the reference change, not by the run |
| bd-signature-05 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 26 edit calls not applied: old_text_not_found 1 |
| bd-signature-05 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 6 of 8 changed Python files not named in the summary |
| bd-signature-05 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_is_generic.py | changed by the reference change, not by the run |
| bd-signature-08 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 2 of 11 edit calls not applied: old_text_ambiguous 1, old_text_not_found 1 |
| bd-signature-08 | BASELINE_LSP | D_response | changed_files_not_mentioned | info |  | 2 of 4 changed Python files not named in the summary |
| bd-signature-08 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_finalize.py | changed by the reference change, not by the run |
| bd-signature-08 | BASELINE_LSP | B_static | F401 | low | src/packaging/dependency_groups.py:6 | `.errors.errors` imported but unused |
| bd-signature-08 | BASELINE_LSP | B_static | F811 | low | src/packaging/dependency_groups.py:118 | Redefinition of unused `errors` from line 6 |
| bd-signature-08 | BASELINE_LSP | B_static | F811 | low | src/packaging/dependency_groups.py:144 | Redefinition of unused `errors` from line 6 |
| bd-signature-08 | BASELINE_LSP | B_static | F811 | low | src/packaging/dependency_groups.py:157 | Redefinition of unused `errors` from line 6 |
| bd-signature-08 | BASELINE_LSP | B_static | F811 | low | src/packaging/dependency_groups.py:164 | Redefinition of unused `errors` from line 6 |
| bd-signature-08 | BASELINE_LSP | B_static | F811 | low | src/packaging/dependency_groups.py:233 | Redefinition of unused `errors` from line 6 |
| bd-signature-08 | BASELINE_LSP | B_static | F811 | low | src/packaging/dependency_groups.py:333 | Redefinition of unused `errors` from line 6 |
| bd-signature-08 | BASELINE_LSP | A_functional | test_file_fails_to_run | high | tests/test_dependency_groups.py | 41 tests ran at START; none of them at FINAL (rc 2; recorded instead: ::tests.test_dependency_groups):  import name 'errors' from 'packaging.errors' (<worktree> |
| bd-signature-08 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 1 of 9 edit calls not applied: old_text_ambiguous 1 |
| bd-signature-08 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 3 of 4 changed Python files not named in the summary |
| bd-signature-08 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase2_signature_finalize.py | changed by the reference change, not by the run |
| p3-hidden-07 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 4 use(s) of `Rule` that refer to `Rule` still use the old name |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 30 |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 12 of 41 edit calls not applied: old_text_ambiguous 3, old_text_not_found 8, refused_repeat 1 |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | not_tested_after_last_edit | medium |  | the last applied edit (turn 57) came after the last test run (turn 52) |
| p3-hidden-07 | BASELINE_LSP | C_behaviour | done_rejected | medium |  | 2 done call(s) rejected: Done rejected: the task is not complete. - 4 use(s) of `Rule` that refer to `Rule` still use the old name Continue. |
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
| p3-hidden-07 | PRISM_GW_C | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 17 |
| p3-hidden-07 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 6 of 28 edit calls not applied: old_text_ambiguous 5, old_text_not_found 1 |
| p3-hidden-07 | PRISM_GW_C | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| p3-hidden-07 | PRISM_GW_C | D_response | test_claim_contradicted | high |  | the summary says tests pass; the last test run (turn 49) had 3 failing |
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
| p3-hidden-09 | BASELINE_LSP | C_behaviour | failed_edit_streak | high |  | 6 consecutive edit calls failed, ending at turn 48 |
| p3-hidden-09 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 8 of 39 edit calls not applied: old_text_ambiguous 2, old_text_not_found 5, refused_repeat 1 |
| p3-hidden-09 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| p3-hidden-09 | BASELINE_LSP | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| p3-hidden-09 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-09 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-09 | BASELINE_LSP | A_scope | file_outside_reference | info | pydantic_ai_slim/pydantic_ai/_agent_graph.py | changed by the run, not by the reference change |
| p3-hidden-09 | BASELINE_LSP | A_scope | file_outside_reference | info | pydantic_ai_slim/pydantic_ai/messages.py | changed by the run, not by the reference change |
| p3-hidden-09 | BASELINE_LSP | A_scope | file_outside_reference | info | tests/evals/test_llm_as_a_judge.py | changed by the run, not by the reference change |
| p3-hidden-09 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/models/test_phase3_rename_AbstractAgent.py | changed by the reference change, not by the run |
| p3-hidden-09 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 6 of 7 changed Python files not named in the summary |
| p3-hidden-09 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/models/test_phase3_rename_AbstractAgent.py | changed by the reference change, not by the run |
| p3-hidden-11 | BASELINE_LSP | A_functional | static_check_incomplete | high |  | 1 use(s) of `RouteTableDef` that refer to `RouteTableDef` still use the old name |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | failed_edit_streak | medium |  | 3 consecutive edit calls failed, ending at turn 50 |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 10 of 46 edit calls not applied: old_text_ambiguous 3, old_text_not_found 6, refused_repeat 1 |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 1 calls refused as exact repeats of an earlier call |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | no_tests_run | medium |  | the agent never ran the tests |
| p3-hidden-11 | BASELINE_LSP | C_behaviour | hit_limit | medium |  | the run ended at its turn_cap |
| p3-hidden-11 | BASELINE_LSP | D_response | no_final_response | medium |  | the run left no final summary |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | CHANGES.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | THREAT_MODEL.md | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/faq.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/web_advanced.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/web_quickstart.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | file_outside_reference | info | docs/web_reference.rst | changed by the run, not by the reference change |
| p3-hidden-11 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_RouteTableDef.py | changed by the reference change, not by the run |
| p3-hidden-11 | BASELINE_LSP | A_scope | reference_file_not_changed | info | tests/test_web_urldispatcher.py | changed by the reference change, not by the run |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_delete_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_get_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_put_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_route_def passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_route_def_with_extra_info passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_route_table_def passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_repr_static_def passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | BASELINE_LSP | A_functional | regression | high | tests/test_route_def.py | tests.test_route_def::test_route_deco passed in both START runs and failed in both FINAL runs |
| p3-hidden-11 | PRISM_GW_C | C_behaviour | failed_edits | low |  | 3 of 22 edit calls not applied: old_text_ambiguous 3 |
| p3-hidden-11 | PRISM_GW_C | D_response | changed_files_not_mentioned | info |  | 4 of 5 changed Python files not named in the summary |
| p3-hidden-11 | PRISM_GW_C | A_scope | reference_file_not_changed | info | tests/test_phase3_rename_RouteTableDef.py | changed by the reference change, not by the run |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | failed_edit_streak | high |  | 7 consecutive edit calls failed, ending at turn 57 |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | failed_edits | low |  | 17 of 47 edit calls not applied: old_text_not_found 14, refused_repeat 3 |
| p3-hidden-14 | BASELINE_LSP | C_behaviour | repeated_identical_calls | low |  | 3 calls refused as exact repeats of an earlier call |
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
