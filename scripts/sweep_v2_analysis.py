"""The no-anchor v2 sweep's analysis on the merged 432 runs (NO_ANCHOR_DESIGN.md §16.18 primary, §16.25 sensitivity
rows, §16.28 this report). Reads `phase_b/sweep_v2_final/` only; writes `phase_b/sweep_v2_analysis/` only.

1. **Check 4 re-audited with real gate turns.** The harness log stamps every BASE_IDE done-gate message with turn 0
   (its turn counter only moves inside the gateway wrapper; PRISM_GW_U has one, BASE_IDE does not). The re-audit gives
   each gate message the turn of the `done` call that received it, then runs `smoke_audit`'s Check 4, unchanged, on
   every run. Check 5 is read from the same audit.
2. **The pre-registered tests** (`docs/r4/phase3/clustered.py` `analyse`, arm A = BASE_IDE, arm B = PRISM_GW_U,
   solved = outcome `resolved`): the task-level sign-flip test (primary), Obuchowski, Durkalski, the clustered-SE
   difference with its 95 % CI, a task-level cluster bootstrap CI, and the naive exact McNemar (secondary). Rows: all
   72 (primary); §16.18's 45 new and 64 outside smoke 1; §16.25's 67 (S-feasible) and 66 (S-budget).
3. **Breakdowns** by seed, family, task set (v1 / v2) and ending, and the 6 excluded tasks' scores.
4. **Behaviour** over all 432 runs: wrong-function runs and whether the target was already shown, the first
   `semantic_search`'s top-5, U's turn-cap runs with every tracked place done, done blocks, exploration stalls.

    python3 scripts/sweep_v2_analysis.py
"""
from __future__ import annotations

import collections
import json
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "src"), os.path.join(ROOT, "docs/r4/phase3")]
IN = os.path.join(ROOT, "reports/task_general/phase4/noanchor/phase_b/sweep_v2_final")
OUT = os.path.join(ROOT, "reports/task_general/phase4/noanchor/phase_b/sweep_v2_analysis")
ARMS = ("BASE_IDE", "PRISM_GW_U")
S_FEASIBLE_DROP = ("p3-hidden-08", "v2-rename-07", "v2-rename-11", "v2-rename-14", "v2-delete-01")      # §16.25 (a)
S_BUDGET_DROP = S_FEASIBLE_DROP + ("v2-rename-13",)                                                      # §16.25 (b)
#: post hoc (§16.28): §16.25's check matched only the exact identifier; v2-rename-11 and v2-rename-14 state theirs in
#: words ("perform step"), so only these 3 truly omit the required name
CORRECTED_DROP = ("p3-hidden-08", "v2-rename-07", "v2-delete-01")
LOOK = ("semantic_search", "lexical_search", "workspace_symbol", "grep", "outline", "ast_search", "read_file",
        "go_to_definition", "hover", "find_references", "prism_find_references", "prism_change_context",
        "get_errors", "run_shell")
SEARCH = ("semantic_search", "lexical_search", "workspace_symbol", "grep", "outline", "ast_search")
EDIT_TOOLS = ("edit_file", "edit_lines")
BOOT, BOOT_SEED = 10_000, 20270101


def _text(r):
    return r.get("output") if r.get("output") is not None else r.get("output_head", "") or ""


def _leaf(q):
    return re.split(r"[.:]", str(q or ""))[-1]


def target_of(t):
    w = _leaf(t.get("anchor_qname"))
    if not w:
        m = re.findall(r"`([^`]+)`", t.get("target_display") or "")
        w = _leaf(m[0]) if m else ""
    return w


def load_runs():
    from harness.experiments.r4.noanchor import sweep as SW
    tasks = {t["id"]: t for t in SW.sweep_tasks(SW.v1_tasks(), SW.v2_tasks())}
    runs = {}
    for f in sorted(os.listdir(IN)):
        if not f.endswith(".score.json"):
            continue
        rid = f[: -len(".score.json")]
        tid, arm, seed = rid.rsplit("__", 2)
        res = json.load(open(os.path.join(IN, f)))
        log = [json.loads(x) for x in open(os.path.join(IN, rid + ".jsonl"))]
        runs[rid] = {"task": tid, "arm": arm, "seed": int(seed), "res": res, "log": log}
    if len(runs) != 432:
        raise SystemExit(f"{len(runs)} runs in {IN}, expected 432")
    return tasks, runs


# ------------------------------------------------------------------------------------------------ 1. Check 4 re-audit
def retime_gate_texts(res: dict, log: list[dict]) -> tuple[dict, dict]:
    """A copy of `res` whose gate messages carry the turn of the `done` call that received each one (in order)."""
    dones = [r for r in log if r.get("tool") == "done"]
    used, changed, unmatched = set(), 0, 0
    texts = []
    for h in res.get("harness_texts") or []:
        h = dict(h)
        if h.get("source") == "gate":
            key = (h.get("text") or "")[:200]
            hit = next((r for r in dones if id(r) not in used and key and
                        (key in _text(r) or key in json.dumps(r.get("gate") or {}))), None)
            if hit is not None:
                used.add(id(hit))
                if str(h.get("turn")) != str(hit["turn"]):
                    changed += 1
                h["turn"] = hit["turn"]
            else:
                unmatched += 1
        texts.append(h)
    return dict(res, harness_texts=texts), {"retimed": changed, "unmatched": unmatched}


def reaudit(tasks, runs):
    from harness.experiments.r4.noanchor import smoke_audit as SA
    orig_load, stats = SA.load, {}

    def load(out):
        rows = orig_load(out)
        for r in rows:
            if r["res"] is not None:
                r["res"], stats[r["run"]] = retime_gate_texts(r["res"], r["log"])
        return rows
    SA.load = load
    try:
        out = {}
        for seed in (911, 912, 913):
            rep = SA.audit(IN, list(tasks.values()), seed, v2=True, write=False)
            c4, c5 = rep["checks"]["4_leaks"], rep["checks"]["5_gateway"]
            out[seed] = {"check4_pass": c4["pass"], "check4_failing": [x["run"] for x in c4["runs_failing"]],
                         "check4_failing_detail": c4["runs_failing"],
                         "check4_original_rule_failing": c4["runs_failing_original_rule"],
                         "check3_pass": rep["checks"]["3_context"]["pass"],
                         "check5_pass": c5["pass"], "check5_failing": c5["runs_failing"]}
    finally:
        SA.load = orig_load
    before = {}
    for seed in (911, 912, 913):
        a = json.load(open(os.path.join(IN, "audit", f"seed_{seed}", "smoke_audit.json")))["checks"]["4_leaks"]
        before[seed] = [x["run"] for x in a["runs_failing"]]
    tot = {"retimed": sum(s["retimed"] for s in stats.values()), "unmatched": sum(s["unmatched"] for s in stats.values()),
           "runs_retimed": sorted(r for r, s in stats.items() if s["retimed"])}
    return {"by_seed": out, "check4_failing_before": before, "retiming": tot}


# ------------------------------------------------------------------------------------------------ 2. the tests
def solved(run) -> bool:
    return run["res"].get("outcome") == "resolved"


def pairs_for(runs, task_ids):
    out = []
    for tid in sorted(task_ids):
        for seed in (911, 912, 913):
            a, b = runs[f"{tid}__BASE_IDE__{seed}"], runs[f"{tid}__PRISM_GW_U__{seed}"]
            out.append((tid, solved(a), solved(b)))
    return out


def bootstrap_ci(pairs, reps=BOOT, seed=BOOT_SEED):
    """Task-level cluster bootstrap of the resolved-rate difference (B − A), percentile 95 % CI."""
    by = collections.defaultdict(list)
    for t, a, b in pairs:
        by[t].append(int(b) - int(a))
    tasks = sorted(by)
    rng = random.Random(seed)
    stats = []
    for _ in range(reps):
        pick = [by[tasks[rng.randrange(len(tasks))]] for _ in tasks]
        n = sum(len(x) for x in pick)
        stats.append(sum(sum(x) for x in pick) / n)
    stats.sort()
    return [stats[int(0.025 * reps)], stats[int(0.975 * reps) - 1]]


def test_row(runs, task_ids, name):
    from clustered import analyse
    pairs = pairs_for(runs, task_ids)
    a = analyse(pairs)
    return {"row": name, "tasks": a["tasks"], "pairs": a["pairs"],
            "base_resolved": sum(p[1] for p in pairs), "prism_resolved": sum(p[2] for p in pairs),
            "only_base": a["only_A"], "only_prism": a["only_B"],
            "diff": a["clustered_se"]["diff"], "ci95_clustered": list(a["clustered_se"]["ci95"]),
            "ci95_bootstrap": bootstrap_ci(pairs), "sign_flip_p": a["primary_sign_flip"]["p"],
            "sign_flip_exact": a["primary_sign_flip"]["exact"],
            "nonzero_tasks": a["primary_sign_flip"]["nonzero_tasks"], "obuchowski_p": a["obuchowski"]["p"],
            "durkalski_p": a["durkalski"]["p"], "naive_mcnemar_p": a["secondary_naive_mcnemar"]["p"]}


# ------------------------------------------------------------------------------------------------ 3. breakdowns
def family(t):
    f = t["noanchor"]["family"]
    return "rename" if f in ("rename", "rename_hidden") else f


def ending(run) -> str:
    o, end = run["res"].get("outcome"), str(run["res"].get("end") or "")
    if o == "resolved":
        return "resolved"
    if o == "unresolved":
        return "done, wrong or incomplete"
    if end == "turn_cap" or o in ("stuck", "stuck_done"):
        return "turn cap"
    if o == "budget" or end == "budget":
        return "token budget"
    return "error"


def breakdowns(tasks, runs):
    out = {"by_seed": {}, "by_family": {}, "by_set": {}, "by_ending": {}}
    for seed in (911, 912, 913):
        out["by_seed"][seed] = {a: sum(solved(r) for r in runs.values() if r["seed"] == seed and r["arm"] == a)
                                for a in ARMS}
        ps = [(t, solved(runs[f"{t}__BASE_IDE__{seed}"]), solved(runs[f"{t}__PRISM_GW_U__{seed}"])) for t in tasks]
        out["by_seed"][seed].update(only_base=sum(a and not b for _, a, b in ps),
                                    only_prism=sum(b and not a for _, a, b in ps), pairs=len(ps))
    for key, fn in (("by_family", lambda t: family(t)), ("by_set", lambda t: t["noanchor"]["set"])):
        groups = collections.defaultdict(list)
        for tid, t in tasks.items():
            groups[fn(t)].append(tid)
        for g, ids in sorted(groups.items()):
            ps = pairs_for(runs, ids)
            out[key][g] = {"tasks": len(ids), "pairs": len(ps), "BASE_IDE": sum(p[1] for p in ps),
                           "PRISM_GW_U": sum(p[2] for p in ps), "only_base": sum(p[1] and not p[2] for p in ps),
                           "only_prism": sum(p[2] and not p[1] for p in ps)}
    for a in ARMS:
        out["by_ending"][a] = dict(collections.Counter(ending(r) for r in runs.values() if r["arm"] == a))
    out["by_ending"]["given_up"] = 0
    out["dropped_tasks"] = {tid: {a: [solved(runs[f"{tid}__{a}__{s}"]) for s in (911, 912, 913)] for a in ARMS}
                            for tid in S_BUDGET_DROP}
    return out


# ------------------------------------------------------------------------------------------------ 4. behaviour
def behaviour(tasks, runs):
    c = {a: collections.Counter() for a in ARMS}
    for rid, r in runs.items():
        arm, log, res, t = r["arm"], r["log"], r["res"], tasks[r["task"]]
        w = target_of(t)
        cc = c[arm]
        cc["runs"] += 1
        applied = [x["turn"] for x in log if x.get("tool") in EDIT_TOOLS and _text(x).startswith(("edited", "created"))]
        sem = [x for x in log if x.get("tool") == "semantic_search"]
        if sem:
            cc["used semantic_search"] += 1
            out = _text(sem[0])
            rk = next((int(m.group(1)) for m in re.finditer(r"#(\d+) (.*)", out)
                       if re.search(rf"\b{re.escape(w)}\b", m.group(2))), None)
            cc["first semantic_search: target at #1"] += rk == 1
            cc["first semantic_search: target in top 5"] += bool(rk and rk <= 5)
        changed = {_leaf(x.get("qual")) for x in (res.get("def_changes") or [])}
        if res.get("outcome") != "resolved" and changed and w not in changed:
            cc["wrong-function runs"] += 1
            first = min(applied) if applied else 10 ** 9
            seen = [x for x in log if x.get("turn", 0) < first and x.get("tool") in SEARCH
                    and re.search(rf"\b{re.escape(w)}\b", _text(x))]
            cc["...target already shown before the first edit"] += bool(seen)
        looks30 = sum(1 for x in log if x.get("tool") in LOOK and x.get("turn", 0) <= 30)
        if not [e for e in applied if e <= 30] and looks30 >= 10:
            cc["stalled (10+ lookups, 0 edits by turn 30)"] += 1
            cc["...of them resolved"] += res.get("outcome") == "resolved"
        if arm == "PRISM_GW_U":
            cc["done blocks"] += sum(1 for x in log if x.get("tool") == "done" and x.get("gateway_blocked"))
            tg = (res.get("gateway") or {}).get("targets") or []
            if res.get("end") == "turn_cap" and tg and all((x.get("finish") or {}).get("pending_at_end") == 0 for x in tg):
                cc["turn cap with every tracked place done"] += 1
                tests = (res.get("score") or {}).get("tests") or {}
                cc["...all hidden tests passing"] += bool(tests) and all(v == "passed" for v in tests.values())
    return {a: dict(v) for a, v in c.items()}


# ------------------------------------------------------------------------------------------------ the report
def _p(x):
    return f"{x:.4f}" if x >= 0.0001 else "< 0.0001"


def markdown(rep) -> str:
    rows = rep["tests"]
    L = ["# No-anchor v2 sweep: the pre-registered analysis (432 runs)", "",
         f"Input: `phase_b/sweep_v2_final/` (merged at `{rep['merged_ref'][:8]}`). Resolved = outcome `resolved` (done, "
         "every hidden test, the derived check; Move Option (a) applied). Arm A = BASE_IDE, arm B = PRISM_GW_U; "
         "differences are B − A. Tests: `docs/r4/phase3/clustered.py` (primary: task-level sign-flip, 200,000 random "
         f"flips, seed 0; α 0.05 two-sided) and a task-level cluster bootstrap ({BOOT:,} resamples).", "",
         "## The tests", "",
         "The first five rows are pre-registered (§16.18 primary and sensitivity rows, §16.25 S-feasible and "
         "S-budget). The last two are post hoc: §16.25's check matched only exact identifiers, and two of its five "
         "flagged tasks (v2-rename-11, v2-rename-14) state the name in words.", "",
         "| row | tasks × seeds | BASE resolved | PRISM resolved | only BASE | only PRISM | difference | 95 % CI "
         "(clustered SE) | 95 % CI (bootstrap) | sign-flip p | Obuchowski p | naive McNemar p |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['row']} | {r['tasks']} × 3 | {r['base_resolved']} | {r['prism_resolved']} | {r['only_base']} | "
                 f"{r['only_prism']} | {r['diff']:+.3f} | {r['ci95_clustered'][0]:+.3f} to {r['ci95_clustered'][1]:+.3f} | "
                 f"{r['ci95_bootstrap'][0]:+.3f} to {r['ci95_bootstrap'][1]:+.3f} | {_p(r['sign_flip_p'])} | "
                 f"{_p(r['obuchowski_p'])} | {_p(r['naive_mcnemar_p'])} |")
    b = rep["breakdowns"]
    L += ["", "## The 6 excluded tasks (resolved by seed 911 / 912 / 913)", "", "| task | why | BASE_IDE | PRISM_GW_U |",
          "|---|---|---|---|"]
    for tid, v in b["dropped_tasks"].items():
        why = ("over the edit budget (69 sites)" if tid == "v2-rename-13" else "required name not in the prompt"
               if tid in CORRECTED_DROP else "flagged by §16.25, but the prompt states the name in words")
        L.append(f"| {tid} | {why} | {' / '.join('yes' if x else 'no' for x in v['BASE_IDE'])} | "
                 f"{' / '.join('yes' if x else 'no' for x in v['PRISM_GW_U'])} |")
    L += ["", "## By seed", "", "| seed | BASE resolved | PRISM resolved | only BASE | only PRISM |", "|---|---|---|---|---|"]
    L += [f"| {s} | {v['BASE_IDE']} / 72 | {v['PRISM_GW_U']} / 72 | {v['only_base']} | {v['only_prism']} |"
          for s, v in b["by_seed"].items()]
    for key, title in (("by_family", "By family"), ("by_set", "By task set")):
        L += ["", f"## {title}", "", "| group | tasks | BASE resolved | PRISM resolved | only BASE | only PRISM |",
              "|---|---|---|---|---|---|"]
        L += [f"| {g} | {v['tasks']} | {v['BASE_IDE']} / {v['pairs']} | {v['PRISM_GW_U']} / {v['pairs']} | "
              f"{v['only_base']} | {v['only_prism']} |" for g, v in b[key].items()]
    ends = sorted({k for a in ARMS for k in b["by_ending"][a]})
    L += ["", "## How runs ended (216 per arm)", "", "| ending | " + " | ".join(ARMS) + " |", "|---|---|---|"]
    L += [f"| {e} | " + " | ".join(str(b["by_ending"][a].get(e, 0)) for a in ARMS) + " |" for e in ends]
    L += ["| given up after 2 failed attempts | 0 | 0 |"]
    h = rep["behaviour"]
    keys = sorted({k for a in ARMS for k in h[a]} - {"runs"}, key=lambda k: (k.startswith("..."), k))
    L += ["", "## Behaviour (all 432 runs)", "", "| measure | " + " | ".join(ARMS) + " |", "|---|---|---|"]
    order = ["used semantic_search", "first semantic_search: target at #1", "first semantic_search: target in top 5",
             "wrong-function runs", "...target already shown before the first edit",
             "stalled (10+ lookups, 0 edits by turn 30)", "...of them resolved",
             "turn cap with every tracked place done", "...all hidden tests passing", "done blocks"]
    for k in order + [k for k in keys if k not in order]:
        L.append(f"| {k} | " + " | ".join(str(h[a].get(k, "–" if a == "BASE_IDE" and ('tracked' in k or 'hidden' in k
                                                                                     or 'done blocks' in k) else 0))
                                          for a in ARMS) + " |")
    ra = rep["reaudit"]
    L += ["", "## Check 4 re-audited with real gate turns; Check 5", "",
          f"Gate messages re-timed: {ra['retiming']['retimed']} in {len(ra['retiming']['runs_retimed'])} runs "
          f"(unmatched: {ra['retiming']['unmatched']}).", "",
          "| seed | Check 4 failing before | Check 4 failing after re-timing | Check 3 | Check 5 failing |",
          "|---|---|---|---|---|"]
    for s, v in ra["by_seed"].items():
        L.append(f"| {s} | {ra['check4_failing_before'][s] or 'none'} | {v['check4_failing'] or 'none'} | "
                 f"{'PASS' if v['check3_pass'] else 'FAIL'} | {[x['run'] for x in v['check5_failing']] or 'none'} |")
    return "\n".join(L) + "\n"


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    tasks, runs = load_runs()
    from harness.experiments.r4.noanchor.phase_b import smoke_tasks
    smoke1 = {t["id"] for t in smoke_tasks() if t["noanchor"]["family"] != "bugfix"}
    all_ids = set(tasks)
    rows = [test_row(runs, all_ids, "primary: all 72"),
            test_row(runs, {t for t in all_ids if tasks[t]["noanchor"]["set"] == "v2"}, "§16.18: the 45 new"),
            test_row(runs, all_ids - smoke1, "§16.18: 64 outside smoke 1"),
            test_row(runs, all_ids - set(S_FEASIBLE_DROP), "§16.25 S-feasible: 67"),
            test_row(runs, all_ids - set(S_BUDGET_DROP), "§16.25 S-budget: 66"),
            test_row(runs, all_ids - set(CORRECTED_DROP), "post hoc, audit corrected: 69"),
            test_row(runs, all_ids - set(CORRECTED_DROP) - {"v2-rename-13"}, "post hoc, audit corrected: 68")]
    merged = json.load(open(os.path.join(IN, "merge_report.json")))
    rep = {"merged_ref": merged.get("ref_commit") or "", "smoke1_refactor_tasks": sorted(smoke1), "tests": rows,
           "breakdowns": breakdowns(tasks, runs), "behaviour": behaviour(tasks, runs), "reaudit": reaudit(tasks, runs)}
    json.dump(rep, open(os.path.join(OUT, "analysis.json"), "w"), indent=1, default=str)
    json.dump(rep["reaudit"], open(os.path.join(OUT, "check4_reaudit.json"), "w"), indent=1, default=str)
    open(os.path.join(OUT, "ANALYSIS.md"), "w").write(markdown(rep))
    print(markdown(rep))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
