"""Offline R3 replay (docs/r4/OFFLINE_R3_REPLAY.md). Read-only: no model, no harness change.

    python -B docs/r4/offline_r3/replay.py CLONES_DIR WORK_DIR OUT.jsonl [--jobs N]

For each logged run, the recorded edit calls are replayed with the harness's own edit functions (`SharedTools`, with
the run's own harness config) on a scratch worktree of the recorded start state. After every applied edit, the
existing R3 binding check (`r4/binding_check.check_tree`) runs exactly as the done gate calls it: files changed since
the start, start texts vs now. Its findings, its runtime, and whether the edited Python file parses are recorded. At
the end the replayed tree is checked against the recorded `final_tree` (fidelity).
"""
import fcntl, glob, json, os, subprocess, sys, time
from multiprocessing import Pool

SCE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path[:0] = [SCE, os.path.join(SCE, "src")]
R4 = os.path.join(SCE, "reports", "r4")
TASKS = {t["id"]: t for t in json.load(open(os.path.join(SCE, "harness/experiments/r4/breadth/tasks.json")))["tasks"]}
EDITS = ("edit_file", "edit_lines")
SETS = {"v2_breadth": "v2_breadth_shard*/*.score.json", "v3_stage_b V3S1": "v3_stage_b_shard*/V3S1/*.score.json"}


def read(p):
    try:
        with open(p, encoding="utf8", errors="replace") as fh:
            return fh.read()
    except (FileNotFoundError, IsADirectoryError):
        return None


def git(*a, cwd=None, check=True, inp=None):
    return subprocess.run(["git", *a], cwd=cwd, check=check, capture_output=True, input=inp)


def locked(clone, fn):
    with open(os.path.join(clone, ".git", "replay.lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            return fn()
        finally:
            fcntl.flock(lk, fcntl.LOCK_UN)


def one(args):
    score_path, clones, workroot, label = args
    from harness.experiments.r3.shared_tools import SharedTools
    from harness.experiments.r3.runner import snapshot_tree
    from harness.experiments.r4.binding_check import check_tree
    s = json.load(open(score_path))
    out_dir = os.path.dirname(score_path)
    run = os.path.basename(score_path)[: -len(".score.json")]
    rec = json.load(open(os.path.join(out_dir, "final_state", run + ".final.json")))
    task = TASKS[s["task"]]
    hc = s.get("harness_config")
    if not hc:                                   # a run at its version's registered defaults records no config
        from harness.experiments.r3 import harness_version as hv
        hc = {1: hv.V1, 2: hv.V2, 3: hv.V3}[int(s.get("harness_version") or 1)].record()
    clone = os.path.join(clones, task["repo"])
    work = os.path.join(workroot, label.replace(" ", "_") + "__" + run)
    subprocess.run(["rm", "-rf", work])
    locked(clone, lambda: git("-C", clone, "worktree", "add", "-q", "--detach", work, rec["parent"]))
    res = {"set": label, "run": run, "task": s["task"], "arm": s["version"], "seed": s["seed"],
           "resolved": bool(s["score"].get("resolved")), "end": s.get("end"), "turns": s.get("turns"), "edits": []}
    try:
        data = open(os.path.join(out_dir, "final_state", rec["start_patch"]["file"]), "rb").read()
        if data:
            git("apply", "--binary", "--whitespace=nowarn", "-", cwd=work, inp=data)
        res["start_ok"] = snapshot_tree(work) == rec["start_tree"]
        start_paths = git("ls-files", cwd=work).stdout.decode().split()
        start_text = {}
        tools = SharedTools(work, None, [], feedback=True, guards=True, edit_fix=True,
                            edit_feedback=bool(hc.get("edit_feedback")), line_edit=bool(hc.get("line_edit")))
        T = [json.loads(l) for l in open(os.path.join(out_dir, run + ".jsonl")) if l.strip()]
        res["done_turns"] = [t["turn"] for t in T if t.get("tool") == "done"]
        res["r3_fired_at_done"] = [t["turn"] for t in T if "bound differently than at the start" in
                                   (t.get("output_head") or "")]
        for t in T:
            tool, a = t.get("tool"), t.get("args") or {}
            head = t.get("output_head") or ""
            if tool not in EDITS or t.get("loop_refused") or t.get("gateway_blocked") or \
                    head.startswith("PRISM gateway: not applied"):
                continue
            rel = a.get("path") or ""
            p = os.path.join(work, rel)
            before = read(p)
            if rel not in start_text:
                start_text[rel] = before
            try:
                tools.call(tool, **{k: v for k, v in a.items() if k != "confirm"})
            except Exception:
                pass
            after = read(p)
            if after is None or after == before:
                continue
            now_paths = git("ls-files", "--cached", "--others", "--exclude-standard", cwd=work).stdout.decode().split()
            changed = sorted(f for f, txt in start_text.items() if f.endswith(".py") and read(os.path.join(work, f)) != txt)
            t0 = time.time()
            try:
                found = check_tree(work, lambda f: start_text[f] if f in start_text else read(os.path.join(work, f)),
                                   changed, sorted(set(now_paths) | set(start_paths)))
                err = None
            except Exception as exc:
                found, err = [], f"{type(exc).__name__}: {exc}"[:200]
            dt = time.time() - t0
            parses = None
            if rel.endswith(".py"):
                import ast
                try:
                    ast.parse(after)
                    parses = True
                except SyntaxError:
                    parses = False
            res["edits"].append({"turn": t["turn"], "file": rel, "seconds": round(dt, 3), "parses": parses,
                                 "error": err, "findings": [[f.kind, f.file, f.definition, f.name, f.before, f.now]
                                                            for f in found]})
        res["final_ok"] = snapshot_tree(work) == rec["final_tree"]
    except Exception as exc:
        res["replay_error"] = f"{type(exc).__name__}: {exc}"[:300]
    finally:
        locked(clone, lambda: git("-C", clone, "worktree", "remove", "--force", work, check=False))
        subprocess.run(["rm", "-rf", work])
    return res


def main():
    clones, workroot, out = sys.argv[1:4]
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 3
    os.makedirs(workroot, exist_ok=True)
    todo = [(p, clones, workroot, lab) for lab, g in SETS.items() for p in sorted(glob.glob(os.path.join(R4, g)))]
    with open(out, "w") as fh, Pool(jobs) as pool:
        for i, r in enumerate(pool.imap_unordered(one, todo), 1):
            fh.write(json.dumps(r) + "\n")
            fh.flush()
            print(i, len(todo), r["run"], r.get("final_ok"), r.get("replay_error", ""), flush=True)


if __name__ == "__main__":
    main()
