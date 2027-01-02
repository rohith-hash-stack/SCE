"""PRISM-only graph test picker (Track B, branch `track-b/graph-test-picker`; NO_ANCHOR_DESIGN.md §16.28). Off by
default: `UGateway(graph_test_picker=...)` uses it only when set, and no BASE_IDE path ever builds one.

Given the definitions an edit changed (PRISM qualified names), it ranks the **start-tree** test files that exercise
them, from the graph PRISM already holds (no new index build):

- **tier 0, direct:** a test-file definition (or module-level code) that calls or instantiates a changed definition
  (`walk_callers` hop 1; this includes a call through a re-export alias, `import pkg; pkg.fn()`, which the builder
  resolves);
- **tier 1, imports:** a test file whose references to it are imports or other non-call uses (`references_to`:
  `import`, `value`, `annotation`, ...);
- **tier 2+, transitive:** a test reaching it through production callers, 2 to `max_hops` (6) hops; lower hop first.

Within a tier, files that reach more changed definitions come first, then by path. At most `k` files are returned;
the rest are counted (`beyond`), so a broad module (sqlglot's `expressions`) cannot flood the prompt.

**Isolation.** A file is a candidate only if it is a test file (`is_test_file`), existed in the start tree
(`start_text(rel)` is not None: so never a file the grading patch adds, and the grading patch's versions of existing
files are never read, only the working tree's), and is not a scratch test (`tests/test_scratch_*.py`). The picker
reads no task data, so it cannot name a hidden test.

**Vetting.** A selected file that is not one of the task's visible tests has no start-state result unless
`baseline(rel)` says it passed at the start; such files are marked `unvetted`. Suggest mode lists them, marked; auto
mode never runs them.

**Modes** (`UGateway`): `"suggest"` appends the ranked files to the edit's answer (paths and why only, no test
names); `"auto"` also runs the vetted top-`k` with `run_file(rel)` (the tool layer's test environment, the same runner
`run_tests` uses) and appends one line per file plus the first failing test's short error. Auto mode runs outside
`r3`'s `run_tests`: its results are not in `SharedTools.last_results` and the loop logs them inside the edit's output,
not as a `run_tests` call.
"""
from __future__ import annotations

import os

from harness.experiments.r4.noanchor.arms import is_scratch

DEFAULT_K = 5
CALL_KINDS = {"call", "callref"}


def _rel(path: str, root: str) -> str:
    return os.path.relpath(path, root).replace(os.sep, "/") if os.path.isabs(path) else path


def rank_tests(builder, root: str, seeds: list[str], *, is_test, start_text, visible=(), baseline=None,
               k: int = DEFAULT_K, max_hops: int = 6) -> dict:
    """`{"selected": [{"file", "tier", "hop", "via", "visible", "unvetted"}], "beyond": n, "candidates": n}`."""
    from prism.graph.references import references_to
    from prism.packer.candidate_index import walk_callers
    best: dict[str, dict] = {}

    def offer(rel: str, tier: int, hop: int, via: str):
        if not rel.endswith(".py") or is_scratch(rel) or not is_test(rel) or start_text(rel) is None:
            return
        e = best.get(rel)
        if e is None:
            best[rel] = {"file": rel, "tier": tier, "hop": hop, "via": {via}}
        else:
            e["via"].add(via)
            if (tier, hop) < (e["tier"], e["hop"]):
                e["tier"], e["hop"] = tier, hop

    for q in seeds:
        if builder.symbol_table.get(q) is None:
            continue
        leaf = q.rsplit(".", 1)[-1]
        try:
            hops = walk_callers(builder, q, max_hops=max_hops, include_tests=True).hops
        except Exception:
            hops = {}
        for caller, hop in hops.items():
            s = builder.symbol_table.get(caller)
            if s is not None and s.file:
                offer(_rel(s.file, root), 0 if hop <= 1 else 2, hop, leaf)
        try:
            refs = references_to(builder, q)
        except Exception:
            refs = []
        for r in refs:
            kinds = set(r.get("kinds") or [])
            offer(_rel(r["file"], root), 0 if kinds & CALL_KINDS else 1, 1, leaf)
    vis = set(visible)
    for e in best.values():
        e["visible"] = e["file"] in vis
        e["unvetted"] = not e["visible"] and not (baseline is not None and baseline(e["file"]) is True)
        e["via"] = sorted(e["via"])
    order = sorted(best.values(), key=lambda e: (e["tier"], e["hop"], -len(e["via"]), e["file"]))
    return {"selected": order[:k], "beyond": max(0, len(order) - k), "candidates": len(order)}


_WHY = {0: "calls", 1: "imports or uses"}


def suggest_note(res: dict) -> str:
    if not res["selected"]:
        return ""
    parts = []
    for e in res["selected"]:
        why = _WHY.get(e["tier"], f"reaches in {e['hop']} hops")
        parts.append(f"`{e['file']}` ({why} {', '.join(f'`{v}`' for v in e['via'][:2])}"
                     + ("; not checked at the start" if e["unvetted"] else "") + ")")
    more = f"; {res['beyond']} more not shown" if res["beyond"] else ""
    return "test files that exercise what you changed (start-tree files): " + "; ".join(parts) + more + "."


def auto_note(res: dict, run_file, tail_chars: int = 300) -> tuple[str, list[str]]:
    """Runs the vetted selected files; returns (note, files run)."""
    lines, ran = [], []
    for e in res["selected"]:
        if e["unvetted"]:
            continue
        r = run_file(e["file"]) or {}
        ran.append(e["file"])
        if not r.get("parsed"):
            lines.append(f"{e['file']}: no results (exit {r.get('rc')})")
            continue
        line = f"{e['file']}: {r.get('passed', 0)} passed, {r.get('failed', 0)} failed"
        if r.get("failed"):
            line += " - " + " ".join(str(r.get("tail", "")).split())[-tail_chars:]
        lines.append(line)
    if not lines:
        return "", ran
    return "affected start-tree tests, run after your edit:\n" + "\n".join(lines), ran
