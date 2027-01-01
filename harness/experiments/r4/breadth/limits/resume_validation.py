"""Proposals 2 and 3 end to end (`FINAL_STATE.md` section 9): the real runner, a real task, real failures.

    python -B -m harness.experiments.r4.breadth.limits.resume_validation OUT_DIR CLONE CACHE

The task: p2-signature-01 (werkzeug), the answer key replayed by a scripted model, PRISM_GW_C, the study's flags
(`--guards --edit-fix --gateway-families`, feedback on, ledger on, as `phase2_dryrun`).

| Scenario | What is done | Must hold |
|---|---|---|
| A normal | one run | resolved; a final-state record and an environment record; no `attempts/` |
| B scoring crash, record kept | `score` raises once; the run is started again with a model that fails if called | the first attempt: a summary, a record, `error.json` at `scoring`, no score file. The second: resumed from the record (the loop not run again), its files copied to `attempts/<run>.1` (`resume`), its score equal to A's |
| C scoring crash, no record | as B, without `--record-final` | the second start is refused (`ResumeError`, `error.json` at `resume`): no score file, the start state never scored |
| D interrupted mid-loop | the model raises an exception the runner does not catch (as a killed session) on its 4th call; started again with the full script | the first attempt's partial transcript moved to `attempts/<run>.1` (`rerun`, "cut off"); the second's score equal to A's |
| E killed during scoring | a child process runs the attempt; it is killed (SIGKILL) once its loop summary exists and before its score file; started again | resumed from the record; score equal to A's |

Scores are compared after leaving out the fields that differ between any two runs (`seconds`, timings, memory, scratch
paths: `final_state._normalise`) and the `resumed` marker.
"""
from __future__ import annotations

import json
import multiprocessing
import os
import shutil
import signal
import sys
import time

from harness.experiments.r3.dryrun import Script
from harness.experiments.r4.final_state import _normalise
from harness.experiments.r4.phase2_dryrun import gold_calls, gold_contents

TASKS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pilot.json")
GOLD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pilot_gold")
TID, ARM, SEED = "p2-signature-01", "PRISM_GW_C", 42
RUN = f"{TID}__{ARM}__{SEED}"


class Interrupt(BaseException):
    """Not an Exception: the runner's handler does not catch it, as with a killed session."""


class NoModel:
    def __call__(self, msgs, seed):
        raise AssertionError("the model was called: the loop ran again")


class FailAt(Script):
    def __init__(self, calls, n):
        super().__init__(calls)
        self.left = n

    def __call__(self, msgs, seed):
        self.left -= 1
        if self.left < 0:
            raise Interrupt()
        return super().__call__(msgs, seed)


def _task():
    return next(t for t in json.load(open(TASKS))["tasks"] if t["id"] == TID)


def _calls(task, clone):
    return gold_calls(task, gold_contents(clone, task, open(os.path.join(GOLD, f"{TID}.patch")).read()), ARM)


def _run(task, clone, out, cache, model, record_final=True):
    from harness.experiments.r3.runner import run_task
    return run_task(task, ARM, SEED, clone, out, cache, model, 60, ledger=True, feedback=True, guards=True,
                    edit_fix=True, gateway_families=True, record_final=record_final)


def _cmp(res, ref):
    strip = lambda r: _normalise({k: v for k, v in r.items() if k != "resumed"})
    return strip(res) == strip(ref)


def _child(task, clone, out, cache):
    """Scenario E's first attempt, in its own process: scoring blocks until the parent kills it."""
    import harness.experiments.r3.runner as runner

    def blocked(*a, **k):
        open(os.path.join(out, "scoring_started"), "w").close()
        time.sleep(3600)
    runner.score = blocked
    _run(task, clone, out, cache, Script(_calls(task, clone)))


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    base, clone, cache = argv[0], os.path.abspath(argv[1]), argv[2]
    shutil.rmtree(base, ignore_errors=True)
    task = _task()
    import harness.experiments.r3.runner as runner
    real_score = runner.score
    rows = {}

    # A
    out = os.path.join(base, "A")
    ref = _run(task, clone, out, cache, Script(_calls(task, clone)))
    env = json.load(open(os.path.join(out, "final_state", RUN + ".env.json")))
    rows["A"] = {"outcome": ref["outcome"], "resolved": ref["score"]["resolved"],
                 "final_state": os.path.exists(os.path.join(out, "final_state", RUN + ".final.json")),
                 "env": {k: env[k] for k in ("python_executable_version", "uv", "install_strategy", "freeze_sha256")},
                 "attempts": os.path.exists(os.path.join(out, "attempts"))}

    # B and C
    for name, record in (("B", True), ("C", False)):
        out = os.path.join(base, name)
        calls = {"n": 0}

        def failing(*a, **k):
            calls["n"] += 1
            raise RuntimeError("injected: scoring failed")
        runner.score = failing
        try:
            _run(task, clone, out, cache, Script(_calls(task, clone)), record_final=record)
            first = "no error"
        except RuntimeError:
            first = json.load(open(os.path.join(out, RUN + ".error.json")))["stage"]
        runner.score = real_score
        after_first = {"summary": os.path.exists(os.path.join(out, RUN + ".json")),
                       "record": os.path.exists(os.path.join(out, "final_state", RUN + ".final.json")),
                       "score_file": os.path.exists(os.path.join(out, RUN + ".score.json")), "error_stage": first}
        try:
            res = _run(task, clone, out, cache, NoModel(), record_final=record)
            second = {"score_equal_A": _cmp(res, ref), "resumed": res.get("resumed"),
                      "attempt": json.load(open(os.path.join(out, "attempts", RUN + ".1", "attempt.json")))["kind"]}
        except Exception as exc:
            second = {"refused": type(exc).__name__, "error_stage":
                      json.load(open(os.path.join(out, RUN + ".error.json")))["stage"],
                      "score_file": os.path.exists(os.path.join(out, RUN + ".score.json")),
                      "attempt": json.load(open(os.path.join(out, "attempts", RUN + ".1", "attempt.json")))["kind"]}
        rows[name] = {"first_attempt": after_first, "second_attempt": second}

    # D
    out = os.path.join(base, "D")
    try:
        _run(task, clone, out, cache, FailAt(_calls(task, clone), 3))
    except Interrupt:
        pass
    partial = sum(1 for _ in open(os.path.join(out, RUN + ".jsonl")))
    res = _run(task, clone, out, cache, Script(_calls(task, clone)))
    att = json.load(open(os.path.join(out, "attempts", RUN + ".1", "attempt.json")))
    rows["D"] = {"first_attempt_turns": partial, "attempt": att["kind"], "reason": att["reason"],
                 "kept_transcript": os.path.exists(os.path.join(out, "attempts", RUN + ".1", RUN + ".jsonl")),
                 "score_equal_A": _cmp(res, ref)}

    # E
    out = os.path.join(base, "E")
    os.makedirs(out)
    p = multiprocessing.get_context("fork").Process(target=_child, args=(task, clone, out, cache))
    p.start()
    while not os.path.exists(os.path.join(out, "scoring_started")):
        time.sleep(0.5)
        if not p.is_alive():
            break
    os.kill(p.pid, signal.SIGKILL)
    p.join()
    killed = {"summary": os.path.exists(os.path.join(out, RUN + ".json")),
              "record": os.path.exists(os.path.join(out, "final_state", RUN + ".final.json")),
              "score_file": os.path.exists(os.path.join(out, RUN + ".score.json"))}
    os.remove(os.path.join(out, "scoring_started"))
    res = _run(task, clone, out, cache, NoModel())
    rows["E"] = {"after_kill": killed, "resumed": res.get("resumed"), "score_equal_A": _cmp(res, ref),
                 "attempt": json.load(open(os.path.join(out, "attempts", RUN + ".1", "attempt.json")))["kind"]}

    for k, v in rows.items():
        print(k, json.dumps(v))
    json.dump(rows, open(os.path.join(base, "resume_validation.json"), "w"), indent=1)
    ok = (rows["A"]["resolved"] and rows["A"]["final_state"] and not rows["A"]["attempts"]
          and rows["B"]["second_attempt"].get("score_equal_A") and rows["B"]["second_attempt"]["attempt"] == "resume"
          and rows["C"]["second_attempt"].get("refused") == "ResumeError"
          and not rows["C"]["second_attempt"]["score_file"]
          and rows["D"]["score_equal_A"] and rows["D"]["attempt"] == "rerun"
          and rows["E"]["score_equal_A"] and rows["E"]["after_kill"]["summary"] and not rows["E"]["after_kill"]["score_file"])
    print("ALL SCENARIOS PASS" if ok else "A SCENARIO FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
