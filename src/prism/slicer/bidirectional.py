"""Two-way slicing over the call graph and the wiring graph (TASK_GENERAL_PRISM_AUDIT.md section 4.3, Proposal 3;
docs/r4/phase2/PHASE2_VERIFY.md).

- **Backward slice from a failure** (`traceback_slice`, `backward_slice`): the frames of a traceback (Python's
  `File "...", line N, in f`, pytest's `path:N: in f` / `path:N: Error`, JS's `at f (file:line:col)`) are mapped to
  the index's definitions; the innermost repository frame is the seed at distance 0, outer frames and test frames
  further out. From there the slice expands over what can have caused the failure: callees (`CALLS`, priced by the
  causal weights of `prism.traversal.causal_weights` where they exist), callers, the writers of the fields a sliced
  function reads (`READS_FIELD` -> `WRITES_FIELD`), and what triggers a handler (`ROUTES` / `REGISTERS` /
  `LISTENS` back to `EMITS`).
- **Forward slice from a contract** (`forward_slice`): from a field (or every field of a class, or a function's
  signature), over the field's readers and writers (string-keyed ones included), the class's constructors and type
  uses, then one hop of callers; each result is labelled with its role (declaration, validation, serialization,
  handler, test, consumer).

Both are one multi-source Dijkstra over continuous edge costs (`prism.traversal.continuous_dijkstra`'s search,
`cost = 1 / weight`, bounded by `d_max`), so nothing is ranked by hop count alone: a confident field write two hops
away can come before a name-only call one hop away. Deterministic; no model.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

import networkx as nx

from prism.graph.wiring import (EMITS, LISTENS, READS_FIELD, REGISTERS, ROUTES, WRITES_FIELD, field_node, split_field,
                                wiring_of)
from prism.traversal.continuous_dijkstra import _dijkstra_path_lengths

FRAME_PY = re.compile(r'File "([^"]+)", line (\d+), in ([\w<>.]+)')
FRAME_PYTEST = re.compile(r"^(?:\s*)([\w./\\-]+\.py):(\d+): (?:in ([\w<>.]+)|(\w+))", re.M)
FRAME_JS = re.compile(r"at (?:([\w$.<>]+) )?\(?((?:[A-Za-z]:)?[^():\s]+\.[cm]?[jt]sx?):(\d+):\d+\)?")
#: costs of one step, before the causal weight / confidence divides them
COST = {"callee": 1.0, "caller": 1.6, "field": 0.6, "trigger": 1.2, "test": 0.8, "outer_frame": 0.35,
        "instantiates": 1.0, "type_use": 1.3}
D_MAX = 6.0


@dataclass(frozen=True)
class Frame:
    file: str            # repository-relative when it is in the repository, else as printed
    line: int
    func: str
    qname: str | None    # the innermost definition holding the line
    in_repo: bool
    is_test: bool


@dataclass
class SliceItem:
    qname: str
    file: str
    lines: tuple[int, int]
    distance: float
    why: str
    role: str = ""


@dataclass
class Slice:
    seeds: list[str]
    items: list[SliceItem] = field(default_factory=list)
    frames: list[Frame] = field(default_factory=list)
    #: `forward_slice`: how many definitions lie within `d_max` (`items` holds the nearest `limit` of them), and how
    #: many more are reachable past `d_max` - so a caller can say "N of M" and "cut at distance d_max".
    total: int = 0
    d_max: float | None = None
    beyond: int = 0

    def files(self) -> list[str]:
        out = []
        for it in self.items:
            if it.file not in out:
                out.append(it.file)
        return out


# ---------------------------------------------------------------------- frames
def _file_index(builder, root: str) -> dict[str, str]:
    idx = getattr(builder, "_prism_rel_files", None)
    if idx is None or idx[0] != root:
        files = {}
        for s in builder.symbol_table:
            if s.file and s.file not in files:
                files[s.file] = os.path.relpath(s.file, root) if os.path.isabs(s.file) else s.file
        idx = (root, files)
        builder._prism_rel_files = idx
    return idx[1]


def _match_file(printed: str, rels: set[str]) -> str | None:
    """A printed path (absolute, from another checkout, or relative) to a repository file: the longest suffix match."""
    p = printed.replace("\\", "/")
    if p in rels:
        return p
    parts = p.split("/")
    for i in range(1, len(parts)):
        cand = "/".join(parts[i:])
        if cand in rels:
            return cand
    return None


def _innermost(builder, abs_file: str, line: int) -> str | None:
    best, size = None, None
    for s in _symbols_in(builder, abs_file):
        lo, hi = s.line_range
        if lo <= line <= hi and s.kind in ("function", "method", "class") and (size is None or hi - lo < size):
            best, size = s.qualified_name, hi - lo
    return best


def _symbols_in(builder, abs_file: str):
    idx = getattr(builder, "_prism_by_file", None)
    if idx is None:
        idx = {}
        for s in builder.symbol_table:
            idx.setdefault(s.file, []).append(s)
        builder._prism_by_file = idx
    return idx.get(abs_file, ())


def parse_traceback(text: str, builder, root: str) -> list[Frame]:
    """Frames in printed order (for Python: outermost first, innermost last), repository frames resolved."""
    root = os.path.abspath(root)
    files = _file_index(builder, root)
    by_rel = {r: a for a, r in files.items()}
    rels = set(by_rel)
    hits = []
    for m in FRAME_PY.finditer(text):
        hits.append((m.start(), m.group(1), int(m.group(2)), m.group(3)))
    for m in FRAME_PYTEST.finditer(text):
        hits.append((m.start(), m.group(1), int(m.group(2)), m.group(3) or ""))
    for m in FRAME_JS.finditer(text):
        hits.append((m.start(), m.group(2), int(m.group(3)), m.group(1) or ""))
    out, seen = [], set()
    for _pos, printed, line, func in sorted(hits):
        rel = _match_file(printed, rels)
        key = (rel or printed, line)
        if key in seen:
            continue
        seen.add(key)
        q = _innermost(builder, by_rel[rel], line) if rel else None
        out.append(Frame(rel or printed, line, func, q, rel is not None,
                         bool(rel and builder._in_test_file(by_rel[rel]))))
    return out


# ---------------------------------------------------------------------- the slice graph
def _causal_costs(builder) -> dict[tuple[str, str], float]:
    try:
        from prism.traversal.continuous_dijkstra import build_causal_graph
        g = build_causal_graph(builder)
        return {(u, v): d["weight"] for u, v, d in g.edges(data=True)}
    except Exception:  # noqa: BLE001 - no causal weights: unit costs
        return {}


def _graph(builder, root: str, direction: str) -> nx.DiGraph:
    """`backward`: from a failure toward its causes; `forward`: from a contract toward its consumers."""
    cache = getattr(builder, "_prism_slice_graphs", None)
    if cache is None:
        cache = builder._prism_slice_graphs = {}
    if direction in cache:
        return cache[direction]
    w = wiring_of(builder, root)
    g = nx.DiGraph()

    def add(u, v, cost, why):
        if u == v:
            return
        old = g.get_edge_data(u, v)
        if old is None or cost < old["weight"]:
            g.add_edge(u, v, weight=cost, why=why)

    st = builder.symbol_table
    if direction == "backward":
        causal = _causal_costs(builder)
        for u, v, d in builder.graph.edges(data=True):
            if d.get("relation") not in ("CALLS", "INSTANTIATES") or u not in st or v not in st:
                continue
            tentative = d.get("kind") == "TENTATIVE_CALL" or d.get("via") == "name_match"
            base = causal.get((u, v), 1.0) * (2.0 if tentative else 1.0)
            add(u, v, COST["callee"] * base, "called by")
            add(v, u, COST["caller"] * base, "calls")
        for wire in w.edges:
            if wire.relation == READS_FIELD:
                add(wire.src, wire.dst, COST["field"] / wire.confidence, "reads")
            elif wire.relation == WRITES_FIELD:
                add(wire.dst, wire.src, COST["field"] / wire.confidence, "writes")
            elif wire.relation in (REGISTERS, ROUTES, LISTENS):
                add(wire.dst, wire.src, COST["trigger"] / wire.confidence, "triggers")
            elif wire.relation == EMITS:
                add(wire.dst, wire.src, COST["trigger"] / wire.confidence, "emits")
    else:
        for wire in w.edges:
            if wire.relation in (READS_FIELD, WRITES_FIELD):
                add(wire.dst, wire.src, COST["field"] / wire.confidence,
                    "reads" if wire.relation == READS_FIELD else "writes")
        for u, v, d in builder.graph.edges(data=True):
            rel = d.get("relation")
            if u not in st or v not in st:
                continue
            if rel == "CALLS":
                tentative = d.get("kind") == "TENTATIVE_CALL" or d.get("via") == "name_match"
                add(v, u, COST["caller"] * (2.0 if tentative else 1.0), "calls")
            elif rel == "INSTANTIATES":
                add(v, u, COST["instantiates"], "constructs")
        for src, dst in builder.reference_graph.edges():
            if src in st and dst in st:
                add(dst, src, COST["type_use"], "uses")
    cache[direction] = g
    return g


def _items(builder, root: str, dist: dict[str, float], g: nx.DiGraph, seeds, limit: int) -> list[SliceItem]:
    st = builder.symbol_table
    out = []
    for q, d in sorted(dist.items(), key=lambda kv: (kv[1], kv[0])):
        if q.startswith(("field:", "key:", "reg:", "module:")) or q not in st:
            continue
        s = st.get(q)
        why = ""
        for p in g.predecessors(q):
            if p in dist or p in seeds:
                e = g.get_edge_data(p, q)
                why = f"{e['why']} `{p.split(':', 1)[-1]}`"
                break
        out.append(SliceItem(q, os.path.relpath(s.file, root) if os.path.isabs(s.file) else s.file,
                             tuple(s.line_range), round(d, 2), why))
        if len(out) >= limit:
            break
    return out


def backward_slice(builder, root: str, seeds: dict[str, float], limit: int = 40, d_max: float = D_MAX) -> Slice:
    """From `seeds` ({qname: starting distance}) toward what can have caused their failure."""
    root = os.path.abspath(root)
    g = _graph(builder, root, "backward")
    present = {q: d for q, d in seeds.items() if q in g}
    if not present:
        return Slice(list(seeds))
    # a multi-source search with per-seed offsets: a virtual source with an edge of that offset to each seed
    h = g
    src = "__seed__"
    h.add_node(src)
    for q, d in present.items():
        h.add_edge(src, q, weight=max(d, 1e-6), why="seed")
    try:
        dist = _dijkstra_path_lengths(h, [src], d_max)
    finally:
        h.remove_node(src)
    dist.pop(src, None)
    for q, d in present.items():
        dist[q] = min(dist.get(q, d), d)
    sl = Slice(sorted(present, key=lambda q: present[q]))
    sl.items = _items(builder, root, dist, g, present, limit)
    for it in sl.items:
        if it.qname in present:
            it.why = "on the traceback" if present[it.qname] < COST["test"] else "seed"
    return sl


def traceback_slice(builder, root: str, text: str, limit: int = 40) -> Slice:
    """The backward slice from a traceback: the innermost repository non-test frame at 0, each frame further out
    `outer_frame` more, test frames at `test` (their callees are what they exercise)."""
    frames = parse_traceback(text, builder, root)
    repo = [f for f in frames if f.in_repo and f.qname]
    seeds: dict[str, float] = {}
    inner = [f for f in repo if not f.is_test]
    for depth, f in enumerate(reversed(inner)):
        seeds.setdefault(f.qname, round(depth * COST["outer_frame"], 3))
    for f in repo:
        if f.is_test:
            seeds.setdefault(f.qname, COST["test"])
    sl = backward_slice(builder, root, seeds, limit) if seeds else Slice([])
    sl.frames = frames
    return sl


# ---------------------------------------------------------------------- forward
_SERIAL = re.compile(r"(serial|dump|load|to_dict|from_dict|as_dict|json|encode|decode|marshal|schema|render|"
                     r"to_|from_|parse|format)", re.I)
_VALID = re.compile(r"(valid|check|verify|clean|sanit|ensure|assert)", re.I)


def role_of(builder, root: str, qname: str) -> str:
    s = builder.symbol_table.get(qname)
    if s is None:
        return "consumer"
    if builder._in_test_file(s.file):
        return "test"
    w = wiring_of(builder, root)
    if w.registrations_of(qname):
        return "handler"
    leaf = qname.rsplit(".", 1)[-1]
    if _VALID.search(leaf) or any(x.detail.startswith("@valid") for x in w.wires_out(qname, (READS_FIELD,))):
        return "validation"
    if _SERIAL.search(leaf):
        return "serialization"
    if s.kind == "class":
        return "declaration"
    return "consumer"


def forward_slice(builder, root: str, anchor: str, limit: int = 40, d_max: float = 3.0) -> Slice:
    """From a field (`field:Class.name`), a class (all its fields, its constructors and type uses) or a function (its
    callers) toward their consumers; one `CALLS` hop beyond the direct readers and writers fits in `d_max`."""
    root = os.path.abspath(root)
    w = wiring_of(builder, root)
    g = _graph(builder, root, "forward")
    seeds = []
    if anchor.startswith("field:"):
        seeds = [anchor]
    elif anchor in builder.symbol_table and builder.symbol_table.get(anchor).kind == "class":
        cls = anchor
        seeds = [anchor] + [field_node(w._owner_of(cls, n) or cls, n) for n in sorted(w.fields_of(cls))]
    elif anchor in builder.symbol_table:
        seeds = [anchor]
    seeds = [s for s in seeds if s in g]
    if not seeds:
        return Slice([anchor])
    dist = _dijkstra_path_lengths(g, seeds, d_max)
    for s in seeds:
        dist.pop(s, None)
    sl = Slice(seeds, d_max=d_max)
    within = _items(builder, root, dist, g, set(seeds), len(dist) + 1)
    sl.total = len(within)
    sl.items = within[:limit]
    reach = _dijkstra_path_lengths(g, seeds, None)          # everything reachable: what the radius leaves out
    sl.beyond = sum(1 for q in reach if q not in dist and q not in seeds and q in builder.symbol_table
                    and not q.startswith(("field:", "key:", "reg:", "module:")))
    for it in sl.items:
        it.role = role_of(builder, root, it.qname)
    return sl


def field_owner(node: str) -> tuple[str, str]:
    return split_field(node)
