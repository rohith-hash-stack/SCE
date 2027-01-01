"""Prism as a Model Context Protocol server (roadmap Step 4).

Five tools, each a thin wrapper around the same engine `prism.cli` already
exposes as `index`/`query`/`trace`/`status`, backed by a per-repository
`GraphCache` (`prism.mcp.cache`) so an agent session that calls these tools
repeatedly against the same repository only pays the indexing cost once:

  - `get_symbol_context`: the variable-resolution Markdown package
    `prism query` renders (L0 target, L1/L2/L3 neighbors, architectural
    path) - `ContextKnapsackPacker`'s own `D_hybrid` distance metric
    already discounts `CONFIRMED_RUNTIME` edges (see
    `prism.slicer.distance`), so a runtime-confirmed path is preferentially
    packed automatically whenever `.prism/runtime_state.json` exists for
    the repository, with no extra flag needed here.
  - `get_architectural_invariants`: a target's own tags, its incoming/
    outgoing edges' runtime confidence, and any `REQUIRES_BEFORE`
    metamodel relation (e.g. `#db_write` requires `#auth_guard`
    somewhere upstream in its callers) that nothing in its ancestry
    satisfies.
  - `find_symbols_by_tag`: every symbol matrix `M` maps to a given tag,
    with its file/line-range and runtime invocation count.
  - `get_graph_status`: the same summary `prism status` prints, as
    structured data.
  - `reindex_repo`: forces `GraphCache` to drop and rebuild one
    repository's entry, re-merging `.prism/runtime_state.json`.

All five raise `ToolError` (never a bare, opaque crash) for the two
foreseeable failure modes - an unknown repository path and an unknown
symbol/tag - which the SDK turns into a graceful `isError` tool result
for the calling agent rather than a transport-level failure.

Two more tools, `prism.slice`/`prism.explain` (v1.1+ Agent Surface), wrap
the causal engine (`prism.packer.submodular_knapsack.pack_symbol_context`)
in the standardized `<prism_context>` envelope (`prism.surface`) instead
of `get_symbol_context`'s own Markdown package - see `prism.surface.
build`'s own module docstring for why the two tool families deliberately
target different engines rather than one replacing the other. These two
raise a real protocol-level `MCPError` (not `ToolError`) with the spec's
own numeric codes for every anticipated failure - see each tool's own
docstring.
"""
from __future__ import annotations

import difflib
import json
import os
from typing import Any

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.shared.exceptions import MCPError

from prism.graph.metamodel import TagRelation
from prism.language_tiers import precision_tier_for
from prism.mcp.auth import enforce as enforce_auth
from prism.mcp.cache import GraphCache, RepoNotFoundError
from prism.mcp.security import SecurityError, validate_symbol_name, validate_tag, validate_token_budget
from prism.engine import PrismEngine
from prism.graph.symbol_table import SymbolRole
from prism.impact.reachability import indirect_cues
from prism.packer.candidate_index import UPSTREAM_WALK_MAX_HOPS, walk_callers
from prism.packer.submodular_knapsack import DEFAULT_MAX_HOPS
from prism.query.errors import QueryValidationError
from prism.query.locate import qualified_name_matches
from prism.query.schema import PrismQuery
from prism.serializers.markdown import render_markdown
from prism.slicer.blueprint import mine_sibling_blueprint
from prism.slicer.knapsack import ContextKnapsackPacker
from prism.slicer.tokenizer import count_tokens
from prism.surface.build import _node_body, build_context_package
from prism.surface.renderer import RenderOptions, render

#: Phase K, Invariant 1: the Continuous Dijkstra distance horizon
#: `prism.slice`/`prism.explain` now expose directly, matching the
#: `d_max=5.0` default `prism.traversal.continuous_dijkstra.compute_
#: topological_distances` itself was promoted to (Zero-Debt Hardening
#: Pass). Threaded through as `build_context_package`'s own `max_hops`
#: parameter - an explicit `d_max=None` falls back to the packer's own
#: separate DEFAULT_MAX_HOPS bound (6.0) rather than being passed
#: through as a literal `None`, which `build_context_package`'s
#: `max_hops: float` parameter does not accept.
DEFAULT_D_MAX = 5.0

DEFAULT_TOKEN_BUDGET = 2000

server = MCPServer(
    "prism",
    version="0.2.0",
    instructions=(
        "Deterministic, offline dual-layer semantic context engine for a cloned repository. "
        "Call get_symbol_context first for any 'explain/modify/trace X' task - it returns a "
        "token-budgeted Markdown package (full source for the target, progressively lighter "
        "skeletons/contracts/stubs for its call-graph neighbors) instead of dumping whole files. "
        "Use get_architectural_invariants to check a symbol's own semantic tags and whether an "
        "expected upstream guarantee (e.g. auth before a write) is actually present in its "
        "callers. Use find_symbols_by_tag to enumerate every route handler / db write / auth "
        "guard / external call in the repository. get_graph_status reports index size and how "
        "much of the graph runtime tracing has actually confirmed. Every tool indexes lazily and "
        "caches per repository - call reindex_repo after the source or a new `prism trace` run "
        "changes underfoot. While you edit a repository, open a session instead "
        "(prism.session_open) and pass its session_id to prism.change_context, prism.blast_radius, "
        "prism.slice, prism.explain and prism.ask: its index follows your edits incrementally, and "
        "prism.session_refresh reports what an edit broke (syntax, undefined names, imports, calls)."
    ),
)

_cache = GraphCache()


def _repo_context(repo_path: str | None):
    try:
        return _cache.get_or_index(repo_path)
    except (RepoNotFoundError, SecurityError) as exc:
        raise ToolError(str(exc)) from exc


def _relative_path(repo_root: str, file_path: str) -> str:
    return os.path.relpath(file_path, repo_root)


@server.tool()
def get_symbol_context(target_symbol: str, repo_path: str | None = None, token_budget: int = DEFAULT_TOKEN_BUDGET) -> str:
    """Return a token-budgeted, variable-resolution Markdown context
    package for `target_symbol`: full source (L0) for the target itself,
    progressively lighter control-flow skeletons (L1), interface
    contracts (L2), or signature stubs (L3) for its call-graph and
    tag-similarity neighbors, plus an architectural-path diagram. A
    runtime-confirmed call path (see get_graph_status) is preferred over
    an equally-distant unexercised static one when both compete for the
    budget.

    Args:
        target_symbol: Fully qualified symbol name, exactly as indexed -
            e.g. `django.db.models.base.Model.save` for Python, or
            `src.router.Hono.use`-shaped for the other supported
            languages (TypeScript/Go/Java/C#). Use find_symbols_by_tag or
            get_graph_status first if the exact spelling is unknown.
        repo_path: Absolute path to the repository root. Defaults to the
            server's current working directory.
        token_budget: Approximate token budget for the packed context
            (default 2000).
    """
    try:
        target_symbol = validate_symbol_name(target_symbol)
        token_budget = validate_token_budget(token_budget)
    except SecurityError as exc:
        raise ToolError(str(exc)) from exc
    ctx = _repo_context(repo_path)
    if target_symbol not in ctx.symbol_table:
        raise ToolError(
            f"symbol '{target_symbol}' was not found in '{ctx.repo_root}' - "
            "use find_symbols_by_tag or get_graph_status to inspect what was indexed"
        )
    try:
        pack_result = ContextKnapsackPacker(
            token_budget=token_budget, reserved_overhead_tokens=ContextKnapsackPacker.DEFAULT_RESERVED_OVERHEAD_TOKENS
        ).pack(target_symbol, ctx.builder, ctx.tag_matrix, ctx.distance_engine, contracts=ctx.contracts)
    except ValueError as exc:
        raise ToolError(str(exc)) from exc
    blueprint = mine_sibling_blueprint(ctx.builder, target_symbol)
    return render_markdown(
        pack_result, ctx.tag_matrix, contracts=ctx.contracts, graph=ctx.builder.graph, hierarchy=ctx.hierarchy,
        blueprint=blueprint,
    )


@server.tool()
def get_architectural_invariants(target_symbol: str, repo_path: str | None = None) -> dict[str, Any]:
    """Return `target_symbol`'s active semantic tags, its incoming/
    outgoing call edges with their runtime confidence
    (`CONFIRMED_RUNTIME` vs. `STATIC`), and any metamodel
    `REQUIRES_BEFORE` relation none of its callers satisfy (e.g. a
    `#db_write` with no `#auth_guard` anywhere upstream in its ancestry).

    Args:
        target_symbol: Fully qualified symbol name, exactly as indexed.
        repo_path: Absolute path to the repository root. Defaults to the
            server's current working directory.
    """
    try:
        target_symbol = validate_symbol_name(target_symbol)
    except SecurityError as exc:
        raise ToolError(str(exc)) from exc
    ctx = _repo_context(repo_path)
    if target_symbol not in ctx.symbol_table:
        raise ToolError(f"symbol '{target_symbol}' was not found in '{ctx.repo_root}'")

    g = ctx.builder.graph
    active_tags = sorted(ctx.tag_matrix.get(target_symbol, set()))

    def _edge_view(edges):
        view = []
        for u, v, data in edges:
            view.append(
                {
                    "caller": u,
                    "callee": v,
                    "confidence": "CONFIRMED_RUNTIME" if data.get("confidence") == "CONFIRMED_RUNTIME" else "STATIC",
                    "provenance": data.get("provenance", "STATIC_ANALYSIS"),
                    "runtime_invocation_count": data.get("runtime_invocation_count", 0),
                }
            )
        return view

    incoming = _edge_view(g.in_edges(target_symbol, data=True)) if target_symbol in g else []
    outgoing = _edge_view(g.out_edges(target_symbol, data=True)) if target_symbol in g else []

    # "Before" = anywhere in target_symbol's own ancestry (every node with
    # a directed path reaching it) - the real call-chain sense of
    # REQUIRES_BEFORE, not just target_symbol's own tags or its immediate
    # callers.
    ancestor_tags: set[str] = set(active_tags)
    if target_symbol in g:
        import networkx as nx

        for ancestor in nx.ancestors(g, target_symbol):
            ancestor_tags.update(ctx.tag_matrix.get(ancestor, set()))

    unfulfilled: list[dict] = []
    for tag in active_tags:
        if tag not in ctx.metamodel.graph:
            continue
        for required_tag, edge_data in ctx.metamodel.graph[tag].items():
            if edge_data.get("relation") != TagRelation.REQUIRES_BEFORE:
                continue
            if required_tag not in ancestor_tags:
                unfulfilled.append({"tag": tag, "requires_before": required_tag})

    return {
        "symbol": target_symbol,
        "active_tags": active_tags,
        "incoming_edges": incoming,
        "outgoing_edges": outgoing,
        "unfulfilled_invariants": unfulfilled,
    }


@server.tool()
def find_symbols_by_tag(tag: str, repo_path: str | None = None) -> dict[str, Any]:
    """Return every symbol matrix `M` maps to `tag` (e.g. `#route_handler`,
    `#db_write`, `#auth_guard`, `#external_io`), with its file path, line
    range, and runtime invocation count (the sum of confirmed runtime
    invocations across every caller that reached it - 0 if it has never
    been observed at runtime, regardless of how many static call sites
    reference it).

    Args:
        tag: One of the metamodel's registered tags, `#`-prefixed.
        repo_path: Absolute path to the repository root. Defaults to the
            server's current working directory.
    """
    try:
        tag = validate_tag(tag)
    except SecurityError as exc:
        raise ToolError(str(exc)) from exc
    ctx = _repo_context(repo_path)
    known_tags = set(ctx.metamodel.tags())
    if tag not in known_tags:
        raise ToolError(f"unknown tag {tag!r} - registered tags are: {', '.join(sorted(known_tags))}")

    g = ctx.builder.graph
    matches = []
    for symbol, tags in ctx.tag_matrix.items():
        if tag not in tags:
            continue
        info = ctx.symbol_table.get(symbol)
        if info is None:
            continue
        invocation_count = sum(
            data.get("runtime_invocation_count", 0) for _, _, data in g.in_edges(symbol, data=True)
        ) if symbol in g else 0
        matches.append(
            {
                "symbol": symbol,
                "file": _relative_path(ctx.repo_root, info.file),
                "line_range": list(info.line_range),
                "language": info.language_id,
                "runtime_invocation_count": invocation_count,
            }
        )
    matches.sort(key=lambda m: m["symbol"])
    return {"tag": tag, "count": len(matches), "symbols": matches}


@server.tool()
def get_graph_status(repo_path: str | None = None) -> dict[str, Any]:
    """Return summary statistics for a repository's indexed graph: total
    symbols, total call edges, how many of those edges a runtime trace
    has confirmed (`CONFIRMED_RUNTIME`) vs. how many the static resolver
    never found at all until a trace revealed them (`RUNTIME_DISCOVERED`),
    and a per-tag symbol count. `snapshot_signature` identifies what the
    served index was built from (its parsed sources and merged runtime
    state); it changes only on `reindex_repo`, never with the disk.
    `summary_index` reports the offline
    summaries `prism.ask` uses (`prism summarize`): coverage of the
    functions, whether the locked pipeline built them, and the summary
    weight that follows (0.5 at >= 95% coverage, else 0).

    Args:
        repo_path: Absolute path to the repository root. Defaults to the
            server's current working directory.
    """
    from prism.summaries.index import state_for
    ctx = _repo_context(repo_path)
    g = ctx.builder.graph

    confirmed_runtime_edges = 0
    runtime_discovered_edges = 0
    for _u, _v, data in g.edges(data=True):
        if data.get("confidence") == "CONFIRMED_RUNTIME":
            confirmed_runtime_edges += 1
        if data.get("provenance") == "RUNTIME_DISCOVERED":
            runtime_discovered_edges += 1

    tag_counts: dict[str, int] = {}
    for tags in ctx.tag_matrix.values():
        for tag in tags:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1

    return {
        "repo_path": ctx.repo_root,
        "total_symbols": len(ctx.symbol_table),
        "total_edges": g.number_of_edges(),
        "confirmed_runtime_edges": confirmed_runtime_edges,
        "runtime_discovered_edges": runtime_discovered_edges,
        "tag_counts": dict(sorted(tag_counts.items())),
        "trace_files_ingested": len(ctx.runtime_state.get("trace_files", [])),
        "indexed_at": ctx.indexed_at,
        "snapshot_signature": ctx.snapshot_signature,
        "summary_index": state_for(ctx.builder, ctx.repo_root).status(),
    }


@server.tool()
def reindex_repo(repo_path: str | None = None) -> dict[str, Any]:
    """Drop the cached graph for a repository (if any) and rebuild it
    from source, re-merging `.prism/runtime_state.json` if present. Call
    this after editing source files or after a new `prism trace` run, since
    nothing here watches the filesystem automatically. Returns the same
    statistics as `get_graph_status`.

    Args:
        repo_path: Absolute path to the repository root. Defaults to the
            server's current working directory.
    """
    from prism.summaries.index import state_for
    try:
        ctx = _cache.reindex(repo_path)
    except (RepoNotFoundError, SecurityError) as exc:
        raise ToolError(str(exc)) from exc
    return {
        "repo_path": ctx.repo_root,
        "total_symbols": len(ctx.symbol_table),
        "total_edges": ctx.builder.graph.number_of_edges(),
        "trace_files_ingested": len(ctx.runtime_state.get("trace_files", [])),
        "indexed_at": ctx.indexed_at,
        "snapshot_signature": ctx.snapshot_signature,
        "summary_index": state_for(ctx.builder, ctx.repo_root).status(),
    }


# --------------------------------------------------------------------- #
# v1.1+ Agent Surface: prism.slice / prism.explain
# --------------------------------------------------------------------- #
def _validate_repo_path_for_surface(repo_path: str) -> None:
    """-32001: a `..` path-traversal segment, or (when the server is
    pinned via `--repo`) a path outside that sandbox - reuses `GraphCache.
    canonical_path`'s own `SecurityError`, the same check the five
    original tools already depend on, rather than a second, possibly-
    drifting implementation.
    """
    normalized = repo_path.replace("\\", "/")
    if any(part == ".." for part in normalized.split("/")):
        raise MCPError(code=-32001, message=f"repo_path {repo_path!r} contains a '..' path-traversal segment")
    try:
        GraphCache.canonical_path(repo_path)
    except SecurityError as exc:
        raise MCPError(code=-32001, message=str(exc)) from exc


def _repo_context_for_surface(repo_path: str, session_id: str | None = None):
    """The context a surface tool answers from: the session's (`prism.session`; refreshed first when the session
    follows its workspace on its own) when `session_id` is given, else the snapshot `GraphCache` holds."""
    if session_id:
        return _session_context(session_id, repo_path)
    _validate_repo_path_for_surface(repo_path)
    try:
        return _cache.get_or_index(repo_path)
    except (RepoNotFoundError, SecurityError) as exc:
        raise MCPError(code=-32001, message=str(exc)) from exc


def _session(session_id: str):
    from prism.session import SESSIONS, SessionClosedError, UnknownSessionError
    try:
        return SESSIONS.get(session_id)
    except (UnknownSessionError, SessionClosedError) as exc:
        raise MCPError(code=-32004, message=f"unknown or closed PRISM session {session_id!r}: open one with "
                                            f"prism.session_open") from exc


def _session_context(session_id: str, repo_path: str | None = None):
    s = _session(session_id)
    if repo_path:
        canon = os.path.abspath(repo_path)
        if canon not in (os.path.abspath(s.root), os.path.abspath(s.workspace)):
            raise MCPError(code=-32602, message=f"repo_path {repo_path!r} is not session {session_id!r}'s workspace "
                                                f"({s.workspace})")
    if getattr(s, "auto_refresh", False):
        s.refresh()
    return s.context()


#: Most candidates listed in an ambiguous-name error (`data.match_count`
#: always carries the full count, `data.truncated` whether any were cut).
_AMBIGUOUS_CANDIDATE_LIMIT = 20


def _resolve_seed_or_raise(repo_ctx, seed_symbol: str) -> str:
    """The seed's qualified name.

    - An indexed qualified name is returned unchanged.
    - A bare (`include_router`) or partially qualified
      (`Router.include_router`) name that exactly one indexed symbol
      matches on whole trailing segments is resolved to that symbol
      (`prism.query.locate.qualified_name_matches`).
    - A name several symbols match is never guessed: -32002 with
      `data = {"ambiguous": True, "match_count": n, "truncated": bool,
      "candidates": [...]}` (sorted qualified names, at most
      `_AMBIGUOUS_CANDIDATE_LIMIT`).
    - Otherwise -32002, with a fuzzy-matched `candidates` list in `data`
      when one exists - `difflib.get_close_matches` against every indexed
      qualified name, the same "did you mean" a human would want typing a
      symbol name from memory."""
    if seed_symbol in repo_ctx.symbol_table:
        return seed_symbol
    from prism.graph.legacy_names import resolve_legacy
    legacy = resolve_legacy(repo_ctx.symbol_table, seed_symbol)   # R7: a pre-R7 nested-class member name
    if legacy is not None:
        return legacy
    matches = qualified_name_matches(repo_ctx.builder, seed_symbol)
    if len(matches) == 1:
        return matches[0]
    if matches:
        shown = matches[:_AMBIGUOUS_CANDIDATE_LIMIT]
        raise MCPError(
            code=-32002,
            message=(f"symbol '{seed_symbol}' is ambiguous in '{repo_ctx.repo_root}': {len(matches)} symbols match "
                     f"'{seed_symbol}' - pass one of the candidates' qualified names"),
            data={"ambiguous": True, "match_count": len(matches), "truncated": len(matches) > len(shown),
                  "candidates": shown},
        )
    all_names = [s.qualified_name for s in repo_ctx.symbol_table]
    candidates = difflib.get_close_matches(seed_symbol, all_names, n=5, cutoff=0.5)
    raise MCPError(
        code=-32002,
        message=f"symbol '{seed_symbol}' was not found in '{repo_ctx.repo_root}'",
        data={"candidates": candidates} if candidates else None,
    )


def _filter_by_language_tier(pkg, language_tier: str):
    """`language_tier != "auto"` restricts `<nodes>`/`<edges>` to symbols
    at that precision tier (`prism.language_tiers.precision_tier_for`) -
    the seed itself is always kept regardless (a caller filtering out
    their own seed's language would get a package with no seed at all,
    which is never useful)."""
    if language_tier == "auto":
        return pkg
    keep_ids = set()
    for node in pkg.nodes:
        if node.role == "seed":
            keep_ids.add(node.id)
            continue
        tier = precision_tier_for(node.language)
        digit = tier.value[-1] if tier is not None else "3"
        if digit == language_tier:
            keep_ids.add(node.id)
    filtered_nodes = [n for n in pkg.nodes if n.id in keep_ids]
    filtered_edges = [e for e in pkg.edges if e.from_node in keep_ids and e.to_node in keep_ids]
    return pkg.model_copy(update={"nodes": filtered_nodes, "edges": filtered_edges})


def _apply_detail_level(pkg, detail_level: str):
    """`prism.explain`'s own two reduced views - "summary" drops
    `<nodes>`/`<edges>` entirely (manifest/coverage/metadata only);
    "manifest" keeps every node but blanks its `body` (signature/
    features/contract stay). Applied at the `ContextPackage` level (not
    via `RenderOptions`) so both `format="xml"` and `format="json"` see
    the same reduced content, not just the XML rendering."""
    if detail_level == "summary":
        return pkg.model_copy(update={"nodes": [], "edges": []})
    if detail_level == "manifest":
        blanked = [n.model_copy(update={"body": ""}) for n in pkg.nodes]
        return pkg.model_copy(update={"nodes": blanked})
    return pkg


def _authorization_header(ctx: Context | None) -> str | None:
    if ctx is None:
        return None
    headers = ctx.headers
    if not headers:
        return None
    return headers.get("authorization") or headers.get("Authorization")


def _build_envelope_response(
    repo_path: str,
    seed_symbol: str | None,
    seeds: list[str] | None,
    budget_tokens: int,
    language_tier: str,
    format: str,
    task_type: str | None,
    d_max: float | None,
    include_warnings: bool,
    api_key: str | None,
    ctx: Context | None,
    detail_level: str = "full",
    session_id: str | None = None,
) -> dict[str, Any]:
    if not (500 <= budget_tokens <= 128_000):
        raise MCPError(code=-32602, message=f"budget_tokens must be between 500 and 128000, got {budget_tokens}")
    if language_tier not in ("auto", "1", "2", "3"):
        raise MCPError(code=-32602, message=f"language_tier must be one of 'auto', '1', '2', '3' - got {language_tier!r}")
    if format not in ("xml", "json"):
        raise MCPError(code=-32602, message=f"format must be 'xml' or 'json' - got {format!r}")
    if detail_level not in ("summary", "manifest", "full"):
        raise MCPError(code=-32602, message=f"detail_level must be 'summary', 'manifest', or 'full' - got {detail_level!r}")

    # Phase K, Invariant 1: seed/seeds mutual exclusivity + task_type/
    # d_max validation via the same PrismQuery contract gate the CLI's
    # causal-query command uses (Phase G) - one real validation path for
    # both surfaces, not a second, MCP-only reimplementation.
    try:
        query = PrismQuery(budget=budget_tokens, seed=seed_symbol, seeds=seeds, task_type=task_type, d_max=d_max)
    except QueryValidationError as exc:
        raise MCPError(code=-32602, message=str(exc)) from exc

    resolved = query.resolved_seeds
    if len(resolved) > 1:
        # The underlying packing engine (pack_symbol_context) only ever
        # packs from one seed - accepting `seeds` with more than one
        # entry and silently picking (or merging) one would be a guess
        # this codebase's own "don't guess" principle refuses to make.
        # Real multi-seed packing is a genuine engine feature, not a
        # surface-layer polish item - out of scope for this phase.
        raise MCPError(
            code=-32602,
            message=(
                f"seeds={resolved!r}: {len(resolved)} seeds were given, but multi-seed packing is not yet "
                "supported by the underlying engine (pack_symbol_context packs from exactly one seed) - "
                "pass a single seed_symbol, or seeds=[<one symbol>]."
            ),
        )
    resolved_seed = resolved[0]
    effective_d_max = d_max if d_max is not None else DEFAULT_MAX_HOPS

    enforce_auth(_authorization_header(ctx), api_key)

    repo_ctx = _repo_context_for_surface(repo_path, session_id)
    resolved_seed = _resolve_seed_or_raise(repo_ctx, resolved_seed)

    seed_cost = count_tokens(_node_body(repo_ctx.builder, resolved_seed))
    if seed_cost > budget_tokens:
        raise MCPError(
            code=-32003,
            message=f"seed '{resolved_seed}' alone costs {seed_cost} tokens, exceeding budget_tokens={budget_tokens}",
        )

    pkg = build_context_package(
        repo_ctx.builder, resolved_seed, repo_ctx.repo_root, budget_tokens, contracts=repo_ctx.contracts,
        max_hops=effective_d_max, task_type=task_type,
    )
    pkg = _filter_by_language_tier(pkg, language_tier)
    pkg = _apply_detail_level(pkg, detail_level)
    if not include_warnings:
        pkg = pkg.model_copy(update={"warnings": []})

    envelope = pkg.model_dump_json(indent=2) if format == "json" else render(pkg, RenderOptions())
    token_count = count_tokens(envelope)
    return {"envelope": envelope, "token_count": token_count, "truncated": token_count > budget_tokens}


@server.tool(name="prism.slice")
def prism_slice(
    repo_path: str,
    seed_symbol: str | None = None,
    seeds: list[str] | None = None,
    budget_tokens: int = 4000,
    language_tier: str = "auto",
    format: str = "xml",
    task_type: str | None = None,
    d_max: float | None = DEFAULT_D_MAX,
    include_warnings: bool = True,
    api_key: str | None = None,
    ctx: Context | None = None,
    session_id: str | None = None,
) -> dict[str, Any]:
    """Return a `<prism_context>` envelope (v1.1+ Agent Surface, `prism.
    surface`) packing a seed's causally-coupled context - both
    downstream dependencies and upstream blast-radius callers (`prism.
    packer.submodular_knapsack.pack_symbol_context`) - deterministically
    serialized (`prism.surface.renderer.render`) or as an equivalent JSON
    document (`format="json"`).

    Args:
        repo_path: Absolute path to the repository root. Rejected
            (`-32001`) if it contains a `..` segment or - when this
            server is pinned via `prism mcp --repo` - escapes that
            sandbox.
        seed_symbol: Fully qualified symbol name, exactly as indexed.
            Unknown names return `-32002` with fuzzy-matched candidates.
            Exactly one of `seed_symbol`/`seeds` must be given (Phase K,
            matching `PrismQuery`'s own Phase C/G mutual-exclusivity
            contract) - `-32602` otherwise.
        seeds: A single-element list is equivalent to `seed_symbol` -
            offered for API parity with `PrismQuery.seeds`. More than
            one element returns `-32602`: the underlying packing engine
            only ever packs from one seed, and this tool refuses to
            guess how several would combine rather than silently using
            just the first or merging them.
        budget_tokens: 500-128000. A seed whose own body alone exceeds
            this returns `-32003`.
        language_tier: "auto", or restrict `<nodes>`/`<edges>` to one
            precision tier ("1"/"2"/"3") - the seed is always kept.
        format: "xml" (the canonical envelope) or "json" (the same
            `ContextPackage`, JSON-serialized).
        task_type: One of "chain"/"blast"/"redundancy"/"architecture"/
            "debug" (`prism.query.schema.VALID_TASK_TYPES`), or `None`
            for no gating. Governs whether a `<causal_path>` block is
            included (`build_context_package`'s own `task_type` param -
            see `causal_path_applies_to_task_type`).
        d_max: Continuous Dijkstra distance horizon - a candidate
            farther than this from the seed is never considered.
            Defaults to 5.0, matching the production default `compute_
            topological_distances` itself uses; `None` falls back to
            the packer's own separate `DEFAULT_MAX_HOPS` (6.0).
        include_warnings: When `False`, drops this package's own derived
            warnings before rendering - a genuine `BUDGET_OVERFLOW`
            (computed at render time) is never suppressed.
        api_key: Bearer credential, when `PRISM_MCP_API_KEYS` is
            configured - see `prism.mcp.auth`'s own module docstring for
            why this exists as a tool argument, not only a header.
    """
    return _build_envelope_response(
        repo_path, seed_symbol, seeds, budget_tokens, language_tier, format, task_type, d_max, include_warnings, api_key, ctx,
        session_id=session_id,
    )


@server.tool(name="prism.explain")
def prism_explain(
    repo_path: str,
    seed_symbol: str | None = None,
    seeds: list[str] | None = None,
    budget_tokens: int = 4000,
    language_tier: str = "auto",
    format: str = "xml",
    task_type: str | None = None,
    d_max: float | None = DEFAULT_D_MAX,
    include_warnings: bool = True,
    detail_level: str = "full",
    api_key: str | None = None,
    ctx: Context | None = None,
    session_id: str | None = None,
) -> dict[str, Any]:
    """Same envelope as `prism.slice`, at a reduced level of detail:

    Args:
        detail_level: "full" (identical to `prism.slice`), "manifest"
            (every packed node listed, `body` blanked), or "summary"
            (`<nodes>`/`<edges>` omitted entirely - metadata/manifest/
            coverage only).
        (all other arguments: see `prism.slice`.)
    """
    return _build_envelope_response(
        repo_path, seed_symbol, seeds, budget_tokens, language_tier, format, task_type, d_max, include_warnings, api_key, ctx,
        detail_level=detail_level, session_id=session_id,
    )


#: Same budget the benchmark's Arm 5 used for the blast-radius manifest and
#: for hydrating it (`harness.config.RETRIEVAL_BUDGET`).
BLAST_RADIUS_DEFAULT_BUDGET = 13_000
#: The returned `callers` list is names and locations only, but a hub seed
#: can have thousands of transitive callers; past this it is cut (sorted by
#: hop) and `callers_truncated` is set.
BLAST_RADIUS_MAX_LISTED_CALLERS = 500


def _manifest_roles(manifest: str) -> list[tuple[str, str]]:
    rows = []
    for line in manifest.splitlines():
        parts = line.split("|")
        if len(parts) >= 2 and not line.startswith("<"):
            rows.append((parts[0], parts[1]))
    return rows


@server.tool(name="prism.blast_radius")
def prism_blast_radius(
    repo_path: str,
    seed_symbol: str,
    budget_tokens: int = BLAST_RADIUS_DEFAULT_BUDGET,
    include_tests: bool = True,
    format: str = "xml",
    api_key: str | None = None,
    ctx: Context | None = None,
    session_id: str | None = None,
) -> dict[str, Any]:
    """What may break if `seed_symbol` changes: every transitive caller
    (tests included by default), plus a token-budgeted context envelope
    with the callers' code.

    This is the retrieval the benchmark measured for blast-radius tasks
    (`reports/harness_r0r1/R0_vs_R1_T5.md`, config R0): the bidirectional
    candidate manifest (transitive callers up to 6 hops, interleaved with
    the seed's downstream dependencies under `budget_tokens`), with every
    `caller` row selected by rule - no model picks - then hydrated by
    `PrismEngine.retrieve_requested`. `prism.slice` uses a different packer
    with a shallower caller search (at most 3 callers per step, 1.5 hops).

    Args:
        repo_path: Absolute path to the repository root (same sandbox rules
            as `prism.slice`).
        seed_symbol: Fully qualified symbol name, exactly as indexed.
            Unknown names return `-32002` with candidates. Playwright/Jest
            tests are `<module>.<describe>.<title>`, Robot Framework tests
            and keywords `<module>.<Name_With_Underscores>`.
        budget_tokens: 500-128000 (default 13000): the manifest and the
            hydrated envelope share it.
        include_tests: Keep test code (Playwright/Jest/Mocha tests, hooks
            and fixtures, Robot test cases, pytest tests) among the callers.
            `False` gives production callers only, as the benchmark did.
        format: "xml" (the `<prism_context>` envelope) or "json".

    Returns `{seed, callers, callers_total, callers_truncated, callers_max_hops,
    callers_cut_at_cap, callers_beyond_cap, callers_beyond_cap_tests,
    callers_in_context, references, references_total, envelope, token_count,
    truncated}` (plus `reachability` when there is no static caller: the cues
    that it runs indirectly, `prism.impact.reachability`). `callers_total`
    counts the callers within `callers_max_hops`; when `callers_cut_at_cap`,
    `callers_beyond_cap` more lie past it. `references` are the seed's uses other than calls (imports,
    `__all__`, type annotations, isinstance/except, values, decorators,
    attribute reads; `prism.graph.references.references_to`): each with its
    `source` (a definition, or a module for module-level code), `kinds`,
    `count`, `file` and `lines`. `callers` lists
    each caller's `symbol`, `hop`, `is_test`, `language`, `file` and `line`,
    nearest first, with no budget applied; `callers_in_context` are the
    ones whose code is in `envelope`.
    """
    if not (500 <= budget_tokens <= 128_000):
        raise MCPError(code=-32602, message=f"budget_tokens must be between 500 and 128000, got {budget_tokens}")
    if format not in ("xml", "json"):
        raise MCPError(code=-32602, message=f"format must be 'xml' or 'json' - got {format!r}")
    try:
        seed_symbol = validate_symbol_name(seed_symbol)
    except SecurityError as exc:
        raise MCPError(code=-32602, message=str(exc)) from exc
    enforce_auth(_authorization_header(ctx), api_key)

    repo_ctx = _repo_context_for_surface(repo_path, session_id)
    seed_symbol = _resolve_seed_or_raise(repo_ctx, seed_symbol)
    builder = repo_ctx.builder

    engine = PrismEngine(builder, repo_ctx.repo_root, contracts=repo_ctx.contracts)
    manifest, universe = engine.build_candidate_manifest(
        seed_symbol, direction="both", budget_tokens=budget_tokens, include_tests=include_tests,
    )
    requested = [q for q, role in _manifest_roles(manifest) if role == "caller" and q != seed_symbol]
    pkg, _skipped = engine.retrieve_requested(seed_symbol, budget_tokens, requested, universe, task_type="blast")
    walk = walk_callers(builder, seed_symbol, max_hops=UPSTREAM_WALK_MAX_HOPS, include_tests=include_tests,
                        count_beyond=True)
    walked = walk.hops
    # The packer labels only direct callers `caller`; a caller two or more
    # hops up comes back as `transitive` with no distance. Label it by hop.
    pkg = pkg.model_copy(update={"nodes": [
        n.model_copy(update={"role": "caller", "distance": float(walked[n.id])})
        if n.id in walked and n.role == "transitive" else n
        for n in pkg.nodes
    ]})
    envelope = pkg.model_dump_json(indent=2) if format == "json" else render(pkg, RenderOptions())
    token_count = count_tokens(envelope)

    ordered = sorted(walked, key=lambda q: (walked[q], q))
    callers = []
    for qname in ordered[:BLAST_RADIUS_MAX_LISTED_CALLERS]:
        info = builder.symbol_table.get(qname)
        callers.append({
            "symbol": qname,
            "hop": walked[qname],
            "is_test": info is not None and info.role == SymbolRole.VERIFICATION,
            "language": info.language_id if info is not None else None,
            "file": _relative_path(repo_ctx.repo_root, info.file) if info is not None else None,
            "line": info.line_range[0] if info is not None else None,
        })
    in_context = sorted({n.id for n in pkg.nodes if n.role != "seed"} & set(walked))
    from prism.graph.references import references_to
    refs = references_to(builder, seed_symbol, include_tests=include_tests, skip=set(walked))
    references = [{"source": r["source"], "is_module": r["is_module"], "kinds": r["kinds"], "count": r["count"],
                   "is_test": r["is_test"], "lines": r["lines"],
                   "file": _relative_path(repo_ctx.repo_root, r["file"]) if r["file"] else None}
                  for r in refs[:BLAST_RADIUS_MAX_LISTED_CALLERS]]
    return {
        "seed": seed_symbol,
        "callers": callers,
        "callers_total": len(walked),
        "callers_truncated": len(walked) > BLAST_RADIUS_MAX_LISTED_CALLERS,
        # the walk's own cap (distinct from the listing cut above): `callers_total` counts callers within
        # `callers_max_hops` only; past it, `callers_beyond_cap` more (`callers_beyond_cap_tests` of them tests)
        "callers_max_hops": walk.max_hops,
        "callers_cut_at_cap": walk.truncated,
        "callers_beyond_cap": walk.beyond,
        "callers_beyond_cap_tests": walk.beyond_tests,
        **({"reachability": [c.to_dict() for c in indirect_cues(builder, repo_ctx.repo_root, seed_symbol)]}
           if not walked else {}),
        "callers_in_context": in_context,
        "references": references,
        "references_total": len(refs),
        "envelope": envelope,
        "token_count": token_count,
        "truncated": token_count > budget_tokens,
    }


#: Bounds on `prism.ask` arguments.
ASK_MAX_QUESTION_CHARS = 2000
ASK_MAX_TOP_K = 50
#: Kept for callers that clear it: `prism.ask`'s question index now lives on
#: its `RepoContext` (`services["nlq"]`, keyed by the builder and the summary
#: index's mtime), so a session's and the snapshot's never evict each other.
_nlq_indexes: dict[tuple, Any] = {}


def _change_context_builder(repo_ctx):
    """One `ChangeContextBuilder` per context, reused across calls (its entry points, digests and groups are a
    function of the builder, which a context never changes)."""
    from prism.impact.context import ChangeContextBuilder
    ccb = repo_ctx.services.get("change_context")
    if ccb is None or ccb.b is not repo_ctx.builder:
        ccb = ChangeContextBuilder(repo_ctx.builder, repo_ctx.repo_root)
        repo_ctx.services["change_context"] = ccb
    return ccb


@server.tool(name="prism.change_context")
def prism_change_context(
    repo_path: str,
    symbol: str,
    budget_tokens: int = 12000,
    include_tests: bool = True,
    format: str = "markdown",
    visible: list[str] | None = None,
    new_code: str | None = None,
    sections: list[str] | None = None,
    api_key: str | None = None,
    ctx: Context | None = None,
    session_id: str | None = None,
) -> dict[str, Any]:
    """Everything to read before changing `symbol`, in one package (`prism.impact.context`):

    1. the codebase's largest directories and how they call each other;
    2. the symbol's directory: its API, dependencies and conventions;
    3. the symbol's full code and its digest (line-cited facts with conditions and certainty);
    4. who depends on it: per caller, what it does with the result, which of the symbol's errors it
       catches or lets propagate, the arguments it passes, whether it awaits;
    5. what it depends on in its callees (their errors, empty returns, state changes);
    6. the conventions and the full code of its two closest siblings, to follow the same style;
    7. its callers' code (full where the budget allows, the call-site windows of long callers, digests after);
    8. its wider impact: transitive callers by hop, entry points and tests that reach it.

    Args:
        repo_path: Absolute path to the repository root (same sandbox rules as `prism.slice`).
        symbol: Fully qualified symbol name, exactly as indexed.
        budget_tokens: 1000-128000 (default 12000) for the whole package.
        include_tests: Keep test callers (default True).
        format: "markdown" (the rendered package) or "json".
        visible: Code the agent already has open, as repo-relative `"file"` or `"file:FIRST-LAST"`; code
            entirely inside it is sent as a pointer to its lines instead of again.
        new_code: The symbol's proposed new code. Adds, first, the calls it breaks (a removed or renamed
            keyword, a new required parameter, arguments that now land in another parameter, a new
            uncaught exception, a new empty return the call uses), each with its file and line.
        sections: Only these sections, computed and returned (the rest left empty): any of "codebase",
            "group", "anchor", "callers", "references", "callees", "conventions", "siblings",
            "caller_code", "impact" ("anchor" is always included). Default: all of them.
        session_id: Answer from a PRISM session (`prism.session_open`) instead of the repository's
            snapshot: the index follows the session's workspace edits.

    Returns `{symbol, context, token_count, callers, transitive_callers, references, references_total, breaks}`
    (`breaks` with new_code); `references` are the sources of its uses other than calls, listed in section 4.
    """
    from prism.impact.context import SECTIONS, parse_visible, render as render_change_context
    if sections is not None and (not isinstance(sections, list) or set(sections) - set(SECTIONS)):
        raise MCPError(code=-32602, message=f"sections must be a list drawn from {list(SECTIONS)} - got {sections!r}")
    if not (1000 <= budget_tokens <= 128_000):
        raise MCPError(code=-32602, message=f"budget_tokens must be between 1000 and 128000, got {budget_tokens}")
    if format not in ("markdown", "json"):
        raise MCPError(code=-32602, message=f"format must be 'markdown' or 'json' - got {format!r}")
    try:
        symbol = validate_symbol_name(symbol)
    except SecurityError as exc:
        raise MCPError(code=-32602, message=str(exc)) from exc
    enforce_auth(_authorization_header(ctx), api_key)
    repo_ctx = _repo_context_for_surface(repo_path, session_id)
    symbol = _resolve_seed_or_raise(repo_ctx, symbol)
    change = _change_context_builder(repo_ctx).build(
        symbol, budget_tokens=budget_tokens, include_tests=include_tests, visible=parse_visible(visible),
        new_code=new_code, sections=sections)
    body = json.dumps(change.to_dict(), default=str) if format == "json" else render_change_context(change)
    return {
        "symbol": symbol,
        "context": body,
        "token_count": change.token_count,
        "callers": [r.caller for r in change.callers],
        "transitive_callers": change.impact.get("transitive_callers", 0),
        "references": [r["source"] for r in change.references],
        "references_total": change.references_total,
        **({"breaks": [{"caller": x.caller, "file": x.file, "line": x.line, "severity": x.severity,
                        "problem": x.problem} for x in change.breaks]} if change.breaks is not None else {}),
    }


@server.tool(name="prism.ask")
def prism_ask(
    question: str,
    repo_path: str | None = None,
    top_k: int = 10,
    action: str | None = None,
    capability: str | None = None,
    api_key: str | None = None,
    ctx: Context | None = None,
    session_id: str | None = None,
) -> dict[str, Any]:
    """Answer a natural-language question about the code with ranked
    symbols (`prism.query.nlq`): BM25 over each function/method/class,
    re-ranked by the triad (stems x physical action x capability), a class
    never above its own matching method, migration files last unless asked
    for. Each hit carries its upstream entry points as display-only
    breadcrumbs, e.g. `[Entry: POST /follow/<username>] -> follow()`.

    Routing is automatic and deterministic (no model is called):
    - the query is classified `identifier` ("Router.include_router"),
      `mixed` (a question naming `user_id`) or `natural_language`; for the
      first two, symbols whose qualified name the query names are pinned
      first (`pinned: true`), the ranked hits follow;
    - when the repository has an offline summary index (`prism summarize`)
      built by the locked pipeline and covering >= 95% of its functions,
      each function's one-line summary is scored as a second field at
      weight 0.5; otherwise the weight is 0.
    Both are reported in `intent.route` and `intent.summary_weight`.

    Args:
        question: The question, e.g. "Where are notifications saved to the
            database?" (1-2000 characters).
        repo_path: Absolute path to the repository root (same sandbox rules
            as `prism.slice`).
        top_k: Hits to return, 1-50 (default 10).
        action / capability: Override the intent read off the question - an
            action of `READ`, `MUTATE`, `SEND`, `RECEIVE`, `EXECUTE`, `WAIT`
            or `CONNECT`; a capability of `DATABASE_IO` or a primitive name
            such as `PRIM_NET_CONNECT`. Give either to use your own reading
            of the question; omit both for the built-in rule.

    Returns `{question, intent: {action?, capability?, source, route,
    summary_weight}, hits: [{rank, qname, kind, location, score, pinned,
    legs: {stems, capability, action, capability_source}, entry_context}]}`. Feed a hit's `qname` to
    `prism.slice` or `prism.blast_radius` for its context.
    """
    from prism.query.nlq import NLQIndex
    from prism.semantics.bitmask import FeatureBit
    from prism.semantics.triad import DATABASE_IO, PHYSICAL_ACTIONS
    from prism.summaries.index import index_path
    if not isinstance(question, str) or not question.strip() or len(question) > ASK_MAX_QUESTION_CHARS:
        raise MCPError(code=-32602, message=f"question must be 1-{ASK_MAX_QUESTION_CHARS} characters")
    if not (1 <= top_k <= ASK_MAX_TOP_K):
        raise MCPError(code=-32602, message=f"top_k must be between 1 and {ASK_MAX_TOP_K}, got {top_k}")
    if action is not None and action not in PHYSICAL_ACTIONS:
        raise MCPError(code=-32602, message=f"action must be one of {sorted(PHYSICAL_ACTIONS)} - got {action!r}")
    if capability is not None and capability != DATABASE_IO and not (
        capability.startswith("PRIM_") and capability in FeatureBit.__members__
    ):
        raise MCPError(code=-32602, message=f"capability must be DATABASE_IO or a PRIM_* primitive - got {capability!r}")
    enforce_auth(_authorization_header(ctx), api_key)
    repo_ctx = _repo_context_for_surface(repo_path, session_id)
    summaries = index_path(repo_ctx.repo_root)
    # a new `prism summarize` run (a changed summaries.json) rebuilds the index
    key = (id(repo_ctx.builder), summaries.stat().st_mtime_ns if summaries.exists() else None)
    held = repo_ctx.services.get("nlq")          # one per context: a new index (reindex, refresh) is a new context
    if held is None or held[0] != key:
        held = (key, NLQIndex(repo_ctx.builder, repo_ctx.repo_root, summaries="auto"))
        repo_ctx.services["nlq"] = held
    intent: Any = "rule"
    if action is not None or capability is not None:
        intent = {k: v for k, v in (("action", action), ("capability", capability)) if v is not None}
    return held[1].search(question, top_k=top_k, intent=intent)


# --------------------------------------------------------------------- #
# Sessions (`prism.session`): an edit-aware index per workspace, by handle.
# --------------------------------------------------------------------- #
@server.tool(name="prism.session_open")
def prism_session_open(
    repo_path: str,
    auto_refresh: bool = True,
    incremental: bool = True,
    api_key: str | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    """Open a PRISM session on a workspace you are editing, and return its `session_id`.

    A session owns its own index of the workspace, which follows your edits: after an edit only
    the edited files and those depending on them are re-indexed, and a file you left unparsable
    keeps its last parsable version (the answers say so). Pass `session_id` to `prism.change_context`,
    `prism.blast_radius`, `prism.slice`, `prism.explain` or `prism.ask` to answer from it.

    Args:
        repo_path: The workspace (absolute path; same sandbox rules as `prism.slice`).
        auto_refresh: Re-check the workspace for edits before every answer (default). With False,
            the index moves only on `prism.session_refresh`.
        incremental: Re-index only what an edit touched (default); False rebuilds fully.

    Returns `{session_id, workspace, files, gated, index_seconds}`. The handle is all the server
    keeps for you: it works over any transport, stateless HTTP included. Close it with
    `prism.session_close`.
    """
    import time as _time
    from prism.session import SESSIONS, Session
    enforce_auth(_authorization_header(ctx), api_key)
    _validate_repo_path_for_surface(repo_path)
    root = GraphCache.canonical_path(repo_path)
    if not os.path.isdir(root):
        raise MCPError(code=-32001, message=f"repository path does not exist or is not a directory: {root}")
    t = _time.perf_counter()
    session = Session.open(root, incremental=incremental)
    session.auto_refresh = auto_refresh
    sid = SESSIONS.attach(session)
    return {"session_id": sid, "workspace": session.workspace, "files": len(session.index.files),
            "gated": session.index.gated_files(), "index_seconds": round(_time.perf_counter() - t, 3)}


@server.tool(name="prism.session_refresh")
def prism_session_refresh(
    session_id: str,
    paths: list[str] | None = None,
    api_key: str | None = None,
    ctx: Context | None = None,
) -> dict[str, Any]:
    """Tell PRISM you edited the session's workspace: re-index what changed and check the edits.

    Args:
        session_id: From `prism.session_open`.
        paths: The workspace-relative files you edited (default: every file whose bytes changed).

    Returns `{changed, gated, rebuilt, seconds, notes}`: the files whose bytes changed, those left
    unparsable (the index keeps their last parsable version), whether the index was rebuilt, and
    per edited file what the edit introduced - a syntax error, a name now undefined, an import that
    no longer resolves, a call that no longer binds to the parameters of the function it calls
    (`prism.gateway.static_guard`). Nothing is blocked; an empty `notes` means nothing was found.
    """
    enforce_auth(_authorization_header(ctx), api_key)
    if paths is not None and (not isinstance(paths, list) or any(".." in str(p).replace("\\", "/").split("/")
                                                                  for p in paths)):
        raise MCPError(code=-32602, message="paths must be a list of workspace-relative paths without '..'")
    try:
        return _session(session_id).notify_edit(paths).to_dict()
    except ValueError as exc:
        raise MCPError(code=-32602, message=str(exc)) from exc


@server.tool(name="prism.session_close")
def prism_session_close(session_id: str, api_key: str | None = None, ctx: Context | None = None) -> dict[str, Any]:
    """Close a PRISM session: its index and scratch copy are removed. Returns `{closed}`."""
    from prism.session import SESSIONS
    enforce_auth(_authorization_header(ctx), api_key)
    return {"closed": SESSIONS.close(session_id)}


def run_server(transport: str = "stdio", repo_path: str | None = None) -> None:
    """Entry point for `prism mcp` (`src/prism/cli.py`). `repo_path`, if given,
    becomes the default `repo_path` for any tool call that omits it -
    via `PRISM_MCP_DEFAULT_REPO` (see `GraphCache.canonical_path`), not by
    changing this process's actual working directory.
    """
    if repo_path is not None:
        os.environ["PRISM_MCP_DEFAULT_REPO"] = os.path.abspath(repo_path)
    server.run(transport=transport)
