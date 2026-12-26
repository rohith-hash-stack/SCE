"""§16.20: PRISM_GW_U's Phase B v2 gateway fixes (`ugateway.UGateway(fixes=True)`): start-tree definitions only, the
blocked-`done` cap, pre-edit lookups for whitespace-fixed edits, no static-guard note on scratch tests. No GPU."""
import subprocess

import pytest

from harness.experiments.r4.noanchor.ugateway import DONE_BLOCK_CAP, UGateway
from tests.test_noanchor_arms import A_SRC, B_SRC, _edit, _refs, _refs_in


@pytest.fixture
def grepo(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "a.py").write_text(A_SRC)
    (tmp_path / "pkg" / "b.py").write_text(B_SRC)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


def _types(gw):
    return [e["type"] for e in gw.events]


def _changes(gw):
    return [(e["qual"], e["family"], e["status"]) for e in gw.events if e["type"] == "def_change"]


# (a) a helper in a file the run created
def test_removing_a_definition_from_a_created_file_commits_nothing(grepo):
    gw = UGateway(str(grepo), _refs_in(grepo), fixes=True)
    src = "def helper():\n    return 1\n\n\ndef use():\n    return helper()\n"
    _edit(gw, grepo, 1, "pkg/c.py", "", src)
    e = _edit(gw, grepo, 2, "pkg/c.py", "def helper():\n    return 1\n\n\n", "")
    assert gw.targets == [] and "PRISM now tracks" not in e
    assert _changes(gw) == [("helper", "delete", "not_in_start")]
    assert not gw.before(3, "done", {}).block


def test_legacy_gateway_still_commits_it(grepo):
    """Without `fixes` the gateway is unchanged (smoke 1 replays): the same edit is classified and looked up."""
    gw = UGateway(str(grepo), _refs_in(grepo))
    _edit(gw, grepo, 1, "pkg/c.py", "", "def helper():\n    return 1\n")
    _edit(gw, grepo, 2, "pkg/c.py", "def helper():\n    return 1\n", "x = 1\n")
    assert _changes(gw) == [("helper", "delete", "unresolved")] and "target_unresolved" in _types(gw)


# (b) a temporary helper added to an existing file
@pytest.mark.parametrize("from_git", [False, True])
def test_removing_a_temporary_helper_of_an_existing_file_commits_nothing(grepo, from_git):
    start = {"pkg/a.py": A_SRC, "pkg/b.py": B_SRC}
    gw = UGateway(str(grepo), _refs_in(grepo), fixes=True, start_text=start.get if from_git else None)
    _edit(gw, grepo, 1, "pkg/a.py", "def make(a, b):", "def tmp_helper():\n    return 2\n\n\ndef make(a, b):")
    e = _edit(gw, grepo, 2, "pkg/a.py", "def tmp_helper():\n    return 2\n\n\n", "")
    assert gw.targets == [] and "PRISM now tracks" not in e
    assert _changes(gw) == [("tmp_helper", "delete", "not_in_start")]


# (c) a real start-tree definition: still committed, still blocks done
def test_deleting_a_start_tree_definition_still_commits_and_blocks(grepo):
    gw = UGateway(str(grepo), _refs_in(grepo), fixes=True)
    e = _edit(gw, grepo, 1, "pkg/a.py", "class Server:\n    pass\n\n\n", "")
    assert "this edit removes `pkg.a.Server`" in e and gw.targets[0]["family"] == "delete"
    assert gw.before(2, "done", {}).block


# (d) the blocked-done cap, and its reset on an applied edit
def test_blocked_done_cap_lets_the_next_done_through(grepo):
    gw = UGateway(str(grepo), _refs_in(grepo), fixes=True)
    _edit(gw, grepo, 1, "pkg/a.py", "class Server:\n    pass\n\n\n", "")
    msgs = [gw.before(t, "done", {"summary": "x"}) for t in range(2, 2 + DONE_BLOCK_CAP)]
    assert all(d.block for d in msgs) and "will not block done again" in msgs[-1].message
    assert "will not block done again" not in msgs[0].message
    d = gw.before(9, "done", {"summary": "x"})
    assert not d.block and "blocked_done_cap" in _types(gw)


def test_an_applied_edit_resets_the_blocked_done_count(grepo):
    gw = UGateway(str(grepo), _refs_in(grepo), fixes=True)
    _edit(gw, grepo, 1, "pkg/a.py", "class Server:\n    pass\n\n\n", "")
    assert gw.before(2, "done", {}).block and gw.before(3, "done", {}).block
    _edit(gw, grepo, 4, "pkg/b.py", "s = Server()", "s = None")              # progress: one place fixed
    assert gw.done_blocks == 0
    assert all(gw.before(t, "done", {}).block for t in (5, 6, 7))          # three fresh blocks again
    assert not gw.before(8, "done", {}).block


def test_legacy_gateway_never_caps(grepo):
    gw = UGateway(str(grepo), _refs_in(grepo))
    _edit(gw, grepo, 1, "pkg/a.py", "class Server:\n    pass\n\n\n", "")
    assert all(gw.before(t, "done", {}).block for t in range(2, 12))


# (e) a whitespace-fixed delete is looked up on the pre-edit index
class Index:
    """A fake PRISM index: `refs` answers from the text it last indexed; the static guard re-indexes (as
    `layer.static_check` does through `session.notify_edit`)."""

    def __init__(self, root):
        self.root, self.snap = root, (root / "pkg" / "a.py").read_text()

    def refs(self, sym):
        if sym.startswith("pkg/a.py:"):
            lines = self.snap.splitlines()
            n = int(sym.split(":")[1])
            line = lines[n - 1] if 0 < n <= len(lines) else ""
            sym = "pkg.a.Server" if "class Server" in line else "pkg.a.make" if "def make" in line else sym
        if sym == "pkg.a.Server" and "class Server" not in self.snap:
            raise KeyError(sym)                                   # gone from the (re-)indexed file
        return _refs(sym)

    def guard(self, path):
        self.snap = (self.root / "pkg" / "a.py").read_text()
        return ""


def _whitespace_delete(gw, root):
    args = {"path": "pkg/a.py", "old": "  class Server:\n      pass\n\n\n", "new": ""}   # indentation off
    assert not gw.before(1, "edit_file", args).block
    p = root / "pkg" / "a.py"
    p.write_text(p.read_text().replace("class Server:\n    pass\n\n\n", ""))   # the harness's whitespace fix
    return gw.after(1, "edit_file", args, "edited pkg/a.py at line 1: replaced 1 lines with 0. Your `old` matched")


def test_whitespace_fixed_delete_is_resolved_before_the_reindex(grepo):
    ix = Index(grepo)
    gw = UGateway(str(grepo), ix.refs, static_guard=ix.guard, fixes=True)
    e = _whitespace_delete(gw, grepo)
    assert "this edit removes `pkg.a.Server`" in e and "target_unresolved" not in _types(gw)
    assert [(t["q"], t["family"]) for t in gw.targets] == [("pkg.a.Server", "delete")]


def test_legacy_whitespace_fixed_delete_misses_the_target(grepo):
    ix = Index(grepo)
    gw = UGateway(str(grepo), ix.refs, static_guard=ix.guard)
    _whitespace_delete(gw, grepo)
    assert ("pkg.a.Server", "delete") not in [(t["q"], t["family"]) for t in gw.targets]


# scratch tests: no static-guard note
def test_no_static_guard_note_on_scratch_tests(grepo):
    seen = []
    (grepo / "tests").mkdir()
    gw = UGateway(str(grepo), _refs_in(grepo), static_guard=lambda p: seen.append(p) or "PRISM check: x",
                  fixes=True)
    e = _edit(gw, grepo, 1, "tests/test_scratch_one.py", "", "def test_x():\n    assert 1\n")
    assert seen == [] and "PRISM check" not in e
    e = _edit(gw, grepo, 2, "pkg/b.py", "s = Server()", "s = Server()  # same")
    assert seen == ["pkg/b.py"] and "PRISM check" in e
