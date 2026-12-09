"""The menu study's wave 1 checkpoint (docs/r4/main_menu/PLAN.md section 4.2): shards 1-2, seed 901, 60 runs.
Written and committed before any run. Descriptive: it decides nothing about the study's verdict, only whether
wave 2 is generated (the user decides, on this summary).

    python -B docs/r4/main_menu/wave1_check.py [--out reports/r4/menu_main_wave1/wave1_check.json]

Checks (each PASS / FAIL, with the numbers):
1. health, per shard (the cells' own rule): infrastructure deaths <= 2 and parse errors < 2% of turns;
2. completeness and crashes: 60 runs scored, none exited with an error on its last attempt (`pilot_runs.jsonl`), no
   STOPPED.json; PRISM_GW_M with 0 crashed runs;
3. PRISM_GW_M's budget against the offline replay: tokens per turn (all tokens a run used over its turns, pooled)
   within 15% of the replay's 6,998, and 0 cut tool outputs (`outputs_cut`, and `prism_change_context` answers with
   `output_cut` in the turn log);
4. p3-hidden-07, seed 901, both arms: the grader's text-place check ran (`score.text_places_check`), naming the 6
   required places;
and, descriptive only: solved runs per arm and per family, run endings, tokens per run, and PRISM_GW_M's tool calls.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "src")]
from harness.experiments.r4 import rebaseline_report as RR  # noqa: E402

PLAN = os.path.join(HERE, "plan.json")
SHARDS = (1, 2)
ARMS = ("BASELINE_LSP", "PRISM_GW_M")
REPLAY_TOKENS_PER_TURN = 6998          # docs/r4/MENU_REPLAY.md, server scale, loop breaker included
TOLERANCE = 0.15
TEXT_TASK, TEXT_PLACES = "p3-hidden-07", 6


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "reports", "r4", "menu_main_wave1", "wave1_check.json"))
    ap.add_argument("--results", default=os.path.join(ROOT, "reports", "r4"))
    a = ap.parse_args(argv)
    plan = json.load(open(PLAN))
    tasks = {t["id"]: t for t in json.load(open(os.path.join(ROOT, plan["tasks_file"])))["tasks"]}
    dirs = {k: os.path.join(a.results, f"menu_main_shard{k}") for k in SHARDS}
    checks, rows = {}, []

    health = {}
    for k, d in dirs.items():
        ok, info = RR.health(d, os.path.join(ROOT, plan["tasks_file"]), [901]) if os.path.isdir(d) else (False, {})
        health[k] = info
        rows += RR.load_runs(d, tasks, [901]) if os.path.isdir(d) else []
    checks["1_health"] = {"pass": all(h.get("continue") for h in health.values()) and len(health) == 2,
                          "per_shard": health}

    planned = {tuple(x) for k in SHARDS for x in plan["shards"][str(k)]}
    seen = {(r["task"], r["seed"], r["arm"]) for r in rows}
    last_rc = {}
    for d in dirs.values():
        p = os.path.join(d, "pilot_runs.jsonl")
        for ln in open(p) if os.path.exists(p) else []:
            rec = json.loads(ln)
            last_rc[rec["run"]] = rec["rc"]
    crashed = {arm: sorted(r for r, rc in last_rc.items() if rc and f"__{arm}__" in r) for arm in ARMS}
    stopped = [k for k, d in dirs.items() if os.path.exists(os.path.join(d, "STOPPED.json"))]
    infra = {arm: sorted(r["run"] for r in rows if r["arm"] == arm and r["infra"]) for arm in ARMS}
    checks["2_complete_no_crashes"] = {
        "pass": seen == planned and not stopped and not any(crashed.values()) and not infra["PRISM_GW_M"],
        "scored": len(seen & planned), "planned": len(planned), "missing": sorted(map(list, planned - seen)),
        "last_attempt_crashed": crashed, "infrastructure_deaths": infra, "stopped_shards": stopped}

    budget = {}
    for arm in ARMS:
        rs = [r for r in rows if r["arm"] == arm]
        ss = [json.load(open(r["path"])) for r in rs]
        turns = sum(s.get("turns") or 0 for s in ss)
        cc_cut = 0
        for r in rs:
            log = r["path"].replace(".score.json", ".jsonl")
            cc_cut += sum(1 for t in map(json.loads, open(log)) if t.get("tool") == "prism_change_context"
                          and t.get("output_cut")) if os.path.exists(log) else 0
        budget[arm] = {"runs": len(ss), "tokens_per_turn": round(sum(s.get("used_tokens") or 0 for s in ss) / turns)
                       if turns else None,
                       "tokens_per_run": round(st.mean(s.get("used_tokens") or 0 for s in ss)) if ss else None,
                       "outputs_cut": sum(s.get("outputs_cut") or 0 for s in ss), "change_context_cut": cc_cut}
    m = budget["PRISM_GW_M"]
    checks["3_budget_PRISM_GW_M"] = {
        "pass": bool(m["tokens_per_turn"]) and abs(m["tokens_per_turn"] / REPLAY_TOKENS_PER_TURN - 1) <= TOLERANCE
        and m["outputs_cut"] == 0 and m["change_context_cut"] == 0,
        "replay_tokens_per_turn": REPLAY_TOKENS_PER_TURN, "tolerance": TOLERANCE, "per_arm": budget}

    tp = {}
    required = (tasks[TEXT_TASK].get("text_places") or {}).get("required", [])
    for arm in ARMS:
        r = next((x for x in rows if x["task"] == TEXT_TASK and x["arm"] == arm), None)
        chk = r["score_doc"].get("text_places_check") if r else None
        tp[arm] = {"run": r and r["run"], "resolved": r and bool(r["score_doc"].get("resolved")), "check": chk,
                   "places_updated": TEXT_PLACES - len(chk["remaining"]) if chk else None}
    # the check must have run on both arms' final trees, against the task's 6 required places; whether the model
    # updated them is an outcome (descriptive), not a pass condition
    checks["4_text_places_p3_hidden_07"] = {
        "pass": len(required) == TEXT_PLACES and all(v["check"] is not None for v in tp.values()),
        "required_places": [f"{p['file']}:{p['line']}" for p in required], "per_arm": tp}

    desc = {}
    for arm in ARMS:
        rs = [r for r in rows if r["arm"] == arm]
        fam = collections.defaultdict(lambda: [0, 0])
        for r in rs:
            fam[r["family"]][0] += bool(r["score_doc"].get("resolved"))
            fam[r["family"]][1] += 1
        tools = collections.Counter()
        for r in rs:
            tools.update(r["tool_calls"])
        desc[arm] = {"resolved": sum(bool(r["score_doc"].get("resolved")) for r in rs), "runs": len(rs),
                     "by_family": {f: f"{v[0]}/{v[1]}" for f, v in sorted(fam.items())},
                     "endings": dict(collections.Counter(str(r["end"]) for r in rs)),
                     "tool_calls": dict(tools.most_common())}
    rep = {"wave": 1, "shards": list(SHARDS), "seed": 901, "all_checks_pass": all(c["pass"] for c in checks.values()),
           "checks": checks, "descriptive": desc}
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(rep, open(a.out, "w"), indent=1, default=str)
    print(json.dumps({"all_checks_pass": rep["all_checks_pass"],
                      **{k: v["pass"] for k, v in checks.items()},
                      "resolved": {arm: f"{d['resolved']}/{d['runs']}" for arm, d in desc.items()}}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
