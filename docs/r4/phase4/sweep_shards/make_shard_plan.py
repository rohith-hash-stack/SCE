"""The frozen shard plan for the rest of the 72 x 3 sweep (NO_ANCHOR_DESIGN.md §16.27): the 122 (task, seed) pairs
that `bc582b4f` had not run, in 6 shards, both arms of a pair always together, each pair's arm order as the
pre-registered schedule gives it (`sweep.schedule`).

Balance: each pair weighs its measured wall time (the mean seconds of each of its two runs, task x arm, over the seeds
already run; `pilot_runs.jsonl` at the base commit). Pairs go largest first to the least-loaded shard (ties: the
lower shard id), then each shard runs its pairs in schedule order (seed 912's first, then 913's). Deterministic: it
reads only the base commit.

    python3 docs/r4/phase4/sweep_shards/make_shard_plan.py [--check | --write-cell]     (from the repository root)
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
BASE_COMMIT = "bc582b4f742e2c7cff08d73c51e3259a29ef4cff"
CODE_COMMIT = "d67c1d5b26a5c8aea7b08add483535a55b44f071"
BASE_RESULTS = "reports/task_general/phase4/noanchor/phase_b/sweep_v2"
NUM_SHARDS = 6
OUT = os.path.join(ROOT, "docs/r4/phase4/sweep_shards/shard_plan.json")


def _git(*args) -> str:
    return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True, check=True).stdout


def base_state(commit: str = BASE_COMMIT) -> tuple[list[dict], set[str], list[dict]]:
    """(the schedule, the finished run ids, the per-run wall-time records) as the base commit holds them."""
    sched = json.loads(_git("show", f"{commit}:{BASE_RESULTS}/schedule.json"))["pairs"]
    names = _git("ls-tree", "--name-only", f"{commit}:{BASE_RESULTS}").split()
    done = {n[: -len(".score.json")] for n in names if n.endswith(".score.json")}
    runs = [json.loads(x) for x in _git("show", f"{commit}:{BASE_RESULTS}/pilot_runs.jsonl").splitlines() if x]
    return sched, done, runs


def run_id(p: dict, arm: str) -> str:
    return f"{p['task']}__{arm}__{p['seed']}"


KEYS = ("seed", "task", "family", "repo", "arms")          # what the cell embeds and runs (est_seconds is a note)
CELL = os.path.join(ROOT, "kaggle/noanchor_v2_sweep_shard_cell.py")


def embedded(shards: dict) -> dict:
    return {k: [{f: x[f] for f in KEYS} for x in v] for k, v in shards.items()}


def plan_sha(shards: dict) -> str:
    """sha256 of the plan as the cell embeds it (the cell's `plan_sha` computes the same)."""
    return hashlib.sha256(json.dumps(embedded(shards), sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def cell_literal(shards: dict) -> str:
    """The plan as the cell's SHARD_PLAN literal: one pair per line."""
    lines = ["{"]
    for k, v in embedded(shards).items():
        lines.append(f'    "{k}": [')
        lines += [f"        {json.dumps(x)}," for x in v]
        lines.append("    ],")
    return "\n".join(lines) + "\n}"


def write_cell(plan: dict, cell: str = CELL) -> None:
    import re
    src = open(cell).read()
    src = re.sub(r'^SHARD_PLAN_SHA = "[0-9a-f]+"$', f'SHARD_PLAN_SHA = "{plan["shards_sha256"]}"', src, count=1,
                 flags=re.M)
    start = src.index("SHARD_PLAN = {")
    end = src.index("\nSHARD_KEYS = ")
    src = src[:start] + "SHARD_PLAN = " + cell_literal(plan["shards"]) + src[end:]
    open(cell, "w").write(src)


def make(commit: str = BASE_COMMIT, num_shards: int = NUM_SHARDS) -> dict:
    sched, done, runs = base_state(commit)
    idx = {(p["task"], p["seed"]): i for i, p in enumerate(sched)}
    finished = [p for p in sched if all(run_id(p, a) in done for a in p["arms"])]
    half = [p for p in sched if sum(run_id(p, a) in done for a in p["arms"]) == 1]
    remaining = [p for p in sched if not any(run_id(p, a) in done for a in p["arms"])]
    if half or len(finished) + len(remaining) != len(sched):
        raise SystemExit(f"the base commit has half-finished pairs: {[(p['task'], p['seed']) for p in half]}")
    secs: dict[tuple[str, str], list[float]] = {}
    for r in runs:
        if r.get("rc") == 0 and r["run"] in done:
            t, a, _s = r["run"].rsplit("__", 2)
            secs.setdefault((t, a), []).append(float(r["seconds"]))
    est = {}
    for p in remaining:
        est[(p["task"], p["seed"])] = round(sum(sum(secs[(p["task"], a)]) / len(secs[(p["task"], a)])
                                                for a in p["arms"]), 1)
    load = [0.0] * num_shards
    members: list[list[dict]] = [[] for _ in range(num_shards)]
    for p in sorted(remaining, key=lambda p: (-est[(p["task"], p["seed"])], idx[(p["task"], p["seed"])])):
        k = min(range(num_shards), key=lambda i: (load[i], i))
        members[k].append(p)
        load[k] += est[(p["task"], p["seed"])]
    shards = {str(k): [{"seed": p["seed"], "task": p["task"], "family": p["family"], "repo": p["repo"],
                        "arms": p["arms"], "est_seconds": est[(p["task"], p["seed"])]}
                       for p in sorted(m, key=lambda p: idx[(p["task"], p["seed"])])]
              for k, m in enumerate(members)}
    return {"version": "noanchor_sweep_v2_shards", "base_commit": commit, "code_commit": CODE_COMMIT,
            "base_results": BASE_RESULTS, "num_shards": num_shards,
            "finished_pairs": len(finished), "finished_runs": 2 * len(finished),
            "remaining_pairs": len(remaining), "remaining_runs": 2 * len(remaining),
            "est_hours": {k: round(sum(x["est_seconds"] for x in v) / 3600, 2) for k, v in shards.items()},
            "shards": shards, "shards_sha256": plan_sha(shards)}


if __name__ == "__main__":
    plan = make()
    if "--check" in sys.argv:
        same = json.load(open(OUT)) == plan
        print("shard_plan.json is current" if same else "shard_plan.json DIFFERS from the base commit's plan")
        raise SystemExit(0 if same else 1)
    json.dump(plan, open(OUT, "w"), indent=1)
    if "--write-cell" in sys.argv:
        write_cell(plan)
    print(json.dumps({k: plan[k] for k in ("finished_pairs", "remaining_pairs", "est_hours", "shards_sha256")}))
