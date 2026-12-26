"""§16.19: the v2 candidates as full task records (CPU only; no model).

    python -m harness.experiments.r4.noanchor.v2_tasks build INV_DIR CLONES OUT_DIR --cache DIR --scratch DIR [--repo R]
    python -m harness.experiments.r4.noanchor.v2_tasks compose INV_DIR OUT_DIR

`build`, per repository of `v2_candidates.json` (its derived candidates; resumable, one line per candidate in
`OUT_DIR/build_<repo>.jsonl`):
1. the candidate re-scouted record (`scout.json` / `hidden_scout.json`), rebuilt by `refactor_inventory.build_neutral`
   (R4's generators with `rederive.py`'s neutral names; the same gate as round 2);
2. the record fields of `derive_tasks.main` / `hidden_tasks.main`, the prompt of the generator's own `prompt_for`
   (60 turns, as every v1 refactor task), then `make_tasks_v4`'s changes for renames and moves (the text-uses rule,
   `text_places`);
3. `derive_scoring_check.check_task`: the gold tree scores resolved and passes the done gate, the start does not
   (`scoring_check`, `gate_check`, `env`). A candidate failing any step is kept with `rejected`, never silently dropped.

`compose` writes `OUT_DIR/tasks_v2_candidates.json`: the derived records and the deletes (`delete_tasks*.json`,
already scored the same way), each under its `v2-*` id from `v2_select`, in pick order, with the gold patches in
`OUT_DIR/gold/<id>.patch`. v1's files are never written.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys

TURNS = 60
TEXT_FAMILIES = ("rename", "rename_hidden", "move")


def _candidate(inv: str, repo: str, kind: str, qname: str) -> dict:
    from harness.experiments.r4 import derive_tasks as D
    from harness.experiments.r4 import hidden_tasks as H
    if kind == "rename_hidden":
        rep = json.load(open(os.path.join(inv, "hidden_scout.json")))[repo]
        pool = H.ranked({repo: rep})
    else:
        rep = json.load(open(os.path.join(inv, "scout.json")))[repo]
        pool = D.ranked({repo: rep}, kind)
    hits = [c for c in pool if c["qname"] == qname]
    if not hits:
        raise LookupError(f"{kind} {qname} not in the scout")
    return hits[0]


def record(cand: dict, c: dict, r: dict, rev: str, work: str) -> dict:
    from harness.experiments.r4 import derive_tasks as D
    from harness.experiments.r4 import hidden_tasks as H
    from harness.experiments.r4.breadth import make_tasks_v4 as V4
    from harness.experiments.r4.text_places import derive
    kind = cand["kind"]
    if kind == "rename_hidden":
        prompt, display = H.prompt_for(c, r, TURNS)
        subject = f"hidden-dependency rename: {c['qname']}"
    else:
        prompt, display = D.prompt_for(kind, c, r, TURNS)
        subject = f"derived {kind}: {c['qname']}"
    t = {"id": cand["id"], "family": kind, "repo": cand["repo"], "language": "python", "commit": rev, "parent": rev,
         "subject": subject, "start_patch": None, "after_index_patch": None, "start_files": [], "start_functions": [],
         "test_files": [], "hidden_patch": r["hidden_patch"], "visible_tests": r["tests"],
         "tests_run": r["tests"] + [r["generated_test"]], "fail_to_pass": r["fail_to_pass"],
         "pass_to_pass": r["pass_to_pass"], "visible_start_pass": r["visible_start_pass"],
         "gold_files": r["gold_files"], "gold_functions": r["gold_functions"], "prompt": prompt,
         "anchor": f"{c['file']}::{D._qual(c)}", "anchor_qname": c["qname"], "target_display": display,
         "target_line": int(_first(c["lines"])), "derived": r["derived"], "done_gate": True, "explicit_tools": True,
         "restore_scored_tests": True, "callers": cand["callers"], "neutral": r.get("neutral"),
         "gold_patch_sha": hashlib.sha256(r["gold_patch"].encode()).hexdigest()}
    if kind == "rename_hidden":
        t["hidden"] = {k: c[k] for k in ("n_places", "files", "test_files", "lookalikes", "lookalike_files",
                                         "word_files", "grep_precision", "same_name_defs") if k in c}
        t["places"] = c["places"]
        t["probes"] = r.get("probes")
    else:
        t["dependents"] = {"files": len(c["dependents"]), "test_files": len(c["test_dependents"]),
                           "grep_precision": c["grep_precision"]}
    changes = []
    if kind in TEXT_FAMILIES:
        tp = derive(t, work)
        head, sep, tail = t["prompt"].partition("\n\nWhen your changes are complete")
        t["prompt"] = head.rstrip() + V4.TEXT_RULE + sep + tail
        changes.append("prompt: the text-uses rule")
        t["text_places"] = tp
        if tp["required"]:
            t["gold_files"] = sorted(set(t["gold_files"]) | {p["file"] for p in tp["required"]})
            changes.append(f"text_places: {len(tp['required'])} required")
    t["v4_changes"] = changes
    return t


def _first(v):
    if isinstance(v, str):
        import ast
        v = ast.literal_eval(v)
    return v[0] if isinstance(v, (list, tuple)) else v


def build(inv: str, clones: str, out: str, cache: str, scratch: str, repo_only: str | None = None) -> None:
    from harness.experiments.r3.shared_tools import make_env
    from harness.experiments.r4 import derive_tasks as D
    from harness.experiments.r4.derive_scoring_check import check_task
    from harness.experiments.r4.noanchor.refactor_inventory import build_neutral
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 10000))
    cands = [c for c in json.load(open(os.path.join(inv, "v2_candidates.json")))["candidates"]
             if c["family"] != "delete"]
    scout = json.load(open(os.path.join(inv, "scout.json")))
    os.makedirs(os.path.join(out, "gold"), exist_ok=True)
    by_repo: dict = {}
    for c in cands:
        by_repo.setdefault(c["repo"], []).append(c)
    for repo, cs in sorted(by_repo.items()):
        if repo_only and repo != repo_only:
            continue
        path = os.path.join(out, f"build_{repo}.jsonl")
        done = {json.loads(x)["id"] for x in open(path)} if os.path.exists(path) else set()
        cs = [c for c in cs if c["id"] not in done]
        if not cs:
            continue
        rev = scout[repo]["rev"]
        clone = os.path.join(clones, repo)
        work = os.path.join(scratch, f"v2b_{repo}")
        if not os.path.isdir(work):
            D._git(clone, "worktree", "prune")
            subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, rev], check=True)
        env = make_env(clone, rev, work, cache)
        env.setup()
        for cand in cs:
            row = {"id": cand["id"], "repo": repo, "kind": cand["kind"], "target": cand["target"]}
            try:
                c = _candidate(inv, repo, cand["kind"], cand["target"])
                r = build_neutral(c, cand["kind"], work, env, rev)
                if "rejected" in r:
                    row["rejected"] = r["rejected"]
                else:
                    t = record(cand, c, r, rev, work)
                    sc = check_task(t, r["gold_patch"], work, env)
                    t["scoring_check"] = {k: v for k, v in sc.items() if k != "ok"}
                    t["gate_check"] = {"gold": sc.get("gold_gate_accepted"), "empty": sc.get("empty_gate_accepted")}
                    t["env"] = {k: getattr(env, k, None) for k in ("python_version", "strategy", "node_version",
                                                                   "pm_version", "built")}
                    if not sc["ok"]:
                        row["rejected"] = "scoring check: " + str(sc.get("reason") or t["scoring_check"])[:300]
                    with open(os.path.join(out, "gold", cand["id"] + ".patch"), "w") as fh:
                        fh.write(r["gold_patch"])
                    row["task"] = t
            except Exception as exc:
                row["rejected"] = f"{type(exc).__name__}: {str(exc)[:300]}"
            with open(path, "a") as fh:
                fh.write(json.dumps(row) + "\n")
            print(cand["id"], repo, cand["kind"], row.get("rejected", "OK")[:120], flush=True)
        D._git(clone, "worktree", "remove", "--force", work)
        shutil.rmtree(work, ignore_errors=True)


def compose(inv: str, out: str) -> dict:
    sel = json.load(open(os.path.join(inv, "v2_candidates.json")))
    built = {}
    for p in sorted(os.listdir(out)):
        if p.startswith("build_") and p.endswith(".jsonl"):
            for row in map(json.loads, open(os.path.join(out, p))):
                built[row["id"]] = row
    deletes = {}
    for name, gold in (("delete_tasks.json", "delete_gold"), ("delete_tasks2.json", "delete_gold2")):
        p = os.path.join(inv, name)
        if os.path.exists(p):
            for t in json.load(open(p))["tasks"]:
                deletes[t["commit"]] = (t, os.path.join(inv, gold, t["id"] + ".patch"))
    tasks, rejected = [], {}
    os.makedirs(os.path.join(out, "gold"), exist_ok=True)
    for cand in sel["candidates"]:
        if cand["family"] == "delete":
            t, gp = deletes[cand["commit"]]
            t = dict(t, id=cand["id"], built_as=t["id"], callers=cand["callers"])
            if not ((t.get("scoring_check") or {}).get("gold") and (t.get("gate_check") or {}).get("gold")
                    and not (t.get("scoring_check") or {}).get("empty")):
                rejected[cand["id"]] = "delete scoring/gate check"
                continue
            shutil.copy(gp, os.path.join(out, "gold", cand["id"] + ".patch"))
        else:
            row = built.get(cand["id"])
            if row is None or "rejected" in row:
                rejected[cand["id"]] = (row or {}).get("rejected", "not built")
                continue
            t = row["task"]
        t["v2_family"], t["pick_rank"] = cand["family"], cand["pick_rank"]
        tasks.append(t)
    blob = json.dumps(tasks, sort_keys=True).encode()
    doc = {"tasks": tasks, "task_list_sha256": hashlib.sha256(blob).hexdigest(), "rejected": rejected,
           "source": {"v2_candidates.json": hashlib.sha256(open(os.path.join(inv, "v2_candidates.json"), "rb")
                                                          .read()).hexdigest(),
                      "script": "harness/experiments/r4/noanchor/v2_tasks.py"}}
    json.dump(doc, open(os.path.join(out, "tasks_v2_candidates.json"), "w"), indent=1)
    return {"tasks": len(tasks), "rejected": rejected, "sha256": doc["task_list_sha256"]}


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=("build", "compose"))
    p.add_argument("inv")
    p.add_argument("rest", nargs="+")
    p.add_argument("--cache")
    p.add_argument("--scratch")
    p.add_argument("--repo")
    a = p.parse_args()
    if a.cmd == "build":
        build(a.inv, a.rest[0], a.rest[1], a.cache, a.scratch, a.repo)
    else:
        print(json.dumps(compose(a.inv, a.rest[0]), indent=1))
