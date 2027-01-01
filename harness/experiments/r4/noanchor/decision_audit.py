"""§16.16: the 0-GPU decision audit after the re-smoke (user, 2026-12-25). Read-only over the finished smoke logs, the
task files and the upstream repositories' history; changes nothing.

    python -m harness.experiments.r4.noanchor.decision_audit REPOS_DIR OUT.json

1. `runs`: the 30 bug-fix runs (smoke 14 + smoke2 16), per arm: whether the agent read a gold source file, and a gold
   function's lines (a `read_file` span overlapping the function's lines in the start state); the first turn it did;
   whether it edited a gold file; calls to the retrieval / reference tools.
2. `stalls`: the smoke2 runs with no applied edit: how many of their `read_file` calls re-read lines an earlier read
   already showed, and how many of those were older than r3 compaction's 6 whole outputs (`KEEP_RECENT`), i.e. the
   agent saw a summary, not the lines.
3. `shape`: the 125 bug-fix tasks' gold source changes (upstream `parent..commit`, tests / docs / changelogs left out):
   files, functions, and signature changes, and whether a changed signature's name is used in another source file
   (a cross-file contract, where references matter).
4. `cost`: wall seconds per run (the cell's `pilot_runs.jsonl`): smoke2 with and without the 4 guard-killed runs, and
   smoke 1's refactor runs.
5. `power`: the 27 refactor tasks, paired, at 13-25 % discordance (`docs/r4/phase3/power.py`).
"""
from __future__ import annotations

import ast
import collections
import glob
import importlib.util
import json
import os
import re
import statistics
import subprocess
import sys

from harness.experiments.r4.noanchor.arms import is_scratch
from harness.experiments.r4.noanchor.phase_b import phase_b_tasks

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
PB = os.path.join(ROOT, "reports/task_general/phase4/noanchor/phase_b")
KEEP_RECENT = 6
SHOWN = re.compile(r"\(lines (\d+)-(\d+) (?:of|shown)")
RETRIEVAL = ("semantic_search", "lexical_search", "grep", "workspace_symbol", "ast_search", "outline",
             "find_references", "prism_find_references", "prism_change_context", "go_to_definition", "hover")
EDITS = ("edit_file", "edit_lines")
KILLED = ("bf-aiohttp-0373445e__BASE_IDE__910", "bf-instructor-e9d5b84c__BASE_IDE__910",
          "bf-instructor-e9d5b84c__PRISM_GW_U__910", "bf-litestar-c5133fbd__PRISM_GW_U__910")


def is_source(path: str) -> bool:
    p = "/" + path
    return (path.endswith(".py") and "/tests/" not in p and "/test/" not in p and "/docs/" not in p
            and not os.path.basename(path).startswith("test_") and not path.endswith("conftest.py")
            and "/benchmarks/" not in p and "/examples/" not in p)


def git(repo: str, *a: str) -> str:
    r = subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def defs(src: str) -> dict[str, ast.AST]:
    """qualname -> def node (functions and classes, nested)."""
    out: dict = {}
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return out

    def walk(node, prefix):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                q = prefix + ch.name
                out.setdefault(q, ch)
                walk(ch, q + ".")
    walk(tree, "")
    return out


def signature(node) -> str | None:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return None
    return ast.unparse(node.args) + " -> " + (ast.unparse(node.returns) if node.returns else "")


# ------------------------------------------------------------------------------------------------ 1-2. runs
def _span(args):
    try:
        lo = int(args.get("start") or 1)
    except (TypeError, ValueError):
        lo = 1
    try:
        hi = int(args["end"]) if args.get("end") not in (None, "") else 10 ** 9
    except (TypeError, ValueError):
        hi = 10 ** 9
    return str(args.get("path", "")).replace("\\", "/").removeprefix("./"), lo, hi


def gold_spans(task: dict, repos: str) -> dict[str, list[tuple[str, int, int]]]:
    repo = os.path.join(repos, task["repo"])
    out: dict = collections.defaultdict(list)
    for gf in task.get("gold_functions") or []:
        path, _, qual = gf.partition("::")
        if not is_source(path):
            continue
        d = defs(git(repo, "show", f"{task['parent']}:{path}"))
        n = d.get(qual)
        if n is not None:
            out[path].append((qual, n.lineno, n.end_lineno))
        else:
            out.setdefault(path, [])                 # a function the fix adds: the file still counts
    for f in task.get("gold_files") or []:
        if is_source(f):
            out.setdefault(f, [])
    return out


def run_rows(repos: str, tasks: dict) -> list[dict]:
    rows = []
    for smoke in ("smoke", "smoke2"):
        for f in sorted(glob.glob(os.path.join(PB, smoke, "bf-*__910.jsonl"))):
            run = os.path.basename(f)[:-6]
            tid, arm = run.split("__")[:2]
            task = tasks[tid]
            gs = gold_spans(task, repos)
            evs = [json.loads(line) for line in open(f)]
            tools = collections.Counter()
            row = {"smoke": smoke, "run": run, "task": tid, "arm": arm, "gold_files": sorted(gs),
                   "gold_functions_located": sum(len(v) for v in gs.values()), "read_gold_file": None,
                   "read_gold_function": None, "edited": 0, "edited_gold_file": False, "reads": 0,
                   "rereads": 0, "rereads_compacted": 0}
            reads: list[tuple[int, tuple]] = []      # (index among tool outputs, span)
            for i, e in enumerate(evs):
                t, a = e.get("tool"), e.get("args") or {}
                if not t:
                    continue
                tools[t] += 1
                text = str(e.get("output_head") or e.get("output") or "")
                if (t in EDITS and text.startswith(("edited", "created"))     # applied, not a scratch test
                        and not is_scratch(str(a.get("path", "")))):            # (smoke_audit's rule)
                    p = str(a.get("path", "")).removeprefix("./")
                    row["edited"] += 1
                    row["edited_gold_file"] |= p in gs
                    reads = []                        # the lines changed: an older read is no longer a re-read
                if t == "read_file":
                    sp = _span(a)
                    m = SHOWN.search(e.get("output_head") or e.get("output") or "")
                    if m:                               # the lines read_file actually showed (its token cap)
                        sp = (sp[0], int(m.group(1)), int(m.group(2)))
                    row["reads"] += 1
                    if sp[0] in gs and row["read_gold_file"] is None:
                        row["read_gold_file"] = e.get("turn")
                    if row["read_gold_function"] is None and any(sp[1] <= hi and lo <= sp[2]
                                                                 for _, lo, hi in gs.get(sp[0], [])):
                        row["read_gold_function"] = e.get("turn")
                    prev = [j for j, s in reads if s[0] == sp[0] and s[1] <= sp[1] and sp[2] <= s[2]]
                    if prev:
                        row["rereads"] += 1
                        if i - max(prev) > KEEP_RECENT:
                            row["rereads_compacted"] += 1
                    reads.append((i, sp))
            res = json.load(open(os.path.join(PB, smoke, run + ".score.json")))
            row.update({"tools": dict(tools), "end": res.get("end"), "turns": res.get("turns"),
                        "outcome": res.get("outcome"), "killed_by_guard": run in KILLED and smoke == "smoke2",
                        "cycle_fired": (res.get("cycle") or {}).get("fired"),
                        "cycle_on_compacted": (res.get("cycle") or {}).get("on_compacted")})
            rows.append(row)
    return rows


def summarise_runs(rows: list[dict]) -> dict:
    out = {}
    for arm in ("BASE_IDE", "PRISM_GW_U"):
        rs = [r for r in rows if r["arm"] == arm]
        tot = collections.Counter()
        for r in rs:
            tot.update(r["tools"])
        out[arm] = {"runs": len(rs),
                    "read_gold_file": sum(r["read_gold_file"] is not None for r in rs),
                    "read_gold_function": sum(r["read_gold_function"] is not None for r in rs),
                    "median_first_gold_function_turn": statistics.median(
                        [r["read_gold_function"] for r in rs if r["read_gold_function"] is not None] or [0]),
                    "edited_any": sum(r["edited"] > 0 for r in rs),
                    "edited_gold_file": sum(r["edited_gold_file"] for r in rs),
                    "resolved": sum(r["outcome"] == "resolved" for r in rs),
                    "tool_calls": {t: tot.get(t, 0) for t in ("semantic_search", "lexical_search", "grep",
                                                              "find_references", "prism_find_references",
                                                              "prism_change_context", "workspace_symbol",
                                                              "outline", "read_file", "run_tests")},
                    "runs_using": {t: sum(r["tools"].get(t, 0) > 0 for r in rs)
                                   for t in ("semantic_search", "lexical_search", "find_references",
                                             "prism_find_references", "prism_change_context")}}
    return out


def stalls(rows: list[dict]) -> dict:
    # the zero-edit smoke2 runs on the 14 tasks both smokes ran (pendulum had no smoke-1 runs): the "9" of §16.15
    st = [r for r in rows if r["smoke"] == "smoke2" and r["edited"] == 0 and "pendulum" not in r["task"]]
    return {"runs": [{k: r[k] for k in ("run", "end", "turns", "reads", "rereads", "rereads_compacted",
                                         "read_gold_file", "read_gold_function", "cycle_fired",
                                         "cycle_on_compacted", "killed_by_guard")} for r in st],
            "n": len(st), "n_not_killed": sum(not r["killed_by_guard"] for r in st),
            "with_compacted_rereads": sum(r["rereads_compacted"] > 0 for r in st),
            "reads": sum(r["reads"] for r in st), "rereads": sum(r["rereads"] for r in st),
            "rereads_compacted": sum(r["rereads_compacted"] for r in st)}


# ------------------------------------------------------------------------------------------------ 3. shape
def shape(repos: str, tasks: list[dict]) -> dict:
    rows = []
    for t in tasks:
        repo = os.path.join(repos, t["repo"])
        files = [f for f in git(repo, "diff", "--name-only", t["parent"], t["commit"]).split() if is_source(f)]
        funcs, sig, cross, added, removed = [], [], [], [], []
        for f in files:
            before, after = defs(git(repo, "show", f"{t['parent']}:{f}")), defs(git(repo, "show", f"{t['commit']}:{f}"))
            diff = git(repo, "diff", "-U0", t["parent"], t["commit"], "--", f)
            changed_old = [tuple(map(int, (m.group(1), m.group(2) or 1)))
                           for m in re.finditer(r"^@@ -(\d+)(?:,(\d+))? ", diff, re.M)]

            def touched(node, hunks):
                return any(s <= node.end_lineno and node.lineno <= s + max(n, 1) - 1 for s, n in hunks)
            for q, n in before.items():
                if isinstance(n, ast.ClassDef):
                    continue
                if q not in after:
                    removed.append(f"{f}::{q}")
                elif touched(n, changed_old) and not any(q.startswith(p + ".") for p in before
                                                          if not isinstance(before[p], ast.ClassDef)):
                    funcs.append(f"{f}::{q}")
                    if signature(n) != signature(after[q]):
                        sig.append(f"{f}::{q}")
            for q, n in after.items():
                if q not in before and not isinstance(n, ast.ClassDef):
                    added.append(f"{f}::{q}")
        # a changed signature or a removed function whose name another source file mentions
        for fq in sig + removed:
            f, q = fq.split("::")
            leaf = q.split(".")[-1]
            if leaf.startswith("__") and leaf.endswith("__"):
                continue
            hits = [h for h in git(repo, "grep", "-l", "-w", leaf, t["parent"], "--", "*.py").split()
                    if is_source(h.split(":", 1)[1]) and h.split(":", 1)[1] != f]
            if hits:
                cross.append({"def": fq, "other_files": len(hits)})
        kind = ("no_source" if not files else "multi_file" if len(files) > 1
                else "single_function" if len(funcs) + len(added) + len(removed) <= 1 else "single_file_multi_function")
        rows.append({"id": t["id"], "repo": t["repo"], "source_files": files, "changed_functions": len(funcs),
                     "added": len(added), "removed": len(removed), "signature_changed": sig,
                     "cross_file_contract": cross, "kind": kind})
    c = collections.Counter(r["kind"] for r in rows)
    return {"rows": rows, "kinds": dict(c),
            "signature_changed_tasks": sum(bool(r["signature_changed"]) for r in rows),
            "cross_file_contract_tasks": sum(bool(r["cross_file_contract"]) for r in rows),
            "multi_file_or_contract": sum(r["kind"] == "multi_file" or bool(r["cross_file_contract"]) for r in rows),
            "single_file_no_contract": sum(r["kind"] in ("single_function", "single_file_multi_function")
                                           and not r["cross_file_contract"] for r in rows)}


# ------------------------------------------------------------------------------------------------ 4. cost
def cost(tasks: dict) -> dict:
    def wall(smoke):
        return {json.loads(line)["run"]: json.loads(line)["seconds"]
                for line in open(os.path.join(PB, smoke, "pilot_runs.jsonl"))}
    w1, w2 = wall("smoke"), wall("smoke2")
    allr = list(w2.values())
    kept = [s for r, s in w2.items() if r not in KILLED]
    refac = {r: s for r, s in w1.items() if not r.startswith("bf-")}
    bf1 = [s for r, s in w1.items() if r.startswith("bf-")]
    per_arm = {a: statistics.mean([s for r, s in refac.items() if f"__{a}__" in r]) for a in ("BASE_IDE", "PRISM_GW_U")}
    m = statistics.mean(refac.values())
    out = {"smoke2_mean_all_16": round(statistics.mean(allr), 1), "smoke2_median_all_16": statistics.median(allr),
           "smoke2_mean_without_4_killed": round(statistics.mean(kept), 1),
           "smoke2_median_without_4_killed": statistics.median(kept),
           "smoke2_killed_runs_seconds": {r: w2[r] for r in KILLED},
           "smoke1_bugfix_mean_14": round(statistics.mean(bf1), 1),
           "smoke1_refactor_mean_16": round(m, 1), "smoke1_refactor_median_16": statistics.median(refac.values()),
           "smoke1_refactor_mean_per_arm": {a: round(v, 1) for a, v in per_arm.items()},
           "smoke1_refactor_runs": refac}
    by_family = collections.defaultdict(list)
    for r, s in refac.items():
        by_family[tasks[r.split("__")[0]]["family"]].append(s)
    out["smoke1_refactor_mean_by_family"] = {k: round(statistics.mean(v), 1) for k, v in by_family.items()}
    n27 = collections.Counter(t["family"] for t in tasks.values() if not t["id"].startswith("bf-"))
    fam_mean = {k: statistics.mean(v) for k, v in by_family.items()}
    est = sum(n * 2 * fam_mean.get(f, m) for f, n in n27.items()) / 3600
    out["refactor_27"] = {"families": dict(n27), "gpu_hours_per_seed_family_weighted": round(est, 2),
                          "gpu_hours_per_seed_flat_mean": round(27 * 2 * m / 3600, 2),
                          "gpu_hours_3_seeds": round(3 * est, 1), "gpu_hours_5_seeds": round(5 * est, 1)}
    return out


# ------------------------------------------------------------------------------------------------ 5. power
def power() -> dict:
    spec = importlib.util.spec_from_file_location("power", os.path.join(ROOT, "docs/r4/phase3/power.py"))
    P = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(P)
    import numpy as np
    rng = np.random.default_rng(P.SEED)
    rows = []
    for d in (0.13, 0.20, 0.25):
        for share in (0.75, 0.85, 1.0):          # the winning arm's share of the discordant pairs
            p10, p01 = d * (1 - share), d * share
            for M, S, icc in ((27, 1, 0.0), (27, 3, 0.44), (27, 5, 0.44), (54, 1, 0.0), (54, 3, 0.44),
                              (80, 1, 0.0), (80, 3, 0.44)):
                r = P.simulate(M, S, p10, p01, icc, rng)
                rows.append({"tasks": M, "seeds": S, "icc": icc, "discordance": d, "winner_share": share,
                             "net_pp": round(100 * (p01 - p10), 1), "expected_discordant_pairs": round(M * S * d, 1),
                             **{k: round(v, 3) for k, v in r.items() if isinstance(v, float)}})
    return {"rows": rows, "model": "docs/r4/phase3/power.py simulate(); alpha 0.05 two-sided; ICC 0.44 from the "
                                   "confirmation study for multi-seed rows"}


def main(repos: str, out_path: str) -> dict:
    allt = phase_b_tasks()
    tasks = {t["id"]: t for t in allt}
    rows = run_rows(repos, tasks)
    out = {"runs": summarise_runs(rows), "run_rows": rows, "stalls": stalls(rows),
           "shape": shape(repos, [t for t in allt if t["id"].startswith("bf-")]), "cost": cost(tasks),
           "power": power()}
    json.dump(out, open(out_path, "w"), indent=1)
    return out


if __name__ == "__main__":
    o = main(sys.argv[1], sys.argv[2])
    print(json.dumps({k: o[k] for k in ("runs", "cost")}, indent=1))
    print(json.dumps({k: v for k, v in o["stalls"].items() if k != "runs"}, indent=1))
    print(json.dumps({k: v for k, v in o["shape"].items() if k != "rows"}, indent=1))
