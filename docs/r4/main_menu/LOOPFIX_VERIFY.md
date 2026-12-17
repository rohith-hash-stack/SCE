# PRISM_GW_N: offline verification of the loop fixes F1-F4 (2026-12-12)

**What PRISM_GW_N is:** PRISM_GW_M (the menu study's arm) with the four fixes from `LOOP_AUDIT.md` §5 that the user
chose (F5 skipped).
- Each fix is behind a switch that only PRISM_GW_N turns on (`runner.loop_fix_gateway`).
- PRISM_GW_M and every other arm are unchanged.
- **Code:**
  - `src/prism/gateway/gateway.py`: F1, F2's snapshot and checklist, F3;
  - `harness/experiments/r3/tools.py`: F2's `prism_read_code` answer, F4;
  - `harness/experiments/r3/loop.py`: the checklist after a rejected `done`, the arm's name;
  - `harness/experiments/r3/runner.py`: the arm's switches.
- **Tests:** `tests/test_prism_loopfix.py` (8).

**Method.**
- **The replay:** all 90 PRISM_GW_M runs of the menu study (`reports/r4/menu_main_p2_shard1..6`) were replayed as
  PRISM_GW_N.
  - The harness's own `run_task` was used, with a scripted model returning each run's recorded replies.
  - `run_tests` returns its recorded answer, and the `done` gate its recorded verdict (`replay_menu.py`).
- **What the replay shows:** whether each note fires at the right turn, names the right lines, and what it costs.
- **What it cannot show:** whether the model acts on the notes. The replies are fixed. That needs model runs.
- **F4** was measured directly: `prism_find_references` was run uncapped on the two high fan-out targets at their
  tasks' start commits.

## 1. The fixes as built

| | Behaviour | Fires when |
|---|---|---|
| **F1** | `PRISM gateway: the edit was not applied.` It says where the agent's own `old` occurs now (with "1 copy remains, at line N" when one is left). It then gives the nearest pending place's whole current statement as an exact `old`, with its occurrence count ("leave `occurrence` out" or "pass occurrence k"). | after any failed `edit_file`, in every task family, when the gateway tracks a target (for renames, only when the existing exact-fix note gives nothing) |
| **F2** | (a) The target's code, uses and callees are frozen before the agent's first call. (b) `prism_read_code(<target>)` serves that code once the definition is gone from its file. (c) The live worklist adds one line: "Pre-edit snapshot: `X` is no longer in F; prism_read_code("X") shows its original code, its uses and what it calls." (d) When `done` is rejected on tests with no place left, a checklist follows: the lines the agent's own edits changed, found again by their text (outside tests first), with the snapshot pointer. | (b), (c): no `def`/`class` of the name **and** not the original body left in the file. A rename or a signature change keeps the body, so it is read from the file as usual. (d): gate rejection naming failing tests, with the worklist empty. |
| **F3** | `PRISM gateway: not sent: the last 2 edits with this same old and new failed and only occurrence changed …`, followed by F1's guidance. | the same `old` / `new` failed on the last 2 `edit_file` calls, only a number changed, and **this call would fail too** on the file as it is now. The call without the number, or any call that would succeed, always goes through. |
| **F4** | Above 40 references: `(more than 40 references: test files list their places' line numbers only …)`; test files as `path [test]: line, line, …`; non-test places as whole statements. | > 40 references (only `RootModel`, 139, and `create_environ`, 73, in the study) |

## 2. Results on the 90 replayed runs

**Completeness:** 90 / 90 replayed to their last turn, with no errors (2,944 turns).

| Audit check (`LOOP_AUDIT.md` §5) | Result |
|---|---|
| **F1** fires at bd-signature-05 / 901's first occurrence error (turn 15) and names line 591 with a unique `old` | **Yes.** Turn 15: "Your `old` occurs 1 time(s) in src/cattrs/gen/__init__.py now (line(s) 591), so occurrence 3 does not exist; 1 copy remains, at line 591 … old: "            elif is_generic(t) and not is_bare(t) and not is_annotated(t):"" ("it occurs once in the file: leave `occurrence` out"). The same on seed 903. |
| F1 noise | 75 notes across the 100 failed edits of the 90 runs: rename 53, signature 18, delete 4. Median 131 tokens, max 410. |
| **F3** triggers on bd-signature-05 only | **Yes.** Seed 901 from turn 17 (42 calls held back) and seed 903 (43). No other run. **0** held-back calls had succeeded in the live run. |
| **F2** checklist names the culprit line in every delete failure that reached `done` | **Yes, 14 / 14 notes.** bd-delete-08 × 3 seeds (`exit_code = subprocess.call(sys.argv, …)` / `[sys.executable] + sys.argv[1:]`), bd-delete-01 × 3 (`get_ref(` lines), bd-delete-05 × 3 (`Version(` lines). 220–364 tokens each. bd-delete-06 / 903 never called `done`, so there was no checklist. |
| F2 checklist elsewhere | bd-move-02 / 902 (4 rejections) and bd-signature-03 / 903 (1). There is no audit culprit to check there. |
| F2 snapshot served | bd-delete-08 / 903, turn 47: `prism_read_code("src.werkzeug._reloader._get_args_for_reloading")` returned the original code. The live run got "not found". |
| F2 pointer | Shown on 935 turns: delete 711, move 186, rename 38. 57 tokens. |
| **F4** `RootModel` (139 refs) and `create_environ` (73) under 2K tokens, every place kept | **Yes.** `RootModel` 6,910 → **1,975** tokens (1,241 places + 734 text mentions); `create_environ` 3,956 → **960**. Both have the same set of places as the uncapped long form (140 and 74). The compact list gives each place's own line, which falls inside the long form's multi-line statement. |
| F4 leaves the other 101 calls unchanged | By construction: the path runs only above 40 references, and every other call of the study had ≤ 31 (three bd-signature-05 calls had 31, which is why the threshold is 40, not 30). Unit test: the same answer with the switch off. |

**Cost:** tokens per turn, server scale with the loop breaker included, on the same 2,944 turns:
- PRISM_GW_M logged: **7,442**;
- PRISM_GW_N replayed: **7,655** (+213, +2.9%).

## 3. Corrections made during verification

The first full replay (kept in the session scratchpad as `replay_n_v1`) found three problems. All are fixed, with
tests, before the replay above. A fourth was found while writing this report.

1. **The F2 checklist listed the wrong lines.** It recorded each edit's first line number, which later edits shift.
   It now records the lines each edit changed, by their text (difflib), and finds them again when the checklist is
   built. For a pure deletion it records the next non-blank line.
2. **The F2 pointer appeared on 810 rename turns at about 121 tokens.** A rename removes the old name but keeps the
   body. "Gone" now requires both the name and the body to be absent, and the line was shortened.
3. **F3 held back 2 calls that succeeded live** (p3-hidden-12 / 903 turn 24, p3-hidden-07 / 901 turn 30: the agent
   had returned to a valid `occurrence`). F3 now holds back only a call that `edit_file`'s own rule would refuse on the
   current file.
4. **F4's threshold was 30, but the study had three 31-reference calls** (bd-signature-05, every seed), which 30 would
   have changed. It is now 40, and those three runs were replayed again. The two high fan-out answers were replayed at 30;
   at 40 they are the same apart from the header's number.

## 4. Tests

- **New:** `tests/test_prism_loopfix.py`, 8 tests, all pass:
  - F1 names the remaining copy;
  - F3 blocks the third numeric variant, and never a call that would succeed;
  - F2 snapshot, pointer and checklist;
  - F2 served only when gone, never for a renamed or edited definition;
  - switches off by default;
  - F4 above 30.
- **Existing:** the menu, history, gateway-family, loop and runner tests pass (205).
- **Full suite:** 3,847 passed, 62 skipped, 17 xfailed, 1 xpassed, 1 failed. The failure is
  `test_index_cache_decorated_parity::test_real_django_decorated_symbol_survives_warm_rebuild`, PRISM's index cache,
  untouched here: one of the two cache tests that already failed before this work.

## 5. What this does not show

**Whether the model acts on the notes.** The replay holds the replies fixed, so whether F1 / F3 end the counter
spiral and whether F2 sends the model back to its own replacement line need model runs.

**The proposed next step** (the user's decision) is a small pilot on the four tasks that carry the deficit:
- bd-delete-08, bd-delete-06, bd-signature-05, bd-signature-03;
- PRISM_GW_N on the menu study's seeds or new ones, BASELINE_LSP's runs already in hand.

## 6. Addendum (2026-12-13): F5 and the deleted code inline in F2's checklist

**Asked after the pilot (`PILOT_N_REPORT.md`):** a task-agnostic hint of unresolved calls on a rejected `done` (F5),
and the removed definition's code inside F2's checklist (a bounded version of option 3). Both only add to a rejected
`done`, so only the runs with a rejected `done` were replayed again:
- 14 study runs;
- 5 pilot runs (bd-signature-03 × 3, bd-delete-08 901 / 903);
- the six bd-signature-03 runs once more after each F5 correction.

The other 76 replays are unchanged.

### 6.1 As built

**F5.** When `done` is rejected because calls or uses remain ("N call(s) still pass …", "N use(s) … still use",
"still used in N place(s)", "N import(s) still …") and no place PRISM tracks is left, the note lists the candidates
PRISM did not resolve, as they read now:
- its possible references not edited yet;
- for a signature change, every call of the name that still passes the parameter positionally, in every file that
  has the name. This is the check's own rule, and the scan uses `git grep`, only on a rejection.
- **Calls whose receiver is visibly a standard-library name in that file** (bound by `import X` /
  `from X import …` from a standard-library module) are **listed apart**. The label says they are other objects'
  calls that the check counts too, and that only those lines should change.

**F2 (bounded body).** When `done` fails on tests and the target's definition is gone from its file, the checklist
shows its pre-edit code (at most 30 lines, numbered as it was) after the agent's own edits. Normal turns keep the
one-line pointer.

### 6.2 Two corrections, both found by the replay

1. **F5 first scanned only the files PRISM had tied to the target.** At several rejections the gate counted more
   calls than F5 listed: `tests/test_factory.py` has no link to the target in PRISM's graph. It now scans every file
   that has the name.
2. **F5 first *left out* calls on standard-library names.** But the gate counts calls by name: bd-signature-03's
   four `datetime.fromtimestamp(...).astimezone(ZoneInfo(...))` calls in `tests/test_factory.py` must change in every
   resolved run, so leaving them out hid required edits. They are now listed apart.
   - The over-edits that broke the study's seed 903 were `datetime.now().astimezone()` calls with no argument. The
     check does not count those, and F5 never lists them.
   - This departs from the request's "filtering out standard-library calls", for the reason above.

### 6.3 Results

| Check | Result |
|---|---|
| F5 names the call the pilot's bd-signature-03 / 901 never found (`arrow/arrow.py:1596: return self._datetime.astimezone(tz)`, inside the target's own body) | **Yes**, in its first note in all 6 bd-signature-03 runs (study and pilot) |
| F5's list covers what the gate counts | **17 / 17 rejections:** the calls listed (target-group plus standard-library group) equal the gate's count every time |
| F5 fires elsewhere | No: only on bd-signature-03 among the 90 + 5 replays. 83–305 tokens per note. |
| F2 shows the deleted code next to the culprit line | **14 / 14** delete checklists (bd-delete-08 × 3 seeds, bd-delete-01 × 3, bd-delete-05 × 3) name the culprit and show the code (340–820 tokens, once per rejected `done`) |
| F2 in the pilot's failed bd-delete-08 runs | Seed 901: `exit_code = subprocess.call(sys.argv, …)` directly above the original `rv = [sys.executable]`, `py_script = sys.argv[0]`, `args = sys.argv[1:]`. Seed 903: `args = [sys.executable] + sys.argv[1:]` likewise. |

**Limit:** the 30 lines end at line 198 of the 57-line `_get_args_for_reloading`, so the script-path branches after it
are not shown (`prism_read_code` gives them).

**Cost:** tokens per turn on all 90 runs, server scale with the loop breaker included:

| | Tokens per turn |
|---|---|
| PRISM_GW_M logged | 7,442 |
| F1-F4 | 7,655 |
| **F1-F5 + bounded body** | **7,701** (+3.5% over PRISM_GW_M) |

**Tests:** `tests/test_prism_loopfix.py`, 9 tests. The F5 test covers:
- a call inside the target's own body;
- calls on untyped receivers;
- a standard-library receiver listed apart;
- no note for a rejection that is not a count of calls.

**Full suite** on this code (3 workers in parallel): 3,847 passed, 62 skipped, 17 xfailed, 1 xpassed, 2 failed.
- `test_fuzzy_seed_suggestion::test_fuzzy_match_performance_on_real_corpus` (a timing benchmark) failed under the parallel
  run's load and passes alone.
- `test_two_pass_benchmark::...test_budget_2000_now_keeps_the_needed_call_site` (retrieval under a token budget) likewise
  passes alone.
- Neither imports the gateway or the harness tools changed here.

**What this cannot show:** as before, whether the model then edits the listed lines needs model runs.
