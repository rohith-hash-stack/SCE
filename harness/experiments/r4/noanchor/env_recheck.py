"""Phase B v2 (NO_ANCHOR_DESIGN.md §16.13-§16.14): the 15-task CPU re-check, fail-fast and resumable, as the first
stage of the re-smoke cell (before Ollama or the model is downloaded).

The 15 tasks: the 12 whose done-gate expected tests included tests absent at the start (fixed by the expected-test
filter, `phase_b.start_expected`) and the 3 the pool gated on Python 3.11 (`pyruntime311`). Each is checked by
`env_check` in its own process (the same as `kaggle/noanchor_env_recheck_cell.py`), with the 3.11.18 folder for the three
3.11 tasks and R4's 3.12.13 folder for the rest.

**Acceptance, after every task (fail-fast):** a task passes when its set-up succeeds, every expected test file runs,
no expected test that exists at the start fails there, and a 3.11 task ran on Python 3.11. The one documented exception
(`EXCEPTIONS`): `bf-litestar-90f5e710`, whose expected test `test_client_warns_not_initialized_async` fails at the
start (a pre-existing baseline failure: the unmodified start state, before any agent edit), is accepted if that test is
its *only* present-and-failing drop. Anything else raises `RecheckFailed` at once, with the rows written so far.

**Resume:** accepted rows already in `rows.jsonl` are not re-run (a failed one is); a `recheck_verdict.json` with `complete` and `ok` means the
whole stage is skipped (`completed`).

**Outputs** (`out_dir`, pushed as `phase_b/env_check2/`): `rows.jsonl` (the 15), `expected/<task>.json`, `rows_125.jsonl`
and `env_check.json` / `ENV_CHECK.md` (the 15 joined with the first check's 110 ready rows), `recheck_verdict.json`.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

RECHECK_IDS = ("bf-arrow-403c29fd", "bf-fastmcp-00fd0af9", "bf-litestar-90f5e710", "bf-packaging-5a7d3386",
               "bf-packaging-8c37b047", "bf-packaging-cf2cdf09", "bf-pendulum-754ed58a", "bf-scrapy-0778a741",
               "bf-scrapy-23abf7e1", "bf-scrapy-54da6c88", "bf-sqlglot-0c79658d", "bf-sqlglot-c891883e",
               "bf-rich-5a999f49", "bf-rich-f7aa3fb7", "bf-werkzeug-eef696b1")
EXCEPTIONS = {"bf-litestar-90f5e710": [
    "tests.unit.test_testing.test_test_client::test_client_warns_not_initialized_async"]}
FIRST_ROWS = "reports/task_general/phase4/noanchor/phase_b/env_check/rows.jsonl"
N_BUGFIX, N_FIRST_READY = 125, 110
VERDICT = "recheck_verdict.json"
TASK_TIMEOUT_S = 2400


class RecheckFailed(RuntimeError):
    pass


def judge(row: dict) -> tuple[bool, str | None]:
    """(accepted, the documented exception it used or None); raises nothing. Accepted rows: see the module docstring."""
    from harness.experiments.r4.noanchor.pyruntime311 import TASKS_311
    if not row.get("setup_ok"):
        return False, None
    if row["id"] in TASKS_311 and row.get("python") != "3.11":
        return False, None
    if row.get("ok"):
        return True, None
    allowed = EXCEPTIONS.get(row["id"])
    failing = sorted(d["id"] for d in row.get("dropped_present_failing") or [])
    unparsed = [f for f in row.get("visible_files") or [] if not f.get("parsed")]
    if allowed and failing == sorted(allowed) and not unparsed and not row.get("error"):
        return True, row["id"]
    return False, None


def completed(out_dir: str) -> bool:
    p = os.path.join(out_dir, VERDICT)
    if not os.path.exists(p):
        return False
    v = json.load(open(p))
    return bool(v.get("complete") and v.get("ok"))


def _rows(path: str) -> dict:
    return {json.loads(x)["id"]: json.loads(x) for x in open(path)} if os.path.exists(path) else {}


def run(out_dir: str, tasks: list[dict], clones: str, cache: str, env_312: dict, dir_311: str | None,
        first_rows: str, cwd: str, check_one=None, log=print, extra: dict | None = None) -> dict:
    """Check the 15 (resuming), fail fast, then join with the first check's 110 ready rows and write the verdict.
    `check_one(task, env, rows_path, expected_dir)`: runs one task's check (default: `env_check` in a subprocess)."""
    from harness.experiments.r4.noanchor.env_check import report
    from harness.experiments.r4.noanchor.pyruntime311 import env_for
    if completed(out_dir):
        log("[env re-check] already completed: skipped")
        return json.load(open(os.path.join(out_dir, VERDICT)))
    by_id = {t["id"]: t for t in tasks}
    if sorted(by_id) != sorted(RECHECK_IDS):
        raise RecheckFailed(f"the re-check tasks are not the 15: {sorted(set(RECHECK_IDS) ^ set(by_id))}")
    os.makedirs(out_dir, exist_ok=True)
    rows_path, exp_dir = os.path.join(out_dir, "rows.jsonl"), os.path.join(out_dir, "expected")

    def default_check(task, env, rows, expected):
        cmd = [sys.executable, "-B", "-m", "harness.experiments.r4.noanchor.env_check", task["id"], "--clone",
               os.path.join(clones, task["repo"]), "--cache", cache, "--out", rows, "--expected-dir", expected]
        try:
            r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=TASK_TIMEOUT_S)
            if r.returncode != 0:
                with open(rows, "a") as fh:
                    fh.write(json.dumps({"id": task["id"], "repo": task["repo"], "ok": False,
                                         "error": f"exit {r.returncode}: {r.stderr[-1200:]}"}) + "\n")
        except subprocess.TimeoutExpired:
            with open(rows, "a") as fh:
                fh.write(json.dumps({"id": task["id"], "repo": task["repo"], "ok": False,
                                     "error": f"timeout after {TASK_TIMEOUT_S} s"}) + "\n")
    check_one = check_one or default_check
    for tid in sorted(RECHECK_IDS, key=lambda i: (by_id[i]["repo"], i)):
        prev = _rows(rows_path).get(tid)
        if prev is not None and judge(prev)[0]:          # resume: an accepted row is kept; a failed one is re-run
            row = prev
        else:
            check_one(by_id[tid], env_for(tid, env_312, dir_311), rows_path, exp_dir)
            row = _rows(rows_path).get(tid) or {"id": tid, "ok": False, "error": "no row was written"}
        ok, exc = judge(row)
        log(f"[env re-check] {tid}: {'ok' if ok else 'FAILED'}{' (documented exception)' if exc else ''}")
        if not ok:
            raise RecheckFailed(f"{tid}: unexpected failure: " + json.dumps(
                {k: row.get(k) for k in ("setup_ok", "setup_error", "error", "python", "dropped_present_failing")},
                default=str)[:1500])
    new = _rows(rows_path)
    first = _rows(first_rows)
    kept = {i: r for i, r in first.items() if i not in RECHECK_IDS}
    if len(kept) != N_FIRST_READY or not all(r.get("ok") for r in kept.values()):
        raise RecheckFailed("the first check's other rows are not the 110 ready ones")
    rows_125 = os.path.join(out_dir, "rows_125.jsonl")
    with open(rows_125, "w") as fh:
        for i in sorted(kept) + sorted(new):
            fh.write(json.dumps(kept.get(i) or new[i]) + "\n")
    used = sorted(i for i in new if judge(new[i])[1])
    rep = report(rows_125, out_dir, extra={"rechecked": len(new), "exceptions": used, **(extra or {})})
    lit = new.get("bf-litestar-90f5e710") or {}
    verdict = {"complete": True, "ok": True, "rechecked": len(new), "clean": sum(bool(r.get("ok")) for r in new.values()),
               "exceptions": used, "joined_ready": rep["ok"], "joined_tasks": rep["tasks"],
               "python_311": {i: new[i].get("python") for i in ("bf-rich-5a999f49", "bf-rich-f7aa3fb7",
                                                                 "bf-werkzeug-eef696b1")},
               "litestar_baseline_failure": {
                   "test": EXCEPTIONS["bf-litestar-90f5e710"][0],
                   "confirmed": [d["id"] for d in lit.get("dropped_present_failing") or []]
                   == EXCEPTIONS["bf-litestar-90f5e710"],
                   "status_at_start": [d["status"] for d in lit.get("dropped_present_failing") or []],
                   "other_failing_in_file": [f.get("failed") for f in lit.get("visible_files") or []
                                             if f["file"].endswith("test_test_client.py")]}}
    expected = {(14, 124, N_BUGFIX)} if used else {(15, 125, N_BUGFIX)}     # 15/15 only if litestar passed too
    if (verdict["clean"], verdict["joined_ready"], verdict["joined_tasks"]) not in expected:
        verdict["ok"] = False
        verdict["unexpected_counts"] = True
    with open(os.path.join(out_dir, VERDICT), "w") as fh:
        json.dump(verdict, fh, indent=1)
    if not verdict["ok"]:
        raise RecheckFailed(f"unexpected totals: {verdict['clean']}/15 clean, {verdict['joined_ready']}/"
                            f"{verdict['joined_tasks']} ready (expected 14/15 and 124/125)")
    return verdict
