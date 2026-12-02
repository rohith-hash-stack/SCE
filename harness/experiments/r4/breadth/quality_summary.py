"""The breadth main study's quality evaluation, consolidated across the 8 shards (descriptive only).

    python -B -m harness.experiments.r4.breadth.quality_summary [--out DIR]

Reads only the frozen evaluator's own outputs, `reports/r4/breadth_shard<K>_quality/` (quality.json, findings.jsonl,
cell_run.json), and the primary analysis's per-run resolution (`reports/r4/breadth_main_analysis/analysis.json`, for the
exploratory cross-tabulation only). Adds counts across shards and arms; creates no score, composite or ranking, changes
no finding, and never feeds back into the primary outcome (AMENDMENTS.md, the breadth study's section 8). Run after
the primary analysis was complete.

Validation, per shard: the cell's completeness verdict; the evaluator's freeze check `match`; inputs unchanged; 24
planned runs; the frozen evaluator tree, tool versions and the tools' Python 3.12.13; every task's environment, START
tree and GOLD; every run's FINAL tree and artifact state; every check's status (an `error` is listed with its reason).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import statistics as st
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
ARMS = ("BASELINE_LSP", "PRISM_GW_C")
CHECKS = ("A1_scored", "A2_regression", "A3_scope", "B_static", "B_security", "B_complexity", "C_behaviour",
          "D_response")
TREE = "25c461f23c386ffe14f9a15c238ed2b9de70bbaf"
TOOLS = {"ruff": "0.8.4", "bandit": "1.8.0", "radon": "6.0.1", "mypy": "1.13.0"}


def load(k):
    d = os.path.join(ROOT, "reports", "r4", f"breadth_shard{k}_quality")
    return (json.load(open(os.path.join(d, "quality.json"))), json.load(open(os.path.join(d, "cell_run.json"))),
            [json.loads(x) for x in open(os.path.join(d, "findings.jsonl"))])


def validate(k, q, cell) -> dict:
    v = q["versions"]
    tasks_ok = {t: {"env": x.get("env", {}).get("status"), "start_tree_ok": x.get("start_tree_ok"),
                    "gold": x.get("gold_status")} for t, x in q["tasks"].items()}
    status = collections.Counter(c.get("status") for r in q["runs"].values() for c in r["checks"].values())
    errors = [{"run": rid, "check": c, "status": x.get("status"), "reason": str(x.get("reason"))[:300]}
              for rid, r in q["runs"].items() for c, x in r["checks"].items() if x.get("status") != "ok"]
    problems = []
    if not cell.get("evaluation_complete"):
        problems.append(f"incomplete: {cell.get('incomplete_reasons')}")
    if q["freeze_check"]["status"] != "match":
        problems.append(f"freeze check {q['freeze_check']}")
    if q["inputs_unchanged"] is not True:
        problems.append("inputs changed")
    if q["planned_runs"] != 24 or len(q["runs"]) != 24:
        problems.append(f"planned {q['planned_runs']}, runs {len(q['runs'])}")
    if v.get("evaluator_tree") != TREE or v.get("tool_python_version") != "3.12.13":
        problems.append(f"evaluator {v.get('evaluator_tree')}, tools' Python {v.get('tool_python_version')}")
    for tool, want in TOOLS.items():
        if want not in str(v.get(tool)):
            problems.append(f"{tool} {v.get(tool)}")
    if any(x["env"] != "ok" or x["start_tree_ok"] is not True or x["gold"] != "ok" for x in tasks_ok.values()):
        problems.append(f"task states {tasks_ok}")
    bad_runs = [rid for rid, r in q["runs"].items() if r["artifact_state"] != "complete" or r.get("final_tree_ok")
                is not True]
    if bad_runs:
        problems.append(f"runs not complete or FINAL tree not rebuilt: {bad_runs}")
    return {"shard": k, "evaluation_complete": cell.get("evaluation_complete"), "freeze_check": q["freeze_check"]["status"],
            "inputs_unchanged": q["inputs_unchanged"], "inputs_files": q["inputs_files"], "planned_runs": q["planned_runs"],
            "results_commit": cell.get("results_commit"), "eval_commit": cell.get("eval_commit"),
            "tools_python": v.get("tool_python_version"), "evaluator_python": v.get("python"),
            "minutes": round(cell.get("seconds", 0) / 60), "check_status": dict(status), "check_errors": errors,
            "tasks": tasks_ok, "problems": problems, "ok": not problems}


def consolidate() -> dict:
    shards, runs, findings = [], {}, []
    for k in range(1, 9):
        q, cell, fs = load(k)
        shards.append(validate(k, q, cell))
        for rid, r in q["runs"].items():
            runs[rid] = dict(r, shard=k)
        findings += fs
    primary = {r["run"]: r for r in json.load(open(os.path.join(ROOT, "reports", "r4", "breadth_main_analysis",
                                                                "analysis.json")))["runs"]}
    assert len(runs) == 192 and set(runs) == set(primary)
    out = {"validation": shards, "all_ok": all(s["ok"] for s in shards), "arms": {}}
    for arm in ARMS:
        rs = {rid: r for rid, r in runs.items() if r["arm"] == arm}
        fs = [f for f in findings if f["arm"] == arm]
        a = {"runs": len(rs)}
        # every check: runs evaluated (status ok), runs with at least one finding, findings by severity
        a["by_check"] = {}
        for c in CHECKS:
            ok = [r for r in rs.values() if r["checks"][c]["status"] == "ok"]
            sev = collections.Counter(f["severity"] for f in fs if f["check_group"] == c)
            a["by_check"][c] = {"runs_evaluated": len(ok), "runs_not_evaluated": len(rs) - len(ok),
                                "runs_with_findings": len({f["run"] for f in fs if f["check_group"] == c}),
                                "findings": sum(sev.values()), **{s: sev.get(s, 0) for s in ("high", "medium", "low",
                                                                                             "info")}}
        # B: ruff (static), bandit (security), radon (complexity): START, FINAL, matched (pre-existing kept),
        # removed (in START, not in FINAL), new
        for c, tool in (("B_static", "ruff"), ("B_security", "bandit")):
            m = [r["checks"][c]["metrics"] for r in rs.values() if r["checks"][c]["status"] == "ok"]
            matched = collections.Counter()
            for x in m:
                matched.update(x.get("matched") or {})
            new = [f for f in fs if f["check_group"] == c]
            a[tool] = {"runs": len(m), "start_findings": sum(x["start_findings"] for x in m),
                       "final_findings": sum(x["final_findings"] for x in m),
                       "pre_existing_kept": sum(v for k2, v in matched.items() if k2 != "removed"),
                       "matched_by": dict(matched), "removed_or_resolved": matched.get("removed", 0),
                       "new": sum(x["new"] for x in m), "runs_with_new": len({f["run"] for f in new}),
                       "new_by_rule": dict(collections.Counter(f["rule"] for f in new).most_common()),
                       "new_by_severity": dict(collections.Counter(f["severity"] for f in new)),
                       "new_also_introduced_by_reference": sum(bool(f.get("reference_also_introduces_rule"))
                                                               for f in new)}
        cx = [f for f in fs if f["check_group"] == "B_complexity"]
        a["radon"] = {"runs": sum(r["checks"]["B_complexity"]["status"] == "ok" for r in rs.values()),
                      "functions_changed": sum((r["checks"]["B_complexity"].get("metrics") or {}).get("changes", 0)
                                               for r in rs.values()),
                      "new_findings": len(cx), "runs_with_new": len({f["run"] for f in cx}),
                      "by_rule": dict(collections.Counter(f["rule"] for f in cx)),
                      "by_severity": dict(collections.Counter(f["severity"] for f in cx))}
        # A2: pytest at START (twice), GOLD (once), FINAL (twice)
        m = [r["checks"]["A2_regression"]["metrics"] for r in rs.values() if r["checks"]["A2_regression"]["status"]
             == "ok"]
        reg = [f for f in fs if f["check_group"] == "A2_regression" and f["check"] == "regression"]
        nl = [f for f in fs if f["check_group"] == "A2_regression" and f["check"] == "test_file_fails_to_run"]
        a["pytest"] = {k2: sum(x[k2] for x in m) for k2 in ("tests_compared", "regressions", "fixed", "flaky_start",
                                                          "flaky_final", "removed_or_renamed", "files_failing_to_run",
                                                          "files_run", "files_not_run")}
        a["pytest"].update(runs=len(m), runs_with_regressions=len({f["run"] for f in reg}),
                           regressions_gold_passes=sum(f.get("gold") == "passed" for f in reg),
                           regressions_gold_also_fails=sum(f.get("gold") == "failed" for f in reg),
                           runs_with_test_files_not_loading=len({f["run"] for f in nl}),
                           test_file_not_loading_rules=dict(collections.Counter(f["rule"] for f in nl)),
                           regressions_per_affected_run=sorted((sum(1 for f in reg if f["run"] == x)
                                                                for x in {f["run"] for f in reg}), reverse=True))
        # repository test breakage (a separate descriptive finding, per arm): test files not loading or regressions
        broken = {f["run"] for f in reg} | {f["run"] for f in nl}
        res = {rid for rid in rs if primary[rid]["resolved"]}
        a["repository_test_breakage"] = {
            "runs_with_breakage": len(broken), "runs": sorted(broken),
            "resolved_runs": len(res), "resolved_runs_with_breakage": sorted(broken & res),
            "unresolved_runs_with_breakage": len(broken - res),
            "tasks_with_breakage": sorted({primary[x]["task"] for x in broken})}
        # A1, A3, C, D: the finding counts by check, and a few run-level metrics
        for grp in ("A1_scored", "A3_scope", "C_behaviour", "D_response"):
            a[grp] = dict(collections.Counter(f["check"] for f in fs if f["check_group"] == grp).most_common())
        sc = [r["checks"]["A3_scope"]["metrics"] for r in rs.values() if r["checks"]["A3_scope"]["status"] == "ok"]
        a["scope_metrics"] = {"runs_with_files_outside_reference": sum(bool(x["extra_files"]) for x in sc),
                              "runs_changing_test_files": sum(bool(x["test_files_changed"]) for x in sc),
                              "lines_added_median": st.median(x["lines_added"] for x in sc),
                              "lines_removed_median": st.median(x["lines_removed"] for x in sc),
                              "reference_files_not_changed_total": sum(len(x["reference_files_not_changed"]) for x in sc)}
        cb = [r["checks"]["C_behaviour"]["metrics"] for r in rs.values()]
        a["behaviour_metrics"] = {"edits": sum(x["edits"] for x in cb), "edits_failed": sum(x["edits_failed"] for x in cb),
                                  "runs_with_failed_edits": sum(x["edits_failed"] > 0 for x in cb),
                                  "longest_failed_edit_streak_max": max(x["longest_failed_edit_streak"] for x in cb),
                                  "runs_tested_after_last_edit": sum(bool(x["tests_run_after_last_edit"]) for x in cb),
                                  "runs_without_run_tests": sum(x["run_tests_calls"] == 0 for x in cb),
                                  "repeat_calls_refused": sum(x["repeat_calls_refused"] for x in cb),
                                  "done_rejected": sum(x["done_rejected"] for x in cb)}
        dr = [r["checks"]["D_response"]["metrics"] for r in rs.values()]
        a["response_metrics"] = {"applicable": sum(bool(x.get("applicable")) for x in dr),
                                 "claims_tests_pass": sum(bool(x.get("claims_tests_pass")) for x in dr),
                                 "claims_completion": sum(bool(x.get("claims_completion")) for x in dr),
                                 "states_limitation": sum(bool(x.get("states_limitation")) for x in dr)}
        out["arms"][arm] = a
    # exploratory only: resolution against repository test breakage, by arm
    out["exploratory_resolution_by_breakage"] = {
        arm: {f"{'resolved' if res_ else 'unresolved'}_{'with' if br else 'without'}_breakage":
              sum(1 for rid, r in runs.items() if r["arm"] == arm and primary[rid]["resolved"] == res_
                  and (rid in set(out["arms"][arm]["repository_test_breakage"]["runs"])) == br)
              for res_ in (True, False) for br in (True, False)} for arm in ARMS}
    out["missing_or_incomplete_evidence"] = [e | {"shard": s["shard"]} for s in shards for e in s["check_errors"]]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    ap.add_argument("--out", default=os.path.join(ROOT, "reports", "r4", "breadth_quality_summary"))
    a = ap.parse_args(argv)
    rep = consolidate()
    os.makedirs(a.out, exist_ok=True)
    json.dump(rep, open(os.path.join(a.out, "summary.json"), "w"), indent=1)
    print(json.dumps({"all_ok": rep["all_ok"], "problems": {s["shard"]: s["problems"] for s in rep["validation"]
                                                            if s["problems"]},
                      "missing_evidence": len(rep["missing_or_incomplete_evidence"])}, indent=1))
    return 0 if rep["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
