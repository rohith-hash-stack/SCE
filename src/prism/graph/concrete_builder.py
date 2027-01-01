"""Bottom layer: the Concrete Graph (G_C).

Implements the two-pass cross-file linker described in HLD section 4.1:

  Pass 1 - Global Definition Collection: walk every supported source file
  with tree-sitter, register every class/function/method into the
  `GlobalSymbolTable`.

  Pass 2 - Scoped Resolution & Edge Assembly: for every function/method,
  build a `LocalImportMap` (aliases -> qualified symbols) and an
  `InstanceTypeMap` (local vars / `self.<attr>` -> qualified class), then
  resolve every call expression against Rules A-D and add a `CALLS` edge to
  `G_C`.

Full precision (Rules A-D, instance binding, relative-import resolution) is
implemented for Python, since that is the language every HLD example uses.
Other supported languages (JavaScript/TypeScript/Go) get Stage 1 definition
collection plus best-effort Stage 2 linking (Rules B/C/D only - no
constructor-based instance binding), which is called out explicitly here
rather than silently pretending to be exact.
"""
from __future__ import annotations

import json
import logging
import os
import re
import threading
from dataclasses import dataclass

import networkx as nx
from tree_sitter import Node

from prism.parser.lang_config import (
    ASSIGNMENT_NODE_TYPE,
    ATTRIBUTE_NODE_TYPE,
    ATTR_OBJECT_FIELD,
    ATTR_PROPERTY_FIELD,
    CALL_NODE_TYPE,
    CLASS_NODE_TYPES,
    DECORATED_WRAPPER_TYPES,
    ENCLOSING_FUNCTION_EXPRESSION_TYPES,
    FUNCTION_NODE_TYPES,
    OBJECT_LITERAL_NODE_TYPES,
    RETURN_STATEMENT_NODE_TYPE,
    SELF_TOKEN_TEXT,
    call_callee_segments,
    collect_decorator_texts,
    find_all,
    flatten_reference_chain,
    is_super_call_node,
    iter_scoped_nodes,
    super_call_method_name,
)
from prism.parser.cache import parse_file_cached
from prism.parser.lean import TREES, DefNodeMap, lean_enabled
from prism.parser.queries import run_query
from prism.parser.tree_sitter_loader import LanguageID, ParsedFile, get_parser, node_text
from prism.graph.call_site import (
    DynamicEdgeSentinel,
    compute_call_site_context,
    detect_call_site_hazard,
    dynamic_edge_sentinel_id,
)
from prism.graph.js_test_blocks import find_fixture_types, find_test_blocks
from prism.graph.robot_framework import ROBOT_EXTENSIONS
from prism.graph.weights import MAX_INHERITANCE_DEPTH
from prism.graph.symbol_table import (
    ExportRegistry,
    GlobalSymbolTable,
    InstanceTypeMap,
    LocalImportMap,
    SymbolInfo,
    SymbolRole,
    arity_match,
    locality_distance,
    namespace_match,
    path_to_module,
    resolve_export,
    score_candidate,
    unresolved_polymorphic_node_id,
    POLYSEMY_THRESHOLD,
)


# Edge relations that represent actual runtime control/data flow reaching
# a symbol - the notion of "reachable from the seed" the distance engine
# and knapsack packer (`prism.slicer`) have always operated on, back when
# `CALLS` (plus, now, `INSTANTIATES` - a bare `Foo()`/`new Foo()`
# constructor invocation was always folded into a plain `CALLS` edge
# before the behavioral-contract work split it into its own relation) was
# the only relation `G_C` had.
#
# `EXTENDS`/`IMPLEMENTS`/`OVERRIDES` (Issue #9) are included as of this
# change - excluding them entirely caused a real "phantom method" failure
# mode of its own: `self.validate()` calling a method only ever defined on
# a base class had no reachable definition at all, since the traversal a
# seed's own blast radius is computed over never crossed an inheritance
# edge to find it. The original exclusion (still true, and still the
# reason `READS_STATE` stays excluded) was a real, measured regression -
# a base class's *entire* call graph flooding in at full priority
# alongside the seed's own direct callees, which blew two real
# regression-test budget assertions. `DistanceEngine._weighted_undirected`
# is what actually protects against a repeat of that this time: an
# EXTENDS/IMPLEMENTS/OVERRIDES hop costs strictly more than a normal
# CALLS/INSTANTIATES hop (see that method's own relation-weight table),
# so an inherited method is reachable and correctly resolvable, but never
# outranks a same-or-fewer-hop behavioral neighbor for a scarce token
# budget. `READS_STATE` stays excluded - a bare attribute read pulls in
# unrelated attribute nodes with no comparable "this is now unreachable
# without it" failure mode to justify the same trade. `EMBEDS` (Item 5)
# is Go's own equivalent addition - anonymous struct embedding, the real
# mechanism Go composition/"inheritance" uses in place of EXTENDS syntax
# it doesn't have - weighted identically to EXTENDS for the same reason.
#: Call positions kept per call edge (`_note_call_site`)
MAX_CALL_SITES = 64


def _call_site_position(call_node) -> list[int]:
    """`[line, column]` of a call's callee name: the attribute of `x.name(...)`, else the callee expression's start."""
    fn = call_node.child_by_field_name("function")
    name = fn.child_by_field_name("attribute") if fn is not None and fn.type == "attribute" else None
    if name is None and fn is not None and fn.type == "member_expression":          # JS/TS `x.name(...)`
        name = fn.child_by_field_name("property")
    node = name or fn or call_node
    return [node.start_point[0] + 1, node.start_point[1]]


TRAVERSABLE_RELATIONS = frozenset({"CALLS", "INSTANTIATES", "EXTENDS", "IMPLEMENTS", "OVERRIDES", "EMBEDS"})

# Issue A5 (post-implementation audit): inheritance-graph resolution -
# EXTENDS/IMPLEMENTS edges above, `_mro_ancestors`/`_link_overrides`
# below - is not one uniform capability across languages. Stated
# precisely, per language, so "MRO" is never read as a blanket claim:
#
#   - Python: `_mro_ancestors` walks EXTENDS edges depth-first in
#     declared base order - an approximation of real C3 linearization,
#     exact for single inheritance and ordinary (non-diamond) multiple
#     inheritance, not guaranteed exact for a genuine diamond (see that
#     method's own docstring).
#   - JavaScript/TypeScript/TSX: `_link_ts_heritage` builds the same
#     EXTENDS/IMPLEMENTS edges from `class_heritage` nodes, so the same
#     `_mro_ancestors` walk applies - this is JS/TS *prototype-chain*
#     resolution (a class's `extends` clause), not literal C3 MRO, but
#     structurally single-chain in JS (no multiple inheritance to
#     linearize) so the distinction rarely matters in practice.
#   - Go: no EXTENDS/IMPLEMENTS edges are ever built (`_link_class_relations`
#     returns immediately for Go - Go has no class/inheritance syntax at
#     all). Item 5 adds Go's real equivalent instead: anonymous struct
#     embedding, modeled as its own `EMBEDS` relation (`_link_go_embeds`),
#     with Item 7's BFS-with-depth-tracking method promotion
#     (`_go_promoted_method`) enforcing Go's actual compile-time shadowing
#     rules (nearest-embedding-depth wins; a same-depth collision across
#     two embedded types is `AMBIGUOUS_EMBEDDED_COLLISION`, never
#     guessed) - deliberately not called "Go MRO" anywhere in this
#     codebase's documentation, since Go's real rules are shadowing-by-
#     depth, not C3 linearization.
#   - Java/C#: also excluded by the same early return, despite being
#     single-inheritance languages where a real (simpler-than-Python's)
#     MRO would be well-defined - genuinely unimplemented, not merely
#     untested; see `README.md`'s Language Capability Matrix.


#: Item 4 (second post-implementation audit): logger for per-file
#: indexing failures caught by `pass1_collect_definitions`/
#: `pass2_resolve_calls`'s error boundaries - a caller that configures
#: Python's `logging` module sees these; `ConcreteGraphBuilder.
#: index_errors` (populated regardless of whether logging is configured)
#: is what `prism index`'s own CLI output actually reads.
_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class _TsPathAliasConfig:
    """One parsed `tsconfig.json`/`jsconfig.json`'s `compilerOptions.
    paths` mapping - Category 8 (architectural audit): `@/*`-style
    aliased imports previously resolved to a phantom, never-matching
    module name (the same bare-npm-package fallback a genuine external
    dependency gets), since `_resolve_js_specifier` never looked at a
    project's own path-mapping config at all.

    `base_url` is already resolved to a real, absolute directory
    (`compilerOptions.baseUrl`, default `"."`, joined against the
    tsconfig's own directory - never the repo root directly, since a
    monorepo package's `tsconfig.json` sets `baseUrl` relative to
    *itself*) - every target in `paths` is resolved against this,
    matching `tsc`'s own rule.

    `paths` keeps each pattern's raw target list (e.g. `{"@/*":
    ["src/*"]}`) unresolved - substituting `*` and joining against
    `base_url` happens per matched specifier, not once here, since the
    matched wildcard text differs per import.
    """

    base_url: str
    paths: dict[str, list[str]]


_NO_COUNT = object()


class ConcreteGraphBuilder:
    """Builds `G_C` from a set of source files via the two-pass linker."""

    def __init__(self, repo_root: str, symbol_table: GlobalSymbolTable | None = None) -> None:
        self.repo_root = repo_root
        #: Extra source roots whose files are named relative to themselves,
        #: not to `repo_root` - dependency header packages materialized
        #: outside the repository (`prism.deps.host`).
        self.module_roots: list[str] = []
        #: Item 4: `[{"file": path, "category": "RecursionError" | ...,
        #: "message": str, "stage": "pass1" | "pass2"}, ...]` - one entry
        #: per file an error boundary caught and skipped, in the order
        #: encountered. A file appearing here was NOT indexed (Pass 1) or
        #: was partially indexed but not call-resolved (Pass 2) - its
        #: definitions/calls are simply absent from the graph, not
        #: present-but-wrong.
        self.index_errors: list[dict[str, str]] = []
        self.symbol_table = symbol_table if symbol_table is not None else GlobalSymbolTable()
        self.graph = nx.DiGraph()
        #: Phase 2, Phase B (`prism.graph.references`): uses beyond calls and inheritance (imports, `__all__`,
        #: annotations, decorators, values, attribute reads, module-level code), in a graph of their own so the main
        #: graph and everything that walks it as a call graph are unchanged.
        from prism.graph.references import new_reference_graph
        self.reference_graph = new_reference_graph()
        self._parsed_files: dict[str, ParsedFile] = {}
        #: Lean trees (`prism.parser.lean`, on unless `PRISM_LEAN_TREES=0`): parsed files hold their trees in the
        #: bounded store `TREES` and definition nodes are kept as spans, so a tree can be dropped once its file is
        #: done and parsed again when read.
        self._lean = lean_enabled()
        self._def_nodes: dict[str, Node] = DefNodeMap() if self._lean else {}
        #: `(file, start_byte, end_byte)` of a registered definition node ->
        #: its key: the enclosing function of a nested definition (Fix C).
        self._def_key_by_span: dict[tuple[str, int, int], str] = {}
        self._methods_by_class: dict[str, list[str]] = {}
        #: JS/TS test-runner blocks (`prism.graph.js_test_blocks`): each
        #: test/hook/fixture symbol's destructured fixture parameters
        #: (`"name"` or `"name=alias"`), and the repo-wide fixture-name ->
        #: class map `<x>.extend<T>({...})` declares (built in Pass 2a).
        self._js_test_fixture_params: dict[str, tuple[str, ...]] = {}
        self._js_fixture_types: dict[str, set[str]] = {}
        #: Import-Alias Resolution (Phase C prerequisite, `docs/
        #: roadmap_public_release.md` Section 4): every file's own
        #: `LocalImportMap`, computed once in `pass2_resolve_calls`'s own
        #: sub-pass 2a and previously discarded there (a local variable
        #: only sub-pass 2b itself could see) - persisted here instead so
        #: a caller outside this class's own two-pass linker (`prism.
        #: engine.PrismEngine.build_external_candidate_manifest`) can
        #: resolve a bare or aliased call's real import origin without
        #: re-parsing the file. Populated for every file `pass2_resolve_
        #: calls` successfully processes; absent for a file that failed
        #: its own Pass 2a error boundary (`import_map()` returns `None`
        #: for it, same "not present" contract every other per-file
        #: cache here already has).
        self._import_maps: dict[str, LocalImportMap] = {}
        self._calls_graph_cache: nx.DiGraph | None = None
        #: Barrel-file / re-export tracking (Issues #6/#7) - see
        #: `prism.graph.symbol_table.ExportRegistry`.
        self.export_registry = ExportRegistry()
        #: Item 3 Stage 2 (second post-implementation audit): lazily
        #: built, memoized by `_go_method_registry`.
        self._go_method_registry_cache: dict[str, list[str]] | None = None
        #: Item 5 follow-through: lazily built, memoized by
        #: `_go_class_registry`.
        self._go_class_registry_cache: dict[str, list[str]] | None = None
        #: Item 14 (second post-implementation audit): guards the three
        #: lazy-memoization caches above (`_calls_graph_cache`,
        #: `_go_method_registry_cache`, `_go_class_registry_cache`) - the
        #: only mutable state this builder's read path (distance engine,
        #: knapsack packer, compressor, blueprint miner) can still touch
        #: once indexing has completed (see `calls_graph`'s own docstring:
        #: "this builder is only ever fully rebuilt, never incrementally
        #: mutated after indexing completes"). Without a lock, two threads
        #: racing to compute one of these caches for the first time would
        #: each independently build an equivalent (same-content) object
        #: and harmlessly clobber each other's assignment - not a
        #: correctness bug in CPython today, but not a guarantee either;
        #: this makes "first concurrent access is safe and deterministic"
        #: an explicit, tested property instead of an implicit accident of
        #: the GIL. One lock for all three: they're cheap to build and
        #: never contended after warmup, so a single lock is simpler than
        #: three without a measurable cost.
        self._lazy_cache_lock = threading.Lock()
        #: Item 3: set by `_resolve_segments` immediately before it
        #: returns via the Go-only Stage-2 "codebase-unique receiver"
        #: fallback, read by its one caller (`_resolve_calls_in_function`)
        #: right after the call to decide whether to mark the resulting
        #: edge `kind="TENTATIVE_CALL"`. A plain instance flag rather
        #: than a richer return type change is safe here specifically
        #: because call resolution is single-threaded and strictly
        #: sequential (one call-node fully resolved before the next
        #: starts) throughout this class - not a general-purpose pattern.
        self._last_resolution_was_tentative = False
        #: Phase B (G41): set by `_resolve_segments` immediately before it
        #: returns via an attribute-chain resolution (`self.<attr>.<method>`)
        #: whose receiver was bound to more than one concrete class across
        #: different assignments - same single-flag/single-threaded
        #: convention as `_last_resolution_was_tentative` above.
        self._last_resolution_was_ambiguous = False
        #: Builtin-Receiver Exclusion fix: set by `_resolve_segments`
        #: immediately before it returns `None` because the receiver was
        #: tracked as a Python builtin container/primitive
        #: (`InstanceTypeMap.is_builtin`), never a real class - checked by
        #: `_resolve_calls_in_function` to suppress the G44 bare-name/
        #: polysemy fallback for that call entirely (the receiver is
        #: definitively known, not merely unresolved), the same "return
        #: None but flag why" convention `_last_resolution_was_tentative`/
        #: `_last_resolution_was_ambiguous` above already establish.
        self._last_resolution_was_builtin_receiver = False
        self._last_resolution_was_unbound_local = False
        #: R7: `(class, method)` when `_resolve_segments` met a Python `self.m()` that no class in the known hierarchy
        #: defines (it then returns None instead of a guessed `class.m`; `_link_unresolved_self_call` handles it).
        self._last_unresolved_self: tuple[str, str] | None = None
        #: R7: every module (and package) this index holds, for `_is_repo_name` (built on first use).
        self._repo_modules_cache: set[str] | None = None
        #: Virtual-dispatch expansion: set by `_resolve_segments` when the
        #: target it returns was reached through a receiver that can hold
        #: a subclass at run time (`self.<method>`, or an instance-typed
        #: local/attribute) - same single-flag convention as the flags
        #: above. `_dispatch_sites` collects those `(caller, target)`
        #: pairs; `_expand_virtual_dispatch` links each caller to every
        #: override of its target once the whole repo is resolved.
        self._last_resolution_was_dispatch = False
        self._dispatch_sites: list[tuple[str, str]] = []
        #: When set (offline dependency summarization, a "may reach"
        #: analysis), a call through a receiver typed as a union or bound
        #: to different classes on different branches also links, as
        #: TENTATIVE_CALL, every other member's method
        #: (`_last_resolution_alternatives`). Host builds keep one target.
        self.dispatch_all_members = False
        #: `{Layer 3 stub entry: summarized symbol}` - stub entries whose
        #: offline dependency summary takes precedence (`prism.deps.shadow`);
        #: set by host builds given dependencies, empty otherwise.
        self.stub_shadow: dict[str, str] = {}
        #: Names whose definitions exist only in compiled native code
        #: (`psycopg2.extensions.connection`, re-exported from `_psycopg`):
        #: an annotation naming one types its variable, so method calls on it
        #: link to `<type>.<method>` - OPAQUE boundaries in host builds
        #: (`prism.deps.host`). `opaque_prefixes`: compiled modules and fully
        #: native packages, every name under which is such a type.
        self.opaque_types: frozenset[str] = frozenset()
        self.opaque_prefixes: tuple[str, ...] = ()
        #: Module-level runtime proxies of the host's dependencies
        #: (`django.db.connection`, `flask.request`; `PackageSummary.proxies`):
        #: values returned through one are runtime-decided too.
        self.proxy_names: frozenset[str] = frozenset()
        self._last_resolution_alternatives: tuple[str, ...] = ()
        #: `_resolve_by_receiver_name`'s lazily built
        #: {normalized class simple name: [qualified class names]} index.
        self._class_name_index: dict[str, list[str]] | None = None
        #: `_resolve_by_attribute`'s lazily built {attribute name: {classes
        #: ever assigned to it anywhere in the repo}}.
        self._attr_type_index: dict[str, set[tuple[str, str]]] | None = None
        #: `(file, language)` of the function whose calls are being
        #: resolved; `None` outside Pass 2 (no fallback filtering then).
        self._fallback_caller: tuple[str, str] | None = None
        self._path_partitions: dict[str, str] = {}
        #: `_infer_return_class` memo: {function qname: class qname | None}.
        self._return_class_cache: dict[str, str | None] = {}
        self._class_map_cache: dict[str, InstanceTypeMap] = {}
        #: `_module_instance_map`'s per-module cache (Python): module-scope
        #: `client = httpx.Client()` / `app = Celery(...)` bindings.
        self._module_map_cache: dict[str, InstanceTypeMap] = {}
        #: Item 3: `go_call_resolution_ratio` diagnostic numerator/
        #: denominator - see that property's own docstring.
        self._go_receiver_call_sites_total = 0
        self._go_receiver_call_sites_resolved = 0
        #: Item 7: set by `_go_promoted_method` when it finds a same-
        #: embedding-depth name collision (ambiguous, never guessed) -
        #: `None` otherwise, including "no promoted method found at
        #: all". Same single-threaded/sequential caveat as
        #: `_last_resolution_was_tentative` above.
        self._last_go_embedded_collision: str | None = None
        #: Category 8 (architectural audit): TS/JS path-alias resolution
        #: caches - Scope 2's "workspace caching" requirement. Two levels,
        #: since they memoize two different operations: `_tsconfig_lookup_
        #: cache` remembers, per starting directory, which `tsconfig.json`/
        #: `jsconfig.json` file (if any) the upward filesystem walk found -
        #: every file in that same directory reuses the answer with no
        #: repeat walk. `_tsconfig_parse_cache` remembers, per resolved
        #: config file path, the parsed `_TsPathAliasConfig` (or `None` for
        #: a config with no usable `paths`) - a monorepo where many
        #: directories all resolve to the same root `tsconfig.json` parses
        #: and JSON-decodes that one file exactly once, not once per
        #: importing file.
        self._tsconfig_lookup_cache: dict[str, str | None] = {}
        self._tsconfig_parse_cache: dict[str, _TsPathAliasConfig | None] = {}
        self._grammarless_sources: dict[str, str | None] = {}

    def source_text(self, path: str) -> str | None:
        """The text of an indexed file: the parsed source, or for a file
        indexed without a grammar (Robot Framework, `prism.graph.
        robot_framework`) the file read from disk. `None` for anything else."""
        parsed = self._parsed_files.get(path)
        if parsed is not None:
            return parsed.source.decode("utf-8", errors="replace")
        if not path.endswith(ROBOT_EXTENSIONS):
            return None
        if path not in self._grammarless_sources:
            try:
                with open(path, encoding="utf-8", errors="replace") as handle:
                    self._grammarless_sources[path] = handle.read()
            except OSError:
                self._grammarless_sources[path] = None
        return self._grammarless_sources[path]

    def parsed_file(self, path: str) -> ParsedFile | None:
        return self._parsed_files.get(path)

    def import_map(self, path: str) -> LocalImportMap | None:
        return self._import_maps.get(path)

    @property
    def go_call_resolution_ratio(self) -> float:
        """Item 3: `Resolved Go Method Calls / Total Identified Go Method
        Call Expressions` - counted during `_resolve_calls_in_function`'s
        Go path over every "receiver-shaped" call site (>= 2 segments,
        base identifier not a known import alias, so `gin.Default()`-
        style package calls are excluded from both numerator and
        denominator - this metric is about receiver method resolution
        specifically, not overall Go call resolution). `1.0` (not an
        error/NaN) when the repository has no such call sites at all.
        Includes Stage 2's tentative resolutions in the numerator (a
        best-effort match still counts as "resolved" for this ratio,
        distinct from - and looser than - a genuinely confident CALLS
        edge; see `kind="TENTATIVE_CALL"` on the edge itself for that
        distinction).
        """
        if self._go_receiver_call_sites_total == 0:
            return 1.0
        return round(self._go_receiver_call_sites_resolved / self._go_receiver_call_sites_total, 4)

    @property
    def calls_graph(self) -> nx.DiGraph:
        """The pure behavioral-call subgraph (`CALLS`/`INSTANTIATES` edges
        only) that `prism.slicer`'s distance engine and knapsack packer
        traverse - see `TRAVERSABLE_RELATIONS`'s own docstring for why this
        must stay separate from `self.graph`'s full, richer edge set.
        Recomputed lazily and cached; invalidated automatically the next
        time this builder's `graph` identity changes is NOT handled here
        (this builder is only ever fully rebuilt, never incrementally
        mutated after indexing completes, so a one-shot cache is safe).

        Item 14 (second post-implementation audit): double-checked
        locking against `_lazy_cache_lock` - the fast path (already
        warm, the overwhelmingly common case once any query has run) never
        takes the lock at all; only the first, one-time build under
        concurrent first access does.
        """
        if self._calls_graph_cache is None:
            with self._lazy_cache_lock:
                if self._calls_graph_cache is None:
                    view = nx.DiGraph()
                    view.add_nodes_from(self.graph.nodes(data=True))
                    for u, v, data in self.graph.edges(data=True):
                        if data.get("relation", "CALLS") in TRAVERSABLE_RELATIONS:
                            view.add_edge(u, v, **data)
                    self._calls_graph_cache = view
        return self._calls_graph_cache

    def apply_runtime_overlay(
        self,
        edge_counts: dict[tuple[str, str], int],
        edge_errors: dict[tuple[str, str], int] | None = None,
        edge_breakdown: dict[tuple[str, str], dict[str, int]] | None = None,
    ) -> None:
        """Non-destructively merges Phase-2 runtime execution telemetry
        (`prism.runtime.trace_ingester.AggregatedTrace`, passed here as
        plain dicts rather than that dataclass to avoid a `graph -> runtime`
        import - `prism.runtime.reconciler` already imports this module the
        other way around) onto this builder's own graph as edge/node
        *attributes only*.

        This is deliberately the one and only thing it does: never adds a
        node, never adds an edge, never removes either - the "Static AST as
        Hard Ground Truth" invariant (Section 2.1.1 of the hybrid-runtime-
        analysis spec). A trace entry whose `(caller, callee)` doesn't
        match a real static edge is silently skipped, not synthesized into
        a new one - that's `prism.runtime.reconciler`'s separate, already-
        existing `RUNTIME_DISCOVERED` mechanism (a deliberately distinct
        code path with its own, much higher bar for creating a new edge
        from dynamic evidence alone), not this method's job.
        """
        errors = edge_errors or {}
        breakdown = edge_breakdown or {}
        observed_targets: set[str] = set()

        for (caller, callee), count in edge_counts.items():
            if not self.graph.has_edge(caller, callee):
                continue
            edge = self.graph.edges[caller, callee]
            edge["runtime_hits"] = edge.get("runtime_hits", 0) + count
            if (caller, callee) in errors:
                edge["runtime_errors"] = edge.get("runtime_errors", 0) + errors[(caller, callee)]
            if (caller, callee) in breakdown:
                edge["runtime_breakdown"] = breakdown[(caller, callee)]
            observed_targets.add(callee)
            # Active Trace Path Prioritization (Issue 4): ACTIVE (real
            # hits, no recorded error), ERROR_SINK (real hits AND at
            # least one recorded error/non-zero-exit/panic observation -
            # a signal to anchor root-cause diagnosis on, not an
            # unobserved fallback branch), UNOBSERVED (statically
            # reachable, zero hits in this trace). Every edge this loop
            # touches has `count > 0` by construction (`edge_counts` only
            # ever holds observed hits), so ACTIVE/ERROR_SINK are the only
            # two outcomes here - UNOBSERVED is assigned below, to every
            # edge this loop never reaches at all.
            edge["execution_status"] = "ERROR_SINK" if edge.get("runtime_errors", 0) > 0 else "ACTIVE"

        for u, v, edge in self.graph.edges(data=True):
            if (u, v) not in edge_counts and edge.get("relation", "CALLS") in TRAVERSABLE_RELATIONS:
                edge.setdefault("execution_status", "UNOBSERVED")

        # Section 2.1.5 - Separation of "Unobserved" vs "Dead": every node
        # already in the static graph keeps `statically_reachable=True`
        # unconditionally; `observed` reflects only whether any accepted
        # trace actually hit it, and a node with `observed=False` is not
        # touched or removed in any other way.
        for node in self.graph.nodes:
            data = self.graph.nodes[node]
            data["statically_reachable"] = True
            if node in observed_targets:
                data["observed"] = True
                data["runtime_hits"] = sum(count for (_caller, callee), count in edge_counts.items() if callee == node)
            else:
                data.setdefault("observed", False)

        # The cached `calls_graph` view copies edge/node attribute dicts at
        # construction time (see that property's own docstring) - mutating
        # `self.graph` in place after it was already built would otherwise
        # leave the cached view holding stale (pre-overlay) attributes.
        self._calls_graph_cache = None

    def def_node(self, qualified_name: str) -> Node | None:
        return self._def_nodes.get(qualified_name)

    # ------------------------------------------------------------------ #
    # Pass 1: Global Definition Collection
    # ------------------------------------------------------------------ #
    def pass1_collect_definitions(self, files: list[str]) -> None:
        for path in sorted(files):
            # Item 4 (second post-implementation audit): a per-file error
            # boundary. Prism indexes arbitrary, potentially adversarial
            # or merely pathological repositories - a single malformed or
            # maliciously-deep file must not abort the whole `index`/
            # `query` run for every other file in the repo. Catches
            # RecursionError (a Tree-sitter-parseable but pathologically
            # nested file defeating this class's own Python-level
            # recursive walks - see `iter_scoped_nodes`'s own
            # MAX_SCOPED_NODE_DEPTH guard for the narrower, already-fixed
            # case this is defense-in-depth for at the whole-file level)
            # and UnicodeDecodeError (a non-UTF-8-decodable file reaching
            # a decode call this deep that isn't already guarded by
            # `errors="replace"` - `open(path, "rb")` itself never raises
            # this, but a downstream `.decode()` without that guard
            # could). Deliberately narrow (not a blanket `except
            # Exception`) - an unexpected error class should still
            # surface as a real bug, not be silently swallowed here.
            try:
                parsed = parse_file_cached(path, lean=self._lean)
                if parsed is None:
                    continue
                self._parsed_files[path] = parsed
                with TREES.pinned(parsed):
                    module = self._module_for_file(parsed)
                    self._collect_definitions_in_file(parsed, module)
                    if self._lean:
                        self._note_param_counts()
                        self._def_nodes.seal(parsed)
            except (RecursionError, UnicodeDecodeError) as exc:
                self._record_index_error(path, exc, stage="pass1")

    def _record_index_error(self, path: str, exc: Exception, stage: str) -> None:
        category = exc.__class__.__name__
        message = str(exc) or category
        _LOGGER.error("INDEX_ERROR_SKIPPED [%s] %s (%s): %s", stage, path, category, message)
        self.index_errors.append({"file": path, "category": category, "message": message, "stage": stage})
        # A file that failed pass1 may have partially registered
        # definitions/parsed state - remove it so pass2 (which iterates
        # `self._parsed_files`, not the original file list) doesn't then
        # try to link calls against a half-indexed file.
        self._parsed_files.pop(path, None)

    def _module_for_file(self, parsed: ParsedFile) -> str:
        """The dotted "module" every symbol in this file is qualified
        under. For most languages this is derived from the file's own path
        (import paths mirror the directory tree) - but Java/C# resolve
        symbols by declared `package`/`namespace`, not file location (a
        repo's build layout, e.g. Maven's `src/main/java/...` prefix, is
        not part of the qualified name a real `import`/`using` statement
        ever names), so their own in-file declaration is authoritative
        when present.
        """
        if parsed.language_id in (LanguageID.JAVA, LanguageID.CSHARP):
            declared = _parse_package_or_namespace(parsed)
            if declared is not None:
                return declared
        for root in self.module_roots:
            if parsed.path.startswith(root.rstrip(os.sep) + os.sep):
                return path_to_module(parsed.path, root)
        return path_to_module(parsed.path, self.repo_root)

    def _collect_definitions_in_file(self, parsed: ParsedFile, module: str) -> None:
        lang = parsed.language_id
        captures = run_query(lang, "definitions", parsed.root_node)
        def_nodes: list[tuple[Node, bool, str | None]] = []
        for n in captures.get("def.class", []):
            def_nodes.append((n, True, None))
        # Item 17 (second post-implementation audit): TypeScript's
        # `interface_declaration` - previously not captured by this query
        # at all, so a TS interface was never registered as a symbol -
        # gets its own `kind="interface"`, distinct from `"class"`
        # (TS distinguishes the two at the type-checker level; an
        # interface has no runtime body, can't be `new`'d, and can only
        # ever appear on the right of `implements`, never `extends`, from
        # a class's own perspective - real, checkable differences worth
        # keeping visible rather than flattening both into "class").
        for n in captures.get("def.interface", []):
            def_nodes.append((n, True, "interface"))
        for n in captures.get("def.function", []):
            def_nodes.append((n, False, None))
        # Sorted by the *outer* node's start_byte (not the captured node's
        # own) so this ordering exactly matches `_rehydrate_def_nodes`'s -
        # for a property-assigned function/arrow (`outer_definition_node`
        # unwraps to the enclosing `assignment_expression`), these two can
        # disagree on a line packed with several same-line definitions
        # (minified/bundled JS) otherwise, silently mis-pairing captures
        # to symbols on a cache hit.
        def_nodes.sort(key=lambda t: outer_definition_node(t[0], lang).start_byte)
        for node, is_class, force_kind in def_nodes:
            self._register_definition(node, is_class, parsed, module, force_kind=force_kind)
        if lang == LanguageID.PYTHON:
            self._collect_attribute_definitions(parsed, module)
        elif lang in (LanguageID.JAVASCRIPT, LanguageID.TYPESCRIPT, LanguageID.TSX):
            self._collect_js_module_constants(parsed, module)
            self._collect_js_test_blocks(parsed, module)

    def _collect_js_test_blocks(self, parsed: ParsedFile, module: str) -> None:
        """Registers every Playwright/Jest/Vitest/Mocha test, hook and
        fixture callback in this file as a `function` symbol with role
        `VERIFICATION` (`prism.graph.js_test_blocks`). The callback is its
        def node, so Pass 2b resolves its calls like any other function's."""
        for block in find_test_blocks(parsed.root_node, parsed.source, module):
            line_range = (block.outer.start_point[0] + 1, block.outer.end_point[0] + 1)
            symbol = SymbolInfo(
                qualified_name=block.qualified_name,
                kind="function",
                file=parsed.path,
                line_range=line_range,
                language_id=parsed.language_id,
                module=module,
                enclosing_class=None,
                role=SymbolRole.VERIFICATION,
            )
            key = self.symbol_table.add(symbol, index_by_name=False)
            self._def_nodes[key] = block.callback
            self.graph.add_node(
                key, kind="function", file=parsed.path, line_range=line_range, language_id=parsed.language_id,
                module=module, enclosing_class=None, role=SymbolRole.VERIFICATION, test_block=block.kind,
            )
            if block.fixture_params:
                self._js_test_fixture_params[key] = block.fixture_params

    def _build_js_fixture_registry(self, import_maps: dict[str, "LocalImportMap"]) -> None:
        """Fixture name -> class qualified names, from every JS/TS file's
        `<x>.extend<T>({...})` declarations, each class name resolved
        through its own file's import map. A name two files map to
        different classes keeps both (the binding is then ambiguous and
        its calls are linked as tentative)."""
        registry: dict[str, set[str]] = {}
        for path, import_map in sorted(import_maps.items()):
            parsed = self._parsed_files.get(path)
            if parsed is None or parsed.language_id not in (LanguageID.JAVASCRIPT, LanguageID.TYPESCRIPT, LanguageID.TSX):
                continue
            module = self._module_for_file(parsed)
            for fixture, class_name in find_fixture_types(parsed.root_node, parsed.source).items():
                resolved = self._resolve_reference_chain([class_name], module, import_map)
                if self._is_known_class(resolved):
                    registry.setdefault(fixture, set()).add(resolved)
        self._js_fixture_types = registry

    def _register_definition(
        self, node: Node, is_class: bool, parsed: ParsedFile, module: str, force_kind: str | None = None
    ) -> None:
        name_node = _declarator_bound_function_name(node, parsed) or node.child_by_field_name("name")
        if name_node is None:
            name_node = _property_assigned_function_name(node, parsed)
            if name_node is None:
                return
        name = node_text(name_node, parsed.source)
        lang = parsed.language_id
        class_types = CLASS_NODE_TYPES[lang]

        enclosing_class: str | None = None
        nested_in_function = False
        enclosing_function: str | None = None  # the nearest registered function this one is defined in
        if lang == LanguageID.GO and node.type == "method_declaration":
            # Issue B1: a Go method has no enclosing class *node* to walk
            # up to at all - `func (c *Context) JSON(...)` is a top-level
            # package declaration with a receiver clause, structurally
            # nothing like Python/JS's nested class body (this is exactly
            # why the ancestor walk below, which every other language
            # relies on, silently registered every Go method as a bare
            # top-level function prior to this fix). The receiver type
            # is read directly from the `receiver:` field instead.
            receiver_type = _go_receiver_type(node, parsed)
            if receiver_type is not None:
                enclosing_class = f"{module}.{receiver_type}"
        else:
            object_literal_types = OBJECT_LITERAL_NODE_TYPES.get(lang, set())
            enclosing_function_types = ENCLOSING_FUNCTION_EXPRESSION_TYPES.get(lang, set())
            function_types = FUNCTION_NODE_TYPES.get(lang, set())
            cursor = node.parent
            passed_object_literal = False
            while cursor is not None:
                if enclosing_function is None and lang in _CLOSURE_SCOPED_LANGUAGES:
                    enclosing_function = self._def_key_by_span.get((parsed.path, cursor.start_byte, cursor.end_byte))
                if cursor.type in function_types:
                    nested_in_function = True
                if cursor.type in class_types:
                    cls_name_node = cursor.child_by_field_name("name")
                    if cls_name_node is not None:
                        enclosing_class = f"{module}.{node_text(cls_name_node, parsed.source)}"
                        if lang == LanguageID.PYTHON:
                            # R7: a class nested in another class's body is named by its full class path
                            # (`mod.Outer.Inner`), so its methods are `mod.Outer.Inner.m`, not `mod.Inner.m` (an
                            # owner that was never registered, and shared by every same-named nested class of the
                            # module). The path stops at a function: a class defined inside a function keeps the
                            # flat name it always had.
                            path = _python_class_path(cursor, parsed, class_types, function_types)
                            if path:
                                enclosing_class = f"{module}.{path}"
                    break
                if cursor.type in object_literal_types:
                    passed_object_literal = True
                elif passed_object_literal and cursor.type in enclosing_function_types:
                    # tRPC `router.ts` shape: a factory function returning
                    # `{ method() {...}, ... }` - `method`'s real scope is
                    # this function, not the bare enclosing module (which
                    # would otherwise give it the exact same qualified-
                    # name shape a genuine top-level export gets, despite
                    # being a per-invocation object property with no real
                    # standalone identity - `reports/symbol_table_
                    # collision_spike.md`-adjacent territory, just for
                    # object-literal methods instead of plain nested
                    # functions). Never climbs past this nearest owning
                    # function even when its own name can't be determined
                    # (an anonymous callback/IIFE) - falls back to the
                    # pre-existing flat registration instead of guessing.
                    outer_name = _enclosing_function_own_name(cursor, parsed)
                    if outer_name is not None:
                        enclosing_class = f"{module}.{outer_name}"
                    break
                cursor = cursor.parent

        if enclosing_class is not None:
            qualified_name = f"{enclosing_class}.{name}"
            # R7: a Python class nested in a class body is a class (it was registered as a "method", so it never got
            # EXTENDS edges and `self.m()` in its methods never reached its bases). Other languages are unchanged.
            kind = "class" if is_class and lang == LanguageID.PYTHON and not nested_in_function else "method"
        else:
            qualified_name = f"{module}.{name}"
            kind = force_kind if force_kind is not None else ("class" if is_class else "function")

        outer = outer_definition_node(node, lang)
        line_range = (outer.start_point[0] + 1, outer.end_point[0] + 1)
        enclosing_class_info = self.symbol_table.get(enclosing_class) if enclosing_class is not None else None
        enclosing_class_role = enclosing_class_info.role if enclosing_class_info is not None else None
        role = _classify_symbol_role(
            node, is_class, parsed, name, enclosing_class_role, in_test_file=self._in_test_file(parsed.path)
        )
        symbol = SymbolInfo(
            qualified_name=qualified_name,
            kind=kind,
            file=parsed.path,
            line_range=line_range,
            language_id=lang,
            module=module,
            enclosing_class=enclosing_class,
            role=role,
            nested_in_function=nested_in_function,
            aliases=tuple(n for n in _assigned_property_names(node, parsed) if n != name),
        )
        # `key` is `qualified_name` unchanged unless `add()` just detected
        # a genuine in-module collision (Option C, `reports/symbol_table_
        # collision_spike.md`) - e.g. `lib.router.param`, a real top-level
        # registration function, vs. an unrelated closure also named
        # `param` nested inside a different function in the same module -
        # in which case this (later-processed) definition gets a real,
        # separately-addressable `#N`-suffixed key instead of silently
        # overwriting the primary's own `_def_nodes`/graph-node entry.
        key = self.symbol_table.add(symbol)
        self._def_nodes[key] = node
        self._def_key_by_span[(parsed.path, node.start_byte, node.end_byte)] = key
        self.graph.add_node(
            key,
            kind=kind,
            file=parsed.path,
            line_range=line_range,
            language_id=lang,
            module=module,
            enclosing_class=enclosing_class,
            role=role,
        )
        if enclosing_class is not None and kind == "method":
            self._methods_by_class.setdefault(enclosing_class, []).append(key)
        if enclosing_class is None and enclosing_function is not None:
            # Fix C: a closure belongs to the function that defines it
            # (`app` inside `fastapi.routing.get_request_handler`): whoever
            # calls that function gets - and runs - the closure, and a
            # runtime trace attributes the closure's frames to it. Not a
            # call, so a relation of its own, which only the blast-radius
            # caller walk follows (at no extra hop). The closure keeps its
            # flat name (`fastapi.routing.app`, `app#2` on a collision):
            # renaming it would change the identity of symbols that frozen
            # ground truth and recorded fixtures already name.
            self.graph.add_edge(enclosing_function, key, relation="ENCLOSES")

    # -- Attribute definitions (module/class/instance-level assignments) - #
    def _collect_attribute_definitions(self, parsed: ParsedFile, module: str) -> None:
        """A fourth symbol kind, alongside class/function/method: a simple
        name bound by assignment at module scope (`db_for_write =
        _router_func("db_for_write")`), class-body scope (`_iterable_class
        = ModelIterable`), or via `self.<attr> = ...` inside any of a
        class's own methods (`self._middleware_chain = handler`). These are
        real, referenceable Python symbols with no `def`/`class` keyword of
        their own - without indexing them, a call or mention referencing
        one is indistinguishable, by simple-name matching, from a genuine
        hallucination. Confirmed via a live gpt-4o-mini run against
        django/django: `QuerySet._iterable_class`,
        `BaseHandler._middleware_chain`, and `router.db_for_write` are all
        real, correct code that a downstream hallucination checker flagged
        as fabricated purely because none of them had ever been indexed.
        """
        assign_type = ASSIGNMENT_NODE_TYPE.get(parsed.language_id)
        if assign_type is None:
            return
        lang = parsed.language_id
        self_tokens = SELF_TOKEN_TEXT[lang]

        for assign in self._direct_assignments(parsed.root_node, assign_type):
            self._register_simple_target_attribute(assign, parsed, module, qualifier=module, enclosing_class=None)

        for class_node in find_all(parsed.root_node, CLASS_NODE_TYPES[lang]):
            name_node = class_node.child_by_field_name("name")
            if name_node is None:
                continue
            class_qname = f"{module}.{node_text(name_node, parsed.source)}"
            if lang == LanguageID.PYTHON:
                # R7: a nested class's attributes belong to its registered (full-path) name
                registered = self._def_key_by_span.get((parsed.path, class_node.start_byte, class_node.end_byte))
                if registered is not None and getattr(self.symbol_table.get(registered), "kind", None) == "class":
                    class_qname = registered

            body = class_node.child_by_field_name("body")
            if body is not None:
                for assign in self._direct_assignments(body, assign_type):
                    self._register_simple_target_attribute(
                        assign, parsed, module, qualifier=class_qname, enclosing_class=class_qname
                    )

            for method_qname in self._methods_by_class.get(class_qname, []):
                method_node = self._def_nodes.get(method_qname)
                if method_node is None:
                    continue
                for assign in iter_scoped_nodes(method_node, {assign_type}, lang):
                    self._register_self_attribute(assign, parsed, module, class_qname, self_tokens)

    #: Two-Tier Visibility Pipeline (lexical constant bundling): JS/TS's
    #: own real module-constant declaration shapes - `const`/`let`/`var`
    #: (Python's `ASSIGNMENT_NODE_TYPE["assignment"]` only matches a plain
    #: `x = 1` *reassignment* expression, never a declaration - a
    #: different grammar node entirely, confirmed directly against a real
    #: parse).
    _JS_MODULE_CONST_DECLARATION_TYPES = frozenset({"lexical_declaration", "variable_declaration"})

    def _collect_js_module_constants(self, parsed: ParsedFile, module: str) -> None:
        """JS/TS's own counterpart to `_collect_attribute_definitions`'s
        Python-only module-level pass - a real, connected gap found while
        building the lexical constant bundler: `_collect_attribute_
        definitions` itself is gated `if lang == LanguageID.PYTHON` at its
        one call site, so a JS/TS module's own real `const CONFIG =
        {...};` was never registered as a symbol at all, making `Contract
        Extractor._js_locally_bound_names`'s own conservative-subset
        reference-matching work correct but entirely unreachable in
        practice (nothing to match against).

        Deliberately narrower than the Python pass: module (top-level)
        scope only - no class-field declarations, no `this.<attr> = ...`
        instance-attribute collection for JS/TS, both distinct, not-yet-
        covered concepts genuinely out of scope for "module constant
        bundling." Only a single, non-destructured `identifier`
        declarator target is registered (`const a = 1, b = 2;`'s two
        declarators are each handled independently and registered
        against the *declarator* node itself, not the whole multi-
        declarator statement, for a precise, single-constant `line_range`
        later; `const {a, b} = obj;`'s destructuring pattern is skipped
        entirely) - the same disclosed gap `_js_locally_bound_names`
        already has, so the two sides of this feature (registration,
        reference-matching) agree on what a "real JS module constant" is.
        """
        for stmt in parsed.root_node.children:
            if stmt.type not in self._JS_MODULE_CONST_DECLARATION_TYPES:
                continue
            for declarator in stmt.named_children:
                if declarator.type != "variable_declarator":
                    continue
                name_node = declarator.child_by_field_name("name")
                if name_node is None or name_node.type != "identifier":
                    continue
                value = declarator.child_by_field_name("value")
                if value is not None and value.type in JS_BOUND_FUNCTION_TYPES:
                    continue  # `const f = () => {}`: registered as a function by the definitions query
                name = node_text(name_node, parsed.source)
                self._register_attribute(f"{module}.{name}", declarator, parsed, module, enclosing_class=None)

    @staticmethod
    def _direct_assignments(container: Node, assign_type: str) -> list[Node]:
        """Assignment nodes that are direct statements of `container` (each
        wrapped in its own `expression_statement` child) - not nested inside
        any function or class defined within it. tree-sitter-python always
        wraps a bare top-level `x = 1` as `expression_statement -> assignment`,
        so this is a one-level unwrap, not a full subtree search.
        """
        found = []
        for child in container.children:
            if child.type != "expression_statement":
                continue
            for grandchild in child.children:
                if grandchild.type == assign_type:
                    found.append(grandchild)
        return found

    def _register_simple_target_attribute(
        self, assign: Node, parsed: ParsedFile, module: str, qualifier: str, enclosing_class: str | None
    ) -> None:
        target = assign.child_by_field_name("left")
        if target is None or target.type != "identifier":
            return
        name = node_text(target, parsed.source)
        self._register_attribute(f"{qualifier}.{name}", assign, parsed, module, enclosing_class)

    def _register_self_attribute(
        self, assign: Node, parsed: ParsedFile, module: str, class_qname: str, self_tokens: set[str]
    ) -> None:
        target = assign.child_by_field_name("left")
        if target is None:
            return
        segments = flatten_reference_chain(target, parsed.source, parsed.language_id)
        if not segments or len(segments) != 2 or segments[0] not in self_tokens:
            return
        self._register_attribute(f"{class_qname}.{segments[1]}", assign, parsed, module, class_qname)

    def _register_attribute(
        self, qualified_name: str, node: Node, parsed: ParsedFile, module: str, enclosing_class: str | None
    ) -> None:
        if qualified_name in self.symbol_table:
            # A real def/class always wins; among multiple attribute
            # assignments to the same name (e.g. re-set in more than one
            # method), the first one found stays authoritative.
            return
        line_range = (node.start_point[0] + 1, node.end_point[0] + 1)
        symbol = SymbolInfo(
            qualified_name=qualified_name,
            kind="attribute",
            file=parsed.path,
            line_range=line_range,
            language_id=parsed.language_id,
            module=module,
            enclosing_class=enclosing_class,
        )
        self.symbol_table.add(symbol)
        # Two-Tier Visibility Pipeline (lexical constant bundling): unlike
        # function/class/method registration (`_register_definition`,
        # which always does this), an attribute's own real assignment
        # node was never cached here - `builder.def_node(qname)` returned
        # `None` for every module/class/instance attribute, forcing any
        # caller that needed its real AST (to inspect a module constant's
        # RHS shape, say) back to a disk re-read via `file`/`line_range`
        # alone. `node` here is the real `assign` statement itself (its
        # own RHS is what `_constant_stub` inspects), the same node shape
        # `_register_simple_target_attribute`/`_register_self_attribute`
        # already pass in - populating this costs nothing extra.
        self._def_nodes[qualified_name] = node
        self.graph.add_node(
            qualified_name,
            kind="attribute",
            file=parsed.path,
            line_range=line_range,
            language_id=parsed.language_id,
            module=module,
            enclosing_class=enclosing_class,
        )

    # ------------------------------------------------------------------ #
    # Pass 2: Scoped Resolution & Edge Assembly
    # ------------------------------------------------------------------ #
    def pass2_resolve_calls(self, files: list[str], resolve_only: set[str] | None = None,
                            reuse_from: "ConcreteGraphBuilder | None" = None) -> None:
        """Sub-passes 2a-2d over `files`. The incremental re-index (`prism.graph.incremental`) passes `resolve_only`
        (the files whose call sites and references are resolved again) and `reuse_from` (the previous index, whose
        resolved edges are copied for every other file, `copy_resolution` / `copy_references`); without them (the
        default) every file is resolved, as always."""
        classes_by_file: dict[str, list[str]] = {}
        for symbol in self.symbol_table:
            # Item 17: "interface" joined this collection so
            # _link_class_relations/_link_go_embeds's per-file loops
            # process TS interfaces too (an interface can itself
            # `extends` another interface - see _link_ts_heritage's own
            # extends_type_clause handling).
            if symbol.kind in ("class", "interface"):
                classes_by_file.setdefault(symbol.file, []).append(symbol.qualified_name)

        # Sub-pass 2a: build every file's own import map and register its
        # exports/re-exports into `self.export_registry` *before* any call
        # resolution happens (Issues #6/#7). This must fully complete
        # first: a file whose calls resolve through a barrel import (`from
        # app import OrderService`) needs `app`'s own re-export of
        # `OrderService` already registered even if `app/__init__.py`
        # happens to sort after this file alphabetically - `resolve_export`
        # has no way to "wait" for a registration that hasn't happened yet.
        import_maps: dict[str, LocalImportMap] = {}
        for path in sorted(files):
            parsed = self._parsed_files.get(path)
            if parsed is None:
                continue
            # Item 4: same per-file error boundary as Pass 1 (see that
            # method's own comment) - a file that crashes here is popped
            # from `self._parsed_files` so sub-pass 2b's own lookup
            # (`import_maps[path]`, which would otherwise KeyError on a
            # file this loop failed to populate) naturally skips it too.
            with TREES.pinned(parsed):
                try:
                    module = self._module_for_file(parsed)
                    import_map = self._build_import_map(parsed, module)
                    import_maps[path] = import_map
                    self._import_maps[path] = import_map
                    self._register_exports(parsed, module, import_map)
                except (RecursionError, UnicodeDecodeError) as exc:
                    self._record_index_error(path, exc, stage="pass2a")

        # Sub-pass 2a-bis: class relations, once every file's exports are
        # registered - a base imported through a barrel (`from redis.commands
        # import CoreCommands`, re-exported by a `commands/__init__.py` that
        # sorts after `client.py`) only resolves to its real class then.
        for path in sorted(import_maps):
            parsed = self._parsed_files.get(path)
            if parsed is None:
                continue
            with TREES.pinned(parsed):
                try:
                    module = self._module_for_file(parsed)
                    self._link_class_relations(classes_by_file.get(path, []), parsed, module, import_maps[path])
                    self._link_go_embeds(classes_by_file.get(path, []), parsed, module)
                except (RecursionError, UnicodeDecodeError) as exc:
                    self._record_index_error(path, exc, stage="pass2a")

        # Sub-pass 2a-ter: OVERRIDES detection (Issue #9) needs every
        # class's own EXTENDS edge already in place - a subclass and its
        # base can live in different files processed in either order, so
        # this can only safely run once every file's own `_link_class_
        # relations` call above has finished, exactly the same ordering
        # requirement `_register_exports` has for barrel files.
        self._link_overrides()
        self._build_js_fixture_registry(import_maps)

        # Sub-pass 2b: resolve every call site, now that the whole repo's
        # export registry and class-relation graph (EXTENDS/IMPLEMENTS/
        # OVERRIDES) are both complete.
        for path in sorted(files):
            parsed = self._parsed_files.get(path)
            if parsed is None or path not in import_maps:
                continue
            if resolve_only is not None and path not in resolve_only:
                continue
            # Item 4: same per-file error boundary, one file's crash here
            # (resolving its own calls) skips only that file's call
            # resolution - its Pass 1 definitions and any EXTENDS/EMBEDS/
            # OVERRIDES edges already linked in sub-pass 2a above are
            # unaffected, so the rest of the repo (including code that
            # calls *into* this file's own symbols) still resolves
            # normally.
            with TREES.pinned(parsed):
                try:
                    module = self._module_for_file(parsed)
                    import_map = import_maps[path]
                    file_symbols = [
                        qname
                        for qname in self._def_nodes
                        if (symbol := self.symbol_table.get(qname)) is not None
                        and symbol.file == path
                        and symbol.kind in ("function", "method")
                    ]
                    self._resolve_calls_for_file_symbols(file_symbols, parsed, module, import_map)
                except (RecursionError, UnicodeDecodeError) as exc:
                    self._record_index_error(path, exc, stage="pass2b")

        if reuse_from is not None:
            from prism.graph.incremental import copy_resolution
            copy_resolution(self, reuse_from, {p for p in import_maps if p not in (resolve_only or set())})
        # Sub-pass 2c: virtual dispatch needs the whole repo's OVERRIDES
        # edges and every call site resolved, so it runs last.
        # (`all_dispatch_sites` keeps them: an incremental re-index copies the unchanged files' sites.)
        self.all_dispatch_sites = list(self._dispatch_sites)
        self._expand_virtual_dispatch()

        # Sub-pass 2d (Phase 2, Phase B): references beyond calls and inheritance, into `self.reference_graph`, once
        # every import map, export and class relation is complete. Python first.
        from prism.graph.references import collect_python_aliases, link_python_references
        self.reference_aliases = {}
        for path in sorted(files):                         # aliases first: a use may sort before its alias's file
            parsed = self._parsed_files.get(path)
            if parsed is None or path not in import_maps or parsed.language_id != LanguageID.PYTHON:
                continue
            with TREES.pinned(parsed):
                try:
                    collect_python_aliases(self, parsed, self._module_for_file(parsed), import_maps[path])
                except (RecursionError, UnicodeDecodeError) as exc:
                    self._record_index_error(path, exc, stage="pass2d")
        for path in sorted(files):
            parsed = self._parsed_files.get(path)
            if parsed is None or path not in import_maps or parsed.language_id != LanguageID.PYTHON:
                continue
            if resolve_only is not None and path not in resolve_only:
                continue
            with TREES.pinned(parsed):
                try:
                    link_python_references(self, parsed, self._module_for_file(parsed), import_maps[path])
                except (RecursionError, UnicodeDecodeError) as exc:
                    self._record_index_error(path, exc, stage="pass2d")
        if reuse_from is not None:
            from prism.graph.incremental import copy_references
            copy_references(self, reuse_from, {p for p in import_maps if p not in (resolve_only or set())})

    def _expand_virtual_dispatch(self) -> None:
        """Class-hierarchy analysis for dynamically dispatched calls: a
        call resolved to `Base.m` through a receiver that can hold a
        subclass at run time (`self.m()`, or an instance-typed variable or
        attribute) may execute any override of `m` in a subclass of
        `Base`. Each recorded `(caller, Base.m)` site is linked to every
        transitive overrider (`OVERRIDES` edges, built in sub-pass 2a-ter)
        as `kind="TENTATIVE_CALL"`, the existing reduced-confidence
        marker: the call is possible, not certain. Language-agnostic; a
        no-op where no `OVERRIDES` edges exist (e.g. Go).
        """
        overriders: dict[str, list[str]] = {}
        for source, target, data in self.graph.edges(data=True):
            if data.get("relation") == "OVERRIDES":
                overriders.setdefault(target, []).append(source)
        if not overriders:
            self._dispatch_sites.clear()
            return
        closure: dict[str, list[str]] = {}

        def all_overriders(method: str) -> list[str]:
            if method not in closure:
                found: list[str] = []
                seen = {method}
                stack = sorted(overriders.get(method, ()))
                while stack:
                    m = stack.pop()
                    if m in seen:
                        continue
                    seen.add(m)
                    found.append(m)
                    stack.extend(sorted(overriders.get(m, ())))
                closure[method] = sorted(found)
            return closure[method]

        for caller, target in self._dispatch_sites:
            for override in all_overriders(target):
                if override != caller and not self.graph.has_edge(caller, override):
                    # `dispatch_of` names the statically resolved target this
                    # edge widens: the call site's own target stays that one
                    # (see `prism.traversal._data_flow_common._resolve_call_sites`).
                    self.graph.add_edge(caller, override, relation="CALLS", kind="TENTATIVE_CALL", dispatch_of=target)
                    self.__dict__.setdefault("dispatch_edges", set()).add((caller, override))
        self._dispatch_sites.clear()

    def _in_test_file(self, path: str) -> bool:
        """Whether `path` is a test file (repo-relative, segment-anchored)."""
        cache = self.__dict__.setdefault("_test_file_cache", {})
        if path not in cache:
            cache[path] = _repo_relative_is_test_file(path, self.repo_root)
        return cache[path]

    def _resolve_calls_for_file_symbols(
        self, file_symbols: list[str], parsed: ParsedFile, module: str, import_map: LocalImportMap
    ) -> None:
        # Issue B1 follow-through: Go joined this tuple once receiver/
        # parameter-typed binding (`_build_function_instance_map`'s
        # Go-specific block, below `_bind_go_typed_parameters`) gave
        # it a real (if narrower - same-package bare types only, no
        # constructor-call tracking) instance-binding mechanism of
        # its own. `_build_class_instance_map` (the other consumer
        # gated by this tuple) stays a safe no-op for Go regardless -
        # `ASSIGNMENT_NODE_TYPE` has no Go entry, so it returns an
        # empty map immediately.
        #
        # Phase J: JS/TS/TSX joined this tuple once `_constructor_call_
        # segments` learned `new_expression` and `_LOCAL_VAR_DECLARATOR_
        # TYPE` gained entries for them (both above) - before that, this
        # gate being false meant `_build_function_instance_map`/
        # `_build_class_instance_map` never ran for these languages at
        # all, so a call through ANY locally-typed variable
        # (`const c = new Circle(); c.area()`) produced no CALLS edge
        # whatsoever, even for a method declared directly on the
        # constructed class with no inheritance involved - a total gap,
        # not merely "the MRO walk doesn't apply to TS."
        instance_binding_langs = (
            LanguageID.PYTHON, LanguageID.JAVA, LanguageID.CSHARP, LanguageID.GO,
            LanguageID.JAVASCRIPT, LanguageID.TYPESCRIPT, LanguageID.TSX,
        )
        for qualified_name in file_symbols:
            symbol = self.symbol_table.get(qualified_name)
            def_node = self._def_nodes[qualified_name]
            # Who is calling, for the fallback scoping guards
            # (`_fallback_candidate_allowed`) reached from deep inside
            # `_resolve_segments`/return-type inference.
            self._fallback_caller = (parsed.path, parsed.language_id)
            class_instance_map = InstanceTypeMap()
            if symbol.enclosing_class and parsed.language_id in instance_binding_langs:
                class_instance_map = self._build_class_instance_map(
                    symbol.enclosing_class, parsed, module, import_map
                )
            func_instance_map = InstanceTypeMap()
            if parsed.language_id in instance_binding_langs:
                func_instance_map = self._build_function_instance_map(
                    def_node, parsed, module, import_map, symbol.enclosing_class, class_instance_map
                )
                if parsed.language_id == LanguageID.PYTHON:
                    self._seed_module_bindings(func_instance_map, parsed, module, import_map)
            for param in self._js_test_fixture_params.get(qualified_name, ()):
                fixture, _, local_name = param.partition("=")
                if local_name in func_instance_map.bindings:
                    continue                   # rebound locally in the body
                for fixture_class in sorted(self._js_fixture_types.get(fixture, ())):
                    func_instance_map.bind(local_name or fixture, fixture_class)
            self._resolve_calls_in_function(
                qualified_name, def_node, parsed, module, symbol.enclosing_class,
                import_map, class_instance_map, func_instance_map,
            )

    # -- Import maps ---------------------------------------------------- #
    def _build_import_map(self, parsed: ParsedFile, module: str) -> LocalImportMap:
        import_map = LocalImportMap()
        lang = parsed.language_id
        if lang == LanguageID.PYTHON:
            self._parse_python_imports(parsed, module, import_map)
        elif lang in (LanguageID.JAVASCRIPT, LanguageID.TYPESCRIPT, LanguageID.TSX):
            self._parse_js_imports(parsed, module, import_map)
            self._parse_js_requires(parsed, module, import_map)
        elif lang == LanguageID.GO:
            self._parse_go_imports(parsed, import_map)
        elif lang == LanguageID.JAVA:
            self._parse_java_imports(parsed, import_map)
        elif lang == LanguageID.CSHARP:
            self._parse_csharp_imports(parsed, import_map)
        return import_map

    def _parse_python_imports(self, parsed: ParsedFile, module: str, import_map: LocalImportMap) -> None:
        src = parsed.source
        is_package_init = os.path.basename(parsed.path) == "__init__.py"
        for stmt in find_all(parsed.root_node, {"import_statement", "import_from_statement"}):
            if stmt.type == "import_statement":
                for name_node in stmt.children_by_field_name("name"):
                    self._handle_python_import_name(name_node, src, import_map, from_module=None)
            else:
                module_name_node = stmt.child_by_field_name("module_name")
                base_module = (
                    self._python_module_ref_text(module_name_node, src, module, is_package_init)
                    if module_name_node is not None
                    else module
                )
                # `from .x import *` - tree-sitter-python gives this its own
                # distinct `wildcard_import` child, *not* bound to the
                # "name" field the way every other imported name is, so
                # `children_by_field_name("name")` below never sees it at
                # all: previously silently unhandled in its entirety
                # (Issues #6/#7's barrel-file gap), not merely imprecise.
                if any(c.type == "wildcard_import" for c in stmt.children):
                    import_map.add_wildcard(base_module)
                    continue
                for name_node in stmt.children_by_field_name("name"):
                    self._handle_python_import_name(name_node, src, import_map, from_module=base_module)

    def _handle_python_import_name(self, name_node: Node, src: bytes, import_map: LocalImportMap, from_module: str | None) -> None:
        if name_node.type == "aliased_import":
            target_node = name_node.child_by_field_name("name")
            alias_node = name_node.child_by_field_name("alias")
            target_text = node_text(target_node, src)
            alias_text = node_text(alias_node, src)
            qualified = f"{from_module}.{target_text}" if from_module else self._absolute_python_module(target_text)
            import_map.add(alias_text, qualified)
        else:  # dotted_name
            text = node_text(name_node, src)
            if from_module is None:
                root = text.split(".")[0]
                # `import shelf.core` binds `shelf`; rebind it to the repository's module only when the whole dotted
                # name resolves there (a namespace shared with a third-party package, such as poetry's `src/poetry`
                # and the external `poetry.core`, must not pull the external part inside)
                full = self._absolute_python_module(text)
                import_map.add(root, full[: len(full) - len(text)] + root if full != text else root)
            else:
                import_map.add(text, f"{from_module}.{text}")

    def _python_module_ref_text(self, node: Node, src: bytes, current_module: str, is_package_init: bool = False) -> str:
        if node.type == "relative_import":
            dots = 0
            suffix: str | None = None
            for child in node.children:
                if child.type == "import_prefix":
                    dots = node_text(child, src).count(".")
                elif child.type == "dotted_name":
                    suffix = node_text(child, src)
            return self._resolve_relative_module(current_module, dots, suffix, is_package_init)
        return self._absolute_python_module(node_text(node, src))

    def _absolute_python_module(self, text: str) -> str:
        """An absolute import of the repository's own package, when the package is not at the repository root
        (`src/shelf` imported as `shelf`), mapped onto PRISM's module name (`src.shelf`); anything else unchanged.
        K4 (`harness/experiments/r4/K4_DIAGNOSIS.md`); the safeguards are `ImportRoots`'s."""
        from prism.graph.import_roots import ImportRoots
        files = [f for f in self._parsed_files if f.endswith((".py", ".pyi"))]
        if getattr(self, "_import_roots_key", None) != len(files):
            self._import_roots = ImportRoots(self.repo_root, files)
            self._import_roots_key = len(files)
        return self._import_roots.resolve(text)

    @staticmethod
    def _resolve_relative_module(current_module: str, dots: int, suffix: str | None, is_package_init: bool = False) -> str:
        """A single dot (`from . import x` / `from .sibling import y`)
        means "within my own containing package" - which package that is
        depends on whether `current_module` is a *plain* module file
        (`app/order_service.py` -> module `"app.order_service"`, whose
        containing package is `"app"`, found by dropping its own last
        component) or a package's own `__init__.py` (`app/__init__.py` ->
        module `"app"` - already exactly its containing package, nothing
        to drop, since `path_to_module` already strips the `__init__`
        segment). Treating the two the same way (unconditionally dropping
        the last component) previously resolved `app/__init__.py`'s own
        `from .order_service import OrderService` to bare `"order_service"`
        instead of `"app.order_service"` - stripping one package level too
        many - which broke every barrel-file re-export
        (`ExportRegistry`/Issues #6-#7) rooted at a package's own
        `__init__.py`, the single most common place that idiom appears.
        """
        parts = current_module.split(".") if current_module else []
        package_parts = parts if is_package_init else parts[:-1]
        levels_up = max(dots - 1, 0)
        if levels_up:
            package_parts = package_parts[: max(len(package_parts) - levels_up, 0)]
        base = ".".join(package_parts)
        if suffix:
            return f"{base}.{suffix}" if base else suffix
        return base

    # -- Barrel-file / re-export registration (Issues #6/#7) ------------- #
    def _register_exports(self, parsed: ParsedFile, module: str, import_map: LocalImportMap) -> None:
        """Populate `self.export_registry` with everything `module` makes
        available to a *consumer* importing from it - distinct from
        `import_map` itself, which only ever represents what's usable
        *inside* this one file.

        Python has no import/export distinction at all: any name bound at
        module scope - imported or not - is a real attribute of that
        module (`from .order_service import OrderService` inside
        `app/__init__.py` really does make `app.OrderService` valid,
        exactly the barrel-file idiom this exists to resolve), so
        `import_map.aliases` (already exactly that set) is registered
        directly. JS/TS draw a sharp line a plain `import` does *not*
        cross - only an explicit `export { x } from './y'` / `export *
        from './y'` re-export statement makes `x` visible to another
        module through this one - so those get their own, separate scan
        (`_parse_js_reexports`) rather than reusing `import_map.aliases`.
        """
        lang = parsed.language_id
        if lang == LanguageID.PYTHON:
            for local_name, target in import_map.aliases.items():
                if "." not in target:
                    continue
                origin_module, origin_name = target.rsplit(".", 1)
                self.export_registry.add_explicit(module, local_name, origin_module, origin_name)
            for wildcard in import_map.wildcard_targets:
                self.export_registry.add_wildcard(module, wildcard)
            self._parse_python_all(parsed, module)
        elif lang in (LanguageID.JAVASCRIPT, LanguageID.TYPESCRIPT, LanguageID.TSX):
            self._parse_js_reexports(parsed, module)

    def _parse_python_all(self, parsed: ParsedFile, module: str) -> None:
        """`__all__ = [...]`/`(...)` at module scope (Issue #6.3): a
        statically-literal list/tuple of string constants is honored as a
        strict whitelist for `from module import *`; anything else
        (`__all__.extend(...)`, `__all__ += [...]`, a comprehension, a
        name computed at runtime) sets `PARTIAL_EXPORT_MAP` instead,
        falling back to "any public (non-underscore) name" - this pass
        cannot determine the true dynamic whitelist statically, and
        silently treating an unrecognized shape as an *empty* whitelist
        would be strictly worse (it would hide every wildcard-exported
        name, not just the dynamically-computed ones).
        """
        assign_type = ASSIGNMENT_NODE_TYPE.get(LanguageID.PYTHON)
        for assign in self._direct_assignments(parsed.root_node, assign_type):
            target = assign.child_by_field_name("left")
            if target is None or target.type != "identifier" or node_text(target, parsed.source) != "__all__":
                continue
            value = assign.child_by_field_name("right")
            names = self._python_literal_string_list(value, parsed.source)
            if names is not None:
                self.export_registry.set_all_whitelist(module, frozenset(names))
            else:
                self.export_registry.mark_partial_export(module)
            return
        # `__all__.extend(...)` / `__all__ += [...]` - an augmented
        # assignment or a call whose receiver is `__all__`, appearing
        # anywhere at module scope (not necessarily the first binding) -
        # any such mutation after an initial literal assignment makes the
        # final whitelist no longer purely static.
        for node in parsed.root_node.children:
            text = node_text(node, parsed.source)
            if "__all__" in text and ("+=" in text or ".extend(" in text or ".append(" in text):
                self.export_registry.mark_partial_export(module)
                return

    @staticmethod
    def _python_literal_string_list(node: Node | None, source: bytes) -> list[str] | None:
        if node is None or node.type not in ("list", "tuple"):
            return None
        names: list[str] = []
        for child in node.named_children:
            if child.type != "string":
                return None
            text = node_text(child, source)
            # Strip the outer quote characters (tree-sitter-python's
            # `string` node includes them) - a plain single/double-quoted
            # literal only; an f-string or one containing an `escape_sequence`
            # sub-node is conservatively treated as non-literal.
            if any(c.type not in ("string_start", "string_content", "string_end") for c in child.children):
                return None
            inner = "".join(node_text(c, source) for c in child.children if c.type == "string_content")
            names.append(inner)
        return names

    def _parse_js_reexports(self, parsed: ParsedFile, module: str) -> None:
        """`export { x [as y] } from './z'` (named re-export) and
        `export * from './z'` (wildcard re-export) - genuinely distinct
        node shapes from a plain `import_statement`
        (`export_statement` with a `source` field), and entirely
        unhandled before this (Issues #6/#7's TS/JS barrel-file gap).
        `export * as ns from './z'` (a *namespace* re-export, binding a
        single object `ns` rather than re-exporting each name directly) is
        a structurally different idiom - out of scope here, not silently
        folded into the wildcard case it only superficially resembles.
        """
        src = parsed.source
        for stmt in find_all(parsed.root_node, {"export_statement"}):
            source_node = stmt.child_by_field_name("source")
            if source_node is None:
                continue
            specifier = node_text(source_node, src).strip("'\"")
            module_ref = self._resolve_js_specifier(specifier, parsed.path, module)

            export_clause = next((c for c in stmt.children if c.type == "export_clause"), None)
            if export_clause is not None:
                for spec in find_all(export_clause, {"export_specifier"}):
                    name_node = spec.child_by_field_name("name")
                    alias_node = spec.child_by_field_name("alias")
                    if name_node is None:
                        continue
                    origin_name = node_text(name_node, src)
                    exported_name = node_text(alias_node, src) if alias_node is not None else origin_name
                    self.export_registry.add_explicit(module, exported_name, module_ref, origin_name)
                continue

            # A bare `*` child (not wrapped in `namespace_export`, which
            # covers `export * as ns from ...` instead) is the wildcard
            # re-export form.
            if any(c.type == "*" for c in stmt.children):
                self.export_registry.add_wildcard(module, module_ref)

    def _parse_js_imports(self, parsed: ParsedFile, module: str, import_map: LocalImportMap) -> None:
        src = parsed.source
        for stmt in find_all(parsed.root_node, {"import_statement"}):
            source_node = stmt.child_by_field_name("source")
            if source_node is None:
                continue
            specifier = node_text(source_node, src).strip("'\"")
            module_ref = self._resolve_js_specifier(specifier, parsed.path, module)
            for spec in find_all(stmt, {"import_specifier"}):
                name_node = spec.child_by_field_name("name")
                alias_node = spec.child_by_field_name("alias")
                if name_node is None:
                    continue
                imported_name = node_text(name_node, src)
                local_name = node_text(alias_node, src) if alias_node is not None else imported_name
                # Deliberately *not* guarded against an empty `module_ref`
                # (a root-level barrel/index file, now reachable since
                # `path_to_module` strips `index` there too) the way
                # Python's own `_handle_python_import_name` guards its
                # analogous root-`__init__.py` case: `_register_
                # definition`'s own `qualified_name = f"{module}.{name}"`
                # is *equally* unguarded, so a root-level symbol's real
                # registered name already has this same leading dot - the
                # two sides match either way, and a *re-exported* (not
                # directly defined) name's leading-dot guess is exactly
                # what `_resolve_reference_chain`'s barrel-fallback below
                # needs to `rsplit(".", 1)` into `("", name)` and try
                # `resolve_export("", name, ...)` - a guard here would
                # collapse that into a bare, unsplittable name instead
                # (confirmed directly: broke `test_ts_barrel_named_
                # reexport_resolves` when tried).
                import_map.add(local_name, f"{module_ref}.{imported_name}")
            for ns in find_all(stmt, {"namespace_import"}):
                alias_node = None
                for c in ns.children:
                    if c.type == "identifier":
                        alias_node = c
                if alias_node is not None:
                    import_map.add(node_text(alias_node, src), module_ref)
            for c in stmt.children:
                if c.type == "import_clause":
                    for cc in c.children:
                        if cc.type == "identifier":
                            import_map.add(node_text(cc, src), f"{module_ref}.default")

    def _parse_js_requires(self, parsed: ParsedFile, module: str, import_map: LocalImportMap) -> None:
        """CommonJS `require(...)` extraction (`feature/commonjs-
        require-resolution`) - funnels straight into the same `import_
        map` ES `import` statements already use (`_parse_js_imports`
        above), so downstream call-graph resolution, Phase C candidate-
        manifest generation, and `TypeScriptSourceLocator` treat a
        CommonJS binding identically to an ES one, with no special-
        casing anywhere downstream. A pure, generic tree-sitter
        `call_expression` walk - no package-name awareness of any kind,
        confirmed against `lodash`-, `rxjs`-, and Express's own real
        `require()` call sites alike, not tuned to one repo's shape.

        Five real binding shapes (Node's own `require()` idiom, not an
        Express-specific list), each mapped onto the exact same
        `import_map.add(local_name, target)` sink `_parse_js_imports`
        already uses for the structurally equivalent ES form:

          1. Side-effect only (`require('pkg');`, a bare top-level
             `expression_statement`) - no local binding is introduced
             at all (nothing is assigned), so nothing is added.
          2. Default/namespace (`var x = require('pkg')`) - `x` is
             bound to the *whole* required value, bound bare
             (`import_map.add(name, module_ref)`, no synthetic suffix)
             - the exact same shape ES's own `namespace_import` handling
             above already uses for `import * as x from 'y'`. Binding
             it bare, not under a synthetic `.default` leaf, matters for
             a reason beyond cosmetics: this same `import_map` entry is
             also what the ordinary in-repo call resolver (Pass 2)
             consults for a *relative* require used as a 2-segment
             member-access call (`const utils = require('./utils');
             utils.helper()`) - a synthetic suffix baked in here would
             make that resolve to a real-looking but wrong target
             (`utils.default.helper`, confirmed live, instead of the
             real `utils.helper`), since Pass 2's own resolution is a
             plain `f"{resolved}.{member}"` concatenation with no
             knowledge of any suffix convention. The one real problem a
             *bare* namespace binding does still have - a later bare
             call directly on the required value itself (`x(...)`,
             treating the whole module as callable, not a member access
             on it) needs the file's own real primary export, and a
             local alias chosen at the call site is not reliably that
             export's own real name (confirmed live: real `path-to-
             regexp` binds under the Express call site's own local
             alias `pathRegexp`, but the function itself is declared
             `pathToRegexp` internally) - is fixed at its one real
             consumer instead (`PrismEngine.build_external_candidate_
             manifest`'s own bare-call path, `src/prism/engine.py`),
             not by corrupting this shared binding for every consumer.
          3. Destructuring (`const { a, b } = require('pkg')`) - each
             `shorthand_property_identifier_pattern` binds a real named
             export under its own name, identically to an ES named
             import.
          4. Aliased destructuring (`const { a: localA } = require(
             'pkg')`) - each `pair_pattern`'s own `key`/`value` fields
             give the real export name and its local alias separately,
             identically to ES's `import { a as b }`.
          5. Property access (`const fn = require('pkg').fn`) - the
             `member_expression`'s own `property` field names the real
             export directly, identically to a named import - no
             `.default` indirection needed here, since the real export
             name is already known from the source text itself.

        Gracefully ignores a dynamic/computed require (`require(
        someVar)`, `require(fn())`, `require('a' + 'b')`) - the
        argument must be a real, single, static `string` literal node
        (never a `template_string`, which is a distinct tree-sitter
        node type this check already excludes by construction), exactly
        the same "never guess" discipline `_parse_js_reexports`/
        `_parse_js_imports` already apply to their own `source` field.
        """
        src = parsed.source
        for call in find_all(parsed.root_node, {"call_expression"}):
            callee = call.child_by_field_name("function")
            if callee is None or callee.type != "identifier" or node_text(callee, src) != "require":
                continue
            args = call.child_by_field_name("arguments")
            if args is None:
                continue
            arg_nodes = args.named_children
            if len(arg_nodes) != 1 or arg_nodes[0].type != "string":
                continue
            specifier = node_text(arg_nodes[0], src).strip("'\"`")
            module_ref = self._resolve_js_specifier(specifier, parsed.path, module)

            parent = call.parent
            if parent is None or parent.type == "expression_statement":
                continue  # side-effect only - no local binding introduced

            if parent.type == "member_expression" and parent.child_by_field_name("object") == call:
                # `const fn = require('pkg').fn;` - property access
                prop_node = parent.child_by_field_name("property")
                grandparent = parent.parent
                if prop_node is None or grandparent is None or grandparent.type != "variable_declarator":
                    continue
                name_node = grandparent.child_by_field_name("name")
                if name_node is not None and name_node.type == "identifier":
                    import_map.add(node_text(name_node, src), f"{module_ref}.{node_text(prop_node, src)}")
                continue

            if parent.type != "variable_declarator" or parent.child_by_field_name("value") != call:
                continue  # require() used in a shape this leaf-only walk doesn't model - not guessed
            name_node = parent.child_by_field_name("name")
            if name_node is None:
                continue
            if name_node.type == "identifier":
                # `var x = require('pkg');` - default/namespace binding,
                # bound bare (no synthetic suffix) - see this method's
                # own docstring for why.
                import_map.add(node_text(name_node, src), module_ref)
            elif name_node.type == "object_pattern":
                for prop in name_node.named_children:
                    if prop.type == "shorthand_property_identifier_pattern":
                        local_name = node_text(prop, src)
                        import_map.add(local_name, f"{module_ref}.{local_name}")
                    elif prop.type == "pair_pattern":
                        key_node = prop.child_by_field_name("key")
                        value_node = prop.child_by_field_name("value")
                        if key_node is not None and value_node is not None and value_node.type == "identifier":
                            import_map.add(node_text(value_node, src), f"{module_ref}.{node_text(key_node, src)}")

    #: Checked in this order (a same-named `.ts` file always wins over a
    #: same-named `.js` one, matching `tsc`'s own module resolution -
    #: real for a mixed-source repo mid-migration from JS to TS, where
    #: both `foo.js` and `foo.ts` can genuinely coexist on disk).
    _JS_MODULE_RESOLUTION_EXTENSIONS = (".ts", ".tsx", ".js", ".jsx")

    def _resolve_js_specifier(self, specifier: str, file_path: str, current_module: str) -> str:
        if specifier.startswith("."):
            file_dir = os.path.dirname(file_path)
            joined = os.path.normpath(os.path.join(file_dir, specifier))
            return path_to_module(self._resolve_js_module_file(joined), self.repo_root)
        alias_module = self._resolve_ts_path_alias(specifier, file_path)
        if alias_module is not None:
            return alias_module
        return specifier.replace("/", ".")

    #: Category 8 (architectural audit): the two config filenames a real
    #: TS/JS toolchain reads path mappings from - `jsconfig.json` is
    #: `tsconfig.json`'s plain-JS-project equivalent (VS Code's own
    #: convention, `compilerOptions.paths` included), checked second so a
    #: project with both (rare, but not invalid) prefers the TS one.
    _TS_CONFIG_FILENAMES = ("tsconfig.json", "jsconfig.json")

    def _resolve_ts_path_alias(self, specifier: str, file_path: str) -> str | None:
        """Category 8: `compilerOptions.paths` resolution (`@/*` ->
        `src/*`, `~/*` -> `./*`, ...) for a non-relative specifier - tried
        *before* `_resolve_js_specifier`'s bare-npm-package fallback,
        since a matching alias unambiguously means "this is a local
        file", never a real installed package (Phase C's external-stub
        machinery must never be asked to `pip`/`npm`-style "locate" an
        `@/*` alias as if it were a real dependency).

        Returns `None` - never a guess - when no `tsconfig.json`/
        `jsconfig.json` covers `file_path`, when the one found declares
        no usable `paths` at all, or when `specifier` matches none of its
        patterns; `_resolve_js_specifier` falls through to the ordinary
        bare-specifier handling in every one of those cases, exactly as
        it did before this method existed.
        """
        config = self._ts_path_alias_config_for_file(file_path)
        if config is None:
            return None
        match = _best_ts_path_alias_match(specifier, config.paths)
        if match is None:
            return None
        pattern, matched_text = match
        candidates = _ts_path_alias_target_candidates(config.paths[pattern], matched_text, config.base_url)
        for candidate in candidates:
            # A `paths` target may already name a real extension of its
            # own (`"utils": ["src/utils/index.ts"]`, a real, common
            # tsconfig shape) - checked directly first, since
            # `_resolve_js_module_file` only ever *appends* an extension
            # and would otherwise look for the nonexistent
            # `src/utils/index.ts.ts`.
            if os.path.isfile(candidate):
                return path_to_module(candidate, self.repo_root)
            resolved = self._resolve_js_module_file(candidate)
            if resolved != candidate:  # a real file was found on disk
                return path_to_module(resolved, self.repo_root)
        # The alias pattern matched, but none of its targets exist on
        # disk (a stale alias, a not-yet-created file) - degrade the same
        # way an unresolved *relative* import already does (a synthetic
        # module name no real symbol will ever match) rather than falling
        # through to the bare-npm-package branch: matching an alias
        # pattern at all already settled "this was meant to be local".
        return path_to_module(candidates[0], self.repo_root)

    def _ts_path_alias_config_for_file(self, file_path: str) -> "_TsPathAliasConfig | None":
        """`file_path`'s nearest `tsconfig.json`/`jsconfig.json`, parsed
        and cached. Both cache levels are described on `__init__`'s own
        `_tsconfig_lookup_cache`/`_tsconfig_parse_cache` docstring (Scope
        2: workspace caching) - this method is their only caller, so a
        repeat call for any file under the same resolved config directory
        costs one dict lookup, never a second disk walk or JSON parse."""
        tsconfig_path = self._find_tsconfig_for_dir(os.path.dirname(file_path))
        if tsconfig_path is None:
            return None
        if tsconfig_path not in self._tsconfig_parse_cache:
            self._tsconfig_parse_cache[tsconfig_path] = _parse_ts_path_alias_config(tsconfig_path)
        return self._tsconfig_parse_cache[tsconfig_path]

    def _find_tsconfig_for_dir(self, start_dir: str) -> str | None:
        """Walks upward from `start_dir` to (and including) `self.
        repo_root` looking for the nearest `tsconfig.json`/`jsconfig.json`
        - "nearest wins", the same resolution order a real TS toolchain
        uses, so a monorepo package's own config correctly shadows one at
        the repo root for files under that package. Never walks above
        `repo_root` - Scope 1's "project/workspace root" is this
        pipeline's whole indexed universe; a config outside it is not
        this repo's own workspace config.
        """
        if start_dir in self._tsconfig_lookup_cache:
            return self._tsconfig_lookup_cache[start_dir]
        repo_root = os.path.normpath(self.repo_root)
        current = os.path.normpath(start_dir)
        found: str | None = None
        while True:
            for filename in self._TS_CONFIG_FILENAMES:
                candidate = os.path.join(current, filename)
                if os.path.isfile(candidate):
                    found = candidate
                    break
            if found is not None or current == repo_root:
                break
            parent = os.path.dirname(current)
            if parent == current:  # reached the filesystem root
                break
            current = parent
        self._tsconfig_lookup_cache[start_dir] = found
        return found

    def _resolve_js_module_file(self, joined_no_ext: str) -> str:
        """`joined_no_ext` is a specifier-derived path with no guaranteed
        real extension (`import x from './core'` never names one) -
        resolves it against the real files on disk the same way a real
        JS/TS toolchain's own module resolution would, so this lands on
        the *real* file `path_to_module` needs to compute the same
        module string `_register_exports`/Pass 1 already computed for
        that file's own registration.

        Two real shapes, tried in order: a direct file (`./utils` ->
        `utils.ts`), then - only if no direct file exists - a directory's
        own implicit `index` file (`./core` -> `core/index.ts`, the
        shape that exposed the `path_to_module` bug this resolves
        alongside: unresolved here, `path_to_module("core", ...)` would
        never see an `index` segment to strip in the first place, no
        matter what that function does).

        An explicit `'./index'` specifier (naming the index file itself,
        rather than relying on directory-implied resolution) already
        resolves correctly through the first branch alone (`index` +
        `.ts` is a direct file) - both spellings of the same real file
        land on the exact same path here, so `path_to_module` strips
        `index` identically for either one downstream.

        Falls back to the bare, unresolved path when nothing on disk
        matches (a broken import, or - since Category 8 - a `tsconfig.json`
        `paths` alias whose target file doesn't actually exist yet) -
        exactly today's existing behavior, a synthetic module name no real
        symbol will ever match, never a crash. `_resolve_ts_path_alias`
        (Category 8) is this method's other caller, alongside `_resolve_
        js_specifier`'s own relative-import branch - both feed it a
        resolved, no-extension candidate path and rely on this exact
        "unchanged means not found" contract to tell a real hit from a
        miss.
        """
        for ext in self._JS_MODULE_RESOLUTION_EXTENSIONS:
            candidate = joined_no_ext + ext
            if os.path.isfile(candidate):
                return candidate
        if os.path.isdir(joined_no_ext):
            for ext in self._JS_MODULE_RESOLUTION_EXTENSIONS:
                candidate = os.path.join(joined_no_ext, "index" + ext)
                if os.path.isfile(candidate):
                    return candidate
        return joined_no_ext

    def _parse_go_imports(self, parsed: ParsedFile, import_map: LocalImportMap) -> None:
        src = parsed.source
        for spec in find_all(parsed.root_node, {"import_spec"}):
            path_node = None
            alias_node = spec.child_by_field_name("name")
            for c in spec.children:
                if c.type == "interpreted_string_literal":
                    path_node = c
            if path_node is None:
                continue
            import_path = node_text(path_node, src).strip('"')
            default_alias = import_path.rsplit("/", 1)[-1]
            alias = node_text(alias_node, src) if alias_node is not None else default_alias
            import_map.add(alias, import_path.replace("/", "."))

    def _parse_java_imports(self, parsed: ParsedFile, import_map: LocalImportMap) -> None:
        """`import com.example.models.User;` binds the simple name `User`
        directly (Rule B); `import com.example.models.*;` brings the whole
        package into scope as a wildcard fallback (Rule D-adjacent) - see
        `_resolve_reference_chain`. `import static ...` is left unresolved
        (a static-member import binds a *member* name, not a class one -
        out of scope for this pass, which only ever binds class-shaped
        names).
        """
        src = parsed.source
        for stmt in find_all(parsed.root_node, {"import_declaration"}):
            if any(c.type == "static" for c in stmt.children):
                continue
            is_wildcard = any(c.type == "asterisk" for c in stmt.children)
            scoped = next((c for c in stmt.children if c.type in ("scoped_identifier", "identifier")), None)
            if scoped is None:
                continue
            text = node_text(scoped, src)
            if is_wildcard:
                import_map.add_wildcard(text)
            else:
                import_map.add(text.rsplit(".", 1)[-1], text)

    def _parse_csharp_imports(self, parsed: ParsedFile, import_map: LocalImportMap) -> None:
        """Every `using App.Models;` imports the whole namespace's members
        into scope - C# has no separate per-class `import`/wildcard
        distinction the way Java does, so this always adds a wildcard
        target, never a single bound name. `using X = Y;` (an alias
        directive) and `using static X;` are left unresolved.
        """
        src = parsed.source
        for stmt in find_all(parsed.root_node, {"using_directive"}):
            if any(c.type in ("=", "static") for c in stmt.children):
                continue
            target = next((c for c in stmt.children if c.type in ("qualified_name", "identifier")), None)
            if target is None:
                continue
            import_map.add_wildcard(node_text(target, src))

    # -- Instance bindings (Python only) --------------------------------- #
    def _resolve_reference_chain(self, segments: list[str] | None, module: str, import_map: LocalImportMap) -> str | None:
        if not segments:
            return None
        root, *rest = segments
        from_import = import_map.resolve(root)
        resolved_root = from_import
        if resolved_root is None:
            # Rule D: a bare name defined in the caller's own module - for
            # Java/C#, `module` is the file's declared package/namespace
            # (see `_module_for_file`), not a per-file path, so this alone
            # already covers same-package/namespace implicit visibility
            # (every file in the package shares the same `module` string).
            resolved_root = self.symbol_table.resolve_in_module(module, root)
        if resolved_root is None:
            # Java `import pkg.*;` / any C# `using Namespace;` - try each
            # wildcard-imported package/namespace as its own same-module
            # lookup, in declared order.
            for wildcard in import_map.wildcard_targets:
                resolved_root = self.symbol_table.resolve_in_module(wildcard, root)
                if resolved_root is not None:
                    break
        if resolved_root is None:
            return None
        target = ".".join([resolved_root, *rest]) if rest else resolved_root

        # Barrel-file / re-export fallback (Issues #6/#7): `root` was
        # imported (`from_import` is not None), but the naive
        # `<from_module>.<imported_name>` target this import statement's
        # own text implies isn't a symbol Pass 1 actually registered -
        # most likely because `root` is really defined somewhere *else*
        # and merely re-exported from `from_import`'s module through a
        # barrel/index file. Chase the real origin through the export
        # registry rather than returning (or falling through to) a
        # phantom target.
        if from_import is not None and target not in self.symbol_table and "." in from_import:
            origin_module, origin_name = from_import.rsplit(".", 1)
            resolved = resolve_export(origin_module, origin_name, self.export_registry, self.symbol_table)
            if resolved is not None:
                return ".".join([resolved, *rest]) if rest else resolved

        # Phase I: a second, structurally distinct barrel case the fix
        # above doesn't cover - `root` resolved correctly as a *package*
        # (`from django import forms` -> `resolved_root = "django.forms"`,
        # a real module, not a re-exported symbol), but the attribute
        # accessed on it (`forms.DateField`) is only reachable through
        # that package's own `__init__.py` re-exporting it (`from
        # django.forms.fields import *`) - `DateField`'s real qualified
        # name is `django.forms.fields.DateField`, never `django.forms.
        # DateField` itself. Confirmed as a real, repo-wide gap: this
        # exact shape (`<package>.<ReExportedClass>()`) is Django's own
        # single most common way of constructing a forms.Field subclass,
        # and every such call site previously left its receiver variable
        # completely unbound (the instantiation target itself was never
        # found in `symbol_table`), so downstream method calls on it
        # (`f.clean(...)`) had no known type to resolve against at all.
        # `resolved_root` is itself the "module" `resolve_export` needs
        # here - a different call shape from the block above (which
        # checks whether `from_import`'s own *containing* module
        # re-exports `from_import`'s trailing segment as a symbol), not
        # a broadening of it.
        if rest and target not in self.symbol_table:
            resolved_attr = resolve_export(resolved_root, rest[0], self.export_registry, self.symbol_table)
            if resolved_attr is not None:
                return ".".join([resolved_attr, *rest[1:]]) if len(rest) > 1 else resolved_attr
            # `import sqlalchemy.orm` + `sqlalchemy.orm.Session()`: the
            # re-exporting package is a deeper prefix of the chain - try
            # each (longest first) as the module re-exporting the next name.
            for k in range(len(rest) - 1, 0, -1):
                resolved_attr = resolve_export(
                    ".".join([resolved_root, *rest[:k]]), rest[k], self.export_registry, self.symbol_table
                )
                if resolved_attr is not None:
                    return ".".join([resolved_attr, *rest[k + 1:]])

        return target

    def _build_class_instance_map(
        self, enclosing_class: str, parsed: ParsedFile, module: str, import_map: LocalImportMap
    ) -> InstanceTypeMap:
        instance_map = InstanceTypeMap()
        assign_type = ASSIGNMENT_NODE_TYPE.get(parsed.language_id)
        if assign_type is None:
            return instance_map
        self_tokens = SELF_TOKEN_TEXT[parsed.language_id]
        if parsed.language_id == LanguageID.PYTHON:
            self._bind_python_class_level_annotations(enclosing_class, parsed, module, import_map, instance_map)
        for method_qname in self._methods_by_class.get(enclosing_class, []):
            method_node = self._def_nodes.get(method_qname)
            if method_node is None:
                continue
            for assign in iter_scoped_nodes(method_node, {assign_type}, parsed.language_id):
                target = assign.child_by_field_name("left")
                if target is None:
                    continue
                target_segments = flatten_reference_chain(target, parsed.source, parsed.language_id)
                if not target_segments or len(target_segments) != 2 or target_segments[0] not in self_tokens:
                    continue
                value = assign.child_by_field_name("right")
                annotation = assign.child_by_field_name("type") if parsed.language_id == LanguageID.PYTHON else None
                if annotation is not None:
                    # `self.attr: T` / `self.attr: Optional[T] = None`: the
                    # annotation types the attribute (see the shared helper
                    # for the unwrapped forms).
                    ann = self._python_annotation_type(annotation, module, import_map, parsed.source)
                    if self._bind_annotated_value(
                        instance_map, ".".join(target_segments), ann, value, parsed.source, module, import_map
                    ):
                        continue
                inferred_attr = False
                if value is not None:
                    ctor_segments = _constructor_call_segments(value, parsed.language_id, parsed.source)
                    if ctor_segments is None:
                        if _is_builtin_container_expr(value, parsed.language_id, parsed.source):
                            instance_map.bind_builtin(".".join(target_segments))
                        continue
                    resolved_class = self._resolve_reference_chain(ctor_segments, module, import_map)
                    if not self._is_known_class(resolved_class) and not _is_builtin_container_expr(
                        value, parsed.language_id, parsed.source
                    ):
                        # `self.queryset = self.get_queryset()`: a call whose
                        # return class is inferable.
                        inferred_attr = True
                        resolved_class = self._expr_class(value, _ExprContext(
                            module, import_map, enclosing_class, parsed.language_id, parsed.source, method_node
                        ))
                    if not self._is_known_class(resolved_class) and _is_builtin_container_expr(
                        value, parsed.language_id, parsed.source
                    ):
                        instance_map.bind_builtin(".".join(target_segments))
                        continue
                else:
                    # A bare annotated attribute (`self.attr: T`) is handled
                    # above; one whose annotation names nothing indexed has
                    # nothing to bind.
                    continue
                if self._is_known_class(resolved_class):
                    instance_map.bind(".".join(target_segments), resolved_class, inferred=inferred_attr)
        return instance_map

    def _bind_python_class_level_annotations(
        self, enclosing_class: str, parsed: ParsedFile, module: str, import_map: LocalImportMap,
        instance_map: InstanceTypeMap,
    ) -> None:
        """Class-body annotations (`client: Optional[HttpClient] = None`,
        dataclass fields) type `self.<name>` in every method."""
        class_node = self._def_nodes.get(enclosing_class)
        body = class_node.child_by_field_name("body") if class_node is not None else None
        for statement in body.named_children if body is not None else ():
            if statement.type != "expression_statement" or not statement.named_children:
                continue
            assign = statement.named_children[0]
            target = assign.child_by_field_name("left") if assign.type == "assignment" else None
            annotation = assign.child_by_field_name("type") if target is not None else None
            if annotation is None or target.type != "identifier":
                continue
            ann = self._python_annotation_type(annotation, module, import_map, parsed.source)
            self._bind_annotated_value(
                instance_map, f"self.{node_text(target, parsed.source)}", ann,
                assign.child_by_field_name("right"), parsed.source, module, import_map,
            )

    def _is_opaque_type(self, qualified_name: str | None) -> bool:
        """A type or value defined only in compiled native code: one of
        `opaque_types`, a member of one, or anything under `opaque_prefixes`."""
        if not qualified_name or not (self.opaque_types or self.opaque_prefixes):
            return False
        return qualified_name in self.opaque_types or any(
            qualified_name.startswith(t + ".") for t in self.opaque_types
        ) or any(qualified_name == p or qualified_name.startswith(p + ".") for p in self.opaque_prefixes)

    def _opaque_call_result(
        self, segments: list[str], instance_map: InstanceTypeMap, module: str, import_map: LocalImportMap
    ) -> str | None:
        """The unknown value a call returns - `<type>.<method>()` for a method
        on an opaque-typed or proxy-derived receiver (`conn.cursor()`),
        `<name>()` for a native function or a call through a runtime proxy
        (`django.db.connection.cursor()`) - or `None`. Its own methods then
        link under it, and host builds turn those into OPAQUE / PROXY
        boundary nodes by the name's origin."""
        if not segments or not (self.opaque_types or self.opaque_prefixes or self.proxy_names):
            return None
        if len(segments) >= 2:
            receiver = instance_map.resolve(".".join(segments[:-1]))
            if receiver is not None:
                return f"{receiver}.{segments[-1]}()" if self._is_unknown_value(receiver) else None
        if instance_map.is_local(segments[0]):
            return None
        resolved = self._resolve_reference_chain(segments, module, import_map)
        return f"{resolved}()" if self._is_unknown_value(resolved) else None

    def _is_unknown_value(self, name: str | None) -> bool:
        """Native (`_is_opaque_type`) or reached through a runtime proxy
        (`proxy_names`): what calls on it do is decided outside Python
        source or at run time."""
        if not name:
            return False
        return self._is_opaque_type(name) or any(name == p or name.startswith(p + ".") for p in self.proxy_names)

    def _unknown_chain_target(
        self, call_node: Node, lang: str, source: bytes, module: str, import_map: LocalImportMap,
        instance_map: InstanceTypeMap, _depth: int = 0,
    ) -> str | None:
        """`<call>(...).<method>(...)` whose inner call returns an unknown
        value (`django.db.connection.cursor().execute(...)`):
        `<value>.<method>`. Nested chains are followed a few levels."""
        func = call_node.child_by_field_name("function")
        if _depth > 3 or func is None or func.type != ATTRIBUTE_NODE_TYPE.get(lang):
            return None
        obj = func.child_by_field_name(ATTR_OBJECT_FIELD[lang])
        prop = func.child_by_field_name(ATTR_PROPERTY_FIELD[lang])
        if obj is None or prop is None or obj.type != CALL_NODE_TYPE.get(lang):
            return None
        inner = call_callee_segments(obj, source, lang)
        if inner:
            value = self._opaque_call_result(inner, instance_map, module, import_map)
        else:
            receiver = self._unknown_chain_target(obj, lang, source, module, import_map, instance_map, _depth + 1)
            value = f"{receiver}()" if receiver is not None else None
        return f"{value}.{node_text(prop, source)}" if value is not None else None

    def _is_known_class(self, qualified_name: str | None) -> bool:
        if not qualified_name:
            return False
        symbol = self.symbol_table.get(qualified_name)
        return symbol is not None and symbol.kind == "class"

    def _is_known_type(self, qualified_name: str | None) -> bool:
        """Item 17: like `_is_known_class`, but also accepts
        `kind="interface"` - used specifically by `_link_ts_heritage`'s
        target-existence check, since both a class's `extends`/
        `implements` clause and an interface's own `extends` clause can
        legitimately name either a class or another interface. Kept
        separate from `_is_known_class` (not widened in place) so every
        other, non-TS-heritage caller of that check keeps its existing,
        narrower "class" semantics unchanged.
        """
        if not qualified_name:
            return False
        symbol = self.symbol_table.get(qualified_name)
        return symbol is not None and symbol.kind in ("class", "interface")

    def _resolve_go_type_name(self, local_module: str, type_name: str) -> str | None:
        """Item 5 follow-through (second post-implementation audit):
        resolves a bare Go type name (a struct-embedding field, a
        parameter type, a `:=` composite-literal type) to its real
        qualified class - trying the same-file-derived module first
        (`f"{local_module}.{type_name}"`, cheap and unambiguous when it
        hits), then falling back to a repo-wide search by simple name.

        The fallback exists because of a real, structural fact about how
        this builder derives Go "modules": `_module_for_file` names a Go
        module after the *file's own path* (`path_to_module`), not its
        `package` declaration - correct for Python's real per-file
        module semantics, but Go packages routinely span many files in
        one directory (`gin.go` and `routergroup.go` are both `package
        gin`, yet register as modules `"gin"` and `"routergroup"`
        respectively - confirmed directly: real gin-gonic/gin's own
        `Engine` embeds `RouterGroup` from a different file in the same
        package, and the naive same-module lookup alone never finds it).
        Reworking Go's module derivation to be package-based instead
        (matching Java/C#'s already-different treatment) would be a much
        larger, riskier change than this fallback - out of scope here.

        Like `_go_unique_receiver_for_method`, only ever returns a
        result when the repo-wide search finds *exactly one* same-named
        Go class - a genuine cross-package name collision (rare, but
        real) is left unresolved rather than guessed.
        """
        same_module = f"{local_module}.{type_name}"
        if self._is_known_class(same_module):
            return same_module
        registry = self._go_class_registry()
        candidates = registry.get(type_name)
        if candidates is not None and len(candidates) == 1:
            return candidates[0]
        return None

    def _go_class_registry(self) -> dict[str, list[str]]:
        """Simple Go struct/class name -> every qualified class of that
        name anywhere in the repo - the type-level counterpart to
        `_go_method_registry`, backing `_resolve_go_type_name`'s
        cross-file fallback. Built once, lazily, and cached - Item 14:
        double-checked against `_lazy_cache_lock`, same as `calls_graph`.
        """
        if self._go_class_registry_cache is None:
            with self._lazy_cache_lock:
                if self._go_class_registry_cache is None:
                    registry: dict[str, list[str]] = {}
                    for symbol in self.symbol_table:
                        if symbol.kind == "class" and symbol.language_id == LanguageID.GO:
                            simple_name = symbol.qualified_name.rsplit(".", 1)[-1]
                            registry.setdefault(simple_name, []).append(symbol.qualified_name)
                    self._go_class_registry_cache = registry
        return self._go_class_registry_cache

    # -- EXTENDS / IMPLEMENTS ---------------------------------------------- #
    def _link_class_relations(self, class_qnames: list[str], parsed: ParsedFile, module: str, import_map: LocalImportMap) -> None:
        """`class Foo(Base): ...` / `class Foo extends Base implements
        I: ...` - real, verified for Python (a `superclasses` field holding
        an `argument_list`, `metaclass=`-shaped keyword arguments filtered
        out) and JS/TS (a `class_heritage` node holding separate
        `extends_clause`/`implements_clause` children - JS's grammar never
        produces an `implements_clause` at all, so that half degrades
        cleanly to "no interfaces" there rather than needing its own
        branch). Not implemented for Go (which has no EXTENDS/IMPLEMENTS
        syntax at all - see `_link_go_embeds` for its real mechanism,
        struct embedding, a distinct relation: `EMBEDS`, Item 5) or
        Java/C# - out of scope for this pass, not silently claimed.
        """
        lang = parsed.language_id
        if lang not in (LanguageID.PYTHON, LanguageID.JAVASCRIPT, LanguageID.TYPESCRIPT, LanguageID.TSX):
            return
        for class_qname in class_qnames:
            class_node = self._def_nodes.get(class_qname)
            if class_node is None:
                continue
            if lang == LanguageID.PYTHON:
                self._link_python_bases(class_qname, class_node, parsed, module, import_map)
            else:
                self._link_ts_heritage(class_qname, class_node, parsed, module, import_map)

    def _link_go_embeds(self, class_qnames: list[str], parsed: ParsedFile, module: str) -> None:
        """Item 5 (second post-implementation audit): Go achieves
        composition/"inheritance" via anonymous struct embedding
        (`type Engine struct { RouterGroup; ... }`), not EXTENDS/
        IMPLEMENTS syntax - a genuinely different relation
        (`EMBEDS`), same structural edge weight as EXTENDS
        (`RELATION_STRUCTURAL_WEIGHT["EMBEDS"] = 0.85` in
        `prism.slicer.distance`) since both represent the same kind of
        "this node's own methods aren't the whole story" traversal need.
        An embedded field is a `field_declaration` with no `name` field
        (Go's grammar - a named field always has one, an anonymous/
        embedded one never does) whose `type` field is a bare
        `type_identifier` (same-package - `pkg.Other`-shaped cross-
        package embeds are out of scope, same boundary every other
        same-package-only Go resolution in this class already has) or a
        pointer to one (`*Pool` - `type` already unwraps this in Go's
        grammar, unlike a parameter's `pointer_type` wrapper, confirmed
        directly).
        """
        if parsed.language_id != LanguageID.GO:
            return
        for class_qname in class_qnames:
            type_spec = self._def_nodes.get(class_qname)
            if type_spec is None:
                continue
            struct_type = type_spec.child_by_field_name("type")
            if struct_type is None or struct_type.type != "struct_type":
                continue
            # `field_declaration_list` has no field name of its own on
            # `struct_type` (confirmed directly - just a positional
            # child, unlike e.g. `type_spec`'s own "type"/"name" fields).
            field_list = next((c for c in struct_type.children if c.type == "field_declaration_list"), None)
            if field_list is None:
                continue
            for field_decl in field_list.named_children:
                if field_decl.type != "field_declaration" or field_decl.child_by_field_name("name") is not None:
                    continue
                embedded_type = _go_type_identifier_text(field_decl.child_by_field_name("type"), parsed.source)
                if embedded_type is None:
                    continue
                target = self._resolve_go_type_name(module, embedded_type)
                if target is not None:
                    self._add_relation_edge(class_qname, target, "EMBEDS")

    def _link_python_bases(self, class_qname: str, class_node: Node, parsed: ParsedFile, module: str, import_map: LocalImportMap) -> None:
        superclasses = class_node.child_by_field_name("superclasses")
        if superclasses is None:
            return
        for child in superclasses.named_children:
            if child.type == "keyword_argument":  # `metaclass=Meta` - not a base class
                continue
            segments = flatten_reference_chain(child, parsed.source, LanguageID.PYTHON)
            if not segments:
                continue
            target = self._resolve_reference_chain(segments, module, import_map)
            if self._is_known_class(target):
                self._add_relation_edge(class_qname, target, "EXTENDS")
            elif self._is_repo_name(target) or (target is None and segments[0] not in _PY_BUILTIN_NAMES):
                # R7: a base the repository defines (or a name nothing binds) that did not resolve to a known class:
                # the class's inherited methods are unknown. Recorded as a discovery limit on the class node; an
                # external base (`typing.NamedTuple`, `Exception`) is not one: its methods are not the repository's.
                note = ".".join(segments)
                if class_qname in self.graph:
                    limits = self.graph.nodes[class_qname].setdefault("unresolved_bases", [])
                    if note not in limits:
                        limits.append(note)
            elif class_qname in self.graph:
                # R7: an external base (`Exception`, `http.client.HTTPConnection`): its methods are inherited from
                # outside the repository (recorded so `self.m()` keeps naming them as before)
                self.graph.nodes[class_qname]["external_bases"] = True

    def _is_repo_name(self, qualified_name: str | None) -> bool:
        """R7: whether a dotted name lies in a module this index holds (its own module or one of its packages)."""
        if not qualified_name:
            return False
        if self._repo_modules_cache is None:
            mods: set[str] = set()
            for symbol in self.symbol_table:
                parts = (symbol.module or "").split(".")
                mods.update(".".join(parts[:i]) for i in range(1, len(parts) + 1))
            self._repo_modules_cache = mods
        parts = qualified_name.split(".")
        return any(".".join(parts[:i]) in self._repo_modules_cache for i in range(len(parts) - 1, 0, -1))

    def _unresolved_base_of(self, class_qname: str) -> tuple[str, str] | None:
        """R7: the nearest class in `class_qname`'s known hierarchy that has an unresolved base, and that base."""
        for cls in (class_qname, *self._mro_ancestors(class_qname)):
            limits = self.graph.nodes[cls].get("unresolved_bases") if cls in self.graph else None
            if limits:
                return cls, limits[0]
        return None

    def _has_external_base(self, class_qname: str) -> bool:
        """R7: whether `class_qname` or a known ancestor has an external base (its methods may come from there)."""
        return any(cls in self.graph and self.graph.nodes[cls].get("external_bases")
                   for cls in (class_qname, *self._mro_ancestors(class_qname)))

    def _link_unresolved_self_call(self, caller_qname: str, call_node: Node, parsed: ParsedFile, module: str,
                                   import_map: LocalImportMap, segments: list[str]) -> None:
        """R7: `self.m()` where no class in the known hierarchy defines `m`. Never a confident edge to a guessed
        `Class.m` node (that made the real target miss the caller entirely). Instead:
        - each subclass that defines `m` is a possible target (Fix E: a hook the subclasses provide), as before;
        - if the hierarchy has an unresolved base, the method may come from it: same-named repository methods are
          linked as possible (TENTATIVE_CALL) with the reason recorded on the edge (`reason`), through the
          name-match fallback's own scoping rules (`_resolve_ambiguous_call`).
        Otherwise (every base resolved or external) nothing is linked: the method is external or does not exist."""
        cls, method = self._last_unresolved_self
        guessed = f"{cls}.{method}"
        for hook in self._subclass_definitions(cls, method):
            if hook != caller_qname and not self.graph.has_edge(caller_qname, hook):
                self.graph.add_edge(caller_qname, hook, relation="CALLS", kind="TENTATIVE_CALL", dispatch_of=guessed,
                                    reason="defined only in subclasses")
        limit = self._unresolved_base_of(cls)
        if limit is None:
            return
        before = set(self.graph.successors(caller_qname)) if caller_qname in self.graph else set()
        self._resolve_ambiguous_call(caller_qname, call_node, parsed, module, import_map, segments)
        for t in set(self.graph.successors(caller_qname)) - before:
            e = self.graph.get_edge_data(caller_qname, t)
            if e.get("relation") == "CALLS":
                e["kind"] = "TENTATIVE_CALL"
                e.setdefault("via", "name_match")
                e["reason"] = f"`{limit[0]}` has a base PRISM could not resolve (`{limit[1]}`)"

    def _link_ts_heritage(self, class_qname: str, class_node: Node, parsed: ParsedFile, module: str, import_map: LocalImportMap) -> None:
        # Item 17 (second post-implementation audit): a TS `interface`'s
        # own `extends` is a structurally different grammar shape from a
        # class's (`extends_type_clause`, not `class_heritage` ->
        # `extends_clause`/`implements_clause` - confirmed directly; a
        # class's own `implements OrderService` still goes through the
        # ordinary `class_heritage` path below unchanged, since it's the
        # implementing *class* being processed there, not the interface).
        if class_node.type == "interface_declaration":
            extends_clause = next((c for c in class_node.children if c.type == "extends_type_clause"), None)
            if extends_clause is None:
                return
            for type_node in extends_clause.named_children:
                self._link_ts_heritage_target(class_qname, type_node, parsed, module, import_map, "EXTENDS")
            return

        heritage = next((c for c in class_node.children if c.type == "class_heritage"), None)
        if heritage is None:
            return
        for clause in heritage.children:
            if clause.type == "extends_clause":
                relation = "EXTENDS"
            elif clause.type == "implements_clause":
                relation = "IMPLEMENTS"
            else:
                continue
            for name_node in clause.named_children:
                self._link_ts_heritage_target(class_qname, name_node, parsed, module, import_map, relation)

    def _link_ts_heritage_target(
        self, class_qname: str, type_node: Node, parsed: ParsedFile, module: str, import_map: LocalImportMap, relation: str
    ) -> None:
        # A generic type reference (`BaseService<Order>`) names its own
        # base type via a "name" field - flatten_reference_chain's
        # identifier/attribute-chain walk doesn't recognize
        # `generic_type` itself, so unwrap it first; a plain
        # (non-generic) reference is passed through unchanged.
        if type_node.type == "generic_type":
            name_node = type_node.child_by_field_name("name")
            if name_node is None:
                return
            type_node = name_node
        segments = flatten_reference_chain(type_node, parsed.source, parsed.language_id)
        if not segments:
            return
        target = self._resolve_reference_chain(segments, module, import_map)
        if self._is_known_type(target):
            self._add_relation_edge(class_qname, target, relation)

    def _add_relation_edge(self, source: str, target: str, relation: str) -> None:
        if target not in self.graph:
            self.graph.add_node(target, external=False)
        self.graph.add_edge(source, target, relation=relation)

    # -- OVERRIDES + Python C3-ish MRO (Issue #9) ------------------------- #
    def _subclass_definitions(self, class_qname: str, method: str) -> list[str]:
        """`Sub.<method>` for every transitive subclass of `class_qname`
        (over `EXTENDS` edges) that defines `method` itself."""
        found: list[str] = []
        seen = {class_qname}
        stack = [class_qname]
        while stack:
            cls = stack.pop()
            if cls not in self.graph:
                continue
            for sub_cls in self.graph.predecessors(cls):
                if sub_cls in seen or (self.graph.get_edge_data(sub_cls, cls) or {}).get("relation") != "EXTENDS":
                    continue
                seen.add(sub_cls)
                stack.append(sub_cls)
                if f"{sub_cls}.{method}" in self.symbol_table:
                    found.append(f"{sub_cls}.{method}")
        return sorted(found)

    def _mro_ancestors(self, class_qname: str) -> list[str]:
        """`class_qname`'s own ancestor chain via its `EXTENDS` edges,
        nearest-first, depth-first, each visited at most once - a
        practical approximation of Python's real C3 linearization: exact
        for single inheritance and for ordinary (non-diamond) multiple
        inheritance, which is the overwhelming majority of real code; a
        genuine diamond (`class D(B, C)` where both `B` and `C` extend
        `A`) may order differently from true C3's consistency-corrected
        linearization - out of scope for this pass, not silently claimed
        as exact. `A` itself is still yielded exactly once either way
        (from whichever of `B`/`C` reaches it first in canonical sibling
        order below) - `seen` already guarantees that; a true diamond
        does not require multiple visits to resolve correctly, only a
        genuine cycle (`A` extends `B` extends `A`) needs the recursion
        to stop, which the same `seen` set also already does (a cyclic
        `EXTENDS` graph can't happen in real Python source, but a
        synthetic/test graph built by hand can construct one).

        Phase B (G40) determinism: sibling bases at each level are
        expanded in canonical `(file, line, qualified_name)` order rather
        than raw graph edge-insertion order, so the same source always
        produces the same traversal order regardless of how EXTENDS edges
        happened to be added to the graph or in what order files were
        scanned.
        """
        ordered: list[str] = []
        seen: set[str] = {class_qname}
        # Issue C2 (security audit): `seen` already guarantees termination
        # (bounded by the repo's total class count) against a cyclic
        # EXTENDS graph, but not against a stack overflow from a
        # genuinely very long *linear* chain (`class C600(C599): ...`
        # 600 levels deep) - confirmed this class of recursive walk can
        # raise a real `RecursionError` elsewhere in this module
        # (`iter_scoped_nodes`, `src/prism/parser/lang_config.py`) well
        # before Python's default stack limit in a real call-stack
        # context.
        #
        # Phase B (G40): the cap is now `MAX_INHERITANCE_DEPTH` (10), not
        # the original 300 - a deliberate narrowing, not just a tighter
        # anti-crash margin. `_link_overrides`/self.method() resolution
        # (this method's only two callers) will no longer resolve an
        # override or an inherited method past 10 EXTENDS hops from the
        # starting class, where they previously would have up to 300. A
        # single-inheritance hierarchy genuinely 11+ levels deep (rare,
        # but not impossible in real frameworks) silently stops
        # resolving beyond level 10 - see the commit introducing this
        # change for the concrete trade-off being made.
        max_depth = MAX_INHERITANCE_DEPTH

        def _sibling_sort_key(qname: str) -> tuple[str, int, str]:
            info = self.symbol_table.get(qname)
            if info is None:
                return ("", 0, qname)
            return (info.file, info.line_range[0], qname)

        def visit(node: str, depth: int) -> None:
            if depth >= max_depth:
                return
            siblings = {
                target
                for _source, target, data in self.graph.out_edges(node, data=True)
                if data.get("relation") == "EXTENDS"
            }
            for target in sorted(siblings, key=_sibling_sort_key):
                if target in seen:
                    continue
                seen.add(target)
                ordered.append(target)
                visit(target, depth + 1)

        visit(class_qname, 0)
        return ordered

    # -- Python `super()` call resolution (Phase I) ------------------------ #
    #
    # `_is_super_call_node`/`_super_call_method_name` themselves now live
    # in `prism.parser.lang_config` (`is_super_call_node`/`super_call_
    # method_name`) - `prism.traversal._data_flow_common._resolve_call_
    # sites` needed the exact same detection (it independently re-derives
    # call-site resolution from `call_callee_segments` for provenance
    # purposes, rather than trusting this module's own graph edges) and
    # can't import it from here (this module already imports from
    # `lang_config`, not the reverse). This class only keeps the part
    # that's genuinely its own: resolving the method name against a real
    # enclosing class's MRO, which only a `ConcreteGraphBuilder` (holding
    # the whole repo's `symbol_table`/`EXTENDS` graph) can do.

    def _resolve_super_method(self, enclosing_class: str | None, method_name: str) -> str | None:
        """`super().<method_name>(...)`'s real target: the nearest MRO
        ancestor of `enclosing_class` that actually defines `method_
        name` - the same "nearest ancestor with a same-named method"
        lookup `_link_overrides` already uses to build `OVERRIDES`
        edges, reapplied here to resolve a real `CALLS` edge instead.
        `None` if there's no enclosing class (a `super()` call outside
        any method is not valid Python, but this pass doesn't assume
        the source it's given is error-free) or no ancestor defines it.
        """
        if enclosing_class is None:
            return None
        for ancestor in self._mro_ancestors(enclosing_class):
            candidate = f"{ancestor}.{method_name}"
            if candidate in self.symbol_table:
                return candidate
        return None

    def _link_overrides(self) -> None:
        """For every class with at least one `EXTENDS` ancestor, an
        `OVERRIDES` edge from each of its own directly-declared methods to
        the *nearest* MRO ancestor that also defines a method of the same
        simple name (Issue #9) - the same shadowing semantics Python's
        real attribute lookup uses, computed once the whole repo's
        `EXTENDS`/`IMPLEMENTS` graph is fully built (see the sub-pass
        ordering note in `pass2_resolve_calls`).
        """
        for class_qname, method_qnames in list(self._methods_by_class.items()):
            ancestors = self._mro_ancestors(class_qname)
            if not ancestors:
                continue
            for method_qname in method_qnames:
                simple_name = method_qname.rsplit(".", 1)[-1]
                for ancestor in ancestors:
                    base_method = f"{ancestor}.{simple_name}"
                    if base_method in self.symbol_table:
                        self._add_relation_edge(method_qname, base_method, "OVERRIDES")
                        break

    def _module_instance_map(self, parsed: ParsedFile, module: str, import_map: LocalImportMap) -> InstanceTypeMap:
        """Module-scope bindings of a Python file (`client = httpx.Client()`,
        `app = Celery("tasks")`, `CACHE = {}`), inferred exactly as a
        function's own locals are; cached per module."""
        cached = self._module_map_cache.get(module)
        if cached is None:
            self._module_map_cache[module] = InstanceTypeMap()  # cycle guard while building
            cached = self._build_function_instance_map(parsed.root_node, parsed, module, import_map)
            self._module_map_cache[module] = cached
        return cached

    def _seed_module_bindings(
        self, func_map: InstanceTypeMap, parsed: ParsedFile, module: str, import_map: LocalImportMap
    ) -> None:
        """A function reads a module-level name it does not bind itself -
        its own module's (`client.get()` after `client = httpx.Client()`)
        or one imported from another indexed module (`from .clients
        import client`) - with that module's binding for it."""
        own = self._module_instance_map(parsed, module, import_map)
        candidates: list[tuple[str, InstanceTypeMap, str]] = [(name, own, name) for name in own.local_names]
        for local, target in import_map.aliases.items():
            symbol = self.symbol_table.get(target)
            if symbol is None or symbol.kind != "attribute" or symbol.language_id != LanguageID.PYTHON:
                continue
            owner = self._parsed_files.get(symbol.file)
            if owner is None:
                continue
            if symbol.module not in self._module_map_cache:
                self._module_instance_map(owner, symbol.module, self._build_import_map(owner, symbol.module))
            candidates.append((local, self._module_map_cache[symbol.module], target.rsplit(".", 1)[-1]))
        for local, source_map, name in candidates:
            if local in func_map.local_names or local in func_map.bindings or local in func_map.builtin_bindings:
                continue
            if name in source_map.builtin_bindings:
                func_map.bind_builtin(local)
                continue
            bound = source_map.bindings.get(name)
            if bound is None:
                continue
            func_map.bind(local, bound, inferred=name in source_map.inferred)
            if name in source_map.union_members:
                func_map.union_members[local] = source_map.union_members[name]
            if name in source_map.branch_members:
                func_map.branch_members[local] = source_map.branch_members[name]
                func_map.ambiguous.add(local)
            if name in source_map.element_types:
                func_map.element_types[local] = source_map.element_types[name]

    def _build_function_instance_map(
        self, def_node: Node, parsed: ParsedFile, module: str, import_map: LocalImportMap,
        enclosing_class: str | None = None, class_instance_map: InstanceTypeMap | None = None,
    ) -> InstanceTypeMap:
        instance_map = InstanceTypeMap()
        lang = parsed.language_id
        if lang == LanguageID.PYTHON:
            # `*args` is always a tuple and `**kwargs` always a dict - the
            # language guarantees it - so `kwargs.get(...)` is a builtin
            # call, never a repo method.
            params = def_node.child_by_field_name("parameters")
            for param in params.named_children if params is not None else ():
                if param.type in ("list_splat_pattern", "dictionary_splat_pattern") and param.named_children:
                    instance_map.bind_builtin(node_text(param.named_children[0], parsed.source))
                elif param.type in ("typed_parameter", "typed_default_parameter"):
                    # `def f(client: HttpClient)`: an annotation naming an
                    # indexed class types the parameter.
                    name_node = param.child_by_field_name("name") or next(
                        (c for c in param.named_children if c.type == "identifier"), None
                    )
                    if name_node is not None and name_node.type == "identifier":
                        ann = self._python_annotation_type(param.child_by_field_name("type"), module, import_map, parsed.source)
                        self._bind_annotation(instance_map, node_text(name_node, parsed.source), ann)
            instance_map.local_names = _python_local_names(def_node, parsed.source)
        elif lang in (LanguageID.TYPESCRIPT, LanguageID.TSX):
            # `async function f(lp: LoginPage)`: a parameter annotated with
            # an indexed class is an instance of it.
            params = def_node.child_by_field_name("parameters")
            for param in params.named_children if params is not None else ():
                if param.type not in ("required_parameter", "optional_parameter"):
                    continue
                pattern = param.child_by_field_name("pattern")
                annotation = param.child_by_field_name("type")
                type_node = next(iter(annotation.named_children), None) if annotation is not None else None
                if pattern is None or pattern.type != "identifier" or type_node is None or type_node.type != "type_identifier":
                    continue
                resolved = self._resolve_reference_chain([node_text(type_node, parsed.source)], module, import_map)
                if self._is_known_class(resolved):
                    instance_map.bind(node_text(pattern, parsed.source), resolved)
        ctx = _ExprContext(module, import_map, enclosing_class, lang, parsed.source, def_node)
        assign_type = ASSIGNMENT_NODE_TYPE.get(lang)
        if assign_type is not None:
            for assign in iter_scoped_nodes(def_node, {assign_type}, lang):
                target = assign.child_by_field_name("left")
                value = assign.child_by_field_name("right")
                if target is None or target.type != "identifier":
                    continue
                annotation = assign.child_by_field_name("type") if lang == LanguageID.PYTHON else None
                if annotation is not None:
                    # `x: T = ...` / `x: T`: the annotation types the local.
                    ann = self._python_annotation_type(annotation, module, import_map, parsed.source)
                    if self._bind_annotated_value(
                        instance_map, node_text(target, parsed.source), ann, value, parsed.source, module, import_map
                    ):
                        continue
                if value is None:
                    continue
                if value.type == ATTRIBUTE_NODE_TYPE.get(lang):
                    prop = value.child_by_field_name(ATTR_PROPERTY_FIELD[lang])
                    if prop is not None:
                        instance_map.attr_aliases[node_text(target, parsed.source)] = node_text(prop, parsed.source)
                ctor_segments = _constructor_call_segments(value, lang, parsed.source)
                if ctor_segments is None:
                    if _is_builtin_container_expr(value, lang, parsed.source):
                        instance_map.bind_builtin(node_text(target, parsed.source))
                    elif (inferred := self._expr_class(value, ctx)) is not None:
                        instance_map.bind(node_text(target, parsed.source), inferred, inferred=True)
                    continue
                resolved_class = self._resolve_reference_chain(ctor_segments, module, import_map)
                if self._is_known_class(resolved_class):
                    instance_map.bind(node_text(target, parsed.source), resolved_class)
                elif _is_builtin_container_expr(value, lang, parsed.source):
                    instance_map.bind_builtin(node_text(target, parsed.source))
                elif (opaque := self._opaque_call_result(ctor_segments, instance_map, module, import_map)) is not None:
                    # `cursor = conn.cursor()` on a compiled-only type, or a
                    # native function's result: the value is native too.
                    instance_map.bind(node_text(target, parsed.source), opaque, inferred=True)
                elif self.dispatch_all_members and (
                    returned := self._bound_receiver_return(ctor_segments, instance_map)
                ) is not None:
                    # Summary mode: `conn = manager.connection_from_url(url)`
                    # with `manager` already typed in this function.
                    instance_map.bind(node_text(target, parsed.source), returned, inferred=True)
                elif (inferred := self._expr_class(value, ctx)) is not None:
                    # `qs = self.get_queryset()` / `form = self.get_form()`:
                    # a call whose return class is inferable.
                    instance_map.bind(node_text(target, parsed.source), inferred, inferred=True)

        # Java/C# construct almost exclusively through a *typed local
        # variable declaration* (`OrderValidator v = new OrderValidator();`),
        # not a bare reassignment - a structurally different node from
        # `assignment_expression` above (no untyped "declare a new local"
        # form exists in either language), so it needs its own scan.
        declarator_type = _LOCAL_VAR_DECLARATOR_TYPE.get(lang)
        if declarator_type is not None:
            for declarator in iter_scoped_nodes(def_node, {declarator_type}, lang):
                name_node = declarator.child_by_field_name("name")
                value = _declarator_value_node(declarator)
                if name_node is None or value is None:
                    continue
                ctor_segments = _constructor_call_segments(value, lang, parsed.source)
                if ctor_segments is None:
                    continue
                resolved_class = self._resolve_reference_chain(ctor_segments, module, import_map)
                if self._is_known_class(resolved_class):
                    instance_map.bind(node_text(name_node, parsed.source), resolved_class)

        if lang == LanguageID.PYTHON:
            self._bind_python_loop_elements(def_node, parsed, instance_map, class_instance_map)
            self._bind_python_with_targets(def_node, parsed, module, import_map, instance_map, ctx)

        if lang == LanguageID.GO:
            self._bind_go_typed_parameters(def_node, parsed, module, instance_map)
            self._bind_go_short_var_declarations(def_node, parsed, module, instance_map)
        return instance_map

    def _bind_python_with_targets(
        self, def_node: Node, parsed: ParsedFile, module: str, import_map: LocalImportMap,
        instance_map: InstanceTypeMap, ctx: "_ExprContext",
    ) -> None:
        """`with X(...) as name` / `async with expr as name`: `name` is what
        the context manager's `__enter__`/`__aenter__` returns - by the
        near-universal convention the manager itself (`return self`, `->
        Self`, `-> T` bound to self, or a signature-only header with no
        body), unless that method names another known class (aiohttp's
        `_RequestContextManager.__aenter__ -> ClientResponse`)."""
        for item in iter_scoped_nodes(def_node, {"with_item"}, LanguageID.PYTHON):
            pattern = item.child_by_field_name("value")
            if pattern is None or pattern.type != "as_pattern" or not pattern.named_children:
                continue
            alias = pattern.child_by_field_name("alias")
            target = alias.named_children[0] if alias is not None and alias.named_children else None
            if target is None or target.type != "identifier":
                continue
            value = pattern.named_children[0]
            manager = None
            ctor_segments = _constructor_call_segments(value, LanguageID.PYTHON, parsed.source)
            if ctor_segments is not None:
                resolved = self._resolve_reference_chain(ctor_segments, module, import_map)
                if self._is_known_class(resolved):
                    manager = resolved
            if manager is None:
                manager = self._expr_class(value, ctx)
            if manager is None:
                continue
            statement = item.parent.parent if item.parent is not None else None
            is_async = statement is not None and any(c.type == "async" for c in statement.children)
            entered = self._entered_class(manager, "__aenter__" if is_async else "__enter__")
            instance_map.bind(node_text(target, parsed.source), entered, inferred=ctor_segments is None or entered != manager)

    def _entered_class(self, manager: str, dunder: str) -> str:
        lineage = [manager, *self._mro_ancestors(manager)]
        for cls in lineage:
            if f"{cls}.{dunder}" in self.symbol_table:
                returned = self._infer_return_class(f"{cls}.{dunder}")
                return returned if returned is not None and returned not in lineage else manager
        return manager

    def _bind_annotated_value(
        self, instance_map: InstanceTypeMap, name: str, ann: "_AnnotationType | None",
        value: Node | None, source: bytes, module: str, import_map: LocalImportMap,
    ) -> bool:
        """Bind an annotated Python assignment target (`x: T = value`).

        The annotation wins over anything inferred from `value`, except
        that a constructor of a subclass of the annotated class (`x: Base =
        Sub()`) binds the more specific class. Returns `False` when the
        annotation names nothing indexed, leaving `value` to the ordinary
        inference."""
        if ann is None or not (ann.container or ann.classes):
            return False
        ctor_segments = (
            _constructor_call_segments(value, LanguageID.PYTHON, source)
            if value is not None and not ann.container else None
        )
        if ctor_segments:
            ctor_class = self._resolve_reference_chain(ctor_segments, module, import_map)
            if self._is_known_class(ctor_class) and any(
                ctor_class == c or c in self._mro_ancestors(ctor_class) for c in ann.classes
            ):
                instance_map.bind(name, ctor_class)
                return True
        return self._bind_annotation(instance_map, name, ann)

    def _bind_python_loop_elements(
        self, def_node: Node, parsed: ParsedFile, instance_map: InstanceTypeMap,
        class_instance_map: InstanceTypeMap | None,
    ) -> None:
        """`for c in xs:` where `xs` is annotated as a container of `T`
        (`xs: list[T]`, or a `self.xs: list[T]` attribute) binds `c` to `T`."""
        for loop in iter_scoped_nodes(def_node, {"for_statement", "for_in_clause"}, LanguageID.PYTHON):
            left, right = loop.child_by_field_name("left"), loop.child_by_field_name("right")
            if left is None or right is None or left.type != "identifier":
                continue
            segments = flatten_reference_chain(right, parsed.source, LanguageID.PYTHON)
            if not segments:
                continue
            key = ".".join(segments)
            element = instance_map.element_types.get(key)
            if element is None and class_instance_map is not None:
                element = class_instance_map.element_types.get(key)
            if element is not None:
                instance_map.bind(node_text(left, parsed.source), element)

    def _bind_go_short_var_declarations(
        self, def_node: Node, parsed: ParsedFile, module: str, instance_map: InstanceTypeMap
    ) -> None:
        """Item 3 (second post-implementation audit) Stage 1: Go's
        idiomatic local-variable construction is a short variable
        declaration (`r := &Router{}`, `c := Context{}`), not a bare call
        assignment the way Python/JS's `x = Foo()` is - `gin.Default()`-
        shaped constructor-*function* calls are deliberately NOT resolved
        here (their return type isn't visible at the call site without
        real Go type inference, which this textual/CST-based linker does
        not do), only the two composite-literal shapes a Go value/pointer
        struct literal actually parses as. `e, f := Context{}, 1` (a
        multi-value declaration) binds each left identifier to its
        positionally-corresponding right expression independently.
        """
        for decl in iter_scoped_nodes(def_node, {"short_var_declaration"}, LanguageID.GO):
            left = decl.child_by_field_name("left")
            right = decl.child_by_field_name("right")
            if left is None or right is None:
                continue
            names = [c for c in left.named_children if c.type == "identifier"]
            values = list(right.named_children)
            for name_node, value_node in zip(names, values):
                type_name = _go_composite_literal_type(value_node, parsed.source)
                if type_name is None:
                    continue
                resolved_class = self._resolve_go_type_name(module, type_name)
                if resolved_class is not None:
                    instance_map.bind(node_text(name_node, parsed.source), resolved_class)

    def _bind_go_typed_parameters(
        self, def_node: Node, parsed: ParsedFile, module: str, instance_map: InstanceTypeMap
    ) -> None:
        """Issue B1 follow-through: receiver-qualified method registration
        alone doesn't make an ordinary Go method call resolve - `c.JSON(...)`
        still needs to know `c`'s type. Go has no constructor-call-based
        local-binding idiom (`x = NewFoo()`) to reuse the two blocks above
        for; a receiver/parameter's type is declared directly in the
        signature instead (`func (c *Context) JSON(...)`, `func
        handler(c *Context)`), so both the `receiver` and `parameters`
        fields of `def_node` (a `method_declaration` has both; a plain
        `function_declaration` has only `parameters`) are scanned
        directly here. Same-package bare types only (`_go_type_identifier_
        text` returns `None` for an imported `pkg.Type`, a generic, or a
        slice/map/interface type) - out of scope, not silently guessed.
        """
        param_lists = [
            p for p in (def_node.child_by_field_name("receiver"), def_node.child_by_field_name("parameters"))
            if p is not None
        ]
        for param_list in param_lists:
            for param_decl in param_list.named_children:
                if param_decl.type != "parameter_declaration":
                    continue
                type_name = _go_type_identifier_text(param_decl.child_by_field_name("type"), parsed.source)
                if type_name is None:
                    continue
                resolved_class = self._resolve_go_type_name(module, type_name)
                if resolved_class is None:
                    continue
                # A `parameter_declaration` can name more than one
                # parameter sharing a single trailing type (`a, b
                # *Context`) - every `identifier` child preceding the
                # `type` field is a bound name, not just the one field
                # tree-sitter's grammar happens to expose via `name`.
                for child in param_decl.children:
                    if child.type == "identifier":
                        instance_map.bind(node_text(child, parsed.source), resolved_class)

    # -- Call resolution -------------------------------------------------- #
    def _note_call_site(self, caller: str, target: str) -> None:
        """Phase 3 (`prism_find_references`): the graph keeps one edge per caller and callee; each call's own position
        (its callee name's line and column, 1-based line, 0-based byte column) is kept on that edge as `sites`."""
        site = getattr(self, "_call_site", None)
        if site is None or not self.graph.has_edge(caller, target):
            return
        e = self.graph.edges[caller, target]
        sites = e.get("sites")
        if sites is None:
            sites = e["sites"] = []
        if site not in sites and len(sites) < MAX_CALL_SITES:
            sites.append(site)

    def _resolve_calls_in_function(self, *args, **kwargs) -> None:
        try:
            self._resolve_calls_in_function_body(*args, **kwargs)
        finally:
            self._call_site = None                          # outside a call loop no position is current

    def _resolve_calls_in_function_body(
        self,
        caller_qname: str,
        def_node: Node,
        parsed: ParsedFile,
        module: str,
        enclosing_class: str | None,
        import_map: LocalImportMap,
        class_instance_map: InstanceTypeMap,
        func_instance_map: InstanceTypeMap,
    ) -> None:
        lang = parsed.language_id
        call_type = CALL_NODE_TYPE[lang]
        self_tokens = SELF_TOKEN_TEXT[lang]
        for call_node in iter_scoped_nodes(def_node, {call_type}, lang):
            self._call_site = _call_site_position(call_node)
            if lang == LanguageID.GO:
                generic_target = self._resolve_go_generic_call(call_node, module, import_map, parsed.source)
                if generic_target is not None:
                    if generic_target not in self.graph:
                        self.graph.add_node(generic_target, external=False)
                    edge_kwargs = {"relation": "CALLS"}
                    edge_kwargs.update(compute_call_site_context(call_node, def_node, lang, parsed.source).to_dict())
                    self.graph.add_edge(caller_qname, generic_target, **edge_kwargs)
                    self._note_call_site(caller_qname, generic_target)
                    continue
            hazard = detect_call_site_hazard(call_node, lang, parsed.source, parsed.path)
            if hazard is not None:
                self._emit_dynamic_edge_sentinel(caller_qname, hazard)
                continue
            # Phase I: Python `super()` needs its own handling on both
            # sides of this pair before falling into the ordinary
            # segments-based path below. `super(...)` itself (the inner
            # call in `super().clean(value)`, but also visited here in
            # its own right by `iter_scoped_nodes`) is never an
            # ordinary resolvable call site - suppressed outright so it
            # can never fall through to the G44 bare-name fallback and
            # bind to an unrelated same-named symbol elsewhere in the
            # repo (confirmed as a real, repo-wide bug: every `super()`
            # call was resolving to `django.template.loader_tags.
            # BlockNode.super`, a real but wholly unrelated Django
            # symbol that happens to share the bare name "super").
            # `super().<method>(...)` (an attribute call whose object
            # is that inner call) is resolved separately here, against
            # the enclosing class's own MRO - `flatten_reference_chain`
            # always returns `None` for it otherwise (its root is a
            # call, "a dynamic root" by that function's own docstring),
            # so without this the real target was simply never captured
            # at all.
            if is_super_call_node(call_node, lang, parsed.source):
                continue
            super_method_name = super_call_method_name(call_node, parsed.source, lang)
            if super_method_name is not None:
                super_target = self._resolve_super_method(enclosing_class, super_method_name)
                if super_target is not None:
                    if super_target not in self.graph:
                        self.graph.add_node(super_target, external=super_target not in self.symbol_table)
                    edge_kwargs = {"relation": "CALLS"}
                    edge_kwargs.update(compute_call_site_context(call_node, def_node, lang, parsed.source).to_dict())
                    self.graph.add_edge(caller_qname, super_target, **edge_kwargs)
                    self._note_call_site(caller_qname, super_target)
                continue
            segments = call_callee_segments(call_node, parsed.source, lang)
            if not segments:
                # `<call>(...).<method>(...)`: the receiver is itself a call
                # (a dynamic root `call_callee_segments` cannot name), so
                # its class comes from return-type inference.
                chained = self._resolve_chained_call_target(
                    call_node, _ExprContext(module, import_map, enclosing_class, lang, parsed.source, def_node)
                ) or self._unknown_chain_target(call_node, lang, parsed.source, module, import_map, func_instance_map)
                if chained is not None:
                    edge_kwargs = {"relation": "CALLS", "kind": "TENTATIVE_CALL"}
                    edge_kwargs.update(compute_call_site_context(call_node, def_node, lang, parsed.source).to_dict())
                    edge_kwargs["kind"] = "TENTATIVE_CALL"
                    self.graph.add_edge(caller_qname, chained, **edge_kwargs)
                    self._note_call_site(caller_qname, chained)
                    self._dispatch_sites.append((caller_qname, chained))
                continue
            # Item 3: go_call_resolution_ratio's denominator - a Go call
            # is "receiver-shaped" (as opposed to a bare function call or
            # a package-qualified one like `gin.Default()`) when it has
            # >= 2 segments and its base identifier isn't a known import
            # alias, the same test `_resolve_segments`' own Stage 2
            # fallback uses.
            if lang == LanguageID.GO and len(segments) >= 2 and import_map.resolve(segments[0]) is None:
                self._go_receiver_call_sites_total += 1
            target = self._resolve_segments(
                segments, module, enclosing_class, import_map, class_instance_map, func_instance_map, self_tokens, lang
            )
            if lang == LanguageID.PYTHON and (target is None or getattr(self.symbol_table.get(target), "kind", None) == "attribute"):
                # Fix D: `route_class(...)` / `self.route_class(...)` on a value
                # holding a class (a `Type[C]` parameter, a class default, a
                # local or attribute assigned from one) constructs `C`.
                constructed = self._python_class_value(segments, def_node, parsed.source, module, import_map, enclosing_class)
                if constructed is not None:
                    if constructed not in self.graph:
                        self.graph.add_node(constructed, external=False)
                    self.graph.add_edge(caller_qname, constructed, relation="INSTANTIATES", via="class_value")
                    self._note_call_site(caller_qname, constructed)
                    continue
            if target is None and self._last_unresolved_self is not None:
                # R7: `self.m()` that no class in the known hierarchy defines: possible targets only
                self._link_unresolved_self_call(caller_qname, call_node, parsed, module, import_map, segments)
                continue
            if target is None:
                # Builtin-Receiver Exclusion fix: a receiver definitively
                # known to be a Python builtin container/primitive is not
                # "unresolved" in the sense the G44 bare-name/polysemy
                # fallback exists for - there is no real target to guess
                # at, and guessing was exactly the bug (a call like
                # `field_names.add(...)` binding to an unrelated same-
                # named method elsewhere in the repo). Suppressed the
                # same way the `super()` call-site is suppressed just
                # above, for the same "never let this reach G44" reason.
                # Same for a bare call on an unbound local (`callback()` on a
                # parameter): the name says nothing about which repo
                # function, if any, the value is.
                if not (self._last_resolution_was_builtin_receiver or self._last_resolution_was_unbound_local):
                    self._resolve_ambiguous_call(caller_qname, call_node, parsed, module, import_map, segments)
                continue
            if lang == LanguageID.GO and len(segments) >= 2 and import_map.resolve(segments[0]) is None:
                self._go_receiver_call_sites_resolved += 1
            if target not in self.graph:
                self.graph.add_node(target, external=target not in self.symbol_table)
            target_symbol = self.symbol_table.get(target)
            # A bare `Foo()` call resolving to a known *class* is
            # construction, not behavioral delegation (Python's and JS's
            # shared "call the class to build an instance" idiom - the same
            # distinction `_constructor_call_segments`/`_is_known_class`
            # already draw for instance binding, reused here as an edge
            # relation instead of a lookup).
            relation = "INSTANTIATES" if target_symbol is not None and target_symbol.kind == "class" else "CALLS"
            edge_kwargs = {"relation": relation}
            if relation == "CALLS":
                edge_kwargs.update(compute_call_site_context(call_node, def_node, lang, parsed.source).to_dict())
                # Item 3 Stage 2: a call resolved only via the Go
                # codebase-unique-receiver fallback is a best-effort
                # guess, not a confidently-linked call - marked so
                # `prism.slicer.distance` prices the hop more expensively
                # (never as cheap as a normal CALLS edge).
                if self._last_resolution_was_tentative:
                    edge_kwargs["kind"] = "TENTATIVE_CALL"
                # Phase B (G41): an attribute-chain call resolved through
                # a receiver bound to more than one concrete class - same
                # reduced-confidence marker as the Go tentative-receiver
                # guess above (see _resolve_segments's own comment for
                # why this reuses TENTATIVE_CALL rather than a separate,
                # unwired kind). The two conditions are mutually
                # exclusive in practice (one is Go-only, this one only
                # fires through class_instance_map/func_instance_map,
                # which the Go path never populates) but `elif` makes
                # that non-overlap explicit rather than relying on it.
                elif self._last_resolution_was_ambiguous:
                    edge_kwargs["kind"] = "TENTATIVE_CALL"
            self.graph.add_edge(caller_qname, target, **edge_kwargs)
            self._note_call_site(caller_qname, target)
            if relation == "CALLS" and target_symbol is None and len(segments) == 2 and segments[0] in self_tokens \
                    and enclosing_class is not None:
                # Fix E: `self.m()` where no class up the hierarchy defines
                # `m` (a hook the base checks with `hasattr`, as Django's
                # `MiddlewareMixin.__call__` does with `process_response`):
                # whatever runs is a subclass's `m`. Each subclass definition
                # is a possible target - tentative, as for virtual dispatch.
                for hook in self._subclass_definitions(enclosing_class, segments[1]):
                    if hook != caller_qname and not self.graph.has_edge(caller_qname, hook):
                        self.graph.add_edge(caller_qname, hook, relation="CALLS", kind="TENTATIVE_CALL", dispatch_of=target)
            if relation == "CALLS" and self._last_resolution_was_dispatch:
                self._dispatch_sites.append((caller_qname, target))
            if relation == "CALLS":
                for alternative in self._last_resolution_alternatives:
                    if not self.graph.has_edge(caller_qname, alternative):
                        self.graph.add_edge(caller_qname, alternative, **{**edge_kwargs, "kind": "TENTATIVE_CALL"})
                        self._note_call_site(caller_qname, alternative)
                        self._dispatch_sites.append((caller_qname, alternative))

        self._link_new_expression_instantiations(caller_qname, def_node, parsed, module, import_map)
        if lang == LanguageID.PYTHON:
            self._link_state_reads(caller_qname, def_node, parsed, module, enclosing_class, self_tokens)
            if self.dispatch_all_members:
                self._link_callback_arguments(
                    caller_qname, def_node, parsed, module, enclosing_class, import_map,
                    class_instance_map, func_instance_map, self_tokens,
                )

    def _link_callback_arguments(
        self, caller_qname: str, def_node: Node, parsed: ParsedFile, module: str, enclosing_class: str | None,
        import_map: LocalImportMap, class_instance_map: InstanceTypeMap, func_instance_map: InstanceTypeMap,
        self_tokens: set[str],
    ) -> None:
        """Summary mode ("may reach"): a function handed to another call by
        reference - `loop.run_in_executor(None, self._connect)`,
        `Thread(target=worker)`, `executor.submit(fn)`, `create_task(...)`'s
        callbacks - may be run by it. Linked as TENTATIVE_CALL, positional
        or keyword, when the reference resolves to an indexed function."""
        lang = parsed.language_id
        for call_node in iter_scoped_nodes(def_node, {CALL_NODE_TYPE[lang]}, lang):
            args = call_node.child_by_field_name("arguments")
            for arg in args.named_children if args is not None else ():
                if arg.type == "keyword_argument":
                    arg = arg.child_by_field_name("value")
                if arg is None or arg.type not in ("identifier", ATTRIBUTE_NODE_TYPE.get(lang)):
                    continue
                segments = flatten_reference_chain(arg, parsed.source, lang)
                if not segments:
                    continue
                target = self._resolve_segments(
                    segments, module, enclosing_class, import_map, class_instance_map, func_instance_map, self_tokens, lang
                )
                symbol = self.symbol_table.get(target) if target else None
                if symbol is None or symbol.kind not in ("function", "method") or target == caller_qname:
                    continue
                existing = self.graph.get_edge_data(caller_qname, target)
                if existing is not None and existing.get("relation") == "CALLS":
                    continue
                # Replaces a `READS_STATE` edge `_link_state_reads` drew for
                # `self._connect`: a method handed on is run, not read.
                self.graph.add_edge(caller_qname, target, relation="CALLS", kind="TENTATIVE_CALL", via="callback_argument")

    # -- Go generic instantiation vs. real subscript dispatch (Task 2) ---- #
    def _resolve_go_generic_call(
        self, call_node: Node, module: str, import_map: LocalImportMap, source: bytes
    ) -> str | None:
        """Go's grammar produces the exact same `index_expression` shape for
        a generic function instantiation (`getTyped[string](c, key)`) as it
        does for a real map/dispatch-table index-then-call
        (`handlers[action]()`) - confirmed directly against tree-sitter-go:
        both the callable base (`getTyped`/`handlers`) and the bracketed
        argument (`string`/`action`) parse as plain `identifier` nodes
        either way, with no distinguishing node type. The one signal this
        no-type-inference pass *can* use is whether the base identifier
        itself resolves to a real, known function - a genuine dispatch
        table's base is a local variable/map, never something the symbol
        table indexes as a callable definition. Returns the resolved
        target for a genuine generic instantiation (so it gets a normal
        `CALLS` edge, same as any other resolved call), or `None` -
        meaning "not a generic call; try the dynamic-hazard path instead".
        """
        func_field = call_node.child_by_field_name("function")
        if func_field is None or func_field.type != "index_expression":
            return None
        base = func_field.child_by_field_name("operand")
        if base is None or base.type != "identifier":
            return None
        target = self._resolve_reference_chain([node_text(base, source)], module, import_map)
        if target is None:
            return None
        symbol = self.symbol_table.get(target)
        if symbol is None or symbol.kind not in ("function", "method"):
            return None
        return target

    # -- Dynamic Dispatch Sentinel (Task 2) -------------------------------- #
    def _emit_dynamic_edge_sentinel(self, caller_qname: str, hazard: DynamicEdgeSentinel) -> None:
        """Converts a call site whose real target only exists at runtime
        (`getattr`/`setattr`, `eval`/`exec`, a subscript/map-dispatched
        callee) into an explicit `DynamicEdgeSentinel` graph node instead
        of silently dropping the edge - see `call_site.detect_call_site_
        hazard`. The sentinel is a terminal leaf by construction: nothing
        here ever adds an outgoing edge *from* it, so no traversal guard
        elsewhere is needed to stop blast-radius expansion at this
        boundary (Task 3.1).
        """
        sentinel_id = dynamic_edge_sentinel_id(hazard.call_site_file, hazard.call_site_line, hazard.hazard_type)
        if sentinel_id not in self.graph:
            self.graph.add_node(
                sentinel_id,
                sentinel_type="dynamic_edge",
                call_site_expr=hazard.call_site_expr,
                target_object=hazard.target_object,
                hazard_type=hazard.hazard_type,
                call_site_file=hazard.call_site_file,
                call_site_line=hazard.call_site_line,
                external=True,
            )
        self.graph.add_edge(caller_qname, sentinel_id, relation="CALLS")

    # -- Polysemy Disambiguation (Task 1) ---------------------------------- #
    def _note_param_counts(self) -> None:
        """Lean trees: each definition registered in the current file, its declared parameter count, read while the
        file's tree is held. Arity checks (`_resolve_ambiguous_call`) read candidates all over the repository; without
        this each one would parse its file again once its tree was dropped."""
        counts = self.__dict__.setdefault("_raw_param_counts", {})
        for key in self._def_nodes._pending:
            node = dict.get(self._def_nodes, key)
            if isinstance(node, Node):
                params = node.child_by_field_name("parameters")
                counts[key] = None if params is None else len(params.named_children)

    def _param_count(self, qualified_name: str, lang: str, is_method: bool) -> int | None:
        raw = self.__dict__.get("_raw_param_counts", {}).get(qualified_name, _NO_COUNT)
        if raw is _NO_COUNT:
            def_node = self._def_nodes.get(qualified_name)
            if def_node is None:
                return None
            params = def_node.child_by_field_name("parameters")
            raw = None if params is None else len(params.named_children)
        if raw is None:
            return None
        count = raw
        # Python is the only supported language whose grammar makes the
        # receiver (`self`) an explicit declared parameter - JS/TS/Go/
        # Java/C# methods never count their implicit receiver this way -
        # so only it needs the count adjusted to compare against a call
        # site's own (receiver-excluded) `args_passed_count`.
        if is_method and lang == LanguageID.PYTHON and count > 0:
            count -= 1
        return count

    # -- Return-type inference ------------------------------------------ #
    _RESOLUTION_FLAGS = (
        "_last_resolution_was_tentative", "_last_resolution_was_ambiguous",
        "_last_resolution_was_builtin_receiver", "_last_resolution_was_dispatch",
        "_last_resolution_was_unbound_local",
    )
    _NULL_LITERAL_TYPES = frozenset({"none", "null", "undefined", "nil", "null_literal"})

    def _infer_return_class(self, qname: str, _depth: int = 0) -> str | None:
        """The class `qname` returns, when its declared return annotation
        names one known class, or when every value-returning `return`
        statement yields an instance of the same class: `self`/`this`, a
        constructor call (`Foo(...)`, `new Foo()`, `cls(...)`,
        `self.__class__(...)`), a call to a function whose own return class
        is inferable, or a local assigned from one of those (the fluent
        `clone = self._chain(); return clone` shape). `None` when any
        returned value's class is unknown or two returns disagree.
        Memoized and depth-limited; resolution flags of an in-progress call
        site are saved and restored around the work."""
        if qname in self._return_class_cache:
            return self._return_class_cache[qname]
        if _depth > _RETURN_INFERENCE_MAX_DEPTH:
            return None
        self._return_class_cache[qname] = None          # cycle guard
        info = self.symbol_table.get(qname)
        node = self._def_nodes.get(qname)
        if info is None or node is None or info.kind not in ("function", "method"):
            return None
        parsed = self._parsed_files.get(info.file)
        import_map = self._import_maps.get(info.file)
        if parsed is None or import_map is None:
            return None
        saved = [getattr(self, f) for f in self._RESOLUTION_FLAGS]
        try:
            ctx = _ExprContext(info.module, import_map, info.enclosing_class, parsed.language_id, parsed.source, node)
            result = self._annotation_class(node.child_by_field_name("return_type"), ctx)
            if result is None:
                classes, unknown = set(), False
                for ret in iter_scoped_nodes(node, {RETURN_STATEMENT_NODE_TYPE}, parsed.language_id):
                    expr = ret.named_children[0] if ret.named_children else None
                    if expr is None or expr.type in self._NULL_LITERAL_TYPES:
                        continue
                    cls = self._expr_class(expr, ctx, _depth + 1)
                    if cls is None:
                        if self.dispatch_all_members:
                            continue  # summary mode: the known returns still say what it may be
                        unknown = True
                        break
                    classes.add(cls)
                result = classes.pop() if len(classes) == 1 and not unknown else None
        finally:
            for f, v in zip(self._RESOLUTION_FLAGS, saved):
                setattr(self, f, v)
        self._return_class_cache[qname] = result
        return result

    def _python_annotation_class(
        self, type_node: Node | None, module: str, import_map: LocalImportMap, source: bytes
    ) -> str | None:
        """The one indexed class a Python annotation names after unwrapping
        (`T`, `mod.T`, `"T"`, `Optional[T]`, `T | None`, `Annotated[T, ...]`),
        or `None` - including for unions of several classes and containers."""
        ann = self._python_annotation_type(type_node, module, import_map, source)
        return ann.classes[0] if ann is not None and len(ann.classes) == 1 else None

    def _python_annotation_type(
        self, node: Node | None, module: str, import_map: LocalImportMap, source: bytes, _depth: int = 0
    ) -> "_AnnotationType | None":
        """What a Python annotation says about a value, or `None` when it
        names nothing indexed (an external class, `Callable`, a `TypeVar`) -
        never a guess. A union with any such member is `None` as a whole."""
        if node is None or _depth > _ANNOTATION_MAX_DEPTH:
            return None
        if node.type in ("type", "parenthesized_expression") and len(node.named_children) == 1:
            return self._python_annotation_type(node.named_children[0], module, import_map, source, _depth + 1)
        if node.type == "none":
            return _NONE_ANNOTATION
        if node.type == "string":
            inner = _parse_python_annotation_string(node, source)
            if inner is None:
                return None
            inner_node, inner_source = inner
            return self._python_annotation_type(inner_node, module, import_map, inner_source, _depth + 1)
        if node.type == "binary_operator":
            operator = node.child_by_field_name("operator")
            if operator is None or node_text(operator, source) != "|":
                return None
            members = [node.child_by_field_name("left"), node.child_by_field_name("right")]
            return self._python_annotation_union(members, module, import_map, source, _depth)
        if node.type in ("identifier", "attribute"):
            segments = flatten_reference_chain(node, source, LanguageID.PYTHON)
            if not segments:
                return None
            if segments[-1] in _PY_SEQUENCE_ANNOTATIONS or segments[-1] in _PY_MAPPING_ANNOTATIONS:
                return _AnnotationType(container=True)
            resolved = self._resolve_reference_chain(segments, module, import_map)
            return _AnnotationType(classes=(resolved,)) if self._is_known_class(resolved) or self._is_opaque_type(resolved) else None
        if node.type == "generic_type":
            head = node.named_children[0] if node.named_children else None
            params = next((c for c in node.named_children if c.type == "type_parameter"), None)
            args = list(params.named_children) if params is not None else []
        elif node.type == "subscript":
            head = node.child_by_field_name("value")
            args = node.children_by_field_name("subscript")
        else:
            return None
        head_segments = flatten_reference_chain(head, source, LanguageID.PYTHON) if head is not None else None
        if not head_segments:
            return None
        head_name = head_segments[-1]
        if head_name == "Optional":
            return self._python_annotation_union([*args, None], module, import_map, source, _depth)
        if head_name == "Union":
            return self._python_annotation_union(args, module, import_map, source, _depth)
        if head_name in _PY_TRANSPARENT_ANNOTATIONS:
            return self._python_annotation_type(args[0], module, import_map, source, _depth + 1) if args else None
        if head_name in _PY_SEQUENCE_ANNOTATIONS or head_name in _PY_MAPPING_ANNOTATIONS:
            # Iterating a sequence yields its item type, a mapping its key
            # type - both the first argument (`tuple[T, ...]` included).
            element = self._python_annotation_type(args[0], module, import_map, source, _depth + 1) if args else None
            return _AnnotationType(container=True, element=element.classes[0] if element and len(element.classes) == 1 else None)
        # A user generic (`Repo[Model]`) is still an instance of its own class.
        resolved = self._resolve_reference_chain(head_segments, module, import_map)
        return _AnnotationType(classes=(resolved,)) if self._is_known_class(resolved) else None

    # -- Fix D: values that hold a class ------------------------------- #
    def _python_class_value(
        self, segments: list[str], func_node: Node, source: bytes, module: str, import_map: LocalImportMap,
        enclosing_class: str | None,
    ) -> str | None:
        """The one class a called value holds, when its call is a
        construction: a bare local/parameter (`route_class(...)`) or a
        `self`/`cls` attribute (`self.route_class(...)`). Sources: a
        `Type[C]` / `type[C]` annotation (through `Optional`/`Union`/`|`),
        a default or assigned value that names a class, `a or b` and
        `x if c else y` over those, and `self.attr` assigned in the class's
        own methods. `None` unless every source names the same class."""
        ctx = (source, module, import_map, enclosing_class)
        if len(segments) == 1:
            found = self._class_values_of_local(segments[0], func_node, ctx, 0)
        elif len(segments) == 2 and segments[0] in ("self", "cls") and enclosing_class is not None:
            found = self._class_values_of_attr(enclosing_class, segments[1], ctx, 0)
        else:
            return None
        return next(iter(found)) if found is not None and len(found) == 1 else None

    def _class_values_of_local(self, name: str, func_node: Node, ctx, depth: int) -> set[str] | None:
        """Classes `name` can hold inside `func_node`: its parameter's
        annotation/default and every assignment to it. `None` = unknown
        (some source says nothing), which vetoes the whole value."""
        if depth > _CLASS_VALUE_MAX_DEPTH:
            return None
        source = ctx[0]
        found: set[str] = set()
        sources = 0
        params = func_node.child_by_field_name("parameters")
        for param in params.named_children if params is not None else ():
            pname = param.child_by_field_name("name") if param.type != "typed_parameter" else next(
                (c for c in param.named_children if c.type == "identifier"), None)
            if param.type == "identifier":
                pname = param
            if pname is None or node_text(pname, source) != name:
                continue
            ann, default = param.child_by_field_name("type"), param.child_by_field_name("value")
            if ann is None and default is None:
                return None
            if ann is not None:
                classes = self._class_values_of_annotation(ann, ctx, source, 0)
                if classes is None:
                    return None
                found |= classes
                sources += 1
            if default is not None and default.type != "none":
                classes = self._class_values_of_expr(default, func_node, ctx, depth + 1)
                if classes is None:
                    return None
                found |= classes
                sources += 1
        for assign in _own_assignments(func_node):
            left = assign.child_by_field_name("left")
            if left is None or left.type != "identifier" or node_text(left, source) != name:
                continue
            right = assign.child_by_field_name("right")
            classes = self._class_values_of_expr(right, func_node, ctx, depth + 1) if right is not None else None
            if classes is None:
                return None
            found |= classes
            sources += 1
        return found if sources else None

    def _class_values_of_attr(self, cls: str, attr: str, ctx, depth: int) -> set[str] | None:
        """Classes `self.<attr>` can hold: every `self.<attr> = ...` in the
        class's own methods (and a class-body annotation/default)."""
        if depth > _CLASS_VALUE_MAX_DEPTH:
            return None
        found: set[str] = set()
        sources = 0
        for method in self._methods_by_class.get(cls, ()):
            node = self._def_nodes.get(method)
            info = self.symbol_table.get(method)
            if node is None or info is None:
                continue
            parsed_method = self.parsed_file(info.file)
            mctx = (parsed_method.source if parsed_method is not None else None, info.module,
                    ctx[2] if info.module == ctx[1] else self.import_map(info.file), cls)
            if mctx[0] is None or mctx[2] is None:
                continue
            for assign in _own_assignments(node):
                left = assign.child_by_field_name("left")
                if left is None or left.type != "attribute":
                    continue
                obj, prop = left.child_by_field_name("object"), left.child_by_field_name("attribute")
                if obj is None or prop is None or node_text(obj, mctx[0]) not in ("self", "cls") or node_text(prop, mctx[0]) != attr:
                    continue
                right = assign.child_by_field_name("right")
                classes = self._class_values_of_expr(right, node, mctx, depth + 1) if right is not None else None
                if classes is None:
                    return None
                found |= classes
                sources += 1
        return found if sources else None

    def _class_values_of_expr(self, expr: Node, func_node: Node, ctx, depth: int) -> set[str] | None:
        source, module, import_map, cls = ctx
        if expr.type == "parenthesized_expression" and expr.named_children:
            return self._class_values_of_expr(expr.named_children[0], func_node, ctx, depth)
        if expr.type == "none":
            return set()
        if expr.type in ("identifier", "attribute"):
            segments = flatten_reference_chain(expr, source, LanguageID.PYTHON) or []
            if len(segments) == 2 and segments[0] in ("self", "cls") and cls is not None:
                return self._class_values_of_attr(cls, segments[1], ctx, depth + 1)
            resolved = self._resolve_reference_chain(segments, module, import_map) if segments else None
            if resolved is not None and self._is_known_class(resolved):
                return {resolved}
            if len(segments) == 1:
                return self._class_values_of_local(segments[0], func_node, ctx, depth + 1)
            return None
        if expr.type == "boolean_operator":
            parts = [expr.child_by_field_name("left"), expr.child_by_field_name("right")]
        elif expr.type == "conditional_expression":
            parts = [c for i, c in enumerate(expr.named_children) if i != 1]  # `a if cond else b`
        else:
            return None
        found: set[str] = set()
        for part in parts:
            classes = self._class_values_of_expr(part, func_node, ctx, depth + 1) if part is not None else None
            if classes is None:
                return None
            found |= classes
        return found

    def _class_values_of_annotation(self, node: Node, ctx, source: bytes, depth: int) -> set[str] | None:
        """`Type[C]` / `type[C]` -> {C}, through `Optional`, `Union`, `|`
        and string forward references; `None` for anything else."""
        _source, module, import_map, _cls = ctx
        if node is None or depth > _ANNOTATION_MAX_DEPTH:
            return None
        if node.type in ("type", "parenthesized_expression") and len(node.named_children) == 1:
            return self._class_values_of_annotation(node.named_children[0], ctx, source, depth + 1)
        if node.type == "none":
            return set()
        if node.type == "string":
            inner = _parse_python_annotation_string(node, source)
            return self._class_values_of_annotation(inner[0], ctx, inner[1], depth + 1) if inner else None
        if node.type == "binary_operator":
            parts = [node.child_by_field_name("left"), node.child_by_field_name("right")]
        else:
            if node.type == "generic_type":
                head = node.named_children[0] if node.named_children else None
                params = next((c for c in node.named_children if c.type == "type_parameter"), None)
                parts = list(params.named_children) if params is not None else []
            elif node.type == "subscript":
                head = node.child_by_field_name("value")
                parts = node.children_by_field_name("subscript")
            else:
                return None
            head_name = (flatten_reference_chain(head, source, LanguageID.PYTHON) or [""])[-1] if head is not None else ""
            if head_name in ("Type", "type"):
                ann = self._python_annotation_type(parts[0], module, import_map, source, depth + 1) if parts else None
                return set(ann.classes) if ann is not None and ann.classes and not ann.container else None
            if head_name == "Optional":
                parts = [*parts, None]
            elif head_name != "Union":
                return None
        found: set[str] = set()
        for part in parts:
            if part is None:
                continue
            classes = self._class_values_of_annotation(part, ctx, source, depth + 1)
            if classes is None:
                return None
            found |= classes
        return found

    def _python_annotation_union(
        self, members: list, module: str, import_map: LocalImportMap, source: bytes, depth: int
    ) -> "_AnnotationType | None":
        """`None` members drop out (`Optional`); a lone container survives
        as itself; otherwise every remaining member must be a known class."""
        classes: list[str] = []
        containers: list[_AnnotationType] = []
        for member in members:
            ann = _NONE_ANNOTATION if member is None else self._python_annotation_type(member, module, import_map, source, depth + 1)
            if ann is None:
                return None
            if ann is _NONE_ANNOTATION:
                continue
            if ann.container:
                containers.append(ann)
            else:
                classes.extend(c for c in ann.classes if c not in classes)
        if containers:
            return containers[0] if len(containers) == 1 and not classes else None
        return _AnnotationType(classes=tuple(classes)) if classes else None

    def _bind_annotation(self, instance_map: InstanceTypeMap, name: str, ann: "_AnnotationType | None") -> bool:
        """Bind `name` from an annotation; `False` when it says nothing."""
        if ann is None:
            return False
        if ann.container:
            instance_map.bind_container(name, ann.element)
        elif len(ann.classes) == 1:
            instance_map.bind(name, ann.classes[0])
        elif ann.classes:
            instance_map.bind_union(name, ann.classes)
        else:
            return False
        return True

    def _annotation_class(self, type_node: Node | None, ctx: "_ExprContext") -> str | None:
        """A return/variable annotation naming exactly one known class
        (`-> QuerySet`, `: Promise<Foo>` is not attempted). Python
        annotations are unwrapped by the shared helper (`-> Optional[T]`,
        `-> "T"`)."""
        if ctx.lang == LanguageID.PYTHON:
            return self._python_annotation_class(type_node, ctx.module, ctx.import_map, ctx.source)
        while type_node is not None and type_node.type not in ("identifier", "type_identifier", ATTRIBUTE_NODE_TYPE.get(ctx.lang)):
            if len(type_node.named_children) != 1:
                return None
            type_node = type_node.named_children[0]
        if type_node is None:
            return None
        segments = flatten_reference_chain(type_node, ctx.source, ctx.lang)
        resolved = self._resolve_reference_chain(segments, ctx.module, ctx.import_map) if segments else None
        return resolved if self._is_known_class(resolved) else None

    def _expr_class(self, expr: Node, ctx: "_ExprContext", _depth: int = 0, _names: frozenset = frozenset()) -> str | None:
        """The known class an expression evaluates to, or `None`."""
        if _depth > _RETURN_INFERENCE_MAX_DEPTH:
            return None
        lang, src = ctx.lang, ctx.source
        self_tokens = SELF_TOKEN_TEXT[lang]
        if expr.type in ("parenthesized_expression", "await_expression", "as_expression", "non_null_expression") and expr.named_children:
            return self._expr_class(expr.named_children[0], ctx, _depth + 1, _names)
        text = node_text(expr, src) if expr.child_count == 0 or expr.type in ("identifier", "this") else None
        if text is not None:
            if text in self_tokens:
                return ctx.enclosing_class
            if expr.type != "identifier" or text in _names:
                return None
            values = ctx.assignments().get(text, [])
            classes = {self._expr_class(v, ctx, _depth + 1, _names | {text}) for v in values}
            if self.dispatch_all_members and len(classes - {None}) == 1:
                # Summary mode ("may reach"): an unknown assignment beside a
                # known one (`manager = self._manager` / `= proxies[url]`).
                return (classes - {None}).pop()
            return classes.pop() if len(classes) == 1 else None
        if self.dispatch_all_members and ctx.enclosing_class and expr.type == ATTRIBUTE_NODE_TYPE.get(lang):
            # Summary mode: `self.<attr>` typed by the class's own instance map.
            segments = flatten_reference_chain(expr, src, lang)
            if segments and len(segments) == 2 and segments[0] in self_tokens:
                return self._self_attribute_class(ctx.enclosing_class, ".".join(segments))
        call_type = CALL_NODE_TYPE.get(lang)
        if expr.type not in (call_type, "new_expression"):
            return None
        ctor = _constructor_call_segments(expr, lang, src)
        if ctor:
            if ctx.enclosing_class and (ctor == ["cls"] or (len(ctor) == 2 and ctor[0] in self_tokens and ctor[1] == "__class__")):
                return ctx.enclosing_class
            resolved = self._resolve_reference_chain(ctor, ctx.module, ctx.import_map)
            if self._is_known_class(resolved):
                return resolved
            if expr.type == "new_expression":
                return None
            target = self._resolve_segments(
                ctor, ctx.module, ctx.enclosing_class, ctx.import_map, InstanceTypeMap(), InstanceTypeMap(), self_tokens, lang
            )
        else:
            target = self._resolve_chained_call_target(expr, ctx, _depth + 1)
        if target is not None and (sym := self.symbol_table.get(target)) is not None and sym.kind in ("function", "method"):
            overloaded = self._overload_return_class(target, expr, src)
            return overloaded if overloaded is not None else self._infer_return_class(target, _depth + 1)
        return None

    def _overload_return_class(self, target: str, call_node: Node, source: bytes) -> str | None:
        """For a target declared by `@overload` variants (a `.pyi` stub's
        `def client(service_name: Literal["s3"], ...) -> S3Client`), the return
        class of the variant whose `Literal[...]` parameter matches the call's
        string argument - positional or by keyword - else `None`."""
        variants, i = [target], 2
        while f"{target}#{i}" in self.symbol_table:
            variants.append(f"{target}#{i}")
            i += 1
        if len(variants) < 2:
            return None
        positional, keywords = _string_arguments(call_node, source)
        for key in variants:
            node = self._def_nodes.get(key)
            symbol = self.symbol_table.get(key)
            parsed = self._parsed_files.get(symbol.file) if symbol is not None else None
            if node is None or parsed is None:
                continue
            literal = _first_literal_parameter(node, parsed.source)
            if literal is None:
                continue
            name, value = literal
            if keywords.get(name, positional) != value:
                continue
            ctx = _ExprContext(symbol.module, self._import_maps.get(symbol.file), symbol.enclosing_class,
                               parsed.language_id, parsed.source, node)
            return self._annotation_class(node.child_by_field_name("return_type"), ctx)
        return None

    def _bound_receiver_return(self, segments: list[str], instance_map: InstanceTypeMap) -> str | None:
        """The return class of `<receiver>.<method>(...)` when `<receiver>` is
        typed in `instance_map` (a local or parameter)."""
        if len(segments) < 2:
            return None
        receiver = instance_map.resolve(".".join(segments[:-1]))
        if not self._is_known_class(receiver):
            return None
        method = self._inherited_method(receiver, segments[-1])
        return self._infer_return_class(method) if method in self.symbol_table else None

    def _self_attribute_class(self, cls: str, key: str) -> str | None:
        """The known class `self.<attr>` (`key`) is bound to in `cls`'s
        instance map, or the nearest ancestor's."""
        for owner in (cls, *self._mro_ancestors(cls)):
            if owner not in self._class_map_cache:
                self._class_map_cache[owner] = InstanceTypeMap()  # cycle guard while building
                symbol = self.symbol_table.get(owner)
                parsed = self._parsed_files.get(symbol.file) if symbol is not None else None
                import_map = self._import_maps.get(symbol.file) if symbol is not None else None
                if parsed is not None and import_map is not None:
                    self._class_map_cache[owner] = self._build_class_instance_map(owner, parsed, symbol.module, import_map)
            found = self._class_map_cache[owner].resolve(key)
            if self._is_known_class(found):
                return found
        return None

    def _resolve_chained_call_target(self, call_node: Node, ctx: "_ExprContext", _depth: int = 0) -> str | None:
        """`<expr>(...).<method>(...)`'s method, when `<expr>`'s class is
        inferable (`self.get_queryset().filter(...)`,
        `Foo.objects.all().order_by(...)` once `all` returns a known class):
        the method on that class or its nearest MRO ancestor."""
        func = call_node.child_by_field_name("function")
        if func is None or func.type != ATTRIBUTE_NODE_TYPE.get(ctx.lang):
            return None
        obj = func.child_by_field_name(ATTR_OBJECT_FIELD[ctx.lang])
        prop = func.child_by_field_name(ATTR_PROPERTY_FIELD[ctx.lang])
        if obj is None or prop is None or obj.type not in (CALL_NODE_TYPE.get(ctx.lang), "new_expression"):
            return None
        receiver_class = self._expr_class(obj, ctx, _depth + 1)
        if receiver_class is None:
            return None
        method = node_text(prop, ctx.source)
        for owner in [receiver_class, *self._mro_ancestors(receiver_class)]:
            if f"{owner}.{method}" in self.symbol_table:
                return f"{owner}.{method}"
        return None

    def _build_attr_type_index(self) -> dict[str, set[tuple[str, str]]]:
        """{attribute name: (class, assigning file) pairs}, from every assignment
        in the repo whose target is an attribute (`obj.attr = Foo(...)`,
        `cls._meta = self`) or a class-body name (`attr = Foo(...)`), and
        whose value is a constructor of a known class or the enclosing
        method's own `self`/`this`."""
        index: dict[str, set[str]] = {}
        # Keyed by (file, start byte): tree-sitter returns a fresh wrapper
        # object per access, so node identity is not stable.
        class_of_def = {}
        for q in self._def_nodes:
            info = self.symbol_table.get(q)
            if info is not None and info.kind in ("function", "method"):
                span = self._def_nodes.span(q) if self._lean else None
                start = span[1] if span is not None else self._def_nodes[q].start_byte
                class_of_def[(info.file, start)] = info
        for path, parsed in self._parsed_files.items():
            lang = parsed.language_id
            assign_type = ASSIGNMENT_NODE_TYPE.get(lang)
            import_map = self._import_maps.get(path)
            if assign_type is None or import_map is None:
                continue
            module = self._module_for_file(parsed)
            attr_type = ATTRIBUTE_NODE_TYPE.get(lang)
            for assign in find_all(parsed.root_node, {assign_type}):
                left, right = assign.child_by_field_name("left"), assign.child_by_field_name("right")
                if left is None or right is None:
                    continue
                if left.type == attr_type:
                    prop = left.child_by_field_name(ATTR_PROPERTY_FIELD[lang])
                    attr = node_text(prop, parsed.source) if prop is not None else None
                elif left.type == "identifier" and _in_class_body(assign):
                    attr = node_text(left, parsed.source)
                else:
                    attr = None
                if not attr:
                    continue
                cls = None
                if node_text(right, parsed.source) in SELF_TOKEN_TEXT[lang]:
                    holder = assign.parent
                    while holder is not None and (path, holder.start_byte) not in class_of_def:
                        holder = holder.parent
                    info = class_of_def.get((path, holder.start_byte)) if holder is not None else None
                    cls = info.enclosing_class if info is not None else None
                else:
                    ctor = _constructor_call_segments(right, lang, parsed.source)
                    resolved = self._resolve_reference_chain(ctor, module, import_map) if ctor else None
                    cls = resolved if self._is_known_class(resolved) else None
                if cls:
                    index.setdefault(attr, set()).add((cls, path))
        return index

    def _resolve_by_attribute(self, attr: str, method: str) -> str | None:
        """A receiver ending in attribute `attr` (`model._meta`,
        `self.remote_field.model._meta`), typed through the repo-wide
        attribute index: among the classes ever assigned to `attr`, those
        that define or inherit `method`; linked (tentatively, with dynamic
        dispatch) only if exactly one remains."""
        if self._attr_type_index is None:
            self._attr_type_index = self._build_attr_type_index()
        targets = set()
        for cls, site in self._attr_type_index.get(attr, ()):
            # Both where the attribute was assigned and where the class
            # lives must be visible to the caller (a test-only fixture
            # assignment never types production code).
            if not (self._fallback_file_allowed(site) and self._fallback_symbol_allowed(cls)):
                continue
            for owner in [cls, *self._mro_ancestors(cls)]:
                if f"{owner}.{method}" in self.symbol_table:
                    targets.add(f"{owner}.{method}")
                    break
        if len(targets) != 1:
            return None
        self._last_resolution_was_tentative = True
        self._last_resolution_was_dispatch = True
        return targets.pop()

    def _resolve_by_receiver_name(self, receiver_name: str, method: str) -> str | None:
        """Naming-convention typing for a receiver whose type is otherwise
        unknown: a variable or attribute named after a class
        (`app_config`, `queryset`, `formSet`, `_meta_options`) is taken to
        hold an instance of it when exactly one repo class has that name
        (case- and underscore-insensitive) and that class defines or
        inherits `method`. Linked as a tentative, dynamically dispatched
        call; never used when the name maps to zero or several classes or
        the class lacks the method."""
        key = receiver_name.replace("_", "").lower()
        if len(key) < 3:
            return None
        if self._class_name_index is None:
            index: dict[str, list[str]] = {}
            for symbol in self.symbol_table:
                if symbol.kind == "class":
                    simple = symbol.qualified_name.rsplit(".", 1)[-1]
                    index.setdefault(simple.replace("_", "").lower(), []).append(symbol.qualified_name)
            self._class_name_index = index
        classes = [c for c in self._class_name_index.get(key, []) if self._fallback_symbol_allowed(c)]
        if len(classes) != 1:
            return None
        cls = classes[0]
        mro = [cls, *self._mro_ancestors(cls)]
        for owner in mro:
            target = f"{owner}.{method}"
            if target in self.symbol_table:
                if owner != cls and self._defined_outside(method, mro):
                    # Fix F: the name only says "a `Session`", and `Session`
                    # merely inherits `save` (from `Model`) while other class
                    # families define their own: `request.session.save()` is
                    # as likely a session store's - left to the ambiguity
                    # handling (scored, or an UnresolvedPolymorphic sentinel).
                    return None
                self._last_resolution_was_tentative = True
                self._last_resolution_was_dispatch = True
                return target
        return None

    def _defined_outside(self, method: str, mro: list[str]) -> bool:
        """Some function/method named `method` lives outside the classes of `mro`."""
        owners = set(mro)
        return any(c.enclosing_class not in owners for c in self.symbol_table.candidates_for_simple_name(method))

    def _path_partition(self, path: str) -> str:
        """`"vendor"`, `"test"` or `"first_party"` for a repo file, judged
        on its repo-relative path (cached) - or `"dependency"` for a
        dependency header under one of `module_roots`: header symbols exist
        mainly for typed resolution (constructors, annotations, re-exports)
        and are bare-name fallback candidates only when nothing in the
        caller's own code is."""
        partition = self._path_partitions.get(path)
        if partition is None and any(path.startswith(r.rstrip(os.sep) + os.sep) for r in self.module_roots):
            partition = self._path_partitions[path] = "dependency"
        if partition is None:
            try:
                relative = os.path.relpath(path, self.repo_root)
            except ValueError:
                relative = path
            partition = _path_partition_of(relative)
            self._path_partitions[path] = partition
        return partition

    def _fallback_file_allowed(self, path: str) -> bool:
        if self._fallback_caller is None:
            return True
        caller_file, caller_lang = self._fallback_caller
        parsed = self._parsed_files.get(path)
        lang = parsed.language_id if parsed is not None else caller_lang
        return _fallback_candidate_allowed(self._path_partition(caller_file), caller_lang, self._path_partition(path), lang)

    def _fallback_symbol_allowed(self, qualified_name: str) -> bool:
        if self._fallback_caller is None:
            return True
        symbol = self.symbol_table.get(qualified_name)
        if symbol is None:
            return True
        caller_file, caller_lang = self._fallback_caller
        return _fallback_candidate_allowed(
            self._path_partition(caller_file), caller_lang, self._path_partition(symbol.file), symbol.language_id
        )

    def _single_family_root(self, candidates: list[SymbolInfo], simple_name: str) -> str | None:
        """The one root definition of `simple_name` when every candidate is
        a method and all of them belong to a single class family: exactly
        one candidate overrides nothing (its class has no ancestor defining
        the name) and every other candidate's class descends from that
        root's class. `None` otherwise (a free function among them, two
        unrelated families, or several roots)."""
        if any(c.kind != "method" or not c.enclosing_class for c in candidates):
            return None
        roots = []
        for c in candidates:
            if not any(f"{a}.{simple_name}" in self.symbol_table for a in self._mro_ancestors(c.enclosing_class)):
                roots.append(c)
        if len(roots) != 1:
            return None
        root = roots[0]
        for c in candidates:
            if c is not root and root.enclosing_class not in self._mro_ancestors(c.enclosing_class):
                return None
        return root.qualified_name

    def _same_object_method(
        self, caller_qname: str, segments: list[str], parsed: ParsedFile, module: str, lang: str | None
    ) -> str | None:
        """`this.m()` inside a JS/TS function assigned to `obj.f`: `this` is
        `obj` when it runs as `obj.f()`, so the target is what the same
        module assigns to `obj.m` (`res.json = function` calling
        `this.set(...)`, with `res.set = res.header = function header`,
        is `lib.response.header`). The object expression and the property
        must both match - it is chosen over a same-named method elsewhere
        by that, not by a name score - but linked as a tentative call. None
        when the caller is not property-assigned or the module assigns no
        `obj.m`."""
        if lang not in (LanguageID.JAVASCRIPT, LanguageID.TYPESCRIPT, LanguageID.TSX) or len(segments) != 2:
            return None
        if segments[0] not in SELF_TOKEN_TEXT.get(lang, ()):
            return None
        caller_node = self._def_nodes.get(caller_qname)
        if caller_node is None:
            return None
        index = self._object_method_index(parsed, module)
        for obj, _prop in _assigned_properties(caller_node, parsed):
            target = index.get((obj, segments[1]))
            if target is not None:
                return target
        return None

    def _object_method_index(self, parsed: ParsedFile, module: str) -> dict[tuple[str, str], str]:
        """`{(object, property): qualified_name}` for the property-assigned
        functions of one module (aliases included), built once per module."""
        cache = self.__dict__.setdefault("_object_methods_by_module", {})
        if module not in cache:
            index: dict[tuple[str, str], str] = {}
            for qname in self._def_nodes:
                info = self.symbol_table.get(qname)
                if info is None or info.module != module or info.file != parsed.path:
                    continue
                node = self._def_nodes[qname]
                for obj, prop in _assigned_properties(node, parsed):
                    index.setdefault((obj, prop), qname)
            cache[module] = index
        return cache[module]

    def _resolve_ambiguous_call(
        self,
        caller_qname: str,
        call_node: Node,
        parsed: ParsedFile,
        module: str,
        import_map: LocalImportMap,
        segments: list[str],
    ) -> None:
        """A call site the normal import-map/instance-map/same-module rules
        (`_resolve_segments`) couldn't bind. If two or more repo-local
        functions/methods share this call's bare simple name, that's
        genuine polysemy (`Close()`, `Validate()`, ...) worth scoring
        rather than silently dropping - see
        `prism.graph.symbol_table.score_candidate`. Zero same-named
        candidates is an ordinary resolution gap, unrelated to this task,
        and is left exactly as before (silently unlinked) - the callee is
        presumably external/builtin, and there is nothing repo-local to
        even consider.

        Phase B (G44): exactly one same-named candidate repo-wide used to
        also fall through to the same silent-unlink path as zero - a
        completely unresolved receiver whose method name happens to be
        unique across the whole repo is a real, common case (this is
        the *only* place in the Python/JS resolution path this can occur;
        for count>=2 the scored path below already exists and already has
        its own real, tested "genuinely ambiguous -> UnresolvedPolymorphic
        sentinel" behavior when scoring can't clear the threshold - G44's
        "never guess among multiple candidates" is already satisfied
        there and is deliberately left untouched by this change, not
        replaced with a blunter "count>1 -> zero edges" rule that would
        have discarded that existing, more informative sentinel).
        """
        simple_name = segments[-1]
        caller_info = self.symbol_table.get(caller_qname)
        lang = getattr(parsed, "language_id", None) or (caller_info.language_id if caller_info else None)
        # Scoping guards (Spec 3): another language, test code or vendored
        # code is never a candidate unless the caller is in that same
        # partition (`_fallback_candidate_allowed`).
        # A call on another object (`adapter.send()` inside `Session.send`)
        # is never the caller itself - the recursion guard the unique-name
        # link below already applied, now for every fallback: the caller
        # stays out of the candidate set, so a family root or a score can
        # still pick the real target instead.
        bare_or_self = len(segments) == 1 or (len(segments) == 2 and segments[0] in SELF_TOKEN_TEXT.get(lang, ()))
        candidates = [
            c for c in self.symbol_table.candidates_for_simple_name(simple_name)
            if _fallback_candidate_allowed(self._path_partition(parsed.path), lang, self._path_partition(c.file), c.language_id)
            and (bare_or_self or c.qualified_name != caller_qname)
        ]
        # A dependency header is a candidate only when the caller's own code
        # offers none: `adapter.send()` in requests stays inside requests'
        # own `send` family, while `conn.urlopen()` - defined only in the
        # urllib3 header - still crosses the package boundary.
        own_code = [c for c in candidates if self._path_partition(c.file) != "dependency"]
        if own_code:
            candidates = own_code
        builtin_named = len(segments) >= 2 and simple_name in _BUILTIN_METHOD_NAMES.get(lang, ())
        own_receiver = len(segments) == 2 and segments[0] in SELF_TOKEN_TEXT.get(lang, ())
        if builtin_named and (len(candidates) >= 2 or (candidates and not own_receiver)):
            # Receiver type unknown and the method name is one the
            # language's own builtin types define (`options.get(...)`,
            # `w.capitalize()`): the receiver may well be the builtin, so
            # no repo method is guessed - not even a unique one - only the
            # honest UnresolvedPolymorphic sentinel. `this.set(...)` on an
            # untyped prototype object is the object's own method, not a
            # possible builtin, so a unique candidate still links there.
            # Typed receivers (builtins included) are resolved before this
            # fallback and are unaffected.
            self._same_object_or_sentinel(caller_qname, call_node, parsed, module, lang, segments, candidates)
            return
        if len(segments) >= 2 and len(candidates) >= 2:
            family_root = self._single_family_root(candidates, simple_name)
            if family_root is not None:
                # Every repo definition of this method name lives in one
                # class family (a root class and the subclasses that
                # override it), so any receiver that has this method is a
                # member of that family: link the root as a best-effort
                # call and let virtual-dispatch expansion add the
                # overrides. Same scope guard as the unique-name fallback.
                if caller_info is None or _shares_package_scope(caller_info.module, self.symbol_table.get(family_root).module):
                    if family_root not in self.graph:
                        self.graph.add_node(family_root, external=False)
                    self.graph.add_edge(caller_qname, family_root, relation="CALLS", kind="TENTATIVE_CALL")
                    self._note_call_site(caller_qname, family_root)
                    self._dispatch_sites.append((caller_qname, family_root))
                return
        if len(candidates) == 1:
            # G44 Conservative Candidate Fallback: a repo-wide receiver-
            # type-unknown call whose method name is unique - link it,
            # but as a best-effort guess, not a confidently-resolved
            # call. Reuses kind="TENTATIVE_CALL", the same already-wired
            # RELATION_TENTATIVE_CALL_WEIGHT=0.60 discount the Go-only
            # unique-receiver fallback already uses (see that fallback's
            # own docstring) - never a new, unrecognized kind that
            # prism.slicer.distance would otherwise price at full CALLS
            # confidence by default.
            #
            # Invariant 4.4 scope guard: never bridge across unrelated
            # subsystems on a bare repo-wide name match alone. Checked
            # here via top-level package/module prefix only
            # (_shares_package_scope) - the brief's other permitted
            # bridge condition ("substance tag overlap") is NOT checked:
            # four-axis tags (prism.semantics.substance et al.) are
            # computed from the *completed* concrete graph, since Role
            # depends on real fan-in/fan-out counts - they do not exist
            # yet during this Pass 2 call-resolution walk, which is what
            # builds that same graph. A known, documented gap, not a
            # silently-skipped check.
            candidate = candidates[0]
            if caller_info is not None and not _shares_package_scope(caller_info.module, candidate.module):
                return
            target = candidate.qualified_name
            # A recursive call is `m()` or `this.m()`. `this.page.goto()`
            # inside `goto` itself, linked only because `goto` is the one
            # repo method with that name, is usually a call on some other
            # object (Playwright's `Page.goto`, `JSON.stringify` inside a
            # `stringify`). Recursion through a linked structure
            # (`this.parent.path()`) is dropped too; a self-edge adds no
            # caller or callee to any slice either way.
            own_receiver = len(segments) == 1 or (
                len(segments) == 2 and segments[0] in SELF_TOKEN_TEXT.get(lang, ())
            )
            if target == caller_qname and not own_receiver:
                return
            if target not in self.graph:
                self.graph.add_node(target, external=False)
            self.graph.add_edge(caller_qname, target, relation="CALLS", kind="TENTATIVE_CALL")
            self._note_call_site(caller_qname, target)
            return
        if len(candidates) < 2:
            return

        args_node = call_node.child_by_field_name("arguments") or call_node.child_by_field_name("argument_list")
        call_args_count = len(args_node.named_children) if args_node is not None else 0
        caller_file = parsed.path

        # Zero-Debt Hardening Pass (Task 4): `score_candidate` is a
        # discrete weighted sum over a small number of possible inputs
        # (namespace in {0,1}, locality in {1.0, 0.6, 0.2}, a discrete
        # arity match) - two candidates neither the caller's own file/
        # package nor an imported module score *identically*, which is
        # the common case, not an edge case, for a call site whose real
        # candidates are all equally unrelated (every function sharing a
        # bare 1-2 character name across a minified JS vendor file, say -
        # exactly the scenario this real, measured nondeterminism was
        # found in: prism.semantics.extractor.compute_feature_masks_
        # cached's own cache-parity test flaking on symbols reached
        # through exactly this ambiguous-call path). `> best_score`
        # alone leaves a tie's winner to whichever candidate happened to
        # be first in `candidates` - itself Pass 1's own symbol-
        # registration order, never guaranteed stable run to run. Sorting
        # candidates canonically first makes the winner of a genuine tie
        # deterministic (the alphabetically-first qualified name),
        # without changing which candidate wins a real, non-tied score.
        # A scored (confident) link needs the candidate in the caller's own
        # top-level package or its module imported directly - importing a
        # parent package (`import tornado`) no longer makes every internal
        # module's same-named method a full-score candidate.
        scorable = [
            c for c in candidates
            if caller_info is None or _shares_package_scope(caller_info.module, c.module) or _imports_module_directly(c, import_map)
        ]
        best_candidate: SymbolInfo | None = None
        best_score = -1.0
        for candidate in sorted(scorable, key=lambda c: c.qualified_name):
            ns = namespace_match(candidate, module, import_map)
            loc = locality_distance(candidate, caller_file, module)
            param_count = self._param_count(candidate.qualified_name, candidate.language_id, candidate.kind == "method")
            arity = arity_match(param_count, call_args_count)
            score = score_candidate(ns, arity, loc)
            if score > best_score:
                best_score = score
                best_candidate = candidate

        if best_candidate is not None and best_score >= POLYSEMY_THRESHOLD:
            target = best_candidate.qualified_name
            if target not in self.graph:
                self.graph.add_node(target, external=False)
            # `via`: chosen by name scoring, the receiver's type unknown (Phase 3: `prism_find_references` lists it
            # as a possible reference, not a resolved one); the edge's relation and weight are unchanged
            self.graph.add_edge(caller_qname, target, relation="CALLS", via="name_match")
            self._note_call_site(caller_qname, target)
            return

        self._same_object_or_sentinel(caller_qname, call_node, parsed, module, lang, segments, candidates)

    def _same_object_or_sentinel(
        self, caller_qname: str, call_node: Node, parsed: ParsedFile, module: str, lang: str | None,
        segments: list[str], candidates: list[SymbolInfo],
    ) -> None:
        """Where the name rules give up on `this.m()`, the JS/TS same-object
        rule (`_same_object_method`) can still name the target; else the
        UnresolvedPolymorphic sentinel. Only here, so every call the name
        rules already resolve keeps its link and its confidence. Tentative:
        `this` is `obj` only when the function runs as `obj.f()`, and an
        object made from it (`Object.create(res)`) may override `m`."""
        target = self._same_object_method(caller_qname, segments, parsed, module, lang)
        if target is None:
            self._emit_polymorphic_sentinel(caller_qname, call_node, parsed, segments[-1], candidates)
            return
        if target not in self.graph:
            self.graph.add_node(target, external=False)
        self.graph.add_edge(caller_qname, target, relation="CALLS", kind="TENTATIVE_CALL")
        self._note_call_site(caller_qname, target)

    def _emit_polymorphic_sentinel(
        self, caller_qname: str, call_node: Node, parsed: ParsedFile, simple_name: str, candidates: list[SymbolInfo]
    ) -> None:
        """Link a genuinely ambiguous call site to an UnresolvedPolymorphic
        sentinel listing every repo candidate, rather than to any one guess."""
        caller_file = parsed.path
        line = call_node.start_point[0] + 1
        sentinel_id = unresolved_polymorphic_node_id(simple_name, caller_file, line)
        if sentinel_id not in self.graph:
            self.graph.add_node(
                sentinel_id,
                sentinel_type="unresolved_polymorphic",
                identifier=simple_name,
                candidates=sorted(c.qualified_name for c in candidates),
                call_site_file=caller_file,
                call_site_line=line,
                external=True,
            )
        self.graph.add_edge(caller_qname, sentinel_id, relation="CALLS")

    # -- INSTANTIATES via `new X()` (JS/TS/Java/C#) ----------------------- #
    _NEW_EXPRESSION_TYPES = frozenset({"new_expression", "object_creation_expression"})

    def _link_new_expression_instantiations(
        self, caller_qname: str, def_node: Node, parsed: ParsedFile, module: str, import_map: LocalImportMap
    ) -> None:
        lang = parsed.language_id
        new_types = {t for t in self._NEW_EXPRESSION_TYPES if t != CALL_NODE_TYPE.get(lang)}
        if not new_types:
            return
        for new_node in iter_scoped_nodes(def_node, new_types, lang):
            self._call_site = [new_node.start_point[0] + 1, new_node.start_point[1]]
            ctor_segments = _constructor_call_segments(new_node, lang, parsed.source)
            if ctor_segments is None and new_node.type == "new_expression":
                ctor_node = new_node.child_by_field_name("constructor")
                if ctor_node is not None:
                    ctor_segments = flatten_reference_chain(ctor_node, parsed.source, lang)
            if not ctor_segments:
                continue
            target = self._resolve_reference_chain(ctor_segments, module, import_map)
            if not self._is_known_class(target):
                continue
            if target not in self.graph:
                self.graph.add_node(target, external=False)
            self.graph.add_edge(caller_qname, target, relation="INSTANTIATES")
            self._note_call_site(caller_qname, target)

    # -- READS_STATE (Python only - see module docstring) ------------------ #
    def _link_state_reads(
        self, caller_qname: str, def_node: Node, parsed: ParsedFile, module: str, enclosing_class: str | None,
        self_tokens: set[str],
    ) -> None:
        if enclosing_class is None:
            return
        lang = parsed.language_id
        attr_type = "attribute"
        assign_type = ASSIGNMENT_NODE_TYPE.get(lang)
        call_type = CALL_NODE_TYPE.get(lang)
        for attr_node in iter_scoped_nodes(def_node, {attr_type}, lang):
            segments = flatten_reference_chain(attr_node, parsed.source, lang)
            if not segments or len(segments) != 2 or segments[0] not in self_tokens:
                continue
            parent = attr_node.parent
            if parent is None:
                continue
            # Skip write targets (`self.x = ...`) and call callees
            # (`self.x()`) - both are already CALLS/attribute-definition
            # edges elsewhere; READS_STATE is specifically for reading an
            # attribute's *value* (`if self.x:`, `return self.x`, `y =
            # self.x`, ...).
            # tree-sitter's Python bindings return a fresh wrapper object
            # per access, so `is` never matches even for the identical
            # underlying node - `.id` (or `==`, which tree-sitter defines
            # to compare the same way) is the correct identity check here.
            left = parent.child_by_field_name("left") if parent.type == assign_type else None
            if left is not None and left.id == attr_node.id:
                continue
            func = parent.child_by_field_name("function") if parent.type == call_type else None
            if func is not None and func.id == attr_node.id:
                continue
            target = f"{enclosing_class}.{segments[1]}"
            if target not in self.symbol_table:
                continue
            if target not in self.graph:
                self.graph.add_node(target, external=False)
            self.graph.add_edge(caller_qname, target, relation="READS_STATE")

    def _resolve_segments(
        self,
        segments: list[str],
        module: str,
        enclosing_class: str | None,
        import_map: LocalImportMap,
        class_instance_map: InstanceTypeMap,
        func_instance_map: InstanceTypeMap,
        self_tokens: set[str],
        lang: str | None = None,
    ) -> str | None:
        self._last_resolution_was_tentative = False
        self._last_resolution_was_ambiguous = False
        self._last_resolution_was_builtin_receiver = False
        self._last_resolution_was_dispatch = False
        self._last_resolution_was_unbound_local = False
        self._last_resolution_alternatives = ()
        self._last_unresolved_self = None
        # A function-local name (parameter, assignment/loop/`with` target)
        # shadows every same-named module-level symbol and import, so with
        # no type binding of its own it must never be looked up through
        # Rule D - that is how `client.post()` used to land on an unrelated
        # `<Class>.client.post`.
        local_root = func_instance_map.is_local(segments[0])
        if len(segments) == 1:
            if local_root:
                # `callback()` on a parameter/local: the callee is whatever
                # value the name holds, not the module function of that name.
                self._last_resolution_was_unbound_local = True
                return None
            return self._resolve_reference_chain(segments, module, import_map)

        method = segments[-1]
        receiver_segments = segments[:-1]
        receiver_key = ".".join(receiver_segments)

        if receiver_segments[0] in self_tokens:
            # Phase B (G41): `func_instance_map` wins over `class_instance_map`
            # on a hit, same precedence as before - ambiguity is checked
            # against whichever map actually supplied the candidate, not
            # both unconditionally (a name ambiguous in one scope but not
            # the one that actually resolved it should not be flagged).
            source_map = func_instance_map if func_instance_map.resolve(receiver_key) is not None else class_instance_map
            candidate = source_map.resolve(receiver_key)
            ambiguous = source_map.is_ambiguous(receiver_key)
            union = source_map.union_members.get(receiver_key)
            if candidate and union:
                candidate = self._union_member_for(union, method)
                ambiguous = False
            if candidate:
                self._record_member_alternatives(source_map, receiver_key, candidate, method)
                if ambiguous:
                    # G41 Invariant 3: branching initialization bound
                    # `self.<attr>` to more than one concrete class -
                    # reduced confidence, not a clean single-type
                    # resolution. Reuses the existing kind="TENTATIVE_CALL"
                    # marker (see phase-b-g44's commit for why: any kind
                    # `prism.slicer.distance` doesn't recognize silently
                    # defaults to full CALLS-level confidence, the opposite
                    # of "reduced" - there is no separate "AMBIGUOUS_CHAIN"
                    # discount wired into that module, and adding one is
                    # out of Phase B's scope).
                    self._last_resolution_was_ambiguous = True
                if func_instance_map.is_inferred(receiver_key) or class_instance_map.is_inferred(receiver_key):
                    self._last_resolution_was_tentative = True
                self._last_resolution_was_dispatch = True
                return self._inherited_method(candidate, method)
            if func_instance_map.is_builtin(receiver_key) or class_instance_map.is_builtin(receiver_key):
                # Builtin-Receiver Exclusion fix: `self.<attr>` is known
                # to hold a Python builtin container/primitive
                # (`self.field_names = set()`), never a real class -
                # `<attr>.<method>()` must never fall through to the
                # enclosing class's own MRO lookup below (which exists
                # for the different case of `self.<method>()` itself)
                # or, back in `_resolve_calls_in_function`, to the G44
                # bare-name/polysemy fallback.
                self._last_resolution_was_builtin_receiver = True
                return None
            if len(receiver_segments) == 1 and enclosing_class:
                # `self.<method>()` dispatches on the run-time class, which
                # may be any subclass of `enclosing_class`.
                self._last_resolution_was_dispatch = True
                direct = f"{enclosing_class}.{method}"
                if direct in self.symbol_table:
                    return direct
                # `self.<method>()` where `<method>` isn't declared
                # directly on `enclosing_class` itself - a real, common
                # case for an inherited (and not overridden) method
                # (Issue #9's "phantom method" failure: `self.validate()`
                # calling a base class's `validate` had no reachable
                # definition). Walk the MRO ancestor chain for the
                # nearest real definition rather than returning a guessed
                # name that isn't actually in the symbol table.
                for ancestor in self._mro_ancestors(enclosing_class):
                    inherited = f"{ancestor}.{method}"
                    if inherited in self.symbol_table:
                        return inherited
                if lang == LanguageID.PYTHON and not (self._unresolved_base_of(enclosing_class) is None
                                                      and self._has_external_base(enclosing_class)):
                    # R7: no class in the known hierarchy defines it and no external base can - never return the
                    # guessed name (it became a confident edge to a node that does not exist); the caller links
                    # possible targets instead (`_link_unresolved_self_call`). With an external base (and no
                    # unresolved one) the method is inherited from outside the repository: `Class.m` names that
                    # external method, as before (the offline summaries resolve it through the base's headers).
                    self._last_unresolved_self = (enclosing_class, method)
                    return None
                return direct
            return self._resolve_by_attribute(receiver_segments[-1], method) or self._resolve_by_receiver_name(
                receiver_segments[-1], method
            )

        candidate = func_instance_map.resolve(receiver_key) or class_instance_map.resolve(receiver_key)
        source_map = func_instance_map if func_instance_map.resolve(receiver_key) is not None else class_instance_map
        union = source_map.union_members.get(receiver_key)
        if candidate and union:
            candidate = self._union_member_for(union, method)
        if candidate:
            self._record_member_alternatives(source_map, receiver_key, candidate, method)
        if func_instance_map.is_builtin(receiver_key) or class_instance_map.is_builtin(receiver_key):
            # Builtin-Receiver Exclusion fix: a local variable known to
            # hold a Python builtin container/primitive
            # (`field_names = set()`) - never a real class, so
            # `<var>.<method>()` must never fall through to
            # `_resolve_reference_chain`'s module-level lookup below or,
            # back in `_resolve_calls_in_function`, to the G44 bare-name/
            # polysemy fallback (the real bug this fix targets: a call
            # like `field_names.add(...)`/`field_names.difference(...)`
            # was resolving, with high confidence, to an unrelated
            # same-named method elsewhere in a large corpus - e.g.
            # `GeometryCollection.add`/`QuerySet.difference` for a call
            # inside `django.db.models.base.Model.save`).
            self._last_resolution_was_builtin_receiver = True
            return None
        if candidate:
            self._last_resolution_was_dispatch = True
            if func_instance_map.is_inferred(receiver_key) or class_instance_map.is_inferred(receiver_key):
                self._last_resolution_was_tentative = True
            direct_candidate = f"{candidate}.{method}"
            # Item 5/7 (second post-implementation audit): a Go struct's
            # own type is known here (Item 3 Stage 1's parameter/short-
            # var-decl binding), but the method called isn't declared
            # directly on it - exactly the "promoted method via struct
            # embedding" case, resolved before falling back to this
            # function's pre-existing (every-language) behavior of
            # returning the direct-candidate name regardless of whether
            # it actually exists (the caller registers it as an
            # `external` node when it doesn't - unchanged for every
            # other language, and for Go too when promotion also fails).
            if lang == LanguageID.GO and direct_candidate not in self.symbol_table:
                promoted = self._go_promoted_method(candidate, method)
                if promoted is not None:
                    return promoted
            if direct_candidate not in self.symbol_table:
                # Phase I: Issue #9's "phantom method" fix (see the
                # `self.<method>()` branch above, lines ~2006-2018)
                # generalized from "self" to any instance-typed local
                # variable/parameter this class already tracks via
                # `func_instance_map`/`class_instance_map`. `f =
                # DateField(); f.clean(x)`, where `DateField` inherits
                # `clean` from `Field` without overriding it, previously
                # returned the guessed-but-nonexistent `DateField.clean`
                # unconditionally (registered as an `external` node) -
                # confirmed as a real, repo-wide undercount: Django's
                # own `django.forms.fields.Field.clean` blast-radius
                # ground truth task (37 real callers, mostly exactly
                # this "typed local variable calling an inherited
                # method" shape) was only finding 2 before this fix. A
                # no-op for Go (no EXTENDS/IMPLEMENTS edges are ever
                # built there - `_mro_ancestors` always returns `[]`),
                # so this never interferes with the Go-specific
                # promoted-method check just above.
                for ancestor in self._mro_ancestors(candidate):
                    inherited = f"{ancestor}.{method}"
                    if inherited in self.symbol_table:
                        return inherited
            return direct_candidate

        resolved_receiver = None if local_root else self._resolve_reference_chain(receiver_segments, module, import_map)
        if resolved_receiver:
            target = f"{resolved_receiver}.{method}"
            if target not in self.symbol_table:
                # `requests.post(...)`: the receiver is a package whose
                # `__init__` only re-exports `post` (`from .api import
                # post`). Follow the facade to the real definition, the
                # same barrel lookup `_resolve_reference_chain` applies to
                # a full dotted reference.
                origin = resolve_export(resolved_receiver, method, self.export_registry, self.symbol_table)
                if origin is not None:
                    return origin
            return target
        if len(receiver_segments) >= 2:
            by_attr = self._resolve_by_attribute(receiver_segments[-1], method)
            if by_attr is not None:
                return by_attr
        else:
            alias = func_instance_map.attr_aliases.get(receiver_key)
            if alias is not None:
                by_attr = self._resolve_by_attribute(alias, method)
                if by_attr is not None:
                    return by_attr
        named = self._resolve_by_receiver_name(receiver_segments[-1], method)
        if named is not None:
            return named

        # Item 3 (second post-implementation audit) Stage 2: Go-only
        # Codebase-Unique Receiver Fallback. Reached only when Stage 1
        # (parameter/short-var-declaration type tracking) couldn't
        # resolve `receiver_key`'s type locally - if the call site is
        # still receiver-shaped (`receiver_segments[0]` isn't a known
        # import alias, ruling out a package-qualified call like
        # `gin.Default()`) and *exactly one* struct type anywhere in the
        # repository defines a method of this exact simple name, bind to
        # it as a best-effort guess rather than dropping the call
        # entirely - flagged as tentative (lower structural weight, see
        # `RELATION_TENTATIVE_CALL_WEIGHT` in `prism.slicer.distance`) so
        # it never outranks a confidently-resolved neighbor. Multiple
        # same-named methods on different structs is exactly the
        # ambiguous case this does *not* guess through.
        if lang == LanguageID.GO and import_map.resolve(receiver_segments[0]) is None:
            unique = self._go_unique_receiver_for_method(method)
            if unique is not None:
                self._last_resolution_was_tentative = True
                return unique
        return None

    def _record_member_alternatives(self, instance_map: InstanceTypeMap, receiver_key: str, chosen: str, method: str) -> None:
        """With `dispatch_all_members`, every other class `receiver_key` may
        hold (union annotation or branch bindings) contributes its own
        `method`, where defined."""
        if not self.dispatch_all_members:
            return
        members = instance_map.union_members.get(receiver_key) or instance_map.branch_members.get(receiver_key) or ()
        alternatives = []
        for member in members:
            if member == chosen:
                continue
            target = self._inherited_method(member, method)
            if target in self.symbol_table and target not in alternatives:
                alternatives.append(target)
        self._last_resolution_alternatives = tuple(alternatives)

    def _inherited_method(self, cls: str, method: str) -> str:
        """`cls.method` where it is defined - on `cls` itself or the nearest
        MRO ancestor (a mixin's `get` for `redis.Redis().get`) - else the
        direct name, as before."""
        direct = f"{cls}.{method}"
        if direct not in self.symbol_table:
            for ancestor in self._mro_ancestors(cls):
                if f"{ancestor}.{method}" in self.symbol_table:
                    return f"{ancestor}.{method}"
        return direct

    def _union_member_for(self, members: tuple[str, ...], method: str) -> str:
        """The first member of a `Union[...]` binding that defines `method`
        (directly or inherited), else the first member. Union-bound names
        are `inferred`, so the call links as `TENTATIVE_CALL` either way."""
        for member in members:
            if f"{member}.{method}" in self.symbol_table or any(
                f"{ancestor}.{method}" in self.symbol_table for ancestor in self._mro_ancestors(member)
            ):
                return member
        return members[0]

    def _go_promoted_method(self, struct_qname: str, method: str) -> str | None:
        """Item 7 (second post-implementation audit): Go's real method-
        resolution shadowing rules, via breadth-first search over
        `EMBEDS` edges with explicit depth tracking - deliberately not
        called MRO anywhere (Go's rules are shadowing-by-depth, not C3
        linearization):

        - A method declared directly on `struct_qname` itself always
          wins (checked by this function's one caller *before* calling
          it, via `direct_candidate in self.symbol_table` - not
          re-checked here).
        - Among embedded types, the *nearest* embedding depth wins -
          `type T struct { A; B }` where only `A` (depth 1) defines
          `M()` resolves `t.M()` to `A.M`, even if `A` itself embeds
          another type at depth 2 that also defines `M()`.
        - A collision *at the same depth* (two directly-embedded types
          both defining the same method name) is ambiguous and is never
          guessed - real Go itself refuses to compile `t.M()` in that
          shape without explicit qualification
          (`self._last_go_embedded_collision` is set to `method` for
          this case specifically, so a caller/test can distinguish "no
          promoted method exists at all" from "found, but ambiguous",
          both of which return `None` here).
        """
        self._last_go_embedded_collision = None
        visited = {struct_qname}
        queue = [(struct_qname, 0)]
        by_depth: dict[int, list[str]] = {}
        while queue:
            node, depth = queue.pop(0)
            for _source, target, data in self.graph.out_edges(node, data=True):
                if data.get("relation") != "EMBEDS" or target in visited:
                    continue
                visited.add(target)
                candidate = f"{target}.{method}"
                if candidate in self.symbol_table:
                    by_depth.setdefault(depth + 1, []).append(candidate)
                queue.append((target, depth + 1))
        if not by_depth:
            return None
        nearest = by_depth[min(by_depth)]
        if len(nearest) == 1:
            return nearest[0]
        self._last_go_embedded_collision = method
        return None

    def _go_unique_receiver_for_method(self, method: str) -> str | None:
        """The single qualified Go method `<Module>.<Type>.<method>` if
        exactly one such method exists anywhere in the whole repository's
        symbol table, else `None` (zero or multiple candidates - never
        guessed). Backs Item 3 Stage 2's tentative-call fallback; marked
        specially by the caller (`_resolve_calls_in_function`) so the
        resulting edge carries `kind="TENTATIVE_CALL"`, not treated the
        same as a normal resolved call.
        """
        registry = self._go_method_registry()
        candidates = registry.get(method)
        if candidates is None or len(candidates) != 1:
            return None
        return candidates[0]

    def _go_method_registry(self) -> dict[str, list[str]]:
        """Simple method name -> every qualified Go method of that name
        anywhere in the repo (`Context.JSON` -> `["main.Context.JSON",
        "otherpkg.Handler.JSON"]` if two unrelated structs both happen to
        define a `JSON` method) - built once, lazily, and cached; Pass 1
        (global definition collection) must be complete before this is
        ever called, which it always is by the time Pass 2 call
        resolution runs. Item 14: double-checked against
        `_lazy_cache_lock`, same as `calls_graph`.
        """
        if self._go_method_registry_cache is None:
            with self._lazy_cache_lock:
                if self._go_method_registry_cache is None:
                    registry: dict[str, list[str]] = {}
                    for symbol in self.symbol_table:
                        if symbol.kind == "method" and symbol.language_id == LanguageID.GO:
                            simple_name = symbol.qualified_name.rsplit(".", 1)[-1]
                            registry.setdefault(simple_name, []).append(symbol.qualified_name)
                    self._go_method_registry_cache = registry
        return self._go_method_registry_cache


_LOCAL_VAR_DECLARATOR_TYPE: dict[str, str] = {
    LanguageID.JAVA: "variable_declarator",
    LanguageID.CSHARP: "variable_declarator",
    # Phase J: JS/TS/TSX's `const c = new Circle()`/`let c = new Circle()`
    # is the same "typed local variable declaration" shape as Java/C#'s
    # own `variable_declarator` (tree-sitter's grammar happens to reuse
    # the identical node-type name), not a bare reassignment
    # (`ASSIGNMENT_NODE_TYPE`, which only matches `c = new Circle()`
    # with no preceding `const`/`let`/`var`) - both loops in
    # `_build_function_instance_map` already run for every language in
    # `instance_binding_langs` below, so adding this entry is what
    # actually turns the existing declarator-scanning loop on for these
    # three languages, rather than needing a separate one.
    LanguageID.JAVASCRIPT: "variable_declarator",
    LanguageID.TYPESCRIPT: "variable_declarator",
    LanguageID.TSX: "variable_declarator",
}


_LITERAL_ANNOTATION = re.compile(r"""^(?:\w+\.)*Literal\[\s*(['"])(.*?)\1\s*\]$""")


def _string_arguments(call_node: Node, source: bytes) -> tuple[str | None, dict[str, str]]:
    """A Python call's first positional argument when it is a plain string
    literal, and its keyword arguments that are."""
    args = call_node.child_by_field_name("arguments")
    positional, keywords = None, {}
    for i, arg in enumerate(args.named_children if args is not None else ()):
        if arg.type == "keyword_argument":
            name, value = arg.child_by_field_name("name"), arg.child_by_field_name("value")
            text = _plain_string(value, source)
            if name is not None and text is not None:
                keywords[node_text(name, source)] = text
        elif i == 0:
            positional = _plain_string(arg, source)
    return positional, keywords


def _plain_string(node: Node | None, source: bytes) -> str | None:
    if node is None or node.type != "string":
        return None
    parts = [c for c in node.named_children if c.type == "string_content"]
    if len(parts) > 1 or any(c.type == "interpolation" for c in node.named_children):
        return None
    return node_text(parts[0], source) if parts else ""


def _first_literal_parameter(def_node: Node, source: bytes) -> tuple[str, str] | None:
    """`(name, value)` of a function's first parameter annotated
    `Literal["value"]` (after `self`/`cls`), else `None`."""
    params = def_node.child_by_field_name("parameters")
    for param in params.named_children if params is not None else ():
        if param.type not in ("typed_parameter", "typed_default_parameter"):
            continue
        ann = param.child_by_field_name("type")
        name_node = param.child_by_field_name("name") or (param.named_children[0] if param.named_children else None)
        match = _LITERAL_ANNOTATION.match(node_text(ann, source).strip()) if ann is not None else None
        if match is not None and name_node is not None:
            return node_text(name_node, source), match.group(2)
        return None  # the first annotated parameter is not a Literal
    return None


def _declarator_value_node(declarator: Node) -> Node | None:
    """The initializer expression of a `variable_declarator`
    (`Type name = <value>;`), if any. Java's grammar exposes it as a
    "value" field; C#'s grammar does not assign the initializer a field
    name at all (confirmed empirically - `child_by_field_name("value")`
    returns None even though the child node is present as the third
    positional child, after the name identifier and the "=" token) - so
    this falls back to the second *named* child, since "=" itself is
    unnamed and the declared name is always first.
    """
    value = declarator.child_by_field_name("value")
    if value is not None:
        return value
    named = [c for c in declarator.children if c.is_named]
    return named[1] if len(named) > 1 else None


def _go_type_identifier_text(type_node: Node | None, source: bytes) -> str | None:
    """The bare `type_identifier` text of a Go parameter/receiver `type`
    field, unwrapping one level of `pointer_type` if present (`*Context`
    and `Context` both resolve to `"Context"` - Go's method-set rules
    treat a pointer and value receiver of the same named type as
    methods of that one type, so the qualified name this feeds into
    (Issue B1) should not fork on the pointer sigil). Returns `None` for
    anything else this doesn't model - a qualified type from another
    package (`pkg.Context`), a generic instantiation, a slice/map/
    interface type - rather than guessing.
    """
    if type_node is None:
        return None
    if type_node.type == "pointer_type":
        type_node = type_node.named_children[0] if type_node.named_children else None
    if type_node is None or type_node.type != "type_identifier":
        return None
    return node_text(type_node, source)


def outer_definition_node(node: Node, lang: str) -> Node:
    """The node whose own `start_point`/`end_point` should be used for a
    captured definition's `line_range` - `node` itself, unless it's
    wrapped by something whose line ought to be the reported start
    instead: Python's `@decorator` wrapper (`DECORATED_WRAPPER_TYPES`), or
    (property-assigned function/arrow definitions) the `assignment_
    expression` whose `right:` side `node` is, so a definition like
    `app.handle = function handle(...) {}` reports starting at `app.handle
    =`, not at the bare `function` keyword.

    Used by both `_register_definition` (the cold-build path) and
    `prism.runtime.index_cache._rehydrate_def_nodes` (the cache-hit path,
    which re-runs this same "definitions" query against a fresh parse and
    has to land on the *identical* line for its start-line join key to
    find the symbol a cold build already registered) - a real bug, found
    the same way `_rehydrate_def_nodes`'s own docstring already documents
    G38/G-cache-1 were found: this fix's own new capture shape initially
    only updated the cold-build side, leaving the rehydration side
    computing a *different* line for the exact same symbol (`node`'s own
    start line, not the assignment's) - invisible until a repo containing
    property-assigned functions was indexed a second time in one process,
    at which point every such symbol's `_def_nodes` entry silently failed
    to repopulate (confirmed directly against django's vendored
    `select2.full.js`, which uses this exact idiom).
    """
    wrapper_types = DECORATED_WRAPPER_TYPES.get(lang, set())
    parent = node.parent
    if parent is not None and parent.type in wrapper_types:
        return parent
    assign_type = ASSIGNMENT_NODE_TYPE.get(lang)
    if (
        assign_type is not None
        and parent is not None
        and parent.type == assign_type
        and parent.child_by_field_name("right") == node
    ):
        return parent
    if lang in _JS_LANGUAGES and parent is not None and parent.type == "variable_declarator" \
            and parent.child_by_field_name("value") == node:
        # `export const f = () => {}`: the statement, export included, so the
        # line range (and every slice and card made from it) starts where the
        # declaration does and the JSDoc above it is adjacent. A statement
        # declaring several names (`const a = 1, f = () => {}`) reports the
        # declarator alone - the statement is not this function's.
        stmt = parent.parent
        if stmt is None or stmt.type not in ("lexical_declaration", "variable_declaration") \
                or sum(1 for c in stmt.named_children if c.type == "variable_declarator") != 1:
            return parent
        if stmt.parent is not None and stmt.parent.type == "export_statement":
            return stmt.parent
        return stmt
    return node


#: Function node types a JS/TS `const`/`let`/`var` declarator can bind
#: (`_JS_CONST_BOUND_FUNCTION_DEFINITION` in `prism.parser.queries`).
JS_BOUND_FUNCTION_TYPES = frozenset({"arrow_function", "function_expression", "generator_function"})
_JS_LANGUAGES = frozenset({LanguageID.JAVASCRIPT, LanguageID.TYPESCRIPT, LanguageID.TSX})


def _declarator_bound_function_name(node: Node, parsed: ParsedFile) -> Node | None:
    """The binding name of a function bound by declaration (`const f = () =>
    {}`, `export const f = function g() {}` -> `f`), or `None`. It wins over a
    function expression's own internal name: callers and importers use the
    binding; `g` is only visible inside its own body."""
    if parsed.language_id not in _JS_LANGUAGES or node.type not in JS_BOUND_FUNCTION_TYPES:
        return None
    parent = node.parent
    if parent is None or parent.type != "variable_declarator" or parent.child_by_field_name("value") != node:
        return None
    name = parent.child_by_field_name("name")
    return name if name is not None and name.type == "identifier" else None


def _property_assigned_function_name(node: Node, parsed: ParsedFile) -> Node | None:
    """The property name a `function_expression`/`arrow_function` with no
    `name:` field of its own was assigned to (`app.handle = function
    handle(...) {}` names itself already and never reaches this - it's the
    anonymous-function-expression and arrow-function cases, e.g. `app.use
    = function(fn) {}` / `app.route = (path) => {}`, that have no internal
    name at all and fall back to this).

    `None` unless `node` is exactly the `right:` side of an
    `assignment_expression` whose `left:` is a plain, dotted property
    access (`ATTRIBUTE_NODE_TYPE`/`ATTR_PROPERTY_FIELD` - reusing the same
    per-language tables `flatten_reference_chain` uses, rather than a
    JS-specific literal, even though only JS/TS/TSX's query set ever
    captures a node shape this gets called on today). A *computed*
    property (`app[method] = function(){}`) parses as a different node
    type for `left:` and is deliberately excluded - see the comment above
    `_JS_PROPERTY_ASSIGNED_FUNCTION_DEFINITION` in `queries.py`.
    """
    lang = parsed.language_id
    assign_type = ASSIGNMENT_NODE_TYPE.get(lang)
    parent = node.parent
    if assign_type is None or parent is None or parent.type != assign_type:
        return None
    # `Node` equality is structural (`==`), not object identity (`is`) -
    # the tree-sitter Python bindings hand back a fresh wrapper object on
    # every `child_by_field_name`/`children` access, even for the same
    # underlying node (confirmed directly), so an `is` comparison here
    # would silently and always be `False`.
    if parent.child_by_field_name("right") != node:
        return None
    left = parent.child_by_field_name("left")
    if left is None or left.type != ATTRIBUTE_NODE_TYPE.get(lang):
        return None
    return left.child_by_field_name(ATTR_PROPERTY_FIELD.get(lang))


#: Languages whose nested function definitions are qualified under their
#: enclosing function (Fix C).
_CLOSURE_SCOPED_LANGUAGES = frozenset({LanguageID.PYTHON, LanguageID.JAVASCRIPT, LanguageID.TYPESCRIPT, LanguageID.TSX})


#: Bound on name/attribute hops when tracing which class a value holds (Fix D).
_CLASS_VALUE_MAX_DEPTH = 10


def _own_assignments(func_node: Node):
    """Assignment nodes in a function's own body (not in nested functions,
    classes or lambdas)."""
    body = func_node.child_by_field_name("body")
    stack = list(body.named_children) if body is not None else []
    while stack:
        node = stack.pop()
        if node.type in ("function_definition", "class_definition", "lambda", "decorated_definition"):
            continue
        if node.type == "assignment":
            yield node
        stack.extend(node.named_children)


def _assigned_property_names(node: Node, parsed: ParsedFile) -> list[str]:
    """Every dotted property a function node is bound to by assignment,
    innermost first: `res.set = res.header = function header() {}` parses
    as `assignment(res.set, assignment(res.header, function))`, and both
    `header` and `set` name the same function at runtime. Empty unless the
    node is the `right:` side of a dotted-property assignment (a computed
    `app[method] = ...` property is a runtime value - excluded, as in
    `_property_assigned_function_name`)."""
    return [prop for _obj, prop in _assigned_properties(node, parsed)]


def _assigned_properties(node: Node, parsed: ParsedFile) -> list[tuple[str, str]]:
    """`(object, property)` for each assignment in that chain:
    `[("res", "header"), ("res", "set")]` for the example above."""
    lang = parsed.language_id
    assign_type = ASSIGNMENT_NODE_TYPE.get(lang)
    attr_type = ATTRIBUTE_NODE_TYPE.get(lang)
    names: list[tuple[str, str]] = []
    child, parent = node, node.parent
    while assign_type is not None and parent is not None and parent.type == assign_type:
        if parent.child_by_field_name("right") != child:
            break
        left = parent.child_by_field_name("left")
        if left is None or left.type != attr_type:
            break
        prop = left.child_by_field_name(ATTR_PROPERTY_FIELD.get(lang))
        obj = left.child_by_field_name("object")
        if prop is None or obj is None:
            break
        names.append((node_text(obj, parsed.source), node_text(prop, parsed.source)))
        child, parent = parent, parent.parent
    return names


def _python_class_path(class_node: Node, parsed: ParsedFile, class_types, function_types) -> str | None:
    """R7: `Outer.Inner` for a Python class whose body is directly inside other classes' bodies, outermost first; the
    walk stops at a function (a class local to a function or method keeps its own flat name)."""
    names = []
    cursor = class_node
    while cursor is not None:
        if cursor.type in function_types:
            break
        if cursor.type in class_types:
            name_node = cursor.child_by_field_name("name")
            if name_node is None:
                return None
            names.append(node_text(name_node, parsed.source))
        cursor = cursor.parent
    return ".".join(reversed(names)) if names else None


def _enclosing_function_own_name(func_node: Node, parsed: ParsedFile) -> str | None:
    """The name of a function that owns/returns an object literal a
    `method_definition` was found inside (`ENCLOSING_FUNCTION_EXPRESSION_
    TYPES`'s own tRPC `router.ts` use case in `_register_definition`) -
    the function's own `name:` field when it has one (`function
    createRouterInner() {...}`), else the name of the variable it's
    directly assigned to for an anonymous arrow/function expression
    (`const makeRouter = () => {...}`). `None` for a fully anonymous
    expression with neither (an inline callback argument, an IIFE) -
    deliberately not chased any further up the chain; fabricating an
    unstable positional name would be worse than the caller's own
    pre-existing fallback (flat, unscoped registration).
    """
    name_node = func_node.child_by_field_name("name")
    if name_node is not None:
        return node_text(name_node, parsed.source)
    parent = func_node.parent
    if parent is not None and parent.type == "variable_declarator":
        var_name_node = parent.child_by_field_name("name")
        if var_name_node is not None:
            return node_text(var_name_node, parsed.source)
    return None


def _strip_jsonc_comments(text: str) -> str:
    """A minimal, self-contained comment/trailing-comma stripper for
    `tsconfig.json`/`jsconfig.json` - both are conventionally JSONC
    (`//` and `/* */` comments, tolerated trailing commas), which plain
    `json.loads` rejects outright. No third-party JSONC/JSON5 dependency
    is added for this one narrow use; a small hand-rolled state machine
    covers exactly what a real tsconfig ever contains, tracking string
    state so a `//` or trailing comma *inside* a string literal (an
    unusual but legal path value) is never mistaken for a comment/comma
    to strip.
    """
    out: list[str] = []
    i = 0
    n = len(text)
    in_string = False
    while i < n:
        ch = text[i]
        if in_string:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue
        if ch == '"':
            in_string = True
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            i += 2
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
            continue
        out.append(ch)
        i += 1
    stripped = "".join(out)
    # Trailing commas (a literal `,` immediately before a closing `}`/`]`,
    # ignoring whitespace/newlines in between) - real JSON forbids this,
    # JSONC tolerates it and `tsc` itself accepts it in a real tsconfig.
    return re.sub(r",(\s*[}\]])", r"\1", stripped)


def _parse_ts_path_alias_config(tsconfig_path: str) -> "_TsPathAliasConfig | None":
    """Parses one `tsconfig.json`/`jsconfig.json` file into its
    `compilerOptions.paths` mapping, or `None` when the file can't be
    read, isn't valid JSONC, or declares no usable `paths` at all - every
    one of those degrades to "no alias config for this file", never a
    crash (Scope 3's "absence of tsconfig.json degrading gracefully"
    requirement, extended to cover a *present but unusable* one
    identically).

    `extends` (a tsconfig inheriting another's `compilerOptions`) is a
    known, disclosed gap - deliberately not resolved here: doing so
    correctly needs its own base-config lookup (npm-package `extends`
    targets like `"extends": "@tsconfig/node18/tsconfig.json"` resolve
    through `node_modules`, not the filesystem walk `_find_tsconfig_for_
    dir` already does for the project's own configs), a big enough piece
    of real behavior to be its own follow-up rather than folded silently
    into this one. A config that only inherits its `paths` from a base
    config is treated the same as one with no `paths` at all - absent,
    not guessed.
    """
    try:
        with open(tsconfig_path, encoding="utf-8") as f:
            raw = f.read()
    except OSError:
        return None
    try:
        data = json.loads(_strip_jsonc_comments(raw))
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None
    compiler_options = data.get("compilerOptions")
    if not isinstance(compiler_options, dict):
        return None
    raw_paths = compiler_options.get("paths")
    if not isinstance(raw_paths, dict):
        return None
    paths: dict[str, list[str]] = {}
    for pattern, targets in raw_paths.items():
        if not isinstance(pattern, str) or not isinstance(targets, list):
            continue
        string_targets = [t for t in targets if isinstance(t, str)]
        if string_targets:
            paths[pattern] = string_targets
    if not paths:
        return None
    base_url_option = compiler_options.get("baseUrl", ".")
    if not isinstance(base_url_option, str):
        base_url_option = "."
    config_dir = os.path.dirname(tsconfig_path)
    base_url = os.path.normpath(os.path.join(config_dir, base_url_option))
    return _TsPathAliasConfig(base_url=base_url, paths=paths)


def _best_ts_path_alias_match(specifier: str, paths: dict[str, list[str]]) -> tuple[str, str] | None:
    """The best-matching `paths` pattern for `specifier`, as `(pattern,
    matched_wildcard_text)`, or `None` if nothing matches. An exact
    (no-`*`) pattern always wins outright - `tsc` itself never allows more
    than one pattern to contain zero wildcards for the same key anyway.
    Among wildcard patterns, the one with the longest literal prefix wins
    (`tsc`'s own tie-break: a more specific alias must never lose to a
    broader one that happens to also match, e.g. `@/components/*` over a
    catch-all `@/*` for the same specifier).
    """
    if specifier in paths:
        return specifier, ""
    best: tuple[str, str] | None = None
    best_prefix_len = -1
    for pattern in paths:
        if "*" not in pattern:
            continue
        prefix, suffix = pattern.split("*", 1)
        if not specifier.startswith(prefix) or not specifier.endswith(suffix):
            continue
        if len(specifier) < len(prefix) + len(suffix):
            continue
        if len(prefix) > best_prefix_len:
            best_prefix_len = len(prefix)
            best = (pattern, specifier[len(prefix) : len(specifier) - len(suffix)])
    return best


def _ts_path_alias_target_candidates(targets: list[str], matched_text: str, base_url: str) -> list[str]:
    """`targets` (e.g. `["src/*", "lib/*"]`) resolved, in order, against
    `base_url` with `*` substituted by `matched_text` - the caller
    (`ConcreteGraphBuilder._resolve_ts_path_alias`) tries each candidate
    against the real filesystem in this same order, matching `tsc`'s own
    "first target that resolves wins" rule for a multi-target alias.
    """
    candidates = []
    for target in targets:
        resolved = target.replace("*", matched_text) if "*" in target else target
        candidates.append(os.path.normpath(os.path.join(base_url, resolved)))
    return candidates


def _go_receiver_type(method_node: Node, parsed: ParsedFile) -> str | None:
    """The base type name a Go `method_declaration`'s receiver clause
    names (Issue B1) - e.g. `"Context"` for both `func (c *Context)
    M()` (pointer receiver) and `func (c Context) M()` (value
    receiver). `None` for a receiver this doesn't recognize (an
    anonymous/unnamed receiver's type still resolves fine since only the
    `type` field is read; a generic receiver type parameter does not).
    """
    receiver = method_node.child_by_field_name("receiver")
    if receiver is None:
        return None
    param_decl = next((c for c in receiver.named_children if c.type == "parameter_declaration"), None)
    if param_decl is None:
        return None
    return _go_type_identifier_text(param_decl.child_by_field_name("type"), parsed.source)


def _go_composite_literal_type(value_node: Node, source: bytes) -> str | None:
    """The bare type name of a Go composite-literal construction (`Type{}`
    or, unwrapping one level of `&`, `&Type{}`) - Item 3's local
    short-var-declaration binding. `None` for anything else (a bare
    call like `gin.Default()`, a qualified `pkg.Type{}` literal, a
    slice/map literal, ...) - deliberately narrow, not guessed.
    """
    node = value_node
    if node.type == "unary_expression":
        node = node.child_by_field_name("operand")
    if node is None or node.type != "composite_literal":
        return None
    return _go_type_identifier_text(node.child_by_field_name("type"), source)


#: Builtin-Receiver Exclusion fix: Python's own literal-display and
#: comprehension node types that always construct a builtin container or
#: primitive, never a repo-defined class - confirmed directly against a
#: real tree-sitter-python parse (`set()`, not `{1, 2}` empty-set
#: literal syntax, is the only builtin container with no dedicated
#: literal node; it is always a `call` node, handled separately by
#: `_BUILTIN_FACTORY_NAMES` below).
_PYTHON_BUILTIN_LITERAL_NODE_TYPES = frozenset({
    "dictionary", "list", "tuple", "string",
    "set_comprehension", "list_comprehension", "dictionary_comprehension", "generator_expression",
})

#: Bare (unqualified) builtin factory call names - `set()`, `list()`, ...
#: Checked only when the call resolves to nothing else real (see
#: `_is_builtin_container_expr`), so a local class that happens to share
#: one of these names is never misclassified as the builtin.
_BUILTIN_FACTORY_NAMES = frozenset({"set", "list", "dict", "tuple", "frozenset", "bytearray", "bytes", "str"})

def _in_class_body(assign: Node) -> bool:
    """Whether `assign` sits directly in a class body (a class
    attribute), not inside a method."""
    node = assign.parent
    while node is not None:
        if node.type in _CLASS_BODY_OWNER_TYPES:
            return True
        if node.type in _FUNCTION_SCOPE_TYPES:
            return False
        node = node.parent
    return False


_CLASS_BODY_OWNER_TYPES = frozenset({"class_definition", "class_declaration", "class", "class_body"})
_FUNCTION_SCOPE_TYPES = frozenset({
    "function_definition", "function_declaration", "method_definition", "arrow_function", "function_expression",
    "lambda", "method_declaration",
})


#: How many nested calls/assignments `_infer_return_class`/`_expr_class`
#: follow before giving up (each level is memoized per function).
_RETURN_INFERENCE_MAX_DEPTH = 6


@dataclass(frozen=True)
class _AnnotationType:
    """What a Python annotation says about a value: one known class
    (confident), several (a union - best-effort), or a builtin container
    with the known class its iteration yields."""

    classes: tuple[str, ...] = ()
    container: bool = False
    element: str | None = None


#: The `None` member of `Optional[T]` / `T | None` (dropped from unions).
_NONE_ANNOTATION = _AnnotationType()
#: Nesting bound for annotation unwrapping (`Optional["Annotated[T, x]"]`).
_ANNOTATION_MAX_DEPTH = 8
#: Wrappers whose first argument is the value's real type.
_PY_TRANSPARENT_ANNOTATIONS = frozenset({
    "Annotated", "Final", "ClassVar", "Required", "NotRequired", "ReadOnly", "InitVar",
})
#: Builtin/typing sequence and set types: iteration yields the first argument.
_PY_SEQUENCE_ANNOTATIONS = frozenset({
    "list", "List", "tuple", "Tuple", "set", "Set", "frozenset", "FrozenSet", "deque", "Deque",
    "Sequence", "MutableSequence", "Collection", "Iterable", "Iterator", "AbstractSet", "MutableSet",
    "Generator", "AsyncIterable", "AsyncIterator", "AsyncGenerator", "Reversible",
})
#: Builtin/typing mappings: iteration yields the key type (first argument).
_PY_MAPPING_ANNOTATIONS = frozenset({
    "dict", "Dict", "Mapping", "MutableMapping", "DefaultDict", "defaultdict", "OrderedDict", "Counter",
    "ChainMap",
})


def _parse_python_annotation_string(node: Node, source: bytes) -> tuple[Node, bytes] | None:
    """The annotation a string forward reference (`"T"`, `"Optional[T]"`)
    spells, parsed on its own: `(type node, its source)`."""
    content = next((c for c in node.named_children if c.type == "string_content"), None)
    if content is None:
        return None
    text = node_text(content, source).strip()
    if not text or "\n" in text or len(text) > 200:
        return None
    inner_source = f"_: {text}\n".encode()
    tree = get_parser(LanguageID.PYTHON).parse(inner_source)
    statement = tree.root_node.named_children[0] if tree.root_node.named_children else None
    assignment = statement.named_children[0] if statement is not None and statement.named_children else None
    if tree.root_node.has_error or assignment is None or assignment.type != "assignment":
        return None
    type_node = assignment.child_by_field_name("type")
    return (type_node, inner_source) if type_node is not None else None


class _ExprContext:
    """The enclosing function's resolution context for `_expr_class`."""

    __slots__ = ("module", "import_map", "enclosing_class", "lang", "source", "fn_node", "_assignments")

    def __init__(self, module, import_map, enclosing_class, lang, source, fn_node):
        self.module, self.import_map, self.enclosing_class = module, import_map, enclosing_class
        self.lang, self.source, self.fn_node = lang, source, fn_node
        self._assignments = None

    def assignments(self) -> dict:
        """{local name: [assigned value nodes]} for plain `name = value`
        assignments and `const/let name = value` declarations in this
        function."""
        if self._assignments is None:
            out: dict = {}
            assign_type = ASSIGNMENT_NODE_TYPE.get(self.lang)
            if assign_type is not None:
                for assign in iter_scoped_nodes(self.fn_node, {assign_type}, self.lang):
                    left, right = assign.child_by_field_name("left"), assign.child_by_field_name("right")
                    if left is not None and right is not None and left.type == "identifier":
                        out.setdefault(node_text(left, self.source), []).append(right)
            declarator = _LOCAL_VAR_DECLARATOR_TYPE.get(self.lang)
            if declarator is not None:
                for decl in iter_scoped_nodes(self.fn_node, {declarator}, self.lang):
                    name, value = decl.child_by_field_name("name"), _declarator_value_node(decl)
                    if name is not None and value is not None and name.type == "identifier":
                        out.setdefault(node_text(name, self.source), []).append(value)
            self._assignments = out
        return self._assignments


#: Public method names of each language's own builtin container/string
#: types. An attribute call on a receiver of unknown type whose method name
#: is in this set is never guessed onto a same-named repo method (see
#: `ConcreteGraphBuilder._resolve_ambiguous_call`).
_PYTHON_BUILTIN_METHOD_NAMES = frozenset(
    name
    for builtin_type in (dict, list, set, frozenset, str, bytes, bytearray, tuple)
    for name in dir(builtin_type)
    if not name.startswith("_")
)
_JS_BUILTIN_METHOD_NAMES = frozenset({
    # Array
    "at", "concat", "copyWithin", "entries", "every", "fill", "filter", "find", "findIndex", "findLast",
    "findLastIndex", "flat", "flatMap", "forEach", "includes", "indexOf", "join", "keys", "lastIndexOf", "map",
    "pop", "push", "reduce", "reduceRight", "reverse", "shift", "slice", "some", "sort", "splice", "toReversed",
    "toSorted", "toSpliced", "unshift", "values", "with",
    # Map / Set / WeakMap / WeakSet
    "add", "clear", "delete", "get", "has", "set",
    # String
    "charAt", "charCodeAt", "codePointAt", "endsWith", "localeCompare", "match", "matchAll", "normalize",
    "padEnd", "padStart", "repeat", "replace", "replaceAll", "search", "split", "startsWith", "substring",
    "toLowerCase", "toUpperCase", "trim", "trimEnd", "trimStart",
    # Object.prototype / Promise
    "hasOwnProperty", "toString", "valueOf", "then", "catch", "finally",
})
#: R7: names Python binds without an import (`object`, `Exception`, `dict`, ...): an unresolved base named so is
#: external, not a discovery limit.
_PY_BUILTIN_NAMES: frozenset[str] = frozenset(dir(__import__("builtins")))
_BUILTIN_METHOD_NAMES: dict[str, frozenset[str]] = {
    "python": _PYTHON_BUILTIN_METHOD_NAMES,
    "javascript": _JS_BUILTIN_METHOD_NAMES,
    "typescript": _JS_BUILTIN_METHOD_NAMES,
    "tsx": _JS_BUILTIN_METHOD_NAMES,
}

#: `collections.<name>(...)`-qualified factories - restricted to this
#: exact, literal module prefix (not resolved through import aliasing)
#: to avoid ever misclassifying an unrelated same-named local class.
_COLLECTIONS_BUILTIN_FACTORY_NAMES = frozenset({"deque", "defaultdict", "OrderedDict", "Counter", "ChainMap"})


# -- Symbol Role Classification (Phase B: repo-agnostic test-symbol -------- #
# demotion, replacing the hardcoded `_NEVER_PIPELINE_MODULE_PREFIXES`
# module-path blacklist that used to live in
# `prism.packer.submodular_knapsack`). Every pattern below is a naming
# *convention* shared across mainstream xUnit-style test frameworks in
# multiple languages, or a structural AST-shape check - never a literal
# repository path, package name, or framework name (e.g. never
# `"django.test"` or `"tests/"`). See `SymbolRole`'s own docstring
# (`prism.graph.symbol_table`) for why this replaced a path-substring
# check: the old check only fired when a candidate's knapsack novelty
# score was exactly zero, so a test symbol that happened to carry a
# fresh four-axis feature bit sailed straight through it - the confirmed
# root cause of the django_t02_017 budget-crowding case. This
# classification is unconditional on novelty, closing that gap by
# construction rather than by widening the old check's threshold.
#
# Honesty note (not overclaimed): "this is a test" is itself a naming
# convention in every mainstream language - there is no purely
# structural AST primitive for it the way there is for, say, "has a
# return statement." What these patterns avoid is a specific
# repository's or framework's literal string (`"django.test"`); they
# still rely on *conventions* (`TestCase`-suffixed base classes,
# `test_`-prefixed names, `assert`-prefixed calls) that are common to
# unittest/pytest/JUnit/xUnit/Go's `testing` package alike, not to one
# specific project.
_TEST_BASE_CLASS_PATTERN = re.compile(r"^Test|TestCase$")
_TEST_DECORATOR_PATTERN = re.compile(
    r"^(pytest\.)?(fixture|mark\.\w+)$|^parametrize$"
    r"|^(Test|Fact|Theory|Before|After|BeforeEach|AfterEach|BeforeClass|AfterClass)$"
)
_TEST_NAME_PATTERN = re.compile(r"^test_|Test$")
#: Matches Python/JS/TS `assert*`, `self.assert*`, and Go's `t.Fatal(f)?`/
#: `t.Error(f)?` (trailing-segment match via `call_callee_segments`, the
#: same convention `prism.tagger.rules.CALL_SINK_RULES` already uses).
_ASSERTION_CALL_PATTERN = re.compile(r"^assert|^(Fatal|Error)f?$")
_ASSERTION_DENSITY_THRESHOLD = 0.15
#: Go's `func TestXxx(t *testing.T)` / `BenchmarkXxx(b *testing.B)` -
#: structural signal (parameter type text), not a naming-only guess,
#: since Go has neither decorators nor test base classes to check instead.
_GO_TEST_PARAM_TYPE_PATTERN = re.compile(r"testing\.(T|B)\b")
_GO_TEST_FUNC_NAME_PREFIXES = ("Test", "Benchmark", "Example")


def _is_test_shaped_base_classes(class_node: Node, parsed: ParsedFile) -> bool:
    """Python-only (the one language here with a real `superclasses`
    field exposing base-class references directly) - any base class
    whose own simple name matches `_TEST_BASE_CLASS_PATTERN`
    (`unittest.TestCase`, `django.test.TestCase`, a bare `TestX`
    mixin, pytest's `Test*` class convention). Only the base's simple
    name is checked - `flatten_reference_chain` is used purely to strip
    any qualifying prefix (`unittest.TestCase` -> `TestCase`), never
    resolved to a qualified target, so an unresolvable/aliased import
    doesn't suppress the signal the way full resolution would.
    """
    if parsed.language_id != LanguageID.PYTHON:
        return False
    superclasses = class_node.child_by_field_name("superclasses")
    if superclasses is None:
        return False
    for child in superclasses.named_children:
        if child.type == "keyword_argument":
            continue
        segments = flatten_reference_chain(child, parsed.source, LanguageID.PYTHON)
        simple_name = segments[-1] if segments else node_text(child, parsed.source)
        if _TEST_BASE_CLASS_PATTERN.search(simple_name):
            return True
    return False


def _is_go_test_function(node: Node, name: str, parsed: ParsedFile) -> bool:
    """`func TestXxx(t *testing.T)` / `BenchmarkXxx(b *testing.B)` /
    `ExampleXxx()` - Go's own idiomatic test-function shape. Checks both
    the name-prefix convention *and* (for Test/Benchmark) the real
    parameter type text, so an ordinary function that merely happens to
    start with "Test" but takes no `*testing.T` isn't misclassified.
    """
    if parsed.language_id != LanguageID.GO or not name.startswith(_GO_TEST_FUNC_NAME_PREFIXES):
        return False
    if name.startswith("Example"):
        return True  # Example functions take no testing.T/B parameter at all
    params = node.child_by_field_name("parameters")
    if params is None:
        return False
    return bool(_GO_TEST_PARAM_TYPE_PATTERN.search(node_text(params, parsed.source)))


def _is_assertion_shaped_body(body: Node | None, lang: str, source: bytes) -> bool:
    """`True` if `body` is a function body whose call sites are
    substantially assertion calls (`_ASSERTION_DENSITY_THRESHOLD` of all
    call sites in the body), or that asserts at all while never
    returning a value - the "assertion density vs. return presence"
    pair of signals: a real implementation function usually returns
    something and rarely calls `assert*`/`t.Fatal` more than
    incidentally; a verification function usually does the reverse.
    """
    if body is None:
        return False
    call_type = CALL_NODE_TYPE.get(lang)
    if call_type is None:
        return False
    calls = find_all(body, {call_type})
    if not calls:
        return False
    assertion_calls = 0
    for call in calls:
        segments = call_callee_segments(call, source, lang)
        if segments and _ASSERTION_CALL_PATTERN.match(segments[-1]):
            assertion_calls += 1
    if assertion_calls == 0:
        return False
    if (assertion_calls / len(calls)) >= _ASSERTION_DENSITY_THRESHOLD:
        return True
    has_return = bool(find_all(body, {RETURN_STATEMENT_NODE_TYPE}))
    return not has_return


#: A Python body of exactly `pass`, `...`, a docstring followed by
#: either, or a bare `raise NotImplementedError(...)` (optionally after
#: a docstring) - an abstract/declaration-only method, not a real
#: implementation. Other languages' equivalent shapes (Java/C#
#: interface methods with no body at all) are covered by the
#: `body is None` branch below instead.
_INTERFACE_TRAILING_TYPES = frozenset({"pass_statement", "ellipsis"})


def _is_interface_shaped_body(body: Node | None, lang: str, source: bytes) -> bool:
    if body is None:
        return True
    if lang != LanguageID.PYTHON:
        return False
    stmts = [c for c in body.named_children if c.type != "comment"]
    if not stmts:
        return False
    # Skip a leading docstring (a bare string-literal expression statement).
    if stmts[0].type == "expression_statement" and len(stmts[0].named_children) == 1 and stmts[0].named_children[0].type == "string":
        stmts = stmts[1:]
    if len(stmts) != 1:
        return False
    only = stmts[0]
    if only.type == "pass_statement":
        return True
    if only.type == "expression_statement" and only.named_children and only.named_children[0].type == "ellipsis":
        return True
    if only.type == "raise_statement" and "NotImplementedError" in node_text(only, source):
        return True
    return False


def _repo_relative_is_test_file(path: str, repo_root: str) -> bool:
    from prism.scanner.entrypoint_gate import is_test_file
    rel = os.path.relpath(path, repo_root) if os.path.isabs(path) else path
    return is_test_file(rel.replace(os.sep, "/"), repo_root)


def _classify_symbol_role(
    node: Node,
    is_class: bool,
    parsed: ParsedFile,
    name: str,
    enclosing_class_role: SymbolRole | None,
    in_test_file: bool = True,
) -> SymbolRole:
    """Deterministic, AST/naming-convention-based role classification -
    see the module-level comment above `_TEST_BASE_CLASS_PATTERN` for
    why this exists and what it deliberately does and doesn't claim.
    Called once per symbol from `_register_definition`, in the same
    Pass-1 pass every other `SymbolInfo` field is already computed in.

    Explicit signals (test decorators, test-shaped base classes, Go's
    `TestXxx(t *testing.T)`) apply everywhere. The two weak conventions -
    a `test_`/`Test` name and an assertion-shaped body - apply only
    `in_test_file` (`prism.scanner.entrypoint_gate.is_test_file`): pytest
    collects `test_*` functions only from test files, and outside them a
    `test_email` endpoint or a body calling an `assert_settings(...)`
    helper is application code.
    """
    lang = parsed.language_id

    if is_class:
        if _is_test_shaped_base_classes(node, parsed):
            return SymbolRole.VERIFICATION
        if in_test_file and _TEST_NAME_PATTERN.search(name):
            return SymbolRole.VERIFICATION
        return SymbolRole.IMPLEMENTATION

    # A method on a test-shaped class is verification code regardless of
    # its own name/decorators/body shape (a plain `setUp`/helper method
    # included) - the class-level signal dominates.
    if enclosing_class_role == SymbolRole.VERIFICATION:
        return SymbolRole.VERIFICATION

    if any(_TEST_DECORATOR_PATTERN.match(text) for text in collect_decorator_texts(node, parsed)):
        return SymbolRole.VERIFICATION

    if _is_go_test_function(node, name, parsed):
        return SymbolRole.VERIFICATION

    body = node.child_by_field_name("body")
    if in_test_file and _is_assertion_shaped_body(body, lang, parsed.source):
        return SymbolRole.VERIFICATION

    if in_test_file and _TEST_NAME_PATTERN.search(name):
        return SymbolRole.VERIFICATION

    if _is_interface_shaped_body(body, lang, parsed.source):
        return SymbolRole.INTERFACE

    return SymbolRole.IMPLEMENTATION


_PY_BINDING_PATTERN_TYPES = frozenset({
    "pattern_list", "tuple_pattern", "list_pattern", "list_splat_pattern", "dictionary_splat_pattern",
    "as_pattern_target", "parenthesized_expression", "expression_list", "tuple", "list",
})
_PY_PARAMETER_TYPES = frozenset({"typed_parameter", "default_parameter", "typed_default_parameter"})


def _python_bound_identifiers(node: Node | None, source: bytes) -> set[str]:
    """Identifiers a Python binding target introduces (`x`, `a, (b, c)`,
    `*rest`); attribute and subscript targets bind nothing local."""
    if node is None:
        return set()
    if node.type == "identifier":
        return {node_text(node, source)}
    if node.type in _PY_BINDING_PATTERN_TYPES:
        names: set[str] = set()
        for child in node.named_children:
            names |= _python_bound_identifiers(child, source)
        return names
    return set()


def _python_parameter_names(params: Node | None, source: bytes) -> set[str]:
    names: set[str] = set()
    for param in params.named_children if params is not None else ():
        if param.type in _PY_PARAMETER_TYPES:
            name = param.child_by_field_name("name")
            if name is None:
                name = next((c for c in param.named_children if c.type in ("identifier", "list_splat_pattern", "dictionary_splat_pattern")), None)
            names |= _python_bound_identifiers(name, source)
        else:
            names |= _python_bound_identifiers(param, source)
    return names


def _python_local_names(def_node: Node, source: bytes) -> set[str]:
    """Every name a Python function binds in its own scope - parameters,
    assignment/augmented-assignment, `for`/comprehension, `with`/`except
    ... as`, walrus and lambda-parameter targets - minus names declared
    `global`/`nonlocal`. Nested function/class bodies are their own scopes
    and are not entered."""
    names = _python_parameter_names(def_node.child_by_field_name("parameters"), source)
    declared_outer = _python_nested_definition_names(def_node, source)
    scoped_types = {
        "assignment", "augmented_assignment", "for_statement", "for_in_clause", "as_pattern",
        "named_expression", "lambda", "global_statement", "nonlocal_statement",
    }
    for node in iter_scoped_nodes(def_node, scoped_types, LanguageID.PYTHON):
        if node.type in ("assignment", "augmented_assignment", "for_statement", "for_in_clause"):
            names |= _python_bound_identifiers(node.child_by_field_name("left"), source)
        elif node.type == "as_pattern":
            names |= _python_bound_identifiers(node.child_by_field_name("alias"), source)
        elif node.type == "named_expression":
            names |= _python_bound_identifiers(node.child_by_field_name("name"), source)
        elif node.type == "lambda":
            names |= _python_parameter_names(node.child_by_field_name("parameters"), source)
        else:
            declared_outer |= {node_text(c, source) for c in node.named_children if c.type == "identifier"}
    return names - declared_outer


def _python_nested_definition_names(def_node: Node, source: bytes) -> set[str]:
    """Names of the functions/classes a Python function defines directly
    in its own body. They are real symbols (Rule D resolves them), so they
    are never treated as unbound locals - even when the same name is also
    assigned (`match = parse(...)` on one branch, `def match(_)` on the
    other)."""
    names: set[str] = set()
    body = def_node.child_by_field_name("body")
    stack = list(body.children) if body is not None else []
    while stack:
        node = stack.pop()
        if node.type == "decorated_definition":
            node = node.child_by_field_name("definition") or node
        if node.type in ("function_definition", "class_definition"):
            name = node.child_by_field_name("name")
            if name is not None:
                names.add(node_text(name, source))
            continue
        if node.type == "lambda":
            continue
        stack.extend(node.children)
    return names


def _is_builtin_container_expr(value: Node, lang: str, source: bytes) -> bool:
    """`True` iff `value` (an assignment's RHS) is a Python expression
    that is *always* a builtin container/primitive - a literal display,
    a comprehension, or a bare/`collections.`-qualified factory call
    (`set()`, `collections.deque()`) - never a real, repo-indexed class.
    Python-only: verified directly against tree-sitter-python's real
    node shapes; other languages' equivalent literals are out of scope
    for this fix (not silently claimed equally precise, matching this
    module's own established per-language-coverage disclosure convention
    elsewhere).

    Callers must try the ordinary `_constructor_call_segments`/
    `_resolve_reference_chain`/`_is_known_class` resolution path *first*
    and only fall back to this check on that path's failure - protecting
    the rare case of a real, indexed local class that happens to share a
    builtin factory's bare name (e.g. a repo defining its own `Counter`
    class), which the ordinary path will correctly resolve before this
    purely name-based heuristic is ever consulted.
    """
    if lang != LanguageID.PYTHON:
        return False
    if value.type in _PYTHON_BUILTIN_LITERAL_NODE_TYPES:
        return True
    if value.type != CALL_NODE_TYPE.get(lang):
        return False
    callee = value.child_by_field_name("function")
    if callee is None:
        return False
    segments = flatten_reference_chain(callee, source, lang)
    if not segments:
        return False
    if len(segments) == 1 and segments[0] in _BUILTIN_FACTORY_NAMES:
        return True
    if len(segments) == 2 and segments[0] == "collections" and segments[1] in _COLLECTIONS_BUILTIN_FACTORY_NAMES:
        return True
    return False


def _constructor_call_segments(value: Node, lang: str, source: bytes) -> list[str] | None:
    """The dotted segments naming the class a constructor-shaped
    assignment's right-hand side invokes, for Rule A instance binding -
    a bare call (`Foo()`, Python's own constructor idiom - it has no
    separate `new` keyword), JS/TS's own `new_expression` (`new Foo()`/
    `new pkg.Foo()`), or Java/C#'s `object_creation_expression` (also
    `new Foo()`, but its own distinct grammar node) - the only ways any
    of these languages actually construct objects.
    """
    call_type = CALL_NODE_TYPE.get(lang)
    if value.type == call_type:
        ctor = value.child_by_field_name("function")
        return flatten_reference_chain(ctor, source, lang) if ctor is not None else None
    if value.type == "new_expression":
        # Phase J: JS/TS's own `new Foo()`/`new pkg.Foo()` - a distinct
        # grammar node from both the bare-call idiom above (Python) and
        # `object_creation_expression` below (Java/C#), previously
        # unhandled entirely, which meant `const c = new Circle()`
        # never bound `c`'s type at all - confirmed as a real, total
        # gap (not merely "MRO not walked"): even a call to a method
        # declared directly on `Circle` itself, no inheritance
        # involved, produced no CALLS edge. `flatten_reference_chain`
        # handles the identifier/attribute-chain constructor target
        # (`Foo`/`pkg.Foo`) the same way the bare-call branch already
        # does - a generic type argument (`new Foo<T>()`) is not
        # handled by that helper and correctly falls through to `None`
        # rather than being guessed at.
        ctor = value.child_by_field_name("constructor")
        return flatten_reference_chain(ctor, source, lang) if ctor is not None else None
    if value.type == "object_creation_expression":
        type_node = value.child_by_field_name("type")
        if type_node is None:
            return None
        # Java/C#'s "type" field is a simple (`type_identifier`/
        # `identifier`) or generic node, not one
        # flatten_reference_chain's identifier/attribute-chain walk
        # recognizes - take its literal text as a single segment
        # (qualified/generic types are rare here; the class is normally
        # already resolvable via the file's own imports/package).
        # Defensively strips `<...>` generic type arguments if present.
        return [node_text(type_node, source).split("<")[0].strip()]
    return None


def _parse_package_or_namespace(parsed: ParsedFile) -> str | None:
    """The file's own declared `package`/`namespace`, if any - Java always
    declares one at most, at the top level; C# may use either the
    file-scoped form (`namespace App.Services;`, C# 10+) or the
    block form (`namespace App.Services { ... }`, unbounded nesting in
    principle, but this repo's target frameworks - ASP.NET Core
    controllers/services - never nest namespaces in practice, so only the
    first top-level declaration is used). Returns None for Java's default
    (unnamed) package or a C# file with no namespace declaration at all,
    in which case the caller falls back to the file-path-derived module.
    """
    lang = parsed.language_id
    for node in parsed.root_node.children:
        if lang == LanguageID.JAVA and node.type == "package_declaration":
            for child in node.children:
                if child.type in ("scoped_identifier", "identifier"):
                    return node_text(child, parsed.source)
        elif lang == LanguageID.CSHARP and node.type in ("namespace_declaration", "file_scoped_namespace_declaration"):
            for child in node.children:
                if child.type in ("qualified_name", "identifier"):
                    return node_text(child, parsed.source)
    return None


#: Language families a bare-name fallback may cross within (never between).
_LANGUAGE_FAMILY = {
    LanguageID.JAVASCRIPT: "js", LanguageID.TYPESCRIPT: "js", LanguageID.TSX: "js",
}
#: Directory names marking test code / vendored or bundled third-party code.
_TEST_DIR_NAMES = frozenset({"test", "tests", "testing", "__tests__", "spec", "specs"})
_VENDOR_DIR_NAMES = frozenset({
    "vendor", "vendored", "_vendor", "third_party", "thirdparty", "node_modules", "bower_components",
})


def _path_partition_of(relative_path: str) -> str:
    """`"vendor"`, `"test"` or `"first_party"` for a repo-relative path.
    Vendored wins (a vendored library's own tests are still vendored)."""
    parts = relative_path.replace("\\", "/").split("/")
    directories, name = [p.lower() for p in parts[:-1]], parts[-1].lower()
    if any(d in _VENDOR_DIR_NAMES for d in directories) or name.endswith((".min.js", ".bundle.js")) or (
        name.startswith("vendor") and name.endswith(".js")
    ):
        return "vendor"
    stem = name.rsplit(".", 1)[0]
    if (
        any(d in _TEST_DIR_NAMES for d in directories)
        or name.startswith("test_")
        or stem.endswith(("_test", "_tests"))
        or ".test." in name
        or ".spec." in name
        or name == "conftest.py"
    ):
        return "test"
    return "first_party"


def _fallback_candidate_allowed(caller_partition: str, caller_lang: str | None, candidate_partition: str, candidate_lang: str | None) -> bool:
    """Whether a receiver-type-unknown fallback (G44 unique name, family
    root, scored polysemy, attribute index, receiver naming convention) may
    bind a caller to a candidate: same language family, a test or vendored
    candidate only for a caller in that same partition. A dependency header
    is allowed here; `_resolve_ambiguous_call` only falls back to one when
    the caller's own code has no candidate at all."""
    if _LANGUAGE_FAMILY.get(caller_lang, caller_lang) != _LANGUAGE_FAMILY.get(candidate_lang, candidate_lang):
        return False
    return candidate_partition in ("first_party", "dependency") or candidate_partition == caller_partition


def _imports_module_directly(candidate: SymbolInfo, import_map: LocalImportMap) -> bool:
    """The caller's file imports `candidate`'s own module, or a name from
    it - not merely a parent package of it."""
    for target in import_map.aliases.values():
        if target == candidate.module or target.startswith(f"{candidate.module}."):
            return True
    return candidate.module in import_map.wildcard_targets


def _shares_package_scope(caller_module: str, candidate_module: str) -> bool:
    """G44's scope guard (Invariant 4.4): `caller_module` and
    `candidate_module` share the same top-level package/namespace segment
    (`"django.contrib.auth"` and `"django.forms"` both start with
    `"django"`; `"django.contrib.auth"` and `"stripe_client"` do not) - a
    coarse, cheap proxy for "the same subsystem", available at Pass 2 call-
    resolution time (unlike substance-tag overlap, which needs the
    completed graph - see this function's one caller). The same module
    trivially shares scope with itself.
    """
    return caller_module.split(".")[0] == candidate_module.split(".")[0]
