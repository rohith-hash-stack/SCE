"""Phase A2 preparation, CPU only (docs/r4/phase4/NO_ANCHOR_DESIGN.md §12).

1. `source_only`: Phase A1's rankings restricted to non-test Python source, the locked A2 baseline. Computed from the
   stored top-50 per-file lists (`results.jsonl`): an anchor ranked past the 50th file counts as a miss, and a task
   whose filtered list has fewer than 5 entries without a hit is counted as `undetermined_top5`. `hybrid_src` is the
   reciprocal rank fusion (k = 60) of the filtered BM25 and dense lists. Recall within 4,000 tokens uses each listed
   chunk's text at the task's revision (first 60 lines, 4 characters per token).
2. `tag_unscored`: the tasks Phase A1 could not score (no anchor at the revision), tagged for a later class- or
   file-level score: the enclosing class of a function the fix added when that class exists at the revision, else
   the changed source file.
3. `scope`: the v2 card build's size: every function and method (nested functions included) in non-test Python
   source at the frozen tasks' revisions, deduplicated by (repository, body hash) and by (repository, qualified name,
   body hash), and the card plan (one row per unique function: its key and the states that hold it).

    python -m harness.experiments.r4.noanchor.a2_prep CLONES OUT
"""
from __future__ import annotations

import ast
import collections
import hashlib
import json
import os
import subprocess
import sys

from harness.experiments.r4.noanchor import phase_a1 as A
from harness.experiments.task_general.mine import is_test

A1_RESULTS = os.path.join(A.ROOT, "reports/task_general/phase4/noanchor/phase_a1/results.jsonl")
SRC_ENGINES = ("bm25", "dense", "hybrid", "prism_t")
SUMMARIES_PER_SECOND = 555 / 615      # reports/prism_summarize_live: v2 on Kaggle T4 x2, model load and repair included


def is_src(path: str) -> bool:
    return path.endswith(".py") and not is_test(path)


def _git(clone, *args, inp=None):
    return subprocess.run(["git", "-C", clone, *args], input=inp, capture_output=True, text=True).stdout


def _file_at(clone: str, rev: str, path: str, cache: dict) -> list[str]:
    key = (clone, rev, path)
    if key not in cache:
        cache[key] = _git(clone, "show", f"{rev}:{path}").splitlines()
    return cache[key]


def source_only(clones: str, results: str = A1_RESULTS) -> dict:
    tasks = {t["id"]: t for t in A.load()}
    rows = [json.loads(x) for x in open(results)]
    files: dict = {}
    per = []
    for r in rows:
        if r["n_anchors"] == 0:
            continue
        t = tasks[r["id"]]
        clone = os.path.join(clones, t["repo"])
        spans = {}
        for g in t["anchors"]:
            path, _, qual = g.partition("::")
            sp = A._def_span("\n".join(_file_at(clone, t["parent"], path, files)), qual)
            if sp:
                spans[g] = (path, *sp)
        lists = {e: [tuple(x) for x in r["engines"][e]["top"] if is_src(x[0])] for e in SRC_ENGINES}
        b, d = lists["bm25"], lists["dense"]
        key = {it: it for it in b + d}
        score = collections.defaultdict(float)
        for lst in (b, d):
            for pos, it in enumerate(lst):
                score[it] += 1.0 / (A.RRF_K + pos + 1)
        fused = [key[i] for i, _s in sorted(score.items(), key=lambda x: (-x[1], x[0]))]
        lists = {"bm25_src": b, "dense_src": d, "hybrid_src": fused, "prism_t": lists["prism_t"]}

        def cost(it):
            lines = _file_at(clone, t["parent"], it[0], files)[it[1] - 1:it[2]][:A.CHUNK_LINES]
            return max(1, len("\n".join(lines)) // 4)
        rec = {"id": r["id"], "family": r["family"], "repo": r["repo"], "prompt_pass": r["prompt_pass"],
               "banned_hint_shown": r["banned_hint_shown"], "class_word_subset": r["class_word_subset"]}
        for e, its in lists.items():
            m = A.metrics(its, spans, cost)
            m["undetermined_top5"] = bool(not m["top5"] and len(its) < 5)
            rec[e] = m
        per.append(rec)
    splits = {"all": lambda r: True, "prompt_pass=1": lambda r: r["prompt_pass"] == 1,
              "prompt_pass=2": lambda r: r["prompt_pass"] == 2, "hint_shown": lambda r: r["banned_hint_shown"],
              "class_word_subset": lambda r: r["class_word_subset"]}
    for fam in sorted({r["family"] for r in per}):
        splits[f"family={fam}"] = (lambda f: lambda r: r["family"] == f)(fam)
    out = {}
    for name, f in splits.items():
        sel = [r for r in per if f(r)]
        out[name] = {e: {"n": len(sel), "top1": A._mean([r[e]["top1"] for r in sel]),
                         "top5": A._mean([r[e]["top5"] for r in sel]), "mrr": A._mean([r[e]["rr"] for r in sel]),
                         "recall_4k": A._mean([r[e]["recall_4k"] for r in sel]),
                         "undetermined_top5": sum(r[e]["undetermined_top5"] for r in sel)}
                     for e in ("bm25_src", "dense_src", "hybrid_src", "prism_t")}
    paired = {}
    for a, b2 in (("hybrid_src", "bm25_src"), ("dense_src", "bm25_src"), ("hybrid_src", "dense_src"),
                  ("hybrid_src", "prism_t"), ("bm25_src", "prism_t")):
        ra = [r[a]["rank"] or 10 ** 6 for r in per]
        rb = [r[b2]["rank"] or 10 ** 6 for r in per]
        better, worse = sum(x < y for x, y in zip(ra, rb)), sum(x > y for x, y in zip(ra, rb))
        d5 = [(r["repo"], float(r[a]["top5"]) - float(r[b2]["top5"])) for r in per]
        paired[f"{a} vs {b2}"] = {"better": better, "worse": worse, "ties": len(per) - better - worse,
                                  "sign_p": round(A._sign_p(better, worse), 4), "top5_diff": A._mean([x for _r, x in d5]),
                                  "top5_diff_ci95": A._boot_ci(d5)}
    return {"note": "from Phase A1's stored top-50 per-file lists, filtered to non-test Python source", "tasks": len(per),
            "splits": out, "paired": paired, "per_task": per}


def tag_unscored(clones: str, results: str = A1_RESULTS) -> list[dict]:
    tasks = {t["id"]: t for t in A.load()}
    alltasks = {}
    for rel in json.load(open(A.FROZEN))["task_files"].values():
        for t in json.load(open(os.path.join(A.ROOT, rel)))["tasks"]:
            alltasks[t["id"]] = t
    out = []
    for r in map(json.loads, open(results)):
        if r["n_anchors"]:
            continue
        t, full = tasks[r["id"]], alltasks[r["id"]]
        clone = os.path.join(clones, t["repo"])
        src_files = [f for f in full["gold_files"] if is_src(f)]
        classes = []
        for g in t["anchors"]:
            path, _, qual = g.partition("::")
            parts = qual.split(".")
            if len(parts) > 1:
                cls = ".".join(parts[:-1])
                text = _git(clone, "show", f"{t['parent']}:{path}")
                if A._def_span(text, cls):
                    classes.append(f"{path}::{cls}")
        level = "class" if classes else "file"
        out.append({"id": r["id"], "family": r["family"], "repo": t["repo"],
                    "reason": "no gold function" if not t["anchors"] else "every gold function is added by the fix",
                    "level": level, "anchors": sorted(set(classes)) if classes else src_files,
                    "files_exist_at_revision": all(_git(clone, "cat-file", "-t", f"{t['parent']}:{f}").strip() == "blob"
                                                   for f in src_files)})
    return out


def _functions(text: str) -> list[tuple[str, str]]:
    """(qualified name, body hash) of every function and method, nested ones included."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError):
        return []
    lines = text.splitlines()
    out = []

    def walk(body, prefix):
        for n in body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                src = "\n".join(lines[min([n.lineno] + [d.lineno for d in n.decorator_list]) - 1:n.end_lineno])
                out.append((prefix + n.name, hashlib.sha256(src.encode()).hexdigest()[:20]))
                walk(n.body, prefix + n.name + ".")
            elif isinstance(n, ast.ClassDef):
                walk(n.body, prefix + n.name + ".")
            elif isinstance(n, (ast.If, ast.Try, ast.With, ast.For, ast.While)):
                for field in ("body", "orelse", "finalbody", "handlers"):
                    for sub in getattr(n, field, []) or []:
                        walk(getattr(sub, "body", [sub]) if isinstance(sub, ast.ExceptHandler) else [sub], prefix)
    walk(tree.body, "")
    return out


def scope(clones: str, plan_path: str) -> dict:
    """The unique functions to summarize, and the card plan (written to `plan_path`, JSON lines)."""
    states = collections.defaultdict(set)
    for t in A.load():
        states[t["repo"]].add(t["parent"])
    by_body: dict = {}
    by_qual_body: dict = {}
    per_repo = {}
    blob_funcs: dict = {}
    with open(plan_path, "w") as plan:
        for repo, revs in sorted(states.items()):
            clone = os.path.join(clones, repo)
            seen_body, seen_qb, per_state = {}, {}, []
            for rev in sorted(revs):
                entries = [ln.split(None, 3) for ln in _git(clone, "ls-tree", "-r", rev).splitlines()]
                files = [(e[2], e[3]) for e in entries if len(e) == 4 and e[1] == "blob" and is_src(e[3])]
                need = [b for b, _p in files if b not in blob_funcs]
                if need:
                    out = subprocess.run(["git", "-C", clone, "cat-file", "--batch"], input=("\n".join(need) + "\n").encode(),
                                         capture_output=True).stdout
                    pos = 0
                    for b in need:
                        nl = out.index(b"\n", pos)
                        size = int(out[pos:nl].split()[2])
                        blob_funcs[b] = _functions(out[nl + 1:nl + 1 + size].decode("utf8", "replace"))
                        pos = nl + 1 + size + 1
                n_state = 0
                for b, path in files:
                    for qual, h in blob_funcs[b]:
                        n_state += 1
                        seen_body.setdefault(h, set()).add(rev)
                        seen_qb.setdefault((path, qual, h), set()).add(rev)
                per_state.append(n_state)
            for (path, qual, h), revs_ in sorted(seen_qb.items()):
                plan.write(json.dumps({"repo": repo, "path": path, "qualname": qual, "body_sha": h,
                                       "states": sorted(r[:12] for r in revs_)}) + "\n")
            per_repo[repo] = {"states": len(revs), "functions_per_state_median": sorted(per_state)[len(per_state) // 2],
                              "unique_by_body": len(seen_body), "unique_by_path_qualname_body": len(seen_qb)}
            by_body[repo], by_qual_body[repo] = len(seen_body), len(seen_qb)
            print(repo, per_repo[repo], flush=True)
    total_body, total_qb = sum(by_body.values()), sum(by_qual_body.values())
    hours = {k: round(v / SUMMARIES_PER_SECOND / 3600, 1) for k, v in
             {"unique_by_body": total_body, "unique_by_path_qualname_body": total_qb}.items()}
    return {"per_repo": per_repo, "unique_by_body": total_body, "unique_by_path_qualname_body": total_qb,
            "summaries_per_second_assumed": round(SUMMARIES_PER_SECOND, 3), "gpu_hours_t4x2": hours}


def main(argv=None) -> int:
    clones, out = (argv or sys.argv[1:])[:2]
    os.makedirs(out, exist_ok=True)
    so = source_only(clones)
    json.dump(so, open(os.path.join(out, "source_only.json"), "w"), indent=1)
    tags = tag_unscored(clones)
    json.dump(tags, open(os.path.join(out, "unscored_tags.json"), "w"), indent=1)
    sc = scope(clones, os.path.join(out, "card_plan.jsonl"))
    json.dump(sc, open(os.path.join(out, "scope.json"), "w"), indent=1)
    print(json.dumps({"source_only_all": so["splits"]["all"], "paired": so["paired"], "scope": {
        k: v for k, v in sc.items() if k != "per_repo"}, "unscored": tags}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
