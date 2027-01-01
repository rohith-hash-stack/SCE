"""Merge the no-anchor v2 sweep's base folder and its 6 shard folders into one, verified (NO_ANCHOR_DESIGN.md §16.27).

Sources (read with `git archive`, never from a checkout, so nothing on disk is changed):
- the base: `phase_b/sweep_v2/` at the base commit `bc582b4f` (188 runs);
- shard k: `phase_b/sweep_v2_shard<k>/` at `--ref` (the branch tip after the shards pushed).

Checks (any failure exits non-zero, and nothing is written):
- the shard plan (`docs/r4/phase4/sweep_shards/shard_plan.json`) is unchanged and matches the base;
- the base folder at `--ref` still holds exactly the base commit's runs (nobody ran the original cell meanwhile);
- every shard's runs are runs of its own planned pairs; no run is in two sources;
- together: exactly the 432 runs of the schedule (216 pairs, both arms each): 0 duplicates, 0 missing
  (`--allow-incomplete` reports the missing ones and stops before writing);
- every shard's `expected/` is byte-identical to the base's, and the filter parity of all 216 pairs holds in the merged
  folder (`sweep.filter_parity`).

Output (`--out`, default `phase_b/sweep_v2_final/`): the base folder's files, each shard's run files (score, turn log,
loop summary, `final_state/`, `attempts/`), the folder-level logs joined with a `source` field (`pilot_runs.jsonl`,
`filter_parity.jsonl`, `sessions.jsonl`, `environment.jsonl`, `python_runtime.jsonl`), every session's Ollama log
(`ollama/`, a shard's as `shard<k>_server_session<N>.log`) joined into `ollama_server.log`, the audit of each seed
(`audit/seed_<s>/`), `SWEEP_STATUS.md`, and `merge_report.json`.

    python3 scripts/merge_sweep_shards.py                       # after `git fetch origin feature/option3-contract-axis`
    python3 scripts/merge_sweep_shards.py --allow-incomplete    # progress check while shards run (writes nothing)
"""
from __future__ import annotations

import argparse
import filecmp
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "src")]
PLAN = os.path.join(ROOT, "docs/r4/phase4/sweep_shards/shard_plan.json")
BASE_RESULTS = "reports/task_general/phase4/noanchor/phase_b/sweep_v2"
DEFAULT_OUT = "reports/task_general/phase4/noanchor/phase_b/sweep_v2_final"
LOGS = ("pilot_runs.jsonl", "filter_parity.jsonl", "sessions.jsonl", "environment.jsonl", "python_runtime.jsonl")
FOLDER_LEVEL = set(LOGS) | {"runs.log", "SWEEP_STATUS.md", "SHARD_STATUS.md", "sweep_status.jsonl", "schedule.json",
                            "shard_pairs.json", "index_for.json", "isolation.json", "preflight.json", "ollama_server.log",
                            "smoke_audit.json", "anchor_log.jsonl", "SMOKE_AUDIT.md", "STOPPED.json", "HALT.json"}
RUN_RE = re.compile(r"^(?P<rid>[^/]+__(?:BASE_IDE|PRISM_GW_U)__\d+)\.")


class MergeError(RuntimeError):
    pass


def _git(*args, check=True):
    return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True, check=check)


def extract(ref: str, path: str, dest: str) -> str | None:
    """`path` at `ref`, extracted under `dest`; the folder's local path, or None when `ref` has no such folder."""
    if _git("cat-file", "-e", f"{ref}:{path}", check=False).returncode != 0:
        return None
    os.makedirs(dest, exist_ok=True)
    arch = subprocess.run(["git", "-C", ROOT, "archive", ref, path], capture_output=True, check=True)
    subprocess.run(["tar", "-x", "-C", dest], input=arch.stdout, check=True)
    return os.path.join(dest, path)


def done_runs(folder: str | None) -> set[str]:
    if not folder or not os.path.isdir(folder):
        return set()
    return {f[: -len(".score.json")] for f in os.listdir(folder) if f.endswith(".score.json")}


def planned(plan: dict) -> tuple[dict[str, set[str]], dict[str, str]]:
    """Per shard, its planned run ids; and run id -> shard."""
    per, owner = {}, {}
    for k, pairs in plan["shards"].items():
        per[k] = {f"{p['task']}__{a}__{p['seed']}" for p in pairs for a in p["arms"]}
        for r in per[k]:
            owner[r] = k
    return per, owner


def schedule_runs() -> list[str]:
    from harness.experiments.r4.noanchor import sweep as SW
    tasks = SW.sweep_tasks(SW.v1_tasks(), SW.v2_tasks())
    return [SW.run_id(p["task"], a, p["seed"]) for p in SW.schedule(tasks) for a in p["arms"]]


def verify(base: str, base_at_ref: str | None, shards: dict[str, str | None], plan: dict,
           allow_incomplete: bool = False, sched: list[str] | None = None) -> dict:
    """The accounting checks (no file is written). Raises MergeError; returns the report."""
    sys.path[:0] = [os.path.join(ROOT, "docs/r4/phase4/sweep_shards")]
    import make_shard_plan as MP
    if MP.plan_sha(plan["shards"]) != plan["shards_sha256"]:
        raise MergeError("shard_plan.json was edited: its shards no longer match shards_sha256")
    sched = schedule_runs() if sched is None else sched     # `sched`: tests only (a smaller schedule)
    n_total = len(set(sched))
    per, owner = planned(plan)
    base_done = done_runs(base)
    problems = []
    if len(sched) != n_total or (n_total != 432 and sched is None):
        problems.append(f"the schedule has {n_total} runs, expected 432")
    if len(base_done) != plan["finished_runs"] or base_done & set(owner):
        problems.append(f"base: {len(base_done)} runs (plan says {plan['finished_runs']}), "
                        f"{len(base_done & set(owner))} of them in the shard plan")
    if base_at_ref is not None and done_runs(base_at_ref) != base_done:
        problems.append(f"the base folder at the merge ref differs from the base commit: "
                        f"{sorted(done_runs(base_at_ref) ^ base_done)[:6]}")
    seen: dict[str, str] = {r: "base" for r in base_done}
    dups, outside, by_shard = [], [], {}
    for k in sorted(shards, key=int):
        got = done_runs(shards[k])
        by_shard[k] = {"planned": len(per[k]), "done": len(got & per[k])}
        outside += [(k, r) for r in sorted(got - per[k])]
        for r in got:
            if r in seen:
                dups.append((r, seen[r], f"shard{k}"))
            seen.setdefault(r, f"shard{k}")
    if outside:
        problems.append(f"runs outside their shard's plan: {outside[:6]}")
    if dups:
        problems.append(f"duplicate runs: {dups[:6]}")
    missing = sorted(set(sched) - set(seen))
    extra = sorted(set(seen) - set(sched))
    if extra:
        problems.append(f"runs not in the schedule: {extra[:6]}")
    for k, d in shards.items():
        exp_b, exp_s = os.path.join(base, "expected"), os.path.join(d, "expected") if d else None
        if d and done_runs(d):
            if not exp_s or not os.path.isdir(exp_s):
                problems.append(f"shard {k} has runs but no expected/ folder")
            else:
                cmp = filecmp.dircmp(exp_b, exp_s)
                if cmp.left_only or cmp.right_only or cmp.diff_files:
                    problems.append(f"shard {k}'s expected/ differs from the base's: "
                                    f"{(cmp.left_only + cmp.right_only + cmp.diff_files)[:6]}")
    report = {"schedule_runs": len(set(sched)), "base_runs": len(base_done), "shard_runs": by_shard,
              "union": len(set(seen) & set(sched)), "duplicates": len(dups), "missing": len(missing),
              "missing_runs": missing, "problems": problems}
    if problems:
        raise MergeError("; ".join(problems))
    if missing and not allow_incomplete:
        raise MergeError(f"{len(missing)} runs missing (e.g. {missing[:4]}); finish those shards first "
                         f"(--allow-incomplete reports progress)")
    return report


def merge(base: str, shards: dict[str, str | None], out: str, plan: dict, pairs: list[dict] | None = None) -> dict:
    """Write the merged folder (after `verify`); returns the parity, audit and status summary."""
    from harness.experiments.r4.noanchor import smoke_audit as SA
    from harness.experiments.r4.noanchor import sweep as SW
    if os.path.exists(out):
        raise MergeError(f"{out} exists: remove it (or pass another --out) to merge again")
    shutil.copytree(base, out, ignore=shutil.ignore_patterns("SWEEP_STATUS.md", "sweep_status.jsonl", "audit",
                                                              "ollama_server.log", *LOGS))
    for name in LOGS:                                       # the folder-level logs, each line tagged with its source
        with open(os.path.join(out, name), "w") as fh:
            for src, folder in [("base", base)] + [(f"shard{k}", shards[k]) for k in sorted(shards, key=int)]:
                p = os.path.join(folder, name) if folder else None
                if p and os.path.exists(p):
                    for ln in open(p):
                        if ln.strip():
                            fh.write(json.dumps({**json.loads(ln), "source": src}) + "\n")
    for k in sorted(shards, key=int):
        d = shards[k]
        if not d:
            continue
        for path in glob.glob(os.path.join(d, "**", "*"), recursive=True):
            if os.path.isdir(path):
                continue
            rel = os.path.relpath(path, d)
            top = rel.split(os.sep)[0]
            name = os.path.basename(rel)
            if top in ("final_state", "attempts") or (os.sep not in rel and RUN_RE.match(name)):
                dst = os.path.join(out, rel)
                if os.path.exists(dst):
                    raise MergeError(f"{rel} from shard {k} would overwrite an existing file")
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(path, dst)
            elif top == "ollama":
                os.makedirs(os.path.join(out, "ollama"), exist_ok=True)
                shutil.copy2(path, os.path.join(out, "ollama", f"shard{k}_{name}"))
            elif name == "runs.log":
                with open(os.path.join(out, "runs.log"), "a") as fh:
                    fh.write(f"\n===== shard {k} =====\n" + open(path, errors="replace").read())
    logs = sorted(glob.glob(os.path.join(out, "ollama", "*.log")))
    with open(os.path.join(out, SA.OLLAMA_LOG), "w") as fh:  # every session's server log, for check 3
        for p in logs:
            fh.write(f"===== {os.path.basename(p)} =====\n" + open(p, errors="replace").read())
    tasks = SW.sweep_tasks(SW.v1_tasks(), SW.v2_tasks())
    pairs = SW.schedule(tasks) if pairs is None else pairs   # `pairs`: tests only (a smaller schedule)
    if len(SW.done_runs(out)) != 2 * len(pairs):
        raise MergeError(f"the merged folder holds {len(SW.done_runs(out))} runs, not {2 * len(pairs)}")
    parity = [SW.filter_parity(out, os.path.join(out, "expected"), p["task"], p["seed"]) for p in pairs]
    bad = [p for p in parity if not p["ok"]]
    if bad:
        raise MergeError(f"filter parity fails on {len(bad)} pairs: {[(p['task'], p['seed'], p['problems']) for p in bad[:4]]}")
    audits = {}
    for seed in sorted({p["seed"] for p in pairs}):
        rep = SA.audit(out, tasks, seed, v2=True, report_dir=os.path.join(out, "audit", f"seed_{seed}"))
        audits[seed] = {k: {"pass": rep["checks"][k]["pass"]} for k in ("3_context", "4_leaks", "5_gateway")}
        audits[seed]["5_gateway"]["runs_failing"] = [x["run"] for x in rep["checks"]["5_gateway"]["runs_failing"]]
        audits[seed]["4_leaks"]["runs_failing"] = [x["run"] for x in rep["checks"]["4_leaks"]["runs_failing"]]
    runs = [json.loads(x) for x in open(os.path.join(out, "pilot_runs.jsonl"))]
    records = [x for x in (SW.run_record(out, r) for r in sorted(SW.done_runs(out))) if x]
    summary = SW.summarize(records, parity)
    status = {"session": "merged (base + 6 shards)", "code": plan["code_commit"],
              "config_sha256": next((json.loads(x).get("config_sha256") for x in open(os.path.join(out, "sessions.jsonl"))),
                                    None), "runs_done": 2 * len(pairs), "runs_total": 2 * len(pairs), "stopped": None,
              "given_up": SW.given_up(pairs, out), "cell_seconds": sum(r.get("seconds", 0) for r in runs),
              "checks_by_seed": audits, "session_summary": summary, "cumulative": summary}
    open(os.path.join(out, "SWEEP_STATUS.md"), "w").write(
        f"# Merged: base `{plan['base_commit'][:8]}` + {plan['num_shards']} shards (plan `{plan['shards_sha256'][:12]}`)\n\n"
        "The `cell` hours below are the sum of every run's wall time.\n\n" + SW.status_markdown(status))
    return {"parity_pairs": len(parity), "parity_failing": 0, "audits": audits, "runs": 2 * len(pairs)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    ap.add_argument("--ref", default="origin/feature/option3-contract-axis", help="where the shard folders are")
    ap.add_argument("--plan", default=PLAN)
    ap.add_argument("--out", default=os.path.join(ROOT, DEFAULT_OUT))
    ap.add_argument("--allow-incomplete", action="store_true", help="report progress; write nothing")
    ap.add_argument("--from-dirs", nargs="+", metavar="DIR",
                    help="tests: the base folder, then shard 0..N-1 folders (instead of git)")
    a = ap.parse_args(argv)
    plan = json.load(open(a.plan))
    with tempfile.TemporaryDirectory() as tmp:
        if a.from_dirs:
            base, base_at_ref = a.from_dirs[0], None
            shards = {str(k): d for k, d in enumerate(a.from_dirs[1:])}
            shards.update({str(k): None for k in range(plan["num_shards"]) if str(k) not in shards})
        else:
            base = extract(plan["base_commit"], plan["base_results"], os.path.join(tmp, "base"))
            base_at_ref = extract(a.ref, plan["base_results"], os.path.join(tmp, "base_at_ref"))
            shards = {str(k): extract(a.ref, f"{plan['base_results']}_shard{k}", os.path.join(tmp, f"shard{k}"))
                      for k in range(plan["num_shards"])}
        try:
            rep = verify(base, base_at_ref, shards, plan, allow_incomplete=a.allow_incomplete)
            print(json.dumps({k: v for k, v in rep.items() if k != "missing_runs"}, indent=1))
            if a.allow_incomplete or rep["missing"]:       # progress mode never writes, complete or not
                print(f"{'incomplete: ' + str(rep['missing']) + ' runs to go' if rep['missing'] else 'complete'}; "
                      "nothing written (progress check)")
                return 0
            res = merge(base, shards, a.out, plan)
        except MergeError as exc:
            print(f"[MERGE FAILED] {exc}", file=sys.stderr)
            return 2
        rep.update(res, ref=a.ref, base_commit=plan["base_commit"], plan_sha256=plan["shards_sha256"],
                   ref_commit=None if a.from_dirs else _git("rev-parse", a.ref).stdout.strip())
        json.dump(rep, open(os.path.join(a.out, "merge_report.json"), "w"), indent=1, default=str)
        print(f"[ok] merged 432 runs into {a.out}: 0 duplicates, 0 missing, parity 216/216, "
              f"checks by seed {json.dumps(res['audits'])[:300]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
