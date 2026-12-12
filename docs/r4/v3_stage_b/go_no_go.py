"""V3 Stage B go/no-go (docs/r4/V3_LOOP_BREAKER_SPEC.md section 10). Read-only; no model, no run.

    python -B docs/r4/v3_stage_b/go_no_go.py [--out docs/r4/v3_stage_b/go_no_go.json]

Reads reports/r4/v3_stage_b_shard{1..5}/{V2,V3S1,V3S12}/ (the 90 runs: 15 tasks x seeds 601, 602 x 3 configs) and
computes G-1 to G-9 for V3-S1 vs V2, and the Step 2 criteria for V3-S12 vs V3-S1.

Definitions (spec sections 8.2, 8.3; the operational choices are marked "here"):
- **refused-repeat turns** (G-1): `loop_refused` turns, counted from the turn records (V2's summaries do not carry
  `refused_turns`; V3's do, and are checked to agree).
- **turns lost to loops** (G-2): `r3/loop_breaker.turns_lost_to_loops` over the turn records, for every config (also
  with broken turns); checked against V3's summaries.
- **applied, content-changing edit**: an `edit_file` turn not refused, whose output starts "edited" or "created", and
  whose `old` differs from its `new` (here).
- **recovery**: a triggered turn accepted at Step 1 (G-3, G-4) or Step 2 (the Step 2 criteria); the accepted call is
  executed at that turn.
- **productive recovery** (G-3): within the accepted turn and the next 4, an applied content-changing edit, or a tool
  output (its `output_sha`) not seen earlier in the run. Refused turns and outputs starting "error" never count (here:
  a new error message is not new information about the code).
- **recycled waste** (G-4): the accepted turn or one of the next 3 is refused, a failed edit (`edit_file` output
  starting "error"), or itself a trigger (a stuck key again).
- **answer-key conversion** (G-5), a proxy (here; the start trees are not rebuilt): within the accepted turn and the
  next 4, an applied edit whose `old` text contains a non-blank line the answer key (`breadth/gold/<task>.patch`)
  removes or changes in that file, not already removed by an earlier applied edit of the run; or that creates a file
  the answer key adds.
- **broken streak** (G-9): consecutive `parse_error` turns.
Intervals: 90% bootstrap, 10 000 resamples of the 15 tasks (both seeds of a task go together), fixed seed.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import random
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
R4 = os.path.join(ROOT, "reports", "r4")
GOLD = os.path.join(ROOT, "harness", "experiments", "r4", "breadth", "gold")
CONFIGS = ("V2", "V3S1", "V3S12")
TASKS = json.load(open(os.path.join(ROOT, "docs", "r4", "v3_stage_b", "stage_b_tasks.json")))["tasks"]
SEEDS = (601, 602)
WINDOW_PRODUCTIVE, WINDOW_RECYCLED = 4, 3
N_BOOT, BOOT_SEED = 10_000, 20261207
sys.path[:0] = [ROOT, os.path.join(ROOT, "src")]
from harness.experiments.r3.loop_breaker import turns_lost_to_loops  # noqa: E402  (the harness's own definition)


# ---------- inputs ----------
def run_files(cfg, task, seed):
    name = f"{task}__BASELINE_LSP__{seed}"
    hits = glob.glob(os.path.join(R4, "v3_stage_b_shard*", cfg, name + ".score.json"))
    if len(hits) != 1:
        raise SystemExit(f"{cfg}/{name}: {len(hits)} score files")
    base = hits[0][: -len(".score.json")]
    return json.load(open(hits[0])), [json.loads(l) for l in open(base + ".jsonl") if l.strip()]


def gold(task):
    """Answer-key lines removed or changed, per file (stripped, non-blank), and the files it adds."""
    removed, added, f, new = {}, set(), None, None
    for ln in open(os.path.join(GOLD, task + ".patch"), encoding="utf8", errors="replace"):
        if ln.startswith("--- "):
            f = ln[6:].strip() if ln.startswith("--- a/") else None
        elif ln.startswith("+++ "):
            new = ln[6:].strip() if ln.startswith("+++ b/") else None
            if f is None and new:
                added.add(new)
        elif f and ln.startswith("-") and ln[1:].strip():
            removed.setdefault(f, set()).add(ln[1:].strip())
    return removed, added


# ---------- per-turn predicates ----------
def refused(t):
    return bool(t.get("loop_refused"))


def edit_failed(t):
    return t.get("tool") == "edit_file" and not refused(t) and (t.get("output_head") or "").startswith("error")


def edit_applied(t):
    a = t.get("args") or {}
    return (t.get("tool") == "edit_file" and not refused(t)
            and (t.get("output_head") or "").startswith(("edited", "created")) and a.get("old") != a.get("new"))


def triggered(t):
    return "v3" in t


def broken_streak(turns):
    best = cur = 0
    for t in turns:
        cur = cur + 1 if t.get("parse_error") else 0
        best = max(best, cur)
    return best


# ---------- per-run analysis ----------
def analyse(cfg, task, seed):
    score, turns = run_files(cfg, task, seed)
    removed, added = gold(task)
    by_turn = {t["turn"]: t for t in turns if "turn" in t}
    done_removed: dict[str, set] = {}       # answer-key lines already removed by an applied edit, per file
    conversion_turns = set()
    for t in sorted(by_turn.values(), key=lambda x: x["turn"]):
        if not edit_applied(t):
            continue
        a = t.get("args") or {}
        path = a.get("path")
        old = {ln.strip() for ln in (a.get("old") or "").splitlines() if ln.strip()}
        hit = (old & (removed.get(path, set()) - done_removed.get(path, set()))) or (
            not a.get("old") and path in added and path not in done_removed)
        if hit:
            conversion_turns.add(t["turn"])
        done_removed.setdefault(path, set()).update(old or {"<created>"})
    seen_before = {}                        # output_sha -> first turn it appeared
    for t in sorted(by_turn.values(), key=lambda x: x["turn"]):
        sha = t.get("output_sha")
        if sha and sha not in seen_before:
            seen_before[sha] = t["turn"]

    def new_output(t):
        sha, head = t.get("output_sha"), t.get("output_head") or ""
        return (sha is not None and not refused(t) and not head.startswith("error")
                and seen_before.get(sha) == t["turn"])

    for f, v in (("refused_turns", sum(refused(t) for t in turns)), ("turns_lost_to_loops", turns_lost_to_loops(turns)),
                 ("turns_lost_to_loops_with_broken", turns_lost_to_loops(turns, broken=True))):
        if score.get(f) is not None and score[f] != v:
            raise SystemExit(f"{cfg}/{task}/{seed}: {f} {score[f]} in the summary, {v} from the turn records")
    triggers = []
    for t in sorted(by_turn.values(), key=lambda x: x["turn"]):
        if not triggered(t):
            continue
        v3, n = t["v3"], t["turn"]
        accepted = v3.get("outcome") in ("step1", "step2")
        win_p = [by_turn[k] for k in range(n, n + WINDOW_PRODUCTIVE + 1) if k in by_turn]
        win_r = [by_turn[k] for k in range(n, n + WINDOW_RECYCLED + 1) if k in by_turn]
        triggers.append({
            "turn": n, "kind": (v3.get("trigger") or {}).get("kind", "executed"), "outcome": v3.get("outcome"),
            "samples": len(v3.get("samples") or []),
            "samples_unparsed": sum(not s.get("parsed") for s in v3.get("samples") or []),
            "step2_tried": any(s.get("step") == 2 for s in v3.get("samples") or []),
            "productive": accepted and any(edit_applied(x) or new_output(x) for x in win_p),
            "recycled": accepted and (refused(win_r[0]) or edit_failed(win_r[0])
                                      or any(refused(x) or edit_failed(x) or triggered(x) for x in win_r[1:])),
            "conversion": accepted and any(x["turn"] in conversion_turns for x in win_p),
        })
    s = score
    extra_tokens = (s.get("v3_extra_prompt_tokens") or 0) + (s.get("v3_extra_answer_tokens") or 0)
    return {
        "run": f"{cfg}/{task}__BASELINE_LSP__{seed}", "task": task, "seed": seed, "cfg": cfg,
        "resolved": bool(s["score"].get("resolved")), "turn_cap": s.get("end") == "turn_cap", "turns": s.get("turns"),
        # from the turn records for every config (V2's summary has no such fields); checked against V3's summaries
        "refused": sum(refused(t) for t in turns), "lost": turns_lost_to_loops(turns),
        "lost_with_broken": turns_lost_to_loops(turns, broken=True),
        "applied_edits": sum(edit_applied(t) for t in turns), "failed_edits": sum(edit_failed(t) for t in turns),
        "broke_syntax": sum(bool(t.get("edit_broke_syntax")) for t in turns),
        "parse_errors": sum(bool(t.get("parse_error")) for t in turns), "broken_streak": broken_streak(turns),
        "used_tokens": s.get("used_tokens") or 0, "seconds": s.get("seconds") or 0,
        "extra_samples": s.get("v3_retries_spent") or 0, "extra_tokens": extra_tokens,
        "extra_seconds": s.get("v3_extra_seconds") or 0,
        "mask_samples": s.get("v3_mask_samples") or 0, "mask_violations": s.get("v3_mask_violations") or 0,
        "fallback_refused_by_v2": s.get("v3_fallback_refused_by_v2") or 0,
        "fallback_answered_by_v2": s.get("v3_fallback_answered_by_v2") or 0,
        "triggers": triggers, "summary_triggers": s.get("v3_triggers") or 0,
        "summary_step1": s.get("v3_step1_recoveries") or 0,
        "summary_broken": s.get("v3_broken_triggers") or 0, "summary_broken_step1": s.get("v3_broken_recoveries") or 0, "summary_step2": s.get("v3_step2_recoveries") or 0,
    }


# ---------- statistics ----------
def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def boot(tasks_rows, stat):
    """90% interval of stat(rows) over task-clustered resamples; tasks_rows: {task: [paired rows]}."""
    rng = random.Random(BOOT_SEED)
    keys = sorted(tasks_rows)
    vals = []
    for _ in range(N_BOOT):
        rows = [r for k in (rng.choice(keys) for _ in keys) for r in tasks_rows[k]]
        v = stat(rows)
        if v == v:
            vals.append(v)
    vals.sort()
    if not vals:
        return None
    return [round(vals[int(0.05 * len(vals))], 4), round(vals[int(0.95 * len(vals)) - 1], 4)]


def reduction(field, a, b):
    """1 - mean(b)/mean(a) over paired rows [(row_a, row_b)]."""
    def stat(rows):
        ma = mean([x[0][field] for x in rows])
        return 1 - mean([x[1][field] for x in rows]) / ma if ma else float("nan")
    return stat


def compare(R, a, b):
    pairs = {t: [(R[a][(t, s)], R[b][(t, s)]) for s in SEEDS] for t in TASKS}
    flat = [p for v in pairs.values() for p in v]
    out = {}
    for f in ("refused", "lost", "lost_with_broken"):
        st = reduction(f, a, b)
        out[f] = {"mean_" + a: round(mean([x[0][f] for x in flat]), 3), "mean_" + b: round(mean([x[1][f] for x in flat]), 3),
                  "reduction": (lambda v: round(v, 4) if v == v else None)(st(flat)), "ci90": boot(pairs, st)}
    for f in ("applied_edits", "resolved", "turn_cap", "broke_syntax", "parse_errors", "failed_edits"):
        diff = lambda rows, f=f: mean([float(x[1][f]) - float(x[0][f]) for x in rows])
        out[f] = {"mean_" + a: round(mean([float(x[0][f]) for x in flat]), 4),
                  "mean_" + b: round(mean([float(x[1][f]) for x in flat]), 4),
                  "diff": round(diff(flat), 4), "ci90": boot(pairs, diff)}
    return out


def trig_stats(rows, step, kind="executed"):
    trig = [t for r in rows for t in r["triggers"] if kind is None or t["kind"] == kind]
    acc = [t for t in trig if t["outcome"] == step]
    return {"triggers": len(trig), "executed": sum(t["kind"] == "executed" for t in trig),
            "broken": sum(t["kind"] == "broken" for t in trig),
            "outcomes": {o: sum(t["outcome"] == o for t in trig) for o in ("step1", "step2", "fallback", "cap")},
            "recoveries": len(acc), "productive": sum(t["productive"] for t in acc),
            "recycled": sum(t["recycled"] for t in acc), "conversions": sum(t["conversion"] for t in acc),
            "productive_rate": round(sum(t["productive"] for t in acc) / len(acc), 4) if acc else None,
            "recycled_share": round(sum(t["recycled"] for t in acc) / len(acc), 4) if acc else None,
            "samples": sum(t["samples"] for t in trig), "samples_unparsed": sum(t["samples_unparsed"] for t in trig)}


def overhead(rows):
    share_tok = [r["extra_tokens"] / r["used_tokens"] for r in rows if r["used_tokens"]]
    share_sec = [r["extra_seconds"] / r["seconds"] for r in rows if r["seconds"]]
    trig = [r for r in rows if r["summary_triggers"]]
    return {"median_extra_samples": statistics.median(r["extra_samples"] for r in rows),
            "max_extra_samples": max(r["extra_samples"] for r in rows),
            "median_extra_token_share": round(statistics.median(share_tok), 4),
            "median_extra_time_share": round(statistics.median(share_sec), 4),
            "median_extra_token_share_triggered_runs": round(statistics.median(
                [r["extra_tokens"] / r["used_tokens"] for r in trig]), 4) if trig else None,
            "median_extra_time_share_triggered_runs": round(statistics.median(
                [r["extra_seconds"] / r["seconds"] for r in trig]), 4) if trig else None,
            "runs_with_triggers": len(trig)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "docs", "r4", "v3_stage_b", "go_no_go.json"))
    args = ap.parse_args(argv)
    R = {c: {(t, s): analyse(c, t, s) for t in TASKS for s in SEEDS} for c in CONFIGS}
    rows = {c: list(R[c].values()) for c in CONFIGS}
    for c in CONFIGS:                         # the turn records agree with the summaries
        for r in rows[c]:
            ex = [t for t in r["triggers"] if t["kind"] == "executed"]
            br = [t for t in r["triggers"] if t["kind"] == "broken"]
            if (len(ex), sum(t["outcome"] == "step1" for t in ex), len(br), sum(t["outcome"] == "step1" for t in br)) != (
                    r["summary_triggers"], r["summary_step1"], r["summary_broken"], r["summary_broken_step1"]):
                raise SystemExit(f"{r['run']}: turn records disagree with the summary's trigger counts")

    s1, s12 = compare(R, "V2", "V3S1"), compare(R, "V3S1", "V3S12")
    t1, t12 = trig_stats(rows["V3S1"], "step1"), trig_stats(rows["V3S12"], "step1")
    t12_s2 = trig_stats(rows["V3S12"], "step2")
    t1_broken, t1_all = trig_stats(rows["V3S1"], "step1", "broken"), trig_stats(rows["V3S1"], "step1", None)
    ov1 = overhead(rows["V3S1"])
    conv_runs = sum(any(t["conversion"] and t["outcome"] == "step1" for t in r["triggers"]) for r in rows["V3S1"])
    caps_ok = all(r["extra_samples"] <= 30 + 15 for r in rows["V3S1"])
    caps_ok = caps_ok and all(sum(t["samples"] for t in r["triggers"] if t["kind"] == "executed") <= 30
                              and sum(t["samples"] for t in r["triggers"] if t["kind"] == "broken") <= 15
                              for r in rows["V3S1"])
    bs_v2 = sum(r["broken_streak"] >= 3 for r in rows["V2"])
    bs_v3 = sum(r["broken_streak"] >= 3 for r in rows["V3S1"])
    g9_applies = bs_v2 >= 3 or bs_v3 >= 3
    # a V3-S1 run "with a broken streak > threshold + 1 before the cap is spent": streak > 3 while its broken samples < 15
    g9_viol = [r["run"] for r in rows["V3S1"] if r["broken_streak"] > 3 and
               sum(t["samples"] for t in r["triggers"] if t["kind"] == "broken") < 15]
    resample_unparsed = t1_all["samples_unparsed"] / t1_all["samples"] if t1_all["samples"] else 0.0

    G = {
        "G-1": {"value": s1["refused"], "pass": (s1["refused"]["reduction"] or 0) >= 0.50 and bool(s1["refused"]["ci90"]) and s1["refused"]["ci90"][0] > 0},
        "G-2": {"value": s1["lost"], "pass": (s1["lost"]["reduction"] or 0) >= 0.40},
        "G-3": {"value": {"productive": t1["productive"], "recoveries": t1["recoveries"], "rate": t1["productive_rate"]},
                "pass": (t1["productive_rate"] or 0) >= 0.50},
        "G-4": {"value": {"recycled": t1["recycled"], "recoveries": t1["recoveries"], "share": t1["recycled_share"]},
                "pass": t1["recycled_share"] is not None and t1["recycled_share"] <= 0.35},
        "G-5": {"value": {"applied_edits": s1["applied_edits"], "runs_with_conversion": conv_runs},
                "pass": s1["applied_edits"]["diff"] >= 0 and conv_runs >= 4},
        "G-6": {"value": {"resolved": s1["resolved"], "turn_cap": s1["turn_cap"]},
                "pass": s1["resolved"]["diff"] >= -0.05 and s1["turn_cap"]["diff"] <= 0.10},
        "G-7": {"value": ov1, "pass": ov1["median_extra_samples"] <= 15 and ov1["median_extra_token_share"] <= 0.15
                and ov1["median_extra_time_share"] <= 0.20 and caps_ok},
        "G-8": {"value": {"resample_unparsed": t1_all["samples_unparsed"], "resamples": t1_all["samples"],
                          "executed": [t1["samples_unparsed"], t1["samples"]],
                          "broken": [t1_broken["samples_unparsed"], t1_broken["samples"]],
                          "share": round(resample_unparsed, 4), "broke_syntax": s1["broke_syntax"]},
                "pass": resample_unparsed <= 0.30 and s1["broke_syntax"]["diff"] <= 0.5},
        "G-9": {"value": {"runs_broken_streak_ge3": {"V2": bs_v2, "V3S1": bs_v3}, "applies": g9_applies,
                          "violations": g9_viol, "lost_with_broken": s1["lost_with_broken"]},
                "pass": (not g9_viol) if not g9_applies else (not g9_viol and (s1["lost_with_broken"]["reduction"] or 0) >= 0.5)},
    }
    if not (G["G-1"]["pass"] and G["G-2"]["pass"]):
        verdict = "NO-GO"
    elif not (G["G-3"]["pass"] and G["G-4"]["pass"] and G["G-5"]["pass"]):
        verdict = "STOP-AND-REVIEW"
    elif all(g["pass"] for g in G.values()):
        verdict = "GO"
    else:
        verdict = "NOT GO (G-6/G-7/G-8/G-9 failed)"

    step1_failed = [t for r in rows["V3S12"] for t in r["triggers"] if t["step2_tried"]]
    s2_rec = sum(t["outcome"] == "step2" for t in step1_failed)
    mask_s = sum(r["mask_samples"] for r in rows["V3S12"])
    mask_v = sum(r["mask_violations"] for r in rows["V3S12"])
    p1 = t12["productive_rate"]
    p2 = t12_s2["productive_rate"]
    no_worse = (s12["applied_edits"]["diff"] >= 0 and s12["resolved"]["diff"] >= 0 and s12["turn_cap"]["diff"] <= 0
                and s12["broke_syntax"]["diff"] <= 0)
    step2 = {"step1_failed_reaching_step2": len(step1_failed), "step2_recoveries": s2_rec,
             "step2_recovery_share": round(s2_rec / len(step1_failed), 4) if step1_failed else None,
             "productive_rate_step2": p2, "productive_rate_step1_in_V3S12": p1,
             "mask_samples": mask_s, "mask_violations": mask_v, "v3s12_vs_v3s1": s12, "triggers_V3S12": t12,
             "no_worse_on_G5_G6_G8": no_worse}
    step2["keep"] = bool(step1_failed) and (s2_rec / len(step1_failed) >= 0.30) and p2 is not None and p1 is not None \
        and p2 >= 0.8 * p1 and (mask_v <= 0.2 * mask_s) and no_worse

    out = {"verdict_V3S1": verdict, "criteria": G, "step2": step2,
           "triggers_V3S1": t1, "broken_triggers_V3S1": t1_broken,
           "broken_triggers_V3S12": trig_stats(rows["V3S12"], "step1", "broken"), "fallback_predictor": {
               "refused_by_v2": sum(r["fallback_refused_by_v2"] for r in rows["V3S1"]),
               "answered_by_v2": sum(r["fallback_answered_by_v2"] for r in rows["V3S1"])},
           "per_config": {c: {k: round(mean([float(r[k]) for r in rows[c]]), 4)
                              for k in ("resolved", "turn_cap", "refused", "lost", "applied_edits", "failed_edits",
                                        "broke_syntax", "parse_errors", "turns")} for c in CONFIGS},
           "resolved_counts": {c: sum(r["resolved"] for r in rows[c]) for c in CONFIGS},
           "runs": {c: [{k: v for k, v in r.items()} for r in rows[c]] for c in CONFIGS},
           "definitions": __doc__}
    json.dump(out, open(args.out, "w"), indent=1)
    print(json.dumps({"verdict_V3S1": verdict, **{k: g["pass"] for k, g in G.items()}, "keep_step2": step2["keep"]},
                     indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
