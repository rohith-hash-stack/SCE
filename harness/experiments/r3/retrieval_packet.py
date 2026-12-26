"""Arm PRISM_GW_T's retrieval packet: a lexical (BM25) best-chunk pack, with traceback terms and a tightly capped
backward slice when a failing test's traceback exists (docs/r4/phase3/ARM_T.md).

No model and no embeddings. The same function serves the offline comparison (`task_general/arm_t_offline.py`) and
the arm (`ToolLayer.retrieval_packet`), so what was measured is what the agent is shown.

**The pack.** Python files are cut into definition chunks (each top-level function, each class header and each
method; `task_general.hybrid.file_chunks`). Files are ranked by BM25 over whole files (`task_general.baseline.BM25`)
for the query; each file contributes its best chunk (BM25 over chunks for the same query), in file rank order, while
it fits in the budget.

**With a traceback** (`T_combined`): the query gains the traceback's identifiers, and up to `SLICE_DEFS` definitions
of PRISM's backward slice from the traceback (`prism.slicer.bidirectional.traceback_slice`), each cut to
`SLICE_LINES` lines, go first, within `SLICE_CAP` tokens; the BM25 pack fills the rest of the budget, skipping files
the slice already shows. The three caps were fixed before the offline run (`docs/r4/phase3/ARM_T.md`)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field

BUDGET = 4000
#: `T_combined`'s slice caps, fixed before the offline comparison (the grid around them is a sensitivity check).
SLICE_DEFS = 3
SLICE_LINES = 30
SLICE_CAP = 1000


@dataclass
class Packet:
    text: str
    ranked: list[str]                 # files in the order the packet's ranking puts them (for @k)
    files: list[str]                  # files whose code is in the packet, in order
    tokens: int
    parts: dict = field(default_factory=dict)


def _chunk(lines: list[str], lo: int, hi: int, rel: str, max_lines: int) -> str:
    body = lines[lo - 1:hi]
    if len(body) > max_lines:
        body = body[:max_lines] + [f"    # ... {len(lines[lo - 1:hi]) - max_lines} more lines"]
    return f"# {rel}:{lo}-{hi}\n" + "\n".join(body) + "\n"


class Corpus:
    """The repository's Python files and their definition chunks, with BM25 over both; built once per state."""

    def __init__(self, docs: dict[str, str], allowed=lambda rel: True) -> None:
        from harness.experiments.task_general.baseline import BM25
        from harness.experiments.task_general.hybrid import file_chunks
        self.docs, self.allowed = docs, allowed
        self.lines = {f: t.splitlines() for f, t in docs.items()}
        self.files_bm25 = BM25(docs)
        self.chunks = [c for f in docs if allowed(f) for c in file_chunks(f, docs[f])]
        self._key = {f"{c[0]}:{c[1]}": c for c in self.chunks}
        self.text = {c: _chunk(self.lines[c[0]], c[1], c[2], c[0], 60) for c in self.chunks}
        self.chunks_bm25 = BM25({k: self.text[c] for k, c in self._key.items()})

    def best_chunks(self, query: list[str]) -> tuple[list[str], dict]:
        """`(file ranking, {file: its best chunk})` for `query`."""
        franked = self.files_bm25.rank(query, self.allowed)
        best: dict = {}
        for k in self.chunks_bm25.rank(query, lambda d: True):
            c = self._key[k]
            best.setdefault(c[0], c)
        for c in self.chunks:
            best.setdefault(c[0], c)
        return franked, best


def slice_defs(builder, root: str, traceback_text: str, limit: int = 40) -> list[tuple[str, int, int, str]]:
    """`(file, first line, last line, qualified name)` of the backward slice from a traceback, in slice order."""
    from prism.slicer.bidirectional import traceback_slice
    sl = traceback_slice(builder, root, traceback_text, limit=limit)
    out = []
    for it in sl.items:
        s = builder.symbol_table.get(it.qname)
        if s is None or not s.file:
            continue
        rel = os.path.relpath(s.file, root) if os.path.isabs(s.file) else s.file
        out.append((rel, s.line_range[0], s.line_range[1], it.qname))
    return out


def build_packet(corpus: Corpus, query: list[str], count, traceback_text: str | None = None,
                 slice_items: list[tuple[str, int, int, str]] | None = None, budget: int = BUDGET,
                 k: int = SLICE_DEFS, max_lines: int = SLICE_LINES, cap: int = SLICE_CAP) -> Packet:
    """The packet for `query`. With `traceback_text`, its identifiers join the query; with `slice_items` (and `k`,
    `cap` > 0), the capped slice goes first. `count(text)` is the token count."""
    from harness.experiments.task_general.baseline import words
    q = list(query) + (words(traceback_text) if traceback_text else [])
    franked, best = corpus.best_chunks(q)
    parts, files, ranked, spent = [], [], [], 0
    taken = 0
    for rel, lo, hi, _q in (slice_items or []):
        if taken >= k or cap <= 0:
            break
        if rel not in corpus.lines or not corpus.allowed(rel) or rel in files:
            continue
        text = _chunk(corpus.lines[rel], lo, hi, rel, max_lines)
        c = count(text)
        if spent + c > min(cap, budget):
            continue
        parts.append(text)
        files.append(rel)
        ranked.append(rel)
        spent += c
        taken += 1
    n_slice = len(files)
    for f in franked:
        if f in files or f not in best:
            continue
        if f not in ranked:
            ranked.append(f)
        text = corpus.text[best[f]]
        c = count(text)
        if spent + c > budget:
            continue
        parts.append(text)
        files.append(f)
        spent += c
    return Packet("".join(parts), ranked, files, spent, {"slice_files": n_slice, "bm25_files": len(files) - n_slice})
