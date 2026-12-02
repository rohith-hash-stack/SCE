"""Failure attribution for the breadth study's 192 runs (retrospective; descriptive; never re-scores or reclassifies).

    python -B -m harness.experiments.r4.retrospective.attribution

Input: `reports/r4/retrospective_audit/run_features.json` and `discovery_coverage.json` (this package), the frozen score
files and the frozen quality evaluator's per-run metrics. Output: `failure_attribution.json` / `.csv` in the same
directory. A run's resolved/unresolved status is the frozen primary's, unchanged.

**Remaining places** are the scorer's: the derived check's per-file counts beyond the answer key's, outside the
test files the scorer restores (validated: equal to every score file's `remaining`). Two documented look-alike files
are set apart as **task/scorer artifacts**, not agent failures (`ARTIFACTS`, with their evidence); delete tasks have
no derived check, so their remaining references are the files still using the target's name beyond the answer key's
tree, minus look-alikes.

**Contributing causes (multi-label, per unresolved run):**
- `incomplete_discovery`: places remain that the agent had no evidence of: for PRISM_GW_C, places remain while the
  gateway's own tracking ends with 0 pending (they were never in PRISM's list) and the agent made no text search for
  the name; for BASELINE_LSP, places remain and the agent neither asked `find_references` about the target nor made
  a text search for its name; or a manual judgement in `MANUAL` (with evidence).
- `discovered_not_completed`: places remain that were visible to the agent (PRISM: the gateway still listed them as
  pending at the end; baseline: its find_references or text search covered them) when the run ended.
- `incorrect_repair`: no remaining places (or the delete target gone) but the scored tests fail, or the definition
  is not as asked (`facts`); i.e. the change is in the right places and wrong in behaviour.
- `missing_behavioural_feedback`: scored tests fail at the end and no `run_tests` came after the last applied edit.
- `feedback_not_effective`: scored tests fail at the end, and `run_tests` after the last edit showed failures (or no
  results), which the run did not fix; `feedback_degraded` when those runs only timed out or produced no results.
- `failures_not_visible`: every failing scored test is hidden from the agent: in a hidden test file, or a test the
  hidden scoring patch adds or rewrites inside a visible file; the agent's own test runs could not show it.
- `premature_completion`: the harness accepted `done` while the run is unresolved.
- `premature_done_attempt`: `done` was rejected (gate) or blocked (gateway) at least once (caught by the harness).
- `inadequate_final_validation`: `done` accepted without a `run_tests` after the last edit (any run).
- `tool_use_failure`: from the frozen quality evaluator's C metrics: >= 10 failed edits, or a failed-edit streak of
  >= 5, or >= 5 repeated calls refused, or a read loop (>= 35 read calls and <= 3 applied edits).
- `task_scorer_artifact`: the only remaining places are documented look-alikes the answer key changed.
- `indeterminate`: none of the above.

**Primary cause** (one per unresolved run, for the summary questions), first that applies: task_scorer_artifact
(when it is the only issue) > incomplete_discovery > discovered_not_completed > incorrect_repair > indeterminate.
Contributing causes are reported separately and are the main result; counts of contributing causes are
observations (a run can have several), counts of primary causes are unique runs.
"""
from __future__ import annotations

import csv
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
OUT = os.path.join(ROOT, "reports", "r4", "retrospective_audit")
BREADTH = os.path.join(ROOT, "harness", "experiments", "r4", "breadth")
READS = ("read_file", "prism_read", "prism_read_code", "list_dir")

#: look-alike files the answer key changed, which the agents correctly or arguably left alone (evidence in
#: case_studies.md): their remaining counts are task/scorer artifacts, not agent failures
ARTIFACTS = {
    "bd-signature-07": {"noxfile.py": "nox's `session.error(...)` (another object's method named `error`); the answer key "
                                      "rewrote 9 of them to `session.error(error=...)`, and the place check counts any "
                                      "positional `.error(...)` call"},
}
#: look-alike files for delete tasks' name counts (a different object with the target's name)
DELETE_LOOKALIKES = {
    "bd-delete-05": {"src/packaging/_ranges.py": "`_ranges._coerce_version` is a different function; the answer key "
                                                 "renames it to `coerce_version` as part of its relocation"},
}
#: manual judgements, each with its evidence (transcript turns in case_studies.md)
MANUAL = {
    "bd-delete-07__PRISM_GW_C__401": {"incomplete_discovery": "prism_find_references (T2) listed 1 reference; the caller "
                                      "sqlglot/dialects/doris.py:124 (`self._parse_partition_bound_values()` in a "
                                      "subclass) was not in it; no text search; gateway reported 0 pending (T8)"},
    "bd-delete-07__PRISM_GW_C__402": {"incomplete_discovery": "as seed 401: doris.py:124 never in PRISM's list; no text "
                                      "search"},
    "bd-delete-07__PRISM_GW_C__403": {"incomplete_discovery": "as seed 401"},
}


def load():
    R = json.load(open(os.path.join(OUT, "run_features.json")))
    T = {t["id"]: t for t in json.load(open(os.path.join(BREADTH, "tasks.json")))["tasks"]}
    Q = {}
    for k in range(1, 9):
        Q.update(json.load(open(os.path.join(ROOT, "reports", "r4", f"breadth_shard{k}_quality", "quality.json")))["runs"])
    return R, T, Q


def scored_test_files(task: dict) -> set[str]:
    return set(task["tests_run"]) | set(re.findall(r"^\+\+\+ b/(\S+)", task.get("hidden_patch") or "", re.M))


def attribute(r: dict, task: dict, q: dict) -> dict:
    s = json.load(open(glob.glob(os.path.join(ROOT, "reports", "r4", "breadth_shard*", r["run"] + ".score.json"))[0]))
    sc = s.get("score") or {}
    tests = sc.get("tests") or {}
    vis = set(task["visible_tests"])
    broken = [k for k, v in tests.items() if v != "passed"]
    hp = task.get("hidden_patch") or ""
    hidden_files = set(re.findall(r"^\+\+\+ b/(\S+)", hp, re.M))

    def observable(test_id: str) -> bool:
        """The agent's own run of the visible tests could show this failure: its file is visible, and the hidden
        scoring patch does not add or rewrite this test."""
        f = test_id.split("::")[0]
        name = test_id.rsplit("::", 1)[-1].split("[", 1)[0]
        return f in vis and not (f in hidden_files and re.search(rf"def {re.escape(name)}\b", hp))
    f2p_total = sum(len(v) for v in (task.get("fail_to_pass") or {}).values())
    tests_fail = bool(broken)
    excluded = scored_test_files(task)
    art = ARTIFACTS.get(task["id"], {})
    look = DELETE_LOOKALIKES.get(task["id"], {})
    rem = {f: c for f, c in r["final"]["remaining_by_file"].items() if f not in excluded and f not in look}
    rem_art = {f: c for f, c in rem.items() if f in art}
    rem_real = {f: c for f, c in rem.items() if f not in art}
    facts_bad = [p for p in ((sc.get("derived_check") or {}).get("problems") or []) if "still" in p and "defined" in p
                 or "not keyword-only" in p or "not defined" in p]
    if task["family"] == "delete" and sc.get("target_absent") is False:
        facts_bad.append("the target is still defined")
    cm = q["checks"]["C_behaviour"].get("metrics") or {}
    reads = sum(v for k, v in r["tool_counts"].items() if k in READS)
    text = r["text_searches_for_name"] > 0
    queried = r["first_reference_query_turn"] is not None
    gw_pending = (r["gateway_record"] or {}).get("pending_at_end")
    causes, ev = [], {}

    def add(c, e):
        if c not in causes:
            causes.append(c)
            ev[c] = e
    if not r["resolved"]:
        if rem_real:
            if r["arm"] == "PRISM_GW_C":
                if gw_pending == 0 and not text:
                    add("incomplete_discovery", f"{sum(rem_real.values())} place(s) remain in {sorted(rem_real)}; the "
                        "gateway ended with 0 pending (never in PRISM's list); no text search for the name")
                elif gw_pending == 0 and text:
                    add("discovered_not_completed", "places outside PRISM's list remain, but the agent searched the "
                        f"text for the name: {sorted(rem_real)}")
                else:
                    add("discovered_not_completed", f"the gateway still listed {gw_pending} pending place(s) at the end;"
                        f" remaining in {sorted(rem_real)}")
            else:
                if not queried and not text:
                    add("incomplete_discovery", f"places remain in {sorted(rem_real)}; the agent neither asked "
                        "find_references about the target nor searched the text for its name")
                else:
                    add("discovered_not_completed", f"places remain in {sorted(rem_real)}; the agent's "
                        f"{'find_references' if queried else 'text search'} covered the name ("
                        f"{r['text_searches_for_name']} text searches)")
        if rem_art and not rem_real and not tests_fail and not facts_bad:
            add("task_scorer_artifact", "; ".join(f"{f}: {art[f]}" for f in rem_art))
        elif rem_art:
            ev["task_scorer_artifact_also"] = "; ".join(f"{f}: {art[f]}" for f in rem_art)
        if not rem_real and (tests_fail or facts_bad):
            add("incorrect_repair", f"no remaining places; {len(broken)} scored test(s) fail"
                + (f"; {facts_bad}" if facts_bad else ""))
        elif rem_real and facts_bad:
            add("incorrect_repair", f"{facts_bad}")
        if tests_fail:
            after = [t for t in r["tests"] if r["last_edit_turn"] is not None and t["turn"] > r["last_edit_turn"]]
            if not after:
                add("missing_behavioural_feedback", f"{len(broken)} scored test(s) fail; no run_tests after the last "
                    f"edit (T{r['last_edit_turn']}); {len(r['tests'])} run_tests in all")
            else:
                last = after[-1]
                if last["failed"] or last["no_results"]:
                    add("feedback_not_effective", f"run_tests at T{last['turn']} (after the last edit) showed "
                        f"{last['failed']} failing / no results={last['no_results']}; unfixed at the end")
                    if not last["failed"] and last["no_results"]:
                        add("feedback_degraded", f"T{last['turn']}: {last['head'][:120]}")
            if broken and not any(observable(k) for k in broken):
                add("failures_not_visible", f"all {len(broken)} failing scored test(s) are hidden from the agent (a "
                    "hidden test file, or a test the hidden scoring patch adds or rewrites)")
        for c, e in (MANUAL.get(r["run"]) or {}).items():
            if c == "incomplete_discovery":
                causes[:] = [x for x in causes if x != "discovered_not_completed"]
            add(c, e)
    acc = [d for d in r["dones"] if d["decision"] == "accepted"]
    if acc and not r["resolved"]:
        add("premature_completion", f"done accepted at T{acc[-1]['turn']} by the harness's gate; the run is "
            f"unresolved ({len(broken)} scored test(s) fail)")
    rej = [d for d in r["dones"] if d["decision"] in ("gate_rejected", "gateway_blocked")]
    if rej:
        add("premature_done_attempt", f"{len(rej)} done rejected/blocked: " + "; ".join(
            f"T{d['turn']} {d['decision']}" for d in rej[:4]))
    if acc and not r["tests_after_last_edit"]:
        add("inadequate_final_validation", f"done accepted at T{acc[-1]['turn']} with no run_tests after the last "
            f"edit (T{r['last_edit_turn']})")
    tu = []
    if (cm.get("edits_failed") or 0) >= 10:
        tu.append(f"{cm['edits_failed']} failed edits")
    if (cm.get("longest_failed_edit_streak") or 0) >= 5:
        tu.append(f"a streak of {cm['longest_failed_edit_streak']} failed edits")
    if (cm.get("repeat_calls_refused") or 0) >= 5:
        tu.append(f"{cm['repeat_calls_refused']} repeated calls refused")
    if reads >= 35 and r["edits_applied"] <= 3:
        tu.append(f"read loop: {reads} reads, {r['edits_applied']} applied edits")
    if tu and not r["resolved"]:
        add("tool_use_failure", "; ".join(tu))
    if not r["resolved"] and not any(c in causes for c in ("incomplete_discovery", "discovered_not_completed",
                                                          "incorrect_repair", "task_scorer_artifact")):
        add("indeterminate", "no rule applied")
    primary = None
    if not r["resolved"]:
        for c in ("task_scorer_artifact", "incomplete_discovery", "discovered_not_completed", "incorrect_repair",
                  "indeterminate"):
            if c in causes:
                primary = c
                break
    return {"run": r["run"], "task": r["task"], "family": r["family"], "arm": r["arm"], "seed": r["seed"],
            "resolved": r["resolved"], "ending": r["ending"], "primary_cause": primary, "causes": causes,
            "evidence": ev, "remaining_places": rem_real, "artifact_places": rem_art,
            "scored_tests_failing": len(broken), "failing_visible": sum(1 for k in broken if observable(k)),
            "fail_to_pass": f"{sc.get('fail_to_pass_passed')}/{f2p_total}",
            "queried_reference_tool_turn": r["first_reference_query_turn"], "text_searches_for_name":
            r["text_searches_for_name"], "gateway_pending_at_end": gw_pending, "run_tests_calls": len(r["tests"]),
            "tests_after_last_edit": r["tests_after_last_edit"], "dones": [d["decision"] for d in r["dones"]],
            "edits_applied": r["edits_applied"], "edits_failed_quality": cm.get("edits_failed"), "reads": reads}


def main() -> int:
    R, T, Q = load()
    rows = [attribute(r, T[r["task"]], Q[r["run"]]) for r in R]
    unres = [x for x in rows if not x["resolved"]]
    cats = ("incomplete_discovery", "discovered_not_completed", "incorrect_repair", "missing_behavioural_feedback",
            "feedback_not_effective", "feedback_degraded", "failures_not_visible", "premature_completion",
            "premature_done_attempt", "inadequate_final_validation", "tool_use_failure", "task_scorer_artifact",
            "indeterminate")
    summ = {"unresolved_runs": {a: sum(1 for x in unres if x["arm"] == a) for a in ("BASELINE_LSP", "PRISM_GW_C")},
            "resolved_runs": {a: sum(1 for x in rows if x["resolved"] and x["arm"] == a)
                              for a in ("BASELINE_LSP", "PRISM_GW_C")},
            "contributing_causes_unresolved": {c: {a: sum(1 for x in unres if x["arm"] == a and c in x["causes"])
                                                   for a in ("BASELINE_LSP", "PRISM_GW_C")} for c in cats},
            "contributing_causes_all_runs": {c: {a: sum(1 for x in rows if x["arm"] == a and c in x["causes"])
                                                 for a in ("BASELINE_LSP", "PRISM_GW_C")}
                                             for c in ("premature_done_attempt", "inadequate_final_validation")},
            "primary_cause_unresolved": {a: dict(Counter(x["primary_cause"] for x in unres if x["arm"] == a))
                                         for a in ("BASELINE_LSP", "PRISM_GW_C")},
            "by_family": defaultdict(dict)}
    for f in ("rename_hidden", "signature", "move", "delete"):
        for a in ("BASELINE_LSP", "PRISM_GW_C"):
            u = [x for x in unres if x["family"] == f and x["arm"] == a]
            summ["by_family"][f][a] = {"unresolved": len(u), "primary": dict(Counter(x["primary_cause"] for x in u)),
                                       "contributing": dict(Counter(c for x in u for c in x["causes"]))}
    json.dump({"rules": __doc__, "artifacts": ARTIFACTS, "delete_lookalikes": DELETE_LOOKALIKES, "manual": MANUAL,
               "summary": summ, "runs": rows}, open(os.path.join(OUT, "failure_attribution.json"), "w"), indent=1)
    with open(os.path.join(OUT, "failure_attribution.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["run", "task", "family", "arm", "seed", "resolved", "ending", "primary_cause", "causes",
                    "remaining_places", "scored_tests_failing", "failing_visible", "fail_to_pass",
                    "queried_reference_tool_turn", "text_searches_for_name", "gateway_pending_at_end",
                    "run_tests_calls", "tests_after_last_edit", "dones", "edits_applied", "edits_failed", "reads"])
        for x in rows:
            w.writerow([x["run"], x["task"], x["family"], x["arm"], x["seed"], x["resolved"], x["ending"],
                        x["primary_cause"] or "", ";".join(x["causes"]), sum(x["remaining_places"].values()),
                        x["scored_tests_failing"], x["failing_visible"], x["fail_to_pass"],
                        x["queried_reference_tool_turn"] or "", x["text_searches_for_name"],
                        "" if x["gateway_pending_at_end"] is None else x["gateway_pending_at_end"],
                        x["run_tests_calls"], x["tests_after_last_edit"], "|".join(x["dones"]), x["edits_applied"],
                        x["edits_failed_quality"], x["reads"]])
    print(json.dumps(summ, indent=1, default=dict))
    return 0


if __name__ == "__main__":
    sys.exit(main())
