"""The confirmation study's run plan (docs/r4/confirm/PLAN.md). Deterministic; writes plan.json.

    python -B docs/r4/confirm/make_plan.py

- tasks: `tasks_v4.json`'s 30 tasks, as in the menu study;
- seeds 904, 905, 906 (disjoint from every earlier seed: menu study and pilot 901-903, V3 main 801-803, breadth
  401-403, Stage A/B 601-602, Phase 2 42-51);
- arms BASELINE_LSP and PRISM_GW_N, both under harness version 3, at code commit c7f91626 (PRISM_GW_N with the loop
  fixes F1-F5, docs/r4/main_menu/LOOPFIX_VERIFY.md). The study's results live apart from the pilot's
  (`reports/r4/pilot_n`, commit 1a0498ee): `reports/r4/confirm_shard1..6`;
- the menu study's layout: 90 (task, seed) blocks, both arms back to back in one session, the arm order alternating;
  wave 1 = shards 1-2 (seed 904), wave 2 = shards 3-6 (seeds 905-906).
"""
import hashlib, json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
TASKS = "harness/experiments/r4/breadth/tasks_v4.json"
TASKS_FILE_SHA = "c4aaa233a28f028ef67e7ca6a50078359edc07293c1cb9b2a5394a65a6534174"
TASKS_SHA = "fc84e680bc516c132a0760f8ae686e0c46b0d6b420bbba9f7ff7ba5095c9f850"     # sha256 of the sorted-keys task list
CODE_BASE = "c7f91626"            # the frozen PRISM_GW_N (F1-F5), approved 2026-12-13
TREES = {"src": "79f2d80eb3af26c8bdf49b13f009569af34fe57b", "harness": "9ec76821908c46d298bd9f22b493828266052b34"}
EXCLUDED = ["bd-delete-07", "bd-signature-07"]           # docs/r4/TASK_FLAGS.md (already absent from the file)
WAVES = {1: {"seeds": [904], "shards": [1, 2]}, 2: {"seeds": [905, 906], "shards": [3, 4, 5, 6]}}
SEEDS = [904, 905, 906]
ARMS = ["BASELINE_LSP", "PRISM_GW_N"]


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
    plan = {"design": "confirm", "harness_version": 3, "line_edit": False, "loop_mask": False,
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
