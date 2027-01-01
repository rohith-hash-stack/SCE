# Pre-run fairness and benchmark realism audit

**Read-only.** No arm (`M`–`T`) changed, no model or GPU run was made, and the frozen R4 records are untouched.
The only new code is the name-hint classifier (`harness/experiments/r4/name_hints.py`), used to count names, and
the analysis scripts quoted below.

## Summary

| Question | Answer (raw counts) |
|---|---|
| Do `tasks_v4` prompts name the target? | **30 / 30** name the anchor symbol, its file and its line. The edit sites are mostly not named: 38 of 130 gold files and a median 6–20% of gold functions are named, except move tasks, whose two gold functions are both named |
| Do bug-fix v1 prompts (failing test ids) name the target? | `exact_symbol` **13**, `partial_hint` **12**, `no_hint` **2** of 27 |
| Does `tasks_v4` favour BASELINE_LSP by handing over names? | It **removes the discovery step** for every task, which is where lexical tools are weakest. The data do not show BASELINE ahead: N 81 / 90 vs BASELINE 75 / 90, and PRISM wins on hidden renames, where the anchor is named but grep misses aliased uses. The benchmark tests *propagating* a named change, not *finding* what to change |
| `run_tests` access | Identical in both arms: on demand, any turn, any test file of the repository. Answer: per-file counts, up to 30 failing ids, the first error, and the last 1,500 characters of output. Plus the done gate in both arms. No shell access to tests for either |
| Self-inflicted failing `run_tests` then recovery (222 runs) | BASELINE: **51** runs broke a visible test with their own edit; 31 recovered to a clean run; **25** of those resolved. PRISM: **36** broke one; 19 recovered; **16** resolved |
| Resolved runs that ended with static errors left in the repository | BASELINE **2 / 91** (cattrs bd-signature-04, 904 and 905: calls in `tests/test_gen_dict.py` the hidden tests do not run). PRISM **0 / 95** |
| Off in R, S and T | the tagger's tags, behavioural contracts, the hierarchy/flow analysis, the metamodel and the distance engine: all off (lazy, never read). Four-axis feature bits: **only S's sibling exemplar** reads them. Digest facts: on in all three, but only for the anchor's contract lines in `prism_change_context` |
| Would AST 4-axis tags alone solve paraphrase queries? | **No.** They are 64 fixed behaviour bits per symbol, not words. They can filter or re-rank candidates. Something lexical (BM25 over identifiers, docstrings and comments) or dense is needed to match the user's words |

## Short answers (2026-12-21)

**1. Symbol names in `tasks_v4`.** **30 / 30** prompts name the target symbol exactly, with its file and line:

| Family | Tasks named |
|---|---|
| Delete | 7 / 7 |
| Move | 8 / 8 |
| Signature | 7 / 7 |
| Hidden rename | 8 / 8 |

No prompt is unhinted at the target. What goes unnamed is the edit sites:

| Family | Gold functions named (median share) |
|---|---|
| Hidden rename | 6% |
| Delete | 11% |
| Signature | 20% |
| Move | 100% |

Examples:

- **Hinted target:** "Remove the function `get_type_ref` from `pydantic/_internal/_core_utils.py` (it is defined at
  line 67)."
- **Unhinted edit sites:** p3-hidden-05 names the class `Transform` in `src/fastmcp/server/transforms/__init__.py`.
  None of its 24 gold functions are named, including `FastMCP.add_transform` in `server.py` and
  `Provider.wrap_transform`.

**2. The `run_tests` safety net (222 saved R4 runs: 111 BASELINE_LSP, 111 PRISM).**

- Both arms had the same access: on demand, any test file, the same answer format and the same done gate. No other way
  to execute code.

| | BASELINE_LSP | PRISM |
|---|---|---|
| Runs that broke a passing visible test with their own edit | 51 | 36 |
| … recovered to a clean `run_tests` | 31 | 19 |
| … recovered **and** resolved | **25 of 91 resolved** | **16 of 95 resolved** |
| Resolved runs ending with open static errors in files the hidden tests do not run | **2 / 91** | **0 / 95** |

The 2 BASELINE runs are cattrs bd-signature-04, seeds 904 and 905: `fields(cl)` and `fields(int)` calls left broken in
`tests/test_gen_dict.py`.

**3. Behavioural parts in R, S and T.**

| Component | R | S | T |
|---|---|---|---|
| Tagger tags, behavioural contracts, hierarchy/flow, metamodel/distance engine | off | off | off |
| Four-axis Substance/Form/Output/Role bits | off | used only to rank the sibling exemplar | off |
| Digest facts | anchor contract lines only | the same, plus callees' facts | anchor contract lines only |

Take:

- AST tags alone will not answer a plain-English query with no symbol name. They are fixed behaviour bits with no
  words to match.
- BM25 over identifiers, docstrings and comments is needed at minimum, and dense embeddings for true paraphrase. Tags
  can at most re-rank.
- Phase 2.5 measured BM25 beating S's structural tools on every track.

## 1a. Names in prompts and test ids

**Classifier** (`name_hints.classify`): the targets are the gold functions' leaf names, their classes and the gold
files' module stems.

| Label | Meaning |
|---|---|
| `exact_symbol` | a target name occurs in the text as an identifier, as a contiguous run of words inside one (`test_render_lines_height_…` spells `render_lines`), or as one run-together word (`timedelta` for `TimeDelta`) |
| `partial_hint` | at least half of a target name's words appear, or a gold module stem appears |
| `no_hint` | neither |

**Limitations:**

- It is word matching. A generic leaf such as `handler` can count as exact (litestar `686d14fc`).
- A name spelled differently in the test, with no shared words, counts as no hint.
- Labels are evidence about the prompt text, not about difficulty.

### `tasks_v4` (30 tasks)

| Family | Tasks | Anchor (symbol, file, line) named | Gold files named in the prompt | Gold functions named (median share) | Classifier label over gold functions |
|---|---|---|---|---|---|
| hidden renames | 8 | 8 | 8 of 43 | 6% | 6 exact, 2 partial |
| signature | 7 | 7 | 7 of 23 | 20% | 7 exact |
| move | 8 | 8 | 16 of 41 (old and new module) | 100% (the moved function, old and new) | 8 exact |
| delete | 7 | 7 | 7 of 23 | 11% | 7 exact |

**Examples.** Every prompt is an instruction about a named symbol at a stated location:

- "Remove the function `get_type_ref` from `pydantic/_internal/_core_utils.py` (it is defined at line 67)."
- "Make the parameter `payload` of the method `MultipartWriter.append_payload` in `aiohttp/multipart.py` (it is
  defined at line 1114) keyword-only."
- "Rename the class `Data` in `src/werkzeug/sansio/multipart.py` (it is defined at line 36) to `DataImpl`."

**No `tasks_v4` task asks the agent to find the target.** What remains to discover is the uses: the callers,
importers, re-exports and tests in other files. That is 289 gold functions over 130 gold files, most of them unnamed.

**Does this favour BASELINE_LSP?**

- **Lexical search has a named starting point.** With the exact name given, `grep` and language-server references
  start from the right place. That is where they are strongest.
- **The family results do not show a lexical advantage.**
  - Hidden renames are anchor-named too, but the uses include aliases and dynamic references. There N solved 24 / 24
    against BASELINE's 15 / 24.
  - On signature, move and delete, where plain name search finds the uses, the arms tie or BASELINE leads by one to
    two runs (`docs/r4/confirm/REPORT.md` §3).
- **So the benchmark is not tilted in BASELINE's favour by the hand-over.** It is tilted toward one kind of work:
  propagating a stated change. It says nothing about locating what to change from a description of behaviour.

### Bug-fix v1 (27 tasks): the prompt lists only the failing test ids

| Label | Tasks | Examples |
|---|---|---|
| `exact_symbol` | 13 | rich `5a999f49`: `test_render_lines_height_minus_vertical_pad_is_negative` → `Console.render_lines`; marshmallow `b4bdecd4`: `test_invalid_timedelta_field_deserialization` → `TimeDelta._deserialize`; aiohttp `34cd9bed`: `…write_eof…` → `StreamWriter.write_eof` |
| `partial_hint` | 12 | packaging `cf2cdf09`: `test_no_abi3_in_threaded_interpreter` → `_is_threaded_cpython`; sqlglot `eef45a56`: the module `doris` → `DorisGenerator.window_sql` |
| `no_hint` | 2 | werkzeug `eef696b1`: `TestJSON::test_bad_content_type` → `Request.on_json_loading_failed`; cattrs `304e3700`: `test_dict_namedtuples_detailed_validation` → `namedtuple_dict_structure_factory` |

**What the agent learns after its first `run_tests`.** The traceback usually names the function on the failure
path, which is realistic: a failing test calls the code under test. The label of each task's first `run_tests`
answer is recorded per task in v2 (`v2_meta.run_tests_name_hint`).

On the 81 v2 tasks (`BUGFIX_TASKS_V2.md` §3):

| | Exact | Partial | None |
|---|---|---|---|
| Prompt | 36 | 35 | 10 |
| First `run_tests` answer | 46 | 31 | 4 |

- 6 of the 10 tasks with no hint in the prompt gain one from the traceback.
- 75 of the 81 first answers contain a traceback.
- So the bug-fix pool measures localisation from a failing test with the symbol usually visible, not retrieval from a
  paraphrase.

## 1b. `run_tests` as a safety net

### What both arms get

| | `tasks_v4` (as run in R4) | bug-fix harness (planned) |
|---|---|---|
| When | any turn, on demand; never automatic | the same |
| What it runs | the task's visible test files by default, or any test file the agent names (`SharedTools._run_tests`) | the same; the visible files are the files holding the failing tests |
| What it returns | per file: passed / failed / skipped counts, up to 30 failing test ids, the first error (C2 feedback), the last 1,500 characters of pytest output; a timeout report with the running test's stack | the same |
| At `done` | the done gate re-runs the visible tests and the task's check; it rejects `done` with what is wrong (at most 5 failing tests named) | the done gate runs the fail-to-pass and pass-to-pass tests with the test files restored, and names what still fails |
| Other | `edit_file` warns when an edit leaves a file that does not parse (C1), in both arms. BASELINE's `run_shell` allows only read-only commands, so no other way to run code | the same |

Hidden tests (`tasks_v4`'s derived and hidden ones) never run during the loop. They run only at scoring.

### The 222 saved R4 trajectories

These are 111 BASELINE_LSP and 111 PRISM runs:

- 90 confirmation PRISM_GW_N;
- 21 delete-ablation PRISM_GW_P;
- the 111 BASELINE_LSP runs on the same blocks.

In `tasks_v4` every visible test passes at the start (`visible_start_pass`). A failing `run_tests` after the run's
first applied edit is therefore caused by the run's own edits.

| | BASELINE_LSP | PRISM |
|---|---|---|
| Runs / resolved | 111 / 91 | 111 / 95 |
| `run_tests` calls / runs that called it | 233 / 107 | 216 / 111 |
| Failing `run_tests` before any edit | 0 | 0 |
| **Runs with a failing `run_tests` after their own edit** | **51** | **36** |
| … that later got a clean `run_tests` (recovered) | 31 | 19 |
| … recovered **and** resolved | **25** | **16** |
| … not recovered but still resolved (the hidden tests passed anyway, or the done gate caught the problem) | 13 | 4 |
| Runs with a done-gate rejection / resolved runs among them | 20 / 13 | 19 / 5 |

**Cause of each breakage.** It cannot be recovered from the logs: they keep only the first 300 characters of each
`run_tests` answer, which hold the counts and seldom the error.

**The best proxy: the Phase 1 replay** (`docs/r4/phase1/PHASE1_VERIFY.md`). The static guard was replayed over the
same 222 trajectories. The problems it reported after applied edits were:

| | Import | Undefined name | Arity |
|---|---|---|---|
| BASELINE | 179 | 150 | 118 |
| PRISM | 158 | 161 | 114 |

Most were transient: fixed later in the same run.

**Reading:** BASELINE leaned on `run_tests` more as a repair loop.

- It broke a visible test in 51 runs, against 36, and recovered in 31, against 19.
- 25 of its 91 resolved runs (27%) went through a self-inflicted red `run_tests` and back, against 16 of PRISM's 95
  (17%).
- 13 of its resolved runs had a done-gate rejection first, against 5.
- **Without `run_tests` and the done gate**, i.e. tests that run only at grading, these runs are where BASELINE would
  lose most. That is an upper bound, not a measurement: some would have been fixed by re-reading.

### Static errors left in resolved runs

These come from the Phase 1 replay, which ran the static guard on each final repository against its start:

- **BASELINE: 2 of 91 resolved runs** (cattrs bd-signature-04, 904 and 905). The model changed `fields`'s signature and
  left the calls `fields(cl)` and `fields(int)` in `tests/test_gen_dict.py` unchanged. The hidden tests do not run
  those calls, so both runs score resolved.
- **PRISM: 0 of 95 resolved runs.**
- **All runs:** across the 222 runs, 23 static or syntax errors persisted to the end: 12 in BASELINE runs and 11 in
  PRISM runs. The others are all in unresolved runs.

### What the benchmarks cannot test

**Both benchmarks give the agent a test oracle during editing:**

- `tasks_v4`: visible tests that pass at the start and catch breakage, plus a done gate;
- bug-fix: the failing test itself.

**The case they leave out.** A user describes behaviour in plain words, names no function, and no test fails yet.
The tests exist but run only at grading. There:

- **Discovery** must come from the words alone. No anchor name, and no traceback to slice from.
- **Repair** has no in-loop signal except static checks: the edit-time parse warning in both arms, and R/T's static
  guard.

**Neither task set measures this.**

- `tasks_v4`'s anchor names remove discovery.
- The bug-fix set's failing tests provide both discovery (the traceback) and a repair oracle.

**A third benchmark would be needed:**

- prompts paraphrased from the commit's behaviour, with symbol names removed;
- `run_tests` disabled, or restricted to tests that pass at the start;
- grading by hidden tests only.

It is not built here.

## 1c. Behavioural and semantic components in R, S and T (status only)

| Component | Code | R | S | T |
|---|---|---|---|---|
| Tagger tags (`#state_mutation`, `#io_sink`, …) | `prism.tagger` | off (W2: built lazily, never read) | off | off |
| Behavioural contracts | `graph/contracts.py`, `runtime/contract_cache.py` | off (lazy, never read) | off | off |
| Hierarchy and flow analysis | `graph/hierarchy.py`, `analysis/flow_engine.py` | off (lazy, never read) | off | off |
| Metamodel and distance engine | `graph/metamodel.py`, `slicer/distance.py` | off (lazy, never read) | off | off |
| Four-axis feature bits (Substance / Form / Output / Role) | `prism.semantics` (`compute_feature_masks`) | off | **on, only inside the sibling exemplar's ranking** (Form / Output / Role Hamming distance) | off |
| Digest facts | `prism.summaries.digest` | **on, anchor only**: the return / raise / yield lines and their conditions in `prism_change_context`'s contract block | on, the same, plus callees' facts in the re-exposed sections | on, as R |
| `prism_digest`, `prism_ask` (NL query) | `r3/tools.py` | not in the menu | not in the menu | not in the menu |

All "off" rows were measured by the W2 probe (`ARM_T.md` §4): zero calls in R, S and T before and after an edit.

### Would the 4-axis tags close the paraphrase gap?

**Not alone.**

- **What the bits are.** They describe what a symbol does structurally: what it reads or writes, its form, its output
  shape, its role. They are fixed categories extracted from the syntax tree.
- **What a paraphrase is.** "The date shifts by a day around DST", or "the CSRF check ignores excluded paths". It
  needs mapping the user's words onto code that uses different words (`shift`, `_get_tzinfo`, `exclude_from_csrf`).
  A 64-bit category vector carries no words, so it cannot do that mapping.
- **What the bits can do** is narrow a candidate list ("functions that write state and raise") once something else
  has proposed candidates.

**The measured evidence points the same way.**

- Phase 2.5: plain BM25 over definition chunks beat S's structural tools within 4K tokens on every track (bug-fix
  0.894 vs 0.507, field 0.628 vs 0.338, feature 0.474 vs 0.106).
- Structure added recall only when it started from a real traceback (`T_combined`, +0.043 over BM25 with the
  traceback, on 31 tasks).

**Realistic requirement.** For no-anchor queries:

1. A lexical first stage: BM25 over identifiers split into words, docstrings, comments and string literals. T
   already has one.
2. Very likely a dense code-text embedding stage for true paraphrase, where no word is shared.
3. The tags or contracts as a re-ranker or filter on top. Their value there is unmeasured, and there is no task set to
   measure it on (§1b).
