"""Per-run reconstruction for the retrospective investigation (read-only).

    python -B -m harness.experiments.r4.retrospective.run_features CLONES_DIR [--out FILE]

For each of the 192 runs, from its own artifacts only (the turn log `<run>.jsonl`, the score file, the final-state
record and patches, the frozen quality evaluator's `quality.json`), and the per-task discovery coverage
(`discovery_coverage.json`):
- the sequence: tools by turn; the first reference query about the target (`find_references` /
  `prism_find_references`); text searches for the name (`grep`, `prism_search`, `ast_search`, `run_shell` grep/rg);
  edits applied and failed; every `run_tests` call with its pass/fail counts and the failing test names it showed;
  every `done` with who decided it (accepted; the harness's done gate rejected it, with its reasons; PRISM's gateway
  blocked it) and the gateway's interventions;
- the final state, rebuilt in a scratch worktree (parent + recorded start and final patches, both tree hashes
  checked): for rename / signature / move, the derived check's per-file counts (`r4/derived_checks.measure`) and the
  files still holding uncounted-for places; for delete, the files still using the target's name by word, against the
  answer key's tree;
- where the remaining places are against what the arm's reference tool listed at the start (discovery_coverage):
  listed (discoverable, not repaired), or not listed (a discovery gap of the tool);
- the score (resolved, ending, derived check, fail-to-pass, pass-to-pass broken) and the quality evaluator's A2
  (regressions, test files not loading) and C/D findings.
Nothing is changed or re-scored: this only describes.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
BREADTH = os.path.join(ROOT, "harness", "experiments", "r4", "breadth")
OUT_DIR = os.path.join(ROOT, "reports", "r4", "retrospective_audit")
REF_TOOLS = ("find_references", "prism_find_references")
_COUNTS = re.compile(r"^(\S+): (\d+) passed, (\d+) failed, (\d+) skipped", re.M)


def _shard_dir(run_id):
    return os.path.dirname(glob.glob(os.path.join(ROOT, "reports", "r4", "breadth_shard*", run_id + ".score.json"))[0])


def quality(run_id: str) -> dict:
    for k in range(1, 9):
        q = json.load(open(os.path.join(ROOT, "reports", "r4", f"breadth_shard{k}_quality", "quality.json")))
        if run_id in q["runs"]:
            return q["runs"][run_id]
    raise KeyError(run_id)


def _q_cache():
    out = {}
    for k in range(1, 9):
        q = json.load(open(os.path.join(ROOT, "reports", "r4", f"breadth_shard{k}_quality", "quality.json")))
        out.update(q["runs"])
    return out


def transcript(run_id: str, name: str) -> dict:
    turns = [json.loads(x) for x in open(os.path.join(_shard_dir(run_id), run_id + ".jsonl"))]
    seq, tests, dones, edits_ok, edits_bad, ref_q, text_q, gw = [], [], [], [], [], [], [], []
    word = re.compile(rf"\b{re.escape(name)}\b")
    for t in turns:
        tool, args, head = t.get("tool"), t.get("args") or {}, t.get("output_head") or ""
        n = t.get("turn")
        seq.append(tool or "<no call>")
        for g in t.get("gateway") or []:
            gw.append({"turn": n, "type": g.get("type"), "pending_at": g.get("pending_at"), "outcome": g.get("outcome")})
        if tool in REF_TOOLS:
            ref_q.append({"turn": n, "tool": tool, "symbol": str(args.get("symbol"))[:120],
                          "about_target": bool(word.search(str(args.get("symbol")))), "head": head.splitlines()[0][:200]
                          if head else ""})
        elif tool in ("grep", "prism_search", "ast_search") or (tool == "run_shell" and re.search(
                r"\b(grep|rg)\b", str(args.get("command")))):
            q = str(args.get("pattern") or args.get("command") or "")
            if word.search(q) or name in q:
                text_q.append({"turn": n, "tool": tool, "query": q[:120]})
        elif tool == "edit_file":
            (edits_ok if head.startswith(("edited", "created")) else edits_bad).append(
                {"turn": n, "path": args.get("path"), "head": head[:160]})
        elif tool == "run_tests":
            files = {m.group(1): (int(m.group(2)), int(m.group(3))) for m in _COUNTS.finditer(head)}
            failing = re.findall(r"^- (\S+)", head, re.M)
            no_results = "produced no results" in head or "fails to load" in head
            tests.append({"turn": n, "passed": sum(v[0] for v in files.values()),
                          "failed": sum(v[1] for v in files.values()), "no_results": no_results,
                          "failing_shown": failing[:10], "head": head[:240]})
        elif tool == "done":
            gate = t.get("gate") or {}
            kind = ("accepted" if gate.get("accepted") else "gate_rejected" if gate else
                    "gateway_blocked" if any(g.get("type") == "block_done" for g in t.get("gateway") or [])
                    else "accepted" if head.strip() == "done" else "other")
            dones.append({"turn": n, "decision": kind, "message": head[:400],
                          "summary": str(args.get("summary"))[:300]})
    last_edit = max((e["turn"] for e in edits_ok), default=None)
    tests_after = [x for x in tests if last_edit is not None and x["turn"] > last_edit]
    return {"turns": len(turns), "tool_counts": {k: seq.count(k) for k in sorted(set(seq))},
            "reference_queries": ref_q, "first_reference_query_turn": next((r["turn"] for r in ref_q
                                                                           if r["about_target"]), None),
            "text_searches_for_name": len(text_q), "text_search_examples": text_q[:5],
            "edits_applied": len(edits_ok), "edits_failed": len(edits_bad), "last_edit_turn": last_edit,
            "edited_files": sorted({e["path"] for e in edits_ok if e["path"]}),
            "tests": tests, "tests_after_last_edit": len(tests_after),
            "last_test": tests[-1] if tests else None,
            "last_test_after_last_edit_clean": bool(tests_after) and tests_after[-1]["failed"] == 0
            and not tests_after[-1]["no_results"],
            "dones": dones, "gateway": gw}


def _grep_counts(work: str, name: str) -> dict[str, int]:
    r = subprocess.run(["git", "grep", "-cw", "-I", name, "--", "*.py"], cwd=work, capture_output=True, text=True)
    return {ln.rsplit(":", 1)[0]: int(ln.rsplit(":", 1)[1]) for ln in r.stdout.splitlines() if ":" in ln}


def final_places(task: dict, run_id: str, clones: str, name: str, gold_counts: dict | None) -> dict:
    """The final tree's remaining places, per file (derived check counts beyond the answer key's; delete: name uses
    beyond the answer key tree's)."""
    from harness.experiments.r4.derived_checks import check, measure
    from harness.experiments.r4.final_state import reconstruct
    d = _shard_dir(run_id)
    rec = json.load(open(os.path.join(d, "final_state", run_id + ".final.json")))
    work = tempfile.mkdtemp(prefix="retro_f_")
    shutil.rmtree(work)
    clone = os.path.join(clones, task["repo"])
    try:
        rc = reconstruct(clone, d, rec, work)
        out = {"reconstructed": rc["ok"]}
        ign = set((task.get("derived") or {}).get("ignore") or [])
        if task.get("derived"):
            m = measure(task["derived"], work)
            base = task["derived"].get("baseline") or {}
            rem = {}
            for k, c in m["counts"].items():
                extra = c - base.get(k, 0)
                if extra > 0:
                    f = k.split("|", 1)[0]
                    rem[f] = rem.get(f, 0) + extra
            out.update(remaining_by_file=rem, facts=m["facts"], check=check(task["derived"], work)["problems"])
        else:
            fin = _grep_counts(work, name)
            rem = {f: c - (gold_counts or {}).get(f, 0) for f, c in fin.items()
                   if c > (gold_counts or {}).get(f, 0) and f not in ign}
            out.update(remaining_by_file=rem)
        return out
    finally:
        subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)


def gold_tree_counts(task: dict, clones: str, name: str) -> dict[str, int]:
    """Word counts of the name per file in the answer key's tree (start state + answer key)."""
    from harness.experiments.r4.final_state import reconstruct
    rid = f"{task['id']}__BASELINE_LSP__401"
    d = _shard_dir(rid)
    rec = json.load(open(os.path.join(d, "final_state", rid + ".final.json")))
    work = tempfile.mkdtemp(prefix="retro_g_")
    shutil.rmtree(work)
    clone = os.path.join(clones, task["repo"])
    try:
        reconstruct(clone, d, dict(rec, final_patch=rec["start_patch"], final_tree=rec["start_tree"]), work)
        subprocess.run(["git", "apply", "--whitespace=nowarn", os.path.join(BREADTH, "gold", task["id"] + ".patch")],
                       cwd=work, check=True, capture_output=True)
        return _grep_counts(work, name)
    finally:
        subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    ap.add_argument("clones")
    ap.add_argument("--out", default=os.path.join(OUT_DIR, "run_features.json"))
    a = ap.parse_args(argv)
    tasks = {t["id"]: t for t in json.load(open(os.path.join(BREADTH, "tasks.json")))["tasks"]}
    cov = {c["task"]: c for c in json.load(open(os.path.join(OUT_DIR, "discovery_coverage.json")))}
    primary = {r["run"]: r for r in json.load(open(os.path.join(ROOT, "reports", "r4", "breadth_main_analysis",
                                                                "analysis.json")))["runs"]}
    qc = _q_cache()
    out = []
    for tid, task in sorted(tasks.items()):
        name = cov[tid]["name"]
        gold = None if task.get("derived") else gold_tree_counts(task, a.clones, name)
        for arm in ("BASELINE_LSP", "PRISM_GW_C"):
            for seed in (401, 402, 403):
                rid = f"{tid}__{arm}__{seed}"
                s = json.load(open(os.path.join(_shard_dir(rid), rid + ".score.json")))
                q = qc[rid]
                fp = final_places(task, rid, a.clones, name, gold)
                tr = transcript(rid, name)
                tool_files = {ln.split(":", 1)[0] for k in ("both", "lsp_only" if arm == "BASELINE_LSP" else
                                                            "prism_only") for ln in cov[tid]["class_lines"].get(k, [])}
                rem_files = sorted(fp.get("remaining_by_file", {}))
                a2 = q["checks"]["A2_regression"].get("metrics") or {}
                a1 = q["checks"]["A1_scored"].get("metrics") or {}
                out.append({
                    "run": rid, "task": tid, "family": task["family"], "repo": task["repo"], "arm": arm, "seed": seed,
                    "resolved": primary[rid]["resolved"], "ending": primary[rid]["ending"],
                    "score": {k: (s.get("score") or {}).get(k) for k in ("resolved", "fail_to_pass_passed",
                                                                         "pass_to_pass_broken", "target_absent")}
                    | {"derived_check": (s.get("score") or {}).get("derived_check")},
                    "a1": {k: a1.get(k) for k in ("fail_to_pass_passed", "pass_to_pass_broken", "derived_check_ok",
                                                  "derived_remaining", "target_absent")},
                    "a2": {k: a2.get(k) for k in ("regressions", "files_failing_to_run", "removed_or_renamed")},
                    "final": fp, "remaining_files": rem_files,
                    "remaining_files_listed_by_arm_tool": [f for f in rem_files if f in tool_files],
                    "remaining_files_not_listed_by_arm_tool": [f for f in rem_files if f not in tool_files],
                    "gateway_record": {k: (s.get("gateway") or {}).get(k) for k in ("places", "pending_at_end",
                                                                                   "by_type")} if arm != "BASELINE_LSP"
                    else None,
                    **tr})
                print(f"{rid:<40} res={out[-1]['resolved']!s:<5} rem={sum(fp.get('remaining_by_file', {}).values())}"
                      f" tests={len(tr['tests'])} dones={[d['decision'] for d in tr['dones']]}", flush=True)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(out, open(a.out, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
