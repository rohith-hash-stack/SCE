"""Prism command-line interface: `prism index`, `prism query`."""
from __future__ import annotations

import json
import os
from typing import TYPE_CHECKING

import click

from prism.analysis.hybrid_engine import DEFAULT_RUNTIME_BIAS, HybridFlowEngine
from prism.git_files import keep_git_visible
from prism.graph.concrete_builder import ConcreteGraphBuilder
from prism.graph.hierarchy import compute_hierarchical_profile
from prism.graph.metamodel import SemanticMetamodel
from prism.graph.robot_framework import ROBOT_EXTENSIONS, link_robot_framework
from prism.graph.symbol_table import GlobalSymbolTable
from prism.language_tiers import TIER_1_ONLY_LANGUAGES
from prism.parser.tree_sitter_loader import EXTENSION_LANGUAGE_MAP
from prism.query.errors import QueryValidationError
from prism.query.schema import VALID_TASK_TYPES, PrismQuery
from prism.surface.renderer import render as render_envelope
from prism.runtime.contract_cache import compute_or_load_contracts
from prism.runtime.index_cache import load_pipeline_from_cache, save_pipeline_to_cache
from prism.runtime.reconciler import (
    GraphReconciler,
    heal_and_apply_runtime_state,
    ingest_otel_file,
    load_runtime_state,
    load_trace_file,
    merge_result_into_state,
    new_trace_path,
    runtime_state_path,
    save_runtime_state,
    write_trace_file,
)
from prism.runtime.trace_ingester import merge_env_traces
from prism.runtime.trace_validator import StaleTraceError
from prism.runtime.tracer import run_traced_pytest
from prism.serializers.json_debug import render_json_debug
from prism.serializers.markdown import render_markdown
from prism.slicer.distance import DistanceConfig, DistanceEngine
from prism.slicer.blueprint import mine_sibling_blueprint
from prism.slicer.knapsack import QUERY_TYPE_BUG_LOCALIZATION, QUERY_TYPE_GENERAL, ContextKnapsackPacker
from prism.tagger.engine import TaggingEngine

if TYPE_CHECKING:
    from prism.deps.index import DependencyIndex

IGNORED_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
    ".mypy_cache", ".pytest_cache", ".tox", "site-packages", ".prism_cache",
    ".prism",   # PRISM's own generated caches (flow, contracts, index), named although dot-dirs are skipped anyway
}


#: `--language-tier` values (Issues #1/#2/#3): "permissive" (default)
#: indexes every language Prism supports at whatever precision it
#: actually has; "tier1-only" restricts indexing to Tier 1 (Semantic &
#: Instance Precision) languages only - currently just Python - for a
#: caller that wants to guarantee every symbol in the resulting context
#: carries Rule A-D/instance-binding-grade resolution, with no
#: lower-precision (CST-only) language mixed in.
LANGUAGE_TIER_PERMISSIVE = "permissive"
LANGUAGE_TIER_TIER1_ONLY = "tier1-only"

#: Phase K, Invariant 3: the one deterministic exit-code mapping every
#: query/retrieval command's own domain-error handling goes through,
#: rather than each command hand-rolling its own `SystemExit` call with
#: a different, inconsistent code (before this phase: `query` never
#: validated its budget at all; `causal-query` validated via
#: `PrismQuery` but surfaced every failure - a bad budget or an unknown
#: seed alike - as exit code 1 via `raise SystemExit(f"error: {exc}")`,
#: since `SystemExit` given a non-int argument always exits 1 and prints
#: that argument to stderr, regardless of what the message says).
EXIT_INVALID_ARGUMENT = 2
EXIT_SYMBOL_NOT_FOUND = 3


def _fail(message: str, code: int) -> None:
    """Prints `error: {message}` to stderr and exits with `code` - see
    `EXIT_INVALID_ARGUMENT`/`EXIT_SYMBOL_NOT_FOUND` above for the two
    domain-specific codes; a command with its own different failure
    class (a stale trace, an out-of-range `--runtime-bias`) still calls
    this with `code=1` (the general runtime/extraction-error code) for
    the same consistent stderr formatting, rather than echoing and
    raising `SystemExit` separately itself.
    """
    click.echo(f"error: {message}", err=True)
    raise SystemExit(code)


def _resolve_legacy_go_bare_seed(builder: ConcreteGraphBuilder, symbol: str) -> str | None:
    """Item 16 (second post-implementation audit): backward-compatible
    seed resolution for a bare Go method name (`"JSON"`) against Issue
    B1's receiver-qualified registration (`"Context.JSON"`) - a qualified
    name always contains at least one `.`, so a bare `symbol` here can
    only ever have meant the old flat naming. Reuses
    `ConcreteGraphBuilder._go_method_registry` (Item 3), which already
    indexes every Go method by its own simple name for exactly this kind
    of "is there exactly one match" lookup. Returns `None` (never
    guesses) for a qualified-looking symbol, zero matches, or - unlike
    Item 3 Stage 2's own tentative-call fallback, which still binds a
    lower-confidence edge in that case - more than one match, since
    silently picking one of several same-named receiver methods for a
    query's own *seed* (not a mid-graph call edge) would be misleading
    about which symbol the returned context is actually for.
    """
    if "." in symbol:
        return None
    candidates = builder._go_method_registry().get(symbol)
    if candidates is None or len(candidates) != 1:
        return None
    return candidates[0]


def discover_files(repo_root: str, language_tier: str = LANGUAGE_TIER_PERMISSIVE) -> list[str]:
    allowed_extensions = (
        {ext for ext, lang in EXTENSION_LANGUAGE_MAP.items() if lang in TIER_1_ONLY_LANGUAGES}
        if language_tier == LANGUAGE_TIER_TIER1_ONLY
        else EXTENSION_LANGUAGE_MAP
    )
    files: list[str] = []
    for dirpath, dirnames, filenames in os.walk(repo_root):
        dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS and not d.startswith(".")]
        for filename in filenames:
            if any(filename.endswith(ext) for ext in allowed_extensions):
                files.append(os.path.join(dirpath, filename))
    return sorted(keep_git_visible(repo_root, files))


def discover_robot_files(repo_root: str, language_tier: str = LANGUAGE_TIER_PERMISSIVE) -> list[str]:
    """`.robot`/`.resource` files (`prism.graph.robot_framework`); none
    under `tier1-only`, which indexes Python alone."""
    if language_tier == LANGUAGE_TIER_TIER1_ONLY:
        return []
    files: list[str] = []
    for dirpath, dirnames, filenames in os.walk(repo_root):
        dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS and not d.startswith(".")]
        for filename in filenames:
            if filename.endswith(ROBOT_EXTENSIONS):
                files.append(os.path.join(dirpath, filename))
    return sorted(keep_git_visible(repo_root, files))


def build_pipeline(
    repo_path: str, language_tier: str = LANGUAGE_TIER_PERMISSIVE, use_cache: bool = True,
    dependencies: "DependencyIndex | None" = None, tag: bool = True,
) -> tuple[ConcreteGraphBuilder, dict[str, set[str]]]:
    """Run Stages 1-3 (parse, link, tag) end to end for one repository.

    `tag=False` (the PRISM_GW_R arm's working index, `WorkingIndex(lazy_tags=True)`) skips Stage 3 and returns
    `None` for the tag matrix: the caller tags on first use. The cache is not written then.

    Item 12 (second post-implementation audit): when `use_cache` (default
    True), a whole-repository content-hash fingerprint match against
    `.prism/cache/index.db` (`prism.runtime.index_cache`) skips parsing
    and linking entirely and rehydrates the exact same `(builder,
    tag_matrix)` shape from the last cached run - see that module's own
    docstring for why this is a whole-repo fingerprint, not per-file
    incremental linking. Any cache miss, corruption, or `use_cache=False`
    falls straight through to the full Stage 1-3 run below, and a fresh
    result is always cached afterward for next time.

    `dependencies` (opt-in): resolve calls into installed third-party
    packages against their offline summaries (`prism.deps`). Each called
    dependency entry point becomes one external boundary node carrying its
    capability summary; no dependency internals enter the index. The
    whole-repo index cache is bypassed in this mode - its fingerprint does
    not cover dependency state.
    """
    repo_root = os.path.abspath(repo_path)
    files = discover_files(repo_root, language_tier)
    # Robot Framework suites/resources have no grammar: they are read by
    # `prism.graph.robot_framework` after Pass 2, but still belong in the
    # cache fingerprint so editing one invalidates the cache.
    robot_files = discover_robot_files(repo_root, language_tier)
    fingerprint_files = sorted(files + robot_files)

    if dependencies is not None:
        use_cache = False
    if use_cache:
        cached = load_pipeline_from_cache(repo_root, fingerprint_files, language_tier)
        if cached is not None:
            return cached

    symbol_table = GlobalSymbolTable()
    builder = ConcreteGraphBuilder(repo_root, symbol_table)
    if dependencies is None:
        builder.pass1_collect_definitions(files)
        builder.pass2_resolve_calls(files)
    else:
        from prism.deps.host import attach_dependency_headers, cleanup_header_root, detach_dependency_headers

        header_files, summaries, header_root = attach_dependency_headers(builder, files, dependencies)
        try:
            builder.pass1_collect_definitions(files + header_files)
            builder.pass2_resolve_calls(files + header_files)
            detach_dependency_headers(builder, summaries, header_root)
        finally:
            cleanup_header_root(header_root)
    if robot_files:
        link_robot_framework(builder, robot_files)
    if not tag:
        return builder, None
    tag_matrix = TaggingEngine().tag_graph(builder)

    if use_cache:
        save_pipeline_to_cache(repo_root, fingerprint_files, language_tier, builder, tag_matrix)

    return builder, tag_matrix


@click.group()
@click.version_option(package_name="prism-context")
def main() -> None:
    """Prism: deterministic, offline repo context extraction."""


@main.command()
@click.argument("repo_path", type=click.Path(exists=True, file_okay=False))
@click.option("--debug-json", is_flag=True, help="Emit the full dual-layer graph as JSON instead of a summary.")
@click.option(
    "--language-tier", "language_tier",
    type=click.Choice([LANGUAGE_TIER_PERMISSIVE, LANGUAGE_TIER_TIER1_ONLY]),
    default=LANGUAGE_TIER_PERMISSIVE, show_default=True,
    help="'permissive' indexes every supported language; 'tier1-only' restricts indexing to Tier 1 "
    "(Semantic & Instance Precision) languages only - see prism.language_tiers.",
)
def index(repo_path: str, debug_json: bool, language_tier: str) -> None:
    """Parse REPO_PATH and summarize the dual-layer semantic graph."""
    builder, tag_matrix = build_pipeline(repo_path, language_tier)

    if debug_json:
        click.echo(render_json_debug(builder, tag_matrix))
        return

    tag_counts: dict[str, int] = {}
    for tags in tag_matrix.values():
        for tag in tags:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1

    click.echo(f"Repository: {os.path.abspath(repo_path)}")
    click.echo(f"Symbols indexed: {len(builder.symbol_table)}")
    click.echo(f"CALLS edges: {builder.graph.number_of_edges()}")
    if builder._go_receiver_call_sites_total > 0:
        # Item 3: only shown when the repo actually has Go receiver-shaped
        # call sites to report on - silent (not a misleading "1.0") for
        # a repo with no Go at all.
        click.echo(f"Go call resolution ratio: {builder.go_call_resolution_ratio:.2%}")
    click.echo("Tag distribution:")
    if not tag_counts:
        click.echo("  (none)")
    for tag, count in sorted(tag_counts.items(), key=lambda kv: (-kv[1], kv[0])):
        click.echo(f"  {tag}: {count}")
    if builder.index_errors:
        # Item 4 (second post-implementation audit): a file an error
        # boundary caught and skipped (INDEX_ERROR_SKIPPED) during
        # indexing - visible here rather than only in whatever `logging`
        # configuration (if any) the caller happens to have.
        click.echo(f"Skipped files (indexing errors): {len(builder.index_errors)}")
        for entry in builder.index_errors:
            click.echo(f"  {entry['file']} [{entry['stage']}] {entry['category']}: {entry['message']}")


@main.command()
@click.argument("repo_path", type=click.Path(exists=True, file_okay=False))
@click.argument("symbol")
@click.option("--budget", type=int, default=4000, show_default=True, help="Token budget for the packed context.")
@click.option(
    "--lambda-weight", "lambda_weight", type=float, default=0.7, show_default=True,
    help="Structural (G_C) vs. semantic (G_T) distance balance.",
)
@click.option("--json", "as_json", is_flag=True, help="Emit the packed context as JSON instead of Markdown.")
@click.option("-o", "--output", type=click.Path(dir_okay=False), help="Write the context package to a file instead of stdout.")
@click.option(
    "--trace-file", "trace_files", multiple=True, type=click.Path(exists=True, dir_okay=False),
    help="Path to a Prism JSON trace export or a raw OpenTelemetry JSON export (may be given more than once, "
    "one per environment, to merge several - see prism.runtime.trace_ingester).",
)
@click.option(
    "--runtime-bias", "runtime_bias", type=float, default=DEFAULT_RUNTIME_BIAS, show_default=True,
    help="Blend of runtime execution evidence into edge weighting, in [0.0, 1.0]. 0.0 forces purely static "
    "traversal while retaining contract/telemetry rendering; only takes effect when --trace-file is given.",
)
@click.option(
    "--strict-trace-validation", "strict_trace_validation", is_flag=True,
    help="Reject (raise) instead of warn-and-skip when an ingested trace's git commit or file SHA-256 "
    "fingerprints don't match the current repository state.",
)
@click.option(
    "--query-type", "query_type", type=click.Choice([QUERY_TYPE_GENERAL, QUERY_TYPE_BUG_LOCALIZATION]),
    default=QUERY_TYPE_GENERAL, show_default=True,
    help="Query intent hint. 'bug_localization' documents/reinforces Fallibility-Based Knapsack Pruning "
    "(infallible-leaf dependencies are always pruned to a compact signature regardless of this flag, "
    "since packing is always budget-constrained - see prism.slicer.knapsack).",
)
@click.option(
    "--language-tier", "language_tier",
    type=click.Choice([LANGUAGE_TIER_PERMISSIVE, LANGUAGE_TIER_TIER1_ONLY]),
    default=LANGUAGE_TIER_PERMISSIVE, show_default=True,
    help="'permissive' indexes every supported language; 'tier1-only' restricts indexing to Tier 1 "
    "(Semantic & Instance Precision) languages only - see prism.language_tiers.",
)
def query(
    repo_path: str, symbol: str, budget: int, lambda_weight: float, as_json: bool, output: str | None,
    trace_files: tuple[str, ...], runtime_bias: float, strict_trace_validation: bool, query_type: str,
    language_tier: str,
) -> None:
    """Extract a variable-resolution context package for SYMBOL (a fully
    qualified name, e.g. `src.controllers.checkout.process_checkout`)."""
    # Phase K, Invariant 3: budget validation via the same PrismQuery
    # contract gate `causal-query` already used (Phase G) - previously
    # this command had none at all, silently accepting `--budget 0` or
    # a negative budget and rendering a degraded-but-"successful"
    # document instead of rejecting the request outright.
    try:
        PrismQuery(budget=budget, seed=symbol)
    except QueryValidationError as exc:
        _fail(str(exc), EXIT_INVALID_ARGUMENT)

    builder, tag_matrix = build_pipeline(repo_path, language_tier)

    if symbol not in builder.symbol_table:
        # Item 16 (second post-implementation audit) - Benchmark
        # Calibration Baseline Break: Issue B1 changed Go method
        # registration from a bare simple name (`JSON`) to receiver-
        # qualified (`Context.JSON`) - a real, deliberate, necessary fix
        # (see CHANGELOG.md's own "Benchmark Calibration Baseline Break"
        # entry), but it silently breaks any caller (a saved query, a
        # script, a benchmark task definition written against the old
        # naming) still passing the old bare name. A bare `symbol` (no
        # `.` in it - a qualified name always has at least one) that
        # matches exactly one Go receiver method's own simple name
        # resolves to it, with a visible deprecation warning, rather
        # than failing outright.
        resolved = _resolve_legacy_go_bare_seed(builder, symbol)
        if resolved is not None:
            click.echo(
                f"warning: seed '{symbol}' resolved to receiver method '{resolved}'. "
                "Update seed to fully-qualified name.",
                err=True,
            )
            symbol = resolved
        else:
            click.echo(f"error: symbol '{symbol}' not found in {repo_path}", err=True)
            click.echo("hint: run `prism index REPO_PATH --debug-json` to list known symbols.", err=True)
            raise SystemExit(EXIT_SYMBOL_NOT_FOUND)
    if not 0.0 <= runtime_bias <= 1.0:
        _fail(f"--runtime-bias must be between 0.0 and 1.0, got {runtime_bias}", EXIT_INVALID_ARGUMENT)

    repo_root = os.path.abspath(repo_path)
    contracts = compute_or_load_contracts(builder, repo_root)

    metamodel = SemanticMetamodel()
    distance_engine = DistanceEngine(metamodel, tag_matrix, DistanceConfig(lambda_weight=lambda_weight))
    # Reserve room for the hierarchical-intent-profile + idiomatic-
    # blueprint sections rendered around the packed items (see
    # ContextKnapsackPacker.DEFAULT_RESERVED_OVERHEAD_TOKENS) - both are
    # always included in the Markdown path below, so the *rendered
    # document* actually respects `--budget`, not just the packed-items
    # portion of it.
    packer = ContextKnapsackPacker(
        token_budget=budget, reserved_overhead_tokens=ContextKnapsackPacker.DEFAULT_RESERVED_OVERHEAD_TOKENS
    )
    result = packer.pack(symbol, builder, tag_matrix, distance_engine, contracts=contracts, query_type=query_type)

    runtime_overlay = None
    hybrid_flow_result = None
    if trace_files:
        try:
            runtime_overlay = merge_env_traces(list(trace_files), repo_root, strict=strict_trace_validation)
        except StaleTraceError as exc:
            click.echo(f"error: {exc}", err=True)
            raise SystemExit(1) from exc
        for rejection in runtime_overlay.rejected:
            click.echo(f"warning: {rejection}", err=True)
        all_counts: dict[tuple[str, str], int] = {}
        all_errors: dict[tuple[str, str], int] = {}
        all_breakdown: dict[tuple[str, str], dict[str, int]] = {}
        for env, counts in runtime_overlay.per_env_edge_counts.items():
            for edge, count in counts.items():
                all_counts[edge] = all_counts.get(edge, 0) + count
                all_breakdown.setdefault(edge, {})[env] = count
        for env, errors in runtime_overlay.per_env_edge_errors.items():
            for edge, count in errors.items():
                all_errors[edge] = all_errors.get(edge, 0) + count
        builder.apply_runtime_overlay(all_counts, all_errors, all_breakdown)
        if runtime_overlay.per_env_run_counts:
            hybrid_flow_result = HybridFlowEngine(runtime_overlay, alpha=runtime_bias).analyze_from_seed(
                builder, contracts, symbol
            )

    if as_json:
        payload = {
            "seed": result.seed,
            "budget": result.budget,
            "allocated_tokens": result.allocated_tokens,
            "preserved_semantics": result.preserved_semantics,
            "budget_exceeded": result.budget_exceeded,
            "seed_cost": result.seed_cost,
            "items": [
                {"symbol": i.symbol, "resolution": i.resolution, "language": i.language_id, "content": i.content}
                for i in result.items
            ],
        }
        text = json.dumps(payload, indent=2)
    else:
        hierarchy = compute_hierarchical_profile(builder, contracts, repo_root)
        blueprint = mine_sibling_blueprint(builder, symbol)
        text = render_markdown(
            result, tag_matrix, contracts=contracts, graph=builder.graph, hierarchy=hierarchy,
            runtime_overlay=runtime_overlay, hybrid_flow_result=hybrid_flow_result, blueprint=blueprint,
        )

    if output:
        with open(output, "w") as f:
            f.write(text)
        click.echo(f"Wrote context package to {output}")
    else:
        click.echo(text)


def _causal_query_json(package) -> str:
    """Phase K, Invariant 2: 'metadata, symbol list, and token counts' -
    built from the real `ContextPackage` `PrismEngine.retrieve` returns,
    not a second, independently-shaped dict."""
    return json.dumps({
        "seed": package.seed.symbol,
        "budget": {"tokens": package.budget.tokens, "tokenizer": package.budget.tokenizer, "exact": package.budget.exact},
        "manifest": {
            "packed_nodes": package.manifest.packed_nodes,
            "considered_nodes": package.manifest.considered_nodes,
            "reachable_nodes": package.manifest.reachable_nodes,
        },
        "symbols": [
            {"id": n.id, "role": n.role, "distance": n.distance, "cost": n.cost, "compression": n.compression}
            for n in package.nodes
        ],
        "causal_path": (
            [{"order": s.order, "symbol": s.symbol, "distance": s.distance, "role": s.role} for s in package.causal_path.stages]
            if package.causal_path is not None else None
        ),
    }, indent=2)


def _causal_query_summary(package) -> str:
    lines = [
        f"Causal context for {package.seed.symbol} (budget {package.budget.tokens} tokens, "
        f"tokenizer={package.budget.tokenizer}):",
        f"  Symbols packed: {package.manifest.packed_nodes} (of {package.manifest.considered_nodes} considered, "
        f"{package.manifest.reachable_nodes} reachable)",
    ]
    for node in package.nodes:
        marker = "seed" if node.role == "seed" else f"dist={node.distance:.3f}"
        lines.append(f"    {node.id}  [{node.role}, {marker}, cost={node.cost}, {node.compression}]")
    if package.causal_path is not None:
        lines.append(f"  Causal steps ({'truncated' if package.causal_path.truncated else 'complete'}):")
        for stage in package.causal_path.stages:
            lines.append(f"    {stage.order}. {stage.symbol} [{stage.role}, dist={stage.distance:.3f}]")
    else:
        lines.append("  Causal steps: (none - <causal_path> not included for this task_type)")
    return "\n".join(lines)


@main.command(name="causal-query")
@click.argument("repo_path", type=click.Path(exists=True, file_okay=False))
@click.argument("symbol")
@click.option("--budget", type=int, default=4000, show_default=True, help="Token budget for the packed context.")
@click.option(
    "--max-hops", "max_hops", type=float, default=6.0, show_default=True,
    help="Continuous Dijkstra distance horizon (Section 2.4/Part 2) - a candidate farther than this from the "
    "seed is never considered, however cheap or feature-rich.",
)
@click.option(
    "--task-type", "task_type", type=click.Choice(sorted(VALID_TASK_TYPES)), default=None,
    help="Phase G: validated via PrismQuery against the real, canonical 5-value task_type enum "
    "(benchmarks.ground_truth.schema.EvaluationTask.task_type) - gates the <causal_path> block "
    "build_context_package renders (Phase K: this command now calls it directly).",
)
@click.option(
    "--format", "output_format", type=click.Choice(["xml", "json", "summary"]), default="xml", show_default=True,
    help="Phase K, Invariant 2: 'xml' emits the canonical <prism_context> envelope (prism.surface.renderer."
    "render) - the same shape prism.slice's MCP tool produces; 'json' the equivalent packed-context metadata; "
    "'summary' a short human-readable listing.",
)
@click.option("--json", "as_json", is_flag=True, help="Deprecated alias for --format json.")
def causal_query(
    repo_path: str, symbol: str, budget: int, max_hops: float, task_type: str | None, output_format: str, as_json: bool,
) -> None:
    """v1.1 Causal Coupling & Submodular Coverage: pack SYMBOL's context
    using the Continuous Dijkstra topological distance (causally-coupled
    data-flow/guard edges shorten graph distance) and the bitwise
    submodular-coverage knapsack (`prism.packer.submodular_knapsack`) -
    a companion engine to `prism query`'s own `D_hybrid`/greedy-knapsack
    pipeline, not a replacement for it (see docs/design_formalism.md
    Section 8 for why both exist side by side).
    """
    if as_json:
        output_format = "json"
    # Phase G, Invariant 1 (Phase K, Invariant 3): validate the query
    # contract (budget, task_type) before any indexing work runs -
    # PrismQuery.__post_init__ raises QueryValidationError for a non-
    # positive/over-cap budget or an unrecognized task_type (click's own
    # Choice already rejects the latter before this point, but PrismQuery
    # is still the single, reusable validation gate every real caller of
    # this query shape - CLI, MCP, a future one - should go through, not
    # a CLI-only duplicate). Exit code 2: a rejected query contract is an
    # invalid-argument error, not a general runtime one.
    try:
        PrismQuery(budget=budget, seed=symbol, task_type=task_type, d_max=max_hops)
    except QueryValidationError as exc:
        _fail(str(exc), EXIT_INVALID_ARGUMENT)

    builder, _tag_matrix = build_pipeline(repo_path)
    if symbol not in builder.symbol_table:
        _fail(f"seed symbol '{symbol}' was not found in the concrete graph (unknown or external symbol)", EXIT_SYMBOL_NOT_FOUND)

    # Phase K, Invariant 4: wired directly through prism.engine.
    # PrismEngine (Phase H) and build_context_package - the exact same
    # pipeline prism.slice's MCP tool already uses - rather than this
    # command rendering pack_symbol_context's own raw SubmodularPackResult
    # three independently-shaped ways. Imported here, not at module
    # level: prism.engine itself imports build_pipeline from this very
    # module (prism.cli), so a top-level import would be circular -
    # the same lazy-import pattern this file already uses for `prism
    # mcp`'s own `prism.mcp.server.run_server` import, for the same
    # layering reason.
    from prism.engine import PrismEngine

    repo_root = os.path.abspath(repo_path)
    contracts = compute_or_load_contracts(builder, repo_root)
    engine = PrismEngine(builder, repo_root, contracts=contracts)
    package = engine.retrieve(symbol, budget, task_type=task_type, max_hops=max_hops)

    if output_format == "xml":
        click.echo(render_envelope(package))
    elif output_format == "json":
        click.echo(_causal_query_json(package))
    else:
        click.echo(_causal_query_summary(package))


@main.command(
    context_settings={"ignore_unknown_options": True},
    help=(
        "Record a runtime trace and reconcile it into the static graph.\n\n"
        "\b\n"
        "  prism trace --repo . -- pytest tests/test_orders.py\n"
        "  prism trace --repo . --ingest-otel ./traces/otel_export.json"
    ),
)
@click.option("--repo", "repo_path", default=".", type=click.Path(exists=True, file_okay=False), help="Repository root (default: current directory).")
@click.option(
    "--ingest-otel", "otel_path", type=click.Path(exists=True, dir_okay=False), default=None,
    help="Ingest an OpenTelemetry JSON export instead of running a traced command.",
)
@click.argument("command", nargs=-1, type=click.UNPROCESSED)
def trace(repo_path: str, otel_path: str | None, command: tuple[str, ...]) -> None:
    repo_root = os.path.abspath(repo_path)

    if otel_path:
        events = ingest_otel_file(otel_path)
        trace_path = new_trace_path(repo_root)
        write_trace_file(trace_path, events)
        click.echo(f"Ingested {len(events)} event(s) from {otel_path}")
    else:
        if not command:
            click.echo("error: no command given - expected e.g. `prism trace --repo . -- pytest tests/`", err=True)
            raise SystemExit(1)
        cmd = list(command)
        if cmd[0] != "pytest":
            click.echo(f"error: only a `pytest` command is currently supported for live tracing, got {cmd[0]!r}", err=True)
            raise SystemExit(1)
        trace_path = new_trace_path(repo_root)
        exit_code = run_traced_pytest(repo_root, trace_path, cmd[1:])
        events = load_trace_file(trace_path) if trace_path.exists() else []
        if exit_code != 0:
            click.echo(f"warning: traced command exited with status {exit_code} - the trace may be incomplete", err=True)

    builder, tag_matrix = build_pipeline(repo_root)
    result = GraphReconciler(builder, tag_matrix).reconcile(events)

    state = load_runtime_state(repo_root)
    state = merge_result_into_state(state, result, trace_path.name)
    save_runtime_state(repo_root, state)

    click.echo(f"Trace written to {trace_path}")
    click.echo(f"Runtime events processed: {len(events)}")
    click.echo(f"  Confirmed edges (this run):          {len(result.confirmed_edges)}")
    click.echo(f"  Newly discovered edges (this run):   {len(result.discovered_edges)}")
    click.echo(f"  Sink-tagged symbols (this run):      {len(result.sink_symbols)}")
    click.echo(f"  Unresolved events (this run):        {len(result.unresolved_events)}")
    if result.orphan_reasons:
        for reason, count in sorted(result.orphan_reasons.items()):
            click.echo(f"    {reason}: {count}")
    click.echo(f"  RuntimeTrust (this run):             {result.trust_score:.0%}")
    if result.trust_warning:
        click.echo(f"  warning: {result.trust_warning}", err=True)
    if result.dynamic_tagged_symbols:
        click.echo(f"  Symbols newly tagged #dynamic:       {len(result.dynamic_tagged_symbols)}")
    if result.non_observed_edges:
        click.echo(f"  Static edges flagged unobserved (this run): {len(result.non_observed_edges)}")
    if result.fuzzy_matched_edges:
        click.echo(f"  Fuzzy-anchor-matched edges (this run):      {len(result.fuzzy_matched_edges)}")
        click.echo(f"  Orphan resolution ratio (this run):         {result.orphan_resolution_ratio:.0%}")
    click.echo(f"Runtime state saved to {runtime_state_path(repo_root)}")


@main.command()
@click.option("--repo", "repo_path", default=".", type=click.Path(exists=True, file_okay=False), help="Repository root (default: current directory).")
def status(repo_path: str) -> None:
    """Show combined static + runtime-confirmed graph status."""
    repo_root = os.path.abspath(repo_path)
    builder, tag_matrix = build_pipeline(repo_root)
    state = load_runtime_state(repo_root)

    if state.get("trace_files"):
        reconciliation = heal_and_apply_runtime_state(builder, tag_matrix, state, repo_root)
        if reconciliation.renamed:
            click.echo(f"Self-healed {len(reconciliation.renamed)} renamed symbol(s) in runtime state:")
            for old_name, new_name in sorted(reconciliation.renamed.items()):
                click.echo(f"  {old_name} -> {new_name}")
        if reconciliation.ambiguous:
            click.echo(f"{len(reconciliation.ambiguous)} vanished symbol(s) have ambiguous rename candidates (left unresolved):")
            for old_name, candidates in sorted(reconciliation.ambiguous.items()):
                click.echo(f"  {old_name} -> {candidates}")

    click.echo(f"Repository: {repo_root}")
    click.echo(f"Static symbols:               {len(builder.symbol_table)}")
    click.echo(f"Static edges:                 {builder.graph.number_of_edges()}")
    click.echo(f"Confirmed runtime edges:      {len(state['confirmed_edges'])}")
    click.echo(f"Dynamically discovered edges: {len(state['discovered_edges'])}")
    click.echo(f"Sink-tagged symbols (runtime):{len(state['sink_symbols']):>2}")
    click.echo(f"Unresolved runtime events:    {state['unresolved_event_count']}")
    if state.get("orphan_reasons"):
        for reason, count in sorted(state["orphan_reasons"].items()):
            click.echo(f"  {reason}: {count}")
    click.echo(f"RuntimeTrust (latest run):    {state.get('trust_score', 1.0):.0%}")
    if state.get("unobserved_edges"):
        click.echo(f"Edges flagged unobserved:     {len(state['unobserved_edges'])}")
    if state.get("fuzzy_matched_edges"):
        click.echo(f"Fuzzy-anchor-matched edges:   {len(state['fuzzy_matched_edges'])}")
    click.echo(f"Trace files ingested:         {len(state['trace_files'])}")
    if state["last_updated"]:
        click.echo(f"Last updated:                 {state['last_updated']}")
    else:
        click.echo("No runtime trace has been recorded yet - run `prism trace --repo . -- pytest ...` first.")


@main.command()
@click.argument("question")
@click.option("--repo", "repo_path", default=".", type=click.Path(exists=True, file_okay=False), help="Repository root (default: current directory).")
@click.option("-k", "--top-k", "top_k", default=10, show_default=True, type=click.IntRange(1, 50), help="Hits to return.")
@click.option("--json", "as_json", is_flag=True, help="Print the result payload as JSON.")
@click.option(
    "--deps", is_flag=True,
    help="Summarize installed third-party packages (depth-1 offline summaries) so their I/O counts as capability.",
)
def ask(question: str, repo_path: str, top_k: int, as_json: bool, deps: bool) -> None:
    """Answer a natural-language QUESTION about the code with ranked symbols
    and their upstream entry points (see prism.query.nlq). An exact name in
    the query is pinned first; offline summaries (`prism summarize`) are
    used automatically when they cover >= 95% of the functions."""
    from prism.query.nlq import NLQIndex
    repo_root = os.path.abspath(repo_path)
    dependencies = None
    if deps:
        from prism.deps.index import DependencyIndex
        dependencies = DependencyIndex()
    builder, _tags = build_pipeline(repo_root, dependencies=dependencies)
    result = NLQIndex(builder, repo_root, summaries="auto").search(question, top_k=top_k)
    if as_json:
        click.echo(json.dumps(result, indent=2))
        return
    routing = ("route", "summary_weight")
    intent = {k: v for k, v in result["intent"].items() if k not in ("source",) + routing}
    described = ", ".join(f"{k}={v}" for k, v in intent.items()) or "none (stems only)"
    click.echo(f"Intent: {described}")
    click.echo(f"Route: {result['intent']['route']}, summary weight {result['intent']['summary_weight']}")
    if not result["hits"]:
        click.echo("No matching symbols.")
    for hit in result["hits"]:
        pin = "  [exact name]" if hit["pinned"] else ""
        click.echo(f"{hit['rank']:>3}. {hit['qname']}  ({hit['location']})  score {hit['score']:.2f}{pin}")
        for line in hit["entry_context"]:
            click.echo(f"       {line}")


@main.command()
@click.option("--repo", "repo_path", default=".", type=click.Path(exists=True, file_okay=False), help="Repository root (default: current directory).")
@click.option("--model", default=None, help="Ollama model (default: the locked summarizer). Another model's index is used at weight 0.")
@click.option("--base-urls", default="http://127.0.0.1:11434", show_default=True, help="Comma-separated Ollama servers, used round-robin.")
@click.option("--threads", default=4, show_default=True, type=click.IntRange(1, 64), help="Concurrent requests.")
@click.option("--from-cache", "from_cache", type=click.Path(exists=True, dir_okay=False),
              help="Install summaries from a purpose-search harness cache (summary_cache_<repo>.json); each entry is checked against its card key.")
@click.option("--dry-run", is_flag=True, help="Count what would be summarized; call no model, write nothing.")
@click.option("--checkpoint-every", "checkpoint_every", default=25, show_default=True, type=click.IntRange(1),
              help="Write the index every N batches; an interrupted run resumes from the last checkpoint.")
@click.option("--candidate", default="v2", show_default=True, type=click.Choice(["v2", "v3", "v3-name", "v4", "v5"]),
              help="v2: the locked summarizer. Unvalidated (the index is used at weight 0 until validated; v2 summaries "
                   "are reused): v3 / v3-name - a stricter lint sends name-restating (and, for v3, short) summaries to "
                   "repair; v4 - name-restating summaries are rewritten from the function's source; v5 - v4, also for "
                   "long functions with short summaries, and the rewrite's effects are indexed too.")
@click.option("--only", "only", type=click.Path(exists=True, dir_okay=False),
              help="Summarize only the functions listed in this file (one qualified name per line) - for experiments.")
def summarize(repo_path: str, model: str | None, base_urls: str, threads: int, from_cache: str | None, dry_run: bool,
              checkpoint_every: int, candidate: str, only: str | None) -> None:
    """Build or refresh the offline summary index (.prism/summaries.json)
    that `prism ask` / `prism.ask` use as a second search field.

    The locked pipeline (prism.summaries.pipeline): a context card per
    function, one plain-English sentence from a local Ollama model, a lint
    + repair pass. Incremental and resumable: unchanged functions keep their
    summary, and the index is checkpointed every --checkpoint-every batches,
    so rerunning after a crash or timeout continues where it stopped.
    Serving never calls a model; with >= 95% coverage search applies the
    summaries at weight 0.5, otherwise not at all."""
    from prism.summaries.index import MIN_COVERAGE, SUMMARY_WEIGHT
    from prism.summaries.pipeline import LOCKED_MODEL, build_index
    repo_root = os.path.abspath(repo_path)
    builder, _tags = build_pipeline(repo_root)
    cache = json.loads(open(from_cache, encoding="utf-8").read()) if from_cache else None
    counts = build_index(builder, repo_root, model=model or LOCKED_MODEL,
                         base_urls=[u for u in base_urls.split(",") if u], threads=threads, from_cache=cache,
                         dry_run=dry_run, checkpoint_every=checkpoint_every, candidate=candidate,
                         log=lambda m: click.echo(m, err=True),
                         only={ln.strip() for ln in open(only, encoding="utf-8") if ln.strip()} if only else None)
    if dry_run:
        click.echo(json.dumps(counts, indent=2))
        return
    weight = SUMMARY_WEIGHT if counts["locked_pipeline"] and counts["coverage"] >= MIN_COVERAGE else 0.0
    click.echo(f"Wrote {counts['path']}: coverage {counts['coverage']:.1%} of {counts['functions']} functions "
               f"(summarized {counts['summarized']}, repaired {counts['repaired']}, failed {counts['failed']}, "
               f"kept {counts['kept']}, imported {counts['imported']}, checkpoints {counts['checkpoints']}).")
    click.echo(f"Search summary weight: {weight}" + ("" if counts["locked_pipeline"] else " (not the locked pipeline)"))


@main.command()
@click.argument("symbol")
@click.option("--repo", "repo_path", default=".", type=click.Path(exists=True, file_okay=False), help="Repository root (default: current directory).")
@click.option("--budget", "budget_tokens", default=12000, show_default=True, type=click.IntRange(1000, 200000),
              help="Token budget for the whole package; callers' code fills what is left.")
@click.option("--no-tests", is_flag=True, help="Leave test callers out.")
@click.option("--visible", "visible", multiple=True, metavar="FILE[:FIRST-LAST]",
              help="Code the AI already has open (repeatable): code entirely inside it is sent as a pointer, not again.")
@click.option("--new-code", "new_code_path", type=click.Path(exists=True, dir_okay=False), default=None,
              help="A file with SYMBOL's proposed new code: adds the calls that change breaks, call site by call site.")
@click.option("--json", "as_json", is_flag=True, help="Print the package as JSON.")
def impact(symbol: str, repo_path: str, budget_tokens: int, no_tests: bool, visible: tuple[str, ...],
           new_code_path: str | None, as_json: bool) -> None:
    """Everything to read before changing SYMBOL: the codebase and its group, the full code and digest of
    SYMBOL, how each caller depends on it (result, errors, arguments, await), what it relies on in its
    callees, the conventions and closest sibling code to follow, its callers' code, and its wider impact
    (see prism.impact.context)."""
    from prism.impact.context import ChangeContextBuilder, parse_visible, render
    repo_root = os.path.abspath(repo_path)
    builder, _tags = build_pipeline(repo_root)
    if builder.symbol_table.get(symbol) is None:
        leaf = symbol.rsplit(".", 1)[-1]
        matches = sorted(q for q in builder._def_nodes if q.rsplit(".", 1)[-1] == leaf)[:10]
        raise click.ClickException(f"unknown symbol {symbol!r}" + (f"; did you mean: {', '.join(matches)}" if matches else ""))
    ctx = ChangeContextBuilder(builder, repo_root).build(symbol, budget_tokens=budget_tokens, include_tests=not no_tests,
                                                         visible=parse_visible(visible),
                                                         new_code=open(new_code_path, encoding="utf8").read()
                                                         if new_code_path else None)
    click.echo(json.dumps(ctx.to_dict(), indent=2, default=str) if as_json else render(ctx), nl=False)


@main.command(name="mcp")
@click.option(
    "--transport", type=click.Choice(["stdio", "sse", "streamable-http"]), default="stdio", show_default=True,
    help="MCP transport protocol. 'stdio' is what Claude Desktop/Cursor expect.",
)
@click.option(
    "--repo", "repo_path", type=click.Path(exists=True, file_okay=False), default=None,
    help="Default repository root for a tool call that omits its own repo_path (defaults to this process's cwd).",
)
@click.option(
    "--debug-log", "debug_log", envvar="PRISM_DEBUG_LOG", type=click.Path(file_okay=False), default=None,
    help="Record every tool call (arguments, stage timings, what was retrieved and delivered, tokens, errors) "
    "under this directory, for debugging. Off unless given. See docs/debug_logger.md.",
)
def mcp_command(transport: str, repo_path: str | None, debug_log: str | None) -> None:
    """Run Prism as a Model Context Protocol server (see docs/mcp_setup.md)."""
    try:
        from prism.mcp.server import run_server
    except ImportError as exc:
        # `mcp[cli]` is a core dependency (pyproject.toml) - a normal `pip
        # install prism-context` or `uvx --from ...` already
        # pulls it in. This only fires for an environment deliberately
        # installed without it (e.g. `pip install --no-deps`), so the fix
        # is a plain reinstall, not an extras flag.
        click.echo(
            "error: the 'mcp' package is required for this command but isn't importable - "
            "reinstall with `pip install prism-context` (or `pip install 'mcp[cli]>=2.0,<3.0'` directly)",
            err=True,
        )
        raise SystemExit(1) from exc
    if debug_log:
        from prism.debug.recorder import install

        recorder = install(debug_log, repo=repo_path)
        click.echo(f"prism debug log: {recorder.dir}", err=True)     # stdout is the MCP channel
    run_server(transport=transport, repo_path=repo_path)


@main.group(name="debug")
def debug_group() -> None:
    """Tools for investigating Prism by hand (see docs/debug_logger.md)."""


@debug_group.command(name="find")
@click.option("--repo", "repo_path", required=True, type=click.Path(exists=True, file_okay=False))
@click.argument("words", nargs=-1, required=True)
@click.option("--limit", type=int, default=40, show_default=True)
def debug_find(repo_path: str, words: tuple[str, ...], limit: int) -> None:
    """Exact symbol names containing every one of WORDS (case-insensitive)."""
    builder, _ = build_pipeline(repo_path)
    wanted = [w.lower() for w in words]
    rows = []
    for symbol in builder.symbol_table:
        if symbol.kind not in ("function", "method", "class"):
            continue
        if all(w in symbol.qualified_name.lower() for w in wanted):
            callers = builder.graph.in_degree(symbol.qualified_name) if symbol.qualified_name in builder.graph else 0
            where = f"{os.path.relpath(symbol.file, repo_path)}:{symbol.line_range[0]}"
            rows.append((symbol.qualified_name, symbol.kind, symbol.role.value, where, callers))
    rows.sort()
    for qname, kind, role, where, callers in rows[:limit]:
        click.echo(f"{qname}\n    {kind}, {role}, {where}, {callers} direct caller(s)")
    click.echo(f"{len(rows)} match(es)" + (f", first {limit} shown" if len(rows) > limit else ""))


@debug_group.command(name="timeline")
@click.option("--log-dir", required=True, type=click.Path(exists=True, file_okay=False),
              help="The directory given to `prism mcp --debug-log`.")
@click.option("--copilot", "copilot_path", type=click.Path(exists=True, dir_okay=False), default=None,
              help="A VS Code Copilot chat export (Chat: Export Chat...).")
@click.option("--session", default=None, help="Only this session directory name.")
@click.option("--out", "out_path", type=click.Path(dir_okay=False), default=None, help="Write here instead of stdout.")
@click.option("--json", "as_json", is_flag=True, help="Machine-readable output.")
def debug_timeline(log_dir: str, copilot_path: str | None, session: str | None, out_path: str | None, as_json: bool) -> None:
    """One timeline: each chat question joined with the Prism calls it caused."""
    from prism.debug.copilot import load_copilot_session
    from prism.debug.timeline import join, load_calls, render_markdown

    calls = load_calls(log_dir)
    if session:
        calls = [c for c in calls if c["session"] == session]
    turns = load_copilot_session(copilot_path) if copilot_path else []
    turns, unmatched = join(turns, calls)
    if as_json:
        text = json.dumps({"turns": turns, "unmatched_calls": unmatched}, indent=2, default=str)
    else:
        text = render_markdown(turns, unmatched, log_dir)
    if out_path:
        with open(out_path, "w", encoding="utf-8") as handle:
            handle.write(text)
        click.echo(f"wrote {out_path} ({len(turns)} turns, {len(calls)} Prism calls)")
    else:
        click.echo(text)


if __name__ == "__main__":
    main()
