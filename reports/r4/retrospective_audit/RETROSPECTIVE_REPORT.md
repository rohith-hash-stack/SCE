# PRISM breadth study: retrospective investigation (2026-12-02)

Failure attribution, behavioural feedback and baseline tool fairness, from the 192 completed runs. **Read-only:** no
frozen artifact, score, task, answer key or configuration was changed; no task was re-run; the verdict stays
**INCONCLUSIVE**. The 32 tasks and their transcripts are now development data, not held-out evidence.

**Files (this directory):** `failure_attribution.json` / `.csv` (every run, causes with evidence), `run_features.json`
(each run's reconstructed sequence and final state), `discovery_coverage.json` (each tool's reference list at the
start against the answer key), `tool_inventory.json`, `tool_usage_by_arm.csv`, `information_parity_matrix.md`,
`case_studies.md`, `architectural_recommendations.md`. **Scripts:** `harness/experiments/r4/retrospective/`
(`discovery_coverage.py`, `run_features.py`, `attribution.py`), separate from the frozen evaluator and analysis.
**Verified** = computed from the recorded artifacts; **Interpretation** = judgement. Confidence: high / medium / low.

## 1. Executive summary

- **Verified (high):** most failures were not discovery failures. Of 53 unresolved runs:
  - **28 (53%)** left places the agent had seen;
  - **19 (36%)** changed the right places with the wrong behaviour;
  - **5 (9%)** missed places the agent had no evidence of, all of them PRISM_GW_C;
  - **1** is a task/scorer artifact.
- **Verified (high):** BASELINE_LSP barely used its IDE tools:
  - `find_references` in 23 of 96 runs; `semantic_search` and `ast_search` never; the shell 3 times.
  - It worked by `grep` (849 calls) and reading files.
  - Its `find_references` would have listed 84-100% of each rename's places (PRISM's list: 100%), so the rename gap
    is not mainly a tool-coverage gap.
  - PRISM_GW_C used its reference tool in 91 of 96 runs, after the gateway prompted it to in 86.
- **Verified (high):** PRISM-specific failure mechanisms exist:
  - PRISM's graph misses calls through `self` in subclasses (bd-delete-07) and through untyped receivers
    (bd-signature-07).
  - PRISM agents treated its list as complete: they searched the text only when the harness's done gate contradicted
    them (bd-signature-03).
- **Verified (high):** behavioural feedback existed in both arms and was often not acted upon.
  - Of runs whose tests showed failures, half the baseline runs and fewer than half the PRISM runs later reached a
    clean test run.
  - In 18 unresolved runs the failures were shown and left unfixed.
  - In 7, the failing test was hidden from the agent.
- **Verified (high):** validation-aware completion largely exists already: the neutral done gate rejected 44 `done`
  calls. Only 4 unresolved runs were accepted, all on a test the hidden scoring patch rewrites.
- **Verified (high), fairness:** the comparison is internally symmetric in its infrastructure, but the treatment is a
  bundle. It bundles PRISM's graph with proactive guidance and with generic edit safety (`block_syntax`, PRISM only).
  - The baseline's shell could in principle read upstream history on the 8 deletion tasks; it never did.
  - Both arms received a scoring-aligned completeness count from the done gate, which ordinary agents do not have.
- **Verified (high):** one task-definition defect: bd-signature-07's answer key rewrites 9 unrelated `session.error`
  calls, and its check counts them. Both arms are 0/3 on it, so the frozen result is unaffected.
- **Interpretation (medium):** the largest addressable gaps are:
  - **execution:** edit mechanics and read loops, in both arms;
  - **semantic repair:** moves' outgoing dependencies, deletions' replacements;
  - **PRISM coverage honesty.**

  More discovery would not close them. Automatic test runs alone address a minority.

## 2. Existing experiment status and frozen decision

- **Runs:** 192 of 192 scored on the pinned code (`394b44f3`) and configuration (`a8740998`), Python 3.12.13.
- **Frozen primary:** mean d +0.115, 95% CI [−0.010, +0.250]: **INCONCLUSIVE**
  (`reports/r4/breadth_main_analysis/REPORT.md`).
- **Resolved:** BASELINE_LSP 64/96, PRISM_GW_C 75/96.
- **Unresolved:** 32 and 21.
- **Tied tasks:** 21 of 32 tasks have d = 0.

Nothing below changes these.

## 3. Failure attribution methodology

1. **Final state, rebuilt per run** (`run_features.py`): parent + recorded start and final patches, both tree hashes
   checked (192/192). The derived check's per-file counts are recomputed with `r4/derived_checks.measure`. They
   equal every score file's `remaining` once the test files the scorer restores are excluded (192/192 agree).
2. **Discovery coverage per task** (`discovery_coverage.py`):
   - **Answer-key lines:** the start-side lines the answer key changes that contain the target's name.
   - **BASELINE_LSP's list:** the arm's own `find_references` re-run read-only on the rebuilt start state at the
     target's definition (jedi 0.19.2, as in the runs).
   - **PRISM's list:** the gateway's recorded `start_places` (identical across seeds).
   - **Text:** `git grep -nw`.
3. **Sequence per run:** tools by turn, reference queries about the target, text searches for the name, applied and
   failed edits, every `run_tests` with counts and failing names, every `done` and who decided it, gateway events.
   **Limitation:** the turn logs keep the first 300 characters of each output, so what an agent saw beyond that is
   inferred from the tool's full answer at the start, not read from the log.
4. **Attribution rules** (`attribution.py` docstring), multi-label, with a precedence for one primary cause:
   - **Places-left rules:** places left with no evidence the agent knew of them → incomplete discovery; places left
     that the agent's tool or gateway had shown → discovered, not completed.
   - **Repair and feedback rules:** no places left but tests failing or definition wrong → incorrect repair; plus
     feedback, completion and tool-use flags.
   - **Manual judgements:** two look-alike files are set apart as artifacts (with evidence), and 3 runs are
     classified by hand (bd-delete-07 PRISM) with transcript evidence.
   - **Confidence:** high for the rule outputs; medium for the discovery versus not-completed boundary in baseline
     runs, where "the agent saw it" rests on its text searches covering the name.

## 4. Dependency discovery completeness

**What each tool could show at the start** (verified, high; `discovery_coverage.json`):

| Family | Answer-key reference lines | BASELINE_LSP `find_references` recall | PRISM recall | Text recall |
|---|---|---|---|---|
| Renames (8 tasks) | 170 | 84-100% (misses 1-3 per task: module-qualified or string uses) | 100% | 100% |
| Signature (8) | 105 | 40-100% (bd-signature-03 70%, -07 40%, -08 50%) | 10-100% (bd-signature-03 10%, -02 71%, -07 40%) | 100% |
| Move (8) | 40 | 100% | 100% | 100% |
| Delete (8) | 53 | 12.5-100% (bd-delete-03 12.5%, -05 58%, -10 73%) | 12.5-100% (same, plus bd-delete-07 67%) | 100% |

**What the agents did** (verified, high; `tool_usage_by_arm.csv`):
- **BASELINE_LSP** asked `find_references` about the target in 14 of 96 runs (renames 6/24, signature 0/24, move
  1/24, delete 7/24) and searched the text for the name in most runs.
- **PRISM_GW_C** asked in 88 of 96 (renames 24/24, signature 18/24, move 24/24, delete 22/24), usually at turn 2,
  after the gateway's `suggest_tool`.

**Incomplete discovery as a cause (verified, high):** 0 baseline runs, 5 PRISM runs:
- **bd-delete-07** (all 3 seeds): PRISM's graph did not list `self._parse_partition_bound_values()` in Doris's
  subclass (doris.py:124). The agent made no text search, and the gateway reported "0 of 2 place(s)".
- **bd-signature-07** (2 seeds): calls through `collector` in metadata.py:904/918. They were not in PRISM's list but
  were in the baseline's.

**Treated as exhaustive (verified, medium-high):**
- **bd-signature-03:** PRISM's starting list held 1 of 10 places. All three PRISM runs called `done` at T14 after
  working from it. The done gate answered "7 call(s) still pass `tz` positionally", and the agents' first text
  searches came at T15. All three then resolved.
- **bd-delete-07:** nothing contradicted the list, so nobody searched.

**Incorrect or irrelevant locations:**
- PRISM's lists contain few non-answer-key lines: 15 of the 342 lines listed. BASELINE_LSP's lists contain 86 of 409,
  mostly call sites on move tasks that need no change, since only the import line changes.
- Look-alikes are handled by its gateway (no `block_lookalike` fired in this study).
- Ambiguity was visible in bd-signature-07, where the *answer key* itself treated a look-alike as a place.

## 5. Behavioural feedback effectiveness

All verified, high (`run_features.json`):

| | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| Runs that never ran tests | 10 (7 unresolved) | 7 (7 unresolved) |
| Runs with a test run after the last edit | 74 | 86 |
| Runs whose tests showed failures | 40 | 19 |
| … of which a later test run was clean | 20 | 8 |
| … of which the run resolved | 20 | 11 |
| … with an identical failing result repeated | 9 | 11 |
| Unresolved, failing tests, no test after the last edit | 10 | 5 |
| Unresolved, failures shown after the last edit and not fixed | 11 | 7 |
| … where the feedback was only timeouts / no results | 4 | 2 |
| Unresolved where the failing test was hidden from the agent | 4 | 3 |

Classifying the failing tests:
- **Directly caused by the target modification (verified):** bd-move-02 (identity of `NamedTuple`), bd-delete-05
  (inlined parsing), bd-signature-05/402 (positional calls to a now keyword-only parameter).
- **Indirectly exposed:** bd-delete-08 (the replacement makes the reloader test hang).
- **Pre-existing:** none among scored tests. The admission gate required the answer key to pass every scored test
  in the pinned environment, and 160/160 admission dry runs reproduced it.
- **Environment:** none (0 infrastructure deaths).
- **Unrelated:** the bd-signature-07 artifact.

**Interpretation (medium):** feedback was available to both arms through `run_tests`, and the done gate's own
messages repeated it. The shortfall is mostly in diagnosing and acting on failures, not in receiving them. A
mechanism that only runs more tests would have changed at most the 15 "no test after the last edit" runs, and not
the 7 with hidden failures.

## 6. Premature completion and validation

All verified, high:
- **`done` decisions:** 132 accepted, 44 rejected by the done gate, 5 blocked by PRISM's gateway.
- **Runs with at least one rejected or blocked `done`:** BASELINE_LSP 23, PRISM_GW_C 19. Attempts to finish early
  were common, and the harness caught them.
- **Accepted while unresolved:** 4 runs (bd-delete-07: PRISM 401/402/403, BASELINE_LSP 401). In each, the agent's
  visible tests passed. The only failing scored test is the hidden scoring patch's rewritten
  `TestStarrocks::test_partition`, which the agent could not run.
- **Accepted with no test run after the last edit:** 2 runs (both BASELINE_LSP, both resolved).
- **Turn cap:** 60 runs (38 / 22). 49 of the 53 unresolved runs ended there.

**bd-delete-07** in detail: case study 2 and section 4.

## 7. Repair correctness versus discovery correctness

Primary cause per unresolved run (unique runs; verified, high for the rules, medium at the discovered/not-completed
boundary):

| Family | BASELINE_LSP unresolved | PRISM_GW_C unresolved |
|---|---|---|
| Renames | 15: 14 discovered-not-completed, 1 incorrect repair | 3: discovered-not-completed |
| Signature | 3: 2 discovered-not-completed, 1 artifact | 4: 2 incomplete discovery, 2 discovered-not-completed |
| Move | 5: 4 incorrect repair, 1 discovered-not-completed | 3: incorrect repair |
| Delete | 9: 7 incorrect repair, 2 discovered-not-completed | 11: 4 discovered-not-completed, 4 incorrect repair, 3 incomplete discovery |

**Contributing causes (observations):**

| Cause | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| Tool-use failures (≥10 failed edits, failed-edit streaks ≥5, ≥5 repeated calls refused, read loops) | 23 | 16 |
| Feedback not effective | 11 | 7 |
| Missing feedback | 10 | 5 |
| Premature done attempts | 19 | 13 |

**Semantic patterns (verified, from the case studies):**
- **Move:** the moved code's own import was changed (`typing_extensions.NamedTuple` for `typing.NamedTuple`), and
  an identity test then fails. This happened in all 6 bd-move-02 runs, in both arms.
- **Deletions that need a replacement rather than a removal:**
  - bd-delete-05: the answer key relocates the implementation.
  - bd-delete-01: the answer key inlines the function's logic into its callers.
  - bd-delete-08: the replacement makes a test hang.
- **Signature changes with untyped receivers:** bd-signature-07.
- **Re-exports and module-qualified uses:** p3-hidden-12's `aiohttp.ClientPayloadError` in tests.

## 8. Detailed case studies

See `case_studies.md`: p3-hidden-12, bd-delete-07, -01, -08, -05, bd-move-02, bd-signature-07, and bd-signature-05
seed 402. Each case covers the requirement, the tools' answers, the changes, what remained, the evidence, the root
cause, and whether the proposed mechanisms would have helped.

## 9. BASELINE_LSP tool inventory

From the implementation (`tool_inventory.json`), verified, high:

| Tool | Implementation | Calls (runs) |
|---|---|---|
| Shared: `read_file`, `list_dir`, `grep`, `edit_file`, `run_tests`, `done` | `harness/experiments/r3/shared_tools.py` `SharedTools` | `read_file` 1,010 (96), `grep` 849 (96), `edit_file` 1,658 (96), `run_tests` 162 (86), `done` 84 (79) |
| `find_references` | `harness/experiments/r3/lsp_tools.py` `LspReferences.find_references` (jedi `get_references`) | 26 (23) |
| `semantic_search` | `harness/experiments/r3/baseline_tools.py` (lexical BM25 over code chunks, though its description says "by meaning") | 0 |
| `ast_search` | `baseline_tools.py` (ast-grep) | 0 |
| `run_shell` | `baseline_tools.py`, read-only allow-list including `git log/show/blame`, no python | 3 (2), all refused |

Harness mechanisms the baseline shares with PRISM:
- the done gate (`harness/experiments/r4/done_gate.py`);
- the progress ledger (`r4/progress_ledger.py`);
- the parse-only edit warning and first-error summary (`r3/feedback.py`);
- the edit guards and whitespace fix;
- the repeated-call refusal (`r3/loop.py`).

## 10. PRISM arm tool inventory

- **Shared tools**, plus PRISM's nine tools (`harness/experiments/r3/tools.py` `ToolLayer`). Most used:
  - `prism_find_references`: 101 calls (91 runs);
  - `prism_read`: 922 calls (51 runs);
  - `prism_change_context`: 51 calls (51 runs);
  - `prism_read_code`: 48 calls (44 runs).
- **PRISM's gateway** (`src/prism/gateway/gateway.py` `Gateway`, built in `r3/runner.py` for the GW arms only):

  | Intervention | Count | Outcome |
  |---|---|---|
  | `worklist` | 1,045 | 899 followed |
  | `stall` | 282 | 257 ignored |
  | `suggest_tool` | 98 | 85 followed |
  | `exact_fix` | 54 | 41 ignored |
  | `block_syntax` | 19 | 18 edits prevented |
  | `block_done` | 5 | 5 prevented |
  | `search_augment` | 5 | — |

- **The start-state snapshot** on deletion tasks (`prism.history`).
- **No shell.**

## 11. Real-world coding-agent representativeness

Classified per tool in `tool_inventory.json`, categories 1-5. In summary:

| Category | Tools and mechanisms |
|---|---|
| 1. Common in terminal agents | read, list, grep, edit, run tests. Real terminal agents run arbitrary commands, which both arms here lack. |
| 2. Common in IDE agents | codebase search; here `semantic_search` is BM25, not embeddings |
| 3. Specialized IDE integration exposed directly | `find_references` (jedi), `ast_search` (ast-grep) |
| 4. Custom to the harness (both arms) | whitespace edit fix, `occurrence`, structured test summaries, repeated-call refusal, progress ledger |
| 4. Custom, PRISM only | PRISM's tools and gateway |
| 5. Research instrumentation that influences decisions | the done gate's derived-check messages, a count-level view of the scorer's static criterion (both arms) |

**Missing from both arms**, though common in IDE agents:
- language-server diagnostics (name and type errors);
- go to definition and workspace symbols as tools;
- a general terminal.

## 12. Experimental information and capability parity

See `information_parity_matrix.md`. Its main points (verified, high):
1. **Identical:** the system prompt except the tool list, limits, the done gate, the ledger, and feedback.
2. **PRISM_GW_C additionally received** unrequested guidance (worklists, stall notes, suggest_tool) and generic edit
   safety (`block_syntax`). PRISM's 0 new syntax errors against the baseline's 9 may partly reflect `block_syntax`.
3. **BASELINE_LSP additionally had** four IDE-style tools (one used) and a read-only shell with repository-history
   access, a leakage channel on the 8 deletion tasks mined from upstream commits. It was never used: 0 `git` calls.
4. **Neither arm saw** hidden tests or answer keys.

## 13. Internal fairness assessment

**Verdict (medium-high confidence):** internally fair for the question it pre-registered, "PRISM_GW_C against
BASELINE_LSP", with three qualifications:
- **The treatment is a bundle.** The result cannot be attributed to graph intelligence alone: proactive guidance to
  use a reference tool and worklists are part of it, and the baseline, unprompted, rarely used its own reference
  tool.
- **`block_syntax` is a generic safety feature** given only to PRISM, and is a potential confounder for edit
  outcomes and quality findings.
- **The baseline's history-access channel** is a potential fairness violation in principle, not realized.

No actual fairness violation that changed a run was found.

## 14. External validity assessment

**Verdict (medium):**
- **As a capability set,** BASELINE_LSP approximates an "IDE-lite" agent: references and searches, but no
  diagnostics, no go-to-definition, and no general terminal.
- **As a workflow,** it behaved like the *basic* configuration (grep, read, edit, test). Whether real IDE agents use
  reference search more often is **unknown** from this data.
- **Both arms got harness supports ordinary agents lack:** a done gate that reports how many required changes remain,
  a progress ledger, and edit auto-fixes. These likely raised both arms' resolution rates.
- **Supported claim:** "with this harness and this model, PRISM_GW_C's bundle against an LSP-equipped but mostly
  grep-using baseline".
- **Not supported:**
  - "PRISM's graph beats an IDE agent that uses its language server";
  - "PRISM improves real-world agents without a completeness oracle";
  - any claim about graph quality separate from guidance.

## 15. Architectural gap analysis

Details in `architectural_recommendations.md`. In short (interpretation, medium):

| Gap | Size | Evidence |
|---|---|---|
| Execution | largest (28 of 53 unresolved runs) | edits on known places fail; agents loop on reads; stall notes are ignored |
| Semantic repair | second (19 runs) | moves' outgoing dependencies; deletion replacements |
| PRISM coverage honesty | specific (5 runs plus the sig-03 pattern) | lists treated as complete; uncertainty not reported |
| Behavioural feedback | a minority | feedback was mostly present; the agents did not act on it |
| Validation-aware completion | mostly in place already | the remaining gap is hidden behaviour |

## 16. Component responsibility recommendations

| Owner | Responsibilities |
|---|---|
| **Neutral harness, both arms** | test running and reporting; per-test timeouts that name the hanging test; a post-edit test requirement at `done`; edit robustness; syntax safety. Either move `block_syntax` here or declare it treatment. |
| **PRISM graph and tools** | report unresolved calls (self-calls in subclasses, untyped receivers) as uncertain candidates; give moves their outgoing dependencies; give deletions the callers' expectations |
| **PRISM gateway** | never signal completeness while candidates are unresolved; guidance from the graph only |
| **BASELINE_LSP** | if external validity matters, add diagnostics and definitions; consider a neutral nudge to use the reference tool |

The harness must not use PRISM's graph for the baseline, name places, show hidden tests or answer keys, or expose
future history.

## 17. Future research recommendations

For planning only; each needs separate approval.
1. **Separate graph from guidance:** add an arm with the baseline's tools and the same neutral guidance (a
   reference-tool nudge and a pending-count worklist from its own `find_references`), or a PRISM arm without the
   gateway.
2. **Audit task validity before any confirmatory use:**
   - answer keys that change look-alikes (bd-signature-07);
   - deletion tasks whose answer is a relocation or inlining (bd-delete-05, -01): decide whether they measure
     refactoring or design recall;
   - hidden scoring patches that rewrite visible tests (bd-delete-07, p3-hidden-11): the agent cannot observe them.
3. **Close the history leak:** a start-state-only clone, or no git history in the shell.
4. **Measure execution support as its own question:** edit primitives and progress forcing, given to both arms.
5. **Decide whether the done gate's derived-check oracle stays.** It is good for measurement and unrealistic for
   external validity. Consider reporting both conditions.
6. **Calibrate difficulty** (21 of 32 tasks tied).
7. **Only then design** a confirmatory study on fresh held-out tasks.

## 18. Limitations and unresolved questions

- **Output heads:** turn logs keep 300 characters of each output, so "what the agent saw" is reconstructed from each
  tool's full answer at the start and from its queries. Places that appeared later (after edits) are not covered.
- **Delete tasks** have no derived check. Their remaining references are word counts with one documented look-alike
  exclusion, so the attribution for deletions leans on the case studies.
- **Granularity:** file-level matching for remaining places against tool lists. Line-level matching was used where
  needed (bd-signature-07, bd-delete-07).
- **Hand judgements:** the attribution precedence and the manual judgements; three runs were classified by hand, with
  evidence.
- **Scope:** one model, 32 tasks, 3 seeds. Case studies are illustrative.
- **Unknowns:**
  - whether real IDE agents use reference search more than this baseline did;
  - how much the shared done gate inflated both arms' rates;
  - whether `block_syntax` changed any resolution (only the move tasks saw it; PRISM resolved 21/24 moves, the
    baseline 19/24).

## Answers to the ten questions

1. **Unresolved runs primarily caused by incomplete discovery:** 5 of 53 (9.4%). BASELINE_LSP 0 of 32; PRISM_GW_C 5
   of 21 (23.8%). High confidence.
2. **Primarily caused by incorrect semantic repair:** 19 of 53 (35.8%). BASELINE_LSP 12 of 32 (37.5%); PRISM_GW_C 7 of
   21 (33.3%). In addition, 28 (52.8%) were discovered but not completed. High confidence for the rules; medium at the
   discovered/not-completed boundary for baseline runs.
3. **How often test feedback failed to influence behaviour:**
   - Of runs whose tests showed failures, no later clean run in 20 of 40 baseline runs (50%) and 11 of 19 PRISM runs
     (58%).
   - Identical failing results were repeated in 9 and 11 runs.
   - Among unresolved runs, failures were shown after the last edit and left unfixed in 11 baseline and 7 PRISM runs.

   High confidence.
4. **`done` without adequate post-edit validation:**
   - accepted with no test after the last edit: 2 of 132 accepted (both baseline, both resolved);
   - accepted while unresolved: 4, all on a hidden test version;
   - attempted and rejected or blocked: in 23 baseline and 19 PRISM runs.

   High confidence.
5. **Did PRISM agents treat graph reference lists as exhaustive?** Largely yes:
   - PRISM agents searched the text in 14 runs (`grep`) and 6 (`prism_search`);
   - where the list was incomplete they searched only after the done gate contradicted them (bd-signature-03,
     bd-signature-02);
   - they did not search when nothing contradicted the list (bd-delete-07, 3 of 3 runs accepted).

   Medium-high confidence.
6. **Does BASELINE_LSP have custom tools or capabilities that ordinary agents lack?**
   - No capability beyond an IDE-assisted agent, except harness supports both arms share (the done gate's
     completeness counts, the ledger, edit auto-fixes).
   - One latent channel: read access to upstream history on the deletion tasks (unused).
   - Its tools are custom wrappers over standard IDE capabilities, and its shell is more restricted than ordinary.

   High confidence.
7. **Is the baseline a fair representation of an IDE/LSP-assisted agent?**
   - Its toolset, partly: it lacks diagnostics and go-to-definition.
   - Its behaviour, no: it acted as a grep-based agent, using `find_references` in 23 of 96 runs. Real-world usage
     rates are unknown.

   Medium confidence.
8. **Is the experiment internally fair despite the tool differences?** Yes, for the bundle comparison it
   pre-registered. The infrastructure is symmetric, and the differences are intentional treatment. However, guidance
   and `block_syntax` confound any attribution to graph intelligence, and the baseline's history channel should be
   closed. Medium-high confidence.
9. **Which proposed improvements address verified failure mechanisms?**
   - **Coverage uncertainty:** yes (PRISM's 5 discovery failures and the sig-03 pattern).
   - **Semantic refactoring support:** yes (19 incorrect repairs; moves' outgoing dependencies; deletion
     replacements).
   - **Behavioural feedback:** partly (15 runs without post-edit tests; not the 18 where feedback was ignored, nor
     the 7 with hidden failures).
   - **Validation-aware completion:** mostly already present.
   - **Not in the original list but best supported:** execution support (edit robustness, progress forcing), for 28
     runs.

   Medium confidence.
10. **What to investigate before designing the next confirmatory study:**
    - separate graph from guidance;
    - audit task validity: look-alike answer keys, relocation-style deletions, hidden rewrites of visible tests;
    - close the history leak;
    - decide the fate of the done gate's oracle and of `block_syntax`;
    - measure execution support on its own;
    - calibrate difficulty.

**Recommendation for the next planning stage:** treat the breadth result as evidence about a bundle, not about graph
intelligence. The next step is a design review of the four questions above, separating graph from guidance and
auditing task validity first. It should precede any new PRISM architecture or confirmatory experiment. All
implementation and experiment decisions remain for separate approval.
