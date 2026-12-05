"""R2: PRISM's three discovery categories carried through the gateway (`uncertainty=True`, harness version 2's gateway
arms): resolved places (counted, as before), possible references (listed with their reason, never counted, never
declared resolved) and known discovery limits; completion logic unchanged (`docs/R1_R7_IMPLEMENTATION.md`, R2)."""
import os
import subprocess

import pytest

from prism.gateway import Gateway
from tests.test_prism_gateway import PROMPT, repo  # noqa: F401  (the fixture)

LIMIT = {"kind": "unresolved_base", "class": "pkg.a.Server", "base": "Mixin",
         "text": "class `pkg.a.Server` inherits from `Mixin`, which PRISM could not resolve"}


def _refs_with(possible=(), limits=(), reason=None):
    def refs(sym):
        if sym not in ("pkg/a.py:1", "pkg.a.Server"):
            raise KeyError(sym)
        rows = {("pkg/a.py", 1, 6): ("definition", "pkg.a"), ("pkg/a.py", 6, 11): ("call", "pkg.a.make"),
                ("pkg/b.py", 1, 18): ("import", "<module>"), ("pkg/b.py", 5, 8): ("call", "pkg.b.run")}
        poss = {(f, ln, 0): ("possible", "w") for f, ln in possible}
        reasons = {(f, ln): reason for f, ln in possible} if reason else {}
        return {"target": "pkg.a.Server", "leaf": "Server", "rows": rows, "possible": poss,
                "possible_reasons": reasons, "limits": list(limits)}
    return refs


def _edit(gw, root, turn, path, old, new):
    args = {"path": path, "old": old, "new": new}
    d = gw.before(turn, "edit_file", args)
    assert not d.block
    p = root / path
    p.write_text(p.read_text().replace(old, new, 1))
    return gw.after(turn, "edit_file", args, f"edited {path} at line 1: replaced 1 lines with 1")


def _finish_rename(gw, root):
    out = ""
    for path, old, new in (("pkg/a.py", "class Server:", "class ServerImpl:"),
                           ("pkg/a.py", "return Server()", "return ServerImpl()"),
                           ("pkg/b.py", "import Server", "import ServerImpl"),
                           ("pkg/b.py", "s = Server()", "s = ServerImpl()")):
        out = _edit(gw, root, 1, path, old, new)
    return out


def test_possible_references_are_listed_not_counted(repo):  # noqa: F811
    gw = Gateway(str(repo), PROMPT, _refs_with([("pkg/c.py", 6)], [LIMIT], "an unresolved base"), uncertainty=True)
    assert gw.places_total == 4 and len(gw.pending()) == 4                    # possible never becomes a place
    out = _edit(gw, repo, 1, "pkg/a.py", "class Server:", "class ServerImpl:")
    assert "3 of 4 resolved place(s)" in out
    assert "1 possible reference(s) PRISM could not confirm (not counted above" in out
    assert "pkg/c.py:6:" in out and "[an unresolved base]" in out
    assert "Known discovery limit: class `pkg.a.Server` inherits from `Mixin`" in out
    iv = gw.interventions[-1]
    assert iv["type"] == "worklist" and iv["possible_open"] == 1 and iv["limits"] == 1


def test_zero_resolved_places_is_not_complete_discovery(repo):  # noqa: F811
    gw = Gateway(str(repo), PROMPT, _refs_with([("pkg/c.py", 6)]), uncertainty=True)
    out = _finish_rename(gw, repo)
    assert "0 of 4 resolved place(s)" in out and "1 possible reference(s)" in out
    assert "[receiver type unknown; matched by name]" in out                 # the default reason


def test_no_uncertainty_still_says_resolved_only(repo):  # noqa: F811
    gw = Gateway(str(repo), PROMPT, _refs_with(), uncertainty=True)
    out = _finish_rename(gw, repo)
    assert "0 of 4 resolved place(s)" in out and "not a proof that nothing else uses it" in out


def test_completion_logic_unchanged_by_possible_references(repo):  # noqa: F811
    gw = Gateway(str(repo), PROMPT, _refs_with([("pkg/c.py", 6)], [LIMIT]), uncertainty=True)
    _finish_rename(gw, repo)
    assert not gw.before(9, "done", {"summary": "x"}).block                  # places done: done passes, as before


def test_done_block_reports_uncertainty_alongside_pending_places(repo):  # noqa: F811
    gw = Gateway(str(repo), PROMPT, _refs_with([("pkg/c.py", 6)]), uncertainty=True)
    d = gw.before(9, "done", {"summary": "x"})
    assert d.block and "4 of 4 resolved place(s)" in d.message and "1 possible reference(s)" in d.message


def test_editing_a_possible_line_marks_it_changed_not_resolved(repo):  # noqa: F811
    gw = Gateway(str(repo), PROMPT, _refs_with([("pkg/c.py", 6)]), uncertainty=True)
    out = _edit(gw, repo, 1, "pkg/c.py", "return o.Server", "return o.ServerImpl")
    assert "1 possible reference(s)" in out and "1 changed by your edits" in out and "; changed]" in out


def test_listing_is_capped_and_ranked(repo):  # noqa: F811
    poss = [("tests/test_x.py", i) for i in range(1, 6)] + [("pkg/z.py", i) for i in range(1, 6)]
    gw = Gateway(str(repo), PROMPT, _refs_with(poss), uncertainty=True)
    out = _edit(gw, repo, 1, "pkg/a.py", "class Server:", "class ServerImpl:")
    listed = [ln for ln in out.splitlines() if ln.startswith("  pkg/z.py") or ln.startswith("  tests/")]
    assert len(listed) == 8 and listed[0].startswith("  pkg/z.py") and "... and 2 more" in out


def test_without_uncertainty_the_wording_is_the_breadth_studys(repo):  # noqa: F811
    gw = Gateway(str(repo), PROMPT, _refs_with([("pkg/c.py", 6)], [LIMIT]))
    out = _edit(gw, repo, 1, "pkg/a.py", "class Server:", "class ServerImpl:")
    assert "3 of 4 place(s)" in out and "resolved" not in out and "possible" not in out
    assert "possible_open" not in gw.interventions[-1]


# ---------------------------------------------------------------------------------------------- on a real index
FILES = {
    "pkg/__init__.py": "",
    "pkg/conn.py": "class Conn:\n    def close(self):\n        return 1\n",
    "pkg/user.py": "def shut(fh):\n    return fh.close()\n",
    "pkg/limit.py": ("class Base(NotDefinedAnywhere):\n    def ping(self):\n        return 1\n\n\n"
                     "class Leaf(Base):\n    def go(self):\n        return self.ping()\n"),
}


class _Env:
    def run_test(self, rel, ids=None):
        return {}


@pytest.fixture()
def layer(tmp_path):
    from harness.experiments.r3.shared_tools import SharedTools
    from harness.experiments.r3.tools import ToolLayer
    from harness.experiments.r3.working_index import WorkingIndex
    work = str(tmp_path / "work")
    for p, text in FILES.items():
        os.makedirs(os.path.dirname(os.path.join(work, p)), exist_ok=True)
        open(os.path.join(work, p), "w").write(text)
    for cmd in (["init", "-q"], ["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"]):
        subprocess.run(["git", *cmd], cwd=work, check=True)
    wi = WorkingIndex(work, str(tmp_path / "shadow"))
    lay = ToolLayer(wi, shared=SharedTools(work, _Env(), []))
    yield lay
    lay.close()
    wi.close()


def test_reference_places_carries_reasons_and_limits(layer):
    d = layer.reference_places("pkg.conn.Conn.close")
    assert ("pkg/user.py", 2) in d["possible_reasons"]
    assert d["possible_reasons"][("pkg/user.py", 2)] == "receiver type unknown; matched by name"
    assert d["limits"] == []
    d2 = layer.reference_places("pkg.limit.Base.ping")
    assert [lim["base"] for lim in d2["limits"]] == ["NotDefinedAnywhere"]
    text = layer.call("prism_find_references", symbol="pkg.limit.Base.ping")
    assert "Discovery limit: class `pkg.limit.Base` inherits from `NotDefinedAnywhere`" in text
