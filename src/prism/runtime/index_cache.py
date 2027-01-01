"""Item 12 (second post-implementation audit): Incremental File Caching.

`build_pipeline` (`prism.cli`) re-parses and re-links every source file on
every single invocation - real, but bounded, work
(`prism.runtime.contract_cache`'s own docstring already documents this
tradeoff for the separate contract-extraction step: "caching *that*
safely would mean invalidating on a per-file basis with a much larger
blast radius"). This module applies the exact same scope discipline to
the index itself: a **whole-repository content-hash fingerprint**, not
per-file partial invalidation.

Why not partial/incremental linking: Pass 2 (`ConcreteGraphBuilder.
pass2_resolve_calls`) resolves calls across file boundaries (imports,
cross-module instance binding, Go's repo-wide type registries) - a single
changed file can, in the general case, change what an *unrelated* file's
call sites resolve to (a renamed re-export, a newly-ambiguous simple
name). Nothing in this codebase tracks that dependency graph today, so a
cache that tried to re-link only the changed files' own edges would risk
silently stale results elsewhere - a correctness regression this module
refuses to introduce for a speed win. What it *does* give is real and
common: the no-op case (an agent re-running `prism query` repeatedly
against a snapshot nothing has touched since the last `prism index`/
`prism query` call) skips the two-pass linker and tag inference entirely -
the parts that actually scale with cross-file reference resolution.

One thing a cache hit still redoes: re-parsing every file with
tree-sitter into a `ParsedFile` (source bytes + CST). A tree-sitter
`Tree`/`Node` is a native, non-picklable, non-JSON-serializable object -
there is no sane way to persist it across processes - and `prism.slicer`
needs the *real* parsed source (`ConcreteGraphBuilder.parsed_file`) to
render L0-L3 context, not just the graph/symbol-table shape this module
does cache. Re-parsing alone is real but comparatively small work next to
what a cache hit skips (no query traversal, no cross-file symbol/type
resolution, no tag inference passes) - and it reuses the very same file
bytes this module already read to compute the content hash, rather than
reading each file from disk twice.

Storage: SQLite at `.prism/cache/index.db` (not `.prism/*.json` like
`contract_cache.py`/`reconciler.py` - Item 12 asks for SQLite specifically,
and a real per-file table is a more natural fit for "list every file and
its hash" than one big JSON blob), keyed by **content hash** (SHA-256),
not `(mtime, size)` the way `contract_cache.py` fingerprints - a checkout,
a touched-but-unchanged file, or a build tool that rewrites timestamps
must not cost a full re-index, and a hash catches a content change a
`(mtime, size)` pair could in principle miss (same size, coincidentally
close mtime).
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

from prism.graph.concrete_builder import ConcreteGraphBuilder, outer_definition_node
from prism.graph.js_test_blocks import find_test_blocks
from prism.graph.symbol_table import GlobalSymbolTable, SymbolInfo, SymbolRole
from prism.parser.lang_config import find_all
from prism.parser.queries import run_query
from prism.parser.tree_sitter_loader import LanguageID, ParsedFile, parse_source
from prism.traversal._cache_keys import engine_and_grammar_version

try:
    import networkx as nx
except ImportError:  # pragma: no cover - networkx is a hard dependency elsewhere
    nx = None  # type: ignore[assignment]

#: Bumped whenever the serialized snapshot's shape changes - an old cache
#: written by a prior schema version is just another cache miss (rebuild
#: and overwrite), never a crash trying to deserialize a shape this
#: version doesn't expect. Bumped to 2 for Phase I (Issue #115): the
#: `snapshot` table gained the `engine_version` column below - this
#: module's cache key previously covered only the *target* repo's own
#: file content hashes, never this engine's own source. A real,
#: confirmed consequence: fixing a call-resolution bug in `concrete_
#: builder.py` (an uncommitted local edit, not a change to any file
#: under `repo_root`) left every already-indexed repo silently serving
#: its *old*, pre-fix graph from this cache indefinitely, across
#: process restarts, until something touched one of the target repo's
#: own files - the exact "cross-test/cross-run state leakage" failure
#: mode Issue #115 names. `engine_and_grammar_version` (`prism.
#: traversal._cache_keys`) already exists and solves exactly this for
#: the traversal-layer caches - reused here rather than reimplemented.
#:
#: Bumped 2 -> 3 for `SymbolRole` (Phase B Step 1): the `symbols_json`
#: serializer/deserializer below hand-lists `SymbolInfo`'s own fields
#: rather than round-tripping the dataclass generically, so adding
#: `SymbolInfo.role` did *not* automatically flow through this cache -
#: confirmed directly, a `use_cache=True` build served
#: `SymbolRole.IMPLEMENTATION` (the dataclass default) for a real
#: VERIFICATION-role symbol even on a brand-new, just-written cache
#: entry, at the same commit whose own `engine_and_grammar_version()`
#: check should have invalidated any *older* entry - this is a
#: field-level serialization gap, not a version-key gap, and only a
#: schema bump (forcing every existing on-disk cache to rebuild through
#: the now-fixed serializer) closes it; a defensive `entry.get("role",
#: ...)` fallback on the read side alone would have silently kept
#: masking the same bug for any repo whose cache was written before
#: this fix landed.
#: Bumped 4 -> 5 for `SymbolInfo.nested_in_function`, for the same
#: hand-listed-fields reason: it decides whether a symbol enters Rule D's
#: bare-name index, so a cached build must restore it exactly.
_SCHEMA_VERSION = 13  # 13: R7, Python nested classes are classes named by their full class path (`mod.Outer.Inner`), unresolved bases on class nodes (`unresolved_bases`), unresolved `self.m()` as possible edges with a `reason`; 12: an import or `__all__` reference keeps the name's own line; 11: reference edges keep up to 64 lines; 10: call edges keep their call sites (`sites`, Phase 3 prism_find_references); 9: test-file rule (spec/ JS/TS/Ruby only; test.py by content); 8: reference edges keep their lines, module nodes their file; 7: the reference graph and its aliases (Phase B sub-pass 2d); 6: SymbolInfo.aliases


def index_cache_path(repo_root: str) -> Path:
    return Path(repo_root) / ".prism" / "cache" / "index.db"


def _read_and_hash(path: str) -> tuple[str, bytes] | None:
    """The file's raw bytes plus their SHA-256 hex digest in one read, or
    `None` if it can't be read right now (removed mid-scan, a permissions
    error) - treated as "definitely not a cache hit" by the caller, never
    as a crash."""
    try:
        with open(path, "rb") as f:
            data = f.read()
        return hashlib.sha256(data).hexdigest(), data
    except OSError:
        return None


def compute_file_hashes(files: list[str]) -> dict[str, str]:
    """`{path: sha256_hex}` for every file in `files` that could be read -
    a file that failed to hash is simply omitted, which makes it differ
    from any previously-cached entry for that same path (the cache lookup
    below requires an *exact* key set match), correctly forcing a cache
    miss rather than matching on a partial/guessed hash.

    Keyed by `path` exactly as given (never re-normalized through
    `os.path.abspath`) - `files` already comes from `discover_files`
    joined onto an already-absolute `repo_root`, and this exact string is
    also what ends up as `SymbolInfo.file`/`ParsedFile.path` throughout
    the rest of the pipeline (`ConcreteGraphBuilder.parsed_file` looks
    files up by that same string) - introducing a second, independently
    "normalized" path form here would risk a silent key mismatch between
    a cache-hydrated builder and a freshly-built one.
    """
    hashes: dict[str, str] = {}
    for path in files:
        result = _read_and_hash(path)
        if result is not None:
            hashes[path] = result[0]
    return hashes


def _compute_file_hashes_and_bytes(files: list[str]) -> dict[str, tuple[str, bytes]]:
    """Like `compute_file_hashes`, but also keeps each file's bytes around
    - used only on the cache-hit path, where those same bytes get reused
    to re-parse the file (see this module's own docstring) instead of
    reading it from disk a second time.
    """
    out: dict[str, tuple[str, bytes]] = {}
    for path in files:
        result = _read_and_hash(path)
        if result is not None:
            out[path] = result
    return out


def _connect(repo_root: str) -> sqlite3.Connection:
    path = index_cache_path(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.execute(
        "CREATE TABLE IF NOT EXISTS files (path TEXT PRIMARY KEY, content_hash TEXT NOT NULL)"
    )
    # A `snapshot` table left over from before the Phase I `engine_
    # version` column existed has the wrong shape - `CREATE TABLE IF
    # NOT EXISTS` below is a no-op against it (the table already
    # "exists"), which would otherwise leave every subsequent INSERT/
    # SELECT referencing `engine_version` failing against columns that
    # were never added. Detected directly via `PRAGMA table_info`
    # rather than inferred from `_SCHEMA_VERSION` alone, so this self-
    # heals even if a build somehow skipped a version bump.
    existing_columns = {row[1] for row in conn.execute("PRAGMA table_info(snapshot)").fetchall()}
    if existing_columns and "engine_version" not in existing_columns:
        conn.execute("DROP TABLE snapshot")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS snapshot ("
        "id INTEGER PRIMARY KEY CHECK (id = 1), "
        "schema_version INTEGER NOT NULL, "
        "language_tier TEXT NOT NULL, "
        "engine_version TEXT NOT NULL, "
        "graph_json TEXT NOT NULL, "
        "symbols_json TEXT NOT NULL, "
        "tag_matrix_json TEXT NOT NULL, "
        "index_errors_json TEXT NOT NULL, "
        "go_receiver_total INTEGER NOT NULL, "
        "go_receiver_resolved INTEGER NOT NULL"
        ")"
    )
    return conn


def _node_link_data_compat(graph: "nx.DiGraph") -> dict:
    try:
        return nx.node_link_data(graph, edges="edges")
    except TypeError:
        # Older networkx (< 3.4) doesn't accept `edges=`; its default
        # ("links") is a fine, equally round-trippable key name - the
        # loader side below reads whichever key `node_link_graph` itself
        # expects for the installed version, so this stays symmetric.
        return nx.node_link_data(graph)


def _node_link_graph_compat(data: dict) -> "nx.DiGraph":
    try:
        return nx.node_link_graph(data, directed=True, multigraph=False, edges="edges")
    except TypeError:
        return nx.node_link_graph(data, directed=True, multigraph=False)


def _jsonable_attrs(attrs: dict) -> dict:
    """`tags` (a `set[str]`) is the one node-attribute value this
    codebase's build_pipeline stages ever put on a node that isn't
    already a JSON-native type - see this module's own docstring survey.
    Converted to a sorted list for a deterministic, diffable cache file;
    restored to a `set` by `_restore_attrs` on load.
    """
    out = dict(attrs)
    if isinstance(out.get("tags"), set):
        out["tags"] = sorted(out["tags"])
    return out


def _restore_attrs(attrs: dict) -> dict:
    out = dict(attrs)
    if "tags" in out and isinstance(out["tags"], list):
        out["tags"] = set(out["tags"])
    if "line_range" in out and isinstance(out["line_range"], list):
        out["line_range"] = tuple(out["line_range"])
    return out


def save_pipeline_to_cache(
    repo_root: str,
    files: list[str],
    language_tier: str,
    builder: ConcreteGraphBuilder,
    tag_matrix: dict[str, set[str]],
) -> None:
    """Persists the just-built `(builder, tag_matrix)` plus the exact set
    of `(file, content_hash)` pairs it was built from. Never raises on a
    write failure (a read-only filesystem, a full disk) - caching is an
    optimization, never a correctness dependency, so a failed save just
    means the next invocation pays full indexing cost again, exactly like
    today without this module at all.
    """
    if nx is None:
        return
    try:
        hashes = compute_file_hashes(files)

        graph_data = _node_link_data_compat(builder.graph)
        graph_data["nodes"] = [_jsonable_attrs(n) for n in graph_data["nodes"]]
        edge_key = "edges" if "edges" in graph_data else "links"
        graph_data[edge_key] = [_jsonable_attrs(e) for e in graph_data[edge_key]]
        # Phase B: the reference graph and the module-level aliases ride in the same JSON (no column change)
        ref = getattr(builder, "reference_graph", None)
        if ref is not None:
            ref_data = _node_link_data_compat(ref)
            ref_key = "edges" if "edges" in ref_data else "links"
            graph_data["prism_reference_graph"] = {
                "nodes": [_jsonable_attrs(n) for n in ref_data["nodes"]],
                "edges": [_jsonable_attrs(e) for e in ref_data[ref_key]]}
        graph_data["prism_reference_aliases"] = dict(getattr(builder, "reference_aliases", {}) or {})

        symbols = [
            {
                "qualified_name": s.qualified_name,
                "kind": s.kind,
                "file": s.file,
                "line_range": list(s.line_range),
                "language_id": s.language_id,
                "module": s.module,
                "enclosing_class": s.enclosing_class,
                "role": s.role.value,
                "nested_in_function": s.nested_in_function,
                "aliases": list(s.aliases),
            }
            for s in builder.symbol_table
        ]

        conn = _connect(repo_root)
        try:
            with conn:
                conn.execute("DELETE FROM files")
                conn.executemany(
                    "INSERT INTO files (path, content_hash) VALUES (?, ?)",
                    list(hashes.items()),
                )
                conn.execute("DELETE FROM snapshot")
                conn.execute(
                    "INSERT INTO snapshot (id, schema_version, language_tier, engine_version, graph_json, "
                    "symbols_json, tag_matrix_json, index_errors_json, go_receiver_total, go_receiver_resolved) "
                    "VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        _SCHEMA_VERSION,
                        language_tier,
                        engine_and_grammar_version(),
                        json.dumps(graph_data),
                        json.dumps(symbols),
                        json.dumps({k: sorted(v) for k, v in tag_matrix.items()}),
                        json.dumps(builder.index_errors),
                        builder._go_receiver_call_sites_total,
                        builder._go_receiver_call_sites_resolved,
                    ),
                )
        finally:
            conn.close()
    except (OSError, sqlite3.Error):
        return


def _rehydrate_import_maps(builder: ConcreteGraphBuilder, parsed: ParsedFile) -> None:
    """Repopulates `builder._import_maps[parsed.path]` (`ConcreteGraphBuilder.
    import_map`, Import-Alias Resolution's own per-file cache - `docs/
    roadmap_public_release.md` Section 4) on a cache hit.

    Real bug, found and fixed the same way `_rehydrate_def_nodes`'s own
    docstring already documents `_def_nodes` was found and fixed: `.prism/
    cache/index.db`'s cached snapshot (`graph_json`/`symbols_json`) has no
    field for `_import_maps` at all - it was never part of what this
    module persists, since `LocalImportMap` is itself trivially
    JSON-serializable but was simply never added here when Import-Alias
    Resolution landed. A cache-hit rebuild would otherwise silently leave
    every file's `import_map()` at `None` - not an error, just an
    unpopulated dict entry - making `prism.engine.PrismEngine.build_
    external_candidate_manifest`'s import-alias resolution paths quietly
    stop working on the second and every later `prism index`/`prism
    query` invocation against an unchanged repo, the exact same "invisible
    until a fixture repo is indexed twice in one process" failure mode
    `_rehydrate_def_nodes`'s own docstring names for `_def_nodes`.

    No new cache schema field needed, unlike that fix - `_build_import_map`
    is a cheap, pure function of `(parsed, module)` alone (no cross-file
    graph dependency), and `parsed` is already being freshly re-parsed
    here regardless (tree-sitter `Tree`/`Node` objects can't be cached at
    all - this module's own docstring), so this is a second, independent
    re-derivation step from data already in hand, not a new field to read
    from an old cache entry that never wrote it.
    """
    module = builder._module_for_file(parsed)
    builder._import_maps[parsed.path] = builder._build_import_map(parsed, module)


def _rehydrate_def_nodes(builder: ConcreteGraphBuilder, parsed: ParsedFile, symbols: list) -> None:
    """Repopulates `builder._def_nodes` for one freshly-re-parsed file's
    own symbols on a cache hit.

    `_def_nodes` (`ConcreteGraphBuilder.def_node`, a *public* accessor
    `prism.graph.contracts`/`prism.graph.blueprint`/`prism.semantics`'s
    four-axis extractors all call on every symbol) is Pass 1's own
    bookkeeping dict, entirely separate from the cached graph/symbol-table
    snapshot this module persists - a real gap caught only once
    `prism.semantics` started exercising `def_node()` against a
    cache-hit builder for the *second* time a fixture repo was indexed in
    one process (the first index is always a cold miss, so this was
    invisible to every test that only builds a repo once).

    Rather than re-deriving each symbol's qualified name from scratch
    (duplicating `ConcreteGraphBuilder._register_definition`'s own
    enclosing-class/module logic a second, driftable way), this reuses
    the *cached* `SymbolInfo.line_range` as the join key: the same
    `definitions` tree-sitter query Pass 1 itself runs is run again here
    against the fresh parse tree, and each candidate node is matched back
    to its cached `SymbolInfo` purely by 1-indexed start line - a symbol
    whose line moved (the file changed) is definitionally a cache miss
    already handled upstream, so an exact line match is always available
    for anything that reaches this function.

    G38: `SymbolInfo.line_range[0]` is *not* always the captured node's
    own `start_point` - `ConcreteGraphBuilder._register_definition` calls
    the shared `outer_definition_node(node, lang)` (also used here) to
    unwrap to a parent node before computing `line_range`, for two
    distinct cases: Python's `decorated_definition` wrapper (a decorated
    symbol's stored start line is its decorator's line, not its `def`/
    `class` keyword's line), and a property-assigned JS/TS function/arrow
    (`app.handle = function handle() {}` reports starting at the
    assignment, not the bare `function` keyword). The same unwrap has to
    happen on this side of the join too, or every such symbol's start
    line silently fails to match anything in `by_start_line` and its
    `_def_nodes` entry is never populated - confirmed both ways directly
    (a decorated Python symbol originally, then again for property-
    assigned JS functions against django's vendored `select2.full.js`
    once that capture shape was added). Only the *lookup key* is
    unwrapped; the node actually stored is still the plain captured node,
    exactly matching what a cold build stores
    (`self._def_nodes[qualified_name] = node`, never `outer`).

    G-cache-1: a bare `{start_line: symbol}` dict (the join key this
    docstring describes above) silently drops every symbol past the
    first whenever two or more symbols in the same file share a start
    line - not a hypothetical: a minified/bundled source (e.g. a vendored
    jQuery build) routinely has dozens of one-liner function definitions
    packed onto a single physical line, and only the last one registered
    would ever survive the dict overwrite, leaving every other same-line
    symbol's `_def_nodes` entry permanently unpopulated on a cache hit
    (silently - `def_node()` just returns `None` for it downstream, no
    error, no log line). Fixed by keeping a *list* of same-line
    candidates and consuming it in the same left-to-right document order
    `_collect_definitions_in_file` itself registers symbols in (it merges
    all three capture groups and sorts by `start_byte` before
    registering) - reproducing that same merge+sort here keeps the
    capture/symbol pairing correct even when several symbols collide on
    one line, since the Nth capture on a given line is always matched to
    the Nth symbol registered on that line.
    """
    # Attributes never come from the definitions query (their own pass,
    # `_rehydrate_attribute_def_nodes`, restores them); left in, one sharing a
    # start line with a function (`const a = 1, f = () => {}`) could take the
    # function's node.
    symbols = [s for s in symbols if s.kind != "attribute"]
    if not symbols:
        return
    lang = parsed.language_id
    by_start_line: dict[int, list] = {}
    for s in symbols:
        by_start_line.setdefault(s.line_range[0], []).append(s)
    captures = run_query(lang, "definitions", parsed.root_node)
    outer_nodes = []
    for key in ("def.class", "def.interface", "def.function"):
        for node in captures.get(key, []):
            outer_nodes.append((node, outer_definition_node(node, lang)))
    outer_nodes.sort(key=lambda pair: pair[1].start_byte)
    for node, outer in outer_nodes:
        start_line = outer.start_point[0] + 1
        candidates = by_start_line.get(start_line)
        if not candidates:
            continue
        symbol = candidates.pop(0)
        if not candidates:
            del by_start_line[start_line]
        builder._def_nodes[symbol.qualified_name] = node


#: Which real AST node type each language's own `kind="attribute"`
#: registration (`ConcreteGraphBuilder._register_attribute`'s callers)
#: actually stores - a small, private table matching those real
#: registration shapes, not `ASSIGNMENT_NODE_TYPE` (whose JS/TS entry is
#: a plain reassignment expression, the wrong node type for a `const`/
#: `let`/`var` declaration).
_ATTRIBUTE_DEF_NODE_TYPES = {
    LanguageID.PYTHON: {"assignment"},
    LanguageID.JAVASCRIPT: {"variable_declarator"},
    LanguageID.TYPESCRIPT: {"variable_declarator"},
    LanguageID.TSX: {"variable_declarator"},
}


def _rehydrate_js_test_block_def_nodes(builder: ConcreteGraphBuilder, parsed: ParsedFile, symbols: list) -> None:
    """`_def_nodes` for JS/TS test/hook/fixture callbacks
    (`prism.graph.js_test_blocks`), which the `definitions` query that
    `_rehydrate_def_nodes` replays never captures. Same join as there: the
    cached symbol's line range against a fresh `find_test_blocks` run."""
    if parsed.language_id not in (LanguageID.JAVASCRIPT, LanguageID.TYPESCRIPT, LanguageID.TSX):
        return
    pending = {
        tuple(s.line_range): s.qualified_name
        for s in symbols
        if s.kind == "function" and s.qualified_name not in builder._def_nodes
    }
    if not pending:
        return
    module = builder._module_for_file(parsed)
    for block in find_test_blocks(parsed.root_node, parsed.source, module):
        key = pending.get((block.outer.start_point[0] + 1, block.outer.end_point[0] + 1))
        if key is not None:
            builder._def_nodes[key] = block.callback


def _rehydrate_attribute_def_nodes(builder: ConcreteGraphBuilder, parsed: ParsedFile, symbols: list) -> None:
    """The same real gap `_rehydrate_def_nodes`'s own docstring documents
    for function/class/method symbols, found again while wiring the
    Two-Tier Visibility Pipeline's lexical constant bundling: `_register_
    attribute` (`ConcreteGraphBuilder`) now populates `_def_nodes` for a
    module/class/instance attribute on a *cold* build, but this cache-hit
    path re-derives `builder._def_nodes` from scratch and never covered
    attribute symbols at all - `def_node()` would silently go back to
    returning `None` for every constant on the second and every later
    `prism index`/`prism query` invocation against an unchanged repo,
    invisible to any test that only builds a repo once (the same failure
    shape this module's docstrings already call out for `_def_nodes`/
    `_import_maps`).

    Reproducing `_collect_attribute_definitions`'s own module/class-body/
    self-attribute scoping distinctions here would just be a second,
    driftable copy of that logic - unnecessary, since (unlike function/
    class discovery, which needs the real tree-sitter `"definitions"`
    query to find candidate nodes at all) an attribute's own real node is
    already fully identified by its cached `SymbolInfo.line_range` alone.
    A plain, unscoped `find_all(root, node_types)` over the whole file
    finds every real assignment-shaped node regardless of which scope
    registered it, and the same "list of same-line candidates, consumed
    in document order" collision handling `_rehydrate_def_nodes` already
    uses covers the (vanishingly rare, same accepted tradeoff) case of
    two unrelated assignments landing on one physical line.

    `node_types` is deliberately its own small, private table here, not
    `ASSIGNMENT_NODE_TYPE` reused directly: that table's own JS/TS entry
    (`"assignment_expression"`, a plain `x = 1` *reassignment*) is the
    wrong node type for `_collect_js_module_constants`'s real
    registration shape (`variable_declarator`, `const`/`let`/`var`'s own
    *declaration* node) - confirmed live while building this feature.
    Python's own entry matches `ASSIGNMENT_NODE_TYPE[PYTHON]` exactly.
    """
    attribute_symbols = [s for s in symbols if s.kind == "attribute"]
    if not attribute_symbols:
        return
    node_types = _ATTRIBUTE_DEF_NODE_TYPES.get(parsed.language_id)
    if not node_types:
        return
    by_start_line: dict[int, list] = {}
    for s in attribute_symbols:
        by_start_line.setdefault(s.line_range[0], []).append(s)
    assign_nodes = sorted(find_all(parsed.root_node, node_types), key=lambda n: n.start_byte)
    for node in assign_nodes:
        start_line = node.start_point[0] + 1
        candidates = by_start_line.get(start_line)
        if not candidates:
            continue
        symbol = candidates.pop(0)
        if not candidates:
            del by_start_line[start_line]
        builder._def_nodes[symbol.qualified_name] = node


def load_pipeline_from_cache(
    repo_root: str, files: list[str], language_tier: str
) -> tuple[ConcreteGraphBuilder, dict[str, set[str]]] | None:
    """Returns a rehydrated `(builder, tag_matrix)` iff every file in
    `files` is present in the cache with a matching content hash, no
    *extra* cached file is left over (a deletion also invalidates), and
    the cached snapshot was built under the same `language_tier` -
    `None` on any miss, corrupt cache, or read failure, never raises (same
    "cache is an optimization" contract as `save_pipeline_to_cache`).
    """
    if nx is None:
        return None
    path = index_cache_path(repo_root)
    if not path.exists():
        return None
    try:
        current_with_bytes = _compute_file_hashes_and_bytes(files)
        current = {path: h for path, (h, _data) in current_with_bytes.items()}
        conn = _connect(repo_root)
        try:
            cached = dict(conn.execute("SELECT path, content_hash FROM files").fetchall())
            if cached != current:
                return None
            row = conn.execute(
                "SELECT schema_version, language_tier, engine_version, graph_json, symbols_json, tag_matrix_json, "
                "index_errors_json, go_receiver_total, go_receiver_resolved FROM snapshot WHERE id = 1"
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            return None
        (
            schema_version, cached_tier, cached_engine_version, graph_json, symbols_json,
            tag_matrix_json, index_errors_json, go_total, go_resolved,
        ) = row
        if schema_version != _SCHEMA_VERSION or cached_tier != language_tier or cached_engine_version != engine_and_grammar_version():
            return None

        graph_data = json.loads(graph_json)
        ref_data = graph_data.pop("prism_reference_graph", None)
        ref_aliases = graph_data.pop("prism_reference_aliases", {})
        graph_data["nodes"] = [_restore_attrs(n) for n in graph_data["nodes"]]
        edge_key = "edges" if "edges" in graph_data else "links"
        graph_data[edge_key] = [_restore_attrs(e) for e in graph_data[edge_key]]
        graph = _node_link_graph_compat(graph_data)

        symbol_table = GlobalSymbolTable()
        for entry in json.loads(symbols_json):
            # JS/TS test callbacks are registered without name indexing,
            # as Pass 1 does (`ConcreteGraphBuilder._collect_js_test_blocks`).
            node_attrs = graph.nodes[entry["qualified_name"]] if entry["qualified_name"] in graph else {}
            js_test_block = node_attrs.get("test_block") in ("test", "hook", "fixture")
            symbol_table.add(
                SymbolInfo(
                    qualified_name=entry["qualified_name"],
                    kind=entry["kind"],
                    file=entry["file"],
                    line_range=tuple(entry["line_range"]),
                    language_id=entry["language_id"],
                    module=entry["module"],
                    enclosing_class=entry["enclosing_class"],
                    role=SymbolRole(entry["role"]),
                    nested_in_function=entry["nested_in_function"],
                    aliases=tuple(entry.get("aliases", ())),
                ),
                index_by_name=not js_test_block,
            )

        builder = ConcreteGraphBuilder(repo_root, symbol_table)
        builder.graph = graph
        if ref_data is not None:
            import networkx as _nx_ref
            ref = _nx_ref.DiGraph()
            for n in ref_data["nodes"]:
                n = _restore_attrs(n)
                ref.add_node(n.pop("id"), **n)
            for e in ref_data["edges"]:
                e = _restore_attrs(e)
                ref.add_edge(e.pop("source"), e.pop("target"), **e)
            builder.reference_graph = ref
        builder.reference_aliases = ref_aliases
        builder.index_errors = json.loads(index_errors_json)
        builder._go_receiver_call_sites_total = go_total
        builder._go_receiver_call_sites_resolved = go_resolved

        # `ParsedFile` (tree-sitter CST + source bytes) can't be cached -
        # see this module's own docstring - so it's rebuilt here from the
        # exact bytes this function already read to confirm the cache hit,
        # not read from disk a second time. A file the *cached snapshot*
        # never indexed in the first place (skipped by `parse_file`
        # itself - an unsupported extension slipping through
        # `discover_files`, vanishingly rare) or one Item 4's own error
        # boundary skipped that run is simply left absent here too,
        # exactly matching what a full rebuild would have left in
        # `_parsed_files`.
        error_files = {e["file"] for e in builder.index_errors}
        symbols_by_file: dict[str, list] = {}
        for symbol in symbol_table:
            symbols_by_file.setdefault(symbol.file, []).append(symbol)

        # Lean trees (`prism.parser.lean`): the same lazily re-parsable files and span-held definition nodes as a
        # fresh build, so a cache hit does not hold every tree either.
        from prism.parser.lean import TREES, parse_lazy
        lean = getattr(builder, "_lean", False)
        for file_path, (_hash, data) in current_with_bytes.items():
            if file_path in error_files:
                continue
            parsed = (parse_lazy if lean else parse_source)(file_path, data)
            if parsed is not None:
                builder._parsed_files[file_path] = parsed
                with TREES.pinned(parsed):
                    _rehydrate_def_nodes(builder, parsed, symbols_by_file.get(file_path, []))
                    _rehydrate_js_test_block_def_nodes(builder, parsed, symbols_by_file.get(file_path, []))
                    _rehydrate_attribute_def_nodes(builder, parsed, symbols_by_file.get(file_path, []))
                    _rehydrate_import_maps(builder, parsed)
                    if lean:
                        builder._def_nodes.seal(parsed)

        tag_matrix = {k: set(v) for k, v in json.loads(tag_matrix_json).items()}
        return builder, tag_matrix
    except (OSError, sqlite3.Error, json.JSONDecodeError, KeyError, TypeError):
        return None
