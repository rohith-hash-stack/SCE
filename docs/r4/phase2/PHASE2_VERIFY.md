# Phase 2 — wiring edges, two-way slicing and the sibling exemplar (arm PRISM_GW_S)

Phase 2 implements Proposals 3 and 4 of `docs/architecture/TASK_GENERAL_PRISM_AUDIT.md`. It also re-exposes the
`change_context` sections the slim menu answer had dropped. It was built and verified entirely offline, with no Kaggle
or GPU jobs.

- **One new arm.** Every change sits behind switches that only **PRISM_GW_S** turns on.
  - PRISM_GW_S is PRISM_GW_R (Phase 1) plus Phase 2.
  - BASELINE_LSP, PRISM_GW_N, P, Q and R are unchanged. Running the current code as R on 19 benchmark instances
    reproduces the frozen R rows exactly: the same anchors, rankings, token offsets and per-call token counts.
- **Frozen records untouched.** `git diff` against `e2c1afbe`, `731eb225`, `b9c82637` and `154fbd11` is empty for
  `reports/r4/confirm_shard1..6`, `docs/r4/confirm/REPORT.md`, `docs/r4/confirm/QUALITY_AND_DELETE_AUDIT.md` and the
  delete-ablation shards and analysis.

**Commits:**

| Commit | Content |
|---|---|
| `29418421` | The benchmark runner and the traceback collector |
| `f9203703` | The Phase 2 build |
| `c345d1f0` | Nested handlers and model validators; complete exemplars first |
| `566c10d2` | Exact registry matching, HTTP-verb routes, product-code exemplars; crash-safe runner |
| `6c11439e` | Decorator families and route tests for the exemplar |
| this report | Results |

## Results at a glance

These are offline results on the 108-task benchmark (`docs/r4/phase1/BENCHMARK.md`). A scripted policy calls each
arm's menu tools; no model is involved. Recall is over the files the upstream commit changed. "@5" means within the
first 5 files the tools name; "@4K tok" means within the first 4,000 tokens of tool output.

| Check | Result |
|---|---|
| Bug-fix recall@5: BM25 / R (before) / S (after) | 0.800 / 0.292 / **0.508**. S is better than R on 11 of 45 instances and worse on none. |
| …on the 31 bug-fix instances with a real traceback | 0.790 / 0.333 / **0.640** |
| Field-edit recall@10 | 0.523 / 0.259 / **0.320**; recall@4K tok: R 0.235, **S 0.338** |
| Feature recall@5 | 0.392 / 0.056 / 0.056. Unchanged, as expected: the exemplar shows a sibling to copy, not the files the commit edits. |
| Exemplar on the 26 feature tasks | Shown on **14**. Complete (definition, hook and test) on **8**: 5 with a registration, 3 with a shared decorator. The audit's target was 70%; this is 31%. |
| Token cost per call (median added) | `prism_change_context`: +155 (bug-fix), +265 (field), +406 (feature). `prism_find_references`: +0 at the median. The failure slice: 519. |
| Wiring coverage (5 repositories) | 61% of unreached functions now wired; 79% of framework-decorated functions registered |
| Tests | `test_phase2` 22/22; regression set 148/148; full suite: no failure attributable to Phase 2 |
| Other arms unchanged | The current code run as R reproduces the frozen R rows exactly on 19/19 instances |

**The headline is mixed.**

- **Better than R.** Phase 2 moves PRISM where the audit said it would, on two tracks:
  - The traceback slice almost doubles bug-fix recall at 5 files.
  - Field edits gain most within a token budget.
- **Still behind BM25.** Neither arm reaches BM25 on any track with this scripted policy. The tools answer "what
  is connected to X", and recall over the commit's files rewards "what mentions these words".
- **The exemplar falls short of its target.** It is complete on 8 of 26 feature tasks against a target of 70%.

## What was built

### 1. Re-exposed `change_context` sections

`prism.impact.context` already computed three things for every change context that the slim menu answer (arm M
onwards) dropped. In arm S they are back, under the Phase 1 answer, which is kept unchanged and in front.

| Section | Content | Source |
|---|---|---|
| What it relies on in the functions it calls | Callees that can raise (and what), return `None` or an empty value, or change state. Each line is tagged `[possible call]` when the call edge is tentative. | `prism.impact.context` callee facts |
| Conventions of its directory | How many of the group's functions follow each convention (raise vs return `None`, validation first, logging), as counts | `prism.impact.style` |
| Re-exported by | Each barrel / `__all__` line that re-exports the symbol: the update targets of a rename or removal | PRISM's re-export registry, as `REEXPORTS` wires |

Each section is capped at 8 lines, with a "… N more" line when it overflows.

### 2. The wiring graph (`src/prism/graph/wiring.py`)

The wiring graph is a separate, lazily built graph (`wiring_of(builder, root)`, cached on the builder). Nothing is
built unless an arm-S tool asks for it, so the other arms never pay for it. It has eight relations. Every edge records
its provenance (`ast`, or `lexical` when it rests on a name rather than a resolved binding) and a confidence.

| Relation | From → to | What creates it | Confidence |
|---|---|---|---|
| `REGISTERS` | `reg:<registry>` → handler | The existing entry-point reader (Flask/FastAPI/Litestar/Django/Click/pytest plugins…); a decorator whose verb registers (`register*`, `route`, `tool`, `command`, `task`, `handler`, `listener`, `hookimpl`, …); a route decorator named by an HTTP method with a `"/path"` argument; a registration call (`app.add_url_rule(...)`, `converter.register_hook(...)`, `router.include_router(...)`); a validator or serializer the model class collects (`@field_validator`, `@validates`, `@model_validator`, `@post_load`, …). Handlers nested in factories count. | 0.85 (ast), 0.5 (lexical) |
| `ROUTES` | `key:<path>` → handler | The string path of a route or registration | as above |
| `EMITS` / `LISTENS` | function → `key:<signal>`, `key:<signal>` → handler | `send`/`emit`/`dispatch`/`publish`… and `connect`/`on`/`subscribe`/`add_listener`…; a signal constant resolves to its symbol, a string stays a string key | 0.85 / 0.5 |
| `DECLARES_FIELD` | class → `field:Class.name` | Class-body annotations and assignments, `Field(...)`/`attr.ib(...)`/`Column(...)`, `self.x = ...` in methods | 0.9 |
| `READS_FIELD` / `WRITES_FIELD` | function → `field:Class.name` | Attribute reads and writes on a receiver typed as the class (annotation, `x = C(...)`, `self`/`cls`); constructor keywords; `getattr`/`setattr` with a string; dictionary keys for `TypedDict`-style models; string field names in decorators | 0.8–0.9 (typed), 0.35 (by name, at most 3 declaring classes, and only in a file that names the class or imports its module) |
| `REEXPORTS` | `module:<barrel>` → symbol | `from x import y` in `__init__.py` and `__all__` members | 0.9 |

Registry nodes record what their decorator or call head resolves to. A query then matches the registry it names
exactly, and falls back to the leaf name only when the head did not resolve. A module function never matches a method
of the same name, so `Store.get` is not litestar's `@get`. The same pass records **decorator families**: every
non-builtin decorator on a function or class, so that a decorator that wraps rather than registers
(`@unsupported_args(...)`, `@implements_iterator`) still groups the definitions it decorates.

**Coverage.** These are non-test functions with no incoming call or reference edge (the audit's "unreached" set), per
repository, before and after the wiring graph (`harness/experiments/task_general/coverage.py`):

| Repository | Functions | Unreached | …now wired | Framework-decorated | …now registered | Wiring build |
|---|---|---|---|---|---|---|
| werkzeug | 1,435 | 777 | 392 | 59 | 40 | 1.6 s |
| scrapy | 2,222 | 624 | 393 | 15 | 0 | 5.1 s |
| fastmcp | 3,788 | 1,011 | 673 | 244 | 228 | 9.6 s |
| marshmallow | 259 | 132 | 101 | 7 | 7 | 0.5 s |
| litestar | 2,332 | 644 | 396 | 53 | 22 | 5.6 s |
| **total** | **10,036** | **3,188** | **1,955 (61%)** | **378** | **297 (79%)** | |

The unregistered remainder is mostly wrapper decorators that register nothing: scrapy's `_warn_spider_arg` and
`implementer`, werkzeug's `_always_update` and `Request.application`, litestar's `litestar_deprecated`, and route decorators given
their path as a keyword (`@get(path=...)`) or none. They now form decorator families (above), which
the exemplar uses, but they are correctly not counted as registrations.

### 3. Two-way slicing (`src/prism/slicer/bidirectional.py`)

Both directions are multi-source Continuous-Dijkstra runs (`continuous_dijkstra._dijkstra_path_lengths`) over a
weighted view of the call graph plus the wiring graph. The view is built once per direction and cached.

**Backward slice (from a failure).** `traceback_slice(text)` parses Python, pytest (`--tb=short`/long) and JS
frames, keeps the frames whose file is in the repository, and maps each to its innermost definition. The seeds go in
through a virtual source with per-seed offsets:

- the innermost repository frame at 0;
- each outer frame at +0.35 per level;
- test frames at 0.8.

Edges are costed as follows. Tentative (lexical) edges cost double.

| Edge | Cost |
|---|---|
| A callee | 1.0, or the causal weight from `build_causal_graph` when it has one |
| A caller | 1.6 |
| A writer of state the function reads | 0.6 |
| What triggers it (a registration or a signal) | 1.2 |

The slice is everything within distance 6, nearest first, each item with the reason it is there.

**Forward slice (from a contract).** `forward_slice(anchor)` starts from a field, a class or a function and walks to
its readers, writers, constructors, callers and type uses, within distance 3. Each item gets a role (test, handler,
validation, serialization, declaration or consumer) so the answer can be grouped by role.

### 4. The four-axis sibling exemplar (`src/prism/impact/exemplar.py`)

When the anchor is a registry, a registered handler or a decorator, the change context ends with one complete working
sibling to copy.

**Candidates**, strongest evidence first:

1. the handlers registered through the anchor;
2. the handlers registered the same way as the anchor;
3. the definitions in the anchor's decorator family;
4. failing all of those, `style.siblings`.

**Ranking**, in order of precedence:

1. product code before test, docs and example trees;
2. registered before not registered;
3. reached by a test before not. A route handler's test is found by its route path's static prefix in test bodies,
   since handlers are requested through a client, not called.
4. the four-axis distance to the anchor: Hamming distance on the Form, Output and Role bits of
   `compute_feature_masks`, with Substance as the tie-break;
5. size, then name.

**Packing.** The parts in precedence order are definition, registration (or, for a family that registers nothing, the
decorator line, labelled as such), test and re-export. Each part is priced in tokens and valued with the knapsack's
own `compute_candidate_value`, then admitted greedily by value per token under a 1,200-token budget. The definition is
always kept; a part that does not fit whole goes in compressed (14 lines for a definition, 18 for a test) if that
fits.

### 5. Surfacing in arm S

| Where | Addition |
|---|---|
| `prism_change_context` | The three re-exposed sections; a **Wiring** block (route, signal it runs on, what registers it, how many handlers it registers, what it emits and who handles that, what re-exports it); the forward slice grouped by role, for a class or a field; the **Example to follow** exemplar |
| `prism_find_references` | An **Also connected** block after the header: the field uses through other objects and string keys, registrations, signals and barrels that the reference list does not hold, grouped by file |
| The gateway | After a `run_tests` whose output shows a failure, the backward slice from that traceback is appended as a note (intervention `failure_slice`) |

The switches are `ToolLayer.phase2` (set by `phase2_tools`) and `Gateway.failure_slice` (set by `phase2_gateway`).
Both are off unless the arm is PRISM_GW_S.

## The benchmark

### Protocol

`harness/experiments/task_general/prism_bench.py` runs each instance at its parent commit:

1. It builds the arm's index exactly as the R3/R4 runner does (`WorkingIndex` with incremental and lazy tags,
   `ToolLayer` with the menu and W1 routing, plus `phase2_tools` for S).
2. It calls the menu tools as a scripted, model-free policy, from the same starting information BM25's query gets:
   - **bugfix:** the identifiers on the commit's changed test lines, resolved to non-test symbols. In S, when a real
     traceback exists, `failure_slice` on it comes first.
   - **field:** the declaring class, and `Class.field` when it exists.
   - **feature:** the new definition's decorator, resolved through the file's own imports (a bare name never resolves
     to a method), then the definition in that file carrying the same decorator, then the rest.
3. For each anchor (up to 3), it calls `prism_change_context` and then `prism_find_references`.
4. It ranks files by their first mention in the tool outputs. Recall@k is measured on that ranking, and recall@tokens
   on the token offset of each file's first mention.

The gold set and the candidate filter are BM25's own.

**Tracebacks.** `harness/experiments/task_general/tracebacks.py` builds each bugfix instance's environment at the
parent with the R3/R4 builder, checks out the commit's test files, and runs the tests the commit added or changed:

| Outcome | Instances |
|---|---|
| A real failing traceback | 31 / 45 |
| The environment could not be built | 5 |
| The tests pass at the parent | 4 |
| Another outcome | 5 |

The other 14 instances fall back to anchors.

**Before and after.**

- **"Before"** is PRISM_GW_R, run from a worktree frozen at `29418421` (the Phase 1 code) with the final runner and
  the `_line_kinds` guard. Its feature rows were re-run after the feature anchor rule changed, so both arms start from
  the same anchors.
- **"After"** is PRISM_GW_S at `6c11439e`.
- **pydantic-ai** ran alone, one instance at a time, in both arms, because of its memory peak.
- **Coverage.** All 108 rows have no errors in either arm.

### Results

**Recall** (mean per instance; the R and S rows are computed from identical anchors except the S traceback):

| Track | Arm | Scored | @1 | @3 | @5 | @10 | @1K tok | @2K tok | @4K tok | @8K tok | All | Median tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bugfix | BM25 | 45 | 0.456 | 0.743 | 0.800 | 0.872 | – | – | – | – | – | – |
| bugfix | PRISM_GW_R | 45 | 0.189 | 0.258 | 0.292 | 0.470 | 0.235 | 0.303 | 0.371 | 0.477 | 0.523 | 7,888 |
| bugfix | **PRISM_GW_S** | 45 | 0.286 | 0.394 | 0.508 | 0.583 | 0.473 | 0.473 | 0.519 | 0.625 | 0.659 | 9,065 |
| field | BM25 | 36 | 0.121 | 0.257 | 0.336 | 0.523 | – | – | – | – | – | – |
| field | PRISM_GW_R | 36 | 0.106 | 0.144 | 0.201 | 0.259 | 0.051 | 0.153 | 0.235 | 0.268 | 0.273 | 3,725 |
| field | **PRISM_GW_S** | 36 | 0.106 | 0.172 | 0.248 | 0.320 | 0.079 | 0.200 | 0.338 | 0.352 | 0.357 | 4,572 |
| feature | BM25 | 26 | 0.196 | 0.336 | 0.392 | 0.408 | – | – | – | – | – | – |
| feature | PRISM_GW_R | 26 | 0.050 | 0.050 | 0.056 | 0.070 | 0.027 | 0.077 | 0.077 | 0.077 | 0.085 | 2,929 |
| feature | **PRISM_GW_S** | 26 | 0.050 | 0.050 | 0.056 | 0.070 | 0.070 | 0.114 | 0.120 | 0.120 | 0.129 | 3,415 |

BM25 has no token column: it ranks whole files and outputs no text.

**Per-instance wins** (better / worse / same):

| Track | S vs R @5 | S vs R @10 | S vs BM25 @5 | S vs BM25 @10 |
|---|---|---|---|---|
| bugfix | 11 / 0 / 34 | 7 / 1 / 37 | 4 / 20 / 21 | 2 / 17 / 26 |
| field | 4 / 1 / 31 | 4 / 0 / 32 | 6 / 14 / 16 | 3 / 21 / 12 |
| feature | 0 / 0 / 26 | 0 / 0 / 26 | 1 / 13 / 12 | 1 / 13 / 12 |

**Bug-fix, by where the slice starts:**

| Start | Instances | BM25 @5 | R @5 | S @5 | BM25 @10 | R @10 | S @10 |
|---|---|---|---|---|---|---|---|
| A real traceback (S: `failure_slice` first) | 31 | 0.790 | 0.333 | **0.640** | 0.895 | 0.538 | **0.699** |
| No traceback (anchors in both arms) | 14 | 0.821 | 0.192 | 0.192 | 0.821 | 0.308 | 0.308 |

**What Phase 2 costs, in tokens.** Each line compares the same call on the same instance in R and S.

| Call | Track | Calls | Added tokens, median | Mean | Max |
|---|---|---|---|---|---|
| `prism_change_context` | bugfix | 120 | 155 | 190 | 578 |
| `prism_change_context` | field | 45 | 265 | 263 | 508 |
| `prism_change_context` | feature | 32 | 406 | 365 | 896 |
| `prism_find_references` | bugfix / field / feature | 120 / 45 / 32 | 0 / 0 / 0 | 13 / 57 / 13 | 215 / 343 / 113 |
| `failure_slice` (new) | bugfix | 31 | 519 | — | 796 |

**The sibling exemplar on the 26 feature tasks:**

| | Tasks |
|---|---|
| Exemplar shown | 14 |
| Definition + registration + test | 5 (litestar ×3, pydantic-ai ×2) |
| Definition + shared decorator + test | 3 (cattrs, scrapy, werkzeug) |
| Definition + hook, no test | 5 (sqlglot ×3: tests reach dialect generators through dispatch; instructor; pydantic) |
| Definition only | 1 (rich) |
| Not shown, no anchor resolved: the new definition's decorator is defined outside the repository | 5 (marshmallow ×2, instructor, pydantic-ai, scrapy) |
| Not shown, the anchor has no family. The anchors are a script helper (fastmcp `flow` ×2, fastmcp `EventsExtension.event`), a decorator nothing uses yet (instructor `async_field_validator`), an example class (marshmallow), `noxfile.tests` (packaging) and a plain class (scrapy). | 7 |
| Its test file is one of the commit's own test files | 1 |

The median exemplar is 186 tokens, against its 1,200-token budget. Before the fixes listed below, it was shown on 4
of 26 tasks and complete on 1.

### Reading

- **The traceback slice is the clearest gain.** On the 31 instances with a real failing test, recall@5 goes from
  0.33 to 0.64, and to 0.47 within the first 1,000 tokens (R: 0.24). It costs a median of 519 tokens, once. Without
  a traceback, S and R are identical, because the anchors are the same and the re-exposed sections name no new files.
- **Field edits gain from the wiring graph,** mostly in token terms:
  - recall@4K tok goes from 0.235 to 0.338, and @10 from 0.259 to 0.320;
  - `prism_find_references` adds the field uses through other objects (57 tokens on average);
  - one field instance gets worse at @5, because the added sections push a gold file past position 5.
- **The structural tools still trail lexical search on all three tracks.** BM25's query is the commit's own words
  (the changed test's identifiers, the field's name, the decorator's name), and the gold set is the files that share
  those words. PRISM's tools start from up to 3 resolved symbols and return what is connected to them. When the
  resolved symbol is not the one the commit touches (bug-fix tests that name helpers, feature decorators from another
  package), the graph has nothing to follow. This benchmark measures the files a scripted caller sees. It does not
  measure whether a model with these tools edits correctly; the R4 confirmation runs measure that.
- **The exemplar is reliable where a family exists, and missing where none can be found.**
  - **Where a family exists** (a route decorator, a registration helper, a wrapper decorator), it finds one and
    packs it in about 190 tokens.
  - **Where none is found:**
    - in 5 tasks, the new definition's decorator comes from outside the repository, so there is no anchor at all;
    - in 7, the anchor is a plain function or class, or a decorator nothing uses yet.
  - **The test part is the weak link.** Dispatch-table tests (sqlglot) are invisible to the call graph.

## Fixes the benchmark found

| Problem | Fix | Test |
|---|---|---|
| A single-name registry node (`reg:get`, `reg:route`) never matched its handlers: the leaf was computed with the `reg:` prefix still on | Registry nodes record their resolved head; exact match first, then the leaf for unresolved heads | `test_single_name_registry_matches_its_handlers_only` |
| Litestar-style `@get("/path")` and `@app.post("/path")` were not registrations outside the entry-point reader | HTTP-verb decorators with a `/path` argument register a route (litestar: 122 → 842 `REGISTERS` edges) | `test_http_verb_route_registration` |
| Wrapper decorators (sqlglot's `unsupported_args`, werkzeug's `implements_iterator`) gave no sibling | Decorator families, functions and classes alike; the decorator line is shown as a "decorator" part, never as a registration | `test_wrapper_decorator_family_and_its_exemplar` |
| Route handlers never had a test part | A route handler's test is found by its path literal | `test_route_handler_test_found_by_its_path` |
| The exemplar picked mypy test fixtures and docs examples over product code | Product code ranks first | `test_exemplar_prefers_product_code_over_docs` |
| `ToolLayer._line_kinds` raised `IndexError` on a reference line past the end of its file (pendulum). This is shared code that predates Phase 2, so the fix also applies to the other arms, but only on calls that used to raise | Guarded | `test_line_kinds_tolerates_a_line_past_the_end` |
| A kernel-killed pool worker hung the whole benchmark run (pydantic-ai builds peak near 8 GB) | One process per instance, with a memory cap and a checkpoint file; failed rows are retried; pydantic-ai runs alone | — |

## Tests

| Set | Result |
|---|---|
| `tests/test_phase2.py` | 22 / 22. Covers wiring edges (registrations, nested handlers, validators, signals, fields, the same field name on another model, re-exports, laziness), exact registry matching, HTTP routes, decorator families, traceback parsing, backward and forward slices, exemplar choice and packing, route tests, surfacing only in phase 2, the gateway default and the arm registration. Each test added by the fixes above fails on the code before its fix. |
| Phase 1 and arm regression set (`test_phase1`, `test_prism_gateway`, `test_prism_loopfix`, `test_prism_history`, `test_gateway_families`, `test_prism_menu`, `test_r3_loop`, `test_r3_shared_tools_edit`, `test_tools_test_file_rule`, with `test_phase2`) | 148 / 148 |
| Full suite, one file at a time with a time limit (300 files), while the benchmark ran | 298 files pass: 286 directly and 12 that hit the 300 s limit under load, re-run with a longer limit. One file holds only a skipped test. `test_mtime_invalidation` failed 1 of 8 under load, on the pre-Phase-2 tree as well; it passes 8/8 run alone. |

## Files

| Path | Content |
|---|---|
| `src/prism/graph/wiring.py` | The wiring graph |
| `src/prism/slicer/bidirectional.py` | Backward and forward slicing |
| `src/prism/impact/exemplar.py` | The sibling exemplar |
| `harness/experiments/r3/tools.py` | Arm S's sections in `prism_change_context` and `prism_find_references`; `failure_slice` |
| `src/prism/gateway/gateway.py` | The failure-slice note after a failing `run_tests` |
| `harness/experiments/r3/runner.py`, `loop.py` | The arm (`phase2_tools`, `phase2_gateway`) |
| `harness/experiments/task_general/prism_bench.py`, `tracebacks.py`, `compare.py`, `coverage.py` | The benchmark runner, the traceback collector, the comparison and the coverage count |
| `reports/task_general/phase2/` | `bench_R.json`, `bench_S.json`, `compare.json`, `coverage.json`, `tracebacks_summary.json` |

## Limits

- **Python only.** The wiring graph and the slicers read Python ASTs and tracebacks; the JS frame regex exists, but no
  JS repository was benchmarked.
- **Lexical tiers are guesses, and are labelled as such.** Name-only field uses (confidence 0.35) and lexical
  registrations (0.5) can be wrong; the output tags tentative calls, and the slicer doubles their cost.
- **A scripted policy, not a model.** The benchmark measures whether the right files reach the prompt from fixed
  starting information. A model would choose other anchors, follow up on what it reads and stop earlier. The recall
  numbers bound what the tools surface; they do not predict task success.
- **Recall of the commit's files is not what the exemplar is for.** A sibling's files are rarely files the feature
  commit edits, so the exemplar is measured by its completeness, not by recall.
- **Tests reached dynamically are invisible.** sqlglot's dialect tests reach generator methods through dispatch
  tables, so its exemplars have no test part. Route-literal matching is lexical: a shared path prefix can pick a test
  of another handler.
- **Index time and latency.** A cold index of pydantic-ai takes 13–14 minutes on this machine and peaks near 8 GB.
  Over all instances the median is 25–36 s, depending on load. Tool calls take a median 0.8–1.1 s in both arms; the
  95th percentile is 8.5 s for R and 14.7 s for S. S builds the wiring graph lazily on its first call (0.5–10 s).
  Both runs shared the CPU with other work, so the timings are indicative only.
- **The exemplar target is not met.** Complete exemplars on 8 of 26 tasks fall short of the audit's 70% target.
