"""Read-only offline CRUD feasibility check (no model, no run; frozen files only read).

    python -I crud_eval.py SCE_DIR CONSUMPTION_AUDIT_JSON OUT.json

Nodes: PRISM's rank-1 places = the gateway's recorded start worklist (`gateway.start_places` in the frozen
PRISM_GW_C seed-401 score file; identical across seeds for a task). Ground truth: what the answer key (`gold/<id>.patch`)
does at each place's line in the start tree:
  Delete = the line is removed and its hunk block adds nothing; Update = removed and replaced (or the line changes);
  Create = the place is a new file (line 0) the key creates; Read = the key leaves the line unchanged.
Gold-changed places PRISM never listed are counted as misses (recall).
Deterministic predictor (task family + node role only):
  rename / signature: every place Update.  move: the target definition Delete, the new module (`:0`) Create, others
  Update.  delete: the target definition Delete; uses: rule D-upd (Update), D-del (Delete), D-imp (import lines Delete,
  others Update) - three rules, to show the ambiguity.
"""
import collections, glob, json, os, re, sys

SCE, CA, OUT = sys.argv[1:4]
B = os.path.join(SCE, "harness/experiments/r4/breadth")
TASKS = {t["id"]: t for t in json.load(open(os.path.join(B, "tasks.json")))["tasks"]}


SCORING_TEST = re.compile(r"(^|/)test_phase[23]_")
ARTIFACT_FILES = {"bd-signature-07": {"noxfile.py"}, "bd-delete-05": {"src/packaging/_ranges.py"}}  # audit-documented


def parse_gold(text):
    """{file: {"created", "deleted_file", "blocks": [(old_lo, old_hi, removed, added)]}}: contiguous change blocks.
    A pure addition sits at old_lo = old_hi = the old line it follows."""
    files, cur, lines, i = {}, None, text.splitlines(), 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("--- ") and i + 1 < len(lines) and lines[i + 1].startswith("+++ "):
            old, new = ln[4:].strip(), lines[i + 1][4:].strip()
            name = new[2:] if new != "/dev/null" else old[2:]
            cur = files.setdefault(name, {"created": old == "/dev/null", "deleted_file": new == "/dev/null", "blocks": []})
            i += 2
            continue
        m = re.match(r"@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@", ln)
        if m and cur is not None:
            o, i = int(m.group(1)), i + 1
            rm_lo, rm, add = None, 0, 0
            def close():
                if rm or add:
                    lo = rm_lo if rm else o - 1
                    cur["blocks"].append((lo, (rm_lo + rm - 1) if rm else lo, rm, add))
            while i < len(lines) and not lines[i].startswith(("@@", "--- ", "diff ")):
                c = lines[i][:1]
                if c == "-":
                    if add and rm == 0:
                        close(); add = 0
                    if rm == 0:
                        rm_lo = o
                    rm += 1; o += 1
                elif c == "+":
                    add += 1
                else:
                    close(); rm, add, rm_lo = 0, 0, None
                    o += 1
                i += 1
            close()
            continue
        i += 1
    return files


def label(block):
    lo, hi, rm, add = block
    return "Delete" if rm and not add else "Update" if rm and add else "Create"


def start_places(tid):
    p = glob.glob(os.path.join(SCE, "reports/r4/breadth_shard*", f"{tid}__PRISM_GW_C__401.score.json"))[0]
    return (json.load(open(p)).get("gateway") or {}).get("start_places") or []


def is_import(tid, f, line):
    t = TASKS[tid]
    # the start tree's line text, from the answer key's context when available, else unknown
    return None


def truth(gold, f, line):
    g = gold.get(f)
    if line == 0:
        return "Create" if g and g["created"] else "Read"
    if not g:
        return "Read"
    return g["old"].get(line, "Read")


rows = []
for tid, t in sorted(TASKS.items()):
    fam = t["family"]
    gold = {f: g for f, g in parse_gold(open(os.path.join(B, "gold", tid + ".patch")).read()).items()
            if not SCORING_TEST.search(f) and f not in ARTIFACT_FILES.get(tid, set())}
    nodes = []                                             # (file, block or None for a created/deleted file, truth)
    for f, g in gold.items():
        if g["created"]:
            nodes.append((f, (0, 0, 0, 1), "Create"))
        elif g["deleted_file"]:
            nodes.append((f, (1, 10**9, 1, 0), "Delete"))
        else:
            nodes += [(f, b, label(b)) for b in g["blocks"]]
    tpath = (t.get("anchor") or "").split("::")[0] or (t.get("derived") or {}).get("file")
    tline = int(t["target_line"])
    matched = collections.defaultdict(list)
    for pl in start_places(tid):
        f, line = pl.rsplit(":", 1)
        line = int(line)
        is_def = f == tpath and abs(line - tline) <= 1
        if fam in ("rename_hidden", "signature"):
            pred = {"rule": "Update"}
        elif fam == "move":
            pred = {"rule": "Create" if line == 0 else "Delete" if is_def else "Update"}
        else:
            pred = {"D-upd": "Delete" if is_def else "Update", "D-del": "Delete"}
        hit = [k for k, (nf, b, _t) in enumerate(nodes)
               if nf == f and ((line == 0 and b[0] == 0) or (b[0] <= line <= b[1]) or (b[2] == 0 and abs(line - b[0]) <= 1))]
        if not hit:
            rows.append({"task": tid, "family": fam, "place": pl, "def": is_def, "truth": "Read", **pred})
        for k in hit:
            matched[k].append((is_def, pred))
    for k, (f, b, tr) in enumerate(nodes):
        if k in matched:
            is_def, pred = sorted(matched[k], key=lambda x: not x[0])[0]       # the definition's prediction first
            rows.append({"task": tid, "family": fam, "place": f"{f}:{b[0]}-{b[1]}", "def": is_def, "truth": tr, **pred,
                         "places_on_node": len(matched[k])})
        else:
            rows.append({"task": tid, "family": fam, "place": f"{f}:{b[0]}-{b[1]}", "def": False, "truth": tr,
                         "missed": True})

# per family metrics
def metrics(fam, key):
    R = [r for r in rows if r["family"] == fam]
    listed = [r for r in R if not r.get("missed")]
    conf = collections.Counter((r[key], r["truth"]) for r in listed)
    labels = ("Create", "Update", "Delete")
    out = {"listed_places": len(listed), "gold_changes": sum(1 for r in R if r["truth"] != "Read"),
           "gold_changes_listed": sum(1 for r in listed if r["truth"] != "Read"),
           "listed_read_only": sum(1 for r in listed if r["truth"] == "Read"),
           "confusion": {f"{p}->{g}": n for (p, g), n in sorted(conf.items())}}
    for lab in labels:
        pred = sum(1 for r in listed if r[key] == lab)
        tp = sum(1 for r in listed if r[key] == lab and r["truth"] == lab)
        gt = sum(1 for r in R if r["truth"] == lab)
        out[lab] = {"predicted": pred, "correct": tp, "precision": round(tp / pred, 3) if pred else None,
                    "gold": gt, "recall": round(tp / gt, 3) if gt else None}
    return out


fams = {"rename_hidden": ["rule"], "signature": ["rule"], "move": ["rule"], "delete": ["D-upd", "D-del"]}
summary = {fam: {k: metrics(fam, k) for k in ks} for fam, ks in fams.items()}

# headroom on the unresolved runs, using the consumption audit's salience categories
ca = json.load(open(CA))
FA = {r["run"]: r for r in json.load(open(os.path.join(SCE, "reports/r4/retrospective_audit/failure_attribution.json")))["runs"]}
cats = {r["run"]: {f["file"]: f["category"] for f in r["files"]} for r in ca["part1_salience"]}
known_files = {tid: {p.rsplit(":", 1)[0] for p in start_places(tid)} for tid in TASKS}
head = collections.Counter()
detail = []
for run, fa in FA.items():
    if fa["resolved"]:
        continue
    pc = fa["primary_cause"]
    head[("primary", pc)] += 1
    if pc != "discovered_not_completed":
        continue
    tid = fa["task"]
    files = list((fa.get("remaining_places") or {}).keys())
    k = [f for f in files if f in known_files[tid]]
    newinfo = [f for f in k if cats.get(run, {}).get(f) not in ("EDITED", "READ")]
    head[("dnc_runs_with_prism_known_remaining_file", bool(k))] += 1
    head[("dnc_runs_where_a_known_file_was_not_already_edited_or_read", bool(newinfo))] += 1
    detail.append({"run": run, "arm": fa["arm"], "remaining_files": files, "prism_known": k,
                   "known_and_not_already_edited_or_read": newinfo,
                   "categories": cats.get(run, {})})

json.dump({"summary": summary, "rows": rows, "headroom": {f"{a}:{b}": n for (a, b), n in head.items()},
           "headroom_detail": detail}, open(OUT, "w"), indent=1)
print(json.dumps(summary, indent=1)[:6000])
print({f"{a}:{b}": n for (a, b), n in head.items()})
