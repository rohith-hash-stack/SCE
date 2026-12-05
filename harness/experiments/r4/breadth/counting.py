"""The breadth study's primary counting rule and its secondary outcome (user, 2026-11-29; `AMENDMENT_DRAFT.md`
section 3; `DESIGN.md` sections 7 and 8)

    python -B -m harness.experiments.r4.breadth.counting PLAN.json 'RESULTS_GLOB' [--out runs.json]

**Every planned run counts exactly once,** at its last permitted attempt. The plan is the task file's `shards`
(`[task, seed, arm]`), so a run that never started is still counted.

| A planned run's state | Primary: resolved? | Sensitivity analysis |
|---|---|---|
| a score file, any outcome but `error` | `score.resolved`, the final tree's: the agent need not have called `done` (a run at the turn cap, the budget or `stuck_done` with a resolved tree counts) | as the primary |
| a score file with outcome `error` (the model call failed inside the loop) | **no** | left out |
| no score file after the permitted re-run (an infrastructure death, a session cut, a refused resume) | **no** | left out |

**Attempts:** a model attempt is the first start and each `rerun` kept in `attempts/` (`r3/attempts.py`); a `resume`
(the loop's final state scored again after its scoring stopped) continues an attempt and is not a new one. **The
permitted attempts are the first and one re-run** (the cell's existing re-run). A run with more is flagged
`protocol_deviation`; its result still counts, the deviation is listed.

**Per task:** each arm's share of resolved runs over its planned runs (primary), or over its runs left in
(sensitivity); a task with no runs left in an arm is left out of the sensitivity analysis and listed.

**Secondary, never part of the primary count** (user, 2026-11-29, Option A):
- `resolved_and_completed`: primary `resolved` **and** the run ended with a `done` the runner accepted (`end ==
  "done"`: not blocked by the gateway, accepted by the done gate). The runner's own `outcome == "resolved"`.
- `ending`, one per planned run: `done_accepted`, `turn_cap`, `budget`, `stuck_done`, `error` (the model call
  failed, or any other end: `loop.stop_kind`'s mapping) or `missing` (no score file).
- Per arm, the count of each ending, with how many of them are primary-resolved, and, descriptively, how many final
  trees `score.resolved` passes whatever the counting rule (an `error` run's tree, for instance).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys

PERMITTED_ATTEMPTS = 2
ENDINGS = ("done_accepted", "turn_cap", "budget", "stuck_done", "error", "missing")


def ending(s: dict | None) -> str:
    """How a planned run ended, from the runner's own `end` (`loop.stop_kind`'s mapping); `missing` without a score."""
    if s is None:
        return "missing"
    end = s.get("end")
    if end == "done":
        return "done_accepted"
    if end in ("turn_cap", "budget", "stuck_done"):
        return end
    return "error"


def _attempts(results: str, run_id: str) -> list[dict]:
    out = []
    for p in sorted(glob.glob(os.path.join(results, "attempts", glob.escape(run_id) + ".*", "attempt.json"))):
        out.append(json.load(open(p)))
    return sorted(out, key=lambda a: a["n"])


def run_status(results_dirs: list[str], task: str, seed: int, arm: str) -> dict:
    from harness.experiments.r3.attempts import run_files
    run_id = f"{task}__{arm}__{seed}"
    d = next((x for x in results_dirs if os.path.exists(os.path.join(x, run_id + ".score.json")) or run_files(x, run_id)
              or glob.glob(os.path.join(x, "attempts", glob.escape(run_id) + ".*"))), None)
    att = _attempts(d, run_id) if d else []
    reruns = sum(1 for a in att if a["kind"] == "rerun")
    resumes = sum(1 for a in att if a["kind"] in ("resume", "resume_refused"))
    s = json.load(open(os.path.join(d, run_id + ".score.json"))) \
        if d and os.path.exists(os.path.join(d, run_id + ".score.json")) else None
    err = json.load(open(os.path.join(d, run_id + ".error.json"))) \
        if d and os.path.exists(os.path.join(d, run_id + ".error.json")) else None
    current = s is not None or bool(d and run_files(d, run_id))     # the latest attempt left files in place
    if s is None:
        state = "missing"
        reason = (err or {}).get("stage") or ("never started" if d is None else
                                              "cut off (a transcript, no error record)" if current else "no score file")
    elif s.get("outcome") == "error":
        state, reason = "error", str(s.get("end"))
    else:
        state, reason = "scored", s.get("outcome")
    model_attempts = reruns + (1 if current else 0)
    resolved = bool(s is not None and state == "scored" and (s.get("score") or {}).get("resolved"))   # the primary
    end = ending(s)
    return {"run": run_id, "task": task, "seed": seed, "arm": arm, "state": state, "reason": reason,
            "outcome": (s or {}).get("outcome"), "resolved": resolved,
            # secondary (never part of the primary count): the primary, and a done the runner accepted
            "ending": end, "resolved_and_completed": resolved and end == "done_accepted",
            "tree_resolved": bool(s is not None and (s.get("score") or {}).get("resolved")),        # descriptive
            "in_sensitivity": state == "scored", "model_attempts": model_attempts, "resumes": resumes,
            "resumed": bool((s or {}).get("resumed")), "protocol_deviation": model_attempts > PERMITTED_ATTEMPTS}


def count(plan: dict, results_dirs: list[str]) -> dict:
    runs = [run_status(results_dirs, t, int(seed), arm) for shard in plan["shards"].values() for t, seed, arm in shard]
    arms = sorted({r["arm"] for r in runs})
    tasks = sorted({r["task"] for r in runs})
    per_task, left_out = {}, []
    for t in tasks:
        row = {}
        for a in arms:
            rs = [r for r in runs if r["task"] == t and r["arm"] == a]
            kept = [r for r in rs if r["in_sensitivity"]]
            row[a] = {"planned": len(rs), "resolved": sum(r["resolved"] for r in rs),
                      "primary_rate": sum(r["resolved"] for r in rs) / len(rs) if rs else None,
                      "sensitivity_n": len(kept),
                      "sensitivity_rate": sum(r["resolved"] for r in kept) / len(kept) if kept else None,
                      "resolved_and_completed": sum(r["resolved_and_completed"] for r in rs),
                      "secondary_rate": sum(r["resolved_and_completed"] for r in rs) / len(rs) if rs else None}
        if any(row[a]["sensitivity_rate"] is None for a in arms):
            left_out.append(t)
        per_task[t] = row
    by_state = {a: {st: sum(1 for r in runs if r["arm"] == a and r["state"] == st)
                    for st in ("scored", "error", "missing")} for a in arms}
    by_ending = {a: {e: {"runs": sum(1 for r in runs if r["arm"] == a and r["ending"] == e),
                         "resolved": sum(1 for r in runs if r["arm"] == a and r["ending"] == e and r["resolved"]),
                         "tree_resolved": sum(1 for r in runs if r["arm"] == a and r["ending"] == e and r["tree_resolved"])}
                     for e in ENDINGS} for a in arms}
    by_arm = {a: {"planned": sum(1 for r in runs if r["arm"] == a),
                  "resolved": sum(r["resolved"] for r in runs if r["arm"] == a),
                  "resolved_and_completed": sum(r["resolved_and_completed"] for r in runs if r["arm"] == a)}
              for a in arms}
    return {"runs": runs, "per_task": per_task, "by_arm_state": by_state,
            "by_arm": by_arm, "by_arm_ending": by_ending,
            "sensitivity_tasks_left_out": left_out,
            "protocol_deviations": [r["run"] for r in runs if r["protocol_deviation"]],
            "resumed_runs": [r["run"] for r in runs if r["resumed"]]}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    p.add_argument("plan")
    p.add_argument("results", help="a results folder, or a glob of shard folders")
    p.add_argument("--out")
    a = p.parse_args(argv)
    dirs = sorted(glob.glob(a.results)) or [a.results]
    rep = count(json.load(open(a.plan)), dirs)
    if a.out:
        json.dump(rep, open(a.out, "w"), indent=1)
    print(json.dumps({k: rep[k] for k in ("by_arm", "by_arm_state", "by_arm_ending", "sensitivity_tasks_left_out",
                                          "protocol_deviations", "resumed_runs")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
