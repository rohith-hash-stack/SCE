# Confirmation study: quality and Delete audit

Read-only forensic audit of the 180 confirmation runs (`reports/r4/confirm_shard1..6`, report commit `e2c1afbe`, study pin `e211b65b`). No PRISM or harness code was changed. The scripts are scratch scripts that read the run logs (`*.jsonl`), score files (`*.score.json`) and final patches (`final_state/*.final.patch`). Each failed Delete patch was also applied at its task parent and checked with `py_compile`, pyflakes and `git grep`.

Arms: BASELINE_LSP (90 runs) and PRISM_GW_N (90 runs). Seeds 904–906.

## Summary

- **Delete gap:** BASELINE leads PRISM_GW_N on Delete by 15/21 to 13/21. The gap is two (task, seed) pairs: bd-delete-05/904 and bd-delete-08/904. In both, PRISM_GW_N found every caller and then wrote a replacement that did not keep the deleted function's behaviour. No failed Delete run in either arm missed a caller.
- **30-line cap:** the cap on the inline excerpt did not cause any failure. In every failed PRISM Delete run, the agent read the full function body with `prism_read_code` before deleting it. The checklist that carries the excerpt arrived late (turns 49–60) or not at all, because done was called late.
- **Test tampering:** neither arm weakened a test that counts. All but 6 of the test-file edits were to tests that the upstream commit also changed, and the scorer restores those files before scoring. The 6 edits that persist are all in BASELINE runs, and each one only updates a call to the new API; none removes an assert.
- **Edit friction:** PRISM_GW_N's edits fail much less often than BASELINE's: 1.2 failed edits per run against 3.8. "Not found" errors fall from 185 to 36.
- **Done precision:** PRISM_GW_N's first done is accepted more often (74/86 against 66/80), and no PRISM done was accepted on a run that then failed scoring. BASELINE had 2 such runs.
- **Efficiency on pairs both arms solved (72 pairs):** PRISM_GW_N uses fewer turns (25.2 against 32.3) and slightly fewer tokens (158K against 164K mean; 94K against 116K median). Delete is the exception: PRISM costs more there, at 30.6 turns and 248K tokens against 21.0 turns and 93K.
- **Output truncation:** truncation did not decide any BASELINE failure. 5 of its 8 cut outputs were in bd-delete-01 runs. That task failed in all 6 runs of both arms, including the PRISM runs, which had no cut outputs.

## Part 1: Delete runs (42)

The Delete tasks in tasks_v4 are 01, 03, 04, 05, 06, 08 and 10; there is no bd-delete-02, 07 or 09. That is 7 tasks × 3 seeds × 2 arms = 42 runs.

### 1.1 Solve table

| Task | Deleted function (length) | BASELINE_LSP | PRISM_GW_N |
|---|---|---|---|
| bd-delete-01 | pydantic `get_type_ref` (36 lines, 4 callers in 3 files) | 0/3 | 0/3 |
| bd-delete-03 | fastmcp | 3/3 | 3/3 |
| bd-delete-04 | pydantic | 3/3 | 3/3 |
| bd-delete-05 | packaging `_coerce_version` (7 lines, 7 call sites) | 1/3 (904) | 0/3 |
| bd-delete-06 | werkzeug `get_path_info` (12 lines) | 3/3 | 3/3 |
| bd-delete-08 | werkzeug `_get_args_for_reloading` (57 lines, 1 caller) | 2/3 (904, 906) | 1/3 (906) |
| bd-delete-10 | pydantic | 3/3 | 3/3 |
| **Total** | | **15/21** | **13/21** |

(Task, seed) pairs where BASELINE solved and PRISM_GW_N failed: **bd-delete-05/904** and **bd-delete-08/904**. There is no pair the other way round.

### 1.2 Classification of the 14 failed Delete runs

**Classes:**
- (a) missed a caller or import of the deleted name
- (b) found the callers but wrote wrong replacement logic
- (c) edited test files instead of fixing the source
- (d) hit the 60-turn cap, or edit-loop friction

**Rule:** each run gets one primary class, taken from the final patch: what is actually wrong in the code that was scored. Running out of turns is recorded as a flag, because nearly every failure also ends at the cap, and the cap is the result of the wrong code, not its cause. (c) is a flag when the run also edited tests; it becomes the primary class only if the test edits replaced a needed source fix.

| Run | Arm | End | Failing hidden tests | Primary | Flags | What is wrong in the final patch |
|---|---|---|---|---|---|---|
| bd-delete-01/904 | BASELINE | turn cap | 200 | b | d | `get_type_ref(x)` → `get_ref(x)` (an unrelated existing helper that reads a schema's `ref` key), never imported, so a NameError at import. Also edited `pydantic/__init__.py` while chasing the resulting RootModel ImportError. |
| bd-delete-01/905 | BASELINE | done accepted | 1 | b | — | Inlined a short form (`f"{module}.{qualname}:{id}"`) that drops the generic-args branch; `test_get_pydantic_core_schema_instance` fails. The done gate accepted it. |
| bd-delete-01/906 | BASELINE | turn cap | 200 | b | d | Same `get_ref` substitution as 904. |
| bd-delete-01/904 | PRISM | turn cap | 200 | b | d | `get_ref` substitution at 3 call sites, plus a short inline form in `_generics.py`. |
| bd-delete-01/905 | PRISM | turn cap | 200 | b | d | Same. |
| bd-delete-01/906 | PRISM | turn cap | 200 | b | d | Same. |
| bd-delete-05/905 | BASELINE | turn cap | 6,992 | d | b | Left a SyntaxError at `specifiers.py:769` (`try:` inside an expression) when the turns ran out. |
| bd-delete-05/906 | BASELINE | turn cap | 382 | b | d | Replaced calls with a bare `Version(x)`, dropping the `isinstance` check and the `InvalidVersion → None` handling. |
| bd-delete-05/904 | PRISM | turn cap | 17 | b | d | Inlined the try/except block at 6 sites (about 37 lines). The walrus site at line 765 became `Version(...)` with no try, so it raises instead of returning None. |
| bd-delete-05/905 | PRISM | turn cap | 359 | b | d | Same kind of inline with the wrong semantics. |
| bd-delete-05/906 | PRISM | turn cap | 26 | b | d | Same. |
| bd-delete-08/905 | BASELINE | turn cap | 27 | b | c, d | Caller: `args = sys.argv` (drops `sys.executable`). Also deleted `test_windows_get_args_for_reloading` (that test file is restored at scoring). |
| bd-delete-08/904 | PRISM | turn cap | 27 | b | c, d | Caller: `subprocess.call(sys.argv, …)`. Test edits: `rv = sys.argv`, and pasted the deleted function into the test file at turn 12 (removed again at turn 19). Restored at scoring. |
| bd-delete-08/905 | PRISM | stuck_done | 27 | b | c, d | Same caller edit. Test edits: `assert sys.argv == [...]`. Restored at scoring. |

**Totals:**

| Class | BASELINE | PRISM_GW_N |
|---|---|---|
| (a) primary | 0 | 0 |
| (b) primary | 5 | 8 |
| (c) primary | 0 | 0 |
| (c) flag | 1 | 2 |
| (d) primary | 1 | 0 |
| (d) flag | 4 | 8 |

**Why there is no (a):** in every failed run, pyflakes and `git grep` found no use of the deleted name left in non-test source. The leftover `_coerce_version` hits in bd-delete-05 are a different function with the same name in `src/packaging/_ranges.py:306`.

**The `get_ref` substitution (bd-delete-01):** 5 of the 6 failed runs, in both arms, replaced the deleted name with a look-alike name that already exists in the same module and has unrelated behaviour. In that sense they did "miss an import", but the deeper error is the choice of replacement, so they are classed (b).

### 1.3 Side-by-side: bd-delete-08 seed 904 (BASELINE solved, PRISM failed)

| | BASELINE_LSP (solved) | PRISM_GW_N (failed) |
|---|---|---|
| Turns, tokens | 23, 95K | 60 (cap), 690K |
| Read the body before editing | yes, in pieces with read_file (turns 1–2 onward) | yes, turn 3 (`prism_read_code`, lines 169–225, all 57 lines) |
| Caller replacement | Pasted the whole body into `restart_with_reloader`, including `args = [sys.executable, *sys.orig_argv[1:]]` | Turn 6, before the deletion: `subprocess.call(sys.argv, …)` |
| Deleted the def | turn 11 | turn 7 |
| Test feedback | passing | `tests/test_serving.py` times out (exit 124): the dev-server reloader re-runs `sys.argv` without the interpreter, so the server never starts. |
| What followed | done at turns 19 and 23 | 13 `run_tests` calls and about 30 reads of `tests/test_serving.py`, `tests/conftest.py` and `tests/live_apps/run.py`; 13 refused repeats. The first done came at turn 60. |
| F2 checklist | — | Only at turn 60, so no turns were left to act on it. |

PRISM_GW_N/905 shows the same pattern. Done at turn 27 got the checklist, which listed `_reloader.py:216/218` as changed places, and it fired again at turns 51, 56 and 59. The agent kept reading the test files, because the gate message ("test file tests/test_serving.py now fails to load or run") points at the test file, while the cause is in the source.

PRISM_GW_N/906 solved the task with a shorter replacement that kept the interpreter, `args = [sys.executable, *sys.argv]`.

So the difference between the arms on this pair is not about finding the call site. BASELINE copied the body verbatim; PRISM simplified it and dropped `sys.executable`. A timeout gives the model no signal about which line is wrong.

### 1.4 Side-by-side: bd-delete-05 seed 904 (BASELINE solved, PRISM failed)

| | BASELINE_LSP (solved) | PRISM_GW_N (failed) |
|---|---|---|
| Turns, tokens | 28, 106K | 60 (cap), 430K |
| Approach | A 2-line fix: deleted the def and added `_coerce_version,` to the existing `from ._ranges import (...)` list, reusing the same-named, equivalent helper in `_ranges.py`. The upstream commit also touches `_ranges.py` (it is in `gold_files`). | Inlined `isinstance` / `try Version()` / `except InvalidVersion` at each of the 7 sites, adding about 37 lines. |
| Where it went wrong | — | The walrus filter site (`if (parsed := _coerce_version(...)) is None`) cannot hold a try/except, so it became a bare `Version(...)` that raises on invalid input. 17 hidden tests fail. |
| First edit | — | turn 19 |
| F2 checklist | — | turn 60 |

No other run in either arm used the `_ranges` import. Inlining a 7-line function at 7 sites, one of them inside an expression, is error-prone for both arms: BASELINE 905 left a SyntaxError at that same site, and BASELINE 906 dropped the None handling.

### 1.5 Did the 30-line cap on F2's inline excerpt cut needed branches?

| Task | Deleted function | Lines | Cut by the 30-line cap | Needed branch inside the excerpt? |
|---|---|---|---|---|
| bd-delete-08 | `_get_args_for_reloading` | 57 | 27 lines (the script / `-m` module branches for Python < 3.10) | Yes. The branch the tests run on (Python ≥ 3.10, line 176: `return [sys.executable, *sys.orig_argv[1:]]`) is in the first 30 lines. |
| bd-delete-01 | `get_type_ref` | 36 | 6 lines (the generic `arg_refs` loop and `return type_ref`) | Partly. The `args_override` caller in `_generics.py` needs the `arg_refs` branch, and that branch is cut. |
| bd-delete-05 | `_coerce_version` | 7 | none | yes |
| bd-delete-06 | `get_path_info` | 12 | none | yes |

The cap was not the cause in practice:

1. **Every failed PRISM Delete run read the full body first.** It read the function with `prism_read_code` (or read_file) before deleting it: delete-08 at turn 3, delete-01 at turns 8–11, and delete-05 at turn 3, before the first edit (turns 13–19). The wrong replacement was written with the whole body visible.
2. **The excerpt arrives only with a done that was rejected for tests, and those dones came late.** Checklist turns in failed PRISM Delete runs:

   | Run | Checklist turns |
   |---|---|
   | delete-08/904 | 60 |
   | delete-08/905 | 27, 51, 56, 59 |
   | delete-05/904 | 60 |
   | delete-05/906 | 59 |
   | delete-01/904 | 49 |
   | delete-01/906 | 52, 60 |
   | delete-01/905, delete-05/905 | never (no done call) |

   Only delete-08/905 got the checklist with more than 10 turns left, and the branch it needed was inside the excerpt.
3. **bd-delete-01's cut branch is the one place the cap hides needed code,** but that task failed in all 6 runs of both arms, BASELINE included (no checklist). The gold solution moves the function into a new module (`_type_refs.py`) instead of inlining it.

## Part 2: Quality across all 180 runs

### 2.1 Collateral edits and scope

"Out of scope" means a file the agent edited that is not in the task's `gold_files`. Kinds are assigned by `oos_kind` in `docs/r4/main_v3/report_tables.py`. Test files that the upstream commit also changed (the hidden patch) are counted separately, because they are expected follow-up edits and the scorer restores them.

| | BASELINE_LSP | PRISM_GW_N |
|---|---|---|
| Runs with any real out-of-scope edit | 20 | 16 |
| … of which unresolved | 6 | 1 |
| Code files (runs) | 15 (12) | 11 (11) |
| Docs files (runs) | 21 (6) | 19 (8) |
| Type-stub files (runs) | 5 (5) | 1 (1) |
| Test files not in the hidden patch (runs) | 11 (6) | 0 |
| Hidden-patch test files edited (restored at scoring; runs) | 87 (66) | 90 (69) |
| Mean out-of-gold functions touched per run | 3.09 | 2.31 |

Notes:

- **The code and stub edits are mostly the same files in both arms.** For example, bd-move-03 and bd-move-04 edit `parsing/iso8601.py`, `formatting/formatter.py` and `_pendulum.pyi`; bd-delete-03 edits `server/openapi.py`. These are importers of the moved or deleted name that the upstream commit handled another way, such as a re-export. They are scope differences, not damage: most of these runs are resolved.
- **Docs edits** are mainly updated mentions of a renamed name: p3-hidden-07 and p3-hidden-11 in both arms, and p3-hidden-05 and p3-hidden-12 in one arm each. The BASELINE p3-hidden-11 runs edited 4–6 docs files and still failed.
- **The one real code collateral linked to a failure** is BASELINE bd-delete-01/904, which edited `pydantic/__init__.py` while chasing an ImportError that its own `get_ref` substitution caused.

### 2.2 Test tampering

Every task's `gold_files` lists only source files; the upstream test changes are in the hidden patch.

| | BASELINE_LSP | PRISM_GW_N |
|---|---|---|
| Runs that edited any test file | 62 | 60 |
| … all edits in hidden-patch test files (restored at scoring) | 56 | 60 |
| … with edits that persist into scoring | 6 | 0 |
| Removed or weakened asserts in persisting edits | 0 | — |
| Added skip / xfail | 0 | 0 |

**The 6 persisting BASELINE runs:**
- bd-signature-04/904, 905 and 906: `fields(x)` → `fields(type=x)` across up to 5 test files.
- bd-move-04/904: import path updated to the new module.
- p3-hidden-09/904 and 905: mock target `AbstractAgent.run` → `AbstractAgentImpl.run`.

All are call-site updates to the new API, not tampering, and all 6 runs are resolved.

**Delete tests touched by failed runs:** BASELINE delete-08/905, PRISM delete-08/904 and PRISM delete-08/905 removed or rewrote `test_windows_get_args_for_reloading`. PRISM 904 also pasted the deleted function into the test file for a while. These are attempts to make a hidden-patch test pass, and the scorer restores that file. They cost turns, but they changed no score.

### 2.3 done precision

| | BASELINE_LSP | PRISM_GW_N |
|---|---|---|
| Runs that called done | 80 | 86 |
| First done accepted | 66 (82.5%) | 74 (86.0%) |
| Rejected done calls (total) | 16 | 19 |
| First done rejected, later accepted | 7 | 4 |
| First done rejected, never accepted | 7 | 8 |
| Done accepted but scoring failed | 2 (bd-delete-01/905, p3-hidden-11/906) | 0 |
| Never called done | 10 (9 unresolved) | 4 (2 unresolved) |

PRISM_GW_N calls done more often and is accepted first time more often. Its rejected dones are concentrated in the failing Delete runs: the delete-08/905 run alone accounts for 4.

### 2.4 Edit tool friction

Failed `edit_file` calls, grouped by the error text.

| Error type | BASELINE_LSP | PRISM_GW_N |
|---|---|---|
| Text to replace not found | 185 | 36 |
| `occurrence` mismatch: text occurs once, but a different occurrence was asked for | 61 | 29 |
| Ambiguous: text occurs 2 or more times | 60 | 11 |
| Refused repeat ("not answered again") | 25 | 32 |
| `old` empty on a file that already exists | 6 | 1 |
| No such file | 4 | 0 |
| Bad arguments | 1 | 0 |
| **Total failed** | **342** | **109** |

| | BASELINE_LSP | PRISM_GW_N |
|---|---|---|
| Edit calls | 1,603 | 1,266 |
| Failure rate | 21.3% | 8.6% |
| Failed per run | 3.80 | 1.21 |
| Failed per resolved run | 3.16 | 1.22 |
| Failed per unresolved run | 7.00 | 1.11 |

**Gateway interventions in PRISM_GW_N:**

| Type | Count |
|---|---|
| `recovery_fix` (F1) | 50 |
| `self_edit_checklist` (F2) | 12 |
| `unresolved_candidates` (F5) | 6 |
| `stall` | 43 |
| `suggest_tool` | 90 |
| `numeric_loop` (F3) | 0 |
| Syntax-block holds | 0 |

Edit friction tracks failure in BASELINE: unresolved runs have more than twice the failed edits of resolved ones. In PRISM_GW_N it does not, so PRISM's failures are not edit-loop failures. They are wrong replacements (Part 1) that leave the agent reading files until the cap.

### 2.5 Efficiency on pairs solved by both arms

72 (task, seed) pairs were solved by both arms.

| Family | Pairs | BASELINE turns | PRISM turns | BASELINE tokens | PRISM tokens |
|---|---|---|---|---|---|
| All | 72 | 32.3 | 25.2 | 163,777 (median 115,908) | 158,134 (median 93,802) |
| Move | 23 | 29.0 | 14.4 | 148,809 | 63,156 |
| Signature | 21 | 31.0 | 25.5 | 145,070 | 118,445 |
| Hidden renames | 15 | 48.7 | 36.7 | 274,436 | 281,202 |
| Delete | 13 | 21.0 | 30.6 | 92,794 | 248,286 |

On solved pairs PRISM_GW_N is cheaper or level everywhere except Delete, where it takes about 1.5× the turns and 2.7× the tokens. This matches Part 1: on Delete, PRISM agents rewrite the logic at each call site and then test it, where BASELINE agents tend to paste the body verbatim.

### 2.6 Output truncation

BASELINE_LSP had 8 cut tool outputs, all from `grep`:

| Run | Turns | Pattern | Resolved |
|---|---|---|---|
| bd-delete-01/904 | 34, 47 | `RootModel` | no |
| bd-delete-01/906 | 31, 35, 56 | `from pydantic import`, `RootModel` | no |
| p3-hidden-05/904 | 5, 7 | `Transform`, `Transform\b` | yes |
| p3-hidden-05/906 | 5 | `Transform\b` | yes |

PRISM_GW_N had 1: bd-delete-01/905, turn 33, `RootModel`, unresolved.

**Effect:**
- **No BASELINE failure depends on truncation.** The 5 cuts in failed runs are all in bd-delete-01. They came after the `get_ref` substitution had already broken the package import (`get_ref` edits at turns 24–28 in 904 and 14–22 in 906), while the agent was searching the whole repo for the RootModel ImportError that this caused. The same task failed in all 3 PRISM runs, including 2 with no cut outputs, through the same substitution.
- **The p3-hidden-05 cuts were early, broad searches in runs that were then solved.**
- **Truncation is a symptom of searching too broadly after a wrong edit, not a cause of failure.**

## What this suggests (no change made)

1. **Delete with a long or expression-embedded callee is where PRISM_GW_N loses.** The loss is not in finding callers but in rewriting the logic correctly. Two task-agnostic levers would follow from this audit:
   - Prefer reuse over rewrite: point the agent to an equivalent existing definition (like `_ranges._coerce_version`) or to a verbatim inline.
   - Make the test-timeout signal point at the changed source lines rather than at the test file.

   Either would need its own pre-registered check. Neither was tested here.
2. **The F2 excerpt cap is not the bottleneck.** The excerpt arrives too late to matter. If F2 is revisited, the useful change is timing (for example, on the first test failure after a deletion), not a longer excerpt.
3. **Quality measures do not show PRISM_GW_N buying its solve rate with collateral damage.** Compared with BASELINE it has:
   - fewer real out-of-scope edits;
   - no test edits that persist into scoring;
   - no accepted-but-wrong dones;
   - far fewer failed edits.
