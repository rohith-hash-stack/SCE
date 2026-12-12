"""The breadth main study's pre-flight: every static, non-agent check of the 8 shards and of the main Kaggle cell.

    python -B -m harness.experiments.r4.breadth.main_preflight [--records OUT_DIR RUNTIME.json] [--out REPORT.json]

Starts no agent, no model and no task environment. It checks, and exits 1 on any problem:
1. **The task file** (`tasks.json`), independently of the cell: the task list's sha256, the file's sha256 (both against
   `MAIN_FREEZE_PACKAGE.json`), 32 tasks in 4 families of 8, the 32 answer keys' sha256 (`gold/<id>.patch`) against
   the package, the arms, seeds 401-403, 192 runs, the shard plan equal to `main_shards.plan` (shard k: the k-th task
   of each family), 24 runs per shard, every task x seed x arm exactly once, blocks of one task and seed running both
   arms, the arms' order alternating by block (BASELINE_LSP first in odd blocks: 6 of 12 per shard, 48 of 96).
2. **The main cell** (`kaggle/r4_breadth_main_cell.py`): its configuration section executed as written; its values
   against the freeze package and `pyruntime` (model, flags, turn cap, token budget, arms, seeds, task hashes, Python
   3.12.13, uv 0.13.10); its configuration sha256, with the commit and trees set to `SET_AT_PIN` and without them,
   equal to the frozen package's; when pinned, the commit and its trees, and the commit's copy of the cell differing
   from this one only by the pin; then **its own task-and-shard section executed for each SHARD_ID 1-8**, and the blocks it builds
   compared with the plan.
3. **The cell's order of operations**, from its source: the runtime check (`pyruntime.prepare`) and the switch to the
   pinned environment come before the first run, the preflight and the model; the per-run check (`check_python`) runs
   on the restored runs before the first block and after every block; every stop after the results folder exists
   and before the last run pushes a `STOPPED` note first (`stop()`, or `push_results` just before `abort`).
4. With `--records`: **the cell's own `check_python`**, executed on real run records (e.g. the admission dry runs'
   `final_state/`): it must pass them, and must stop, with a `STOPPED` push and the expected interpreter named, on a
   copy where one record shows the system 3.12.3, and on one where a finished run has no record.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
BREADTH = os.path.join(ROOT, "harness", "experiments", "r4", "breadth")
CELL = os.path.join(ROOT, "kaggle", "r4_breadth_main_cell.py")
TASKS = os.path.join(BREADTH, "tasks.json")
PACKAGE = os.path.join(BREADTH, "MAIN_FREEZE_PACKAGE.json")
GOLD = os.path.join(BREADTH, "gold")
MODEL = "devstral-small-2:24b-instruct-2512-q4_K_M"
FLAGS = ["--model", MODEL, "--ledger", "--phase1", "--raw-tools", "--feedback", "--guards", "--edit-fix",
         "--gateway-families", "--record-final"]


class Stop(Exception):
    """The cell's `abort`, caught."""


def sha_file(path: str) -> str:
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def _section(src: str, start: str, end: str) -> str:
    i = src.index(start)
    return src[i:src.index(end, i)]


def check_tasks(doc: dict, pkg: dict) -> tuple[list[str], dict]:
    from harness.experiments.r4.breadth import main_shards as ms
    p, tasks = [], doc["tasks"]
    info = {"tasks_sha256": ms.list_sha(tasks), "tasks_file_sha256": sha_file(TASKS)}
    if info["tasks_sha256"] != pkg["tasks_sha256"] or doc.get("tasks_sha256") != pkg["tasks_sha256"]:
        p.append(f"task list sha256 {info['tasks_sha256']}, frozen {pkg['tasks_sha256']}")
    if info["tasks_file_sha256"] != pkg["tasks_file_sha256"]:
        p.append(f"task file sha256 {info['tasks_file_sha256']}, package {pkg['tasks_file_sha256']}")
    fams = {}
    for t in tasks:
        fams[t["family"]] = fams.get(t["family"], 0) + 1
    info["families"] = fams
    if len(tasks) != 32 or fams != {f: 8 for f in ms.FAMILIES} or len({t["id"] for t in tasks}) != 32:
        p.append(f"expected 32 distinct tasks, 8 per family: {fams}")
    keys = {k["id"]: k["answer_key_sha256"] for k in pkg["answer_keys"]}
    got = {t["id"]: sha_file(os.path.join(GOLD, t["id"] + ".patch")) for t in tasks
           if os.path.exists(os.path.join(GOLD, t["id"] + ".patch"))}
    info["answer_keys_checked"] = len(got)
    if got != keys:
        p.append(f"answer keys differ from the package: {sorted(k for k in keys if got.get(k) != keys[k])}")
    if (doc.get("design"), doc.get("arms"), doc.get("seeds"), doc.get("expected_runs")) != \
            ("breadth_main", list(ms.ARMS), list(ms.SEEDS), 192):
        p.append("design, arms, seeds or expected runs differ")
    shards = doc.get("shards", {})
    if shards != ms.plan(tasks):
        p.append("the shard plan is not main_shards.plan(tasks)")
    by = {f: [t["id"] for t in tasks if t["family"] == f] for f in ms.FAMILIES}
    fam_of = {t["id"]: t["family"] for t in tasks}
    every = [tuple(x) for v in shards.values() for x in v]
    if len(every) != 192 or len(set(every)) != 192 or \
            set(every) != {(t["id"], s, a) for t in tasks for s in ms.SEEDS for a in ms.ARMS}:
        p.append("not every task x seed x arm exactly once")
    per, first_total = {}, {a: 0 for a in ms.ARMS}
    for k in map(str, range(1, 9)):
        runs = [tuple(x) for x in shards.get(k, [])]
        blocks = [runs[i:i + 2] for i in range(0, len(runs), 2)]
        ids = [b[0][0] for b in blocks[::3]]
        first = [b[0][2] for b in blocks]
        ok = (len(runs) == 24 and len(blocks) == 12
              and all(b[0][:2] == b[1][:2] and {b[0][2], b[1][2]} == set(ms.ARMS) for b in blocks)
              and [b[0][1] for b in blocks] == list(ms.SEEDS) * 4
              and ids == [by[f][int(k) - 1] for f in ms.FAMILIES]
              and [fam_of[i] for i in ids] == list(ms.FAMILIES)
              and first == [ms.ARMS[j % 2] for j in range(12)])
        for a in first:
            first_total[a] += 1
        per[k] = {"runs": len(runs), "tasks": ids, "first_arm_counts": {a: first.count(a) for a in ms.ARMS},
                  "ok": ok}
        if not ok:
            p.append(f"shard {k}: not 4 tasks (the {k}th of each family) x 3 seeds x 2 arms in alternating blocks")
    info["shards"], info["first_arm_total"] = per, first_total
    if first_total != {a: 48 for a in ms.ARMS}:
        p.append(f"arms first: {first_total}, expected 48 each")
    return p, info


def cell_config(src: str) -> dict:
    g = {"__name__": "cell_config"}
    exec("import time, hashlib, json, os\n" + _section(src, "# ---------- Config", "print(\"=\" * 64)"), g)
    return g


def check_cell_config(g: dict, pkg: dict) -> tuple[list[str], dict]:
    from harness.experiments.r4 import pyruntime
    p = []
    want = {"TASKS_SHA": pkg["tasks_sha256"], "TASKS_FILE_SHA": pkg["tasks_file_sha256"],
            "SEEDS_FROZEN": [401, 402, 403], "ARMS": ("BASELINE_LSP", "PRISM_GW_C"), "SUMMARIZER": MODEL,
            "MODEL_FLAGS": FLAGS, "TURN_CAP": 60, "BUDGET_TOKENS": "1000000", "N_SHARDS": 8, "RUNS_PER_SHARD": 24,
            "TOTAL_RUNS": 192, "PYTHON_PINNED": pyruntime.PYTHON, "UV_PINNED": pyruntime.UV,
            "TASKS": "harness/experiments/r4/breadth/tasks.json", "SHARD_ID": None}
    for k, v in want.items():
        if g.get(k) != v:
            p.append(f"cell {k} = {g.get(k)!r}, expected {v!r}")
    if pkg.get("design", {}).get("model") != MODEL:
        p.append("the package's model differs")
    rest = {k: v for k, v in g["CONFIG"].items() if k not in ("code", "trees")}
    unpinned = dict(g["CONFIG"], code="SET_AT_PIN", trees={"src": "SET_AT_PIN", "harness": "SET_AT_PIN"})
    info = {"pinned": g["CODE_COMMIT"] != "SET_AT_PIN", "config_sha256": g["CONFIG_SHA"],
            "config_sha256_unpinned": hashlib.sha256(json.dumps(unpinned, sort_keys=True).encode()).hexdigest(),
            "config_sha256_without_code": hashlib.sha256(json.dumps(rest, sort_keys=True).encode()).hexdigest(),
            "config": g["CONFIG"]}
    if "main_cell" in pkg:          # the configuration frozen in the package; pinning may set only the code and trees
        for k in ("config_sha256_unpinned", "config_sha256_without_code"):
            if info[k] != pkg["main_cell"][k]:
                p.append(f"{k} {info[k]}, frozen {pkg['main_cell'][k]}")
    if info["pinned"]:
        p += check_pin(g)
    elif g["CODE_TREES"] != {"src": "SET_AT_PIN", "harness": "SET_AT_PIN"}:
        p.append(f"CODE_TREES set without CODE_COMMIT: {g['CODE_TREES']}")
    return p, info


def _git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def check_pin(g: dict) -> list[str]:
    """A pinned cell: the commit exists, its trees are CODE_TREES, the commit's own copy of the cell differs from this
    one only by the pin (CODE_COMMIT, CODE_TREES, the status comment), and the files the cell checks are the same at
    the commit as in this checkout (the task file, the Python pin, the shard rule)."""
    p, c = [], g["CODE_COMMIT"]
    if not re.fullmatch(r"[0-9a-f]{40}", c) or _git("cat-file", "-t", c) != "commit":
        return [f"CODE_COMMIT {c!r} is not a full commit hash of this repository"]
    trees = {k: _git("rev-parse", f"{c}:{k}") for k in g["CODE_TREES"]}
    if trees != g["CODE_TREES"]:
        p.append(f"CODE_TREES {g['CODE_TREES']}, the commit's {trees}")

    def unpin(text):
        text = re.sub(r'^CODE_COMMIT = .*$', 'CODE_COMMIT = ""', text, flags=re.M)
        text = re.sub(r'^CODE_TREES = .*$', 'CODE_TREES = ""', text, flags=re.M)
        return re.sub(r"^# Status: .*?(?=^# Settings:)", "", text, flags=re.M | re.S)
    if unpin(_git("show", f"{c}:kaggle/r4_breadth_main_cell.py")).strip() != unpin(open(CELL).read()).strip():
        p.append("the cell differs from the commit's copy by more than the pin")
    for f in ("harness/experiments/r4/breadth/tasks.json", "harness/experiments/r4/pyruntime.py",
              "harness/experiments/r4/breadth/main_shards.py", "harness/experiments/r4/final_state.py"):
        if _git("rev-parse", f"{c}:{f}") != _git("hash-object", os.path.join(ROOT, f)):
            p.append(f"{f} differs between the pinned commit and this checkout")
    return p


def run_cell_shards(src: str, g: dict, doc: dict) -> tuple[list[str], dict]:
    """The cell's own `[tasks]` section, executed for each SHARD_ID."""
    from harness.experiments.r4.breadth import main_shards as ms
    sect = _section(src, 'print("\\n[tasks] The frozen task file', "os.makedirs(BIG, exist_ok=True)")
    p, res = [], {}
    for k in range(1, 9):
        env = {k2: g[k2] for k2 in ("TASKS", "TASKS_SHA", "TASKS_FILE_SHA", "ARMS", "SEEDS_FROZEN", "TOTAL_RUNS",
                                    "N_SHARDS", "RUNS_PER_SHARD")}

        def abort(msg):
            raise Stop(msg)
        env.update(SHARD_ID=k, SCE_DIR=ROOT, abort=abort, stop=abort, json=json, hashlib=hashlib, os=os,
                   print=lambda *a, **kw: None)
        try:
            exec(sect, env)
        except Stop as exc:
            p.append(f"shard {k}: the cell stops: {exc}")
            continue
        want = [(b[0][0], b[0][1], [b[0][2], b[1][2]]) for b in
                (ms.plan(doc["tasks"])[str(k)][i:i + 2] for i in range(0, 24, 2))]
        got = [(t, s, list(a)) for t, s, a in env["BLOCKS"]]
        res[str(k)] = {"runs": env["N_RUNS"], "blocks": len(got), "seeds": env["SEEDS"], "matches_plan": got == want}
        if got != want or env["N_RUNS"] != 24 or env["SEEDS"] != [401, 402, 403]:
            p.append(f"shard {k}: the cell's blocks differ from the plan")
    return p, res


def check_order(src: str) -> tuple[list[str], dict]:
    lines = src.splitlines()

    def first(pat):
        return next((i for i, ln in enumerate(lines) if re.search(pat, ln)), None)
    pos = {"pin_guard": first(r"^if CODE_COMMIT == \"SET_AT_PIN\""), "prepare": first(r"pyruntime\.prepare\(PY_DIR"),
           "runtime_stop": first(r"STOPPED by the Python runtime check"),
           "child_env_pinned": first(r"^child_env = pyruntime\.child_env\(PY_DIR, child_env\)"),
           "tasks": first(r"\[tasks\] The frozen task file"), "ollama": first(r"\[setup\] Ollama"),
           "preflight": first(r"raw_preflight"), "restored_check": first(r"^check_python\(\[run_id\(\*x\)"),
           "first_block": first(r"^for i, \(tid, seed, arms\) in enumerate\(BLOCKS"),
           "block_run": first(r"harness\.experiments\.r3\.pilot_run"),
           "block_check": first(r"^    check_python\(\[run_id\(tid, seed, a\) for a in todo\]")}
    p = [f"not found in the cell: {k}" for k, v in pos.items() if v is None]
    if not p:
        if not (pos["pin_guard"] < pos["prepare"] < pos["runtime_stop"] < pos["child_env_pinned"] < pos["tasks"]
                < pos["ollama"] < pos["preflight"] < pos["restored_check"] < pos["first_block"] < pos["block_run"]
                < pos["block_check"]):
            p.append(f"order of operations: {pos}")
        # every module call (the preflight, the runs, the health check) gets the pinned child_env
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", "") in ("run", "Popen") and \
                    any(isinstance(a, ast.Constant) and "harness" in str(a.value) for a in ast.walk(node)):
                envs = [kw.value.id for kw in node.keywords if kw.arg == "env" and isinstance(kw.value, ast.Name)]
                if envs != ["child_env"]:
                    p.append(f"line {node.lineno}: a harness process without env=child_env")
        # for the report: the stops after the runtime check that do not push a note first (they print to the log)
        # every stop after the results folder exists, up to the last run, pushes a note first: `stop()` (a
        # STOPPED.json, pushed) or `push_results(...STOPPED...)` just before `abort()`
        stops = [i for i, ln in enumerate(lines) if re.search(r"\babort\(", ln) and "def " not in ln
                 and pos["prepare"] < i < pos["block_check"]]
        unpushed = [i + 1 for i in stops if not any("push_results(" in lines[j] for j in range(max(0, i - 2), i))]
        pos["stops_without_a_pushed_note"] = unpushed
        if unpushed:
            p.append(f"stops without a pushed note at lines {unpushed}")
        sdef = src[src.index("def stop("):src.index("def stop(") + 600]
        if "push_results(" not in sdef or "STOPPED" not in sdef or "abort(msg)" not in sdef:
            p.append("stop() does not push a STOPPED note and abort")
    return p, pos


def check_records(src: str, out_dir: str, runtime_path: str) -> tuple[list[str], dict]:
    """The cell's `check_python`, executed on real records: pass them, stop on a 3.12.3 one and on a missing one."""
    from harness.experiments.r4 import pyruntime
    fn = _section(src, "def check_python(", "def free_gb(")
    runtime = json.load(open(runtime_path))
    runs = sorted(f[:-len(".score.json")] for f in os.listdir(out_dir) if f.endswith(".score.json"))
    p, res = [], {"runs": len(runs)}

    def call(out):
        pushed, g = [], {}

        def abort(msg):
            raise Stop(msg)
        g.update(os=os, json=json, pyruntime=pyruntime, OUT=out, PY_RUNTIME=runtime, PYTHON_PINNED=pyruntime.PYTHON,
                 STAGE="preflight", CODE_COMMIT="preflight", abort=abort, push_results=lambda m: pushed.append(m))
        exec(fn, g)
        try:
            g["check_python"](runs, "preflight")
            return None, pushed
        except Stop as exc:
            return str(exc), pushed
    stop, pushed = call(out_dir)
    res["real_records"] = "passed" if stop is None and not pushed else f"stopped: {stop}"
    if stop is not None or pushed:
        p.append(f"check_python stops on the real records: {stop}")
    with tempfile.TemporaryDirectory() as tmp:
        for case in ("system_python", "missing_record"):
            d = os.path.join(tmp, case)
            os.makedirs(os.path.join(d, "final_state"))
            for r in runs:
                shutil.copy(os.path.join(out_dir, r + ".score.json"), d)
                shutil.copy(os.path.join(out_dir, "final_state", r + ".env.json"), os.path.join(d, "final_state"))
            victim = os.path.join(d, "final_state", runs[0] + ".env.json")
            if case == "system_python":
                rec = json.load(open(victim))
                rec.update(python_executable_version="3.12.3", python="3.12.3 (main, Aug 31 2026) [GCC 13.3.0]",
                           python_base_executable="/usr/bin/python3.12")
                json.dump(rec, open(victim, "w"))
            else:
                os.remove(victim)
            stop, pushed = call(d)
            ok = bool(stop) and pyruntime.PYTHON in stop and runs[0] in stop and len(pushed) == 1 and \
                "STOPPED" in pushed[0] and os.path.exists(os.path.join(d, "python_runtime.jsonl"))
            res[case] = {"stopped": bool(stop), "pushed": pushed, "message": (stop or "")[:300], "ok": ok}
            if not ok:
                p.append(f"check_python did not stop correctly on {case}")
    return p, res


def simulate_resume(src: str, g: dict, doc: dict, env_record: dict, runtime: dict) -> tuple[list[str], dict]:
    """The cell's run loop, executed for shard 1 with the agent runs replaced by a stub that writes each run's score
    file and environment record: first a session cut off after 5 runs (and a block left half done), then the resume.
    Every run must start exactly once, in the plan's order, and nothing already finished may start again."""
    from harness.experiments.r4 import pyruntime
    tasks_sect = _section(src, 'print("\\n[tasks] The frozen task file', "os.makedirs(BIG, exist_ok=True)")
    helpers = _section(src, "def run_id(", "def free_gb(")
    loop = _section(src, "deadline = CELL_START", "if rc != 3 and n_done() == N_RUNS:")
    p, started, skipped = [], [], []
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "out")
        os.makedirs(os.path.join(out, "final_state"))
        limit = {"n": 5}

        def module(args, label, name, push_while=False):
            arms = args[args.index("--versions") + 1:args.index("--model")]
            seed, tid = int(args[args.index("--seeds") + 1]), json.load(open(args[0]))["tasks"][0]["id"]
            for a in arms:
                if os.path.exists(os.path.join(out, f"{tid}__{a}__{seed}.score.json")):
                    skipped.append(f"{tid}__{a}__{seed}")   # as r3/pilot_run.py: a scored run is never started again
                    continue
                if limit["n"] == 0:
                    return 3                               # the session's deadline: the driver stops
                limit["n"] -= 1
                rid = f"{tid}__{a}__{seed}"
                started.append(rid)
                open(os.path.join(out, rid + ".score.json"), "w").write("{}")
                json.dump(dict(env_record, run=rid), open(os.path.join(out, "final_state", rid + ".env.json"), "w"))
            return 0

        def abort(msg):
            raise Stop(msg)
        pushes = []
        gl = {k: g[k] for k in ("TASKS", "TASKS_SHA", "TASKS_FILE_SHA", "ARMS", "SEEDS_FROZEN", "TOTAL_RUNS",
                                "N_SHARDS", "RUNS_PER_SHARD", "TURN_CAP", "MODEL_FLAGS", "SESSION_HOURS",
                                "STOP_MARGIN_MIN", "DISK_CLEAN_GB", "DISK_STOP_GB", "PYTHON_PINNED")}
        gl.update(SHARD_ID=1, SCE_DIR=ROOT, OUT=out, BIG=tmp, CACHE=tmp, PORT=0, STAGE="sim", CODE_COMMIT="sim",
                  abort=abort, stop=abort, json=json, hashlib=hashlib, os=os, time=__import__("time"),
                  print=lambda *a, **kw: None, pyruntime=pyruntime, PY_RUNTIME=runtime, module=module,
                  fetch=lambda name: "/nonexistent", free_gb=lambda: 100.0, clear_caches=lambda why: None,
                  push_results=lambda m: pushes.append(m), CELL_START=__import__("time").time())
        exec(tasks_sect, gl)
        exec(helpers, gl)
        exec(loop, gl)
        first = list(started)
        cut = {"rc": gl["rc"], "done": gl["n_done"]()}
        limit["n"] = 10 ** 6
        exec(loop, gl)                                     # the cell run again: the resume
        plan = [f"{t}__{a}__{s}" for t, s, a in ms_plan(doc)["1"]]
        res = {"first_session": {"started": len(first), **cut}, "resume": {"started": len(started) - len(first),
                                                                         "rc": gl["rc"], "done": gl["n_done"]()},
               "started_in_plan_order": started == plan, "duplicates": len(started) - len(set(started)),
               "pushes": len(pushes), "finished_runs_passed_again_and_skipped": skipped}
        if cut != {"rc": 3, "done": 5} or started != plan or res["duplicates"] or gl["n_done"]() != 24:
            p.append(f"resume simulation: {res}")
    return p, res


def _first_record(out_dir: str, runtime_path: str) -> tuple[dict, dict]:
    d = os.path.join(out_dir, "final_state")
    name = sorted(f for f in os.listdir(d) if f.endswith(".env.json"))[0]
    return json.load(open(os.path.join(d, name))), json.load(open(runtime_path))


def ms_plan(doc):
    from harness.experiments.r4.breadth import main_shards as ms
    return ms.plan(doc["tasks"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    ap.add_argument("--records", nargs=2, metavar=("OUT_DIR", "RUNTIME_JSON"))
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    doc, pkg, src = json.load(open(TASKS)), json.load(open(PACKAGE)), open(CELL).read()
    report, problems = {"cell_sha256": sha_file(CELL)}, []
    for name, fn in (("task_file", lambda: check_tasks(doc, pkg)),
                     ("cell_config", lambda: check_cell_config(cell_config(src), pkg)),
                     ("cell_shards", lambda: run_cell_shards(src, cell_config(src), doc)),
                     ("cell_order", lambda: check_order(src)),
                     *([("cell_check_python", lambda: check_records(src, *a.records)),
                        ("cell_resume", lambda: simulate_resume(src, cell_config(src), doc, *_first_record(*a.records)))]
                       if a.records else [])):
        p, info = fn()
        report[name] = info
        problems += [f"{name}: {x}" for x in p]
    report["problems"], report["ok"] = problems, not problems
    text = json.dumps(report, indent=1, sort_keys=True, default=str)
    if a.out:
        open(a.out, "w").write(text + "\n")
    print(json.dumps({"ok": report["ok"], "problems": problems, "cell_sha256": report["cell_sha256"],
                      "pinned": report["cell_config"]["pinned"], "config_sha256": report["cell_config"]["config_sha256"],
                      "config_sha256_unpinned": report["cell_config"]["config_sha256_unpinned"]}, indent=1))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
