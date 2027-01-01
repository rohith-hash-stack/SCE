"""Navigation ablation probe (docs/r4/phase4/NO_ANCHOR_DESIGN.md §14.3, §15): do v2 summaries help the agent model
pick the function to edit inside files it has already been shown?

Three presentations of the SAME Top-5 files (A2's Dense_src list) and the SAME call-graph neighbour list, differing
only in the note after each signature: (a) none, (b) the docstring's first line (read with `ast`, correct), (c) the
v2 summary (the committed pilot cards, `digest.py:1604` defect included). Each (task, variant) is asked twice: files in
Dense order and reversed. 91 pilot tasks x 3 x 2 = 546 calls.

- `build` (CPU, local): every prompt from committed files (the A2 card table, summaries.jsonl, eval.jsonl, the frozen
  prompts) plus the pilot repositories at the tasks' revisions; writes `prompts.jsonl.gz` and `manifest.json` (the
  trimming and docstring audits). The Kaggle cell only sends the committed prompts.
- `parse_reply`, `score`: the reply parser and the pre-registered go / no-go (§14.3).

    python -m harness.experiments.r4.noanchor.nav_probe build CLONES OUT
    python -m harness.experiments.r4.noanchor.nav_probe report OUT
"""
from __future__ import annotations

import ast
import collections
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys

from harness.experiments.r4.noanchor import phase_a1 as A
from harness.experiments.r4.noanchor import phase_a2 as P

TABLE = os.path.join(A.ROOT, "reports/task_general/phase4/noanchor/a2_pilot/table")
RUN = os.path.join(A.ROOT, "reports/task_general/phase4/noanchor/a2_pilot/run")
VARIANTS = ("a_bare", "b_docstring", "c_cards")
ORDERS = ("dense", "reversed")
TOP_FILES = 5
OUTLINE_CAP_TOKENS = 16000          # §14.3, estimated as characters / 4 (A1's estimate) on the (c) outline
TOKEN_CHARS = 4
MAX_NEIGHBOURS = 10
MAX_CANDIDATES = 3
MANGLE = "rbuRBU"                    # digest.py:1604: .lstrip("rbuRBU") after the quotes are removed

SYSTEM = (
    "You are locating code in a Python repository before an edit. You are given a change request, an outline of "
    "candidate files (one line per function: `line: QualifiedName(signature)`, sometimes followed by ` -- ` and a "
    "short note), and a list of functions connected to them in the call graph. Choose the functions whose code must "
    "change to carry out the request. Reply with JSON only, in exactly this form: "
    '{"candidates": ["path/to/file.py::QualifiedName", ...]} -- at most 3 entries, the most likely first, each '
    "copied from the outline or the neighbour list as path::QualifiedName.")

GO_BAR = {"primary": "pick1", "alpha": 0.10, "min_gain_vs_b": 0.05, "pick3_margin": 0.02, "max_parse_failure": 0.05,
          "arm": "c_cards", "comparators": ("b_docstring", "a_bare")}


# ------------------------------------------------------------------------------------------------ building
def _git(clone, *args):
    return subprocess.run(["git", "-C", clone, *args], capture_output=True, text=True).stdout


def module_of(path: str) -> str:
    return path[:-3].replace("/", ".") if path.endswith(".py") else path


def local_name(qname: str, path: str) -> str:
    """`pkg.mod.Class.method` at `pkg/mod.py` -> `Class.method` (the anchors' own form)."""
    qname = re.sub(r"#\d+$", "", qname)                 # the table's overload suffix (`f#2`)
    mod = module_of(path)
    if mod.endswith(".__init__") and qname.startswith(mod[:-9] + "."):
        return qname[len(mod) - 9 + 1:]
    return qname[len(mod) + 1:] if qname.startswith(mod + ".") else qname


def _doc_line(doc: str | None) -> str:
    for ln in (doc or "").strip().splitlines():
        if ln.strip():
            return " ".join(ln.split())
    return ""


def ast_docstrings(src: str) -> dict:
    """{(def line or first decorator line, name): full docstring}."""
    out = {}
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return out
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            d = ast.get_docstring(n) or ""
            out[(n.lineno, n.name)] = d
            if n.decorator_list:
                out[(min(x.lineno for x in n.decorator_list), n.name)] = d
    return out


def ast_classes(src: str) -> list[tuple[int, str, str]]:
    """[(first line, qualified name, `class Name(bases)`)] for every class, nested ones as Outer.Inner."""
    out = []
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return out

    def walk(node, prefix):
        for n in ast.iter_child_nodes(node):
            if isinstance(n, ast.ClassDef):
                q = prefix + n.name
                bases = ", ".join(ast.get_source_segment(src, b) or "" for b in n.bases)
                lo = min([n.lineno] + [d.lineno for d in n.decorator_list])
                out.append((lo, q, f"class {n.name}" + (f"({' '.join(bases.split())})" if bases else "")))
                walk(n, q + ".")
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                walk(n, prefix + n.name + ".")
    walk(tree, "")
    return out


def _card_field(card: str, name: str) -> list[str]:
    for ln in card.splitlines():
        if ln.startswith(name + ":"):
            v = ln.split(":", 1)[1].split(";", 1)[0].strip()
            return [] if v in ("", "none") else [x.strip() for x in v.split(",") if x.strip()]
    return []


def _seed(funcs: list[dict], chunk) -> dict | None:
    """The function holding the file's best chunk: the innermost whose span contains the chunk's first line, else the
    first one overlapping it."""
    _p, lo, hi = chunk[:3]
    inside = [f for f in funcs if f["lo"] <= lo <= f["hi"]]
    if inside:
        return min(inside, key=lambda f: f["hi"] - f["lo"])
    over = [f for f in funcs if f["lo"] <= hi and f["hi"] >= lo]
    return over[0] if over else None


def _line(f: dict, note: str, with_path: bool = False) -> str:
    name = f"{f['path']}::{f['local']}" if with_path else f"{f['lo']}: {f['local']}"
    return f"{name}{f['signature']}" + (f" -- {note}" if note else "")


def build(clones: str, out: str) -> dict:
    os.makedirs(out, exist_ok=True)
    cards = {json.loads(x)["key"]: json.loads(x)["card"] for x in gzip.open(os.path.join(TABLE, "cards.jsonl.gz"), "rt")}
    meta = {json.loads(x)["key"]: json.loads(x) for x in gzip.open(os.path.join(TABLE, "cards_meta.jsonl.gz"), "rt")}
    summ = {json.loads(x)["key"]: json.loads(x)["summary"] for x in open(os.path.join(RUN, "summaries.jsonl"))}
    states = {}
    for x in gzip.open(os.path.join(TABLE, "state_functions.jsonl.gz"), "rt"):
        d = json.loads(x)
        states[(d["repo"], d["rev"])] = d["functions"]
    ev = {json.loads(x)["id"]: json.loads(x) for x in open(os.path.join(RUN, "eval.jsonl"))}
    tasks = sorted(P.pilot_tasks(), key=lambda t: t["id"])
    srcs: dict = {}
    docs_cache: dict = {}

    def src(repo, rev, path):
        if (repo, rev, path) not in srcs:
            srcs[(repo, rev, path)] = _git(os.path.join(clones, repo), "show", f"{rev}:{path}")
        return srcs[(repo, rev, path)]

    rows, audit = [], {"tasks": {}, "docstring_from_card_input": 0, "docstring_from_ast": 0}
    for t in tasks:
        e = ev[t["id"]]
        fns_all = states[(t["repo"], t["parent"])]
        by_q = {}
        files = list(dict.fromkeys(x[0] for x in e["engines"]["dense_src"]["top"]))[:TOP_FILES]
        best_chunk = {}
        for x in e["engines"]["dense_src"]["top"]:
            best_chunk.setdefault(x[0], x)
        funcs = {}
        for q, path, lo, hi, key in fns_all:
            f = {"q": q, "path": path, "lo": lo, "hi": hi, "key": key, "local": local_name(q, path),
                 "signature": meta[key]["signature"], "summary": summ.get(key, "")}
            by_q.setdefault(q, f)
            funcs.setdefault(path, []).append(f)
        shown = {p: sorted(funcs.get(p, []), key=lambda f: f["lo"]) for p in files}
        # the neighbour list (identical in every variant and order): callers then callees of each file's seed
        neigh, seen = [], set()
        for p in files:
            s = _seed(shown[p], best_chunk[p]) if p in best_chunk else None
            if not s:
                continue
            card = cards[s["key"]]
            for q in _card_field(card, "Direct Callers") + _card_field(card, "Direct Callees"):
                f = by_q.get(q)
                if f and (f["path"], f["local"]) not in seen and len(neigh) < MAX_NEIGHBOURS:
                    neigh.append(f)
                    seen.add((f["path"], f["local"]))
        # trimming on the (c) outline: drop functions furthest (in lines) from their file's best chunk
        def cost(fs):
            return sum(len(_line(f, f["summary"])) + 1 for f in fs) / TOKEN_CHARS
        flat = [f for p in files for f in shown[p]]
        dropped = []
        if cost(flat) > OUTLINE_CAP_TOKENS:
            dist = lambda f: abs(f["lo"] - best_chunk[f["path"]][1])  # noqa: E731
            for f in sorted(flat, key=lambda f: (-dist(f), f["path"], f["lo"])):
                if cost([g for g in flat if g not in dropped]) <= OUTLINE_CAP_TOKENS:
                    break
                dropped.append(f)
        keep = {id(f) for f in flat} - {id(f) for f in dropped}
        shown = {p: [f for f in shown[p] if id(f) in keep] for p in files}
        for f in [f for p in files for f in shown[p]] + neigh:       # (b): the docstring's first line, read with ast
            if "doc" in f:
                continue
            k = (t["repo"], t["parent"], f["path"])
            if k not in docs_cache:
                docs_cache[k] = ast_docstrings(src(*k))
            got = docs_cache[k].get((f["lo"], f["local"].rsplit(".", 1)[-1]))
            f["doc"], f["doc_source"] = (_doc_line(got), "ast") if got is not None else \
                (_doc_line(meta[f["key"]]["docstring"]), "card_input")
        classes = {p: ast_classes(src(t["repo"], t["parent"], p)) for p in files}     # bare in every variant
        # gold: the anchors present at the revision (A1's rule); a function the fix creates cannot be picked
        gold_info = []
        for g in t["anchors"]:
            path, _, qual = g.partition("::")
            text = src(t["repo"], t["parent"], path)
            docs = {}
            try:
                for n in ast.walk(ast.parse(text)):
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        docs.setdefault(n.lineno, ast.get_docstring(n) or "")
            except SyntaxError:
                pass
            sp = A._def_span(text, qual)
            d = docs.get(sp[1], "") if sp else ""
            f = next((f for f in funcs.get(path, []) if f["local"] == qual), None)
            gold_info.append({"anchor": g, "present": bool(sp), "has_docstring": bool(d.strip()),
                              "mangled_in_card": bool(d.strip()) and d.strip()[0] in MANGLE,
                              # the mechanism, confirmed on the card's own input: its docstring is the real one
                              # with the leading r/b/u letters removed
                              "mangle_confirmed_in_card": bool(f) and bool(d.strip()) and d.strip()[0] in MANGLE and
                              " ".join(meta[f["key"]]["docstring"].split())[:40] ==
                              " ".join(d.strip().lstrip(MANGLE).split())[:40],
                              "in_top5_file": path in files,
                              "shown": any(f2["local"] == qual for f2 in shown.get(path, [])) or
                              any(q2 == qual for _lo, q2, _x in classes.get(path, [])),
                              "dropped_by_trim": any(f2["path"] == path and f2["local"] == qual for f2 in dropped),
                              "file_functions": len(funcs.get(path, []))})
        gold = [gi["anchor"] for gi in gold_info if gi["present"]]
        primary = next((gi for gi in gold_info if gi["present"]), gold_info[0])
        shown_names = sorted({f"{f['path']}::{f['local']}" for p in files for f in shown[p]} |
                             {f"{f['path']}::{f['local']}" for f in neigh} |
                             {f"{p}::{q}" for p in files for _lo, q, _x in classes[p]})
        audit["docstring_from_ast"] += sum(f["doc_source"] == "ast" for p in files for f in shown[p])
        audit["docstring_from_card_input"] += sum(f["doc_source"] == "card_input" for p in files for f in shown[p])
        audit["tasks"][t["id"]] = {"files": files, "n_shown": sum(len(v) for v in shown.values()),
                                   "n_neighbours": len(neigh), "trimmed": bool(dropped), "n_dropped": len(dropped),
                                   "gold": gold_info, "gold_has_docstring": primary["has_docstring"],
                                   "gold_file_in_top5": any(g["in_top5_file"] for g in gold_info if g["present"]),
                                   "gold_shown": any(g["shown"] for g in gold_info if g["present"]),
                                   "gold_file_ge20": max(g["file_functions"] for g in gold_info) >= 20,
                                   "gold_dropped_by_trim": any(g["dropped_by_trim"] for g in gold_info)}
        for v in VARIANTS:
            note = {"a_bare": lambda f: "", "b_docstring": lambda f: f["doc"], "c_cards": lambda f: f["summary"]}[v]
            for o in ORDERS:
                order = files if o == "dense" else list(reversed(files))
                parts = [f"Change request:\n{t['prompt'].strip()}", "Candidate files:"]
                for p in order:
                    lines = [(f["lo"], 1, _line(f, note(f))) for f in shown[p]] + \
                        [(lo, 0, f"{lo}: {text}") for lo, _q, text in classes[p]]
                    parts.append(f"### {p}\n" + ("\n".join(x[2] for x in sorted(lines)) or "(no functions)"))
                parts.append("Call-graph neighbours (callers and callees of the best-matching function in each file):\n"
                             + ("\n".join("- " + _line(f, note(f), with_path=True) for f in neigh) or "(none)"))
                user = "\n\n".join(parts)
                rows.append({"id": f"{t['id']}__{v}__{o}", "task": t["id"], "variant": v, "order": o,
                             "system": SYSTEM, "user": user, "gold": gold, "shown": shown_names,
                             "est_tokens": round((len(SYSTEM) + len(user)) / TOKEN_CHARS)})
    with gzip.GzipFile(os.path.join(out, "prompts.jsonl.gz"), "wb", mtime=0, compresslevel=9) as g:
        for r in rows:
            g.write((json.dumps(r, sort_keys=True) + "\n").encode())
    man = summarize_audit(audit, rows)
    json.dump(man, open(os.path.join(out, "manifest.json"), "w"), indent=1)
    return man


def summarize_audit(audit: dict, rows: list[dict]) -> dict:
    T = audit["tasks"]
    golds = [g for a in T.values() for g in a["gold"]]
    est = collections.defaultdict(list)
    for r in rows:
        est[r["variant"]].append(r["est_tokens"])
    pct = lambda xs, q: sorted(xs)[int(round(q * (len(xs) - 1)))]  # noqa: E731
    return {
        "tasks": len(T), "calls": len(rows), "variants": VARIANTS, "orders": ORDERS, "system": SYSTEM,
        "go_bar": GO_BAR, "outline_cap_tokens": OUTLINE_CAP_TOKENS,
        "prompt_est_tokens": {v: {"median": pct(x, .5), "p90": pct(x, .9), "max": max(x)} for v, x in est.items()},
        "docstring_lines": {"from_ast": audit["docstring_from_ast"], "from_card_input_fallback":
                            audit["docstring_from_card_input"]},
        "trim": {"tasks_trimmed": sorted(k for k, a in T.items() if a["trimmed"]),
                 "tasks_gold_dropped": sorted(k for k, a in T.items() if a["gold_dropped_by_trim"]),
                 "functions_dropped": {k: a["n_dropped"] for k, a in T.items() if a["trimmed"]}},
        "docstring_audit": {
            "gold_functions": len(golds), "gold_present": sum(g["present"] for g in golds),
            "gold_present_in_top5_file_not_shown": sum(g["present"] and g["in_top5_file"] and not g["shown"]
                                                       for g in golds),
            "gold_with_docstring": sum(g["has_docstring"] for g in golds),
            "gold_docstring_mangled_in_card": sum(g["mangled_in_card"] for g in golds),
            "gold_mangle_confirmed_in_card": sum(g["mangle_confirmed_in_card"] for g in golds),
            "tasks_primary_gold_has_docstring": sum(a["gold_has_docstring"] for a in T.values()),
            "tasks_with_a_mangled_gold": sorted(k for k, a in T.items() if any(g["mangled_in_card"] for g in a["gold"]))},
        "splits": {"gold_file_in_top5": sum(a["gold_file_in_top5"] for a in T.values()),
                   "gold_shown": sum(a["gold_shown"] for a in T.values()),
                   "gold_file_ge20_functions": sum(a["gold_file_ge20"] for a in T.values())},
        "per_task": {k: {x: a[x] for x in ("gold_has_docstring", "gold_file_in_top5", "gold_shown", "gold_file_ge20", "trimmed",
                                            "gold_dropped_by_trim", "n_shown", "n_neighbours")} for k, a in T.items()}}


# ------------------------------------------------------------------------------------------------ scoring
_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.S)


def parse_reply(text: str | None) -> list[str] | None:
    """The candidate list, or None (a parse failure): JSON `{"candidates": [...]}` (also inside a code fence or after
    other text), or a bare JSON list of strings; at most 3 kept."""
    if not text or not text.strip():
        return None
    blobs = [m.group(1) for m in _FENCE.finditer(text)] + [text]
    for blob in blobs:
        blob = blob.strip()
        cands = []
        for opener, closer in (("{", "}"), ("[", "]")):
            i = blob.find(opener)
            while i != -1:
                depth, j = 0, i
                instr = esc = False
                for j in range(i, len(blob)):
                    ch = blob[j]
                    if instr:
                        esc = (ch == "\\") and not esc
                        if ch == '"' and not esc:
                            instr = False
                        continue
                    if ch == '"':
                        instr = True
                    elif ch == opener:
                        depth += 1
                    elif ch == closer:
                        depth -= 1
                        if depth == 0:
                            cands.append(blob[i:j + 1])
                            break
                i = blob.find(opener, i + 1) if depth else -1
        for c in cands:
            try:
                v = json.loads(c)
            except ValueError:
                continue
            if isinstance(v, dict):
                v = v.get("candidates", v.get("functions"))
            if isinstance(v, list) and v and all(isinstance(x, str) for x in v):
                out = [x for x in (normalize(x) for x in v) if x]
                if out:
                    return out[:MAX_CANDIDATES]
    return None


def normalize(c: str) -> str:
    """`path::Name`, with backticks, a leading `12: `, a trailing signature or ` -- note` removed."""
    c = c.strip().strip("`'\" ")
    c = c.split(" -- ", 1)[0]
    c = re.sub(r"^\d+:\s*", "", c)
    c = re.sub(r"^-\s*", "", c)
    c = re.sub(r"^(?:async\s+)?(?:def|class)\s+", "", c)
    c = re.sub(r"::(?:async\s+)?(?:def|class)\s+", "::", c)
    c = c.split("(", 1)[0].strip()
    if "::" not in c and re.match(r"^[\w./-]+\.py:[A-Za-z_]", c):
        c = c.replace(".py:", ".py::", 1)
    return c


def hits(cands: list[str] | None, gold: list[str], shown: list[str]) -> list[bool]:
    """Per candidate: does it name a gold function? A name without a path counts when it is the gold function's
    qualified name and exactly one shown function has that name."""
    if not cands:
        return []
    by_local = collections.defaultdict(set)
    for s in shown:
        by_local[s.split("::", 1)[-1]].add(s)
    out = []
    for c in cands:
        if "::" in c:
            out.append(c in gold)
        else:
            m = by_local.get(c, set())
            out.append(len(m) == 1 and next(iter(m)) in gold)
    return out


def score(prompts: list[dict], results: list[dict], manifest: dict) -> dict:
    res = {r["id"]: r for r in results}
    per = collections.defaultdict(lambda: collections.defaultdict(dict))
    fails = collections.Counter()
    trunc = collections.Counter()
    for p in prompts:
        r = res.get(p["id"])
        cands = parse_reply(r.get("reply")) if r else None
        h = hits(cands, p["gold"], p["shown"])
        if cands is None:
            fails[p["variant"]] += 1
        if r and r.get("truncated"):
            trunc[p["variant"]] += 1
        per[p["task"]][p["variant"]][p["order"]] = {"pick1": bool(h and h[0]), "pick3": any(h), "parsed": cands is not None}
    n_calls = collections.Counter(p["variant"] for p in prompts)
    tasks = sorted(per)

    def s(t, v, m):
        d = per[t][v]
        return sum(d[o][m] for o in ORDERS if o in d) / len(ORDERS)

    def table(sel):
        return {v: {"n": len(sel), "pick1": round(sum(s(t, v, "pick1") for t in sel) / len(sel), 3) if sel else None,
                    "pick3": round(sum(s(t, v, "pick3") for t in sel) / len(sel), 3) if sel else None}
                for v in VARIANTS}

    def sign(a, b, sel, m="pick1"):
        w = sum(s(t, a, m) > s(t, b, m) for t in sel)
        lo = sum(s(t, a, m) < s(t, b, m) for t in sel)
        return {"wins": w, "losses": lo, "sign_p": round(A._sign_p(w, lo), 4)}
    pt = manifest["per_task"]
    splits = {"all": tasks,
              "gold_has_docstring": [t for t in tasks if pt[t]["gold_has_docstring"]],
              "gold_no_docstring": [t for t in tasks if not pt[t]["gold_has_docstring"]],
              "gold_file_in_top5": [t for t in tasks if pt[t]["gold_file_in_top5"]],
              "gold_file_ge20_functions": [t for t in tasks if pt[t]["gold_file_ge20"]],
              "not_trimmed": [t for t in tasks if not pt[t]["trimmed"]]}
    if manifest["trim"]["tasks_gold_dropped"]:
        splits["gold_not_dropped_by_trim"] = [t for t in tasks if not pt[t]["gold_dropped_by_trim"]]
    tables = {k: table(v) for k, v in splits.items()}
    paired = {k: {f"{a} vs {b}": sign(a, b, v) for a, b in (("c_cards", "b_docstring"), ("c_cards", "a_bare"),
                                                            ("b_docstring", "a_bare"))} for k, v in splits.items()}
    parse_fail = {v: round(fails[v] / n_calls[v], 3) for v in VARIANTS}
    # the pre-registered decision, on all tasks
    al = tables["all"]
    checks = {
        "c_beats_b_sign": paired["all"]["c_cards vs b_docstring"]["wins"] > paired["all"]["c_cards vs b_docstring"]["losses"]
        and paired["all"]["c_cards vs b_docstring"]["sign_p"] < GO_BAR["alpha"],
        "c_beats_a_sign": paired["all"]["c_cards vs a_bare"]["wins"] > paired["all"]["c_cards vs a_bare"]["losses"]
        and paired["all"]["c_cards vs a_bare"]["sign_p"] < GO_BAR["alpha"],
        "gain_vs_b_at_least_0.05": al["c_cards"]["pick1"] - al["b_docstring"]["pick1"] >= GO_BAR["min_gain_vs_b"] - 1e-9,
        "pick3_guardrail": al["c_cards"]["pick3"] >= al["b_docstring"]["pick3"] - GO_BAR["pick3_margin"] - 1e-9,
        "parse_failures_at_most_5pct": all(x <= GO_BAR["max_parse_failure"] for x in parse_fail.values())}
    go = all(checks.values())
    b_over_a = paired["all"]["b_docstring vs a_bare"]
    fallback = "b_docstring" if b_over_a["wins"] > b_over_a["losses"] and b_over_a["sign_p"] < GO_BAR["alpha"] \
        else "a_bare"
    return {"tasks": len(tasks), "calls_answered": len(res), "calls": len(prompts), "parse_failure": parse_fail,
            "truncated_calls": dict(trunc), "tables": tables, "paired": paired, "checks": checks, "go": go,
            "decision": "GO: arm U's outline carries v2 cards; BASE_IDE's carries docstring lines" if go else
            f"NO-GO: no cards; arm U and BASE_IDE both use outline variant {fallback}",
            "audits": {"docstring": manifest["docstring_audit"], "trim": manifest["trim"]}}


def markdown(r: dict) -> str:
    L = ["# Navigation ablation probe (91 pilot tasks x 3 outline variants x 2 file orders)", "",
         f"**{'GO' if r['go'] else 'NO-GO'}** - {r['decision']}.", "",
         f"Calls answered {r['calls_answered']}/{r['calls']}; parse failures {r['parse_failure']}; "
         f"truncated {r['truncated_calls'] or 0}.", "", "| check | pass |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in r["checks"].items()]
    for name, t in r["tables"].items():
        L += ["", f"### {name} (n = {t['a_bare']['n']})", "", "| variant | Pick@1 | Pick@3 |", "|---|---|---|"]
        L += [f"| {v} | {m['pick1']} | {m['pick3']} |" for v, m in t.items()]
        L += ["", "| paired (Pick@1, per task, mean of 2 orders) | wins | losses | sign p |", "|---|---|---|---|"]
        L += [f"| {k} | {v['wins']} | {v['losses']} | {v['sign_p']} |" for k, v in r["paired"][name].items()]
    d, tr = r["audits"]["docstring"], r["audits"]["trim"]
    L += ["", "### Audits", "",
          f"- Gold functions: {d['gold_functions']} ({d['gold_present']} present), {d['gold_with_docstring']} with a "
          f"docstring; {d['gold_docstring_mangled_in_card']} had the `digest.py:1604` leading-letter loss in their card "
          f"input (tasks: {', '.join(d['tasks_with_a_mangled_gold']) or 'none'}).",
          f"- Trimmed tasks (> {OUTLINE_CAP_TOKENS} est. tokens): {len(tr['tasks_trimmed'])}; a gold function dropped "
          f"in {len(tr['tasks_gold_dropped'])} ({', '.join(tr['tasks_gold_dropped']) or 'none'})."]
    return "\n".join(L) + "\n"


def report(out: str) -> dict:
    prompts = [json.loads(x) for x in gzip.open(os.path.join(out, "prompts.jsonl.gz"), "rt")]
    results = [json.loads(x) for x in open(os.path.join(out, "results.jsonl"))] \
        if os.path.exists(os.path.join(out, "results.jsonl")) else []
    man = json.load(open(os.path.join(out, "manifest.json")))
    r = score(prompts, results, man)
    json.dump(r, open(os.path.join(out, "nav_probe.json"), "w"), indent=1)
    open(os.path.join(out, "NAV_PROBE.md"), "w").write(markdown(r))
    return r


def sha256(path: str) -> str:
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main(argv=None) -> int:
    a = argv or sys.argv[1:]
    if a[0] == "build":
        print(json.dumps({k: v for k, v in build(a[1], a[2]).items() if k != "per_task"}, indent=1))
    elif a[0] == "report":
        print(markdown(report(a[1])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
