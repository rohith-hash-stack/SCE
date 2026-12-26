"""Phase 3's hidden-dependency tasks (`harness/experiments/r4/hidden_tasks.py`, `hidden_scout.py`, and the
`rename_sites` kind of `derived_checks.py`): the answer key renames the method at PRISM's places only, and the check
fails both a place left over and a look-alike renamed."""
import os
import subprocess
import sys

from harness.experiments.r4 import derived_checks as DC
from harness.experiments.r4 import hidden_scout as HS
from harness.experiments.r4 import hidden_tasks as H

FILES = {
    "pkg/__init__.py": "",
    "pkg/conn.py": ("class Conn:\n"
                    "    def close(self):\n"
                    "        return 'conn closed'\n\n\n"
                    "class Other:\n"
                    "    def close(self):\n"
                    "        return 'other closed'\n"),
    "pkg/user.py": ("from pkg.conn import Conn, Other\n\n\n"
                    "def finish(c: Conn, o: Other):\n"
                    "    o.close()\n"
                    "    return c.close()\n\n\n"
                    "def shut(fh):\n"
                    "    fh.close()\n"),
    "pkg/svc.py": ("from pkg.conn import Conn\n\n\n"
                   "class Service:\n"
                   "    def __init__(self):\n"
                   "        self.conn = Conn()\n\n"
                   "    def stop(self):\n"
                   "        return self.conn.close()\n"),
}


def _repo(tmp_path):
    for rel, text in FILES.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    for cmd in (["init", "-q"], ["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "s"]):
        subprocess.run(["git", "-C", str(tmp_path), *cmd], check=True)
    return str(tmp_path)


def _cand(work):
    sys.setrecursionlimit(10000)
    b, sites = HS.record_call_sites(work)
    q = next(s["target"] for s in sites if s["target"].endswith("Conn.close"))
    places = [{"file": os.path.relpath(b.symbol_table.get(s["caller"]).file, work), "line": s["line"],
               "col": s["col"], "how": "call"} for s in sites if s["target"] == q]
    return {"qname": q, "file": "pkg/conn.py", "leaf": "close", "kind": "method", "lines": [2, 3], "places": places,
            "files": sorted({p["file"] for p in places}), "test_files": []}


def test_prism_places_are_the_typed_calls_only(tmp_path):
    work = _repo(tmp_path)
    c = _cand(work)
    got = sorted((p["file"], p["line"]) for p in c["places"])
    assert got == [("pkg/svc.py", 9), ("pkg/user.py", 6)]          # not `o.close()`, not `fh.close()`


def test_gold_renames_the_places_and_leaves_lookalikes(tmp_path):
    work = _repo(tmp_path)
    c = _cand(work)
    gold = H.gold_sites(work, c, "close_impl")
    assert "def close_impl(self):\n        return 'conn closed'" in gold["pkg/conn.py"]
    assert "class Other:\n    def close(self):" in gold["pkg/conn.py"]
    assert "o.close()\n    return c.close_impl()" in gold["pkg/user.py"] and "fh.close()" in gold["pkg/user.py"]
    assert "self.conn.close_impl()" in gold["pkg/svc.py"]


def test_rename_sites_check(tmp_path):
    work = _repo(tmp_path)
    c = _cand(work)
    derived = {"kind": "rename_sites", "file": "pkg/conn.py", "qualname": "Conn.close", "old": "close",
               "new": "close_impl"}
    start = {f: open(os.path.join(work, f)).read() for f in FILES}
    gold = H.gold_sites(work, c, "close_impl")
    for f, t in gold.items():
        open(os.path.join(work, f), "w").write(t)
    derived["baseline"] = DC.measure(derived, work)["counts"]
    assert DC.check(derived, work)["ok"]
    # a place left over
    open(os.path.join(work, "pkg/svc.py"), "w").write(start["pkg/svc.py"])
    chk = DC.check(derived, work)
    assert not chk["ok"] and chk["remaining"] == 1 and "still use the old name" in chk["problems"][0]
    open(os.path.join(work, "pkg/svc.py"), "w").write(gold["pkg/svc.py"])
    # a look-alike renamed as well (the grep-and-replace change)
    open(os.path.join(work, "pkg/user.py"), "w").write(gold["pkg/user.py"].replace("o.close()", "o.close_impl()"))
    chk = DC.check(derived, work)
    assert not chk["ok"] and "belong to other objects" in chk["problems"][0]
    # a place renamed and a look-alike renamed in the same scope still fails: receivers differ
    open(os.path.join(work, "pkg/user.py"), "w").write(
        start["pkg/user.py"].replace("o.close()", "o.close_impl()"))
    assert not DC.check(derived, work)["ok"]


def test_scoped_uses_keys():
    text = ("class A:\n    def close(self):\n        self.f.close()\n\n\n"
            "def g(c):\n    c.close()\n    c.close()\n    close()\n    h(close=1)\n")
    assert DC.scoped_uses(text, "close") == {"A|<def>": 1, "A.close|self.f": 1, "g|c": 2, "g|<name>": 1,
                                             "g|<keyword>": 1}


def test_property_setter_is_not_a_candidate(tmp_path):
    (tmp_path / "m.py").write_text("class A:\n    @property\n    def v(self):\n        return 1\n\n"
                                   "    @v.setter\n    def v(self, x):\n        pass\n")
    c = {"file": "m.py", "qname": "m.A.v", "leaf": "v"}
    assert H.def_position(str(tmp_path), c) is None


def test_phase3_selection_rule():
    from harness.experiments.r4 import phase3_tasks as P

    def t(i, repo, gp, look):
        return {"id": f"p3-hidden-{i:02d}", "repo": repo, "anchor_qname": f"m.C.f{i}",
                "hidden": {"grep_precision": gp, "lookalikes": look}}
    pool = [t(1, "a", 0.1, 5), t(2, "a", 0.05, 9), t(3, "b", 0.2, 1), t(4, "c", 0.2, 7), t(5, "d", 0.3, 1),
            t(6, "a", 0.4, 1), t(7, "b", 0.5, 1), t(8, "a", 0.6, 1)]
    poc, conf = P.select(pool)
    assert [x["id"] for x in poc] == ["p3-hidden-02", "p3-hidden-04", "p3-hidden-03", "p3-hidden-05"]
    assert conf[:4] == poc
    assert sum(1 for x in conf if x["repo"] == "a") == 3          # fewer than 12 qualify at 2 per repository


def test_find_references_is_the_language_servers_reading(tmp_path):
    from harness.experiments.r3.lsp_tools import LspReferences
    work = _repo(tmp_path)
    lsp = LspReferences(work)
    out = lsp.find_references("Conn.close")
    assert out.splitlines()[0].startswith("`pkg.conn.Conn.close` (function, pkg/conn.py:2): 3 reference(s)")
    assert "pkg/svc.py:9:26: return self.conn.close()" in out and "pkg/user.py:6:14: return c.close()" in out
    assert "o.close()" not in out and "fh.close()" not in out
    assert "matches 2 definitions" in lsp.find_references("close")
    assert lsp.find_references("pkg/user.py:6") == out                  # a use's line resolves to the method
    assert lsp.find_references("pkg/conn.py:2") == out                  # so does the definition's


def test_find_references_reads_the_edited_tree(tmp_path):
    from harness.experiments.r3.lsp_tools import LspReferences
    work = _repo(tmp_path)
    p = tmp_path / "pkg" / "svc.py"
    p.write_text(p.read_text().replace("return self.conn.close()", "return None"))
    assert "svc.py" not in LspReferences(work).find_references("Conn.close")


def test_jedi_agreement_on_the_fixture(tmp_path):
    work = _repo(tmp_path)
    c = _cand(work)
    c["lines"] = [2, 3]
    assert H.jedi_agreement(work, c)["agree"]
    c["places"] = c["places"][:1]
    r = H.jedi_agreement(work, c)
    assert not r["agree"] and r["jedi_only"]


def test_phase3_arm_tools():
    from harness.experiments.r3 import loop

    def names(v):
        return [t["function"]["name"] for t in loop.native_tools(v)]
    b, p, o = names("BASELINE_LSP"), names("PRISM_LSP"), names("PRISM_ONLY")
    assert {"find_references", "semantic_search", "ast_search", "run_shell", "grep", "read_file"} <= set(b)
    assert not any(n.startswith("prism_") for n in b) and "related_code" not in b
    assert "prism_find_references" in p and "find_references" not in p and {"grep", "read_file"} <= set(p)
    assert not {"semantic_search", "ast_search", "run_shell"} & set(p)
    assert "prism_find_references" in o and not {"grep", "read_file", "find_references", "run_shell"} & set(o)
    assert "prism_find_references" not in names("PRISM")             # Phase 2's PRISM arm unchanged
    assert "find_references" not in names("BASELINE")


def test_large_fanout_scout_reads_prism_sites_and_exports(tmp_path):
    """A function used through imports, `__all__`, calls and a subclass's base: every place from PRISM's own graph
    (call sites on the edges), import columns exact, the `__all__` string a place."""
    files = {"pkg/__init__.py": "from .core import make_conn\n\n__all__ = [\"make_conn\"]\n",
             "pkg/core.py": "def make_conn(url):\n    return url\n\n\ndef again():\n    return make_conn(1)\n",
             "pkg/a.py": "from pkg.core import make_conn\n\n\ndef f():\n    make_conn(2)\n    return make_conn(3)\n",
             "pkg/b.py": "from pkg import core\n\n\ndef g():\n    return core.make_conn(4)\n"}
    for p, t in files.items():
        (tmp_path / p).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / p).write_text(t)
    for cmd in (["init", "-q"], ["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "s"]):
        subprocess.run(["git", "-C", str(tmp_path), *cmd], check=True)
    HS.MIN_PLACES, HS.MAX_PLACES, HS.MIN_FILES, HS.KINDS = 2, 30, 2, ("function",)
    try:
        rep = HS.scout("t", str(tmp_path), "HEAD")
    finally:
        HS.MIN_PLACES, HS.MAX_PLACES, HS.MIN_FILES, HS.KINDS = 2, 12, 2, ("method",)
    c = next(x for x in rep["candidates"] if x["leaf"] == "make_conn")
    got = sorted((p["file"], p["line"], p["col"], p["how"]) for p in c["places"])
    assert got == [("pkg/__init__.py", 1, 18, "import"), ("pkg/__init__.py", 3, 12, "string"),
                   ("pkg/a.py", 1, 21, "import"), ("pkg/a.py", 5, 4, "call"), ("pkg/a.py", 6, 11, "call"),
                   ("pkg/b.py", 5, 16, "call"), ("pkg/core.py", 6, 11, "call")]
    work = str(tmp_path)
    gold = H.gold_sites(work, c, "build_conn")
    assert gold["pkg/__init__.py"] == "from .core import build_conn\n\n__all__ = [\"build_conn\"]\n"
    assert "return core.build_conn(4)" in gold["pkg/b.py"] and "def build_conn(url):" in gold["pkg/core.py"]
    assert H.jedi_agreement(work, c)["agree"]


def test_check_ignores_the_generated_test(tmp_path):
    """The generated hidden test names the old method in a string; a run never has that file and the scorer applies
    it before the check, so the check ignores it (both the done gate's tree and the scorer's tree pass the gold)."""
    work = _repo(tmp_path)
    c = _cand(work)
    derived = {"kind": "rename_sites", "file": "pkg/conn.py", "qualname": "Conn.close", "old": "close",
               "new": "close_impl", "ignore": ["tests/test_phase3_rename_close.py"]}
    for f, t in H.gold_sites(work, c, "close_impl").items():
        open(os.path.join(work, f), "w").write(t)
    derived["baseline"] = DC.measure(derived, work)["counts"]
    assert DC.check(derived, work)["ok"]                                       # the done gate's tree
    os.makedirs(os.path.join(work, "tests"), exist_ok=True)
    open(os.path.join(work, "tests/test_phase3_rename_close.py"), "w").write(
        "def test_x():\n    assert not hasattr(object, \"close\")\n")
    assert DC.check(derived, work)["ok"]                                       # the scorer's tree


def test_find_references_bad_position_is_a_tool_error_not_a_crash(tmp_path):
    """V3 Stage B shard 1: the agent sent `path:68:0`; column 0 became jedi column -1 and jedi's ValueError crashed the
    run. Any position outside the file (line < 1 or past the end, column < 1 or past the line's end) is now the tool's
    ordinary bad-position error (`LspError`, shown to the agent as `error: ...`)."""
    import pytest
    from harness.experiments.r3.lsp_tools import LspError, LspReferences
    lsp = LspReferences(_repo(tmp_path))
    width = len((tmp_path / "pkg" / "conn.py").read_text().splitlines()[1])
    for pos, msg in [("pkg/conn.py:2:0", f"pkg/conn.py:2 has columns 1-{width + 1}"),
                     (f"pkg/conn.py:2:{width + 2}", f"pkg/conn.py:2 has columns 1-{width + 1}"),
                     ("pkg/conn.py:0", "pkg/conn.py has"), ("pkg/conn.py:999:1", "pkg/conn.py has")]:
        with pytest.raises(LspError, match=msg):
            lsp.find_references(pos)
    assert lsp.find_references("pkg/conn.py:2:9").startswith("`pkg.conn.Conn.close`")   # a valid column still resolves


def test_jedi_position_error_is_a_tool_error(tmp_path, monkeypatch):
    """Any ValueError from jedi's position check (goto or get_references) is an LspError; through the tool layer the
    agent gets `error: ...` and the run continues."""
    import pytest
    from harness.experiments.r3 import lsp_tools as LT
    lsp = LT.LspReferences(_repo(tmp_path))

    class Bad:
        def goto(self, *a, **k):
            raise ValueError("`column` parameter (-1) is not in a valid range")
    monkeypatch.setattr(lsp, "_script", lambda path: Bad())
    with pytest.raises(LT.LspError, match="no valid position"):
        lsp.find_references("pkg/conn.py:2:1")
