"""R5 (harness version 2, every arm): edit failures say why, and `edit_lines` replaces lines given their expected
current text, rejecting stale or mismatched edits safely; the agent alone decides every change. Version 1's edit tool
is unchanged (`docs/R1_R7_IMPLEMENTATION.md`, R5)."""
import json

import pytest

from harness.experiments.r3 import loop as L
from harness.experiments.r3.baseline_tools import BaselineToolError, BaselineTools
from harness.experiments.r3.compaction import _EDIT
from harness.experiments.r3.harness_version import V2
from harness.experiments.r3.shared_tools import SharedTools

SRC = "def a():\n    x = 1\n    return x\n\n\ndef b():\n    y = 2\n    return y\n"


class _Env:
    def run_test(self, rel, ids=None):
        return {}


def _tools(tmp_path, v2=True, explicit=True):
    (tmp_path / "m.py").write_text(SRC)
    return SharedTools(str(tmp_path), _Env(), [], explicit=explicit, guards=True, edit_fix=True,
                       edit_feedback=v2, line_edit=v2)


# ---------------------------------------------------------------------------------------------- mismatch feedback
def test_v1_not_found_message_is_unchanged(tmp_path):
    t = _tools(tmp_path, v2=False)
    out = t.call("edit_file", path="m.py", old="    z = 3\n", new="")
    assert out.startswith("error: the text to replace was not found in m.py. ") and "[" not in out.split(".")[0]


def test_stale_old_text_is_named(tmp_path):
    t = _tools(tmp_path)
    assert t.call("edit_file", path="m.py", old="    x = 1\n    return x", new="    x = 5\n    return x").startswith("edited")
    out = t.call("edit_file", path="m.py", old="    x = 1\n    return x", new="    x = 9\n    return x")
    assert "[stale]" in out and "earlier in this run" in out and "5" in out    # the current lines are shown


def test_non_contiguous_lines_are_named(tmp_path):
    t = _tools(tmp_path)
    out = t.call("edit_file", path="m.py", old="    x = 1\n    y = 2\n", new="")
    assert "[not contiguous]" in out


def test_first_difference_is_located(tmp_path):
    t = _tools(tmp_path)
    out = t.call("edit_file", path="m.py", old="def a():\n    x = 1\n    return xx\n", new="")
    assert "[differs]" in out and "match lines 1-2" in out and "line 3 at character" in out
    assert "'    return x'" in out and "'    return xx'" in out


def test_ambiguous_and_occurrence_errors_unchanged(tmp_path):
    t = _tools(tmp_path)
    (tmp_path / "d.py").write_text("p = 1\np = 1\n")
    assert "occurs 2 times in d.py, at lines 1, 2" in t.call("edit_file", path="d.py", old="p = 1", new="q = 1")
    assert "`occurrence` must be 1 to 2" in t.call("edit_file", path="d.py", old="p = 1", new="q", occurrence=3)


# ---------------------------------------------------------------------------------------------- edit_lines
def test_edit_lines_replaces_lines_and_reports_like_edit_file(tmp_path):
    t = _tools(tmp_path)
    out = t.call("edit_lines", path="m.py", start=2, end=3, expected="    x = 1\n    return x", new="    return 1")
    assert out.startswith("edited m.py at line 2: replaced 2 lines with 1") and _EDIT.match(out)
    assert (tmp_path / "m.py").read_text() == "def a():\n    return 1\n\n\ndef b():\n    y = 2\n    return y\n"


def test_edit_lines_removes_lines(tmp_path):
    t = _tools(tmp_path)
    assert t.call("edit_lines", path="m.py", start=4, end=5, expected="\n", new="").startswith("edited")
    assert (tmp_path / "m.py").read_text() == "def a():\n    x = 1\n    return x\ndef b():\n    y = 2\n    return y\n"


def test_edit_lines_stale_range_is_rejected_with_the_new_place(tmp_path):
    t = _tools(tmp_path)
    t.call("edit_file", path="m.py", old="def a():\n", new="# note\ndef a():\n")
    before = (tmp_path / "m.py").read_text()
    out = t.call("edit_lines", path="m.py", start=7, end=8, expected="    y = 2\n    return y", new="    return 2")
    assert out.startswith("error: not changed [stale]") and "now at lines 8-9" in out
    assert (tmp_path / "m.py").read_text() == before                          # nothing applied


def test_edit_lines_mismatch_is_rejected_and_shows_the_lines(tmp_path):
    t = _tools(tmp_path)
    out = t.call("edit_lines", path="m.py", start=2, end=2, expected="    x = 100", new="    x = 2")
    assert out.startswith("error: not changed [mismatch]") and "2\t    x = 1" in out
    assert (tmp_path / "m.py").read_text() == SRC


def test_edit_lines_never_guesses_among_identical_blocks(tmp_path):
    t = _tools(tmp_path)
    (tmp_path / "d.py").write_text("p = 1\nq = 0\np = 1\n")
    out = t.call("edit_lines", path="d.py", start=2, end=2, expected="p = 1", new="r")
    assert "[mismatch]" in out and "occurs 2 times" in out and (tmp_path / "d.py").read_text() == "p = 1\nq = 0\np = 1\n"


def test_edit_lines_range_errors(tmp_path):
    t = _tools(tmp_path)
    assert "are not in m.py, which has 8 lines" in t.call("edit_lines", path="m.py", start=9, end=9, expected="x",
                                                           new="y")
    assert "must be line numbers" in t.call("edit_lines", path="m.py", start="a", end=2, expected="x", new="y")


def test_edit_lines_is_not_a_tool_in_version_1(tmp_path):
    t = _tools(tmp_path, v2=False)
    assert t.call("edit_lines", path="m.py", start=1, end=1, expected="def a():", new="def c():") == \
        "error: unknown tool 'edit_lines'"


@pytest.mark.parametrize("version", ["BASELINE_LSP", "PRISM_LSP", "PRISM_GW_C"])
def test_edit_lines_is_offered_identically_in_every_arm(version):
    assert "edit_lines" in L.shared_doc(version, True, True) and "edit_lines" not in L.shared_doc(version, True)
    assert "- edit_lines {" in L.system_prompt(version, False, True, True)
    names = [t["function"]["name"] for t in L.native_tools(version, True, True)]
    assert names.index("edit_lines") == names.index("edit_file") + 1


# ---------------------------------------------------------------------------------------------- the gateway sees it
def test_gateway_tracks_edit_lines(tmp_path):
    from prism.gateway import Gateway
    from tests.test_prism_gateway import PROMPT, A, B, C, M, _refs
    (tmp_path / "pkg").mkdir()
    for n, txt in (("a", A), ("b", B), ("c", C), ("m", M)):
        (tmp_path / "pkg" / f"{n}.py").write_text(txt)
    gw = Gateway(str(tmp_path), PROMPT, _refs)
    t = SharedTools(str(tmp_path), _Env(), [], line_edit=True, edit_feedback=True)
    args = {"path": "pkg/b.py", "start": 5, "end": 5, "expected": "    s = Server()", "new": "    s = ServerImpl()"}
    assert not gw.before(1, "edit_lines", args).block
    out = t.call("edit_lines", **args)
    assert "3 of 4 place(s)" in gw.after(1, "edit_lines", args, out) and len(gw.pending()) == 3
    bad = {"path": "pkg/a.py", "start": 1, "end": 1, "expected": "class Server:", "new": "class Server"}
    assert gw.before(2, "edit_lines", bad).block                               # the syntax check applies too


# ---------------------------------------------------------------------------------------------- git history
def test_no_git_history_in_version_2(tmp_path):
    v1, v2 = BaselineTools(str(tmp_path)), BaselineTools(str(tmp_path), no_git_history=True)
    v1._check(["git", "log", "--oneline"])
    v1._check(["git", "show", "abc1234"])
    for argv in (["git", "log"], ["git", "show", "abc1234"], ["git", "blame", "a.py"], ["git", "diff", "HEAD~1"],
                 ["git", "grep", "x", "deadbeef1"], ["git", "diff", "--cached"], ["git", "rev-parse", "HEAD"]):
        with pytest.raises(BaselineToolError):
            v2._check(argv)
    for argv in (["git", "status"], ["git", "diff"], ["git", "grep", "-n", "x"], ["git", "ls-files"]):
        v2._check(argv)


# ---------------------------------------------------------------------------------------------- R1 part 2, in the loop
class _Fixed:
    """Index tools answering the same text whatever the arguments: distinct calls with nothing new."""
    def call(self, tool, **args):
        return f"{tool} answer"


class _Editing:
    done_summary = None

    def call(self, tool, **args):
        if tool == "edit_file":
            return "edited a.py at line 1: replaced 1 lines with 1"
        if tool == "done":
            return "done"
        return f"{tool} {json.dumps(args, sort_keys=True)}"


def _q(i, tool="find_references"):
    return json.dumps({"tool": tool, "args": {"symbol": f"s{i}"}})


E = json.dumps({"tool": "edit_file", "args": {"path": "a.py", "old": "x", "new": "y"}})
D = '{"tool": "done", "args": {"summary": "ok"}}'


@pytest.mark.parametrize("version,tool", [("BASELINE_LSP", "find_references"), ("PRISM_LSP", "prism_find_references")])
def test_recovery_note_is_identical_across_arms(tmp_path, version, tool):
    replies = [_q(i, tool) for i in range(7)] + [E, D]
    L.AgentRun({"id": "t", "prompt": "p"}, version, 42, _Scripted(replies), _Editing(), _Fixed(), feedback=True,
               guards=True, compact=True, harness=V2).run(str(tmp_path))
    log = [json.loads(x) for x in open(tmp_path / f"t__{version}__42.jsonl")]
    assert [x["turn"] for x in log if x.get("recovery_note")] == [7]          # 6 calls in a row with nothing new
    assert not any(x.get("loop_refused") for x in log)                         # distinct calls: never refused
    rec = json.load(open(tmp_path / f"t__{version}__42.json"))["recovery"]
    assert rec["notes"] == 1 and rec["recovered"] == 1 and rec["episodes"][0]["end_turn"] == 8


def test_investigation_with_new_answers_is_never_interrupted(tmp_path):
    replies = [json.dumps({"tool": "read_file", "args": {"path": f"f{i}.py"}}) for i in range(10)] + [D]
    L.AgentRun({"id": "t", "prompt": "p"}, "BASELINE_LSP", 42, _Scripted(replies), _Editing(), feedback=True,
               guards=True, compact=True, harness=V2).run(str(tmp_path))
    log = [json.loads(x) for x in open(tmp_path / "t__BASELINE_LSP__42.jsonl")]
    assert not any(x.get("recovery_note") or x.get("loop_refused") for x in log)
    assert json.load(open(tmp_path / "t__BASELINE_LSP__42.json"))["recovery"]["novel_output_share"] == 1.0


def test_identical_calls_are_still_refused_and_answers_kept(tmp_path):
    R = json.dumps({"tool": "read_file", "args": {"path": "a.py"}})
    L.AgentRun({"id": "t", "prompt": "p"}, "BASELINE_LSP", 42, _Scripted([R] * 6 + [D]), _Editing(), feedback=True,
               guards=True, compact=True, harness=V2).run(str(tmp_path))
    log = [json.loads(x) for x in open(tmp_path / "t__BASELINE_LSP__42.jsonl")]
    assert [x["turn"] for x in log if x.get("loop_refused")] == [3, 4, 5, 6]
    assert log[2]["reshow"] and all("turn 3, above" in x["output_head"] for x in log[3:6])


from tests.test_phase2_feedback import _Scripted
