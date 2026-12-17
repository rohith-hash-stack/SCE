"""Option A (docs/architecture/SINGLE_VS_MULTI_TURN_AUDIT.md; docs/architecture/OPTION_A_VERIFY.md): explicit caller-walk
caps with truncation, the no-static-path note, `prism.session` (an edit-aware index per workspace, by handle), the MCP
session tools, and lazy change-context sections."""
import json
import os
import subprocess

import pytest

from prism.cli import build_pipeline


def _git_repo(root, files: dict) -> str:
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"],
                   check=True)
    return str(root)


# ---------------------------------------------------------------- a `_scan_string`-shaped hub: callers past the cap
def _chain_files(depth: int = 10) -> dict:
    """`core.scan` called through a chain `f1 -> scan`, `f2 -> f1`, ... `f{depth} -> f{depth-1}`; a test at every
    level from 7 up, and two at level 1."""
    lines = ["def scan(s):\n    return s.strip()\n"]
    for i in range(1, depth + 1):
        lines.append(f"\n\ndef f{i}(s):\n    return {'scan' if i == 1 else f'f{i - 1}'}(s)\n")
    tests = ["from app.core import " + ", ".join(f"f{i}" for i in range(1, depth + 1)) + "\n"]
    tests.append("\n\ndef test_f1_a():\n    assert f1(' a ') == 'a'\n\n\ndef test_f1_b():\n    assert f1('b') == 'b'\n")
    for i in range(7, depth + 1):
        tests.append(f"\n\ndef test_f{i}():\n    assert f{i}(' x ') == 'x'\n")
    return {"app/__init__.py": "", "app/core.py": "".join(lines), "tests/test_core.py": "".join(tests)}


@pytest.fixture(scope="module")
def hub(tmp_path_factory):
    root = _git_repo(tmp_path_factory.mktemp("hub") / "repo", _chain_files())
    b, _ = build_pipeline(root, None, use_cache=False, tag=False)
    return b, root


def test_walk_flags_truncation_and_counts_what_lies_past_the_cap(hub):
    from prism.packer.candidate_index import upstream_callers_by_hop, walk_callers
    b, _root = hub
    w = walk_callers(b, "app.core.scan", max_hops=6, include_tests=True, count_beyond=True)
    assert set(w.hops) == {f"app.core.f{i}" for i in range(1, 7)} | {"tests.test_core.test_f1_a",
                                                                    "tests.test_core.test_f1_b"}
    assert w.truncated and w.counted
    assert w.beyond == 4 + 4 and w.beyond_tests == 4                  # f7..f10 and test_f7..test_f10
    assert w.hops == upstream_callers_by_hop(b, "app.core.scan", max_hops=6)   # the dict API is unchanged
    whole = walk_callers(b, "app.core.scan", max_hops=64, include_tests=True, count_beyond=True)
    assert not whole.truncated and whole.beyond == 0 and len(whole) == 16     # 10 functions, 6 tests
    near = walk_callers(b, "app.core.f9", max_hops=6, include_tests=True)
    assert not near.truncated                                         # f10 and test_f9/test_f10 are within 6 hops


def test_change_context_impact_says_within_n_hops_and_cut(hub):
    from prism.impact.context import ChangeContextBuilder, impact_lines, render
    b, root = hub
    ctx = ChangeContextBuilder(b, root).build("app.core.scan", budget_tokens=4000)
    imp = ctx.impact
    assert imp["transitive_callers"] == 8 and imp["max_hops"] == 6 and imp["truncated"]
    assert imp["beyond"] == 8 and imp["beyond_tests"] == 4 and imp["tests_total"] == 2
    text = "\n".join(impact_lines(imp))
    assert "8 static transitive callers within 6 hops" in text
    assert "Cut at hop 6: 8 more callers beyond it (4 of them tests)" in text and "not the total" in text
    assert "Tests that reach it within 6 hops (2)" in text
    assert "## 8. Wider impact\n8 static transitive callers within 6 hops" in render(ctx)
    small = ChangeContextBuilder(b, root).build("app.core.f9", budget_tokens=4000).impact
    assert not small["truncated"] and "Cut at hop" not in "\n".join(impact_lines(small))


def test_blast_radius_reports_its_cap(hub):
    from prism.mcp import server
    _b, root = hub
    out = server.prism_blast_radius(repo_path=root, seed_symbol="app.core.scan", include_tests=True)
    try:
        assert out["callers_total"] == 8 and out["callers_max_hops"] == 6 and out["callers_cut_at_cap"]
        assert out["callers_beyond_cap"] == 8 and out["callers_beyond_cap_tests"] == 4
    finally:
        server._cache.invalidate(root)


def test_menu_impact_line_honest_only_when_switched_on():
    from harness.experiments.r3.tools import _impact_menu_lines
    imp = {"transitive_callers": 59, "by_hop": {"1": 1, "2": 1, "3": 2, "4": 8, "5": 17, "6": 30}, "tests_total": 37,
           "max_hops": 6, "truncated": True, "beyond": 2520, "beyond_tests": 1652}
    line = _impact_menu_lines(imp)[0]
    assert line.startswith("Impact: 59 static transitive caller(s) within 6 hops (1 hop: 1, 2 hops: 1")
    assert "cut at hop 6: 2520 more caller(s) beyond it (1652 of them tests), so these counts are not the total" in line
    assert line.endswith("tests that reach it within 6 hops: 37.")


# ---------------------------------------------------------------- indirect dispatch vs genuinely dead helpers
DISPATCH = {
    "pkg/__init__.py": "from pkg.api import public_fn\n\n__all__ = ['public_fn']\n",
    "pkg/api.py": "def public_fn():\n    return 1\n",
    "pkg/dates.py": ("class Date:\n    def first_of(self, unit):\n        return getattr(self, f'_first_of_{unit}')()\n\n"
                     "    def _first_of_month(self):\n        return 1\n\n    def _helper_never_used(self):\n"
                     "        return 2\n"),
    "pkg/bag.py": "class Bag:\n    def __init__(self):\n        self.items = []\n\n    def __iter__(self):\n"
                  "        return iter(self.items)\n",
    "pkg/hooks.py": ("from functools import partial\n\nREGISTRY = []\n\n\ndef factory(x, flag=False):\n    return x\n\n\n"
                     "def configure(reg):\n    reg.append(partial(factory, flag=True))\n    return reg\n\n\n"
                     "def setup():\n    return configure(REGISTRY)\n"),
    "pkg/plugins.py": ("from pkg.registry import plugin\n\n\n@plugin('csv')\ndef load_csv(path):\n    return path\n"),
    "pkg/registry.py": "PLUGINS = {}\n\n\ndef plugin(name):\n    def wrap(fn):\n        PLUGINS[name] = fn\n"
                       "        return fn\n    return wrap\n",
    "pkg/lazy.py": ("import importlib\n\n\ndef __getattr__(name):\n    mod = importlib.import_module('pkg.api')\n"
                    "    return getattr(mod, f'_{name}')\n\n\ndef _private_unused():\n    return 3\n\n\n"
                    "def dead_helper():\n    return 4\n"),
    "tests/test_hooks.py": "from pkg.hooks import setup\n\n\ndef test_setup():\n    assert setup()\n",
}


@pytest.fixture(scope="module")
def dispatch(tmp_path_factory):
    root = _git_repo(tmp_path_factory.mktemp("dispatch") / "repo", DISPATCH)
    b, _ = build_pipeline(root, None, use_cache=False, tag=False)
    return b, root


@pytest.mark.parametrize("qname,kind", [
    ("pkg.dates.Date._first_of_month", "dynamic_name"),      # getattr(self, f"_first_of_{unit}")
    ("pkg.bag.Bag.__iter__", "protocol"),
    ("pkg.hooks.factory", "value"),                           # partial(factory, ...)
    ("pkg.plugins.load_csv", "decorated"),
    ("pkg.registry.plugin", "decorator_use"),
    ("pkg.api.public_fn", "exported"),
])
def test_indirect_cues(dispatch, qname, kind):
    from prism.impact.reachability import indirect_cues
    b, root = dispatch
    assert kind in [c.kind for c in indirect_cues(b, root, qname)], qname


@pytest.mark.parametrize("qname", ["pkg.lazy.dead_helper", "pkg.lazy._private_unused",
                                   "pkg.dates.Date._helper_never_used"])
def test_dead_helpers_get_no_cue(dispatch, qname):
    """No crying wolf: a generic `getattr(mod, f"_{name}")` (2 fixed characters) does not mark every private name,
    and a `_first_of_` lookup does not mark another private method."""
    from prism.impact.context import ChangeContextBuilder, impact_lines
    from prism.impact.reachability import indirect_cues
    b, root = dispatch
    assert indirect_cues(b, root, qname) == []
    text = "\n".join(impact_lines(ChangeContextBuilder(b, root).build(qname).impact))
    assert text.startswith("0 static callers") and "likely unused" in text


def test_zero_static_callers_note_names_the_cue(dispatch):
    from prism.impact.context import ChangeContextBuilder, impact_lines
    b, root = dispatch
    text = "\n".join(impact_lines(ChangeContextBuilder(b, root).build("pkg.dates.Date._first_of_month").impact))
    assert text.startswith("0 static callers") and "may run indirectly" in text
    assert "_first_of_{unit}" in text and "likely unused" not in text


def test_value_uses_join_the_walk_apart_from_static_callers(dispatch):
    from prism.packer.candidate_index import walk_callers
    b, _root = dispatch
    w = walk_callers(b, "pkg.hooks.factory", max_hops=6, include_tests=True, indirect=True)
    assert w.hops == {}                                                # no static caller
    assert w.indirect == {"pkg.hooks.configure": 1, "pkg.hooks.setup": 2, "tests.test_hooks.test_setup": 3}
    plain = walk_callers(b, "pkg.hooks.factory", max_hops=6, include_tests=True)
    assert plain.indirect == {}


# ---------------------------------------------------------------- prism.session
BASE = {"lib/__init__.py": "", "lib/core.py": "def price(x):\n    return x * 2\n",
        "lib/use.py": "from lib.core import price\n\n\ndef total(xs):\n    return sum(price(x) for x in xs)\n"}


def test_sessions_on_two_workspaces_never_collide_or_touch_globals(tmp_path, monkeypatch):
    import prism.traversal._cache_keys as ck
    from prism.mcp import server
    from prism.session import SessionRegistry, UnknownSessionError
    a = _git_repo(tmp_path / "a", BASE)
    b = _git_repo(tmp_path / "b", {**BASE, "lib/core.py": "def price(x, rate=1):\n    return x * rate\n"})
    monkeypatch.setattr(ck, "evict_derived_caches", lambda: pytest.fail("a session evicted the process's caches"))
    before = dict(server._cache._entries)
    reg = SessionRegistry()
    sa, sb = reg.open(a), reg.open(b)
    try:
        assert sa != sb and reg.get(sa).workspace == a and reg.get(sb).workspace == b
        ca, cb = reg.get(sa).context(), reg.get(sb).context()
        assert ca.builder is not cb.builder and ca.repo_root != cb.repo_root
        b_builder = cb.builder
        (tmp_path / "a" / "lib" / "more.py").write_text("from lib.core import price\n\n\ndef again():\n"
                                                        "    return price(3)\n")
        rep = reg.get(sa).notify_edit(["lib/more.py"])
        assert rep.changed == ["lib/more.py"] and rep.rebuilt
        assert reg.get(sa).context().builder is not ca.builder         # A moved on
        assert reg.get(sb).context().builder is b_builder              # B did not
        assert "lib.more.again" in reg.get(sa).builder.symbol_table
        assert "lib.more.again" not in reg.get(sb).builder.symbol_table
        assert server._cache._entries == before                        # the server's snapshot cache untouched
        assert reg.close(sa) and not reg.close(sa)
        with pytest.raises(UnknownSessionError):
            reg.get(sa)
        assert reg.get(sb).context().builder is b_builder               # closing A leaves B as it was
    finally:
        for sid in reg.ids():
            reg.close(sid)
    assert not os.path.exists(str(tmp_path / "a") + "-shadow")


def test_registry_closes_least_recently_used(tmp_path):
    from prism.session import SessionRegistry
    ws = _git_repo(tmp_path / "w", BASE)
    reg = SessionRegistry(max_sessions=2)
    s1, s2 = reg.open(ws), reg.open(ws)
    reg.get(s1)                                                        # s1 used last: s2 goes
    s3 = reg.open(ws)
    try:
        assert set(reg.ids()) == {s1, s3}
    finally:
        for sid in reg.ids():
            reg.close(sid)


def test_session_on_a_plain_directory(tmp_path):
    from prism.session import Session
    ws = tmp_path / "plain"
    for rel, text in BASE.items():
        (ws / rel).parent.mkdir(parents=True, exist_ok=True)
        (ws / rel).write_text(text)
    s = Session.open(str(ws))
    try:
        assert not s.index.git and "lib.core.price" in s.builder.symbol_table
        (ws / "lib" / "core.py").write_text("def price(x, y):\n    return x * y\n")
        rep = s.notify_edit(["lib/core.py"])
        assert rep.rebuilt and "lib/core.py" in rep.notes                # `total` now calls it with too few
        assert "price" in rep.notes["lib/core.py"]
        with pytest.raises(ValueError):
            s.notify_edit(["../outside.py"])
    finally:
        s.close()
    assert not os.path.exists(s.root)


def test_tool_layer_uses_a_session_not_the_server_cache(tmp_path):
    from harness.experiments.r3.tools import ToolLayer
    from harness.experiments.r3.working_index import WorkingIndex
    from prism.mcp import server
    from prism.session import SESSIONS
    ws = _git_repo(tmp_path / "w", BASE)
    wi = WorkingIndex(ws, str(tmp_path / "shadow"), incremental=True, lazy_tags=True)
    before = dict(server._cache._entries)
    layer = ToolLayer(wi, lazy_install=True)
    layer.menu = True
    try:
        out = layer.call("prism_change_context", symbol="lib.core.price")
        assert "lib.use.total" in out and layer._sid in SESSIONS.ids()
        assert server._cache._entries == before
    finally:
        layer.close()
        wi.close()
    assert layer._sid is None


# ---------------------------------------------------------------- the MCP edit-refresh flow
def test_mcp_session_flow_follows_edits_and_reports_the_guardrail(tmp_path):
    from mcp.shared.exceptions import MCPError
    from prism.mcp import server
    ws = _git_repo(tmp_path / "w", BASE)
    opened = server.prism_session_open(repo_path=ws, auto_refresh=False)
    sid = opened["session_id"]
    try:
        assert opened["workspace"] == ws and opened["files"] >= 3

        def callers():
            out = server.prism_change_context(repo_path=ws, symbol="lib.core.price", format="json", session_id=sid)
            return sorted(out["callers"])
        assert callers() == ["lib.use.total"]
        (tmp_path / "w" / "lib" / "more.py").write_text(
            "from lib.core import price\nfrom lib.core import no_such_name\n\n\ndef again():\n    return price(1, 2)\n")
        assert callers() == ["lib.use.total"]                          # auto_refresh off: not seen until told
        rep = server.prism_session_refresh(session_id=sid, paths=["lib/more.py"])
        assert rep["changed"] == ["lib/more.py"] and rep["rebuilt"]
        note = rep["notes"]["lib/more.py"]
        assert "no_such_name" in note and "price(1, 2)" in note         # the broken import, the call that cannot bind
        assert callers() == ["lib.more.again", "lib.use.total"]
        with pytest.raises(MCPError):
            server.prism_session_refresh(session_id=sid, paths=["/etc/passwd"])
        with pytest.raises(MCPError):
            server.prism_change_context(repo_path=str(tmp_path), symbol="lib.core.price", session_id=sid)
    finally:
        assert server.prism_session_close(session_id=sid) == {"closed": True}
    with pytest.raises(MCPError) as exc:
        server.prism_change_context(repo_path=ws, symbol="lib.core.price", session_id=sid)
    assert exc.value.error.code == -32004


def test_mcp_session_auto_refresh(tmp_path):
    from prism.mcp import server
    ws = _git_repo(tmp_path / "w", BASE)
    sid = server.prism_session_open(repo_path=ws)["session_id"]
    try:
        (tmp_path / "w" / "lib" / "more.py").write_text("from lib.core import price\n\n\ndef again():\n"
                                                        "    return price(1)\n")
        out = server.prism_blast_radius(repo_path=ws, seed_symbol="lib.core.price", session_id=sid)
        assert {c["symbol"] for c in out["callers"]} == {"lib.use.total", "lib.more.again"}
    finally:
        server.prism_session_close(session_id=sid)


# ---------------------------------------------------------------- lazy change-context sections
def test_sections_compute_only_what_is_asked(hub, monkeypatch):
    import prism.impact.context as ic
    b, root = hub
    full = ic.ChangeContextBuilder(b, root).build("app.core.f3", budget_tokens=4000)
    monkeypatch.setattr(ic, "GroupIndex", lambda *a, **k: pytest.fail("groups computed for an unrequested section"))
    monkeypatch.setattr(ic, "caller_excerpt", lambda *a, **k: pytest.fail("callers' code computed"))
    lean = ic.ChangeContextBuilder(b, root).build("app.core.f3", budget_tokens=4000,
                                                  sections=["anchor", "callers", "references", "impact"])
    assert lean.codebase == {} and lean.siblings == [] and lean.caller_code == [] and lean.callees == []
    for k in ("anchor", "file", "lines", "anchor_code", "anchor_digest", "impact", "references",
              "references_total", "anchor_block_note"):
        assert getattr(lean, k) == getattr(full, k), k
    assert [r.caller for r in lean.callers] == [r.caller for r in full.callers]
    assert "## 1. Codebase" not in ic.render(lean) and "## 3. Anchor" in ic.render(lean)
    with pytest.raises(ValueError):
        ic.ChangeContextBuilder(b, root).build("app.core.f3", sections=["nonsense"])


def test_mcp_change_context_sections_and_builder_reuse(hub):
    from mcp.shared.exceptions import MCPError
    from prism.mcp import server
    _b, root = hub
    try:
        out = server.prism_change_context(repo_path=root, symbol="app.core.f3", format="json",
                                          sections=["anchor", "impact"])
        d = json.loads(out["context"])
        assert d["impact"]["transitive_callers"] and d["callers"] == [] and d["codebase"] == {}
        ctx = server._cache.get_or_index(root)
        first = ctx.services["change_context"]
        server.prism_change_context(repo_path=root, symbol="app.core.f2", format="json", sections=["anchor"])
        assert ctx.services["change_context"] is first                 # reused across calls on one index
        with pytest.raises(MCPError):
            server.prism_change_context(repo_path=root, symbol="app.core.f3", sections=["bogus"])
    finally:
        server._cache.invalidate(root)


def test_forward_slice_reports_its_total_and_what_lies_past_its_radius(tmp_path):
    from prism.slicer.bidirectional import forward_slice
    files = {"m/__init__.py": "", "m/model.py": "class User:\n    name: str\n",
             "m/read.py": "from m.model import User\n\n\ndef show(u: User):\n    return u.name\n\n\n"
                          + "".join(f"def r{i}(u):\n    return {'show' if i == 1 else f'r{i - 1}'}(u)\n\n\n"
                                    for i in range(1, 8))}
    root = _git_repo(tmp_path / "f", files)
    b, _ = build_pipeline(root, None, use_cache=False, tag=False)
    sl = forward_slice(b, root, "m.model.User", limit=1, d_max=3.0)
    assert len(sl.items) == 1 and sl.total == 2 and sl.d_max == 3.0   # show and r1 within the radius
    assert sl.beyond == 6                                              # r2..r7 past it
