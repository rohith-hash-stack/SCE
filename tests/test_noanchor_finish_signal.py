"""Track B finish signal (`finish_signal`; §16.28): the neutral settle trigger and PRISM's places-zero trigger."""
from __future__ import annotations

from harness.experiments.r4.noanchor.finish_signal import MAX_NUDGES, PlacesZeroTrigger, SettleTrigger

EDIT = ("edit_file", {"path": "pkg/mod.py", "old": "a", "new": "b"}, "edited pkg/mod.py at line 3")
READ = ("read_file", {"path": "pkg/mod.py"}, "1: x")


def _drive(trig, script, turns):
    """`script`: turn -> (tool, args, output). Returns the turns whose prompt got a note."""
    notes = []
    for t in range(1, turns + 1):
        if trig.tail(t):
            notes.append(t)
        tool, args, out = script.get(t, READ)
        trig.observe(t, tool, args, out)
    return notes


def test_settle_fires_after_k_idle_turns_following_an_edit():
    assert _drive(SettleTrigger(5), {3: EDIT}, 20) == [9]          # edit at 3; turns 4-8 idle; note before turn 9


def test_settle_never_fires_without_an_edit_or_for_a_scratch_test():
    assert _drive(SettleTrigger(5), {}, 30) == []
    scratch = ("edit_file", {"path": "tests/test_scratch_x.py"}, "created tests/test_scratch_x.py")
    assert _drive(SettleTrigger(5), {2: scratch}, 30) == []


def test_settle_re_arms_on_a_new_edit_and_is_capped():
    notes = _drive(SettleTrigger(5), {1: EDIT, 10: EDIT, 20: EDIT, 30: EDIT}, 60)
    assert notes == [7, 16] and len(notes) == MAX_NUDGES


def test_settle_is_silent_after_done():
    done = ("done", {}, "done")
    assert _drive(SettleTrigger(5), {3: EDIT, 5: done}, 20) == []


def test_the_message_asks_the_agent_to_check_not_to_stop():
    t = SettleTrigger(2)
    t.observe(1, *EDIT)
    msg = t.tail(4)
    assert "run the tests and then call `done`; if not, continue" in msg
    assert "correct" not in msg


class _G:
    def __init__(self, n):
        self.n = n

    def pending(self):
        return [("f.py", i) for i in range(self.n)]


class _UGW:
    def __init__(self):
        self.targets = []


def test_places_zero_needs_a_target_and_every_place_done():
    gw = _UGW()
    t = PlacesZeroTrigger(gw)
    t.observe(1, *EDIT)
    assert t.tail(2) == ""                                          # no committed target yet
    gw.targets = [{"gw": _G(2)}]
    assert t.tail(3) == ""
    gw.targets[0]["gw"].n = 0
    assert "every place PRISM tracks" in t.tail(4)
    assert t.tail(5) == ""                                          # once per settled state
    t.observe(5, *EDIT)
    assert t.tail(6)                                                # re-armed by an edit


# ------------------------------------------------------------------------------------------------ delivery
def test_neutral_gateway_never_blocks_and_carries_only_the_note():
    from harness.experiments.r4.noanchor.finish_signal import NeutralFinishGateway
    gw = NeutralFinishGateway("settle")
    notes = []
    for t in range(1, 15):
        notes.append((t, gw.status()))                              # the loop reads it before turn t's model call
        tool, args, out = {2: EDIT}.get(t, READ)
        assert not gw.before(t, tool, args).block
        assert gw.after(t, tool, args, out, False) == ""
        assert gw.new_interventions() == []
    assert [t for t, n in notes if n] == [8]                        # edit at 2; idle 3-7; shown before turn 8
    assert gw.finish() == {"finish_signal": {"kind": "settle", "fired": [8]}}


def test_neutral_gateway_refuses_the_prism_trigger():
    import pytest

    from harness.experiments.r4.noanchor.finish_signal import NeutralFinishGateway
    with pytest.raises(ValueError):
        NeutralFinishGateway("places")


def test_ugateway_off_by_default_and_places_note_in_its_status(tmp_path):
    from harness.experiments.r4.noanchor.ugateway import UGateway

    def no_refs(_s):
        raise KeyError(_s)
    (tmp_path / "m.py").write_text("x = 1\n")
    off = UGateway(str(tmp_path), no_refs)
    assert off._finish is None
    on = UGateway(str(tmp_path), no_refs, finish_signal="settle")
    args = {"path": "m.py", "old": "x = 1", "new": "x = 2"}
    on.before(1, "edit_file", args)
    (tmp_path / "m.py").write_text("x = 2\n")
    on.after(1, "edit_file", args, "edited m.py at line 1", False)
    for t in range(2, 8):
        on.before(t, "read_file", {"path": "m.py"})
        on.after(t, "read_file", {"path": "m.py"}, "1: x = 2", False)
    assert "you have not changed any file in the last 5 turns" in on.status()
    assert "not changed" not in on.status()                          # once
