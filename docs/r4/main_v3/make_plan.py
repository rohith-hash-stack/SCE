"""The V3 main breadth study's run plan (docs/r4/main_v3/PLAN.md). Deterministic; writes plan.json.

    python -B docs/r4/main_v3/make_plan.py

- tasks: the frozen breadth task file's 32 tasks minus the two flagged defects (docs/r4/TASK_FLAGS.md) = 30;
- seeds 801, 802, 803 (disjoint from every earlier seed: breadth 401-403, Stage A/B 601-602, Phase 2 42-51);
- arms BASELINE_LSP and PRISM_GW_C, both under harness version 3 (V2 + loop breaker Step 1, `edit_lines` off);
- 90 (task, seed) blocks, each running both arms back to back in one session (paired within a session); the arm
  order alternates from block to block within a shard (counterbalanced; starting arm alternates by shard);
- 6 shards of 15 blocks (30 runs), blocks dealt round robin from the (task, seed) list sorted by task then seed, so a
  task's three seeds land in three different shards.
"""
import hashlib, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
TASKS = os.path.join(ROOT, "harness/experiments/r4/breadth/tasks.json")
TASKS_FILE_SHA = "b4e4f4f4be8e50d870ee2f499a48402bffb8c15d94f459fd35950c746d583fe4"
EXCLUDED = ["bd-delete-07", "bd-signature-07"]           # docs/r4/TASK_FLAGS.md
SEEDS = [801, 802, 803]
ARMS = ["BASELINE_LSP", "PRISM_GW_C"]
N_SHARDS = 6


def main():
    raw = open(TASKS, "rb").read()
    assert hashlib.sha256(raw).hexdigest() == TASKS_FILE_SHA, "the breadth task file is not the frozen one"
    doc = json.loads(raw)
    flags = open(os.path.join(ROOT, "docs/r4/TASK_FLAGS.md")).read()
    assert all(f"`{t}`" in flags for t in EXCLUDED)
    tasks = sorted(t["id"] for t in doc["tasks"] if t["id"] not in EXCLUDED)
    assert len(tasks) == 30
    blocks = [(t, s) for t in tasks for s in SEEDS]
    shards, block_plan = {}, {}
    for k in range(1, N_SHARDS + 1):
        mine = blocks[k - 1::N_SHARDS]
        runs, bl = [], []
        for j, (t, s) in enumerate(mine):
            order = ARMS if (j + k) % 2 == 0 else ARMS[::-1]
            bl.append([t, s, order])
            runs += [[t, s, a] for a in order]
        shards[str(k)], block_plan[str(k)] = runs, bl
    plan = {"design": "v3_main", "harness_version": 3, "line_edit": False, "loop_mask": False,
            "tasks": tasks, "excluded": EXCLUDED, "seeds": SEEDS, "arms": ARMS, "n_shards": N_SHARDS,
            "expected_runs": len(tasks) * len(SEEDS) * len(ARMS), "tasks_file": "harness/experiments/r4/breadth/tasks.json",
            "tasks_file_sha256": TASKS_FILE_SHA, "repo_urls": doc["repo_urls"],
            "shards": shards, "blocks": block_plan}
    assert sum(len(v) for v in shards.values()) == 180
    json.dump(plan, open(os.path.join(HERE, "plan.json"), "w"), indent=1)
    print(hashlib.sha256(open(os.path.join(HERE, "plan.json"), "rb").read()).hexdigest())


if __name__ == "__main__":
    main()
