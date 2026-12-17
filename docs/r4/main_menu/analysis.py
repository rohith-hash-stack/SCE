"""The menu study's primary analysis (docs/r4/main_menu/PLAN.md section 5). Written and committed BEFORE any run of
the study; applied as written once all 6 shards (both waves) are in.

    python -B docs/r4/main_menu/analysis.py [--out reports/r4/menu_main_analysis]

**The V3 main study's analysis (docs/r4/main_v3/analysis.py), with only the arm, plan, results and reference
changed.** It reuses the breadth study's frozen functions (`harness/experiments/r4/breadth/main_analysis.py`: `decide`,
`estimate`, `distinct`, `signature`, `glmm`, `tasks_needed` and `write`, imported, not copied), with that module's
treatment arm set to PRISM_GW_M:
- `docs/r4/main_menu/plan.json`: 30 tasks (`tasks_v4.json`) × seeds 901–903 × 2 arms = 180 runs;
- the results `reports/r4/menu_main_p2_shard1..6/` (amendment 1: the second pin; the first pin's
  `menu_main_shard1..2` are a pilot, never analysed);
- the counting rule (`breadth/counting.py`): every planned run counts once at its last permitted attempt; `error` or
  missing = not resolved;
- primary outcome `score.resolved` (for p3-hidden-07, this includes the grader's check of its 6 required text
  places, `text_places_check`); per task, d_t = PRISM_GW_M's resolved share − BASELINE_LSP's, deduplicated by
  identical transcripts; the estimate is the mean of d_t over the 30 tasks, with a 95% percentile bootstrap CI over
  tasks, 10,000 resamples;
- **decision: GO when mean d ≥ +0.10 and the CI's lower bound > 0; NO-GO when the CI's upper bound < +0.10; otherwise
  INCONCLUSIVE**;
- the undeduplicated estimate as the sensitivity analysis; if the two verdicts differ, both are reported and the
  verdict is left to the user;
- the mixed model `resolved ~ arm + (1 + arm | task)` beside it, never in the decision.

**Integrity, checked before anything is computed:**
- the plan file's sha256 is the frozen one;
- every shard's `progress.json` names the same code commit and the same config sha;
- that commit's `harness` and `src` trees are the reviewed ones (amendment 1: those of 727926d3).

**Descriptive only, never in the decision** (§5.3 of the plan):
- per family, per seed and per arm figures;
- tokens per turn and per run, and cut tool outputs, per arm;
- loop and edit-quality metrics per arm (`docs/r4/quality_comparison/compare.py`'s definitions);
- V3 loop-breaker telemetry;
- the cause of each unresolved run;
- the same 30 task ids in `v3_main` (BASELINE_LSP and PRISM_GW_C, seeds 801–803, the frozen `tasks.json`): a
  different task file, arm and seeds, so not a paired comparison.
"""
from __future__ import annotations

import argparse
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
PLAN_SHA = "dadac5ca755b60bce4959a2e77c3768de34a0b028b7b91ae30167e0c3c39c2e9"   # amendment 1
TREES = {"src": "5ec793ac0850dc3b376c4f8c06dc35f4d64e2c3b", "harness": "4a2db9dec25248c84f05101157842819bcd70476"}
RESULTS = [os.path.join(ROOT, "reports", "r4", f"menu_main_p2_shard{k}") for k in range(1, 7)]   # amendment 1
# the breadth analysis's functions read these module globals (write() names the treatment arm): set them here
MA.ARMS = ("BASELINE_LSP", "PRISM_GW_M")
MA.TREAT, MA.REF = "PRISM_GW_M", "BASELINE_LSP"
ARMS, TREAT, REF = MA.ARMS, MA.TREAT, MA.REF
FAMILIES = MA.FAMILIES


def integrity(plan_raw: bytes) -> dict:
    problems = []
    sha = hashlib.sha256(plan_raw).hexdigest()
    if sha != PLAN_SHA:
        problems.append(f"plan sha {sha}")
    codes, cfgs = set(), set()
    for d in RESULTS:
        p = os.path.join(d, "progress.json")
        if not os.path.exists(p):
            problems.append(f"{os.path.basename(d)}: no progress.json")
            continue
        prog = json.load(open(p))
        codes.add(prog.get("code"))
        cfgs.add(prog.get("config_sha256"))
    if len(codes) != 1 or len(cfgs) != 1:
        problems.append(f"shards disagree: codes {codes}, configs {cfgs}")
    code = next(iter(codes)) if len(codes) == 1 else None
    if code:
        for tree, want in TREES.items():
            got = subprocess.run(["git", "rev-parse", f"{code}:{tree}"], cwd=ROOT, capture_output=True,
                                 text=True).stdout.strip()
            if got != want:
                problems.append(f"code {code[:8]}: {tree} tree {got}, reviewed {want}")
    if problems:
        raise SystemExit(f"integrity check failed, nothing analysed: {problems}")
    return {"plan_sha256": sha, "code": code, "config_sha256": next(iter(cfgs)), "trees": TREES,
            "results": [os.path.relpath(d, ROOT) for d in RESULTS]}


def descriptive(runs: list[dict]) -> dict:
    """Loop, edit-quality and loop-breaker figures per arm; the cause of each unresolved run (compare.py's rules)."""
    sys.path.insert(0, os.path.join(ROOT, "docs", "r4", "quality_comparison"))
    import compare as QC
    out = {}
    for a in ARMS:
        rows, v3 = [], {"triggers": 0, "step1_recoveries": 0, "fallbacks": 0, "broken_triggers": 0,
                        "retries_spent": 0, "runs_triggered": 0}
        for r in runs:
            if r["arm"] != a or r["state"] == "missing":
                continue
            d = next(x for x in RESULTS if os.path.exists(os.path.join(x, r["run"] + ".score.json")))
            rows.append(QC.run(os.path.join(d, r["run"] + ".score.json")))
            s = json.load(open(os.path.join(d, r["run"] + ".score.json")))
            v3["triggers"] += s.get("v3_triggers") or 0
            v3["step1_recoveries"] += s.get("v3_step1_recoveries") or 0
            v3["fallbacks"] += s.get("v3_fallbacks") or 0
            v3["broken_triggers"] += s.get("v3_broken_triggers") or 0
            v3["retries_spent"] += s.get("v3_retries_spent") or 0
            v3["runs_triggered"] += bool(s.get("v3_triggers") or s.get("v3_broken_triggers"))
        out[a] = {"quality": QC.summary(rows) if rows else None, "unresolved_causes": QC.causes(rows), "v3": v3}
    return out


def v3_reference(tasks: list[str]) -> dict:
    """The same 30 task ids in v3_main (BASELINE_LSP and PRISM_GW_C, seeds 801-803, the frozen tasks.json): context only."""
    out = {}
    for a in ("BASELINE_LSP", "PRISM_GW_C"):
        fs = [f for t in tasks for f in glob.glob(os.path.join(ROOT, "reports", "r4", "v3_main_shard[1-6]",
                                                                f"{t}__{a}__*.score.json"))]
        res = [bool(json.load(open(f))["score"].get("resolved")) for f in fs]
        out[a] = {"runs": len(res), "resolved": sum(res), "share": sum(res) / len(res) if res else None}
    return out


def budget(runs: list[dict]) -> dict:
    """Tokens per turn (all tokens the run used over its turns, pooled), tokens per run, cut tool outputs, per arm; and
    p3-hidden-07's text-place check."""
    out = {}
    for a in ARMS:
        ss = []
        for r in runs:
            if r["arm"] != a or r["state"] == "missing":
                continue
            d = next(x for x in RESULTS if os.path.exists(os.path.join(x, r["run"] + ".score.json")))
            ss.append(json.load(open(os.path.join(d, r["run"] + ".score.json"))))
        turns = sum(s.get("turns") or 0 for s in ss)
        out[a] = {"runs": len(ss), "tokens_per_turn": sum(s.get("used_tokens") or 0 for s in ss) / turns if turns else None,
                  "tokens_per_run": st.mean(s.get("used_tokens") or 0 for s in ss) if ss else None,
                  "outputs_cut": sum(s.get("outputs_cut") or 0 for s in ss),
                  "text_places": [{"run": s["run"], "check": s["score"].get("text_places_check")}
                                  for s in ss if "text_places_check" in s["score"]]}
    return out


def analyse() -> dict:
    from harness.experiments.r4.breadth.counting import count
    raw = open(PLAN, "rb").read()
    integ = integrity(raw)
    plan = json.loads(raw)
    btasks = {t["id"]: t for t in json.load(open(os.path.join(ROOT, plan["tasks_file"])))["tasks"]}
    ids = sorted(plan["tasks"])
    counted = count(plan, RESULTS)
    for r in counted["runs"]:
        d = next((x for x in RESULTS if os.path.exists(os.path.join(x, r["run"] + ".score.json"))), None) \
            if r["state"] != "missing" else None
        r["signature"] = MA.signature(d, r["run"]) if d else None
        r["family"] = btasks[r["task"]]["family"]
        s = json.load(open(os.path.join(d, r["run"] + ".score.json"))) if d else {}
        r.update(turns=s.get("turns"), used_tokens=s.get("used_tokens"), edit_fixes=s.get("edit_fixes"),
                 gateway_interventions=sum(len(t.get("gateway") or []) for t in map(json.loads, open(
                     os.path.join(d, r["run"] + ".jsonl")))) if d else None)
    per_task = {}
    for t in ids:
        row = {"family": btasks[t]["family"], "repo": btasks[t]["repo"]}
        for a in ARMS:
            rs = [r for r in counted["runs"] if r["task"] == t and r["arm"] == a]
            dd = MA.distinct(rs)
            row[a] = {"runs": len(rs), "resolved": sum(r["resolved"] for r in rs), "share": MA.share(rs, "resolved"),
                      "distinct": len(dd), "distinct_resolved": sum(r["resolved"] for r in dd),
                      "share_dedup": MA.share(dd, "resolved"), "rc": sum(r["resolved_and_completed"] for r in rs),
                      "rc_share": MA.share(rs, "resolved_and_completed"),
                      "rc_share_dedup": MA.share(dd, "resolved_and_completed"),
                      "seeds_resolved": {r["seed"]: r["resolved"] for r in rs}}
        row["d_dedup"] = row[TREAT]["share_dedup"] - row[REF]["share_dedup"]
        row["d_runs"] = row[TREAT]["share"] - row[REF]["share"]
        row["d_rc_dedup"] = row[TREAT]["rc_share_dedup"] - row[REF]["rc_share_dedup"]
        row["d_rc_runs"] = row[TREAT]["rc_share"] - row[REF]["rc_share"]
        per_task[t] = row
    primary = MA.estimate(per_task, "d_dedup", ids)
    sens = MA.estimate(per_task, "d_runs", ids)
    v_primary, v_sens = MA.decide(primary["mean_d"], *primary["ci95"]), MA.decide(sens["mean_d"], *sens["ci95"])
    decision = {"primary_verdict": v_primary, "rule": "GO: mean d >= +0.10 and CI lower > 0; NO-GO: CI upper < +0.10; "
                                                      "otherwise INCONCLUSIVE",
                "undeduplicated_verdict": v_sens, "verdicts_agree": v_primary == v_sens}
    if v_primary == "INCONCLUSIVE":
        decision["tasks_needed"] = MA.tasks_needed([per_task[t]["d_dedup"] for t in ids])
    if not decision["verdicts_agree"]:
        decision["note"] = "the deduplicated and undeduplicated estimates disagree: both reported, verdict left to the user"
    families = {}
    for f in FAMILIES:
        ft = [t for t in ids if per_task[t]["family"] == f]
        families[f] = {"tasks": ft, "primary_dedup": MA.estimate(per_task, "d_dedup", ft),
                       "undeduplicated": MA.estimate(per_task, "d_runs", ft),
                       "secondary_dedup": MA.estimate(per_task, "d_rc_dedup", ft),
                       **{a: {"runs": sum(per_task[t][a]["runs"] for t in ft),
                              "resolved": sum(per_task[t][a]["resolved"] for t in ft),
                              "resolved_and_completed": sum(per_task[t][a]["rc"] for t in ft),
                              "tasks_resolved_at_least_once": sum(per_task[t][a]["resolved"] > 0 for t in ft)}
                          for a in ARMS}}
    runs = counted["runs"]
    obs_dedup = [(r["task"], int(r["arm"] == TREAT), int(r["resolved"]))
                 for t in ids for a in ARMS for r in MA.distinct([x for x in runs if x["task"] == t and x["arm"] == a])]
    obs_all = [(r["task"], int(r["arm"] == TREAT), int(r["resolved"])) for r in runs]
    by_arm = {}
    for a in ARMS:
        rs = [r for r in runs if r["arm"] == a]
        scored = [r for r in rs if r["turns"] is not None]
        dd = [x for t in ids for x in MA.distinct([r for r in rs if r["task"] == t])]
        by_arm[a] = {"planned": len(rs), "resolved": sum(r["resolved"] for r in rs),
                     "resolved_and_completed": sum(r["resolved_and_completed"] for r in rs),
                     "distinct_transcripts": len(dd), "identical_repeats": len(rs) - len(dd),
                     "tasks_resolved_at_least_once": sum(per_task[t][a]["resolved"] > 0 for t in ids),
                     "tasks_never_resolved": sum(per_task[t][a]["resolved"] == 0 for t in ids),
                     "by_seed": {s: sum(r["resolved"] for r in rs if r["seed"] == s) for s in plan["seeds"]},
                     "endings": counted["by_arm_ending"][a],
                     "turns_mean": st.mean(r["turns"] for r in scored) if scored else None,
                     "tokens_mean": st.mean(r["used_tokens"] for r in scored) if scored else None,
                     "gateway_interventions_total": sum(r["gateway_interventions"] or 0 for r in rs)}
    return {"format": 1, "design": "menu_main", "integrity": integ,
            "completeness": {"planned": len(runs), "by_arm_state": counted["by_arm_state"],
                             "protocol_deviations": counted["protocol_deviations"],
                             "resumed_runs": counted["resumed_runs"],
                             "sensitivity_tasks_left_out": counted["sensitivity_tasks_left_out"]},
            "primary": {"outcome": "score.resolved", "estimate": "mean over 30 tasks of d_t (deduplicated)", **primary},
            "undeduplicated_sensitivity": {"estimate": "mean over 30 tasks of d_t (resolved runs / 3)", **sens},
            "decision": decision,
            "secondary": {"outcome": "resolved_and_completed (descriptive)",
                          "dedup": MA.estimate(per_task, "d_rc_dedup", ids),
                          "undeduplicated": MA.estimate(per_task, "d_rc_runs", ids)},
            "families": families, "by_arm": by_arm,
            "mixed_model": {"dedup": MA.glmm(obs_dedup), "all_runs_sensitivity": MA.glmm(obs_all)},
            "descriptive": descriptive(runs), "budget": budget(runs), "v3_main_same_task_ids": v3_reference(ids),
            "per_task": per_task,
            "runs": [{k: r[k] for k in ("run", "task", "family", "seed", "arm", "state", "resolved", "ending",
                                        "resolved_and_completed", "turns", "used_tokens", "signature")} for r in runs]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "reports", "r4", "menu_main_analysis"))
    a = ap.parse_args(argv)
    rep = analyse()
    MA.write(rep, a.out)
    p, d = rep["primary"], rep["decision"]
    print(json.dumps({"primary_mean_d": round(p["mean_d"], 4), "ci95": [round(x, 4) for x in p["ci95"]],
                      "verdict": d["primary_verdict"], "undeduplicated_verdict": d["undeduplicated_verdict"],
                      "verdicts_agree": d["verdicts_agree"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
