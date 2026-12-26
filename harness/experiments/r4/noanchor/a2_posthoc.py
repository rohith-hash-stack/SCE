"""Phase A2 pilot, POST-HOC (does not change the pre-registered verdict): RRF over the stored per-file top-20 lists
of eval.jsonl, judged three ways: any listed chunk of a fused file (lenient), one chunk per fused file (its best-placed
chunk), and the gold file only. Usage: python -m harness.experiments.r4.noanchor.a2_posthoc <clones>"""
import json, math, subprocess, collections, sys
from harness.experiments.r4.noanchor import phase_a1 as A, phase_a2 as P
clones = sys.argv[1]
E = [json.loads(x) for x in open("reports/task_general/phase4/noanchor/a2_pilot/run/eval.jsonl")]
T = {t["id"]: t for t in P.pilot_tasks()}
def spans(t):
    out = {}
    for g in t["anchors"]:
        path, _, qual = g.partition("::")
        r = subprocess.run(["git", "-C", f"{clones}/{t['repo']}", "show", f"{t['parent']}:{path}"], capture_output=True, text=True)
        if r.returncode == 0:
            sp = A._def_span(r.stdout, qual)
            if sp: out[g] = (path, *sp)
    return out
def ffuse(*lists):
    sc, best = collections.defaultdict(float), {}
    for l in lists:
        for pos, it in enumerate(l):
            sc[it[0]] += 1 / (A.RRF_K + pos + 1); best.setdefault(it[0], []).append(tuple(it))
    return [(f, best[f]) for f, _ in sorted(sc.items(), key=lambda x: (-x[1], x[0]))]
FF = {"combined_f": ("bm25_src", "dense_src"), "combined_doc_f": ("bm25_src", "dense_src", "bm25_doc", "dense_doc"),
      "combined_cards_f": ("bm25_src", "dense_src", "bm25_cards", "dense_cards"), "dense_cards_fused_f": ("dense_src", "bm25_cards", "dense_cards")}
res = collections.defaultdict(dict)
for e in E:
    sp = spans(T[e["id"]]); assert sp
    for name, parts in FF.items():
        fl = ffuse(*[e["engines"][p]["top"] for p in parts])
        rank = next((k for k, (f, its) in enumerate(fl, 1) if any(A.finds(it, s) for it in its for s in sp.values())), None)
        res[e["id"]][name] = rank
    for p in ("dense_src", "combined", "combined_cards", "combined_doc"):
        res[e["id"]][p] = e["engines"][p]["rank"]
n = len(E)
for k in list(FF) + ["dense_src", "combined", "combined_doc", "combined_cards"]:
    r = [res[i][k] for i in res]
    print(f"{k:22s} top1 {sum(x == 1 for x in r)/n:.3f} top5 {sum(x is not None and x <= 5 for x in r)/n:.3f} top10 {sum(x is not None and x <= 10 for x in r)/n:.3f} mrr {sum(1/x for x in r if x)/n:.3f}")
def sign(a, b):
    h = lambda x: x is not None and x <= 5
    w = sum(h(res[i][a]) and not h(res[i][b]) for i in res); l = sum(h(res[i][b]) and not h(res[i][a]) for i in res)
    m = w + l; p = min(1, 2 * sum(math.comb(m, j) for j in range(min(w, l) + 1)) / 2 ** m) if m else 1
    return w, l, round(p, 3)
for b in ("dense_src", "combined_f", "combined_doc_f"):
    print("combined_cards_f vs", b, sign("combined_cards_f", b))

print("--- strict: a fused file is judged by ONE chunk (the one at the best position in any fused list)")
def ffuse1(*lists):
    sc, rep = collections.defaultdict(float), {}
    for l in lists:
        for pos, it in enumerate(l):
            sc[it[0]] += 1 / (A.RRF_K + pos + 1)
            if it[0] not in rep or pos < rep[it[0]][0]: rep[it[0]] = (pos, tuple(it))
    return [rep[f][1] for f, _ in sorted(sc.items(), key=lambda x: (-x[1], x[0]))]
print("--- file-only: a hit is the gold FILE, for every engine")
R1, R2 = collections.defaultdict(dict), collections.defaultdict(dict)
SP = {e["id"]: spans(T[e["id"]]) for e in E}
for e in E:
    sp = SP[e["id"]]; gfiles = {s[0] for s in sp.values()}
    for name, parts in list(FF.items()) + [(p, (p,)) for p in ("bm25_src", "dense_src", "dense_cards", "dense_doc")]:
        l1 = ffuse1(*[e["engines"][p]["top"] for p in parts])
        R1[e["id"]][name] = next((k for k, it in enumerate(l1, 1) if any(A.finds(it, s) for s in sp.values())), None)
        R2[e["id"]][name] = next((k for k, it in enumerate(l1, 1) if it[0] in gfiles), None)
for lab, R in (("one-chunk", R1), ("file-only", R2)):
    for k in R[E[0]["id"]]:
        r = [R[i][k] for i in R]
        print(f"{lab:9s} {k:22s} top1 {sum(x == 1 for x in r)/n:.3f} top5 {sum(x is not None and x <= 5 for x in r)/n:.3f} mrr {sum(1/x for x in r if x)/n:.3f}")
    res = R
    for b in ("dense_src", "combined_f", "combined_doc_f"):
        print(lab, "combined_cards_f vs", b, sign("combined_cards_f", b))
