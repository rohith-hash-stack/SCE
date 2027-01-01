"""Arm T, offline: `T_switch` vs `T_combined` on the benchmark's bug-fix tasks with a real traceback, recall of gold
files within 4,000 tokens (docs/r4/phase3/ARM_T.md). No model, no embeddings.

    python -B -m harness.experiments.task_general.arm_t_offline CLONES_DIR INSTANCES.jsonl TB.jsonl OUT.json [--jobs N]
    python -B -m harness.experiments.task_general.arm_t_offline --summarize OUT.json REPORT.json

Per instance, at its parent commit:

| system | the 4K packet |
|---|---|
| `bm25_tb` | BM25 best chunk per file, the query plus the traceback's identifiers (`T_combined` with no slice) |
| `T_switch` | the traceback replaces BM25: Phase 2.5's BM25-seeded S (`hybrid.py` `seeded`): the traceback slice fused (RRF) with BM25's chunk definitions for the task query |
| `T_switch_slice_only` | the traceback slice alone, definitions up to 60 lines |
| `T_combined` | `retrieval_packet.build_packet` with the caps fixed beforehand: 3 slice definitions, 30 lines each, 1,000 tokens, then `bm25_tb` in the rest |
| `T_combined[k,L,cap]` | the same with other caps: the sensitivity grid |
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import tempfile

GRID_K = (1, 2, 3, 5, 8)
GRID_LINES = (15, 30, 60)
GRID_CAP = (500, 1000, 1500, 2000)


def run_one(job: tuple) -> dict:
    clones, inst, tb = job
    from harness.experiments.r3 import retrieval_packet as rp
    from harness.experiments.r3.working_index import WorkingIndex
    from harness.experiments.task_general.baseline import query_for, tree
    from harness.experiments.task_general.hybrid import BUDGET, _symbol_for, chunk_text, pack, recall, rrf
    from harness.experiments.task_general.prism_bench import TOKENIZER, _worktree, gold_and_filter
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(TOKENIZER)
    cache: dict[str, int] = {}

    def count(s):
        if s not in cache:
            cache[s] = len(tok.encode(s).ids)
        return cache[s]
    clone = os.path.join(clones, inst["repo"])
    tmp = tempfile.mkdtemp(prefix="armt-")
    work, shadow = os.path.join(tmp, "work"), os.path.join(tmp, "shadow")
    rec = {"repo": inst["repo"], "commit": inst["commit"]}
    wi = None
    try:
        docs = tree(clone, inst["parent"])
        gold, allowed = gold_and_filter(inst)
        present = {g for g in gold if g in docs}
        rec["gold_present"] = sorted(present)
        corpus = rp.Corpus(docs, allowed)
        query = query_for(clone, inst)
        _worktree(clone, inst["parent"], work)
        wi = WorkingIndex(work, shadow, incremental=True, lazy_tags=True)
        b = wi.builder
        items = rp.slice_defs(b, shadow, tb["text"])
        rec["slice"] = [f"{q} ({rel})" for rel, _lo, _hi, q in items[:10]]
        out = {}

        def put(name, p):
            out[name] = {"ranked": p.ranked[:50], "found": p.files, "tokens": p.tokens, **p.parts,
                         **recall(present, p.ranked, set(p.files))}
        put("bm25_tb", rp.build_packet(corpus, query, count, tb["text"], None))
        put("T_combined", rp.build_packet(corpus, query, count, tb["text"], items))
        for k in GRID_K:
            for L in GRID_LINES:
                for cap in GRID_CAP:
                    put(f"T_combined[{k},{L},{cap}]", rp.build_packet(corpus, query, count, tb["text"], items,
                                                                       k=k, max_lines=L, cap=cap))
        # T_switch: Phase 2.5's seeded system on the traceback (hybrid.py), and its slice alone
        plist = [q for _rel, _lo, _hi, q in items]
        qfile = {q: rel for rel, _lo, _hi, q in items}
        franked, _best = corpus.best_chunks(query)
        blist = []
        for key in corpus.chunks_bm25.rank(query, lambda d: True):
            c = corpus._key[key]
            q = _symbol_for(b, shadow, c[0], c[1]) or _symbol_for(b, shadow, c[0], min(c[2], c[1] + 1))
            if q and q not in blist:
                blist.append(q)
            if len(blist) >= 40:
                break
        symtext = {}
        for q in set(plist) | set(blist):
            s = b.symbol_table.get(q)
            if s is None or not s.file:
                continue
            rel = os.path.relpath(s.file, shadow) if os.path.isabs(s.file) else s.file
            qfile[q] = rel
            if rel in corpus.lines:
                symtext[q] = chunk_text(corpus.lines[rel], s.line_range[0], s.line_range[1], rel)
        for name, units in (("T_switch", rrf([plist, blist])), ("T_switch_slice_only", plist)):
            units = [q for q in units if q in symtext and allowed(qfile[q])]
            order, found, used = pack(units, lambda q: count(symtext[q]), lambda q: qfile[q], BUDGET)
            out[name] = {"ranked": order[:50], "found": sorted(found), "tokens": used,
                         **recall(present, order, found)}
        rec["systems"] = out
    except Exception as exc:  # noqa: BLE001 - recorded; the run goes on
        import traceback
        where = traceback.extract_tb(exc.__traceback__)[-1]
        rec["error"] = f"{type(exc).__name__}: {exc} at {where.filename}:{where.lineno}"[:500]
    finally:
        if wi is not None:
            try:
                wi.close()
            except Exception:  # noqa: BLE001
                pass
        subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
        subprocess.run(["git", "-C", clone, "worktree", "prune"], capture_output=True)
        shutil.rmtree(tmp, ignore_errors=True)
    return rec


def summarize(rows: list[dict]) -> dict:
    rows = [r for r in rows if not r.get("error") and r.get("gold_present")]
    names = list(rows[0]["systems"]) if rows else []
    mean = lambda name, k: round(sum(r["systems"][name][k] for r in rows) / len(rows), 3)   # noqa: E731
    table = {n: {k: mean(n, k) for k in ("recall@1", "recall@3", "recall@5", "recall@10", "recall@4k")}
             | {"tokens": round(sum(r["systems"][n]["tokens"] for r in rows) / len(rows))} for n in names}

    def paired(a, b):
        w = sum(r["systems"][a]["recall@4k"] > r["systems"][b]["recall@4k"] for r in rows)
        l_ = sum(r["systems"][a]["recall@4k"] < r["systems"][b]["recall@4k"] for r in rows)
        return {"better": w, "worse": l_, "tied": len(rows) - w - l_}
    grid = sorted((n for n in names if n.startswith("T_combined[")), key=lambda n: -table[n]["recall@4k"])
    return {"instances": len(rows), "systems": {n: table[n] for n in names if not n.startswith("T_combined[")},
            "paired_4k": {"T_combined vs T_switch": paired("T_combined", "T_switch"),
                          "T_combined vs bm25_tb": paired("T_combined", "bm25_tb"),
                          "T_switch vs bm25_tb": paired("T_switch", "bm25_tb")},
            "grid_top": {n: table[n] for n in grid[:10]},
            "grid_all_4k": {n: table[n]["recall@4k"] for n in sorted(grid)}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("args", nargs="+")
    ap.add_argument("--summarize", action="store_true")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--mem-gb", type=float, default=6.0)
    a = ap.parse_args(argv)
    if a.summarize:
        src, out = a.args
        rep = summarize(json.load(open(src))["instances"])
        json.dump(rep, open(out, "w"), indent=1)
        print(json.dumps({k: v for k, v in rep.items() if k != "grid_all_4k"}, indent=1))
        return 0
    from harness.experiments.task_general.prism_bench import _run_checkpointed
    clones, instances, tbs_path, out = a.args
    tbs = {}
    for x in open(tbs_path):
        r = json.loads(x)
        if r.get("status") == "traceback":
            tbs[(r["repo"], r["commit"])] = r
    insts = [i for i in (json.loads(x) for x in open(instances))
             if i["track"] == "bugfix" and (i["repo"], i["commit"]) in tbs]
    jobs = [(os.path.abspath(clones), i, tbs[(i["repo"], i["commit"])]) for i in insts]
    rows = _run_checkpointed(jobs, a.jobs, out + ".partial.jsonl", a.mem_gb, fn=run_one)
    json.dump({"method": "Arm T offline (harness/experiments/task_general/arm_t_offline.py)", "instances": rows},
              open(out, "w"), indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
