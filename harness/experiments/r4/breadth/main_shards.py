"""The breadth study's main-study run plan: 32 tasks × 2 arms × 3 seeds = 192 runs in 8 shards of 24.

    python -B -m harness.experiments.r4.breadth.main_shards [TASKS.json] [--check]

Approved by the user, 2026-11-30 (the main-study freeze). **The rule, deterministic, from the frozen task list only:**
- the four families in the order rename (`rename_hidden`), signature, move, delete; within a family, the tasks in the
  order of `tasks.json`'s task list;
- **shard k (1–8) takes the k-th task of each family**, in that family order: every shard has one task of each
  family;
- within a shard, a block per task and seed: the shard's four tasks in family order, each with seeds 401, 402, 403 in
  that order (12 blocks); every block runs both arms once;
- **the arms' order alternates by block:** block 1, 3, 5, … BASELINE_LSP first; block 2, 4, 6, … PRISM_GW_C first,
  so each arm runs first in 6 of a shard's 12 blocks (48 of the study's 96).

Written into the task file beside the task list, which is never changed: `design` (`breadth_main`), `stage`, `arms`,
`seeds`, `expected_runs` (192), `shards` ({"1": [[task, seed, arm], ...], ... "8": ...}), `shard_rule`. The task
list's sha256 (`tasks_sha256`, over `json.dumps(tasks, sort_keys=True)`) is checked before and after; the file's own
sha256 changes and is recorded separately (`AMENDMENTS.md`). Running it again on the written file changes nothing
(`--check` verifies that without writing).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FAMILIES = ("rename_hidden", "signature", "move", "delete")
ARMS = ("BASELINE_LSP", "PRISM_GW_C")
SEEDS = (401, 402, 403)
N_SHARDS = 8
RULE = ("shard k takes the k-th task of each family (rename_hidden, signature, move, delete; task-list order); blocks "
        "per task and seed (401, 402, 403) in that order; arms alternate by block, BASELINE_LSP first in odd blocks")


def list_sha(tasks: list) -> str:
    return hashlib.sha256(json.dumps(tasks, sort_keys=True).encode()).hexdigest()


def plan(tasks: list) -> dict:
    by = {f: [t["id"] for t in tasks if t["family"] == f] for f in FAMILIES}
    if sorted(t["family"] for t in tasks) != sorted(f for f in FAMILIES for _ in range(N_SHARDS)):
        raise SystemExit(f"expected {N_SHARDS} tasks in each of {FAMILIES}")
    shards = {}
    for k in range(N_SHARDS):
        runs, block = [], 0
        for f in FAMILIES:
            for seed in SEEDS:
                arms = ARMS if block % 2 == 0 else tuple(reversed(ARMS))
                runs += [[by[f][k], seed, a] for a in arms]
                block += 1
        shards[str(k + 1)] = runs
    return shards


def verify(doc: dict) -> list[str]:
    """Every check the freeze requires; the problems found (none: an empty list)."""
    p = []
    tasks, shards = doc["tasks"], doc["shards"]
    fam = {t["id"]: t["family"] for t in tasks}
    allruns = [tuple(r) for s in shards.values() for r in s]
    if len(allruns) != len(tasks) * len(ARMS) * len(SEEDS) or len(allruns) != doc.get("expected_runs"):
        p.append(f"{len(allruns)} planned runs")
    if len(set(allruns)) != len(allruns):
        p.append("a run is planned twice")
    if set(allruns) != {(t["id"], s, a) for t in tasks for s in SEEDS for a in ARMS}:
        p.append("not every task × seed × arm exactly once")
    for k, runs in shards.items():
        if len(runs) != 24:
            p.append(f"shard {k}: {len(runs)} runs")
        if sorted({fam[r[0]] for r in runs}) != sorted(FAMILIES):
            p.append(f"shard {k}: families {sorted({fam[r[0]] for r in runs})}")
        blocks = [runs[i:i + 2] for i in range(0, len(runs), 2)]
        if any({b[0][0], b[0][1]} != {b[1][0], b[1][1]} or {b[0][2], b[1][2]} != set(ARMS) for b in blocks):
            p.append(f"shard {k}: a block does not run both arms once for one task and seed")
        first = [b[0][2] for b in blocks]
        if first.count(ARMS[0]) != first.count(ARMS[1]):
            p.append(f"shard {k}: arms first {first.count(ARMS[0])} vs {first.count(ARMS[1])}")
    if list_sha(tasks) != doc["tasks_sha256"]:
        p.append("the task list's sha256 is not the recorded one")
    return p


def build(doc: dict) -> dict:
    out = dict(doc)
    out.update(design="breadth_main", stage="breadth_main", arms=list(ARMS), seeds=list(SEEDS),
               expected_runs=len(doc["tasks"]) * len(ARMS) * len(SEEDS), shards=plan(doc["tasks"]), shard_rule=RULE)
    return out


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    check = "--check" in argv
    path = next((a for a in argv if not a.startswith("--")), os.path.join(HERE, "tasks.json"))
    doc = json.load(open(path))
    before = list_sha(doc["tasks"])
    if before != doc["tasks_sha256"]:
        raise SystemExit(f"the task list's sha256 {before} is not the recorded {doc['tasks_sha256']}")
    new = build(doc)
    problems = verify(new)
    if problems:
        raise SystemExit("; ".join(problems))
    text = json.dumps(new, indent=1)
    if check:
        same = open(path).read() == text
        print(json.dumps({"file_matches_rule": same, "tasks_sha256": before}))
        return 0 if same else 1
    with open(path, "w") as fh:
        fh.write(text)                                 # as the file was written: no final newline
    print(json.dumps({"tasks_sha256": list_sha(new["tasks"]), "file_sha256": hashlib.sha256(
        text.encode()).hexdigest(), "runs": new["expected_runs"],
        "shards": {k: sorted({r[0] for r in v}, key=lambda t: [x["id"] for x in doc["tasks"]].index(t))
                   for k, v in new["shards"].items()}}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
