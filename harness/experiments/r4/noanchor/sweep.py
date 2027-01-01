"""§16.21: the 72 × 3 sweep's logic (the Kaggle cell `kaggle/noanchor_v2_sweep_cell.py` calls it; tested locally).

**The plan (pre-registered in §16.18; seeds per §16.6: "the full sweep ... on seed 911"):**
- **Tasks:** v1's 27 frozen refactor tasks (`phase_b.phase_b_tasks()`, every family but bug-fix) and v2's 45
  (`frozen_prompts_v2.json` + `tasks_v2.json`, copied from the prep job into `harness/experiments/r4/noanchor/` in a
  reviewed commit), 72 in all, × `SEEDS` × both arms = 432 runs, every one with `--v2`.
- **Order:** seed by seed (all 72 tasks of seed 911 before any of 912, then 913). Inside a seed, the tasks go
  round-robin over the four families (`FAMILY_ORDER`), each family alternating pilot / held-out repositories with the
  repositories in turn (`v2_select.family_queue`, its locked tie-breaks), ties by task id. Each (task, seed) is a
  pair: both arms back-to-back, the arm that goes first alternating from pair to pair and flipping from seed to seed
  (`schedule`), so neither arm always runs first on a task.
- **Start states:** each task's dense-index state from v1's dataset (`noanchor-index-jina-v2`) or the new v2 one,
  resolved for all 72 before the model loads (`resolve_indexes`; any state in neither fails the cell).
- **The expected-test filter:** one file per task (`expected/<id>.json`), computed once on CPU before either arm runs
  (the prep job wrote v2's; v1's are computed by the cell if missing), read by both arms. After each pair,
  `filter_parity` checks both runs used the file as written (source `pre-step`, the same before / after / dropped).
- **Resume and the soft stop:** finished runs are their `.score.json`; a rerun restores the results folder from GitHub
  and continues with the first unfinished pair. No pair starts after `SOFT_STOP_H`, nor when its runs would not end
  before `HARD_STOP_H` at the slowest run time seen so far (`may_start`); a run still going at `KILL_H` is stopped
  (its attempt is logged; the next session runs it again). Kaggle's limit is 12 h; the stop leaves time for the audit
  and the final push. A run that failed `MAX_ATTEMPTS` times is not retried again (`attempts`).
- **Diagnostics** (`run_record`, `summarize`), per session and cumulative: checks 3 / 4 / 5 (the smoke audit's, per
  seed, `smoke_audit.audit(report_dir=...)`), PRISM_GW_U's gateway events (`not_in_start` changes, `target_unresolved`,
  `blocked_done_cap`, spurious commits), the filter parity, the cycle trigger (on a compacted read or not, an applied
  edit within 5 turns), `edit_file` mismatches, scratch-test use, and the outcome counts.
"""
from __future__ import annotations

import hashlib
import json
import os
import time

from harness.experiments.r4.noanchor.arms import ARMS, is_scratch

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
SEEDS = (911, 912, 913)
N_V1, N_V2 = 27, 45
FAMILY_ORDER = ("rename", "signature", "move", "delete")
FROZEN_V2 = os.path.join(ROOT, "harness/experiments/r4/noanchor/frozen_prompts_v2.json")
TASKS_V2 = os.path.join(ROOT, "harness/experiments/r4/noanchor/tasks_v2.json")
V1_INDEX_DATASET = "noanchor-index-jina-v2"
SOFT_STOP_H = 10.5               # no pair starts after this
HARD_STOP_H = 11.0               # ... nor when its runs would not end by this
KILL_H = 11.25                   # a run still going is stopped (results pushed well before Kaggle's 12 h)
DEFAULT_RUN_S = 1800             # the run-time estimate before any run of this sweep has finished
MAX_ATTEMPTS = 2                 # a run's attempts over all sessions (the first and one re-run)
EDIT_TOOLS = ("edit_file", "edit_lines")
EDIT_MISMATCH = "the text to replace was not found"


class SweepError(RuntimeError):
    """A pre-flight failure the cell stops on before any GPU time."""


# ------------------------------------------------------------------------------------------------ the tasks
def family_of(task: dict) -> str:
    f = task["noanchor"]["family"]
    return "rename" if f in ("rename", "rename_hidden") else f


def v1_tasks() -> list[dict]:
    from harness.experiments.r4.noanchor.phase_b import phase_b_tasks
    out = [t for t in phase_b_tasks() if t["noanchor"]["family"] != "bugfix"]
    for t in out:
        t["noanchor"]["set"] = "v1"
    return out


def v2_tasks(frozen_path: str = FROZEN_V2, tasks_path: str = TASKS_V2) -> list[dict]:
    """v2's 45 as Phase B tasks, as `phase_b.phase_b_tasks` makes v1's: the record with its prompt replaced by the
    frozen blind prompt, and the `noanchor` block (no A1 scoring in v2)."""
    fz = json.load(open(frozen_path))
    recs = {t["id"]: t for t in json.load(open(tasks_path))["tasks"]}
    out = []
    for p in fz["prompts"]:
        t = json.loads(json.dumps(recs[p["id"]]))
        t["original_prompt_sha"] = hashlib.sha256(t["prompt"].encode()).hexdigest()
        t["prompt"] = p["prompt"]
        t["noanchor"] = {"family": p["family"], "v2_family": p.get("v2_family"), "prompt_pass": int(p["prompt_pass"]),
                         "banned_hint_shown": bool(p.get("banned_hint_shown")), "hint_label": None,
                         "class_word_subset": p.get("class_rule") not in (None, "every_word"), "a1_scored": False,
                         "set": "v2", "pick_rank": p.get("pick_rank")}
        t["a1_scored"] = False
        out.append(t)
    return out


def sweep_tasks(v1: list[dict], v2: list[dict]) -> list[dict]:
    if len(v1) != N_V1 or len(v2) != N_V2:
        raise SweepError(f"{len(v1)} v1 + {len(v2)} v2 tasks; the pre-registration is {N_V1} + {N_V2}")
    ids = [t["id"] for t in v1 + v2]
    if len(set(ids)) != len(ids):
        raise SweepError(f"duplicate task ids: {sorted({i for i in ids if ids.count(i) > 1})}")
    bad = [t["id"] for t in v1 + v2 if family_of(t) not in FAMILY_ORDER]
    if bad:
        raise SweepError(f"not a refactor family: {bad}")
    return v1 + v2


def task_order(tasks: list[dict]) -> list[dict]:
    """Round-robin over `FAMILY_ORDER`; inside a family `v2_select.family_queue` (pilot / held-out alternating,
    repositories in turn), ties by task id."""
    from harness.experiments.r4.noanchor.refactor_inventory import HELD_OUT, PILOT
    from harness.experiments.r4.noanchor.v2_select import family_queue
    off = sorted({t["repo"] for t in tasks} - set(PILOT) - set(HELD_OUT))
    if off:
        raise SweepError(f"repositories in neither the pilot nor the held-out set: {off}")
    queues = {}
    for f in FAMILY_ORDER:
        rows = [{"repo": t["repo"], "callers": 0, "target": t["id"], "task": t} for t in tasks if family_of(t) == f]
        queues[f] = [r["task"] for r in family_queue(rows)]
    out = []
    while any(queues.values()):
        for f in FAMILY_ORDER:
            if queues[f]:
                out.append(queues[f].pop(0))
    return out


def schedule(tasks: list[dict], seeds=SEEDS, arms=ARMS) -> list[dict]:
    """The pairs, in run order: seed-major, `task_order` inside each seed. The first arm alternates inside each family
    (a family's k-th task in the order) and flips by seed, so in every seed and family each arm goes first on half
    the tasks (by pair index alone, with four families round-robin, a family would always get the same arm first)."""
    order = task_order(tasks)
    out = []
    for si, seed in enumerate(seeds):
        seen: dict[str, int] = {}
        for t in order:
            f = family_of(t)
            k = seen[f] = seen.get(f, -1) + 1
            a = list(arms) if (k + si) % 2 == 0 else list(reversed(arms))
            out.append({"seed": seed, "task": t["id"], "family": f, "repo": t["repo"], "arms": a})
    return out


def run_id(tid: str, arm: str, seed: int) -> str:
    return f"{tid}__{arm}__{seed}"


# ------------------------------------------------------------------------------------------------ the indexes
def index_dirs(root: str = "/kaggle/input") -> list[str]:
    """Every attached dense-index dataset folder (a `manifest.json` beside `<repo>/vectors.f16.npy`)."""
    import glob
    return sorted({os.path.dirname(m) for m in glob.glob(os.path.join(root, "**", "manifest.json"), recursive=True)
                   if glob.glob(os.path.join(os.path.dirname(m), "*", "vectors.f16.npy"))})


def pick_index_dirs(dirs: list[str], v1_name: str, v2_name: str) -> tuple[str, str]:
    """(v1's, v2's) index folder among the attached ones, by dataset name; both must be attached."""
    def one(name):
        hit = [d for d in dirs if name in d.split(os.sep)]
        if len(hit) != 1:
            raise SweepError(f"attach the dataset {name} (Add Input -> Datasets); found {dirs}")
        return hit[0]
    if v1_name == v2_name:
        raise SweepError("the v2 index must be a new dataset, not v1's")
    return one(v1_name), one(v2_name)


def resolve_indexes(tasks: list[dict], dirs: list[str]) -> dict[str, str]:
    """task id -> the index folder holding its start state (v1's first, then v2's: `v2_prep.index_dir_for`). Raises
    `SweepError` naming every task whose state is in none of them."""
    from harness.experiments.r4.noanchor.v2_prep import index_dir_for
    got = {t["id"]: index_dir_for(t, dirs) for t in tasks}
    missing = [f"{t['id']} ({t['repo']}@{t['parent'][:12]})" for t in tasks if got[t["id"]] is None]
    if missing:
        raise SweepError(f"{len(missing)} start state(s) in no attached index: {missing}")
    return got


# ------------------------------------------------------------------------------------------------ the filter
def collect_expected(tasks: list[dict], exp_dir: str, sources: list[str]) -> list[str]:
    """Copy each task's pre-computed filter (`<id>.json`, the first source that has it) into the sweep's `exp_dir`,
    once (a file already there is kept, so both arms of every seed read the same one). Returns the ids still missing
    (the cell computes those on CPU before either arm runs)."""
    import shutil
    os.makedirs(exp_dir, exist_ok=True)
    missing = []
    for t in tasks:
        dst = os.path.join(exp_dir, t["id"] + ".json")
        if os.path.exists(dst):
            continue
        src = next((os.path.join(s, t["id"] + ".json") for s in sources
                    if os.path.exists(os.path.join(s, t["id"] + ".json"))), None)
        if src is None:
            missing.append(t["id"])
        else:
            shutil.copy(src, dst)
    return missing


def filter_parity(out: str, exp_dir: str, tid: str, seed: int, arms=ARMS) -> dict:
    """Did both arms' runs of (task, seed) use the task's filter file as written? `ok` False on any difference (a run
    that computed its own, `in_run`; a before / after / dropped that differs from the file or between the arms)."""
    path = os.path.join(exp_dir, tid + ".json")
    f = json.load(open(path)) if os.path.exists(path) else None
    want = None if f is None else {k: f[k] for k in ("before", "after", "dropped")}
    got, problems = {}, []
    for a in arms:
        p = os.path.join(out, run_id(tid, a, seed) + ".score.json")
        if not os.path.exists(p):
            continue
        ef = json.load(open(p)).get("expected_filter")
        got[a] = None if ef is None else {k: ef.get(k) for k in ("source", "before", "after", "dropped")}
        if f is None:
            problems.append(f"{a}: no filter file")
        elif ef is None:
            problems.append(f"{a}: the run recorded no filter")
        else:
            if ef.get("source") != "pre-step":
                problems.append(f"{a}: source {ef.get('source')}")
            if {k: ef.get(k) for k in want} != want:
                problems.append(f"{a}: differs from the file")
    vals = [json.dumps(v, sort_keys=True) for v in got.values()]
    if len(set(vals)) > 1:
        problems.append("the arms differ")
    return {"task": tid, "seed": seed, "file": None if f is None else f"{f['before']} -> {f['after']}",
            "runs": sorted(got), "problems": problems, "ok": not problems}


# ------------------------------------------------------------------------------------------------ resume / stop
def done_runs(out: str) -> set[str]:
    return {f[: -len(".score.json")] for f in os.listdir(out) if f.endswith(".score.json")} if os.path.isdir(out) \
        else set()


def attempts(out: str) -> dict[str, list[dict]]:
    """The cell's per-attempt records (`pilot_runs.jsonl`), by run id."""
    p = os.path.join(out, "pilot_runs.jsonl")
    got: dict[str, list[dict]] = {}
    if os.path.exists(p):
        for x in open(p):
            r = json.loads(x)
            got.setdefault(r["run"], []).append(r)
    return got


def failed(recs: list[dict]) -> int:
    """Failed attempts: a non-zero exit that was not the soft stop's own kill (`killed`)."""
    return sum(1 for r in recs if r.get("rc") != 0 and not r.get("killed"))


def runs_to_do(pairs: list[dict], out: str) -> list[tuple[dict, str]]:
    """(pair, arm) still to run, in order: unfinished, and with fewer than `MAX_ATTEMPTS` failed attempts."""
    done, att = done_runs(out), attempts(out)
    todo = []
    for p in pairs:
        for a in p["arms"]:
            rid = run_id(p["task"], a, p["seed"])
            if rid not in done and failed(att.get(rid, [])) < MAX_ATTEMPTS:
                todo.append((p, a))
    return todo


def given_up(pairs: list[dict], out: str) -> list[str]:
    done, att = done_runs(out), attempts(out)
    return [run_id(p["task"], a, p["seed"]) for p in pairs for a in p["arms"]
            if run_id(p["task"], a, p["seed"]) not in done
            and failed(att.get(run_id(p["task"], a, p["seed"]), [])) >= MAX_ATTEMPTS]


def run_estimate(out: str) -> float:
    """The slowest finished run of this sweep so far (wall seconds), or `DEFAULT_RUN_S` before any."""
    secs = [r["seconds"] for rs in attempts(out).values() for r in rs if r.get("rc") == 0 and r.get("seconds")]
    return max(secs) if secs else DEFAULT_RUN_S


def may_start(elapsed_s: float, runs_left: int, est_s: float, soft_h: float = SOFT_STOP_H,
              hard_h: float = HARD_STOP_H) -> bool:
    """A pair (or the rest of one: `runs_left`) starts only before `soft_h`, and only if its runs end by `hard_h` at
    `est_s` each."""
    return elapsed_s < soft_h * 3600 and elapsed_s + runs_left * est_s <= hard_h * 3600


# ------------------------------------------------------------------------------------------------ diagnostics
def _text(rec: dict) -> str:
    return rec.get("output") if rec.get("output") is not None else rec.get("output_head", "") or ""


def run_record(out: str, rid: str) -> dict | None:
    """One finished run's sweep diagnostics, from its `.score.json` and turn log (CPU, cheap)."""
    p = os.path.join(out, rid + ".score.json")
    if not os.path.exists(p):
        return None
    res = json.load(open(p))
    log_p = os.path.join(out, rid + ".jsonl")
    calls = [json.loads(x) for x in open(log_p)] if os.path.exists(log_p) else []
    tid, arm, seed = rid.rsplit("__", 2)
    applied = [r["turn"] for r in calls if r.get("tool") in EDIT_TOOLS and _text(r).startswith(("edited", "created"))]
    cyc = res.get("cycle") or {}
    trig = [t for t in cyc.get("triggers", []) if t.get("turn") is not None]
    ev = (res.get("gateway") or {}).get("events") or []
    commits = [e for e in ev if e.get("type") == "target_commit"]
    score = res.get("score") or {}
    return {"run": rid, "task": tid, "arm": arm, "seed": int(seed), "outcome": res.get("outcome"),
            "end": res.get("end"), "turns": res.get("turns"), "done": bool(res.get("done_called")),
            "resolved": bool(score.get("resolved")) and res.get("stop") == "done",
            "zero_edit": not applied, "prompt_max": (res.get("prompt_guard") or {}).get("max_prompt"),
            "guard_error": any(x in str(res.get("end") or "") for x in ("PromptOverflow", "PromptShortfall")),
            "gateway": None if arm != "PRISM_GW_U" else {
                "commits": len(commits),
                "spurious": sum(1 for e in commits if e.get("in_start") is False),
                "not_in_start": sum(1 for e in ev if e.get("type") == "def_change" and e.get("status") == "not_in_start"),
                "target_unresolved": sum(1 for e in ev if e.get("type") == "target_unresolved"),
                "blocked_done_cap": sum(1 for e in ev if e.get("type") == "blocked_done_cap"),
                "done_blocks": sum(1 for r in calls if r.get("tool") == "done" and r.get("gateway_blocked"))},
            "cycle": {"fired": len(trig), "on_compacted": sum(bool(t.get("compacted")) for t in trig),
                      "uncompacted": sum(not t.get("compacted") for t in trig),
                      "edit_within_5": sum(1 for t in trig if any(t["turn"] < e <= t["turn"] + 5 for e in applied))},
            "edit_mismatches": sum(1 for r in calls if r.get("tool") == "edit_file" and EDIT_MISMATCH in _text(r)),
            "edit_calls": sum(1 for r in calls if r.get("tool") == "edit_file"),
            "scratch_created": sum(1 for r in calls if r.get("tool") in EDIT_TOOLS and _text(r).startswith("created")
                                   and is_scratch(str((r.get("args") or {}).get("path", "")))),
            "scratch_runs": sum(1 for r in calls if r.get("tool") == "run_tests"
                                and any(is_scratch(str(f)) for f in ((r.get("args") or {}).get("files") or []))),
            "scratch_removed": len(res.get("scratch_removed") or [])}


def summarize(records: list[dict], parity: list[dict] | None = None) -> dict:
    """Per-arm totals of `run_record`s (a session's, or all so far), plus the filter-parity failures."""
    out: dict = {"runs": len(records)}
    for a in ARMS:
        rs = [r for r in records if r["arm"] == a]
        out[a] = {"runs": len(rs), "resolved": sum(r["resolved"] for r in rs), "done": sum(r["done"] for r in rs),
                  "turn_cap": sum(r["end"] == "turn_cap" for r in rs), "zero_edit": sum(r["zero_edit"] for r in rs),
                  "guard_errors": sum(r["guard_error"] for r in rs),
                  "prompt_max": max([r["prompt_max"] for r in rs if r["prompt_max"]] or [None], key=lambda x: x or 0),
                  "cycle": {k: sum(r["cycle"][k] for r in rs) for k in ("fired", "on_compacted", "uncompacted",
                                                                       "edit_within_5")},
                  "edit_mismatches": sum(r["edit_mismatches"] for r in rs),
                  "edit_calls": sum(r["edit_calls"] for r in rs),
                  "scratch": {k: sum(r[k] for r in rs) for k in ("scratch_created", "scratch_runs", "scratch_removed")},
                  "outcomes": {o: sum(r["outcome"] == o for r in rs) for o in sorted({str(r["outcome"]) for r in rs})}}
    g = [r["gateway"] for r in records if r["gateway"] is not None]
    out["gateway"] = {k: sum(x[k] for x in g) for k in ("commits", "spurious", "not_in_start", "target_unresolved",
                                                       "blocked_done_cap", "done_blocks")}
    out["gateway"]["runs_with_spurious"] = [r["run"] for r in records if r["gateway"] and r["gateway"]["spurious"]]
    if parity is not None:
        out["filter_parity"] = {"pairs": len(parity), "failing": [p for p in parity if not p["ok"]]}
    return out


def session_log(out: str) -> list[dict]:
    p = os.path.join(out, "sessions.jsonl")
    return [json.loads(x) for x in open(p)] if os.path.exists(p) else []


def start_session(out: str, extra: dict | None = None) -> int:
    """Append this session's record; returns its number (1, 2, ...)."""
    n = len(session_log(out)) + 1
    with open(os.path.join(out, "sessions.jsonl"), "a") as fh:
        fh.write(json.dumps({"session": n, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                             "runs_done_at_start": len(done_runs(out)), **(extra or {})}) + "\n")
    return n


def merge_ollama_logs(out: str, dst_name: str = "ollama_server.log") -> int:
    """Every session's saved server log (`ollama/server_session<N>.log`) joined into `dst_name`, which the audit
    searches for `truncating input prompt` (check 3), so the count covers all sessions. Returns the sessions joined."""
    import glob
    logs = sorted(glob.glob(os.path.join(out, "ollama", "server_session*.log")),
                  key=lambda p: int(os.path.basename(p)[len("server_session"):-len(".log")]))
    with open(os.path.join(out, dst_name), "w") as fh:
        for p in logs:
            fh.write(f"===== {os.path.basename(p)} =====\n")
            fh.write(open(p, errors="replace").read())
    return len(logs)


def status_markdown(st: dict) -> str:
    """`SWEEP_STATUS.md`: the session's and the cumulative diagnostics, and checks 3 / 4 / 5 per seed."""
    L = [f"# No-anchor v2 sweep: session {st['session']}, {st['runs_done']}/{st['runs_total']} runs",
         "", f"- code `{str(st['code'])[:12]}`, config sha `{str(st['config_sha256'])[:12]}`, "
             f"cell {st['cell_seconds'] / 3600:.2f} h; stopped: {st['stopped'] or 'no (ran out of work)'}",
         f"- given up after {MAX_ATTEMPTS} failed attempts: {st['given_up'] or 'none'}", "",
         "## Checks 3 / 4 / 5 per seed (smoke_audit, cumulative)", "", "| seed | 3 context | 4 leaks | 5 gateway |",
         "|---|---|---|---|"]
    for seed, c in sorted(st["checks_by_seed"].items()):
        cell = {k: ("PASS" if v["pass"] else f"FAIL {v.get('runs_failing', '')}") for k, v in c.items()}
        L.append(f"| {seed} | {cell['3_context']} | {cell['4_leaks']} | {cell['5_gateway']} |")
    for title, s in (("This session", st["session_summary"]), ("Cumulative", st["cumulative"])):
        g = s["gateway"]
        L += ["", f"## {title} ({s['runs']} runs)", "",
              "| arm | runs | resolved | done | turn cap | zero-edit | guard errors | max prompt | cycle fired "
              "(compacted / not) | edit within 5 | edit_file mismatches / calls | scratch made / run / removed |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for a in ARMS:
            v = s[a]
            c, sc = v["cycle"], v["scratch"]
            L.append(f"| {a} | {v['runs']} | {v['resolved']} | {v['done']} | {v['turn_cap']} | {v['zero_edit']} | "
                     f"{v['guard_errors']} | {v['prompt_max']} | {c['fired']} ({c['on_compacted']} / "
                     f"{c['uncompacted']}) | {c['edit_within_5']} | {v['edit_mismatches']} / {v['edit_calls']} | "
                     f"{sc['scratch_created']} / {sc['scratch_runs']} / {sc['scratch_removed']} |")
        L += ["", f"PRISM_GW_U gateway: {g['commits']} commits, {g['spurious']} spurious "
                  f"({g['runs_with_spurious'] or 'none'}), {g['not_in_start']} `not_in_start` changes skipped, "
                  f"{g['target_unresolved']} `target_unresolved`, {g['blocked_done_cap']} `blocked_done_cap`, "
                  f"{g['done_blocks']} done blocks."]
        fp = s.get("filter_parity")
        if fp is not None:
            L.append(f"Expected-test filter parity: {fp['pairs']} pair checks, {len(fp['failing'])} failing"
                     + (f": {[(x['task'], x['seed'], x['problems']) for x in fp['failing'][:10]]}" if fp["failing"]
                        else "."))
    from harness.experiments.r4.noanchor.mechanisms import post_run_markdown
    return "\n".join(L) + "\n" + post_run_markdown(status=st)


# ------------------------------------------------------------------------------------------------ §16.22 pre-pin fixes
#: the encoder files an index run uses: fp32 for queries, fp16 for the index, the tokenizer. A manifest may list more
#: (v1's also records the unused `model_quantized.onnx`), so manifests are compared on these only.
USED_ENCODER_FILES = ("onnx/model.onnx", "onnx/model_fp16.onnx", "tokenizer.json")
GUARD_ERRORS = ("PromptOverflow", "PromptShortfall")
TRUNCATION = "truncating input prompt"


def plan_sha(states: dict) -> str:
    """The sha256 of an index plan's `states` (repo -> revisions), as its manifest records it."""
    return hashlib.sha256(json.dumps(states, sort_keys=True).encode()).hexdigest()


def identify_indexes(dirs: list[str], v1_plan: str, v2_plan: str) -> tuple[str, str]:
    """(v1's, v2's) index folder among the attached ones, by what each manifest says it holds (its plan's sha256), not
    by the dataset's name: any slug works, and a wrong or missing dataset is caught."""
    found: dict[str, list[str]] = {v1_plan: [], v2_plan: []}
    for d in dirs:
        try:
            p = plan_sha(json.load(open(os.path.join(d, "manifest.json")))["plan"]["states"])
        except (OSError, KeyError, ValueError):
            continue
        if p in found:
            found[p].append(d)
    for name, p in (("v1's (noanchor-index-jina-v2)", v1_plan), ("v2's (the prep job's new dataset)", v2_plan)):
        if len(found[p]) != 1:
            raise SweepError(f"attach {name} index exactly once (Add Input -> Datasets); found {found[p]} among {dirs}")
    if v1_plan == v2_plan:
        raise SweepError("the v2 index must be a new dataset, not v1's")
    return found[v1_plan][0], found[v2_plan][0]


def encoder_mismatch(m1: dict, m2: dict) -> list[str]:
    """The used encoder files whose sha256 differs between two index manifests (or is missing from either)."""
    a, b = m1["model"]["sha256"], m2["model"]["sha256"]
    return [f for f in USED_ENCODER_FILES if not a.get(f) or a.get(f) != b.get(f)] + \
        (["revision"] if m1["model"]["revision"] != m2["model"]["revision"] else [])


def run_failure(out: str, rid: str) -> tuple[str | None, str]:
    """A finished run that must stop the cell: (`guard`, end) for check 3's truncation guard (`PromptOverflow`,
    `PromptShortfall`), (`model`, end) for any other model error (Ollama itself failing), (None, "") otherwise. Such a
    run ends normally (exit 0, a `.score.json`), so without this it would count as done and never run again."""
    p = os.path.join(out, rid + ".score.json")
    if not os.path.exists(p):
        return None, ""
    end = str(json.load(open(p)).get("end") or "")
    if any(g in end for g in GUARD_ERRORS):
        return "guard", end
    if end.startswith("model_error"):
        return "model", end
    return None, ""


def quarantine(out: str, rid: str, kind: str) -> str | None:
    """Move every file of a run (its score too) to `attempts/<run>.<n>/` (`r3.attempts.keep`), so the next session
    runs it fresh: neither counted as done nor resumed from its final-state record."""
    import shutil
    from harness.experiments.r3.attempts import keep
    score = os.path.join(out, rid + ".score.json")
    dest = keep(out, rid, kind, move=True)
    if os.path.exists(score):
        if dest is None:
            dest = os.path.join(out, "attempts", f"{rid}.{kind}")
            os.makedirs(dest, exist_ok=True)
        shutil.move(score, os.path.join(dest, rid + ".score.json"))
    return dest


def truncations(log_path: str | None) -> int:
    """`truncating input prompt` lines in an Ollama server log (0 when there is none)."""
    if not log_path or not os.path.exists(log_path):
        return 0
    return sum(ln.count(TRUNCATION) for ln in open(log_path, errors="replace"))
