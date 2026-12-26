"""The Delete ablation's analysis (docs/r4/delete_ablation/PLAN.md section 5). Written and committed BEFORE any run of
the study; applied as written once both shards are in.

    python -B docs/r4/delete_ablation/analysis.py [--out reports/r4/delete_ablation_analysis]

The confirmation study's analysis (docs/r4/confirm/analysis.py) narrowed to this study, reusing the breadth study's
frozen functions (`harness/experiments/r4/breadth/main_analysis.py`: `distinct`, `share`, `estimate`, `decide`,
`signature`; `breadth/counting.py`: `count`), imported, not copied:
- `docs/r4/delete_ablation/plan.json`: the 7 Delete tasks x seeds 904-906 x {BASELINE_LSP, PRISM_GW_P} = 42 runs;
- results `reports/r4/delete_ablation_shard1..2/`;
- the counting rule: every planned run counts once at its last permitted attempt; `error` or missing = not resolved;
- outcome `score.resolved`.

**Pre-registered decision (PLAN.md section 5.1), on the 21 (task, seed) cells:**
- R_P, R_B: resolved runs of PRISM_GW_P and BASELINE_LSP (of 21); R_N = 13: the confirmation study's PRISM_GW_N on the
  same 21 cells (reports/r4/confirm_shard1..6, pin e211b65b), fixed here;
- **CARRY FORWARD** (PRISM_GW_P goes into the next broad study) when R_P >= R_B and R_P >= R_N + 2 = 15;
- **DROP** when R_P <= R_N - 1 = 12 (worse than PRISM_GW_N on the same cells);
- otherwise **UNCLEAR**;
- the integrity and health conditions (section 5.3) must hold, else **NO VERDICT**.

**Reported beside it, never in the decision:** the per-task difference d_t (deduplicated) with its mean and 95%
bootstrap CI over the 7 tasks and the breadth rule's verdict (`decide`, expected to be INCONCLUSIVE at 7 tasks); the
cell-by-cell table against the confirmation study's PRISM_GW_N and BASELINE_LSP runs; the packet's mechanism figures
(did it fire, on what, at which turn, before the first call-site edit); endings, turns, tokens per turn; the cause
of each unresolved run (docs/r4/quality_comparison/compare.py).
"""
from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import json
import os
import statistics as st
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "src")]
from harness.experiments.r4.breadth import main_analysis as MA  # noqa: E402

PLAN = os.path.join(HERE, "plan.json")
PLAN_SHA = "d63a1f23ffb05533017945dba3333e7f16d6954f7578b9d733bf3bc3477c5859"
TREES = {"src": "e42685ce4aa8aa5ab896e5fcd4b99f8335f0ace4", "harness": "3c147bb2a2aca033a3f94b140405f4ca5b41cfe8"}
RESULTS = [os.path.join(ROOT, "reports", "r4", f"delete_ablation_shard{k}") for k in (1, 2)]
CONFIRM = [os.path.join(ROOT, "reports", "r4", f"confirm_shard{k}") for k in range(1, 7)]
MA.ARMS = ("BASELINE_LSP", "PRISM_GW_P")
MA.TREAT, MA.REF = "PRISM_GW_P", "BASELINE_LSP"
ARMS, TREAT, REF = MA.ARMS, MA.TREAT, MA.REF
R_N = 13                  # the confirmation study's PRISM_GW_N, the same 21 cells (REPORT.md, e2c1afbe)
CARRY_MARGIN = 2


def integrity(plan_raw: bytes) -> dict:
    problems = []
    sha = hashlib.sha256(plan_raw).hexdigest()
    if sha != PLAN_SHA:
        problems.append(f"plan sha {sha}")
    codes, cfgs, health = set(), set(), {}
    for d in RESULTS:
        p = os.path.join(d, "progress.json")
        if not os.path.exists(p):
            problems.append(f"{os.path.basename(d)}: no progress.json")
            continue
        prog = json.load(open(p))
        codes.add(prog.get("code"))
        cfgs.add(prog.get("config_sha256"))
        hl = os.path.join(d, "health.log")
        last = [ln for ln in open(hl, errors="replace") if ln.startswith('{"runs"')] if os.path.exists(hl) else []
        health[os.path.basename(d)] = bool(last) and json.loads(last[-1]).get("continue") is True
    if len(codes) != 1 or len(cfgs) != 1:
        problems.append(f"shards disagree: codes {codes}, configs {cfgs}")
    code = next(iter(codes)) if len(codes) == 1 else None
    if code:
        for tree, want in TREES.items():
            got = subprocess.run(["git", "rev-parse", f"{code}:{tree}"], cwd=ROOT, capture_output=True,
                                 text=True).stdout.strip()
            if got != want:
                problems.append(f"code {code[:8]}: {tree} tree {got}, reviewed {want}")
    return {"ok": not problems, "problems": problems, "plan_sha256": sha, "code": code,
            "config_sha256": next(iter(cfgs)) if len(cfgs) == 1 else None, "health_ok": health}


def _score(dirs, run):
    for d in dirs:
        p = os.path.join(d, run + ".score.json")
        if os.path.exists(p):
            return d, json.load(open(p))
    return None, None


def mechanism(d: str, run: str) -> dict:
    """PRISM_GW_P's Delete packet in one run: fired, trigger, turn, and the first call-site edit / deletion turns."""
    log = [json.loads(x) for x in open(os.path.join(d, run + ".jsonl"))]
    pk = [(x["turn"], g) for x in log for g in x.get("gateway") or [] if g.get("type") == "delete_packet"]
    to = [x["turn"] for x in log for g in x.get("gateway") or [] if g.get("type") == "timeout_source_diff"]
    timeouts = [x["turn"] for x in log if x.get("tool") == "run_tests" and "(exit 124)" in (x.get("output_head") or "")]
    first_edit = next((x["turn"] for x in log if x.get("tool") in ("edit_file", "edit_lines")
                       and (x.get("output_head") or "").startswith("edited")
                       and not str((x.get("args") or {}).get("path", "")).startswith(("tests/", "test/"))), None)
    return {"packet": bool(pk), "packet_turn": pk[0][0] if pk else None,
            "trigger": pk[0][1].get("trigger") if pk else None, "first_source_edit": first_edit,
            "packet_by_first_source_edit": bool(pk) and first_edit is not None and pk[0][0] <= first_edit,
            "timeouts": timeouts, "timeout_notes": to}


def analyse() -> dict:
    from harness.experiments.r4.breadth.counting import count
    raw = open(PLAN, "rb").read()
    integ = integrity(raw)
    plan = json.loads(raw)
    ids = sorted(plan["tasks"])
    counted = count(plan, RESULTS)
    runs = counted["runs"]
    for r in runs:
        d, s = _score(RESULTS, r["run"]) if r["state"] != "missing" else (None, None)
        r["signature"] = MA.signature(d, r["run"]) if d else None
        r.update(turns=(s or {}).get("turns"), used_tokens=(s or {}).get("used_tokens"))
        if d and r["arm"] == TREAT:
            r["mechanism"] = mechanism(d, r["run"])
    per_task = {}
    for t in ids:
        row = {}
        for a in ARMS:
            rs = [r for r in runs if r["task"] == t and r["arm"] == a]
            dd = MA.distinct(rs)
            row[a] = {"runs": len(rs), "resolved": sum(r["resolved"] for r in rs), "share": MA.share(rs, "resolved"),
                      "distinct": len(dd), "share_dedup": MA.share(dd, "resolved"),
                      "seeds_resolved": {r["seed"]: r["resolved"] for r in rs}}
        row["d_dedup"] = row[TREAT]["share_dedup"] - row[REF]["share_dedup"]
        row["d_runs"] = row[TREAT]["share"] - row[REF]["share"]
        per_task[t] = row
    r_p = sum(r["resolved"] for r in runs if r["arm"] == TREAT)
    r_b = sum(r["resolved"] for r in runs if r["arm"] == REF)
    if not integ["ok"] or not all(integ["health_ok"].values()):
        verdict = "NO VERDICT"
    elif r_p >= r_b and r_p >= R_N + CARRY_MARGIN:
        verdict = "CARRY FORWARD"
    elif r_p <= R_N - 1:
        verdict = "DROP"
    else:
        verdict = "UNCLEAR"
    est = MA.estimate(per_task, "d_dedup", ids)
    cells = []                                   # each (task, seed): this study's two arms and the confirmation's
    for t in ids:
        for s in plan["seeds"]:
            c = {"task": t, "seed": s}
            for a in ARMS:
                c[a] = next(r["resolved"] for r in runs if r["task"] == t and r["seed"] == s and r["arm"] == a)
            for a in ("BASELINE_LSP", "PRISM_GW_N"):
                _d, sc = _score(CONFIRM, f"{t}__{a}__{s}")
                c[f"confirm_{a}"] = bool(sc and sc["score"].get("resolved"))
            cells.append(c)
    mech = [r["mechanism"] for r in runs if r.get("mechanism")]
    by_arm = {}
    for a in ARMS:
        rs = [r for r in runs if r["arm"] == a]
        sc = [r for r in rs if r["turns"] is not None]
        turns = sum(r["turns"] for r in sc)
        by_arm[a] = {"planned": len(rs), "resolved": sum(r["resolved"] for r in rs),
                     "by_task": {t: per_task[t][a]["resolved"] for t in ids},
                     "endings": counted["by_arm_ending"][a],
                     "turns_mean": st.mean(r["turns"] for r in sc) if sc else None,
                     "tokens_per_turn": sum(r["used_tokens"] or 0 for r in sc) / turns if turns else None}
    sys.path.insert(0, os.path.join(ROOT, "docs", "r4", "quality_comparison"))
    import compare as QC
    causes = {}
    for a in ARMS:
        rows = [QC.run(os.path.join(_score(RESULTS, r["run"])[0], r["run"] + ".score.json"))
                for r in runs if r["arm"] == a and r["state"] != "missing"]
        causes[a] = QC.causes(rows)
    return {"format": 1, "design": "delete_ablation", "integrity": integ,
            "completeness": {"planned": len(runs), "by_arm_state": counted["by_arm_state"],
                             "protocol_deviations": counted["protocol_deviations"]},
            "decision": {"verdict": verdict, "R_P": r_p, "R_B": r_b, "R_N_confirmation": R_N,
                         "rule": "CARRY FORWARD: R_P >= R_B and R_P >= R_N + 2; DROP: R_P <= R_N - 1; else UNCLEAR; "
                                 "NO VERDICT if integrity or health fails"},
            "beside_the_decision": {"mean_d_dedup": est["mean_d"], "ci95": est["ci95"],
                                    "breadth_rule_verdict": MA.decide(est["mean_d"], *est["ci95"]),
                                    "undeduplicated": MA.estimate(per_task, "d_runs", ids)},
            "cells": cells, "per_task": per_task, "by_arm": by_arm,
            "mechanism": {"runs": len(mech), "packet_fired": sum(m["packet"] for m in mech),
                          "by_trigger": {k: sum(m["trigger"] == k for m in mech) for k in ("call site", "deletion")},
                          "packet_by_first_source_edit": sum(m["packet_by_first_source_edit"] for m in mech),
                          "runs_with_timeouts": sum(bool(m["timeouts"]) for m in mech),
                          "timeout_notes": sum(len(m["timeout_notes"]) for m in mech)},
            "unresolved_causes": causes,
            "runs": [{k: r.get(k) for k in ("run", "task", "seed", "arm", "state", "resolved", "ending", "turns",
                                            "used_tokens", "signature", "mechanism")} for r in runs]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "reports", "r4", "delete_ablation_analysis"))
    a = ap.parse_args(argv)
    rep = analyse()
    os.makedirs(a.out, exist_ok=True)
    json.dump(rep, open(os.path.join(a.out, "analysis.json"), "w"), indent=1, default=str)
    with open(os.path.join(a.out, "cells.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["task", "seed", REF, TREAT, "confirm_BASELINE_LSP", "confirm_PRISM_GW_N"])
        for c in rep["cells"]:
            w.writerow([c["task"], c["seed"], int(c[REF]), int(c[TREAT]), int(c["confirm_BASELINE_LSP"]),
                        int(c["confirm_PRISM_GW_N"])])
    print(json.dumps({"verdict": rep["decision"]["verdict"], "R_P": rep["decision"]["R_P"],
                      "R_B": rep["decision"]["R_B"], "mean_d": round(rep["beside_the_decision"]["mean_d_dedup"], 4),
                      "ci95": [round(x, 4) for x in rep["beside_the_decision"]["ci95"]]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
