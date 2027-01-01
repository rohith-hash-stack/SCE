"""Read-only consumption audit of the breadth study's 192 recorded runs (no model, no run; frozen files only read).

    python -I consumption_audit.py SCE_DIR CLONES_DIR WORK_DIR OUT.json

Parts: (1) salience of the places left in the 28 `discovered_not_completed` runs; (3) the unresolved signature runs;
(4) feedback follow-through by form, all runs; (5) prompt state at loop onset vs matched control turns.
"""
import collections, glob, json, os, re, statistics, subprocess, sys, tempfile

SCE, CLONES, WORK, OUT = sys.argv[1:5]
sys.path[:0] = [SCE, os.path.join(SCE, "src")]
from harness.experiments.r4.retrospective.discovery_coverage import target_of, final_rec  # noqa: E402

R4 = os.path.join(SCE, "reports", "r4")
TASKS = {t["id"]: t for t in json.load(open(os.path.join(SCE, "harness/experiments/r4/breadth/tasks.json")))["tasks"]}
FA = {r["run"]: r for r in json.load(open(os.path.join(R4, "retrospective_audit/failure_attribution.json")))["runs"]}
RF = {r["run"]: r for r in json.load(open(os.path.join(R4, "retrospective_audit/run_features.json")))}
READ_TOOLS = ("read_file", "prism_read", "prism_read_code")
EDIT_TOOLS = ("edit_file", "edit_lines")
SHOWN = re.compile(r"^(\S+) \((?:lines )?(\d+)-(\d+)")
NUM_CTX = 20480


def turns(run):
    p = glob.glob(os.path.join(R4, "breadth_shard*", run + ".jsonl"))[0]
    return [json.loads(l) for l in open(p)]


def git(*a, cwd=None, inp=None):
    return subprocess.run(["git", *a], cwd=cwd, input=inp, capture_output=True)


# ---------------------------------------------------------------- part 1 and 3: exposure of remaining places
def final_tree(run, task):
    out_dir, rec = final_rec(run)
    clone = os.path.join(CLONES, task["repo"])
    wt = tempfile.mkdtemp(prefix="ca_", dir=WORK)
    os.rmdir(wt)
    git("-C", clone, "worktree", "add", "-q", "--detach", wt, rec["parent"])
    for key in ("start_patch", "final_patch"):
        data = open(os.path.join(out_dir, "final_state", rec[key]["file"]), "rb").read()
        if data:
            git("apply", "--binary", "--whitespace=nowarn", "-", cwd=wt, inp=data)
    return clone, wt, rec["parent"]


def grep_hits(clone, parent, pattern, path):
    """The agent's grep, replayed on the start tree (the state at the call may differ: an approximation)."""
    spec = [path] if path and path not in (".", "") else []
    r = subprocess.run(["git", "-C", clone, "grep", "-n", "-I", "-E", "-e", pattern, parent, "--", *spec],
                       capture_output=True, text=True, errors="replace")
    files = []
    for ln in r.stdout.splitlines()[:200]:                       # GREP_MAX_LINES = 200, as the tool
        parts = ln.split(":", 2)
        if len(parts) >= 2:
            files.append(parts[1])
    return set(files)


def exposure(run, task, T):
    clone, wt, parent = final_tree(run, task)
    try:
        _p, _l, name = target_of(task)
        fa, rf = FA[run], RF[run]
        listed_arm = set(rf.get("remaining_files_listed_by_arm_tool") or [])
        queried = fa.get("queried_reference_tool_turn") is not None
        gw_files = collections.defaultdict(list)
        for t in T:
            for iv in t.get("gateway") or []:
                for pl in iv.get("places") or []:
                    gw_files[pl.rsplit(":", 1)[0]].append(t["turn"])
        reads = collections.defaultdict(list)                      # file -> [(turn, a, b)]
        for t in T:
            if t.get("tool") in READ_TOOLS:
                m = SHOWN.match(t.get("output_head") or "")
                if m:
                    reads[m.group(1)].append((t["turn"], int(m.group(2)), int(m.group(3))))
        edited = collections.defaultdict(list)
        for t in T:
            if t.get("tool") in EDIT_TOOLS and not (t.get("output_head") or "").startswith(("error", "the text to replace")):
                edited[(t.get("args") or {}).get("path")].append(t["turn"])
        greps = collections.defaultdict(list)
        for t in T:
            if t.get("tool") in ("grep", "prism_search"):
                a = t.get("args") or {}
                for f in grep_hits(clone, parent, a.get("pattern", ""), a.get("path", ".")):
                    greps[f].append(t["turn"])
        rows = []
        for f in sorted(fa.get("remaining_places") or {}):
            p = os.path.join(wt, f)
            lines = []
            if os.path.isfile(p):
                for i, ln in enumerate(open(p, encoding="utf8", errors="replace"), 1):
                    if re.search(rf"\b{re.escape(name)}\b", ln):
                        lines.append(i)
            read_cov = [tn for tn, a, b in reads.get(f, []) if any(a <= ln <= b for ln in lines)]
            listed = (f in gw_files) if rf["arm"] == "PRISM_GW_C" else (queried and f in listed_arm)
            cat = ("EDITED" if f in edited else "READ" if read_cov else "LISTED" if listed
                   else "GREP-ONLY" if f in greps else "NONE")
            last = max([*edited.get(f, []), *read_cov, *gw_files.get(f, []), *greps.get(f, [])] or [None]) \
                if cat != "NONE" else None
            rows.append({"file": f, "places": fa["remaining_places"][f], "name_lines": lines[:12], "category": cat,
                         "edited_turns": edited.get(f, [])[:8], "read_turns": read_cov[:8],
                         "listed": listed, "grep_turns": greps.get(f, [])[:8], "last_exposure_turn": last})
        return {"run": run, "task": task["id"], "family": task["family"], "arm": rf["arm"], "ending": fa["ending"],
                "turns": len(T), "causes": fa["causes"], "name": name, "files": rows}
    finally:
        git("-C", clone, "worktree", "remove", "--force", wt)


part1 = [exposure(r, TASKS[FA[r]["task"]], turns(r)) for r in sorted(FA)
         if FA[r]["primary_cause"] == "discovered_not_completed"]
sig_unresolved = [r for r in sorted(FA) if FA[r]["family"] == "signature" and not FA[r]["resolved"]]
part3 = []
for r in sig_unresolved:
    T = turns(r)
    rec = {"run": r, "primary_cause": FA[r]["primary_cause"], "causes": FA[r]["causes"],
           "remaining_places": FA[r]["remaining_places"], "evidence": FA[r]["evidence"]}
    if FA[r]["remaining_places"]:
        rec["exposure"] = exposure(r, TASKS[FA[r]["task"]], T)["files"]
    part3.append(rec)

# ---------------------------------------------------------------- part 4: follow-through by feedback form
def key(t):
    return json.dumps([t.get("tool"), t.get("args")], sort_keys=True)


def edits_files(T, i, k=3):
    return [(u.get("args") or {}).get("path") for u in T[i + 1:i + 1 + k] if u.get("tool") in EDIT_TOOLS]


forms = collections.defaultdict(lambda: collections.Counter())
FILE_RE = re.compile(r"[\w./-]+\.py")
for r in sorted(FA):
    T, arm = turns(r), FA[r]["arm"]
    for i, t in enumerate(T):
        last = i == len(T) - 1
        g = t.get("gate") or {}
        if t.get("tool") == "done" and g and g.get("accepted") is False and not last:
            items = [ln for ln in (g.get("message") or "").splitlines() if ln.startswith("- ")]
            named = set(FILE_RE.findall(g.get("message") or ""))
            f = "gate: one problem" if len(items) == 1 else "gate: several problems"
            ef = edits_files(T, i)
            c = forms[(f, arm)]; c["n"] += 1
            c["followed"] += bool([p for p in ef if p in named]) if named else bool(ef)
        for iv in t.get("gateway") or []:
            if iv.get("type") in ("suggest_tool",) or not iv.get("places") or last:
                continue
            pl = {p.rsplit(":", 1)[0] for p in iv["places"]}
            f = f"gateway {iv['type']}: " + ("one place" if len(iv["places"]) == 1 else "several places")
            c = forms[(f, arm)]; c["n"] += 1
            c["followed"] += bool(set(edits_files(T, i)) & pl)
        if t.get("loop_refused") and not last:
            c = forms[("refusal (generic)", arm)]; c["n"] += 1
            c["followed"] += key(T[i + 1]) != key(t)
    for test in RF[r].get("tests") or []:
        shown = test.get("failing_shown") or []
        if not shown:
            continue
        idx = next((j for j, u in enumerate(T) if u["turn"] == test["turn"]), None)
        if idx is None or idx == len(T) - 1:
            continue
        f = "tests: one failure shown" if len(shown) == 1 else "tests: several failures shown"
        later = [x for x in (RF[r].get("tests") or []) if x["turn"] > test["turn"]]
        fixed = any(all(s not in (x.get("failing_shown") or []) for s in shown) and not x.get("no_results")
                    and x.get("passed", 0) > 0 for x in later)
        c = forms[(f, arm)]; c["n"] += 1
        c["followed"] += bool(edits_files(T, idx))
        c["fixed_later"] += fixed
part4 = [{"form": f, "arm": a, **dict(c)} for (f, a), c in sorted(forms.items())]

# ---------------------------------------------------------------- part 5: loop onset vs control turns
onsets, controls = [], collections.defaultdict(list)
loop_runs = set()
for r in sorted(FA):
    T = turns(r)
    streak, onset = 0, None
    for i, t in enumerate(T):
        streak = streak + 1 if t.get("loop_refused") else 0
        if streak == 5 and onset is None:
            onset = i - 4                                         # the first refusal of the streak
    if onset is not None and onset >= 1:
        loop_runs.add(r)
        pre = T[onset - 1]
        onsets.append({"run": r, "arm": FA[r]["arm"], "turn": T[onset]["turn"],
                       "prompt_tokens_before": pre.get("prompt_tokens"), "stubbed_before": pre.get("stubbed"),
                       "share_of_window": round((pre.get("prompt_tokens") or 0) / NUM_CTX, 3),
                       "prior10_median_prompt": statistics.median([u.get("prompt_tokens") or 0 for u in T[max(0, onset - 11):onset - 1]] or [0]),
                       "refused_tool": T[onset].get("tool"),
                       "repeated_call_turn": T[onset].get("repeat_of_turn")})
for r in sorted(FA):
    if r in loop_runs:
        continue
    for t in turns(r):
        controls[(FA[r]["arm"], t["turn"])].append((t.get("prompt_tokens") or 0, t.get("stubbed") or 0))
cmp = []
for o in onsets:
    ctl = [x for d in (-2, -1, 0, 1, 2) for x in controls.get((o["arm"], o["turn"] - 1 + d), [])]
    if ctl:
        cmp.append({"onset_prompt": o["prompt_tokens_before"], "control_median_prompt": statistics.median(x[0] for x in ctl),
                    "onset_stubbed": o["stubbed_before"], "control_mean_stubbed": round(statistics.mean(x[1] for x in ctl), 2),
                    "n_control": len(ctl)})
part5 = {"onsets": onsets, "matched": cmp}

json.dump({"part1_salience": part1, "part3_signature": part3, "part4_feedback": part4, "part5_loops": part5},
          open(OUT, "w"), indent=1, default=str)
print("done", len(part1), len(part3), len(part4), len(onsets))
