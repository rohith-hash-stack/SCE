"""Phase B v2 (NO_ANCHOR_DESIGN.md §16.12): the CPU environment check of the 125 bug-fix tasks, before any GPU sweep.

The bug-fix v2 pool was mined and gated in a local container that happens to have Rust; no bug-fix task had run on
Kaggle before the smoke test, where pendulum (a maturin build) failed. This builds every bug-fix start state exactly as
`phase_b.run` builds it (a detached worktree of the clone at the parent; the start patch, empty for bug-fix tasks; the
after-index patch), runs the task's test environment set-up (r3's `make_env`, as a run does), and then each visible
test file once: the pass-to-pass tests the done gate expects (`visible_start_pass`) must pass at the start, or the
gate would reject every `done`.

    python -m harness.experiments.r4.noanchor.env_check TASK_ID --clone CLONE --cache CACHE --out rows.jsonl
    python -m harness.experiments.r4.noanchor.env_check --report rows.jsonl     (env_check.json, ENV_CHECK.md)
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time


def _du_mb(path: str) -> float | None:
    if not os.path.exists(path):
        return None
    r = subprocess.run(["du", "-sm", path], capture_output=True, text=True)
    try:
        return float(r.stdout.split()[0])
    except (IndexError, ValueError):
        return None


def check(task: dict, clone: str, cache: str, run_tests: bool = True, env_factory=None,
          expected_dir: str | None = None) -> dict:
    """`expected_dir` (Phase B v2, §16.13): also write `<task id>.json`, the expected-test filter a Phase B run reads
    (`phase_b.run(expected_dir=...)`), computed here once per task for both arms."""
    from harness.experiments.r3.runner import apply_patch, id_status
    from harness.experiments.r3.shared_tools import make_env
    from harness.experiments.r4.noanchor.phase_b import prepare, start_expected
    task = prepare(task, clone)
    scratch = tempfile.mkdtemp(prefix="envchk_")
    work = os.path.join(scratch, "work")
    rec = {"id": task["id"], "repo": task["repo"], "parent": task["parent"]}
    t0 = time.time()
    try:
        subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, task["parent"]], check=True,
                       capture_output=True, text=True)
        apply_patch(work, task.get("start_patch"))
        apply_patch(work, task.get("after_index_patch"))
        env = (env_factory or make_env)(clone, task["parent"], work, cache)
        t1 = time.time()
        try:
            env.setup()
            rec["setup_ok"] = True
        except Exception as exc:                          # noqa: BLE001 - the record says why
            rec.update(setup_ok=False, setup_error=f"{type(exc).__name__}: {exc}"[-1500:])
        rec["setup_seconds"] = round(time.time() - t1, 1)
        d = getattr(env, "d", {}) or {}
        rec.update(python=getattr(env, "python_version", None), strategy=getattr(env, "strategy", None),
                   no_extensions=getattr(env, "no_extensions", None), python_spec=d.get("python_spec"),
                   venv_mb=_du_mb(os.path.join(work, ".r3-venv")))
        if rec["setup_ok"] and run_tests:
            files, expected = [], task.get("visible_start_pass") or {}
            t2 = time.time()
            for f in task.get("visible_tests") or []:
                r = env.run_test(f)
                ids = expected.get(f, [])
                st = [id_status(r.get("tests") or {}, i, work) for i in ids]
                files.append({"file": f, "parsed": bool(r.get("parsed")), "passed": r.get("passed"),
                              "failed": r.get("failed"), "expected": len(ids),
                              "expected_passing": sum(s == "passed" for s in st),
                              "expected_not_passing": [i for i, s in zip(ids, st) if s != "passed"][:10],
                              "timeout": r.get("timeout")})
            rec["tests_seconds"] = round(time.time() - t2, 1)
            rec["visible_files"] = files
            rec["visible_ok_unfiltered"] = all(x["parsed"] and x["expected_passing"] == x["expected"] for x in files)
            filt = start_expected(task, env, work)          # the v2 filter (§16.13): the gate's expected tests
            rec["expected_filter"] = {k: filt[k] for k in ("before", "after", "dropped")}
            present_failing = [d for d in filt["dropped"] if d["status"] != "missing"]
            rec["dropped_missing"] = sum(d["status"] == "missing" for d in filt["dropped"])
            rec["dropped_present_failing"] = present_failing
            rec["visible_ok"] = all(x["parsed"] for x in filt["files"]) and not present_failing
            if expected_dir:
                os.makedirs(expected_dir, exist_ok=True)
                with open(os.path.join(expected_dir, task["id"] + ".json"), "w") as fh:
                    json.dump({**filt, "python": rec.get("python")}, fh, indent=1)
        rec["ok"] = bool(rec.get("setup_ok")) and rec.get("visible_ok", not run_tests)
    except Exception as exc:                              # noqa: BLE001
        rec.update(ok=False, error=f"{type(exc).__name__}: {exc}"[-1500:])
    finally:
        rec["seconds"] = round(time.time() - t0, 1)
        subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
        subprocess.run(["git", "-C", clone, "worktree", "prune"], capture_output=True)
        shutil.rmtree(scratch, ignore_errors=True)
    return rec


def report(rows_path: str, out_dir: str, extra: dict | None = None) -> dict:
    rows = {}
    for x in open(rows_path):
        r = json.loads(x)
        rows[r["id"]] = r                                  # a later attempt replaces an earlier one
    rows = list(rows.values())
    per_repo = collections.defaultdict(lambda: {"tasks": 0, "ok": 0, "setup_failed": 0, "visible_failed": 0,
                                                "dropped_missing": 0, "setup_seconds": [], "venv_mb": []})
    for r in rows:
        p = per_repo[r["repo"]]
        p["tasks"] += 1
        p["ok"] += bool(r.get("ok"))
        p["setup_failed"] += not r.get("setup_ok")
        p["visible_failed"] += bool(r.get("setup_ok")) and not r.get("visible_ok", True)
        p["dropped_missing"] += r.get("dropped_missing") or 0
        if r.get("setup_seconds") is not None:
            p["setup_seconds"].append(r["setup_seconds"])
        if r.get("venv_mb") is not None:
            p["venv_mb"].append(r["venv_mb"])
    summary = {}
    for repo, p in sorted(per_repo.items()):
        s, v = p.pop("setup_seconds"), p.pop("venv_mb")
        summary[repo] = {**p, "setup_seconds_median": sorted(s)[len(s) // 2] if s else None,
                         "setup_seconds_max": max(s) if s else None, "venv_mb_median": sorted(v)[len(v) // 2] if v else None,
                         "venv_mb_max": max(v) if v else None}
    rep = {"tasks": len(rows), "ok": sum(bool(r.get("ok")) for r in rows), "per_repo": summary,
           "failures": [{k: r.get(k) for k in ("id", "setup_ok", "setup_error", "error", "visible_ok", "python",
                                               "strategy", "dropped_present_failing")}
                        | {"visible_files": [f for f in r.get("visible_files", []) if not f["parsed"]]}
                        for r in rows if not r.get("ok")], **(extra or {})}
    rep["pass"] = rep["ok"] == rep["tasks"]
    with open(os.path.join(out_dir, "env_check.json"), "w") as fh:
        json.dump(rep, fh, indent=1)
    L = [f"# Phase B CPU environment check: {rep['ok']} / {rep['tasks']} bug-fix tasks ready "
         f"(**{'PASS' if rep['pass'] else 'FAIL'}**)", "",
         "| Repository | Tasks | Ready | Set-up failed | Expected tests failing at the start | Expected tests absent at the "
         "start (dropped) | Set-up s (median / max) | venv MB (median / max) |", "|---|---|---|---|---|---|---|---|"]
    for repo, p in summary.items():
        L.append(f"| {repo} | {p['tasks']} | {p['ok']} | {p['setup_failed']} | {p['visible_failed']} | "
                 f"{p['dropped_missing']} | "
                 f"{p['setup_seconds_median']} / {p['setup_seconds_max']} | {p['venv_mb_median']} / {p['venv_mb_max']} |")
    if extra:
        L += ["", "```", json.dumps(extra, indent=1), "```"]
    if rep["failures"]:
        L += ["", "## Failures", ""] + [f"- `{f['id']}`: " + (f.get("setup_error") or f.get("error") or json.dumps(
            {"present_failing": f.get("dropped_present_failing"), "unparsed": f["visible_files"]})[:600])[-600:]
            for f in rep["failures"]]
    dropped = [(r["id"], d) for r in rows for d in (r.get("expected_filter") or {}).get("dropped", [])]
    if dropped:
        L += ["", "## Expected tests dropped by the v2 filter (absent at the start, or failing here)", ""]
        L += [f"- `{i}` {d['status']}: `{d['file']}::{d['id']}`" for i, d in dropped]
    with open(os.path.join(out_dir, "ENV_CHECK.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    return rep


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    p.add_argument("task", nargs="?")
    p.add_argument("--clone")
    p.add_argument("--cache")
    p.add_argument("--out", help="rows.jsonl (one line appended per task)")
    p.add_argument("--no-tests", action="store_true")
    p.add_argument("--expected-dir", help="also write <task id>.json: the expected-test filter for Phase B v2 runs")
    p.add_argument("--report", help="rows.jsonl: write env_check.json and ENV_CHECK.md next to it")
    a = p.parse_args(argv)
    if a.report:
        rep = report(a.report, os.path.dirname(os.path.abspath(a.report)))
        print(json.dumps({k: rep[k] for k in ("tasks", "ok", "pass")}))
        return 0 if rep["pass"] else 8
    from harness.experiments.r4.noanchor.phase_b import phase_b_tasks
    task = json.load(open(a.task)) if a.task.endswith(".json") else \
        next(t for t in phase_b_tasks() if t["id"] == a.task)       # a task record (the v2 sweep's 72) or a v1 id
    rec = check(task, os.path.abspath(a.clone), a.cache, run_tests=not a.no_tests, expected_dir=a.expected_dir)
    with open(a.out, "a") as fh:
        fh.write(json.dumps(rec) + "\n")
    print(json.dumps({k: rec.get(k) for k in ("id", "ok", "setup_ok", "visible_ok", "seconds")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
