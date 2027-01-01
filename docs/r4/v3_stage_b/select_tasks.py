"""V3 Stage B task list (NEXT_CONTROLLED_STUDY_DESIGN_PROPOSAL.md section 7.3; V3_LOOP_BREAKER_SPEC.md section 9.1).

    python -B docs/r4/v3_stage_b/select_tasks.py SCE_DIR

Rule (frozen): the breadth tasks with a streak of >= 5 consecutive refused turns (`loop_refused`) in at least one V1
BASELINE_LSP run (`reports/r4/breadth_shard1..8/*__BASELINE_LSP__*.jsonl`, the frozen breadth results). Writes
`docs/r4/v3_stage_b/stage_b_tasks.json` (the sorted list, with each task's longest streak and run) and exits 1 if
the list differs from the spec's 15.
"""
import glob
import json
import os
import sys

MIN_STREAK = 5
SPEC_TASKS = ["bd-delete-01", "bd-delete-05", "bd-delete-06", "bd-delete-07", "bd-delete-08", "bd-move-02",
              "bd-move-03", "bd-move-04", "bd-signature-04", "bd-signature-07", "p3-hidden-05", "p3-hidden-07",
              "p3-hidden-10", "p3-hidden-12", "p3-hidden-14"]


def main(sce: str) -> int:
    best = {}
    for p in sorted(glob.glob(os.path.join(sce, "reports/r4/breadth_shard[1-8]/*__BASELINE_LSP__*.jsonl"))):
        run = os.path.basename(p)[:-len(".jsonl")]
        streak = top = 0
        for line in open(p):
            if json.loads(line).get("loop_refused"):
                streak += 1
                top = max(top, streak)
            else:
                streak = 0
        task = run.split("__")[0]
        if top > best.get(task, (0, None))[0]:
            best[task] = (top, run)
    tasks = sorted(t for t, (s, _) in best.items() if s >= MIN_STREAK)
    here = os.path.dirname(os.path.abspath(__file__))
    json.dump({"rule": f">= {MIN_STREAK} consecutive loop_refused turns in a V1 BASELINE_LSP breadth run",
               "tasks": tasks, "longest_streak": {t: {"turns": best[t][0], "run": best[t][1]} for t in tasks}},
              open(os.path.join(here, "stage_b_tasks.json"), "w"), indent=1)
    print(f"{len(tasks)} tasks: {tasks}")
    if tasks != sorted(SPEC_TASKS):
        print(f"differs from the spec's list: +{sorted(set(tasks) - set(SPEC_TASKS))} "
              f"-{sorted(set(SPEC_TASKS) - set(tasks))}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
