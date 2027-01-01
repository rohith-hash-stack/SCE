"""The breadth main study's frozen primary analysis (AMENDMENTS.md, the breadth study's sections 6-7; DESIGN.md
section 8), run once on all 192 planned runs.

    python -B -m harness.experiments.r4.breadth.main_analysis [--out DIR]

Written and committed BEFORE it was run on the main study's results (2026-12-01), on the user's approval "Execute
Approved Main-Study Quality Evaluation and Frozen Primary Analysis". Reads only the frozen task file
(`breadth/tasks.json`: its `shards` are the plan) and the eight results folders `reports/r4/breadth_shard1..8/`
(score files and transcripts); never the quality evaluation's output. Changes nothing it reads.

**Frozen, applied as written:**
- the counting rule (`breadth/counting.py`, unchanged): every planned run counts once at its last permitted attempt;
  `error` or missing = not resolved; the sensitivity analysis leaves those out;
- the primary outcome `score.resolved`; the secondary `resolved_and_completed` (resolved and `end == "done"`), never
  in the primary; the run endings;
- per task, d_t = PRISM_GW_C's resolved share − BASELINE_LSP's; the estimate is the mean of d_t over the 32 tasks with a
  95% percentile bootstrap CI over tasks, 10,000 resamples;
- the decision: GO when mean d ≥ +0.10 and the CI's lower bound > 0; NO-GO when the CI's upper bound < +0.10;
  otherwise INCONCLUSIVE, with the number of tasks a decisive test would need;
- the supporting model `resolved ~ arm + (1 + arm | task)`, reported beside it, never in the decision;
- identical transcripts within a task and arm count once, with n reported before and after.

**Choices the frozen text leaves open, fixed here before the data were read:**
1. **Identical transcripts.** Two runs of the same task and arm are identical when their sequences of (tool,
   arguments) are equal: Phase 3b's signature (`phase3b_analysis._signature`), the precedent the frozen text names
   ("as in Phase 3b"). Within a task and arm, each distinct transcript counts once: an arm's share is its resolved
   distinct transcripts over its distinct transcripts (missing or `error` runs, which have no comparable transcript,
   each count once, as not resolved). **The deduplicated d_t is the primary estimate and decides**, as in Phase 3b
   ("the deduplicated test is the result") and as the user's instruction states ("do not count identical
   transcripts ... more than once"). The undeduplicated d_t (resolved runs / 3, the counting rule's
   `primary_rate`) is reported as a sensitivity analysis. **If the two give different verdicts, the analysis reports
   both and the verdict is left to the user** (`decision.verdicts_agree`).
2. **The bootstrap:** the project's existing `rebaseline_report.bootstrap_ci` (resampling tasks with replacement,
   10,000 draws, the 2.5th and 97.5th percentiles of the resampled means, `random.Random(20261116)`), unchanged.
3. **The mixed-effects model,** fitted by maximum likelihood: the task's random intercept and arm slope bivariate
   normal (two standard deviations and their correlation), integrated by Gauss-Hermite quadrature (25 x 25 nodes),
   maximised by scipy (L-BFGS-B from several starts; the best kept). The arm coefficient's 95% Wald CI uses the
   numerically differentiated observed information. On the deduplicated observations (each distinct transcript once),
   and, as a sensitivity, on all 192 runs. A fit at a boundary (a correlation within 0.01 of ±1, or a standard
   deviation above 10 on the log-odds scale) is reported as such, and its Wald CI flagged as unreliable. lme4 is not
   available here; its default (a Laplace approximation) can differ slightly.
4. **"The number of tasks a decisive test would need"** (only if INCONCLUSIVE): with the observed mean and standard
   deviation of d_t taken as true, the smallest n for which the normal-approximation 95% CI (mean ± 1.96·sd/√n) would
   meet the GO rule (when mean ≥ +0.10: lower bound > 0) or the NO-GO rule (when mean < +0.10: upper bound < +0.10);
   none when the mean is exactly at a boundary the rule cannot clear.
5. **Descriptive, never deciding:** per family (8 tasks each), the mean of d_t with the same bootstrap over that
   family's tasks; the number of tasks each arm resolves at least once and in every distinct transcript; the tasks
   where d_t > 0, < 0 and = 0; resolution by seed; turns, tokens, `edit_fixes` and the gateway's interventions by arm.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
TASKS = os.path.join(HERE, "tasks.json")
RESULTS = [os.path.join(ROOT, "reports", "r4", f"breadth_shard{k}") for k in range(1, 9)]
ARMS = ("BASELINE_LSP", "PRISM_GW_C")
TREAT, REF = "PRISM_GW_C", "BASELINE_LSP"
FAMILIES = ("rename_hidden", "signature", "move", "delete")
GO_MEAN, NOGO_UPPER = 0.10, 0.10
FROZEN = {"tasks_sha256": "ccd9641d46a05977c5997c41deb2faeb098680d319c780589ab8c9b45d9e4b93",
          "tasks_file_sha256": "b4e4f4f4be8e50d870ee2f499a48402bffb8c15d94f459fd35950c746d583fe4",
          "code": "394b44f39ad291c37b35affcb9de7396954092dc",
          "config_sha256": "a874099875733b998c694bd9fe0852242929687c46c342b5ea9e618dd014d105"}


def decide(mean: float, lo: float, hi: float) -> str:
    if mean >= GO_MEAN and lo > 0:
        return "GO"
    if hi < NOGO_UPPER:
        return "NO-GO"
    return "INCONCLUSIVE"


def tasks_needed(diffs: list[float]) -> dict:
    """Choice 4: the n for which mean ± 1.96·sd/√n would meet the rule on the side the mean is on."""
    m, sd = st.mean(diffs), st.stdev(diffs)
    if sd == 0:
        return {"n": None, "why": "sd of d_t is 0"}
    if m >= GO_MEAN:
        side, gap = "GO (lower bound > 0)", m
    else:
        side, gap = "NO-GO (upper bound < +0.10)", NOGO_UPPER - m
    if gap <= 0:
        return {"n": None, "side": side, "why": "the mean is on the rule's boundary"}
    n = math.floor((1.96 * sd / gap) ** 2) + 1
    return {"n": n, "side": side, "mean": m, "sd": sd, "assumption": "the observed mean and sd of d_t taken as true"}


def signature(results_dir: str, run_id: str) -> str | None:
    from harness.experiments.r4.phase3b_analysis import _signature
    p = os.path.join(results_dir, run_id + ".jsonl")
    if not os.path.exists(p):
        return None
    return hashlib.sha256(_signature([json.loads(x) for x in open(p)]).encode()).hexdigest()


def distinct(runs: list[dict]) -> list[dict]:
    """Choice 1: one run per distinct transcript (the first in seed order); a run without one counts on its own."""
    seen, out = set(), []
    for r in sorted(runs, key=lambda r: r["seed"]):
        if r["signature"] is None or r["state"] != "scored":
            out.append(r)
        elif r["signature"] not in seen:
            seen.add(r["signature"])
            out.append(r)
    return out


def share(runs: list[dict], key: str) -> float:
    return sum(bool(r[key]) for r in runs) / len(runs)


def estimate(per_task: dict, key: str, tasks: list[str]) -> dict:
    from harness.experiments.r4.rebaseline_report import bootstrap_ci
    diffs = [per_task[t][key] for t in tasks]
    lo, hi = bootstrap_ci(diffs)
    m = st.mean(diffs)
    return {"mean_d": m, "ci95": [lo, hi], "n_tasks": len(diffs), "sd_d": st.stdev(diffs) if len(diffs) > 1 else None,
            "tasks_d_pos": sum(d > 0 for d in diffs), "tasks_d_neg": sum(d < 0 for d in diffs),
            "tasks_d_zero": sum(d == 0 for d in diffs)}


def glmm(obs: list[tuple[str, int, int]]) -> dict:
    """Choice 3: resolved ~ arm + (1 + arm | task), maximum likelihood by Gauss-Hermite quadrature."""
    import numpy as np
    from scipy.optimize import minimize
    from scipy.special import expit

    tasks = sorted({t for t, _, _ in obs})
    data = []                                   # per task: counts of (resolved, n) for each arm
    for t in tasks:
        c = {}
        for a in (0, 1):
            ys = [y for tt, x, y in obs if tt == t and x == a]
            c[a] = (sum(ys), len(ys))
        data.append(c)
    gh_x, gh_w = np.polynomial.hermite.hermgauss(25)
    z1, z2 = np.meshgrid(gh_x * math.sqrt(2), gh_x * math.sqrt(2), indexing="ij")
    w = np.outer(gh_w, gh_w) / math.pi
    z1, z2, w = z1.ravel(), z2.ravel(), w.ravel()

    def nll(p):
        b0, b1, ls0, ls1, zr = p
        s0, s1, rho = math.exp(ls0), math.exp(ls1), math.tanh(zr)
        u0 = s0 * z1
        u1 = s1 * (rho * z1 + math.sqrt(max(1 - rho * rho, 1e-12)) * z2)
        total = 0.0
        for c in data:
            ll = np.zeros_like(w)
            for a in (0, 1):
                k, n = c[a]
                if n == 0:
                    continue
                q = np.clip(expit(b0 + b1 * a + u0 + u1 * a), 1e-15, 1 - 1e-15)
                ll += k * np.log(q) + (n - k) * np.log(1 - q)
            mx = ll.max()
            total += mx + math.log(float(np.sum(w * np.exp(ll - mx))))
        return -total

    best = None
    for start in ([0, 0, 0, 0, 0], [0.5, 0.5, 0.5, 0.0, 0.5], [0, 0, 1, 1, 0], [1, -0.5, 1.5, 0.5, -0.5]):
        r = minimize(nll, np.array(start, float), method="L-BFGS-B",
                     bounds=[(-15, 15), (-15, 15), (-5, 4), (-5, 4), (-5, 5)])
        if best is None or r.fun < best.fun:
            best = r
    p = best.x
    h = np.zeros((5, 5))                         # the observed information, by central differences
    eps = 1e-3
    for i in range(5):
        for j in range(5):
            def f(di, dj):
                q = p.copy()
                q[i] += di
                q[j] += dj
                return nll(q)
            h[i, j] = (f(eps, eps) - f(eps, -eps) - f(-eps, eps) + f(-eps, -eps)) / (4 * eps * eps)
    try:
        cov = np.linalg.inv(h)
        se = math.sqrt(cov[1, 1]) if cov[1, 1] > 0 else None
    except np.linalg.LinAlgError:
        se = None
    b1, s0, s1, rho = p[1], math.exp(p[2]), math.exp(p[3]), math.tanh(p[4])
    boundary = abs(rho) > 0.99 or s0 > 10 or s1 > 10
    out = {"arm_log_odds": b1, "odds_ratio": math.exp(b1), "se": se,
           "or_ci95_wald": [math.exp(b1 - 1.96 * se), math.exp(b1 + 1.96 * se)] if se else None,
           "intercept": p[0], "sd_intercept": s0, "sd_arm": s1, "correlation": rho,
           "log_likelihood": -best.fun, "converged": bool(best.success), "message": str(best.message),
           "boundary_fit": boundary, "n_obs": len(obs), "n_tasks": len(tasks),
           "method": "maximum likelihood, 25x25 Gauss-Hermite quadrature, L-BFGS-B (4 starts)"}
    if boundary or se is None:
        out["note"] = "boundary or singular fit: the Wald CI is unreliable"
    return out


def analyse() -> dict:
    from harness.experiments.r4.breadth.counting import count
    raw = open(TASKS, "rb").read()
    doc = json.loads(raw)
    integrity = {"tasks_file_sha256": hashlib.sha256(raw).hexdigest(),
                 "tasks_sha256": hashlib.sha256(json.dumps(doc["tasks"], sort_keys=True).encode()).hexdigest()}
    problems = [k for k in ("tasks_file_sha256", "tasks_sha256") if integrity[k] != FROZEN[k]]
    for d in RESULTS:
        prog = json.load(open(os.path.join(d, "progress.json")))
        if prog.get("code") != FROZEN["code"] or prog.get("config_sha256") != FROZEN["config_sha256"]:
            problems.append(f"{os.path.basename(d)}: code {prog.get('code')}, config {prog.get('config_sha256')}")
    if problems:
        raise SystemExit(f"integrity check failed, nothing analysed: {problems}")
    tasks = {t["id"]: t for t in doc["tasks"]}
    counted = count(doc, RESULTS)                                   # the frozen counting rule
    for r in counted["runs"]:
        d = next(x for x in RESULTS if os.path.exists(os.path.join(x, r["run"] + ".score.json"))) \
            if r["state"] != "missing" else None
        r["signature"] = signature(d, r["run"]) if d else None
        r["family"] = tasks[r["task"]]["family"]
        s = json.load(open(os.path.join(d, r["run"] + ".score.json"))) if d else {}
        r.update(turns=s.get("turns"), used_tokens=s.get("used_tokens"), edit_fixes=s.get("edit_fixes"),
                 gateway_interventions=sum(len(t.get("gateway") or []) for t in map(json.loads, open(
                     os.path.join(d, r["run"] + ".jsonl")))) if d else None)
    ids = sorted(tasks)
    per_task = {}
    for t in ids:
        row = {"family": tasks[t]["family"], "repo": tasks[t]["repo"]}
        for a in ARMS:
            rs = [r for r in counted["runs"] if r["task"] == t and r["arm"] == a]
            dd = distinct(rs)
            row[a] = {"runs": len(rs), "resolved": sum(r["resolved"] for r in rs),
                      "share": share(rs, "resolved"), "distinct": len(dd),
                      "distinct_resolved": sum(r["resolved"] for r in dd), "share_dedup": share(dd, "resolved"),
                      "rc": sum(r["resolved_and_completed"] for r in rs),
                      "rc_share": share(rs, "resolved_and_completed"), "rc_share_dedup": share(dd,
                                                                                            "resolved_and_completed"),
                      "seeds_resolved": {r["seed"]: r["resolved"] for r in rs}}
        row["d_dedup"] = row[TREAT]["share_dedup"] - row[REF]["share_dedup"]
        row["d_runs"] = row[TREAT]["share"] - row[REF]["share"]
        row["d_rc_dedup"] = row[TREAT]["rc_share_dedup"] - row[REF]["rc_share_dedup"]
        row["d_rc_runs"] = row[TREAT]["rc_share"] - row[REF]["rc_share"]
        # the counting rule's own figures, for the audit (must equal "share")
        row["counting_primary_rate"] = {a: counted["per_task"][t][a]["primary_rate"] for a in ARMS}
        per_task[t] = row
    assert all(abs(per_task[t][a]["share"] - per_task[t]["counting_primary_rate"][a]) < 1e-12
               for t in ids for a in ARMS)

    primary = estimate(per_task, "d_dedup", ids)
    sens = estimate(per_task, "d_runs", ids)
    v_primary = decide(primary["mean_d"], *primary["ci95"])
    v_sens = decide(sens["mean_d"], *sens["ci95"])
    # the sensitivity analysis of the counting rule (error / missing runs left out): identical here when none exist
    left_out = counted["sensitivity_tasks_left_out"]
    decision = {"primary_verdict": v_primary, "rule": "GO: mean d >= +0.10 and CI lower > 0; NO-GO: CI upper < +0.10; "
                                                      "otherwise INCONCLUSIVE",
                "undeduplicated_verdict": v_sens, "verdicts_agree": v_primary == v_sens}
    if v_primary == "INCONCLUSIVE":
        decision["tasks_needed"] = tasks_needed([per_task[t]["d_dedup"] for t in ids])
    if not decision["verdicts_agree"]:
        decision["note"] = ("the deduplicated and undeduplicated estimates give different verdicts: reported, the "
                            "verdict left to the user (choice 1)")
    families = {}
    for f in FAMILIES:
        ft = [t for t in ids if per_task[t]["family"] == f]
        families[f] = {"tasks": ft, "primary_dedup": estimate(per_task, "d_dedup", ft),
                       "undeduplicated": estimate(per_task, "d_runs", ft),
                       "secondary_dedup": estimate(per_task, "d_rc_dedup", ft),
                       **{a: {"runs": sum(per_task[t][a]["runs"] for t in ft),
                              "resolved": sum(per_task[t][a]["resolved"] for t in ft),
                              "resolved_and_completed": sum(per_task[t][a]["rc"] for t in ft),
                              "tasks_resolved_at_least_once": sum(per_task[t][a]["resolved"] > 0 for t in ft)}
                          for a in ARMS}}
    obs_dedup = [(r["task"], int(r["arm"] == TREAT), int(r["resolved"]))
                 for t in ids for a in ARMS for r in distinct([x for x in counted["runs"]
                                                               if x["task"] == t and x["arm"] == a])]
    obs_all = [(r["task"], int(r["arm"] == TREAT), int(r["resolved"])) for r in counted["runs"]]
    runs = counted["runs"]
    by_arm = {}
    for a in ARMS:
        rs = [r for r in runs if r["arm"] == a]
        dd = [x for t in ids for x in distinct([r for r in rs if r["task"] == t])]
        by_arm[a] = {"planned": len(rs), "resolved": sum(r["resolved"] for r in rs),
                     "resolved_and_completed": sum(r["resolved_and_completed"] for r in rs),
                     "distinct_transcripts": len(dd), "identical_repeats": len(rs) - len(dd),
                     "distinct_resolved": sum(r["resolved"] for r in dd),
                     "tasks_resolved_at_least_once": sum(per_task[t][a]["resolved"] > 0 for t in ids),
                     "tasks_resolved_every_distinct": sum(per_task[t][a]["share_dedup"] == 1 for t in ids),
                     "tasks_never_resolved": sum(per_task[t][a]["resolved"] == 0 for t in ids),
                     "by_seed": {s: sum(r["resolved"] for r in rs if r["seed"] == s) for s in (401, 402, 403)},
                     "endings": counted["by_arm_ending"][a],
                     "turns_mean": st.mean(r["turns"] for r in rs), "turns_median": st.median(r["turns"] for r in rs),
                     "tokens_mean": st.mean(r["used_tokens"] for r in rs),
                     "edit_fixes_total": sum(r["edit_fixes"] or 0 for r in rs),
                     "runs_with_edit_fixes": sum(bool(r["edit_fixes"]) for r in rs),
                     "gateway_interventions_total": sum(r["gateway_interventions"] or 0 for r in rs)}
    return {"format": 1, "integrity": {**integrity, "frozen": FROZEN, "results": [os.path.relpath(d, ROOT)
                                                                                  for d in RESULTS]},
            "completeness": {"planned": len(runs), "by_arm_state": counted["by_arm_state"],
                             "protocol_deviations": counted["protocol_deviations"],
                             "resumed_runs": counted["resumed_runs"],
                             "sensitivity_tasks_left_out": left_out},
            "primary": {"outcome": "score.resolved", "estimate": "mean over 32 tasks of d_t (deduplicated)",
                        **primary},
            "undeduplicated_sensitivity": {"estimate": "mean over 32 tasks of d_t (resolved runs / 3)", **sens},
            "decision": decision,
            "secondary": {"outcome": "resolved_and_completed (descriptive; never in the decision)",
                          "dedup": estimate(per_task, "d_rc_dedup", ids),
                          "undeduplicated": estimate(per_task, "d_rc_runs", ids)},
            "families": families, "by_arm": by_arm,
            "mixed_model": {"dedup": glmm(obs_dedup), "all_runs_sensitivity": glmm(obs_all)},
            "per_task": per_task,
            "runs": [{k: r[k] for k in ("run", "task", "family", "seed", "arm", "state", "resolved", "ending",
                                        "resolved_and_completed", "turns", "used_tokens", "edit_fixes",
                                        "gateway_interventions", "signature")} for r in runs]}


def write(rep: dict, out: str) -> None:
    os.makedirs(out, exist_ok=True)
    json.dump(rep, open(os.path.join(out, "analysis.json"), "w"), indent=1, default=str)
    with open(os.path.join(out, "per_task.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["task", "family", "repo", "baseline_resolved_of_3", "prism_resolved_of_3", "baseline_distinct",
                    "baseline_distinct_resolved", "prism_distinct", "prism_distinct_resolved", "d_dedup", "d_runs",
                    "baseline_rc_of_3", "prism_rc_of_3", "d_rc_dedup"])
        for t, r in rep["per_task"].items():
            b, p = r[REF], r[TREAT]
            w.writerow([t, r["family"], r["repo"], b["resolved"], p["resolved"], b["distinct"], b["distinct_resolved"],
                        p["distinct"], p["distinct_resolved"], round(r["d_dedup"], 4), round(r["d_runs"], 4),
                        b["rc"], p["rc"], round(r["d_rc_dedup"], 4)])
    with open(os.path.join(out, "per_family.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["family", "tasks", "baseline_resolved", "prism_resolved", "runs_per_arm", "mean_d_dedup",
                    "ci95_low", "ci95_high", "mean_d_runs", "baseline_rc", "prism_rc", "mean_d_rc_dedup"])
        for f, r in rep["families"].items():
            w.writerow([f, len(r["tasks"]), r[REF]["resolved"], r[TREAT]["resolved"], r[REF]["runs"],
                        round(r["primary_dedup"]["mean_d"], 4), round(r["primary_dedup"]["ci95"][0], 4),
                        round(r["primary_dedup"]["ci95"][1], 4), round(r["undeduplicated"]["mean_d"], 4),
                        r[REF]["resolved_and_completed"], r[TREAT]["resolved_and_completed"],
                        round(r["secondary_dedup"]["mean_d"], 4)])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    ap.add_argument("--out", default=os.path.join(ROOT, "reports", "r4", "breadth_main_analysis"))
    a = ap.parse_args(argv)
    rep = analyse()
    write(rep, a.out)
    p, d = rep["primary"], rep["decision"]
    print(json.dumps({"primary_mean_d": round(p["mean_d"], 4), "ci95": [round(x, 4) for x in p["ci95"]],
                      "verdict": d["primary_verdict"], "undeduplicated_verdict": d["undeduplicated_verdict"],
                      "verdicts_agree": d["verdicts_agree"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
