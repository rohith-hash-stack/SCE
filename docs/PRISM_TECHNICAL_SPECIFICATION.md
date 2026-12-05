# Project PRISM: Architecture and Technical Specification

| | |
|---|---|
| **Audience** | New engineers joining PRISM; architecture reviewers; maintainers |
| **Scope** | The `prism` package (`src/prism/`, about 46,200 lines of Python), its CLI and MCP server; the research harness that runs coding agents with PRISM (`harness/experiments/r3`, `harness/experiments/r4`); and the boundary between them |
| **Source of truth** | The code on branch `feature/option3-contract-axis` at the commit this edition was written against (see the change log), the documents in [section 13](#13-evidence-sources), and the recorded experiment reports. Where this document and the code disagree, the code is right and this document is wrong |
| **Status** | Living document, the single canonical architecture description of PRISM. Every component carries a status label ([section 0](#0-how-to-read-this-document)) |

**Change log**

| Edition | Date | What changed |
|---|---|---|
| 1 | 2026-10-08 (`780fb1bf`) | First complete specification of the engine: ingestion, the graph, distances, packers, runtime feedback, storage, caches, MCP server, the T2/T5 evaluation |
| 2 | 2026-11-29 | Restructured around the system's architecture and boundaries (Part I, new). Added: the Harness/PRISM boundary; the working index and graph lifecycle; the agent-facing tools (`prism_find_references`, `prism_search`, `prism_read`, `prism_change_context`, `prism_ask`, ...); the gateway; the historical snapshot for deletions; the agent execution lifecycle; evaluation and observability (scoring, final-state and environment records, attempts, counting); the research status; contradictions and open questions. The edition-1 engine material is kept, verified as stated in each section, as Part II (sections R3–R12) and the appendices. Corrected: the MCP tool list (two tools were missing), the edge list (`ENCLOSES` and the reference graph were missing), the package map (ten modules and packages were missing) |

---

## Contents

**Part I. Architecture**
- [0. How to read this document](#0-how-to-read-this-document)
- [1. PRISM overview](#1-prism-overview)
- [2. Architecture and component boundaries](#2-architecture-and-component-boundaries)
- [3. Core architectural principles](#3-core-architectural-principles)
- [4. Repository ingestion and indexing](#4-repository-ingestion-and-indexing)
- [5. Graph architecture and lifecycle](#5-graph-architecture-and-lifecycle)
- [6. Retrieval and context mechanisms](#6-retrieval-and-context-mechanisms)
- [7. The gateway and its interventions](#7-the-gateway-and-its-interventions)
- [8. Agent execution and the change lifecycle](#8-agent-execution-and-the-change-lifecycle)
- [9. Historical dependencies and deletions](#9-historical-dependencies-and-deletions)
- [10. Evaluation and observability](#10-evaluation-and-observability)
- [11. Research status: what the experiments show](#11-research-status-what-the-experiments-show)
- [12. Contradictions, gaps and open questions](#12-contradictions-gaps-and-open-questions)
- [13. Evidence sources](#13-evidence-sources)

**Part II. Engine reference** (edition 1, kept and checked)
- [R3. Ingestion and static analysis](#r3-ingestion-and-static-analysis)
- [R4. The blast-radius engine](#r4-the-blast-radius-engine)
- [R5. Dynamic empirical weight feedback](#r5-dynamic-empirical-weight-feedback)
- [R6. Binary encoding and storage format](#r6-binary-encoding-and-storage-format)
- [R7. Incremental sync and cache invalidation](#r7-incremental-sync-and-cache-invalidation)
- [R8. MCP server](#r8-mcp-server)
- [R9. Performance](#r9-performance)
- [R10. Empirical evaluation, T2/T5 (historical)](#r10-empirical-evaluation-harness)
- [R11. Competitive analysis (as of 2026-10-08)](#r11-competitive-analysis)
- [R12. Enhancements of the October 2026 cycle (historical)](#r12-recent-enhancements-this-development-cycle)

**Appendices**
- [A. Glossary](#appendix-a-glossary) · [B. Constants](#appendix-b-constants) · [C. File formats](#appendix-c-file-formats) · [D. Pseudocode](#appendix-d-pseudocode)

---

## 0. How to read this document

**What PRISM is built on.** PRISM is a Python system built on `networkx` and SQLite. Several things a reader may
expect of a "code-graph engine" are **not** implemented: a memory-mapped CSR graph, bit-packed edge structs, a delta
store with compaction, named Tier 1/2/3 blast thresholds (each is discussed where it would belong, as [Proposed]).

**Status labels.** Every component and mechanism carries one:

| Label | Meaning |
|---|---|
| **[Implemented]** | Exists in the current code. Names, constants and behaviour are taken from the source. |
| **[Validated]** | Implemented, and supported by completed tests or a completed experiment, cited in place. It means "checked as stated there", not "true in general". |
| **[Experimental]** | Implemented or evaluated within a research experiment (an experiment arm, a harness flag); not part of PRISM's product surface. |
| **[Proposed]** | Designed or discussed, not implemented. Nothing labelled [Proposed] is a property of the current system. |
| **[Deprecated]** | No longer part of the active architecture; kept because it explains the current design. |

Edition 1 used **[PARTIAL]**; in Part II it is written **[Implemented in part; the rest Proposed]**, with the text saying
which part. Every assumption is written out as **Assumption:** in place. Experiment results are observations on the
tasks, model and settings stated, never general guarantees.

**Notation** (Part II): $G_C=(V,E)$ is the concrete graph; $u\to v$ a directed edge from caller/source $u$ to
callee/target $v$; $s$ the seed symbol; $B$ a token budget. Python module paths are relative to `src/` for PRISM and
to the repository root for the harness.

**Two code trees, two owners.** `src/prism/` is PRISM. `harness/` is the research harness. Some PRISM logic lives in
the harness tree today ([section 2.4](#24-shared-boundaries-and-known-coupling)); the document says so wherever it
matters.

---

## 1. PRISM overview

### 1.1 What PRISM is [Implemented]

PRISM is a deterministic, static **code-graph engine** for one repository. It parses the repository's source with
tree-sitter (and Python's `ast`), builds a multi-relational graph of its definitions and how they use each other, and
answers questions over that graph: who calls this, what it calls, every place that refers to it, what a change to it
breaks, and the smallest budgeted set of code needed to understand or change it.

Given a seed symbol and a token budget, its packers return the smallest relevant set of surrounding code, each
symbol at the cheapest **compression level** that still conveys what is needed: full source, pruned body,
control-flow skeleton or interface stub ([R4](#r4-the-blast-radius-engine)).

It is used two ways:
- **As a product surface:** a CLI (`prism index | query | causal-query | trace | status | ask | impact | summarize | mcp | debug`) and an MCP server
  (`prism mcp`), for editors and agents ([section 6.2](#62-the-agent-facing-tools)).
- **As the treatment in research experiments:** an AI coding agent is given PRISM's tools (and, in one arm, PRISM's
  gateway) and compared with an agent given an IDE's tools, on multi-place code changes ([section 11](#11-research-status-what-the-experiments-show)).

Extraction is offline: no embeddings, no vector database, no network calls and no model call in the indexing
pipeline. (The optional `prism summarize` step, which writes one sentence per function for `prism_ask`, calls a local
Ollama model offline; it is not part of indexing.)

### 1.2 The problem it addresses

A change to one definition often has to be made in many places: every caller, import, type annotation, subclass and
re-export of it, often in files the request never names. Agents tend to change the named file and stop. The recorded
reasons (`harness/experiments/r4/PHASE3_ARCHITECTURE.md`):
1. **Dependencies point one way:** a file says what it uses, never what uses it.
2. **Every tool answers only the question asked:** nothing arrives unprompted.
3. **Search is noisy:** a name search returns look-alikes (other objects with the same name), and agents sample.
4. **"Done" is judged locally:** the edited file's own tests pass while a caller elsewhere breaks.
5. **Context and turns are budgets:** reading everything that might be affected does not fit.

### 1.3 Objectives and capabilities

| Objective | How PRISM approaches it | Status |
|---|---|---|
| Find every place that refers to a definition | the call graph plus the reference graph, resolved through imports, aliases and receivers; calls matched only by name listed apart | [Implemented] |
| Tell real uses from look-alikes | resolution to one definition; uses of the same name that resolve elsewhere are counted, not listed | [Implemented] |
| Give the context a change needs, under a budget | the change context, the blast radius and the packers, with token budgets and compression levels | [Implemented] |
| Keep answers true to the current files while an agent edits them | the working index: a full rebuild from the current tree before each index-backed answer, with gating of unparsable files | [Implemented] (in the harness tree, [section 2.4](#24-shared-boundaries-and-known-coupling)) |
| Keep track of the places still to change, and refuse a premature "done" | the gateway | [Experimental] (the PRISM_GW arms) |
| Answer about definitions the agent has deleted | the historical snapshot of the start index | [Experimental] (deletion tasks, PRISM arms) |

### 1.4 How PRISM differs from IDE / language-server navigation

| | A language server (the BASELINE_LSP arm: jedi) | PRISM |
|---|---|---|
| Find All References | every place whose name infers to the definition, as `path:line:column` and the line | the same kind of resolved list, **labelled** by how each place uses the definition (call, import, annotation, subclass, isinstance, decorator, value...) and **with the function each place is in**; unresolvable name-only calls listed apart as "possible" |
| Who depends on this, transitively | not provided (one level at a time) | the blast radius: every transitive caller by distance, with code |
| What a change needs to read | not provided | the change context: callers and what each does with the result, dependencies, style, the callers' code, wider impact |
| Budget | none: the agent decides how much to read | every answer is cut to a token cap; the packers fit a budget |
| Search results | grep: text; ast-grep: structure | `prism_search`: each hit labelled (definition, call, import, string, comment...) with its enclosing function and file kind |
| Tracking a multi-place change | none | the gateway's worklist and `done` check ([section 7](#7-the-gateway-and-its-interventions)) |

Both work on the current files. Neither runs the code (PRISM's runtime trace reconciliation, [R5](#r5-dynamic-empirical-weight-feedback), uses
traces a user supplies).

### 1.5 Its role for AI coding agents in multi-place changes

The agent asks; PRISM answers from its graph. In the gateway arm, PRISM also watches each tool call, keeps the list of
places still to change, and can refuse an edit or `done` (always overridable). The agent always chooses its own tools
and makes every edit itself: PRISM never edits files, and never pushes context the agent did not ask for, except the
gateway's notes on the answers of calls the agent made (`PHASE3_ARCHITECTURE.md`, "the official framing").

### 1.6 What it computes (edition 1, still accurate) [Implemented]

1. **A concrete multi-relational code graph** $G_C$.
   - Built from tree-sitter CSTs (plus Python's native `ast`) for Python, TypeScript/TSX, JavaScript, Go, Java and C#.
   - Edges are `CALLS`, `INSTANTIATES`, `EXTENDS`, `IMPLEMENTS`, `OVERRIDES`, `EMBEDS` and `READS_STATE`, each with rich call-site metadata.
2. **Semantic annotations.**
   - Rule-based tags (`#db_write`, `#route_handler`, `#auth_guard`, …) with a metamodel of required orderings (`REQUIRES_BEFORE`).
   - A four-axis 64-bit feature mask (Substance / Form / Output / Role).
3. **Distances.** There are two independent metrics.
   - $D_{hybrid}$, a bounded blend of weighted hop distance and tag dissimilarity (the classic `prism query` path).
   - A **causal Dijkstra** distance whose edge costs are $1/W$, where $W$ is boosted by data-flow and guard evidence (the v1.1 "agent surface" path).
4. **Budgeted selection.** There are two packers.
   - A 0/1 multi-tier knapsack with swap refinement and a strict budget invariant.
   - A submodular, precedence-constrained greedy knapsack with an **upstream blast-radius frontier**.
5. **Runtime feedback.**
   - Traces from `sys.settrace` or OpenTelemetry are reconciled against $G_C$.
   - Confirmed edges get cheaper, unobserved edges more expensive, and discovered edges are added.
   - Every unmatched event is classified ("zero silent orphans").
6. **A two-pass retrieval protocol for LLMs** (`PrismEngine`).
   - Turn 1 presents a candidate manifest (one row per symbol).
   - Turn 2 hydrates the requested symbols under a budget.

**(edition 2)** Also `ENCLOSES` (a closure's defining function) and the separate reference graph ([section 5.1](#51-the-graphs-and-their-relationships-implemented)).

### 1.7 What PRISM is not

- It is **not** a whole-program type checker. Python gets instance binding through constructor and return-type inference. Other languages get lexical, structural and receiver resolution. Some calls are linked only as `TENTATIVE_CALL`.
- It is **not** a compiled, memory-mapped graph database. The in-memory model is `networkx.DiGraph`, and persistence is SQLite holding JSON (§R6).
- It does **not** re-link incrementally per file. Any source change triggers a full rebuild, by design, for correctness (§R7).

---

## 2. Architecture and component boundaries

### 2.1 The layers

```mermaid
flowchart TB
  subgraph H["Harness"]
    direction TB
    CELL["Session cell (kaggle/r4_*_cell.py)<br/>pinned code, model, environment checks, shards, push"]
    RUN["Run driver: pilot_run.py → runner.run_task<br/>attempts, worktree, start state, environment"]
    LOOP["Agent loop: loop.AgentRun<br/>model client, turns, window, compaction, budget, guards"]
    SH["Shared tools: shared_tools.SharedTools<br/>read_file, list_dir, grep, edit_file, run_tests, done"]
    LSP["Baseline tools: lsp_tools, baseline_tools<br/>find_references (jedi), semantic_search, ast_search, run_shell"]
    GATE["Done gate (r4/done_gate) and ledger (r4/progress_ledger)"]
    SCORE["Scoring and records: runner.score, code_review,<br/>history_eval, final_state, counting, reports"]
  end
  subgraph B["Boundary: PRISM logic in the harness tree"]
    WI["WorkingIndex (r3/working_index)<br/>shadow tree, drift probe, gating, full rebuild"]
    TL["ToolLayer (r3/tools)<br/>PRISM's agent tools, 4,000-token cap, notices"]
  end
  subgraph P["PRISM (src/prism)"]
    direction TB
    ING["Ingestion: scanner, parser, git_files, language_tiers"]
    GR["Graph: graph.concrete_builder, symbol_table, references<br/>tagger, semantics, runtime reconciler, deps"]
    RET["Retrieval and context: impact.*, query.nlq, summaries.digest,<br/>slicer, traversal, packer, surface"]
    SRV["Surfaces: cli, mcp.server (GraphCache)"]
    GW["Gateway: gateway.Gateway"]
    HIST["Historical snapshot: history.HistoricalGraph"]
  end
  CELL --> RUN --> LOOP
  LOOP --> SH
  LOOP --> LSP
  LOOP -->|"prism_* calls"| TL
  LOOP -->|"every call, PRISM_GW arms"| GW
  SH --> GATE
  TL --> WI
  WI --> ING --> GR --> RET
  TL --> RET
  TL --> HIST
  GW -->|"refs(symbol)"| TL
  SRV --> RET
  RUN --> SCORE
```

**Reading the diagram:** the Harness box is `harness/experiments/r3` and `r4` plus the session cells; solid arrows are calls. The baseline arm uses the same Harness modules; only its tools
differ (the middle-left box instead of `ToolLayer`). `ToolLayer` and `WorkingIndex` sit in the harness tree but do
PRISM's work: they are the boundary ([section 2.4](#24-shared-boundaries-and-known-coupling)).

### 2.2 Who owns what

| Responsibility | Owner | Implementation | Status |
|---|---|---|---|
| Experiment design, task lists, seeds, arms, pre-registration | Harness | task builders (`r4/derive_tasks.py`, `r4/sanity_tasks.py`, `r4/hidden_tasks.py`, `r4/breadth/*`), `AMENDMENTS.md` | [Implemented] |
| Session: environment checks, pinned code and model, shards, results push | Harness | `kaggle/r4_*_cell.py` | [Implemented] |
| Run lifecycle: attempts, resume, worktree, start state, environment set-up | Harness | `r3/pilot_run.py`, `r3/runner.run_task`, `r3/attempts.py`, `r3/pybuild.py` | [Implemented] |
| Agent execution: model calls, turns, window, compaction, budget, limits | Harness | `r3/loop.AgentRun`, `r3/mistral_raw.py`, `r3/compaction.py` | [Implemented] |
| The shared tools and their feedback (edit, read, search, tests, done) | Harness | `r3/shared_tools.py`, `r3/feedback.py` | [Implemented] |
| Change coordination: done gate, progress ledger | Harness | `r4/done_gate.py`, `r4/progress_ledger.py` | [Implemented] |
| Test execution and scoring | Harness | `r3/pybuild.PyEnv.run_test`, `r3/runner.score` | [Implemented] |
| Evaluation records and reports | Harness | `runner` (score files), `r4/code_review.py`, `r4/history_eval.py`, `r4/final_state.py`, `r4/breadth/counting.py`, `r4/rebaseline_report.py` | [Implemented] |
| Repository indexing and the graph | PRISM | `prism.cli.build_pipeline`, `prism.graph.*` | [Implemented] |
| Graph freshness during a run | PRISM logic, harness file | `r3/working_index.WorkingIndex` | [Implemented] |
| Structural retrieval, reference discovery, context construction | PRISM | `prism.impact.*`, `prism.graph.references`, `prism.query.nlq`, `prism.summaries.digest`, `prism.packer`, `prism.slicer` | [Implemented] |
| Agent-facing PRISM tools (their wording, cap, notices) | PRISM logic, harness file | `r3/tools.ToolLayer` | [Implemented] |
| Per-turn validation against the graph | PRISM | `prism.gateway.Gateway` | [Experimental] |
| Historical references for deletions | PRISM | `prism.history.HistoricalGraph` | [Experimental] |
| PRISM's own telemetry | PRISM | `prism.debug` (`prism mcp --debug-log`), `get_graph_status` | [Implemented] |

### 2.3 Package maps

**PRISM** (`src/prism/`). Edition 1's table, with the modules added since:

| Package | Key modules | Responsibility |
|---|---|---|
| `prism.scanner`, `prism.parser` | `tree_sitter_loader`, `lang_config`, `queries`, `cache` | File discovery, language detection, CST parsing, per-language node-type tables |
| `prism.git_files` (new) | | Which files belong to the repository: in a git work tree, tracked, or new and not ignored |
| `prism.language_tiers` (new) | | Formal precision tiers per language ([R3.1](#r31-languages-and-precision-tiers-implemented)) |
| `prism.graph` | `concrete_builder`, `symbol_table`, `call_site`, `hierarchy`, `contracts`, `effects_rules`, `flows`, `guard`, `metamodel`, `weights`, `subsystems`, `repository_profile`, `subgraph_validator`, `symbol_archetype`, **`references`** (new) | Two-pass graph construction, symbol and export registries, inheritance, behavioural contracts, metamodel; the reference graph (sub-pass 2d) |
| `prism.tagger` | `engine`, `rules` | Semantic tags per symbol (tag matrix $M$) |
| `prism.semantics` | `bitmask`, `substance`, `form`, `output`, `role`, `canonical_sinks`, `extractor`, `triad`, `profile_cache` | Four-axis 64-bit feature masks; capability profiles used by `prism_ask`'s reranking |
| `prism.slicer` | `distance`, `knapsack`, `compressor`, `universal_slicer`, `tokenizer`, `semantic_topology_score`, `blueprint` | $D_{hybrid}$, the 0/1 knapsack, L0–L3 compression, token counting |
| `prism.traversal` | `causal_weights`, `continuous_dijkstra`, `data_flow_{py,go,ts}`, `_cache_keys` | Causal edge weights, synthetic edges, weighted Dijkstra; `snapshot_signature` |
| `prism.packer` | `submodular_knapsack`, `blast_radius`, `candidate_index` | v1.1 packer, upstream frontier, the Design C manifest |
| `prism.engine` | `PrismEngine` | Two-pass engine facade |
| `prism.impact` (new) | `context`, `dependencies`, `dependents`, `breaks`, `groups`, `overview`, `style`, `newcode`, `testcontext`, `enclosing` | The change context and its layers; dependents under a budget; what a proposed change breaks; context for a new function or for tests |
| `prism.query` | `schema`, `locate`, `tag_filter`, `errors`, **`nlq`** | Request model, symbol location; natural-language search (`prism_ask`) |
| `prism.summaries` (new) | `digest`, `cards`, `index`, `pipeline`, `lint` | Line-cited function digests; offline purpose summaries (`prism summarize`) |
| `prism.surface` | `models`, `build`, `renderer`, `parser`, `causal_path` | The `<prism_context>` envelope |
| `prism.serializers` (new) | `markdown`, `json_debug` | Markdown context packages; debug JSON of the graph |
| `prism.runtime` | `tracer`, `trace_ingester`, `trace_validator`, `reconciler`, `index_cache`, `flow_cache`, `contract_cache` | Runtime traces, reconciliation, the whole-repository index cache |
| `prism.cache` | `sqlite_cache` | Per-file feature cache `file_cache_v2` |
| `prism.deps` (new) | `summarizer`, `store`, `index`, `discover`, `headers`, `host`, `shadow` | Offline summaries of installed third-party packages, resolved through signature-only headers |
| `prism.external` | `index`, `locator_ts` | Locating third-party dependency sources ([`docs/phase_c_architecture_spec.md`](phase_c_architecture_spec.md)) |
| `prism.analysis` | `flow_engine`, `hybrid_engine` | Flow analyses for contracts and causal paths |
| `prism.mcp` | `server`, `cache`, `auth`, `security` | MCP server, per-repository `GraphCache`, API keys, rate limits, input validation |
| `prism.gateway` (new) | `gateway` | The per-turn gateway ([section 7](#7-the-gateway-and-its-interventions)) |
| `prism.history` (new) | | The historical snapshot ([section 9](#9-historical-dependencies-and-deletions)) |
| `prism.debug` (new) | `recorder`, `copilot`, `timeline` | Debug logging of MCP tool calls; joining them with an editor's chat log |
| `prism.cli` | `prism index / query / causal-query / trace / status / ask / impact / summarize / mcp / debug` | Command line; `build_pipeline` |

**The harness's agent path** (`harness/experiments/`):

| Module | Responsibility |
|---|---|
| `r3/pilot_run.py` | Runs every task × seed × arm of a task file, one child process per run; resumes after a restart |
| `r3/runner.py` | One run: attempts, worktree, start state, environment, index, tools, loop, records, review, scoring |
| `r3/attempts.py` | Earlier attempts kept; the resume rule |
| `r3/loop.py` | The agent loop, the arms' tool sets and prompts, the model clients |
| `r3/mistral_raw.py` | devstral's native tool calling with the harness rendering the template and parsing the reply |
| `r3/shared_tools.py`, `r3/feedback.py` | The tools every arm has, and their feedback (syntax warnings, first error, repeated calls) |
| `r3/compaction.py` | Deterministic history compaction |
| `r3/working_index.py`, `r3/tools.py` | PRISM's working index and agent tools (the boundary) |
| `r3/lsp_tools.py`, `r3/baseline_tools.py` | BASELINE_LSP's tools |
| `r3/pybuild.py`, `r3/jsbuild.py` | Per-revision environments (uv for Python; JS) and test runs |
| `r4/done_gate.py`, `r4/progress_ledger.py` | The done gate and the per-turn ledger |
| `r4/code_review.py`, `r4/history_eval.py`, `r4/final_state.py` | Descriptive review, the deletion end-state measurement, the final-state and environment records |
| `r4/phase2_dryrun.py` | The dry run: scripted models through the real runner (admission checks) |
| `r4/breadth/*` | The breadth study: tasks, gateway validation, pilot, counting rule |

### 2.4 Shared boundaries and known coupling

| Boundary | What crosses it | Contract today | Status |
|---|---|---|---|
| Harness → PRISM: "index this tree" | the shadow tree's path | `WorkingIndex` calls `prism.cli.build_pipeline(shadow, use_cache=False)` | [Implemented] |
| Harness → PRISM's MCP tool functions | a `RepoContext` | **`ToolLayer._install` writes it into the MCP server's private cache** (`server._cache._entries`), clears `server._nlq_indexes`, evicts derived caches, and deletes parse-cache entries under its lock (`r3/tools.py`) | [Implemented]; a known coupling: it breaks silently if PRISM's cache internals change |
| PRISM → Harness: answers | text, capped | `ToolLayer.call` returns repository-relative text, with a notice for gated files, cut at 4,000 tokens | [Implemented] |
| Gateway ↔ Harness | each call and its answer; the target's places | `Gateway.before(turn, tool, args)` → `Decision`; `Gateway.after(...)` → text appended to the answer; `refs(symbol)` = `ToolLayer.reference_places`; `finish()` → the record | [Experimental] |
| Revision identity | which graph an answer came from | `snapshot_signature(builder)` exists and is reported by `get_graph_status`/`reindex_repo`; **answers carry none** | [Implemented] internally; on answers [Proposed] |
| A supported snapshot API replacing the private-cache injection; a revision ID on every answer; an evidence ledger marking stale observations; one `RunConfig` record | — | proposed by `harness/experiments/r4/HARNESS_ENGINE_REVIEW.md` (2026-11-12), sections C, E and G | [Proposed]: not built |

**The parity rule** (`HARNESS_ENGINE_REVIEW.md`, risk 4): a Harness module may never use PRISM's answers, so that
neither arm gets PRISM's facts through the infrastructure. It holds today: the done gate, the ledger, the feedback and
the scorer use the files and tests only (their own documentation; [section 8.4](#84-what-every-arm-gets-the-same-way)).

### 2.5 Entry points

| Entry point | Path | Output |
|---|---|---|
| `prism index <repo>` | build only | summary / debug JSON |
| `prism query` | classic packer ($D_{hybrid}$) | Markdown |
| `prism causal-query` | v1.1 packer | XML envelope / JSON |
| `prism trace [--ingest-otel F] -- <cmd>` | runtime | `.prism/traces/run_*.jsonl`, reconciled state |
| `prism status` | the repository's index state | summary |
| `prism ask QUESTION` | `prism.query.nlq` | ranked functions |
| `prism impact SYMBOL` | `prism.impact.context` (the change context) | text |
| `prism summarize` | offline purpose summaries (local Ollama) | `.prism/summaries.json` |
| `prism debug ...` | `prism.debug` | joined MCP and chat timelines |
| `prism mcp [--repo R] [--debug-log DIR]` | MCP server | the MCP tools ([R8.2](#r82-tools)) |
| `PrismEngine.from_repo(...)` | library, two-pass | manifest text, hydrated context |
| `ToolLayer(WorkingIndex(...)).call(tool, **args)` | the harness's agent tools | capped text ([section 6.2](#62-the-agent-facing-tools)) |

### 2.6 Concurrency model [Implemented]

**Stateless slicing.** After Pass 1, Pass 2 and tagging, nothing on the read path mutates `builder.graph`, `symbol_table`, `tag_matrix` or `contracts`. `DistanceEngine` builds its own `to_undirected()` copy for each call.

The only shared mutable state is three lazy memo caches on `ConcreteGraphBuilder`:
- `calls_graph`;
- `_go_method_registry`;
- `_go_class_registry`.

They are guarded by one `_lazy_cache_lock` with double-checked locking, so the warm path never takes the lock. The MCP server keeps one `RepoContext` per canonical repository path (`GraphCache`) and serves overlapping tool calls against it.

---

## 3. Core architectural principles

Each principle is stated with the evidence that makes it a principle of this system, not an aspiration.

| Principle | What it means here | Evidence |
|---|---|---|
| **Structural, relational understanding** | Answers come from resolved definitions and edges (calls, instantiations, inheritance, references), not from text similarity | `prism.graph.concrete_builder` (two passes), `prism.graph.references`; README's premise |
| **Deterministic reference discovery where supported** | The same tree gives the same graph and the same answer; ambiguity is marked, never guessed: tentative edges, sentinels, "possible" calls listed apart | Invariant 3 ([R3.6](#r36-call-resolution-rules-implemented)); `reference_places` (`possible`); sorted iteration ([R9.3](#r93-performance-properties-implemented)) |
| **Static analysis has a stated limit** | Dynamic metaprogramming is indexed as declarations only; runtime traces can add edges but nothing executes code | README, "Core Epistemological Premise" |
| **Structural and semantic retrieval kept apart** | `prism_find_references`, the change context and the blast radius are graph walks; `prism_ask` is a ranked search (BM25 plus a capability rerank) and says so; neither borrows the other's output | `prism.query.nlq` (the ask pipeline), `prism.impact.context` |
| **Context relevance and minimisation** | Every answer fits a budget; sections are filled by priority; what does not fit is counted, not dropped silently | `prism.impact.context` ("what does not fit is counted"), `ToolLayer` cap (4,000 tokens), the packers' strict budget ([R9.3](#r93-performance-properties-implemented)) |
| **Dependency awareness and multi-place completeness** | The unit of a change is every place that depends on the target, labelled; the gateway tracks them to completion | `prism_find_references`, `prism.gateway` |
| **Graph freshness by construction** | During a run, every index-backed answer is computed from a full rebuild of the current tree, never a patched graph | `WorkingIndex` ("never patched"; tests E1–E3 against cold builds) |
| **Current state and history kept apart** | The current graph answers about the current files; the start-state snapshot is a separate, immutable object that answers only when the current graph cannot, and labels its facts as historical | `prism.history` ("three kinds of fact, kept apart") |
| **Reproducibility, observability, evidence** | Every run records its transcript, score, interventions, final state and environment; analyses are pre-registered; experiment claims cite recorded runs | [section 10](#10-evaluation-and-observability); `AMENDMENTS.md` |
| **Baseline independence and fairness** | The harness gives every arm the same loop, tools, feedback, gate and limits; only the arm's index tools differ; BASELINE_LSP never reads PRISM's graph or snapshot | [section 8.4](#84-what-every-arm-gets-the-same-way), [section 9.4](#94-the-experimental-boundary) |

---

## 4. Repository ingestion and indexing

### 4.1 The pipeline [Implemented]

```mermaid
flowchart LR
  A["Repository tree"] --> B["Discovery<br/>prism.cli.discover_files,<br/>git_files (tracked or new, not ignored),<br/>language tier filter"]
  B --> C["Parsing<br/>tree-sitter CST (+ Python ast),<br/>parse cache by content hash"]
  C --> D["Pass 1: definitions<br/>SymbolTable, export registry"]
  D --> E["Pass 2: resolution<br/>calls, instantiations, inheritance,<br/>overrides, embedding, closures"]
  E --> F["Sub-pass 2d: references<br/>imports, __all__, annotations, isinstance,<br/>decorators, values... (reference_graph)"]
  E --> G["Tagging, contracts,<br/>feature masks"]
  F --> H["ConcreteGraphBuilder<br/>graph, reference_graph, symbol_table"]
  G --> H
```

**The entry point:** `prism.cli.build_pipeline(repo_path, language_tier, use_cache=True, dependencies=None)` runs the
stages end to end and returns `(ConcreteGraphBuilder, tag_matrix)`.

**Inputs:** a directory (a checkout); optionally a `DependencyIndex` of installed packages (`prism.deps`).
**Outputs:** the builder object:
- `graph`, the main graph ($G_C$, a `networkx.DiGraph`);
- `reference_graph`, the other uses;
- `symbol_table`;
- the tag matrix and contracts.

**The read paths and runtime feedback** (edition 1's diagram; the read path is stateless):

```
                ┌──────────────┐
 repo files ──▶ │ scanner      │  discover_files(), language tier filter
                └──────┬───────┘
                       ▼
                ┌──────────────┐  tree-sitter CST (+ Python ast)
                │ parser       │
                └──────┬───────┘
                       ▼
   ┌───────────────────────────────────────────┐
   │ ConcreteGraphBuilder                      │
   │  Pass 1: collect definitions → SymbolTable│
   │  Pass 2: resolve calls/heritage → G_C     │
   └──────┬────────────────────────────┬───────┘
          ▼                            ▼
   TaggingEngine (tag matrix M)   ContractExtractor (contracts)
          │                            │
          ├───────────▶ index_cache (.prism/cache/index.db) ◀── SHA-256 per file
          ▼
   ┌───────────────── read path (stateless) ─────────────────┐
   │ Classic:  DistanceEngine(D_hybrid) → ContextKnapsackPacker│
   │           → ASTCompressor/UniversalSlicer → Markdown      │
   │ v1.1:     causal_weights → continuous_dijkstra →          │
   │           select_submodular_context (+ blast_radius) →    │
   │           ContextPackage → <prism_context> XML / JSON     │
   │ Two-pass: build_candidate_manifest → (LLM / rule) →       │
   │           retrieve_requested                              │
   └─────────────────────────────────────────────────────────┘
          ▲
   prism trace → .prism/traces/run_*.jsonl → GraphReconciler
   (CONFIRMED_RUNTIME / RUNTIME_DISCOVERED / unobserved / fuzzy)
```

**The stage-by-stage detail** (languages and precision tiers, the node model, edge types, call-site context, the
resolution rules, the semantic layers) is in [R3](#r3-ingestion-and-static-analysis).

### 4.2 Discovery: which files [Implemented]

- **Inside a git work tree,** a file is indexed only if git tracks it, or it is new and not ignored (`git ls-files
  --cached --others --exclude-standard`; `prism.git_files`). Build outputs, virtualenvs and caches are therefore never
  indexed.
- **Languages:** Python, JavaScript, TypeScript/TSX, Go, Java and C#, each at a stated precision tier
  (`prism.language_tiers`; [R3.1](#r31-languages-and-precision-tiers-implemented)). The research experiments use Python only.

### 4.3 Coverage and indexing failures

| Case | Handling | Status |
|---|---|---|
| A call with several plausible targets that the resolver will not guess | `UnresolvedPolymorphicNode` sentinel; never packed as code | [Implemented] |
| Dynamic dispatch (`getattr`, `eval`, subscripts) | `DynamicEdgeSentinel` | [Implemented] |
| A call linked by best effort (unique name, family root, receiver name, inferred return type, virtual dispatch) | edge `kind="TENTATIVE_CALL"`, discounted; `prism_find_references` lists such calls apart as "possible" | [Implemented] |
| A name that resolves to no indexed definition | no reference edge | [Implemented] |
| A file that does not parse | tree-sitter error nodes; during a run, `WorkingIndex` **gates** a file whose new version has more error nodes than its last indexed one: it keeps its last parsable bytes and every answer that touches it says so | [Implemented] |
| Third-party code | `prism.external` (locating sources) and `prism.deps` (offline summaries through signature-only headers) | [Implemented] |

**Measured coverage** is recorded in `harness/experiments/COVERAGE_BASELINE.md` and
`harness/experiments/graph_coverage/` (the graph-coverage benchmark). This document does not restate the numbers.

### 4.4 Storage and caches [Implemented]

| Store | Where | Keyed by | Used by |
|---|---|---|---|
| The whole-repository index cache | `.prism/cache/index.db` (SQLite: the graph and symbols as JSON) | per-file SHA-256 | `build_pipeline(use_cache=True)`: CLI, MCP server |
| The per-file feature cache | `file_cache_v2` (SQLite) | file content | feature masks |
| The parse cache | in process (`prism.parser.cache`) | content hash | parsing |
| The MCP server's `GraphCache` | in process: one `RepoContext` per canonical repository path | the path; rebuilt only by `reindex_repo`/`invalidate` | MCP tools |
| Derived caches (masks, capability profiles, causal graph, distances) | in process | `snapshot_signature(builder)`: the parsed bytes plus the runtime state | read path |
| Capability profiles | `.prism/cache/capability_profiles.db` | | `prism_ask`'s reranking |
| Dependency summaries | `~/.cache/prism/deps/summaries.db` (or `$PRISM_DEPS_CACHE`) | distribution, version, RECORD hash | `prism.deps` |

Formats and schema versions: [R6](#r6-binary-encoding-and-storage-format), [Appendix C](#appendix-c-file-formats). **During a research run the
working index bypasses the disk cache** (`use_cache=False`): each build is a cold build.

### 4.5 Incremental updates and invalidation

- **PRISM does not re-link incrementally per file.** A change triggers a full rebuild, by design, for correctness
  ([R7](#r7-incremental-sync-and-cache-invalidation)). The whole-repository cache skips parsing unchanged files on a warm build; it does not patch
  the graph.
- **The working index** decides *when* to rebuild: a drift probe before every index-backed call (file size and mtime,
  then a SHA-256 of the files that disagree; additions and deletions count). Only a byte change triggers a rebuild.
  [Implemented]
- **Dirty propagation, a delta store and compaction** are [Proposed] ([R7.4](#r74-proposed-dirty-propagation-delta-store-compaction)).

### 4.6 Consistency and freshness

- **[Validated] Answers equal a cold build.** The working index's answers equal a cold build of the current tree
  with gated files at their last parsable version, by construction (a full `build_pipeline`, never patched), checked
  by the tests E1–E3 against independent cold builds (`r3/working_index.py`).
- **Derived caches follow the graph.** They are keyed on the builder's own snapshot signature, never on the disk.
- **Outside a run, the MCP server's graph is as fresh as its last build.** The server does not watch the files;
  `reindex_repo` rebuilds it (`prism.mcp.cache.GraphCache`).

---

## 5. Graph architecture and lifecycle

### 5.1 The graphs and their relationships [Implemented]

| Structure | Nodes | Edges | Built by |
|---|---|---|---|
| **Main graph** `builder.graph` ($G_C$) | definitions keyed by qualified name: function, method, class, interface, attribute; sentinels | `CALLS`, `INSTANTIATES`, `EXTENDS`, `IMPLEMENTS`, `OVERRIDES`, `EMBEDS`, `READS_STATE` (not traversable), **`ENCLOSES`** (a closure's defining function; followed only by the blast-radius caller walk) | passes 1–2 |
| **Reference graph** `builder.reference_graph` | the same definitions, plus synthetic **module nodes** (`kind="module"`) for uses outside any definition | `REFERENCES`, one per (source, target), with `ref_kinds` (`import`, `export`, `call`, `annotation`, `generic`, `isinstance`, `except`, `decorator`, `base`, `attribute`, `value`), `count` and the first `lines` | sub-pass 2d (`prism.graph.references`); Python |
| **Tag matrix** $M$ and metamodel $G_T$ | symbols × tags; tags | `REQUIRES_BEFORE` and others | tagger, metamodel |
| **Symbol table** | qualified names | — (an index: file, line range, kind, signature) | pass 1 |

The main graph keeps one edge per pair and is walked as a call graph across PRISM; references live in their own graph
so that no call-graph code changes meaning. Edge attributes (kinds, confidence, provenance, call sites) are in
[R3.4](#r34-edge-types-implemented) and [R3.5](#r35-call-site-context-implemented).

### 5.2 Retrieving a subgraph

Each tool takes the subgraph it needs, never the whole graph:
- **references to one definition** (`ToolLayer.reference_places`): its in-edges in the main graph (`CALLS`,
  `INSTANTIATES`, `OVERRIDES`) at each call's own position, plus `references_to` in the reference graph;
- **transitive callers** (`prism_blast_radius`): an upstream walk by distance ([R4](#r4-the-blast-radius-engine));
- **the change context** (`prism.impact.context`): the anchor, its direct callers and callees, its group (directory)
  and the codebase's largest groups.

### 5.3 The lifecycle of the graph during a run

```mermaid
stateDiagram-v2
  [*] --> Start: worktree at the task's parent + start patch + environment set-up
  Start --> R0: WorkingIndex first build (cold, full)
  R0 --> Snapshot: PRISM arms, deletion tasks - HistoricalGraph(builder) keeps the start index, immutable
  R0 --> Rn: before an index-backed call, if any file's bytes changed - full rebuild
  Rn --> Rn: the same, on every later change
  Rn --> End: the loop ends
  End --> Recorded: final-state record (patch and tree hashes), with --record-final
  Recorded --> [*]: worktree removed after scoring
```

| Stage | What exists | Status |
|---|---|---|
| **Start index** ($r_0$) | the first full build of the start state | [Implemented] |
| **Working revisions** ($r_1, r_2, \ldots$) | each a full cold build of the shadow tree after a byte change; the previous builder is replaced, not modified; gated files keep their last parsable bytes | [Implemented] |
| **A revision's identity** | `snapshot_signature(builder)`, used to key derived caches; not shown to the agent | [Implemented] |
| **The start snapshot** | `HistoricalGraph`: the start builder and the exact bytes it parsed, kept read-only, with a fingerprint checked before every read | [Experimental] (deletion tasks, PRISM arms) |
| **The final state** | the run's final tree, recorded as a patch from the start with both tree hashes (`r4/final_state.py`); this is a record of files, not a graph | [Implemented] |
| **A validated final graph, published** | — | [Proposed]: not built (section 5.4) |

### 5.4 "Hybrid Option C": what is built and what is not

The design was described (2026-11-29) as: **preserve the baseline graph, maintain working graph revisions, and publish a
validated final graph.** No repository document records it under that name, and none records a decision to build it.
(The "Option C" in `prism.graph.symbol_table` is an unrelated decision about symbol-name collisions; "Design C" is the
bidirectional manifest, [R4.3](#r43-design-c-the-bidirectional-manifest-prismpackercandidate_index-implemented).) Against the code:

| Part of the design | What exists | Status |
|---|---|---|
| Preserve the baseline graph | `prism.history.HistoricalGraph` keeps the start index, immutable and fingerprinted, for the run's lifetime; built only in the PRISM arms on deletion tasks, and used only when the current graph cannot answer | [Experimental], for that scope |
| Maintain working graph revisions | `WorkingIndex` replaces its builder with a full rebuild after each byte change; revisions are not kept side by side, are not numbered, and carry no ID on answers | [Implemented] in that form |
| Publish a validated final graph | nothing builds, validates or publishes a final graph. The closest pieces: the final-state record (files, not a graph), and `r4/history_eval.py`, which builds PRISM's index of the start tree in a separate process after the run to measure each historical place in the final tree | [Proposed] |
| Tombstones for deleted definitions, incremental graph deltas, reconstruction from deltas | none: deletions are seen as absence in the next full rebuild, and history comes from the start snapshot | [Proposed] (see [R7.4](#r74-proposed-dirty-propagation-delta-store-compaction)) |

What a full design would have to decide is listed as an open question ([section 12](#12-contradictions-gaps-and-open-questions)).

### 5.5 Renames and deletions in the graph

- **A rename** is seen by the next rebuild as one definition gone and one new; the old name's uses that were not yet
  changed resolve to nothing (or to a look-alike). The gateway tracks the old name's places from the start state
  ([section 7](#7-the-gateway-and-its-interventions)).
- **A deletion** removes the definition, and the edges that pointed to it disappear from the current graph. "Who used
  it?" can then be answered only from the start snapshot ([section 9](#9-historical-dependencies-and-deletions)).

---

## 6. Retrieval and context mechanisms

### 6.1 How an agent finds what to change

1. The agent names a symbol (a qualified name, or `path:line` of a use or the definition).
2. **Resolution** to one definition. `ToolLayer._find_target` resolves it against the current graph; on deletion tasks
   in the PRISM arms, `HistoricalGraph.resolve` against the start snapshot if the current graph no longer has it.
3. **The subgraph** the tool needs ([section 5.2](#52-retrieving-a-subgraph)).
4. **Rendering** as text: grouped by file, production before tests, each place with its line, label and enclosing
   definition; counts of what was not shown.
5. **The cap and the notices:** a notice for every gated file the answer touches is put in front; the answer is cut
   at 4,000 Qwen2.5 tokens and the cut is marked (`ToolLayer`).

### 6.2 The agent-facing tools

**PRISM's tools as the research agent sees them** (`r3/loop.py` `PRISM_DOC`, `PRISM_REFS_DOC`; implemented in
`r3/tools.ToolLayer`; every one reads the working index after a refresh, and is capped at 4,000 tokens):

| Tool | Input | Output | Built on | Status |
|---|---|---|---|---|
| `prism_find_references` | `symbol` | every place that refers to the definition, at line and column, labelled (call, import, type annotation, subclass, isinstance, decorator, value...), with its enclosing function; "possible" calls (matched by name only) apart; the count of same-name uses that are other objects | main-graph in-edges + `prism.graph.references.references_to`; historical fallback | [Implemented] (harness file) |
| `prism_change_context` | `symbol` | the change context: codebase, group, anchor code and digest, who depends on it (per caller: result use, errors caught, arguments) and other uses, what it depends on, style, callers' code, wider impact | `prism.mcp.server.prism_change_context` → `prism.impact.context` | [Implemented] |
| `prism_blast_radius` | `symbol` | every function that can reach it, by distance, with code; the list grouped by file past 55% of the cap | `prism.mcp.server.prism_blast_radius`; `prism.impact.dependents` | [Implemented] |
| `prism_ask` | `question` | ranked functions | `prism.mcp.server.prism_ask` → `prism.query.nlq.NLQIndex` (section 6.3) | [Implemented] |
| `prism_search` | `pattern`, `path`, `kind` | regex hits, each labelled (import, definition, call, annotation, decorator, isinstance, except, string, comment) with its enclosing definition and file kind | the working files through `SharedTools`; each hit labelled by parsing the file's current text (`r3/search_labels.py`, `ast`), so labels are right after the agent's edits | [Implemented] (harness file) |
| `prism_read` | `path`, `start`, `end` | a file's lines (current text) with the definitions in them | the working files through `SharedTools`; definitions from `r3/search_labels.py` | [Implemented] (harness file) |
| `prism_read_code` | `symbol` | the exact code of a symbol, a location or a file, with line numbers | the index's symbol table; the shadow tree's bytes, numbered as `read_file` numbers them | [Implemented] (harness file) |
| `prism_digest` | `symbols` (≤10) | line-cited summaries: parameters, calls, raises, returns | `prism.summaries.digest.DigestBuilder` (no MCP tool) | [Implemented] |
| `prism_new_function_context` | `file`, `name`, `signature`, `purpose`, `cls` | helpers to reuse, conventions, the closest existing functions | `prism.impact.newcode` (no MCP tool) | [Implemented] |

**The MCP server's tools** (for editors; [R8.2](#r82-tools) has the schemas): `get_symbol_context`,
`get_architectural_invariants`, `find_symbols_by_tag`, `get_graph_status`, `reindex_repo`, `prism.slice`,
`prism.explain`, `prism.blast_radius`, `prism.change_context`, `prism.ask`. **`prism_find_references`, `prism_search`,
`prism_read`, `prism_read_code`, `prism_digest` and `prism_new_function_context` are not MCP tools**: they exist only
in the harness's `ToolLayer` ([section 12](#12-contradictions-gaps-and-open-questions)).

### 6.3 Ranking: `prism_ask` [Implemented]

`prism.query.nlq.NLQIndex.search(question, top_k)`:
1. **Intent:** a deterministic reading of the question: a physical action and a capability target. No model is called.
2. **BM25** over every indexed non-test function, method and class: its qualified name, path and source lines.
3. **A triad rerank** of the top window: `stems × (1 + 0.25 × capability + 0.15 × action)`; capability from
   index-time profiles. Unknown capability is neutral, never a boost.
4. **Priors:** a class never outranks its own best method; migrations go below other hits.
5. **Offline summaries,** when present (`prism summarize`), are weighted in by a fixed rule (`prism.summaries.index`).

The graph tools are not ranked: they list everything resolved, ordered by file (production first) and line.

### 6.4 Context assembly and size [Implemented]

- **The change context** fills its sections in priority order under `budget_tokens`. The agent always sees real code
  (the anchor, its siblings, its callers as far as the budget allows); digests add what is outside it; what does not
  fit is counted (`prism.impact.context`). With the anchor's proposed new code, a first section lists the calls the
  change breaks (`prism.impact.breaks`).
- **Dependents under a budget:** a widely used definition's callers are listed in full while they fit, then grouped
  (`prism.impact.dependents`).
- **The packers** (`prism query`, `prism.slice`) choose code by distance under a strict token budget, at compression
  levels L0–L3 ([R4](#r4-the-blast-radius-engine)).
- **The harness's cap:** every answer at most 4,000 tokens, the cut marked.

### 6.5 Missing, ambiguous and incomplete references

| Case | What the agent is told |
|---|---|
| A symbol that does not resolve | an error naming what was tried; on deletion tasks in the PRISM arms, an answer from the start snapshot, labelled historical ([section 9](#9-historical-dependencies-and-deletions)) |
| A call matched only by name | listed apart as "possible" |
| Same-name uses of other objects (look-alikes) | counted, not listed |
| An answer that touches a gated file | a notice in front: the file did not parse after an edit, and the answer uses its last parsable version |
| An answer longer than the cap | cut, with a marker |
| A dynamic or polymorphic call | a sentinel in the graph; not presented as a reference |

---

## 7. The gateway and its interventions

**Status:** [Experimental]. `src/prism/gateway/gateway.py`, `Gateway`. Active only in the PRISM_GW arms (`PRISM_GW`,
`PRISM_GW_C`, `PRISM_GW_E`; `r3/loop.GW_ARMS`). Designed in `AMENDMENTS.md` ("Phase 3, POC 2"); extended to more task
families in `harness/experiments/r4/breadth/GATEWAY.md`.

### 7.1 What it is and why

**What:** the gateway sits between the agent and its tools. On every turn it sees the call the agent is about to make
(`before`) and the answer after it ran (`after`).

**What it knows that the agent does not:** PRISM's graph of the task's target, i.e. every place that uses it, and
every other use of the same name (look-alikes).

**Why:** agents stop early, change look-alikes and declare success with places left. The gateway turns the
reference list into a worklist the agent cannot lose track of.

**Its inputs:**
- the task prompt, from which it reads the family and the target;
- the working tree;
- `refs(symbol)`, the harness's `ToolLayer.reference_places`.

**Its outputs:**
- a `Decision` (block or not, with a message);
- text appended to an answer;
- the intervention log;
- `finish()`, the run's record.

It contains no harness code.

### 7.2 Interventions

| Type | When | What | Blocks? |
|---|---|---|---|
| `suggest_tool` | the first answer; a search for the target's name before `prism_find_references` was asked | names the tool that lists every place | no |
| `search_augment` | a search whose hits include tracked lines | which hits are the target's places, which look-alikes | no |
| `wrong_target` | a PRISM query about a look-alike | says it is not the task's target | no |
| `worklist` | after each applied edit to a Python file | the places still pending; look-alikes changed | no |
| `stall` | 5 calls with no applied edit while places are pending, or a call the harness refused as a loop | the next pending places | no |
| `block_lookalike` | an edit that would change a look-alike's use of the name | not applied; says why | yes |
| `block_syntax` | an edit that would leave a Python file that parsed unparseable | not applied; says why | yes |
| `block_done` | `done` while places are pending (or look-alikes changed) | not accepted; lists them | yes |

Every block can be overridden: the same call again with `"confirm": true`. Each intervention's **outcome** is logged:
a block is *prevented* if not overridden within `WINDOW` = 3 calls, else *ignored*; guidance is *followed* if the agent
does what it points to within 3 calls, else *ignored*. At `finish`, each intervention records whether the places it
named are correct in the final tree.

**The exact-text note** (arm `PRISM_GW_C`, renames only): after a refused edit, the exact old and new text of the
nearest place (Phase 3b). **Arm `PRISM_GW_E`:** PRISM's printed source lines keep their indentation.

### 7.3 Place tracking, by task family

The default tracks renames only; any other task gets the syntax check alone. With `families=True` (the harness flag
`--gateway-families`, the breadth study), three more families are tracked. **The families do not have identical
capabilities:**

| Family | Recognised by | A place | Pending while | Look-alikes |
|---|---|---|---|---|
| **rename** | "Rename ..." | each line PRISM lists as a use, the definition included | the line holds more uses of the name than its look-alike uses (word counts, followed through edits by a line diff) | tracked; an edit to one is **blocked** |
| **delete** | "Remove ..." | as a rename; for a module-level target, only lines that resolve to it at the start | module-level target: the line still **resolves** to it (bare name in its module, an imported name, `alias.name`, a string naming its dotted path, one level of `__init__` re-export) or the file does not parse; a method: the word rule | counted, **never blocked** (a deletion rewrites the code around it) |
| **signature** ("Make the parameter `P` ... keyword-only") | that sentence | the definition; each call site PRISM resolves to the target that passes `P` positionally at the start | the definition still takes `P` positionally; a call on that line still passes `P` positionally (by `ast`) | none |
| **move** ("Move the function `N` from `OLD` ... into a new module `NEW`") | that sentence | the definition in `OLD`; each `from OLD import N` and `OLD.N`; `N` in `NEW` | `OLD` still defines `N`; the line still imports it from `OLD`; `NEW` does not define it (by `ast`) | none |

**Known limits** (`GATEWAY.md` section 5):
- A method's calls that PRISM matches by name only are not tracked: on bd-signature-03 the gateway tracks 1 place,
  where the static check counts 5.
- A deletion's look-alikes can change legitimately.

**Validated:** all four families on 32 tasks, the answer key replayed, half replayed and an immediate `done`; 160 of
160 dry runs as required (`GATEWAY.md` section 5).

### 7.4 What the gateway does not do

It never edits a file, never runs tests, and never reads a task's answer key, hidden tests or scoring data. Loop
detection on repeated identical calls is the harness's (`r3/feedback.Repeats`, every arm), not the gateway's; the
gateway only reacts to it (`stall`).

---

## 8. Agent execution and the change lifecycle

### 8.1 One run, end to end

```mermaid
sequenceDiagram
  participant D as Run driver (runner)
  participant W as Workspace
  participant L as Agent loop
  participant G as Gateway (PRISM_GW arms)
  participant T as Tools
  participant P as PRISM (working index)
  participant S as Gate / scorer / records
  D->>D: attempts - fresh, re-run (earlier attempt moved) or resume (from the record)
  D->>W: worktree at parent, start patch, environment (uv)
  D->>P: first build (r0), PRISM arms on deletions - start snapshot
  loop each turn, until done is accepted, the turn cap, the budget, or stuck_done
    L->>L: model call (history compacted and windowed, ledger appended)
    L->>G: before(call)
    alt blocked
      G-->>L: refusal (overridable)
    else run
      L->>T: tool call
      T->>P: refresh if bytes changed (r_n), answer
      T-->>L: answer (capped)
    end
    L->>G: after(call, answer or refusal) - notes appended, interventions logged
    opt done (not blocked)
      L->>S: done gate - target status, visible tests
      S-->>L: accepted, or what is unmet
    end
  end
  D->>S: records (final state, environment), review, score, outcome
  D->>W: worktree removed
```

### 8.2 Harness responsibilities in the run [Implemented]

| Step | Component | What |
|---|---|---|
| Attempts | `r3/attempts.py` | a fresh start; a re-run (an earlier attempt's files moved to `attempts/<run>.<n>/`); or a resume: a run whose loop finished but which has no score file is scored on its recorded final state, and refused without one, never on its start state |
| Workspace | `runner.run_task` | a git worktree at the task's parent; the start patch; the environment (`r3/pybuild.PyEnv`: a uv virtualenv in `.r3-venv`, the project's lockfile or dependencies resolved as of the commit's date, an editable install) |
| The loop | `r3/loop.AgentRun` | one tool call per turn; the turn cap (60 in the current studies), the token budget (1,000,000), the window rule, history compaction (`r3/compaction.py`: superseded and stale reads collapsed), the per-turn ledger |
| Model client | `r3/mistral_raw.OllamaRawChat` (devstral's native tools, the template rendered by the harness), `OllamaChat`, `OpenAIChat` | |
| Shared tools | `r3/shared_tools.SharedTools` | `edit_file` (one exact, unique span; with `--guards`, `occurrence`; with `--edit-fix`, a one-line edit matching apart from leading whitespace keeps the file's indentation); `read_file`, `list_dir`, `grep`, `run_tests`, `done` |
| Feedback | `r3/feedback.py` | a syntax warning after an edit that breaks a file; the first real error of a test run; a note on a repeated identical call, and (guards) the third identical call with the identical answer refused |
| Done gate | `r4/done_gate.DoneGate` | `done` accepted only if: a file changed; the visible tests that passed at the start still pass; and, by family, the target is gone (delete), the listed tests pass (feature), or the stated change is complete by the static check (rename, signature, move: `r4/derived_checks.py`, `ast` and `tokenize` only, saying how many places are unmet, never where). Never PRISM's output or the hidden tests |
| Records and scoring | `runner`, `r4/*` | [section 10](#10-evaluation-and-observability) |

### 8.3 PRISM responsibilities in the run

- the index of each revision, kept equal to a cold build of the current tree (`WorkingIndex`);
- every PRISM tool's answer (`ToolLayer`, `prism.*`);
- the gateway's decisions and notes (PRISM_GW arms);
- the start snapshot's historical answers (deletion tasks, PRISM arms).

### 8.4 What every arm gets the same way

The loop, model, prompt structure, turn cap, budget, shared tools, feedback, guards, edit-fix rule, compaction, ledger,
done gate, environment and scoring are the same in every arm. Only the index tools differ (`r3/loop.index_doc`):

| Arm | Index tools |
|---|---|
| `BASELINE_LSP` | `find_references` (jedi), `semantic_search` (BM25 over code chunks), `ast_search` (ast-grep), `run_shell` (read-only) |
| `PRISM_GW`, `PRISM_GW_C`, `PRISM_GW_E` (with the gateway) and `PRISM_LSP` | the nine PRISM tools of [section 6.2](#62-the-agent-facing-tools) |
| `PRISM_ONLY` (Phase 3 only) | PRISM's tools, without `read_file` and `grep` |
| `PRISM`, `INJECTED`, `BASELINE` (`related_code`, BM25 over PRISM's index) | earlier arms (R3, the re-baseline); not in the current studies |

**BASELINE_LSP's tools import nothing from PRISM** (`r3/lsp_tools.py`, `r3/baseline_tools.py`). The runner still
builds PRISM's working index in every arm, but no baseline tool reads it.

### 8.5 Intermediate revisions and the final state

- **Intermediate states** are not stored as trees. They are reconstructable: every edit's complete arguments and the
  opening of its reply are in the transcript, and replaying them through the real tool reproduces the final tree
  (validated: 30 of 30 dry runs, 40 of 40 Phase 3b model runs; `breadth/FINAL_STATE.md` section 6.2).
- **The final state** is recorded, when `--record-final` is on, after the loop and before review and scoring:
  - the start patch, from the parent to the start state;
  - the final patch, from the start to the end;
  - both tree hashes;
  - the environment.

  The worktree itself is removed after scoring.

---

## 9. Historical dependencies and deletions

**Status:** [Experimental]. `src/prism/history.py`; `AMENDMENTS.md` ("POC 2 amendment 1").

### 9.1 Why

The working index rebuilds from the current tree, so a deleted definition takes with it every edge that pointed to
it: "what used `X`?" has no answer once `X` is gone, and those uses are exactly what a deletion must clean up.

### 9.2 How [Experimental]

- **Capture:** right after the first build, `HistoricalGraph(builder, root)` keeps the start builder and the exact
  bytes it parsed, read-only.
- **Immutability:** a SHA-256 fingerprint over the main and reference graphs' nodes and edges and the files' hashes,
  taken at capture; `verify()` recomputes it before every read, and a mismatch raises `SnapshotChanged`.
- **Use:** pull only. `prism_find_references` falls back to it only when the current graph cannot resolve the symbol
  (`ToolLayer._historical_references`).
- **Three kinds of fact, kept apart** (`status`):
  - *historical:* where the definition was used at the start;
  - *current:* where each such line is now, followed through the edits, and whether it still holds the name;
  - *confirmed broken:* the file does not parse, an import of a removed name, or an undefined name (pyflakes).

  A historical place is never assumed broken.
- **Scope:** only deletion tasks, and only the PRISM arms that keep history (`runner.HISTORY_ARMS`: `PRISM_LSP`,
  `PRISM_GW`, `PRISM_GW_C`, `PRISM_GW_E`).

### 9.3 Measuring it after the run

`r4/history_eval.py` runs in its own process after the loop, for deletion tasks in every POC 2 arm, from the start and
final tree IDs only. It builds the start index again and gives each historical place's state in the final tree. It is
an evaluation, not shown to any agent.

### 9.4 The experimental boundary

**BASELINE_LSP never constructs or holds a snapshot, and the gateway never reads one** (`runner.run_task`, the comment
at the snapshot's construction). The deletion-time evaluation (9.3) runs for every arm alike, after the run.

---

## 10. Evaluation and observability

### 10.1 What the Harness measures (per run)

| Measure | Where | Status |
|---|---|---|
| **Task resolution** (the primary outcome in R4 and the breadth study): `score.resolved`, on the final tree, with the scored test files restored and the hidden patch applied: at least one test scored and every fail-to-pass and pass-to-pass test passing; for a deletion, the target absent; for a rename, signature or move task, the static completeness check passing. **An accepted `done` is not required** | `runner.score` → `score.resolved` | [Implemented] |
| **The runner's completion outcome:** `resolved` (an accepted `done` and `score.resolved`), `unresolved` (an accepted `done`, not resolved), `stuck` (turn cap), `budget`, `stuck_done` (3 gate rejections in a row), `error` (the model call failed). R3's convention; in the breadth study it is the secondary `resolved_and_completed`, never the primary | `runner.outcome` | [Implemented] |
| Changed files and functions, F1 against the developer's change | `score.agent_files`, `file_f1`, `function_f1` | [Implemented] |
| Places left (derived tasks): the static check | `score.derived_check` (`r4/derived_checks.py`) | [Implemented] |
| Descriptive review: new undefined names, new syntax errors, helper reuse, escaping kept, API match | `r4/code_review.py` → `review` | [Implemented], descriptive |
| The gateway's record: interventions, outcomes, places, start places | the score file's `gateway` (`Gateway.finish`) | [Experimental] |
| The deletion end state | `history_eval` | [Experimental] |
| Turns, tokens, tool calls, parse errors, edit fixes | the score and summary files | [Implemented] |
| **The transcript:** per turn, the raw reply, the tool and its complete arguments, the answer's first 300 characters and SHA-256, token counts, gateway notes and flags | `<run>.jsonl` | [Implemented] |
| **The final state:** start and final patches, tree hashes | `final_state/<run>.{start,final}.patch`, `.final.json` (`--record-final`) | [Validated] (`breadth/FINAL_STATE.md`) |
| **The environment:** Python, uv's version, platform, install steps, package freeze and its hash | `final_state/<run>.env.json` | [Validated] |
| **Earlier attempts** | `attempts/<run>.<n>/` with `attempt.json` | [Validated] |

### 10.2 What the Harness measures (per study)

- **Health check per shard:** at most 2 infrastructure deaths and parse errors below 2% of turns
  (`r4/rebaseline_report.health`).
- **Session checks:** pinned code (commit and source-tree hashes), model layers, Ollama version, GPUs, a
  raw-template pre-flight (`kaggle/r4_*_cell.py`).
- **The counting rule** (the breadth study): every planned run once, at its last permitted attempt; `error` or
  missing counts as not resolved, in both arms, with a sensitivity analysis without them (`r4/breadth/counting.py`,
  `breadth/AMENDMENT_DRAFT.md` section 3).
- **Why two resolution measures:** a correct tree need not end with an accepted `done` (the agent stops at the turn
  cap, or the done gate or the gateway refuses it over test-file places the scorer replaces with the developer's). The
  primary counts the tree; the secondary `resolved_and_completed` and each arm's run endings show completion
  (`breadth/DESIGN.md` section 7; decision of 2026-11-29).
- **Pre-registered analyses** per phase (`AMENDMENTS.md`).

### 10.3 PRISM's own telemetry

- `prism mcp --debug-log DIR` (or `PRISM_DEBUG_LOG`): every MCP tool call's arguments, per-stage timings, cache
  behaviour, what was retrieved and delivered (`prism.debug.recorder`); `prism.debug.copilot` and `timeline` join them
  with an editor's chat log. [Implemented]
- `get_graph_status`: symbol and edge counts, runtime-confirmed and discovered edges, tag counts, the snapshot
  signature. [Implemented]
- In a research run: the `refresh` record per index-backed turn (changed, gated, rebuilt, probe time, build time) in
  the transcript. [Implemented]

### 10.4 Reproducibility and artefacts

- **Pinned code:** each cell checks out one commit and stops if the `src` or `harness` tree hash differs.
- **Pinned tasks:** each task file carries the SHA-256 of its task list, checked by the cell.
- **Results:** pushed to `reports/r4/<stage>/`.
- **Rebuilding a run's final state from its record:** `r4/final_state verify OUT ... [--rescore TASKS CACHE]`.
- **Replaying a transcript against its record:** `r4/breadth/limits/replay_check.py`.

---

## 11. Research status: what the experiments show

These are observations under the stated conditions, quoted from the reports; they are not guarantees, and this
document does not reinterpret them.

| Phase | Result as recorded | Source |
|---|---|---|
| T2/T5 retrieval (October 2026) | for blast-radius queries, the deterministic caller slice (R0) at least as good as LLM selection (R1); significant on tRPC only | [R10](#r10-empirical-evaluation-harness); `reports/harness_r0r1/R0_vs_R1_T5.md` |
| Phase 3 POC (PRISM_LSP, PRISM_ONLY vs BASELINE_LSP) | **NO-GO** under the pre-registered rule | `harness/experiments/r4/PHASE3_POC_RESULTS.md` |
| Phase 3 POC 2 (with the gateway) | **GO** for both PRISM arms under the pre-registered rule (PRISM_GW 10 of 12 hidden-task runs, BASELINE_LSP 2); explicitly "a proof of concept, not a confirmed effect": 4 rename tasks, Python, one model | `harness/experiments/r4/FINAL_REPORT.md` |
| Phase 3b (arms A, C, E, BASELINE_LSP) | the primary test (A vs E on p3-hidden-15) not significant (p = 0.080) | `harness/experiments/r4/phase3b/RESULTS.md`, `EVIDENCE_AUDIT.md` |
| The breadth study (32 held-out tasks, 4 families) | designed and admitted; not run | `harness/experiments/r4/breadth/DESIGN.md`, `TASKS.md` |

---

## 12. Contradictions, gaps and open questions

**Contradictions between documents and code, found for this edition:**

| # | Where | Finding |
|---|---|---|
| 1 | Edition 1, §8.2 (MCP tools) | `prism.change_context` and `prism.ask` were missing; corrected in [R8.2](#r82-tools) |
| 2 | Edition 1, §3.4 (edges) | `ENCLOSES` and the reference graph were missing; added ([section 5.1](#51-the-graphs-and-their-relationships-implemented)) |
| 3 | Edition 1, §2.1 (packages) | `impact`, `deps`, `summaries`, `serializers`, `debug`, `gateway`, `history`, `git_files`, `language_tiers`, `references`, `nlq` missing; added |
| 4 | `HARNESS_ENGINE_REVIEW.md` | its phase 1 (a supported snapshot API, revision IDs on answers, `RunConfig`) and phase 2 (the evidence ledger) were not built; the private-cache injection it calls "the tightest coupling" remains. Compaction's stale-read rule (`r3/compaction.py`) covers part of the ledger's purpose for reads |
| 5 | `PHASE3_ARCHITECTURE.md` "nothing is intercepted" | true for the arms without a gateway; the gateway arms intercept by design (the same document, POC 2) |
| 6 | `DESIGN.md` (breadth) vs `runner.outcome` | the primary outcome is `score.resolved`; `outcome` counts a run as resolved only if it also called `done`. **Resolved 2026-11-29 (Option A):** `score.resolved` is the primary; `outcome`'s `resolved` is the secondary `resolved_and_completed` ([section 10.1](#101-what-the-harness-measures-per-run)) |

**Gaps in the architecture:**
- **Agent tools outside PRISM's package.** Six agent-facing PRISM tools live only in the harness (`r3/tools.py`), with
  no MCP equivalent; `WorkingIndex` too.
- **No revision ID on any answer.** A model cannot tell an answer from an older graph from a current one; the
  history's compaction marks stale reads, not stale PRISM answers.
- **Non-Python languages in the agent tools.** The reference graph is Python only ("JS/TS next"); the experiments are
  Python only.
- **The working index's gate** (more error nodes than the last indexed version) "awaits the team's sign-off" in its own
  docstring.

**Open questions (not answered here):**
1. **Hybrid Option C.** Where was it decided, and what should "a validated final graph" be validated against, and
   published to whom: the scorer, a later session, the MCP server? Should working revisions be kept side by side and
   numbered, and should answers carry their revision? Should the baseline (start) graph be kept for every task, not
   only deletions?
2. Should `WorkingIndex` and the harness-only tools move into `src/prism` behind a supported snapshot API, as the engine
   review proposed?
3. Should the gateway track name-only calls of methods (the bd-signature-03 limit)?

---

## 13. Evidence sources

**PRISM code:**
- `src/prism/cli.py` (`build_pipeline`, `discover_files`);
- `src/prism/git_files.py`, `src/prism/language_tiers.py`;
- `src/prism/graph/concrete_builder.py`, `graph/references.py`, `graph/symbol_table.py`;
- `src/prism/impact/*.py`, `src/prism/query/nlq.py`, `src/prism/summaries/*.py`;
- `src/prism/mcp/server.py`, `mcp/cache.py`;
- `src/prism/traversal/_cache_keys.py`, `src/prism/runtime/index_cache.py`;
- `src/prism/gateway/gateway.py`, `src/prism/history.py`;
- `src/prism/deps/*.py`, `src/prism/debug/*.py`.

**Harness code:**
- `harness/experiments/r3/`: `runner.py`, `attempts.py`, `loop.py`, `tools.py`, `working_index.py`,
  `shared_tools.py`, `feedback.py`, `compaction.py`, `lsp_tools.py`, `baseline_tools.py`, `pybuild.py`,
  `mistral_raw.py`, `pilot_run.py`;
- `harness/experiments/r4/`: `done_gate.py`, `progress_ledger.py`, `code_review.py`, `history_eval.py`,
  `final_state.py`, `rebaseline_report.py`, `phase2_dryrun.py`, `breadth/counting.py`;
- `kaggle/r4_phase3b_cell.py`, `kaggle/r4_breadth_pilot_cell.py`.

**Documents:**
- the README;
- `docs/design_formalism.md` (the mathematics);
- `docs/architecture_boundaries.md` (v1 non-goals);
- `docs/phase_c_architecture_spec.md` (external dependencies);
- `harness/experiments/r4/HARNESS_ENGINE_REVIEW.md` (the Harness/PRISM boundary);
- `PHASE3_ARCHITECTURE.md` (the framing);
- `AMENDMENTS.md` (pre-registrations, POC 2 and its amendment 1);
- `PHASE2_B_DESIGN.md` (the reference graph);
- `COMPACTION_DESIGN.md`;
- `breadth/GATEWAY.md`, `breadth/FINAL_STATE.md`, `breadth/DESIGN.md`, `breadth/TASKS.md`,
  `breadth/AMENDMENT_DRAFT.md`;
- `PHASE3_POC_RESULTS.md`, `FINAL_REPORT.md`, `phase3b/RESULTS.md`, `phase3b/EVIDENCE_AUDIT.md`.

**This edition's checks:**
- Appendix B's 38 constants compared with the code: 38 match.
- The node and edge model, the storage paths, the MCP tool list and the package map read from the code.
- Part II's other content carried over from edition 1; spot-checked, not re-derived line by line.

---

# Part II. Engine reference

Edition 1's engine description (2026-10-08), kept because it is the detailed reference for ingestion, distances,
packing, runtime feedback, storage, caches and the MCP server. Sections are renumbered R3–R12 (edition 1's §3–§12) and
their cross-references updated; labels follow [section 0](#0-how-to-read-this-document). Corrections from this edition are marked
**(edition 2)**.

## R3. Ingestion and static analysis

### R3.1 Languages and precision tiers [Implemented]

| Language | `PrecisionTier` | Meaning |
|---|---|---|
| Python | `tier1` Semantic & Instance Precision | Full instance binding, Rules A–D, relative imports and barrel resolution |
| TypeScript / TSX / JavaScript | `tier2` Structural & Lexical | CST linking, import/export, class relations; no instance binding |
| Java, C# | `tier2` | as above |
| Go | `tier3` Lexical & Package-level | Package imports, receiver/parameter type binding, `EMBEDS` |
| Robot Framework (`.robot`, `.resource`) | — (no grammar; line-based reader) | Test cases and user keywords as symbols; keyword calls to user keywords and Python library keywords (`prism.graph.robot_framework`) |

JS/TS test-runner callbacks (Playwright, Jest, Vitest, Mocha) are registered as test symbols, and Playwright fixtures are typed through `base.extend<T>()` and `use(new C())` (`prism.graph.js_test_blocks`). See `docs/manual_sanity_check.md`.

The tier label is a coarse summary. The authoritative per-feature capability matrix is in `docs/design_formalism.md` §7.

`--language-tier tier1-only` restricts indexing to `TIER_1_ONLY_LANGUAGES` (Python).

### R3.2 Pipeline

1. **Discovery.** `prism.cli.discover_files(repo_root, language_tier)` walks the repository, maps extensions to `LanguageID`, and skips vendored and excluded paths.
2. **Parse.** Each file is parsed once with tree-sitter (`prism.parser.tree_sitter_loader`). The source bytes read for parsing are the same bytes hashed for the cache (§R7.1).
3. **Pass 1, `pass1_collect_definitions`.** Registers every definition in the `GlobalSymbolTable`.
   - Registered: functions, methods, classes, Go structs and receiver methods (`pkg.Type.Method`), and TS interfaces (`kind="interface"`).
   - Also registered: attributes (feeding the attribute index), import maps and the `ExportRegistry`.
4. **Pass 2, `pass2_resolve_calls`.** Resolves every call site and heritage clause to edges in $G_C$ (§R3.4).
5. **Tagging.** `TaggingEngine.tag_graph` produces $M: V\to 2^{\text{Tags}}$.
6. **Contracts.** `ContractExtractor` records state mutations, effects, return shapes and guard clauses.
7. **Semantics (v1.1).** `compute_feature_masks(builder)` produces $\Phi(v)$ (§R3.7).

### R3.3 Node model [Implemented]

A node is keyed by its **fully qualified name** (qname), for example `django.db.models.query.QuerySet.get` or `pkg.Type.Method`. The `SymbolInfo` / node attributes are:

| Field | Type | Notes |
|---|---|---|
| `kind` | `function \| method \| class \| interface \| attribute` | |
| `file` | path | absolute at index time, relative in envelopes |
| `line_range` | `(start, end)` | 1-based, inclusive |
| `language_id` | `LanguageID` | |
| `tags` | `set[str]` | mirrors $M$ |
| `signature`, `params` | | used for arity and manifests |

There are also **sentinel nodes**:
- `UnresolvedPolymorphicNode`: a call site that matches ≥2 plausible targets and that the resolver refuses to guess.
- `DynamicEdgeSentinel`: `getattr`, `eval`, subscript dispatch and similar.

Sentinels are never packed as code. They exist so an ambiguity is visible rather than silently dropped.

### R3.4 Edge types [Implemented]

| Relation | Traversable | Produced by | Structural weight $w_{rel}$ (D_hybrid) | Causal base $w_{base}$ |
|---|---|---|---|---|
| `CALLS` | yes | Pass 2 call resolution | 1.00 | 1.00 |
| `INSTANTIATES` | yes | constructor call `C(...)` / `new C()` / composite literal | 1.00 | 1.00 |
| `OVERRIDES` | yes | method redefinition along the MRO | 0.90 | 0.90 |
| `EXTENDS` | yes | class inheritance (C3-MRO approximation) | 0.85 | 0.85 |
| `EMBEDS` | yes | Go struct embedding (BFS depth shadowing) | 0.85 | 0.85 |
| `IMPLEMENTS` | yes | TS/Java/C# interface implementation | 0.80 | 0.80 |
| `READS_STATE` | **no** | attribute/state reads | — | — |
| `ENCLOSES` **(edition 2)** | only by the blast-radius caller walk (`packer.candidate_index`, at no extra hop) | a closure defined inside a function: the function → the closure (`concrete_builder`, "Fix C") | — | — |

**(edition 2) The reference graph.** Uses other than calls and inheritance (imports, `__all__`, annotations, isinstance, decorators, values...) are edges of a separate graph, `builder.reference_graph` (relation `REFERENCES`, with `ref_kinds`), so the main graph's meaning as a call graph is unchanged ([section 5.1](#51-the-graphs-and-their-relationships-implemented)).

Edge `kind` qualifiers multiply the weight:

| `kind` | Meaning | Multiplier |
|---|---|---|
| (absent) | confidently resolved | 1.0 |
| `TENTATIVE_CALL` | best-effort static link: unique-name, family root, receiver-name, attribute index, inferred return type, virtual dispatch, Go Stage 2 | `RELATION_TENTATIVE_CALL_WEIGHT` = 0.60 |
| `TENTATIVE_DYNAMIC_CALL` | runtime fuzzy-anchored link (§R5.5) | 0.65 |

Other edge attributes:

| Attribute | Values / meaning |
|---|---|
| `confidence` | `STATIC` (default), `CONFIRMED_RUNTIME`, `TENTATIVE_RUNTIME` |
| `provenance` | `STATIC_ANALYSIS`, `RUNTIME_DISCOVERED`, `RUNTIME_FUZZY_MATCHED` |
| `runtime_invocation_count` | int |
| `high_trust_runtime` | bool (RuntimeTrust ≥ 0.9) |
| `unobserved_in_traces` | bool (Bayesian degradation, §R5.4) |
| `dispatch_of` | for a virtual-dispatch expansion edge: the statically named target it was expanded from |
| `call_sites` | list of `CallSiteContext` (§R3.5) |

**Weight versus cost.** In both distance systems a *weight* means higher is closer, and the hop *cost* is its inverse ($1/w$ for $D_{hybrid}$, $1/W$ for the causal path). A multiplier below 1 on a weight therefore makes an edge **farther**.

### R3.5 Call-site context [Implemented]

Every resolved call carries a `CallSiteContext` (`prism.graph.call_site`):

| Field | Meaning |
|---|---|
| `call_kind` | direct / method / constructor / dynamic |
| `inside_loop`, `inside_try_catch`, `guarded_by_null_check` | control context |
| `args_passed_count` | arity at the call site |
| `argument_flow` | which caller values flow into which parameters |
| `bound_to` | name the result is assigned to, if any |
| `is_return_bound` | the callee's result is used (assigned, returned, unpacked) |
| `call_site_role` | e.g. guard, transform, sink |

These fields feed the upstream blast-radius weights (§R4.3) and the manifest annotations (`binds_return`, `nontrivial_args`).

### R3.6 Call resolution rules [Implemented]

Pass 2 tries the following rules in order. The first rule that yields exactly one target wins.

1. **Lexical / import resolution.** Local scope, then module scope, then the `LocalImportMap`, then `resolve_export`.
   - `resolve_export` follows recursive barrel chains, bounded by `EXPORT_RESOLUTION_MAX_DEPTH = 5` with a `visited` cycle set.
   - It returns only a real symbol or `None`. It never guesses (Invariant 3).
2. **Instance binding (Python, Rules A–D).** `x = C(...)` binds `x: C` in the `InstanceTypeMap`, so `x.m()` resolves along `C`'s MRO.
   - **Return-type inference**: `x = f()`, where `f` returns `C(...)` or is annotated `-> C`, binds `x: C` with `inferred=True`. Calls through an inferred binding are marked `TENTATIVE_CALL`.
3. **Receiver-name typing.** `self.repo.save()` resolves through an attribute whose type is known, or through the attribute index (one class owns `repo`). Such calls are tentative.
4. **Go receivers.** Receiver, parameter and short-var-decl type signatures bind confidently (Issue B1). A codebase-unique receiver method is a tentative fallback (Stage 2). Measured receiver-call resolution on gin is 49.75%.
5. **Single-family root resolution.** If every candidate with a given method name belongs to one inheritance family, link the family root (tentative).
6. **CHA virtual dispatch.** A call resolved to `Base.m` is expanded to every override `Sub.m`, each a tentative edge carrying `dispatch_of="Base.m"`. Data-flow extraction skips `dispatch_of` edges, so the call site stays unambiguous for return-binding analysis.
7. **Builtin guard.** For a builtin-named method (`get`, `append`, `items`, …) with **≥2** candidates, the resolver does not guess. It emits an `UnresolvedPolymorphicNode` sentinel. With exactly one candidate, the normal rules apply. `*args`/`**kwargs` forwarding is treated as builtin.
8. **Otherwise**: the call becomes a sentinel or is dropped as external. External dependencies are resolved separately by `prism.external` (role `external`, budget fraction 0.125 with a floor of 256 and a ceiling of 1,024 tokens).

### R3.7 Semantic layers [Implemented]

**Tags (`prism.tagger.rules`).** The rule-based labels are:
- `#auth_guard`, `#db_read`, `#db_write`, `#dynamic_attribute`, `#dynamic_hazard`, `#entrypoint`, `#error_handler`, `#event_consumer`, `#event_producer`, `#external_io`, `#io_sink`, `#payment_charge`, `#property`, `#pure_transform`, `#route_handler`, `#state_mutation`;
- plus the runtime-only `#dynamic` (§R5.3).

The **metamodel** (`prism.graph.metamodel`) is a tag graph with relations such as `REQUIRES_BEFORE`, for example `#db_write` requires `#auth_guard` somewhere in its ancestry. It is exposed through `get_architectural_invariants`.

**Four-axis mask** (`prism.semantics.bitmask.FeatureBit`, a 64-bit `IntFlag`):

| Bits | Axis | Values |
|---|---|---|
| 0–9 | Substance $S(v)$ | `SINK_NETWORK_IO`, `SINK_DATABASE_IO`, `SINK_FILESYSTEM_IO`, `SINK_PROCESS_IO`, `SINK_TIME_IO`, `SINK_RANDOMNESS`, `SINK_PURE_COMPUTE` (bits 0–6; 7–9 reserved) |
| 10–24 | Form $F(v)$ | `RETRY_LOOP`, `BRANCH_DISPATCH`, `GUARD_EARLY_EXIT`, `PIPELINE`, `VALIDATOR`, `BATCH_LOOP`, `WRAPPED_TRY`, `RECURSIVE`, `ASYNC_CONCURRENT`, `LINEAR` |
| 25–34 | Output $O(v)$ | `PREDICATE`, `COMMAND`, `QUERY`, `FACTORY`, `TRANSFORMER`, `AGGREGATOR`, `FLUENT`, `ASYNC_DEFERRED`, `GUARD` |
| 35–44 | Role $R(v)$ | `ENTRYPOINT`, `ORCHESTRATOR`, `ADAPTER`, `LEAF_UTILITY`, `BRIDGE`, `PUBLIC_API`, `LEAF_SERVICE` |
| 45–63 | reserved | |

**Known limitation.** On real corpora the masks are close to degenerate: `SINK_PURE_COMPUTE` is set on 87–97% of functions. Coverage novelty $\delta_{feat}$ (§R4.4) is therefore a weak signal in practice.

---

## R4. The blast-radius engine

"Blast radius" means the set of symbols that may need attention when the seed changes. That is mainly its **transitive callers** (upstream), plus the immediate downstream contracts the seed depends on. Prism implements it in three cooperating places.

### R4.1 Distances

#### R4.1.1 $D_{hybrid}$ (classic path) [Implemented]

For each $v$, the engine computes the weighted shortest hop count `hops(s, v)` on the undirected view of the traversable relations (`DistanceEngine._weighted_undirected`). The per-edge cost is computed in two steps.

First, a structural weight, where higher means closer:

$$
w(e)=\frac{w_{rel}(e)\cdot k_{tent}(e)\cdot \gamma(e)}{\sqrt{h(\deg^-_u)\,h(\deg^-_v)}},\qquad h(n)=1+\ln\!\big(1+\max(n-1,0)\big)
$$

Then the hop cost, where lower means closer:

$$
\ell(e)=\frac{1}{w(e)}\cdot r(e)
$$

where:
- $w_{rel}$ comes from the edge-type table in §R3.4;
- $k_{tent}\in\{1, 0.60, 0.65\}$;
- $\gamma(e)=$ `GAMMA_UNOBSERVED` $=0.50$ if `unobserved_in_traces`, otherwise 1;
- $h$ is the **hub fan-in penalty** on in-degree. It is split as a square root per edge, so a path that *passes through* a hub pays the full penalty once, while a direct call into a hub pays only its square root;
- $r(e)=0.5$ if `CONFIRMED_RUNTIME`, $0.25$ if also `high_trust_runtime`, otherwise 1.

So a tentative edge (×0.60), an unobserved edge (×0.50) or an edge touching a hub becomes **longer**, and a runtime-confirmed edge becomes **shorter**. Unobserved edges are re-priced, never deleted.

Then:

$$
\text{raw}_{gc}=\frac{\text{hops}}{\text{max\_hops}},\qquad
\text{tag\_bonus}=\text{margin}\cdot\frac{\lambda}{\text{max\_hops}}\cdot\hat d_{gt},\qquad
D_{hybrid}=\min\!\big(\lambda\,\text{raw}_{gc}+\text{tag\_bonus},\;1\big)
$$

where:
- $\lambda=0.7$, $\text{max\_hops}=10$, $\text{margin}=0.5$;
- $\hat d_{gt}=\min(\text{tag\_distance}/\texttt{MAX\_TAG\_DISTANCE},1)$, where `tag_distance` is the metamodel's distance between the seed's and the node's tag sets (`metamodel.get_tag_distance`).

The final value is clamped to $[0,1]$ for the packer and the resolution tiers. The monotonicity argument is made on the unclamped sum.

Because the tag bonus is bounded by half of one hop, it can reorder candidates at equal hop distance but can **never** move a farther node ahead of a closer one. This is **Topological Monotonicity**, Invariant 1, proven in formalism §2.2.

Polysemy scoring (choosing among same-name candidates) is:

$$
\text{Score}=0.50\,N+0.35\,A+0.15\,L,\qquad L\in\{1.0,0.6,0.2\},\qquad \text{threshold}=0.85
$$

where N is the namespace match, A the arity match and L the locality.

#### R4.1.2 Causal distance (v1.1 path) [Implemented]

$$
W(u,v)=w_{base}(rel)\cdot k_{tent}(u,v)\cdot\big(1+\lambda_1 I_{df}(u,v)+\lambda_2 I_{guard}(u,v)\big),\qquad c(u,v)=\frac{1}{W(u,v)}
$$

- $\lambda_1=0.25$, $\lambda_2=0.15$, and $W_{max}=1.0\times1.40$.
- $I_{df}$ is 1.0 for a nested call argument (`store(clean(raw))`), 0.9 for a variable hand-off (`x=clean(raw); store(x)`), and 0.7 for an attribute hand-off.
- $I_{guard}$ is 1.0 for a predicate gate, 0.9 for an exception gate, and 0.9 for an early-return gate.

**Synthetic edges.** A (producer, consumer) pair with data-flow or guard evidence and no structural edge gets a synthetic `CALLS`-priced edge. These pairs are usually siblings under one orchestrator.

**Gate (recent):**

$$
\text{create}(u,v)\iff \text{Pred}(u)\cap\text{Pred}(v)=\varnothing\;\lor\;\exists f\in\text{Pred}(u)\cap\text{Pred}(v):\;k_{tent}(f,u)=k_{tent}(f,v)=1
$$

In words: an inference is never stacked on two best-effort guesses.

`continuous_dijkstra.compute_topological_distances(builder, s)` runs Dijkstra once over a directed `nx.DiGraph` with costs $c$. The horizon is `d_max` (default 5.0 for MCP; the packer's own `DEFAULT_MAX_HOPS` is 6.0). The distance field is frozen before selection begins.

### R4.2 The upstream frontier (`prism.packer.blast_radius`) [Implemented]

Callers are not reachable along `successors()`, so the packer adds an explicit **upstream frontier** of callers of already-admitted nodes:

$$
W_{up}(f\to v)=w_{base}\cdot k_{tent}(f,v)\cdot\big(1+\mu_1\,\mathbb 1[\text{return unpacked}]+\mu_2\,\mathbb 1[\text{non-trivial args}]\big)
$$

- $\mu_1$ = `MU_RETURN_UNPACK` = 0.30;
- $\mu_2$ = `MU_NONTRIVIAL_ARGS` = 0.20;
- `CONTRACT_PRESERVATION_MULTIPLIER` = 1.30.

A caller that *consumes* the seed's return value, or passes real expressions into it, is the one most likely to break, so it is pulled closer. Non-trivial arguments exclude literals and bare names; see `_TRIVIAL_ARG_NODE_TYPES`.

Limits:
- `DEFAULT_UPSTREAM_MAX_HOPS` = 1.5;
- `UPSTREAM_FRONTIER_CAP` = 3 callers admitted per expansion;
- only *confident* (non-tentative) upstream callers can be force-admitted.

### R4.3 Design C: the bidirectional manifest (`prism.packer.candidate_index`) [Implemented]

The two-pass engine's Turn-1 manifest is the agent-facing blast-radius view. With `direction="both"` (enabled for blast-radius tasks through `PRISM_BLAST_MODE`):

1. **Upstream.** BFS over the reverse `CALLS`/`INSTANTIATES` edges from $s$ to `UPSTREAM_WALK_MAX_HOPS` = 6. Symbols with `SymbolRole == VERIFICATION` (tests, fixtures) are excluded.
2. **Downstream.** The causal-distance neighbourhood within `CANDIDATE_INDEX_MAX_HOPS` = 3.0, plus every node on the seed's **real call chain**. The call chain is reachable by hop count, so tentative discounts cannot push real callees out ("hop-count admission").
3. **Interleave.** Caller and downstream rows are interleaved under the manifest budget (13,000 tokens in the harness). Downstream rows are ordered by `dist_w`.

**Row grammar** (one line per symbol):

```
qname|role|kind|signature|calls=[c1,c2,…](|binds_return)(|nontrivial_args)|lines=N
```

| Field | Rule |
|---|---|
| `role` | `seed`, `callee`, `caller`, `transitive` |
| `signature` | Full declaration (`_full_declaration`), capped at `MANIFEST_SIGNATURE_MAX_TOKENS` = 128, then suffixed `" …[signature truncated]"`. Long string literals are collapsed, and `\|` is replaced by `¦`. |
| `calls=[…]` | up to `_MAX_CALLS_PER_SYMBOL` = 12 resolved callees |
| `binds_return`, `nontrivial_args` | from §R3.5, on caller rows |
| `lines=N` | body length, so the selector can judge cost |

Turn 2 (`retrieve_requested`) hydrates the requested names. It always unions in the seed's direct callees, and prices and compresses everything under the arm budget.

### R4.4 Submodular selection [Implemented]

$$
V(v)=\frac{1}{(1+d_w(s,v))^2}\Big(1+\beta\,\delta_{feat}(v)\Big),\qquad
\delta_{feat}(v)=\min\big(\text{popcount}(\Phi(v)\,\&\,\lnot\,\text{covered}),\,\delta_{max}\big)
$$

- $\beta=0.10$, $\delta_{max}=10$.
- Admission is greedy by density $V/\text{cost}$ from a precedence-constrained frontier, with `covered |= Φ(v)` after each admission.
- The dominance bound requires $\beta\delta_{max}<1.25$. Violating it raises `ValueError`.
- Dominance of a closer node holds only for $d\in\{0,1\}$ (`MAX_DOMINANT_SEED_DISTANCE`=1). At $d=2$, $1/9<2/16$, a documented counterexample.

Gates:
- **Phase E scope gate.** Nodes at $d\ge$ `SCOPE_GATE_MIN_DIST` = 2.0 without a substance sink are filtered. Nodes at $d\le$ `PHASE_E_IMMUNE_DIST` = 1.0 are immune.
- **Novelty streak.** Selection stops after `MAX_ZERO_NOVELTY_K` = 10 consecutive zero-novelty admissions.
- **Stub-packing.** Distance-1 successors that do not fit at full resolution are packed as signature stubs (≤10 header lines; constants ≤64 tokens).
- **Protected roles.** `seed`, `callee` and `caller` are never downgraded.

Envelope overhead reserves: 280 tokens per node tag and 450 tokens for the package envelope.

### R4.5 Blast tiers and thresholds

**[Implemented in part; the rest Proposed]** There are **no** named "Tier 1 / Tier 2 / Tier 3 blast" thresholds in the code. What exists instead:

| Existing mechanism | Value |
|---|---|
| Compression tier by distance | $D\le0.25\to$ L1; $\le0.55\to$ L2; else L3 (seed at L0) |
| Data-flow centrality floor | centrality ≥ 2 forces ≥ L1 |
| Upstream horizon | 1.5 (packer); 6 BFS hops (manifest) |
| Causal horizon | `d_max` 5.0 |
| Language precision tier | `tier1/2/3` (§R3.1), a different concept from blast tiers |

**[Proposed] Blast tiers.** This is the most likely specification if such tiers are introduced. It derives them from quantities Prism already computes and maps them onto the existing compression levels.

| Tier | Definition | Suggested rendering |
|---|---|---|
| **T1 Direct** | callers at reverse hop 1 with `binds_return` or `nontrivial_args`, plus overriding/implementing symbols | L0/L1, always admitted (protected) |
| **T2 Indirect** | reverse hop 2–3, or hop 1 without a contract signal | L2 skeleton |
| **T3 Peripheral** | reverse hop 4–6, or reached only through `TENTATIVE_*` edges | L3 stub / manifest row only |

Equivalently, on the upstream weight: $W_{up}\ge1.2$ → T1; $0.6\le W_{up}<1.2$ → T2; otherwise T3. **Assumption:** the thresholds are chosen so that a confident direct caller with any contract signal ($\ge1.2$) is T1, and any tentative-only path ($\le 0.60\cdot1.5=0.9$, discounted further over additional hops) cannot reach T1.

---

## R5. Dynamic empirical weight feedback

### R5.1 Trace capture [Implemented]

- `prism trace -- <cmd>` runs the command under `prism.runtime.tracer.Tracer` (`sys.settrace`-based).
  - Each `TraceRecord(caller, callee, callee_file, callee_line, …)` is written to `.prism/traces/run_*.jsonl`.
  - Excluded paths (site-packages, stdlib) and synthetic code names (`<module>`, `<lambda>`, comprehensions) are skipped.
- `--ingest-otel F` converts an OpenTelemetry JSON export instead. It reads span kinds and SQL verbs for DB-write detection.
- `trace_validator` checks the file shape before reconciliation.

### R5.2 Reconciliation [Implemented]

For each event $(u,v)$ that resolves to static symbols:

| Case | Effect |
|---|---|
| $(u,v)\in E$ | `confidence = CONFIRMED_RUNTIME`, `runtime_invocation_count += n` |
| $(u,v)\notin E$ | new edge with `provenance = RUNTIME_DISCOVERED`, confirmed |
| $u$ resolved, $v$ not | fuzzy anchor match (§R5.5), otherwise an orphan |
| unresolved | `classify_orphan` → `NO_STATIC_MATCH`, `ANONYMOUS_CLOSURE`, `AMBIGUOUS_SIGNATURE`, `NATIVE_OR_C_EXTENSION`, `DYNAMIC_DISPATCH` (never `None`: Invariant 6) |

### R5.3 RuntimeTrust

$$
\text{RuntimeTrust}=\frac{\text{MatchedEvents}}{\text{TotalEvents}}\quad(1.0\text{ if TotalEvents}=0)
$$

- If RuntimeTrust < 0.5, a `trust_warning` is emitted and static analysis stays primary.
- If RuntimeTrust ≥ 0.9, every confirmed or discovered edge from the run gets `high_trust_runtime=True`.
- A `DYNAMIC_DISPATCH` orphan with a resolvable caller tags the caller `#dynamic`.

### R5.4 Update equations

The effective $D_{hybrid}$ hop cost of an edge after any number of runs, ignoring the hub penalty, is:

$$
\ell(e)=\frac{1}{w_{rel}(e)\,k_{tent}(e)}\cdot
\begin{cases}
0.5 & \text{confirmed}\\
0.25 & \text{confirmed, high trust}\\
1/0.50=2 & \text{unobserved}\\
1 & \text{otherwise}
\end{cases}
$$

The confirmed and unobserved cases are mutually exclusive in practice. A confirmed `CALLS` edge costs 0.5, an untouched one 1.0, and an unobserved one 2.0.

**Bayesian non-observation (negative evidence).** Let $n_u$ be the execution count of $u$ in a run:

$$
n_u\ge \texttt{NON\_OBSERVATION\_EXECUTION\_THRESHOLD}=10\;\land\;(u,v)\notin\text{confirmed}\;\Rightarrow\;\texttt{unobserved\_in\_traces}(u,v)=\text{True}
$$

- The edge is never deleted, so cold error paths stay visible.
- Runtime-discovered edges are not eligible.

**Persistence across runs** (`merge_result_into_state`):

$$
\begin{aligned}
C_{t+1}&=C_t\cup C_{run}\\
D_{t+1}&=(D_t\cup D_{run})\setminus C_{t+1}\\
U_{t+1}&=(U_t\cup U_{run})\setminus C_{t+1}\\
F_{t+1}&=(F_t\cup F_{run})\setminus\text{exactly-resolved}_{run}
\end{aligned}
$$

where $C$ is confirmed, $D$ discovered, $U$ unobserved and $F$ fuzzy-matched. A later confirmation therefore always clears an earlier "unobserved" verdict.

**Why "Bayesian".** The rule is a thresholded likelihood-ratio test. If the edge were real and taken with probability $p$ per execution of $u$, observing zero uses in $n$ executions has likelihood $(1-p)^n$. At $n=10$ this falls below $e^{-1}$ for any $p\ge0.1$. **Assumption:** the implementation uses the fixed threshold and fixed multiplier rather than a continuous posterior. A continuous form, if wanted, is [Proposed]:

$$
\hat p_{e}=\frac{\alpha+k_e}{\alpha+\beta+n_u},\qquad \gamma(e)=\max\!\big(0.5,\;\hat p_e/\hat p_{prior}\big)
$$

with a Beta($\alpha,\beta$) prior, $k_e$ observed traversals, and $\gamma$ clamped so that it never prices an edge below the current 0.5.

### R5.5 Fuzzy anchor matching

Decorated or metaclass-synthesised callees have a `co_qualname` that has drifted from their definition. Within the same file, the matcher picks a function/method whose `line_range` is within `FUZZY_ANCHOR_LINE_WINDOW` = 25 lines of `callee_line`:
- distance 0 (containment) wins, and the innermost span wins among containers;
- otherwise the nearest one wins;
- exact ties are left unresolved.

The resulting edge is `TENTATIVE_DYNAMIC_CALL` (×0.65), with provenance `RUNTIME_FUZZY_MATCHED`. `orphan_resolution_ratio` reports how many orphans were rescued.

### R5.6 Interaction with the v1.1 causal path

The causal path uses `w_base · k_tent` and the data-flow/guard indicators. **It does not currently consume the runtime multipliers**. Those multipliers only affect $D_{hybrid}$ and edge views such as `get_architectural_invariants`.

**[Proposed]** Fold the runtime evidence into $W$ as $W'=W\cdot\gamma(e)/r(e)$. A confirmed edge ($r=0.5$) doubles its weight, and an unobserved edge ($\gamma=0.5$) halves it, mirroring $D_{hybrid}$. This preserves Property 3, since positive evidence never lengthens a path.

---

## R6. Binary encoding and storage format

### R6.1 What exists [Implemented]

| Concern | Actual implementation |
|---|---|
| In-memory graph | `networkx.DiGraph`. Node keys are qname strings, with attribute dicts on nodes and edges. |
| String interning | none explicit; it relies on CPython string sharing for dict keys |
| Edge encoding | Python dict per edge (relation, kind, confidence, provenance, call_sites, …) |
| Adjacency layout | networkx dict-of-dicts |
| Persistence | SQLite at `.prism/cache/index.db`; the graph is stored as `node_link_data` JSON |
| Feature masks | Python `int` (`IntFlag`), 64 bits used |
| Per-file cache | SQLite table `file_cache_v2` with JSON columns |
| Traces | JSON Lines `.prism/traces/run_*.jsonl` |
| Envelope | deterministic XML (`<prism_context>`) or JSON from pydantic models |

Index cache schema (`prism.runtime.index_cache`, `_SCHEMA_VERSION = 3`):

```sql
CREATE TABLE IF NOT EXISTS files (
  path TEXT PRIMARY KEY,
  content_hash TEXT NOT NULL            -- SHA-256 of file bytes
);
CREATE TABLE IF NOT EXISTS snapshot (
  id INTEGER PRIMARY KEY CHECK (id = 1), -- single row
  schema_version INTEGER NOT NULL,
  language_tier TEXT NOT NULL,
  engine_version TEXT NOT NULL,          -- engine_and_grammar_version()
  graph_json TEXT NOT NULL,              -- nx.node_link_data(G_C)
  symbols_json TEXT NOT NULL,
  tag_matrix_json TEXT NOT NULL,
  index_errors_json TEXT NOT NULL,
  go_receiver_total INTEGER NOT NULL,
  go_receiver_resolved INTEGER NOT NULL
);
```

A legacy `snapshot` table without `engine_version` is detected with `PRAGMA table_info` and dropped (self-healing).

**Versioning rule.** A cache hit requires all of the following to be equal:
- `schema_version`;
- `language_tier`;
- `engine_version` (Prism version plus tree-sitter grammar versions).

Otherwise the cache rebuilds.

### R6.2 [Proposed] Compact binary `.prism` store

No such format exists today. If profiling ever shows that JSON load time or networkx memory dominates (the current measurement is a 0.14 s warm load on 1.5k symbols), the most likely design consistent with Prism's semantics is below. It is offered as a buildable specification, not a description of the current system.

**File layout** (little-endian, 8-byte aligned sections, read-only, `mmap`-able):

```
offset  size  field
0       8     magic "PRISMG\0\1"
8       4     format_version (u32) = 1
12      4     flags (u32): bit0 = has_runtime, bit1 = has_masks
16      32    engine_version SHA-256 (matches index_cache.engine_version)
48      8     n_nodes (u64)
56      8     n_edges (u64)
64      8×8   section table: [strings, nodes, out_offsets, out_edges,
              in_offsets, in_edges, edge_meta, masks]  (u64 offsets)
...           sections
```

1. **String interning.** One `strings` section holds UTF-8 qnames sorted lexicographically, as `u32 offsets[n+1]` plus a blob. Node id = rank in sorted order, so lookup by qname is a binary search, $O(\log n)$.
2. **Node record** (32 B): `u32 name_id, u32 file_id, u32 line_start, u32 line_end, u8 kind, u8 language, u16 tier_flags, u64 tag_bits, u32 reserved`.
3. **CSR adjacency.** `out_offsets: u64[n+1]` and `out_edges: u32[m]` (target ids), plus the mirrored `in_offsets`/`in_edges` for upstream walks. Edges of a node are sorted by target id.
4. **Edge bit layout** (`u32` per edge in `edge_meta`, parallel to `out_edges`):

| Bits | Field | Encoding |
|---|---|---|
| 0–2 | relation | 0 CALLS, 1 INSTANTIATES, 2 EXTENDS, 3 IMPLEMENTS, 4 OVERRIDES, 5 EMBEDS, 6 READS_STATE |
| 3–4 | kind | 0 confident, 1 TENTATIVE_CALL, 2 TENTATIVE_DYNAMIC_CALL |
| 5–6 | confidence | 0 STATIC, 1 CONFIRMED_RUNTIME, 2 TENTATIVE_RUNTIME |
| 7–8 | provenance | 0 static, 1 RUNTIME_DISCOVERED, 2 RUNTIME_FUZZY_MATCHED |
| 9 | high_trust_runtime | |
| 10 | unobserved_in_traces | |
| 11 | binds_return (any call site) | |
| 12 | nontrivial_args (any call site) | |
| 13 | is_dispatch_expansion (`dispatch_of` set) | |
| 14–17 | $I_{df}$ quantised ×10 | |
| 18–21 | $I_{guard}$ quantised ×10 | |
| 22–31 | reserved | |

   Full `CallSiteContext` lists stay in a side section, keyed by edge index.
5. **Masks.** `u64[n]`, which is the existing `FeatureBit` layout unchanged.
6. **Versioning.** `format_version` is bumped on any layout change, and the reader rejects unknown versions. The file is regenerated from source rather than migrated, the same policy as the SQLite cache.
7. **SIMD.** Not applicable to the current Python code. In a native reader, the popcount loop over masks is the natural vectorisation target.

---

## R7. Incremental sync and cache invalidation

### R7.1 Whole-repository index cache [Implemented]

```
on build_pipeline(repo):
    files  = discover_files(repo, tier)
    hashes = {p: sha256(bytes(p)) for p in files}
    snap   = SELECT … FROM snapshot
    if snap and set(files)==set(cached files) and every hash equal
           and schema/tier/engine versions equal:
        G_C, symbols, M = deserialize(snap)          # warm path
        ParsedFile objects rebuilt from the same bytes  # one read per file
    else:
        full Pass 1 + Pass 2 + tagging                 # cold path
        overwrite files + snapshot
```

**Invalidation granularity is the whole repository, on purpose.** Pass 2 is cross-file: imports, instance binding and Go's type registries. Changing one file can change what an unrelated file's call sites resolve to, and Prism does not track that dependency graph. A partial re-link would risk silently stale edges.

Measured on gin: 3.8 s cold, 0.14 s warm.

### R7.2 Per-file feature cache `file_cache_v2` [Implemented]

```sql
CREATE TABLE IF NOT EXISTS file_cache_v2 (
  relative_path TEXT PRIMARY KEY,
  content_hash TEXT NOT NULL,      -- versioned: hash ⊕ engine/grammar version
  mtime REAL NOT NULL,
  serialized_symbols TEXT NOT NULL,
  feature_bitmasks TEXT NOT NULL,  -- S_direct, F, O (file-local)
  local_data_flow TEXT NOT NULL,   -- trusted only on a whole-repo hit
  schema_version INTEGER NOT NULL  -- SCHEMA_VERSION = 3
);
```

| Data | Safe to reuse when |
|---|---|
| `feature_bitmasks` | the file's `content_hash` is unchanged |
| `local_data_flow` | the file is unchanged **and** the whole-repo index cache hit |
| $S_{transitive}$, Role bits | never cached; recomputed from the graph each run |

This table plays the role of the "shadow metadata" store: it sits beside the graph snapshot and records per-file facts with their own validity conditions.

### R7.3 Server-side cache [Implemented]

`prism.mcp.cache.GraphCache` holds one `RepoContext` per canonical path:
- `get_or_index` builds on a miss;
- `reindex` and `invalidate` are the **only** ways to force a rebuild (tool `reindex_repo`).

The server does not watch the file system. A client that edits files must call `reindex_repo`. The rebuild itself goes through §R7.1, so an unchanged repository costs a warm load.

Other caches:
- Traversal caches (`_LRUCache(maxsize=10)` for data-flow, guard and causal edges) are keyed by `prism.traversal._cache_keys`, which includes the graph identity and edge count.
- `flow_cache` and `contract_cache` store derived analyses under `.prism/`.

### R7.4 [Proposed] Dirty propagation, delta store, compaction

None of these exist. If file-level incrementality becomes necessary, this is the design that keeps Prism's "never serve an unverified state" rule.

1. **Dependency index.** At Pass 2, record for each file $f$:
   - $\text{Defs}(f)$, the symbols it defines;
   - $\text{Uses}(f)$, the external names its call sites and imports resolved through (including names that failed to resolve).
2. **Dirty set.** For changed files $\Delta$:

$$
\text{Dirty}_0=\Delta,\qquad
\text{Dirty}_{k+1}=\text{Dirty}_k\cup\{g: \text{Uses}(g)\cap\big(\text{Defs}_{old}(\text{Dirty}_k)\,\triangle\,\text{Defs}_{new}(\text{Dirty}_k)\big)\ne\varnothing\}
$$

   Iterate to a fixpoint. Barrel re-exports propagate through $\text{Uses}$. Repository-wide registries (Go method/class registries, unique-name and attribute indexes) force a full rebuild if their *key sets* change.
3. **Delta store.** Write re-linked edges for the dirty files to a `delta` table, with an `(edge, op ∈ {add, remove})` log and a monotonically increasing `generation`. Readers overlay delta on the snapshot.
4. **Compaction.** When `delta_rows > 0.2 · |E|`, or on idle, fold the delta into a new snapshot generation atomically (`BEGIN IMMEDIATE`; write; swap `snapshot.id`).
5. **Verification.** In tests, a full rebuild must produce identical $(V,E)$. Any mismatch disables incremental mode for that repository.

---

## R8. MCP server

### R8.1 Transport, security, auth [Implemented]

- `prism mcp [--repo R] [--transport stdio|…]` uses FastMCP. `--repo` sets `PRISM_MCP_DEFAULT_REPO` and also acts as a sandbox: paths that escape it are rejected.
- Input validation (`prism.mcp.security`):
  - symbol names match `^[\w.\-]+$`, at most 512 characters;
  - tags match `^#[a-z][a-z0-9_]*$`;
  - token budgets are ≤ `MAX_TOKEN_BUDGET` = 128,000;
  - `..` path segments are rejected.
- Auth (`prism.mcp.auth`): if `PRISM_MCP_API_KEYS` is set, a bearer key is required, from the Authorization header or the `api_key` argument. The rate limit is `RATE_LIMIT_PER_MINUTE` = 60 per key (60 s sliding window).

### R8.2 Tools

| Tool | Purpose |
|---|---|
| `get_symbol_context` | Classic Markdown context pack ($D_{hybrid}$ knapsack) |
| `get_architectural_invariants` | Tags, in/out edges with runtime confidence, unmet `REQUIRES_BEFORE` |
| `find_symbols_by_tag` | All symbols carrying a tag, with location and runtime count |
| `get_graph_status` | Symbol/edge counts, runtime-confirmed/discovered counts, per-tag counts |
| `reindex_repo` | Force a rebuild of the repository's cached graph |
| `prism.slice` | v1.1 `<prism_context>` envelope (callers + callees, causal knapsack) |
| `prism.explain` | Same envelope at reduced detail |
| `prism.blast_radius` | Every transitive caller of a seed (tests included by default) with hops, plus a budgeted envelope of their code. This is the measured R0 path: Design C manifest, every caller row, `retrieve_requested`. |
| `prism.change_context` **(edition 2)** | The change context for one anchor function (`prism.impact.context`; [section 6.4](#64-context-assembly-and-size-implemented)) |
| `prism.ask` **(edition 2)** | Natural-language search: ranked functions (`prism.query.nlq`; [section 6.3](#63-ranking-prism_ask-implemented)) |

The tool names sometimes expected (`get_blast_radius`, `trace_call_chain`, `verify_contract`) **do not exist**. Their equivalents:
- blast radius → `prism.blast_radius`;
- call chain → `prism.slice` with `task_type="chain"` (includes `<causal_path>`);
- contracts → `get_architectural_invariants`, plus the `contract` element on envelope nodes.

#### Schemas

```jsonc
// get_symbol_context → string (Markdown)
{ "target_symbol": "string (required)", "repo_path": "string|null", "token_budget": "int = 2000" }

// get_architectural_invariants → object
{ "target_symbol": "string (required)", "repo_path": "string|null" }
// returns
{ "symbol": "…", "active_tags": ["#db_write"],
  "incoming_edges": [{"caller":"…","callee":"…","confidence":"STATIC|CONFIRMED_RUNTIME",
                      "provenance":"STATIC_ANALYSIS|RUNTIME_DISCOVERED|…","runtime_invocation_count":0}],
  "outgoing_edges": [ … ],
  "unfulfilled_invariants": [{"tag":"#db_write","requires_before":"#auth_guard"}] }

// find_symbols_by_tag → object
{ "tag": "#route_handler (required)", "repo_path": "string|null" }
// returns {"tag","count","symbols":[{"symbol","file","line_range":[a,b],"language","runtime_invocation_count"}]}

// get_graph_status → {symbols, call edges, confirmed_runtime_edges, runtime_discovered_edges, tag_counts}
// reindex_repo     → status object for the rebuilt context

// prism.blast_radius → {seed, callers:[{symbol, hop, is_test, language, file, line}], callers_total,
//                        callers_truncated, callers_in_context, envelope, token_count, truncated}
{ "repo_path": "string (required)", "seed_symbol": "string (required)",
  "budget_tokens": "int 500..128000 = 13000", "include_tests": "bool = true",
  "format": "xml|json", "api_key": "string|null" }

// prism.slice / prism.explain → {"envelope": "string", "token_count": int, "truncated": bool}
{ "repo_path": "string (required)",
  "seed_symbol": "string|null",            // exactly one of seed_symbol / seeds
  "seeds": ["string"] ,                    // length must be 1
  "budget_tokens": "int 500..128000 = 4000",
  "language_tier": "auto|1|2|3",
  "format": "xml|json",
  "task_type": "chain|blast|redundancy|architecture|debug|null",
  "d_max": "float|null = 5.0",              // null → packer DEFAULT_MAX_HOPS 6.0
  "include_warnings": "bool = true",
  "detail_level": "full|manifest|summary",  // prism.explain only
  "api_key": "string|null" }
```

#### Error codes

| Code | Condition |
|---|---|
| `-32001` | invalid or out-of-sandbox `repo_path` |
| `-32002` | unknown seed. The response includes fuzzy suggestions (threshold 0.6, top 5). |
| `-32003` | the seed body alone exceeds `budget_tokens` |
| `-32602` | both or neither of `seed_symbol`/`seeds`, or `len(seeds) > 1` |
| `ToolError` | classic tools: unknown symbol or tag, validation failure |

### R8.3 The `<prism_context>` envelope (`prism.surface.models`) [Implemented]

| Element | Fields |
|---|---|
| `engine` | name, version, commit |
| `seed` | symbol, file, line |
| `budget` | tokens, tokenizer, exact |
| `language` | tier, primary, files |
| `manifest` | packed / considered / reachable counts; per-level compression counts (`L0_full`, `L1_pruned`, `L2_skeleton`, `L3_alias`); distance metric ($\lambda_{df}$, $\lambda_{guard}$, `dist_max`) |
| `coverage` | feature coverage and gaps (`no_candidate_in_budget`, `no_candidate_reachable`, `filtered_by_policy`, `covered_transitively`) |
| `nodes[]` | id, role (`seed/callee/caller/transitive/external`), distance, compression, cost, kind, language, file, line, end_line, signature (params, returns.kind), features (S/F/O/R), contract (call_line, unpacks, passes_args), body |
| `edges[]` | from, to, type, weight, data_flow, guard, back_edge |
| `causal_path` | ordered stages (`entry/transform/sink/return`), forward. Included only for applicable `task_type`. |
| `warnings[]` | `BUDGET_OVERFLOW`, `TOKENIZER_FALLBACK`, `ORPHANED_RUNTIME_EVENTS`, `GRAPH_INCOMPLETE`, `LANGUAGE_TIER_2`, `LANGUAGE_TIER_3`, `RE_EXPORT_UNRESOLVED`, `DYNAMIC_ATTRIBUTES_DETECTED`, `CACHE_STALE`, `SCHEMA_VERSION_MISMATCH` |

Serialisation is deterministic: the same input produces byte-identical XML.

---

## R9. Performance

### R9.1 Measured

| Metric | Value | Conditions |
|---|---|---|
| Cold index, gin (1,474 symbols) | ~3.8 s | `docs/design_formalism.md` §5.6 |
| Warm index (cache hit), gin | ~0.14 s | target < 500 ms |
| Fuzzy seed suggestion | < 50 ms on ~50k symbols (an earlier exact version took 0.75–1.4 s on Django) | §9 of the formalism |
| Turn-1 manifest budget | 13,000 tokens | harness Arm 5 |
| R0/R1 T5 run | 192 cells, 0 failures | Kaggle, Arm 5 |

### R9.2 Complexity

| Stage | Cost |
|---|---|
| Parse + Pass 1 | $O(\text{bytes})$ |
| Pass 2 | $O(\text{call sites}\cdot c)$, where $c$ is the candidate-list length (bounded in practice by the builtin guard) |
| $D_{hybrid}$ | one Dijkstra on the undirected copy, $O((V+E)\log V)$ per query |
| Causal Dijkstra | $O((V+E)\log V)$, bounded by `d_max` |
| 0/1 knapsack (greedy + ≤20 swap attempts / ≤5 swaps) | $O(k\log k)$ for $k$ candidates |
| Submodular greedy | $O(k^2)$ worst case, with popcounts on Python ints; bounded by the novelty-streak and frontier caps |
| Token counting | `cl100k_base` (offline asset → tiktoken → regex fallback × 1.08 ceiling) |

### R9.3 Performance properties [Implemented]

- **Strict budget.** Every admission checks the budget *before* appending (Invariant 2). If the seed alone does not fit, it is progressively degraded from L0 to L3. `fatal_seed_overflow` is set only when even L3 does not fit.
- **Determinism.** Sorted iteration in synthetic-edge creation, deterministic renderers and seeded bootstraps in the harness.

### R9.4 [Proposed] Targets for a native store

If §R6.2 is built:
- load at memory-map speed ($\ll$ 50 ms for 100k nodes);
- upstream BFS at about $10^7$ edges/s;
- about 40 bytes per node and 8 bytes per edge, plus side tables.

These are engineering targets, not measurements.

---

## R10. Empirical evaluation (harness)

**Status: historical** (edition 1, October 2026: T2 localization and T5 blast radius with `qwen2.5-coder:14b`). The agent experiments since are summarised in [section 11](#11-research-status-what-the-experiments-show).

### R10.0 Headline results (edition 1)

All results are from repository reports.

| Result | Value | Source |
|---|---|---|
| Call-edge recall vs runtime ground truth, Django | 0.590 → **0.707** after the universal call-resolution fixes | `reports/harness_m4/analysis/call_resolution_and_design_c.md` |
| Call-edge recall, FastAPI | 0.991 (unchanged) | same |
| T5 (blast-radius) gold reachable in the manifest with Design C | 0.30 → **0.89** | same |
| T5 task success rate (TSR), pipeline as shipped (R1) vs M4 baseline | e.g. tRPC 0.151 → 0.372, Django 0.190 → 0.407 | `reports/harness_r0r1/R0_vs_R1_T5.md` |
| T5 TSR, deterministic caller rule (R0) vs LLM Turn-1 selection (R1) | R0 ahead in all 4 corpora; significant only on tRPC (+0.294, $p_{holm}<0.001$) | same |
| Warm re-index, `gin-gonic/gin` (1,474 symbols) | 3.8 s cold → **0.14 s** warm | `docs/design_formalism.md` §5.6 |
| Fuzzy "did you mean" seed suggestion, ~50k symbols | < 50 ms (hard requirement) | `docs/design_formalism.md` §9 |

The most important recent finding: **for blast-radius queries, the deterministic caller slice is at least as good as an LLM choosing from it.** The value is in the graph and the manifest, not in the Turn-1 model call.

The harness (`harness/`, `benchmarks/`) compares retrieval "arms" on four pinned corpora (FastAPI, Django, Express, tRPC) with a fixed local model (`qwen2.5-coder:14b-instruct-q8_0`), seeds 42–44.

- Task types: T2 localization and T5 blast radius.
- The primary metric is **task success rate (TSR)**.
- Statistics: per-task 3-seed mean, 10,000-resample cluster bootstrap CI, Holm correction.
- Corpora are never pooled.
- Arms never see gold; gold is read only at analysis time.

### R10.1 T5 matrix (mean TSR [95% CI])

| Config | FastAPI (n=8) | Django (n=8) | Express (n=2) | tRPC (n=14) |
|---|---|---|---|---|
| B0M4 (stored M4) | 0.281 [0.179, 0.375] | 0.190 [0.088, 0.307] | 0.250 [0.000, 0.500] | 0.151 [0.080, 0.240] |
| R1 (LLM Turn 1) | 0.375 [0.240, 0.514] | 0.407 [0.172, 0.656] | 0.333 [0.000, 0.667] | 0.372 [0.224, 0.535] |
| R0 (rule: every caller row) | 0.518 [0.392, 0.633] | 0.558 [0.280, 0.809] | 0.500 [0.000, 1.000] | 0.666 [0.524, 0.802] |

| Config | Gold coverage | Selection precision | Selection recall |
|---|---|---|---|
| B0M4 | 0.197 | 0.312 | 0.196 |
| R1 | 0.461 | 0.507 | 0.460 |
| R0 | 0.878 | 0.681 | 0.874 |

R0 − R1 after Holm:
- FastAPI +0.143 (ns);
- Django +0.151 (ns);
- Express +0.167 (ns, anecdotal);
- **tRPC +0.294 (p < 0.001)**.

On independent change-based gold (4 Django seeds), answer recall is B0M4 0.042, R1 0.335, R0 0.355.

Caveat: T5 gold is PRISM-derived, which favours R0.

### R10.2 Interpretation

The large gain is from pipeline improvements (call resolution, Design C, manifest fixes), not from LLM selection.

**Adopted:** for T5 (impact) queries, Arm 5 now hands the deterministic caller slice straight to Turn 2 by default, with no Turn-1 model call. `HARNESS_PRISM_T5_RULE_SELECTOR=0` restores the LLM selection (R1).

---

## R11. Competitive analysis

**Status: as of 2026-10-08**, not updated in edition 2.

**Caveat:** competitor facts come from public listings and READMEs found by web search on 2026-10-08. They were not reproduced in this project, and several sources disagree. Treat them as indicative.

| Dimension | **Prism** | **GitNexus** | **DeusData codebase-memory-mcp** |
|---|---|---|---|
| Implementation | Python, networkx + SQLite | Node/TypeScript CLI (`npx gitnexus analyze`), plus a web UI | Single static C binary, SQLite graph |
| Parsing | tree-sitter + Python `ast`; 7 languages | tree-sitter; about 8 languages (sources differ) | tree-sitter, "158 languages", optional LSP type resolution |
| Call resolution depth | Instance binding, return inference, CHA dispatch, explicit tentative/sentinel marking | Precomputed call chains / "processes" (depth not documented in the sources) | Structural + LSP hybrid for major languages |
| Blast radius | Upstream walk with contract-weighted callers ($\mu_1,\mu_2$), Design C manifest, measured T5 TSR | `impact` tool; `detect_changes` maps diffs to affected processes | Call-graph queries (impact tooling not verified) |
| Budgeted context | **Yes**: exact token budget, L0–L3 compression, strict budget invariant | Returns "complete context" in one call; no budget-aware compression documented | Compact query outputs; claimed 99.2% token reduction vs file-by-file grep |
| Search | Exact qname + fuzzy suggestion; tag queries | Hybrid BM25 + vector + RRF | Structural queries |
| Runtime feedback | **Yes**: traces/OTel reconcile edges (confirm / discover / unobserved / fuzzy) | Not documented | Not documented |
| Semantics | Tags + metamodel invariants + four-axis masks | Not documented at this level | Not documented |
| Scale claims | 0.14 s warm re-index on 1.5k symbols | — | Linux kernel (~28M LOC) in ~3 min (vendor figure) |
| Licence | Repository licence | PolyForm Noncommercial 1.0.0 | Open source (licence not verified) |
| MCP tools | 7 (edition 1; 10 now, [R8.2](#r82-tools)) | about 7 code-intelligence tools | 14 |

**Positioning.** Prism's distinctive features are:
- **budgeted, multi-resolution context**;
- **runtime-reconciled edge weights**;
- explicit uncertainty marking (`TENTATIVE_*`, sentinels);
- a measured evaluation harness.

Its weaknesses relative to both competitors are:
- language breadth;
- raw indexing speed (Python and networkx);
- no semantic/vector search.

The [Proposed] binary store (§R6.2) and incremental sync (§R7.4) are the main levers on speed.

Sources: [GitNexus README](https://cdn.jsdelivr.net/gh/abhigyanpatwari/GitNexus@main/README.md), [GitNexus MCP docs](https://www.mintlify.com/abhigyanpatwari/GitNexus/mcp/overview), [Pebblous review](https://blog.pebblous.ai/blog/gitnexus-code-knowledge-graph-2026/en/), [codebase-memory-mcp landscape entry](https://landscape.jimmysong.io/projects/codebase-memory-mcp/), [letsdatascience coverage](https://letsdatascience.com/news/codebase-memory-mcp-speeds-ai-coding-agent-queries-a6a04a1b), [dev.co listing](https://dev.co/ai/mcp/codebase-memory-mcp).

---

## R12. Recent enhancements (this development cycle)

**Status: historical:** the October 2026 cycle.

| Area | Change | Effect |
|---|---|---|
| Call resolution | CHA virtual dispatch with `dispatch_of`; single-family root; builtin guard (≥2 candidates → sentinel); `*args/**kwargs` as builtin; receiver-name typing; return-type inference marked tentative; attribute index | Django edge recall 0.590 → 0.707 |
| Edge pricing | `tentative_factor` applied consistently in causal weights, Dijkstra and upstream; synthetic edges gated on a confident common caller; force-admit only confident upstream | Fixed T2 selection regressions |
| Design C | Bidirectional manifest: upstream BFS to depth 6 excluding VERIFICATION, interleaved with downstream | T5 gold reach 0.30 → 0.89 |
| Manifest | Hop-count admission of the real call chain; full declarations (128-token cap, truncation marker, literal collapsing, `\|` → `¦`); `lines=N` | Fixed an Express T2 regression |
| Experiments | `harness/experiments/production_routing`: flags `HARNESS_PRISM_T5_RULE_SELECTOR` (R0, **on by default** for T5 since the ablation) and `HARNESS_PRISM_PRODUCTION_ROUTING` (R2, off), mutually exclusive | R0/R1 ablation (§R10). R0 is the T5 default; R2 routing is parked. |
| Tests | +33 tests (call resolution 17, manifest 6, routing 10) | |

---

---

## Appendix A. Glossary

| Term | Definition |
|---|---|
| **Answer key** | The developer's change for a task; used only by dry runs and scoring, never shown to an agent |
| **Arm** | One experimental condition: a tool set (and, for PRISM_GW*, the gateway) given to the same agent loop |
| **Attempt / resume** | A start of a run; a resume scores a finished loop from its final-state record, never the start state |
| **Causal distance** | Dijkstra over $c=1/W$ with data-flow/guard boosts (v1.1 path) |
| **Change context** | `prism_change_context`'s package: callers, dependencies, style, callers' code, impact |
| **Compaction** | The harness's deterministic shortening of superseded and stale reads in the history |
| **$D_{hybrid}$** | Bounded hop + tag-dissimilarity distance (classic path) |
| **Design C** | Bidirectional (callers + callees) manifest for blast-radius tasks |
| **Digest** | A line-cited summary of what one function's own code does (`prism.summaries.digest`) |
| **Done gate** | The harness's check at `done`: a file changed, the target's status, the visible tests (every arm) |
| **Dry run** | The real runner with a scripted model (answer key, empty, half done): admission checks |
| **Edit-fix rule** | A one-line edit matching a line apart from its leading whitespace keeps the file's indentation (`--edit-fix`) |
| **Environment record** | A run's Python, uv, platform, install steps and package freeze |
| **Final-state record** | A run's start and final patches with both tree hashes (`--record-final`) |
| **$G_C$** | Concrete multi-relational code graph |
| **Gated file** | A file whose edit left it with more parse errors than its last indexed version; answers that touch it say so |
| **Harness** | The research system that runs agents on tasks and scores them (`harness/experiments/r3`, `r4`); owns everything but PRISM's repository intelligence |
| **Hybrid Option C** | A graph-lifecycle design (baseline graph, working revisions, a validated final graph), [section 5.4](#54-hybrid-option-c-what-is-built-and-what-is-not); mostly [Proposed]. Not "Design C" |
| **Intervention** | One gateway action (a note or a block), with its logged outcome |
| **L0–L3** | Full / pruned / skeleton / interface-stub compression |
| **Ledger** | The harness's per-turn progress summary shown to the agent (every arm) |
| **Look-alike** | A use of the same name that resolves to another object |
| **Manifest** | Turn-1 candidate list, one row per symbol |
| **Module node** | A synthetic reference-graph node for uses outside any definition |
| **Orphan** | A trace event that matches no static symbol; always classified |
| **Pending place** | A place the gateway still sees as unchanged in its family's terms |
| **Place** | A line the task's change must touch (a use of the target, its definition, a call, an import) |
| **qname** | Fully qualified symbol name; the node key |
| **R0 / R1 / R2 / B0M4** | Rule selector / shipped LLM selector / parked routing experiment / stored M4 baseline |
| **Reference graph** | `builder.reference_graph`: uses other than calls and inheritance, labelled by kind |
| **Revision** | One build of the working index; identified internally by `snapshot_signature` |
| **RuntimeTrust** | Fraction of trace events matched to static symbols |
| **Seed** | The symbol a query is about; always packed at distance 0 |
| **Sentinel** | Placeholder node for an ambiguous or dynamic call the resolver refused to guess |
| **Shadow tree** | The worktree the working index builds from: the agent's files, with gated files at their last parsable bytes |
| **Start snapshot** | `HistoricalGraph`: the immutable start-state index, for deletions (PRISM arms) |
| **Task family** | rename, signature (keyword-only), move, delete; each tracked differently by the gateway |
| **Tentative edge** | Best-effort static or runtime-fuzzy link, discounted ×0.60 / ×0.65 |
| **TSR** | Task success rate (harness metric) |
| **Working index** | `WorkingIndex`: the index an agent's PRISM tools read, rebuilt in full from the current tree when bytes change |
| **Worklist** | The gateway's list of pending places after each edit |

---

## Appendix B. Constants

**Checked (edition 2):** each constant compared with the code: 38 of 38 match (the two computed ones, `MAX_DOMINANT_HOP_DISTANCE` and `MAX_DOMINANT_SEED_DISTANCE`, evaluate to 9 and 1).

| Constant | Value | Module |
|---|---|---|
| `DEFAULT_LAMBDA` | 0.7 | `slicer.distance` |
| `DEFAULT_MAX_HOPS` (D_hybrid) | 10.0 | `slicer.distance` |
| `DEFAULT_TAG_BONUS_SAFETY_MARGIN` | 0.5 | `slicer.distance` |
| `DEFAULT_RUNTIME_CONFIDENCE_WEIGHT` | 0.5 | `slicer.distance` |
| `DEFAULT_HIGH_TRUST_EXTRA_DISCOUNT` | 0.5 | `slicer.distance` |
| `RELATION_TENTATIVE_CALL_WEIGHT` | 0.60 | `slicer.distance` |
| `RELATION_TENTATIVE_DYNAMIC_CALL_WEIGHT` | 0.65 | `slicer.distance` |
| `GAMMA_UNOBSERVED` | 0.50 | `slicer.distance` |
| `RESOLUTION_WEIGHT` | {L0: 1.0, L1: 0.7, L2: 0.4, L3: 0.15} | `slicer.knapsack` |
| Budget safety factor | 0.92 | `slicer.knapsack` |
| `MAX_SWAP_ATTEMPTS` / `MAX_SWAPS` | 20 / 5 | `slicer.knapsack` |
| `APPROX_L3_WEIGHT_TOKENS` | 15 | `slicer.knapsack` |
| `STRING_LITERAL_DENSITY_THRESHOLD` | 32 | `slicer.tokenizer` |
| Regex tokenizer ceiling | ×1.08 | `slicer.tokenizer` |
| `MAX_DOMINANT_HOP_DISTANCE` | 9 | `slicer.semantic_topology_score` |
| `LAMBDA_DATA_FLOW` / `LAMBDA_GUARD` | 0.25 / 0.15 | `traversal.causal_weights` |
| Gate confidences (predicate / exception / early-return) | 1.0 / 0.9 / 0.9 | `traversal.causal_weights` |
| `DEFAULT_MAX_HOPS` (packer) | 6.0 | `packer.submodular_knapsack` |
| `DEFAULT_BETA` / `DEFAULT_DELTA_MAX` | 0.10 / 10 | `packer.submodular_knapsack` |
| `DOMINANCE_SAFETY_BOUND` | 1.25 | `packer.submodular_knapsack` |
| `MAX_DOMINANT_SEED_DISTANCE` | 1 | `packer.submodular_knapsack` |
| `DEFAULT_UPSTREAM_MAX_HOPS` | 1.5 | `packer.submodular_knapsack` |
| `UPSTREAM_FRONTIER_CAP` | 3 | `packer.submodular_knapsack` |
| `PHASE_E_IMMUNE_DIST` / `SCOPE_GATE_MIN_DIST` | 1.0 / 2.0 | `packer.submodular_knapsack` |
| `MAX_ZERO_NOVELTY_K` | 10 | `packer.submodular_knapsack` |
| External budget fraction / floor / ceiling | 0.125 / 256 / 1024 | `packer.submodular_knapsack` |
| Node tag / envelope overhead | 280 / 450 tokens | `packer.submodular_knapsack` |
| Fuzzy seed threshold / top-k | 0.6 / 5 | `packer.submodular_knapsack` |
| `MU_RETURN_UNPACK` / `MU_NONTRIVIAL_ARGS` | 0.30 / 0.20 | `packer.blast_radius` |
| `CANDIDATE_INDEX_MAX_HOPS` | 3.0 | `packer.candidate_index` |
| `UPSTREAM_WALK_MAX_HOPS` | 6 | `packer.candidate_index` |
| `_MAX_CALLS_PER_SYMBOL` | 12 | `packer.candidate_index` |
| `MANIFEST_SIGNATURE_MAX_TOKENS` | 128 | `packer.candidate_index` |
| `RUNTIME_TRUST_LOW/HIGH_THRESHOLD` | 0.5 / 0.9 | `runtime.reconciler` |
| `NON_OBSERVATION_EXECUTION_THRESHOLD` | 10 | `runtime.reconciler` |
| `FUZZY_ANCHOR_LINE_WINDOW` | 25 | `runtime.reconciler` |
| `EXPORT_RESOLUTION_MAX_DEPTH` | 5 | `graph.symbol_table` |
| Index cache `_SCHEMA_VERSION` | 3 | `runtime.index_cache` |
| `file_cache_v2` `SCHEMA_VERSION` | 3 | `cache.sqlite_cache` |
| `MAX_TOKEN_BUDGET` | 128,000 | `mcp.security` |
| `RATE_LIMIT_PER_MINUTE` | 60 | `mcp.auth` |
| MCP `DEFAULT_TOKEN_BUDGET` / `DEFAULT_D_MAX` | 2000 / 5.0 | `mcp.server` |
| Compression thresholds | $D\le0.25$ L1; $\le0.55$ L2; else L3 | `slicer.knapsack` |
| Polysemy weights / threshold | 0.50 / 0.35 / 0.15; 0.85 | `slicer.distance` |

## Appendix C. File formats

| Path | Format | Contents |
|---|---|---|
| `.prism/cache/index.db` | SQLite | `files`, `snapshot` (§R6.1) |
| `.prism/cache/*.db` (feature cache) | SQLite | `file_cache_v2` (§R7.2) |
| `.prism/traces/run_*.jsonl` | JSON Lines | one `TraceRecord` per line: `caller`, `callee`, `callee_file`, `callee_line`, counts |
| reconciled runtime state | JSON | `confirmed_edges`, `discovered_edges`, `unobserved_edges`, `fuzzy_matched_edges` |
| `<prism_context>` | XML | §R8.3 |
| Manifest | text | §R4.3 row grammar |
| `.prism` binary store | **[Proposed]** | §R6.2 |

**Research-run artefacts (edition 2)**, per run `<run>` = `<task>__<arm>__<seed>` in the results folder:

| Path | Format | Contents |
|---|---|---|
| `<run>.jsonl` | JSON Lines | the transcript, one turn per line ([section 10.1](#101-what-the-harness-measures-per-run)) |
| `<run>.json` | JSON | the loop's summary |
| `<run>.score.json` | JSON | the summary, the review, the score, the outcome, the gateway's record |
| `<run>.error.json` | JSON | a run that died: the stage and the error |
| `final_state/<run>.start.patch`, `.final.patch` | git binary diff | parent → start; start → end |
| `final_state/<run>.final.json` | JSON | tree hashes, patch hashes, files changed, post-loop fields |
| `final_state/<run>.env.json` | JSON | the environment |
| `attempts/<run>.<n>/` | folder | an earlier attempt's files and `attempt.json` |
| `pilot_runs.jsonl` | JSON Lines | one line per run started: exit code, seconds |
| `environment.jsonl`, `preflight.json`, `health.log` | | the session's checks |

**Assumption:** the feature-cache database lives under `.prism/cache/` beside `index.db`, following the index cache's own convention. The exact filename is defined in `prism.cache.sqlite_cache`.

## Appendix D. Pseudocode

### D.1 Build

```python
def build_pipeline(repo, tier):
    files = discover_files(repo, tier)
    hashed = {f: sha256(read(f)) for f in files}
    if (snap := index_cache.load(repo, hashed, tier, engine_version())):
        return snap.rehydrate(parsed=parse_from_same_bytes(hashed))
    b = ConcreteGraphBuilder()
    for f in files: b.pass1_collect_definitions(parse(f))
    for f in files: b.pass2_resolve_calls(f)
    M = TaggingEngine().tag_graph(b)
    index_cache.store(repo, hashed, b, M)
    return b, M
```

### D.2 Call resolution (per call site)

```python
def resolve(call, scope):
    for rule in (lexical, import_export, instance_binding, return_inference,
                 receiver_name, go_receiver, family_root):
        targets = rule(call, scope)
        if len(targets) == 1:
            return edge(targets[0], tentative=rule.is_best_effort or binding.inferred)
        if len(targets) >= 2 and is_builtin_name(call.name):
            return sentinel(UnresolvedPolymorphicNode, call)
    return sentinel_or_external(call)

def expand_virtual_dispatch(base_edge):
    for override in cha_overrides(base_edge.target):
        add_edge(base_edge.source, override, kind="TENTATIVE_CALL", dispatch_of=base_edge.target)
```

### D.3 Design C manifest

```python
def build_candidate_manifest(engine, seed, budget, direction="both"):
    down = {v for v, d in causal_dist(seed).items() if d <= 3.0}
    down |= real_call_chain_reachable(seed)                 # hop-count admission
    up = bfs_reverse(seed, relations=("CALLS", "INSTANTIATES"), depth=6,
                     exclude=lambda v: role(v) == VERIFICATION)
    rows = interleave(sorted(up, key=hop), sorted(down, key=lambda q: dist_w.get(q, inf)))
    out = [row(seed, "seed")]
    for q in rows:
        r = row(q)                                          # qname|role|kind|sig|calls=[..]|…|lines=N
        if tokens(out + [r]) > budget: break
        out.append(r)
    return "\n".join(out), {parse_qname(r) for r in out}
```

### D.4 Submodular knapsack with upstream frontier

```python
def select(seed, budget, beta=0.10, dmax=10):
    assert beta * dmax < 1.25
    dist = dijkstra(causal_graph, seed, horizon=d_max)
    chosen, covered, frontier = [seed], mask(seed), set(succ(seed)) | upstream(seed)
    zero_streak = 0
    while frontier and zero_streak < 10:
        v = max(frontier, key=lambda v: value(v, dist, covered) / cost(v))
        frontier.discard(v)
        if not scope_gate(v, dist): continue
        if fits(chosen, v, budget):                         # check before append
            chosen.append(v)
            zero_streak = zero_streak + 1 if novelty(v, covered) == 0 else 0
            covered |= mask(v)
            frontier |= set(succ(v)) | upstream(v, cap=3, max_hops=1.5)
        elif dist[v] <= 1: stub_pack(v)
    return chosen

def upstream_weight(f, v):
    return w_base(f, v) * tentative_factor(f, v) * (1 + 0.30 * binds_return(f, v) + 0.20 * nontrivial_args(f, v))
```

### D.5 Reconciliation

```python
def reconcile(events, G):
    matched = 0; exec_count = Counter(e.caller for e in events)
    confirmed, discovered, fuzzy, orphans = set(), set(), set(), []
    for e in events:
        u, v = resolve_static(e.caller), resolve_static(e.callee)
        if u and v:
            matched += 1
            (confirmed if G.has_edge(u, v) else discovered).add((u, v))
        elif u and (t := fuzzy_anchor(e.callee_file, e.callee_line, window=25)):
            matched += 1; fuzzy.add((u, t))
        else:
            orphans.append(classify_orphan(e))              # never None
    trust = matched / len(events) if events else 1.0
    unobserved = {(u, v) for (u, v) in static_calls(G)
                  if exec_count[u] >= 10 and (u, v) not in confirmed}
    apply(G, confirmed, discovered, fuzzy, unobserved, high_trust=trust >= 0.9)
    return trust, orphans
```

### D.6 Effective hop length (D_hybrid)

```python
def hop_cost(u, v, d, g):
    w = RELATION_STRUCTURAL_WEIGHT.get(d.get("relation", "CALLS"), 1.0)
    w *= {"TENTATIVE_CALL": 0.60, "TENTATIVE_DYNAMIC_CALL": 0.65}.get(d.get("kind"), 1.0)
    if d.get("unobserved_in_traces"):
        w *= GAMMA_UNOBSERVED                                   # 0.50 → longer
    w /= sqrt(hub(g.in_degree(u)) * hub(g.in_degree(v)))        # hub(n) = 1 + log1p(max(n-1, 0))
    cost = 1.0 / w
    if d.get("confidence") == "CONFIRMED_RUNTIME":
        cost *= 0.5 * (0.5 if d.get("high_trust_runtime") else 1.0)   # shorter
    return cost
```

---

*End of specification.*
