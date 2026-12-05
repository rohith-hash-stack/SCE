"""Discovery coverage per task: which of the lines the answer key changes each arm's reference tool lists at the start.

    python -B -m harness.experiments.r4.retrospective.discovery_coverage CLONES_DIR [--out FILE]

Read-only. For each of the 32 tasks, the start state is rebuilt in a scratch worktree of a local clone (the task's
parent plus a BASELINE_LSP run's recorded start patch, checked against its recorded tree hash), then:
- **answer-key lines:** the start-side lines the answer key (`breadth/gold/<id>.patch`) removes or changes;
  *reference lines* are those containing the target's name (the places a reference search can find); the others are
  the answer key's non-reference edits (replacement code, re-exports' surroundings, new modules);
- **BASELINE_LSP's `find_references`:** `r3/lsp_tools.LspReferences(work).find_references("<file>:<line>")` at the
  target's definition, exactly the tool the arm had (jedi 0.19.2), its listed lines parsed;
- **PRISM_GW_C's places:** the gateway's `start_places` recorded in the PRISM_GW_C runs' score files (PRISM's graph at
  the start, as the gateway tracked it; identical across the 3 seeds, checked);
- **text:** `git grep -nw <name>` over the start tree's Python files (what a plain text search sees).
Each answer-key reference line is classed: listed by both tools, by one, or by neither (text-only, or not even text).
The tool's answer at the start is what the tool *could* show; whether an agent asked for it is the run-level analysis.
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
_ROW = re.compile(r"^([^\s:]+\.pyi?):(\d+):\d+")


def score(run_id: str) -> dict:
    return json.load(open(glob.glob(os.path.join(ROOT, "reports", "r4", "breadth_shard*", run_id + ".score.json"))[0]))


def final_rec(run_id: str) -> tuple[str, dict]:
    p = glob.glob(os.path.join(ROOT, "reports", "r4", "breadth_shard*", "final_state", run_id + ".final.json"))[0]
    return os.path.dirname(os.path.dirname(p)), json.load(open(p))


def gold_lines(task_id: str) -> dict[str, list[tuple[int, str]]]:
    """Start-side (old) line numbers the answer key removes or changes, with their text, per file."""
    out: dict[str, list[tuple[int, str]]] = {}
    f, old = None, 0
    for ln in open(os.path.join(BREADTH, "gold", task_id + ".patch"), encoding="utf8", errors="replace"):
        if ln.startswith("--- "):
            f = ln[6:].strip() if ln.startswith("--- a/") else None
        elif ln.startswith("@@"):
            old = int(re.match(r"@@ -(\d+)", ln).group(1))
        elif f and ln.startswith("-") and not ln.startswith("---"):
            out.setdefault(f, []).append((old, ln[1:].rstrip("\n")))
            old += 1
        elif f and ln.startswith(" "):
            old += 1
    return out


def target_of(task: dict) -> tuple[str, int, str]:
    """(file, definition line, the name the task is about)."""
    d = task.get("derived") or {}
    path = task["anchor"].split("::")[0] if task.get("anchor") else d.get("file")
    name = (d.get("old") or d.get("name") or (d.get("qualname") or "").rsplit(".", 1)[-1]
            or task["anchor"].split("::")[-1].rsplit(".", 1)[-1])
    return path, int(task["target_line"]), name


def coverage(task: dict, clones: str) -> dict:
    from harness.experiments.r3.lsp_tools import LspReferences
    from harness.experiments.r3.runner import snapshot_tree
    tid = task["id"]
    out_dir, rec = final_rec(f"{tid}__BASELINE_LSP__401")
    clone = os.path.join(clones, task["repo"])
    work = tempfile.mkdtemp(prefix="retro_")
    shutil.rmtree(work)
    try:
        subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, rec["parent"]], check=True,
                       capture_output=True)
        data = open(os.path.join(out_dir, "final_state", rec["start_patch"]["file"]), "rb").read()
        if data:
            subprocess.run(["git", "apply", "--binary", "--whitespace=nowarn", "-"], cwd=work, input=data, check=True,
                           capture_output=True)
        start_ok = snapshot_tree(work) == rec["start_tree"]
        path, line, name = target_of(task)
        try:
            lsp_text = LspReferences(work).find_references(f"{path}:{line}")
        except Exception as exc:
            lsp_text = f"error: {type(exc).__name__}: {exc}"
        lsp = {(m.group(1), int(m.group(2))) for m in map(_ROW.match, lsp_text.splitlines()) if m}
        txt = subprocess.run(["git", "grep", "-nw", "-I", name, "--", "*.py"], cwd=work, capture_output=True,
                             text=True).stdout.splitlines()
        text = {(t.split(":")[0], int(t.split(":")[1])) for t in txt if t.count(":") >= 2}
    finally:
        subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
    prism_sets = []
    for s in (401, 402, 403):
        gw = score(f"{tid}__PRISM_GW_C__{s}").get("gateway") or {}
        prism_sets.append({(p.rsplit(":", 1)[0], int(p.rsplit(":", 1)[1])) for p in gw.get("start_places") or []})
    prism = prism_sets[0]
    ignore = set((task.get("derived") or {}).get("ignore") or [])
    gl = {f: v for f, v in gold_lines(tid).items() if f not in ignore}
    ref_lines, other = [], []
    for f, rows in gl.items():
        for n, txt_ in rows:
            (ref_lines if re.search(rf"\b{re.escape(name)}\b", txt_) else other).append((f, n, txt_.strip()[:160]))
    classes = {}
    for f, n, t in ref_lines:
        k = (f, n)
        cls = ("both" if k in lsp and k in prism else "lsp_only" if k in lsp else "prism_only" if k in prism
               else "text_only" if k in text else "neither")
        classes.setdefault(cls, []).append(f"{f}:{n}: {t}")
    n_ref = len(ref_lines)
    return {"task": tid, "family": task["family"], "repo": task["repo"], "target": f"{path}:{line}", "name": name,
            "start_tree_ok": start_ok, "prism_places_same_across_seeds": all(p == prism for p in prism_sets),
            "lsp_answer_head": lsp_text.splitlines()[0][:200] if lsp_text else "",
            "lsp_listed": len(lsp), "prism_listed": len(prism), "text_hits": len(text),
            "answer_key_reference_lines": n_ref, "answer_key_other_changed_lines": len(other),
            "answer_key_files": sorted(gl),
            "recall_lsp": round(sum(1 for f, n, _ in ref_lines if (f, n) in lsp) / n_ref, 3) if n_ref else None,
            "recall_prism": round(sum(1 for f, n, _ in ref_lines if (f, n) in prism) / n_ref, 3) if n_ref else None,
            "recall_text": round(sum(1 for f, n, _ in ref_lines if (f, n) in text) / n_ref, 3) if n_ref else None,
            "lsp_extra_not_in_answer_key": len(lsp - {(f, n) for f, n, _ in ref_lines}),
            "prism_extra_not_in_answer_key": len(prism - {(f, n) for f, n, _ in ref_lines}),
            "classes": {k: len(v) for k, v in classes.items()}, "class_lines": classes,
            "answer_key_other_lines_sample": [f"{f}:{n}: {t}" for f, n, t in other[:8]]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    ap.add_argument("clones")
    ap.add_argument("--out", default=os.path.join(ROOT, "reports", "r4", "retrospective_audit",
                                                  "discovery_coverage.json"))
    a = ap.parse_args(argv)
    tasks = json.load(open(os.path.join(BREADTH, "tasks.json")))["tasks"]
    res = []
    for t in tasks:
        r = coverage(t, a.clones)
        print(f"{r['task']:<18} {r['family']:<14} ref-lines {r['answer_key_reference_lines']:>3}  recall lsp "
              f"{r['recall_lsp']}  prism {r['recall_prism']}  text {r['recall_text']}  {r['classes']}", flush=True)
        res.append(r)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(res, open(a.out, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
