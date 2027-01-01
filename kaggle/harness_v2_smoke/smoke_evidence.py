# ===== smoke_evidence (begin) =====
"""Harness V2 smoke test: evidence extraction from the run files (read-only; changes nothing).

    python -B smoke_evidence.py RUNS_DIR SCE_DIR [--out evidence.json] [--expect-version 2]

Reads each run's `<run>.json` (summary), `.jsonl` (turn log), `.score.json` (the unchanged scorer) and
`final_state/<run>.env.json`, and the task file in SCE_DIR (to rebuild the turn-1 prompt). It reports facts, never a
verdict: the A1-A13 classifications are made in the report from these facts.

What the turn log holds (loop.py at 6518539d): replies, tool calls, flags (`loop_refused`, `reshow`, `recovery_note`,
`gate`, `gateway` interventions with R2's `possible_open`/`limits`), and only the first 300 characters of each tool
output (`output_head`). Full prompts and outputs are not logged in the approved configuration (`record_full` has no
CLI flag). The system prompt is verified exactly through the turn-1 `prompt_sha`, rebuilt from the code.
"""
import hashlib
import json
import os
import re
import sys

CHALLENGE_PREFIX = "Done not yet accepted: the task's checks pass, but names used by code you moved or changed"
OLD_REFUSAL = "Its answer is in your history"            # V1's wording; V2 must never use it
RESHOW = "Its answer is repeated below once"
PRISM_TERMS = re.compile(r"prism|gateway|possible reference|resolved place|known discovery limit", re.I)
EDIT_CATEGORIES = ("[stale]", "[not contiguous]", "[differs]")
EDIT_TOOLS = ("edit_file", "edit_lines")


def _load(p):
    with open(p, encoding="utf8") as fh:
        return json.load(fh)


def _turns(p):
    with open(p, encoding="utf8", errors="replace") as fh:
        return [json.loads(ln) for ln in fh if ln.strip()]


def prompt_check(sce_dir, task, arm, first_turn):
    """Rebuild turn 1's messages (system prompt + task) as loop.py does and compare `prompt_sha`: proves which system
    prompt the run had (V2: with the edit_lines documentation; guards on, as the approved flags)."""
    if sce_dir not in sys.path:
        sys.path[:0] = [sce_dir, os.path.join(sce_dir, "src")]
    from harness.experiments.r3.loop import native_tools, system_prompt
    out = {}
    for label, line_edit in (("v2", True), ("v1", False)):
        msgs = [{"role": "system", "content": system_prompt(arm, False, True, line_edit)},
                {"role": "user", "content": task["prompt"]}]
        out[f"turn1_prompt_matches_{label}"] = hashlib.sha256(
            json.dumps(msgs, ensure_ascii=False).encode()).hexdigest() == first_turn.get("prompt_sha")
    sp = system_prompt(arm, False, True, True)
    tools = [(t.get("function") or t).get("name") for t in native_tools(arm, True, True)]
    out.update(v2_system_prompt_has_edit_lines="edit_lines" in sp, v2_native_tools_have_edit_lines="edit_lines" in tools,
               v2_system_prompt_prism_terms=len(PRISM_TERMS.findall(sp)), v2_native_tools=tools)
    return out


def _gate_msg(t):
    g = t.get("gate") or {}
    return g.get("message") or ""


def run_evidence(runs_dir, sce_dir, rid, tasks):
    task_id, arm, seed = rid.split("__")
    ev = {"run": rid, "task": task_id, "arm": arm, "seed": int(seed), "files": {}}
    for ext in (".json", ".jsonl", ".score.json", ".error.json"):
        ev["files"][ext] = os.path.exists(os.path.join(runs_dir, rid + ext))
    if ev["files"][".error.json"]:
        ev["error"] = _load(os.path.join(runs_dir, rid + ".error.json"))
    if not (ev["files"][".json"] and ev["files"][".jsonl"]):
        ev["complete"] = False
        return ev
    s = _load(os.path.join(runs_dir, rid + ".json"))
    turns = _turns(os.path.join(runs_dir, rid + ".jsonl"))
    score = _load(os.path.join(runs_dir, rid + ".score.json")) if ev["files"][".score.json"] else {}
    envp = os.path.join(runs_dir, "final_state", rid + ".env.json")
    env = _load(envp) if os.path.exists(envp) else {}
    ev.update(complete=True, harness_version=s.get("harness_version", 1), end=s.get("end"), turns=s.get("turns"),
              used_tokens=s.get("used_tokens"), seconds=s.get("seconds"), parse_errors=s.get("parse_errors"),
              turns_stubbed=s.get("turns_stubbed"), outputs_cut=s.get("outputs_cut"), tool_calls=s.get("tool_calls"),
              gate_rejections=s.get("gate_rejections"), done_called=s.get("done_called"),
              resolved=(score.get("score") or {}).get("resolved"), outcome=score.get("outcome"),
              python=env.get("python_executable_version"), uv=env.get("uv"))
    ev["prompt"] = prompt_check(sce_dir, tasks[task_id], arm, turns[0]) if turns else {}

    # R1: refusals, re-shows, the recovery note, the gateway's stall on refusals
    refused = [t for t in turns if t.get("loop_refused")]
    reshow = [t for t in turns if t.get("reshow")]
    per_answer = {}
    for t in reshow:
        per_answer[t.get("repeat_of_turn")] = per_answer.get(t.get("repeat_of_turn"), 0) + 1
    stall_on_refusal = [t["turn"] for t in refused
                        if any(iv.get("type") == "stall" for iv in (t.get("gateway") or []))]
    ev["r1"] = {"refusal_turns": [t["turn"] for t in refused],
                "reshow_turns": [t["turn"] for t in reshow],
                "max_reshows_of_one_answer": max(per_answer.values()) if per_answer else 0,
                "old_wording_occurrences": sum(OLD_REFUSAL in (t.get("output_head") or "") for t in turns),
                "reshow_wording_occurrences": sum(RESHOW in (t.get("output_head") or "") for t in turns),
                "recovery_note_turns": [t["turn"] for t in turns if t.get("recovery_note")],
                "recovery_summary": s.get("recovery"),
                "gateway_stall_turns": [t["turn"] for t in turns
                                        if any(iv.get("type") == "stall" for iv in (t.get("gateway") or []))],
                "gateway_stall_on_refusal_turns": stall_on_refusal,
                "next_calls_after_note": {t["turn"]: [(u.get("tool"), u.get("args")) for u in turns
                                                      if t["turn"] < u["turn"] <= t["turn"] + 4]
                                          for t in turns if t.get("recovery_note")}}

    # R2 and R7: the gateway (gateway arms only)
    gw = s.get("gateway") or {}
    ivs = [iv for t in turns for iv in (t.get("gateway") or [])]
    ev["r2_r7"] = {"gateway": bool(gw), "target": gw.get("target"), "places": gw.get("places"),
                   "start_places": gw.get("start_places"), "pending_at_end": gw.get("pending_at_end"),
                   "by_type": gw.get("by_type"),
                   "possible_open_reported": sorted({iv["possible_open"] for iv in ivs if "possible_open" in iv}),
                   "limits_reported": sorted({iv["limits"] for iv in ivs if "limits" in iv}),
                   "resolved_wording_in_heads": sum("resolved place" in (t.get("output_head") or "") for t in turns),
                   "possible_wording_in_heads": sum("possible reference" in (t.get("output_head") or "")
                                                    for t in turns),
                   "gateway_blocked_done_turns": [t["turn"] for t in turns if t.get("gateway_blocked")
                                                  and t.get("tool") == "done"]}

    # R3: the binding challenge at done
    chal = []
    for i, t in enumerate(turns):
        msg = _gate_msg(t)
        if t.get("tool") == "done" and msg.startswith(CHALLENGE_PREFIX):
            nxt = turns[i + 1:i + 4]
            later_done = next((u for u in turns[i + 1:] if u.get("tool") == "done"), None)
            chal.append({"turn": t["turn"], "message": msg,
                         "findings": [ln[2:] for ln in msg.splitlines() if ln.startswith("- ")],
                         "prism_terms": PRISM_TERMS.findall(msg),
                         "next_three": [(u.get("tool"), u.get("args")) for u in nxt],
                         "files_changed_before_next_done": sorted({f for u in turns[i + 1:]
                                                                  if later_done is None or u["turn"] < later_done["turn"]
                                                                  for f in ((u.get("refresh") or {}).get("changed") or [])}),
                         "next_done": None if later_done is None else
                         {"turn": later_done["turn"], "accepted": (later_done.get("gate") or {}).get("accepted"),
                          "message_head": _gate_msg(later_done)[:300]}})
    ev["r3"] = {"done_turns": [{"turn": t["turn"], "accepted": (t.get("gate") or {}).get("accepted"),
                                "head": _gate_msg(t)[:120]} for t in turns if t.get("tool") == "done"],
                "challenges": chal}

    # R5: edits
    edits = [t for t in turns if t.get("tool") in EDIT_TOOLS]
    rows = []
    for t in edits:
        head = t.get("output_head") or ""
        cats = [c for c in EDIT_CATEGORIES if c in head]
        refused_edit = head.startswith(("the text to replace was not found", "not changed", "error"))
        rows.append({"turn": t["turn"], "tool": t["tool"], "refused": refused_edit, "categories": cats,
                     "changed_files": (t.get("refresh") or {}).get("changed"), "head": head[:160]})
    ev["r5"] = {"edit_lines_calls": sum(r["tool"] == "edit_lines" for r in rows),
                "edit_file_calls": sum(r["tool"] == "edit_file" for r in rows),
                "refused": [r for r in rows if r["refused"]],
                "refused_without_category": [r["turn"] for r in rows if r["refused"] and not r["categories"]
                                             and "not found" in r["head"]],
                "refused_but_files_changed": [r["turn"] for r in rows if r["refused"] and r["changed_files"]],
                "edit_lines_rows": [r for r in rows if r["tool"] == "edit_lines"],
                "next_call_after_refusal": {r["turn"]: next(((u.get("tool"), u.get("args")) for u in turns
                                                             if u["turn"] == r["turn"] + 1), None)
                                            for r in rows if r["refused"]}}

    # cross-cutting: parse failures, repeated calls, BASELINE_LSP isolation (what the log holds)
    seen, repeats = {}, 0
    for t in turns:
        k = json.dumps([t.get("tool"), t.get("args")], sort_keys=True)
        repeats += k in seen
        seen[k] = 1
    ev["calls"] = {"parse_error_turns": [t["turn"] for t in turns if t.get("parse_error")], "repeated_calls": repeats,
                   "tools": sorted({t.get("tool") for t in turns if t.get("tool")})}
    if arm == "BASELINE_LSP":
        hits = []
        for t in turns:
            for field in ("reply", "output_head"):
                for m in PRISM_TERMS.findall(t.get(field) or ""):
                    hits.append({"turn": t["turn"], "field": field, "term": m})
            for m in PRISM_TERMS.findall(_gate_msg(t)):
                hits.append({"turn": t["turn"], "field": "gate", "term": m})
            if t.get("gateway"):
                hits.append({"turn": t["turn"], "field": "gateway_record", "term": "gateway"})
        ev["isolation"] = {"scanned": "turn-1 system prompt (exact, via prompt_sha), replies, output heads (300 chars), "
                                      "gate messages, gateway records",
                           "hits": hits, "prism_tools_called": [t["turn"] for t in turns
                                                                if (t.get("tool") or "").startswith("prism_")]}
    return ev


def collect(runs_dir, sce_dir, expect_version=2):
    tasks = {t["id"]: t for t in _load(os.path.join(sce_dir, "harness/experiments/r4/breadth/tasks.json"))["tasks"]}
    rids = set()
    for f in os.listdir(runs_dir):
        for ext in (".score.json", ".error.json", ".jsonl", ".json"):
            if f.endswith(ext) and f[:-len(ext)].count("__") == 2:
                rids.add(f[:-len(ext)])
                break
    rids = sorted(rids)
    runs = [run_evidence(runs_dir, sce_dir, r, tasks) for r in rids]
    return {"expect_harness_version": expect_version, "runs": runs,
            "all_expected_version": all(r.get("harness_version") == expect_version for r in runs if r.get("complete"))}


def summary_md(doc):
    lines = ["| run | ver | end | turns | tokens | resolved | python | turn-1 prompt V2 | recovery notes | refusals | "
             "re-shows | R3 challenges | edit_lines | refused edits (uncategorised) | start places | possible |",
             "|" + "---|" * 16]
    for r in doc["runs"]:
        if not r.get("complete"):
            lines.append(f"| {r['run']} | INCOMPLETE {r.get('files')} |" + " |" * 15)
            continue
        lines.append("| " + " | ".join(str(x) for x in (
            r["run"], r["harness_version"], r["end"], r["turns"], r["used_tokens"], r["resolved"], r["python"],
            r["prompt"].get("turn1_prompt_matches_v2"), len(r["r1"]["recovery_note_turns"]), len(r["r1"]["refusal_turns"]),
            len(r["r1"]["reshow_turns"]), len(r["r3"]["challenges"]), r["r5"]["edit_lines_calls"],
            f"{len(r['r5']['refused'])} ({len(r['r5']['refused_without_category'])})",
            len(r["r2_r7"]["start_places"] or []) if r["r2_r7"]["gateway"] else "-",
            r["r2_r7"]["possible_open_reported"] if r["r2_r7"]["gateway"] else "-")) + " |")
    return "\n".join(lines) + "\n"


def _main(argv):
    runs_dir, sce_dir = argv[0], argv[1]
    out = argv[argv.index("--out") + 1] if "--out" in argv else None
    ver = int(argv[argv.index("--expect-version") + 1]) if "--expect-version" in argv else 2
    doc = collect(runs_dir, sce_dir, ver)
    text = json.dumps(doc, indent=1, default=str)
    if out:
        with open(out, "w") as fh:
            fh.write(text)
        with open(os.path.splitext(out)[0] + "_summary.md", "w") as fh:
            fh.write(summary_md(doc))
    print(summary_md(doc))
    return 0


if __name__ == "__main__" and os.path.basename(sys.argv[0]) == "smoke_evidence.py":
    sys.exit(_main(sys.argv[1:]))
# ===== smoke_evidence (end) =====
