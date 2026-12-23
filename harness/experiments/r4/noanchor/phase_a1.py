"""Phase A1: no-anchor discovery and expansion, offline (docs/r4/phase4/NO_ANCHOR_DESIGN.md §4, §11).

On the 152 frozen prompts (`frozen_prompts_v1.json`), each engine ranks the start state's code for the prompt alone.
The start state is the task's revision (no failing test applied, §2.4).

**Engines** (all over the same chunks: BASELINE's lexical tool's chunks, `r3/baseline_tools.BaselineTools._chunk`,
which are also the dense index's):

- `grep`: what an agent's first searches find. The prompt's content words (`baseline_tools._words`); a chunk scores
  the number of distinct words it contains, ties broken by their total count. A fixed rule, not tuned.
- `bm25`: BASELINE's `semantic_search` (BM25, k1 1.5, b 0.75, the same tokenizer), over every chunk.
- `dense`: `jinaai/jina-embeddings-v2-base-code`, the stored index (fp16-built) and the query encoded on CPU with
  `onnx/model.onnx` (fp32); cosine.
- `hybrid`: `bm25` and `dense` by reciprocal rank fusion (k = 60).
- `prism_t`: PRISM as-is with no name: arm T's task packet (`ToolLayer._packet`: BM25 over files, each file's best
  definition chunk, test files left out). Arm R has no search beyond `grep`, so R = the `grep` row.

**Ranking unit.** Each engine's chunk ranking is reported as **best chunk per file** (a file appears once, at its best
chunk; the primary view), and raw by chunk.

**Gold.** Each task's anchors at its revision: a refactor's target; a bug-fix's gold functions that exist at the
revision (a function the fix added cannot be found). A ranked chunk *finds* a gold definition when it is in the same
file and the definition's first line is inside the chunk, or the chunk starts inside the definition (a method of a
target class counts; a class's header chunk does not count for one of its methods).

**Metrics.** Top-1 and top-5 (any anchor among the first k entries), reciprocal rank of the first anchor, and
**recall within 4,000 tokens**: the share of the anchors whose chunk is in the pack of the ranking's chunks (each cut
to 60 lines, as arm T's packet) taken in order until 4,000 tokens (4 characters per token).

**Expansion from each engine's own top-1** (never an oracle seed), scored against the task's **all-affected set**
(every gold function that exists at the revision, the anchors included), on Python definition units:

- `plain`: a name-based call graph. Hop 1: every definition whose text uses the seed's name as an identifier (a
  dunder seed uses its class name); hop 2: the same from each hop-1 definition's name (at most 50). This is what
  `grep -w` reaches.
- `prism`: PRISM's resolved references (`ToolLayer.reference_places` rows: resolved calls, instantiations, overrides,
  the reference graph), 2 hops (hop 2 from at most 50 enclosing definitions);
- `prism_possible`: the same plus PRISM's `possible` references (calls matched by name on an untyped receiver),
  which arm R's `prism_find_references` shows the agent apart, labelled.
Both are reported as recall, precision and size of the set, with the seed itself included.

    python -m harness.experiments.r4.noanchor.phase_a1 run CLONES INDEX_DIR OUT [--model-dir DIR] [--no-prism]
    python -m harness.experiments.r4.noanchor.phase_a1 report OUT
"""
from __future__ import annotations

import argparse
import ast
import collections
import gc
import json
import math
import os
import random
import re
import shutil
import subprocess
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
FROZEN = os.path.join(ROOT, "harness/experiments/r4/noanchor/frozen_prompts_v1.json")
ENGINES = ("grep", "bm25", "dense", "hybrid", "prism_t")
BUDGET_TOKENS = 4000
CHUNK_LINES = 60
RRF_K = 60
TOP = 50                     # entries kept per ranking in the results
HOP2_SEEDS = 50
MAX_SET = 2000
SEED = 907


# ---------------------------------------------------------------------------------------------- tasks and gold
def load(frozen: str = FROZEN) -> list[dict]:
    """The frozen prompts joined with their task records (gold, revision)."""
    doc = json.load(open(frozen))
    tasks = {}
    for rel in doc["task_files"].values():
        for t in json.load(open(os.path.join(ROOT, rel)))["tasks"]:
            tasks[t["id"]] = t
    out = []
    for p in doc["prompts"]:
        t = tasks[p["id"]]
        anchors = [t["anchor"]] if t.get("anchor") else list(t["gold_functions"])
        affected = sorted(set(t["gold_functions"]) | set(anchors))
        out.append({**p, "parent": t["parent"], "anchors": anchors, "affected": affected})
    return out


def _def_span(source: str, qual: str):
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return None
    nodes, node = [tree], None
    for part in qual.split("."):
        node = next((n for p in nodes for n in ast.iter_child_nodes(p)
                     if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == part), None)
        if node is None:
            return None
        nodes = [node]
    start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
    return start, node.lineno, node.end_lineno


def gold_spans(work: str, golds: list[str]) -> dict:
    """{gold: (path, first line incl. decorators, def line, last line)} for the gold definitions present at `work`."""
    out = {}
    for g in golds:
        path, _, qual = g.partition("::")
        fp = os.path.join(work, path)
        if not os.path.isfile(fp):
            continue
        sp = _def_span(open(fp, encoding="utf8", errors="replace").read(), qual)
        if sp:
            out[g] = (path, *sp)
    return out


def finds(item, span) -> bool:
    """A ranked chunk `(path, lo, hi)` finds a gold definition `(path, start, def_line, end)`."""
    path, lo, hi = item[:3]
    gpath, gstart, gdef, gend = span
    return path == gpath and (lo <= gdef <= hi or gstart <= lo <= gend)


# ---------------------------------------------------------------------------------------------- the engines
def _words(text: str) -> list[str]:
    from harness.experiments.r3.baseline_tools import _words as w
    return w(text)


class State:
    """One start state: the chunks (the dense index's rows), their texts and words, the vectors."""

    def __init__(self, work: str, chunk_rows: list[dict], vectors=None, cache: dict | None = None):
        """`cache`: {index row: (text, words)}, shared by the start states of one repository (a row is the sha of
        its text, so equal rows have equal text)."""
        self.work = work
        self.chunks = [(c["path"], c["lo"], c["hi"], c["name"]) for c in chunk_rows]
        self.rows = [c.get("row") for c in chunk_rows]
        self._lines: dict[str, list[str]] = {}
        cache = {} if cache is None else cache
        self.texts, self.words = [], []
        for c, r in zip(self.chunks, self.rows):
            hit = cache.get(r) if r is not None else None
            if hit is None:
                text = self._text(c)
                hit = (text, collections.Counter(_words(c[3] + " " + text)))
                if r is not None:
                    cache[r] = hit
            self.texts.append(hit[0])
            self.words.append(hit[1])
        self._lines.clear()
        self.vectors = vectors
        self._V = None
        n = len(self.words)
        self.avg = sum(sum(w.values()) for w in self.words) / max(n, 1)
        self.df = collections.Counter(w for c in self.words for w in c)
        self._tok = None

    def lines(self, path):
        if path not in self._lines:
            try:
                self._lines[path] = open(os.path.join(self.work, path), encoding="utf8",
                                         errors="replace").read().splitlines()
            except OSError:
                self._lines[path] = []
        return self._lines[path]

    def _text(self, c):
        return "\n".join(self.lines(c[0])[c[1] - 1:c[2]])

    def cost(self, i) -> int:
        """Tokens of chunk i as packed: its first CHUNK_LINES lines, about 4 characters per token."""
        return max(1, len("\n".join(self.texts[i].splitlines()[:CHUNK_LINES])) // 4)

    # each returns chunk indices, best first
    def grep(self, query: str) -> list[int]:
        q = list(dict.fromkeys(_words(query)))
        scored = [(-sum(1 for w in q if w in c), -sum(c[w] for w in q), i) for i, c in enumerate(self.words)]
        return [i for d, t, i in sorted(scored) if d < 0]

    def bm25(self, query: str) -> list[int]:
        q = set(_words(query))
        n, k1, b = len(self.words), 1.5, 0.75
        scored = []
        for i, c in enumerate(self.words):
            length, s = sum(c.values()), 0.0
            for w in q:
                tf = c.get(w, 0)
                if tf:
                    idf = math.log(1 + (n - self.df[w] + 0.5) / (self.df[w] + 0.5))
                    s += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * length / max(self.avg, 1)))
            if s > 0:
                scored.append((-s, i))
        return [i for _s, i in sorted(scored)]

    def dense(self, qvec) -> list[int]:
        import numpy as np
        if self.vectors is None or qvec is None:
            return []
        if self._V is None:                                   # this state's vectors, once
            self._V = np.asarray(self.vectors[np.array(self.rows)], dtype=np.float32)
        return [int(i) for i in np.argsort(-(self._V @ np.asarray(qvec, dtype=np.float32)), kind="stable")]


def rrf(*rankings: list[int], k: int = RRF_K) -> list[int]:
    score: dict[int, float] = collections.defaultdict(float)
    for r in rankings:
        for pos, i in enumerate(r):
            score[i] += 1.0 / (k + pos + 1)
    return [i for i, _s in sorted(score.items(), key=lambda x: (-x[1], x[0]))]


def per_file(items: list[tuple]) -> list[tuple]:
    seen, out = set(), []
    for it in items:
        if it[0] not in seen:
            seen.add(it[0])
            out.append(it)
    return out


def metrics(items: list[tuple], spans: dict, cost) -> dict:
    """`items`: (path, lo, hi, ...) best first; `cost(item)`: its tokens; `spans`: the anchors present."""
    if not spans:
        return {"n_anchors": 0}
    rank = next((k for k, it in enumerate(items, 1) if any(finds(it, s) for s in spans.values())), None)
    found, used = set(), 0
    for it in items:
        c = cost(it)
        if used + c > BUDGET_TOKENS:
            continue
        used += c
        found |= {g for g, s in spans.items() if finds(it, s)}
    return {"n_anchors": len(spans), "rank": rank, "top1": rank == 1, "top5": rank is not None and rank <= 5,
            "rr": 1.0 / rank if rank else 0.0, "recall_4k": len(found) / len(spans)}


# ---------------------------------------------------------------------------------------------- expansions
_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def def_units(state: State) -> list[int]:
    return [i for i, c in enumerate(state.chunks) if c[0].endswith(".py") and c[3] and c[3] != "<module>"]


def _leaf(name: str) -> str:
    parts = name.split(".")
    if parts[-1].startswith("__") and parts[-1].endswith("__") and len(parts) > 1:
        return parts[-2]
    return parts[-1]


def plain_expansion(state: State, seed: int) -> set[int]:
    units = def_units(state)
    idx: dict[str, set[int]] = collections.defaultdict(set)
    for i in units:
        for tok in set(_IDENT.findall(state.texts[i])):
            idx[tok].add(i)
    out = {seed}
    hop1 = set(idx.get(_leaf(state.chunks[seed][3]), set())) - {seed} if state.chunks[seed][3] else set()
    out |= hop1
    for j in sorted(hop1, key=lambda j: state.chunks[j][:2])[:HOP2_SEEDS]:
        out |= idx.get(_leaf(state.chunks[j][3]), set())
    return set(sorted(out)[:MAX_SET]) | {seed}


def unit_of(state: State, path: str, line: int) -> int | None:
    """The innermost Python definition chunk holding `path:line`."""
    best = None
    for i in state.py_units.get(path, ()):
        _p, lo, hi, _n = state.chunks[i]
        if lo <= line <= hi and (best is None or hi - lo < state.chunks[best][2] - state.chunks[best][1]):
            best = i
    return best


def prism_expansion(state: State, layer, seed: int) -> tuple[set[int], set[int], str | None]:
    """(resolved only, resolved + possible, error): PRISM's references, 2 hops. `possible` are the calls PRISM
    matched by name only (an untyped receiver); arm R's `prism_find_references` lists them apart, labelled."""
    path, lo, _hi, _n = state.chunks[seed]
    res, allp, err = {seed}, {seed}, None

    def refs(symbol):
        d = layer.reference_places(symbol)
        out = {}
        for kind, table in (("resolved", d["rows"]), ("possible", d.get("possible") or {})):
            units, encl = set(), set()
            for (rel, line, _col), (label, where) in table.items():
                if label == "definition":
                    continue
                u = unit_of(state, rel, line)
                if u is not None:
                    units.add(u)
                if where and where != "<module>":
                    encl.add(where)
            out[kind] = (units, encl)
        return out
    try:
        h = refs(f"{path}:{lo}")
    except Exception as exc:                                 # noqa: BLE001 - no PRISM definition at the seed
        return res, allp, f"{type(exc).__name__}: {str(exc)[:120]}"
    res |= h["resolved"][0]
    allp |= h["resolved"][0] | h["possible"][0]
    for kind, target in (("resolved", res), ("both", allp)):
        encl = h["resolved"][1] | (h["possible"][1] if kind == "both" else set())
        for q in sorted(encl)[:HOP2_SEEDS]:
            try:
                h2 = refs(q)
            except Exception:                                # noqa: BLE001
                continue
            target |= h2["resolved"][0] | (h2["possible"][0] if kind == "both" else set())
    return set(sorted(res)[:MAX_SET]) | {seed}, set(sorted(allp)[:MAX_SET]) | {seed}, err


def expansion_score(state: State, units: set[int], spans: dict) -> dict:
    if not spans:
        return {"n_affected": 0}
    cov = {g for g, s in spans.items() if any(finds(state.chunks[u], s) for u in units)}
    hit = sum(1 for u in units if any(finds(state.chunks[u], s) for s in spans.values()))
    return {"n_affected": len(spans), "size": len(units), "recall": len(cov) / len(spans),
            "precision": hit / max(len(units), 1)}


# ---------------------------------------------------------------------------------------------- one start state
def score_state(tasks: list[dict], work: str, chunk_rows: list[dict], vectors, encode, layer=None,
                cache: dict | None = None) -> list[dict]:
    """Every task on one start state. `encode(text)` -> a unit vector (or None); `layer`: a PRISM ToolLayer over the
    state (None: no `prism_t`, no PRISM expansion)."""
    st = State(work, chunk_rows, vectors, cache)
    st.py_units = collections.defaultdict(list)
    for i in def_units(st):
        st.py_units[st.chunks[i][0]].append(i)
    out = []
    for t in tasks:
        spans = gold_spans(work, t["anchors"])
        aff = gold_spans(work, t["affected"])
        q = t["prompt"]
        chunk_rank = {"grep": st.grep(q), "bm25": st.bm25(q)}
        qv = encode(q) if encode else None
        chunk_rank["dense"] = st.dense(qv)
        chunk_rank["hybrid"] = rrf(chunk_rank["bm25"], chunk_rank["dense"]) if chunk_rank["dense"] else []
        items = {e: [(*st.chunks[i], i) for i in r] for e, r in chunk_rank.items()}
        cost_of = {}
        if layer is not None:
            layer.task_query = q
            p = layer._packet(None)
            corpus = layer._packet_corpus()
            from harness.experiments.task_general.baseline import words as tg_words
            _f, best = corpus.best_chunks(tg_words(q))
            t_items = []
            for f in p.ranked:
                c = best.get(f)
                if c is not None:
                    t_items.append((c[0], c[1], c[2], "", None))
                    cost_of[(c[0], c[1], c[2])] = max(1, len(corpus.text[c]) // 4)
            items["prism_t"] = t_items

        def cost(it):
            if it[4] is None:
                return cost_of.get(it[:3], 1)
            return st.cost(it[4])
        rec = {"id": t["id"], "family": t["family"], "repo": t["repo"], "prompt_pass": t["prompt_pass"],
               "banned_hint_shown": t["banned_hint_shown"], "class_word_subset": t["class_word_subset"],
               "hint_label": t["hint_label"], "n_anchors_listed": len(t["anchors"]), "n_anchors": len(spans),
               "n_affected": len(aff), "engines": {}}
        for e, its in items.items():
            pf = per_file(its)
            rec["engines"][e] = {"per_file": metrics(pf, spans, cost), "chunk": metrics(its, spans, cost),
                                 "top": [list(x[:3]) for x in pf[:TOP]]}
            seed = pf[0][4] if pf else None
            if seed is None and pf:                          # prism_t's item: the state's chunk starting there
                seed = next((i for i, c in enumerate(st.chunks) if c[:2] == pf[0][:2]), None)
            ex = {}
            if seed is not None and st.chunks[seed][3] not in ("", "<module>") and st.chunks[seed][0].endswith(".py"):
                ex["seed"] = list(st.chunks[seed])
                ex["seed_is_anchor"] = any(finds(st.chunks[seed], s) for s in spans.values())
                ex["plain"] = expansion_score(st, plain_expansion(st, seed), aff)
                if layer is not None:
                    units, units_p, err = prism_expansion(st, layer, seed)
                    ex["prism"] = {**expansion_score(st, units, aff), **({"error": err} if err else {})}
                    ex["prism_possible"] = {**expansion_score(st, units_p, aff), **({"error": err} if err else {})}
            else:
                ex["seed"] = list(st.chunks[seed]) if seed is not None else None
                ex["note"] = "top-1 is not a Python definition: no expansion"
            rec["engines"][e]["expansion"] = ex
        out.append(rec)
    return out


# ---------------------------------------------------------------------------------------------- the run
def run(clones: str, index_dir: str, out: str, encode, prism: bool = True, deadline: float | None = None,
        tokenizer: str | None = None, max_states: int | None = None) -> dict:
    """Every frozen task, grouped by start state; one result row per task in `results.jsonl` (the checkpoint)."""
    import numpy as np
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "results.jsonl")
    done = {json.loads(x)["id"] for x in open(path)} if os.path.exists(path) else set()
    tasks = [t for t in load() if t["id"] not in done]
    by_state = collections.defaultdict(list)
    for t in tasks:
        by_state[(t["repo"], t["parent"])].append(t)
    vec_cache: dict[str, object] = {}
    text_cache: dict[str, dict] = {}
    n = 0
    with open(path, "a") as fh:
        for k, ((repo, rev), ts) in enumerate(sorted(by_state.items())):
            if (deadline is not None and time.time() > deadline) or (max_states is not None and k >= max_states):
                break
            t0 = time.time()
            clone = os.path.join(clones, repo)
            work = tempfile.mkdtemp(prefix="a1_")
            subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, rev], check=True)
            layer = wi = None
            index_s = None
            try:
                rows = [json.loads(x) for x in open(os.path.join(index_dir, repo, f"chunks_{rev[:12]}.jsonl"))]
                if repo not in vec_cache:
                    vec_cache.clear()
                    text_cache.clear()
                    vec_cache[repo] = np.load(os.path.join(index_dir, repo, "vectors.f16.npy"), mmap_mode="r")
                    text_cache[repo] = {}
                check = _check_texts(work, rows, os.path.join(index_dir, repo, "texts.jsonl"))
                if prism:
                    from harness.experiments.r3.tools import ToolLayer
                    from harness.experiments.r3.working_index import WorkingIndex
                    shadow = work + "_shadow"
                    t1 = time.time()
                    wi = WorkingIndex(work, shadow, incremental=True, lazy_tags=True)
                    layer = ToolLayer(wi, tokenizer if tokenizer and os.path.exists(tokenizer) else None,
                                      lazy_install=True)
                    layer.menu, layer.route_symbols, layer.honest_impact = True, True, True
                    index_s = round(time.time() - t1, 1)
                recs = score_state(ts, work, rows, vec_cache[repo], encode, layer, text_cache[repo])
                for r in recs:
                    r["state"] = {"repo": repo, "rev": rev, "seconds": round(time.time() - t0, 1),
                                  "index_seconds": index_s, "text_check": check}
                    fh.write(json.dumps(r) + "\n")
                fh.flush()
                n += len(recs)
                print(f"{repo} {rev[:8]}: {len(recs)} tasks, {time.time() - t0:.0f} s, texts {check}", flush=True)
            finally:
                layer = wi = None
                gc.collect()
                subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
                shutil.rmtree(work, ignore_errors=True)
                shutil.rmtree(work + "_shadow", ignore_errors=True)
    total = sum(1 for _ in open(path))
    return {"new": n, "done": total, "total": len(load())}


def _check_texts(work: str, rows: list[dict], texts_path: str, sample: int = 200) -> dict:
    """The index was built from this revision: the sha of a sample of chunk texts, rebuilt here, against the index."""
    import hashlib
    from harness.experiments.r3.baseline_tools import BaselineTools
    shas = {}
    want = set(random.Random(SEED).sample(range(len(rows)), min(sample, len(rows))))
    need = {rows[i]["row"] for i in want}
    with open(texts_path) as fh:
        for k, line in enumerate(fh):
            if k in need:
                shas[k] = json.loads(line)["sha"]
    bt, ok = BaselineTools(work), 0
    for i in want:
        r = rows[i]
        lines = bt._read(r["path"])
        text = f"{r['path']}\n{r['name']}\n" + "\n".join(lines[r["lo"] - 1:r["hi"]])
        ok += hashlib.sha256(text.encode()).hexdigest() == shas.get(r["row"])
    return {"sampled": len(want), "matching": ok}


# ---------------------------------------------------------------------------------------------- the report
SPLITS = {"all": lambda r: True,
          "prompt_pass=1": lambda r: r["prompt_pass"] == 1, "prompt_pass=2": lambda r: r["prompt_pass"] == 2,
          "hint_shown": lambda r: r["banned_hint_shown"], "no_hint_shown": lambda r: not r["banned_hint_shown"],
          "class_word_subset": lambda r: r["class_word_subset"], "not_class_word": lambda r: not r["class_word_subset"]}


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 3) if xs else None


def _sign_p(b: int, w: int) -> float:
    n = b + w
    if n == 0:
        return 1.0
    k = min(b, w)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def _boot_ci(pairs: list[tuple[str, float]], reps: int = 4000) -> tuple[float, float]:
    """95% CI of a mean paired difference, resampling tasks within repository."""
    rng = random.Random(SEED)
    by: dict[str, list[float]] = collections.defaultdict(list)
    for repo, d in pairs:
        by[repo].append(d)
    means = []
    for _ in range(reps):
        s = [rng.choice(v) for v in by.values() for _ in v]
        means.append(sum(s) / len(s))
    means.sort()
    return round(means[int(0.025 * reps)], 3), round(means[int(0.975 * reps) - 1], 3)


def report(out: str) -> dict:
    rows = [json.loads(x) for x in open(os.path.join(out, "results.jsonl"))]
    rows = [r for r in rows if r["n_anchors"] > 0]
    engines = [e for e in ENGINES if any(e in r["engines"] for r in rows)]
    res = {"tasks_scored": len(rows), "engines": engines, "splits": {}, "families": {}, "paired": {},
           "expansion": {}}

    def table(sel):
        t = {}
        for e in engines:
            m = [r["engines"][e]["per_file"] for r in sel if e in r["engines"]]
            c = [r["engines"][e]["chunk"] for r in sel if e in r["engines"]]
            t[e] = {"n": len(m), "top1": _mean([x["top1"] for x in m]), "top5": _mean([x["top5"] for x in m]),
                    "mrr": _mean([x["rr"] for x in m]), "recall_4k": _mean([x["recall_4k"] for x in m]),
                    "chunk_top5": _mean([x["top5"] for x in c])}
        return t
    for name, f in SPLITS.items():
        res["splits"][name] = table([r for r in rows if f(r)])
    for fam in sorted({r["family"] for r in rows}):
        res["families"][fam] = table([r for r in rows if r["family"] == fam])
    pairs = [("dense", "bm25"), ("hybrid", "bm25"), ("hybrid", "dense"), ("bm25", "grep"), ("prism_t", "bm25"),
             ("hybrid", "prism_t")]
    for a, b in pairs:
        if a not in engines or b not in engines:
            continue
        sel = [r for r in rows if a in r["engines"] and b in r["engines"]]
        ra = [r["engines"][a]["per_file"]["rank"] or 10 ** 6 for r in sel]
        rb = [r["engines"][b]["per_file"]["rank"] or 10 ** 6 for r in sel]
        better = sum(x < y for x, y in zip(ra, rb))
        worse = sum(x > y for x, y in zip(ra, rb))
        d5 = [(r["repo"], float(r["engines"][a]["per_file"]["top5"]) - float(r["engines"][b]["per_file"]["top5"]))
              for r in sel]
        res["paired"][f"{a} vs {b}"] = {"better": better, "worse": worse, "ties": len(sel) - better - worse,
                                        "sign_p": round(_sign_p(better, worse), 4),
                                        "top5_diff": _mean([d for _r, d in d5]), "top5_diff_ci95": _boot_ci(d5)}
    for e in engines:
        ex = [r["engines"][e]["expansion"] for r in rows]
        ex = [x for x in ex if "plain" in x]
        entry = {"seeded": len(ex), "seed_is_anchor": sum(x["seed_is_anchor"] for x in ex)}
        for kind in ("plain", "prism", "prism_possible"):
            xs = [x[kind] for x in ex if kind in x and x[kind].get("n_affected")]
            if xs:
                entry[kind] = {"recall": _mean([x["recall"] for x in xs]), "precision": _mean([x["precision"] for x in xs]),
                               "size_median": sorted(x["size"] for x in xs)[len(xs) // 2],
                               "errors": sum(1 for x in xs if x.get("error"))}
        for kind in ("plain", "prism", "prism_possible"):     # the same, only where the seed found an anchor
            xs = [x[kind] for x in ex if kind in x and x["seed_is_anchor"] and x[kind].get("n_affected")]
            if xs:
                entry[kind + "_when_seed_is_anchor"] = {"n": len(xs), "recall": _mean([x["recall"] for x in xs]),
                                                        "precision": _mean([x["precision"] for x in xs])}
        res["expansion"][e] = entry
    res["not_scored"] = sorted(json.loads(x)["id"] for x in open(os.path.join(out, "results.jsonl"))
                               if json.loads(x)["n_anchors"] == 0)
    json.dump(res, open(os.path.join(out, "phase_a1.json"), "w"), indent=1)
    open(os.path.join(out, "PHASE_A1.md"), "w").write(_markdown(res))
    return res


def _markdown(res: dict) -> str:
    L = ["# Phase A1: no-anchor discovery (offline)", "",
         f"{res['tasks_scored']} tasks scored (frozen prompts v1; tasks with no anchor at their revision are left "
         f"out: {res['not_scored'] or 'none'}). Ranking unit: best chunk per file. Recall within 4,000 tokens.", ""]

    def tab(t, title):
        L.extend([f"### {title}", "", "| engine | n | top-1 | top-5 | MRR | recall@4K | top-5 (chunks) |",
                  "|---|---|---|---|---|---|---|"])
        for e, m in t.items():
            L.append(f"| {e} | {m['n']} | {m['top1']} | {m['top5']} | {m['mrr']} | {m['recall_4k']} | "
                     f"{m['chunk_top5']} |")
        L.append("")
    tab(res["splits"]["all"], "All tasks")
    L.extend(["## Paired (rank of the first anchor; top-5 difference with a 95% CI resampled within repository)", "",
              "| comparison | better | worse | ties | sign p | top-5 diff | 95% CI |", "|---|---|---|---|---|---|---|"])
    for k, v in res["paired"].items():
        L.append(f"| {k} | {v['better']} | {v['worse']} | {v['ties']} | {v['sign_p']} | {v['top5_diff']} | "
                 f"{v['top5_diff_ci95']} |")
    L.extend(["", "## Expansion from each engine's own top-1", "",
              "| engine | seeded | seed is an anchor | plain recall / precision / size | PRISM resolved | "
              "PRISM + possible | plain when seed is anchor | PRISM resolved when seed is anchor | "
              "PRISM + possible when seed is anchor |", "|---|---|---|---|---|---|---|---|---|"])
    for e, x in res["expansion"].items():
        def f(k):
            v = x.get(k)
            return f"{v['recall']} / {v['precision']} / {v['size_median']}" if v else "-"

        def g(k):
            v = x.get(k)
            return f"{v['recall']} / {v['precision']} (n {v['n']})" if v else "-"
        L.append(f"| {e} | {x['seeded']} | {x['seed_is_anchor']} | {f('plain')} | {f('prism')} | "
                 f"{f('prism_possible')} | {g('plain_when_seed_is_anchor')} | {g('prism_when_seed_is_anchor')} | "
                 f"{g('prism_possible_when_seed_is_anchor')} |")
    L.extend(["", "## Splits", ""])
    for name, t in res["splits"].items():
        if name != "all":
            tab(t, name)
    L.extend(["## Families", ""])
    for fam, t in res["families"].items():
        tab(t, fam)
    return "\n".join(L)


def onnx_encoder(model_dir: str):
    """The fp32 query encoder (`dense_index.Encoder`, CPU)."""
    from harness.experiments.r4.noanchor.dense_index import Encoder
    enc = Encoder(os.path.join(model_dir, "onnx", "model.onnx"), os.path.join(model_dir, "tokenizer.json"),
                  ["CPUExecutionProvider"], model_file="onnx/model.onnx")
    return lambda text: enc.encode([text])[0]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("run", "report"))
    ap.add_argument("args", nargs="+")
    ap.add_argument("--model-dir")
    ap.add_argument("--no-prism", action="store_true")
    ap.add_argument("--tokenizer")
    a = ap.parse_args(argv)
    if a.mode == "report":
        print(json.dumps(report(a.args[0])["splits"]["all"], indent=1))
        return 0
    clones, index_dir, out = a.args
    enc = onnx_encoder(a.model_dir) if a.model_dir else None
    print(json.dumps(run(clones, index_dir, out, enc, prism=not a.no_prism, tokenizer=a.tokenizer)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
