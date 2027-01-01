"""Side-by-side scores on the task-general benchmark (docs/r4/phase2/PHASE2_VERIFY.md): BM25, PRISM_GW_R (before Phase
2) and PRISM_GW_S (after), per track, over the same instances and the same gold.

    python -B -m harness.experiments.task_general.compare BM25.json R.json S.json OUT.json

Recall at k files for all three; recall at a token budget for the two PRISM arms (BM25 returns whole files, so it has
no comparable token unit); per-instance wins and losses at k = 5 and 10 (S against R and against BM25); for the
`feature` track, what the sibling exemplar packed and whether its test file is one of the commit's test files; for
`bugfix`, the split between instances with a real traceback and those without.
"""
from __future__ import annotations

import argparse
import json

K = (1, 3, 5, 10)
BUDGETS = (1000, 2000, 4000, 8000)


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 3) if xs else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("bm25")
    ap.add_argument("r")
    ap.add_argument("s")
    ap.add_argument("out")
    a = ap.parse_args(argv)
    rows = {}
    for name, path in (("BM25", a.bm25), ("R", a.r), ("S", a.s)):
        for x in json.load(open(path))["instances"]:
            rows.setdefault((x["repo"], x["commit"]), {})[name] = x
    keys = sorted(rows, key=lambda k: (rows[k]["BM25"]["track"], k))
    out = {"tracks": {}, "wins": {}, "feature_exemplar": {}, "bugfix_by_anchor": {}}
    for t in ("bugfix", "field", "feature"):
        ks = [k for k in keys if rows[k]["BM25"]["track"] == t and rows[k]["BM25"]["gold_present"]
              and all(rows[k].get(n) for n in ("R", "S"))]
        tr = {"scored": len(ks)}
        for n in ("BM25", "R", "S"):
            tr[n] = {f"recall@{k}": _mean(rows[x][n].get(f"recall@{k}") for x in ks) for k in K}
            if n != "BM25":
                tr[n].update({f"recall@{b}tok": _mean(rows[x][n].get(f"recall@{b}tok") for x in ks) for b in BUDGETS})
                tr[n]["recall@all"] = _mean(rows[x][n].get("recall@all") for x in ks)
                toks = sorted(rows[x][n].get("tokens") or 0 for x in ks)
                tr[n]["median_tokens"] = toks[len(toks) // 2] if toks else None
                tr[n]["errors"] = sum(1 for x in ks if rows[x][n].get("error"))
        out["tracks"][t] = tr
        w = {}
        for k in (5, 10):
            for other in ("R", "BM25"):
                s_ = [rows[x]["S"].get(f"recall@{k}") or 0 for x in ks]
                o_ = [rows[x][other].get(f"recall@{k}") or 0 for x in ks]
                w[f"S_vs_{other}@{k}"] = {"better": sum(a_ > b_ for a_, b_ in zip(s_, o_)),
                                          "worse": sum(a_ < b_ for a_, b_ in zip(s_, o_)),
                                          "same": sum(a_ == b_ for a_, b_ in zip(s_, o_))}
        out["wins"][t] = w
        if t == "bugfix":
            for src in ("traceback", "anchors"):
                kk = [x for x in ks if rows[x]["S"].get("anchor_source") == src]
                out["bugfix_by_anchor"][src] = {
                    "instances": len(kk),
                    **{f"{n}@{k}": _mean(rows[x][n].get(f"recall@{k}") for x in kk) for n in ("BM25", "R", "S")
                       for k in (5, 10)}}
        if t == "feature":
            ex = [(x, rows[x]["S"].get("exemplar")) for x in ks]
            shown = [(x, e) for x, e in ex if e]
            full = [(x, e) for x, e in shown if {"definition", "registration", "test"} <= set(e["parts"])]
            hooked = [(x, e) for x, e in shown if {"definition", "test"} <= set(e["parts"])
                      and ({"registration", "decorator"} & set(e["parts"]))]
            test_hit = [x for x, e in shown if set(e["parts"].get("test", [])) & set(rows[x]["BM25"]["gold"])]
            out["feature_exemplar"] = {
                "instances": len(ks), "exemplar_shown": len(shown),
                "definition_registration_and_test": len(full),
                "definition_registration_or_decorator_and_test": len(hooked),
                "with_definition_and_test": sum(1 for _x, e in shown if {"definition", "test"} <= set(e["parts"])),
                "its_test_file_is_a_gold_test_file": len(test_hit),
                "median_tokens": sorted(e["tokens"] or 0 for _x, e in shown)[len(shown) // 2] if shown else None,
                "per_instance": [{"repo": x[0], "commit": x[1][:10], "sibling": e["sibling"], "parts": e["parts"],
                                  "tokens": e["tokens"]} for x, e in shown]}
    json.dump(out, open(a.out, "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "feature_exemplar"}, indent=1))
    print(json.dumps({k: v for k, v in out["feature_exemplar"].items() if k != "per_instance"}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
