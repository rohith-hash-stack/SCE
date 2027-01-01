# PRISM wiring inventory: what reaches the agent, and what does not

**What this is:** a read-only inventory of every module, class, function and method under `src/prism/` (1,818 definitions in 152 files), classified by whether it runs in a live agent run and whether its output reaches the model.
- **Nothing changed:** no production code, no GPU, and the frozen R4 records are untouched.
- **Complete list:** the per-definition list is `docs/architecture/wiring_inventory/classified.json`.
- **Reproduction:** the scripts that produced it are in the same directory.

**This inventory finds one wiring bug, in addition to dropped work:**
- **The bug:** `prism_change_context` rejects the `path:line` form that its own parameter description invites. **63 of its 157 calls in the studies (40%) returned an error** (§3.1).
- **Dropped work:** tool set-up recomputes behavioural contracts, the flow and hierarchy analysis, and a distance engine after every rebuild, about 1.6–2.7 s per edit. None of it is read (§3.2).

## 1. Method

1. **Dynamic trace of live runs.**
   - **Setup:** five recorded runs were replayed through the real harness (`runner.run_task`, harness version 3, arm PRISM_GW_Q, the same menu as PRISM_GW_N plus the timeout warning) with a scripted model returning the recorded replies:
     - bd-delete-08/904 (werkzeug), bd-signature-05/904 (cattrs), bd-move-02/904 (cattrs), p3-hidden-10/904 (werkzeug), bd-delete-04/904 (marshmallow);
     - 213 turns in all, covering every task family.
   - **Recording:** a profile hook recorded every `src/prism` function executed, by phase:
     - `index`: `WorkingIndex._build`, the full build after each edit;
     - `tool`: `ToolLayer.call`;
     - `gateway`: `Gateway.before`, `after`, `status`, `after_rejection`;
     - `gateway_init`: gateway construction and snapshots;
     - `setup`: imports and runner set-up.
   - **Second trace** (`trace_live2.py`, 3 of the runs): additionally marks functions that run only to build the change-context sections the menu's renderer throws away.
2. **Resolved static graph of this codebase.**
   - PRISM indexed `src/`, `harness/`, `tests/`, `kaggle/` and the scripts under `docs/`: 18,776 symbols, 29,745 graph edges, 5,857 reference edges.
   - Reachability was walked from four sets of roots: the executed functions; `harness/experiments/r3/` (all arms); the CLI and MCP endpoints; experiment scripts; and tests. Only confident call/instantiation edges, overrides (base to override) and non-import reference edges were followed.
3. **Name pass.** Some calls the graph cannot resolve: methods on receivers of unknown type, AST visitors, pytest hooks. Definitions that were otherwise unreached were checked by name against the bodies of executed functions and against every file, then re-classified.
4. **Attribute pass.**
   - **Schema:** werkzeug was indexed and its stored schema dumped: `SymbolInfo` fields, graph node and edge attributes, reference-edge attributes, builder state, the tag matrix (`schema_werkzeug.json`).
   - **Reads:** each key was looked up in the source of the functions that ran in tool or gateway phase (`attr_reads.txt`).
   - **Outputs:** the full tool outputs of the five traced runs were searched for each signal.

### Categories

| Code | Category | Meaning |
|---|---|---|
| **A** | Active | Runs in a live run, at tool or gateway time, and feeds a tool output or gateway note. |
| **Ad** | Active, dropped by renderer | Runs at tool time only to fill change-context sections that `ToolLayer._menu_change_context` never shows. |
| **Ai** | Active, computed at install, never read | Runs in `ToolLayer._install` after every rebuild. No menu tool reads it. |
| **I** | Index/setup-time only | Runs only while building the index, or in runner set-up. Whether its product reaches the model is settled per attribute in §4. |
| **Lp** | Live path, not exercised | Reachable through resolved edges from executed code, but not executed in these five Python runs: other languages (JS/TS/Go/Java/C#), branches, error paths. |
| **Ln** | Live path by name | As Lp, but only through a name match (a method on a receiver of unknown type). Lower confidence. |
| **Sh** | Stranded: other harness arms | Reached only from `harness/experiments/r3` code paths of earlier arms or tools that the menu arms do not offer (`prism_digest`, `prism_ask`, `prism_search`, `prism_blast_radius`, `prism_new_function_context`, the `surface` envelope). |
| **Sc** | Stranded: CLI/MCP | Reached only from `prism` CLI commands or MCP tools that no agent run calls. |
| **Se** | Stranded: experiment scripts | Reached only from `harness/experiments/r4/...`, `docs/` or `kaggle/` scripts. |
| **St** | Stranded: tests only | Referenced only by `tests/`. |
| **Su** | Stranded: unreachable PRISM code | Referenced only by other unreached PRISM code. |
| **D** | Dead | No reference anywhere except its own definition (verified with `grep -w` over the repository). |
| **Im** | Implicit | Dunder methods, visitors and hooks called by Python or a framework, not reached here. |
| **Dc** | Data class | A class with no methods; its use is visible through the functions that build it. |

## 2. Totals

All 1,818 definitions. Classes are classified by the best category among their methods.

| A | Ad | Ai | I | Lp | Ln | Sh | Sc | Se | St | Su | D | Im | Dc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 334 | 20 | 85 | 239 | 299 | 97 | 222 | 219 | 57 | 108 | 29 | 17 | 19 | 73 |

**Reading:**
- **What does useful work in a live run:** about a quarter of the definitions, 334 Active plus the index work in §4 that feeds the graph.
- **What runs and is thrown away:** another 105 definitions (Ad and Ai) run during a live run, and their result never reaches the model.
- **What never runs live:** 606 definitions (Sh, Sc, Se, St, Su) are reachable only from surfaces the agent does not use.
- **What is dead:** 17 definitions.

## 3. Findings not in the previous audit

### 3.1 `prism_change_context` rejects the input form it advertises

- **The contract:** the menu's parameter description (`loop.py` `_SYMBOL_PARAM`) says: "Qualified name, e.g. `pkg.module.Class.method`, **or `path:line`**".
- **Where it works:** `prism_find_references` and `prism_read_code` resolve `path:line` through `ToolLayer._find_target`.
- **Where it fails:** `prism_change_context` passes the string straight to `server.prism_change_context`, which accepts only qualified names.
- **Effect** in the confirmation and ablation logs (PRISM_GW_N and PRISM_GW_P): **63 of 157 `prism_change_context` calls (40%) returned "error: invalid symbol name"**:

  | Argument form | Calls that failed |
  |---|---|
  | `path:line` (the documented form) | 38 |
  | `module:function` | 22 |
  | a bare path | 3 |

  In bd-delete-08 the agent's first call is always `werkzeug._reloader:_get_args_for_reloading`, which fails. It then falls back to `prism_find_references`.
- **Fix:** route the argument through `_find_target`, as the other two tools do. Trivial, and needed before any study of change-context content.

### 3.2 Tool set-up recomputes unused analyses after every rebuild

`ToolLayer._install` (`harness/experiments/r3/tools.py`) runs whenever the working index was rebuilt, i.e. on the first tool call after every applied edit. It builds a `RepoContext` with:
- `compute_or_load_contracts` (`graph/contracts.py`, `runtime/contract_cache.py`: every function's signature, purity, effects, exceptions, complexity);
- `compute_hierarchical_profile` (`graph/hierarchy.py` → `graph/flows.py`, `graph/symbol_archetype.py`, `graph/subsystems.py`, `graph/repository_profile.py`, `analysis/flow_engine.py`: the absorbing-Markov flow analysis);
- a `DistanceEngine` with `SemanticMetamodel` (`slicer/distance.py`, `graph/metamodel.py`).

**Nobody reads it.** `server.prism_change_context`, the only MCP function the menu calls, reads only `repo_ctx.builder` and `repo_ctx.repo_root`. These 85 definitions (Ai) run and are discarded.

**Measured cost per rebuild**, in addition to the full index rebuild itself:

| Repository | Contracts | Hierarchy | Full rebuild (paid on every edit) |
|---|---|---|---|
| werkzeug | 2.1 s | 0.6 s | 9.5 s |
| cattrs | 1.2 s | 0.4 s | 4.0 s |

### 3.3 The change context computes eight sections and shows about four

From the second trace, functions that run only for sections `_menu_change_context` drops (Ad):

| Dropped section | Functions | What the model never sees |
|---|---|---|
| Group and codebase map | `impact/groups.py` `GroupIndex.summary`, `GroupIndex.codebase` | the directory's API, cross-group call flows, the largest groups |
| Siblings and conventions | `impact/style.py` `siblings`, `conventions`, `_callees`, `_decorators`, `_functions`, `_words`, `_top` | the two closest functions' full code; the group's exception, logging, naming and decorator conventions with evidence counts |
| Callees | `impact/dependencies.py` `DependencyAnalyzer.callees` | what the anchor's callees raise, return empty, or change |
| Callers' code | `impact/context.py` `caller_excerpt`, `_fence` | the call sites' surrounding code |
| Markdown render | `impact/context.py` `render` | used only to count tokens for the budget; the menu renders the JSON again |
| Digest facts other than exits | parts of `summaries/digest.py` (callback resolution, name resolution, argument elision) | the digest also records entry (the function is a registered route or handler), decorator, dynamic dispatch, catch, flow, state, read and call facts; the menu keeps only `return`/`raise`/`yield` lines and their conditions |
| Impact details | — (fields of `ctx.impact`) | the names of the tests that reach the anchor, and the entry points reached (only the counts are shown) |

### 3.4 Index-time products nobody reads

| Product | Computed by | Size on werkzeug | Read live by | Reaches the model |
|---|---|---|---|---|
| Tag matrix and node `tags` (`#state_mutation`, `#property`, `#error_handler`, `#dynamic_hazard`, `#io_sink`, `#pure_transform`) | `tagger/engine.py`, `tagger/rules.py` (19 definitions, index-only) | 3,023 nodes carry a `tags` field (1,047 tag assignments) | `FlowEngine._tags_of` and `DistanceEngine`, both in the unused set-up (§3.2) | **no** (0 occurrences in the traced outputs) |
| Call-site context on each resolved call: `call_kind`, `inside_loop`, `inside_try_catch`, `guarded_by_null_check`, `args_passed_count`, `argument_flow`, `bound_to`, `call_site_role`, `is_return_bound` | `graph/call_site.py` (21 definitions, index-only) | 2,553 edges × 9 fields | three fields by `graph/flows.py` (unused set-up); six by **nothing** | **no** |
| `dispatch_of` (the target a tentative dispatch edge stands for) | `concrete_builder` | 46 edges | **nothing**, at index time either | no |
| Unresolved-dispatch sentinels (`sentinel_type`, `call_site_file`, `call_site_line`, `call_site_expr`) | `concrete_builder`, `graph/call_site.py` `detect_call_site_hazard` | 850 nodes | `hazard_type` / `target_object` / `candidates` by the digest; the rest by nothing | partly: digest "by name" facts, only in non-menu outputs |
| `external_bases` | `concrete_builder` | 41 nodes | nothing | no |
| `SymbolInfo.nested_in_function`, `SymbolInfo.aliases` | symbol table | 172 / 0 | nothing live / used in resolution | no |
| `export_registry` (barrels and re-exports) | symbol table | — | `_resolve_reference_chain` (resolution only) | indirectly: resolution only, never listed as places |
| Builder internals (`_attr_type_index`, `_class_name_index`, `_return_class_cache`, `_methods_by_class`, `_path_partitions`, `_def_key_by_span`) | `concrete_builder` | 131–2,515 entries | resolution at index time only | no |

### 3.5 Capabilities that never run in a live run

| Capability | Category | Reached only from |
|---|---|---|
| Four-axis extractors (`semantics/substance.py`, `form.py`, `output.py`, `role.py`, `extractor.py`, `triad.py`) | Sh / St | `surface/build.py` and `packer/` through earlier arms' tools and the MCP `prism.slice` |
| Capability profiles (`semantics/capabilities.py`, `profile_cache.py`, `primitives*.py`) | Sh / Lp / St | NLQ search (`prism_ask`, `prism_search`) and the dependency summariser |
| Continuous Dijkstra, causal weights, data-flow front-ends (`traversal/continuous_dijkstra.py`, `causal_weights.py`, `data_flow_{py,go,ts}.py`) | Sh; the `extract_*` and `compute_causal_weights` entry points are **dead** | `surface/build.py` |
| Submodular knapsack and blast radius (`packer/submodular_knapsack.py`, `blast_radius.py`, `candidate_index.py`) | Sh / Sc | `prism.slice`, `get_symbol_context` (MCP), earlier arms' `prism_blast_radius` |
| Variable-resolution slicer (`slicer/knapsack.py`, `compressor.py`, `blueprint.py`, `universal_slicer.py`) | Sc / St | CLI and MCP `get_symbol_context` |
| **Call-breakage checker** (`impact/breaks.py`) | Lp (only the `new_code` branch of `ChangeContextBuilder.build`) / Se | experiment scripts; the menu never passes `new_code` |
| New-function context (`impact/newcode.py`) | Sh | the retired `prism_new_function_context` tool |
| Test context (`impact/testcontext.py`) and overview (`impact/overview.py`) | Se / Su | experiment scripts |
| Runtime tracing and reconciliation (`runtime/tracer.py`, `reconciler.py`, `trace_ingester.py`, `trace_validator.py`) | Sc / Lp | the `prism trace` CLI |
| Incremental index cache (`runtime/index_cache.py`) | Lp (15, not exercised) | `build_pipeline(use_cache=True)`; the harness always passes `use_cache=False` |
| Subgraph validator (`graph/subgraph_validator.py`) | St | tests only |
| Tag-expression query (`query/tag_filter.py`), routing (`query/route.py`) | St / Su / Se | tests and scripts |
| Surface envelope (`surface/*`) | Sh / St / I | earlier arms; `surface/models.py` classes are imported but unused |
| Breadcrumbs (`graph/render_breadcrumbs.py`) | Se | scripts |
| Debug recorder and timeline, Copilot export (`debug/*`) | Sc / Su | CLI |

### 3.6 Dead code (17 definitions)

Each was verified with a repository-wide `grep -w`: the only occurrence is its own definition.

| File | Definitions |
|---|---|
| `traversal/data_flow_py.py`, `data_flow_go.py`, `data_flow_ts.py` | `extract_*_data_flow` (the `compute_*_data_flow_edges` functions next to them are used) |
| `traversal/causal_weights.py` | `compute_causal_weights` |
| `traversal/_cache_keys.py` | `graph_cache_key` |
| `cache/sqlite_cache.py` | `invalidate_file_cache_entry`, `clear_file_cache` |
| `packer/submodular_knapsack.py` | `reset_profile`, `get_profile` |
| `query/tag_filter.py` | `_build_tag_bit_lookup` |
| `semantics/_ast_utils.py` | `node_source` |
| `semantics/capabilities.py` | `_groups` |
| `slicer/semantic_topology_score.py` | `_compute_max_dominant_hop_distance` |
| `graph/hierarchy.py` | `HierarchicalIntentProfile.subsystem_of` |
| `graph/symbol_table.py` | `ExportRegistry.all_whitelist` |
| `runtime/trace_ingester.py` | `AggregatedTrace.is_observed` |
| `analysis/hybrid_engine.py` | `node_observation` |

## 4. Stored fields, and whether they reach the model

From `schema_werkzeug.json` (3,668 symbols, 4,814 graph nodes, 5,458 edges, 1,738 reference edges), the reads in tool- and gateway-time code (`attr_reads.txt`), and the five runs' full tool outputs.

| Where | Field | Populated (werkzeug) | Read live | Reaches the model |
|---|---|---|---|---|
| `SymbolInfo` / node | `qualified_name`, `kind`, `file`, `line_range`, `module`, `enclosing_class` | all | yes | **yes**: names, locations, the structure of every tool output |
| `SymbolInfo` / node | `role` (implementation/test) | all | yes (filtering) | indirectly ("[test]" marks) |
| `SymbolInfo` / node | `language_id` | all | yes | no |
| `SymbolInfo` | `nested_in_function` | 172 | no | no |
| `SymbolInfo` | `aliases` | 0 | resolution | no |
| node | `tags` | 3,023 | only by the unused set-up | **no** |
| node | `external` | 1,181 | digest and import resolution | no (used for filtering) |
| node | `external_bases` | 41 | no | no |
| node | sentinel fields (`sentinel_type`, `call_site_file`, `call_site_line`, `call_site_expr`) | 850 / 62 | no | no |
| node | `hazard_type`, `target_object`, `identifier`, `candidates` | 62 / 788 | digest | only in digest facts the menu drops |
| edge | `relation` | 5,458 | yes | **yes**, as caller / reference labels |
| edge | `sites` (call positions) | 3,423 | yes (`reference_places`) | **yes**: every place's line |
| edge | `kind` (TENTATIVE_CALL), `via` (name_match), `reason` | 307 / 52 / 2 | yes | **yes**: "possible" references and their reason |
| edge | `dispatch_of` | 46 | **no code reads it** | no |
| edge | `call_kind`, `inside_try_catch`, `guarded_by_null_check` | 2,553 each | only by the unused set-up (`graph/flows.py`) | **no** |
| edge | `inside_loop`, `args_passed_count`, `argument_flow`, `bound_to`, `call_site_role`, `is_return_bound` | 2,553 each | **no** | **no** |
| reference edge | `ref_kinds`, `lines`, `count` | 1,738 | yes | **yes**: the labels (import, annotation, value, …) and lines |
| builder | `graph`, `reference_graph`, `symbol_table`, `_def_nodes`, `_import_maps`, `_parsed_files` | — | yes | through the tools |
| builder | `export_registry` | — | resolution only | **no**: barrel lines are never listed as places |
| tag matrix | the six tags above | 1,047 tag assignments | only by the unused set-up | **no** |
| contracts (set-up) | signature, purity, effects, exceptions, complexity, visibility, deprecation | every function | **no** (§3.2) | **no** |
| digest (per anchor) | signature, entry, decorator, dynamic, raise, catch, return, yield, flow, state, read, call facts | per call | yes | **only** `return`/`raise`/`yield` with conditions |
| change context | group, codebase, callees, conventions, siblings, caller code, test names, entry points reached | per call | computed | **no** (§3.3) |

**Signals actually seen in the five runs' tool outputs:**
- **Present:** names, lines, statements, "possible" references, text mentions, impact counts, exits.
- **Absent:** tags, call-site context, effects, conventions, siblings, callers' code, contracts and runtime confirmation (0 occurrences each).

## 5. What to wire in alongside Proposals 1–4

Ordered by cost and benefit. Proposals 1–4 are in `TASK_GENERAL_PRISM_AUDIT.md` §4.

| # | Item | Why | Pairs with | Cost |
|---|---|---|---|---|
| W1 | Resolve `prism_change_context`'s argument through `ToolLayer._find_target` (`path:line`, `module:func`) | 40% of its calls fail today (§3.1) | all | trivial |
| W2 | Make `_install` lazy: build contracts, hierarchy and the distance engine only when a tool that reads them is called (none in the menu) | about 1.6–2.7 s saved per edit (§3.2); latency budget for the guardrail | P1 | trivial |
| W3 | Per-file incremental re-index instead of a full rebuild per edit: reuse `parser/cache.py` (content-hash ASTs) and per-file symbol-table updates; `runtime/index_cache.py` is whole-repository only today | a full rebuild costs 4–10 s per edit; P1 needs a sub-second per-file view | P1 | medium |
| W4 | Reuse `impact/breaks.py` (`BreakChecker`, `bind`) for P1's arity checks, and `export_registry` / `resolve_export` for its import checks | already written and tested; avoids the naive resolver's false positives (audit §3.1) | P1 | low |
| W5 | Surface `DependencyAnalyzer.callees` (computed and dropped) as one line per callee: raises / may return None / changes state | the bug-localisation signal along a path | P3 | low |
| W6 | Surface the digest's non-exit facts compactly: entry (registered route/handler), dynamic dispatch, catch, state written | wiring and bug localisation; already computed per call | P3 | low |
| W7 | Annotate each caller line with the call-site context already stored on its edge (`inside_try_catch`, `guarded_by_null_check`, `is_return_bound`, `call_kind`) | "caller ignores the result / catches the error / awaits it" without reading the caller; 2,553 edges carry it unused | P3, P1 (break severity) | low |
| W8 | List `export_registry` re-export lines as places in `prism_find_references` / the worklist | barrel updates for renames, moves and deletes | P3 (`REEXPORTS`) | low |
| W9 | Re-use `impact/style.py` siblings and conventions (computed and dropped today) as P4's candidate set, re-ranked by four-axis masks (`semantics/*`, not run live today) | P4 needs both; one is already computed per call | P4 | medium |
| W10 | Tags from `tagger/` as a cheap substitute for full four-axis extraction in P4's ranking | already computed for 3,023 nodes per index and never shown | P4 | low |
| W11 | Remove or park the 17 dead definitions; mark the CLI/MCP-only and earlier-arm-only modules as such | smaller surface; clarity about what the agent actually uses | — | trivial |

## 6. Limits

- **The trace covers five Python runs.** JS/TS/Go/Java/C# branches, error paths and the families' rarer branches appear as "Live path, not exercised" (299 definitions) rather than Active. They are wired, just not exercised here.
- **Resolved reachability misses dynamic calls** (methods on receivers of unknown type, visitors, hooks). The name pass recovers them conservatively, which moves definitions *towards* "used". So the Dead and Stranded counts are lower bounds on what is truly unused.
- **"Reaches the model" is judged** from the live code's reads and the five runs' outputs, not proven for every possible output.
- **The Ad category comes from a second trace of three runs.** A function used both for a dropped section and a shown one stays Active.

## 7. Module-by-module table

Counts of definitions per category (codes in §1). The per-definition list, with phases, is `wiring_inventory/classified.json`.

| Module | Defs | A | Ad | Ai | I | Lp | Ln | Sh | Sc | Se | St | Su | D | Im | Dc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `analysis/flow_engine.py` | 33 |  |  | 30 | 1 |  | 1 |  |  |  |  | 1 |  |  |  |
| `analysis/hybrid_engine.py` | 11 |  |  |  |  | 7 | 2 |  |  |  |  | 1 | 1 |  |  |
| `cache/sqlite_cache.py` | 7 |  |  |  |  |  |  | 5 |  |  |  |  | 2 |  |  |
| `cli.py` | 20 | 1 |  |  | 2 | 1 |  |  | 16 |  |  |  |  |  |  |
| `debug/copilot.py` | 6 |  |  |  |  |  |  |  | 6 |  |  |  |  |  |  |
| `debug/recorder.py` | 23 |  |  |  |  |  | 5 |  | 15 |  |  | 3 |  |  |  |
| `debug/timeline.py` | 7 |  |  |  |  |  |  |  | 7 |  |  |  |  |  |  |
| `deps/discover.py` | 11 |  |  |  |  | 9 | 2 |  |  |  |  |  |  |  |  |
| `deps/headers.py` | 6 |  |  |  |  | 6 |  |  |  |  |  |  |  |  |  |
| `deps/host.py` | 11 |  |  |  |  | 11 |  |  |  |  |  |  |  |  |  |
| `deps/index.py` | 4 |  |  |  |  | 4 |  |  |  |  |  |  |  |  |  |
| `deps/shadow.py` | 6 |  |  |  |  | 6 |  |  |  |  |  |  |  |  |  |
| `deps/store.py` | 8 |  |  |  |  | 4 | 4 |  |  |  |  |  |  |  |  |
| `deps/summarizer.py` | 20 |  |  |  |  | 16 | 3 |  |  |  |  |  |  | 1 |  |
| `engine.py` | 18 |  |  |  |  | 2 |  | 2 | 13 |  |  |  |  |  | 1 |
| `external/index.py` | 29 |  |  |  |  | 9 | 2 |  | 15 |  | 1 | 1 |  |  | 1 |
| `external/locator_ts.py` | 17 |  |  |  |  | 2 | 6 |  |  |  |  | 9 |  |  |  |
| `gateway/gateway.py` | 78 | 58 |  |  | 5 | 14 |  |  |  |  | 1 |  |  |  |  |
| `gateway/snippet.py` | 7 | 7 |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `gateway/text_mentions.py` | 11 | 11 |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `git_files.py` | 2 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `graph/call_site.py` | 33 | 8 |  |  | 20 | 3 | 2 |  |  |  |  |  |  |  |  |
| `graph/concrete_builder.py` | 169 | 16 |  |  | 113 | 35 |  | 1 | 1 |  |  | 1 |  |  | 2 |
| `graph/contracts.py` | 29 |  |  | 24 |  | 4 | 1 |  |  |  |  |  |  |  |  |
| `graph/decorator_kinds.py` | 19 | 18 |  |  |  | 1 |  |  |  |  |  |  |  |  |  |
| `graph/effects_rules.py` | 3 |  |  | 2 |  |  |  |  |  |  |  |  |  |  | 1 |
| `graph/entry_points.py` | 28 | 14 |  |  |  | 6 | 2 |  |  | 6 |  |  |  |  |  |
| `graph/flows.py` | 8 |  |  | 6 |  |  | 2 |  |  |  |  |  |  |  |  |
| `graph/guard.py` | 13 |  |  |  |  | 11 | 1 |  |  |  |  |  |  |  | 1 |
| `graph/hierarchy.py` | 6 |  |  | 1 |  |  |  |  | 4 |  |  |  | 1 |  |  |
| `graph/import_roots.py` | 6 | 2 |  |  | 4 |  |  |  |  |  |  |  |  |  |  |
| `graph/js_test_blocks.py` | 16 |  |  |  | 5 | 10 |  |  |  |  |  |  |  |  | 1 |
| `graph/legacy_names.py` | 2 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |  |
| `graph/metamodel.py` | 7 |  |  | 3 |  |  | 2 |  |  |  |  |  |  |  | 2 |
| `graph/references.py` | 25 | 2 |  |  | 23 |  |  |  |  |  |  |  |  |  |  |
| `graph/registrations.py` | 13 | 6 |  |  |  | 7 |  |  |  |  |  |  |  |  |  |
| `graph/render_breadcrumbs.py` | 10 |  |  |  |  |  | 1 |  |  | 8 | 1 |  |  |  |  |
| `graph/repository_profile.py` | 3 |  |  | 1 |  |  | 2 |  |  |  |  |  |  |  |  |
| `graph/robot_framework.py` | 22 |  |  |  |  | 18 |  |  |  |  |  |  |  |  | 4 |
| `graph/subgraph_validator.py` | 24 |  |  |  |  |  | 4 |  |  |  | 18 |  |  | 2 |  |
| `graph/subsystems.py` | 5 |  |  | 3 |  |  | 2 |  |  |  |  |  |  |  |  |
| `graph/symbol_archetype.py` | 2 |  |  | 2 |  |  |  |  |  |  |  |  |  |  |  |
| `graph/symbol_table.py` | 48 | 13 |  |  | 22 | 6 | 2 |  |  |  | 1 | 1 | 1 |  | 2 |
| `history.py` | 20 |  |  |  | 5 |  | 5 |  |  | 8 |  |  |  |  | 2 |
| `impact/breaks.py` | 18 |  |  |  |  | 4 | 1 |  |  | 12 |  | 1 |  |  |  |
| `impact/context.py` | 18 | 14 | 3 |  |  | 1 |  |  |  |  |  |  |  |  |  |
| `impact/dependencies.py` | 26 | 23 | 1 |  |  | 2 |  |  |  |  |  |  |  |  |  |
| `impact/dependents.py` | 6 | 2 |  |  |  | 4 |  |  |  |  |  |  |  |  |  |
| `impact/enclosing.py` | 3 | 2 |  |  |  | 1 |  |  |  |  |  |  |  |  |  |
| `impact/groups.py` | 6 | 4 | 2 |  |  |  |  |  |  |  |  |  |  |  |  |
| `impact/newcode.py` | 9 |  |  |  |  |  |  | 9 |  |  |  |  |  |  |  |
| `impact/overview.py` | 11 |  |  |  |  |  | 2 |  |  | 9 |  |  |  |  |  |
| `impact/style.py` | 10 | 3 | 7 |  |  |  |  |  |  |  |  |  |  |  |  |
| `impact/testcontext.py` | 8 |  |  |  |  |  | 3 |  |  | 3 |  | 2 |  |  |  |
| `language_tiers.py` | 2 |  |  |  |  |  |  | 1 |  |  |  |  |  |  | 1 |
| `mcp/auth.py` | 9 | 4 |  |  | 2 | 2 |  |  | 1 |  |  |  |  |  |  |
| `mcp/cache.py` | 13 | 6 |  |  | 1 | 1 |  |  | 4 |  |  |  |  |  | 1 |
| `mcp/security.py` | 7 | 2 |  |  |  | 2 |  |  | 1 |  |  |  |  |  | 2 |
| `mcp/server.py` | 21 | 5 |  |  |  |  |  | 4 | 12 |  |  |  |  |  |  |
| `packer/blast_radius.py` | 5 |  |  |  |  |  |  | 4 |  |  |  |  |  |  | 1 |
| `packer/candidate_index.py` | 11 | 3 |  |  |  | 1 |  | 7 |  |  |  |  |  |  |  |
| `packer/submodular_knapsack.py` | 30 |  |  |  | 1 | 4 |  | 14 | 7 |  |  |  | 2 |  | 2 |
| `parser/__init__.py` | 2 |  |  |  |  |  | 1 |  |  |  |  |  |  |  | 1 |
| `parser/cache.py` | 6 |  |  |  | 4 |  |  | 1 |  |  | 1 |  |  |  |  |
| `parser/lang_config.py` | 8 | 6 |  |  | 2 |  |  |  |  |  |  |  |  |  |  |
| `parser/queries.py` | 2 |  |  |  | 2 |  |  |  |  |  |  |  |  |  |  |
| `parser/tree_sitter_loader.py` | 8 | 3 |  |  | 2 |  |  |  | 1 |  |  |  |  |  | 2 |
| `query/errors.py` | 3 |  |  |  |  | 2 |  |  |  |  |  |  |  |  | 1 |
| `query/locate.py` | 3 | 1 |  |  |  |  |  |  |  |  | 2 |  |  |  |  |
| `query/nlq.py` | 25 |  |  |  |  |  | 2 | 20 |  | 3 |  |  |  |  |  |
| `query/route.py` | 4 |  |  |  |  |  |  |  |  | 4 |  |  |  |  |  |
| `query/schema.py` | 3 |  |  |  |  | 2 |  |  | 1 |  |  |  |  |  |  |
| `query/tag_filter.py` | 21 |  |  |  |  |  | 3 |  |  |  | 10 | 7 | 1 |  |  |
| `runtime/contract_cache.py` | 5 |  |  | 5 |  |  |  |  |  |  |  |  |  |  |  |
| `runtime/flow_cache.py` | 8 |  |  | 6 |  | 2 |  |  |  |  |  |  |  |  |  |
| `runtime/index_cache.py` | 15 |  |  |  |  | 15 |  |  |  |  |  |  |  |  |  |
| `runtime/reconciler.py` | 29 |  |  |  |  | 7 | 5 |  | 13 |  | 2 |  |  |  | 2 |
| `runtime/trace_ingester.py` | 12 |  |  |  |  |  |  |  | 10 |  |  |  | 1 |  | 1 |
| `runtime/trace_validator.py` | 9 |  |  |  |  |  | 2 |  | 4 |  |  |  |  |  | 3 |
| `runtime/tracer.py` | 15 |  |  |  |  | 13 |  |  |  |  |  |  |  | 2 |  |
| `scanner/entrypoint_gate.py` | 5 | 2 |  |  |  |  |  |  |  |  | 2 |  |  |  | 1 |
| `scanner/path_norm.py` | 1 |  |  |  |  |  |  |  |  |  | 1 |  |  |  |  |
| `semantics/_ast_utils.py` | 10 |  |  |  |  |  |  | 8 |  |  |  | 1 | 1 |  |  |
| `semantics/bitmask.py` | 4 |  |  |  | 1 | 1 |  |  |  |  | 1 |  |  |  | 1 |
| `semantics/canonical_sinks.py` | 1 |  |  |  | 1 |  |  |  |  |  |  |  |  |  |  |
| `semantics/capabilities.py` | 14 |  |  |  |  | 5 | 2 | 4 |  |  | 2 |  | 1 |  |  |
| `semantics/class_extractor.py` | 4 |  |  |  |  |  |  |  |  |  | 2 |  |  |  | 2 |
| `semantics/contract_axis.py` | 13 | 2 |  |  |  |  |  |  | 7 | 1 | 3 |  |  |  |  |
| `semantics/extractor.py` | 3 |  |  |  |  |  |  | 2 |  |  | 1 |  |  |  |  |
| `semantics/form.py` | 10 |  |  |  |  |  |  | 9 |  |  | 1 |  |  |  |  |
| `semantics/output.py` | 12 |  |  |  |  |  |  | 11 |  |  | 1 |  |  |  |  |
| `semantics/primitives.py` | 9 |  |  |  |  | 5 | 3 |  |  |  |  | 1 |  |  |  |
| `semantics/profile_cache.py` | 6 |  |  |  |  |  |  | 6 |  |  |  |  |  |  |  |
| `semantics/role.py` | 2 |  |  |  |  |  |  | 2 |  |  |  |  |  |  |  |
| `semantics/substance.py` | 20 |  |  |  | 1 | 8 |  | 10 |  |  | 1 |  |  |  |  |
| `semantics/triad.py` | 10 |  |  |  |  |  |  | 9 |  |  |  |  |  | 1 |  |
| `serializers/json_debug.py` | 2 |  |  |  |  |  |  |  | 2 |  |  |  |  |  |  |
| `serializers/markdown.py` | 20 |  |  |  |  |  |  |  | 19 |  |  |  |  |  | 1 |
| `slicer/blueprint.py` | 8 |  |  |  |  |  |  |  | 6 |  |  |  |  |  | 2 |
| `slicer/compressor.py` | 36 |  |  |  |  |  | 12 |  | 4 |  | 6 |  |  | 13 | 1 |
| `slicer/distance.py` | 11 |  |  | 2 |  |  |  |  | 8 |  |  |  |  |  | 1 |
| `slicer/knapsack.py` | 20 |  |  |  |  | 2 |  |  | 16 |  |  |  |  |  | 2 |
| `slicer/semantic_topology_score.py` | 4 |  |  |  |  |  |  |  |  |  | 3 |  | 1 |  |  |
| `slicer/tokenizer.py` | 13 | 5 |  |  | 1 | 5 |  | 2 |  |  |  |  |  |  |  |
| `slicer/universal_slicer.py` | 16 |  |  |  |  |  | 1 |  |  |  | 15 |  |  |  |  |
| `summaries/cards.py` | 7 |  |  |  |  |  |  |  | 6 | 1 |  |  |  |  |  |
| `summaries/digest.py` | 101 | 80 | 7 |  |  | 11 | 1 |  |  |  | 2 |  |  |  |  |
| `summaries/index.py` | 13 |  |  |  |  |  | 2 | 9 | 2 |  |  |  |  |  |  |
| `summaries/lint.py` | 6 |  |  |  |  |  |  |  | 5 | 1 |  |  |  |  |  |
| `summaries/pipeline.py` | 13 |  |  |  |  |  |  |  | 12 | 1 |  |  |  |  |  |
| `surface/build.py` | 18 |  |  |  |  |  |  | 17 | 1 |  |  |  |  |  |  |
| `surface/causal_path.py` | 12 |  |  |  |  |  |  | 12 |  |  |  |  |  |  |  |
| `surface/models.py` | 22 |  |  |  |  |  |  |  |  |  |  |  |  |  | 22 |
| `surface/parser.py` | 24 |  |  |  |  |  |  |  |  |  | 24 |  |  |  |  |
| `surface/renderer.py` | 27 |  |  |  |  |  |  | 26 |  |  |  |  |  |  | 1 |
| `tagger/engine.py` | 15 |  |  |  | 15 |  |  |  |  |  |  |  |  |  |  |
| `tagger/rules.py` | 4 |  |  |  | 1 |  |  |  |  |  |  |  |  |  | 3 |
| `traversal/_cache_keys.py` | 28 | 7 |  |  | 5 | 4 | 2 | 6 |  |  | 1 |  | 1 |  | 2 |
| `traversal/_data_flow_common.py` | 8 |  |  |  |  | 3 |  | 5 |  |  |  |  |  |  |  |
| `traversal/causal_weights.py` | 9 |  |  |  |  |  |  | 8 |  |  |  |  | 1 |  |  |
| `traversal/continuous_dijkstra.py` | 7 |  |  |  |  |  | 2 | 5 |  |  |  |  |  |  |  |
| `traversal/data_flow.py` | 7 |  |  |  |  |  | 2 |  |  |  | 5 |  |  |  |  |
| `traversal/data_flow_go.py` | 2 |  |  |  |  |  |  | 1 |  |  |  |  | 1 |  |  |
| `traversal/data_flow_py.py` | 2 |  |  |  |  |  |  | 1 |  |  |  |  | 1 |  |  |
| `traversal/data_flow_ts.py` | 2 |  |  |  |  |  |  | 1 |  |  |  |  | 1 |  |  |
| **All 125 files** | **1818** | **334** | **20** | **85** | **239** | **299** | **97** | **222** | **219** | **57** | **108** | **29** | **17** | **19** | **73** |