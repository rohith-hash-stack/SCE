"""R1 (harness version 2): a refused repeat never points to an answer the prompt no longer holds, and a neutral
recovery note after a no-progress episode. Version 1 (the breadth study's harness) is unchanged (`test_poc2_guards`)."""
import json

from harness.experiments.r3 import loop as L
from harness.experiments.r3.compaction import compact, pinned_outputs
from harness.experiments.r3.feedback import Repeats
from harness.experiments.r3.harness_version import V1, V2, config
from harness.experiments.r3.recovery import Recovery, note_text
from prism.gateway import Gateway
from tests.test_phase2_feedback import D, R, _Scripted, _Shared
from tests.test_prism_gateway import PROMPT, _refs, repo  # noqa: F401  (the fixture)

ntok = lambda s: len(s) // 4
GREP = "src/x.py:10: def target():\n" + "\n".join(f"src/y{i}.py:{i}: target()" for i in range(40))
READ = "src/a.py (lines 1-80 of 200)\n" + "\n".join(f"{i}\tline {i} " + "x" * 30 for i in range(1, 81))


def _h(turn, tool, args, content, **flags):
    return {"role": "user", "tool_output": True, "tool": tool, "args": args, "turn": turn, "content": content, **flags}


def _log(tmp_path, version="BASELINE_LSP"):
    return [json.loads(ln) for ln in open(tmp_path / f"t__{version}__42.jsonl")]


def _summary(tmp_path, version="BASELINE_LSP"):
    return json.load(open(tmp_path / f"t__{version}__42.json"))


# ---------------------------------------------------------------------------------------------- versions
def test_versions():
    assert config(1) is V1 and not any(getattr(V1, k) for k in ("refusal_consistency", "recovery_note"))
    assert config(2) is V2 and V2.refusal_consistency and V2.recovery_note
    assert V2.no_progress_calls == 6 and V2.recovery_refusals == 2 and V2.recovery_window == 4


# ---------------------------------------------------------------------------------------------- the defect, fixed
def test_v1_grep_answer_is_lost_after_a_refusal():
    """The verified defect (investigation, section 3.1): version 1 keeps it, unchanged."""
    a = {"pattern": "target"}
    h = [_h(1, "grep", a, GREP), _h(2, "grep", a, GREP + Repeats.note(1)), _h(3, "grep", a, Repeats.refusal([1, 2]),
                                                                            refused=True)]
    shown, _ = compact(h, ntok)
    assert all("target()" not in m["content"] for m in shown)


def test_v2_grep_answer_survives_a_bare_refusal():
    a = {"pattern": "target"}
    h = [_h(1, "grep", a, GREP), _h(2, "grep", a, GREP + Repeats.note(1)),
         _h(3, "grep", a, Repeats.refusal_pointing([1, 2], 2), refused=True)]
    shown, _ = compact(h, ntok, pinned=True)
    assert "src/y5.py:5: target()" in shown[1]["content"] and shown[1].get("pinned")


def test_v2_reshown_answer_is_pinned_and_older_copies_point_to_it():
    a = {"pattern": "target"}
    h = [_h(1, "grep", a, GREP), _h(2, "grep", a, GREP + Repeats.note(1)),
         _h(3, "grep", a, Repeats.refusal_with_answer([1, 2], GREP), refused=True, reshow=True),
         _h(4, "grep", a, Repeats.refusal_pointing([1, 2, 3], 3), refused=True)]
    assert pinned_outputs(h) == {2}
    shown, _ = compact(h, ntok, pinned=True)
    assert "target()" in shown[2]["content"] and shown[2]["pinned"]
    assert "run again at turn 3" in shown[0]["content"]                 # a pointer to the turn that holds it
    assert "turn 3, above" in shown[3]["content"]


def test_v2_old_read_a_refusal_points_to_is_never_summarised():
    a = {"path": "src/a.py"}
    h = [_h(1, "read_file", a, READ), _h(2, "read_file", a, READ + Repeats.note(1))]
    h += [_h(t, "grep", {"pattern": f"p{t}"}, "short") for t in range(3, 10)]
    h += [_h(10, "read_file", a, Repeats.refusal_pointing([1, 2], 2), refused=True)]
    v1, _ = compact(h, ntok)
    assert "Read it again" in v1[1]["content"]                           # version 1: gone, and the read refused
    v2, _ = compact(h, ntok, pinned=True)
    assert "line 40" in v2[1]["content"]


def test_window_stubs_pinned_outputs_last(tmp_path):
    run = L.AgentRun({"id": "t", "prompt": "p"}, "BASELINE_LSP", 42, _Scripted([]), _Shared())
    big = "y " * 30000
    msgs = [_h(1, "read_file", {"path": "a"}, big, pinned=True), _h(2, "read_file", {"path": "b"}, big)]
    out, stubbed = run.window("s", "t", msgs)
    assert stubbed >= 1 and "omitted to fit" in out[3]["content"]
    assert "omitted" not in out[2]["content"] or stubbed == 2


# ---------------------------------------------------------------------------------------------- in the loop
def test_v2_loop_reshows_once_then_points(tmp_path):
    L.AgentRun({"id": "t", "prompt": "p"}, "BASELINE_LSP", 42, _Scripted([R, R, R, R, R, D]), _Shared(),
               feedback=True, guards=True, compact=True, harness=V2).run(str(tmp_path))
    log = _log(tmp_path)
    assert log[2]["loop_refused"] and log[2]["reshow"] and "repeated below once" in log[2]["output_head"]
    assert log[3]["loop_refused"] and "reshow" not in log[3] and "turn 3, above" in log[3]["output_head"]
    s = _summary(tmp_path)
    assert s["harness_version"] == 2 and s["recovery"]["refusal_episode_lengths"] == [3]
    assert s["recovery"]["refused_after_refusal"] == 2


def test_v1_loop_unchanged(tmp_path):
    L.AgentRun({"id": "t", "prompt": "p"}, "BASELINE_LSP", 42, _Scripted([R, R, R, R, D]), _Shared(),
               feedback=True, guards=True, compact=True).run(str(tmp_path))
    log = _log(tmp_path)
    assert "Its answer is in your history" in log[2]["output_head"] and "reshow" not in log[2]
    assert not any("recovery_note" in x for x in log)
    s = _summary(tmp_path)
    assert "harness_version" not in s and "recovery" not in s


def test_v2_recovery_note_after_two_refusals(tmp_path):
    L.AgentRun({"id": "t", "prompt": "p"}, "BASELINE_LSP", 42, _Scripted([R, R, R, R, R, D]), _Shared(),
               feedback=True, guards=True, compact=True, harness=V2).run(str(tmp_path))
    log = _log(tmp_path)
    noted = [x["turn"] for x in log if x.get("recovery_note")]
    assert noted == [4]                                                  # once per episode: the second refusal


# ---------------------------------------------------------------------------------------------- the tracker
def test_recovery_no_progress_episode_and_recovery():
    r = Recovery(no_progress_calls=3, recovery_refusals=99, recovery_window=2)
    assert r.observe(1, "read_file", "k1", "A", False, False) == ""           # new: progress
    notes = [r.observe(t, "read_file", "k1", "A", False, False) for t in (2, 3, 4, 5)]
    assert notes[0] == notes[1] == "" and notes[2].startswith("\n\nnote (harness)") and notes[3] == ""
    assert r.observe(6, "edit_file", "e", "edited a.py at line 1", False, True) == ""     # recovered in 2 calls
    s = r.summary()
    assert s["no_progress_episodes"] == 1 and s["notes"] == 1 and s["recovered"] == 1
    assert s["episodes"][0]["start_turn"] == 2 and s["episodes"][0]["end_turn"] == 6


def test_recovery_not_recovered_when_progress_comes_late():
    r = Recovery(no_progress_calls=2, recovery_refusals=99, recovery_window=1)
    r.observe(1, "grep", "k", "A", False, False)
    for t in (2, 3, 4, 5):
        r.observe(t, "grep", "k", "A", False, False)
    r.observe(6, "grep", "k2", "B", False, False)
    assert r.summary()["recovered"] == 0 and r.summary()["notes"] == 1


def test_recovery_novel_share_and_refusals():
    r = Recovery(no_progress_calls=50, recovery_refusals=2)
    r.observe(1, "read_file", "k", "A", False, False)
    r.observe(2, "read_file", "k", "A", False, False)
    r.observe(3, "read_file", "k", "refusal", True, False)
    assert r.observe(4, "read_file", "k", "refusal", True, False).startswith("\n\nnote")
    s = r.summary()
    assert s["novel_output_share"] == 0.25 and s["refused_after_refusal"] == 1 and s["refusal_episode_lengths"] == [2]
    assert s["episodes"][0]["trigger"] == "refusals"


def test_note_names_kinds_of_action_only():
    t = note_text(6, ("edit_file", "edit_lines"))
    for kind in ("`edit_file` or `edit_lines`", "`run_tests`", "different part of a file", "`done`", "your decision"):
        assert kind in t
    assert ".py" not in t and "line " not in t


# ---------------------------------------------------------------------------------------------- the gateway's stall
def test_gateway_stall_on_refusal_can_be_turned_off(repo):  # noqa: F811
    refusal = Repeats.refusal_pointing([1, 2], 2)
    for flag, expect in ((True, True), (False, False)):
        gw = Gateway(str(repo), PROMPT, _refs, stall_on_refusal=flag)
        gw.before(1, "read_file", {"path": "pkg/a.py"})
        extra = gw.after(1, "read_file", {"path": "pkg/a.py"}, refusal)
        assert ("Next:" in extra) is expect
        assert any(iv["type"] == "stall" for iv in gw.interventions) is expect
