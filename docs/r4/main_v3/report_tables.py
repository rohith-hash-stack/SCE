"""Tables for docs/r4/main_v3/REPORT.md: solve rate, patch precision, efficiency and code quality, per arm and per
task family (descriptive; the verdict is analysis.py's). Read-only.

    python -B docs/r4/main_v3/report_tables.py > docs/r4/main_v3/report_tables.json

**Sources:**
- score files in `reports/r4/v3_main_shard1..6/`;
- the frozen quality evaluator's findings in `reports/r4/v3_main_shard1..6_quality/findings.jsonl`.

**Definitions:**
- **file overlap:** the score's `file_f1`, the files changed against the answer key's files (1.0 = the same set);
- **function overlap:** the score's `function_f1`, the same for functions;
- **files changed:** the number of files in `agent_files`;
- **leftover lint:** B_static findings (ruff) per run. "Serious lint" is those of severity high (for example F821,
  undefined name);
- **broken repo tests:** A2 regression findings (a repo test that passed twice at START and failed twice at FINAL),
  and A2 `test_file_fails_to_run` (a test file that no longer loads), as runs affected;
- **out of scope:** A3 `file_outside_reference` (a file changed that the answer key does not touch), as findings per
  run.

Every quality metric is reported over all runs and over resolved runs only.
"""
import glob, json, os, statistics as st, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "src")]
R4 = os.path.join(ROOT, "reports", "r4")
ARMS = ("BASELINE_LSP", "PRISM_GW_C")
FAMS = ("rename_hidden", "signature", "move", "delete")
TASKS = {t["id"]: t for t in json.load(open(os.path.join(ROOT, "harness/experiments/r4/breadth/tasks.json")))["tasks"]}


def runs():
    out = {}
    for f in glob.glob(os.path.join(R4, "v3_main_shard[1-6]", "*.score.json")):
        s = json.load(open(f))
        sc = s["score"]
        out[s["run"]] = {"run": s["run"], "task": s["task"], "arm": s["version"], "family": TASKS[s["task"]]["family"],
                         "resolved": bool(sc.get("resolved")), "turns": s["turns"], "tokens": s.get("used_tokens") or 0,
                         "seconds": s.get("seconds") or 0, "file_f1": sc.get("file_f1"),
                         "function_f1": sc.get("function_f1"), "files_changed": len(sc.get("agent_files") or []),
                         "end": s.get("end"), "q": defaultdict(int), "q_seen": False}
    for k in range(1, 7):
        p = os.path.join(R4, f"v3_main_shard{k}_quality", "findings.jsonl")
        if os.path.exists(p):
            qrun = json.load(open(os.path.join(R4, f"v3_main_shard{k}_quality", "quality.json")))["runs"]
            for r in qrun:
                if r in out:
                    out[r]["q_seen"] = True
            for line in open(p):
                f = json.loads(line)
                r = out.get(f["run"])
                if not r:
                    continue
                g, c, sev = f.get("check_group"), f.get("check") or f.get("rule"), f.get("severity")
                if g == "B_static":
                    r["q"]["lint"] += 1
                    r["q"]["lint_high"] += sev == "high"
                elif g == "A2_regression" and c == "regression":
                    r["q"]["regressions"] += 1
                elif g == "A2_regression" and c == "test_file_fails_to_run":
                    r["q"]["test_files_broken"] += 1
                elif g == "A3_scope" and c == "file_outside_reference":
                    r["q"]["out_of_scope_files"] += 1
                    r["q"]["oos_" + oos_kind(f.get("file") or "")] += 1
                elif g == "B_complexity":
                    r["q"]["complexity"] += 1
                elif g == "B_security":
                    r["q"]["security"] += 1
    return list(out.values())


def oos_kind(path: str) -> str:
    """An out-of-scope file's kind (eval hygiene, docs/r4/MENU_REPLAY.md): docs, stub, template, test or code."""
    from prism.gateway.text_mentions import kind_of
    k = kind_of(path)
    if k == "python":
        name = path.rsplit("/", 1)[-1]
        return "test" if path.startswith(("tests/", "test/")) or "/tests/" in path or name.startswith("test_") \
            or name.endswith("_test.py") or name == "conftest.py" else "code"
    return {"docs": "docs", "stub": "stub", "template": "template"}.get(k, "other")


OOS_KINDS = ("docs", "stub", "template", "test", "code", "other")


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(st.mean(xs), 3) if xs else None


def block(rows):
    q = [r for r in rows if r["q_seen"]]
    qr = [r for r in q if r["resolved"]]

    def qstats(rs):
        n = len(rs)
        return {"runs": n,
                "lint_per_run": round(sum(r["q"]["lint"] for r in rs) / n, 2) if n else None,
                "runs_serious_lint": sum(r["q"]["lint_high"] > 0 for r in rs),
                "runs_broken_repo_tests": sum(r["q"]["regressions"] > 0 or r["q"]["test_files_broken"] > 0 for r in rs),
                "out_of_scope_files_per_run": round(sum(r["q"]["out_of_scope_files"] for r in rs) / n, 2) if n else None,
                "runs_complexity_increase": sum(r["q"]["complexity"] > 0 for r in rs),
                "runs_security_findings": sum(r["q"]["security"] > 0 for r in rs),
                "out_of_scope_by_kind_per_run": {k: round(sum(r["q"]["oos_" + k] for r in rs) / n, 2) if n else None
                                                 for k in OOS_KINDS}}
    clean = [r for r in q if r["resolved"] and r["q"]["regressions"] == 0 and r["q"]["test_files_broken"] == 0]
    return {"runs": len(rows), "resolved": sum(r["resolved"] for r in rows),
            "resolved_pct": round(100 * sum(r["resolved"] for r in rows) / len(rows), 1),
            # solved and clean: resolved, with no repo test broken (A2: no regression, no test file that fails to run;
            # expected removals of the target's own tests are not breakage). Over the runs the evaluator scored.
            "resolved_clean": len(clean), "resolved_clean_of": len(q),
            "turns_mean": mean([r["turns"] for r in rows]), "tokens_mean_k": round(mean([r["tokens"] for r in rows]) / 1000, 1),
            "minutes_mean": round(mean([r["seconds"] for r in rows]) / 60, 1),
            "turns_mean_resolved": mean([r["turns"] for r in rows if r["resolved"]]),
            "tokens_mean_k_resolved": round((mean([r["tokens"] for r in rows if r["resolved"]]) or 0) / 1000, 1),
            "file_f1": mean([r["file_f1"] for r in rows]), "file_f1_resolved": mean([r["file_f1"] for r in rows if r["resolved"]]),
            "function_f1_resolved": mean([r["function_f1"] for r in rows if r["resolved"]]),
            "files_changed": mean([r["files_changed"] for r in rows]),
            "files_changed_resolved": mean([r["files_changed"] for r in rows if r["resolved"]]),
            "quality_all": qstats(q), "quality_resolved": qstats(qr)}


def main():
    rows = runs()
    out = {"quality_coverage": {a: sum(r["q_seen"] for r in rows if r["arm"] == a) for a in ARMS},
           "overall": {a: block([r for r in rows if r["arm"] == a]) for a in ARMS},
           "by_family": {f: {a: block([r for r in rows if r["arm"] == a and r["family"] == f]) for a in ARMS}
                         for f in FAMS}}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
