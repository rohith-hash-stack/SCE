# Single-turn vs multi-turn PRISM: a conflict audit

**Status:** the recommendation (option A, with explicit caps and truncation from B) is implemented and verified in
`docs/architecture/OPTION_A_VERIFY.md`. C1–C6 are addressed there. The text below is the audit as written.

**Read-only.** No production code was changed and no Kaggle or GPU job was run. The frozen R4 records (`e2c1afbe`,
`731eb225`, `b9c82637`, `154fbd11`) are untouched. The measurements in section 3 ran offline, from scripts outside the
repository, against the R4 / Phase 2 clones. Their raw output is in `single_vs_multi_turn_measurements.json`, next
to this file. Line numbers refer to `39a28cfc`.

## Summary

**The two designs share a graph core and conflict at the interface and lifecycle level, not in their traversal
math.**

- **The single-turn packer never runs in the live arms.** Q, R and S expose three tools: `prism_change_context`,
  `prism_find_references` and `prism_read_code`. None of them calls the knapsack packer, topological decay, the
  3-hop candidate manifest or `prism.ask`.
- **The real conflicts sit in what the two paths share:**
  - the MCP server module and its process-global caches, which the harness writes into directly;
  - `ChangeContextBuilder`, which builds the full single-turn package on every multi-turn call;
  - one capped caller walk (`upstream_callers_by_hop`, 6 hops). It feeds the live "Impact" and "tests that reach it"
    counts without saying they are capped.
- **The multi-turn machinery lives only in the harness:** staleness handling, incremental re-index, the guardrail and
  the gateway. The shipped MCP server serves a stale snapshot after every edit until someone calls `reindex_repo`,
  which rebuilds the whole repository.

**Is "3 hops" the problem?** Measured on four repositories:

- A depth cap does drop real work. Some changed tests sit 8–9 hops from the code they test. sqlglot's
  `TokenizerCore._scan_string` has 2,579 transitive callers, of which 4 are within 3 hops and 2,520 beyond 6.
- But the larger blind spot is code with **no call path at all**, which no hop limit recovers:
  - `getattr(self, f"_first_of_{unit}")` dispatch (pendulum);
  - `f"{name}_sql"` generator dispatch (sqlglot);
  - dunder protocols: `__iter__`, `__deepcopy__`;
  - registrations through `partial(...)` (cattrs).

  Across 20 real bug-fix and field commits, 21 of 57 measured items had no call path, and 7 sat beyond 3 hops.

**Recommendation:** option **(A)**, a shared graph core with separate single-turn and session interfaces. Inside the
core, the few walks both use take an explicit mode and always report truncation, which is the useful part of (B).
Section 4 gives the reasons.

## 0. The two designs as they exist in the code

**There is no REST server and no `prism_full` in this repository.**

- No HTTP framework is imported anywhere under `src/prism/` for serving.
- The network surface is the MCP server's own transports, `prism mcp --transport stdio|sse|streamable-http`
  (`src/prism/cli.py:768-782`).
- The closest things to "`prism_full`" are:
  - `prism.explain(detail_level="full")` (`src/prism/mcp/server.py:621-648`), which is identical to `prism.slice`;
  - `get_symbol_context` (`server.py:117-118`).

| | Single-turn design | Multi-turn design |
|---|---|---|
| Entry points | CLI `prism query` / `causal-query` / `impact` / `ask` (`cli.py:264-766`); MCP `get_symbol_context`, `prism.slice`, `prism.explain`, `prism.blast_radius`, `prism.change_context`, `prism.ask` (`server.py:117-927`) | Harness `ToolLayer` (`harness/experiments/r3/tools.py`), exposed to the model as `prism_change_context`, `prism_find_references`, `prism_read_code` for the menu arms M–S (`harness/experiments/r3/loop.py:91-99, 232, 252-253`) |
| Index lifecycle | `GraphCache.get_or_index`: built once per repo path, served until `reindex_repo` (`src/prism/mcp/cache.py:120-126`) | `WorkingIndex.refresh` after every edit, incremental in R and S (`harness/experiments/r3/working_index.py:152-161`, `src/prism/graph/incremental.py`), re-injected into the server's cache (`tools.py:113-174`) |
| Answer shape | One budgeted package per question (`<prism_context>` envelope or Markdown) | Short per-turn answers, a live worklist (`src/prism/gateway/gateway.py:1166-1244`), post-edit notes (`src/prism/gateway/static_guard.py`) |
| Lives in | `src/prism/` (shipped) | `harness/experiments/r3/` (experiment code) and `src/prism/gateway/`, used only by the harness |

## 1. Hard-coded hop caps, decay, seed limits and budgets

**Columns:**

- **ST:** runs on a single-turn path (CLI / MCP).
- **Live:** runs inside the live arms Q, R or S.
- **Kind:** **R** marks a relevance bound (it shapes a ranking or a pack). **C** marks a completeness bound (it
  decides what an impact count or list includes).

Pure parser and render guards are left out: recursion depth, line lengths, character caps.

### 1a. Traversal depth and decay

| Constant | file:line | Value | Bounds | ST | Live | Kind |
|---|---|---|---|---|---|---|
| `CANDIDATE_INDEX_MAX_HOPS` | `src/prism/packer/candidate_index.py:61` | 3.0 | The downstream candidate manifest (two-pass retrieval, `prism.blast_radius`) | ✓ (`engine.py:297, 382, 675`; `server.py:731`) | ✗ | R |
| `UPSTREAM_WALK_MAX_HOPS` | `candidate_index.py:67` | 6 | `upstream_callers_by_hop` (`:293-300`), the transitive-caller walk | ✓ (`server.py:736`, `prism.blast_radius` callers) | **✓**: `impact/context.py:214` → the live "Impact: N transitive callers… tests that reach it" line (`tools.py:953-958`) | **C** |
| `DEFAULT_MAX_HOPS` (packer) | `src/prism/packer/submodular_knapsack.py:314` | 6.0 | Knapsack candidate horizon | ✓ | ✗ | R |
| `DEFAULT_UPSTREAM_MAX_HOPS` | `submodular_knapsack.py:321` | 1.5 | Upstream candidates: direct callers only | ✓ (`engine.py:41, 298`) | ✗ | R |
| `UPSTREAM_FRONTIER_CAP` | `submodular_knapsack.py:424` | 3 | At most 3 upstream callers per step | ✓ | ✗ | R |
| `DEFAULT_BETA`, `DEFAULT_DELTA_MAX` | `submodular_knapsack.py:315-316` | 0.10, 10 | Distance penalty in the knapsack value | ✓ | ✗ (the exemplar's `compute_candidate_value` is a scalar per part, not a traversal) | R |
| `ALPHA` (topological decay) | `src/prism/slicer/semantic_topology_score.py:75` | 0.20 | Score decay with distance | ✓ | ✗ | R |
| `HOP_DECAY` / `MAX_HOPS` | `src/prism/semantics/capabilities.py:49-50` | (1.0, 0.5, 0.25) / 2 | Capability propagation through callees | ✓ (`prism.ask` ranking, `semantics/triad.py:49`) | ✗ | R |
| `DEFAULT_D_MAX` | `src/prism/mcp/server.py:81` | 5.0 | `prism.slice` / `prism.explain` Dijkstra horizon | ✓ | ✗ | R |
| `compute_topological_distances(d_max=5.0)` | `src/prism/traversal/continuous_dijkstra.py:211-215` | 5.0 | Continuous-Dijkstra default | ✓ | ✓ through the Phase 2 slicers only, which pass their own bound | R |
| `DEFAULT_MAX_HOPS` (distance) | `src/prism/slicer/distance.py:39` | 10.0 | `DistanceEngine` | ✓ | ✗ (lazy in R and S: `tools.py:1477-1480`) | R |
| `--max-hops` | `src/prism/cli.py:469` | 6.0 | `prism causal-query` | ✓ | ✗ | R |
| `D_MAX` (backward slice) | `src/prism/slicer/bidirectional.py:38` | 6.0 | Arm S failure slice | ✗ | ✓ (S) | R |
| `forward_slice(d_max=3.0)` | `bidirectional.py:303` | 3.0 | Arm S "Who reads, writes or builds its fields" (`tools.py:1023-1051`) | ✗ | ✓ (S) | R, shown in an editing answer |
| `tests_of(max_hops=3)` | `src/prism/impact/exemplar.py:139` | 3 | Arm S exemplar's test part | ✗ | ✓ (S) | R |
| `dirty_files(hops=1)` | `src/prism/graph/incremental.py:129, 200` | 1 | Files re-resolved after an edit | ✗ | ✓ (R, S) | C (verified: 1,233/1,233 parity, `docs/r4/phase1/PHASE1_VERIFY.md`) |
| `EXPORT_RESOLUTION_MAX_DEPTH` | `src/prism/graph/symbol_table.py:634` | 5 | Re-export chain length | ✓ | ✓ | C (index) |
| `MAX_DEPTH` (flows) | `src/prism/graph/flows.py:34-35` | 20 / 500 nodes | Flow extraction | ✓ | ✗ | C |
| `MAX_PATH_LENGTH` | `src/prism/surface/causal_path.py:50` | 6 | `<causal_path>` block | ✓ | ✗ | R |

### 1b. Seed limits

| Limit | file:line | Value | ST | Live |
|---|---|---|---|---|
| `prism.slice` / `prism.explain`: one seed only; `seeds` with more than one element is rejected | `server.py:587-592` | 1 | ✓ | ✗ |
| Fuzzy seed suggestions | `submodular_knapsack.py:209-211` | threshold 0.6, top 5 | ✓ | ✗ (the menu tools resolve names with `_find_target`, `tools.py:373`) |
| Wiring lexical field rule: at most 3 declaring classes per name | `src/prism/graph/wiring.py:66` | 3 | ✗ | ✓ (S) |
| Benchmark-only anchors (not a product limit) | `harness/experiments/task_general/prism_bench.py` `ANCHORS` | 3 | — | — |

The live tools take one symbol per call; the model chooses how many calls to make. No live seed cap was found.

### 1c. Token and list budgets

| Constant | file:line | Value | ST | Live |
|---|---|---|---|---|
| `DEFAULT_TOKEN_BUDGET` (`get_symbol_context`) | `server.py:83` | 2,000 | ✓ | ✗ |
| `prism.slice` / `prism.explain` `budget_tokens` | `server.py:561, 626` | 4,000 | ✓ | ✗ |
| `BLAST_RADIUS_DEFAULT_BUDGET` / `BLAST_RADIUS_MAX_LISTED_CALLERS` | `server.py:653, 657` | 13,000 / 500 | ✓ | ✗ |
| `prism.change_context` default budget; `impact.context.DEFAULT_BUDGET` | `server.py:793`; `src/prism/impact/context.py:33` | 12,000 | ✓ | ✓, called with `CAP_TOKENS` |
| `CAP_TOKENS` (budget passed to `prism.change_context` by the menu answer) | `tools.py:29, 854` | 4,000 | ✗ | ✓ |
| `MAX_REFERENCES` (non-call uses listed) | `impact/context.py:36` | 40 | ✓ | ✓ (`tools.py:947-952` prints 10 of them) |
| Menu answer listing caps | `tools.py:938-952` | 15 callers, 10 uses | ✗ | ✓ (with "… N more") |
| `P2_MAX_LINES`, `P2_SLICE_ITEMS`, `P2_EXEMPLAR_BUDGET` | `tools.py:59` | 8, 12, 1,200 | ✗ | ✓ (S) |
| Gateway listing caps | `src/prism/gateway/gateway.py:71-77` | 8 possible, 3 limits, 12 places, 2 suggestions | ✗ | ✓ |
| CLI `query` / `causal-query` / `impact` budgets | `cli.py:267, 467, 740` | 4,000 / 4,000 / 12,000 | ✓ | ✗ |
| Loop context budget `R3_BUDGET_TOKENS` | `harness/experiments/r3/loop.py:41` | 300,000 | ✗ | ✓ |

**Reading.** Every relevance-shaping constant of the original design (3-hop candidate manifest, 1.5-hop upstream,
frontier cap of 3, α/β decay, `HOP_DECAY`, `d_max` 5) is on the single-turn path only. Three bounds reach the live
answers:

- the **6-hop caller walk** behind the Impact line, a completeness bound;
- in arm S, the **3-hop forward slice** and the **3-hop exemplar test walk**, relevance bounds used inside editing
  answers.

## 2. The two-path split inside `src/prism/`

### 2a. Step by step

**Single-turn query** (`prism.slice`; `prism.change_context` called directly; `prism.blast_radius`; `prism.ask`):

1. `GraphCache.get_or_index(repo)` (`mcp/cache.py:120-126`). A full `build_pipeline`, plus the runtime trace, tag
   matrix, metamodel, distance engine, contracts and hierarchy (`:144-171`), built **once** and served until
   `reindex_repo`. Disk changes are not detected.
2. Resolve one seed (`server.py:390`).
3. Then, per tool:
   - **`prism.slice`:** `build_context_package(..., max_hops=d_max)` (`server.py:542-545`). The knapsack over the
     Dijkstra horizon, decayed scores, one budgeted envelope.
   - **`prism.blast_radius`:** the 3-hop / 6-hop candidate manifest, then the requested callers hydrated under 13,000
     tokens (`server.py:730-743`), then callers within 6 hops (`:736`, `:747-758`), then `references_to` (`:761`).
   - **`prism.change_context`:** `ChangeContextBuilder(builder, root).build(...)` (`server.py:840-842`). The full
     eight-section package: the codebase overview, group, digests, siblings' code, callers' code under budget, and
     the 6-hop impact.
4. Return one package. Nothing is remembered between calls except the index and the derived caches.

**Multi-turn tool call** (arms Q, R, S):

1. **Every tool call starts with `ToolLayer._sync()`** (`tools.py:167-174, 200-202`). `WorkingIndex.refresh()`
   re-indexes the files edited since the last call: the incremental build in R and S, a full build in Q. A new
   builder object (`incremental.py:205-217`) is written into `server._cache._entries[...]` (`tools.py:113-148`),
   with `evict_derived_caches()` (`:124`) and `server._nlq_indexes.clear()` (`:129`).
2. **`prism_change_context`** goes to `_menu_change_context` (`tools.py:848-962`). It calls the single-turn
   `server.prism_change_context(..., budget_tokens=4000, format="json")` (`:854`), parses the JSON, and keeps:
   - the anchor and its digest;
   - the callers' dependency lines and the references;
   - the callees and the conventions, in arm S only;
   - `impact`, from the 6-hop walk.

   It re-reads the code from the **working tree** (`:860`), not the package.
3. **`prism_find_references`** goes to `reference_places` (`tools.py:524-591`). Its scope:
   - direct in-edges only: `CALLS`, `INSTANTIATES`, `OVERRIDES` and `references_to`, with no hop walk;
   - every place listed, with no budget on the list (`_menu_find_references`, `:606`);
   - text mentions the graph does not resolve.
4. **After an applied edit:**
   - `static_check` (`tools.py:177-197`) syncs again and checks the edited file and its importers: syntax,
     undefined names, broken imports, arity within one hop of the changed definitions (`static_guard.py:1-25`,
     `:239`).
   - The gateway updates a worklist of the target's direct places, computed once at the start
     (`gateway.py:32-56`).
5. **Arm S adds:**
   - the wiring graph and two slicers, built lazily per builder;
   - the failure slice after a failing `run_tests` (`gateway.py` `after()`).

### 2b. Where a single-turn default meets multi-turn editing

| # | Shared thing | Single-turn assumption | Effect on multi-turn editing | Evidence |
|---|---|---|---|---|
| S1 | `GraphCache` (`mcp/cache.py:120-126`) | "Index once, serve the snapshot; the caller reindexes" | The shipped MCP server answers from the pre-edit graph after every edit. `reindex_repo` is a full rebuild, with tags, contracts and hierarchy (`:144-171`). The incremental path exists only in the harness (`working_index.py:152-161`) | No staleness check in `get_or_index`; the only `build_incremental` caller is `working_index.py:154` |
| S2 | `server._cache._entries`, `server._nlq_indexes` (`server.py:103, 786`) | Private, process-global state of one server | The multi-turn layer works by writing into these privates (`tools.py:128, 143, 158-159`). `_nlq_indexes` keeps **one** live index process-wide and clears the rest (`server.py:921-922`), and every rebuild runs `evict_derived_caches()` over **all** derived caches (`_cache_keys.py:465-475`). Two sessions in one process therefore evict each other's derived caches on every edit. That is a cost, not a correctness problem: keys are content-addressed (`_cache_keys.py:369-395`) | Install and close code at `tools.py:113-165` |
| S3 | `ChangeContextBuilder` (`impact/context.py:94-257`) | "Compute everything up front, return one fat package" | Each live `prism_change_context` call builds a new `ChangeContextBuilder`: entry points, digests, groups (`:97-102`, via `server.py:840`). It then computes the overview, siblings' code and callers' code under 4,000 tokens, and the menu answer discards them. Measured on werkzeug (`parse_options_header`, `EnvironBuilder.get_environ`): 0.22–0.85 s per call, no reuse on a second identical call. 30–52% of the JSON the menu answer parses is never read (`json_chars` vs `json_chars_menu_reads`) | Section 3c |
| S4 | `upstream_callers_by_hop` (`candidate_index.py:293-300`) | A safety cap (6) for a budgeted package | The live "Impact: N transitive callers … tests that reach it: M" line (`tools.py:953-958`) reports the capped count as the count, with no "within 6 hops" or truncation flag. Section 3 shows counts off by 98% (sqlglot `_scan_string`: 59 of 2,579 callers, 37 of 1,689 tests) | `impact/context.py:214-222` |
| S5 | The walk's relations (`candidate_index.py:231-262`: `CALLS`, `INSTANTIATES`, `ENCLOSES` only) | Relevance comes from calls | Code reached by string dispatch, protocols or registrations has no callers, so "0 transitive callers / 0 tests" reads as "safe to change". The wiring graph (arm S) and `references_to` know some of these uses, but they do not feed the Impact count | Section 3a |
| S6 | Arm S forward slice and exemplar tests (`bidirectional.py:303`, `exemplar.py:139`) | Relevance bounds (3 hops, 12 items) | Fine for an example. For "who reads/writes this field" in an editing answer, the slice is nearest-first with no total. The complete field-use list is in `prism_find_references`' "Also connected" block, so the information is available, but the change-context section looks complete when it is not | `tools.py:1036-1051` |

**Checked and not conflicts:**

| Concern | Why it is not a conflict |
|---|---|
| Builder-attached caches going stale after an edit (`_source_signature`, `_prism_wiring`, `_prism_slice_graphs`, `_prism_feature_masks`, `_prism_test_bodies`) | The incremental build returns a **new** builder (`incremental.py:205`), and `_sync` re-installs whenever `wi.builder is not self._ctx_builder` (`tools.py:170`). Derived caches are keyed by `snapshot_signature(builder)`, the builder's parsed bytes, not the disk (`_cache_keys.py:369-395`). |
| "Ignore dirty or edited nodes" | Not present. Every live call syncs first, and the menu answers read code from the working tree. |
| `find_references` limited by hops | It is direct places by design, the edit sites of a rename, delete or move. The worklist and guardrail add the one-hop arity check. Section 3 shows hop-2+ matters for *tests and impact*, not for the places a rename edits. |
| `dirty_files(hops=1)` dropping a re-resolution | 1,233/1,233 parity with full rebuilds over the replays. |

## 3. Affected-node blind spots

**Method.** Each clone was indexed at its checked-out HEAD with `build_pipeline` (werkzeug `0f43c6eb`, sqlglot
`c891883e9`, pendulum `e06dace`, cattrs `150d96f`). For each symbol:

- **Callers:** `upstream_callers_by_hop` with the cap raised to 99, tests included: the same walk the live Impact line
  uses, uncapped.
- **Non-call uses:** `references_to`.
- **Tentative (dispatch) callers:** in-edges marked `TENTATIVE_CALL` / `name_match`.
- **Registrations and re-exports:** from the Phase 2 wiring graph.

The symbols are the functions real benchmark commits changed (`reports/task_general/instances.jsonl`), plus hubs.

### 3a. Concrete symbols

| Symbol | Callers (all) | Hop 1–3 | Hop 4–6 | Hop 7+ | Tests (all / ≤3 / >6) | Nearest test | Files (all / ≤3 / ≤6) | Non-call uses | Note |
|---|---|---|---|---|---|---|---|---|---|
| sqlglot `TokenizerCore._scan_string` (changed by `c891883e`) | 2,579 | 4 | 55 | **2,520** | 1,689 / 0 / 1,652 | hop 5 | 149 / 1 / 12 | 0 | The live Impact line would say 59 callers and 37 tests |
| sqlglot `Generator.sql` (hub) | 1,128 | 1,086 | 42 | 0 | **0** / 0 / 0 | — | 31 / 31 / 31 | 10 | Tests reach it through `transpile` and dialect dispatch: no call path |
| sqlglot `DorisGenerator.filter_sql` (changed by `70a5027e`) | **0** | 0 | 0 | 0 | 0 | — | 0 | 0 | Called as `getattr(self, f"{name}_sql")`: invisible |
| werkzeug `EnvironBuilder.get_environ` | 266 | 150 | 90 | 26 | 198 / 130 / 1 | hop 1 | 41 / 20 / 33 | 0 | 116 callers and 21 files beyond hop 3 |
| werkzeug `http.parse_options_header` | 30 | 30 | 0 | 0 | 14 / 14 / 0 | hop 1 | 11 / 11 / 11 | 7 | Fully within 3 hops |
| werkzeug `MultiDict.__iter__` (changed by `0fff5272`) | **0** | 0 | 0 | 0 | 0 | — | 0 | 0 | Protocol method (`for x in md`): invisible |
| pendulum `parsing._parse_iso8601_interval` (changed by `b45e22d8`) | 57 | 31 | 12 | 14 | 50 / 28 / 13 | hop 3 | 9 / 4 / 8 | 0 | 13 tests at hop 8 |
| pendulum `Date._first_of_month` (changed by `24ff0e58`) | **0** | 0 | 0 | 0 | 0 | — | 0 | 0 | `getattr(self, f"_first_of_{unit}")` (`date.py:522`): invisible |
| pendulum `Duration.__deepcopy__` (changed by `754ed58a`) | **0** | 0 | 0 | 0 | 0 | — | 0 | 0 | Called by `copy.deepcopy`: invisible |
| cattrs `BaseConverter.register_structure_hook` | 169 | 169 | 0 | 0 | 148 / 148 / 0 | hop 1 | 37 / 37 / 37 | 2 | Fully within 3 hops; 9 tentative callers |
| cattrs `cols.namedtuple_dict_structure_factory` (changed by `304e3700`) | 2 | 2 | 0 | 0 | 2 / 2 / 0 | hop 1 | 1 / 1 / 1 | 10 (5 files) | 5 registrations; the real uses are non-call |
| cattrs `msgspec_attrs_unstructure_factory` (changed by `354a1419`, `3d070824`) | **0** | 0 | 0 | 0 | 0 | — | 0 | 1 | Registered through `partial(...)` (`preconf/msgspec.py:138`); the wiring graph has 1 registration |

### 3b. Do real commits change things beyond 3 hops?

**Method.** Each of the 20 benchmark `bugfix` and `field` instances of these four repositories was indexed at its
parent commit. Then, over the same uncapped caller walk:

- **Bug-fix tests:** for each test function the commit changed that already existed at the parent, the hop at which
  it reaches any changed source function.
- **Bug-fix co-changes:** for each changed source function, the hop to the nearest other changed function, in either
  direction.
- **Field edits:** for each gold file, the nearest hop from the class or any of its methods. Each file is also
  checked for a non-call use of the class or a field use in the wiring graph.

| Measured item | Hop 1–3 | Hop 4–6 | Hop 7+ | No call path | Not measurable (added by the commit) |
|---|---|---|---|---|---|
| Changed tests vs changed code (12 bug-fixes) | 3 | 0 | **2** (sqlglot `c891883e`: hops 8, 9) | **4** (pendulum `754ed58a` ×2 `__deepcopy__`; cattrs `354a1419`; sqlglot `70a5027e`) | 15 |
| Changed source functions vs each other (12 bug-fixes) | 8 | **3** (werkzeug `f18b06a1`: `EnvironBuilder` methods at hop 4) | 0 | **15** (parallel edits: pendulum `Date`/`DateTime` twins; cattrs factories; sqlglot `Materialize`/`RisingWave` tokenizers, Doris generator) | — |
| Field gold files vs the class (7 field commits, 1 not resolvable) | 18 | **2** (sqlglot `54f9d5d6`: `generator.py`, `parsers/bigquery.py`) | 0 | **2** (sqlglot `54f9d5d6` `expressions/query.py`; `507cbf99` `dialects/duckdb.py`) | — |

**What a hop cutoff costs:**

- **A 3-hop cutoff** drops 7 of the 57 measured items (2 tests, 3 co-changed functions, 2 field files), in 3 of the
  20 commits.
- **The live 6-hop cutoff** still drops the 2 tests at hops 8–9.
- **21 items have no call path at all.** No depth setting recovers them. They are reached by:
  - string dispatch;
  - protocol methods;
  - registration;
  - parallel "sibling" edits, where two classes get the same fix. That is the pattern the Phase 2 exemplar and
    decorator families address, not a traversal.

**Conclusion for section 3.**

- **The 3-hop relevance cap is not on the live path.** Had it been, it would have dropped real fixes in 3 of 20
  commits, plus most of sqlglot's tests.
- **The live 6-hop count is silently wrong for deep hubs** (S4).
- **Unreachability is the larger hazard** (S5). An answer of "0 callers, 0 tests" means "PRISM cannot see how this
  is reached", but it is printed as if it were "nothing depends on this". Five of the 8 symbols in 3a that real
  commits changed are in that state.

### 3c. Per-call cost of the fat package (S3)

Measured on werkzeug at HEAD: `find_entry_points` + `ChangeContextBuilder(...)` + `build(budget_tokens=4000)`, the
work one live `prism_change_context` call performs.

| Symbol | Entry points | Builder init | `build()` (1st / 2nd identical call) | Package | JSON the menu reads |
|---|---|---|---|---|---|
| `http.parse_options_header` | 0.05 s | 0.02 s | 0.85 s / 0.22 s | 4,006 tokens | 16,361 of 23,403 chars (70%) |
| `test.EnvironBuilder.get_environ` | 0.05 s | 0.02 s | 0.22 s / 0.22 s | 4,026 tokens | 8,248 of 17,347 chars (48%) |

Sections computed and then discarded by the menu answer: `codebase`, `group`, `siblings`, `caller_code`,
`anchor_code`. The second call reuses only the module-level parse cache. On large repositories, the benchmark's
per-call latency was a median of 0.8–1.1 s and up to 8.5–14.7 s at p95 (`docs/r4/phase2/PHASE2_VERIFY.md`).

## 4. Verdict

### 4a. Confirmed conflicts

| ID | Conflict | Where | Severity | Why this severity |
|---|---|---|---|---|
| C1 | **The shipped server cannot follow edits.** `get_or_index` never checks freshness, `reindex_repo` is a full rebuild, and incremental re-index, the guardrail and the gateway exist only in the harness | `src/prism/mcp/cache.py:120-134`; `harness/experiments/r3/working_index.py:152-161` | **High** | Any multi-turn client of the product (an agent over MCP) gets pre-edit answers, and its only remedy is a full re-index per edit. The R4 results do not carry over to the shipped surface |
| C2 | **The multi-turn layer depends on the single-turn server's private globals.** It writes into `server._cache._entries`, clears `server._nlq_indexes`, and runs process-wide `evict_derived_caches()` on every rebuild | `tools.py:113-165`; `server.py:103, 786, 921-922`; `traversal/_cache_keys.py:465-475` | **Medium** | Correct today: entries are content-keyed and the harness re-installs on every miss. But it is an undocumented coupling, any refactor of the server breaks it, and concurrent sessions in one process evict each other's caches on every edit |
| C3 | **The live Impact line reports a capped walk as complete.** "N transitive callers; tests that reach it: M" comes from a 6-hop walk with no truncation flag | `impact/context.py:214-222`; `candidate_index.py:67, 293-300`; `tools.py:953-958` | **Medium** | Measured off by up to 98% (sqlglot `_scan_string`: 59 of 2,579 callers, 37 of 1,689 tests). It shapes which tests a model runs and how risky it judges a change |
| C4 | **Zero callers is reported as "no impact".** The caller walk follows calls only. String dispatch, protocols and registrations give 0 callers and 0 tests, printed like a leaf | `candidate_index.py:231-262` (relations), feeding C3's line | **Medium** | 5 of the 8 symbols in section 3a that real commits changed have 0 callers. It is a *visibility* problem that no hop setting fixes. The wiring graph (arm S) and `references_to` hold part of the answer but do not feed the count |
| C5 | **Fat package per call.** Each live `prism_change_context` builds the full single-turn package (overview, siblings, callers' code) under 4,000 tokens and discards most of it, with a new `ChangeContextBuilder` each time | `server.py:840-842`; `impact/context.py:97-102, 198-252`; `tools.py:854-856` | **Low** | 0.2–0.85 s per call on werkzeug, more on large repositories. Latency and memory only; answers are correct |
| C6 | **Relevance-bounded slices shown as editing facts in arm S.** The 3-hop forward slice and the 3-hop exemplar test walk appear inside the change context with no totals | `bidirectional.py:303`; `exemplar.py:139`; `tools.py:1036-1051` | **Low** | The complete field-use list is in `prism_find_references` ("Also connected"). The exemplar is an example, not a worklist. It matters only if a reader treats the section as exhaustive |

### 4b. Separate paths, not conflicts

These are **not** on the live path. They work as designed for their own use and do not interfere with multi-turn
editing:

| Path | Where | Status |
|---|---|---|
| The knapsack packer, topological decay (α, β), `UPSTREAM_FRONTIER_CAP`, the 1.5-hop upstream horizon, Dijkstra `d_max` 5 | `prism.slice`, `prism.explain`, `get_symbol_context`, CLI `query` | Live, single-turn only |
| The 3-hop candidate manifest and the two/three-pass retrieval | `engine.py:294-779`, `prism.blast_radius` | Live, single-turn only. `prism_blast_radius` is wired into the harness (`tools.py:245-274`) but is not on the Q/R/S menu |
| `HOP_DECAY` capability propagation | `prism.ask`, `prism ask` | Single-turn. `prism_ask` is in the harness but not on the Q/R/S menu |
| `DistanceEngine`, tag matrix, metamodel, contracts, hierarchy | `RepoContext` | Computed lazily and never read by the menu tools in R and S (`tools.py:1477-1480`) |
| `prism_full`, REST | — | **Do not exist** in this repository |

### 4c. Recommendation: (A), with a small piece of (B) inside the core

**Why (A).** Five of the six confirmed conflicts (C1, C2, C3, C5, C6) are interface and lifecycle problems:

- who owns the index;
- when it refreshes;
- what a call computes;
- what an answer claims to be complete.

They are not traversal-mode problems. The single-turn relevance machinery (decay, knapsack, 3-hop manifest) never
runs on the live path, so a `mode` switch on that machinery (option B) would change nothing the live arms see. A clean
split moves what already works out of the harness into a supported interface:

1. **A shared graph core** (`prism.graph`, `prism.traversal`, `prism.impact.dependents/digest`, `references_to`,
   wiring). It is a pure function of a builder, already content-keyed. Change: no private globals. Caches are owned
   by a session or index object that is passed in, instead of module-level dicts.
2. **A single-turn `query` interface:** today's `prism.slice` / `explain` / `blast_radius` / `ask` and the CLI,
   unchanged. It keeps the snapshot model and its relevance bounds.
3. **A multi-turn `session` interface** (new in `src/prism/`, lifted from `harness/experiments/r3/`):
   - the working index with incremental refresh (`incremental.py` is already in `src/`);
   - `find_references` / `read_code` / slim `change_context`;
   - the static guardrail and the worklist.

   Each answer is computed for its section only (fixes C5). It never writes into the server's caches (fixes C2), and
   it refreshes on its own (fixes C1). The MCP server can host both interfaces as separate tool sets.

**What to keep from (B).** Make the depth and edge-set of the few walks the two interfaces share **explicit
parameters with a reported outcome**, not hidden module constants:

- `upstream_callers_by_hop(..., max_hops)` returns `{callers, truncated_at, unreachable_reasons}`, and every rendering
  says "within N hops" or "N+ (cut at hop 6)" (fixes C3).
- A walk can take extra edge kinds the session interface wants: wiring `REGISTERS` / `LISTENS`, `references_to`, and
  tentative dispatch. For a symbol with no incoming edges, it reports *"no call path found; reached by
  dispatch/registration? see …"* instead of 0 (addresses C4).
- **Relevance walks keep their caps.** A completeness walk for the session interface runs without a hop cap, bounded
  by a node and time budget and reported as truncated when hit.

  An unbounded closure alone is not the fix. On sqlglot it returns 2,579 callers in 149 files, and it still misses
  every dispatch-reached method (section 3a). A blast mode needs the extra edge kinds and an honest summary (counts
  by hop and by file, tests first) more than it needs depth.

**Order of work, if taken up.** All of these are proposals; nothing was changed by this audit.

1. **C3:** truncation flag and "within N hops" wording. Smallest change, largest correctness gain.
2. **C4:** a "no call path" note driven by wiring and `references_to`.
3. **C1 + C2:** a `prism.session` module owning the working index, with an MCP tool set that refreshes before
   answering. The harness `ToolLayer` becomes a thin adapter.
4. **C5:** a sectioned `ChangeContextBuilder` (compute only the requested sections), reused across calls for one
   builder.
5. **C6:** totals on arm S's slice sections.

## Appendix: how the numbers were produced

**Caps (section 1):**

- `grep` over `src/prism/` and `harness/experiments/{r3,task_general}/` for module-level constants named
  `*HOP*`, `*DEPTH*`, `*DECAY*`, `*SEED*`, `*BUDGET*`, `*D_MAX*`, `*CUTOFF*` and `MAX_*`, and for `max_hops=` /
  `d_max=` defaults;
- each hit traced to its callers to decide ST and Live;
- the live tool set taken from `harness/experiments/r3/loop.py:91-99, 232, 252-253`.

**Blast radius (section 3):**

- two read-only scripts, run outside the repository;
- they call only `prism.cli.build_pipeline`, `prism.packer.candidate_index.upstream_callers_by_hop` (with `max_hops`
  raised), `prism.graph.references.references_to` and `prism.graph.wiring.wiring_of`;
- section 3b uses temporary git worktrees of the clones at each parent commit, removed afterwards;
- per-symbol and per-instance results are in `single_vs_multi_turn_measurements.json`.

**Cost (section 3c):** timed with `time.perf_counter` around the same calls `prism.change_context` makes, twice per
symbol.
