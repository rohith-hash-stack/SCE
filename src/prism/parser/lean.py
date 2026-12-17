"""Bounded tree memory for indexing: parsed files whose trees can be dropped and parsed again on demand.

A tree-sitter tree costs about 30 times its source in memory. Holding every file's tree for the whole build (and for
as long as the index lives) is what pushed a 64 MB repository (pydantic-ai, 2,864 files) to a 5.8 GB peak. Three
things held them: `ConcreteGraphBuilder._parsed_files` (each `ParsedFile.root_node`), `ConcreteGraphBuilder.
_def_nodes` (every definition's `Node`, and a node keeps its whole tree alive), and the process-wide parse cache
(`prism.parser.cache`), a second reference to the same trees.

This module replaces the three with:

- `LazyParsedFile`: the same attributes as `ParsedFile` (`path`, `language_id`, `source`, `root_node`), but the tree
  sits in a bounded store (`TREES`). When the store is over its budget, trees are dropped (`TreeStore._evict`);
  reading `root_node` again parses the kept source again (the same bytes, so the same tree).
- `DefNodeMap`: `_def_nodes` as a dict of spans. A definition node is stored as (file, start byte, end byte, how many
  parents up from the smallest node covering that range) and found again in the file's current tree on read.
  Storing the span is checked when it is made: the span is kept only if it finds the very same node; otherwise the
  node itself is kept, exactly as before.

Within one file's processing the builder pins the file (`TREES.pinned`), so every read of its `root_node` returns
the same tree and nodes compare equal as before. Repositories whose source fits in the budget (all but one of the
benchmark's 15) never drop a tree, so nothing is parsed twice there.

Switches: `PRISM_LEAN_TREES=0` restores the old behavior (every tree held, the parse cache holding `ParsedFile`s).
`PRISM_TREE_BUDGET_MB` (default 16) is the budget, in megabytes of source whose trees are kept.
"""
from __future__ import annotations

import os
import threading
from collections import OrderedDict
from contextlib import contextmanager
from typing import Iterator

from tree_sitter import Node

from prism.parser.tree_sitter_loader import get_parser

DEFAULT_BUDGET_MB = 16
MIN_TREES = 8


def lean_enabled() -> bool:
    return os.environ.get("PRISM_LEAN_TREES", "1") != "0"


def budget_bytes() -> int:
    try:
        return int(float(os.environ.get("PRISM_TREE_BUDGET_MB", DEFAULT_BUDGET_MB)) * 1024 * 1024)
    except ValueError:
        return DEFAULT_BUDGET_MB * 1024 * 1024


class TreeStore:
    """The trees currently held (in order of use), within a budget of source bytes. At least `MIN_TREES` and every
    pinned file are always kept; see `_evict` for which tree goes."""

    def __init__(self, budget: int | None = None) -> None:
        self._budget = budget
        self._lru: OrderedDict[int, "LazyParsedFile"] = OrderedDict()
        self._bytes = 0
        self._pins: dict[int, int] = {}
        self._lock = threading.RLock()
        self.reparses = 0
        self.drops = 0

    @property
    def budget(self) -> int:
        return self._budget if self._budget is not None else budget_bytes()

    def set_budget(self, budget: int | None) -> None:
        with self._lock:
            self._budget = budget
            self._evict()

    def held(self) -> int:
        return len(self._lru)

    def held_bytes(self) -> int:
        return self._bytes

    def _touch(self, pf: "LazyParsedFile") -> None:
        key = id(pf)
        if key in self._lru:
            self._lru.move_to_end(key)
        else:
            self._lru[key] = pf
            self._bytes += len(pf.source)
            self._evict()

    def _evict(self) -> None:
        """Drop trees until the held source is within budget. The victim is the most recently used tree other than
        the one just used and the pinned ones: the passes walk every file in the same order, and under least-recently
        -used eviction a walk over more files than the budget holds would find none of them still parsed on the next
        pass. This way the trees held across a pass stay held, and only the rest are parsed again."""
        budget = self.budget
        while self._bytes > budget and len(self._lru) > MIN_TREES:
            keys = reversed(self._lru)
            next(keys)                                 # never the one just used
            for key in keys:
                if key not in self._pins:
                    break
            else:
                return
            pf = self._lru.pop(key)
            self._bytes -= len(pf.source)
            pf._tree = pf._nodes = None
            self.drops += 1

    def root_of(self, pf: "LazyParsedFile") -> Node:
        """`pf`'s root node, parsing `pf.source` again if its tree was dropped. The same root object is returned
        while the tree is held: tree-sitter's Python nodes cache their children, so walks after the first are as
        fast as they were with every tree held."""
        with self._lock:
            root = pf._tree
            if root is None:
                root = get_parser(pf.language_id).parse(pf.source).root_node
                pf._tree = root
                self.reparses += 1
            self._touch(pf)
            return root

    def adopt(self, pf: "LazyParsedFile", tree) -> None:
        with self._lock:
            pf._tree = tree.root_node
            self._touch(pf)

    def forget(self, pf: "LazyParsedFile") -> None:
        with self._lock:
            if self._lru.pop(id(pf), None) is not None:
                self._bytes -= len(pf.source)
            pf._tree = pf._nodes = None

    def clear(self) -> None:
        with self._lock:
            for pf in self._lru.values():
                pf._tree = pf._nodes = None
            self._lru.clear()
            self._bytes = 0

    @contextmanager
    def pinned(self, pf) -> Iterator[None]:
        """While inside, `pf`'s tree is not dropped (a no-op for an eager `ParsedFile`)."""
        if not isinstance(pf, LazyParsedFile):
            yield
            return
        key = id(pf)
        with self._lock:
            self._pins[key] = self._pins.get(key, 0) + 1
        try:
            yield
        finally:
            with self._lock:
                n = self._pins[key] - 1
                if n:
                    self._pins[key] = n
                else:
                    del self._pins[key]
                self._evict()


TREES = TreeStore()


class LazyParsedFile:
    """`ParsedFile`'s attributes, with the tree held by `TREES` and parsed again from `source` when it was dropped."""

    #: `_tree`: the held root node, or None. `_nodes`: definition nodes located in that tree (`DefNodeMap`), dropped
    #: with it - while a tree is held, a definition is the same `Node` object on every read, as before.
    __slots__ = ("path", "language_id", "source", "_tree", "_nodes", "__weakref__")

    def __init__(self, path: str, language_id: str, source: bytes, tree=None) -> None:
        self.path = path
        self.language_id = language_id
        self.source = source
        self._tree = None
        self._nodes = None
        if tree is not None:
            TREES.adopt(self, tree)

    @property
    def root_node(self) -> Node:
        return TREES.root_of(self)

    def __repr__(self) -> str:
        return f"LazyParsedFile({self.path!r}, {self.language_id!r}, {len(self.source)} bytes)"


def parse_lazy(path: str, source: bytes) -> LazyParsedFile | None:
    from prism.parser.tree_sitter_loader import language_for_path
    language_id = language_for_path(path)
    if language_id is None:
        return None
    return LazyParsedFile(path, language_id, source, get_parser(language_id).parse(source))


class _Span(tuple):
    """(lazy parsed file, start byte, end byte, parents up from the smallest node covering the range)."""
    __slots__ = ()


def _locate(root: Node, start: int, end: int, up: int) -> Node | None:
    node = root.descendant_for_byte_range(start, end)
    for _ in range(up):
        if node is None:
            return None
        node = node.parent
    return node


class DefNodeMap(dict):
    """`qualified name -> Node`, holding spans for the nodes `seal` could verify and nodes for the rest.

    Keys, their order, membership and iteration are those of a plain dict (assignment to an existing key keeps its
    place). Reading a value (`[q]`, `get`, `items`, `values`, `pop`) returns a `Node` in the file's current tree."""

    def __init__(self) -> None:
        super().__init__()
        self._pending: list[str] = []
        self.sealed = 0
        self.kept_nodes = 0

    def _value(self, v):
        if type(v) is _Span:
            pf, start, end, up = v
            root = pf.root_node                       # held (and most recently used) from here on
            nodes = pf._nodes
            if nodes is None:
                nodes = pf._nodes = {}
            key = (start, end, up)
            node = nodes.get(key)
            if node is None:
                node = nodes[key] = _locate(root, start, end, up)
            return node
        return v

    def __setitem__(self, key, node) -> None:
        super().__setitem__(key, node)
        self._pending.append(key)

    def __getitem__(self, key):
        return self._value(super().__getitem__(key))

    def get(self, key, default=None):
        v = super().get(key, _MISSING)
        return default if v is _MISSING else self._value(v)

    def pop(self, key, *default):
        if key in self:
            return self._value(super().pop(key))
        if default:
            return default[0]
        raise KeyError(key)

    def setdefault(self, key, default=None):
        if key not in self:
            self[key] = default
        return self[key]

    def items(self):
        for k, v in super().items():
            yield k, self._value(v)

    def values(self):
        for v in super().values():
            yield self._value(v)

    def raw(self, key):
        """The stored value without locating it: a `_Span` or a `Node`."""
        return super().get(key)

    def span(self, key) -> tuple[str, int, int] | None:
        """`(path, start_byte, end_byte)` of a stored definition without parsing anything; None if unknown."""
        v = super().get(key)
        if v is None:
            return None
        if type(v) is _Span:
            return v[0].path, v[1], v[2]
        return None

    def seal(self, pf) -> None:
        """Turn the nodes set since the last seal into spans of `pf`, each checked to find the same node again."""
        pending, self._pending = self._pending, []
        if not isinstance(pf, LazyParsedFile):
            return
        root = pf.root_node
        for key in pending:
            node = super().get(key)
            if not isinstance(node, Node):
                continue
            start, end = node.start_byte, node.end_byte
            found = root.descendant_for_byte_range(start, end)
            up = 0
            while found is not None and found != node and found.start_byte == start and found.end_byte == end:
                found = found.parent
                up += 1
            if found is not None and found == node:
                super().__setitem__(key, _Span((pf, start, end, up)))
                self.sealed += 1
            else:
                self.kept_nodes += 1


_MISSING = object()
