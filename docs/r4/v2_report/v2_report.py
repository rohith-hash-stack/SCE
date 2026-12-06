"""V2 breadth re-run: the analysis behind docs/r4/V2_RUN_REPORT.md (read-only; no model, no run).

    python -B docs/r4/v2_report/v2_report.py SCE_DIR CLONES_DIR [--stage all|primary|attribution|loops] [--v1-check]

Inputs: the V2 results `reports/r4/v2_breadth_shard1..8/` (kaggle/r4_v2_breadth_cell.py) and the frozen V1 results
`reports/r4/breadth_shard1..8/` with V1's frozen analyses. Frozen analysis code is reused unchanged; only its input and
output paths are redirected here (module attributes patched in this process, files untouched):

1. **primary** - `harness/experiments/r4/breadth/main_analysis.py` on the V2 folders, with its frozen-input check set to
   the V2 cell's commit (6518539d) and configuration sha: resolution, endings, per-family, d_t. Output:
   `docs/r4/v2_report/main_analysis/`.
2. **attribution** - `retrospective/run_features.py` then `retrospective/attribution.py` on the V2 folders (the per-task
   discovery coverage is V1's: the start states are identical). Quality metrics are not read here (the V2 quality
   evaluation ran later, locally - quality_local.py - and is reported separately), so they are absent: they feed only the contributing cause `tool_use_failure` and descriptive fields, never the
   primary cause (checked by `--v1-check`, which re-derives V1's primary causes the same way and compares them with the
   frozen `failure_attribution.json`). Output: `docs/r4/v2_report/attribution/`.
3. **loops** - per run, from the turn logs (V1 and V2 alike):
   - wasted turn: a refused repeat (`loop_refused`) or a failed edit (output starting "error" / "the text to replace");
     wasted streak: consecutive wasted turns (THRASHING_VS_STALL_AUDIT.md);
   - a **looping run** has a longest wasted streak >= 5 (the audit's "wall");
   - **loop type** of a looping run, from its longest streak (LOOP_NODES_WITH_CODE.md), first that applies:
     C (broken file): the streak's file did not parse when the streak began (the last applied edit to it before the
       streak was flagged `edit_broke_syntax` / `edit_left_syntax_error`), or the streak's dominant call is a no-op edit
       (old = new);
     B (failing edit): the dominant call is `edit_file` / `edit_lines`;
     A (re-reading): the dominant call is a read (`read_file`, `prism_read`, `prism_read_code`);
     D (search): the dominant call is a search (`grep`, `prism_search`, `ast_search`, `run_shell`, `search_code`,
       `find_references`, `prism_find_references`);
     other: anything else;
   - refusal follow-up: for every refused turn, whether the next turn is the identical call (tool + arguments).
"""
from __future__ import annotations

import argparse
import collections
import glob as _glob
import json
import os
import statistics
import sys

SCE = None
V2_CODE = "6518539d443543fadc5f29716b86a0141149ffe7"
V2_CONFIG_SHA = "f5ebbe4d549d44909ec2177a49fb2b6e907502cb3e041c42c5adea67728af67a"   # kaggle/r4_v2_breadth_cell.py CONFIG
HERE = os.path.dirname(os.path.abspath(__file__))
ARMS = ("BASELINE_LSP", "PRISM_GW_C")
FAMILIES = ("rename_hidden", "signature", "move", "delete")
READS = ("read_file", "prism_read", "prism_read_code")
SEARCHES = ("grep", "prism_search", "ast_search", "run_shell", "search_code", "find_references", "prism_find_references")
EDITS = ("edit_file", "edit_lines")


def results_dirs(version: int) -> list[str]:
    pre = "breadth_shard" if version == 1 else "v2_breadth_shard"
    return [os.path.join(SCE, "reports", "r4", f"{pre}{k}") for k in range(1, 9)]


SYNTHESIZED_PROGRESS: dict = {}


def with_progress(d: str) -> str:
    """The results folder itself, or - when the cell stopped before writing progress.json (V2 shard 8, accepted by the
    user despite its failed health check) - a read-only view of it: a temporary folder of symlinks to its files plus a
    progress.json built from the shard's own environment.jsonl (the cell's code commit and configuration sha), so the
    frozen integrity check still verifies the run's provenance. The results folder is never written."""
    if os.path.exists(os.path.join(d, "progress.json")):
        return d
    import tempfile
    envs = [json.loads(ln) for ln in open(os.path.join(d, "environment.jsonl")) if ln.strip()]
    codes = {(e["config"]["code"], e["config_sha256"]) for e in envs}
    if len(codes) != 1:
        raise SystemExit(f"{d}: no progress.json and environment.jsonl is ambiguous: {codes}")
    code, sha = codes.pop()
    view = os.path.join(tempfile.mkdtemp(prefix="v2view_"), os.path.basename(d))
    os.makedirs(view)
    for name in os.listdir(d):
        os.symlink(os.path.join(d, name), os.path.join(view, name))
    prog = {"stage": os.path.basename(d), "code": code, "config_sha256": sha,
            "synthesized_from": "environment.jsonl (the cell stopped at its failed health check before progress.json)",
            "health_log": open(os.path.join(d, "health.log")).read().strip()}
    json.dump(prog, open(os.path.join(view, "progress.json"), "w"), indent=1)
    SYNTHESIZED_PROGRESS[os.path.basename(d)] = prog
    return view


class _Glob:
    """`glob` for the frozen retrospective modules, reading the V2 folders instead of V1's."""

    def __init__(self, version):
        self.version = version

    def glob(self, pattern, *a, **k):
        if self.version == 2:
            pattern = pattern.replace(os.sep + "breadth_shard*" + os.sep, os.sep + "v2_breadth_shard*" + os.sep)
        return _glob.glob(pattern, *a, **k)


# ------------------------------------------------------------------------------------------------ 1. primary
def primary(out_dir: str) -> dict:
    from harness.experiments.r4.breadth import main_analysis as M
    M.RESULTS = [with_progress(d) for d in results_dirs(2)]
    M.FROZEN = {**M.FROZEN, "code": V2_CODE, "config_sha256": V2_CONFIG_SHA}
    rc = M.main(["--out", out_dir])
    if rc:
        raise SystemExit(f"main_analysis on V2 exited {rc}")
    return json.load(open(os.path.join(out_dir, "analysis.json")))


# ------------------------------------------------------------------------------------------------ 2. attribution
_NO_QUALITY = {"checks": {"A1_scored": {}, "A2_regression": {}, "C_behaviour": {}}, "absent": True}


def attribution(version: int, clones: str, out_dir: str, analysis_json: str) -> dict:
    """V1's run_features + attribution, unchanged, on `version`'s folders; quality metrics absent (see above)."""
    from harness.experiments.r4.retrospective import attribution as A, discovery_coverage as DC, run_features as RF
    os.makedirs(out_dir, exist_ok=True)
    for m in (A, DC, RF):
        m.glob = _Glob(version)
    v1_audit = os.path.join(SCE, "reports", "r4", "retrospective_audit")
    analysis = json.load(open(analysis_json))
    RF._q_cache = lambda: collections.defaultdict(lambda: _NO_QUALITY)

    def rf_main():
        tasks = {t["id"]: t for t in json.load(open(os.path.join(RF.BREADTH, "tasks.json")))["tasks"]}
        cov = {c["task"]: c for c in json.load(open(os.path.join(v1_audit, "discovery_coverage.json")))}
        prim = {r["run"]: r for r in analysis["runs"]}
        out = []
        for tid, task in sorted(tasks.items()):
            name = cov[tid]["name"]
            gold = None if task.get("derived") else RF.gold_tree_counts(task, clones, name)
            for arm in ARMS:
                for seed in (401, 402, 403):
                    rid = f"{tid}__{arm}__{seed}"
                    s = json.load(open(os.path.join(RF._shard_dir(rid), rid + ".score.json")))
                    fp = RF.final_places(task, rid, clones, name, gold)
                    tr = RF.transcript(rid, name)
                    tool_files = {ln.split(":", 1)[0] for k in ("both", "lsp_only" if arm == "BASELINE_LSP" else
                                                                "prism_only") for ln in cov[tid]["class_lines"].get(k, [])}
                    rem = sorted(fp.get("remaining_by_file", {}))
                    out.append({"run": rid, "task": tid, "family": task["family"], "repo": task["repo"], "arm": arm,
                                "seed": seed, "resolved": prim[rid]["resolved"], "ending": prim[rid]["ending"],
                                "score": {k: (s.get("score") or {}).get(k) for k in
                                          ("resolved", "fail_to_pass_passed", "pass_to_pass_broken", "target_absent")}
                                | {"derived_check": (s.get("score") or {}).get("derived_check")},
                                "a1": {}, "a2": {}, "final": fp, "remaining_files": rem,
                                "remaining_files_listed_by_arm_tool": [f for f in rem if f in tool_files],
                                "remaining_files_not_listed_by_arm_tool": [f for f in rem if f not in tool_files],
                                "gateway_record": {k: (s.get("gateway") or {}).get(k) for k in
                                                   ("places", "pending_at_end", "by_type")}
                                if arm != "BASELINE_LSP" else None, **tr})
        return out

    feats = rf_main()
    json.dump(feats, open(os.path.join(out_dir, "run_features.json"), "w"), indent=1)
    A.OUT = out_dir
    _load = A.load
    A.load = lambda: (feats, {t["id"]: t for t in json.load(open(os.path.join(A.BREADTH, "tasks.json")))["tasks"]},
                      collections.defaultdict(lambda: _NO_QUALITY))
    try:
        A.main()
    finally:
        A.load = _load
    return json.load(open(os.path.join(out_dir, "failure_attribution.json")))


# ------------------------------------------------------------------------------------------------ 3. loops
def _key(t):
    return json.dumps([t.get("tool"), t.get("args")], sort_keys=True)


def _wasted(t):
    return bool(t.get("loop_refused")) or (t.get("tool") in EDITS and
                                          (t.get("output_head") or "").startswith(("error", "the text to replace")))


def _file(t):
    a = t.get("args") or {}
    if t.get("tool") in EDITS + ("read_file", "prism_read"):
        return a.get("path")
    if t.get("tool") == "prism_read_code":
        h = (t.get("output_head") or "").split(" (", 1)
        return h[0] if len(h) == 2 else None
    return None


def loop_record(turns: list[dict]) -> dict:
    streaks, cur = [], []
    for t in turns:
        if _wasted(t):
            cur.append(t)
        elif cur:
            streaks.append(cur)
            cur = []
    if cur:
        streaks.append(cur)
    longest = max(streaks, key=len) if streaks else []
    rec = {"wasted": sum(map(len, streaks)), "longest_streak": len(longest), "type": None}
    if len(longest) >= 5:
        dom_key, _ = collections.Counter(_key(t) for t in longest).most_common(1)[0]
        dom = next(t for t in longest if _key(t) == dom_key)
        tool, args = dom.get("tool"), dom.get("args") or {}
        f = _file(dom)
        broken = False
        if f:
            for t in turns:
                if t["turn"] >= longest[0]["turn"]:
                    break
                if t.get("tool") in EDITS and (t.get("args") or {}).get("path") == f and \
                        (t.get("output_head") or "").startswith(("edited", "created")):
                    broken = bool(t.get("edit_broke_syntax") or t.get("edit_left_syntax_error"))
        noop = tool == "edit_file" and args.get("old") == args.get("new")
        rec["type"] = ("C" if broken or noop else "B" if tool in EDITS else "A" if tool in READS
                       else "D" if tool in SEARCHES else "other")
        rec.update(dominant_tool=tool, dominant_file=f, streak_turns=[longest[0]["turn"], longest[-1]["turn"]])
    return rec


def loops(version: int, attrib_runs: dict) -> dict:
    runs, follow = [], collections.defaultdict(collections.Counter)
    for d in results_dirs(version):
        for p in sorted(_glob.glob(os.path.join(d, "*__*__4*.jsonl"))):
            rid = os.path.basename(p)[:-6]
            arm = rid.split("__")[1]
            T = [json.loads(x) for x in open(p) if x.strip()]
            score = json.load(open(p[:-6] + ".score.json"))
            fa = attrib_runs.get(rid, {})
            runs.append({"run": rid, "arm": arm, "family": fa.get("family"), "resolved": fa.get("resolved"),
                         "end": score.get("end"), "primary_cause": fa.get("primary_cause"), **loop_record(T)})
            for a, b in zip(T, T[1:]):
                if a.get("loop_refused"):
                    tool = a.get("tool")
                    same = _key(a) == _key(b)
                    for k in (arm, f"{arm}|{tool}"):
                        follow[k]["refusals"] += 1
                        follow[k]["same_next"] += same
    return {"runs": runs, "refusal_followup": {k: dict(v) for k, v in follow.items()}}


def summarise_loops(L: dict) -> dict:
    out = {}
    for arm in ARMS + ("all",):
        rs = [r for r in L["runs"] if arm in ("all", r["arm"])]
        looping = [r for r in rs if r["type"]]
        cap = [r for r in rs if r["end"] == "turn_cap" and not r["resolved"]]
        out[arm] = {"runs": len(rs), "looping_runs": len(looping),
                    "loop_types": dict(collections.Counter(r["type"] for r in looping)),
                    "longest_streak_looping": {"median": statistics.median([r["longest_streak"] for r in looping])
                                               if looping else None,
                                               "max": max((r["longest_streak"] for r in looping), default=None)},
                    "longest_streak_turn_cap_unresolved": {
                        "median": statistics.median([r["longest_streak"] for r in cap]) if cap else None,
                        "max": max((r["longest_streak"] for r in cap), default=None)},
                    "wasted_turns": sum(r["wasted"] for r in rs),
                    "turn_cap_unresolved": len(cap),
                    "turn_cap_unresolved_by_cause": dict(collections.Counter(r["primary_cause"] for r in cap)),
                    "unresolved_by_cause": dict(collections.Counter(r["primary_cause"] for r in rs
                                                                    if r["resolved"] is False))}
    return out


# ------------------------------------------------------------------------------------------------ main
def main(argv=None) -> int:
    global SCE
    ap = argparse.ArgumentParser()
    ap.add_argument("sce")
    ap.add_argument("clones")
    ap.add_argument("--stage", default="all", choices=("all", "primary", "attribution", "loops"))
    ap.add_argument("--v1-check", action="store_true",
                    help="re-derive V1's attribution with the quality metrics absent and compare primary causes")
    a = ap.parse_args(argv)
    SCE = os.path.abspath(a.sce)
    sys.path[:0] = [SCE, os.path.join(SCE, "src")]
    v1_attr = json.load(open(os.path.join(SCE, "reports/r4/retrospective_audit/failure_attribution.json")))
    if a.v1_check:
        got = attribution(1, a.clones, os.path.join(HERE, "v1_check"),
                          os.path.join(SCE, "reports/r4/breadth_main_analysis/analysis.json"))
        want = {r["run"]: r["primary_cause"] for r in v1_attr["runs"]}
        diff = {r["run"]: (want[r["run"]], r["primary_cause"]) for r in got["runs"] if want[r["run"]] != r["primary_cause"]}
        json.dump({"runs": len(want), "primary_cause_differences": diff}, open(os.path.join(HERE, "v1_check.json"), "w"),
                  indent=1)
        print(f"V1 check: {len(diff)} primary-cause differences of {len(want)}")
        return 1 if diff else 0
    out = {}
    if a.stage in ("all", "primary"):
        out["primary"] = primary(os.path.join(HERE, "main_analysis"))
        json.dump(SYNTHESIZED_PROGRESS, open(os.path.join(HERE, "main_analysis", "synthesized_progress.json"), "w"),
                  indent=1)
    if a.stage in ("all", "attribution"):
        out["attribution"] = attribution(2, a.clones, os.path.join(HERE, "attribution"),
                                         os.path.join(HERE, "main_analysis", "analysis.json"))
    if a.stage in ("all", "loops"):
        v2_attr = json.load(open(os.path.join(HERE, "attribution", "failure_attribution.json")))
        l1 = loops(1, {r["run"]: r for r in v1_attr["runs"]})
        l2 = loops(2, {r["run"]: r for r in v2_attr["runs"]})
        json.dump({"v1": {"summary": summarise_loops(l1), **l1}, "v2": {"summary": summarise_loops(l2), **l2}},
                  open(os.path.join(HERE, "loops.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
