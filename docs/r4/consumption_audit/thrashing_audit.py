"""Read-only thrashing-vs-stall audit (no model, no run; frozen logs only).

    python -I thrashing_audit.py SCE_DIR > thrashing.json

Definitions:
- file focus: turns naming a file (edit_file/edit_lines path; read_file/prism_read path; prism_read_code via its
  output header). Searches name no file and are skipped for switch counts.
- switch: a file-focus turn on a different file than the previous file-focus turn. Switch rate = switches / (focus
  turns - 1). Bounce: A -> B -> A on consecutive focus turns. Edit revisit: a file edited (attempted) in >= 2 separate
  episodes with another file's focus between them.
- wasted turn: refused repeat (`loop_refused`) or failed edit (output starting "error"/"the text to replace").
  A wasted streak = consecutive wasted turns. Classified: one repeated call (same tool+args), one file (several calls),
  several files, no file (searches).
- worklist size: the task's PRISM start-place count (`gateway.start_places`, frozen); bins <=5, 6-12, >12.
- PRISM order (arm only): after the first `prism_find_references`, the distinct-file sequence of attempted edits,
  compared with the start-place file order: forward share = transitions to a file at the same or a later position.
"""
import collections, glob, json, os, re, statistics, sys

SCE = sys.argv[1]
R4 = os.path.join(SCE, "reports/r4")
FA = {r["run"]: r for r in json.load(open(os.path.join(R4, "retrospective_audit/failure_attribution.json")))["runs"]}
SHOWN = re.compile(r"^(\S+) \(")
EDITS = ("edit_file", "edit_lines")


def places(tid):
    p = glob.glob(os.path.join(R4, "breadth_shard*", f"{tid}__PRISM_GW_C__401.score.json"))[0]
    return (json.load(open(p)).get("gateway") or {}).get("start_places") or []


def turns(run):
    return [json.loads(l) for l in open(glob.glob(os.path.join(R4, "breadth_shard*", run + ".jsonl"))[0])]


def file_of(t):
    a, tool = t.get("args") or {}, t.get("tool")
    if tool in EDITS or tool in ("read_file", "prism_read"):
        return a.get("path")
    if tool == "prism_read_code":
        m = SHOWN.match(t.get("output_head") or "")
        return m.group(1) if m else None
    return None


def wasted(t):
    return bool(t.get("loop_refused")) or (t.get("tool") in EDITS and
                                          (t.get("output_head") or "").startswith(("error", "the text to replace")))


def bin_of(n):
    return "<=5" if n <= 5 else "6-12" if n <= 12 else ">12"


def analyse(run):
    T = turns(run)
    focus = [(t["turn"], file_of(t), t.get("tool")) for t in T if file_of(t)]
    files = [f for _t, f, _x in focus]
    switches = sum(1 for a, b in zip(files, files[1:]) if a != b)
    bounces = sum(1 for a, b, c in zip(files, files[1:], files[2:]) if a == c and a != b)
    episodes = collections.Counter()
    prev = None
    for _t, f, tool in focus:
        if tool in EDITS and f != prev:
            episodes[f] += 1
        prev = f if tool in EDITS else (f if f != prev else prev)
    edit_revisits = sum(1 for n in episodes.values() if n >= 2)
    # wasted streaks
    streaks, cur = [], []
    for t in T:
        if wasted(t):
            cur.append(t)
        elif cur:
            streaks.append(cur); cur = []
    if cur:
        streaks.append(cur)
    cls = collections.Counter()
    single_file_runs = []
    for s in streaks:
        keys = {json.dumps([x.get("tool"), x.get("args")], sort_keys=True) for x in s}
        fs = {file_of(x) for x in s}
        kind = ("one repeated call" if len(keys) == 1 else
                "no file (searches)" if fs == {None} else
                "one file" if len(fs - {None}) == 1 else "several files")
        cls[kind] += len(s)
        if len(fs - {None}) <= 1:
            single_file_runs.append(len(s))
    # longest consecutive wasted turns on a single file (or single call)
    longest = max(single_file_runs or [0])
    return T, {"run": run, "arm": FA[run]["arm"], "family": FA[run]["family"], "resolved": FA[run]["resolved"],
               "primary": FA[run]["primary_cause"], "turns": len(T), "focus_turns": len(files),
               "distinct_files": len(set(files)), "switches": switches,
               "switch_rate": round(switches / (len(files) - 1), 3) if len(files) > 1 else None,
               "bounces": bounces, "edit_revisit_files": edit_revisits,
               "wasted": sum(len(s) for s in streaks), "wasted_by_kind": dict(cls),
               "longest_single_file_wasted_streak": longest, "worklist": len(places(run.split("__")[0]))}


def prism_order(run, T):
    lst = []
    for p in places(run.split("__")[0]):
        f = p.rsplit(":", 1)[0]
        if f not in lst:
            lst.append(f)
    start = next((i for i, t in enumerate(T) if t.get("tool") == "prism_find_references"), None)
    if start is None:
        return None
    seq = []
    for t in T[start + 1:]:
        f = (t.get("args") or {}).get("path") if t.get("tool") in EDITS else None
        if f and (not seq or seq[-1] != f):
            seq.append(f)
    pos = [lst.index(f) for f in seq if f in lst]
    fwd = sum(1 for a, b in zip(pos, pos[1:]) if b >= a)
    # the first wall: first wasted streak of >= 5
    wall, cur = None, []
    for t in T[start + 1:]:
        if wasted(t):
            cur.append(t)
            if len(cur) == 5 and wall is None:
                wall = {"turn": cur[0]["turn"], "files": sorted({str(file_of(x)) for x in cur})}
        else:
            cur = []
    return {"list_files": len(lst), "edit_file_sequence_len": len(seq), "on_list_transitions": max(len(pos) - 1, 0),
            "forward_share": round(fwd / (len(pos) - 1), 3) if len(pos) > 1 else None,
            "distinct_list_files_edited": len(set(f for f in seq if f in lst)), "first_wall": wall,
            "edit_sequence": [f.split("/")[-1] for f in seq][:20]}


out = {"dnc": [], "resolved": [], "prism_order": {"dnc": [], "resolved": []}}
for run, fa in sorted(FA.items()):
    if fa["primary_cause"] != "discovered_not_completed" and not fa["resolved"]:
        continue
    T, rec = analyse(run)
    grp = "resolved" if fa["resolved"] else "dnc"
    out[grp].append(rec)
    if rec["arm"] == "PRISM_GW_C":
        po = prism_order(run, T)
        if po:
            out["prism_order"][grp].append({"run": run, **po})
print(json.dumps(out, indent=1))
