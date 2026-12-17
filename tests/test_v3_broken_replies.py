"""Harness version 3, revision 2: repeated unparsable replies (`docs/r4/V3_LOOP_BREAKER_SPEC.md` section 3.5).

No model is called: scripted model doubles and the recorded replies of one V2 run only."""
import json
import os
from dataclasses import replace

import pytest

from harness.experiments.r3 import loop as L
from harness.experiments.r3.harness_version import V1, V2, V3
from harness.experiments.r3.loop_breaker import EDIT_TOOLS, LoopBreaker, broken_key, prune_broken

G = '{"tool": "grep", "args": {"pattern": "x"}}'
R = '{"tool": "read_file", "args": {"path": "a.py"}}'
D = '{"tool": "done", "args": {"summary": "ok"}}'
B = 'edit_lines{"path": "a.py", "start": 1, "end": 2, "expected": "x {title="a" lint="skip"}", "new": "y"}'
B2, B3, B4 = "not json at all", "{'tool': 'grep'}", "edit_file{oops"
TASK = {"id": "t", "prompt": "p"}
FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "v3", "p3_hidden_14_baseline_403_replies.json")


class Shared:
    done_summary = None

    def __init__(self):
        self.calls = []

    def call(self, tool, **args):
        self.calls.append((tool, args))
        if tool == "done":
            return "done"
        if tool in EDIT_TOOLS:
            return f"error: the text to replace was not found in {args.get('path')}"
        return f"{tool} {json.dumps(args, sort_keys=True)}"


class Model:
    """`main` answers ordinary turns; `extra` answers V3's samples (they always carry a temperature)."""

    def __init__(self, main, extra=()):
        self.main, self.extra, self.calls = list(main), list(extra), []

    def __call__(self, msgs, seed, **kw):
        self.calls.append({"msgs": msgs, "seed": seed, **kw})
        text = (self.extra if "temperature" in kw else self.main).pop(0)
        return {"text": text, "thinking": None, "prompt_tokens": 100, "answer_tokens": 5, "done_reason": "stop",
                "seconds": 0.1}


def run(tmp_path, model, harness=V3, turn_cap=60):
    shared = Shared()
    os.makedirs(tmp_path, exist_ok=True)
    L.AgentRun(TASK, "BASELINE_LSP", 42, model, shared, feedback=True, guards=True, compact=True,
               harness=harness, turn_cap=turn_cap).run(str(tmp_path))
    log = [json.loads(ln) for ln in open(tmp_path / "t__BASELINE_LSP__42.jsonl")]
    return log, json.load(open(tmp_path / "t__BASELINE_LSP__42.json")), shared


def reminders(msgs):
    return sum(1 for m in msgs if m["role"] == "user" and m["content"] == L.FORMAT_REMINDER)


# ---------------------------------------------------------------------------------------------- config
def test_config():
    assert V3.loop_broken and V3.broken_repeat_threshold == 1 and V3.broken_streak_threshold == 2
    assert V3.broken_resample_run_cap == 15 and not V1.loop_broken and not V2.loop_broken
    assert "loop_broken" not in V2.record() and V3.record()["loop_broken"] is True
    with pytest.raises(ValueError):
        replace(V2, loop_broken=True)                       # needs Step 1's re-sampling
    with pytest.raises(ValueError):
        replace(V3, broken_repeat_threshold=0)              # the first unparsable reply keeps V2's reminder
    with pytest.raises(ValueError):
        replace(V3, broken_streak_threshold=0)


# ---------------------------------------------------------------------------------------------- units
def test_broken_key_ignores_whitespace_only():
    assert broken_key("a  {b}\n") == broken_key(" a {b}") != broken_key("a {c}")


def test_trigger_rules():
    br = LoopBreaker(V3, 42)
    assert br.broken_stuck(B) is None                       # the run's first unparsable reply: V2's path
    br.broken(B)
    assert br.broken_stuck(B + "  ") == "repeat"            # the 2nd identical one
    assert br.broken_stuck(B2) is None                      # a different one, 2nd in a row
    br.broken(B2)
    assert br.broken_stuck(B3) == "streak"                  # the 3rd in a row, whatever its text
    br.parsed()
    assert br.broken_stuck(B3) is None and br.broken_stuck(B) == "repeat"   # a parsed turn ends only the streak
    assert LoopBreaker(replace(V3, loop_broken=False), 42).broken_stuck(B) is None


def test_prune_broken_keeps_the_first_and_the_newest():
    h = [{"role": "assistant", "content": "x", "v3_broken": 1}, {"role": "user", "content": "r"},
         {"role": "assistant", "content": "ok"}, {"role": "user", "content": "out"},
         {"role": "assistant", "content": "x", "v3_broken": 3}, {"role": "user", "content": "r"}]
    assert prune_broken(h) is None and len(h) == 6           # only the first and the new one: nothing to replace
    h += [{"role": "assistant", "content": "x", "v3_broken": 4}, {"role": "user", "content": "r"}]
    assert prune_broken(h) == 3
    assert [m.get("v3_broken") for m in h if m["role"] == "assistant"] == [1, None, 4]


# ---------------------------------------------------------------------------------------------- runs
def test_v2_unchanged_on_broken_replies(tmp_path):
    m = Model([B, B, B, D])
    log, s, _ = run(tmp_path, m, harness=V2)
    assert [bool(x.get("parse_error")) for x in log] == [True, True, True, False]
    assert all(set(c) == {"msgs", "seed"} for c in m.calls) and reminders(m.calls[-1]["msgs"]) == 3
    assert not any("v3" in x for x in log) and not any(k.startswith("v3_") for k in s)


def test_identical_broken_reply_is_resampled(tmp_path):
    m = Model([B, B, D], extra=[B, G])
    log, s, shared = run(tmp_path, m)
    assert log[0]["parse_error"] and "v3" not in log[0]     # the first: V2's path, reminder shown
    v3 = log[1]["v3"]
    assert v3["trigger"]["kind"] == "broken" and v3["trigger"]["rule"] == "repeat" and v3["outcome"] == "step1"
    assert [x["rejected"] for x in v3["samples"]] == ["parse error", None] and v3["original_reply"] == B
    assert log[1]["tool"] == "grep" and not log[1].get("parse_error") and s["turns"] == 3
    # the intercepted reply never reached the history
    nxt = m.calls[4]["msgs"]
    assert reminders(nxt) == 1 and sum(1 for x in nxt if x["content"] == B) == 1
    assert s["v3_broken_triggers"] == 1 and s["v3_broken_recoveries"] == 1 and s["v3_triggers"] == 0
    assert s["v3_retries_spent"] == 2 and [c[0] for c in shared.calls] == ["grep", "done"]


def test_third_in_a_row_with_different_text(tmp_path):
    m = Model([B, B2, B3, D], extra=[B4, R])
    log, s, _ = run(tmp_path, m)
    assert "v3" not in log[0] and "v3" not in log[1]        # 1st and 2nd (different text): V2's path
    v3 = log[2]["v3"]
    assert v3["trigger"]["rule"] == "streak" and v3["trigger"]["streak"] == 2 and log[2]["tool"] == "read_file"


def test_fallback_keeps_v2_path_and_prunes(tmp_path):
    m = Model([B] * 6 + [D], extra=[B] * 15)
    log, s, _ = run(tmp_path, m)
    assert all(x.get("parse_error") for x in log[:6])
    assert [x["v3"]["outcome"] for x in log[1:6]] == ["fallback"] * 5
    assert [x.get("v3_pruned_broken_pair_of_turn") for x in log[1:6]] == [None, 2, 3, 4, 5]
    assert reminders(m.calls[-1]["msgs"]) == 2               # the run's first pair and the newest only
    assert s["v3_broken_fallbacks"] == 5 and s["v3_pruned_broken_pairs"] == 4 and s["broken_turns"] == 6
    assert s["turns_lost_to_loops_with_broken"] == 6 and s["turns_lost_to_loops"] == 0


def test_broken_cap_is_separate(tmp_path):
    m = Model([B, B, B, R, R, R, R, D], extra=[B, B, G])
    log, s, _ = run(tmp_path, m, harness=replace(V3, broken_resample_run_cap=2))
    assert [x["v3"]["outcome"] for x in log[1:3]] == ["fallback", "cap"]
    assert s["v3_broken_cap_fallbacks"] == 1
    # the executed-call loop still has its full Step 1 budget
    assert log[6]["v3"]["trigger"]["kind"] == "executed" and log[6]["v3"]["outcome"] == "step1"


def test_switch_off_behaves_as_v2_on_broken_replies(tmp_path):
    m = Model([B, B, B, D])
    log, s, _ = run(tmp_path, m, harness=replace(V3, loop_broken=False))
    assert not any("v3" in x for x in log) and reminders(m.calls[-1]["msgs"]) == 3 and s["v3_broken_triggers"] == 0


# ---------------------------------------------------------------------------------------------- replay
def _recorded():
    return [r["reply"] for r in json.load(open(FIXTURE))["replies"]]


def test_replay_of_the_v2_shard8_broken_loop(tmp_path):
    """The 60 recorded replies of p3-hidden-14__BASELINE_LSP__403 (48 unparsable). Samples keep failing too (the
    model repeats its broken reply): every trigger falls back, the separate cap of 15 samples is spent after 5
    triggers, and pruning keeps the history from filling with identical broken pairs."""
    replies = _recorded()
    assert sum(L.parse_call(r) is None for r in replies) == 48
    broken = [r for r in replies if L.parse_call(r) is None]
    m = Model(replies, extra=broken * 2)
    log, s, _ = run(tmp_path, m)
    assert s["turns"] == 60 and s["broken_turns"] == 48
    trig = [x for x in log if x.get("v3", {}).get("trigger", {}).get("kind") == "broken"]
    assert s["v3_broken_triggers"] == len(trig) >= 40
    assert s["v3_broken_recoveries"] == 0 and s["v3_retries_spent"] == 15
    assert sum(1 for x in trig if x["v3"]["outcome"] == "fallback") == 5
    assert s["v3_broken_cap_fallbacks"] == len(trig) - 5
    # the history keeps the run's first unparsable pair, the newest triggered one, and the few untriggered ones (a new
    # text right after a parsed turn); replaying the same replies through V2 accumulates every one of them
    v3_max = max(reminders(c["msgs"]) for c in m.calls)
    m2 = Model(replies)
    run(tmp_path / "v2", m2, harness=V2)
    v2_max = max(reminders(c["msgs"]) for c in m2.calls)
    assert v3_max <= 4 and v2_max >= 40


def test_replay_recovers_when_a_sample_parses(tmp_path):
    """Same replies; the first sample of each trigger is a valid, new call: every trigger is recovered and no
    repeated unparsable reply takes a turn."""
    replies = _recorded()
    calls = [json.dumps({"tool": "grep", "args": {"pattern": f"p{i}"}}) for i in range(60)]
    m = Model(replies, extra=calls)
    log, s, _ = run(tmp_path, m, harness=replace(V3, broken_resample_run_cap=100))
    assert s["v3_broken_triggers"] == s["v3_broken_recoveries"] > 0
    assert s["broken_turns"] < 48 and s["v3_broken_fallbacks"] == 0
    # with the default cap, at most 15 samples: 15 recoveries (one sample each), the rest take V2's path
    m = Model(replies, extra=calls)
    log, s, _ = run(tmp_path / "cap", m)
    assert s["v3_broken_recoveries"] == 15 and s["v3_broken_cap_fallbacks"] == s["v3_broken_triggers"] - 15
