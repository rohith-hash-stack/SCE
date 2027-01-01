"""Bug-fix candidates for `tasks_bugfix_v2.json` (docs/r4/phase3/BUGFIX_TASKS_V2.md): the v1 rule, applied deeper
into each repository's history, with the funnel counted. Deterministic; no model.

    python -B -m harness.experiments.r4.bugfix_mine_v2 CLONES_DIR OUT.jsonl FUNNEL.json [--max-commits 1500]
        [--per-repo 14]

**The rule** (`task_general/mine.py`'s `bugfix` track, unchanged):
- a first-parent, non-merge commit;
- its subject says it fixes something and is not a tooling-only change;
- it touches at most 12 files, at least one non-test Python source file and at least one test file;
- the diff touches a function body in a source file and a test function in a test file.

The newest qualifying commits are taken, up to `--per-repo` per repository. The funnel counts every commit inspected
and the first rule it failed.
"""
from __future__ import annotations

import argparse
import json
import os

from harness.experiments.task_general.mine import (FIX, MAX_FILES, SKIP_SUBJECT, changed_lines, enclosing_defs, git,
                                                    hunks, is_source, is_test)


def mine(repo: str, name: str, max_commits: int, per_repo: int) -> tuple[list[dict], dict]:
    log = git(repo, "log", "--first-parent", "--no-merges", f"-n{max_commits}", "--format=%H%x00%P%x00%s",
              "HEAD").splitlines()
    funnel = {"inspected": 0, "no_parent": 0, "subject_not_a_fix": 0, "tooling_subject": 0, "too_many_files": 0,
              "no_source_or_no_test_file": 0, "no_function_or_no_test_function_touched": 0, "qualified": 0,
              "beyond_per_repo_cap": 0}
    out = []
    for row in log:
        commit, parents, subject = (row.split("\x00") + ["", ""])[:3]
        funnel["inspected"] += 1
        parent = parents.split()[0] if parents else ""
        if not parent:
            funnel["no_parent"] += 1
            continue
        if SKIP_SUBJECT.search(subject):
            funnel["tooling_subject"] += 1
            continue
        if not FIX.search(subject):
            funnel["subject_not_a_fix"] += 1
            continue
        files = [f for f in git(repo, "show", "--format=", "--name-only", commit).splitlines() if f]
        if not files or len(files) > MAX_FILES:
            funnel["too_many_files"] += 1
            continue
        src = [f for f in files if is_source(f)]
        tests = [f for f in files if is_test(f) and f.endswith(".py")]
        if not src or not tests:
            funnel["no_source_or_no_test_file"] += 1
            continue
        funcs, tfuncs = {}, {}
        for f in src:
            funcs[f] = enclosing_defs(git(repo, "show", f"{commit}:{f}"), changed_lines(hunks(repo, commit, f)))
        for f in tests:
            tfuncs[f] = [d for d in enclosing_defs(git(repo, "show", f"{commit}:{f}"),
                                                   changed_lines(hunks(repo, commit, f)))
                         if d.rsplit(".", 1)[-1].startswith("test")]
        if not any(funcs.values()) or not any(tfuncs.values()):
            funnel["no_function_or_no_test_function_touched"] += 1
            continue
        funnel["qualified"] += 1
        if len(out) >= per_repo:
            funnel["beyond_per_repo_cap"] += 1
            continue
        out.append({"repo": name, "commit": commit, "parent": parent, "subject": subject[:200], "files": files,
                    "track": "bugfix", "gold_files": src, "gold_functions": {f: v for f, v in funcs.items() if v},
                    "test_files": tests, "test_functions": {f: v for f, v in tfuncs.items() if v}})
    return out, funnel


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("clones")
    ap.add_argument("out")
    ap.add_argument("funnel")
    ap.add_argument("--max-commits", type=int, default=1500)
    ap.add_argument("--per-repo", type=int, default=14)
    a = ap.parse_args(argv)
    rows, funnels = [], {}
    for name in sorted(os.listdir(a.clones)):
        repo = os.path.join(a.clones, name)
        if not os.path.isdir(os.path.join(repo, ".git")):
            continue
        got, funnel = mine(repo, name, a.max_commits, a.per_repo)
        rows += got
        funnels[name] = funnel
        print(name, funnel, flush=True)
    with open(a.out, "w") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    json.dump(funnels, open(a.funnel, "w"), indent=1)
    print(len(rows), "candidates ->", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
