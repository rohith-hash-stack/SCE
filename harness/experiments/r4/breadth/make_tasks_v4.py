"""Build `tasks_v4.json`, the next study's task file, from the frozen `tasks.json` (never changed; the V3 main study's
plan pins its SHA-256). docs/r4/MENU_REPLAY.md section 4.

    python -B harness/experiments/r4/breadth/make_tasks_v4.py CLONES_DIR

Changes, each recorded in the task's `v4_changes`:
1. **One rule for text uses, every rename and move task** (`r4/text_places.py`): the prompt says that uses inside
   templates, stubs and code in strings count and that documentation is optional; the required text places (T1, and
   T2 outside docs) are stored in `text_places`, scored by `runner.score`, and their files added to `gold_files`; the
   optional docs files are stored in `text_places.optional_files` (not counted out of scope).
2. **p3-hidden-07**: `tests/test_command_parse.py` is scored. Its 29 tests that passed at the start in every quality
   run's START (the quality evaluator's A2 check: both START runs passed, both FINAL runs of the 3 PRISM runs failed)
   are added to `pass_to_pass` and the file to `tests_run`; the template and that test file are required text places.
3. The two excluded tasks (`docs/r4/TASK_FLAGS.md`) are left out.
"""
import ast, json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "src")]
SRC = os.path.join(ROOT, "harness/experiments/r4/breadth/tasks.json")
OUT = os.path.join(ROOT, "harness/experiments/r4/breadth/tasks_v4.json")
EXCLUDED = ("bd-signature-07", "bd-delete-07")
TEXT_RULE = (" Uses inside templates, `.pyi` stubs and code inside strings count as uses and must be updated too; "
             "updating documentation is optional.")
P3H07_P2P_FILE = "tests/test_command_parse.py"


def _p3h07_ids() -> list[str]:
    ids = set()
    for k in range(1, 7):
        p = os.path.join(ROOT, "reports/r4", f"v3_main_shard{k}_quality", "findings.jsonl")
        for line in open(p):
            f = json.loads(line)
            if f["task"] == "p3-hidden-07" and f.get("check") == "regression" and f.get("file") == P3H07_P2P_FILE:
                ids.add(f["evidence"].split(" passed in both START runs")[0])
    return sorted(ids)


def main():
    from harness.experiments.r4.text_places import derive
    clones = sys.argv[1]
    doc = json.load(open(SRC))
    out = []
    for t in doc["tasks"]:
        if t["id"] in EXCLUDED:
            continue
        t = dict(t)
        changes = []
        if t.get("family") in ("rename_hidden", "rename", "move"):
            clone = os.path.join(clones, t["repo"])
            work = tempfile.mkdtemp(prefix="v4_")
            subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, t["parent"]], check=True)
            try:
                tp = derive(t, work)
            finally:
                subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], check=True)
            head, sep, tail = t["prompt"].partition("\n\nWhen your changes are complete")
            t["prompt"] = head.rstrip() + TEXT_RULE + sep + tail
            changes.append("prompt: the text-uses rule")
            t["text_places"] = tp
            if tp["required"]:
                t["gold_files"] = sorted(set(t.get("gold_files") or []) | {p["file"] for p in tp["required"]})
                changes.append(f"text_places: {len(tp['required'])} required in "
                               f"{len({p['file'] for p in tp['required']})} file(s); gold_files extended")
        if t["id"] == "p3-hidden-07":
            ids = _p3h07_ids()
            p2p = t["pass_to_pass"]
            p2p = ast.literal_eval(p2p) if isinstance(p2p, str) else dict(p2p)
            p2p[P3H07_P2P_FILE] = ids
            t["pass_to_pass"] = p2p
            t["tests_run"] = sorted(set(t.get("tests_run") or []) | {P3H07_P2P_FILE})
            changes.append(f"pass_to_pass: {len(ids)} tests of {P3H07_P2P_FILE} (passed at every quality START)")
        if changes:
            t["v4_changes"] = changes
        out.append(t)
    new = {**{k: v for k, v in doc.items() if k != "tasks"}, "tasks": out,
           "v4": {"from": "tasks.json", "excluded": list(EXCLUDED), "text_rule": TEXT_RULE.strip()}}
    with open(OUT, "w") as fh:
        json.dump(new, fh, indent=1)
    for t in out:
        if t.get("v4_changes"):
            print(t["id"], "|", "; ".join(t["v4_changes"]))


if __name__ == "__main__":
    main()
