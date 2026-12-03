# ============================================================
# PRISM Harness V2: real-model SMOKE TEST: one self-contained Kaggle cell (HARNESS_V2_SMOKE_TEST_PLAN.md).
# Approved scope only: S1-S6; S7 only if neither S3 nor S4 shows the R3 binding challenge; one model-free R4 V2
# repeat on the recorded bd-delete-08 final state. NOT breadth-study data; never pooled with it; the breadth study's
# INCONCLUSIVE verdict is unchanged. Results are pushed to the branch under reports/harness_v2_smoke/ only (every
# 15 minutes during a run, after each run, at the end or on a stop); the code checkout itself is only read.
#
# Kaggle settings: Accelerator "GPU T4 x2"; Internet ON; Add-ons > Secrets: GITHUB_TOKEN (attached to this notebook).
# Paste this whole file into ONE code cell and run it. Edit nothing. ~2-3 hours. If the session is cut, run the cell
# again (any session): it restores reports/harness_v2_smoke/ from the branch and skips every run that has output
# (never re-run, never overwritten); a run cut mid-way is reported, not retried. GITHUB_TOKEN needs write access.
# Built by kaggle/harness_v2_smoke/build_cell.py from cell_header.py + smoke_evidence.py + cell_main.py.
# ============================================================
import sys  # noqa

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

# ===== smoke cell (main) =====
# Everything below runs top to bottom in ONE Kaggle cell. The evidence functions above (smoke_evidence) are used at
# the end. Nothing is pushed; the repository checkout is only read; the token is never printed or written.
import base64, glob, shutil, subprocess, tarfile, time, urllib.request
sys.dont_write_bytecode = True                        # no __pycache__ in the checkout

# ---------- Config (the approved plan; do not edit) ----------
BRANCH = "feature/option3-contract-axis"
CODE_COMMIT = "6518539d443543fadc5f29716b86a0141149ffe7"
CODE_TREES = {"src": "8948c7413b3b9fd7c3c82491dc676a04581416d0", "harness": "f8e5a6294ca7259777b56eb2123f4805b9372754"}
REPO = "github.com/rohith-hash-stack/SCE.git"
EXPECTED_GITHUB_USER = "rohith-hash-stack"
MODEL = "devstral-small-2:24b-instruct-2512-q4_K_M"
MODEL_LAYERS = {"model": "sha256:c580819bed79c92d01a42227bd6d8fd66b9ec60d5329f5eb73f812f156af7807",
                "template": "sha256:580f051b6624bd17f29bb37554ec19feb4ab18cda4f948739016b6a5f300b026",
                "params": "sha256:e0daf17ff83eace4813f9e8554b262f6cc33ad880ff8df41a156ff9ef5522ddb"}
OLLAMA_VERSION = "0.34.0"
OLLAMA_ENV = {"OLLAMA_NUM_PARALLEL": "1", "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0",
              "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_CONTEXT_LENGTH": "20480"}
FLAGS = ["--model", MODEL, "--ledger", "--phase1", "--raw-tools", "--feedback", "--guards", "--edit-fix",
         "--gateway-families", "--record-final", "--harness-version", "2"]
TURN_CAP, BUDGET_TOKENS = 60, "1000000"
PYTHON_PINNED, UV_PINNED = "3.12.13", "0.13.10"
# the breadth cell's tokenizer, unchanged (kaggle/r4_breadth_main_cell.py): the runner's ToolLayer needs it (R3_TOKENIZER)
TOKENIZER_URL = "https://registry.npmjs.org/@lenml/tokenizer-qwen2_5/-/tokenizer-qwen2_5-3.7.2.tgz"
TOKENIZER_SHA = "c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539"
# the runner's stages before the model loop (runner.run_task): a run that failed in one of these never called the model
PRE_LOOP_STAGES = ("start state", "environment", "index", "injection", "snapshot", "gateway")
TASKS = "harness/experiments/r4/breadth/tasks.json"
TASKS_SHA = "ccd9641d46a05977c5997c41deb2faeb098680d319c780589ab8c9b45d9e4b93"        # frozen task list
TASKS_FILE_SHA = "b4e4f4f4be8e50d870ee2f499a48402bffb8c15d94f459fd35950c746d583fe4"   # frozen task file
ANSWER_KEYS_TREE = "4f732d6c4f66fcc0fc82a075805ff88f0e19c7e6"                          # frozen breadth/gold tree
RUNS = [("S1", "bd-move-02", "BASELINE_LSP", 501), ("S2", "bd-move-02", "PRISM_GW_C", 501),
        ("S3", "bd-move-05", "BASELINE_LSP", 501), ("S4", "bd-move-05", "PRISM_GW_C", 501),
        ("S5", "bd-delete-07", "PRISM_GW_C", 501), ("S6", "bd-signature-07", "PRISM_GW_C", 501)]
S7 = ("S7", "bd-move-05", "BASELINE_LSP", 502)       # only if neither S3 nor S4 shows the R3 challenge
RUN_R4_ON_KAGGLE = True                               # the approved single model-free R4 V2 repeat
R4_RUN = "bd-delete-08__BASELINE_LSP__401"
# Results pushed to the branch (the user's decision, replacing "Kaggle only"): every PUSH_EVERY_MIN minutes during a
# run, after every run, and at the end or on a stop. Only RESULTS_PATH is ever committed (checked before each push);
# never under reports/r4/. A new session restores this folder from the branch first, so finished runs are skipped.
PUSH_RESULTS = True
RESULTS_PATH = "reports/harness_v2_smoke"
PUSH_EVERY_MIN = 15
PORT, GPU_GROUP = 11434, "0,1"
WORK = "/kaggle/working"
SCE_DIR = f"{WORK}/SCE"
PUSH_WT = f"{WORK}/SCE_results"                       # a separate worktree of the branch, used only for pushing
OUT = f"{WORK}/harness_v2_smoke"
RUNS_DIR, LOGS, R4_DIR, EV_DIR = f"{OUT}/runs", f"{OUT}/logs", f"{OUT}/r4_repeat", f"{OUT}/evidence"
BIG = "/tmp/v2smoke"
CACHE, PY_DIR, REPOS_DIR = f"{BIG}/cache/py", f"{BIG}/python", f"{BIG}/repos"
for d in (RUNS_DIR, LOGS, R4_DIR, EV_DIR, f"{OUT}/tasks", CACHE, REPOS_DIR):
    os.makedirs(d, exist_ok=True)
with open(f"{OUT}/NOT_BREADTH_DATA.txt", "w") as fh:
    fh.write("PRISM harness V2 smoke test (HARNESS_V2_SMOKE_TEST_PLAN.md). NOT breadth-study data; never pooled with "
             "it; does not change the breadth study's INCONCLUSIVE verdict.\n")
STATUS = {"started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "checks": {}, "runs": {}, "problems": []}
_SECRETS = []                                        # values never to appear in any output


def redact(text):
    text = str(text)
    for s in _SECRETS:
        if s:
            text = text.replace(s, "***")
    return text


def save_status():
    with open(f"{OUT}/smoke_status.json", "w") as fh:
        fh.write(redact(json.dumps(STATUS, indent=1, default=str)))


def sh(cmd, cwd=None, env=None, check=False, log=None):
    """Run a command; its output goes to `log` (redacted) or is returned (redacted). Never echoes secrets."""
    r = subprocess.run(cmd, cwd=cwd, env=env, shell=isinstance(cmd, str), text=True, capture_output=True)
    out = redact((r.stdout or "") + (r.stderr or ""))
    if log:
        with open(log, "a") as fh:
            fh.write(f"$ {redact(cmd if isinstance(cmd, str) else ' '.join(cmd))}\n{out}\n")
    if check and r.returncode != 0:
        stop(f"command failed ({r.returncode}): {redact(cmd if isinstance(cmd, str) else ' '.join(cmd))[:200]}\n"
             f"{out[-800:]}")
    return r.returncode, out


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def check(name, ok, detail=""):
    STATUS["checks"][name] = {"ok": bool(ok), "detail": redact(detail)}
    save_status()
    print(f"[{'ok' if ok else 'FAIL'}] {name}: {redact(detail)[:200]}", flush=True)
    if not ok:
        stop(f"check failed: {name}: {detail}")


def finish():
    """Integrity, manifest, secret scan, archive. Runs at the end and on every stop."""
    try:
        integrity()
    except Exception as exc:                               # recorded, never repaired
        STATUS["problems"].append(f"integrity check error: {exc}")
    STATUS["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    save_status()
    leaks = []
    for p in sorted(glob.glob(f"{OUT}/**/*", recursive=True)):
        if os.path.isfile(p) and any(s and s.encode() in open(p, "rb").read() for s in _SECRETS):
            leaks.append(os.path.relpath(p, OUT))
    for rel in leaks:                                      # never archived; reported (no repair of the content)
        os.remove(os.path.join(OUT, rel))
    manifest = {"files": {os.path.relpath(p, OUT): {"sha256": sha_file(p), "bytes": os.path.getsize(p)}
                          for p in sorted(glob.glob(f"{OUT}/**/*", recursive=True))
                          if os.path.isfile(p) and not p.endswith("MANIFEST.json")},
                "removed_for_secrets": leaks, "created": STATUS["finished"], "code_commit": CODE_COMMIT}
    with open(f"{OUT}/MANIFEST.json", "w") as fh:
        json.dump(manifest, fh, indent=1)
    with tarfile.open(f"{WORK}/harness_v2_smoke.tar.gz", "w:gz") as tf:
        tf.add(OUT, arcname="harness_v2_smoke")
    print(f"[archive] {WORK}/harness_v2_smoke.tar.gz ({len(manifest['files'])} files; "
          f"{len(leaks)} removed for containing a secret)", flush=True)
    push_results(f"harness_v2_smoke: {'STOPPED' if STATUS.get('stopped') else 'final'} "
                 f"({sum(1 for r in STATUS['runs'].values() if 'rc' in r)} runs this session) @ {CODE_COMMIT[:8]}")


def secret_files():
    """Files in OUT that contain a secret value (never pushed or archived)."""
    return [os.path.relpath(p, OUT) for p in sorted(glob.glob(f"{OUT}/**/*", recursive=True))
            if os.path.isfile(p) and any(s and s.encode() in open(p, "rb").read() for s in _SECRETS)]


_LAST_PUSH = [0.0]


def push_results(message, max_attempts=10):
    """Copy OUT to RESULTS_PATH in the push worktree, commit only that folder, push. A rejected push (the branch moved)
    is fetched and tried again; a run is never retried. Failures are reported, never fatal."""
    if not PUSH_RESULTS or "GIT_AUTH" not in globals() or not os.path.exists(f"{PUSH_WT}/.git"):
        return False
    _LAST_PUSH[0] = time.time()
    skip = set(secret_files())
    if skip:
        STATUS["problems"].append(f"not pushed (contain a secret): {sorted(skip)}")
        save_status()
    for attempt in range(max_attempts):
        sh(["git", "fetch", "-q", "origin", BRANCH], cwd=SCE_DIR, env=GIT_AUTH)
        rc, out = sh(["git", "checkout", "-q", "-f", "--detach", f"origin/{BRANCH}"], cwd=PUSH_WT)
        if rc:
            print(f"[push] checkout failed: {out[-300:]}", flush=True)
            return False
        dst = os.path.join(PUSH_WT, RESULTS_PATH)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(OUT, dst, ignore=lambda d, names: [n for n in names if os.path.relpath(
            os.path.join(d, n), OUT) in skip or n.endswith((".tmp", ".sqlite"))])
        sh(["git", "add", "-f", "--", RESULTS_PATH], cwd=PUSH_WT)
        rc, staged = sh(["git", "diff", "--cached", "--name-only"], cwd=PUSH_WT)
        staged = [ln for ln in staged.splitlines() if ln.strip()]
        if not staged:
            print("[push] nothing new", flush=True)
            return True
        outside = [p for p in staged if not p.startswith(RESULTS_PATH + "/")]
        if outside:                                        # never: only the smoke folder may be committed
            STATUS["problems"].append(f"push refused: staged files outside {RESULTS_PATH}: {outside[:5]}")
            save_status()
            sh(["git", "reset", "-q"], cwd=PUSH_WT)
            print("[push] REFUSED: files outside the smoke folder were staged", flush=True)
            return False
        sh(["git", "-c", "user.email=kaggle@local", "-c", "user.name=Kaggle", "commit", "-q", "-m", message],
           cwd=PUSH_WT)
        rc, out = sh(["git", "push", "-q", "origin", f"HEAD:refs/heads/{BRANCH}"], cwd=PUSH_WT, env=GIT_AUTH)
        if rc == 0:
            print(f"[push] ok: {message}", flush=True)
            return True
        print(f"[push] attempt {attempt + 1} rejected: {out[-300:]}", flush=True)
        time.sleep(min(2 ** (attempt + 1), 60))
    print(f"[push] FAILED; results remain in {OUT} and the archive", flush=True)
    STATUS["problems"].append(f"push failed: {message}")
    save_status()
    return False


def stop(msg):
    STATUS["problems"].append(redact(msg))
    STATUS["stopped"] = redact(msg)
    save_status()
    finish()
    raise SystemExit(f"STOPPED: {redact(msg)}")


def integrity():
    if not os.path.isdir(f"{SCE_DIR}/.git"):
        return
    rc, head = sh(["git", "rev-parse", "HEAD"], cwd=SCE_DIR)
    rc, porcelain = sh(["git", "status", "--porcelain"], cwd=SCE_DIR)
    rc, ignored = sh(["git", "status", "--porcelain", "--ignored", "--", "reports", "harness/experiments/r4/breadth"],
                     cwd=SCE_DIR)
    rc, gold = sh(["git", "rev-parse", "HEAD:harness/experiments/r4/breadth/gold"], cwd=SCE_DIR)
    tdoc = json.load(open(f"{SCE_DIR}/{TASKS}"))
    STATUS["integrity"] = {
        "head": head.strip(), "head_is_approved": head.strip() == CODE_COMMIT,
        "git_status_porcelain": porcelain.strip().splitlines(),
        "new_or_ignored_files_in_reports_or_breadth": ignored.strip().splitlines(),
        "tasks_file_sha256": sha_file(f"{SCE_DIR}/{TASKS}"),
        "tasks_file_sha256_frozen": sha_file(f"{SCE_DIR}/{TASKS}") == TASKS_FILE_SHA,
        "tasks_sha256_frozen": hashlib.sha256(json.dumps(tdoc["tasks"], sort_keys=True).encode()).hexdigest() == TASKS_SHA,
        "answer_keys_tree": gold.strip(), "answer_keys_tree_frozen": gold.strip() == ANSWER_KEYS_TREE}
    save_status()


# ---------- 1. hardware, internet, token (nothing heavy before these pass) ----------
print("[1] GPUs, internet, token", flush=True)
rc, gpu_out = sh(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"])
gpus = [ln.strip() for ln in gpu_out.splitlines() if ln.strip() and rc == 0]
check("gpus_2x_t4", len(gpus) == 2 and all("T4" in g for g in gpus), f"{gpus}")
try:
    with urllib.request.urlopen("https://api.github.com/zen", timeout=20) as r:
        net = r.status == 200
except Exception:
    net = False
check("internet", net, "https://api.github.com reachable")
token = os.environ.get("GITHUB_TOKEN")
if not token:
    try:
        from kaggle_secrets import UserSecretsClient
        token = UserSecretsClient().get_secret("GITHUB_TOKEN")
    except Exception:
        token = None
check("github_token_present", bool(token), "Kaggle secret GITHUB_TOKEN (value never shown)")
_SECRETS.append(token)
basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
_SECRETS.append(basic)
os.environ.pop("GITHUB_TOKEN", None)
req = urllib.request.Request("https://api.github.com/user", headers={"Authorization": f"token {token}"})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        login = json.loads(r.read()).get("login")
except Exception:
    login = None
check("github_token_user", login == EXPECTED_GITHUB_USER, f"login {login!r}")
# git authenticates through environment-only config (never in argv, a URL, .git/config or any log)
GIT_AUTH = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_CONFIG_COUNT="1",
                GIT_CONFIG_KEY_0="http.https://github.com/.extraheader",
                GIT_CONFIG_VALUE_0=f"AUTHORIZATION: basic {basic}")
GIT_PUBLIC = dict(os.environ, GIT_TERMINAL_PROMPT="0")

# ---------- 2. the code at the approved commit (read only) ----------
print("[2] code", flush=True)
if not os.path.isdir(f"{SCE_DIR}/.git"):
    sh(["git", "clone", "-q", "--branch", BRANCH, f"https://{REPO}", SCE_DIR], env=GIT_AUTH, check=True,
       log=f"{LOGS}/setup.log")
sh(["git", "fetch", "-q", "origin", BRANCH], cwd=SCE_DIR, env=GIT_AUTH, check=True, log=f"{LOGS}/setup.log")
sh(["git", "checkout", "-q", "-f", "--detach", CODE_COMMIT], cwd=SCE_DIR, check=True, log=f"{LOGS}/setup.log")
_, head = sh(["git", "rev-parse", "HEAD"], cwd=SCE_DIR)
trees = {p: sh(["git", "rev-parse", f"HEAD:{p}"], cwd=SCE_DIR)[1].strip() for p in CODE_TREES}
check("code_commit", head.strip() == CODE_COMMIT and trees == CODE_TREES, f"{head.strip()} {trees}")
check("checkout_clean", not sh(["git", "status", "--porcelain"], cwd=SCE_DIR)[1].strip(), "git status --porcelain")
tdoc = json.load(open(f"{SCE_DIR}/{TASKS}"))
check("tasks_file_sha256", sha_file(f"{SCE_DIR}/{TASKS}") == TASKS_FILE_SHA, TASKS_FILE_SHA)
check("tasks_sha256", hashlib.sha256(json.dumps(tdoc["tasks"], sort_keys=True).encode()).hexdigest() == TASKS_SHA,
      TASKS_SHA)
check("answer_keys_tree", sh(["git", "rev-parse", "HEAD:harness/experiments/r4/breadth/gold"],
                             cwd=SCE_DIR)[1].strip() == ANSWER_KEYS_TREE, ANSWER_KEYS_TREE)

# ---------- 2b. the push worktree, and the results of earlier sessions restored from the branch ----------
def restore_results():
    """Copy RESULTS_PATH from the branch into OUT (files this session already has are never overwritten); an earlier
    session's smoke_status.json is kept under its own name. Returns the number of files restored."""
    if sh(["git", "cat-file", "-e", f"origin/{BRANCH}:{RESULTS_PATH}"], cwd=SCE_DIR)[0] != 0:
        return 0
    restore = f"{BIG}/restore"
    shutil.rmtree(restore, ignore_errors=True)
    os.makedirs(restore)
    sh(f"git archive origin/{BRANCH} {RESULTS_PATH} | tar -x -C {restore}", cwd=SCE_DIR, check=True)
    src_root, restored = os.path.join(restore, RESULTS_PATH), 0
    for root, _dirs, files in os.walk(src_root):
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), src_root)
            dst = os.path.join(OUT, rel)
            if rel == "smoke_status.json":
                dst = os.path.join(OUT, f"smoke_status.previous_{int(time.time())}.json")
            if not os.path.exists(dst):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(os.path.join(root, f), dst)
                restored += 1
    shutil.rmtree(restore, ignore_errors=True)
    return restored


if PUSH_RESULTS:
    if not os.path.exists(f"{PUSH_WT}/.git"):
        sh(["git", "worktree", "add", "-q", "-f", "--detach", PUSH_WT, f"origin/{BRANCH}"], cwd=SCE_DIR, check=True,
           log=f"{LOGS}/setup.log")
    STATUS["restored_from_branch"] = restore_results()
    save_status()
    print(f"[resume] restored {STATUS['restored_from_branch']} files from {RESULTS_PATH} on the branch", flush=True)

# ---------- 3. packages, uv and the pinned task Python ----------
print("[3] packages, uv, Python", flush=True)
sh([sys.executable, "-m", "pip", "install", "-q", "-e", ".", "tokenizers", f"uv=={UV_PINNED}", "packaging",
    "pyflakes==3.2.0", "jedi==0.19.2", "ast-grep-cli==0.39.6"], cwd=SCE_DIR, check=True, log=f"{LOGS}/setup.log")
child_env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_CONFIG") and k != "GITHUB_TOKEN"}
child_env.update(R3_BUDGET_TOKENS=BUDGET_TOKENS, PYTHONDONTWRITEBYTECODE="1",
                 PYTHONPATH=os.pathsep.join([SCE_DIR, os.path.join(SCE_DIR, "src")]),
                 PATH=os.pathsep.join([os.path.dirname(sys.executable), os.path.expanduser("~/.local/bin"),
                                       os.environ.get("PATH", "")]))
sys.path[:0] = [SCE_DIR, os.path.join(SCE_DIR, "src")]
from harness.experiments.r4 import pyruntime
try:
    PY_RUNTIME = pyruntime.prepare(PY_DIR, child_env)            # installs, then verifies uv and the interpreter
    py_ok = True
except RuntimeError as exc:
    PY_RUNTIME, py_ok = {"error": str(exc)}, False
with open(f"{OUT}/python_runtime.json", "w") as fh:
    json.dump(PY_RUNTIME, fh, indent=1)
check("python_3_12_13_uv_0_13_10", py_ok and PY_RUNTIME.get("python_pinned") == PYTHON_PINNED
      and PY_RUNTIME.get("uv_pinned") == UV_PINNED, json.dumps(PY_RUNTIME)[:300])
child_env = pyruntime.child_env(PY_DIR, child_env)

print("[3b] the Qwen2.5 tokenizer (as the breadth cell: npm registry tarball, sha256-checked)", flush=True)
TOK_DIR = f"{BIG}/qwen-tokenizer"
TOKENIZER = f"{TOK_DIR}/package/models/tokenizer.json"
if not os.path.exists(TOKENIZER):
    os.makedirs(TOK_DIR, exist_ok=True)
    tgz = f"{TOK_DIR}/tokenizer.tgz"
    urllib.request.urlretrieve(TOKENIZER_URL, tgz)
    with tarfile.open(tgz) as tar:
        tar.extract("package/models/tokenizer.json", TOK_DIR)
check("tokenizer_sha256", os.path.exists(TOKENIZER) and sha_file(TOKENIZER) == TOKENIZER_SHA, TOKENIZER_SHA)
child_env["R3_TOKENIZER"] = TOKENIZER
ENV_TOKENIZER = {"url": TOKENIZER_URL, "sha256": TOKENIZER_SHA, "path": TOKENIZER}

# ---------- 4. Ollama and the model, against the frozen digests ----------
print("[4] Ollama and the model", flush=True)
sh("apt-get update -qq && apt-get install -y -qq zstd curl", log=f"{LOGS}/setup.log")
if sh(["which", "ollama"])[0] != 0:
    sh(f"curl -sL https://github.com/ollama/ollama/releases/download/v{OLLAMA_VERSION}/ollama-linux-amd64.tar.zst "
       "-o /tmp/ollama.tar.zst && tar -I zstd -xf /tmp/ollama.tar.zst -C /usr/local", check=True,
       log=f"{LOGS}/setup.log")
oenv = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_CONFIG")}, "OLLAMA_HOST": f"127.0.0.1:{PORT}",
        "CUDA_VISIBLE_DEVICES": GPU_GROUP, "OLLAMA_KEEP_ALIVE": "4h", **OLLAMA_ENV}
subprocess.Popen(["ollama", "serve"], env=oenv, stdout=open(f"{LOGS}/ollama.log", "a"), stderr=subprocess.STDOUT)


def ollama_version():
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/version", timeout=5) as r:
            return json.loads(r.read()).get("version")
    except Exception:
        return None


server = None
for _ in range(60):
    server = ollama_version()
    if server:
        break
    time.sleep(2)
check("ollama_0_34_0", server == OLLAMA_VERSION, f"server {server!r}")
first = dict(oenv)
if MODEL not in sh(["ollama", "list"], env=first)[1]:
    sh(["ollama", "pull", MODEL], env=first, check=True, log=f"{LOGS}/setup.log")
name, tag = MODEL.split(":")
mdir = os.environ.get("OLLAMA_MODELS", os.path.expanduser("~/.ollama/models"))
manifests = glob.glob(os.path.join(mdir, "manifests", "*", "library", name, tag))
layers = {}
if len(manifests) == 1:
    for layer in json.load(open(manifests[0])).get("layers", []):
        layers[layer["mediaType"].rsplit(".", 1)[-1]] = layer["digest"]
check("model_digests", layers == MODEL_LAYERS, json.dumps(layers))
ENVIRONMENT = {"code_commit": CODE_COMMIT, "code_trees": trees, "model": MODEL, "model_layers": layers,
               "ollama_server": server, "ollama_env": OLLAMA_ENV, "gpus": gpus, "python_runtime": PY_RUNTIME,
               "flags": FLAGS, "turn_cap": TURN_CAP, "budget_tokens": BUDGET_TOKENS, "runs": RUNS, "s7": S7,
               "r4_repeat": RUN_R4_ON_KAGGLE, "tokenizer": ENV_TOKENIZER, "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
with open(f"{OUT}/environment.json", "w") as fh:
    json.dump(ENVIRONMENT, fh, indent=1)

# ---------- 5. the raw-tool pre-flight (unchanged module; V1 tool list, gap G2) ----------
print("[5] pre-flight", flush=True)
rc, pf_out = sh([sys.executable, "-B", "-m", "harness.experiments.r4.raw_preflight", "--base-url",
                 f"http://127.0.0.1:{PORT}", "--model", MODEL, "--out", f"{OUT}/preflight.json", "--versions",
                 "BASELINE_LSP", "PRISM_GW_C", "--guards"], cwd=SCE_DIR, env=child_env, log=f"{LOGS}/preflight.log")
check("raw_preflight", rc == 0, f"exit {rc}")
push_results(f"harness_v2_smoke: setup checks passed @ {CODE_COMMIT[:8]}")

# ---------- 6. the runs: S1-S6, then the S7 decision ----------
by_id = {t["id"]: t for t in tdoc["tasks"]}


def clone_for(task):
    path = f"{REPOS_DIR}/{task['repo']}"
    if not os.path.isdir(f"{path}/.git"):
        sh(["git", "clone", "-q", tdoc["repo_urls"][task["repo"]], path], env=GIT_PUBLIC, check=True,
           log=f"{LOGS}/setup.log")
    if sh(["git", "-C", path, "cat-file", "-e", task["parent"] + "^{commit}"])[0]:
        sh(["git", "-C", path, "fetch", "-q", "origin"], env=GIT_PUBLIC, check=True, log=f"{LOGS}/setup.log")
    if sh(["git", "-C", path, "cat-file", "-e", task["parent"] + "^{commit}"])[0]:
        stop(f"{task['repo']}: commit {task['parent']} not found")
    return path


def run_outputs(rid):
    return [p for p in glob.glob(f"{RUNS_DIR}/{rid}.*") + glob.glob(f"{RUNS_DIR}/attempts/{rid}*")]


def pre_loop_failure(rid):
    """The stage, if the run's only output is an error record from before the model loop and it has never been re-run
    (no attempts/<rid>.*); else None. Such a run never called the model; the user approved ONE re-run of it, in which
    the runner itself moves the failed attempt to runs/attempts/<rid>.<n>/ (attempts.prepare: 'rerun')."""
    own = glob.glob(f"{RUNS_DIR}/{rid}.*") + glob.glob(f"{RUNS_DIR}/final_state/{rid}.*")
    if own != [f"{RUNS_DIR}/{rid}.error.json"] or glob.glob(f"{RUNS_DIR}/attempts/{rid}*"):
        return None
    try:
        stage = json.load(open(own[0])).get("stage")
    except (OSError, ValueError):
        return None
    return stage if stage in PRE_LOOP_STAGES else None


def do_run(label, tid, arm, seed):
    rid = f"{tid}__{arm}__{seed}"
    existing = run_outputs(rid)
    rerun = pre_loop_failure(rid) if existing else None
    if rerun:
        STATUS["runs"].setdefault(label, {})["rerun_of_pre_loop_failure"] = rerun
        save_status()
        print(f"[{label}] {rid}: earlier attempt failed before the model loop ({rerun}); the approved single re-run",
              flush=True)
    elif existing:                                 # never started twice, never overwritten, never retried
        STATUS["runs"][label] = {"run": rid, "skipped": "output already exists",
                                 "existing": [os.path.relpath(p, OUT) for p in existing]}
        save_status()
        print(f"[{label}] {rid}: output exists, skipped", flush=True)
        return
    if ollama_version() != OLLAMA_VERSION:
        stop(f"Ollama not answering before {label}; no run started")
    task_path = f"{OUT}/tasks/{tid}.json"
    if not os.path.exists(task_path):
        with open(task_path, "w") as fh:
            json.dump(by_id[tid], fh, indent=1)       # a copy; the frozen file is only read
    cmd = [sys.executable, "-B", "-m", "harness.experiments.r3.runner", task_path, arm, str(seed),
           "--clone", clone_for(by_id[tid]), "--out", RUNS_DIR, "--cache", CACHE,
           "--base-url", f"http://127.0.0.1:{PORT}", "--turn-cap", str(TURN_CAP), *FLAGS]
    print(f"\n[{label}] {rid}", flush=True)
    t0 = time.time()
    STATUS["runs"][label] = {**({"rerun_of_pre_loop_failure": rerun} if rerun else {}), "run": rid,
                             "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "cmd": cmd}
    save_status()
    with open(f"{LOGS}/{label}_{rid}.log", "w") as log:
        log.write("$ " + " ".join(cmd) + "\n")
        log.flush()
        proc = subprocess.Popen(cmd, cwd=SCE_DIR, env=child_env, stdout=log, stderr=subprocess.STDOUT)
        while proc.poll() is None:                     # a checkpoint push every PUSH_EVERY_MIN minutes
            time.sleep(20)
            if time.time() - _LAST_PUSH[0] >= PUSH_EVERY_MIN * 60:
                push_results(f"harness_v2_smoke: checkpoint during {label} {rid} @ {CODE_COMMIT[:8]}")
        rc = proc.returncode
    STATUS["runs"][label].update(rc=rc, wall_seconds=round(time.time() - t0))
    save_status()
    print(f"[{label}] exit {rc} after {(time.time() - t0) / 60:.1f} min", flush=True)
    push_results(f"harness_v2_smoke: {label} {rid} rc {rc} @ {CODE_COMMIT[:8]}")


for label, tid, arm, seed in RUNS:
    do_run(label, tid, arm, seed)


def challenged(rid):
    p = f"{RUNS_DIR}/{rid}.jsonl"
    if not os.path.exists(p):
        return None                                # the run has no turn log: undecidable
    for ln in open(p, encoding="utf8", errors="replace"):
        t = json.loads(ln)
        if t.get("tool") == "done" and ((t.get("gate") or {}).get("message") or "").startswith(CHALLENGE_PREFIX):
            return True
    return False


s3, s4 = challenged("bd-move-05__BASELINE_LSP__501"), challenged("bd-move-05__PRISM_GW_C__501")
STATUS["s7_decision"] = {"S3_challenge": s3, "S4_challenge": s4, "run_S7": s3 is False and s4 is False}
if s3 is None or s4 is None:
    STATUS["s7_decision"]["note"] = "S3 or S4 has no turn log: S7 not run (undecidable); report it"
save_status()
print(f"[S7] {STATUS['s7_decision']}", flush=True)
if STATUS["s7_decision"]["run_S7"]:
    do_run(*S7)

# ---------- 7. the approved single model-free R4 V2 repeat (isolated output) ----------
if RUN_R4_ON_KAGGLE and not os.path.exists(f"{R4_DIR}/r4_repeat.json"):
    print("\n[R4] one V2 pass on the recorded bd-delete-08 final state (no model)", flush=True)
    from harness.experiments.r3.pybuild import PyEnv, TEST_TIMEOUT, FAULTHANDLER_SECONDS
    from harness.experiments.r3.runner import snapshot_tree
    from harness.experiments.r3.shared_tools import SharedTools
    fs = f"{SCE_DIR}/reports/r4/breadth_shard7/final_state"
    rec = json.load(open(f"{fs}/{R4_RUN}.final.json"))
    r4 = {"run_replayed": R4_RUN, "parent": rec["parent"], "pass": "v2 only (the approved single repeat)",
          "test_timeout": TEST_TIMEOUT, "faulthandler_seconds": FAULTHANDLER_SECONDS,
          "final_patch_sha_ok": sha_file(f"{fs}/{rec['final_patch']['file']}") == rec["final_patch"]["sha256"],
          "start_patch_bytes": rec["start_patch"]["bytes"]}
    wclone = clone_for(by_id["bd-delete-08"])
    rwork = f"{BIG}/r4work"
    sh(["git", "-C", wclone, "worktree", "add", "-q", "--detach", rwork, rec["parent"]], check=True,
       log=f"{LOGS}/r4.log")
    saved = dict(os.environ)
    os.environ.clear()
    os.environ.update(child_env)                    # the pinned Python for PyEnv, as in every run
    try:
        r4["start_tree_ok"] = snapshot_tree(rwork) == rec["start_tree"]
        renv = PyEnv(wclone, rec["parent"], rwork, f"{BIG}/cache/r4")
        renv.setup()
        r4["setup_steps"] = [{"step": s["step"], "rc": s["rc"]} for s in renv.log]
        sh(["git", "apply", "--binary", "--whitespace=nowarn", f"{fs}/{rec['final_patch']['file']}"], cwd=rwork,
           check=True, log=f"{LOGS}/r4.log")
        r4["final_tree_ok"] = snapshot_tree(rwork) == rec["final_tree"]
        renv.timeout_feedback = True
        st = SharedTools(rwork, renv, ["tests/test_serving.py"], feedback=True, guards=True, edit_fix=True,
                         edit_feedback=True, line_edit=True)
        t0 = time.time()
        text = st._run_tests(["tests/test_serving.py"])
        res = st.last_results["tests/test_serving.py"]
        r4.update(seconds=round(time.time() - t0, 1), rc=res.get("rc"), parsed=res.get("parsed"),
                  timed_out=res.get("timeout") is not None, running_test=res.get("running_test"),
                  stack=res.get("stack"), passed=res.get("passed"), failed=res.get("failed"))
        with open(f"{R4_DIR}/v2_agent_text.txt", "w") as fh:
            fh.write(text)
        with open(f"{R4_DIR}/v2_result.json", "w") as fh:
            json.dump({k: v for k, v in res.items() if k != "text"}, fh, indent=1, default=str)
        r4["final_tree_unchanged_after_tests"] = snapshot_tree(rwork) == rec["final_tree"]
    except Exception as exc:
        r4["error"] = f"{type(exc).__name__}: {exc}"[:500]
    finally:
        os.environ.clear()
        os.environ.update(saved)
        sh(["git", "-C", wclone, "worktree", "remove", "--force", rwork], log=f"{LOGS}/r4.log")
    with open(f"{R4_DIR}/r4_repeat.json", "w") as fh:
        json.dump(r4, fh, indent=1, default=str)
    STATUS["r4_repeat"] = {k: v for k, v in r4.items() if k not in ("stack", "setup_steps")}
    save_status()
    push_results(f"harness_v2_smoke: R4 repeat (timed out: {r4.get('timed_out')}) @ {CODE_COMMIT[:8]}")
    print(f"[R4] timed out: {r4.get('timed_out')}, running test: {r4.get('running_test')}", flush=True)

# ---------- 8. evidence, metrics, per-run Python (offline; nothing is pushed) ----------
print("\n[8] evidence and metrics", flush=True)
try:
    doc = collect(RUNS_DIR, SCE_DIR, 2)
    with open(f"{EV_DIR}/evidence.json", "w") as fh:
        fh.write(redact(json.dumps(doc, indent=1, default=str)))
    with open(f"{EV_DIR}/evidence_summary.md", "w") as fh:
        fh.write(summary_md(doc))
    print(summary_md(doc), flush=True)
except Exception as exc:
    STATUS["problems"].append(f"evidence extraction error: {exc}")
sh([sys.executable, "-B", "-m", "harness.experiments.r4.guidance_metrics", RUNS_DIR, "--out",
    f"{EV_DIR}/guidance_metrics.json"], cwd=SCE_DIR, env=child_env, log=f"{LOGS}/guidance_metrics.log")
rc, _ = sh([sys.executable, "-B", "-m", "harness.experiments.r4.pyruntime", "check-records", RUNS_DIR,
            f"{OUT}/python_runtime.json"], cwd=SCE_DIR, env=child_env, log=f"{LOGS}/python_check_records.log")
STATUS["python_check_records_exit"] = rc
save_status()
finish()
print(f"\n=== DONE. Results are on branch {BRANCH} under {RESULTS_PATH}/ (and in {WORK}/harness_v2_smoke.tar.gz). ===")
