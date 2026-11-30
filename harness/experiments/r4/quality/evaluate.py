"""The isolated quality evaluation of a results folder (`breadth/QUALITY.md`).

    python -B -m harness.experiments.r4.quality.evaluate RESULTS_DIR TASKS.json OUT_DIR NAME=CLONE ... \
        --cache DIR --gold GOLD_DIR [--tool-python PY] [--max-files 12] [--no-tests] [--mypy] [--deadline SECS]

**Isolation.** It reads RESULTS_DIR and writes only OUT_DIR (refused if inside RESULTS_DIR); the states are rebuilt
in temporary worktrees of the clones. Every input file's sha256 is taken before and after, and the two lists are
compared and recorded (`inputs_unchanged`). No agent is run, no score file, transcript or classification is read for
anything but evidence, and nothing it writes is read by the scorer, `counting.py` or the reports.

**Failing independently.** Every check of every run is wrapped: its `status` is `ok`, `missing_artifact`, `error`,
`skipped` or `not_applicable`, with the reason. Missing evidence is never counted as no findings: the per-arm counts
cover only the runs where the check's status is `ok`, and the coverage table says how many that is. The process
exits 0 unless its arguments are invalid, so a failed evaluation never fails the step that called it.

**Fairness.** Both arms of a task are evaluated against the same START state, the same reference (GOLD), the same
test files and the same tools and rules. The checks never receive the arm: each run is passed to them without it,
in an order fixed by a hash of its id, and labelled afterwards. The gateway's interventions (PRISM_GW_C only) are
reported apart, as context, never as findings.

Outputs: `quality.json` (everything), `findings.jsonl` (one finding per line: task, arm, seed, run, dimension, check,
rule, file, line, severity, status, evidence), `coverage.json`, `summary.md`.
"""
# ruff: noqa: B023 (every check closure is called within the loop iteration that defines it)
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback

from harness.experiments.r4.quality import functional, static, transcript

FORMAT = 1
DIMENSIONS = ("A_functional", "A_scope", "B_static", "B_security", "C_behaviour", "D_response")
SEVERITIES = ("high", "medium", "low", "info")
#: the harness modules the evaluator runs: the runner's tree snapshot and environment builders (A2 builds each task's
#: environment exactly as the runner does); part of the freeze
DEPENDENCIES = ("runner.py", "shared_tools.py", "pybuild.py", "jsbuild.py")


def _sha(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def digests(root: str) -> dict[str, str]:
    out = {}
    for dp, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(dp, f)
            out[os.path.relpath(p, root)] = _sha(p)
    return out


def _out(cmd, cwd=None) -> str | None:
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=120)
        return (r.stdout or r.stderr).strip().splitlines()[0] if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, IndexError):
        return None


def versions(tool_py: str) -> dict:
    here = os.path.dirname(os.path.abspath(__file__))
    src = {os.path.basename(p): _sha(p) for p in sorted(glob.glob(os.path.join(here, "*.py")))}
    r3 = os.path.join(os.path.dirname(os.path.dirname(here)), "r3")
    deps = {f"r3/{n}": _sha(os.path.join(r3, n)) for n in DEPENDENCIES if os.path.exists(os.path.join(r3, n))}
    lock = os.path.join(here, "requirements.lock")
    return {"evaluator_format": FORMAT,
            "evaluator_commit": _out(["git", "rev-parse", "HEAD"], cwd=here),
            "evaluator_tree": _out(["git", "rev-parse", "HEAD:harness/experiments/r4/quality"], cwd=here),
            "evaluator_sources_sha256": src, "harness_dependencies_sha256": deps,
            "requirements_lock_sha256": _sha(lock) if os.path.exists(lock) else None,
            "python": sys.version.split()[0], "tool_python": tool_py,
            "tool_python_version": _out([tool_py, "-c", "import sys; print(sys.version.split()[0])"]),
            "ruff": _out([tool_py, "-m", "ruff", "--version"]), "bandit": _out([tool_py, "-m", "bandit", "--version"]),
            "radon": _out([tool_py, "-m", "radon", "--version"]), "mypy": _out([tool_py, "-m", "mypy", "--version"]),
            "uv": _out(["uv", "--version"]), "git": _out(["git", "--version"]),
            "platform": platform.platform(), "machine": platform.machine(), "cpus": os.cpu_count(),
            "rules": {"ruff": static.RUFF_RULES, "bandit_skip_in_tests": ["B101"]}}


def _git(args, cwd, data=None, check=True):
    return subprocess.run(["git", *args], cwd=cwd, input=data, capture_output=True, check=check)


class States:
    """One task's worktree, moved between START, GOLD and each run's FINAL; every state's tree is checked."""

    def __init__(self, clone: str, parent: str, start_patch: bytes, tmp: str):
        self.clone, self.parent, self.start_patch = clone, parent, start_patch
        self.work = os.path.join(tmp, "w")
        _git(["-C", clone, "worktree", "add", "-q", "--detach", self.work, parent], cwd=clone)

    def to(self, *patches: bytes) -> str:
        from harness.experiments.r3.runner import snapshot_tree
        _git(["reset", "-q", "--hard", self.parent], cwd=self.work)
        _git(["clean", "-fdq", "-e", ".r3-venv", "-e", ".r3-*"], cwd=self.work)
        for p in (self.start_patch, *patches):
            if p:
                _git(["apply", "--binary", "--whitespace=nowarn", "-"], cwd=self.work, data=p)
        return snapshot_tree(self.work)

    def copy(self, files: list[str], dest: str) -> list[str]:
        got = []
        for f in files:
            src = os.path.join(self.work, f)
            if os.path.isfile(src):
                os.makedirs(os.path.dirname(os.path.join(dest, f)), exist_ok=True)
                shutil.copy2(src, os.path.join(dest, f))
                got.append(f)
        return got

    def close(self):
        _git(["-C", self.clone, "worktree", "remove", "--force", self.work], cwd=self.clone, check=False)
        _git(["-C", self.clone, "worktree", "prune"], cwd=self.clone, check=False)


def _check(res: dict, name: str, fn, *args):
    """Run one check; record its status, time and result; never raise."""
    t = time.time()
    try:
        metrics, findings = fn(*args)
        res[name] = {"status": "ok", "metrics": metrics, "findings": findings}
    except _Missing as exc:
        res[name] = {"status": "missing_artifact", "reason": str(exc)}
    except _Skip as exc:
        res[name] = {"status": "skipped", "reason": str(exc)}
    except Exception as exc:
        res[name] = {"status": "error", "reason": f"{type(exc).__name__}: {exc}"[:1500],
                     "trace": traceback.format_exc()[-1500:]}
    res[name]["seconds"] = round(time.time() - t, 1)


class _Missing(Exception):
    pass


class _Skip(Exception):
    pass


def load_run(results: str, rid: str) -> dict:
    """The run's artifacts, each None if absent or unreadable (listed in `artifacts`)."""
    fs = os.path.join(results, "final_state")
    paths = {"score": f"{rid}.score.json", "transcript": f"{rid}.jsonl",
             "final_record": f"final_state/{rid}.final.json", "env_record": f"final_state/{rid}.env.json",
             "record_error": f"final_state/{rid}.error.json"}
    run = {"id": rid, "artifacts": {}}
    for k, rel in paths.items():
        p = os.path.join(results, rel)
        try:
            if k == "transcript":
                run[k] = [json.loads(x) for x in open(p)] if os.path.exists(p) else None
            else:
                run[k] = json.load(open(p)) if os.path.exists(p) else None
            run["artifacts"][k] = "present" if run[k] is not None else "absent"
        except (OSError, ValueError) as exc:
            run[k] = None
            run["artifacts"][k] = f"unreadable: {exc}"[:200]
    rec = run["final_record"]
    need = ("parent", "start_tree", "final_tree", "final_files", "start_patch", "final_patch")
    if rec is not None and not (isinstance(rec, dict) and all(k in rec for k in need)
                                and all(isinstance(rec[k], dict) and "file" in rec[k] and "sha256" in rec[k]
                                        for k in ("start_patch", "final_patch"))):
        run["final_record"] = rec = None
        run["artifacts"]["final_record"] = "malformed"
    for kind in ("start", "final"):
        run[f"{kind}_patch"] = None
        if rec:
            p = os.path.join(fs, rec[f"{kind}_patch"]["file"])
            if os.path.exists(p):
                data = open(p, "rb").read()
                ok = hashlib.sha256(data).hexdigest() == rec[f"{kind}_patch"]["sha256"]
                run[f"{kind}_patch"] = data if ok else None
                run["artifacts"][f"{kind}_patch"] = "present" if ok else "sha256 mismatch"
            else:
                run["artifacts"][f"{kind}_patch"] = "absent"
        else:
            run["artifacts"][f"{kind}_patch"] = "absent (no final record)"
    run["artifact_state"], run["artifact_state_reason"] = artifact_state(run)
    return run


def artifact_state(run: dict) -> tuple[str, str]:
    """`missing` (no score file, transcript or final-state record), `failed` (the run's outcome is `error`, or its
    final-state recording failed: `final_state/<run>.error.json`), `complete` (score file, transcript, final-state
    record, both patches with their recorded sha256, environment record), or `incomplete` (anything else); with the
    reason."""
    a = run["artifacts"]
    if all(a.get(k) != "present" for k in ("score", "transcript", "final_record")):
        return "missing", "no score file, transcript or final-state record"
    if (run.get("score") or {}).get("outcome") == "error":
        return "failed", "the run's outcome is error (the model call failed inside the loop)"
    if a.get("record_error") == "present":
        return "failed", "the final-state recording failed (final_state/<run>.error.json)"
    lacking = [k for k in ("score", "transcript", "final_record", "start_patch", "final_patch", "env_record")
               if a.get(k) != "present"]
    if lacking:
        return "incomplete", ", ".join(f"{k}: {a.get(k, 'absent')}" for k in lacking)
    return "complete", ""


def _need(run, *keys):
    for k in keys:
        if run.get(k) is None:
            raise _Missing(f"{k}: {run['artifacts'].get(k, 'absent')}")


def _static_pair(tool_py, start_dir, final_dir, files_start, files_final, which):
    fns = {"ruff": static.ruff, "bandit": static.bandit}
    b, a = [], []
    for t in which:
        b += fns[t](tool_py, start_dir, files_start)
        a += fns[t](tool_py, final_dir, files_final)
    new, matched = static.new_findings(b, a)
    return new, matched, len(b), len(a)


def evaluate(results, tasks_path, out, clones, cache, gold_dir, tool_py, max_files, tests, mypy, deadline,
             shard=None, freeze_record=None):
    t0 = time.time()
    results, out = os.path.abspath(results), os.path.abspath(out)
    if out == results or out.startswith(results + os.sep):
        raise SystemExit("OUT_DIR must not be inside RESULTS_DIR")
    os.makedirs(out, exist_ok=True)
    before = digests(results)
    doc = json.load(open(tasks_path))
    tasks = {t["id"]: t for t in doc["tasks"]}
    if shard is not None and str(shard) not in doc["shards"]:
        raise SystemExit(f"shard {shard} is not in the task file's shards {sorted(doc['shards'])}")
    shards = [doc["shards"][str(shard)]] if shard is not None else list(doc["shards"].values())
    planned = sorted({(tid, seed, arm) for sh in shards for tid, seed, arm in sh})
    vers = versions(tool_py)
    freeze = freeze_check(vers, freeze_record) if freeze_record else {"status": "not checked"}
    per_run: dict[str, dict] = {}
    task_info: dict[str, dict] = {}
    by_task: dict[str, list] = {}
    for tid, seed, arm in planned:
        by_task.setdefault(tid, []).append((f"{tid}__{arm}__{seed}", arm, seed))
    for tid in sorted(by_task):
        task = tasks[tid]
        # blinded: each run's checks see only an opaque id, in an order fixed by its hash
        runs = sorted(by_task[tid], key=lambda x: hashlib.sha256(x[0].encode()).hexdigest())
        loaded = {rid: load_run(results, rid) for rid, _, _ in runs}
        for rid, arm, seed in runs:
            per_run[rid] = {"run": rid, "task": tid, "arm": arm, "seed": seed, "artifacts": loaded[rid]["artifacts"],
                            "artifact_state": loaded[rid]["artifact_state"],
                            "artifact_state_reason": loaded[rid]["artifact_state_reason"], "checks": {}}
        gold_path = os.path.join(gold_dir, f"{tid}.patch") if gold_dir else None
        gold = open(gold_path, "rb").read() if gold_path and os.path.exists(gold_path) else None
        gold_files = sorted({x.decode() for x in re.findall(rb"^diff --git a/(\S+) b/", gold or b"", re.M)})
        ti = task_info[tid] = {"gold": "present" if gold else "absent", "gold_files": gold_files}
        # transcript-only checks (C, D) and the scored result (A1): no rebuilt state needed
        for rid, _, _ in runs:
            run, res = loaded[rid], per_run[rid]["checks"]
            ff = (run.get("final_record") or {}).get("final_files")
            fp = (run.get("final_patch") or b"").decode("utf8", "replace")

            def a1(run=run):
                _need(run, "score")
                return functional.scored(run["score"])

            def c(run=run, ff=ff, fp=fp):
                _need(run, "transcript", "score", "final_record", "final_patch")
                return transcript.behaviour(run["transcript"], run["score"], ff, fp)

            def d(run=run, ff=ff):
                _need(run, "transcript", "score", "final_record")
                return transcript.response(run["transcript"], run["score"], ff)
            _check(res, "A1_scored", a1)
            _check(res, "C_behaviour", c)
            _check(res, "D_response", d)
            sc = run.get("score") or {}
            per_run[rid]["gateway_context"] = {k: (sc.get("gateway") or {}).get(k) for k in
                                               ("by_type", "prevented_tool_calls", "prevented_edits", "pending_at_end")
                                               } if sc.get("gateway") else None
        # the rebuilt states: A2, A3, B
        recs = {rid: loaded[rid]["final_record"] for rid, _, _ in runs if loaded[rid].get("final_record")
                and loaded[rid].get("final_patch") is not None and loaded[rid].get("start_patch") is not None}
        clone = clones.get(task["repo"])
        state_err = None
        if not recs:
            state_err = ("missing_artifact", "no run of this task has a complete final-state record")
        elif clone is None:
            state_err = ("missing_artifact", f"no clone of {task['repo']}")
        elif len({loaded[r]["start_patch"] for r in recs}) != 1:
            state_err = ("error", "the runs' start patches differ")
        elif time.time() - t0 > deadline:
            state_err = ("skipped", "deadline")
        tmp = tempfile.mkdtemp(prefix="quality_")
        st = None
        try:
            if state_err is None:
                tt = time.time()
                first = next(iter(recs))
                st = States(clone, task["parent"], loaded[first]["start_patch"], tmp)
                start_tree = st.to()
                if start_tree != recs[first]["start_tree"]:
                    state_err = ("error", f"rebuilt START tree {start_tree} is not the recorded one")
                ti["start_tree_ok"] = state_err is None
                changed_all = set(gold_files) | {f for r in recs.values() for f in r["final_files"]}
                py_all = sorted(f for f in changed_all if f.endswith(".py"))
                sdir = os.path.join(tmp, "start")
                st.copy(py_all, sdir)
                env = None
                if state_err is None and (tests or mypy):
                    from harness.experiments.r3.shared_tools import make_env
                    te = time.time()
                    try:
                        env = make_env(clone, task["parent"], st.work, cache)
                        env.setup()
                        ti["env"] = {"status": "ok", "seconds": round(time.time() - te, 1)}
                        raw = subprocess.run(["uv", "pip", "freeze", "-p", env.py], capture_output=True, text=True)
                        frz = "\n".join(ln for ln in raw.stdout.splitlines() if not ln.startswith("-e "))
                        ti["env"]["freeze_sha256"] = hashlib.sha256(frz.encode()).hexdigest() \
                            if raw.returncode == 0 else None
                    except Exception as exc:
                        env = None
                        ti["env"] = {"status": "error", "reason": f"{type(exc).__name__}: {exc}"[:800],
                                     "seconds": round(time.time() - te, 1)}
                    st.to()
                sel = None
                start_runs = gold_run = None
                if env is not None and tests:
                    all_tests = env.test_files()
                    sel = functional.select_tests(st.work, all_tests, task, changed_all, max_files)
                    ti["tests"] = sel
                    start_runs = [functional.run_files(env, sel["selected"], st.work) for _ in range(2)]
                    ti["start_test_runs"] = [{f: len(v["tests"]) for f, v in r.items()} for r in start_runs]
                mypy_start = None
                if env is not None and mypy:
                    try:
                        mypy_start = static.mypy(tool_py, env.py, st.work,
                                                 [f for f in py_all if os.path.exists(os.path.join(st.work, f))])
                    except Exception as exc:
                        ti["mypy_start_error"] = f"{type(exc).__name__}: {exc}"[:600]
                gdir = os.path.join(tmp, "gold")
                gold_static = None
                if gold is not None and state_err is None:
                    try:
                        gtree = st.to(gold)
                        ti["gold_tree"] = gtree
                        gfiles = st.copy([f for f in gold_files if f.endswith(".py")], gdir)
                        sfiles = [f for f in gold_files if f.endswith(".py") and os.path.exists(os.path.join(sdir, f))]
                        gold_static = {"ruff_bandit": _static_pair(tool_py, sdir, gdir, sfiles, gfiles,
                                                                   ("ruff", "bandit"))}
                        if start_runs is not None:
                            gold_run = functional.run_files(env, sel["selected"], st.work)
                        ti["gold_status"] = "ok"
                    except Exception as exc:
                        ti["gold_status"] = f"error: {type(exc).__name__}: {exc}"[:600]
                if gold_static:
                    new = gold_static["ruff_bandit"][0]
                    ti["gold_new_static"] = [{k: x.get(k) for k in ("tool", "rule", "file", "line", "severity",
                                                                     "message")} for x in new]
                ti["state_seconds"] = round(time.time() - tt, 1)
            for rid, _, _ in runs:
                res = per_run[rid]["checks"]
                rec = recs.get(rid)
                if state_err is not None or rec is None:
                    status, why = state_err or ("missing_artifact", "final-state record or patches: "
                                                + ", ".join(f"{k} {v}" for k, v in loaded[rid]["artifacts"].items()
                                                            if k in ("final_record", "start_patch", "final_patch")))
                    for name in ("A2_regression", "A3_scope", "B_static", "B_security", "B_complexity"):
                        res[name] = {"status": status, "reason": why, "seconds": 0.0}
                    if rec is not None and status != "skipped":
                        ff = rec["final_files"]
                        _check(res, "A3_scope", functional.scope,
                               loaded[rid]["final_patch"].decode("utf8", "replace"), ff, gold_files)
                    continue
                if time.time() - t0 > deadline:
                    for name in ("A2_regression", "A3_scope", "B_static", "B_security", "B_complexity"):
                        res[name] = {"status": "skipped", "reason": "deadline", "seconds": 0.0}
                    continue
                tr = time.time()
                try:
                    ftree = st.to(loaded[rid]["final_patch"])
                    tree_ok = ftree == rec["final_tree"]
                except Exception as exc:
                    tree_ok, ftree = False, f"{type(exc).__name__}: {exc}"[:300]
                per_run[rid]["final_tree_ok"] = tree_ok
                if not tree_ok:
                    for name in ("A2_regression", "A3_scope", "B_static", "B_security", "B_complexity"):
                        res[name] = {"status": "error", "reason": f"rebuilt FINAL tree {ftree} is not the "
                                     f"recorded {rec['final_tree']}", "seconds": 0.0}
                    continue
                fdir = os.path.join(tmp, "final_" + hashlib.sha256(rid.encode()).hexdigest()[:12])
                py_run = sorted(f for f in rec["final_files"] if f.endswith(".py"))
                f_files = st.copy(py_run, fdir)
                s_files = [f for f in py_run if os.path.exists(os.path.join(sdir, f))]
                fp = loaded[rid]["final_patch"].decode("utf8", "replace")
                _check(res, "A3_scope", functional.scope, fp, rec["final_files"], gold_files, st.work,
                       (start_tree, ftree))

                def gold_note(x, tool):
                    if not gold_static:
                        return None
                    return any(g["rule"] == x["rule"] and g["tool"] == tool for g in gold_static["ruff_bandit"][0])

                def b_static():
                    new, matched, nb, na = _static_pair(tool_py, sdir, fdir, s_files, f_files, ("ruff",))
                    for x in new:
                        x["reference_also_introduces_rule"] = gold_note(x, "ruff")
                    if mypy and env is not None:
                        if mypy_start is None:
                            raise RuntimeError("mypy at START failed")
                        mf = static.mypy(tool_py, env.py, st.work, f_files)
                        mn, mm = static.new_findings([x for x in mypy_start if x["file"] in set(s_files)], mf)
                        new += mn
                        matched = {**matched, "mypy": mm}
                    return {"files": len(f_files), "start_findings": nb, "final_findings": na, "matched": matched,
                            "new": len(new)}, new

                def b_security():
                    new, matched, nb, na = _static_pair(tool_py, sdir, fdir, s_files, f_files, ("bandit",))
                    for x in new:
                        x["reference_also_introduces_rule"] = gold_note(x, "bandit")
                    return {"files": len(f_files), "start_findings": nb, "final_findings": na, "matched": matched,
                            "new": len(new)}, new

                def b_complexity():
                    ch = static.complexity_changes(static.radon(tool_py, sdir, s_files),
                                                   static.radon(tool_py, fdir, f_files))
                    return {"files": len(f_files), "changes": len(ch)}, ch

                def a2():
                    if not tests:
                        raise _Skip("tests disabled (--no-tests)")
                    if env is None:
                        raise RuntimeError("the task environment could not be built: " + ti.get("env", {}).get(
                            "reason", "?"))
                    final_runs = [functional.run_files(env, sel["selected"], st.work) for _ in range(2)]
                    counts, f = functional.classify(start_runs, final_runs, gold_run)
                    return {**counts, "files_run": len(sel["selected"]), "files_not_run": len(sel["not_run"])}, f
                _check(res, "B_static", b_static)
                _check(res, "B_security", b_security)
                _check(res, "B_complexity", b_complexity)
                _check(res, "A2_regression", a2)
                per_run[rid]["state_seconds"] = round(time.time() - tr, 1)
        except Exception as exc:
            ti["error"] = f"{type(exc).__name__}: {exc}"[:1500]
            ti["trace"] = traceback.format_exc()[-1500:]
            for rid, _, _ in runs:
                for name in ("A2_regression", "A3_scope", "B_static", "B_security", "B_complexity"):
                    per_run[rid]["checks"].setdefault(name, {"status": "error", "reason": ti["error"], "seconds": 0})
        finally:
            if st is not None:
                st.close()
            shutil.rmtree(tmp, ignore_errors=True)
        print(f"[quality] {tid}: done at {time.time() - t0:.0f}s", flush=True)
    after = digests(results)
    rep = {"format": FORMAT, "results": results, "tasks_file": tasks_path, "tasks_sha256": doc.get("tasks_sha256"),
           "shard": shard, "planned_runs": len(planned), "versions": vers, "freeze_check": freeze,
           "settings": {"max_files": max_files, "tests": tests, "mypy": mypy, "deadline": deadline},
           "inputs_unchanged": before == after, "inputs_files": len(before),
           "seconds": round(time.time() - t0, 1), "tasks": task_info, "runs": per_run}
    rep["coverage"] = coverage(per_run)
    rep["by_arm"] = by_arm(per_run)
    rep["repository_test_health"] = repository_test_health(per_run)
    write(out, rep)
    return rep


CHECK_DIM = {"A1_scored": "A_functional", "A2_regression": "A_functional", "A3_scope": "A_scope",
             "B_static": "B_static", "B_complexity": "B_static", "B_security": "B_security",
             "C_behaviour": "C_behaviour", "D_response": "D_response"}


def findings(per_run: dict) -> list[dict]:
    rows = []
    for rid, r in sorted(per_run.items()):
        for name, c in r["checks"].items():
            for f in c.get("findings") or []:
                rows.append({"task": r["task"], "arm": r["arm"], "seed": r["seed"], "run": rid,
                             "dimension": CHECK_DIM[name], "check_group": name, **f})
    return rows


def coverage(per_run: dict) -> dict:
    cov: dict = {}
    for r in per_run.values():
        for name, c in r["checks"].items():
            d = cov.setdefault(name, {}).setdefault(r["arm"], {})
            d[c["status"]] = d.get(c["status"], 0) + 1
    missing = {rid: {k: v for k, v in r["artifacts"].items() if v != "present" and k != "record_error"}
               for rid, r in per_run.items()}
    states: dict = {}
    for r in per_run.values():
        states.setdefault(r["arm"], {}).setdefault(r["artifact_state"], []).append(r["run"])
    return {"by_check": cov, "artifact_states": states,
            "missing_artifacts": {k: v for k, v in missing.items() if v},
            "record_errors": [rid for rid, r in per_run.items() if r["artifacts"].get("record_error") == "present"]}


def by_arm(per_run: dict) -> dict:
    """Counts of findings per arm, check and severity, over the runs where that check is `ok` (the runs counted are
    given beside each), never combined across checks."""
    out: dict = {}
    for r in per_run.values():
        for name, c in r["checks"].items():
            if c["status"] != "ok":
                continue
            d = out.setdefault(r["arm"], {}).setdefault(name, {"runs_evaluated": 0, "runs_with_findings": 0,
                                                                **{s: 0 for s in SEVERITIES}})
            d["runs_evaluated"] += 1
            fs = c.get("findings") or []
            d["runs_with_findings"] += bool(fs)
            for f in fs:
                d[f["severity"]] = d.get(f["severity"], 0) + 1
    return out


def repository_test_health(per_run: dict) -> dict:
    """The repository's own test suite after each run (A2), per arm: **a descriptive quality finding, never an
    outcome** (user, 2026-11-29, decision 1, option B). `score.resolved` is the task's own tests on the scorer's tree
    (the scored test files restored, the hidden patch applied); this is the repository's test files as the agent left
    them. Over the runs whose A2 check is `ok`; the rest are counted apart, never as healthy."""
    out: dict = {}
    for rid, r in sorted(per_run.items()):
        d = out.setdefault(r["arm"], {"runs": 0, "runs_evaluated": 0, "runs_not_evaluated": [],
                                      "runs_with_test_files_not_loading": [], "test_files_not_loading": 0,
                                      "runs_with_regressions": [], "regressions": 0, "runs_with_tests_removed": [],
                                      "tests_removed": 0, "resolved_runs_evaluated": 0,
                                      "resolved_runs_with_repository_test_breakage": []})
        d["runs"] += 1
        a2 = r["checks"].get("A2_regression") or {}
        if a2.get("status") != "ok":
            d["runs_not_evaluated"].append({"run": rid, "status": a2.get("status"), "reason": a2.get("reason")})
            continue
        d["runs_evaluated"] += 1
        m = a2["metrics"]
        resolved = ((r["checks"].get("A1_scored") or {}).get("metrics") or {}).get("resolved")
        if m["files_failing_to_run"]:
            d["runs_with_test_files_not_loading"].append(rid)
            d["test_files_not_loading"] += m["files_failing_to_run"]
        if m["regressions"]:
            d["runs_with_regressions"].append(rid)
            d["regressions"] += m["regressions"]
        if m["removed_or_renamed"]:
            d["runs_with_tests_removed"].append(rid)
            d["tests_removed"] += m["removed_or_renamed"]
        if resolved:
            d["resolved_runs_evaluated"] += 1
            if m["files_failing_to_run"] or m["regressions"]:
                d["resolved_runs_with_repository_test_breakage"].append(
                    {"run": rid, "test_files_not_loading": m["files_failing_to_run"],
                     "regressions": m["regressions"]})
    return out


def freeze_check(vers: dict, record_path: str) -> dict:
    """Compare this evaluator (its sources' sha256, the tools' versions, the rules) with the freeze record; any
    difference is a protocol deviation to report (`QUALITY_FREEZE.md`)."""
    try:
        rec = json.load(open(record_path))
    except (OSError, ValueError) as exc:
        return {"status": "error", "reason": f"{type(exc).__name__}: {exc}"[:300]}
    diffs = []
    if rec.get("sources_sha256") != vers["evaluator_sources_sha256"]:
        diffs.append("evaluator sources")
    if "harness_dependencies_sha256" in rec and \
            rec["harness_dependencies_sha256"] != vers["harness_dependencies_sha256"]:
        diffs.append("harness dependencies (r3 runner, environment builders)")
    if "requirements_lock_sha256" in rec and rec["requirements_lock_sha256"] != vers["requirements_lock_sha256"]:
        diffs.append("requirements.lock")
    for tool, want in (rec.get("tools") or {}).items():
        if want not in str(vers.get(tool) or ""):
            diffs.append(f"{tool}: {vers.get(tool)!r}, frozen {want}")
    if rec.get("rules") != vers["rules"]:
        diffs.append("rules")
    return {"status": "match" if not diffs else "DEVIATION", "differences": diffs, "record": record_path,
            "frozen_commit": rec.get("commit"), "frozen_tree": rec.get("tree")}


def write(out: str, rep: dict) -> None:
    rows = findings(rep["runs"])
    with open(os.path.join(out, "findings.jsonl"), "w") as fh:
        for x in rows:
            fh.write(json.dumps(x) + "\n")
    json.dump(rep["coverage"], open(os.path.join(out, "coverage.json"), "w"), indent=1)
    json.dump(rep, open(os.path.join(out, "quality.json"), "w"), indent=1, default=str)
    lines = [f"# Quality evaluation: {os.path.basename(rep['results'])}", "",
             f"Runs planned: {rep['planned_runs']}. Seconds: {rep['seconds']}. Inputs unchanged: "
             f"{rep['inputs_unchanged']} ({rep['inputs_files']} files).", "",
             "## Findings per arm (runs evaluated, runs with findings, high/medium/low/info)", "",
             "| Check | " + " | ".join(sorted(rep["by_arm"])) + " |", "|---|" + "---|" * len(rep["by_arm"])]
    for name in CHECK_DIM:
        cells = []
        for arm in sorted(rep["by_arm"]):
            d = rep["by_arm"][arm].get(name)
            cells.append(f"{d['runs_evaluated']} / {d['runs_with_findings']} / " + "/".join(
                str(d[s]) for s in SEVERITIES) if d else "not evaluated")
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    lines += ["", "## Repository test health, per arm (a descriptive quality finding, not an outcome)", "",
              "`score.resolved` checks the task's own tests on the scorer's tree (scored test files restored, hidden "
              "patch applied); this is the repository's own test files as the agent left them (A2).", "",
              "| Arm | Runs evaluated | With test files not loading | Regressions (runs) | Resolved runs with "
              "breakage |", "|---|---|---|---|---|"]
    for arm, d in sorted(rep["repository_test_health"].items()):
        lines.append(f"| {arm} | {d['runs_evaluated']} of {d['runs']} | {len(d['runs_with_test_files_not_loading'])}"
                     f" ({d['test_files_not_loading']} files) | {d['regressions']} "
                     f"({len(d['runs_with_regressions'])}) | {len(d['resolved_runs_with_repository_test_breakage'])}"
                     f" of {d['resolved_runs_evaluated']}: "
                     + (", ".join(x["run"] for x in d["resolved_runs_with_repository_test_breakage"]) or "none")
                     + " |")
    states: dict = {}
    for r in rep["runs"].values():
        states.setdefault(r["arm"], {}).setdefault(r["artifact_state"], 0)
        states[r["arm"]][r["artifact_state"]] += 1
    lines += ["", "## Run artifacts (complete / incomplete / missing / failed)", ""]
    lines += [f"- {arm}: {d}" for arm, d in sorted(states.items())]
    lines += [f"- freeze check: {rep['freeze_check'].get('status')} {rep['freeze_check'].get('differences') or ''}"]
    lines += ["", "## Coverage (status counts per arm)", ""]
    for name, d in rep["coverage"]["by_check"].items():
        lines.append(f"- {name}: " + "; ".join(f"{a}: {v}" for a, v in sorted(d.items())))
    if rep["coverage"]["missing_artifacts"]:
        lines += ["", "## Missing artifacts", ""] + [f"- {k}: {v}" for k, v in
                                                     rep["coverage"]["missing_artifacts"].items()]
    lines += ["", "## Findings", "", "| Task | Arm | Dim | Check | Sev | File | Evidence |",
              "|---|---|---|---|---|---|---|"]
    for x in rows:
        ev = str(x.get("evidence") or x.get("message") or "").replace("|", "\\|").replace("\n", " ")[:160]
        lines.append(f"| {x['task']} | {x['arm']} | {x['dimension']} | {x['check'] if 'check' in x else x['rule']} | "
                     f"{x['severity']} | {x.get('file') or ''}{':' + str(x['line']) if x.get('line') else ''} | {ev} |")
    open(os.path.join(out, "summary.md"), "w").write("\n".join(lines) + "\n")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    p.add_argument("results")
    p.add_argument("tasks")
    p.add_argument("out")
    p.add_argument("clones", nargs="*", help="NAME=PATH, one per repository")
    p.add_argument("--cache", required=True, help="the environment cache (uv's), as the runner's --cache-py")
    p.add_argument("--gold", help="a folder of <task>.patch reference changes")
    p.add_argument("--tool-python", default=sys.executable, help="the Python with the pinned ruff, bandit, radon")
    p.add_argument("--max-files", type=int, default=functional.DEFAULT_MAX_FILES)
    p.add_argument("--no-tests", action="store_true")
    p.add_argument("--mypy", action="store_true")
    p.add_argument("--deadline", type=float, default=6 * 3600, help="seconds; checks not started by then are skipped")
    p.add_argument("--shard", help="evaluate only this shard's planned runs (the task file's `shards` key)")
    p.add_argument("--freeze-record", help="the freeze record (QUALITY_FREEZE.json) to check this evaluator against")
    a = p.parse_args(argv)
    clones = dict(x.split("=", 1) for x in a.clones)
    try:
        rep = evaluate(a.results, a.tasks, a.out, clones, a.cache, a.gold, a.tool_python, a.max_files,
                       not a.no_tests, a.mypy, a.deadline, a.shard, a.freeze_record)
    except SystemExit:
        raise
    except Exception:
        os.makedirs(a.out, exist_ok=True)
        open(os.path.join(a.out, "evaluator_error.txt"), "w").write(traceback.format_exc())
        print("[quality] the evaluation failed; see evaluator_error.txt", flush=True)
        return 0
    print(json.dumps({"seconds": rep["seconds"], "inputs_unchanged": rep["inputs_unchanged"],
                      "freeze_check": rep["freeze_check"], "artifact_states": rep["coverage"]["artifact_states"],
                      "repository_test_health": rep["repository_test_health"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
