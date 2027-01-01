"""The breadth study's pilot (`DESIGN.md` section 10, step 3): 6 development tasks × 2 arms × 1 seed = 12 runs.

    python -B -m harness.experiments.r4.breadth.pilot_tasks OUT_DIR NAME=CLONE ...

**The tasks, by a rule fixed before any run** (development tasks only; none of the 32 held-out tasks):
- **rename:** p3-hidden-15 and p3-hidden-03, from `phase3/phase3b.json`: Phase 3b's two tasks, the only development
  tasks with several seeds in both arms at the 60-turn cap, so the pilot's runs can be set beside a known spread;
- **signature, move:** the first of each family in `phase2/tasks.json` (p2-signature-01, p2-move-01);
- **delete:** the first two Python delete tasks in `phase2/tasks.json` (r4s-delete-08, r4s-delete-09).

**The same preparation as the held-out tasks:**
- the turn sentence says 60 turns (`phase3_poc2_tasks._turns`; Phase 3b's two already do);
- a rename's target is named by its kind (`rename_wording`: p3-hidden-15's `SessionMiddleware` is a class);
- a delete whose reference change binds the target's name again is excluded (`delete_tasks.redefines`, departure 5).

**Admission:** the same dry run as the held-out tasks (`TASKS.md`, section 2). A task that fails is replaced by the next
in the same order; none was.

**Runs:** seed 400 (the main study uses 401–403). One shard, six task blocks; within a block both arms, the order
alternating, so that each arm runs first in three blocks.

Written: `OUT_DIR/pilot.json` (with the sha256 of its task list) and `OUT_DIR/pilot_gold/<id>.patch`, the answer keys
for the dry run, never given to a run.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys

from harness.experiments.r4.breadth.delete_tasks import gold_patch, redefines
from harness.experiments.r4.breadth.rename_wording import kind_of, reword
from harness.experiments.r4.phase3_poc2_tasks import _turns

R4 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RENAMES = ("p3-hidden-15", "p3-hidden-03")
OTHERS = ("p2-signature-01", "p2-move-01", "r4s-delete-08", "r4s-delete-09")
ARMS = ("BASELINE_LSP", "PRISM_GW_C")
SEED = 400


def build(clones: dict, gold_dir: str) -> dict:
    p3b = {t["id"]: t for t in json.load(open(os.path.join(R4, "phase3", "phase3b.json")))["tasks"]}
    p2doc = json.load(open(os.path.join(R4, "phase2", "tasks.json")))
    p2 = {t["id"]: t for t in p2doc["tasks"]}
    os.makedirs(gold_dir, exist_ok=True)
    tasks = []
    for tid in RENAMES:
        t = p3b[tid]
        t = reword(t, kind_of(clones[t["repo"]], t))
        shutil.copy(os.path.join(R4, "phase3", "gold", f"{tid}.patch"), os.path.join(gold_dir, f"{tid}.patch"))
        tasks.append(t)
    for tid in OTHERS:
        t = _turns(p2[tid])
        if t["family"] == "delete":
            patch = gold_patch(clones[t["repo"]], t)
            if redefines(patch, t["must_be_absent"].rsplit("::", 1)[1].rsplit(".", 1)[-1]):
                raise SystemExit(f"{tid}: excluded by the redefinition rule; take the next delete task")
            open(os.path.join(gold_dir, f"{tid}.patch"), "w").write(patch)
        else:
            shutil.copy(os.path.join(R4, "phase2", "gold", f"{tid}.patch"), os.path.join(gold_dir, f"{tid}.patch"))
        tasks.append(t)
    for t in tasks:
        assert "You have 60 turns in total" in t["prompt"], t["id"]
    urls = {**json.load(open(os.path.join(R4, "phase3", "phase3b.json")))["repo_urls"], **p2doc["repo_urls"]}
    order = []
    for i, t in enumerate(tasks):                      # each arm first in half the blocks
        arms = list(ARMS) if i % 2 == 0 else list(reversed(ARMS))
        order += [[t["id"], SEED, a] for a in arms]
    return {"design": "breadth_pilot", "stage": "breadth_pilot", "arms": list(ARMS), "seeds": [SEED],
            "expected_runs": len(tasks) * len(ARMS), "shards": {"1": order},
            "repo_urls": {r: urls[r] for r in sorted({t["repo"] for t in tasks})}, "tasks": tasks,
            "tasks_sha256": hashlib.sha256(json.dumps(tasks, sort_keys=True).encode()).hexdigest()}


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    out, clones = argv[0], dict(a.split("=", 1) for a in argv[1:])
    doc = build(clones, os.path.join(out, "pilot_gold"))
    with open(os.path.join(out, "pilot.json"), "w") as fh:
        json.dump(doc, fh, indent=1)
    print("pilot:", [t["id"] for t in doc["tasks"]], "sha256", doc["tasks_sha256"][:12], "runs", doc["expected_runs"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
