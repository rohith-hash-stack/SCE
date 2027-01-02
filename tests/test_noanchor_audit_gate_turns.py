"""Check 4 with gate messages timed to their `done` call (NO_ANCHOR_DESIGN.md §16.28).

BASE_IDE's harness log stamps every gate message with turn 0, so a gate message naming a function the agent itself
named at turn 3 used to read as an unprompted leak. These tests replay the two sweep runs that were flagged that way.
"""
from __future__ import annotations

import json
import os

import pytest

from harness.experiments.r4.noanchor import smoke_audit as SA
from harness.experiments.r4.noanchor import sweep as SW

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FINAL = os.path.join(ROOT, "reports/task_general/phase4/noanchor/phase_b/sweep_v2_final")
FLAGGED = ("bd-move-01-na__BASE_IDE__912", "v2-move-15__BASE_IDE__912")
need_final = pytest.mark.skipif(not os.path.isdir(FINAL), reason="the merged sweep folder is not checked out")


def _run(rid):
    res = json.load(open(os.path.join(FINAL, rid + ".score.json")))
    log = [json.loads(x) for x in open(os.path.join(FINAL, rid + ".jsonl"))]
    task, arm, seed = rid.rsplit("__", 2)
    return {"run": rid, "res": res, "log": log, "error": None, "task": task, "arm": arm, "seed": int(seed)}


def _tasks():
    return {t["id"]: t for t in SW.sweep_tasks(SW.v1_tasks(), SW.v2_tasks())}


def test_gate_messages_take_their_done_turn():
    calls = [{"tool": "read_file", "turn": 3, "output": "x"},
             {"tool": "done", "turn": 20, "output": "Done not yet accepted: fix `foo`", "gate": {"accepted": False}},
             {"tool": "done", "turn": 21, "output": "done", "gate": {"accepted": True, "message": "done"}}]
    texts = [{"turn": 0, "source": "gate", "text": "Done not yet accepted: fix `foo`"},
             {"turn": 0, "source": "gate", "text": "done"},
             {"turn": 5, "source": "cycle", "text": "you repeated a call"}]
    out = SA.retime_gate_texts(texts, calls)
    assert [h["turn"] for h in out] == [20, 21, 5]
    assert texts[0]["turn"] == 0                                     # the input is not changed


def test_repeated_identical_gate_messages_map_in_order():
    msg = "Done rejected: no file has been changed yet. Continue."
    calls = [{"tool": "done", "turn": t, "output": msg} for t in (14, 16, 26)]
    out = SA.retime_gate_texts([{"turn": 0, "source": "gate", "text": msg}] * 3, calls)
    assert [h["turn"] for h in out] == [14, 16, 26]


def test_an_unmatched_gate_message_keeps_its_turn():
    out = SA.retime_gate_texts([{"turn": 7, "source": "gate", "text": "something else"}],
                               [{"tool": "done", "turn": 9, "output": "done"}])
    assert out[0]["turn"] == 7


@need_final
@pytest.mark.parametrize("rid", FLAGGED)
def test_the_two_sweep_false_positives_clear(rid):
    run = _run(rid)
    t = _tasks()[run["task"]]
    assert any(h["source"] == "gate" and h["turn"] == 0 for h in run["res"]["harness_texts"])   # the logged bug
    leaks = SA.analyze(run, t, None)["leaks"]
    assert leaks["unprompted_refined"] == []
    assert not leaks["fail"]
