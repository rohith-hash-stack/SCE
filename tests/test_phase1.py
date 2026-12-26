"""Phase 1 (docs/r4/phase1/PHASE1_VERIFY.md; the PRISM_GW_R arm): W1 change-context routing, W2 lazy tags and MCP
context, W3 incremental re-index (parity with a full build), the post-edit static guardrail, the compact live worklist
and the reference pointers. Every switch is off by default; the other arms are unchanged."""
import os
import subprocess

import pytest

from prism.cli import build_pipeline, discover_files
from prism.graph.incremental import build_incremental, diff_indexes

FILES = {
    "pkg/__init__.py": "from pkg.impl import helper, Base\n\n__all__ = ['helper', 'Base']\n",
    "pkg/impl.py": ("class Base:\n    def run(self, x):\n        return self.step(x)\n\n    def step(self, x):\n        return x\n\n\n"
                    "class Child(Base):\n    def step(self, x):\n        return x * 2\n\n\n"
                    "def helper(a, b=1):\n    return Base().run(a) + b\n\n\n"
                    "def make():\n    return Child()\n"),
    "pkg/user.py": ("from pkg import helper\nfrom pkg.impl import make\n\n\n"
                    "def use():\n    obj = make()\n    return obj.run(helper(1, 2))\n"),
    "pkg/other.py": "import os\n\n\ndef unrelated(p):\n    return os.path.join(p, 'x')\n",
    "tests/test_user.py": "from pkg.user import use\n\n\ndef test_use():\n    assert use()\n",
}


def _repo(tmp_path):
    root = tmp_path / "repo"
    for rel, text in FILES.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"], check=True)
    return root


def _edit(root, rel, old, new):
    p = root / rel
    text = p.read_text()
    assert old in text
    p.write_text(text.replace(old, new, 1))


EDITS = [
    ("pkg/impl.py", "        return x * 2\n", "        return x * 3\n"),                       # body only
    ("pkg/impl.py", "def helper(a, b=1):", "def helper(a, b=1, c=0):"),                   # signature
    ("pkg/user.py", "    return obj.run(helper(1, 2))\n", "    return obj.step(helper(1))\n"),  # caller
    ("pkg/impl.py", "def make():\n    return Child()\n", ""),                              # a deleted definition
    ("pkg/other.py", "def unrelated(p):", "def unrelated(p, q=None):"),                     # an unrelated file
    ("pkg/impl.py", "class Child(Base):", "class Child(object):"),                         # the class hierarchy
]


def test_w3_incremental_index_matches_a_full_build_after_each_edit(tmp_path):
    root = _repo(tmp_path)
    prev, _ = build_pipeline(str(root), None, use_cache=False, tag=False)
    for rel, old, new in EDITS:
        _edit(root, rel, old, new)
        files = discover_files(str(root), "permissive")
        inc = build_incremental(prev, str(root), files, {str(root / rel)})
        full, _ = build_pipeline(str(root), None, use_cache=False, tag=False)
        d = diff_indexes(full, inc)
        assert d["identical"], (rel, old, d)
        assert inc.incremental_info["dirty"] <= len(files)
        prev = inc


def test_w3_module_name_shared_with_a_symbol(tmp_path):
    """`def when()` in `pkg/__init__.py` and module `pkg/when.py` share the graph node `pkg.when`: an edit of either
    file re-resolves both (both files' references meet in that node's edges)."""
    root = tmp_path / "repo"
    for rel, text in {"pkg/__init__.py": "from pkg.impl import helper\n\n\ndef when(x):\n    return helper(x)\n",
                      "pkg/impl.py": "class Thing:\n    pass\n\n\ndef helper(a):\n    return a\n",
                      "pkg/when.py": "from pkg.impl import Thing, helper\n\nDEFAULT = Thing()\nVALUE = helper(1)\n"}.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    prev, _ = build_pipeline(str(root), None, use_cache=False, tag=False)
    for rel, old, new in [("pkg/__init__.py", "return helper(x)", "return helper(x) + 1"),
                          ("pkg/when.py", "DEFAULT = Thing()\n", "")]:
        _edit(root, rel, old, new)
        inc = build_incremental(prev, str(root), discover_files(str(root), "permissive"), {str(root / rel)})
        d = diff_indexes(build_pipeline(str(root), None, use_cache=False, tag=False)[0], inc)
        assert d["identical"], (rel, d)
        prev = inc


def test_w3_name_resolved_calls_follow_a_renamed_definition(tmp_path):
    """A call on a receiver of unknown type is resolved by its name across the repository (an `<ambiguous:...>`
    node listing every `get`): renaming a class that defines `get` changes that list in a file the edit never
    touched and that imports nothing from it."""
    root = tmp_path / "repo"
    for rel, text in {"pkg/__init__.py": "",
                      "pkg/a.py": "class Table:\n    def get(self, k):\n        return k\n",
                      "pkg/b.py": "class Store:\n    def get(self, k):\n        return k\n",
                      "pkg/c.py": "def fetch(thing, k):\n    return thing.get(k)\n"}.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    prev, _ = build_pipeline(str(root), None, use_cache=False, tag=False)
    for rel, old, new in [("pkg/a.py", "class Table:", "class TableImpl:"),
                          ("pkg/b.py", "class Store:\n    def get(self, k):\n        return k\n", "class Store:\n    pass\n")]:
        _edit(root, rel, old, new)
        inc = build_incremental(prev, str(root), discover_files(str(root), "permissive"), {str(root / rel)})
        d = diff_indexes(build_pipeline(str(root), None, use_cache=False, tag=False)[0], inc)
        assert d["identical"], (rel, d)
        prev = inc


def test_w3_unrelated_edit_resolves_only_the_edited_file(tmp_path):
    root = _repo(tmp_path)
    prev, _ = build_pipeline(str(root), None, use_cache=False, tag=False)
    _edit(root, "pkg/other.py", "    return os.path.join(p, 'x')\n", "    return os.path.join(p, 'y')\n")
    inc = build_incremental(prev, str(root), discover_files(str(root), "permissive"), {str(root / "pkg/other.py")})
    assert inc.incremental_info["dirty"] == 1


def test_w2_lazy_tags_and_lazy_mcp_context(tmp_path, monkeypatch):
    from harness.experiments.r3.tools import ToolLayer
    from harness.experiments.r3.working_index import WorkingIndex
    root = _repo(tmp_path)
    wi = WorkingIndex(str(root), str(tmp_path / "shadow"), lazy_tags=True)
    try:
        assert wi._tag_matrix is None                                  # not built with the index
        calls = []
        import prism.runtime.contract_cache as cc
        real = cc.compute_or_load_contracts
        monkeypatch.setattr(cc, "compute_or_load_contracts", lambda *a, **k: calls.append(1) or real(*a, **k))
        layer = ToolLayer(wi, lazy_install=True)
        from prism.mcp import server
        ctx = layer.session.context()                                  # the layer's own session, not the server's cache
        assert layer._sid and server.GraphCache.canonical_path(wi.shadow) not in server._cache._entries
        assert calls == [] and wi._tag_matrix is None                  # nothing computed by the install
        assert isinstance(ctx.contracts, dict) and calls == [1]        # computed on first read, once
        assert ctx.contracts is ctx.contracts and calls == [1]
        tags = ctx.tag_matrix
        assert tags is wi.tag_matrix and isinstance(tags, dict)
        eager, eager_tags = build_pipeline(str(tmp_path / "shadow"), None, use_cache=False)
        assert set(tags) == set(eager_tags)
        layer.close()
    finally:
        wi.close()


def _layer(tmp_path, root, **kw):
    from harness.experiments.r3.tools import ToolLayer
    from harness.experiments.r3.working_index import WorkingIndex
    wi = WorkingIndex(str(root), str(tmp_path / "shadow"), incremental=True, lazy_tags=True, **kw)
    layer = ToolLayer(wi, lazy_install=True)
    layer.menu = True
    return wi, layer


def test_w1_change_context_accepts_path_line_and_module_colon_name(tmp_path):
    root = _repo(tmp_path)
    wi, layer = _layer(tmp_path, root)
    try:
        assert layer.call("prism_change_context", symbol="pkg/impl.py:15").startswith("error")   # off: as before
        layer.route_symbols = True
        for arg in ("pkg/impl.py:14", "pkg.impl:helper", "pkg/impl.py:helper", "pkg.impl.helper"):
            out = layer.call("prism_change_context", symbol=arg)
            assert out.startswith("# Change context: `pkg.impl.helper`"), (arg, out[:200])
    finally:
        layer.close()
        wi.close()


def _guarded(tmp_path, root):
    from prism.gateway.static_guard import StaticGuard
    wi, layer = _layer(tmp_path, root)
    layer.guard = StaticGuard(wi.shadow)
    return wi, layer


def test_guard_undefined_name_with_suggestions_and_its_fix(tmp_path):
    root = _repo(tmp_path)
    wi, layer = _guarded(tmp_path, root)
    try:
        _edit(root, "pkg/user.py", "    return obj.run(helper(1, 2))\n", "    return obj.run(helpr(1))\n")
        note = layer.static_check("pkg/user.py")
        assert "1 new problem(s)" in note and "`helpr` is not defined or imported in this file" in note
        assert "`from pkg.impl import helper` (pkg/impl.py:14)" in note    # a close spelling in the index
        _edit(root, "pkg/user.py", "helpr(1)", "helper(1)")
        note = layer.static_check("pkg/user.py")
        assert "1 earlier problem(s) fixed; 0 open" in note
        assert layer.static_check("pkg/user.py") == ""                    # nothing new, nothing fixed: silent
    finally:
        layer.close()
        wi.close()


def test_guard_broken_import_after_a_deletion_and_no_false_alarm_through_a_reexport(tmp_path):
    root = _repo(tmp_path)
    wi, layer = _guarded(tmp_path, root)
    try:
        _edit(root, "pkg/impl.py", "        return x * 2\n", "        return x * 4\n")   # a body edit
        assert layer.static_check("pkg/impl.py") == ""                    # `from pkg import helper` via the barrel
        _edit(root, "pkg/impl.py", "def make():\n    return Child()\n", "")
        note = layer.static_check("pkg/impl.py")
        assert "pkg/user.py imports `make` from `pkg.impl`, which no longer defines it" in note
        assert "helper" not in note
    finally:
        layer.close()
        wi.close()


def test_guard_no_false_alarm_for_a_module_the_package_binds(tmp_path):
    """`from pkg import impl as tools` in `pkg/__init__.py`: a new file's `from pkg import tools` resolves."""
    root = _repo(tmp_path)
    _edit(root, "pkg/__init__.py", "from pkg.impl import helper, Base\n", "from pkg.impl import helper, Base\nfrom pkg import impl as tools\n")
    wi, layer = _guarded(tmp_path, root)
    try:
        (root / "pkg/extra.py").write_text("from pkg import tools\nfrom pkg import nothing_here\n\n\ndef f():\n    return tools, nothing_here\n")
        note = layer.static_check("pkg/extra.py")
        assert "`tools`" not in note, note
        assert "imports `nothing_here` from `pkg`" in note, note
    finally:
        layer.close()
        wi.close()


def test_guard_arity_after_a_signature_change(tmp_path):
    root = _repo(tmp_path)
    wi, layer = _guarded(tmp_path, root)
    try:
        _edit(root, "pkg/impl.py", "def helper(a, b=1):", "def helper(a):")
        note = layer.static_check("pkg/impl.py")
        assert "pkg/user.py:" in note and "`helper(1, 2)` passes 2 positional arguments; it now takes at most 1" in note
        _edit(root, "pkg/user.py", "helper(1, 2)", "helper(1)")
        assert "1 earlier problem(s) fixed" in layer.static_check("pkg/user.py")
    finally:
        layer.close()
        wi.close()


def test_guard_arity_ignores_a_call_that_only_resolves_elsewhere_in_an_edited_function(tmp_path):
    """A call left as it was inside an edited function, now resolved to another callee (name-based resolution moving),
    is not reported; the same call rewritten by the edit is."""
    root = _repo(tmp_path)
    (root / "pkg" / "alt.py").write_text("class Alt:\n    def run(self, a, b):\n        return a\n")
    wi, layer = _guarded(tmp_path, root)
    orig = layer.guard.check

    def drifted(prev, b, *a, **k):        # the moved resolution: `obj.run(...)` now points at Alt.run(a, b)
        if "pkg.alt.Alt.run" in b.graph:
            b.graph.add_edge("pkg.user.use", "pkg.alt.Alt.run", relation="CALLS")
        return orig(prev, b, *a, **k)

    layer.guard.check = drifted
    try:
        _edit(root, "pkg/user.py", "    obj = make()\n", "    obj = make()\n    obj.tag = 1\n")
        assert "`obj.run(" not in layer.static_check("pkg/user.py")
        _edit(root, "pkg/user.py", "obj.run(helper(1, 2))", "obj.run(helper(1))")
        assert "`obj.run(helper(1))`" in layer.static_check("pkg/user.py")
    finally:
        layer.close()
        wi.close()


def test_guard_syntax_error(tmp_path):
    root = _repo(tmp_path)
    wi, layer = _guarded(tmp_path, root)
    try:
        _edit(root, "pkg/other.py", "    return os.path.join(p, 'x')\n", "    return os.path.join(p, 'x'\n")
        note = layer.static_check("pkg/other.py")
        assert "pkg/other.py:" in note and "does not parse" in note
    finally:
        layer.close()
        wi.close()


# ---------------------------------------------------------------- Proposal 2: the compact worklist, the pointers
U = "def load(path, mode):\n    return (path, mode)\n"
V = ("from pkg.u import load\n\n\n"
     "def run():\n    a = load('p', 'r')\n    b = load('q', 'w')\n    c = load('s', 'x')\n    return a, b, c\n")
RENAME = "Rename the function `load` in `pkg/u.py` (it is defined at line 1) to `fetch`. Update every use."


def _refs(sym):
    if sym in ("pkg/u.py:1", "pkg.u.load"):
        rows = {("pkg/u.py", 1, 4): ("definition", "pkg.u"), ("pkg/v.py", 1, 18): ("import", "<module>"),
                ("pkg/v.py", 5, 8): ("call", "pkg.v.run"), ("pkg/v.py", 6, 8): ("call", "pkg.v.run"),
                ("pkg/v.py", 7, 8): ("call", "pkg.v.run")}
        return {"target": "pkg.u.load", "leaf": "load", "rows": rows, "possible": {}, "file": "pkg/u.py",
                "def_line": 1}
    raise KeyError(sym)


@pytest.fixture
def grepo(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "u.py").write_text(U)
    (tmp_path / "pkg" / "v.py").write_text(V)
    (tmp_path / "pkg" / "__init__.py").write_text("")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


def _gw(grepo, delta=True):
    from prism.gateway import Gateway
    gw = Gateway(str(grepo), RENAME, _refs, exact_fix=True, families=True)
    gw.uncertainty, gw.live_worklist, gw.loop_fixes = True, True, True
    gw.delta_status = delta
    gw.compact_references = delta
    gw.refs_asked = True
    return gw


def _apply(gw, grepo, turn, path, old, new):
    args = {"path": path, "old": old, "new": new}
    gw.before(turn, "edit_file", args)
    p = grepo / path
    text = p.read_text()
    i = text.find(old)
    line = text.count("\n", 0, i) + 1
    p.write_text(text[:i] + new + text[i + len(old):])
    out = f"edited {path} at line {line}: replaced 1 lines with 1"
    return out + gw.after(turn, "edit_file", args, out)


def test_delta_status_full_then_compact_then_full_again(grepo):
    gw = _gw(grepo)
    full = gw.status()
    assert full.startswith("PRISM live worklist (rebuilt every turn")       # the first one is full
    compact = gw.status()
    assert compact.startswith("PRISM live worklist (compact;") and "Next: pkg/u.py" in compact
    assert len(compact) < len(full)
    _apply(gw, grepo, 3, "pkg/u.py", "def load(path, mode):", "def fetch(path, mode):")
    after = gw.status()
    assert "1 resolved since that list" in after and "Next: pkg/v.py" in after
    shown = [gw.status() for _ in range(gw.STATUS_FULL_EVERY)]
    fulls = [i for i, x in enumerate(shown) if x.startswith("PRISM live worklist (rebuilt every turn")]
    assert len(fulls) == 1                                                  # once every STATUS_FULL_EVERY calls
    assert _gw(grepo, delta=False).status() == _gw(grepo, delta=False).status()   # off: always the full list


def test_reference_output_becomes_a_pointer_after_an_edit_and_old_notes_are_dropped(grepo):
    gw = _gw(grepo)
    hist = [{"role": "user", "tool_output": True, "tool": "prism_find_references", "args": {"symbol": "pkg.u.load"},
             "turn": 1, "content": "pkg/v.py\n  5: a = load('p', 'r')\n  6: ...\n  7: ..."},
            {"role": "user", "tool_output": True, "tool": "edit_file", "args": {}, "turn": 2,
             "content": "edited pkg/v.py at line 5: replaced 1 lines with 1\n\nPRISM gateway: 3 place(s) left (live "
                        "worklist at the end of the prompt).\n\nPRISM check: 1 earlier problem(s) fixed; 0 open."},
            {"role": "user", "tool_output": True, "tool": "edit_file", "args": {}, "turn": 3,
             "content": "edited pkg/v.py at line 6: replaced 1 lines with 1\n\nPRISM gateway: 2 place(s) left (live "
                        "worklist at the end of the prompt).\n\nPRISM check: 0 open."}]
    assert gw.compact_reference_outputs(hist)[0]["content"] == hist[0]["content"]   # no edit applied yet
    gw._applied_turns = [2, 3]
    out = gw.compact_reference_outputs(hist)
    assert out[0]["content"].startswith("(PRISM: this list of the places of `pkg.u.load` is now tracked")
    assert out[1]["content"] == "edited pkg/v.py at line 5: replaced 1 lines with 1"          # superseded notes gone
    assert out[2]["content"] == hist[2]["content"]                                             # the newest kept
    other = dict(hist[0], args={"symbol": "pkg.v.run"})
    assert gw.compact_reference_outputs([other, hist[1]])[0]["content"] == other["content"]   # not the target


def test_static_guard_hook_runs_on_applied_edits_only(grepo):
    gw = _gw(grepo)
    seen = []
    gw.static_guard = lambda path: seen.append(path) or "PRISM check after this edit (not blocking): 1 new problem(s):"
    out = _apply(gw, grepo, 1, "pkg/u.py", "def load(path, mode):", "def fetch(path, mode):")
    assert seen == ["pkg/u.py"] and out.endswith("PRISM check after this edit (not blocking): 1 new problem(s):")
    gw.before(2, "edit_file", {"path": "pkg/u.py", "old": "zzz", "new": "y"})
    gw.after(2, "edit_file", {"path": "pkg/u.py", "old": "zzz", "new": "y"}, "error: the text to replace was not found")
    assert seen == ["pkg/u.py"]
