"""Phase A2 follow-up, CPU only (docs/r4/phase4/NO_ANCHOR_DESIGN.md §14): cards as navigation context.

1. `file_level`: file-level Top-1/5/10 for all 142 scored tasks from Phase A1's stored top-50 per-file lists
   (non-test Python source), split pilot (9 repositories, 91 tasks) / held-out (6 repositories, 51 tasks); per
   repository the non-test Python source file count; the function count of the gold files; how often the right file's
   best chunk is the wrong function; and the two RRF formulas (A1's §12 `hybrid_src` vs A2's `combined`).
2. `card_content`: what the v2 summaries add over the signature and docstring (all 13,888 pilot cards, plus a fixed
   10-card spot check of gold functions), and the outline size of the Top-5 files under three presentations.

    python -m harness.experiments.r4.noanchor.a2_nav CLONES OUT
"""
from __future__ import annotations

import ast
import collections
import gzip
import json
import os
import random
import re
import subprocess
import sys

from harness.experiments.r4.noanchor import phase_a1 as A
from harness.experiments.r4.noanchor import phase_a2 as P
from harness.experiments.r4.noanchor.a2_prep import A1_RESULTS, is_src

TABLE = os.path.join(A.ROOT, "reports/task_general/phase4/noanchor/a2_pilot/table")
RUN = os.path.join(A.ROOT, "reports/task_general/phase4/noanchor/a2_pilot/run")
TOKEN_CHARS = 4                                    # A1's token estimate


def _git(clone, *args):
    return subprocess.run(["git", "-C", clone, *args], capture_output=True, text=True).stdout


def _pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))] if xs else None


def _rank(paths, gold):
    return next((k for k, p in enumerate(paths, 1) if p in gold), None)


def _rate(ranks, k):
    return round(sum(r is not None and r <= k for r in ranks) / len(ranks), 3) if ranks else None


def _rrf_files(*lists, tie=None):
    """RRF (k = 60) over file lists; ties broken by the position in `tie` (default: alphabetical)."""
    score = collections.defaultdict(float)
    for lst in lists:
        for pos, f in enumerate(lst):
            score[f] += 1.0 / (A.RRF_K + pos + 1)
    pos_in = {f: i for i, f in enumerate(tie or [])}
    return sorted(score, key=lambda f: (-score[f], pos_in.get(f, 10 ** 6), f))


def _rrf_tuples_a1(b, d):
    """§12's `hybrid_src` exactly: RRF keyed by (path, lo, hi), ties alphabetical."""
    score = collections.defaultdict(float)
    for lst in (b, d):
        for pos, it in enumerate(lst):
            score[it] += 1.0 / (A.RRF_K + pos + 1)
    return [i for i, _s in sorted(score.items(), key=lambda x: (-x[1], x[0]))]


def _functions(src: str) -> tuple[int, int]:
    """(all defs incl. nested, top-level functions + methods)."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return 0, 0
    allf = sum(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) for n in ast.walk(tree))
    outer = 0
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            outer += 1
        elif isinstance(n, ast.ClassDef):
            outer += sum(isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) for m in ast.walk(n))
    return allf, outer


def file_level(clones: str) -> dict:
    tasks = {t["id"]: t for t in A.load()}
    pilot = {t["id"] for t in P.pilot_tasks()}
    rows = [json.loads(x) for x in open(A1_RESULTS)]
    cache, src_count, per = {}, {}, []
    for r in rows:
        if r["n_anchors"] == 0:
            continue
        t = tasks[r["id"]]
        clone = os.path.join(clones, t["repo"])
        spans = {}
        for g in t["anchors"]:
            path, _, qual = g.partition("::")
            key = (t["repo"], t["parent"], path)
            if key not in cache:
                cache[key] = _git(clone, "show", f"{t['parent']}:{path}")
            sp = A._def_span(cache[key], qual)
            if sp:
                spans[g] = (path, *sp)
        gold = {s[0] for s in spans.values()}
        if (t["repo"], t["parent"]) not in src_count:
            src_count[(t["repo"], t["parent"])] = sum(is_src(p) for p in _git(clone, "ls-tree", "-r", "--name-only",
                                                                             t["parent"]).split("\n") if p)
        b = [tuple(x) for x in r["engines"]["bm25"]["top"] if is_src(x[0])]
        d = [tuple(x) for x in r["engines"]["dense"]["top"] if is_src(x[0])]
        bf, df = [x[0] for x in b], [x[0] for x in d]
        a1 = _rrf_tuples_a1(b, d)
        a1_files = list(dict.fromkeys(x[0] for x in a1))
        lists = {"bm25_src": bf, "dense_src": df, "combined_dense_tiebreak": _rrf_files(bf, df, tie=df),
                 "combined_alpha_tiebreak": _rrf_files(bf, df), "a1_hybrid_src_formula": a1_files}
        rec = {"id": r["id"], "repo": t["repo"], "split": "pilot" if r["id"] in pilot else "held_out",
               "family": r["family"], "prompt_pass": r["prompt_pass"],
               "file_rank": {e: _rank(l, gold) for e, l in lists.items()},
               "fn_rank_a1_hybrid": next((k for k, it in enumerate(a1, 1)
                                          if any(A.finds(it, s) for s in spans.values())), None),
               "a1_top1_is_tie": len(a1) > 1 and b and d and b[0] != d[0] and a1[0] in (b[0], d[0]),
               "dense_file_hit_wrong_function": None, "gold_fns": []}
        rk = rec["file_rank"]["dense_src"]
        if rk is not None:
            it = d[rk - 1]
            rec["dense_file_hit_wrong_function"] = not any(A.finds(it, s) for s in spans.values())
        for g in sorted(gold):
            rec["gold_fns"].append(_functions(cache[(t["repo"], t["parent"], g)]))
        per.append(rec)
    out = {"tasks": len(per), "splits": {}}
    for name, sel in (("all", per), ("pilot", [r for r in per if r["split"] == "pilot"]),
                      ("held_out", [r for r in per if r["split"] == "held_out"])):
        out["splits"][name] = {e: {"n": len(sel), **{f"top{k}": _rate([r["file_rank"][e] for r in sel], k)
                                                    for k in (1, 5, 10)}}
                               for e in per[0]["file_rank"]}
        hits = [r for r in sel if r["dense_file_hit_wrong_function"] is not None and r["file_rank"]["dense_src"] <= 5]
        out["splits"][name]["dense_top5_file_hits_with_wrong_function"] = \
            f"{sum(r['dense_file_hit_wrong_function'] for r in hits)}/{len(hits)}"
    repo = collections.defaultdict(lambda: {"tasks": 0, "states": set()})
    for r in per:
        repo[r["repo"]]["tasks"] += 1
        repo[r["repo"]]["split"] = r["split"]
    for (rp, rev), n in src_count.items():
        repo[rp]["states"].add(n)
    out["per_repo"] = {rp: {"split": v["split"], "tasks": v["tasks"],
                            "src_files_median": _pct(sorted(v["states"]), 0.5),
                            "dense_file_top5": _rate([r["file_rank"]["dense_src"] for r in per if r["repo"] == rp], 5)}
                       for rp, v in sorted(repo.items(), key=lambda x: (x[1]["split"], x[0]))}
    gf_all = [a for r in per for a, _o in r["gold_fns"]]
    gf_task = [max(a for a, _o in r["gold_fns"]) for r in per]        # the largest gold file of each task
    out["gold_file_functions"] = {
        "per_gold_file": {"n": len(gf_all), "median": _pct(gf_all, .5), "p75": _pct(gf_all, .75),
                          "p90": _pct(gf_all, .9), "max": max(gf_all)},
        "per_task_largest": {"median": _pct(gf_task, .5), "p75": _pct(gf_task, .75), "p90": _pct(gf_task, .9),
                             **{f"share_ge_{k}": round(sum(x >= k for x in gf_task) / len(gf_task), 3)
                                for k in (10, 20, 50, 100)}},
        "by_split": {s: {"median": _pct([max(a for a, _o in r["gold_fns"]) for r in per if r["split"] == s], .5),
                         "p90": _pct([max(a for a, _o in r["gold_fns"]) for r in per if r["split"] == s], .9)}
                     for s in ("pilot", "held_out")}}
    pil = [r for r in per if r["split"] == "pilot"]
    out["fusion_note"] = {
        "a1_hybrid_src_top1_fn_142": _rate([r["fn_rank_a1_hybrid"] for r in per], 1),
        "a1_hybrid_src_top1_fn_pilot91": _rate([r["fn_rank_a1_hybrid"] for r in pil], 1),
        "a1_top1_from_a_rank1_tie_142": sum(bool(r["a1_top1_is_tie"]) for r in per)}
    return {"summary": out, "per_task": per}


# ------------------------------------------------------------------------------------------------ card content
_STOP = set("a an the of to and or for in on by with from into as is are be it its this that which when if then "
            "than via each any all given using use uses used returns return value values".split())


def _words(text):
    parts = re.findall(r"[A-Za-z][a-z]+|[A-Z]+(?![a-z])|\d+", text or "")
    return {p.lower().rstrip("s") for p in parts if len(p) > 2 and p.lower() not in _STOP}


def _doc_line(doc: str) -> str:
    for ln in (doc or "").strip().splitlines():
        if ln.strip():
            return ln.strip()
    return ""


def card_content(top_files_from: str = "dense_src", k_files: int = 5) -> dict:
    cards = {json.loads(x)["key"]: json.loads(x) for x in gzip.open(os.path.join(TABLE, "cards.jsonl.gz"), "rt")}
    meta = {json.loads(x)["key"]: json.loads(x) for x in gzip.open(os.path.join(TABLE, "cards_meta.jsonl.gz"), "rt")}
    summ = {json.loads(x)["key"]: json.loads(x)["summary"] for x in open(os.path.join(RUN, "summaries.jsonl"))}
    states = {}
    for x in gzip.open(os.path.join(TABLE, "state_functions.jsonl.gz"), "rt"):
        d = json.loads(x)
        states[(d["repo"], d["rev"])] = d["functions"]
    # novelty: summary words absent from the card text (name, scope, signature, callees, callers, docstring)
    nov, nov_doc, nov_nodoc, lens, doclens, has_doc = [], [], [], [], [], 0
    for k, c in cards.items():
        s = summ.get(k, "")
        sw, cw = _words(s), _words(c["card"])
        frac = len(sw - cw) / len(sw) if sw else 0.0
        nov.append(frac)
        dl = _doc_line(meta[k]["docstring"])
        (nov_doc if dl else nov_nodoc).append(frac)
        has_doc += bool(dl)
        lens.append(len(s) / TOKEN_CHARS)
        if dl:
            doclens.append(len(dl) / TOKEN_CHARS)
    out = {"cards": len(cards), "with_docstring": round(has_doc / len(cards), 3),
           "summary_tokens": {"median": round(_pct(lens, .5), 1), "p90": round(_pct(lens, .9), 1)},
           "docstring_line_tokens": {"median": round(_pct(doclens, .5), 1), "p90": round(_pct(doclens, .9), 1)},
           "summary_words_not_in_card": {"all_median": round(_pct(nov, .5), 2),
                                         "with_docstring_median": round(_pct(nov_doc, .5), 2),
                                         "without_docstring_median": round(_pct(nov_nodoc, .5), 2)}}
    # outline sizes of the Top-5 files (the A2 eval's own lists), per task, three presentations
    ev = [json.loads(x) for x in open(os.path.join(RUN, "eval.jsonl"))]
    tasks = {t["id"]: t for t in P.pilot_tasks()}
    sizes = {"bare": [], "docstring": [], "cards": []}
    fns_per_file = []
    for e in ev:
        t = tasks[e["id"]]
        fns = states[(t["repo"], t["parent"])]
        files = list(dict.fromkeys(x[0] for x in e["engines"][top_files_from]["top"]))[:k_files]
        tot = {"bare": 0, "docstring": 0, "cards": 0}
        for f in files:
            mine = [x for x in fns if x[1] == f]
            fns_per_file.append(len(mine))
            for q, _p, lo, _hi, key in mine:
                line = f"{lo}: {q.rsplit('.', 1)[-1]}{meta[key]['signature']}"
                tot["bare"] += len(line) / TOKEN_CHARS + 1
                dl = _doc_line(meta[key]["docstring"])
                tot["docstring"] += (len(line) + len(dl) + 3) / TOKEN_CHARS + 1
                tot["cards"] += (len(line) + len(summ.get(key, "")) + 3) / TOKEN_CHARS + 1
        for v in sizes:
            sizes[v].append(tot[v])
    out["top5_outline_tokens"] = {v: {"median": round(_pct(x, .5)), "p90": round(_pct(x, .9)), "max": round(max(x))}
                                  for v, x in sizes.items()}
    out["top5_outline_tasks_over_16k_tokens"] = {v: sum(t > 16000 for t in x) for v, x in sizes.items()}
    out["functions_per_top5_file"] = {"median": _pct(fns_per_file, .5), "p90": _pct(fns_per_file, .9)}
    # spot check: the gold function's card of 10 pilot tasks (fixed seed)
    spot = []
    picks = random.Random(907).sample(sorted(tasks), 30)
    for tid in picks:
        t = tasks[tid]
        g = t["anchors"][0]
        path, _, qual = g.partition("::")
        row = next((x for x in states[(t["repo"], t["parent"])] if x[1] == path and x[0].endswith("." + qual)), None)
        if not row:
            continue
        key = row[4]
        card = cards[key]["card"]
        field = lambda name: next((ln.split(":", 1)[1].strip() for ln in card.splitlines()  # noqa: E731
                                   if ln.startswith(name)), "")
        spot.append({"task": tid, "prompt": t["prompt"], "qname": row[0], "signature": meta[key]["signature"],
                     "docstring_line": _doc_line(meta[key]["docstring"]), "callees": field("Direct Callees")[:200],
                     "callers": field("Direct Callers")[:200], "summary": summ.get(key, "")})
        if len(spot) == 10:
            break
    out["spot_check"] = spot
    return out


def main(argv=None) -> int:
    a = argv or sys.argv[1:]
    os.makedirs(a[1], exist_ok=True)
    fl = file_level(a[0])
    json.dump(fl, open(os.path.join(a[1], "file_level.json"), "w"), indent=1)
    cc = card_content()
    json.dump(cc, open(os.path.join(a[1], "card_content.json"), "w"), indent=1)
    print(json.dumps(fl["summary"], indent=1))
    print(json.dumps(cc, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
