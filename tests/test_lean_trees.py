"""Step 2 memory fix (docs/r4/phase3/MEMORY_FIX.md): lean trees - definition nodes kept as spans, trees in a bounded
store and parsed again on demand, one parse-cache entry per path. The index must not change."""
from __future__ import annotations

import pytest

from prism.cli import build_pipeline, discover_files
from prism.graph.incremental import build_incremental, diff_indexes
from prism.parser import cache as parse_cache
from prism.parser.lean import MIN_TREES, TREES, DefNodeMap, LazyParsedFile, parse_lazy
from prism.parser.tree_sitter_loader import ParsedFile

FILES = {
    "pkg/__init__.py": "from pkg.impl import helper, Store\n",
    "pkg/impl.py": (
        "import os\n\n\nclass Base:\n    def run(self, x):\n        return x\n\n\n"
        "class Store(Base):\n    limit = 3\n\n    def __init__(self):\n        self.items = []\n\n"
        "    def run(self, x):\n        self.items.append(x)\n        return helper(x)\n\n\n"
        "def helper(x):\n    def inner(y):\n        return y * 2\n    return inner(x)\n\n\n"
        "@staticmethod\ndef decorated(a, b=1):\n    return os.path.join(a, str(b))\n"),
    "pkg/user.py": (
        "from pkg import helper, Store\n\n\ndef use(n):\n    s = Store()\n    s.run(n)\n    return helper(n)\n\n\n"
        "VALUE = use(1)\n"),
    "pkg/more.py": "".join(f"def f{i}(x):\n    return x + {i}\n\n\n" for i in range(12))
                   + "def total():\n    return " + " + ".join(f"f{i}(1)" for i in range(12)) + "\n",
    "web/app.ts": ("export function greet(name: string): string {\n  return 'hi ' + name;\n}\n"
                   "export class Svc {\n  run(): string { return greet('x'); }\n}\n"),
}


def _repo(tmp_path):
    root = tmp_path / "repo"
    for rel, text in FILES.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return root


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    monkeypatch.delenv("PRISM_DISABLE_CACHE", raising=False)
    parse_cache.clear_cache()
    yield
    TREES.set_budget(None)
    parse_cache.clear_cache()


def _build(root, monkeypatch, lean: str, budget_mb: str = "16"):
    monkeypatch.setenv("PRISM_LEAN_TREES", lean)
    monkeypatch.setenv("PRISM_TREE_BUDGET_MB", budget_mb)
    parse_cache.clear_cache()
    b, tags = build_pipeline(str(root), use_cache=False)
    return b, tags


def _defs(b):
    out = {}
    for q in list(b._def_nodes):
        n = b._def_nodes[q]
        out[q] = None if n is None else (n.start_byte, n.end_byte, n.type)
    return out


def test_lean_index_identical_to_eager_with_and_without_tree_drops(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    eager, eager_tags = _build(root, monkeypatch, "0")
    assert type(eager._def_nodes) is dict
    assert all(isinstance(p, ParsedFile) for p in eager._parsed_files.values())
    for budget in ("16", "0"):                      # "0": only MIN_TREES trees held, the rest parsed again on demand
        lean, lean_tags = _build(root, monkeypatch, "1", budget)
        assert isinstance(lean._def_nodes, DefNodeMap)
        assert all(isinstance(p, LazyParsedFile) for p in lean._parsed_files.values())
        assert diff_indexes(eager, lean)["identical"]
        assert _defs(lean) == _defs(eager)
        assert list(lean._def_nodes) == list(eager._def_nodes)          # the same keys, in the same order
        assert {k: sorted(v) for k, v in lean_tags.items()} == {k: sorted(v) for k, v in eager_tags.items()}
        assert lean._def_nodes.kept_nodes == 0 and lean._def_nodes.sealed == len(lean._def_nodes)


def test_def_nodes_survive_dropping_every_tree(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    b, _ = _build(root, monkeypatch, "1")
    before = _defs(b)
    TREES.clear()
    assert TREES.held() == 0
    assert all(p._tree is None for p in b._parsed_files.values())
    assert _defs(b) == before                         # each node found again in a freshly parsed tree
    q = "pkg.impl.helper"
    node = b.def_node(q)
    assert node.type == "function_definition" and node.text.startswith(b"def helper")
    assert b._def_nodes.span(q)[0].endswith("pkg/impl.py")


def test_incremental_reindex_after_clearing_trees_matches_a_full_build(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    prev, _ = _build(root, monkeypatch, "1")
    TREES.clear()                                     # the previous index holds spans and no tree
    p = root / "pkg" / "impl.py"
    p.write_text(p.read_text().replace("        return y * 2\n", "        return y * 3\n")
                 + "\n\ndef added(z):\n    return helper(z)\n")
    files = discover_files(str(root))
    inc = build_incremental(prev, str(root), files, {str(p)})
    parse_cache.clear_cache()
    full, _ = build_pipeline(str(root), use_cache=False, tag=False)
    assert diff_indexes(full, inc)["identical"]
    assert _defs(inc) == _defs(full)
    assert inc.graph.has_edge("pkg.impl.added", "pkg.impl.helper")
    # the previous index still reads its own (pre-edit) definitions
    assert b"y * 2" in prev.def_node("pkg.impl.helper").text


def test_parse_cache_keeps_one_entry_per_path_and_no_tree(tmp_path, monkeypatch):
    monkeypatch.setenv("PRISM_LEAN_TREES", "1")
    path = tmp_path / "m.py"
    path.write_text("def f():\n    return 1\n")
    first = parse_cache.parse_file_cached(str(path))
    assert isinstance(first, LazyParsedFile) and parse_cache.parse_file_cached(str(path)) is first
    path.write_text("def f():\n    return 2\n")
    second = parse_cache.parse_file_cached(str(path))
    assert second is not first and parse_cache.cache_size() == 1
    TREES.clear()
    assert parse_cache.cache_size() == 1 and second._tree is None      # the cache entry holds the source only
    assert second.root_node.text == b"def f():\n    return 2\n"
    assert first.root_node.text == b"def f():\n    return 1\n"         # an old holder parses its own bytes


def test_tree_store_budget_pins_and_minimum(tmp_path):
    TREES.clear()
    TREES.set_budget(0)
    files = [parse_lazy(f"m{i}.py", f"def f{i}():\n    return {i}\n".encode()) for i in range(MIN_TREES + 5)]
    assert TREES.held() == MIN_TREES
    held = files[0]
    with TREES.pinned(held):
        root = held.root_node
        for f in files[1:]:
            f.root_node
        assert held.root_node == root                 # pinned: the same tree throughout
    assert TREES.held() <= MIN_TREES
    assert files[0].root_node.text.startswith(b"def f0")


def test_def_node_map_keeps_a_node_it_cannot_verify(tmp_path):
    a = parse_lazy("a.py", b"def a():\n    return 1\n")
    other = parse_lazy("b.py", b"def b():\n    return 2\n")
    m = DefNodeMap()
    m["a"] = a.root_node.children[0]
    m["b"] = other.root_node.children[0]              # registered while sealing `a`: not from a's tree
    m.seal(a)
    assert m.sealed == 1 and m.kept_nodes == 1
    assert m.span("a") == ("a.py", 0, a.root_node.children[0].end_byte) and m.span("b") is None
    TREES.clear()
    assert m["a"].text.startswith(b"def a") and m["b"].text.startswith(b"def b")
    assert m.get("missing") is None and "a" in m and list(m) == ["a", "b"]
    assert m.pop("a").type == "function_definition" and "a" not in m



def test_index_cache_hit_rehydrates_spans(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    eager, _ = _build(root, monkeypatch, "0")
    monkeypatch.setenv("PRISM_LEAN_TREES", "1")
    parse_cache.clear_cache()
    build_pipeline(str(root))                         # writes .prism/cache
    from prism.graph.concrete_builder import ConcreteGraphBuilder

    def no_rebuild(*a, **k):
        raise AssertionError("expected a cache hit")
    monkeypatch.setattr(ConcreteGraphBuilder, "pass1_collect_definitions", no_rebuild)
    hit, _ = build_pipeline(str(root))                # served from the cache: rehydrated, not rebuilt
    assert isinstance(hit._def_nodes, DefNodeMap) and hit._def_nodes.kept_nodes == 0
    TREES.clear()
    assert _defs(hit) == _defs(eager)
