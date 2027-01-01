"""The Delete ablation's run plan (docs/r4/delete_ablation/PLAN.md). Deterministic; writes plan.json.

    python -B docs/r4/delete_ablation/make_plan.py

- tasks: the 7 Delete tasks of `tasks_v4.json` (bd-delete-01, 03, 04, 05, 06, 08, 10; bd-delete-07 is excluded);
- seeds 904, 905, 906: the confirmation study's seeds, on purpose, so that PRISM_GW_P's runs sit beside the
  confirmation study's PRISM_GW_N runs on the same (task, seed) cells (a reference, never the primary comparison);
- arms BASELINE_LSP and PRISM_GW_P (PRISM_GW_N with the Delete packet D1-D3), harness version 3, at the pinned code;
- 21 (task, seed) blocks, both arms back to back in one session, the arm order alternating; 2 shards of whole blocks
  (11 and 10 blocks: 22 and 20 runs), assigned greedily by the confirmation study's run times so that the two
  sessions take about as long.
"""
import glob, hashlib, json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
TASKS = "harness/experiments/r4/breadth/tasks_v4.json"
TASKS_FILE_SHA = "c4aaa233a28f028ef67e7ca6a50078359edc07293c1cb9b2a5394a65a6534174"
TASKS_SHA = "fc84e680bc516c132a0760f8ae686e0c46b0d6b420bbba9f7ff7ba5095c9f850"     # sha256 of the sorted-keys task list
CODE_BASE = "SET_AT_PIN"          # the commit holding PRISM_GW_P (set below from the command line's --code)
EXCLUDED = ["bd-delete-07", "bd-signature-07"]           # docs/r4/TASK_FLAGS.md (already absent from the file)
SEEDS = [904, 905, 906]
ARMS = ["BASELINE_LSP", "PRISM_GW_P"]
N_SHARDS = 2
MAX_BLOCKS = 11


def main():
    import sys
    code = sys.argv[sys.argv.index("--code") + 1]
    trees = {t: subprocess.run(["git", "rev-parse", f"{code}:{t}"], cwd=ROOT, capture_output=True, text=True)
             .stdout.strip() for t in ("src", "harness")}
    head = {t: subprocess.run(["git", "rev-parse", f"HEAD:{t}"], cwd=ROOT, capture_output=True, text=True)
            .stdout.strip() for t in ("src", "harness")}
    assert trees == head and all(trees.values()), f"HEAD's code trees {head} are not {code}'s {trees}"
    raw = open(os.path.join(ROOT, TASKS), "rb").read()
    assert hashlib.sha256(raw).hexdigest() == TASKS_FILE_SHA, "the task file is not the reviewed tasks_v4.json"
    doc = json.loads(raw)
    assert hashlib.sha256(json.dumps(doc["tasks"], sort_keys=True).encode()).hexdigest() == TASKS_SHA
    tasks = sorted(t["id"] for t in doc["tasks"] if t["family"] == "delete")
    assert tasks == ["bd-delete-01", "bd-delete-03", "bd-delete-04", "bd-delete-05", "bd-delete-06", "bd-delete-08",
                     "bd-delete-10"], tasks
    # each block's expected length: the confirmation study's BASELINE_LSP + PRISM_GW_N seconds on the same cell
    secs = {}
    for f in glob.glob(os.path.join(ROOT, "reports", "r4", "confirm_shard[1-6]", "pilot_runs.jsonl")):
        for line in open(f):
            r = json.loads(line)
            if r["rc"] == 0:
                secs[r["run"]] = r["seconds"]
    blocks = [(t, s) for t in tasks for s in SEEDS]
    est = {b: secs[f"{b[0]}__BASELINE_LSP__{b[1]}"] + secs[f"{b[0]}__PRISM_GW_N__{b[1]}"] for b in blocks}
    load, assigned = {k: 0.0 for k in range(1, N_SHARDS + 1)}, {k: [] for k in range(1, N_SHARDS + 1)}
    for b in sorted(blocks, key=lambda b: (-est[b], b)):            # longest first, to the lighter shard
        k = min((k for k in load if len(assigned[k]) < MAX_BLOCKS), key=lambda k: (load[k], k))
        assigned[k].append(b)
        load[k] += est[b]
    shards, block_plan = {}, {}
    for k in assigned:
        runs, bl = [], []
        for j, (t, s) in enumerate(sorted(assigned[k])):
            order = ARMS if (j + k) % 2 == 0 else ARMS[::-1]
            bl.append([t, s, order])
            runs += [[t, s, a] for a in order]
        shards[str(k)], block_plan[str(k)] = runs, bl
    plan = {"design": "delete_ablation", "harness_version": 3, "line_edit": False, "loop_mask": False,
            "code_base": code, "trees": trees,
            "tasks": tasks, "excluded": EXCLUDED, "seeds": SEEDS, "arms": ARMS, "n_shards": N_SHARDS,
            "expected_runs": len(tasks) * len(SEEDS) * len(ARMS), "tasks_file": TASKS,
            "tasks_file_sha256": TASKS_FILE_SHA, "tasks_sha256": TASKS_SHA, "repo_urls": doc["repo_urls"],
            "expected_hours": {k: round(v / 3600, 2) for k, v in load.items()},
            "shards": shards, "blocks": block_plan}
    allruns = [tuple(x) for v in shards.values() for x in v]
    assert len(allruns) == 42 == len(set(allruns))
    assert sorted(len(v) for v in shards.values()) == [20, 22]
    json.dump(plan, open(os.path.join(HERE, "plan.json"), "w"), indent=1)
    print(json.dumps(plan["expected_hours"]), hashlib.sha256(open(os.path.join(HERE, "plan.json"), "rb").read()).hexdigest())


if __name__ == "__main__":
    main()
