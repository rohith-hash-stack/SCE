"""The change context for one anchor function: everything an AI needs before changing it, in one package.

    1. Codebase      the largest groups, how they call each other, entry points            (layer 5)
    2. Group         the anchor's directory: API, dependencies, conventions                (layer 4)
    3. Anchor        its full code and its digest
    4. Who depends on it   per caller: result use, errors caught or not, arguments, await  (layer 3);
                           then the other uses: imports, `__all__`, type use, isinstance/except, values, decorators
    5. What it depends on  its callees' errors, empty returns and state changes            (layer 3)
    6. Style         conventions of its group and the full code of its closest siblings
    7. Callers' code full code of the direct callers that fit the budget, digests for the rest
    8. Wider impact  transitive callers by hop, and the tests among them

With the anchor's proposed new code, a first section lists the calls that change breaks (`prism.impact.breaks`);
when it finds none the section is left out.

The AI always sees real code (the anchor, its siblings, its callers as far as the budget allows); digests
and statements add what is outside the code it is shown. Sections are filled in priority order under
`budget_tokens`; what does not fit is counted, not dropped silently.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

from prism.graph.entry_points import find_entry_points
from prism.impact.dependencies import CallerReport, Dependency, DependencyAnalyzer
from prism.impact.groups import GroupIndex, GroupSummary
from prism.impact.style import Convention, Sibling, siblings, source_of
from prism.packer.candidate_index import UPSTREAM_WALK_MAX_HOPS, walk_callers
from prism.slicer.tokenizer import count_tokens
from prism.summaries.digest import CERTAIN, DigestBuilder

DEFAULT_BUDGET = 12000
MAX_CALLER_CODE_LINES = 80
#: Uses other than calls listed in section 4 (one line each); the rest are counted.
MAX_REFERENCES = 40
#: Shares of the budget: who depends on the anchor (section 4) and the anchor's own code and digest (section 3).
#: Past them, section 4 is grouped by file (`prism.impact.dependents`) and the anchor's code is given as an outline,
#: so a widely used class's dependents are not cut off by its own long code (scrapy's `Request`: 3,400 tokens of
#: code and digest, then 2,200 of dependents, in a 4,000-token answer).
DEPENDENTS_SHARE = 0.40
ANCHOR_SHARE = 0.30
#: The package's sections (`ChangeContextBuilder.build(sections=...)`): a caller that reads only some of them gets
#: only those computed. `anchor` (the code, its digest and its enclosing block) is always computed.
SECTIONS = ("codebase", "group", "anchor", "callers", "references", "callees", "conventions", "siblings",
            "caller_code", "impact")
#: Callers reached only through value uses (`walk_callers(indirect=True)`) listed by name in the impact section.
INDIRECT_EXAMPLES = 3


#: The group of a package built without sections 2, 6 (`sections=`): empty, and not rendered.
_EMPTY_GROUP = GroupSummary(name="", files=0, functions=0, classes=0)


@dataclass
class ChangeContext:
    anchor: str
    file: str
    lines: tuple[int, int]
    language: str
    codebase: dict
    group: GroupSummary
    anchor_code: str
    anchor_digest: str
    callers: list[CallerReport]
    callees: list[Dependency]
    conventions: list[Convention]
    siblings: list[Sibling]
    caller_code: list[tuple[str, str, str]] = field(default_factory=list)   # (caller, file, code)
    caller_digests: list[tuple[str, str]] = field(default_factory=list)     # (caller, digest)
    impact: dict = field(default_factory=dict)
    omitted: dict = field(default_factory=dict)
    token_count: int = 0
    #: code the reader already has open (`visible`): `(qname, file, (lo, hi))` sent as a pointer, not again
    in_view: list[tuple[str, str, tuple[int, int]]] = field(default_factory=list)
    anchor_in_view: bool = False
    #: with `new_code`: the calls the proposed change breaks (`prism.impact.breaks`); None: not checked
    breaks: list | None = None
    #: uses other than calls (`prism.graph.references.references_to`): imports, type use, values, ...
    references: list = field(default_factory=list)
    references_total: int = 0
    #: section 4 grouped by file (over its budget share); None: listed one by one
    dependents_grouped: list | None = None
    #: the anchor's code given as an outline (over its budget share): its full length in lines
    anchor_outlined_lines: int = 0
    #: an anchor nested in an `if`/`else`, `try`, ... block: where it sits, and the block's lines when it is shown
    anchor_block_note: str = ""
    anchor_block_lines: tuple | None = None

    def to_dict(self) -> dict:
        from dataclasses import asdict
        d = asdict(self)
        d["group"] = asdict(self.group)
        return d


def _rel(path: str, root: str) -> str:
    try:
        return os.path.relpath(path, root)
    except ValueError:
        return path


class ChangeContextBuilder:
    """Change contexts for anchors of one index (sharing digests, groups and entry points)."""

    def __init__(self, builder, repo_root: str, entries=None):
        self.b, self.root = builder, os.path.abspath(repo_root)
        self.entries = entries if entries is not None else find_entry_points(builder)
        self.digests = DigestBuilder(builder, self.entries)
        self._groups = None
        self.deps = DependencyAnalyzer(builder, self.digests, self.root)

    @property
    def groups(self) -> GroupIndex:
        """The directory groups, built on first use (only sections 1, 2 and 6 read them)."""
        if self._groups is None:
            self._groups = GroupIndex(self.b, self.root, self.entries)
        return self._groups

    def _neighbours(self, anchor: str) -> set[str]:
        graph = self.b.graph
        if anchor not in graph:
            return set()
        return {u for u, _v in graph.in_edges(anchor)} | {v for _u, v in graph.out_edges(anchor)}

    def _visible(self, visible) -> dict[str, list[tuple[int, int]]]:
        """`{repo-relative file: [(lo, hi), ...]}` from `{path: [(lo, hi)] | None}` (None: the whole file)."""
        out: dict[str, list[tuple[int, int]]] = {}
        for path, ranges in (visible or {}).items():
            rel = _rel(os.path.join(self.root, path) if not os.path.isabs(path) else path, self.root)
            out.setdefault(rel, []).extend(ranges or [(1, 10 ** 9)])
        return out

    def _enclosing(self, ctx: "ChangeContext", anchor: str) -> None:
        """Phase 3 (the delete-05 fix): an anchor nested in an `if`/`else`, `try`, ... block is shown with that block,
        and a sentence saying where it sits in it (`prism.impact.enclosing`)."""
        if not ctx.file.endswith(".py"):
            return
        from prism.impact.enclosing import MAX_BLOCK_LINES, describe, enclosing_block
        sym = self.b.symbol_table.get(anchor)
        parsed = self.b.parsed_file(sym.file)
        if parsed is None:
            return
        text = parsed.source.decode("utf8", "replace")
        block = enclosing_block(text, sym.line_range[0])
        if block is None:
            return
        ctx.anchor_block_note = describe(block, anchor.rsplit(".", 1)[-1])
        if block["hi"] - block["lo"] + 1 <= MAX_BLOCK_LINES:
            lines = text.splitlines()
            ctx.anchor_code = "\n".join(lines[block["lo"] - 1:block["hi"]])
            ctx.anchor_block_lines = (block["lo"], block["hi"])

    def _fit_anchor(self, ctx: "ChangeContext", anchor: str, budget: int) -> None:
        """An anchor whose code and digest exceed `ANCHOR_SHARE` of the budget is given as an outline, its digest cut
        to the rest of that share (both say so, and where the full text is)."""
        share = int(budget * ANCHOR_SHARE)
        if not ctx.anchor_code or count_tokens(ctx.anchor_code) + count_tokens(ctx.anchor_digest) <= share:
            return
        ctx.anchor_outlined_lines = ctx.anchor_code.count("\n") + 1
        ctx.anchor_code = _outline(self.b, anchor, ctx.anchor_code)
        left = share - count_tokens(ctx.anchor_code)
        dl = ctx.anchor_digest.split("\n")
        keep, used = [], 0
        for ln in dl:
            c = count_tokens(ln) + 1
            if used + c > max(left, 200):
                break
            keep.append(ln)
            used += c
        if len(keep) < len(dl):
            keep.append(f"... {len(dl) - len(keep)} more digest lines (prism_digest gives all)")
        ctx.anchor_digest = "\n".join(keep)

    def _fit_dependents(self, ctx: "ChangeContext", refs: list, budget: int) -> None:
        """Section 4 grouped by file when its one-by-one listing exceeds `DEPENDENTS_SHARE` of the budget."""
        from prism.impact.dependents import Row, listing
        rows = []
        for r in ctx.callers:
            full = [render_caller(r)] + [f"  - L{d.line} {d.aspect}: {d.text}" for d in r.dependencies]
            rows.append(Row(r.caller, r.file, ["calls" if r.certainty == CERTAIN else "calls (possible)"], full,
                            is_test=r.is_test))
        for r in refs:
            rows.append(Row(r["source"], r["file"], list(r["kinds"]), [render_reference(r)], is_test=r["is_test"],
                            is_module=r["is_module"]))
        share = int(budget * DEPENDENTS_SHARE)
        if len(refs) > MAX_REFERENCES:                    # one by one, the list would stop at MAX_REFERENCES
            from prism.impact.dependents import grouped
            ctx.dependents_grouped = grouped(rows, ctx.file, share, count_tokens, GROUPED_INTRO)
            return
        lines, was_grouped = listing(rows, ctx.file, share, count_tokens, GROUPED_INTRO)
        ctx.dependents_grouped = lines if was_grouped else None

    def impact(self, anchor: str, include_tests: bool = True, max_hops: int = UPSTREAM_WALK_MAX_HOPS) -> dict:
        """Section 8: the transitive callers within `max_hops` (by hop), whether the walk was cut there and how many
        callers and tests lie past the cut, the callers reached only through value uses (`partial(...)`, a
        registration call, a dispatch table), and - for a definition with no static caller - the cues that it runs
        anyway (`prism.impact.reachability`) or that none was found."""
        b = self.b
        walk = walk_callers(b, anchor, max_hops=max_hops, include_tests=include_tests, count_beyond=True,
                            indirect=True)
        walked = walk.hops
        by_hop: dict[int, int] = {}
        for _q, hop in walked.items():
            by_hop[hop] = by_hop.get(hop, 0) + 1
        tests = sorted((q for q in walked if (s := b.symbol_table.get(q)) is not None and b._in_test_file(s.file)),
                       key=lambda q: (walked[q], q))  # the most direct tests first
        indirect = sorted(walk.indirect, key=lambda q: (walk.indirect[q], q))
        out = {"transitive_callers": len(walked), "by_hop": dict(sorted(by_hop.items())),
               "tests": tests[:20], "tests_total": len(tests),
               "entry_points_reached": sorted(q for q in walked if q in self.entries)[:10],
               "max_hops": max_hops, "truncated": walk.truncated, "beyond": walk.beyond,
               "beyond_tests": walk.beyond_tests,
               "indirect_callers": len(indirect), "indirect_examples": indirect[:INDIRECT_EXAMPLES],
               "indirect_tests": sum(1 for q in indirect if (s := b.symbol_table.get(q)) is not None
                                     and b._in_test_file(s.file))}
        if not walked:
            from prism.impact.reachability import indirect_cues
            out["reachability"] = [c.to_dict() for c in indirect_cues(b, self.root, anchor)]
        return out

    def _caller_code(self, ctx, callers, view, seen, budget_tokens: int) -> None:
        """Section 7: callers' code under the budget, certain callers first, nearest code first."""
        b = self.b
        spent = count_tokens(render(ctx))
        omitted = 0
        for report in callers:
            if view and seen(report.caller):
                s = b.symbol_table.get(report.caller)
                ctx.in_view.append((report.caller, report.file, tuple(s.line_range)))
                continue
            text = caller_excerpt(b, report)
            cost = count_tokens(text) + 20
            if spent + cost <= budget_tokens:
                ctx.caller_code.append((report.caller, report.file, text))
                spent += cost
                continue
            digest = self.digests.digest(report.caller).render(header=False)
            cost = count_tokens(digest) + 20
            if spent + cost <= budget_tokens:
                ctx.caller_digests.append((report.caller, digest))
                spent += cost
            else:
                omitted += 1
        if omitted:
            ctx.omitted["callers without code or digest (over budget)"] = omitted

    def build(self, anchor: str, budget_tokens: int = DEFAULT_BUDGET, include_tests: bool = True,
              visible=None, new_code: str | None = None, sections=None,
              max_hops: int = UPSTREAM_WALK_MAX_HOPS) -> ChangeContext:
        """The change context for `anchor`. `visible` (`{file: [(first, last line), ...]}`, None for a whole
        file) names code the reader already has open - an editor's file, a prompt's excerpt: code entirely
        inside it is not sent again (a pointer to its lines is), and the freed budget goes to other code.
        `new_code` (the anchor's proposed new code) adds the calls it breaks, checked call site by call site,
        at the top; it is outside the budget (it never displaces callers' code).
        Without `visible` and `new_code` the package is unchanged (version 1).

        `sections` (a subset of `SECTIONS`; None: all) names the sections the caller reads; the others are left
        empty and not computed. `max_hops` caps the impact section's caller walk, which reports what lies past the
        cap (`impact["truncated"]`, `impact["beyond"]`) instead of presenting the capped count as the total."""
        b = self.b
        sym = b.symbol_table.get(anchor)
        if sym is None or b.def_node(anchor) is None:
            raise KeyError(anchor)
        view = self._visible(visible)
        want = set(SECTIONS) if sections is None else (set(sections) | {"anchor"})
        unknown = want - set(SECTIONS)
        if unknown:
            raise ValueError(f"unknown change-context sections: {sorted(unknown)}")

        def seen(qname: str) -> bool:
            s = b.symbol_table.get(qname)
            if s is None:
                return False
            lo, hi = s.line_range
            return any(a <= lo and hi <= z for a, z in view.get(_rel(s.file, self.root), ()))
        need_group = bool(want & {"group", "conventions"})
        group = self.groups.summary(self.groups.of(anchor), self.digests) if need_group else _EMPTY_GROUP
        need_callers = bool(want & {"callers", "references", "caller_code"})
        callers = [r for r in self.deps.callers(anchor) if include_tests or not r.is_test] if need_callers else []
        ctx = ChangeContext(
            anchor=anchor, file=_rel(sym.file, self.root), lines=tuple(sym.line_range), language=str(sym.language_id),
            codebase=self.groups.codebase() if "codebase" in want else {}, group=group,
            anchor_code=source_of(b, anchor), anchor_digest=self.digests.digest(anchor).render(header=False),
            callers=callers if "callers" in want else [],
            callees=self.deps.callees(anchor) if "callees" in want else [],
            conventions=group.conventions if "conventions" in want else [],
            siblings=[Sibling(s.qname, _rel(s.file, self.root), s.lines, s.reason, s.code)
                      for s in siblings(b, anchor, self.groups.of, exclude=self._neighbours(anchor),
                                        k=2 if not view else 12) if not seen(s.qname)][:2]
            if "siblings" in want else [])
        self._enclosing(ctx, anchor)
        if view:
            ctx.anchor_in_view = seen(anchor)
            if ctx.anchor_in_view:
                ctx.anchor_code = ""
                ctx.in_view.append((anchor, ctx.file, ctx.lines))
        if "impact" in want:
            ctx.impact = self.impact(anchor, include_tests=include_tests, max_hops=max_hops)
        all_refs = []
        if "references" in want:
            from prism.graph.references import references_to
            refs = references_to(b, anchor, include_tests=include_tests, skip={r.caller for r in callers})
            ctx.references_total = len(refs)
            all_refs = [{**r, "file": _rel(r["file"], self.root) if r["file"] else None} for r in refs]
            ctx.references = all_refs[:MAX_REFERENCES]
        self._fit_anchor(ctx, anchor, budget_tokens)
        if want & {"callers", "references"}:
            self._fit_dependents(ctx, all_refs, budget_tokens)
        if "caller_code" in want:
            self._caller_code(ctx, callers, view, seen, budget_tokens)
        if new_code is not None:
            from prism.impact.breaks import BreakChecker
            ctx.breaks = BreakChecker(self.deps).check(anchor, new_code, include_tests=include_tests)
        ctx.token_count = count_tokens(render(ctx))
        return ctx


def _outline(builder, anchor: str, code: str) -> str:
    """The anchor's first line and the first line of each definition inside it, with line numbers."""
    sym = builder.symbol_table.get(anchor)
    lo = sym.line_range[0]
    lines = code.split("\n")
    keep = {lo}
    prefix = anchor + "."
    for q in builder._def_nodes:
        if q.startswith(prefix):
            s = builder.symbol_table.get(q)
            if s is None or s.file != sym.file or s.kind not in ("function", "method", "class"):
                continue
            first, last = s.line_range
            n = first
            while n < last and 0 <= n - lo < len(lines) and lines[n - lo].lstrip().startswith("@"):
                n += 1                                      # its own line, not its decorators'
            keep.add(n)
    return "\n".join(f"{n}: {lines[n - lo]}" for n in sorted(keep) if 0 <= n - lo < len(lines))


def parse_visible(specs) -> dict[str, list[tuple[int, int]] | None]:
    """`["a.py", "b.py:10-80"]` -> `{"a.py": None, "b.py": [(10, 80)]}` (None: the whole file is open)."""
    out: dict[str, list[tuple[int, int]] | None] = {}
    for spec in specs or ():
        path, sep, span = spec.rpartition(":")
        if sep and "-" in span and span.replace("-", "").isdigit():
            lo, hi = (int(x) for x in span.split("-", 1))
            if out.get(path, []) is not None:
                out.setdefault(path, []).append((lo, hi))
        else:
            out[spec] = None
    return out


def caller_excerpt(builder, report: CallerReport, context: int = 8) -> str:
    """A caller's code: all of it when short, else its first lines and a window around each call site."""
    sym = builder.symbol_table.get(report.caller)
    lines = source_of(builder, report.caller).splitlines()
    if len(lines) <= MAX_CALLER_CODE_LINES:
        return "\n".join(lines)
    start = sym.line_range[0]
    keep = set(range(0, min(6, len(lines))))
    for d in report.dependencies:
        i = d.line - start
        keep.update(range(max(0, i - context), min(len(lines), i + context + 1)))
    out, previous = [], -1
    for i in sorted(keep):
        if i != previous + 1:
            out.append(f"    # ... lines {start + previous + 1}-{start + i - 1} not shown ...")
        out.append(lines[i])
        previous = i
    if previous < len(lines) - 1:
        out.append(f"    # ... lines {start + previous + 1}-{start + len(lines) - 1} not shown ...")
    return "\n".join(out)


GROUPED_INTRO = ("{n} definitions and modules depend on it, in {files} files - more than this answer holds one by "
                 "one: the nearest in full, the rest by file. Each place breaks if it is renamed, moved or removed.")


def render_caller(r) -> str:
    tag = " (test)" if r.is_test else ""
    cert = "" if r.certainty == CERTAIN else " - linked by name only, possible"
    return f"- `{r.caller}`{tag} ({r.file}){cert}"


def render_reference(r: dict) -> str:
    """One use other than a call: `- `pkg.mod` (module, pkg/mod.py:3, 12): imports it; lists it in `__all__``."""
    from prism.graph.references import describe_kinds
    where = r["file"] or "?"
    if r["lines"]:
        where += ":" + ", ".join(str(n) for n in r["lines"]) + (" ..." if r["count"] > len(r["lines"]) else "")
    tag = "module, " if r["is_module"] else ""
    test = " (test)" if r["is_test"] else ""
    return f"- `{r['source']}`{test} ({tag}{where}): {describe_kinds(r['kinds'])}"


def _fence(lang: str) -> str:
    return {"python": "python", "javascript": "javascript", "typescript": "typescript", "tsx": "tsx",
            "java": "java", "csharp": "csharp", "go": "go"}.get(lang.lower().rsplit(".", 1)[-1], "")


def render(ctx: ChangeContext) -> str:
    fence = _fence(ctx.language)
    out = [f"# Change context: `{ctx.anchor}`", f"{ctx.file}, lines {ctx.lines[0]}-{ctx.lines[1]}", ""]
    if ctx.breaks:  # nothing found: no section (a clean check is not an all-clear)
        from prism.impact.breaks import render_breaks
        out += render_breaks(ctx.breaks).rstrip("\n").split("\n") + [""]

    cb = ctx.codebase
    if cb:
        out += _render_codebase(cb)
    g = ctx.group
    if g is not _EMPTY_GROUP:
        out += _render_group(g)
    out += _render_rest(ctx, fence, g)
    return "\n".join(out) + "\n"


def _render_codebase(cb: dict) -> list[str]:
    out = ["## 1. Codebase", f"{cb['functions']} functions in {cb['groups']} directories; "
            f"{cb['entry_points']} registered entry points; languages: "
            + ", ".join(f"{k} {v}" for k, v in cb["languages"].items()), "",
            "Largest directories (functions, entry points):"]
    out += [f"- `{g}`: {n} functions" + (f", {e} entry points" if e else "") for g, n, e in cb["largest"]]
    if cb["flows"]:
        out += ["", "Strongest calls between directories:"]
        out += [f"- `{u}` -> `{v}`: {n} calls" for u, v, n in cb["flows"]]
    return out + [""]


def _render_group(g) -> list[str]:
    out = [f"## 2. Group `{g.name}`", f"{g.functions} functions, {g.classes} classes in {g.files} files."]
    if g.entry_points:
        out.append("Entry points: " + ", ".join(f"`{q}`" for q in g.entry_points))
    if g.api:
        out.append("Called from other directories (its API): " + ", ".join(f"`{q}` ({n})" for q, n in g.api))
    if g.depends_on:
        out.append("Depends on: " + ", ".join(f"`{q}` ({n} calls)" for q, n in g.depends_on))
    if g.used_by:
        out.append("Used by: " + ", ".join(f"`{q}` ({n} calls)" for q, n in g.used_by))
    return out + [""]


def _render_rest(ctx: ChangeContext, fence: str, g) -> list[str]:
    out = ["## 3. Anchor"]
    if ctx.anchor_in_view:
        out.append(f"Code: already in view ({ctx.file}, lines {ctx.lines[0]}-{ctx.lines[1]}).")
    elif ctx.anchor_outlined_lines:
        out += [f"Code: {ctx.anchor_outlined_lines} lines, too long for this answer; the first line of it and of each "
                f"definition inside it follow (prism_read_code `{ctx.anchor}` gives the full code).",
                f"```{fence}", ctx.anchor_code, "```"]
    else:
        if ctx.anchor_block_note:
            out.append(ctx.anchor_block_note + (f" Lines {ctx.anchor_block_lines[0]}-{ctx.anchor_block_lines[1]} "
                                                f"(the block) follow." if ctx.anchor_block_lines else ""))
        out += [f"```{fence}", ctx.anchor_code, "```"]
    out += ["", "Digest (what its code does, line by line):", "```", ctx.anchor_digest, "```"]

    out += ["", "## 4. Who depends on it"]
    if ctx.dependents_grouped is not None:
        out += ctx.dependents_grouped
    elif not ctx.callers:
        out.append("No callers in the index (an entry point, a callback, or unused)." if not ctx.references
                   else "No calls to it in the index; its other uses are listed below.")
    for r in ctx.callers if ctx.dependents_grouped is None else ():
        out.append(render_caller(r))
        for d in r.dependencies:
            out.append(f"  - L{d.line} {d.aspect}: {d.text}")
    if ctx.references and ctx.dependents_grouped is None:
        out += ["", "Other uses (not calls) - each place breaks if it is renamed, moved or removed:"]
        out += [render_reference(r) for r in ctx.references]
        if ctx.references_total > len(ctx.references):
            out.append(f"- ... {ctx.references_total - len(ctx.references)} more")

    out += ["", "## 5. What it depends on"]
    if not ctx.callees:
        out.append("No resolved callee raises, returns nothing or changes state.")
    for d in ctx.callees:
        cert = "" if d.certainty == CERTAIN else " (possible target)"
        out.append(f"- L{d.line} {d.aspect}: {d.text}{cert}")

    out += ["", "## 6. Style to follow"]
    if ctx.conventions:
        out.append(f"Conventions in `{g.name}`:" if g is not _EMPTY_GROUP else "Conventions of its directory:")
        out += [f"- {c.text}" for c in ctx.conventions]
    for s in ctx.siblings:
        out += ["", f"Sibling `{s.qname}` ({s.file}:{s.lines[0]}; {s.reason}):", f"```{fence}", s.code, "```"]

    callers_in_view = [(q, f, lines) for q, f, lines in ctx.in_view if q != ctx.anchor]
    if ctx.caller_code or ctx.caller_digests or callers_in_view:
        out += ["", "## 7. Callers' code"]
        for q, f, lines in callers_in_view:
            out.append(f"`{q}`: already in view ({f}, lines {lines[0]}-{lines[1]}).")
        for q, f, code in ctx.caller_code:
            out += [f"`{q}` ({f}):", f"```{fence}", code, "```"]
        for q, digest in ctx.caller_digests:
            out += [f"`{q}` (digest only, over the code budget):", "```", digest, "```"]

    imp = ctx.impact
    if imp:
        out += ["", "## 8. Wider impact"] + impact_lines(imp)
    if ctx.omitted:
        out += ["", "Omitted: " + ", ".join(f"{n} {k}" for k, n in ctx.omitted.items())]
    return out


def _hops(by_hop: dict) -> str:
    return ", ".join(f"{h} hop{'s' if str(h) != '1' else ''}: {n}" for h, n in
                     sorted(by_hop.items(), key=lambda kv: int(kv[0])))


def impact_lines(imp: dict) -> list[str]:
    """Section 8 in words that say what the walk covered: the callers within its cap, the cut and what lies past it,
    the callers reached only through value uses, and - with no static caller - why it may still run."""
    from prism.impact.reachability import Cue, no_static_path_lines
    n, cap = imp["transitive_callers"], imp.get("max_hops")
    within = f" within {cap} hops" if cap is not None else ""
    if n:
        out = [f"{n} static transitive caller{'s' if n != 1 else ''}{within}; by distance: {_hops(imp['by_hop'])}"]
    else:
        out = ["0 static callers (no call to it, direct or transitive, in the index)."]
    if imp.get("truncated"):
        beyond, bt = imp.get("beyond", 0), imp.get("beyond_tests")
        out.append(f"Cut at hop {cap}: {beyond} more caller{'s' if beyond != 1 else ''} beyond it"
                   + (f" ({bt} of them tests)" if bt else "") + ", not listed - the counts here are not the total.")
    if imp.get("indirect_callers"):
        k, kt = imp["indirect_callers"], imp.get("indirect_tests", 0)
        out.append(f"+{k} more reached through value uses (`partial(...)`, a registration call, a dispatch table)"
                   + (f", {kt} of them tests" if kt else "") + ", e.g. "
                   + ", ".join(f"`{q}`" for q in imp.get("indirect_examples", [])) + ".")
    if not n:
        cues = [Cue(**c) for c in imp.get("reachability") or []]
        if "reachability" in imp:
            out += no_static_path_lines(cues, indent="")
    if imp.get("entry_points_reached"):
        out.append("Entry points reached: " + ", ".join(f"`{q}`" for q in imp["entry_points_reached"]))
    if imp.get("tests_total"):
        cut = f" within {cap} hops" if imp.get("truncated") else ""
        out.append(f"Tests that reach it{cut} ({imp['tests_total']}): " + ", ".join(f"`{q}`" for q in imp["tests"])
                   + (" ..." if imp["tests_total"] > len(imp["tests"]) else ""))
    return out
