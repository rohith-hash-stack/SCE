# Case studies (retrospective; 8 tasks; illustrative, not independent statistical evidence)

Sources for every statement: the run's turn log `reports/r4/breadth_shard<K>/<run>.jsonl` (tool, arguments, the first
300 characters of each output, gateway events, done-gate decisions), its score file, its final-state patch
(`final_state/<run>.final.patch`), the frozen quality evaluator's `quality.json`, and this directory's
`discovery_coverage.json`, `run_features.json` and `failure_attribution.json`. "Tn" is the turn. **Verified** facts
are from those files; **Interpretation** is labelled. Discovery coverage = lines the answer key changes that contain the
target's name, against what each arm's reference tool lists at the start state (rebuilt read-only).

---

## 1. p3-hidden-12 (rename, aiohttp): PRISM 0/3, BASELINE_LSP 2/3

1. **Requirement:** rename the class `ClientPayloadError` (aiohttp/client_exceptions.py:252) to `ClientPayloadErrorImpl`
   and every use of it, including tests and module-qualified uses (`aiohttp.ClientPayloadError`).
2. **Tools and information (verified):** PRISM's start list holds all 19 answer-key reference lines (recall 1.0);
   BASELINE_LSP's `find_references` holds 16 of 19 (0.842). Every PRISM run called `prism_find_references` at T2
   after the gateway's `suggest_tool`. The gateway then sent a worklist after each edit (16 worklist notes in seed 401).
3. **Understanding (verified from the calls):** all three PRISM runs edited the right files in the right order.
4. **Changes:** seed 401: 38 applied edits; the remaining old-name uses were in `tests/test_client_functional.py`
   (module-qualified `aiohttp.ClientPayloadError,` lines repeated several times in a 5,000-line file).
5. **What remained (verified):** the scorer's derived check: 2, 2 and 12 uses (seeds 401-403); the gateway still listed
   3, 3 and 13 places as pending at the end; every run ended at the 60-turn cap.
6. **Evidence of difficulty (verified):** edit failures dominate: in seed 401, "the text to replace occurs 2 times ...
   at lines 496..." (4x), "occurs 4 times" (2x), "not found" (4x), e.g. T10: `old="ClientPayloadError,"` refused as
   ambiguous (lines 10 and 252 of client_proto.py); seed 403: four "not found" failures on a multi-line `raise` with the
   wrong indentation (T9-T10). The frozen quality evaluator counts the runs' failed edits as 35, 34 and 37. The
   gateway's `block_done` fired in seeds 401 and 403. No `run_tests` after the last edit in two seeds.
7. **Root cause:** discovered, not completed: edit execution (ambiguous spans; indentation in long multi-line `old`
   texts) consumed the turn budget. Not a discovery gap (the gateway knew every pending place).
8. **Would the proposed mechanisms help? (interpretation)** Coverage uncertainty: no. Behavioural feedback: no (the
   remaining uses are names, the tests passed fail-to-pass). Validation-aware completion: already present (gateway
   `block_done`). What would plausibly help is an edit primitive that applies a list of known places (e.g. a
   place-addressed rename edit), i.e. execution support, not discovery. BASELINE_LSP's two successes used 28 applied
   edits with fewer failures (7 in seed 401).

## 2. bd-delete-07 (delete, sqlglot): both arms 0/3; PRISM declared done and the harness accepted it

1. **Requirement:** remove the method `_parse_partition_bound_values` of `MySQL.Parser` and update its users; remaining
   tests must pass.
2. **Tools (verified):** answer-key reference lines: `mysql.py:762`, `mysql.py:767` (definition) and
   `sqlglot/dialects/doris.py:124` (`values = self._parse_partition_bound_values()` in Doris's parser, a subclass).
   BASELINE_LSP's `find_references` lists all three; PRISM's graph lists only the two in mysql.py (recall 0.667).
   PRISM seed 401: T2 `prism_find_references` answered "1 reference(s) in 1 file(s)".
3. **Understanding:** the PRISM agents took the list as complete: no text search in any PRISM run.
4. **Changes (seed 401):** T6 rewrote `_parse_partition_range_value`, T8 removed the method; the gateway: "0 of 2
   place(s) still use ...". T9 `run_tests` on test_mysql.py and test_starrocks.py: all pass. T10 `done`: accepted.
5. **What remained (verified):** doris.py:124 still calls the removed method (final tree, all 3 PRISM seeds); the scored
   test `test_starrocks.py::TestStarrocks::test_partition`, in the version the hidden scoring patch rewrites, fails.
6. **Diagnostics:** the visible version of that test passed in the agent's run; the done gate checks visible
   start-passing tests only, so it accepted. Every unresolved run of this task failed only on that hidden test version.
7. **Root cause:** PRISM: incomplete discovery (PRISM's graph misses a `self.` call in a subclass's method) +
   the list treated as exhaustive + a failure not observable by the agent's tests. BASELINE_LSP: found doris.py:124
   by `grep` at T2 (seed 402), edited it, but the replacement (MAXVALUE handling) was wrong; it then repeated
   `grep "test_ddl"` from T46 to T59 to the cap: incorrect repair + tool-use loop; seed 401's done was accepted for the
   same hidden-test reason.
8. **Mechanisms (interpretation):** coverage uncertainty would plausibly have helped PRISM: PRISM's own answer could
   have said that calls through `self` in subclasses are not resolved, and a text search finds the line. Behavioural
   feedback with the agent's visible tests could not have helped (the failing assertion exists only in the hidden
   test). Validation-aware completion as specified (run the affected tests) would also have passed.

## 3. bd-delete-01 (delete, pydantic): BASELINE_LSP 1/3, PRISM 0/3

1. **Requirement:** remove `get_type_ref` from pydantic/_internal/_core_utils.py and update whatever uses it.
2. **Tools:** both tools list all 8 answer-key reference lines (recall 1.0). PRISM T2: "7 reference(s) in 3 file(s)".
3. **Answer key (verified):** removes the function and moves its logic into the callers (a replacement, not a removal).
4. **PRISM changes:** 2, 1 and 2 applied edits in 60 turns; 53, 56 and 50 `prism_read` calls; no `run_tests`; the
   gateway's `block_done` at T60 ("6 of 8 place(s) still use `get_type_ref`") in two seeds; 194 `stall` notes across
   the family, 91% ignored overall.
5. **What remained:** the callers in `_decorators.py`, `_generate_schema.py`, `_generics.py` still use the name; 200
   scored tests fail.
6. **BASELINE_LSP:** seed 403 resolved: T31 `run_tests` 198 passed 1 failed, fixed, T34 199 passed, done accepted
   (behavioural feedback used effectively). Seed 401: 11 edits, no remaining uses, tests repeatedly 198/1 failing
   (T36, T42), unfixed: incorrect repair with feedback not effective. Seed 402: 50 reads, 3 edits: read loop.
7. **Root cause:** PRISM: discovered, not completed: a read loop without edits (agent reasoning / tool use) on a task
   that needs a semantic replacement. BASELINE_LSP: one success through test feedback, one incorrect repair, one read
   loop.
8. **Mechanisms:** semantic refactoring support (how to replace the removed behaviour) and progress forcing would
   address the PRISM runs; coverage and validation would not (both were complete).

## 4. bd-delete-08 (delete, werkzeug): BASELINE_LSP 2/3, PRISM 1/3

1. **Requirement:** remove `_get_args_for_reloading` from werkzeug/_reloader.py; update its users.
2. **Tools:** both list all 4 answer-key lines. PRISM seed 401 T1: "3 reference(s) in 2 file(s) ... 2 in test files".
3-4. **Changes (PRISM 401):** removed the function (T10), replaced the call (T12), edited the test file (T13-T14); the
   gateway "0 of 4 place(s)". T15 and T18 `run_tests`: `tests/test_serving.py: the test run produced no results`.
   BASELINE_LSP 401: same edits (T18-T23); T26 and T29: "no results (exit 124) | timeout after 600s: '..F......'"; its
   later attempt to run pytest through `run_shell` was refused (`python` is not allowed).
5. **What remained:** no use of the name; 27 scored tests fail: the replacement made the reloader test hang.
6. **Diagnostics:** the feedback was a 600-second timeout with no failing test names (degraded feedback); the done gate
   rejected done at T60 ("test file tests/test_serving.py now fails to load or run").
7. **Root cause:** incorrect repair (behaviour of the replacement), with degraded feedback; both arms alike.
8. **Mechanisms:** behavioural feedback helps only if it is informative: a per-test timeout naming the hanging test
   would have; the current run_tests already ran the right file.

## 5. bd-delete-05 (delete, packaging): both arms 0/3

1. **Requirement:** remove `_coerce_version` from src/packaging/specifiers.py; update its users.
2. **Tools:** both tools list 7 of 12 answer-key reference lines (0.583); 5 more are text-only. **The answer key
   relocates the implementation:** it renames `_ranges._coerce_version` (a different function with the same name) to
   `coerce_version` and makes specifiers.py use it.
3-4. **Changes:** all runs inlined their own parsing (e.g. BASELINE_LSP 402, T41-T48: `Version(version)` in
   try/except at each caller); PRISM 403 made no edit at all (56 `prism_read`).
5. **What remained:** 338, 6,992, 25 (baseline) and 338, 341, 0 (PRISM; 403: target still defined) scored tests fail.
6. **Diagnostics:** test runs after the edits showed the same 338 failures twice (baseline 401 T52, T59; PRISM 401
   T49, T60); baseline 402's done rejection showed an IndentationError ("File .../specifiers.py, line 766 try:").
7. **Root cause:** incorrect semantic repair (the expected replacement is a relocation, not an inline rewrite),
   feedback present but not effective; PRISM 403: read loop.
8. **Mechanisms:** behavioural feedback was present and did not lead to a fix; semantic support (what replaces the
   removed behaviour) is the gap. Interpretation: this task asks for knowledge of a sibling implementation, which no
   reference tool provides.

## 6. bd-move-02 (move, cattrs): both arms 0/3

1. **Requirement:** move `is_namedtuple` from src/cattrs/cols.py into a new module src/cattrs/cols_is_namedtuple.py;
   update every import.
2. **Tools:** both list all 7 answer-key lines. PRISM queried at T2 in every seed.
3-4. **Changes (verified, final patches):** every PRISM run and the baseline runs moved the function and updated the
   imports (derived check: 0 remaining in PRISM and in two baseline runs), and **all six wrote
   `from typing_extensions import NamedTuple` in the new module, where cols.py used `typing.NamedTuple`**.
5. **What remained:** `is_namedtuple` tests `NamedTuple in orig_bases`, an identity test; with the other `NamedTuple`
   it never matches: 6 visible tests fail (`test_annotated_override_namedtuple[True/False]` and others).
6. **Diagnostics:** PRISM 401 T30 and T36: "14 passed, 2 failed ... test_annotated_override_namedtuple"; the done gate
   rejected done at T60 ("6 tests that passed at the start now fail"). The failure persisted unchanged.
7. **Root cause:** incorrect semantic repair: the moved code's own dependency (its import of `NamedTuple`) was not
   carried faithfully; feedback present, not effective; the same mechanism in both arms.
8. **Mechanisms:** discovery of incoming references was complete; the gap is the moved code's *outgoing*
   dependencies (PRISM's graph has them: `prism_change_context` lists a function's dependencies). Interpretation: a
   move-specific check "the new module resolves every name the old code used to the same objects" would catch it.

## 7. bd-signature-07 (signature, packaging): both arms 0/3; a task/scorer artifact

1. **Requirement:** make `error` of `_ErrorCollector.error` keyword-only; update every call that passes it positionally.
2. **Tools:** both tools list 8 of 20 answer-key lines (0.4); 10 are text-only. **The answer key also rewrites 9 calls
   in noxfile.py: nox's `session.error(...)`**, another object's method that happens to be named `error`
   (`session.error(f"Invalid arguments: {e}")` becomes `session.error(error=...)`). The place check counts every
   positional `.error(...)` call (`r4/derived_checks.positional_calls`), so those 9 count.
3-4. **Changes:** BASELINE_LSP 402 changed every real call site and left nox's calls alone: its only remaining
   "places" are the 9 in noxfile.py. PRISM runs: 9 in noxfile.py plus 2 in metadata.py (calls through `collector`,
   which PRISM's graph did not resolve; the gateway ended with 0 pending).
5-6. **Diagnostics:** the done gate rejected done 7 times (PRISM) and 5 times (baseline): "11 call(s) still pass
   `error` positionally", never where.
7. **Root cause:** BASELINE_LSP 402: task/scorer artifact (arguably a correct change scored unresolved). Other runs:
   the artifact plus places not completed (baseline) or not in PRISM's list (PRISM: incomplete discovery for the
   metadata.py calls; one seed searched the text).
8. **Mechanisms:** coverage uncertainty (unresolved receivers listed as "possible") would help PRISM; no mechanism
   fixes the artifact. **Not reclassified:** both arms are 0/3, so d = 0 either way; the frozen result is unchanged.

## 8. bd-signature-05, PRISM_GW_C seed 402 (signature, cattrs): the only failed run of the task

1. **Requirement:** make `type` of `is_generic` keyword-only and update every positional call.
2. **Tools:** both list all 25 answer-key lines. Seeds 401 and 403 (PRISM) and all three BASELINE_LSP seeds resolved.
3-4. **Changes:** 35 edit calls, 21 failed (quality evaluator: 15 "not found", 5 ambiguous, 1 refused repeat), a streak
   of 9 failed edits, 14 applied; the definition was changed, 9 call sites were not.
5. **What remained:** 9 positional calls; 28 scored tests fail (calls with a now keyword-only argument raise TypeError).
6. **Diagnostics:** no `run_tests` in the whole run; the gateway still listed 10 places pending at the end.
7. **Root cause:** discovered, not completed: edit execution failures, and no behavioural feedback.
8. **Mechanisms:** behavioural feedback would have shown the TypeErrors but not fixed the edit failures; edit support
   (place-addressed edits) addresses the cause.
