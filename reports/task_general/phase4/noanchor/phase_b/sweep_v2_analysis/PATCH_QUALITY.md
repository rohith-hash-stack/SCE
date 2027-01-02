# No-anchor v2 sweep: patch quality of the 432 runs (read-only audit, 0 GPU)

Input: `phase_b/sweep_v2_final/` at `01debb68`. Arm A = BASE_IDE, arm B = PRISM_GW_U. "Resolved" = outcome `resolved`
(54 BASE, 77 PRISM). "Both solved" = the 47 (task, seed) pairs resolved by both arms (the like-for-like comparison:
PRISM's 30 extra wins are on harder tasks).

## What was available

| Artifact | Stored? | Used for |
|---|---|---|
| Final diff vs the start commit (`final_state/<run>.final.patch`) | yes, all 432 (every start patch is empty, so the diff is exactly the agent's change) | diff size, files, shims, lint |
| Score JSON: per-test results, `file_f1`, `function_f1`, `agent_files`, `derived_check` / `target_absent` | yes, all 432 | checks 2, 4, 5 |
| In-run review (`new_syntax_errors`, `new_undefined_names`) | 368 of 432 (the other 64 carry only `source_files`) | cross-check of check 3 |
| Gold patches | **no** (only `gold_files`, `gold_functions` and the hidden patch) | — |
| Test output logs | **no** (only per-test pass / fail / missing) | — |
| Repository start trees | **not in this container**; each touched file was fetched at its start commit from raw.githubusercontent.com and the saved diff applied (131 / 131 applied cleanly) | check 3 |
| Linters | ruff 0.16.9 and pyflakes 3.2.0 run; **mypy installed but not run** (each repo's dependencies are absent, so its output would be mostly missing-import noise). No type-check results. | check 3 |

## 1. Diff size and extra files

| Group | Runs | Lines added + removed (median / mean) | Files touched (median) | Gold files (median) | No extra non-test file / ≥ 1 |
|---|---|---|---|---|---|
| BASE, resolved | 54 | 41 / 45.4 | 5 | 3.5 | 20 / 34 |
| PRISM, resolved | 77 | 46 / 50.3 | 5 | 4 | 23 / 54 |
| BASE, both solved | 47 | 42 / 46.3 | 5 (mean 5.66) | 4 | 16 / 31 |
| PRISM, both solved | 47 | 42 / 45.4 | 5 (mean 5.30) | 4 | 15 / 32 |

- Counting test files too, only 3 resolved runs per arm touched nothing outside `gold_files` (agents often edit tests).
- No passing patch leaves a `tests/test_scratch_*.py` file; no `agent_files` list contains one. Two non-passing runs
  did (`v2-delete-11` BASE 912 and PRISM 913, both turn cap).
- Shim search (`old = new`, `import new as old`, `old = mod.old`): 0 in either arm. Pattern match only, not exhaustive.
- Noisiest passing patches: BASE `v2-move-07` 911 / 912 (about 83 lines, 9 files, 4 extra modules incl. a new
  `utils/warnings.py`), BASE `v2-signature-06` 913 (4 extra docs pages); PRISM `v2-move-07` 913 (same pattern),
  PRISM `p3-hidden-14` 912 (10 files, 4 extra docs pages), PRISM `bd-move-04-na` 911 (170 lines incl. a `.pyi` stub).

## 2. `file_f1` (stored; scratch tests are never included)

| | All 216 | Resolved | Both solved (47) | Unresolved |
|---|---|---|---|---|
| BASE (mean / median) | 0.441 / 0.50 | 0.696 / 0.667 | 0.692 / 0.667 | 0.356 / 0.333 |
| PRISM (mean / median) | 0.477 / 0.60 | 0.690 / 0.667 | 0.711 / 0.727 | 0.360 / 0.40 |

## 3. New lint issues in passing patches (ruff + pyflakes on touched `.py` files, start vs final)

"Real" = a dead import in an ordinary module (F401 outside `__init__.py`), an undefined name in `__all__` (F822), a
redefinition of an unused name (F811) or a syntax error. F401 in `__init__.py` (re-exports) and style rules (I001,
RUF022, UP045, UP035, RUF100, RUF068) are reported separately.

| | BASE resolved (54) | PRISM resolved (77) | BASE both solved (47) | PRISM both solved (47) |
|---|---|---|---|---|
| ≥ 1 new finding of any kind | 34 | 56 | 31 | 35 |
| **≥ 1 real new issue** | **25 (46 %)** | **40 (52 %)** | **24 (51 %)** | **27 (57 %)** |
| … dead import in a module (runs / findings) | 25 / 97 | 40 / 151 | 24 / 84 | 27 / 101 |
| … undefined name in `__all__` (F822) | 1 | 4 | 1 | 3 |
| … redefinition of an unused name | 0 | 1 | 0 | 1 |
| … syntax error | 0 | 0 | 0 | 0 |
| style-only findings (runs) | 22 | 32 | 19 | 20 |

- On the 47 both-solved pairs: both arms introduced a real issue in 21 pairs, only BASE in 3, only PRISM in 6.
- The in-run review agrees: 0 new syntax errors; new undefined names in 1 BASE and 4 PRISM passing runs.
- Nearly all dead imports are left behind by a move: e.g. `typing.NamedTuple` in `cattrs/cols.py`
  (`bd-move-02-na` BASE 911); `typing.NoReturn` and an exception import in `cattrs/fns.py` (`bd-move-01-na` PRISM 912).
- F822 cases: the moved function's name left in the old module's `__all__`: `is_async` in `instructor/utils/core.py`
  (`v2-move-04` BASE 913), `is_namedtuple` in `cattrs/cols.py` (`bd-move-02-na` PRISM 911), `adapted_fields` in
  `cattrs/_compat.py` (`v2-move-01` PRISM 912).
- **F822 caveat:** ruff was run with its defaults (`--isolated`, no preview). Outside preview, ruff does not apply F822
  to `__init__.py` files, so stale `__all__` entries in package `__init__` files are **not** counted here; every F822
  above is in an ordinary module. The count is therefore a lower bound.

## 4. Runs that called `done` but were wrong or incomplete (BASE 44, PRISM 59)

| | BASE | PRISM |
|---|---|---|
| All hidden tests pass, structural check fails | 11 | 9 |
| Structural check passes, hidden tests fail | 0 | 1 |
| Both fail | 33 | 49 |
| Hidden-test pass fraction (median / mean) | 0.981 / 0.717 | 0.925 / 0.683 |
| `file_f1` (median / mean) | 0.367 / 0.386 | 0.40 / 0.386 |
| Right function: all tests / ≥ 80 % / < 80 % | 10 / 6 / 5 | 7 / 12 / 10 |
| Wrong function: all tests / ≥ 80 % / < 80 % | 1 / 13 / 9 | 2 / 14 / 14 |

"Structural check" = `derived_check.ok` (move, rename, signature) or `target_absent` (delete). "Right function" uses
the §16.26 definition-change rule and includes runs with no recorded definition change.

## 5. Runs that hit the turn cap or the token budget

| | Runs | All hidden tests pass | … and structural check passes |
|---|---|---|---|
| BASE, turn cap | 116 | 32 | 11 |
| PRISM, turn cap | 73 | 18 | 10 |
| BASE, token budget | 2 | 2 | 0 |
| PRISM, token budget | 7 | 2 | 1 |

13 of PRISM's 18 are inside the 37 runs with every tracked place done. The other 5 are delete tasks where the gateway
tracked no place at all (`bd-delete-01` 912, `bd-delete-03` 912 / 913, `bd-delete-04` 912, `v2-delete-20` 911).
