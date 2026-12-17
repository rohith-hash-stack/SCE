"""Phase 2.5: budgeted BM25 vs PRISM_GW_S, their complementarity, and two deterministic hybrids
(docs/r4/phase2/PHASE2_5_HYBRID_CHECK.md). No model, no embeddings.

    python -B -m harness.experiments.task_general.hybrid CLONES_DIR INSTANCES.jsonl OUT.json \
        --tracebacks TB.jsonl [--jobs N] [--only REPO] [--exclude REPO]
    python -B -m harness.experiments.task_general.hybrid --summarize OUT.json [OUT2.json ...] REPORT.json

Per instance, at its parent commit, on one index (`WorkingIndex`, as `prism_bench` builds it). The systems compared:

| name | what it gives the prompt | ranked list (for @k) |
|---|---|---|
| `bm25_file` | `baseline.py`'s BM25 over whole Python files; within a budget, the files' full text in rank order (a file counts when its first token is inside) | its file ranking (identical to `baseline_bm25.json`) |
| `bm25_chunk` | BM25 over definition chunks (each top-level function, each class header and each method, `CHUNK_MAX_LINES` lines at most), packed whole in rank order | files by first chunk |
| `s` | PRISM_GW_S's menu tools under `prism_bench`'s scripted policy (traceback slice first when one exists) | files by first mention (`prism_bench`) |
| `rrf` | Reciprocal Rank Fusion (k = `RRF_K`) of `bm25_file` and `s`; within a budget, each file's best BM25 chunk, packed in fused order | the fused file ranking |
| `bm25_best_chunk` | `bm25_file`'s ranking packed like `rrf` (one best chunk per file): the fusion-free reference for `rrf` | as `bm25_file` |
| `seeded` | BM25-seeded S: the top `SEEDS` BM25 chunks, mapped to index definitions, seed PRISM S's slicer - the backward slice (from the traceback when there is one, else from the seeds) for `bugfix`, the forward field-edge slice of the class for `field` - and the slice's definitions are fused (RRF) with BM25's chunk definitions and packed, code in full up to `CHUNK_MAX_LINES` lines, into the budget | files by first fused definition |
| `slice_only` | `seeded`'s PRISM slice packed alone (no BM25 definitions): what the slicer contributes | files by first slice definition |

Recall within `BUDGET` tokens counts a gold file when the packed context holds code from it (`s`: when its first
mention falls inside the budget, `prism_bench`'s rule). The budget counts tokens with the harness tokenizer
(`prism_bench.TOKENIZER`), headers included. `seeded` and `slice_only` run on `bugfix` and `field` only.

**Feature track:** S's exemplar as the tool output shows it; when it shows none, the external-decorator fallback
(`prism.impact.exemplar.exemplar_for_decorator_head`), which is not wired into any arm.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import shutil
import subprocess
import tempfile
import time

from harness.experiments.task_general.baseline import BM25, K, query_for, tree
from harness.experiments.task_general.prism_bench import (TOKENIZER, _exemplar_summary, _mentions,
                                                          _run_checkpointed, _worktree, anchors, gold_and_filter,
                                                          identifiers)

BUDGET = 4000
RRF_K = 60
SEEDS = 3
CHUNK_MAX_LINES = 60
SYSTEMS = ("bm25_file", "bm25_chunk", "s", "rrf", "bm25_best_chunk", "seeded", "slice_only")


# ---------------------------------------------------------------- chunks and packing (pure functions, unit-tested)
def file_chunks(rel: str, text: str) -> list[tuple[str, int, int]]:
    """`(file, first line, last line)` per definition chunk: each top-level function, each class's header (up to its
    first method) and each of its methods; decorators included. A file with no definition (or that does not parse)
    is one chunk."""
    lines = text.splitlines()
    try:
        tree_ = ast.parse(text)
    except (SyntaxError, ValueError):
        return [(rel, 1, max(1, len(lines)))]

    def start(n):
        return min([n.lineno] + [d.lineno for d in getattr(n, "decorator_list", [])])
    out = []
    for node in tree_.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.append((rel, start(node), node.end_lineno))
        elif isinstance(node, ast.ClassDef):
            methods = [n for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
            head_end = (start(methods[0]) - 1) if methods else node.end_lineno
            out.append((rel, start(node), max(start(node), head_end)))
            out += [(rel, start(m), m.end_lineno) for m in methods]
    return out or [(rel, 1, max(1, len(lines)))]


def chunk_text(lines: list[str], lo: int, hi: int, rel: str) -> str:
    """A chunk as the prompt shows it: a `# file:lo-hi` header, then at most `CHUNK_MAX_LINES` lines."""
    body = lines[lo - 1:hi]
    if len(body) > CHUNK_MAX_LINES:
        body = body[:CHUNK_MAX_LINES] + [f"    # ... {len(lines[lo - 1:hi]) - CHUNK_MAX_LINES} more lines"]
    return f"# {rel}:{lo}-{hi}\n" + "\n".join(body) + "\n"


def rrf(lists: list[list], k: int = RRF_K) -> list:
    """Reciprocal Rank Fusion: each item scores sum(1 / (k + rank)) over the lists that hold it (rank from 1); ties
    keep the first list's order, then the next's."""
    score: dict = {}
    first: dict = {}
    for li, lst in enumerate(lists):
        for r, x in enumerate(lst, 1):
            score[x] = score.get(x, 0.0) + 1.0 / (k + r)
            first.setdefault(x, (li, r))
    return sorted(score, key=lambda x: (-score[x], first[x]))


def pack(units: list, cost, file_of, budget: int = BUDGET) -> tuple[list[str], set[str], int]:
    """Admit `units` in order while they fit in `budget` tokens (a unit that does not fit is skipped, later ones are
    tried): `(files in order of first unit, files admitted, tokens spent)`."""
    order, admitted, spent = [], set(), 0
    for u in units:
        f = file_of(u)
        if f not in order:
            order.append(f)
        c = cost(u)
        if spent + c <= budget:
            spent += c
            admitted.add(f)
    return order, admitted, spent


def recall(present: set[str], ranked: list[str], found_in_budget: set[str]) -> dict:
    if not present:
        return {f"recall@{k}": None for k in K} | {"recall@4k": None}
    return ({f"recall@{k}": len(present & set(ranked[:k])) / len(present) for k in K}
            | {"recall@4k": len(present & found_in_budget) / len(present)})


# ---------------------------------------------------------------- one instance
def _symbol_for(b, root: str, rel: str, line: int) -> str | None:
    """The innermost indexed function, method or class of `rel` containing `line`."""
    best = None
    cands = [s for s in _by_file(b, root).get(rel, ()) if s.line_range[0] <= line <= s.line_range[1]]
    if cands:
        best = min(cands, key=lambda s: s.line_range[1] - s.line_range[0]).qualified_name
    return best


def _by_file(b, root: str) -> dict:
    idx = getattr(b, "_hybrid_by_file", None)
    if idx is None:
        idx = {}
        for s in b.symbol_table:
            if s.kind in ("function", "method", "class") and s.file:
                rel = os.path.relpath(s.file, root) if os.path.isabs(s.file) else s.file
                idx.setdefault(rel, []).append(s)
        b._hybrid_by_file = idx
    return idx


def head_origin(clone: str, inst: dict, d: dict) -> str | None:
    """What a new definition's decorator head names through the imports of its own file at the commit:
    `inlineCallbacks` imported `from twisted.internet.defer` is `twisted.internet.defer.inlineCallbacks`. None when the
    head's first name is not imported there (a local class, an instance, a name defined in the file)."""
    head = d["decorator"].lstrip("@").split("(", 1)[0].strip()
    first, _, rest = head.partition(".")
    src = subprocess.run(["git", "-C", clone, "show", f"{inst['commit']}:{d['file']}"], capture_output=True,
                         text=True, errors="replace").stdout
    try:
        tree_ = ast.parse(src)
    except (SyntaxError, ValueError):
        return None
    for node in ast.walk(tree_):
        if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            for a in node.names:
                if (a.asname or a.name) == first:
                    return f"{node.module}.{a.name}" + (f".{rest}" if rest else "")
        elif isinstance(node, ast.Import):
            for a in node.names:
                if (a.asname or a.name.split(".")[0]) == first:
                    return (a.name if a.asname else first) + (f".{rest}" if rest else "")
    return None


def is_external(origin: str | None, docs) -> bool:
    """An origin whose top-level package is not a directory or module of the repository."""
    if not origin:
        return False
    top = origin.split(".", 1)[0]
    for f in docs:
        parts = f.split("/")
        if top in parts[:-1] or parts[-1] in (top + ".py",):
            return False
    return True


def decorator_fallback(b, root: str, clone: str, inst: dict, docs) -> list[dict]:
    """Per new definition: its decorator's origin, whether that is outside the repository, and the sibling exemplar
    `exemplar_for_decorator_head` packs for an external one."""
    from prism.impact.exemplar import exemplar_for_decorator_head
    out = []
    for d in inst["new_definitions"]:
        head = d["decorator"].lstrip("@").split("(", 1)[0].strip()
        origin = head_origin(clone, inst, d)
        external = is_external(origin, docs)
        rel = d["file"] if os.path.exists(os.path.join(root, d["file"])) else None
        ex = exemplar_for_decorator_head(b, root, head, rel, budget=1200, origin=origin) if external else None
        out.append({"head": head, "origin": origin, "external": external,
                    "exemplar": None if ex is None else {
                        "sibling": ex.sibling, "tokens": ex.tokens,
                        "parts": {k: sorted({p.where.split(':', 1)[0] for p in ex.parts if p.kind == k})
                                  for k in sorted(ex.covers())}}})
    return out


def run_hybrid(job: tuple) -> dict:
    clones, inst, tb = job
    from harness.experiments.r3.runner import phase2_tools
    from harness.experiments.r3.tools import ToolLayer
    from harness.experiments.r3.working_index import WorkingIndex
    from prism.slicer.bidirectional import backward_slice, forward_slice, traceback_slice
    clone = os.path.join(clones, inst["repo"])
    tmp = tempfile.mkdtemp(prefix="hy-")
    work, shadow = os.path.join(tmp, "work"), os.path.join(tmp, "shadow")
    rec = {"repo": inst["repo"], "commit": inst["commit"], "track": inst["track"]}
    wi = layer = None
    try:
        t0 = time.time()
        _worktree(clone, inst["parent"], work)
        wi = WorkingIndex(work, shadow, incremental=True, lazy_tags=True)
        rec["index_seconds"] = round(time.time() - t0, 1)
        layer = ToolLayer(wi, TOKENIZER if os.path.exists(TOKENIZER) else None, lazy_install=True)
        layer.menu, layer.route_symbols, layer.honest_impact = True, True, True
        phase2_tools(layer)
        toks = layer._toks
        b = wi.builder
        docs = tree(clone, inst["parent"])
        gold, allowed = gold_and_filter(inst)
        present = {g for g in gold if g in docs}
        rec.update(gold=sorted(gold), gold_present=sorted(present), anchor_source="anchors")
        query = query_for(clone, inst)
        sys_out: dict[str, dict] = {}

        # BM25 over files (baseline.py's ranking), whole files within the budget (first token inside)
        franked = BM25(docs).rank(query, allowed)
        off, spent = {}, 0
        for f in franked:
            off[f] = spent
            spent += toks(f"# {f}\n" + docs[f])
            if spent > BUDGET * 4:
                break
        sys_out["bm25_file"] = {"ranked": franked[:50], "found": sorted(f for f, o in off.items() if o < BUDGET)}

        # BM25 over definition chunks
        lines_of = {f: t.splitlines() for f, t in docs.items()}
        chunks = [c for f in docs if allowed(f) for c in file_chunks(f, docs[f])]
        ctext = {c: chunk_text(lines_of[c[0]], c[1], c[2], c[0]) for c in chunks}
        key = {f"{c[0]}:{c[1]}": c for c in chunks}
        cranked = [key[k] for k in BM25({k: ctext[c] for k, c in key.items()}).rank(query, lambda d: True)]
        ccost = {}

        def cost(c):
            if c not in ccost:
                ccost[c] = toks(ctext[c])
            return ccost[c]
        order, found, used = pack(cranked, cost, lambda c: c[0])
        sys_out["bm25_chunk"] = {"ranked": order[:50], "found": sorted(found), "tokens": used}
        best_chunk = {}
        for c in cranked:
            best_chunk.setdefault(c[0], c)
        for c in chunks:
            best_chunk.setdefault(c[0], c)

        def per_file_pack(files):
            return pack([best_chunk[f] for f in files if f in best_chunk], cost, lambda c: c[0])
        _o, found, used = per_file_pack(franked)
        sys_out["bm25_best_chunk"] = {"ranked": franked[:50], "found": sorted(found), "tokens": used}

        # PRISM_GW_S, prism_bench's scripted policy
        files = set(docs)
        idents = identifiers(clone, inst)
        anc = anchors(b, inst, idents, shadow)
        calls = []
        if inst["track"] == "bugfix" and tb and tb.get("text"):
            calls.append(("failure_slice", {"text": tb["text"]}))
            rec["anchor_source"] = "traceback"
        for a in anc:
            calls += [("prism_change_context", {"symbol": a}), ("prism_find_references", {"symbol": a})]
        sranked, soff, spent = [], {}, 0
        for tool, args in calls:
            out = layer.failure_slice(args["text"]) if tool == "failure_slice" else layer.call(tool, **args)
            pos = 0
            for line in out.splitlines(keepends=True):
                for f in _mentions(line, files):
                    if f not in soff and allowed(f):
                        soff[f] = spent + pos
                        sranked.append(f)
                pos += toks(line)
            spent += toks(out)
            if "Example to follow: `" in out and "exemplar" not in rec:
                rec["exemplar"] = _exemplar_summary(out)
        sys_out["s"] = {"ranked": sranked[:50], "found": sorted(f for f, o in soff.items() if o < BUDGET),
                        "tokens": spent}
        rec["anchors"] = anc

        # RRF of BM25 files and S
        fused = rrf([franked, sranked])
        _o, found, used = per_file_pack(fused)
        sys_out["rrf"] = {"ranked": fused[:50], "found": sorted(found), "tokens": used}

        # BM25-seeded S, and its slice alone
        if inst["track"] in ("bugfix", "field"):
            seeds = []
            for c in cranked:
                q = _symbol_for(b, shadow, c[0], c[1] if c[1] == c[2] else min(c[2], c[1] + 1))
                q = q or _symbol_for(b, shadow, c[0], c[1])
                if q and q not in seeds:
                    seeds.append(q)
                if len(seeds) >= SEEDS:
                    break
            if inst["track"] == "bugfix" and tb and tb.get("text"):
                sl = traceback_slice(b, shadow, tb["text"], limit=40)
                how = "traceback"
            elif inst["track"] == "bugfix":
                sl = backward_slice(b, shadow, {q: 0.35 * i for i, q in enumerate(seeds)}, limit=40)
                how = "bm25_seeds"
            else:
                sl = forward_slice(b, shadow, anc[0], limit=40) if anc else None
                how = "field_class"
            plist = [it.qname for it in (sl.items if sl is not None else [])]
            blist = []
            for c in cranked:
                q = _symbol_for(b, shadow, c[0], c[1]) or _symbol_for(b, shadow, c[0], min(c[2], c[1] + 1))
                if q and q not in blist:
                    blist.append(q)
                if len(blist) >= 40:
                    break
            symtext, qfile = {}, {}
            for q in set(plist) | set(blist):
                s = b.symbol_table.get(q)
                if s is None or not s.file:
                    continue
                rel = os.path.relpath(s.file, shadow) if os.path.isabs(s.file) else s.file
                qfile[q] = rel
                lines = lines_of.get(rel)
                if lines is None:
                    continue
                symtext[q] = chunk_text(lines, s.line_range[0], s.line_range[1], rel)

            def scost(q):
                return toks(symtext[q])
            units = [q for q in rrf([plist, blist]) if q in symtext and allowed(qfile[q])]
            order, found, used = pack(units, scost, lambda q: qfile[q])
            sys_out["seeded"] = {"ranked": order[:50], "found": sorted(found), "tokens": used, "slice": how,
                                 "seeds": seeds}
            units = [q for q in plist if q in symtext and allowed(qfile[q])]
            order, found, used = pack(units, scost, lambda q: qfile[q])
            sys_out["slice_only"] = {"ranked": order[:50], "found": sorted(found), "tokens": used}

        for name, o in sys_out.items():
            o.update(recall(present, o["ranked"], set(o["found"])))
        rec["systems"] = sys_out
        rec["bm25_top10_matches_baseline"] = franked[:10]

        # feature track: the external-decorator fallback where S shows no exemplar
        if inst["track"] == "feature":
            rec["decorator_fallback"] = decorator_fallback(b, shadow, clone, inst, docs)
    except Exception as exc:  # noqa: BLE001 - recorded; the run goes on
        import traceback
        where = traceback.extract_tb(exc.__traceback__)[-1]
        rec["error"] = f"{type(exc).__name__}: {exc} at {where.filename}:{where.lineno}"[:500]
    finally:
        for x in (layer, wi):
            try:
                x and x.close()
            except Exception:  # noqa: BLE001
                pass
        subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
        subprocess.run(["git", "-C", clone, "worktree", "prune"], capture_output=True)
        shutil.rmtree(tmp, ignore_errors=True)
    return rec


def run_fallback(job: tuple) -> dict:
    """The feature track's decorator fallback alone (`decorator_fallback`) on an index of the parent commit."""
    clones, inst, _tb = job
    from prism.cli import build_pipeline
    clone = os.path.join(clones, inst["repo"])
    tmp = tempfile.mkdtemp(prefix="hyfb-")
    work = os.path.join(tmp, "work")
    rec = {"repo": inst["repo"], "commit": inst["commit"], "track": inst["track"]}
    try:
        _worktree(clone, inst["parent"], work)
        b, _ = build_pipeline(work, None, use_cache=False, tag=False)
        rec["decorator_fallback"] = decorator_fallback(b, work, clone, inst, tree(clone, inst["parent"]))
    except Exception as exc:  # noqa: BLE001
        rec["error"] = f"{type(exc).__name__}: {exc}"[:300]
    finally:
        subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
        subprocess.run(["git", "-C", clone, "worktree", "prune"], capture_output=True)
        shutil.rmtree(tmp, ignore_errors=True)
    return rec


# ---------------------------------------------------------------- the report
def _mean(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 3) if xs else None


def summarize(rows: list[dict]) -> dict:
    out = {"tracks": {}, "complementarity": {}, "exemplar": {}}
    ok = [r for r in rows if not r.get("error") and r.get("gold_present")]
    for t in ("bugfix", "field", "feature"):
        rs = [r for r in ok if r["track"] == t]
        out["tracks"][t] = {"scored": len(rs)} | {
            name: {m: _mean(r["systems"][name][m] for r in rs if name in r["systems"])
                   for m in ("recall@1", "recall@3", "recall@5", "recall@10", "recall@4k")}
            for name in SYSTEMS if any(name in r["systems"] for r in rs)}
        if t == "bugfix":
            for src in ("traceback", "anchors"):
                sub = [r for r in rs if r["anchor_source"] == src]
                out["tracks"][f"bugfix_{src}"] = {"scored": len(sub)} | {
                    name: {m: _mean(r["systems"][name][m] for r in sub if name in r["systems"])
                           for m in ("recall@5", "recall@10", "recall@4k")}
                    for name in SYSTEMS if any(name in r["systems"] for r in sub)}

        def comp(sub, a, b_, unit):
            res = {"gold_files": 0, f"{a}_only": 0, f"{b_}_only": 0, "both": 0, "neither": 0}
            for r in sub:
                p = set(r["gold_present"])
                if unit == "4k":
                    fa, fb = set(r["systems"][a]["found"]), set(r["systems"][b_]["found"])
                else:
                    fa, fb = set(r["systems"][a]["ranked"][:10]), set(r["systems"][b_]["ranked"][:10])
                res["gold_files"] += len(p)
                res[f"{a}_only"] += len((p & fa) - fb)
                res[f"{b_}_only"] += len((p & fb) - fa)
                res["both"] += len(p & fa & fb)
                res["neither"] += len(p - fa - fb)
            return res
        if t in ("bugfix", "field"):
            for bm in ("bm25_chunk", "bm25_file"):
                out["complementarity"][f"{t}:s_vs_{bm}@4k"] = comp(rs, "s", bm, "4k")
            out["complementarity"][f"{t}:s_vs_bm25_file@10"] = comp(rs, "s", "bm25_file", "10")
            if t == "bugfix":
                sub = [r for r in rs if r["anchor_source"] == "anchors"]
                out["complementarity"]["bugfix_no_traceback:s_vs_bm25_chunk@4k"] = comp(sub, "s", "bm25_chunk", "4k")
                out["complementarity"]["bugfix_no_traceback:s_vs_bm25_file@10"] = comp(sub, "s", "bm25_file", "10")
                out["complementarity"]["bugfix_no_traceback:instances"] = [f"{r['repo']} {r['commit'][:10]}"
                                                                           for r in sub]
    feats = [r for r in rows if r["track"] == "feature" and not r.get("error")]
    shown = [r for r in feats if r.get("exemplar")]

    def complete(parts):
        return "definition" in parts and "test" in parts and bool({"registration", "decorator"} & set(parts))
    fb_rows = [r for r in feats if not r.get("exemplar") and any(x["exemplar"] for x in r.get("decorator_fallback", []))]
    external = [r for r in feats if any(x["external"] for x in r.get("decorator_fallback", []))]
    out["exemplar"] = {
        "feature_instances": len(feats),
        "s_shown": len(shown), "s_complete": sum(complete(r["exemplar"]["parts"]) for r in shown),
        "external_decorator_instances": [f"{r['repo']} {r['commit'][:10]} @{r['decorator_fallback'][0]['head']}"
                                         for r in external],
        "fallback_added": [{"instance": f"{r['repo']} {r['commit'][:10]}",
                            **next(x for x in r["decorator_fallback"] if x["exemplar"])} for r in fb_rows],
        "with_fallback_shown": len(shown) + len(fb_rows),
        "with_fallback_complete": sum(complete(r["exemplar"]["parts"]) for r in shown) + sum(
            complete(next(x for x in r["decorator_fallback"] if x["exemplar"])["exemplar"]["parts"]) for r in fb_rows),
    }
    out["errors"] = [f"{r['repo']} {r['commit'][:10]}: {r['error'][:120]}" for r in rows if r.get("error")]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("args", nargs="+")
    ap.add_argument("--summarize", action="store_true")
    ap.add_argument("--fallback-only", action="store_true", help="feature track: the decorator fallback alone")
    ap.add_argument("--fallback-rows", help="--summarize: take each feature row's decorator_fallback from this file")
    ap.add_argument("--tracebacks")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--only")
    ap.add_argument("--exclude")
    ap.add_argument("--mem-gb", type=float, default=6.0)
    a = ap.parse_args(argv)
    if a.summarize:
        *ins, out = a.args
        rows = {}
        for p in ins:
            for r in json.load(open(p))["instances"]:
                if not r.get("error") or (r["repo"], r["commit"]) not in rows:
                    rows[(r["repo"], r["commit"])] = r
        order = [json.loads(x) for x in open(os.path.join(os.path.dirname(__file__), "..", "..", "..", "reports",
                                                          "task_general", "instances.jsonl"))]
        rows_l = [rows[(i["repo"], i["commit"])] for i in order if (i["repo"], i["commit"]) in rows]
        if a.fallback_rows:
            fb = {(r["repo"], r["commit"]): r for r in json.load(open(a.fallback_rows))["instances"]
                  if not r.get("error")}
            for r in rows_l:
                if r["track"] == "feature" and (r["repo"], r["commit"]) in fb:
                    r["decorator_fallback"] = fb[(r["repo"], r["commit"])]["decorator_fallback"]
        rep = summarize(rows_l)
        json.dump(rep, open(out, "w"), indent=1)
        print(json.dumps({k: v for k, v in rep.items() if k != "complementarity"}, indent=1))
        return 0
    clones, instances, out = a.args
    insts = [json.loads(x) for x in open(instances)]
    if a.only:
        insts = [i for i in insts if i["repo"] == a.only or i["commit"].startswith(a.only)]
    if a.exclude:
        insts = [i for i in insts if i["repo"] != a.exclude]
    tbs = {}
    if a.tracebacks and os.path.exists(a.tracebacks):
        for x in open(a.tracebacks):
            r = json.loads(x)
            if r.get("status") == "traceback":
                tbs[(r["repo"], r["commit"])] = r
    if a.fallback_only:
        insts = [i for i in insts if i["track"] == "feature"]
    jobs = [(os.path.abspath(clones), i, tbs.get((i["repo"], i["commit"]))) for i in insts]
    rows = _run_checkpointed(jobs, a.jobs, out + ".partial.jsonl", a.mem_gb,
                             fn=run_fallback if a.fallback_only else run_hybrid)
    json.dump({"method": "Phase 2.5 hybrid check (harness/experiments/task_general/hybrid.py)",
               "instances": rows}, open(out, "w"), indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
