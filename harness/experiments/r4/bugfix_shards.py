"""Shard manifest for comparison 2, Option C (docs/r4/phase3/STUDY_PLAN.md §8; BUGFIX_TASKS_V2.md §5).

127 bug-fix tasks x 1 seed x arms R and T. The capped 81 (`tasks_bugfix_v2.json`) fill the first shards, the 46 reserve
tasks the rest. Within each group, tasks are dealt to shards in a snake order by their start run_tests seconds (slowest
first, ties broken by a seeded shuffle) so that slow tasks and repos spread across shards. The arm order alternates
within a shard and across shards (the confirmation study's layout).

    python -m harness.experiments.r4.bugfix_shards <tasks_bugfix_v2.json> <tasks_bugfix_v2_all.json> <out plan.json>
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import sys

SEED = 907                    # the model seed: new, disjoint from 901-906, 801-803, 401-403, 601-602, 42-51
ARMS = ("PRISM_GW_R", "PRISM_GW_T")
MAX_PAIRS = 10                # per shard (sizing in STUDY_PLAN §8)
WEEKS = ((1, 5), (6, 10), (11, 14))   # shard ranges per Kaggle week (~30 GPU-h each)
PAIR_MIN, SLOW_PAIR_MIN, SESSION_OVERHEAD_MIN = 25.0, 55.0, 30.0


def _deal(tasks: list[dict], n_shards: int, rng: random.Random) -> list[list[dict]]:
    tasks = list(tasks)
    rng.shuffle(tasks)
    tasks.sort(key=lambda t: -t["v2_meta"]["start_run_tests_seconds"])     # stable: the shuffle breaks ties
    shards: list[list[dict]] = [[] for _ in range(n_shards)]
    for i, t in enumerate(tasks):
        r, k = divmod(i, n_shards)
        shards[k if r % 2 == 0 else n_shards - 1 - k].append(t)
    return shards


def build(capped: list[dict], all_tasks: list[dict]) -> dict:
    capped_ids = {t["id"] for t in capped}
    reserve = sorted((t for t in all_tasks if t["id"] not in capped_ids), key=lambda t: t["id"])
    assert capped_ids <= {t["id"] for t in all_tasks}
    rng = random.Random(SEED)
    groups = [("capped_81", sorted(capped, key=lambda t: t["id"])), ("reserve_46", reserve)]
    shards, n = [], 0
    for name, tasks in groups:
        for block in _deal(tasks, math.ceil(len(tasks) / MAX_PAIRS), rng):
            n += 1
            week = next(w for w, (a, b) in enumerate(WEEKS, 1) if a <= n <= b)
            pairs = [{"task_id": t["id"], "repo": t["repo"], "seed": SEED,
                      "arm_order": list(ARMS if (i + n) % 2 == 0 else ARMS[::-1])} for i, t in enumerate(block)]
            shards.append({"shard": n, "group": name, "week": week, "pairs": pairs,
                           "expected_hours": round((len(pairs) * PAIR_MIN + SESSION_OVERHEAD_MIN) / 60, 2),
                           "slowest_decile_hours": round((len(pairs) * SLOW_PAIR_MIN + SESSION_OVERHEAD_MIN) / 60, 2)})
    weeks = {}
    for s in shards:
        w = weeks.setdefault(s["week"], {"shards": [], "pairs": 0, "expected_gpu_hours": 0.0})
        w["shards"].append(s["shard"])
        w["pairs"] += len(s["pairs"])
        w["expected_gpu_hours"] = round(w["expected_gpu_hours"] + s["expected_hours"], 2)
    for w in weeks.values():
        w["gpu_hours_if_35pct_slower"] = round((w["pairs"] * PAIR_MIN * 1.35 + len(w["shards"]) * SESSION_OVERHEAD_MIN)
                                               / 60, 2)
    sha = lambda ts: hashlib.sha256(json.dumps(ts, sort_keys=True).encode()).hexdigest()   # noqa: E731
    return {"design": "Option C: 127 tasks x 1 seed, arms R and T (STUDY_PLAN.md §8)", "seed": SEED, "arms": list(ARMS),
            "max_pairs_per_shard": MAX_PAIRS,
            "pace_minutes": {"pair_mean": PAIR_MIN, "pair_slowest_decile": SLOW_PAIR_MIN,
                             "session_overhead": SESSION_OVERHEAD_MIN},
            "task_files": {"capped_81": {"path": "harness/experiments/r4/bugfix/tasks_bugfix_v2.json",
                                         "task_list_sha256": sha(capped)},
                           "all_127": {"path": "harness/experiments/r4/bugfix/tasks_bugfix_v2_all.json",
                                       "task_list_sha256": sha(all_tasks)}},
            "weeks": weeks, "shards": shards}


def main(argv=None) -> int:
    a = argv or sys.argv[1:]
    capped = json.load(open(a[0]))["tasks"]
    all_tasks = json.load(open(a[1]))["tasks"]
    plan = build(capped, all_tasks)
    json.dump(plan, open(a[2], "w"), indent=1)
    for s in plan["shards"]:
        print(s["shard"], s["group"], "week", s["week"], len(s["pairs"]), "pairs", s["expected_hours"], "h,",
              s["slowest_decile_hours"], "h slowest")
    print(json.dumps(plan["weeks"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
