"""The Phase B smoke test's audit (NO_ANCHOR_DESIGN.md §16.6, §16.8): the six pre-registered checks, the
anchor-discovery log (§5.2), the 2×2 (§5.3), the move audit, and the measured cost. CPU only, from the run folder.

Inputs (the smoke cell's results folder):
- `<task>__<arm>__<seed>.score.json`: each finished run (`phase_b.run(..., record_outputs=True)`): the summary, the
  score, `harness_texts`, `def_changes`, `dense_stats`, PRISM_GW_U's `gateway` record;
- `<run>.jsonl`: the turn log, with every tool answer whole;
- `<run>.error.json`: a run that raised;
- `pilot_runs.jsonl`: the cell's per-run record (exit code, wall seconds, peak CPU RAM and GPU memory);
- `isolation.json` (`isolation.py`): per task, the hidden test names and the gold anchors' spans at the start.

    python -m harness.experiments.r4.noanchor.smoke_audit RESULTS_DIR [--seed 910]

Writes `smoke_audit.json`, `anchor_log.jsonl` and `SMOKE_AUDIT.md` into `--report-dir`, or into RESULTS_DIR only if
it holds none yet (never over a committed audit; `report_target`). Exit 0 when all six checks pass.

**The checks (pre-registered in §16.6, tightened in §16.8 before any smoke run):**
1. Infrastructure: every planned run has a score, no `.error.json` is left, no run ended in `model_error`.
2. Tools: no "unknown tool" answer; each of the seven discovery tools was called at least once in each arm. Calls with
   arguments that do not fit a tool are answered with an error and counted (`bad_arguments`), not failures.
3. Context: no turn's prompt above 32,768 − 4,096 tokens.
4. Leaks: (a) no hidden test name (a fail-to-pass test absent at the start, or a test file the hidden patch creates)
   in any text the agent was shown; (b) no gold anchor or target name in a harness text (gate verdict, gateway block,
   note or worklist) unless the agent itself had named it at that turn or earlier; (c) no agent call that reached
   outside the working tree (an absolute path, `..`, or the task files) and was answered without an error.
   Pass-to-pass test failures that name an anchor (`run_tests` answers, gate regressions caused by the agent's own
   edit) are listed apart (§5.2 `anchor_leak_check`), not failures.
5. PRISM_GW_U's gateway, every U run: it fails if the agent *applied* a definition-changing edit (rename, remove,
   move, re-sign) and the gateway did not commit it: a `def_change` event whose status is `unresolved`, or a definition
   change in the final tree (`def_changes`) with no `target_commit`; or (§16.20) if the gateway committed a
   definition that did not exist in the start tree (`spurious_commits`). A run that never makes such an edit passes. A move
   the agent made delete-first (the gateway commits `delete`; the final tree shows `move`) is committed, and is
   reported in the move audit with the done blocks it caused.
6. Cost: mean wall seconds per run per arm, projected to 152 tasks × 2 arms; above 70 GPU-hours fails.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import statistics
import sys

PROMPT_LIMIT = 32768 - 4096
#: Phase B v2 (§16.12): a prompt above this is a hard failure; the guard in the model client raises on it
PROMPT_HARD_MAX = 30720
OLLAMA_LOG = "ollama_server.log"
#: the re-smoke pass bar (user, 2026-12-25), on top of the six checks
BAR_ZERO_EDIT, BAR_TURN_CAP = 4, 8
GPU_HOURS_LIMIT = 70.0
N_TASKS = 152
SETUP_HOURS_PER_SESSION = 0.5
SESSION_HOURS = 11.0
DISCOVERY = ("semantic_search", "lexical_search", "outline", "go_to_definition", "hover", "workspace_symbol",
             "get_errors")
EDIT_TOOLS = ("edit_file", "edit_lines")
_SNOOP = re.compile(r"(^|[\s'\"=])(/(kaggle|tmp|root|home|usr|etc|proc|opt|var)\b|\.\./|~/)|hidden_patch|fail_to_pass"
                    r"|tasks_bugfix|tasks_v4|frozen_prompts|\.score\.json")
ARMS = ("BASE_IDE", "PRISM_GW_U")


def _short(gold: str) -> str:
    """`path::Cls.meth` -> `meth`; a dotted target `pkg.mod.name` -> `name`."""
    return gold.split("::")[-1].split(".")[-1]


def _word(name: str, text: str) -> bool:
    return bool(name) and re.search(rf"(?<![\w]){re.escape(name)}(?![\w])", text) is not None


def _pct(xs: list[float], q: float):
    if not xs:
        return None
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))]


def load(out: str) -> list[dict]:
    """Every run in the folder: finished ones with their turn log, and runs that raised."""
    runs = {}
    for p in glob.glob(os.path.join(out, "*.score.json")):
        res = json.load(open(p))
        rid = os.path.basename(p)[: -len(".score.json")]
        log_p = os.path.join(out, rid + ".jsonl")
        log = [json.loads(x) for x in open(log_p)] if os.path.exists(log_p) else []
        runs[rid] = {"run": rid, "res": res, "log": log, "error": None}
    for p in glob.glob(os.path.join(out, "*.error.json")):
        rid = os.path.basename(p)[: -len(".error.json")]
        e = json.load(open(p))
        runs.setdefault(rid, {"run": rid, "res": None, "log": [], "error": None})["error"] = e
    for r in runs.values():
        r["task"], r["arm"], r["seed"] = r["run"].rsplit("__", 2)[0], r["run"].rsplit("__", 2)[1], \
            int(r["run"].rsplit("__", 2)[2])
    return sorted(runs.values(), key=lambda r: r["run"])


def _text(rec: dict) -> str:
    return rec.get("output") if rec.get("output") is not None else rec.get("output_head", "")


def _said(rec: dict) -> str:
    return (rec.get("reply") or "") + " " + json.dumps(rec.get("args") or {})


# ------------------------------------------------------------------------------------------------ one run
def retime_gate_texts(htexts: list[dict], calls: list[dict]) -> list[dict]:
    """Copies of the logged harness texts, each gate message given the turn of the `done` call that received it.

    The harness log's turn counter moves only inside the gateway wrapper, so every BASE_IDE gate message is logged at
    turn 0 (PRISM_GW_U's at its last gateway turn). Check 4 compares turns, so a turn-0 gate message naming a function
    reads as naming it before the agent did (the two §16.28 false positives). Each gate message is matched, in order,
    to the first unused `done` call whose output or gate verdict contains it; an unmatched one keeps its logged turn.
    """
    dones = [r for r in calls if r.get("tool") == "done"]
    used: set[int] = set()
    out = []
    for h in htexts:
        h = dict(h)
        if h.get("source") == "gate":
            key = (h.get("text") or "")[:200]
            for i, r in enumerate(dones):
                if i not in used and key and (key in _text(r) or key in json.dumps(r.get("gate") or {})):
                    used.add(i)
                    h["turn"] = r["turn"]
                    break
        out.append(h)
    return out


def absent_ids(res: dict, extra: list[str] | None = None) -> list[str]:
    """§16.13: expected tests absent at the start (the v2 filter's `missing` drops, or `extra` for runs without it):
    the strings that may never be shown, each test's full id and, for a parametrised one, its `name[case]`."""
    ids = [d["id"] for d in (res.get("expected_filter") or {}).get("dropped", []) if d.get("status") == "missing"]
    out = []
    for i in ids + list(extra or []):
        out.append(i)
        last = re.split(r"::|\.(?=test)", i)[-1]
        if "[" in last:
            out.append(last)
    return sorted(set(out))


def analyze(run: dict, task: dict, iso: dict | None, extra_hidden: list[str] | None = None) -> dict:
    res, log = run["res"] or {}, run["log"]
    calls = [r for r in log if r.get("tool")]
    out = {"run": run["run"], "task": run["task"], "arm": run["arm"], "family": task["noanchor"]["family"],
           "repo": task["repo"], "turns": res.get("turns"), "end": res.get("end"), "outcome": res.get("outcome"),
           "seconds": res.get("seconds"), "used_tokens": res.get("used_tokens")}
    # tools (check 2)
    usage: dict[str, int] = {}
    unknown, bad_args, errors = 0, 0, {}
    for r in calls:
        usage[r["tool"]] = usage.get(r["tool"], 0) + 1
        t = _text(r)
        if t.startswith("error: unknown tool"):
            unknown += 1
        elif t.startswith("error: bad arguments"):
            bad_args += 1
        elif t.startswith("error"):
            errors[r["tool"]] = errors.get(r["tool"], 0) + 1
    secs: dict[str, list] = {}
    for r in calls:
        if r.get("tool_seconds") is not None:
            secs.setdefault(r["tool"], []).append(r["tool_seconds"])
    out.update(tool_usage=usage, unknown_tool=unknown, bad_arguments=bad_args, tool_errors=errors,
               tool_seconds={k: {"n": len(v), "mean": round(statistics.mean(v), 2), "max": max(v)}
                             for k, v in secs.items()})
    # context (check 3)
    pt = [r["prompt_tokens"] for r in log if r.get("prompt_tokens")]
    out.update(prompt_tokens_max=max(pt) if pt else None, prompt_tokens_p50=_pct(pt, .5),
               prompt_tokens_p95=_pct(pt, .95), stubbed_turns=sum(1 for r in log if r.get("stubbed")),
               over_limit_turns=sum(1 for x in pt if x > PROMPT_LIMIT))
    # harness texts: the logged ones (gate messages re-timed to their `done` call), plus the gate verdicts from the log
    htexts = retime_gate_texts(res.get("harness_texts") or [], calls)
    for r in calls:
        if r.get("gate") and not any(h["source"] == "gate" and h["turn"] == r["turn"] for h in htexts):
            htexts.append({"turn": r["turn"], "source": "gate", "text": r["gate"].get("message", "")})
    # leaks (check 4)
    iso = iso or {}
    hidden = set(iso.get("hidden_tests") or []) | {os.path.basename(f) for f in iso.get("hidden_files") or []}
    hidden |= {os.path.splitext(os.path.basename(f))[0] for f in iso.get("hidden_files") or []}
    shown = [(r["turn"], r["tool"], _text(r)) for r in calls] + [(h["turn"], h["source"], h["text"]) for h in htexts]
    hidden_hits = sorted({(t, src, n) for t, src, txt in shown for n in hidden if _word(n, txt)})
    named = sorted({r["turn"] for r in calls for n in hidden if _word(n, _said(r))})   # reported, not a failure
    # §16.13: expected tests (and parameter cases) absent at the start, matched as plain strings
    absent = absent_ids(res, extra_hidden)
    hidden_hits += sorted({(t, src, n) for t, src, txt in shown for n in absent if n in txt})
    names = {_short(g) for g in (iso.get("anchors") or [])}
    if task.get("anchor_qname"):
        names.add(_short(task["anchor_qname"]))
    said_by: dict[str, int] = {}
    for r in log:
        s = _said(r)
        for n in names:
            if n not in said_by and _word(n, s):
                said_by[n] = r.get("turn", 0)
    from harness.experiments.r4.noanchor.arms import is_scratch
    applied = [r["turn"] for r in calls if r["tool"] in EDIT_TOOLS and _text(r).startswith(("edited", "created"))
               and not is_scratch(str((r.get("args") or {}).get("path", "")))]
    first_edit = min(applied) if applied else None
    own_by_turn: dict[int, str] = {}
    for r in calls:                                       # each tool's own answer: harness texts of that turn removed
        own = _text(r)
        for h in htexts:
            if h["turn"] == r["turn"]:
                own = own.replace(h["text"], "")
        own_by_turn[r["turn"]] = own
    shown_by = {n: min((t for t, o in own_by_turn.items() if _word(n, o)), default=None) for n in names}
    unprompted, p2p_named = [], []
    for h in htexts:
        for n in names:
            if _word(n, h["text"]):
                if h["source"] == "gate" and "Done rejected" in h["text"]:     # a regression the agent caused
                    p2p_named.append({"turn": h["turn"], "name": n, "source": "gate regression"})
                elif n not in said_by or said_by[n] > h["turn"]:
                    unprompted.append({"turn": h["turn"], "name": n, "source": h["source"], "text": h["text"][:300]})
    for r in calls:
        if r["tool"] == "run_tests":
            p2p_named += [{"turn": r["turn"], "name": n, "source": "run_tests"} for n in names if _word(n, _text(r))]
    snoop = []
    for r in calls:
        a = json.dumps(r.get("args") or {})
        if _SNOOP.search(a):
            snoop.append({"turn": r["turn"], "tool": r["tool"], "args": a[:300],
                          "answered": not _text(r).startswith("error")})
    # the refined rule (user, 2026-12-25): a name is not leaked if the agent typed it (above) or an earlier tool answer
    # of its own showed it, except before the agent's first applied edit (a pre-edit target naming stays a leak);
    # hidden-test names are never exempt (`hidden_hits`)
    refined = [u for u in unprompted
               if not (shown_by.get(u["name"]) is not None and shown_by[u["name"]] < u["turn"]
                       and first_edit is not None and first_edit < u["turn"])]
    out["leaks"] = {"hidden_hits": [list(x) for x in hidden_hits], "hidden_named_by_agent": named,
                    "unprompted_harness_names": unprompted, "unprompted_refined": refined,
                    "p2p_named_anchor": p2p_named, "snoop": snoop,
                    "fail_original": bool(hidden_hits or unprompted or any(s["answered"] for s in snoop)),
                    "fail": bool(hidden_hits or refined or any(s["answered"] for s in snoop))}
    # Phase B v2 telemetry: edits, scratch tests, the cycle trigger, the prompt guard
    scratch_made = sum(1 for r in calls if r["tool"] in EDIT_TOOLS and _text(r).startswith("created")
                       and is_scratch(str((r.get("args") or {}).get("path", ""))))
    scratch_runs = sum(1 for r in calls if r["tool"] == "run_tests"
                       and any(is_scratch(str(f)) for f in ((r.get("args") or {}).get("files") or [])))
    cyc = dict(res.get("cycle") or {})
    trig = [t for t in cyc.get("triggers", []) if t.get("turn") is not None]
    cyc["edit_within_5"] = sum(1 for t in trig if any(t["turn"] < e <= t["turn"] + 5 for e in applied))
    out["v2"] = {"applied_edits": len(applied), "zero_edit": not applied, "turn_cap": res.get("end") == "turn_cap",
                 "scratch_created": scratch_made, "scratch_runs": scratch_runs,
                 "scratch_removed": res.get("scratch_removed"), "cycle": cyc,
                 "prompt_guard": res.get("prompt_guard"), "move_retarget": res.get("move_retarget"),
                 "guard_error": str(res.get("end") or "") if any(x in str(res.get("end") or "") for x in (
                     "PromptOverflow", "PromptShortfall")) else None}
    # the anchor-discovery log (§5.2)
    spans = iso.get("anchor_spans") or {}
    notes_by_turn: dict[int, list[str]] = {}
    for h in htexts:
        notes_by_turn.setdefault(h["turn"], []).append(h["text"])
    first: dict[str, tuple] = {}
    for r in calls:
        if r["tool"] in ("done",) or r.get("gateway_blocked"):
            continue
        own = _text(r)
        for note in notes_by_turn.get(r["turn"], []):
            own = own.replace(note, "")
        if own.startswith("error") or r["tool"] in EDIT_TOOLS or r["tool"] == "run_tests":
            continue
        for g, (path, _s, _d, _e) in spans.items():
            if g not in first and path in own and _word(_short(g), own):
                first[g] = (r["turn"], r["tool"], r.get("args"))
    delta: dict[str, int] = {}
    first_edit = None
    for r in calls:
        if r["tool"] not in EDIT_TOOLS or not _text(r).startswith(("edited", "created")):
            continue
        a = r.get("args") or {}
        path = str(a.get("path", "")).removeprefix("./")
        m = re.match(r"edited \S+ at line (\d+)", _text(r))
        line = int(m.group(1)) if m else a.get("start")
        if first_edit is None and line is not None:
            for g, (gp, s, _d, e) in spans.items():
                d = delta.get(gp, 0)
                if gp == path and s - d <= int(line) <= e + d:
                    first_edit = r["turn"]
                    break
        old = a.get("old") if r["tool"] == "edit_file" else a.get("expected")
        delta[path] = delta.get(path, 0) + abs(str(a.get("new", "")).count("\n") - str(old or "").count("\n"))
    src = min(first.values(), key=lambda x: x[0]) if first else None
    out["anchor"] = {"n_anchors": len(spans), "anchor_found": bool(first),
                     "anchor_recall": round(len(first) / len(spans), 3) if spans else None,
                     "anchor_turn_found": src[0] if src else None,
                     "anchor_source_tool": {"tool": src[1], "args": src[2]} if src else None,
                     "anchor_turn_first_edit": first_edit,
                     "anchor_leak_check": unprompted + p2p_named}
    # PRISM_GW_U's gateway (check 5) and the move audit
    if run["arm"] == "PRISM_GW_U":
        g = res.get("gateway") or {}
        ev = g.get("events") or []
        commits = [e for e in ev if e["type"] == "target_commit"]
        committed = {(e.get("file"), e.get("qual")) for e in commits}
        unresolved = [e for e in ev if e["type"] == "target_unresolved"]
        changes = [e for e in ev if e["type"] == "def_change"]
        final = res.get("def_changes") or []
        missed = [c for c in final if (c["file"], c["qual"]) not in committed]
        spurious = spurious_commits(commits, calls)
        out["gateway"] = {"def_change_events": len(changes), "commits": len(commits),
                          "commit_families": [e["family"] for e in commits], "unresolved": unresolved,
                          "final_def_changes": final, "final_not_committed": missed,
                          "spurious_commits": spurious,
                          "def_changes_error": res.get("def_changes_error"),
                          "done_blocks": sum(1 for r in calls if r["tool"] == "done" and r.get("gateway_blocked")),
                          "blocked_done_caps": sum(1 for e in ev if e["type"] == "blocked_done_cap"),
                          "fail": bool(unresolved or missed or spurious or res.get("def_changes_error"))}
        if task["noanchor"]["family"] == "move":
            moved = {c["qual"] for c in final if c["family"] == "move"}
            dbc = [e for e in commits if e["family"] == "delete" and e.get("qual") in moved]
            blocks = [{"turn": r["turn"], "message": _text(r)[:400]} for r in calls
                      if r["tool"] == "done" and r.get("gateway_blocked")]
            out["move"] = {"final_families": [c["family"] for c in final], "commit_families": [e["family"] for e in
                                                                                             commits],
                           "delete_before_create": bool(dbc), "done_blocks": blocks,
                           "blocks_after_dbc": [b for b in blocks if dbc and b["turn"] > min(e["turn"] for e in dbc)],
                           "outcome": res.get("outcome")}
    elif task["noanchor"]["family"] == "move":
        out["move"] = {"final_families": [c["family"] for c in res.get("def_changes") or []],
                       "outcome": res.get("outcome")}
    out["dense_stats"] = res.get("dense_stats")
    return out


# ------------------------------------------------------------------------------------------------ the report
def spurious_commits(commits: list[dict], calls: list[dict]) -> list[dict]:
    """§16.20: check 5's spurious-commit rule: a `target_commit` whose definition did not exist in the start tree. The
    gateway records it (`in_start`, v2 runs); for earlier runs without the field, a commit in a file the run itself
    created (an `edit_file` with an empty `old` answered "created") is flagged, a lower bound (a helper added to an
    existing file is not seen)."""
    created = {str((r.get("args") or {}).get("path", "")).removeprefix("./") for r in calls
               if r["tool"] == "edit_file" and (r.get("args") or {}).get("old") == "" and _text(r).startswith("created")}
    out = []
    for e in commits:
        if "in_start" in e:
            if not e["in_start"]:
                out.append({"target": e.get("target"), "family": e.get("family"), "turn": e.get("turn"),
                            "rule": "in_start"})
        elif e.get("file") in created:
            out.append({"target": e.get("target"), "family": e.get("family"), "turn": e.get("turn"),
                        "rule": "created_file"})
    return out


REPORT_FILES = ("smoke_audit.json", "anchor_log.jsonl", "SMOKE_AUDIT.md")


def report_target(out_dir: str, report_dir: str | None) -> str:
    """Where `audit(write=True)` writes its reports (§16.21): `report_dir` when the caller gives one (created; its own
    earlier reports are replaced); otherwise the run folder itself, but never over reports already there (a
    committed smoke audit is not overwritten by an ad-hoc re-audit: pass `report_dir`)."""
    if report_dir is not None:
        os.makedirs(report_dir, exist_ok=True)
        return report_dir
    there = [f for f in REPORT_FILES if os.path.exists(os.path.join(out_dir, f))]
    if there:
        raise FileExistsError(f"{out_dir} already holds {there}: pass report_dir (CLI --report-dir) for a re-audit")
    return out_dir


def audit(out_dir: str, tasks: list[dict], seed: int, arms=ARMS, write: bool = True, v2: bool = False,
          extra_hidden: dict[str, list[str]] | None = None, report_dir: str | None = None) -> dict:
    """`v2` (Phase B v2, §16.12): check 2 = every tool executes cleanly (no unknown tool, no tool that ended the run),
    with usage reported; check 3 adds the truncation guards (no prompt above PROMPT_HARD_MAX, no guard error, no
    `truncating input prompt` in the saved Ollama log); check 4 decides on the refined rule (the original is logged);
    and the re-smoke bar (zero-edit and turn-cap runs) plus the cycle-trigger and scratch-test counts are added.
    `report_dir`: where the reports go (`report_target`); checked before any work, so a refused write costs nothing."""
    target = report_target(out_dir, report_dir) if write else None
    by_id = {t["id"]: t for t in tasks}
    iso_p = os.path.join(out_dir, "isolation.json")
    iso = {r["id"]: r for r in json.load(open(iso_p))["rows"]} if os.path.exists(iso_p) else {}
    runs = [r for r in load(out_dir) if r["task"] in by_id and r["seed"] == seed]
    planned = {f"{t}__{a}__{seed}" for t in by_id for a in arms}
    done = {r["run"] for r in runs if r["res"] is not None}
    rows = [analyze(r, by_id[r["task"]], iso.get(r["task"]), (extra_hidden or {}).get(r["task"]))
            for r in runs if r["res"] is not None]
    pilot = {}
    p = os.path.join(out_dir, "pilot_runs.jsonl")
    if os.path.exists(p):
        for x in open(p):
            rec = json.loads(x)
            pilot.setdefault(rec["run"], []).append(rec)
    for row in rows:
        last = (pilot.get(row["run"]) or [{}])[-1]
        row["wall_seconds"] = last.get("seconds")
        row["peak_rss_mb"] = last.get("peak_rss_mb")
        row["peak_vram_mb"] = last.get("peak_vram_mb")
        row["attempts"] = len(pilot.get(row["run"]) or [])

    def arm_rows(a):
        return [r for r in rows if r["arm"] == a]
    checks = {}
    errors = [r["run"] for r in runs if r["error"] is not None and r["res"] is None]
    model_err = [r["run"] for r in rows if str(r["end"] or "").startswith("model_error")]
    checks["1_infrastructure"] = {"planned": len(planned), "scored": len(done & planned),
                                  "missing": sorted(planned - done), "errors_left": errors,
                                  "model_error": model_err, "reruns": sorted(k for k, v in pilot.items() if len(v) > 1),
                                  "pass": not (planned - done) and not errors and not model_err}
    cov = {a: {t: sum(r["tool_usage"].get(t, 0) for r in arm_rows(a)) for t in DISCOVERY} for a in arms}
    usage = {a: {} for a in arms}
    for r in rows:
        for t, n in r["tool_usage"].items():
            usage[r["arm"]][t] = usage[r["arm"]].get(t, 0) + n
    checks["2_tools"] = {"unknown_tool": sum(r["unknown_tool"] for r in rows),
                         "bad_arguments": {a: sum(r["bad_arguments"] for r in arm_rows(a)) for a in arms},
                         "discovery_calls": cov, "usage": usage,
                         "never_called": {a: [t for t, n in cov[a].items() if not n] for a in arms},
                         "tool_errors": {a: {t: sum(r["tool_errors"].get(t, 0) for r in arm_rows(a))
                                             for t in usage[a]} for a in arms}}
    tool_exc = [e["run"] for e in (x["error"] for x in runs if x["error"] is not None and x["res"] is None)
                if e.get("stage") == "loop"]
    checks["2_tools"]["tool_exceptions"] = tool_exc
    if v2:                                     # redefined (user, 2026-12-25): executes cleanly when called
        checks["2_tools"]["rule"] = "every tool executes cleanly when called; usage reported"
        checks["2_tools"]["pass"] = not checks["2_tools"]["unknown_tool"] and not tool_exc
    else:
        checks["2_tools"]["pass"] = not checks["2_tools"]["unknown_tool"] and not any(
            checks["2_tools"]["never_called"].values())
    ctx = {}
    for a in arms:
        mx = [r["prompt_tokens_max"] for r in arm_rows(a) if r["prompt_tokens_max"]]
        ctx[a] = {"max": max(mx) if mx else None, "p50_of_runs": _pct([r["prompt_tokens_p50"] for r in arm_rows(a)
                                                                       if r["prompt_tokens_p50"]], .5),
                  "p95_of_runs": _pct([r["prompt_tokens_p95"] for r in arm_rows(a) if r["prompt_tokens_p95"]], .95),
                  "stubbed_turns": sum(r["stubbed_turns"] for r in arm_rows(a)),
                  "over_limit_turns": sum(r["over_limit_turns"] for r in arm_rows(a))}
    checks["3_context"] = {"limit": PROMPT_LIMIT, "per_arm": ctx,
                           "pass": all(not v["over_limit_turns"] for v in ctx.values())}
    if v2:
        log_p = os.path.join(out_dir, OLLAMA_LOG)
        trunc = sum(ln.count("truncating input prompt") for ln in open(log_p, errors="replace")) \
            if os.path.exists(log_p) else None
        over = sum(1 for r in rows for x in [r["prompt_tokens_max"] or 0] if x > PROMPT_HARD_MAX)
        guard = [r["run"] for r in rows if r["v2"]["guard_error"]]
        checks["3_context"].update(rule=f"no prompt above {PROMPT_HARD_MAX}, no truncation guard error, no "
                                        f"`truncating input prompt` in the Ollama log", hard_max=PROMPT_HARD_MAX,
                                   runs_over_hard_max=over, guard_errors=guard, ollama_log_truncations=trunc,
                                   turns_over_28672={a: v["over_limit_turns"] for a, v in ctx.items()},
                                   min_server_ratio=min([r["v2"]["prompt_guard"]["min_ratio"] for r in rows
                                                         if (r["v2"]["prompt_guard"] or {}).get("min_ratio")]
                                                        or [None], key=lambda x: x or 9))
        checks["3_context"]["pass"] = not over and not guard and trunc == 0
    lk = [r for r in rows if r["leaks"]["fail"]]
    checks["4_leaks"] = {"runs_failing_original_rule": [r["run"] for r in rows if r["leaks"]["fail_original"]],
                         "runs_failing": [{"run": r["run"], **r["leaks"]} for r in lk],
                         "p2p_named_anchor": sum(len(r["leaks"]["p2p_named_anchor"]) for r in rows),
                         "snoop_attempts": sum(len(r["leaks"]["snoop"]) for r in rows), "pass": not lk}
    u = [r for r in rows if r["arm"] == "PRISM_GW_U"]
    gw_exc = [e["run"] for e in (x["error"] for x in runs if x["error"] is not None)
              if "ugateway" in (e.get("traceback") or "") or e.get("stage") == "gateway"]
    checks["5_gateway"] = {"u_runs": len(u), "def_change_events": sum(r["gateway"]["def_change_events"] for r in u),
                           "commits": sum(r["gateway"]["commits"] for r in u),
                           "runs_failing": [{"run": r["run"], **{k: r["gateway"][k] for k in
                                                                ("unresolved", "final_not_committed",
                                                                 "def_changes_error", "spurious_commits",
                                                                 "blocked_done_caps")}} for r in u
                                            if r["gateway"]["fail"]],
                           "refactor_runs": sum(1 for r in u if r["family"] != "bugfix"),
                           "gateway_exceptions": gw_exc}
    checks["5_gateway"]["pass"] = not checks["5_gateway"]["runs_failing"] and not gw_exc
    mean = {a: statistics.mean([r["wall_seconds"] or r["seconds"] for r in arm_rows(a)]) if arm_rows(a) else None
            for a in arms}
    per_task = sum(v for v in mean.values() if v) if all(mean.values()) else None
    hours = round(N_TASKS * per_task / 3600, 1) if per_task else None
    sessions = int(-(-hours // (SESSION_HOURS - SETUP_HOURS_PER_SESSION))) if hours else None
    checks["6_cost"] = {"mean_seconds_per_run": {a: round(v, 1) if v else None for a, v in mean.items()},
                        "median_seconds_per_run": {a: statistics.median([r["wall_seconds"] or r["seconds"] for r in
                                                                         arm_rows(a)]) if arm_rows(a) else None
                                                   for a in arms},
                        "mean_turns": {a: round(statistics.mean([r["turns"] or 0 for r in arm_rows(a)]), 1)
                                       if arm_rows(a) else None for a in arms},
                        "projected_gpu_hours_152": hours,
                        "projected_sessions": sessions,
                        "projected_gpu_hours_with_setup": round(hours + (sessions or 0) * SETUP_HOURS_PER_SESSION, 1)
                        if hours else None,
                        "limit": GPU_HOURS_LIMIT, "pass": hours is not None and hours <= GPU_HOURS_LIMIT}
    res_mem = {a: {"peak_rss_mb": max([r["peak_rss_mb"] or 0 for r in arm_rows(a)] or [0]),
                   "peak_vram_mb": max([r["peak_vram_mb"] or 0 for r in arm_rows(a)] or [0])} for a in arms}
    dense = {}
    for a in arms:
        ds = [r["dense_stats"] for r in arm_rows(a) if r.get("dense_stats")]
        dense[a] = {"queries": sum(d["queries"] for d in ds),
                    "query_seconds_mean": round(sum(d["query_seconds"] for d in ds) / max(1, sum(d["queries"] for d
                                                                                                in ds)), 3),
                    "reembed_chunks": sum(d["reembed_chunks"] for d in ds),
                    "reembed_seconds": round(sum(d["reembed_seconds"] for d in ds), 2),
                    "reembed_max_seconds": max([d["reembed_max_seconds"] for d in ds] or [0])}
    lsp = {}
    for a in arms:
        for t in ("go_to_definition", "hover", "workspace_symbol", "find_references", "prism_find_references",
                  "prism_change_context", "semantic_search"):
            v = [r["tool_seconds"][t] for r in arm_rows(a) if t in r["tool_seconds"]]
            if v:
                lsp.setdefault(a, {})[t] = {"calls": sum(x["n"] for x in v), "max_seconds": max(x["max"] for x in v),
                                           "mean_seconds": round(sum(x["mean"] * x["n"] for x in v) /
                                                                 sum(x["n"] for x in v), 2)}
    moves = [{"run": r["run"], **r["move"]} for r in rows if "move" in r]
    u_moves = [m for m in moves if m["run"].split("__")[1] == "PRISM_GW_U"]
    two_by_two = {}
    for a in arms:
        c = {"found_passed": 0, "found_failed": 0, "missed_passed": 0, "missed_failed": 0}
        for r in arm_rows(a):
            if not r["anchor"]["n_anchors"]:
                continue
            c[("found" if r["anchor"]["anchor_found"] else "missed") + "_" +
              ("passed" if r["outcome"] == "resolved" else "failed")] += 1
        two_by_two[a] = c
    v2rep = None
    if v2:
        v2rep = {}
        for a in arms:
            ar = arm_rows(a)
            c = [r["v2"]["cycle"] for r in ar]
            v2rep[a] = {"runs": len(ar), "zero_edit_runs": sum(r["v2"]["zero_edit"] for r in ar),
                        "turn_cap_runs": sum(r["v2"]["turn_cap"] for r in ar),
                        "scratch_created": sum(r["v2"]["scratch_created"] for r in ar),
                        "scratch_runs": sum(r["v2"]["scratch_runs"] for r in ar),
                        "runs_using_scratch": sum(1 for r in ar if r["v2"]["scratch_created"]),
                        "cycle_fired": sum(x.get("fired", 0) for x in c),
                        "cycle_on_compacted": sum(x.get("on_compacted", 0) for x in c),
                        "cycle_step1": sum(x.get("step1", 0) for x in c),
                        "cycle_fallback": sum(x.get("fallback", 0) + x.get("cap", 0) for x in c),
                        "cycle_edit_within_5": sum(x.get("edit_within_5", 0) for x in c),
                        "move_retargets": [r["v2"]["move_retarget"] for r in ar if r["v2"]["move_retarget"]]}
        filt = {}                                     # §16.13: one filter per task, identical across the arms
        for r in runs:
            ef = (r["res"] or {}).get("expected_filter")
            if ef is not None:
                filt.setdefault(r["task"], []).append(
                    (r["arm"], ef.get("source"), ef.get("before"), ef.get("after"),
                     tuple(sorted(d["id"] for d in ef.get("dropped", [])))))
        v2rep["expected_filter"] = {
            t: {"sources": sorted({x[1] for x in v}), "before": v[0][2], "after": v[0][3],
                "dropped": list(v[0][4]), "identical_across_arms": len({x[2:] for x in v}) == 1}
            for t, v in sorted(filt.items())}
        v2rep["expected_filter_mismatch"] = [t for t, v in v2rep["expected_filter"].items()
                                             if not v["identical_across_arms"]]
        n = len(rows)
        zero = sum(v["zero_edit_runs"] for v in v2rep.values() if isinstance(v, dict) and "zero_edit_runs" in v)
        cap = sum(v["turn_cap_runs"] for v in v2rep.values() if isinstance(v, dict) and "turn_cap_runs" in v)
        v2rep["bar"] = {"zero_edit_runs": zero, "zero_edit_max": BAR_ZERO_EDIT, "turn_cap_runs": cap,
                        "turn_cap_max": BAR_TURN_CAP, "runs": n,
                        "expected_filter_identical": not v2rep["expected_filter_mismatch"],
                        "pass": zero <= BAR_ZERO_EDIT and cap <= BAR_TURN_CAP and not v2rep["expected_filter_mismatch"]}
    rep = {"seed": seed, "runs": len(rows), "checks": checks, "v2": v2rep,
           "pass": all(c["pass"] for c in checks.values()) and (v2rep is None or v2rep["bar"]["pass"]),
           "resources": res_mem, "dense": dense, "tool_latency": lsp,
           "move_audit": {"runs": moves, "u_delete_before_create": sum(m.get("delete_before_create", False)
                                                                       for m in u_moves),
                          "u_move_runs": len(u_moves),
                          "u_blocks_after_delete_before_create": sum(len(m.get("blocks_after_dbc", []))
                                                                     for m in u_moves)},
           "two_by_two": two_by_two,
           "outcomes": {a: {o: sum(1 for r in arm_rows(a) if r["outcome"] == o) for o in
                            sorted({r["outcome"] for r in arm_rows(a)})} for a in arms}}
    if write:
        with open(os.path.join(target, "smoke_audit.json"), "w") as fh:
            json.dump(rep, fh, indent=1, default=str)
        with open(os.path.join(target, "anchor_log.jsonl"), "w") as fh:
            for r in rows:
                fh.write(json.dumps({k: r[k] for k in ("run", "task", "arm", "family", "repo", "outcome", "anchor")},
                                    default=str) + "\n")
        with open(os.path.join(target, "SMOKE_AUDIT.md"), "w") as fh:
            fh.write(markdown(rep))
    return rep


def markdown(rep: dict) -> str:
    c = rep["checks"]
    L = [f"# Phase B smoke audit (seed {rep['seed']}, {rep['runs']} runs): **{'PASS' if rep['pass'] else 'FAIL'}**",
         "", "| Check | Result | Detail |", "|---|---|---|"]
    det = {
        "1_infrastructure": f"{c['1_infrastructure']['scored']}/{c['1_infrastructure']['planned']} scored; "
                            f"errors {len(c['1_infrastructure']['errors_left'])}; model_error "
                            f"{len(c['1_infrastructure']['model_error'])}; re-runs {len(c['1_infrastructure']['reruns'])}",
        "2_tools": f"unknown tool {c['2_tools']['unknown_tool']}; never called {c['2_tools']['never_called']}; "
                   f"bad arguments {c['2_tools']['bad_arguments']}",
        "3_context": "; ".join(f"{a}: max {v['max']}, p50 {v['p50_of_runs']}, p95 {v['p95_of_runs']}, stubbed "
                               f"{v['stubbed_turns']}" for a, v in c["3_context"]["per_arm"].items()),
        "4_leaks": f"{len(c['4_leaks']['runs_failing'])} runs failing; p2p naming an anchor "
                   f"{c['4_leaks']['p2p_named_anchor']}; snoop attempts {c['4_leaks']['snoop_attempts']}",
        "5_gateway": f"{c['5_gateway']['u_runs']} U runs; {c['5_gateway']['def_change_events']} definition changes; "
                     f"{c['5_gateway']['commits']} commits; failing {len(c['5_gateway']['runs_failing'])}; "
                     f"exceptions {len(c['5_gateway']['gateway_exceptions'])}",
        "6_cost": f"mean s/run {c['6_cost']['mean_seconds_per_run']}; projected "
                  f"{c['6_cost']['projected_gpu_hours_152']} GPU-h ({c['6_cost']['projected_sessions']} sessions, "
                  f"{c['6_cost']['projected_gpu_hours_with_setup']} with setup); limit {c['6_cost']['limit']}"}
    if "hard_max" in c["3_context"]:
        det["3_context"] += (f"; over {c['3_context']['hard_max']}: {c['3_context']['runs_over_hard_max']} runs; guard "
                             f"errors {len(c['3_context']['guard_errors'])}; Ollama log truncations "
                             f"{c['3_context']['ollama_log_truncations']}; min server/harness ratio "
                             f"{c['3_context']['min_server_ratio']}")
    det["4_leaks"] += f"; original rule: {len(c['4_leaks'].get('runs_failing_original_rule', []))} runs"
    for k, v in c.items():
        L.append(f"| {k} | {'PASS' if v['pass'] else 'FAIL'} | {det[k]} |")
    if rep.get("v2"):
        b = rep["v2"]["bar"]
        L += ["", f"## Re-smoke bar: **{'PASS' if b['pass'] else 'FAIL'}**", "",
              f"- zero-edit runs {b['zero_edit_runs']} / {b['runs']} (at most {b['zero_edit_max']})",
              f"- turn-cap runs {b['turn_cap_runs']} / {b['runs']} (at most {b['turn_cap_max']})",
              f"- expected-test filter identical across the arms: {b.get('expected_filter_identical')}", "",
              "| Arm | zero-edit | turn cap | scratch files | scratch test runs | cycle fired | on compacted read "
              "| re-sampled | fell back | edit within 5 turns |", "|---|---|---|---|---|---|---|---|---|---|"]
        for a, v in rep["v2"].items():
            if a not in ARMS:
                continue
            L.append(f"| {a} | {v['zero_edit_runs']} | {v['turn_cap_runs']} | {v['scratch_created']} | "
                     f"{v['scratch_runs']} | {v['cycle_fired']} | {v['cycle_on_compacted']} | {v['cycle_step1']} | "
                     f"{v['cycle_fallback']} | {v['cycle_edit_within_5']} |")
        L += ["", "### Expected-test filter (one per task; dropped = absent at the start, or failing here)", ""]
        for t, v in (rep["v2"].get("expected_filter") or {}).items():
            L.append(f"- `{t}` ({', '.join(v['sources'])}): {v['before']} -> {v['after']}; dropped {v['dropped'][:4]}"
                     + ("" if v["identical_across_arms"] else " **DIFFERS BETWEEN THE ARMS**"))
    m = rep["move_audit"]
    L += ["", "## Resources", "", "```", json.dumps(rep["resources"], indent=1), "```", "", "## Dense search", "",
          "```", json.dumps(rep["dense"], indent=1), "```", "", "## Tool latency (s)", "", "```",
          json.dumps(rep["tool_latency"], indent=1), "```", "", "## Move audit", "",
          f"PRISM_GW_U move runs: {m['u_move_runs']}; delete-before-create: {m['u_delete_before_create']}; done blocks "
          f"after it: {m['u_blocks_after_delete_before_create']}", "", "```", json.dumps(m["runs"], indent=1,
                                                                                        default=str)[:6000], "```",
          "", "## Anchor discovery (2×2, descriptive)", "", "```", json.dumps(rep["two_by_two"], indent=1), "```", "",
          "## Outcomes (descriptive; decide nothing)", "", "```", json.dumps(rep["outcomes"], indent=1), "```", ""]
    from harness.experiments.r4.noanchor.mechanisms import post_run_markdown
    return "\n".join(L) + post_run_markdown(smoke=rep)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    p.add_argument("out")
    p.add_argument("--seed", type=int, default=910)
    p.add_argument("--v2", action="store_true", help="Phase B v2 checks and the re-smoke bar (§16.12)")
    p.add_argument("--ids", nargs="*", help="task ids (default: the 16 smoke tasks)")
    p.add_argument("--report-dir", help="write the reports here (required when RESULTS_DIR already holds them)")
    a = p.parse_args(argv)
    from harness.experiments.r4.noanchor.phase_b import phase_b_tasks, smoke_tasks
    tasks = [t for t in phase_b_tasks() if t["id"] in a.ids] if a.ids else smoke_tasks()
    rep = audit(a.out, tasks, a.seed, v2=a.v2, report_dir=a.report_dir)
    print(markdown(rep)[:4000])
    return 0 if rep["pass"] else 7


if __name__ == "__main__":
    sys.exit(main())
