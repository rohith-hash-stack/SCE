"""Post-edit graph-delta pilot (docs/r4/POST_EDIT_DELTA_OFFLINE_PLAN.md). Read-only: no model, no benchmark run.

    python -B pilot_delta.py SCE_DIR CLONES_DIR WORK_DIR TOOLS_BIN PILOT_RUNS.json OUT_DIR [RUN ...]

Per pilot run: replay the run's recorded edit calls with the harness's own edit functions on a scratch worktree of the
recorded start state; classify each applied edit structural / non-structural (Python `ast` file summary); on
structural edits (and every 10th non-structural edit, the skip-rule check) compute PRISM's delta (references to removed
or renamed definitions that still resolve to nothing; call sites that no longer fit a changed signature; R2 possible
references), Tier 1 (pyflakes, ruff F) and Tier 2 (pyright basic) new diagnostics, the frozen top-1 item, and
latencies. Fidelity: the replayed final tree against the recorded `final_tree`.

Frozen before the pilot (plan sections 4 and 7, with the user's clarifications of 2026-12-04):
- Top-1 keys: certainty (certain < possible), kind (import < reference < signature < unused), proximity (direct only
  here), novelty (not read or edited by the agent so far < seen), scope (source < tests), path, line.
- G6's denominator is the same as Precision@1's (structural edits with a top-1 item); its numerator excludes
  transient items, so Precision@1 + false alarms + transient = 1 and G3/G6 do not contradict each other.
- pyright: basic mode, Python 3.12, the repository's package root (`src/` when present, else the root) in `include`
  and `extraPaths`, plus `tests/`; config outside the worktree (relative paths), so the tree is never touched.
"""
import ast, collections, difflib, glob, json, os, re, subprocess, sys, time

SCE, CLONES, WORK, TOOLS, PILOT, OUT = sys.argv[1:7]
ONLY = set(sys.argv[7:])
sys.path[:0] = [SCE, os.path.join(SCE, "src")]
from harness.experiments.r4.retrospective.discovery_coverage import final_rec  # noqa: E402
from harness.experiments.r3.working_index import WorkingIndex  # noqa: E402
from harness.experiments.r3.tools import ToolLayer  # noqa: E402
from harness.experiments.r3.shared_tools import SharedTools  # noqa: E402
from harness.experiments.r3.runner import snapshot_tree  # noqa: E402

B = os.path.join(SCE, "harness/experiments/r4/breadth")
TASKS = {t["id"]: t for t in json.load(open(os.path.join(B, "tasks.json")))["tasks"]}
SCORING_TEST = re.compile(r"(^|/)test_phase[23]_")
ARTIFACT_FILES = {"bd-signature-07": {"noxfile.py"}, "bd-delete-05": {"src/packaging/_ranges.py"}}
EDIT_TOOLS = ("edit_file", "edit_lines")
READ_TOOLS = ("read_file", "prism_read", "prism_read_code")
SHOWN = re.compile(r"^(\S+) \((?:lines )?(\d+)-(\d+)")
KIND = {"import": 0, "reference": 1, "signature": 2, "unused": 3, "other": 4}
os.makedirs(OUT, exist_ok=True)


# ------------------------------------------------------------------ static helpers
def modpath(rel):
    m = rel[:-3] if rel.endswith(".py") else rel
    m = m[:-len("/__init__")] if m.endswith("/__init__") else m
    return m.replace("/", ".")


def summary(text):
    """(definitions {qual: signature}, bases, imports, __all__) or None if it does not parse."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    defs, bases, imports, allv = {}, {}, set(), None

    def sig(fn):
        a = fn.args
        return (tuple(x.arg for x in a.posonlyargs), tuple(x.arg for x in a.args), a.vararg is not None,
                tuple(x.arg for x in a.kwonlyargs), a.kwarg is not None, len(a.defaults),
                tuple(d is not None for d in a.kw_defaults))

    def walk(body, prefix):
        nonlocal allv, imports
        for n in body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                q = prefix + n.name
                defs[q] = ("def",) + sig(n)
                walk(n.body, q + ".")
            elif isinstance(n, ast.ClassDef):
                q = prefix + n.name
                defs[q] = ("class",)
                bases[q] = tuple(ast.unparse(b) for b in n.bases)
                walk(n.body, q + ".")
            elif isinstance(n, ast.Import) and not prefix:
                imports |= {("import", a.name, a.asname) for a in n.names}
            elif isinstance(n, ast.ImportFrom) and not prefix:
                imports |= {("from", "." * n.level + (n.module or ""), a.name, a.asname) for a in n.names}
            elif isinstance(n, ast.Assign) and not prefix:
                for t in n.targets:
                    if isinstance(t, ast.Name) and t.id == "__all__":
                        allv = ast.unparse(n.value)
                    elif isinstance(t, ast.Name):
                        defs.setdefault(t.id, ("var",))
            elif isinstance(n, (ast.If, ast.Try)) and not prefix:
                walk(getattr(n, "body", []) + getattr(n, "orelse", []) + getattr(n, "finalbody", []), prefix)
    walk(tree.body, "")
    return defs, bases, frozenset(imports), allv


def enclosing(text, line):
    """The innermost def/class qualname containing `line`, else '<module>'."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return "<unparsed>"
    best = ["<module>"]

    def walk(body, prefix):
        for n in body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                end = getattr(n, "end_lineno", n.lineno)
                start = min([n.lineno] + [d.lineno for d in getattr(n, "decorator_list", [])])
                if start <= line <= end:
                    best[0] = prefix + n.name
                    walk(n.body, prefix + n.name + ".")
    walk(tree.body, "")
    return best[0]


def symbol_text(text, qual):
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    if qual == "<module>":
        return "\n".join(ast.unparse(n) for n in tree.body
                         if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)))
    parts, body = qual.split("."), tree.body
    node = None
    for p in parts:
        node = next((n for n in body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                     and n.name == p), None)
        if node is None:
            return None
        body = node.body
    return ast.unparse(node)


def line_map(a, b):
    out, sm = {}, difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        for k in range(i1, i2):
            out[k + 1] = (j1 + (k - i1) + 1) if tag == "equal" else (min(j2, j1 + (k - i1)) + 1 if j2 > j1 else None)
    return out


def read(path):
    try:
        return open(path, encoding="utf8", errors="replace").read()
    except OSError:
        return None


# ------------------------------------------------------------------ gold locations (start-tree coordinates)
def gold_locations(tid, start_texts):
    text = open(os.path.join(B, "gold", tid + ".patch")).read()
    locs, cur, old_name, lines, i = set(), None, None, text.splitlines(), 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("--- ") and i + 1 < len(lines) and lines[i + 1].startswith("+++ "):
            old, new = ln[4:].strip(), lines[i + 1][4:].strip()
            cur = new[2:] if new != "/dev/null" else old[2:]
            keep = not SCORING_TEST.search(cur) and cur not in ARTIFACT_FILES.get(tid, set())
            if keep and old == "/dev/null":
                locs.add((cur, "<module>"))
            old_name = cur if keep and old != "/dev/null" else None
            i += 2
            continue
        m = re.match(r"@@ -(\d+)(?:,\d+)? ", ln)
        if m and old_name:
            o, i = int(m.group(1)), i + 1
            st = start_texts(old_name)
            while i < len(lines) and not lines[i].startswith(("@@", "--- ", "diff ")):
                c = lines[i][:1]
                if c in "-+" and st is not None:
                    locs.add((old_name, enclosing(st, max(1, o if c == "-" else o - 1))))
                if c in " -":
                    o += 1
                i += 1
            continue
        i += 1
    return locs


# ------------------------------------------------------------------ Tier 1 and Tier 2
def tier1(tools_bin, path, rel):
    """New-diagnostic keys are (file, message-without-line); kinds mapped for ranking."""
    out = []
    r = subprocess.run([os.path.join(tools_bin, "pyflakes"), path], capture_output=True, text=True)
    for ln in (r.stdout + r.stderr).splitlines():
        m = re.match(r".*?:(\d+):(?:\d+:)?\s*(.*)", ln)
        if m:
            msg = m.group(2)
            kind = "reference" if "undefined name" in msg else "unused" if "imported but unused" in msg else "other"
            out.append(("pyflakes", rel, int(m.group(1)), msg, kind))
    r = subprocess.run([os.path.join(tools_bin, "ruff"), "check", "--select", "F", "--output-format", "json",
                        "--no-cache", "--isolated", path], capture_output=True, text=True)
    try:
        for d in json.loads(r.stdout or "[]"):
            code = d.get("code") or ""
            kind = "reference" if code == "F821" else "unused" if code == "F401" else "other"
            out.append(("ruff", rel, d["location"]["row"], f"{code} {d.get('message')}", kind))
    except ValueError:
        pass
    return out


def pyright_cfg(wt, cfgdir):
    root = "src" if os.path.isdir(os.path.join(wt, "src")) else "."
    inc = [root] + (["tests"] if os.path.isdir(os.path.join(wt, "tests")) and root != "." else [])
    rel = os.path.relpath(wt, cfgdir)
    cfg = {"include": [os.path.normpath(os.path.join(rel, p)) for p in inc],
           "extraPaths": [os.path.normpath(os.path.join(rel, root))],
           "exclude": ["**/.git", "**/node_modules", "**/.r3-*"], "typeCheckingMode": "basic", "pythonVersion": "3.12"}
    os.makedirs(cfgdir, exist_ok=True)
    json.dump(cfg, open(os.path.join(cfgdir, "pyrightconfig.json"), "w"))
    return cfg


def pyright(tools_bin, wt, cfgdir):
    t0 = time.time()
    r = subprocess.run([os.path.join(tools_bin, "pyright"), "-p", os.path.join(cfgdir, "pyrightconfig.json"),
                        "--outputjson"], capture_output=True, text=True)
    secs = time.time() - t0
    try:
        d = json.loads(r.stdout)
    except ValueError:
        return [], secs, {"error": (r.stderr or r.stdout)[:300]}
    out = []
    for x in d.get("generalDiagnostics", []):
        rel = os.path.relpath(x["file"], wt)
        rule, msg = x.get("rule") or "", x.get("message", "")
        kind = ("import" if rule == "reportMissingImports" or ("import" in msg.lower() and "unknown import symbol" in msg.lower())
                or "is unknown import symbol" in msg else
                "reference" if rule in ("reportUndefinedVariable", "reportAttributeAccessIssue") or "is not defined" in msg else
                "signature" if rule in ("reportCallIssue",) or "argument" in msg.lower() or "parameter" in msg.lower() else
                "unused" if "not accessed" in msg else "other")
        out.append(("pyright", rel, x["range"]["start"]["line"] + 1, f"{rule} {msg.splitlines()[0]}", kind,
                    x.get("severity")))
    return out, secs, d.get("summary", {})


def new_items(before, after):
    """Items in `after` whose (tool, file, message) multiset count exceeds `before`'s."""
    cb = collections.Counter((x[0], x[1], x[3]) for x in before)
    out = []
    for x in after:
        k = (x[0], x[1], x[3])
        if cb[k] > 0:
            cb[k] -= 1
        else:
            out.append(x)
    return out


# ------------------------------------------------------------------ one run
def replay(run):
    tid = run.split("__")[0]
    task = TASKS[tid]
    out_dir, rec = final_rec(run)
    clone = os.path.join(CLONES, task["repo"])
    base = os.path.join(WORK, run)
    work, shadow, cfgdir = base + "/work", base + "/shadow", base + "/pyright_cfg"
    subprocess.run(["rm", "-rf", base])
    os.makedirs(base)
    subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, rec["parent"]], check=True)
    T = [json.loads(l) for l in open(glob.glob(os.path.join(SCE, "reports/r4/breadth_shard*", run + ".jsonl"))[0])]
    res = {"run": run, "task": tid, "family": task["family"], "arm": run.split("__")[1], "edits": [],
           "latency": {"prism_build_s": [], "delta_s": [], "tier1_s": [], "pyright_s": []}}
    wi = None
    try:
        data = open(os.path.join(out_dir, "final_state", rec["start_patch"]["file"]), "rb").read()
        if data:
            subprocess.run(["git", "apply", "--binary", "--whitespace=nowarn", "-"], cwd=work, input=data, check=True)
        res["start_tree_ok"] = snapshot_tree(work) == rec["start_tree"]
        start_cache = {}

        def start_text(rel):
            if rel not in start_cache:
                start_cache[rel] = read(os.path.join(work, rel)) if not res.get("_started") else None
            return start_cache[rel]
        gold = gold_locations(tid, start_text)
        res["gold_locations"] = sorted(gold)
        # snapshot every start text the gold needs, before any edit
        res["_started"] = True
        t0 = time.time()
        wi = WorkingIndex(work, shadow)
        res["latency"]["initial_build_s"] = round(time.time() - t0, 1)
        layer = ToolLayer(wi, None)
        tools = SharedTools(work, None, [], feedback=True, guards=True, edit_fix=True)
        pyright_cfg(work, cfgdir)
        pr_prev, s, summ = pyright(TOOLS, work, cfgdir)
        res["pyright_initial"] = {"seconds": round(s, 1), "summary": summ}
        def indexed_text(rel):                             # the text PRISM indexed last (its shadow tree)
            return read(os.path.join(shadow, rel))
        seen_read, seen_edit = collections.defaultdict(list), set()
        nonstruct = 0
        for t in T:
            tool, args = t.get("tool"), t.get("args") or {}
            if tool in READ_TOOLS:
                m = SHOWN.match(t.get("output_head") or "")
                if m:
                    seen_read[m.group(1)].append((int(m.group(2)), int(m.group(3))))
            if tool not in EDIT_TOOLS or t.get("gateway_blocked"):
                continue
            rel = args.get("path")
            p = os.path.join(work, rel or "")
            before = read(p)
            try:
                tools.call(tool, **{k: v for k, v in args.items() if k != "confirm"})
            except Exception:                             # a failing call: compared with the log below
                pass
            after = read(p)
            applied = after is not None and after != before          # a created file counts as applied
            rec_err = (t.get("output_head") or "").startswith(("error", "the text to replace"))
            e = {"turn": t["turn"], "file": rel, "applied": applied,
                 "agrees_with_log": None if t.get("loop_refused") else (applied != rec_err)}
            if not applied:
                res["edits"].append(e)
                continue
            seen_edit.add(rel)
            sb, sa = summary(before or ""), summary(after or "")
            ts = time.time()
            # Tier 1 on the edited file, before vs after (single-file tools)
            tmpb = os.path.join(base, "t1_before.py")
            open(tmpb, "w").write(before or "")
            t1b = [(x[0], rel, x[2], x[3], x[4]) for x in tier1(TOOLS, tmpb, rel)]
            t1a = tier1(TOOLS, p, rel)
            t1_new = new_items(t1b, t1a)
            t1_s = time.time() - ts
            structural = sb != sa or any(x[4] == "reference" for x in t1_new)
            e.update(structural=structural, tier1_s=round(t1_s, 2))
            res["latency"]["tier1_s"].append(round(t1_s, 2))
            sampled = False
            if not structural:
                nonstruct += 1
                sampled = nonstruct % 10 == 0
                e["skip_check_sample"] = sampled
                if not sampled:
                    res["edits"].append(e)
                    continue
            # ---- PRISM delta (queries on the last indexed state, then rebuild)
            ts = time.time()
            items = []
            mp = modpath(rel)
            dq_b = (sb[0] if sb else {})
            dq_a = (sa[0] if sa else {})
            removed = [q for q in dq_b if q not in dq_a and dq_b[q][0] in ("def", "class", "var")]
            sig_changed = [q for q in dq_b if q in dq_a and dq_b[q] != dq_a[q] and dq_b[q][0] == "def"]
            for q in removed + sig_changed:
                full = f"{mp}.{q}"
                try:
                    d = layer.reference_places(full)
                except Exception:
                    continue
                leaf = q.rsplit(".", 1)[-1]
                for bucket, certainty in ((d.get("rows") or {}, 0), (d.get("possible") or {}, 1)):
                    for (f, line, _c), (label, _w) in bucket.items():
                        if label == "definition":
                            continue
                        old = (indexed_text(f) or "").splitlines()
                        now_text = read(os.path.join(work, f)) or ""
                        now = now_text.splitlines()
                        nl = line_map(old, now).get(line)
                        if not nl or nl > len(now) or not re.search(rf"\b{re.escape(leaf)}\b", now[nl - 1]):
                            continue
                        src = now[nl - 1].strip()
                        if q in sig_changed:
                            if not call_mismatch(now_text, nl, leaf, dq_a[q]):
                                continue
                            kind = "signature"
                        else:
                            kind = "import" if src.startswith(("import ", "from ")) else "reference"
                        items.append({"certainty": certainty, "kind": kind, "file": f, "line": nl,
                                      "symbol": enclosing(now_text, nl), "target": full, "label": label})
            delta_s = time.time() - ts
            # rebuild the index to this state (timed)
            r = wi.refresh()
            res["latency"]["prism_build_s"].append(round(getattr(r, "build_seconds", 0.0), 2))
            res["latency"]["delta_s"].append(round(delta_s, 2))
            # ---- Tier 2 (whole tree, new diagnostics only)
            pr_now, s, _summ = pyright(TOOLS, work, cfgdir)
            res["latency"]["pyright_s"].append(round(s, 1))
            t2_new = new_items(pr_prev, pr_now)
            pr_prev = pr_now
            # ---- rank: certainty, kind, proximity (direct), novelty, scope, path, line

            def novel(f, line):
                if f in seen_edit:
                    return 1
                return 1 if any(a <= line <= b for a, b in seen_read.get(f, [])) else 0

            def scope(f):
                return 1 if re.search(r"(^|/)tests?/|(^|/)test_", f) else 0
            for it in items:
                it["novelty"] = novel(it["file"], it["line"])
            items.sort(key=lambda x: (x["certainty"], KIND[x["kind"]], 0, x["novelty"], scope(x["file"]),
                                      x["file"], x["line"]))
            top = items[0] if items else None

            def tier_top(lst):
                cand = [{"file": x[1], "line": x[2], "kind": x[4], "msg": x[3],
                         "sev": 0 if (len(x) > 5 and x[5] == "error") else 1} for x in lst]
                for c in cand:
                    c["novelty"] = novel(c["file"], c["line"])
                cand.sort(key=lambda c: (c.get("sev", 0), KIND.get(c["kind"], 4), c["novelty"], scope(c["file"]),
                                         c["file"], c["line"]))
                return cand[0] if cand else None
            t1_top, t2_top = tier_top(t1_new), tier_top(t2_new)
            for tp in (t1_top, t2_top):
                if tp:
                    tp["symbol"] = enclosing(read(os.path.join(work, tp["file"])) or "", tp["line"])
            e.update(sampled_nonstructural=sampled, prism_items=len(items), top=top, tier1_new=len(t1_new),
                     tier2_new=len(t2_new), tier1_top=t1_top, tier2_top=t2_top,
                     tier1_locs=sorted({(x[1], enclosing(read(os.path.join(work, x[1])) or "", x[2])) for x in t1_new}),
                     tier2_locs=sorted({(x[1], enclosing(read(os.path.join(work, x[1])) or "", x[2])) for x in t2_new}),
                     removed=removed[:10], sig_changed=sig_changed[:10])
            for key_ in ("top", "tier1_top", "tier2_top"):
                if e.get(key_):
                    e[key_]["text_at_t"] = symbol_text(read(os.path.join(work, e[key_]["file"])) or "", e[key_]["symbol"])
            res["edits"].append(e)
        # ---- end: fidelity and final texts for transient vs false alarm
        res["final_tree_ok"] = snapshot_tree(work) == rec["final_tree"]
        for e in res["edits"]:
            for key_ in ("top", "tier1_top", "tier2_top"):
                it = e.get(key_)
                if it:
                    it["in_gold"] = (it["file"], it["symbol"]) in gold
                    final = symbol_text(read(os.path.join(work, it["file"])) or "", it["symbol"])
                    it["changed_later"] = final != it.pop("text_at_t", None)
        res.pop("_started", None)
    except Exception as exc:
        res["error"] = f"{type(exc).__name__}: {exc}"[:500]
    finally:
        if wi is not None:
            try:
                wi.close()
            except Exception:
                pass
        subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
        subprocess.run(["git", "-C", clone, "worktree", "prune"], capture_output=True)
    json.dump(res, open(os.path.join(OUT, run + ".json"), "w"), indent=1, default=str)
    return res


def call_mismatch(text, line, leaf, sig):
    """Does a call to `leaf` on `line` no longer fit the new signature? (positional count, unknown keywords,
    missing required keyword-only parameters)."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return False
    _k, posonly, args, var, kwonly, kwarg, ndef, kwdefs = sig
    params = list(posonly) + list(args)
    if params and params[0] in ("self", "cls"):
        params = params[1:]
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and getattr(n, "lineno", None) == line:
            f = n.func
            name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None
            if name != leaf:
                continue
            npos = sum(1 for a in n.args if not isinstance(a, ast.Starred))
            if any(isinstance(a, ast.Starred) for a in n.args) or any(k.arg is None for k in n.keywords):
                return False
            kws = {k.arg for k in n.keywords}
            if not var and npos > len(params):
                return True
            if not kwarg and kws - set(params) - set(kwonly):
                return True
            required_kw = {k for k, has in zip(kwonly, kwdefs) if not has}
            if required_kw - kws:
                return True
    return False


if __name__ == "__main__":
    runs = [r["run"] for r in json.load(open(PILOT))["runs"]]
    for run in runs:
        if ONLY and run not in ONLY:
            continue
        if os.path.exists(os.path.join(OUT, run + ".json")):
            continue
        t0 = time.time()
        r = replay(run)
        print(json.dumps({"run": run, "secs": round(time.time() - t0), "error": r.get("error"),
                          "final_tree_ok": r.get("final_tree_ok"),
                          "structural": sum(1 for e in r["edits"] if e.get("structural"))}), flush=True)
