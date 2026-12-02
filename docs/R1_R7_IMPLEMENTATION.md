# R1–R7 implementation: execution recovery, dependency intelligence, neutral validation, measurement

This implements the seven recommendations of the R1–R7 investigation (`PRISM_R1_R7_INVESTIGATION.md`, delivered
2026-12-02) in the approved order. **Nothing here claims better resolution:** no agent was run and no experiment was
started. Any such claim needs a separately approved experiment. The breadth study is frozen; its verdict stays
**INCONCLUSIVE**.

## 1. Boundaries (unchanged, enforced)

| Component | Owns | Never |
|---|---|---|
| Harness (`harness/experiments/r3`, `r4`) | the run loop, the edit tools, loop handling, test runs, neutral validation, recovery state | choose an edit's content, use PRISM's graph for a neutral check |
| PRISM graph (`src/prism/graph`) | indexing, references (resolved / possible), known discovery limits | write a source file |
| PRISM gateway (`src/prism/gateway`) | PRISM-specific worklists, uncertainty reporting, blocks, intervention records | edit a file; `exact_fix` stays a suggestion |
| Agent | every decision and every source-code edit (`edit_file`, `edit_lines`) | |
| Validation (`r4/done_gate.py`, `r4/binding_check.py`) | syntax, tests, the task's checks, bindings, at `done` | repair anything |

Tests enforce these rules:
- `tests/test_r1_r7_integration.py::test_no_prism_code_path_writes_source_files`: the gateway writes no file, and the
  graph writes only PRISM's own `.prism/` state;
- the integrated lifecycle test, which checks that every change in the tree came from an agent edit call;
- the BASELINE_LSP parity test.

**Automatic source-code repair is not part of this architecture.**

## 2. Harness versions and experimental fairness

`harness/experiments/r3/harness_version.py` holds every shared-harness switch.

**Version 1** (the default) is the breadth study's harness. Every switch is off, and a version-1 run behaves exactly
as before; the existing suites (`test_poc2_guards`, `test_phase2_feedback`, `test_prism_gateway`, …) pass unchanged.
The frozen study itself ran at commit `394b44f3` with the flags recorded in its `environment.jsonl`, and remains
reproducible from there.

**Version 2** is selected with `runner.py --harness-version 2` (or `run_task(harness_version=2)`).

| Change | Classification | Version 2 | Arms |
|---|---|---|---|
| R1 refusal consistency and recovery note | shared harness | on | all, identically |
| R4 timeout feedback | shared harness | on | all |
| R5 edit feedback and `edit_lines` | shared harness | on | all (same tool list) |
| R3 binding check at done | shared neutral validation (no PRISM code) | on | all |
| Git history closed in `run_shell` | fairness | on | BASELINE_LSP (the only arm with `run_shell`) |
| R2 uncertainty wording; no `stall` on refusals | PRISM gateway | on | gateway arms only (PRISM_GW*) |
| R7 nested classes | PRISM graph | the graph itself (index schema 13) | PRISM arms (BASELINE_LSP never reads PRISM's graph) |
| R6 L1–L4 measurement | measurement only | offline | — |

**Arm definitions.**
- BASELINE_LSP gets the shared harness and its own tools; never PRISM's references, possible references, limits or
  gateway text (tested).
- PRISM_LSP gets PRISM's tools (including R7's graph and the reasons and limits in `prism_find_references`'
  answer) and no gateway.
- PRISM_GW* get the gateway in addition.

**Comparability.** Results from harness version 2 are not equivalent to the breadth study's and must not be pooled
with them. In particular:
- the R3 binding check can turn some runs that the breadth scorer counted as resolved into challenged ones (3 of the
  48 recorded move runs would have been challenged);
- R7 changes what PRISM resolves.

## 3. R1 — execution recovery (shared harness)

### The defect (verified in the investigation)

The loop breaker refused a third identical call with "Its answer is in your history", while history compaction had
removed that answer:
- a repeated `grep` was replaced by a pointer to the refusal;
- a read older than 6 outputs was summarised as "Read it again".

### Refusal consistency (`refusal_consistency`)

- `feedback.Repeats.refusal_with_answer`: the first refusal of a refusal episode repeats the answer once.
- `feedback.Repeats.refusal_pointing`: later refusals in the episode point to that turn.
- `compaction.compact(pinned=True)` keeps the answer a refusal points to (`compaction.pinned_outputs`) whole, and a
  bare refusal no longer counts as a "later run" of a search.
- `AgentRun.window` stubs pinned outputs last.

Identical-answer detection and the refusal itself are unchanged. The gateway's `stall` note no longer fires on
refusals (`Gateway(stall_on_refusal=False)`); its 5-calls-without-an-edit rule stays.

### Recovery note (`recovery_note`; `harness/experiments/r3/recovery.py`)

| Term | Definition |
|---|---|
| progress | an applied edit, or an answer not seen before in the run (by hash). A refusal is never progress. |
| no-progress episode | `NO_PROGRESS_CALLS` = 6 calls in a row without progress, or a refusal episode reaching `RECOVERY_REFUSALS` = 2 refusals |
| recovery | progress within `RECOVERY_WINDOW` = 4 calls after the episode's note |
| novel-output share | non-edit calls with a new answer ÷ non-edit calls |
| refusal episode length | refusals of one call with no different answer between |
| repeated calls after refusal | a refusal whose previous call was a refusal of the same call |

**Thresholds and their rationale** (`harness_version.py`):
- 6 equals compaction's `KEEP_RECENT`: after six calls without anything new, every full output in the prompt predates
  the episode.
- In the breadth study, the novel-output share was 0.77–0.79 in resolved runs and 0.52–0.59 in unresolved runs.
- The window of 4 is the gateway's `WINDOW` (3) plus one call, to allow a read before an edit.

**What the note does and does not do.** It is appended once per episode. It names the kinds of action the tools offer:

> edit (`edit_file`/`edit_lines`), run the tests, read a different part or file, search for something else, or `done`

It never names a file, a line, a place or a replacement, never chooses, and blocks nothing. Identical calls stay
refused, and investigation that keeps finding new answers is never interrupted (tested).

**Where the metrics are recorded:**
- per turn: `recovery_note`, `reshow`;
- per run: `summary["recovery"]` (episodes, notes, recovered, novel-output share, refusal-episode lengths, refusals
  after refusals, thresholds).

**No new limit:** the 60-turn cap, token budget and `stuck_done` are unchanged.

## 4. R7 — nested classes (PRISM graph)

### Root cause (verified)

All of it was in `src/prism/graph/concrete_builder.py`:
1. Nested classes were named by the nearest class only.
2. Nested classes were registered as kind "method", so `_is_known_class` failed and no EXTENDS edge was ever added.
3. An unresolved `self.m()` returned a guessed `Class.m`.
4. That guess became a confident CALLS edge to a node that does not exist.

### Changes (Python only)

- **Full-path names** (`_register_definition`, `_python_class_path`): a Python class nested directly in class bodies
  is named `mod.Outer.Inner`, and its members `mod.Outer.Inner.m`. The path stops at a function: a class local to a
  function keeps its flat name, as before.
- **Kind and inheritance:** such a class is registered with kind `class`, so `_link_python_bases` and the existing
  MRO machinery link it. Same-named nested classes in one module (`One.Meta`, `Two.Meta`) are now distinct; they no
  longer share an owner with `#N` suffixes, and nested classes are no longer OVERRIDES of each other.
- **Attribute definitions** (`_collect_attribute_definitions`) use the class's registered name.
- **No phantom edges:**
  - An unresolved Python `self.m()` (`_resolve_segments`) no longer returns a guessed name. `_link_unresolved_self_call`
    links only possible targets, as `TENTATIVE_CALL` edges with a `reason`.
  - Subclass definitions (Fix E, `reason="defined only in subclasses"`) are linked as before.
  - If the class's known hierarchy has an unresolved base, same-named repository methods are linked through the
    existing name-match fallback, with a reason naming the class and its unresolved base.
  - If the hierarchy has an external base (`Exception`, `http.client.HTTPConnection`) and no unresolved one, the method
    is inherited from outside the repository. The call keeps its previous edge to the external node `Class.m` (marked
    `external=True`), which the offline summaries resolve through the base's headers. This is not a guess inside the
    repository, and it is unchanged from before R7.
  - Otherwise (every base resolved inside the repository and none defines it), only subclass hooks are linked.
- **Unresolved bases as limits:** a base the repository defines (or a name nothing binds) that does not resolve to a
  known class is recorded on the class node as `unresolved_bases`. External bases (`Exception`, `typing.NamedTuple`)
  are not limits.

Other languages are unchanged (Java/C#/TS inner classes are deferred; see section 11).

### Validation

- **Tests:** `tests/test_r7_nested_classes.py` covers nested inheritance, multi-level nesting, attribute-qualified
  bases, flat controls, same-named nested classes, unresolved bases, unresolved `self.m()`, tentative classification,
  no phantom confident edges, Fix E, and legacy names.
- **Offline replay** (no agent) on `bd-delete-07`'s start state:
  - PRISM's resolved references to `MySQL.Parser._parse_partition_bound_values` now include `doris.py:124` (2 rows,
    up from 1);
  - methods under a non-existent owner fell from 1,514 to 7 (classes defined inside test functions);
  - calls from nested-class methods to phantom targets fell from 1,586 to 0.

### Identity migration

| Before (index schema ≤ 12) | From R7 (schema 13) |
|---|---|
| `pkg.mod.Inner.m` (a member of `Outer.Inner`) | `pkg.mod.Outer.Inner.m` |
| `pkg.mod.Outer.Inner`, kind `method` | `pkg.mod.Outer.Inner`, kind `class` |
| same-named nested classes merged (`pkg.mod.Meta.m`, `#2`) | `pkg.mod.One.Meta.m`, `pkg.mod.Two.Meta.m` |

- **Caches:** the index cache schema is now 13 (`prism/runtime/index_cache.py`), so no cached index with old names is
  reused.
- **Compatibility:** `prism/graph/legacy_names.py` maps a pre-R7 nested-member name to its current name when exactly
  one symbol matches. It is used by symbol resolution (`prism/mcp/server._resolve_seed_or_raise`) only after an exact
  lookup failed, and never guesses between several matches.
- **Historical records are not rewritten.** Frozen breadth artifacts, historical task files and ground truth keep the
  names they were recorded with; for example, the breadth study's gateway records name
  `sqlglot.dialects.mysql.Parser._parse_partition_bound_values`. Re-running PRISM on them yields the new names; the
  legacy resolver bridges single matches.
- **Tests:** the graph, golden, reference and history suites pass unchanged. One historical recording depends on the
  old representation: `harness/experiments/query_to_evidence/nlq/fixtures/lexical_recorded.json`, an earlier study's
  lexical probe over Django.
  - R7 changes that probe's chunk pool (19,868 → 19,867) and the tie order in a few top-10 lists.
  - The recording is left unchanged and stays available for audit; it is reproducible at commit `e01b64bc`.
  - Its reproduction test (`tests/test_nlq_p0.py::test_lexical_search_reproduces_the_recorded_probe_output`) is
    marked `xfail(strict=True)` with this reason, by the user's decision. No legacy naming mode was added, and the
    probe was not regenerated.

## 5. R2 — uncertainty through the gateway (PRISM-specific)

### Data model

`harness/experiments/r3/tools.py::reference_places` returns, as before, `rows` (resolved) and `possible`, plus:
- `possible_reasons` (`(file, line) -> reason`): the edge's `reason` (R7), or "receiver type unknown; matched by name";
- `limits`: `discovery_limits(builder, target)`, unresolved bases in the target's own class hierarchy.

`prism_find_references` prints a reason only when the graph recorded one, and prints the limits.

### Gateway (`Gateway(uncertainty=True)`; harness version 2's gateway arms)

There are three categories:
1. **Resolved places**: counted as before, worded "N of M resolved place(s)".
2. **Possible references**: listed with location and reason (at most 8, ranked: the target's file, production, tests).
   - They are never counted as places and never declared resolved.
   - An edit marks one "changed", and the message says an edit does not confirm it.
   - They are followed through edits by line mapping.
3. **Known discovery limits**: listed.

With neither (2) nor (3), the gateway still says its places are the references PRISM resolved, "not a proof that
nothing else uses it". This appears in worklists and in the done block. Each intervention records `possible_open`,
`possible_edited` and `limits` for measurement.

**Completion logic is unchanged.** `block_done` still depends only on resolved places and look-alikes. Possible
references never block, and never make completion look exhaustive.

## 6. R4 — test timeout feedback (shared harness)

### The defect (verified)

On a timeout the runner kept 500 characters of stdout, dropped stderr, and named no test (`pytest -q`, no JUnit XML).

### Changes (`timeout_feedback`)

- `jsbuild._run(keep_stderr=True)` keeps the end of stderr on a timeout. By default it is dropped, as before.
- `pybuild.PyEnv.run_test` loads a tiny local plugin (`pytest_plugins/r3_running_test.py`, the standard
  `pytest_runtest_logstart` hook, no dependency) that records the running test's id, and sets pytest's built-in
  `faulthandler_timeout` to `FAULTHANDLER_SECONDS` (120 s, a fifth of the 600 s file timeout).
- `faulthandler_timeout` is used only where `pytest --version` is at least 5.0 (checked once per environment).
- **Version check:** environments install unpinned `pytest` with `--exclude-newer <commit date>` (`pybuild.py:150`).
  All 22 task commits date from 2025-01 or later, so their pytest is 8.3 or newer (the uv cache holds 8.3.4–9.2.0).
  **No new dependency is installed**; pytest-timeout is not needed.
- `pybuild.timeout_stack` keeps the repository's own frames from the last faulthandler dump, innermost last, at most
  12 lines.
- `SharedTools._run_tests` reports, keeping the first line's format:
  > `<file>: the test run produced no results (exit 124): it was stopped after 600s while running `<test id>``
  >
  > where that test was (innermost last): …

- Normal runs: output, parsing and counts are unchanged (tested). The marker file is removed after every run.

## 7. R5 — edit reliability (shared harness)

### Failure categories (`edit_feedback`)

Each failure category's message starts as before:
- **`[stale]`**: `old` was in this file earlier in the run, before a later edit changed it;
- **`[not contiguous]`**: every line exists, but not as one block;
- **`[differs]`**: the first k lines match file lines a–b, then line k+1 differs at character c (both texts quoted);
  otherwise, the closest lines;
- whitespace-only, ambiguous (with line numbers) and bad `occurrence`: the existing messages, unchanged.

### The `edit_lines` contract (`line_edit`)

`edit_lines {"path", "start", "end", "expected", "new"}`:
- **Applies** only if lines start–end still read exactly `expected`.
- **`[stale]`:** if not, and `expected` is now at exactly one other place, the agent is told where, and nothing is
  changed.
- **`[mismatch]`:** otherwise the current lines and the first difference are shown, and nothing is changed. A block
  that occurs several times is never picked.
- `new = ""` removes lines.
- The output uses `edit_file`'s format ("edited … at line N: replaced K lines with M"), so compaction's stale rule, the
  gateway and the measurements treat it the same.

**Availability:**
- Offered identically in every arm (same tool list, same native schema).
- The gateway follows it like `edit_file` (line remapping, syntax check).
- It depends on nothing from PRISM.
- PRISM never invokes it; only the agent's own tool call does. `edit_file` is unchanged and still available.

## 8. R3 — neutral binding validation (shared validation)

`harness/experiments/r4/binding_check.py` uses only `ast` and file paths, never PRISM (tested). Free names of
top-level functions and classes in changed files are compared before and after:
- a definition that moved is matched to the one changed file that newly defines it;
- bindings are followed through in-repository modules, so re-exports of the same object are not reported;
- definitions moved together count as the same object.

| Kind | Cases |
|---|---|
| **confirmed** | now unbound (NameError); bound to a different in-repository object (a local alias replacing an imported class, a duplicated class); imported from an in-repository module that does not define it (ImportError) |
| **uncertain** | an external module, or a star import, is involved and the source differs (`typing.NamedTuple` → `typing_extensions.NamedTuple`); runtime identity cannot be proven statically |

**In the done gate** (`DoneGate(binding=True)`): once the task's own checks pass, any finding challenges `done` once,
listing confirmed and uncertain findings apart. Calling `done` again with the same findings accepts them as intended.
The gate never repairs. A validator error never blocks.

**Validation on the 48 recorded move runs** (offline replay of final states; no agent; `bd-move-02` and `bd-move-05`
as named in the roadmap):
- 9 runs flagged, all real:
  - all 6 `bd-move-02` runs (`typing` → `typing_extensions`, uncertain);
  - in 3 of those runs, also a confirmed ImportError or NameError;
  - 3 `bd-move-05` runs that the scorer counted as resolved (`ColorTriplet` replaced by a tuple alias or a duplicate
    class, confirmed);
- 0 false alarms. The investigation's 10 false alarms were re-exports, now resolved.

**Scoring boundary:** the frozen scorer and its outcomes are unchanged. In version 2, the challenge can change when an
agent may finish, and this is part of what makes version 2 not comparable with the breadth study.

## 9. R6 — one measurement standard (measurement only)

`harness/experiments/r4/guidance_metrics.py` (CLI: `python -B -m harness.experiments.r4.guidance_metrics RUN_DIR…`)
measures every message over the 3 calls after it. It reads existing logs only and changes no gateway.

| Level | Yes when | Not computable when |
|---|---|---|
| L1 next action new | the next call is answered and differs from the message's call and the 3 before it | no next call |
| L2 state changed | an applied edit | no next call |
| L3 pending decreased | the gateway's recorded pending count fell | no pending count at the message, or it was 0 |
| L4 validation improved | fewer failing tests than the last run before the message | no earlier run, or no run in the window |
| L5 run resolved | context only; never attributed to one message | no score |

**Rules:**
- a message on the run's last turn is not computable at any level, so a block can never be credited for "preventing"
  an action that could not follow;
- not being overridden is never success;
- an applied edit counts for L2, but only a pending decrease counts for L3.

### The breadth study's 1,508 PRISM_GW_C messages, recomputed (reproducible byte for byte)

| Type | n | L1 | L2 | L3 (computable) | Refused repeat in window |
|---|---|---|---|---|---|
| worklist | 1,045 | 952 | 868 | 816 / 873 | 9 |
| suggest_tool | 98 | 98 | 69 | 69 / 98 | 0 |
| block_syntax | 19 | 16 | 18 | 17 / 18 | 0 |
| stall | 282 | 58 / 281 | 25 | 25 / 281 | 231 |
| exact_fix | 54 | 22 | 14 | 14 / 54 | 35 |
| search_augment | 5 | 5 | 2 | 1 / 3 | 2 |
| block_done | 5 | not computable (all on turn 60 of 60) | | | |

Differences from the investigation's hand computation are within 2 per cell. The module uses turn indices and
excludes last-turn messages; the investigation's script approximated both.

## 10. Integrated lifecycle (tested)

`tests/test_r1_r7_integration.py` runs one scripted session on a real PRISM index with the real shared tools, gateway
and done gate, under harness version 2:
1. PRISM discovers the target's uses.
2. The agent edits with `edit_lines`, and the worklist updates (counts, possible, limits).
3. A typo'd edit gets a `[differs]` diagnosis.
4. A read loop is refused, with the answer re-shown.
5. A second `edit_lines` completes the rename.
6. PRISM's re-indexed answer shows the new name's uses.
7. Tests run, and `done` passes the gate and the binding check.

Every file change came from the agent's edit calls.

The same harness in BASELINE_LSP shows the same refusal and edit behaviour, the git-history refusal, and no
PRISM-related text anywhere in its prompts or answers.

## 11. Known limitations and deferred work

- **R7 is Python only.** Java/C#/TS inner classes keep their previous naming. There is no evidence for them, and
  changing them would change stored identities. Package-qualified call chains (`arrow.locales.get_locale(...)`,
  investigation section 3.2) are still unresolved; their root cause is not traced.
- **R2's limits** today cover unresolved bases in the target's own hierarchy. Unresolved `self.` calls that the
  name-match fallback could not link (several candidates) are not listed per target.
- **R3:** names bound by star imports, `globals()`, monkey-patching or dynamic imports are not followed. External
  identity is reported as uncertain, never decided.
- **R4** applies to the Python environments (all breadth repositories). The JavaScript runner is unchanged.
- **R1's thresholds** are configurable (`HarnessConfig`). Their effect on resolution is unmeasured until an approved
  experiment.
- **Not done (outside scope):** no experiment and no agent run.
