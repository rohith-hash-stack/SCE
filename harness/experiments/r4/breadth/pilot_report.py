"""The breadth study's pilot report (`breadth/PILOT.md`): health, cost, edit fixes, the gateway, variance, the seed rule.

    python -B -m harness.experiments.r4.breadth.pilot_report RESULTS_DIR PILOT.json \
        [--phase3b 'reports/r4/phase3b_shard*'] [--sims 4000] [--out report.json]

Written before any pilot run; the pilot is on development tasks and never counts toward the primary result.

**Health** (Phase 3b's shard check, unchanged): more than 2 infrastructure deaths, or parse errors at 2% of turns or
more, fail. Also reported: missing runs, runs that exited with an error, endings per arm.

**Cost:** wall seconds per run (`pilot_runs.jsonl`, which includes each run's environment set-up), by arm; the run
hours projected for 192 and 320 runs at the pilot's mean.

**Edit fixes:** per arm, the runs where the rule applied at least once, and the total (`edit_fixes`).

**The gateway** (PRISM_GW_C): interventions by type, `done` blocks, blocked edits, start places, places pending at end.

**Outcomes:** per task and arm, descriptive only.

**Resolution, as the main study counts it** (`counting.py`, called here, so the two cannot disagree; user,
2026-11-29, Option A): per arm, the primary (`score.resolved` under the counting rule: an `error` or missing run is
not resolved), the secondary `resolved_and_completed` (resolved **and** a `done` the runner accepted), and each run's
ending (`done_accepted`, `turn_cap`, `budget`, `stuck_done`, `error`, `missing`) with how many resolve. `per_arm`'s
own `resolved`, the final tree's `score.resolved` as before, is kept unchanged; where it differs from the counting
rule's (an `error` run with a resolved tree), the difference is listed.

**Variance and the seed rule** (fixed here, before the pilot):
- `dup`, the identical-transcript share: within a task and arm, the runs whose (tool, arguments) sequence repeats an
  earlier seed's (Phase 3b's definition), as a share of the runs after each group's first. Pooled over Phase 3b's runs
  of p3-hidden-15 and p3-hidden-03 in BASELINE_LSP and PRISM_GW_C (`--phase3b`): the only multi-seed data in these arms
  at 60 turns. The pilot has one seed per task and arm, so it adds no pair.
- The simulated power (`power_sim.study`, the design's model, `--sims` studies per cell, rng seed 20261129) of
  32 tasks × 3 and × 5 seeds, at sd_task 1.5, delta 0.8 and 1.2, sd_effect 0.5 and 1.0, with that `dup`.
- **The rule: 5 seeds if the power of 32 × 3 at delta 1.2 falls below 0.80 for either sd_effect; otherwise 3.**
  (The design's figure was 0.82–0.88 with `dup` 0.)
- sd_task cannot be estimated from 6 tasks with one run per arm; it stays the design's assumption, with a sensitivity
  at 1.0 and 2.0 (reported, not part of the rule). Also reported: the pilot tasks where both arms had the same outcome.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import statistics
import sys

import numpy as np

from harness.experiments.r4.breadth.power_sim import study
from harness.experiments.r4.phase3b_analysis import _signature
from harness.experiments.r4.rebaseline_report import health

ARMS = ("BASELINE_LSP", "PRISM_GW_C")
DUP_TASKS = ("p3-hidden-15", "p3-hidden-03")
RULE = {"tasks": 32, "seeds": 3, "delta": 1.2, "sd_task": 1.5, "sd_effects": (0.5, 1.0), "min_power": 0.80}


def _runs(results: str, tasks: dict) -> list[dict]:
    out = []
    for path in sorted(glob.glob(os.path.join(results, "*.score.json"))):
        s = json.load(open(path))
        if s.get("task") not in tasks:
            continue
        log = path[:-len(".score.json")] + ".jsonl"
        recs = [json.loads(x) for x in open(log)] if os.path.exists(log) else []
        out.append({"run": s["run"], "task": s["task"], "arm": s["version"], "seed": s["seed"],
                    "family": tasks[s["task"]].get("family"), "outcome": s.get("outcome"),
                    "resolved": bool((s.get("score") or {}).get("resolved")), "turns": s.get("turns"),
                    "end": s.get("end"), "tokens": s.get("used_tokens"), "parse_errors": s.get("parse_errors", 0),
                    "edit_fixes": s.get("edit_fixes", 0), "gateway": s.get("gateway"), "signature": _signature(recs)})
    return out


def dup_share(paths: list[str]) -> dict:
    groups: dict[tuple, list] = {}
    for path in paths:
        name = os.path.basename(path)[:-len(".jsonl")]
        if name.count("__") != 2:
            continue
        tid, arm, seed = name.split("__")
        if tid in DUP_TASKS and arm in ARMS:
            groups.setdefault((tid, arm), []).append(_signature([json.loads(x) for x in open(path)]))
    pairs = sum(len(v) - 1 for v in groups.values())
    repeats = sum(len(v) - len(set(v)) for v in groups.values())
    return {"groups": {f"{t}|{a}": {"runs": len(v), "distinct": len(set(v))} for (t, a), v in sorted(groups.items())},
            "repeats": repeats, "after_first": pairs, "dup": repeats / pairs if pairs else 0.0}


def power_grid(dup: float, sims: int) -> list[dict]:
    rng = np.random.default_rng(20261129)
    rows = []
    for sd_task in (1.5, 1.0, 2.0):
        for seeds in (3, 5):
            for delta in (0.8, 1.2):
                for sde in (0.5, 1.0):
                    res = [study(rng, 32, seeds, 0.0, sd_task, delta, sde, dup=dup) for _ in range(sims)]
                    rows.append({"tasks": 32, "seeds": seeds, "sd_task": sd_task, "delta": delta, "sd_effect": sde,
                                 "mean_risk_difference": round(float(np.mean([r[1] for r in res])), 3),
                                 "power": round(float(np.mean([r[0] for r in res])), 3)})
    return rows


def report(results: str, pilot_path: str, phase3b: str | None, sims: int) -> dict:
    doc = json.load(open(pilot_path))
    tasks = {t["id"]: t for t in doc["tasks"]}
    runs = _runs(results, tasks)
    expected = {(tid, seed, arm) for tid, seed, arm in doc["shards"]["1"]}
    got = {(r["task"], r["seed"], r["arm"]) for r in runs}
    ok, h = health(results, pilot_path, doc["seeds"])
    starts = [json.loads(x) for x in open(os.path.join(results, "pilot_runs.jsonl"))] \
        if os.path.exists(os.path.join(results, "pilot_runs.jsonl")) else []
    secs = {}
    for rec in starts:
        if rec.get("rc") == 0 and "seconds" in rec:
            secs.setdefault(rec["run"].split("__")[1], []).append(rec["seconds"])
    allsec = [s for v in secs.values() for s in v]
    mean = statistics.mean(allsec) if allsec else None
    per_arm = {}
    for arm in ARMS:
        rs = [r for r in runs if r["arm"] == arm]
        ends: dict[str, int] = {}
        for r in rs:
            ends[str(r["end"])] = ends.get(str(r["end"]), 0) + 1
        gw: dict = {}
        if arm == "PRISM_GW_C":
            by: dict[str, int] = {}
            for r in rs:
                for k, v in ((r["gateway"] or {}).get("by_type") or {}).items():
                    by[k] = by.get(k, 0) + v
            gw = {"by_type": by,
                  "done_blocked": sum((r["gateway"] or {}).get("prevented_tool_calls", 0) for r in rs),
                  "edits_blocked": sum((r["gateway"] or {}).get("prevented_edits", 0) for r in rs),
                  "per_run": {r["task"]: {k: (r["gateway"] or {}).get(k) for k in
                                          ("places", "pending_at_end", "lookalikes_changed_at_end", "error")}
                              | {"start_places": len((r["gateway"] or {}).get("start_places") or [])} for r in rs}}
        per_arm[arm] = {"runs": len(rs), "resolved": sum(r["resolved"] for r in rs), "ends": ends,
                        "turns_mean": statistics.mean([r["turns"] for r in rs]) if rs else None,
                        "tokens_mean": statistics.mean([r["tokens"] or 0 for r in rs]) if rs else None,
                        "minutes_mean": round(statistics.mean(secs[arm]) / 60, 1) if secs.get(arm) else None,
                        "minutes_max": round(max(secs[arm]) / 60, 1) if secs.get(arm) else None,
                        "edit_fix_runs": sum(1 for r in rs if r["edit_fixes"]),
                        "edit_fixes": sum(r["edit_fixes"] for r in rs), "gateway": gw}
    outcomes = {tid: {r["arm"]: r["outcome"] for r in runs if r["task"] == tid} for tid in tasks}
    same = [tid for tid, o in outcomes.items() if len(o) == 2 and
            len({r["resolved"] for r in runs if r["task"] == tid}) == 1]
    d = dup_share(sorted(glob.glob(os.path.join(phase3b, "*.jsonl")))) if phase3b else {"dup": 0.0, "after_first": 0}
    grid = power_grid(d["dup"], sims)
    key = [g for g in grid if g["seeds"] == RULE["seeds"] and g["delta"] == RULE["delta"] and
           g["sd_task"] == RULE["sd_task"]]
    five = any(g["power"] < RULE["min_power"] for g in key)
    from harness.experiments.r4.breadth.counting import count
    counted = count(doc, [results])
    for arm in per_arm:
        c = counted["by_arm"].get(arm, {})
        per_arm[arm]["resolved_and_completed"] = c.get("resolved_and_completed", 0)
        per_arm[arm]["endings"] = {e: v["runs"] for e, v in counted["by_arm_ending"].get(arm, {}).items()}
    resolution = {"by_arm": counted["by_arm"], "by_arm_ending": counted["by_arm_ending"],
                  "by_arm_state": counted["by_arm_state"],
                  "primary_differs_from_tree": {a: per_arm[a]["resolved"] - counted["by_arm"][a]["resolved"]
                                                for a in per_arm if a in counted["by_arm"]
                                                and per_arm[a]["resolved"] != counted["by_arm"][a]["resolved"]}}
    return {"design": doc["design"], "tasks_sha256": doc["tasks_sha256"],
            "health": {"ok": ok and not (expected - got), **h, "missing": sorted(map(list, expected - got)),
                       "exited_with_error": [x["run"] for x in starts if x.get("rc") not in (0, None)]},
            "cost": {"run_hours": round(sum(allsec) / 3600, 2), "minutes_mean": round(mean / 60, 1) if mean else None,
                     "projected_run_hours": {n: round(mean * n / 3600, 1) for n in (192, 320)} if mean else None},
            "per_arm": per_arm, "resolution": resolution, "outcomes": outcomes,
            "tasks_same_outcome_both_arms": same,
            "variance": {"dup": d, "power": grid},
            "seed_rule": {"rule": RULE, "power_at_rule": key, "seeds": 5 if five else 3}}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    p.add_argument("results")
    p.add_argument("pilot")
    p.add_argument("--phase3b", help="a glob of Phase 3b's result folders, for the identical-transcript share")
    p.add_argument("--sims", type=int, default=4000)
    p.add_argument("--out")
    a = p.parse_args(argv)
    rep = report(a.results, a.pilot, a.phase3b, a.sims)
    if a.out:
        json.dump(rep, open(a.out, "w"), indent=1)
    print(json.dumps({k: rep[k] for k in ("health", "cost", "resolution", "seed_rule")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
