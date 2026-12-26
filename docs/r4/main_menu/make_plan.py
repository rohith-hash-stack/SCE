"""The menu study's run plan (docs/r4/main_menu/PLAN.md). Deterministic; writes plan.json.

    python -B docs/r4/main_menu/make_plan.py

- tasks: `tasks_v4.json`'s 30 tasks (the breadth tasks minus the two flagged defects, with the p3-hidden-07 fix and the
  text-uses sentence in the rename/move prompts; docs/r4/TASK_FLAGS.md);
- seeds 901, 902, 903 (disjoint from every earlier seed: V3 main 801-803, breadth 401-403, Stage A/B 601-602,
  Phase 2 42-51);
- arms BASELINE_LSP and PRISM_GW_M, both under harness version 3;
- 90 (task, seed) blocks, each running both arms back to back in one session; the arm order alternates from block
  to block within a shard (starting arm alternates by shard);
- two waves of 15-block (30-run) shards:
  - wave 1 = shards 1-2, seed 901: the 30 tasks sorted, dealt round robin into 2 shards;
  - wave 2 = shards 3-6, seeds 902-903: the 60 (task, seed) blocks sorted by task then seed, dealt round robin into 4
    shards, so a task's two seeds land in different shards.
"""
import hashlib, json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
TASKS = "harness/experiments/r4/breadth/tasks_v4.json"
TASKS_FILE_SHA = "c4aaa233a28f028ef67e7ca6a50078359edc07293c1cb9b2a5394a65a6534174"
TASKS_SHA = "fc84e680bc516c132a0760f8ae686e0c46b0d6b420bbba9f7ff7ba5095c9f850"     # sha256 of the sorted-keys task list
CODE_BASE = "727926d3"            # amendment 1 (AMENDMENT_1.md): the second pin's code (first pin: fce29198)
TREES = {"src": "5ec793ac0850dc3b376c4f8c06dc35f4d64e2c3b", "harness": "4a2db9dec25248c84f05101157842819bcd70476"}
EXCLUDED = ["bd-delete-07", "bd-signature-07"]           # docs/r4/TASK_FLAGS.md (already absent from the file)
WAVES = {1: {"seeds": [901], "shards": [1, 2]}, 2: {"seeds": [902, 903], "shards": [3, 4, 5, 6]}}
SEEDS = [901, 902, 903]
ARMS = ["BASELINE_LSP", "PRISM_GW_M"]


def main():
    for tree, want in TREES.items():
        got = subprocess.run(["git", "rev-parse", f"HEAD:{tree}"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        assert got == want, f"{tree} tree {got} is not the reviewed one ({CODE_BASE}): {want}"
    raw = open(os.path.join(ROOT, TASKS), "rb").read()
    assert hashlib.sha256(raw).hexdigest() == TASKS_FILE_SHA, "the task file is not the reviewed tasks_v4.json"
    doc = json.loads(raw)
    assert hashlib.sha256(json.dumps(doc["tasks"], sort_keys=True).encode()).hexdigest() == TASKS_SHA
    tasks = sorted(t["id"] for t in doc["tasks"])
    assert len(tasks) == 30 and not set(tasks) & set(EXCLUDED)
    shards, block_plan, wave_of = {}, {}, {}
    for wave, spec in WAVES.items():
        blocks = [(t, s) for t in tasks for s in spec["seeds"]]
        n = len(spec["shards"])
        for i, k in enumerate(spec["shards"]):
            runs, bl = [], []
            for j, (t, s) in enumerate(blocks[i::n]):
                order = ARMS if (j + k) % 2 == 0 else ARMS[::-1]
                bl.append([t, s, order])
                runs += [[t, s, a] for a in order]
            shards[str(k)], block_plan[str(k)], wave_of[str(k)] = runs, bl, wave
    plan = {"design": "menu_main", "harness_version": 3, "line_edit": False, "loop_mask": False,
            "code_base": CODE_BASE, "trees": TREES,
            "tasks": tasks, "excluded": EXCLUDED, "seeds": SEEDS, "arms": ARMS, "n_shards": len(shards),
            "waves": {str(w): s for w, s in WAVES.items()}, "wave_of_shard": wave_of,
            "expected_runs": len(tasks) * len(SEEDS) * len(ARMS), "tasks_file": TASKS,
            "tasks_file_sha256": TASKS_FILE_SHA, "tasks_sha256": TASKS_SHA, "repo_urls": doc["repo_urls"],
            "shards": shards, "blocks": block_plan}
    allruns = [tuple(x) for v in shards.values() for x in v]
    assert len(allruns) == 180 == len(set(allruns))
    assert all(len(v) == 30 for v in shards.values())
    json.dump(plan, open(os.path.join(HERE, "plan.json"), "w"), indent=1)
    print(hashlib.sha256(open(os.path.join(HERE, "plan.json"), "rb").read()).hexdigest())


if __name__ == "__main__":
    main()
