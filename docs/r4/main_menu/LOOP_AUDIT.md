# Menu study: read-only audit of PRISM_GW_M's unresolved runs (2026-12-12)

**Scope.** This audit reads the menu study's 180 run logs (`reports/r4/menu_main_p2_shard1..6/`: turn logs,
`final_state/*.final.patch`, scores). It covers PRISM_GW_M's 14 unresolved runs: the 10 that `compare.py` classes as
"loop exhaustion", plus the other 4.

**No code was changed.** The scripts used are in the session scratchpad (`trace.py`, `profile.py`, `repeats.py`,
`fanout.py`). The one offline computation re-ran `prism_find_references` on pydantic's `RootModel` at the task's
start commit, uncapped.

**The deficit is in four tasks, seven runs:**

| Task | BASELINE_LSP | PRISM_GW_M | Change |
|---|---|---|---|
| bd-delete-08 | 3/3 | 0/3 | −3 |
| bd-delete-06 | 3/3 | 2/3 | −1 |
| bd-signature-05 | 3/3 | 1/3 | −2 |
| bd-signature-03 | 3/3 | 2/3 | −1 |

**bd-delete-01 and bd-delete-05 are lost by both arms in every seed:** 6 of PRISM's 14 unresolved runs, and 6 of
BASELINE's 16.

## 1. What "loop exhaustion" means here

**The rule** (`compare.py`): turn cap with ≥ 5 refused calls, where the harness refused an identical call with an
identical answer. It is a symptom, not a cause.

**The worklist is not involved:**
- in all 14 runs the gateway's live worklist was **empty** at the end (`gw_left = 0`);
- in 12 of them it emptied early (turn 6–34);
- the two exceptions are bd-signature-05's failed runs, which never got there.

**So no loop is "live-worklist entries re-triggering after edits".** The model kept working after PRISM's places
were all done, because the `done` gate (shared harness) found failing tests or remaining calls.

## 2. The four loop kinds

| Kind | Runs (PRISM_GW_M) | What happens | PRISM-specific? |
|---|---|---|---|
| **A. Occurrence counter spiral** | bd-signature-05 / 901, 903 | After two copies of a repeated line were edited, the model keeps sending the same `edit_file` with `occurrence` = 3, 4, …, 46. The tool answers "occurs 1 time; `occurrence` must be 1" 44–45 times. The calls are never identical, so the loop breaker never refuses one (0 refusals). | **Yes, in effect.** BASELINE hit 99 occurrence errors across 29 runs and never spiralled (at most 2 in a row). PRISM hit 131 in 21 runs, and these two spirals make up 89 of them; elsewhere it also stayed at 2 or fewer in a row. |
| **B. Wrong replacement of a removed or changed function, then a misattributed test failure** | bd-delete-08 / 901, 902, 903; bd-delete-06 / 903; bd-delete-01 / 901, 902, 903; bd-delete-05 / 901, 902, 903 | The model replaces calls to the removed function with code that does not do what it did. Tests then fail, `done` is rejected, and the model searches the *test file* or an unrelated module, never its own replacement. Refusals pile up on re-reads. | **Partly.** bd-delete-01 and bd-delete-05 fail in both arms. bd-delete-08 and bd-delete-06 are lost by PRISM only. |
| **C. Edit / revert toggle** | bd-delete-05 / 901 (56 toggle pairs), 903 (49) | The same `try:` block is rewritten back and forth (A→B→A…) between `run_tests` calls, until the harness refuses the repeats. | No (BASELINE had 6–18 toggles on the same task). |
| **D. Look-alike over-edit after the gate** | bd-signature-03 / 903 | PRISM found 0 confirmed references and listed 4 "possible" ones (receiver type unknown). The gate then reported 7 positional calls. The model grep-edited every `.astimezone(`, including the standard library's `datetime.astimezone`, and broke 3 tests. | Partly. Seeds 901 and 902 solved it from the same answer. |

Also seen, and shared by both arms: re-reading the same range after the answer was compacted, then being refused.
`prism_read_code` was refused 14 times in bd-delete-06 / 903, 9 in bd-move-02 / 902 and 4 in bd-delete-01 / 903.
The refusal says the answer is "shown in full at turn N, above" (V2 rule R1).

### 2.1 Every unresolved PRISM_GW_M run

| Task / seed | compare.py class | Worklist empty at turn | `done` rejected | Kind | Note |
|---|---|---|---|---|---|
| bd-delete-01 / 901 | loop exhaustion | 23 | 1 (turn 60) | B | `get_type_ref(type_)` → `get_ref(...)`, a different function. The test module fails to import; 35 turns chasing `RootModel`. |
| bd-delete-01 / 902 | light looping | 25 | 1 (60) | B | Same substitution (4 `get_ref(` lines added). |
| bd-delete-01 / 903 | loop exhaustion | 34 | 1 (59) | B | Same substitution (3 lines). BASELINE never added `get_ref(` and failed differently. |
| bd-delete-05 / 901 | loop exhaustion | 22 | 1 (60) | B + C | Replacements drop `_coerce_version`'s "unparsable → None" and "Version passes through" behaviour. 56 toggles on line 1124. |
| bd-delete-05 / 902 | loop exhaustion | 28 | 1 (58) | B | Bare `Version(item)` replacements. |
| bd-delete-05 / 903 | loop exhaustion | 28 | 1 (60) | B + C | 49 toggles. |
| bd-delete-06 / 903 | loop exhaustion | 9 | 0 | B | Deleted `get_path_info` first, then replaced its one use in a test with `env["PATH_INFO"]` from memory, without the decoding. 1 test fails; 50 turns re-reading and editing `src/werkzeug/test.py` (out of scope). |
| bd-delete-08 / 901 | loop exhaustion | 9 | 2 | B | `restart_with_reloader`: `subprocess.call(sys.argv, …)`, which drops `sys.executable`. The gate says "test file tests/test_serving.py now fails to load or run"; 38 reads and edits of `tests/test_serving.py`. |
| bd-delete-08 / 902 | loop exhaustion | 14 | 3 | B | `[sys.executable] + sys.argv[1:]` drops the script. 35 reads and edits of the test file. |
| bd-delete-08 / 903 | wrong edit (stuck done) | 9 | 3 | B | Same `sys.argv[1:]`. Here the gate named the failing reloader tests and the connection error; the model still read the test file 14 times and the source 16 times without changing the line. |
| bd-move-02 / 902 | loop exhaustion | 20 | 4 | B-like | After the move, 2 tests fail; 9 refused `prism_read_code` re-reads of `converters.py`. |
| bd-signature-03 / 903 | loop exhaustion | 6 | 3 | D | See above. |
| bd-signature-05 / 901 | light looping | never | 0 | A | Occurrence 3 → 46 on `src/cattrs/gen/__init__.py`; 17 places left. |
| bd-signature-05 / 903 | light looping | never | 0 | A | Occurrence up to 47; same file. |

## 3. Head to head on the same seeds

### bd-delete-08 (remove `_get_args_for_reloading`; its one caller is `ReloaderLoop.restart_with_reloader`)

| | BASELINE_LSP (3/3) | PRISM_GW_M (0/3) |
|---|---|---|
| The caller's replacement | `[sys.executable, *sys.orig_argv[1:]]` (901), `[sys.executable, *sys.argv]` (902), `[sys.executable] + sys.argv` (903): correct | `sys.argv` (901), `[sys.executable] + sys.argv[1:]` (902, 903): the reloader restarts without its script |
| The test using the function | 901: kept, with the call inlined | 901 and 902: removed (901 first hollowed it out with `""` replacements); 903: kept, inlined with the same wrong `sys.argv[1:]` |
| Turns | 22, 60 (resolved at the cap), 24 | 60, 60, 55 |
| After the first rejected `done` | (not rejected in 901 / 903) | 22–30 `read_file` calls on `tests/test_serving.py`; the source line is never revisited |

**The difference is the replacement's semantics, not the worklist.** PRISM reached "0 of 4 resolved places" by turn
9–14 in every seed.

The `done` gate's message ("test file … fails to load or run" in 901 / 902) points at the test file, not at the
source edit. With the scorer's own procedure (restore the scored tests, apply the hidden patch), the test file is
fine: the culprit is the one line in `_reloader.py` the model wrote at turn 6.

### bd-signature-05 (make `type` of `is_generic` keyword-only; 25 places, many lines repeated in a file)

| | BASELINE_LSP (3/3) | PRISM_GW_M (1/3) |
|---|---|---|
| Occurrence errors | 11 / 4 / 3 per seed, at most 2 in a row | 44 / 3 / 45 |
| Recovery after an occurrence error | reads 5 lines around the place, then uses a longer, unique `old` | seed 902 the same; seeds 901 / 903 increment `occurrence` without reading |
| Turns | 58, 38, 37 | 60, 40, 60 |

**What PRISM showed at the moment the spiral began** (901, turn 20):
- line 591 of `gen/__init__.py` (one copy left) with **no** occurrence hint, since the text was unique by then;
- `typeddicts.py`'s lines with hints such as "occurs 5 times … occurrence 1".

The model kept the counter. The exact-replacement note ("arm C", `exact_fix`) that fixes this kind of error for
renames does not fire on signature tasks: `_exact_fix` is limited to `family == "rename"`.

## 4. High fan-out: `RootModel` (bd-delete-01 / 902, turn 59)

**Uncapped answer:** re-run offline at the task's start commit, 6,910 tokens.
- 6,176 for the 139 places in 20 files;
- 734 for text mentions.

The 4,000-token cap cut it. 135 of the 139 places are in tests; 5 are in non-test files.

**Answer size across all 103 `prism_find_references` calls of the study:**
- 52 had 0–9 references, 30 had 10–19, 16 had 20–29, 3 had 30–39, 1 had 73 (3,727 tokens, `create_environ`), and
  1 had 139 (cut);
- the median cost is **76 tokens per reference** once a target has ≥ 5. The current answer compacts to one line per
  place after 62% of the cap, but one line still costs about 40 tokens with its code.

**Compact `file: line, line, …` form (pointers only), measured on `RootModel`'s 140 places:** **819 tokens**, or 800
grouped by kind.

**Proposed threshold:**
- Up to about 30 references (≈ 2,300 tokens at 76 per reference), keep today's answer.
- Above it, or whenever the projected answer passes about 2,500 tokens:
  - non-test places as whole statements;
  - test files as `path: line, line, …` lists;
  - text mentions as they are.

For `RootModel` that is about 5 statements plus about 820 + 734 tokens, **≈ 1.8K**. `create_environ` (73) would drop
from 3.7K to about 1.5K. No call in this study falls between 31 and 72 references, so 30–40 references is a safe
threshold.

## 5. Task-agnostic fix candidates, and how each is checked offline first

| # | Fix | Where | Generic rule | Offline check against these logs |
|---|---|---|---|---|
| **F1** | **Exact retry after any failed edit, every family.** Extend the exact-replacement note (`exact_fix`) beyond renames. | PRISM gateway (PRISM arm only) | After `edit_file` fails on a file with pending places, give the nearest pending place's whole statement as a unique `old`, with `occurrence: 1` or the right count. When the same `old` / `new` has failed ≥ 2 times with only `occurrence` changing, say plainly: "this text occurs once now; the remaining place is line N; use `occurrence: 1`". | Replay bd-signature-05 / 901 and 903 through the gateway. The note must fire at the first occurrence error (turn 15) and name line 591 with a correct unique `old`; applying it must succeed on the replayed tree. Also count how often it fires in the 88 other runs (noise). |
| **F2** | **Replacement check for removed or changed definitions.** When `done` is rejected with failing tests after the worklist is empty, list the agent's own edits at the task's places and outside them. | PRISM gateway | "The places you changed, as they read now: `file:line` …; tests fail after them: check that each replacement does what the removed or changed code did." For removals, add a pointer to the removed body (`prism_read_code` from PRISM's start-of-run snapshot, which delete tasks already have). Never blocks; list only. | For each B run, the note must list the culprit line: `_reloader.py` `subprocess.call(...)` (delete-08 × 3), `tests/test_wsgi.py:77` (delete-06 / 903), the `get_ref(` lines (delete-01 × 3), the `Version(` lines (delete-05). Measure precision: how many listed lines per note. |
| **F3** | **Counter / near-duplicate loop notice.** | PRISM gateway now; the shared loop breaker only with your approval (it would change BASELINE too) | Same tool, path, `old` and `new` failing ≥ 3 times in a row with only an integer argument changing counts as a repeat. Show the note from F1 and stop echoing the counter. | bd-signature-05 / 901 and 903 trigger at turn 17; check that no other run triggers it (the longest streak elsewhere, in either arm, is 2 in a row). |
| **F4** | **High fan-out compaction** in `prism_find_references`. | PRISM tool | Above about 30 references or about 2,500 projected tokens: non-test places in full, test places as `path: lines`. | `RootModel` < 2K tokens with every place still present; `create_environ` < 2K; no call under 30 references changes (byte-identical on the other 101 calls). |
| **F5** | **Look-alike caution after a gate count** (bd-signature-03). | PRISM gateway | When the gate reports remaining calls PRISM did not resolve, list PRISM's "possible references" with their receivers, and say that calls on other types (for example the standard library's `datetime`) are not the target. | bd-signature-03 / 903: the note must list the 4 possible references at turn 13 and not the standard-library calls the model then edited. Weakest evidence (1 run); optional. |

**Not proposed:**
- **Blocking `done` or forcing edits:** against your task-agnostic rule.
- **Changing the shared `done` gate's wording** ("test file … fails to load or run"): it misleads in bd-delete-08, but
  it is shared harness, so it would be a separate decision.
- **Anything aimed at bd-delete-01 or bd-delete-05 alone:** both arms fail them.

**What offline replay cannot show:** whether the model *acts* on F1–F2's notes. Replay holds the recorded replies
fixed, so it shows only that the notes fire at the right turn, name the right lines, and cost few tokens. Whether
they turn the 7 lost runs around needs model runs: a small targeted pilot on the four tasks first, then a
pre-registered study.

## 6. Summary of evidence

- **Not the worklist:** 14 of 14 unresolved PRISM runs ended with an empty live worklist, and none involved its
  entries re-triggering.
- **The PRISM-specific losses have two causes:**
  - bd-signature-05 (2 runs): the occurrence counter spiral (A);
  - bd-delete-08 and bd-delete-06 (4 runs): semantically wrong replacements of the removed function, followed by a
    test-file chase (B).
  - bd-signature-03 (1 run) is a look-alike over-edit (D).
- **Fan-out:** `RootModel`'s answer needs 6.9K tokens uncapped. A `path: lines` form above about 30 references brings
  it to about 1.8K without dropping any place.
