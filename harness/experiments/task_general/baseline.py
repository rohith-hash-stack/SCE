"""A deterministic lexical baseline for the task-general benchmark (docs/r4/phase1/BENCHMARK.md): BM25 over the
repository's Python files at the instance's parent commit, no PRISM.

    python -B -m harness.experiments.task_general.baseline CLONES_DIR INSTANCES.jsonl OUT.json

Queries, per track (identifiers only, split on `_` and case, the same tokenizer for files and queries):
- `bugfix`: the identifiers on the lines the commit added or changed in its test files (what a failing test names,
  without running it; the Phase 2 traceback track replaces this with a real traceback);
- `field`: the class and field names;
- `feature`: the new definition's decorator and the identifiers of the definition's own file name.

Ranked candidates: non-test Python files for `bugfix`; every Python file except the declaring / defining files for
`field` and `feature`. The score per instance is the recall of the gold files at 1, 3, 5 and 10 (gold files absent at
the parent, i.e. created by the commit, are left out of the denominator and counted apart).
"""
from __future__ import annotations

import argparse
import io
import json
import math
import os
import re
import subprocess
import tarfile
from collections import Counter

from harness.experiments.task_general.mine import hunks, is_test

TOKEN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
STOP = {"self", "cls", "def", "class", "return", "import", "from", "assert", "none", "true", "false", "test", "tests",
        "pytest", "mark", "parametrize", "fixture", "if", "else", "for", "in", "is", "not", "and", "or", "with", "as",
        "lambda", "async", "await", "raise", "raises", "str", "int", "list", "dict", "len", "the", "a"}
K = (1, 3, 5, 10)


def words(text: str) -> list[str]:
    out = []
    for t in TOKEN.findall(text):
        parts = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", t).lower().split("_")
        out += [p for p in parts if len(p) > 1 and p not in STOP]
    return out


def tree(repo: str, rev: str) -> dict[str, str]:
    data = subprocess.run(["git", "-C", repo, "archive", "--format=tar", rev], capture_output=True).stdout
    out = {}
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for m in tar.getmembers():
            if m.isfile() and m.name.endswith(".py") and m.size < 2_000_000:
                out[m.name] = tar.extractfile(m).read().decode("utf8", "replace")
    return out


class BM25:
    def __init__(self, docs: dict[str, str], k1: float = 1.2, b: float = 0.75):
        self.tf = {d: Counter(words(t) + words(d.replace("/", " ").replace(".py", ""))) for d, t in docs.items()}
        self.len = {d: sum(c.values()) for d, c in self.tf.items()}
        self.avg = sum(self.len.values()) / max(1, len(self.len))
        df = Counter()
        for c in self.tf.values():
            df.update(c.keys())
        n = len(self.tf)
        self.idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5)) for w, f in df.items()}
        self.k1, self.b = k1, b

    def rank(self, query: list[str], allowed) -> list[str]:
        q = Counter(query)
        scores = []
        for d, c in self.tf.items():
            if not allowed(d):
                continue
            s = 0.0
            for w, qn in q.items():
                f = c.get(w)
                if f:
                    s += qn * self.idf[w] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[d] / self.avg))
            scores.append((-s, d))
        return [d for s, d in sorted(scores) if s < 0]


def query_for(repo: str, inst: dict) -> list[str]:
    if inst["track"] == "bugfix":
        q = []
        for f in inst["test_files"]:
            for h in hunks(repo, inst["commit"], f):
                q += words("\n".join(h["added"]))
        return q
    if inst["track"] == "field":
        return sum((words(x["class"]) + words(x["field"]) for x in inst["fields"]), [])
    return sum((words(d["decorator"]) + words(os.path.basename(d["file"])[:-3]) for d in inst["new_definitions"]), [])


def score(repo: str, inst: dict, docs: dict[str, str]) -> dict:
    if inst["track"] == "bugfix":
        gold = set(inst["gold_files"])
        allowed = lambda d: not is_test(d)
    elif inst["track"] == "field":
        gold = set(inst["gold_files"])
        allowed = lambda d: d not in set(inst["declaring_files"])
    else:
        gold = set(inst["gold_files"]) | set(inst["test_files"]) | {r["file"] for r in inst["registrations"]}
        gold -= set(inst["definition_files"])
        allowed = lambda d: d not in set(inst["definition_files"])
    present = {g for g in gold if g in docs}
    ranked = BM25(docs).rank(query_for(repo, inst), allowed)
    rec = {f"recall@{k}": (len(present & set(ranked[:k])) / len(present)) if present else None for k in K}
    return {"repo": inst["repo"], "commit": inst["commit"], "track": inst["track"], "gold": sorted(gold),
            "gold_present": len(present), "gold_created": len(gold - present), "top10": ranked[:10], **rec}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("clones")
    ap.add_argument("instances")
    ap.add_argument("out")
    a = ap.parse_args(argv)
    rows = []
    for line in open(a.instances):
        inst = json.loads(line)
        repo = os.path.join(a.clones, inst["repo"])
        rows.append(score(repo, inst, tree(repo, inst["parent"])))
    summary = {}
    for t in ("bugfix", "field", "feature"):
        rs = [r for r in rows if r["track"] == t and r["gold_present"]]
        summary[t] = {"instances": sum(1 for r in rows if r["track"] == t), "scored": len(rs),
                      **{f"mean_recall@{k}": round(sum(r[f"recall@{k}"] for r in rs) / len(rs), 3) if rs else None
                         for k in K}}
    json.dump({"method": "BM25 over Python files at the parent commit (harness/experiments/task_general/baseline.py)",
               "summary": summary, "instances": rows}, open(a.out, "w"), indent=1)
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
