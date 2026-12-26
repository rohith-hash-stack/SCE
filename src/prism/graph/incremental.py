"""Incremental re-index after file edits (the PRISM_GW_R arm's working index, `WorkingIndex(incremental=True)`).

A full build is Pass 1 (definitions; parses come from `prism.parser.cache`'s content-hash cache, so only edited files
are parsed again) and Pass 2: import maps and exports (2a), class relations (2a-bis), overrides (2a-ter), call
resolution per file (2b), virtual dispatch (2c) and references (2d). 2b and 2d are most of the time (werkzeug: about
6 of 9.5 s). This module runs Pass 1 and the global sub-passes in full, and runs 2b/2d again only for the **dirty
files**; every other file's resolved edges, the nodes they point to and its dispatch sites are copied from the previous
index.

**Dirty files** (`dirty_files`): the edited files; every file with a call, instantiation, state-read or reference edge
into a definition of an edited file (its resolution may read that definition's return type, attributes or
signature); every file whose import map names an edited file's module; and, with `hops=2`, the same again around
those. A file is resolved in the context of the whole new Pass 1 / 2a state either way, so a dirty file's result is a
full build's result.

Parity with a full build is checked by `diff_indexes` (symbols, graph nodes and edges with their attributes,
reference edges), in the tests and over the replayed R4 trajectories (`docs/r4/phase1/PHASE1_VERIFY.md`).
"""
from __future__ import annotations

import re

import os

#: relations sub-pass 2b creates (2a-bis creates EXTENDS/IMPLEMENTS/EMBEDS; Pass 1 ENCLOSES; 2a-ter OVERRIDES)
RESOLVED = ("CALLS", "INSTANTIATES", "READS_STATE")


def _file_of(builder, qname: str) -> str | None:
    s = builder.symbol_table.get(qname)
    if s is not None:
        return s.file
    rg = getattr(builder, "reference_graph", None)
    if rg is not None and qname in rg:
        return rg.nodes[qname].get("file")
    return None


def _modules_of(builder, path: str) -> set[str]:
    parsed = builder.parsed_file(path)
    if parsed is None:
        return set()
    try:
        m = builder._module_for_file(parsed)
    except Exception:  # noqa: BLE001 - an unreadable file: no module
        return set()
    return {m}


def _shared_owners(builder, files) -> list[tuple[str, str]]:
    """Pairs of files whose names meet in one graph node: a module (`pkg/datetime.py`, node `pkg.datetime`) and a
    symbol of that name defined in another file (`def datetime` in `pkg/__init__.py`). Sub-pass 2d merges both
    files' references into that node's edges, so neither file's edges can be reused while the other is re-resolved."""
    out = []
    for p in files:
        for m in _modules_of(builder, p):
            m = m[:-9] if m.endswith(".__init__") else m
            s = builder.symbol_table.get(m)
            if s is not None and s.file and s.file != p:
                out.append((p, s.file))
    return out


def _close_shared(dirty: set[str], pairs) -> set[str]:
    dirty = set(dirty)
    grew = True
    while grew:
        grew = False
        for a, b in pairs:
            if (a in dirty) != (b in dirty):
                dirty |= {a, b}
                grew = True
    return dirty


_TOKEN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_TOKENS_CACHE: dict[tuple[str, int], frozenset[str]] = {}


def _norm(name: str) -> str:
    return name.replace("_", "").lower()


def _file_tokens(builder, path: str) -> frozenset[str]:
    """The identifiers a file mentions, normalised (`_norm`), cached by content."""
    parsed = builder.parsed_file(path)
    src = getattr(parsed, "source", None) if parsed is not None else None
    if src is None:
        return frozenset()
    if isinstance(src, (bytes, bytearray)):
        src = src.decode("utf8", "replace")
    key = (path, hash(src))
    out = _TOKENS_CACHE.get(key)
    if out is None:
        out = frozenset(_norm(t) for t in _TOKEN.findall(src))
        if len(_TOKENS_CACHE) > 20000:
            _TOKENS_CACHE.clear()
        _TOKENS_CACHE[key] = out
    return out


def changed_names(prev, builder, changed: set[str]) -> set[str]:
    """The simple names (normalised) of the definitions the edit added, removed or altered in `changed` (positions
    ignored). Sub-pass 2b also resolves calls by name across the repository (bare-name, unique-name, polysemy and
    class-name fallbacks, `<ambiguous:...>` candidate lists): a file mentioning such a name may resolve differently."""
    def records(st):
        out = {}
        for q in st.all_qualified_names():
            s = st.get(q)
            if s is not None and s.file in changed:
                out[q] = (s.kind, s.file, s.enclosing_class, str(s.role), s.nested_in_function, tuple(s.aliases))
        return out
    a, b = records(prev.symbol_table), records(builder.symbol_table)
    names = set()
    for q in a.keys() | b.keys():
        if a.get(q) != b.get(q):
            names.add(q.rsplit(".", 1)[-1].split("#", 1)[0])
            names.update((a.get(q) or b.get(q))[5])
    return {_norm(n) for n in names if n}


def name_dependents(builder, files, names: set[str]) -> set[str]:
    """The files that mention one of `names` (normalised identifiers; `app_config` meets `AppConfig`)."""
    if not names:
        return set()
    return {p for p in files if not names.isdisjoint(_file_tokens(builder, p))}


def dirty_files(prev, changed: set[str], hops: int = 1) -> set[str]:
    """The files whose 2b/2d resolution is run again (absolute paths, as the builder keeps them)."""
    dirty = set(changed)
    frontier = set(changed)
    for _ in range(max(1, hops)):
        defs = {q for q in prev.symbol_table.all_qualified_names()
                if (s := prev.symbol_table.get(q)) is not None and s.file in frontier}
        mods = set().union(*(_modules_of(prev, p) for p in frontier)) if frontier else set()
        new = set()
        for u, v, d in prev.graph.edges(data=True):
            if v in defs and d.get("relation") in RESOLVED + ("EXTENDS", "IMPLEMENTS", "OVERRIDES"):
                f = _file_of(prev, u)
                if f:
                    new.add(f)
        rg = getattr(prev, "reference_graph", None)
        if rg is not None:
            for u, v in rg.edges():
                if v in defs:
                    f = _file_of(prev, u)
                    if f:
                        new.add(f)
        for path, imap in getattr(prev, "_import_maps", {}).items():
            targets = list(imap.aliases.values()) + list(getattr(imap, "wildcard_targets", []))
            if any(t == m or t.startswith(m + ".") for t in targets for m in mods):
                new.add(path)
        frontier = new - dirty
        dirty |= new
        if not frontier:
            break
    return dirty


def copy_resolution(builder, prev, clean: set[str]) -> None:
    """Sub-pass 2b's products of the clean files, from `prev`: their definitions' resolved out-edges (2c's dispatch
    edges excepted: 2c runs again), the nodes those edges point to, and their dispatch sites."""
    g, pg = builder.graph, prev.graph
    sub2c = getattr(prev, "dispatch_edges", set())          # 2c's own edges: 2c runs again
    for u in list(pg.nodes):
        f = _file_of(prev, u)
        if f not in clean or prev.symbol_table.get(u) is None:
            continue
        for _u, v, d in pg.out_edges(u, data=True):
            if d.get("relation") not in RESOLVED or (u, v) in sub2c:
                continue
            if v not in g:
                g.add_node(v, **pg.nodes[v])
            else:
                for k, val in pg.nodes[v].items():
                    g.nodes[v].setdefault(k, val)
            if u not in g:
                g.add_node(u, **pg.nodes[u])
            g.add_edge(u, v, **d)
    for caller, target in getattr(prev, "all_dispatch_sites", ()):
        if _file_of(prev, caller) in clean:
            builder._dispatch_sites.append((caller, target))


def copy_references(builder, prev, clean: set[str]) -> None:
    """Sub-pass 2d's products of the clean files: their reference edges (and module nodes), from `prev`."""
    rg, prg = builder.reference_graph, getattr(prev, "reference_graph", None)
    if prg is None:
        return
    for u, v, d in prg.edges(data=True):
        if _file_of(prev, u) not in clean:
            continue
        for n in (u, v):
            if n not in rg:
                rg.add_node(n, **prg.nodes[n])
        rg.add_edge(u, v, **d)


def build_incremental(prev, repo_root: str, files: list[str], changed: set[str], hops: int = 1,
                      robot_files: list[str] | None = None):
    """A new index for `files` after `changed` (absolute paths) were edited, added or removed, reusing `prev`."""
    from prism.graph.concrete_builder import ConcreteGraphBuilder
    from prism.graph.symbol_table import GlobalSymbolTable
    b = ConcreteGraphBuilder(repo_root, GlobalSymbolTable())
    b.pass1_collect_definitions(files)
    present = set(files)
    dirty = (dirty_files(prev, {c for c in changed}, hops) | {c for c in changed if c in present}) & present
    dirty |= name_dependents(b, [p for p in files if p not in dirty], changed_names(prev, b, set(changed)))
    pairs = _shared_owners(prev, [p for p in files if prev.parsed_file(p) is not None]) + _shared_owners(b, files)
    dirty = _close_shared(dirty, pairs) & present
    b.pass2_resolve_calls(files, resolve_only=dirty, reuse_from=prev)
    if robot_files:
        from prism.graph.robot_framework import link_robot_framework
        link_robot_framework(b, robot_files)
    b.incremental_info = {"dirty": len(dirty), "files": len(files), "changed": len(changed), "hops": hops}
    return b


def diff_indexes(a, b, ignore_node_keys=("tags",)) -> dict:
    """Differences between two indexes of the same tree (empty lists: identical)."""
    def nodes(g):
        return {n: {k: v for k, v in d.items() if k not in ignore_node_keys} for n, d in g.nodes(data=True)}
    def edges(g):
        return {(u, v): repr(sorted(d.items(), key=lambda kv: kv[0])) for u, v, d in g.edges(data=True)}
    out = {}
    sa, sb = set(a.symbol_table.all_qualified_names()), set(b.symbol_table.all_qualified_names())
    out["symbols"] = sorted(sa ^ sb)[:20]
    na, nb = nodes(a.graph), nodes(b.graph)
    out["nodes"] = sorted(set(na) ^ set(nb))[:20] + [n for n in sorted(set(na) & set(nb)) if repr(sorted(na[n].items(), key=lambda kv: kv[0])) != repr(sorted(nb[n].items(), key=lambda kv: kv[0]))][:20]
    ea, eb = edges(a.graph), edges(b.graph)
    out["edges"] = [list(k) for k in sorted(set(ea) ^ set(eb))[:20]] + [list(k) for k in sorted(set(ea) & set(eb)) if ea[k] != eb[k]][:20]
    ra, rb = edges(a.reference_graph), edges(b.reference_graph)
    out["reference_edges"] = [list(k) for k in sorted(set(ra) ^ set(rb))[:20]] + [list(k) for k in sorted(set(ra) & set(rb)) if ra[k] != rb[k]][:20]
    out["identical"] = not any(out[k] for k in ("symbols", "nodes", "edges", "reference_edges"))
    return out
