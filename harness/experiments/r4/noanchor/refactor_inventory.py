"""§16.17: the refactor generator inventory (user, 2026-12-25). CPU only, no model, no prompts: how many valid,
test-verified refactor tasks of each family the 15 repositories hold, before any blind prompt or GPU hour.

    python -m harness.experiments.r4.noanchor.refactor_inventory static INV_DIR
    python -m harness.experiments.r4.noanchor.refactor_inventory validate INV_DIR REPO --clones DIR --cache DIR \
        --scratch DIR [--cap N]
    python -m harness.experiments.r4.noanchor.refactor_inventory report INV_DIR

**Inputs (INV_DIR):** `scout.json` (`derive_scout`, one revision per repository), `hidden_scout.json`
(`hidden_scout`, the same revisions). The revisions are ones the frozen v1 set already uses (its refactor tasks'
revisions, else its latest bug-fix parent): their start states are indexed and their environments set up before.

**Families and generators, all R4's own, unchanged:**
- `rename`, `signature`, `move`: `derive_tasks.ranked` (3-10 dependent files, at most 30 uses) and `derive_tasks.build`;
- `rename_hidden` (v1's `p3-hidden-*`): `hidden_tasks.ranked` and `hidden_tasks.build`;
- `delete`: the mined pool (`candidates/candidates_delete.json`), static counts only here. A delete task is a real
  commit with its own revision, so each needs its own environment and the per-commit gate (`gate_families`,
  `breadth/delete_tasks.py`); that is costed, not run.

**Caller bins:** the dependent files that are not test files (`derive_scout`'s `dependents` minus
`test_dependents`; for `rename_hidden` the files with a place other than the definition's; for `delete` the
caller files at the parent that are not tests): 1, 2-4, 5+.

**Validation** (`validate`): every ranked candidate up to `--cap` per family and repository, through the generator's own
`build` (tests pass at the start 3x, the gold change passes the tests, a generated test and the static check 3x, the
start fails, nothing flaky). Excluded: the 27 v1 refactor tasks' targets. One line per attempt in
`validated_<repo>.jsonl`, resumable.
"""
from __future__ import annotations

import collections
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
PILOT = ("arrow", "cattrs", "marshmallow", "packaging", "pendulum", "rich", "aiohttp", "scrapy", "sqlglot")
HELD_OUT = ("fastmcp", "instructor", "litestar", "pydantic", "pydantic-ai", "werkzeug")
REPOS = PILOT + HELD_OUT
FAMILIES = ("rename", "signature", "move", "rename_hidden", "delete")
DELETE_POOL = os.path.join(ROOT, "harness/experiments/r4/candidates/candidates_delete.json")


def caller_bin(n: int) -> str:
    return "0" if n <= 0 else "1" if n == 1 else "2-4" if n <= 4 else "5+"


def v1_refactors() -> list[dict]:
    from harness.experiments.r4.noanchor.phase_b import phase_b_tasks
    return [t for t in phase_b_tasks() if not t["id"].startswith("bf-")]


def _used(v1: list[dict]) -> tuple[set, set]:
    """Targets (qualname) and commits the v1 refactor set already uses."""
    quals, commits = set(), set()
    for t in v1:
        if t.get("anchor_qname"):
            quals.add(t["anchor_qname"])
        a = t.get("anchor") or ""
        if "::" in a:
            quals.add(a.split("::", 1)[1])
        if t["family"] == "delete":
            commits.add(t["commit"])
    return quals, commits


def static(inv: str) -> dict:
    from harness.experiments.r4 import derive_tasks as D
    from harness.experiments.r4 import hidden_tasks as H
    scout = json.load(open(os.path.join(inv, "scout.json")))
    hidden = json.load(open(os.path.join(inv, "hidden_scout.json")))
    quals, commits = _used(v1_refactors())
    rows = []
    for repo in REPOS:
        for fam in ("rename", "signature", "move"):
            for c in D.ranked({repo: scout[repo]}, fam) if repo in scout else []:
                if c["qname"] in quals or D._qual(c) in quals:
                    continue
                rows.append({"repo": repo, "family": fam, "qname": c["qname"],
                             "callers": len(c["dependents"]) - len(c["test_dependents"]),
                             "test_files": len(c["test_dependents"]), "grep_precision": c["grep_precision"]})
        for c in H.ranked({repo: hidden[repo]}) if repo in hidden else []:
            if c["qname"] in quals:
                continue
            n = len([f for f in _list(c.get("files")) if f != c["file"] and not _is_test(f)])
            rows.append({"repo": repo, "family": "rename_hidden", "qname": c["qname"], "callers": n,
                         "places": c.get("n_places"), "grep_precision": c.get("grep_precision"),
                         "lookalikes": c.get("lookalikes")})
    for c in json.load(open(DELETE_POOL)):
        if c["repo"] not in REPOS or c["commit"] in commits:
            continue
        callers = [f for f in _list(c.get("caller_files_at_parent")) if not _is_test(f)]
        rows.append({"repo": c["repo"], "family": "delete", "qname": c["anchor"], "commit": c["commit"],
                     "callers": len(callers), "caller_files_updated": len(_list(c.get("caller_files_updated")))})
    out = {"rows": rows, "revisions": {r: (scout.get(r) or {}).get("rev") for r in REPOS},
           "table": table(rows, None)}
    json.dump(out, open(os.path.join(inv, "static.json"), "w"), indent=1)
    return out


def _list(v) -> list:
    if isinstance(v, list):
        return v
    if not v:
        return []
    try:
        import ast
        return list(ast.literal_eval(v))
    except (ValueError, SyntaxError):
        return []


def _is_test(path: str) -> bool:
    from harness.experiments.graph_coverage.benchmark import is_test
    return is_test(path)


def table(rows: list[dict], ok: set | None) -> dict:
    """family -> repo -> {bin: count}, plus pilot / held-out totals; `ok` restricts to validated (repo, family, qname)."""
    t: dict = {}
    for r in rows:
        if ok is not None and (r["repo"], r["family"], r["qname"]) not in ok:
            continue
        f = t.setdefault(r["family"], {"by_repo": {}, "pilot": collections.Counter(), "held_out": collections.Counter()})
        b = caller_bin(r["callers"])
        f["by_repo"].setdefault(r["repo"], collections.Counter())[b] += 1
        f["pilot" if r["repo"] in PILOT else "held_out"][b] += 1
    return json.loads(json.dumps(t))


# ------------------------------------------------------------------------------------------------ validation
def validate(inv: str, repo: str, clones: str, cache: str, scratch: str, cap: int, families=None) -> None:
    import subprocess
    from harness.experiments.r4 import derive_tasks as D
    from harness.experiments.r4 import hidden_tasks as H
    from harness.experiments.r3.shared_tools import make_env
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 10000))
    scout = json.load(open(os.path.join(inv, "scout.json")))
    hidden = json.load(open(os.path.join(inv, "hidden_scout.json")))
    quals, _ = _used(v1_refactors())
    rev = scout[repo]["rev"]
    path = os.path.join(inv, f"validated_{repo}.jsonl")
    done = {(x["family"], x["qname"]) for x in map(json.loads, open(path))} if os.path.exists(path) else set()
    clone = os.path.join(clones, repo)
    work = os.path.join(scratch, f"inv_{repo}")
    if not os.path.isdir(work):
        D._git(clone, "worktree", "prune")
        subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, rev], check=True)
    env = make_env(clone, rev, work, cache)
    t0 = time.time()
    try:
        env.setup()
    except Exception as exc:
        with open(path, "a") as fh:
            fh.write(json.dumps({"family": "setup", "qname": "", "rejected": f"setup failed: {str(exc)[:300]}"}) + "\n")
        return
    setup_s = round(time.time() - t0, 1)
    plan = [(f, c) for f in ("rename", "signature", "move") for c in D.ranked({repo: scout[repo]}, f)
            if c["qname"] not in quals and D._qual(c) not in quals]
    plan += [("rename_hidden", c) for c in (H.ranked({repo: hidden[repo]}) if repo in hidden else [])
             if c["qname"] not in quals]
    tried = collections.Counter(f for f, _ in done)
    for fam, c in plan:
        if families and fam not in families:
            continue
        if (fam, c["qname"]) in done or tried[fam] >= cap:
            continue
        tried[fam] += 1
        t1 = time.time()
        try:
            r = H.build(c, work, env, rev) if fam == "rename_hidden" else D.build(c, fam, work, env, rev)
        except Exception as exc:                                # a candidate's own failure, never the run's
            r = {"rejected": f"{type(exc).__name__}: {str(exc)[:200]}"}
        rec = {"repo": repo, "family": fam, "qname": c["qname"], "ok": "rejected" not in r,
               "rejected": r.get("rejected"), "seconds": round(time.time() - t1, 1), "setup_seconds": setup_s}
        if rec["ok"]:
            rec["derived"] = r.get("derived")
            rec["gold_files"] = r.get("gold_files")
            if fam == "move":
                rec["new_file"] = (r.get("derived") or {}).get("new_file")
        with open(path, "a") as fh:
            fh.write(json.dumps(rec) + "\n")
        print(repo, fam, c["qname"], "OK" if rec["ok"] else rec["rejected"][:100], rec["seconds"], flush=True)
    D._git(clone, "worktree", "remove", "--force", work)


def move_retarget_check(inv: str, clones: str) -> list[dict]:
    """Move Option (a) (`v2.retarget_move`) rewrites the hidden patch's module path with `v2.module_of`, which strips
    only a leading `src/`. A move task is compatible when that equals the module the hidden tests import
    (`derive_tasks.importable`: the path from the topmost directory with an `__init__.py`)."""
    import subprocess
    from harness.experiments.r4 import derive_tasks as D
    from harness.experiments.r4.noanchor.v2 import module_of
    scout = json.load(open(os.path.join(inv, "scout.json")))
    out = []
    for repo in REPOS:
        rev = scout[repo]["rev"]
        files = set(subprocess.run(["git", "-C", os.path.join(clones, repo), "ls-tree", "-r", "--name-only", rev],
                                   capture_output=True, text=True).stdout.split())
        for c in D.ranked({repo: scout[repo]}, "move"):
            d = os.path.dirname(c["file"])
            new_file = os.path.join(d, "relocated_ops.py")         # rederive's no-anchor destination style
            parts = new_file[:-3].split("/")
            i = len(parts) - 1
            while i > 0 and "/".join(parts[:i]) + "/__init__.py" in files:
                i -= 1
            imp = ".".join(parts[i:])
            out.append({"repo": repo, "qname": c["qname"], "file": c["file"], "import_module": imp,
                        "module_of": module_of(new_file), "compatible": imp == module_of(new_file)})
    return out


def report(inv: str) -> dict:
    st = json.load(open(os.path.join(inv, "static.json")))
    att = [x for p in sorted(os.listdir(inv)) if p.startswith("validated_")
           for x in map(json.loads, open(os.path.join(inv, p)))]
    ok = {(x["repo"], x["family"], x["qname"]) for x in att if x.get("ok")}
    tried = collections.Counter((x["family"]) for x in att if x["family"] != "setup")
    passed = collections.Counter((x["family"]) for x in att if x.get("ok"))
    reasons = collections.Counter((x["family"], (x.get("rejected") or "")[:60]) for x in att if not x.get("ok"))
    out = {"static": st["table"], "validated": table(st["rows"], ok), "tried": dict(tried), "passed": dict(passed),
           "yield": {f: round(passed[f] / tried[f], 2) for f in tried if tried[f]},
           "top_rejections": [[f, r, n] for (f, r), n in reasons.most_common(25)],
           "seconds_per_attempt": round(sum(x.get("seconds", 0) for x in att) / max(1, len(att)), 1),
           "setup_failed": [x for x in att if x["family"] == "setup"]}
    json.dump(out, open(os.path.join(inv, "inventory.json"), "w"), indent=1)
    return out


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=("static", "validate", "report"))
    p.add_argument("inv")
    p.add_argument("repo", nargs="?")
    p.add_argument("--clones")
    p.add_argument("--cache")
    p.add_argument("--scratch")
    p.add_argument("--cap", type=int, default=6)
    p.add_argument("--families", default=None)
    a = p.parse_args()
    if a.cmd == "static":
        print(json.dumps(static(a.inv)["table"], indent=1))
    elif a.cmd == "validate":
        validate(a.inv, a.repo, a.clones, a.cache, a.scratch, a.cap, a.families.split(",") if a.families else None)
    else:
        print(json.dumps(report(a.inv), indent=1))
