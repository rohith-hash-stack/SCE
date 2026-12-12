"""Pilot analysis: G1-G6 and latency, exactly as frozen (docs/r4/POST_EDIT_DELTA_OFFLINE_PLAN.md, section 7, with the
2026-12-04 clarifications). Read-only.

    python -I analyse_pilot.py OUT_DIR SCE_DIR > pilot_summary.json

Definitions:
- structural edit with an item: a structural edit whose PRISM top-1 exists. Precision@1 = in_gold / that count.
- False alarm = top-1 not in gold and not changed later; transient = not in gold and changed later (same denominator;
  precision + false alarm + transient = 1).
- Unique over tier k: PRISM's correct (in_gold) top-1 items whose (file, symbol) has no new tier-k diagnostic at the
  same edit.
- Headroom hit (unresolved runs): some structural edit whose PRISM top-1 is in gold, still unfinished at the run's end
  (file in the run's `remaining_places`), and novel (not read or edited before).
- G2 (skip rule): sampled non-structural edits whose PRISM delta is empty (skipping would have lost nothing).
"""
import collections, glob, json, os, statistics, sys

OUT, SCE = sys.argv[1], sys.argv[2]
FA = {r["run"]: r for r in json.load(open(os.path.join(SCE, "reports/r4/retrospective_audit/failure_attribution.json")))["runs"]}
runs = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(OUT, "*__*.json")))]


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))] if xs else None


def rate(a, b):
    return round(a / b, 3) if b else None


fam = collections.defaultdict(lambda: collections.Counter())
lat = collections.defaultdict(list)
lat_repo = collections.defaultdict(lambda: collections.defaultdict(list))
skip_n = skip_empty = 0
fidelity = []
head_runs, head_hits = 0, []
edits_total = structural_total = 0
for r in runs:
    f, arm = r["family"], r["arm"]
    fidelity.append((r["run"], r.get("final_tree_ok"), r.get("start_tree_ok"), r.get("error")))
    repo = r["task"]
    for k in ("prism_build_s", "delta_s", "tier1_s", "pyright_s"):
        lat[k] += r["latency"].get(k, [])
        lat_repo[k][repo] += r["latency"].get(k, [])
    unresolved = not FA[r["run"]]["resolved"]
    remaining = set((FA[r["run"]].get("remaining_places") or {}).keys())
    if unresolved:
        head_runs += 1
    hit = False
    for e in r["edits"]:
        if not e.get("applied"):
            continue
        edits_total += 1
        if e.get("skip_check_sample"):
            skip_n += 1
            skip_empty += (e.get("prism_items") or 0) == 0
        if not e.get("structural"):
            continue
        structural_total += 1
        c = fam[f]
        c["structural"] += 1
        top = e.get("top")
        if not top:
            c["empty"] += 1
            continue
        c["with_item"] += 1
        if top.get("in_gold"):
            c["correct"] += 1
            t1 = {tuple(x) for x in e.get("tier1_locs") or []}
            t2 = {tuple(x) for x in e.get("tier2_locs") or []}
            loc = (top["file"], top["symbol"])
            c["unique_t1"] += loc not in t1
            c["unique_t2"] += loc not in t2
            if unresolved and top["file"] in remaining and top.get("novelty") == 0:
                hit = True
        elif top.get("changed_later"):
            c["transient"] += 1
        else:
            c["false_alarm"] += 1
        for tk in ("tier1_top", "tier2_top"):
            tt = e.get(tk)
            if tt:
                c[f"{tk}_with_item"] += 1
                c[f"{tk}_correct"] += bool(tt.get("in_gold"))
    if unresolved and hit:
        head_hits.append(r["run"])

tot = collections.Counter()
for c in fam.values():
    tot.update(c)
per_family = {}
for f, c in sorted(fam.items()):
    per_family[f] = {"structural": c["structural"], "with_item": c["with_item"], "empty": c["empty"],
                     "precision": rate(c["correct"], c["with_item"]), "false_alarm": rate(c["false_alarm"], c["with_item"]),
                     "transient": rate(c["transient"], c["with_item"]),
                     "unique_over_tier1": rate(c["unique_t1"], c["correct"]), "unique_over_tier2": rate(c["unique_t2"], c["correct"]),
                     "tier1_precision": rate(c["tier1_top_correct"], c["tier1_top_with_item"]),
                     "tier2_precision": rate(c["tier2_top_correct"], c["tier2_top_with_item"]),
                     "counts": dict(c)}
overall = {"precision": rate(tot["correct"], tot["with_item"]), "false_alarm": rate(tot["false_alarm"], tot["with_item"]),
           "transient": rate(tot["transient"], tot["with_item"]),
           "unique_over_tier1": rate(tot["unique_t1"], tot["correct"]), "unique_over_tier2": rate(tot["unique_t2"], tot["correct"]),
           "tier1_precision": rate(tot["tier1_top_correct"], tot["tier1_top_with_item"]),
           "tier2_precision": rate(tot["tier2_top_correct"], tot["tier2_top_with_item"]),
           "counts": dict(tot)}
fid_ok = sum(1 for _r, ok, _s, err in fidelity if ok)
G = {
    "G1_replay_fidelity": {"value": rate(fid_ok, len(fidelity)), "threshold": ">= 0.95",
                           "pass": (fid_ok / len(fidelity) >= 0.95) if fidelity else None},
    "G2_skip_rule": {"value": rate(skip_empty, skip_n), "n": skip_n, "threshold": ">= 0.95",
                     "pass": (skip_empty / skip_n >= 0.95) if skip_n else None},
    "G3_signal": {"overall": overall["precision"],
                  "families_at_or_above_0.40": [f for f, v in per_family.items() if (v["precision"] or 0) >= 0.40],
                  "threshold": "overall >= 0.50 and >= 0.40 in at least 3 of 4 families",
                  "pass": (overall["precision"] or 0) >= 0.50 and sum((v["precision"] or 0) >= 0.40 for v in per_family.values()) >= 3},
    "G4_unique_over_tier2": {"value": overall["unique_over_tier2"], "threshold": ">= 0.20",
                             "pass": (overall["unique_over_tier2"] or 0) >= 0.20},
    "G5_headroom": {"hits": len(head_hits), "runs": head_hits, "unresolved_runs": head_runs, "threshold": ">= 2",
                    "pass": len(head_hits) >= 2},
    "G6_false_alarms": {"value": overall["false_alarm"], "threshold": "<= 0.30",
                        "pass": overall["false_alarm"] is not None and overall["false_alarm"] <= 0.30},
}
latency = {k: {"n": len(v), "median": statistics.median(v) if v else None, "p95": pct(v, 0.95), "max": max(v) if v else None}
           for k, v in lat.items()}
latency_by_task = {k: {repo: {"n": len(v), "median": statistics.median(v), "p95": pct(v, 0.95)} for repo, v in d.items() if v}
                   for k, d in lat_repo.items()}
print(json.dumps({"runs": len(runs), "edits_applied": edits_total, "structural_edits": structural_total,
                  "fidelity": fidelity, "G": G, "overall": overall, "per_family": per_family,
                  "latency": latency, "latency_by_task": latency_by_task}, indent=1, default=str))
