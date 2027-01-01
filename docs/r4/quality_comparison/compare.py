"""Read-only quality comparison: v2_breadth, v3_stage_a, v3_stage_b (docs/r4/QUALITY_COMPARISON.md).

    python -B docs/r4/quality_comparison/compare.py   -> docs/r4/quality_comparison/compare.json

No model, no run. Every metric comes from the logged turn records and score files, computed the same way for every
configuration (the harness's own `turns_lost_to_loops` for loop-lost turns).
"""
import glob, json, os, statistics, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "src")]
from harness.experiments.r3.loop_breaker import turns_lost_to_loops  # noqa: E402

R4 = os.path.join(ROOT, "reports", "r4")
DEFECTS = {"bd-signature-07", "bd-delete-07"}            # docs/r4/TASK_FLAGS.md
EDITS = ("edit_file", "edit_lines")
STAGE_B_TASKS = json.load(open(os.path.join(ROOT, "docs/r4/v3_stage_b/stage_b_tasks.json")))["tasks"]
STAGE_A_TASKS = ["bd-delete-01", "bd-delete-05", "bd-move-02", "p3-hidden-07", "p3-hidden-12", "p3-hidden-14"]
CONFIGS = {   # label: glob of score files
    "v2_breadth BASELINE": "v2_breadth_shard*/*__BASELINE_LSP__*.score.json",
    "v2_breadth PRISM": "v2_breadth_shard*/*__PRISM_GW_C__*.score.json",
    "v3_stage_a BASELINE": "v3_stage_a/*__BASELINE_LSP__*.score.json",
    "v3_stage_a PRISM": "v3_stage_a/*__PRISM_GW_C__*.score.json",
    "v3_stage_b V2": "v3_stage_b_shard*/V2/*.score.json",
    "v3_stage_b V3S1": "v3_stage_b_shard*/V3S1/*.score.json",
    "v3_stage_b V3S12": "v3_stage_b_shard*/V3S12/*.score.json",
}


def syntax_hit(t):
    h = t.get("output_head") or ""
    return bool(t.get("edit_broke_syntax") or t.get("edit_left_syntax_error")
                or "no longer parses" in h or "still does not parse" in h)


def run(path):
    s = json.load(open(path))
    T = [json.loads(l) for l in open(path[: -len(".score.json")] + ".jsonl") if l.strip()]
    T = [t for t in T if "turn" in t]
    edits = [t for t in T if t.get("tool") in EDITS and not t.get("loop_refused")]
    failed = [t for t in edits if (t.get("output_head") or "").startswith(("error", "the text to replace",
                                                                           "PRISM gateway: not applied"))]
    refused = sum(bool(t.get("loop_refused")) for t in T)
    streak = best = 0
    for t in T:
        streak = streak + 1 if t.get("parse_error") else 0
        best = max(best, streak)
    review = s.get("review") or {}
    return {"task": s["task"], "seed": s["seed"], "resolved": bool(s["score"].get("resolved")), "end": s.get("end"),
            "turns": s.get("turns") or len(T), "tokens": s.get("used_tokens") or 0, "seconds": s.get("seconds") or 0,
            "refused": refused, "lost": turns_lost_to_loops(T), "edits": len(edits), "failed_edits": len(failed),
            "syntax_edits": sum(syntax_hit(t) for t in edits),
            "gateway_syntax_blocks": sum("unparseable" in (t.get("output_head") or "") for t in edits),
            "final_syntax_errors": len(review.get("new_syntax_errors") or []),
            "parse_errors": sum(bool(t.get("parse_error")) for t in T), "broken_streak": best,
            "done_called": bool(s.get("done_called")), "gateway_left": gateway_left(T)}


def gateway_left(T):
    import re
    left = None
    for t in T:
        m = re.search(r"PRISM gateway: (\d+) of (\d+)", t.get("output_head") or "")
        if m:
            left = int(m[1])
    return left


def cause(r):
    """One primary cause per unresolved run, the same rule for every configuration (first match wins)."""
    if r["task"] in DEFECTS:
        return "task defect"
    if r["final_syntax_errors"]:
        return "syntax corruption (file left unparsable)"
    if r["end"] == "turn_cap" and r["refused"] >= 5:
        return "loop exhaustion (turn cap, >= 5 refusals)"
    if r["end"] == "turn_cap":
        return "turn cap, light looping (< 5 refusals)"
    return "wrong edit (said done, hidden tests fail)"


def pct(a, b):
    return round(100 * a / b, 1) if b else None


def summary(rows):
    n = len(rows)
    clean = [r for r in rows if r["task"] not in DEFECTS]
    e = sum(r["edits"] for r in rows)
    return {"runs": n, "resolved": sum(r["resolved"] for r in rows), "resolved_pct": pct(sum(r["resolved"] for r in rows), n),
            "clean_runs": len(clean), "clean_resolved": sum(r["resolved"] for r in clean),
            "clean_resolved_pct": pct(sum(r["resolved"] for r in clean), len(clean)),
            "turns_mean": round(statistics.mean(r["turns"] for r in rows), 1),
            "turns_median": statistics.median(r["turns"] for r in rows),
            "tokens_mean_k": round(statistics.mean(r["tokens"] for r in rows) / 1000, 1),
            "minutes_mean": round(statistics.mean(r["seconds"] for r in rows) / 60, 1),
            "run_hours_total": round(sum(r["seconds"] for r in rows) / 3600, 1),
            "turn_cap_pct": pct(sum(r["end"] == "turn_cap" for r in rows), n),
            "refused_per_run": round(statistics.mean(r["refused"] for r in rows), 2),
            "lost_per_run": round(statistics.mean(r["lost"] for r in rows), 2),
            "runs_5plus_refusals_pct": pct(sum(r["refused"] >= 5 for r in rows), n),
            "edits_per_run": round(e / n, 1),
            "failed_edit_rate_pct": pct(sum(r["failed_edits"] for r in rows), e),
            "syntax_edits_per_run": round(sum(r["syntax_edits"] for r in rows) / n, 2),
            "runs_final_unparsable": sum(bool(r["final_syntax_errors"]) for r in rows),
            "gateway_syntax_blocks": sum(r["gateway_syntax_blocks"] for r in rows),
            "parse_errors_per_run": round(sum(r["parse_errors"] for r in rows) / n, 2),
            "runs_broken_streak_3plus": sum(r["broken_streak"] >= 3 for r in rows)}


def causes(rows):
    out = {}
    for r in rows:
        if not r["resolved"]:
            c = cause(r)
            out[c] = out.get(c, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


def main():
    rows = {k: [run(p) for p in sorted(glob.glob(os.path.join(R4, g)))] for k, g in CONFIGS.items()}
    res = {"overall": {k: summary(v) for k, v in rows.items()},
           "failure_modes": {k: causes(v) for k, v in rows.items()}}
    sb = {}
    for label, excl in (("raw (15 tasks)", set()), ("excl. bd-delete-07 (14)", {"bd-delete-07"}),
                        ("excl. both defects (13)", DEFECTS)):
        tasks = [t for t in STAGE_B_TASKS if t not in excl]
        sb[label] = {k: summary([r for r in rows[k] if r["task"] in tasks])
                     for k in ("v2_breadth BASELINE", "v3_stage_b V2", "v3_stage_b V3S1", "v3_stage_b V3S12")}
    res["slice_stage_b_tasks"] = sb
    res["failure_modes_stage_b_tasks"] = {k: causes([r for r in rows[k] if r["task"] in STAGE_B_TASKS])
                                          for k in ("v2_breadth BASELINE", "v3_stage_b V2", "v3_stage_b V3S1",
                                                    "v3_stage_b V3S12")}
    res["slice_stage_a_tasks"] = {k: summary([r for r in rows[k] if r["task"] in STAGE_A_TASKS])
                                  for k in ("v2_breadth BASELINE", "v3_stage_a BASELINE", "v2_breadth PRISM",
                                            "v3_stage_a PRISM")}
    res["per_task_stage_b"] = {t: {k: f"{sum(r['resolved'] for r in rows[k] if r['task'] == t)}/"
                                      f"{sum(r['task'] == t for r in rows[k])}"
                                   for k in ("v2_breadth BASELINE", "v3_stage_b V2", "v3_stage_b V3S1", "v3_stage_b V3S12")}
                               for t in STAGE_B_TASKS}
    res["per_task_stage_a"] = {t: {k: f"{sum(r['resolved'] for r in rows[k] if r['task'] == t)}/"
                                      f"{sum(r['task'] == t for r in rows[k])}"
                                   for k in ("v2_breadth BASELINE", "v3_stage_a BASELINE", "v2_breadth PRISM",
                                             "v3_stage_a PRISM")} for t in STAGE_A_TASKS}
    json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "compare.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
