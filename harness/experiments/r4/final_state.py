"""Each run's final repository state, kept for the breadth study's offline quality evaluation (`breadth/FINAL_STATE.md`).

**Why:** the runner removes each run's worktree once the run is scored, so without this record the code a run leaves
behind exists only as its transcript's edits. The quality evaluation, a separate secondary evaluation run offline
after the runs, needs the final state itself.

**Recording only.** `record` runs after the agent's loop has ended and before the review and scoring. It reads the
worktree through a temporary git index (`runner.snapshot_tree`) and writes only into `OUT/final_state/`. Nothing the
model sees, nothing in the worktree and nothing in the score file changes.

**What is written, per run** (`<run>` = `<task>__<arm>__<seed>`, as the score file's name):

| File | Content |
|---|---|
| `final_state/<run>.start.patch` | `git diff --binary --full-index --no-renames` from the task's `parent` to the start state the run began from (the start patch, the environment set-up's files that are not ignored, the after-index patch) |
| `final_state/<run>.final.patch` | the same diff from the start state to the final state: everything the run changed |
| `final_state/<run>.final.json` | the run, task, arm and seed; `parent`; the start and final tree hashes; each patch's sha256 and size; the files the final patch changes; the format version |

The trees are made as the scorer makes them: tracked and untracked files, ignored files and the harness's `.r3-*`
files left out. So the final patch holds exactly the changes the scorer's `agent_files` lists.

**Reconstruction** (`reconstruct`): a fresh worktree at `parent`; the start patch applied, then its tree must equal the
recorded start tree; the final patch applied, then its tree must equal the recorded final tree. Git's tree hashes are
content hashes, so equal trees mean byte-identical files, names and modes.

    python -B -m harness.experiments.r4.final_state verify OUT_DIR NAME=CLONE ...   # every record in OUT_DIR
    python -B -m harness.experiments.r4.final_state verify OUT_DIR NAME=CLONE ... --rescore TASKS.json CACHE

    python -B -m harness.experiments.r4.final_state compare OUT_WITH OUT_WITHOUT     # recording changes nothing

**Comparing** (`compare`): the same runs with and without the record; score files, run summaries and transcripts
must be equal once wall-clock times and scratch-folder names are normalised.

**Re-scoring** (`rescore`, `--rescore`): the reconstructed final state's environment set up as the runner does, then
the runner's own `score`; its result must equal the score file's `score`, and the outcome derived from it the score
file's `outcome`.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

FORMAT = 1
SUBDIR = "final_state"


def _git(*args: str, cwd: str, input_text: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, input=input_text, capture_output=True, text=True, check=True)


def _diff(work: str, a: str, b: str) -> bytes:
    """Bytes, never decoded: a file need not be UTF-8."""
    return subprocess.run(["git", "diff", "--binary", "--full-index", "--no-renames", "--no-color", "--no-ext-diff", a,
                           b], cwd=work, capture_output=True, check=True).stdout


def _write_json(path: str, obj) -> None:
    """Written whole or not at all (a temporary file, then a rename): a resume trusts that `final.json` exists only
    once both patches are complete."""
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=1)
    os.replace(tmp, path)


def record(work: str, out: str, run_id: str, task: dict, version: str, seed: int, start_tree: str,
           post_loop: dict | None = None) -> dict:
    """Write the run's start and final patches and their record into `OUT/final_state/`; return the record.
    `post_loop`: what the runner computes from the run's live objects after the loop (`edit_fixes`, PRISM's `history`
    record), kept so that a resumed run's score file holds them as the original attempt's would."""
    from harness.experiments.r3.runner import snapshot_tree
    final_tree = snapshot_tree(work)
    parent_tree = _git("rev-parse", f"{task['parent']}^{{tree}}", cwd=work).stdout.strip()
    start_patch, final_patch = _diff(work, parent_tree, start_tree), _diff(work, start_tree, final_tree)
    d = os.path.join(out, SUBDIR)
    os.makedirs(d, exist_ok=True)
    rec = {"format": FORMAT, "run": run_id, "task": task["id"], "version": version, "seed": seed,
           "parent": task["parent"], "parent_tree": parent_tree, "start_tree": start_tree, "final_tree": final_tree}
    for kind, data in (("start", start_patch), ("final", final_patch)):
        with open(os.path.join(d, f"{run_id}.{kind}.patch"), "wb") as fh:
            fh.write(data)
        rec[f"{kind}_patch"] = {"file": f"{run_id}.{kind}.patch", "sha256": hashlib.sha256(data).hexdigest(),
                                "bytes": len(data)}
    rec["final_files"] = sorted(set(re.findall(rb"^diff --git a/(\S+) b/", final_patch, re.M)))
    rec["final_files"] = [f.decode("utf8", "surrogateescape") for f in rec["final_files"]]
    rec["post_loop"] = post_loop or {}
    _write_json(os.path.join(d, f"{run_id}.final.json"), rec)       # last: the record exists only when complete
    return rec


def environment(env, work: str) -> dict:
    """The run's environment, as built for it (`r3/pybuild.py`): Python, uv, the platform, the install steps and
    the installed packages. Read after the loop; the install is never changed by a run (its editable install is the
    checkout itself)."""
    import platform

    def out(cmd):
        try:
            r = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=120)
            return r.stdout.strip() if r.returncode == 0 else None
        except (OSError, subprocess.TimeoutExpired):
            return None
    py = getattr(env, "py", None)
    raw = out(["uv", "pip", "freeze", "-p", py]) if py else None
    # the editable install is the run's own checkout, at its random scratch path: kept apart, the path normalised, so
    # the hash identifies the installed packages alone (equal for every run built from the same start)
    lines = (raw or "").splitlines()
    here = "file://" + os.path.realpath(work)
    editable = [ln.replace(here, "file://<worktree>").replace("file://" + work, "file://<worktree>")
                for ln in lines if ln.startswith("-e ")]
    freeze = "\n".join(ln for ln in lines if not ln.startswith("-e ")) if raw is not None else None
    return {"format": FORMAT,
            "python": out([py, "-c", "import sys; print(sys.version)"]) if py else None,
            "python_executable_version": out([py, "-c", "import platform; print(platform.python_version())"])
            if py else None,
            # the interpreter the run's venv was made from (r4/pyruntime.py: the managed CPython 3.12.13), for audit
            "python_base_executable": out([py, "-c", "import os, sys; print(os.path.realpath(sys._base_executable))"])
            if py else None,
            "python_requested": getattr(env, "python_version", None),
            "python_spec": (getattr(env, "d", None) or {}).get("python_spec"),
            "uv": out(["uv", "--version"]),
            "platform": {"system": platform.system(), "release": platform.release(), "machine": platform.machine(),
                         "libc": " ".join(platform.libc_ver()).strip() or None, "platform": platform.platform()},
            "install_strategy": getattr(env, "strategy", None),
            "install_steps": [{"step": x.get("step"), "rc": x.get("rc")} for x in getattr(env, "log", [])],
            "freeze": freeze, "editable": editable,
            "freeze_sha256": hashlib.sha256(freeze.encode()).hexdigest() if freeze is not None else None}


def restore(work: str, out: str, rec: dict, start_tree: str) -> None:
    """Make `work`, a fresh start state, the run's recorded final state (a resume); raise unless both trees are the
    recorded ones, so a resumed run is scored on its final state or not at all."""
    from harness.experiments.r3.runner import snapshot_tree
    if start_tree != rec["start_tree"]:
        raise RuntimeError(f"resume: the rebuilt start tree {start_tree} is not the recorded {rec['start_tree']}")
    d = os.path.join(out, SUBDIR)
    data = open(os.path.join(d, rec["final_patch"]["file"]), "rb").read()
    if hashlib.sha256(data).hexdigest() != rec["final_patch"]["sha256"]:
        raise RuntimeError("resume: the final patch is not the recorded one")
    if data:
        subprocess.run(["git", "apply", "--binary", "--whitespace=nowarn", "-"], cwd=work, input=data,
                       capture_output=True, check=True)
    got = snapshot_tree(work)
    if got != rec["final_tree"]:
        raise RuntimeError(f"resume: the restored tree {got} is not the recorded final tree {rec['final_tree']}")


def record_or_note(work: str, out: str, run_id: str, task: dict, version: str, seed: int, start_tree: str,
                   post_loop: dict | None = None, env=None) -> None:
    """`record` and the environment record (`<run>.env.json`), each never fatal to the run, and independent of each
    other: a failure is written to `OUT/final_state/<run>.error.json` (`{"run", "errors": [{"part", "error"}]}`), and
    the run goes on to be scored as it would without the record."""
    d = os.path.join(out, SUBDIR)
    os.makedirs(d, exist_ok=True)
    errors = []
    if env is not None:
        try:
            _write_json(os.path.join(d, f"{run_id}.env.json"), {"run": run_id, **environment(env, work)})
        except Exception as exc:
            errors.append({"part": "environment", "error": f"{type(exc).__name__}: {exc}"[:2000]})
    try:
        record(work, out, run_id, task, version, seed, start_tree, post_loop)
    except Exception as exc:
        errors.append({"part": "final_state", "error": f"{type(exc).__name__}: {exc}"[:2000]})
    if errors:
        with open(os.path.join(d, f"{run_id}.error.json"), "w") as fh:
            json.dump({"run": run_id, "errors": errors}, fh, indent=1)


def reconstruct(clone: str, out: str, rec: dict, work: str) -> dict:
    """Rebuild the run's start and final states in a new worktree `work` of `clone`, checking both tree hashes. The
    worktree is left at the final state for the caller (who removes it)."""
    from harness.experiments.r3.runner import snapshot_tree
    d = os.path.join(out, SUBDIR)
    res = {"run": rec["run"]}
    for kind in ("start", "final"):
        data = open(os.path.join(d, rec[f"{kind}_patch"]["file"]), "rb").read()
        res[f"{kind}_patch_sha_ok"] = hashlib.sha256(data).hexdigest() == rec[f"{kind}_patch"]["sha256"]
    subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, rec["parent"]], check=True,
                   capture_output=True)
    for kind in ("start", "final"):
        data = open(os.path.join(d, rec[f"{kind}_patch"]["file"]), "rb").read()
        if data:
            subprocess.run(["git", "apply", "--binary", "--whitespace=nowarn", "-"], cwd=work, input=data,
                           capture_output=True, check=True)
        tree = snapshot_tree(work)
        res[f"{kind}_tree_ok"] = tree == rec[f"{kind}_tree"]
    res["ok"] = all(v for k, v in res.items() if k.endswith("_ok"))
    return res


def rescore(clone: str, out: str, rec: dict, task: dict, cache: str, work: str) -> dict:
    """Reconstruct the run's final state, set its environment up as the runner does, and score it with the runner's own
    scorer; compare with the run's score file. The scorer's result is compared whole (`score`); so is the outcome
    from it. The worktree `work` is left for the caller to remove."""
    from harness.experiments.r3.runner import outcome, score
    from harness.experiments.r3.shared_tools import make_env
    res = reconstruct(clone, out, rec, work)
    if not res["ok"]:
        return {**res, "score_equal": False}
    env = make_env(clone, task["parent"], work, cache)
    env.setup()
    original = json.load(open(os.path.join(out, rec["run"] + ".score.json")))
    again = score(task, work, env, rec["start_tree"])
    res["score_equal"] = again == original.get("score")
    res["outcome_equal"] = outcome({**original, "score": again}) == original.get("outcome")
    if not res["score_equal"]:
        res["score_diff"] = sorted(k for k in set(again) | set(original.get("score") or {})
                                   if again.get(k) != (original.get("score") or {}).get(k))
    res["resolved"] = again.get("resolved")
    return res


def verify(out: str, clones: dict, tasks: dict | None = None, cache: str | None = None) -> list[dict]:
    """Reconstruct every record in `OUT/final_state/` and check its hashes; with `tasks` and `cache`, also re-score."""
    d = os.path.join(out, SUBDIR)
    results = []
    for name in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not name.endswith(".final.json"):
            continue
        rec = json.load(open(os.path.join(d, name)))
        task = (tasks or {}).get(rec["task"])
        clone = clones.get(task["repo"]) if task else None
        if clone is None:                              # the run's repository, found by its commit
            clone = next((c for c in clones.values() if subprocess.run(
                ["git", "-C", c, "cat-file", "-e", rec["parent"] + "^{commit}"], capture_output=True).returncode == 0),
                None)
        tmp = tempfile.mkdtemp(prefix="fs_verify_")
        work = os.path.join(tmp, "w")
        try:
            if clone is None:
                results.append({"run": rec["run"], "ok": False, "error": "no clone"})
            elif task is not None and cache:
                results.append(rescore(clone, out, rec, task, cache, work))
            else:
                results.append(reconstruct(clone, out, rec, work))
        finally:
            subprocess.run(["git", "-C", clone or ".", "worktree", "remove", "--force", work], capture_output=True)
            subprocess.run(["git", "-C", clone or ".", "worktree", "prune"], capture_output=True)
            subprocess.run(["rm", "-rf", tmp])
    return results


# what differs between any two runs of the same script, recording or not: wall-clock times, process memory and the
# scratch folder's random name (`tempfile.mkdtemp`). Hashes are never normalised: a differing hash is reported.
_TIMING = re.compile(r"(^|_)(seconds|elapsed|time|duration|wall|s|ms|rss_mb)$|^rss_mb$")
_SCRATCH = re.compile(r"/(?:r3run|r3gate|tmp)[\w.-]*?_[A-Za-z0-9_]{6,}(?=/)")


def _normalise(x):
    if isinstance(x, dict):
        return {_SCRATCH.sub("/<scratch>", k): ("<t>" if _TIMING.search(k) and isinstance(v, (int, float))
                                                else _normalise(v)) for k, v in x.items()}   # test ids are keys
    if isinstance(x, list):
        return [_normalise(v) for v in x]
    if isinstance(x, str):
        return _SCRATCH.sub("/<scratch>", x)
    return x


def _diff_paths(x, y, path="") -> set[str]:
    """The fields where `x` and `y` differ, list positions written `[]`."""
    if type(x) is not type(y):
        return {path}
    if isinstance(x, dict):
        return set().union(*(_diff_paths(x.get(k), y.get(k), f"{path}.{k}") for k in set(x) | set(y))) if x or y \
            else set()
    if isinstance(x, list):
        out = {path + " (length)"} if len(x) != len(y) else set()
        return out.union(*(_diff_paths(p, q, path + "[]") for p, q in zip(x, y)))
    return set() if x == y else {path}


def compare(a: str, b: str) -> dict:
    """Run by run, folder `a` (with the record) against folder `b` (without): the score files, run summaries and
    transcripts, each normalised (timings, memory, scratch names); each differing file is listed with its differing
    fields. `a` alone may hold `final_state/`."""
    names = sorted(n for n in set(os.listdir(a)) | set(os.listdir(b))
                   if n.endswith((".score.json", ".jsonl")) or (n.endswith(".json") and n.count("__") == 2))
    rows, only = [], sorted(set(os.listdir(a)) ^ set(os.listdir(b)))
    for n in names:
        pa, pb = os.path.join(a, n), os.path.join(b, n)
        if not (os.path.exists(pa) and os.path.exists(pb)):
            rows.append({"file": n, "equal": False, "why": "missing on one side"})
            continue
        if n.endswith(".jsonl"):
            xa = [_normalise(json.loads(x)) for x in open(pa)]
            xb = [_normalise(json.loads(x)) for x in open(pb)]
        else:
            xa, xb = _normalise(json.load(open(pa))), _normalise(json.load(open(pb)))
        rows.append({"file": n, "equal": xa == xb, **({"lines": len(xa)} if n.endswith(".jsonl") else {}),
                     **({"fields": sorted(_diff_paths(xa, xb))} if xa != xb else {})})
    return {"files": len(rows), "equal": sum(r["equal"] for r in rows), "different": [r for r in rows if not r["equal"]],
            "only_on_one_side": [n for n in only if n != SUBDIR]}


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if argv and argv[0] == "compare":                  # compare OUT_WITH OUT_WITHOUT
        rep = compare(argv[1], argv[2])
        print(json.dumps(rep, indent=1))
        return 0 if not rep["different"] and not rep["only_on_one_side"] else 1
    if not argv or argv[0] != "verify":
        print(__doc__)
        return 2
    args, tasks, cache = argv[1:], None, None
    if "--rescore" in args:                            # --rescore TASKS.json CACHE
        i = args.index("--rescore")
        tasks = {t["id"]: t for t in json.load(open(args[i + 1]))["tasks"]}
        cache = args[i + 2]
        args = args[:i] + args[i + 3:]
    out, clones = args[0], {c.split("=", 1)[0]: os.path.abspath(c.split("=", 1)[1]) for c in args[1:]}
    results = verify(out, clones, tasks, cache)
    for r in results:
        print(json.dumps(r))
    bad = [r for r in results if not r["ok"] or r.get("score_equal") is False or r.get("outcome_equal") is False]
    print(f"{len(results) - len(bad)} of {len(results)} records reconstruct to their recorded trees"
          + (" and re-score to their recorded scores" if tasks else ""))
    return 1 if bad or not results else 0


if __name__ == "__main__":
    sys.exit(main())
