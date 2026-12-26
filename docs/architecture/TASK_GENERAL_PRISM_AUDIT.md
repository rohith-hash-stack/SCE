# Making PRISM useful across general software-engineering tasks

**What this is:** a read-only audit and a design.
- **Nothing changed:** no production code changed, no model or GPU ran, and the frozen R4 records (`e2c1afbe`, `731eb225`, `b9c82637`, `154fbd11`) are untouched.
- **Evidence:** the code in `src/prism/` and `harness/experiments/r3/`, plus three offline measurements:
  1. a per-turn token breakdown of the 180 confirmation runs;
  2. a replay of every applied edit in 222 trajectories (the 180 confirmation runs plus the 42 Delete-ablation runs) on the original sources, checking for introduced static errors;
  3. graph statistics on four task repositories, indexed at their task commit.
- **Reproduction:** scripts and outputs are in `docs/architecture/task_general_audit/`.

## Summary

1. **PRISM computes far more than the agent ever sees.** The three tools the model is given (`prism_change_context`, `prism_find_references` and `prism_read_code`, the "menu") expose:
   - callers;
   - references;
   - a slim change context;
   - definition text.

   Already built and tested but never shown:
   - the call-breakage checker (`impact/breaks.py`, which binds a new signature against every call site);
   - sibling and exemplar code, and the group's conventions (`impact/style.py`, `impact/newcode.py`);
   - callee contracts (errors, empty returns, state changes);
   - framework entry points from decorators and registration calls (`graph/entry_points.py`, `graph/registrations.py`);
   - the four-axis tags;
   - the weighted traversal and its graph (`traversal/continuous_dijkstra.py`, `traversal/causal_weights.py`);
   - the budgeted context packer (`packer/submodular_knapsack.py`).

   The local data-flow edges (`traversal/data_flow_{py,go,ts}.py`, async bindings and container writes) feed only the causal weights behind `surface/build.py`; no agent tool reaches them, and the `traversal/data_flow.py` façade itself is imported by nothing.
2. **PRISM's extra ~1.5K tokens per turn come from three sources:**
   - the live worklist re-sent every turn: 320 tokens per turn, unchanged from the previous turn in 53% of the turns that carry it;
   - gateway notes that stay in history: 336 tokens per turn;
   - `prism_find_references` outputs, which compaction never shortens: 980 tokens per call, kept whole for the rest of the run.

   Delta-only state and pointer compaction would cut about 1.0–1.2K tokens per turn (§2.3).
3. **Static errors are common and found late.**
   - **How often:** in the 180 confirmation runs, 55/90 (BASELINE_LSP) and 49/90 (PRISM_GW_N) runs introduced at least one static error into a non-test source file mid-run.
   - **How early it is caught:** the next `run_tests` or `done` comes a median 16–25 turns after the error.
   - **Where it matters:** most are intermediate states that the agent's own next edits fix. The ones that matter persist: **14 of the 36 unresolved runs (39%) end with an undefined name or syntax error introduced by the agent.** These are `get_ref`, `_coerce_version`, `TM_JANUARY`/`math`, and three syntax breaks.
   - **A guardrail** would name each one on the turn it appears, 10–50 turns before anything else does.
4. **For tasks beyond the R4 benchmark, the gaps are structural, not about search quality.** PRISM's graph is a call, inheritance and state-read graph plus a reference side graph:
   - it has no traceback anchor;
   - it has no field-level edges between data models and their consumers;
   - entry-point and registration knowledge is "presentation only" (not edges);
   - string-keyed dispatch (events, signals, `getattr` by name) is invisible.

   In four repositories, **17–28% of non-test functions have no incoming call or reference edge**, and about half of those are decorated, i.e. wired by a framework.
5. **Ranked proposals** (§4):

   | Rank | Proposal | Impact | Cost |
   |---|---|---|---|
   | 1 | Instant post-edit static guardrail | every task family | low to medium |
   | 2 | Delta-only state and compact payloads | tokens | low |
   | 3 | Hybrid framework and contract edges with two-way slicing | the largest gain for bug localisation, schema change and wiring | highest |
   | 4 | Four-axis structural exemplar slicer | feature extension | medium, reuses `impact/style.py` and `impact/newcode.py` |

   Each proposal has a no-GPU verification plan, plus a shared local benchmark built from the existing repositories' history (§5).

## 1. What PRISM computes, and what reaches the agent

### 1.1 The pipeline

| Stage | Modules | What it produces |
|---|---|---|
| Parse | `parser/` (Tree-sitter, `lang_config.py`, `queries.py`, content-hash AST cache) | ASTs for Python, JS/TS/TSX, Go, Java, C# |
| Symbols | `graph/symbol_table.py` | `SymbolInfo` (function / method / class / **attribute**), per-file import maps, `ExportRegistry` and `resolve_export` for barrels and re-exports (≤ 5 hops) |
| Graph G_C | `graph/concrete_builder.py` (5.5K lines) | edges `CALLS` (plus `kind=TENTATIVE_CALL`, `via=name_match/callback_argument`), `INSTANTIATES`, `EXTENDS`, `IMPLEMENTS`, `OVERRIDES`, `ENCLOSES`, `READS_STATE` (only `self.x` read inside its own class) |
| References | `graph/references.py` (`builder.reference_graph`) | import, export (`__all__`), annotation, generic, isinstance, except, decorator, base, attribute (`Config.LIMIT`), value. Python only. |
| Framework | `graph/decorator_kinds.py`, `graph/entry_points.py`, `graph/registrations.py` | decorator classified as REGISTRATION / WRAPPER / ANNOTATION; entry points from decorators and from Express / tRPC / Django / Flask registration calls. **"Presentation only: nothing here changes how anything ranks"** (module doc), and none of it becomes a graph edge. |
| Contracts | `graph/contracts.py`, `semantics/contract_axis.py` | signature, purity, raised exceptions, I/O effects, complexity; per-function state delta, exceptions and returns |
| Four axes | `semantics/{substance,form,output,role}.py` → `semantics/bitmask.py` | one 64-bit mask per symbol: Substance (I/O sinks), Form (structural motifs), Output (return contract), Role (fan-in/out and exportedness), plus primitive bits |
| Traversal | `traversal/causal_weights.py`, `traversal/continuous_dijkstra.py` | weighted causal graph and topological distances from seeds |
| Packing | `packer/submodular_knapsack.py`, `packer/blast_radius.py`, `packer/candidate_index.py` | budgeted, precedence-constrained context selection, with up- and downstream blast radius |
| Impact | `impact/context.py`, `dependencies.py`, `breaks.py`, `style.py`, `newcode.py`, `groups.py`, `overview.py`, `testcontext.py` | change context (8 sections), call-site dependencies, the **call-breakage checker**, siblings, conventions, new-function context |
| Runtime | `runtime/tracer.py`, `reconciler.py`, `trace_ingester.py` | test-time call tracing merged into the graph as `CONFIRMED_RUNTIME` edges |
| Gateway | `gateway/gateway.py` | place tracking, worklist, blocks, F1–F5, D1–D3 |

### 1.2 What the agent's menu shows

The PRISM_GW_N/P/Q arms expose three tools, defined in `harness/experiments/r3/loop.py` `PRISM_MENU_DOC` and `tools.py`:

| Tool | Source | Sections kept | Sections computed and dropped |
|---|---|---|---|
| `prism_change_context` | `server.prism_change_context` → `impact/context.py`, re-rendered by `ToolLayer._menu_change_context` | header and exits (from the digest), code (≤ 80 lines), "needs from its module", callers (one line each, ≤ 15), references (≤ 10), impact counts | codebase map (layer 5), group API and conventions (layer 4), **callees' errors, empty returns and state changes** (section 5), **siblings' full code and conventions** (section 6), callers' code (section 7), entry points reached, test names, **breakage statements** (`breaks.py`, which needs the `new_code` argument the menu never passes) |
| `prism_find_references` | `reference_places` (graph in-edges plus `references_to`) | every place as a statement, possible references, text mentions | entry-point and registration links, runtime confirmation |
| `prism_read_code` | the definition's text, the F2 snapshot | the code | contracts and tags |

Not reachable from any menu arm at all:
- `semantics/*` (four-axis tags; only `packer`, `surface/build.py` and the MCP `get_architectural_invariants` / `find_symbols_by_tag` use them);
- `traversal/continuous_dijkstra.py`;
- `packer/submodular_knapsack.py` (only `surface/build.py`, `engine.py` and the MCP `prism.slice`/`get_symbol_context`);
- `impact/newcode.py` (only the retired `prism_new_function_context` tool);
- `impact/overview.py` (imported by nothing);
- the local data-flow edges (`traversal/data_flow_{py,go,ts}.py`), used only by `causal_weights.py` for `surface/build.py`.

### 1.3 Signals PRISM computes but drops, under-weights or hides

| Signal | Where it is computed | What happens to it | What a general task would gain |
|---|---|---|---|
| Call binding of a new signature against every call site (fails / changes meaning / check) | `impact/breaks.py` `BreakChecker`, `bind` | Only runs when `prism.change_context` gets `new_code`, which the menu never sends. | Arity and keyword breaks named the turn an edit lands (§4.1). |
| Callee contracts: errors raised, empty returns, state changes | `impact/dependencies.py`, `summaries/digest.py` | Section 5 is dropped from the slim change context. | Bug localisation: which callee can raise or return None along a path. |
| Siblings (full code) and conventions | `impact/style.py` `siblings`, `conventions` | Section 6 is dropped. | Feature extension: the pattern to copy (§4.4). |
| New-function context (helpers to reuse, class attributes, two closest functions) | `impact/newcode.py` | Its tool was folded away in the menu consolidation. | Feature extension, and Delete's reuse-vs-rewrite choice. |
| Entry points and registrations (decorator REGISTRATION, Express / tRPC / Django / Flask) | `graph/entry_points.py`, `graph/registrations.py` | Breadcrumbs only, never edges. Not used by `reference_places` or the gateway. | Wiring tasks: who reaches this handler; where to register a new one. |
| `READS_STATE` | `concrete_builder` (`self.x` only) | An edge in G_C, but `reference_places` ignores it, and it is limited to the defining class. | Field-level impact for contract changes. |
| Attribute symbols (class and instance attributes, module constants) | `symbol_table` (`kind="attribute"`) | Indexed, but no edges from outside readers (`obj.field` through an instance of unknown type). | Schema propagation. |
| Four-axis masks (I/O sinks, motifs, return shape, role) | `semantics/*` | Used only by the packer and MCP; the menu shows none. | Exemplar ranking (same Form and Role), bug triage (which neighbour does I/O). |
| Weighted causal distance | `traversal/causal_weights.py`, `continuous_dijkstra.py` | Not reachable from the menu. | Ranking candidates in a traceback-anchored backward slice. |
| Runtime-confirmed edges | `runtime/*` | Needs a traced test run; never used in R4. | Resolving `TENTATIVE_CALL`s (10–19% of call edges, §3.2) on the failing test's path. |
| Tentative / name-match provenance | edge attributes | Shown as "possible" references only. | Calibrated uncertainty in slices. |

## 2. Per-turn token overhead

Source: `task_general_audit/tokens.py` → `tokens.json`. Per turn, over all turns of the 180 confirmation runs.

### 2.1 Composition

| Component | BASELINE_LSP | PRISM_GW_N |
|---|---|---|
| Turns | 3,273 | 2,726 |
| Prompt tokens per turn (model-reported) | **4,822** | **6,337** (+1,515) |
| System prompt and tool schemas (static; schemas ≈ 720) | 1,262 | 1,247 |
| Task message (static, varies by task) | ≈ 240 | ≈ 230 |
| Progress ledger (appended every turn, both arms) | 258 | 209 |
| **Live worklist status tail** (rebuilt and re-sent every turn) | — | **320** |
| **Gateway notes kept in history** (replay measure) | — | **336** |
| History: earlier tool outputs and replies after compaction (estimate) | ≈ 3,005 | ≈ 4,289 |

The model-to-harness tokenizer ratio is 1.02–1.03 on turn 1, so the units are comparable.

### 2.2 Where the history comes from

Exposure = tokens × turns each output stays in the prompt, before compaction:

| BASELINE_LSP | Share | PRISM_GW_N | Share |
|---|---|---|---|
| `grep` | 44% (526 tokens per call) | assistant replies | 28% |
| `read_file` | 23% | `prism_find_references` | 17% (**980 tokens per call, never compacted**) |
| assistant replies | 22% | `prism_change_context` | 14% (603 per call) |
| `edit_file` | 7% (35 per call) | `prism_read_code` | 13% (150 per call) |
| | | `read_file` | 13% |
| | | `edit_file` | 9% (**61 per call**: the worklist line and notes) |

Compaction (`harness/experiments/r3/compaction.py`) shortens superseded or stale `read_file`s, repeated `grep`s, and anything older than 6 outputs. It keeps `prism_find_references` and `find_references` whole by design (`REFERENCE_TOOLS`), after the Phase 3 loss of a place to a 12-line summary. That is the main reason PRISM's history after compaction is about 1.3K tokens larger, even though both arms' history before compaction is about 5.7K per turn.

**Repetition:**
- BASELINE_LSP re-ran identical reads and searches 403 times (212K tokens).
- PRISM_GW_N did so 189 times (41K tokens).
- The live worklist was byte-identical to the previous turn's in 1,227 of the 2,330 turns that carried it.

### 2.3 Where tokens dilute attention, and what could be cut

| Source | Now (per turn) | Delta / pointer design | Saving |
|---|---|---|---|
| Live worklist repeated | 320 | Send only lines added or removed, plus "N left". Unchanged turns get a 12-token line. | **≈ −223** (measured: 97 per turn) |
| `prism_find_references` kept whole after the worklist owns its places | up to 901 of exposure before compaction | After the first applied edit, replace the output with a pointer. The live worklist is the authoritative list, so the Phase 3 loss cannot recur. | −600 to −900 |
| Gateway notes in history (superseded worklist lines, stale recovery notes) | 336 | Compact notes once superseded by a newer note of the same type. | ≈ −150 to −250 |
| `prism_change_context` after the target's first edit | — | Trim to header plus exits within the compaction window. | ≈ −120 |
| **Total** | | | **≈ −1.0K to −1.4K per turn**: PRISM's prompt at about BASELINE_LSP's level plus the worklist |

## 3. Failure and bottleneck analysis

### 3.1 Static errors introduced mid-trajectory

**Method** (`task_general_audit/static_mine.py`):
- Every applied `edit_file` of every run is replayed on the task's start tree (`git show <parent>:path`), using `old`/`new` and `occurrence`, with the tool's reported line span as fallback (12 of about 3,000 edits).
- After each edit, the edited file and the files importing from it are checked for:
  - syntax errors;
  - pyflakes undefined names;
  - `from X import Y` where `Y` no longer exists in the repository module `X`;
  - arity breaks of calls to top-level functions;
- Only errors absent at the start are counted, in non-test files.
- For each error the record keeps the turn introduced, the turn fixed (or persisted to the end), and the next `run_tests` / `done`.

**Results, all kinds:**

| Arm | Runs | Runs with an introduced error | Events | Median turns open | Median turns to next tests/done | Fixed before any tests/done ran |
|---|---|---|---|---|---|---|
| Confirmation BASELINE_LSP | 90 | 55 | 206 (undefined 95, import 87, arity 19, syntax 5) | 7 | 25 | 175 |
| Confirmation PRISM_GW_N | 90 | 49 | 196 (undefined 98, import 79, arity 18, syntax 1) | 4 | 16 | 169 |
| Ablation BASELINE_LSP | 21 | 11 | 23 | 7 | 10 | 16 |
| Ablation PRISM_GW_P | 21 | 11 | 32 | 3.5 | 9 | 25 |

**High-precision subset** (pyflakes undefined names and syntax errors) that **persisted to the end of the run:**

| Arm | Unresolved runs | Ending with one of the agent's own static errors | Which |
|---|---|---|---|
| Confirmation BASELINE_LSP | 15 | 3 | `get_ref` ×2 (bd-delete-01), syntax (bd-delete-05 at turn 46) |
| Confirmation PRISM_GW_N | 9 | 4 | `get_ref` ×3 (bd-delete-01, introduced at turns 12, 22, 24), `TM_JANUARY` and `math` (bd-move-04, turn 5) |
| Ablation BASELINE_LSP | 5 | 4 | `get_ref` ×2, `_coerce_version` ×2 (bd-delete-05) |
| Ablation PRISM_GW_P | 7 | 3 | `get_ref` ×3 |
| **Total** | **36** | **14 (39%)** | |

**Reading the numbers:**
- **Most introduced errors are transient,** the in-between state of a multi-edit change (a rename's definition before its callers). They close within a median 3–7 turns, before any test runs. A guardrail must therefore report a *net* state ("2 names undefined since your last edit") and must not block.
- **The errors that persist cost the run.** In bd-delete-01, the agent replaced `get_type_ref(x)` with `get_ref(x)` without importing it. Nothing told it so for 12–48 turns, until a test run failed at import with 200 test errors and the agent chased a `RootModel` ImportError (`QUALITY_AND_DELETE_AUDIT.md` §1.2). A pyflakes-level check names `get_ref` as undefined in `_decorators.py` on the edit's own turn.

  The honest limit: importing `get_ref` would make the code run but stay wrong, so the guardrail turns a confusing import crash into a clean test failure. It does not choose the right replacement.
- **Precision:** the import and arity checks in this mining use a naive module resolver, and produced false positives through re-export chains. For example, `ClientPayloadErrorImpl` was imported through `aiohttp/__init__.py` → `.client` in runs that were solved. **A production guardrail must use PRISM's own `resolve_export`** and import maps, not a text resolver. That is part of §4.1.

### 3.2 Graph coverage on four task repositories

Source: `task_general_audit/graph_gaps.py` → `graph_gaps.jsonl`, each repository indexed at its task commit.

| Repository | Non-test functions | No incoming call/reference edge | … of them decorated | Tentative or name-match share of calls | Calls to `emit` / `send` / `connect` / `register` | `getattr` with a computed name | `__init__` re-export imports / `__all__` lists |
|---|---|---|---|---|---|---|---|
| werkzeug | 1,438 | 405 (28%) | 200 | 10% | 15 | 19 | 85 / 0 |
| scrapy | 1,820 | 301 (17%) | 153 | 19% | 68 | 19 | 112 / 5 |
| fastmcp | 1,730 | 438 (25%) | 259 | 12% | 17 | 20 | 133 / 36 |
| marshmallow | 259 | 60 (23%) | 14 | 17% | 1 | 12 | 5 / 1 |

These are upper bounds on "unreached": some functions are genuinely dead or only called from tests. But about half are decorated, which means framework-wired. The graph does not connect them to their registry, router or signal source, so a backward slice from a failing request stops at the handler, and a forward slice from a new handler cannot see where siblings are registered.

### 3.3 Where traversal falls short, by task family

| Task family | What it needs | What PRISM has | The gap |
|---|---|---|---|
| **Multi-hop bug localisation** (from a failing test or traceback, back through middleware and state) | Frames as anchors; callers and data writers on the path; which callee can raise or return None; state written upstream and read downstream | Callers (`in_edges`), `READS_STATE` (own class only), callee contracts (computed, dropped), runtime tracer (not used), causal distance (unreachable) | No **traceback anchor**: nothing parses `File "x.py", line N, in f` into symbols. No **write → read** edges across objects (only `self.x` reads). Middleware is chained by registration and decorators, and those are not edges (§3.2). Tentative calls (10–19%) are unranked on the failing path. |
| **Contract and schema propagation** (a field added, renamed or retyped in a model, DTO or payload, followed into serializers, validators, mappers and handlers) | Field-level nodes; readers and writers of `obj.field`, `data["field"]`, `getattr(obj, "field")`; schema-declaration edges (pydantic / dataclass / marshmallow `fields.X`, TS interfaces) | Attribute symbols exist; `READS_STATE` covers `self.x` in its own class; references cover `Config.LIMIT` | **No field consumer edges** outside the owning class. String-keyed access (`data["field"]`, marshmallow `@validates("field")`, `data_key="..."`) is invisible. Unknown receiver types make `obj.field` unresolvable, so it needs a lexical-plus-type-hint hybrid with explicit confidence. |
| **Pattern-consistent feature extension** (a new route, handler, plugin or command like its siblings: definition, registration, test) | A complete sibling *slice*: the definition, its registration site, its test and any config entry | `style.siblings` (code only, same class/file/dir), `newcode` (helpers, two closest functions), entry points (decorators and registrations) | The parts exist separately and none reaches the menu. Siblings are ranked by name words and shared callees, not by **wiring role**. No link from a sibling to its registration line or its test (the tests reaching it are computed in `impact.tests`, but only counted). |
| **Framework and cross-boundary wiring** (decorator registries, string-keyed routes and events, barrel re-exports) | Edges from registry → handler and event name → emitters and listeners; re-export chains as navigable edges | `decorator_kinds` (REGISTRATION), `registrations` (Express / tRPC / Django / Flask), `resolve_export`, reference kind `export` | Registrations are breadcrumbs, not edges. String keys are not modelled. Re-exports resolve for lookups but are not offered as "also update the barrel" places, except through text mentions. |

## 4. Proposals, ranked

All four are deterministic and need no model in the indexing loop. Each is repository-agnostic: language rules go through `lang_config` tables and Tree-sitter queries, with no framework catalogues beyond what `decorator_kinds` already reads from source.

### 4.1 Rank 1: Instant post-edit static guardrail

**What:** after every applied edit, a sub-second incremental check of the edited file and of its importers whose bound names changed. Its output is a short net-state note on the same turn:

> PRISM check: since your last edit, `pkg/_decorators.py:211` uses `get_ref`, which is not defined or imported there. `pkg/x.py:3` imports `Foo` from `pkg.y`, which no longer defines it. `call f(a, b, c)` at `pkg/z.py:40` passes 3 positional arguments, and `f` now takes 2.

It also gives a running count ("3 open problems, 1 fixed").

The note never blocks; F3 and `block_syntax` stay as they are. It is silent when nothing changed.

**Targets:**
- **New `src/prism/guard/static_check.py`:**
  - `FileFacts`: for each file, its top-level bound names, import map, exported names and signatures, built from the Tree-sitter parse with `lang_config` (not Python's `ast`, so it works across languages);
  - `delta(before: FileFacts, after: FileFacts, importers) -> list[Problem]`.
- **Undefined names:**
  - Python: scope analysis over the Tree-sitter tree, mirroring pyflakes' rules: module, class and function scopes, builtins, comprehensions, `global`/`nonlocal`;
  - JS/TS: identifiers not bound by imports, declarations or parameters, with ambient globals from a small table.
- **Broken imports:** resolved through `symbol_table.resolve_export` and `ExportRegistry`, so barrels and re-exports do not produce false positives (§3.1).
- **Arity:** reuse `impact/breaks.py` (`signature`, `bind`, `BreakChecker`) by passing the edited definition's new code as `new_code` against `dependencies._call_sites`.
- **Stale references:** names removed from a module whose importers still use them, through `references_to` on the pre-edit graph.
- **Gateway:** `Gateway.after` calls the checker on `applied` edits, holds per-file `FileFacts` (start state and current), and emits a `static_check` intervention.
- **Indexing:** `WorkingIndex.refresh` today rebuilds the whole pipeline on any change. The checker must use only per-file parses plus the cached start-state symbol table, never a rebuild.

**Impact, by task family:**

| Task family | Expected benefit |
|---|---|
| Delete | persisted `get_ref` / `_coerce_version` named the turn they appear |
| Move | missing `math` / `TM_JANUARY` imports |
| Signature | arity breaks |
| Renames | stale imports |
| New tasks (bug fix, feature) | the same class of slip |

The upper bound is the 14 of 36 unresolved runs that ended with such an error. The realistic effect is smaller: some agents will fix the name wrongly, as with `get_ref`.

**Complexity:** medium for Python, with pyflakes-equivalent rules. JS/TS undefined names come later; imports and arity work in both from day one through `breaks.py` and `resolve_export`.

**Risks:**
- false positives from dynamic code (`__getattr__`, `import *`, conditional definitions, `TYPE_CHECKING`, star re-exports, generated attributes). Mitigation: suppress the check for files with these markers; report only *new* problems relative to the start state.
- noise during multi-edit changes. Mitigation: net-state wording plus a running count, not one alarm per edit.

**Verification, no GPU:**
1. **Unit tests** (`tests/test_static_guard.py`): undefined after a substitution (`get_type_ref` → `get_ref`); an import broken by a delete; a re-export chain that must *not* fire (the aiohttp `ClientPayloadError` case); `TYPE_CHECKING` and `import *` suppression; arity through `breaks.bind`; a JS/TS barrel (`index.ts`) case.
2. **Offline replay on the 222 saved trajectories:**
   - compare the guardrail's notes with this audit's mined events, labelled by hand on the 48 persisted ones;
   - report per-turn latency, recall on persisted errors, and false positives in solved runs (target: 0 in the solved runs listed in `static_summary.json`).
3. **Token cost** on the 90 PRISM_GW_N replays (expected below 30 tokens per turn on average).

### 4.2 Rank 2: Delta-only state and compact tool payloads

**What:**
- **Live worklist** (`Gateway.status`): on turns where it changed, send only the lines that changed ("+ `pkg/a.py:12` now pending", "− `pkg/b.py:40` done") plus "N left". On unchanged turns send one line, and the full list every K = 8 turns or on request.
- **After the first applied edit:**
  - `prism_find_references` outputs are compacted to a pointer ("places now tracked in the worklist"), since the worklist holds every place with its live line;
  - `prism_change_context` outputs are trimmed to header plus exits.
- **Gateway notes** (`worklist`, `stall`, `recovery_fix`) are compacted once a newer note of the same type exists.

**Targets:**
- `src/prism/gateway/gateway.py`: `status()` keeps `_last_status_lines`, and a new `status_delta()` returns only the changes;
- the compaction rule in `harness/experiments/r3/compaction.py` (`REFERENCE_TOOLS` gets an "owned by worklist" exception), or better, a `prism.gateway` hook `superseded_outputs()` that compaction consults, so the rule lives with PRISM.

**Impact:** about −1.0K to −1.4K tokens per turn (§2.3), PRISM's prompt near BASELINE's. Less attention dilution, more room before the window rule.

**Complexity:** low.

**Risks:**
- the agent loses the full list it needs. Mitigation: the periodic full list, and `prism_find_references` stays callable.
- the Phase 3 failure (a place lost to compaction). Mitigation: compaction only after the worklist tracks every listed place; a test asserts it.

**Verification, no GPU:**
1. **Unit tests:** the delta is correct across edits that shift lines; a full list every K turns; the pointer is only produced when every listed place is tracked.
2. **Offline replay of the 90 PRISM_GW_N runs:**
   - prompt tokens per turn before and after (expected ≈ 5.0–5.3K);
   - and a *coverage check*: at every turn, every pending place is visible in the prompt, through the delta or the last full list within K turns.

### 4.3 Rank 3: Hybrid framework and contract edges, with two-way slicing

**New edge types.** These go in `builder.reference_graph`, or a new `builder.wiring_graph`, so the call graph's tested semantics stay the same. Each carries `provenance` (`ast` / `lexical` / `runtime`) and `confidence`:

| Edge | Built from | Languages |
|---|---|---|
| `REGISTERS(registry_site → handler)` | `decorator_kinds` REGISTRATION decorators (the decorator call site → the function); `registrations.py` calls; the existing `entry_points` merged into edges rather than breadcrumbs | Python, JS/TS |
| `ROUTES(route_key → handler)` | the path or event literal at a registration (`"/users/<id>"`, `"user.created"`) becomes a node `key:"user.created"` | Python, JS/TS |
| `EMITS` / `LISTENS(key)` | calls whose callee leaf is in a small, configurable verb set (`emit`, `send`, `dispatch`, `publish`, `on`, `connect`, `subscribe`) with a string-literal or constant first argument. The constant is resolved through the symbol table, so `signals.item_scraped` is matched as an object, not a string. | Python, JS/TS |
| `DECLARES_FIELD(model → field)` | class bodies with annotated assignments (dataclass, pydantic, TypedDict, attrs, TS interface and type members) and marshmallow-style `name = fields.X(...)`, read structurally (annotated class-level assignment), not by catalogue | Python, JS/TS |
| `READS_FIELD` / `WRITES_FIELD(fn → field)` | `x.field` where `x`'s type is known (an annotation, a constructor in the same scope, `isinstance`, `self`); `x["field"]` and `getattr(x, "field")` with literal keys; `data_key="field"` / `@validates("field")` string arguments. Two tiers: typed = `ast`, name-only = `lexical` with lower confidence, as `TENTATIVE_CALL` is priced today. | Python, JS/TS |
| `REEXPORTS(barrel → symbol)` | `ExportRegistry` entries as explicit edges, so a rename or move lists barrel lines as places to update | Python, JS/TS |

**Slicers** (`src/prism/slicer/bidirectional.py`, reusing `traversal/causal_weights.py`, `continuous_dijkstra.py` and `packer/submodular_knapsack.py`):

- **Traceback-anchored backward slice.**
  - **Parse frames:** Python `File "…", line N, in f`, the pytest short form, and JS `at f (file:line:col)` are mapped to symbols through `symbol_table` and line ranges.
  - **Seeds:** the innermost repository frames, weighted by depth.
  - **Expand backward over:** `CALLS` (callers), `REGISTERS` / `LISTENS` (who triggers the handler), `WRITES_FIELD` (who wrote the state read at the failing frame), and callee contracts (`dependencies`: raises / may return None) on the path.
  - **Rank:** by causal distance; pack under a budget.
  - **Optional:** runtime-confirmed edges when a trace of the failing test exists.
- **Contract-anchored forward slice.**
  - **Seed:** a `DECLARES_FIELD` node (or a function's signature).
  - **Expand:** forward over `READS_FIELD` / `WRITES_FIELD`, then to the functions' serializers and validators (same-field string keys), then over `CALLS` to their callers one hop.
  - **Group the output by role:** declaration, validation, serialization, handler, test.
- **Surfacing:** both feed `prism_change_context` (a "path" section) and `prism_find_references` (field and route consumers listed as places, with tiered confidence), never as a fourth tool. The menu stays at three tools.

**Impact:** the largest gain for bug localisation, schema change and wiring, the three families where §3.3 shows PRISM has no structure today. Indirect for R4 renames and moves (barrels, registrations).

**Complexity:** high. This touches `concrete_builder` or a new pass after it, plus the reference graph, slicer and tools.

**Risks:**
- name-only field matches explode on common names (`id`, `name`). Mitigation: a lexical tier only when a declaring model is reachable by import from the reader's module, plus caps per field.
- framework variety. Mitigation: read registration and emission behaviour from source (as `decorator_kinds` does), not from framework lists; the verb set is the only table, and it is configurable.
- index-time cost. Mitigation: per-file passes cached in `runtime/index_cache.py`.

**Verification, no GPU:**
1. **Unit tests** per edge type on tiny fixtures (Flask-like decorator registry, Express router, signals with constant keys, pydantic / dataclass / marshmallow / TS interface fields, `__init__.py` and `index.ts` barrels), including a negative "same name, other model" case.
2. **Coverage re-run** of §3.2: the drop in "no incoming edge" functions, and the share of them now reached by `REGISTERS` / `LISTENS`.
3. **Retrieval benchmark** (§5): recall@budget of gold-edited functions for traceback slices and contract slices.

### 4.4 Rank 4: Four-axis structural exemplar slicer

**What:** when the agent creates or replaces a component (a new function in a file or class, or a new handler or route), pack one complete working sibling slice within budget:
- the sibling's definition;
- its registration line (`REGISTERS` / `ROUTES`, §4.3, or the decorator);
- its test (from the tests that reach it, `impact.context` `tests`);
- any config or barrel entry (`REEXPORTS`).

**How siblings are chosen:**
- **Candidates:** `style.siblings` (same class, file, directory).
- **Re-ranked by** four-axis similarity: Hamming distance on the Form, Output and Role bits of `semantics.bitmask`, with Substance as a tiebreak. "Same shape and same wiring role" wins over "shares name words".
- **Packing:** `packer/submodular_knapsack.py` with precedence (definition before registration before test) under the token budget.

**Targets:**
- new `src/prism/impact/exemplar.py` (`ExemplarSlice`, `pick_exemplar`, `pack_exemplar`), using `impact/style.py`, `impact/newcode.py`, `semantics/extractor.py` and the packer;
- surfaced in `prism_change_context` as an "Example to follow" section when the target does not exist yet (`newcode` path) or when the edit replaces a component.

**Impact:**
- feature extension: high, with registration and test included, the part agents usually miss;
- Delete and reuse: medium, since showing an existing equivalent helper helps.

  The ablation showed that *listing* a helper does not change the model's choice. An exemplar shown as code is a stronger cue, but that is a hypothesis, not a result.

**Complexity:** medium. The pieces exist; the new parts are the four-axis re-rank and the precedence-packing glue.

**Risks:**
- token cost. Mitigation: one exemplar, budget-capped, only on create or replace intents.
- a wrong exemplar teaches the wrong pattern. Mitigation: require a matching Role bit and a matching registration kind.

**Verification, no GPU:**
1. **Unit tests** on fixtures with two registry styles.
2. **Retrieval benchmark** (§5, feature tasks): does the packed slice contain a function, registration and test from the same "kind" as the commit's new code?
3. **Token budget audit.**

## 5. Shared local, no-GPU evaluation benchmark

**Purpose:** validate retrieval and guardrails deterministically, from history already cloned for R4 (14 repositories in `scratchpad/repos`, or fresh clones), before any model run.

| Track | Instances, mined from history | Ground truth | Metric |
|---|---|---|---|
| **Static guardrail** | the 222 saved trajectories (applied edits replayed on start trees) | the persisted events, hand-labelled (48 of all kinds, 23 of them undefined names or syntax errors), and the solved runs as negatives | recall on persisted errors, false positives per solved run, ms per edit |
| **Delta state** | the 90 PRISM_GW_N trajectories | the pending places at each turn | tokens per turn; place visibility (must be 100% within K turns) |
| **Bug localisation** | upstream bug-fix commits that add or modify a test: run the new test at the parent (CPU, with `harness/experiments/r4/pyruntime.py` environments) to get the real traceback | functions changed by the fix | recall@k and recall@4K tokens of the traceback slice, against a BM25 or text-search baseline over the same budget |
| **Contract propagation** | commits that add, rename or retype a field in a model class (found by diffing class-level annotated assignments) | the other functions and files the commit changed | recall and precision of the forward slice |
| **Feature extension** | commits that add a decorated or registered function together with a test | the commit's registration line, test file and config or barrel lines | whether the exemplar slice covers definition, registration and test, and its token size |
| **Wiring** | registered handlers and emitted events in the indexed repositories | the registration and emission sites found by `ast-grep` patterns per repository (a separate oracle) | edge recall and precision |

**Size:** 20–40 instances per track across the 14 repositories is enough to rank design choices. Mining and scoring are scripts under `harness/experiments/task_general/`, plus pytest fixtures for the unit tier.

## 6. Phased plan (no model runs until phase 4)

| Phase | Work | Done when |
|---|---|---|
| **0** | Build the local benchmark (§5), starting with the guardrail and delta tracks, which use saved logs. | Ground truth labelled; baseline scores recorded. |
| **1** | §4.2 delta state and compact payloads; §4.1 guardrail (Python first, then JS/TS imports and arity) | Replay: ≈ −1K tokens per turn with 100% place visibility; guardrail recall ≥ 90% on persisted errors with 0 false positives in solved runs; p95 < 300 ms per edit |
| **2** | §4.3 edges: `REGISTERS` / `ROUTES` / `REEXPORTS` first (they reuse existing passes), then `DECLARES_FIELD` / `READS_FIELD` / `WRITES_FIELD`, then the two slicers | §3.2 orphan share roughly halved for decorated functions; bug-localisation and contract tracks beat the text-search baseline at equal budget |
| **3** | §4.4 exemplar slicer | Feature track: definition, registration and test all covered in ≥ 70% of instances within budget |
| **4** | A pre-registered model study on a *new, broader* task pool (bug localisation, schema change, feature, refactor), with more tasks than seeds (the confirmation and ablation studies showed single-run noise of ±1–2 cells per 21) | Separate plan, approved before any GPU run |

## 7. Limits of this audit

- **The static-error mining replays edit text on start trees.** 12 edits fell back to the reported line span. Its import and arity checks use a naive resolver; the false positives are listed in `static_summary.json` and §3.1. The headline counts use only pyflakes undefined names and syntax errors.
- **Token components come from two sources.** Some are model-reported (prompt tokens) and some are harness-tokenizer counts (ratio ≈ 1.02). History after compaction is estimated as the remainder.
- **The graph coverage counts are upper bounds** on unreached code: some functions are dead or only test-called.
- **None of the proposals has been run.** Impact statements are expectations to be checked by the benchmark in §5, not results.
