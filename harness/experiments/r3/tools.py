"""R3's index-backed tools over a WorkingIndex (amendment R3-5, Revisions 1-2).

    layer = ToolLayer(working_index, tokenizer_path)
    text = layer.call("prism_change_context", symbol="pkg.mod.fn")    # tool name first, then its arguments

Every call:
1. refreshes the WorkingIndex (the drift probe; a cold-build-equivalent rebuild only if the shown bytes moved);
2. runs the tool against the shadow tree's index, through PRISM's own code paths:
   - `prism_change_context`, `prism_blast_radius` and `prism_ask`: the MCP server's tool functions
     (`prism.mcp.server`), answering from this layer's PRISM session (`prism.session.Session` over the WorkingIndex,
     passed as `session_id`), whose RepoContext is built from the WorkingIndex's builder exactly as
     `GraphCache._index` builds one;
   - `prism_new_function_context`: `prism.impact.newcode` (no MCP tool exists);
   - `prism_digest`: `prism.summaries.digest.DigestBuilder`, digest v2 (no MCP tool exists);
   - `related_code` (the baseline's version): BM25 over the index's production functions, as code, R1's control;
3. turns the shadow's absolute paths into repo-relative ones;
4. prepends the R3-5 notice for every gated file the answer touches (its path, or a symbol defined in it, appears);
5. cuts the answer at the per-call cap (4,000 Qwen2.5 tokens), marking the cut; the notice is placed in front of
   the capped answer, outside the cap, so it never changes what is served.

Settings shared by both versions and fixed here (harness choices, not rules): budgets equal to the 4,000-token cap,
and tests excluded from the change context and blast radius, as in R1 and R2.
"""
from __future__ import annotations

import json
import os
import re

CAP_TOKENS = 4000
# PRISM_GW_M, second pin: `prism_read_code` shows a definition (or a whole .py file) longer than this as an outline of
# `file:line` pointers (docs/r4/main_menu/AMENDMENT_1.md); the same 80 lines as `prism_change_context`'s method list.
OUTLINE_LINES = 80
OUTLINE_MAX_PARTS = 40
# PRISM_GW_N (docs/r4/main_menu/LOOP_AUDIT.md, F4): above this many references, `prism_find_references` lists test files'
# places as `path [test]: line, line, ...` (pointers), non-test places still as whole statements. 40: the menu study's
# calls had at most 31 references below its two high fan-out targets (73 and 139), so every other call is unchanged.
FANOUT_REFS = 40
DIGEST_MAX = 10
RELATED_MAX = 40
#: Share of the cap the blast radius's list of dependents may take before it is grouped by file
#: (`prism.impact.dependents`); its code envelope follows.
BLAST_LIST_SHARE = 0.55
PRISM_TOOLS = ("prism_change_context", "prism_blast_radius", "prism_ask", "prism_read_code", "prism_new_function_context",
               "prism_digest", "prism_search", "prism_read", "prism_find_references")
#: `prism_search`'s hit lines (as `grep`'s); `prism_read`'s footer of definitions
SEARCH_MAX_LINES = 200
READ_MAX_DEFS = 12
BASELINE_TOOLS = ("related_code",)
#: R2: the reason a possible reference carries when its edge names none (a call matched by name, receiver unknown)
POSSIBLE_REASON = "receiver type unknown; matched by name"
LSP_TOOLS = ("find_references", "semantic_search", "ast_search", "run_shell")


class ToolError(Exception):
    """A tool call the agent made wrongly (unknown symbol, bad argument): its text goes back to the agent."""


#: Phase 2 (PRISM_GW_S): lines per list, slice items and the exemplar's token budget
P2_MAX_LINES, P2_SLICE_ITEMS, P2_EXEMPLAR_BUDGET = 8, 12, 1200

class ToolLayer:
    def __init__(self, wi, tokenizer_path: str | None = None, shared=None, lazy_install: bool = False):
        """`shared`: the run's SharedTools, which `prism_read` and `prism_search` read the working files through (the
        current bytes, the same path rules and caps as `read_file`/`grep`).

        `lazy_install` (W2, the PRISM_GW_R arm): the MCP context's behavioural contracts, hierarchical profile, tag
        matrix and distance engine are built on first use instead of after every rebuild (no menu tool reads them)."""
        self.wi = wi
        self.lazy_install = lazy_install
        # W1 (the PRISM_GW_R arm): `prism_change_context` resolves its argument as the other two menu tools do
        # (`path:line`, a qualified name, or `module:name`). Off elsewhere: the argument goes to the MCP tool as given.
        self.route_symbols = False
        # Option A (docs/architecture/SINGLE_VS_MULTI_TURN_AUDIT.md; PRISM_GW_R and PRISM_GW_S): the change context's
        # impact line says what its caller walk covered - the hop cap, what lies past it, value-use callers, and why a
        # definition with no static caller may run anyway. Off in the other arms, whose line is unchanged.
        self.honest_impact = False
        # Proposal 1 (the PRISM_GW_R arm): the post-edit static guardrail (`prism.gateway.static_guard`); None elsewhere.
        self.guard = None
        # Phase 2 (the PRISM_GW_S arm, docs/r4/phase2/PHASE2_VERIFY.md): the change context's dropped sections, the
        # wiring graph's connections, the forward slice and the sibling exemplar, and `failure_slice`. Off elsewhere.
        self.phase2 = False
        self.shared = shared
        # POC 2 amendment 1: PRISM's historical snapshot (`prism.history.HistoricalGraph`), set by the runner for the
        # PRISM arms on deletion tasks only; None everywhere else. `_view` is set only while an answer is computed from
        # it, so that `reference_places` reads the snapshot's graph and text instead of the current ones.
        self.history = None
        self._view = None
        self.last_history = None
        # Phase 3b, arm E (PRISM_GW_E) only: the source lines that `prism_find_references` and `prism_search` print keep
        # their own leading spaces and tabs (`shown_line`). Off in every other arm, where they are printed stripped, as
        # before. The deletion-only historical answers are never affected.
        self.keep_indent = False
        # The PRISM_GW_M arm only (docs/r4/TOOL_MENU_AUDIT.md): the 3-tool menu's outputs. `prism_find_references`
        # gives each place as its whole editable statement and the text mentions (`prism.gateway.text_mentions`);
        # `prism_change_context` is the slim, contract-first answer; `prism_read_code` takes `path:line` of a place.
        # Off in every other arm, whose outputs are unchanged.
        self.menu = False
        # PRISM_GW_M, second pin (docs/r4/main_menu/AMENDMENT_1.md): the `file:line` pointers an answer gave (an
        # outline's parts, the text mentions), logged per turn so the study can measure whether the model follows
        # them; and the text mentions of tiers 1-3 that `prism_find_references` found, handed to the gateway's live
        # worklist. Reset on every call; None when an answer gave none.
        self.last_pointers = None
        self.last_text_mentions = None
        # PRISM_GW_N only (LOOP_AUDIT.md): F4, the high fan-out form of `prism_find_references`; F2, the gateway whose
        # pre-edit snapshot `prism_read_code(<target>)` shows once the definition is gone or changed. Off elsewhere.
        self.fanout_compact = False
        self.pre_gateway = None
        # PRISM_GW_T only (docs/r4/phase3/ARM_T.md): the task text the retrieval packets query with (set by the runner),
        # the packets shown (`packet_log`), and the corpus they are built from (per index). Unused elsewhere.
        self.task_query = ""
        self.packet_log: list[dict] = []
        self._rp_corpus = None
        self._last_failure_files = None
        self._ctx_builder = None
        self.session = None                            # this layer's `prism.session.Session` (`_install`)
        self._sid = None                               # its handle in `prism.session.SESSIONS`
        self._tok = None
        if tokenizer_path:
            from tokenizers import Tokenizer
            self._tok = Tokenizer.from_file(tokenizer_path)
        self._install()

    # ------------------------------------------------------------------ the index the tools read
    def _install(self) -> None:
        """The tools' context for the current index, from this layer's PRISM session (`prism.session.Session` over the
        WorkingIndex, registered under its own handle and passed to the MCP tool functions as `session_id`). Nothing
        is written into the MCP server's cache (docs/architecture/SINGLE_VS_MULTI_TURN_AUDIT.md, C2). `lazy_install`
        (W2): the context's tags, contracts, hierarchy and distance engine are computed on first read."""
        from prism.session import SESSIONS, Session
        if self.session is None:
            self.session = Session(self.wi, owns_index=False, lazy=self.lazy_install, guard=False)
            self._sid = SESSIONS.attach(self.session)
        if not self.lazy_install:
            self.session.context()                     # built now, as before, not on the first call
        self._ctx_builder = self.wi.builder
        self._newfn = None
        self._digests = None
        self._nlq = None

    def close(self) -> None:
        """Close this run's PRISM session: its context and the parse-cache entries of its shadow go. Every run has its
        own shadow path, so without this the indexes of all finished runs in one process stay in memory (the dry run
        was killed at 4.2 GB after about 30 runs; a Kaggle cell runs many tasks in one process)."""
        from prism.session import SESSIONS
        if self._sid is not None:
            SESSIONS.close(self._sid)
            self._sid = None
        self._ctx_builder = self._newfn = self._digests = self._nlq = None

    def _context(self):
        return self.session.context()

    def _sync(self):
        r = self.session.refresh()
        if r.rebuilt or self.wi.builder is not self._ctx_builder:
            self._install()
        return r

    # ------------------------------------------------------------------ Proposal 1: the post-edit static guardrail
    def static_check(self, path: str) -> str:
        """After an applied edit of `path` (repo-relative): bring the index up to date (W3's incremental re-index when
        on) and report what the edit introduced (`prism.gateway.static_guard`). Empty when nothing changed."""
        if self.guard is None or not path:
            return ""
        rel = path.replace("\\", "/").removeprefix("./")
        self.session.guard = self.guard                # the session reads the pre-edit bytes from the shadow
        report = self.session.notify_edit([rel], check_unchanged=True)
        self.last_refresh = self.session.last_refresh
        if self.last_refresh.rebuilt or self.wi.builder is not self._ctx_builder:
            self._install()
        note = report.notes.get(rel, "")
        if note.startswith("(PRISM check skipped") and not os.environ.get("PRISM_GUARD_DEBUG"):
            return ""                                  # the guardrail never breaks a turn
        return note

    # ------------------------------------------------------------------ the tools
    def call(self, tool: str, **args) -> str:
        refresh = self._sync()
        self.last_refresh = refresh
        self.last_history = None
        self.last_pointers = None
        self.last_text_mentions = None
        try:
            body = getattr(self, "_" + tool)(**args)
        except ToolError as exc:
            body = f"error: {exc}"
        body = body.replace(self.wi.shadow + os.sep, "").replace(self.wi.shadow, ".")
        # The cap applies to the tool's own answer; the R3-5 notice goes in front of the capped answer (a few
        # dozen tokens per gated file, the same in both versions), so a notice never changes what is served.
        return self._notice_for(body) + self._cap(body)

    def _mcp(self, fn, **kw):
        from mcp.server.mcpserver.exceptions import ToolError as McpToolError
        from mcp.shared.exceptions import MCPError
        try:
            return fn(repo_path=self.wi.shadow, session_id=self._sid, **kw)
        except (MCPError, McpToolError) as exc:
            raise ToolError(getattr(exc, "message", None) or str(exc)) from exc

    def _route_symbol(self, symbol: str) -> str:
        """W1: `prism_change_context`'s argument resolved as `prism_find_references` / `prism_read_code` resolve theirs:
        `path:line` (a definition starting there, else the one thing used on that line) or a qualified name; a
        `module:name` form (`pkg.mod:func`) is read as `pkg.mod.func`."""
        s = symbol.strip().strip("`")
        path, _, tail = s.rpartition(":")
        if path and not tail.isdigit() and "/" not in path and tail.replace(".", "").replace("_", "a").isalnum():
            s = f"{path}.{tail}"                       # `module:name`
        elif path and not tail.isdigit() and "/" in path and path.endswith(".py"):
            mod = path[:-3].replace("/", ".")          # `pkg/mod.py:name`
            s = f"{mod}.{tail}"
        return self._find_target(s)

    def _prism_change_context(self, symbol: str) -> str:
        from prism.mcp import server
        if self.menu and self.route_symbols:
            symbol = self._route_symbol(symbol)
        if self.menu:
            return self._menu_change_context(symbol)
        out =self._mcp(server.prism_change_context, symbol=symbol, budget_tokens=CAP_TOKENS, include_tests=False)
        return out["context"]

    def _prism_blast_radius(self, symbol: str) -> str:
        from prism.impact.context import MAX_REFERENCES, render_reference
        from prism.impact.dependents import Row, grouped
        from prism.mcp import server
        from prism.slicer.tokenizer import count_tokens
        out = self._mcp(server.prism_blast_radius, seed_symbol=symbol, budget_tokens=CAP_TOKENS, include_tests=False)
        callers = [f"- hop {c['hop']}: `{c['symbol']}` ({c['file']}:{c['line']})" for c in out["callers"]]
        refs = [render_reference(r) for r in out.get("references", [])]
        total = out["callers_total"] + out.get("references_total", 0)
        listed = len(out["callers"]) + len(out.get("references", []))
        full = callers + (["", f"Other uses of `{out['seed']}` (not calls; {out.get('references_total', 0)}) - each place "
                           "breaks if it is renamed, moved or removed:"] + refs[:MAX_REFERENCES] if refs else [])
        if (count_tokens("\n".join(full)) <= int(CAP_TOKENS * BLAST_LIST_SHARE) and len(refs) <= MAX_REFERENCES
                and listed == total):
            head = [f"Blast radius of `{out['seed']}`: {out['callers_total']} transitive callers"
                    + (" (list cut)" if out["callers_truncated"] else "") + ", nearest first:"] + full
            return "\n".join(head) + "\n\n" + out["envelope"]
        seed = self.wi.builder.symbol_table.get(out["seed"])
        seed_file = os.path.relpath(seed.file, self.wi.shadow) if seed is not None else None
        rows = [Row(c["symbol"], c["file"], ["calls" if c["hop"] == 1 else f"hop {c['hop']}"], [line],
                    is_test=c["is_test"], rank=(c["hop"],)) for c, line in zip(out["callers"], callers)]
        rows += [Row(r["source"], r["file"], list(r["kinds"]), [line], is_test=r["is_test"], is_module=r["is_module"],
                     rank=(1,)) for r, line in zip(out.get("references", []), refs)]
        intro = (f"Blast radius of `{out['seed']}`: {out['callers_total']} transitive callers and "
                 f"{out.get('references_total', 0)} other uses (imports, type use, values, ...)"
                 + (f", {total - listed} past PRISM's list" if total > listed else "")
                 + " - {n} listed here, in {files} files: the nearest in full, the rest by file. Each place breaks if"
                 " it is renamed, moved or removed.")
        head = grouped(rows, seed_file, int(CAP_TOKENS * BLAST_LIST_SHARE), count_tokens, intro)
        return "\n".join(head) + "\n\n" + out["envelope"]

    def _prism_ask(self, question: str) -> str:
        from prism.mcp import server
        out = self._mcp(server.prism_ask, question=question, top_k=10)
        return json.dumps(out, indent=1, sort_keys=True, default=str)

    def _prism_read_code(self, symbol: str | None = None, target: str | None = None) -> str:
        """The exact code of one indexed definition, as its file holds it: every line (blank lines and indentation
        kept), each numbered as `read_file` numbers it (the number, a tab, the text), so the text can be copied into
        `edit_file`'s `old` as is.

        `symbol` is what `prism_ask` / `prism_change_context` return: a qualified name (`hits[].qname`; a partial
        name that exactly one symbol ends with is resolved as `prism_change_context` resolves it), a location
        (`hits[].location`, `path:line`: the innermost definition containing that line), or a file path (the whole
        file). The bytes are the shadow's (what PRISM may show, R3-5): for a file the agent has not left unparsable,
        the same bytes as the working file."""
        from prism.mcp import server
        symbol = symbol if symbol is not None else target   # PRISM_GW_M names the parameter `target`
        if symbol is None:
            raise ToolError("prism_read_code needs `target` (a qualified name or path:line)")
        if self.menu:
            return self._menu_read_code(symbol)
        b, root = self.wi.builder, self.wi.shadow
        target = symbol.strip().strip("`")
        path, _, line = target.rpartition(":")
        rel = target
        if path and line.isdigit():
            rel = path
        rel = rel.replace("\\", "/").removeprefix("./")
        abs_path = os.path.join(root, rel)
        if os.path.isfile(abs_path) and os.path.realpath(abs_path).startswith(os.path.realpath(root) + os.sep):
            lines = self._lines(abs_path)
            if rel != target:                                      # path:line -> the innermost definition there
                n = int(line)
                if not 1 <= n <= len(lines):
                    raise ToolError(f"{rel} has {len(lines)} lines; line {n} is outside it")
                inside = [(s.line_range[1] - s.line_range[0], q) for q in b._def_nodes
                          if (s := b.symbol_table.get(q)) is not None and os.path.abspath(s.file) == abs_path
                          and s.line_range[0] <= n <= s.line_range[1]]
                if inside:
                    return self._code_block(min(inside)[1])
                return self._numbered(rel, lines, n, n, f"line {n} (no indexed definition contains it)")
            return self._numbered(rel, lines, 1, len(lines), "whole file")
        ctx = self._context()
        try:
            qname = server._resolve_seed_or_raise(ctx, target)
        except Exception as exc:                                   # MCPError: unknown or ambiguous name
            data = getattr(exc, "data", None) or {}
            cands = data.get("candidates") if isinstance(data, dict) else None
            msg = getattr(exc, "message", None) or str(exc)
            raise ToolError(msg.replace(root + os.sep, "").replace(root, ".")
                            + (f"; candidates: {', '.join(cands)}" if cands else "")) from exc
        return self._code_block(qname)

    # ------------------------------------------------------------------ Phase 3: references from PRISM's graph
    _REF_LABELS = {"call": "call", "instantiate": "instantiation", "possible": "possible call",
                   "import": "import", "export": "__all__", "base": "subclass", "isinstance": "isinstance",
                   "except": "except", "annotation": "type annotation", "generic": "type parameter",
                   "decorator": "decorator", "value": "value", "attribute": "attribute", "override": "override",
                   "callref": "used in a call",
                   "definition": "definition"}

    def shown_line(self, raw: str, cap: int | None = None) -> str:
        """A source line as these listings print it: stripped (the default), or, in arm E (`keep_indent`), with its own
        leading whitespace before the same stripped text. `cap` applies to the text after the indentation, so the two
        differ only by that leading whitespace."""
        text = raw.strip()
        if cap is not None:
            text = text[:cap]
        if self.keep_indent and text:
            return raw[:len(raw) - len(raw.lstrip())] + text
        return text

    def _line_kinds(self, kinds: list[str], rel: str, line: int) -> list[str]:
        """An edge's kinds are per source, not per line: the kinds this line's own text shows (an import statement:
        `import`; an `__all__` line: `export`), else the edge's other kinds."""
        lines = self._src(os.path.join(self.wi.shadow, rel))
        text = lines[line - 1].strip() if 0 < line <= len(lines) else ""
        stmt = text
        start = line - 1 if 0 < line <= len(lines) else 0         # a line past the end has no statement to look back on
        for i in range(start, max(0, line - 40), -1):           # the statement a continuation line belongs to
            prev = lines[i - 1].strip()
            if prev.startswith(("from ", "import ", "__all__")):
                stmt = prev
                break
            if not prev.endswith((",", "(", "[")) and not text.startswith((")", "]")):
                break
        if stmt.startswith(("from ", "import ")) and "import" in kinds:
            return ["import"]
        if stmt.startswith("__all__") and "export" in kinds:
            return ["export"]
        other = [k for k in kinds if k not in ("import", "export")]
        return other or kinds

    def _ref_label(self, kind: str) -> str:
        """A kind's label; several kinds of one use (`import/export`) each by its own label."""
        return "/".join(self._REF_LABELS.get(k, k) for k in kind.split("/"))

    def _find_target(self, symbol: str) -> str:
        """A qualified name (as `prism_read_code` resolves it), or `path:line`: the definition starting on that line,
        else the one thing PRISM resolves a use on that line to (a recorded call site or a reference line)."""
        from prism.mcp import server
        b, root = self.wi.builder, self.wi.shadow
        target = symbol.strip().strip("`")
        path, _, line = target.rpartition(":")
        if path and line.isdigit():
            rel = path.replace("\\", "/").removeprefix("./")
            abs_path = os.path.abspath(os.path.join(root, rel))
            if not os.path.isfile(abs_path):
                raise ToolError(f"no such file: {rel}")
            n = int(line)
            defs = [q for q in b._def_nodes if (s := b.symbol_table.get(q)) is not None
                    and os.path.abspath(s.file) == abs_path and s.line_range[0] <= n <= s.line_range[1]]
            starts = [q for q in defs if self._def_line(q) == n]
            if starts:
                return min(starts, key=lambda q: len(q))
            found = set()
            for src in defs or []:
                for _s, dst, e in b.graph.out_edges(src, data=True):
                    if any(site[0] == n for site in e.get("sites", ())):
                        found.add(dst)
            rg = getattr(b, "reference_graph", None)
            if rg is not None:
                for src in defs:
                    if src in rg:
                        for _s, dst, e in rg.out_edges(src, data=True):
                            if n in e.get("lines", ()):
                                found.add(dst)
            found = {q for q in found if q in b.symbol_table}
            if len(found) == 1:
                return found.pop()
            if found:
                raise ToolError(f"{rel}:{n} uses several definitions: " + ", ".join(sorted(found)[:10])
                                + "; ask with one of these names")
            raise ToolError(f"PRISM resolves nothing on {rel}:{n}; ask with the definition's name")
        ctx = self._context()
        try:
            return server._resolve_seed_or_raise(ctx, target)
        except Exception as exc:
            data = getattr(exc, "data", None) or {}
            cands = data.get("candidates") if isinstance(data, dict) else None
            msg = getattr(exc, "message", None) or str(exc)
            raise ToolError(msg.replace(root + os.sep, "").replace(root, ".")
                            + (f"; candidates: {', '.join(cands)}" if cands else "")) from exc

    def _def_line(self, q: str) -> int:
        """The line of a definition's `def`/`class` keyword (after its decorators)."""
        s = self._bld().symbol_table.get(q)
        lines = self._src(s.file)
        leaf = q.rsplit(".", 1)[-1]
        for i in range(s.line_range[0], min(s.line_range[1], len(lines)) + 1):
            if re.match(rf"\s*(async\s+)?(def|class)\s+{re.escape(leaf)}\b", lines[i - 1]):
                return i
        return s.line_range[0]

    def _prism_find_references(self, symbol: str) -> str:
        """Every place PRISM's graph resolves to one definition, as a language server's Find All References lists
        them, each labelled with how it uses the definition and the definition it sits in:
        - calls and instantiations: the main graph's call edges, at each call's own position (`sites`);
        - other uses (imports, `__all__`, type annotations, subclasses, isinstance, decorators, values...): the
          reference graph's labelled edges, at their lines;
        - overrides in either direction.
        Grouped by file, production first; then how many uses of the same name belong to other objects."""
        try:
            d = self.reference_places(symbol)
        except ToolError as exc:
            if self.history is None:
                raise
            return self._historical_references(symbol, exc)        # POC 2 amendment 1: pull only, deletions only
        if self.menu:
            return self._menu_find_references(d)
        q, sym, leaf, rows, possible, truncated = (d["target"], d["sym"], d["leaf"], d["rows"], d["possible"],
                                                   d["truncated"])
        root, own = self.wi.shadow, d["file"]
        by_file: dict[str, list] = {}
        for (f, line, col), (label, where) in rows.items():
            by_file.setdefault(f, []).append((line, col, label, where))
        files = sorted(by_file, key=lambda f: (self._is_test(f), f))
        n = sum(len(v) for v in by_file.values()) - 1
        counts: dict[str, int] = {}
        for (label, _w) in rows.values():
            if label != "definition":
                k = self._ref_label(label.split(" ")[0])
                counts[k] = counts.get(k, 0) + 1
        tests = sum(len(by_file[f]) for f in files if self._is_test(f))
        out = [f"`{q}` ({sym.kind}, {own}:{self._def_line(q)}): {n} reference(s) in "
               f"{len([f for f in files if any(x[2] != 'definition' for x in by_file[f])])} file(s) ("
               + ", ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda kv: -kv[1]))
               + f"); {tests} in test files" + (f"; {len(possible)} possible (below)" if possible else "")]
        shown = 0
        for f in files:
            out.append(f + (" [test]" if self._is_test(f) else ""))
            lines = self._lines(os.path.join(root, f))
            for line, col, label, where in sorted(by_file[f]):
                if shown >= SEARCH_MAX_LINES:
                    break
                text = self.shown_line(lines[line - 1]) if 0 < line <= len(lines) else ""
                lab = self._ref_label(label.split(" ")[0]) + label[len(label.split(" ")[0]):]
                out.append(f"  {line}:{col + 1} [{lab}] in `{where}`: {text}")
                shown += 1
        if shown < n + 1:
            out.append(f"... ({n + 1 - shown} more)")
        if truncated:
            out.append(f"(and {truncated} more use(s) inside the definitions above; their lines were not kept)")
        if possible:
            out.append(f"Possible references ({len(possible)}): calls of `{leaf}` on a receiver whose type PRISM could "
                       f"not determine, matched by name; check each:")
            reasons = d.get("possible_reasons") or {}
            for (f, line, col), (_label, where) in sorted(possible.items()):
                lines = self._lines(os.path.join(root, f))
                text = self.shown_line(lines[line - 1]) if 0 < line <= len(lines) else ""
                why = reasons.get((f, line))
                out.append(f"  {f}:{line}:{col + 1} in `{where}`: {text}"
                           + (f"  [{why}]" if why and why != POSSIBLE_REASON else ""))
        for lim in d.get("limits") or ():                        # R2/R7: what PRISM knows it cannot see
            out.append(f"Discovery limit: {lim['text']}.")
        listed = {(f, line) for (f, line, _c) in [*rows, *possible]}
        other = self._other_uses(leaf, listed)
        if other:
            out.append(f"Not references: {other[0]} other use(s) of the name `{leaf}` in {other[1]} file(s) belong to "
                       f"other objects (not listed).")
        return "\n".join(out)

    def symbol_facts(self, symbol: str) -> dict:
        """The Delete-packet prototype (D1/D2; `prism.gateway`, `delete_packet`): from PRISM's index as it is now,
        `callees` (what the symbol's body calls or instantiates, as the graph resolved it; calls matched only by name
        left out) and `homonyms` (every other function or method with the same bare name), each with its qualified
        name, file and the line of its `def`/`class`."""
        b, root = self._bld(), self.wi.shadow
        q = self._view.resolve(symbol) if self._view is not None else self._find_target(symbol)
        rel = lambda path: os.path.relpath(path, root) if path and os.path.isabs(path) else path
        callees, seen = [], set()
        for _s, dst, e in b.graph.out_edges(q, data=True):
            if e.get("relation") not in ("CALLS", "INSTANTIATES") or dst in seen:
                continue
            if e.get("kind") == "TENTATIVE_CALL" or e.get("via") == "name_match":
                continue
            s = b.symbol_table.get(dst)
            if s is None or not s.file:
                continue
            seen.add(dst)
            callees.append({"qname": dst, "kind": s.kind, "file": rel(s.file), "line": self._def_line(dst)})
        homonyms = []
        for s in b.symbol_table.candidates_for_simple_name(q.rsplit(".", 1)[-1]):
            if s.qualified_name != q and s.kind in ("function", "method") and s.file:
                homonyms.append({"qname": s.qualified_name, "kind": s.kind, "file": rel(s.file),
                                 "line": self._def_line(s.qualified_name)})
        return {"callees": callees, "homonyms": homonyms}

    def reference_places(self, symbol: str) -> dict:
        """`prism_find_references`'s places as data (also what the PRISM gateway, `prism.gateway`, tracks):
        `target` (the qualified name), `leaf`, `file` / `def_line` (the definition), `rows` ({(rel, line, byte col):
        (label, enclosing)}, the definition included) and `possible` (the same, for calls matched only by name)."""
        from prism.graph.references import references_to
        b, root = self._bld(), self.wi.shadow
        q = self._view.resolve(symbol) if self._view is not None else self._find_target(symbol)
        sym = b.symbol_table.get(q)
        leaf = q.rsplit(".", 1)[-1]
        rows = {}                                                  # (rel, line, col) -> (label, enclosing)
        reasons: dict[tuple[str, int], str] = {}                    # R2: (rel, line) -> why a call is only possible

        def rel_of(path):
            return os.path.relpath(path, root) if path and os.path.isabs(path) else path

        def add(rel, line, col, label, where):
            if rel is None or line is None:
                return
            if col is None:
                lines = self._src(os.path.join(root, rel))
                text = lines[line - 1] if 0 < line <= len(lines) else ""
                m = re.search(rf"\b{re.escape(leaf)}\b", text)
                col = len(text[:m.start()].encode()) if m else 0
            key = (rel, line, col)
            if key not in rows:
                rows[key] = (label, where)

        own = rel_of(sym.file)
        add(own, self._def_line(q), None, "definition", q.rsplit(".", 1)[0])
        truncated = 0
        for src, _d, e in b.graph.in_edges(q, data=True):
            rel_ = e.get("relation")
            if rel_ not in ("CALLS", "INSTANTIATES", "OVERRIDES"):
                continue
            ss = b.symbol_table.get(src)
            if ss is None:
                continue
            f = rel_of(ss.file)
            if rel_ == "OVERRIDES":
                add(f, self._def_line(src), None, "override", src)
                continue
            guessed = e.get("kind") == "TENTATIVE_CALL" or e.get("via") == "name_match"
            label = "instantiate" if rel_ == "INSTANTIATES" else "possible" if guessed else "call"
            sites = e.get("sites")
            if guessed and rel_ != "INSTANTIATES":                # R2: why the graph could not confirm it
                for line, _col in sites or [(ss.line_range[0], None)]:
                    reasons.setdefault((f, line), e.get("reason") or POSSIBLE_REASON)
            if not sites:                                          # an index without call sites: the caller only
                add(f, ss.line_range[0], None, label + " (somewhere in this function)", src)
            for line, col in sites or ():
                add(f, line, col, label, src)
        for _s, dst, e in b.graph.out_edges(q, data=True):
            if e.get("relation") == "OVERRIDES" and (ds := b.symbol_table.get(dst)) is not None:
                add(rel_of(ds.file), self._def_line(dst), None, "override", dst + " (overridden by this one)")
        for r in references_to(b, q):
            f = rel_of(r["file"])
            for line in r["lines"]:
                kinds = ["callref" if k == "call" else k for k in r["kinds"]]   # the reference pass's "call": a
                if len(kinds) > 1:                                    # name inside a call expression
                    kinds = self._line_kinds(kinds, f, line)
                add(f, line, None, "/".join(kinds), r["source"] if not r["is_module"] else "<module>")
            truncated += max(0, r["count"] - len(r["lines"]))
        possible = {k: v for k, v in rows.items() if v[0].startswith("possible")}
        rows = {k: v for k, v in rows.items() if k not in possible}
        return {"target": q, "sym": sym, "leaf": leaf, "file": own, "def_line": self._def_line(q), "rows": rows,
                "possible": possible, "truncated": truncated,
                "possible_reasons": {(f, line): reasons.get((f, line), POSSIBLE_REASON) for (f, line, _c) in possible},
                "limits": discovery_limits(b, q)}

    # ------------------------------------------------------------------ PRISM_GW_M: the 3-tool menu's outputs
    def _work_text(self, rel: str) -> str | None:
        """A file's current text: the working tree's (edits included), else the shadow's."""
        for base in ([self.shared.work] if self.shared is not None else []) + [self.wi.shadow]:
            p = os.path.join(base, rel)
            if os.path.isfile(p):
                with open(p, "rb") as fh:
                    return fh.read().decode("utf8", "replace")
        return None

    def _toks(self, text: str) -> int:
        return len(self._tok.encode(text).ids) if self._tok is not None else len(text) // 4

    def _menu_find_references(self, d: dict) -> str:
        """Every place as its whole statement, as the file holds it now, with a unique-target hint; possible calls
        apart; then the text mentions the code graph does not resolve (`prism.gateway.text_mentions`)."""
        from prism.gateway import snippet as sn
        from prism.gateway import text_mentions as tm
        q, sym, leaf, rows, possible = d["target"], d["sym"], d["leaf"], d["rows"], d["possible"]
        by_file: dict[str, dict[tuple[int, int], list]] = {}
        texts: dict[str, str] = {}
        line_of: dict[tuple[str, int], int] = {}                 # (file, statement start) -> the place's own line
        for (f, line, _col), (label, where) in sorted(rows.items()):
            texts.setdefault(f, self._work_text(f) or "")
            snip = sn.snippet(texts[f], line)
            key = (snip["lo"], snip["hi"])
            line_of.setdefault((f, snip["lo"]), line)
            by_file.setdefault(f, {}).setdefault(key, [snip, [], where])[1].append(self._ref_label(label.split(" ")[0])
                                                                                     + label[len(label.split(" ")[0]):])
        files = sorted(by_file, key=lambda f: (self._is_test(f), f))
        n = len(rows) - 1
        counts: dict[str, int] = {}
        for (label, _w) in rows.values():
            if label != "definition":
                k = self._ref_label(label.split(" ")[0])
                counts[k] = counts.get(k, 0) + 1
        tests = sum(1 for (f, _l, _c), (lab, _w) in rows.items() if self._is_test(f) and lab != "definition")
        out = [f"`{q}` ({sym.kind}, {d['file']}:{d['def_line']}): {n} reference(s) in "
               f"{len([f for f in files if any(lab != ['definition'] for _s, lab, _w in by_file[f].values())])} "
               "file(s) (" + ", ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda kv: -kv[1]))
               + f"); {tests} in test files.",
               "Each place is its whole statement as the file holds it now (line number, tab, text): copy the text "
               "after the tab as edit_file's `old`."]
        if getattr(self, "phase2", False):
            try:
                out += self._connected_lines(q, sym.kind)
            except Exception as exc:  # noqa: BLE001 - never hides the references
                out.append(f"(wiring not available: {type(exc).__name__})")
        budget, compact = int(CAP_TOKENS * 0.62), False
        used = self._toks("\n".join(out))
        fanout = self.fanout_compact and n > FANOUT_REFS
        if fanout:
            out.append(f"(more than {FANOUT_REFS} references: test files list their places' line numbers only; "
                       "prism_read_code(\"path:line\") gives any one as its whole statement)")
        for f in files:
            if fanout and self._is_test(f):
                nums = sorted({line_of[(f, lo)] for (lo, _hi) in by_file[f]})
                out.append(f"{f} [test]: " + ", ".join(map(str, nums)))
                continue
            out.append(f + (" [test]" if self._is_test(f) else ""))
            for (lo, _hi), (snip, labels, where) in sorted(by_file[f].items()):
                lab = ", ".join(dict.fromkeys(labels)) + f" in `{where}`"
                block = sn.render(f, snip, lab, show_path=False) if not compact else [
                    sn.one_line(texts[f], line_of[(f, lo)], lab)]
                cost = self._toks("\n".join(block))
                if not compact and used + cost > budget:
                    compact = True
                    out.append("  (the remaining places, one line each; prism_read_code(\"path:line\") gives any "
                               "one as its whole statement)")
                    block = [sn.one_line(texts[f], line_of[(f, lo)], lab)]
                    cost = self._toks("\n".join(block))
                out += block
                used += cost
        if d["truncated"]:
            out.append(f"(and {d['truncated']} more use(s) inside the definitions above; their lines were not kept)")
        if possible:
            out.append(f"Possible references ({len(possible)}): calls of `{leaf}` on a receiver whose type PRISM could "
                       f"not determine, matched by name only - not counted above; check each:")
            reasons = d.get("possible_reasons") or {}
            for (f, line, _c), (_label, where) in sorted(possible.items())[:SEARCH_MAX_LINES]:
                lines = (self._work_text(f) or "").splitlines()
                text = lines[line - 1].strip()[:140] if 0 < line <= len(lines) else ""
                why = reasons.get((f, line))
                out.append(f"  {f}:{line} in `{where}`: {text}" + (f"  [{why}]" if why and why != POSSIBLE_REASON else ""))
        for lim in d.get("limits") or ():
            out.append(f"Discovery limit: {lim['text']}.")
        listed = {(f, line) for (f, line, _c) in [*rows, *possible]}
        base = self.shared.work if self.shared is not None else self.wi.shadow
        owner = q.rsplit(".", 2)[-2] if sym.kind == "method" and q.count(".") >= 2 else None
        try:
            m = tm.mentions(base, d["file"], leaf, owner, listed)
            out += tm.render(leaf, m)
            shown = (m["tiers"]["T1"][:tm.T12_MAX_LINES] + m["tiers"]["T2"][:tm.T12_MAX_LINES]
                     + m["tiers"]["T3"][:tm.T3_MAX_LINES])
            self.last_text_mentions = [{**x, "tier": t} for t in ("T1", "T2", "T3") for x in m["tiers"][t]]
            if shown:
                self.last_pointers = [{"file": x["file"], "lo": x["line"], "hi": x["line"], "kind": "text_mention"}
                                      for x in shown]
        except Exception as exc:  # noqa: BLE001 - a text pass that fails never hides the references
            out.append(f"(text mentions not available: {type(exc).__name__})")
        return "\n".join(out)

    def _menu_read_code(self, target: str) -> str:
        """A qualified name: that definition's code. `path:line`: the definition starting there, else the whole
        statement holding that line (from the working file, edits included) with the definition it is in and a
        unique-target hint. A path: the whole file."""
        from prism.gateway import snippet as sn
        b = self.wi.builder
        t = target.strip().strip("`")
        path, _, line = t.rpartition(":")
        if path and line.isdigit():
            rel = path.replace("\\", "/").removeprefix("./")
            text = self._work_text(rel)
            if text is None:
                raise ToolError(f"no file {rel}")
            lines, n = text.splitlines(), int(line)
            if not 1 <= n <= len(lines):
                raise ToolError(f"{rel} has {len(lines)} lines; line {n} is outside it")
            abs_path = os.path.join(self.wi.shadow, rel)
            defs = [(s.line_range[1] - s.line_range[0], q, s) for q in b._def_nodes
                    if (s := b.symbol_table.get(q)) is not None and os.path.abspath(s.file) == abs_path
                    and s.line_range[0] <= n <= s.line_range[1]]
            starts = [x for x in defs if x[2].line_range[0] == n or lines[n - 1].lstrip().startswith("@")
                      and x[2].line_range[0] > n and x[2].line_range[0] - n < 4]
            if starts:
                return self._menu_definition(min(starts)[1])
            snip = sn.snippet(text, n, max_lines=30)
            where = f" in `{min(defs)[1]}`" if defs else ""
            head = f"{rel}:{snip['lo']}-{snip['hi']}: the statement holding line {n}{where}" + (
                f" ({snip['hint']})" if snip["hint"] else "")
            return head + "\n" + "\n".join(f"{i}\t{raw}" for i, raw in snip["lines"]) + (
                f"\n… ({snip['cut']} more line(s))" if snip["cut"] else "")
        rel = t.replace("\\", "/").removeprefix("./")
        if "/" in rel or rel.endswith((".py", ".pyi")):
            text = self._work_text(rel)
            if text is not None:
                lines = text.splitlines()
                if len(lines) > OUTLINE_LINES and rel.endswith((".py", ".pyi")):
                    return self._outline(rel, text, 1, len(lines), f"whole file, {len(lines)} lines")
                return self._numbered(rel, lines, 1, len(lines), "whole file")
        snap = self._pre_snapshot_for(t)
        if snap is not None:
            return snap
        from prism.mcp import server
        ctx = self._context()
        try:
            qname = server._resolve_seed_or_raise(ctx, t)
        except Exception as exc:                                   # MCPError: unknown or ambiguous name
            data = getattr(exc, "data", None) or {}
            cands = data.get("candidates") if isinstance(data, dict) else None
            msg = getattr(exc, "message", None) or str(exc)
            root = self.wi.shadow
            raise ToolError(msg.replace(root + os.sep, "").replace(root, ".")
                            + (f"; candidates: {', '.join(cands)}" if cands else "")) from exc
        return self._menu_definition(qname)

    def _pre_snapshot_for(self, t: str) -> str | None:
        """F2: the target's pre-edit code, when `t` names the target and its definition is gone from its file."""
        gw = self.pre_gateway
        p = getattr(gw, "pre_snapshot", None) if gw is not None else None
        if not p or not gw._pre_changed():
            return None
        norm = lambda x: x.strip("`").removeprefix("src.")
        if norm(t) != norm(p["qname"]):
            return None
        body = "\n".join(f"{i}\t{ln}" for i, ln in enumerate(p["code"].split("\n"), p["lo"]))
        uses = ", ".join(f"{f}:{ln} in `{w}`" for f, ln, w in p["callers"][:8])
        more = f" and {len(p['callers']) - 8} more" if len(p["callers"]) > 8 else ""
        return "\n".join([f"{p['file']}:{p['lo']}-{p['hi']}: `{p['qname']}` as it was before your edits (PRISM's "
                          f"pre-edit snapshot; it is no longer defined in that file)", body]
                         + ([f"Its uses before your edits: {uses}{more}"] if uses else [])
                         + ([f"It calls: {', '.join(p['callees'])}"] if p["callees"] else []))

    def _menu_definition(self, qname: str) -> str:
        """A definition's code; longer than `OUTLINE_LINES`, its outline of `file:line` pointers instead."""
        s = self.wi.builder.symbol_table.get(qname)
        lo, hi = s.line_range
        rel = os.path.relpath(s.file, self.wi.shadow).replace(os.sep, "/")
        if hi - lo + 1 > OUTLINE_LINES and rel.endswith((".py", ".pyi")):
            text = self._work_text(rel)
            if text is not None:
                return self._outline(rel, text, lo, hi, f"`{qname}`, {s.kind}, {hi - lo + 1} lines")
        return self._code_block(qname)

    def _outline(self, rel: str, text: str, lo: int, hi: int, what: str) -> str:
        """A long definition or file as `file:line` pointers, not its code: the header (and the docstring's first
        line), then each part with its line range - for a class or module its definitions and assignments, for a
        function its top-level statements. Sets `last_pointers`."""
        import ast as _ast
        lines = text.splitlines()
        res = [f"{rel}:{lo}-{hi} ({what}): too long to show whole, so here are its parts as `file:line` pointers. "
               f"Read a part with read_file(\"{rel}\", start, end), or prism_read_code(\"{rel}:LINE\") for one "
               f"definition or statement."]
        try:
            tree = _ast.parse(text)
        except (SyntaxError, ValueError):
            tree = None
        node = None
        if tree is not None and not (lo == 1 and hi == len(lines)):
            for x in _ast.walk(tree):
                if isinstance(x, (_ast.ClassDef, _ast.FunctionDef, _ast.AsyncFunctionDef)):
                    first = min([d.lineno for d in x.decorator_list] + [x.lineno])
                    if first == lo or x.lineno == lo:
                        node = x
                        break
        body = node.body if node is not None else (tree.body if tree is not None else [])
        if node is not None:
            sig_end = max(node.lineno, body[0].lineno - 1) if body else node.lineno
            head = list(range(lo, min(sig_end, lo + 7) + 1))
            res.append("Header:")
            res += [f"  {i}\t{lines[i - 1]}" for i in head]
            doc = _ast.get_docstring(node)
            if doc:
                res.append(f"  docstring: {doc.strip().splitlines()[0][:120]}")
        parts = []
        in_func = isinstance(node, (_ast.FunctionDef, _ast.AsyncFunctionDef))
        for x in body:
            a = min([d.lineno for d in getattr(x, "decorator_list", [])] + [x.lineno])
            b = getattr(x, "end_lineno", None) or x.lineno
            if isinstance(x, (_ast.FunctionDef, _ast.AsyncFunctionDef)):
                decs = {getattr(d, "id", getattr(d, "attr", "")) for d in x.decorator_list}
                kind = ("property" if decs & {"property", "cached_property"} else
                        "setter" if decs & {"setter", "deleter"} else
                        "method" if isinstance(node, _ast.ClassDef) else "function")
                parts.append((f"{x.name}", kind, a, b))
            elif isinstance(x, _ast.ClassDef):
                parts.append((x.name, "class", a, b))
            elif isinstance(x, (_ast.Import, _ast.ImportFrom)):
                if parts and parts[-1][1] == "imports" and parts[-1][3] >= a - 2:
                    parts[-1] = (parts[-1][0], "imports", parts[-1][2], b)
                else:
                    parts.append(("imports", "imports", a, b))
            elif isinstance(x, (_ast.Assign, _ast.AnnAssign)) and not in_func:
                tg = x.targets if isinstance(x, _ast.Assign) else [x.target]
                names = [getattr(t, "id", None) or getattr(t, "attr", None) or "" for t in tg]
                parts.append((", ".join(n for n in names if n) or "assignment", "assignment", a, b))
            elif isinstance(x, _ast.Expr) and isinstance(getattr(x, "value", None), _ast.Constant) and \
                    isinstance(x.value.value, str):
                continue                                       # the docstring, shown above
            elif b - a + 1 >= 3 or in_func:
                first = lines[a - 1].strip() if 0 < a <= len(lines) else ""
                parts.append((first[:60], "statement", a, b))
        if not parts:                                          # nothing to point at: the start of the code itself
            return self._numbered(rel, lines, lo, min(hi, lo + OUTLINE_LINES - 1), what + "; the first lines only")
        res.append("Parts (name, kind, file:line):")
        for name, kind, a, b in parts[:OUTLINE_MAX_PARTS]:
            loc = f"{rel}:{a}" if a == b else f"{rel}:{a}-{b}"
            res.append(f"  {name:<32} {kind:<10} {loc}")
        if len(parts) > OUTLINE_MAX_PARTS:
            rest = parts[OUTLINE_MAX_PARTS:]
            res.append(f"  ... and {len(rest)} more, lines {rest[0][2]}-{rest[-1][3]}")
        self.last_pointers = [{"file": rel, "lo": a, "hi": b, "kind": "outline"}
                              for _n, _k, a, b in parts[:OUTLINE_MAX_PARTS]]
        return "\n".join(res)

    def _menu_change_context(self, symbol: str) -> str:
        """The slim change context: contract first, then the code, what it needs from its module, who uses it (one
        line each) and the impact counts. No repository overview, group summary, conventions or sibling code."""
        import ast as _ast
        from prism.gateway import snippet as sn
        from prism.mcp import server
        # only the sections this answer reads (Option A step 4): the overview, group, siblings and callers' code are
        # not computed; callees and conventions only for Phase 2's sections
        sections = ["anchor", "callers", "references", "impact"] + (["callees", "conventions"]
                                                                   if getattr(self, "phase2", False) else [])
        out = self._mcp(server.prism_change_context, symbol=symbol, budget_tokens=CAP_TOKENS, include_tests=True,
                        format="json", sections=sections)
        c = json.loads(out["context"])
        q, rel, (lo, hi) = c["anchor"], c["file"], c["lines"]
        sym = self.wi.builder.symbol_table.get(q)
        kind = getattr(sym, "kind", "symbol")
        text = self._work_text(rel) or ""
        lines = text.splitlines()
        res = [f"# Change context: `{q}` ({kind}, {rel}:{lo}-{hi})"]
        if c.get("anchor_block_note"):
            res.append(c["anchor_block_note"])
        # 1. the contract: the header as the file holds it, and the exact return / raise / yield lines with their
        # conditions (the digest's), so the behaviour to keep is read before the body
        hl = lo
        while hl < hi and hl <= len(lines) and lines[hl - 1].lstrip().startswith("@"):
            hl += 1                                    # decorators: the header is the `def` / `class` after them
        head = sn.snippet(text, hl, max_lines=8) if lines else {"lines": []}
        if head["lines"] and hl > lo:
            head["lines"] = [(i, lines[i - 1]) for i in range(lo, hl)] + head["lines"]
        res.append("Contract:")
        res += [f"  {n}\t{raw}" for n, raw in head["lines"]]
        exits, stack = [], []
        for dl in (c.get("anchor_digest") or "").splitlines():
            ind = len(dl) - len(dl.lstrip())
            s = dl.strip()
            while stack and stack[-1][0] >= ind:
                stack.pop()
            if s.startswith("when ") or s.startswith("else") or s.startswith("for ") or s.startswith("while "):
                stack.append((ind, s.rstrip(":")))
                continue
            m = re.match(r"L(\d+) (return|raise|yield|raises|returns)\b(.*)", s)
            if m:
                cond = " and ".join(x[1] for x in stack)
                exits.append(f"  L{m.group(1)} {m.group(2)}{m.group(3)}" + (f"   [{cond}]" if cond else ""))
        if kind == "class" and lines and hi - lo + 1 > 80:
            meth = [f"  {i}\t{lines[i - 1]}" for i in range(lo, min(hi, len(lines)) + 1)
                    if re.match(r"\s+(async\s+)?def \w+", lines[i - 1])]
            if meth:
                res.append("Methods:")
                res += meth[:20] + ([f"  … {len(meth) - 20} more"] if len(meth) > 20 else [])
        if exits:
            res.append("Exits (exact lines; condition in brackets):")
            res += exits[:14] + ([f"  … {len(exits) - 14} more"] if len(exits) > 14 else [])
        # 2. the code
        body_lo = (head["lines"][-1][0] + 1) if head["lines"] else lo      # the header is shown above
        show_hi = min(hi, body_lo + 79, len(lines))
        if lines and body_lo <= hi:
            res.append(f"Code (lines {body_lo}-{hi}, after the header above):" if show_hi == hi else
                       f"Code (lines {body_lo}-{show_hi} of {lo}-{hi}; prism_read_code(\"{rel}:LINE\") or read_file "
                       f"for the rest):")
            res += [f"{i}\t{lines[i - 1]}" for i in range(body_lo, show_hi + 1)]
        # 3. what it needs from its module: the names its code uses that its module binds at the top level
        try:
            tree = _ast.parse(text)
            top: dict[str, str] = {}
            for node in tree.body:
                if isinstance(node, (_ast.Import, _ast.ImportFrom)):
                    for a in node.names:
                        top[(a.asname or a.name).split(".")[0]] = _ast.get_source_segment(text, node) or ""
                elif isinstance(node, (_ast.FunctionDef, _ast.AsyncFunctionDef, _ast.ClassDef)):
                    top.setdefault(node.name, f"defined at line {node.lineno}")
                elif isinstance(node, _ast.Assign):
                    for tg in node.targets:
                        if isinstance(tg, _ast.Name):
                            top.setdefault(tg.id, f"assigned at line {node.lineno}")
            body = "\n".join(lines[lo - 1:hi])
            used = {nd.id for nd in _ast.walk(_ast.parse(_dedent(body))) if isinstance(nd, _ast.Name)}
            leaf = q.rsplit(".", 1)[-1]
            need = sorted(n for n in used if n in top and n != leaf)
            if need:
                imps = [n for n in need if not top[n].startswith(("defined", "assigned"))]
                own = [n for n in need if n not in imps]
                res.append("Needs from its module (what a copy elsewhere must import):"
                           + (" imports " + ", ".join(f"`{n}` ({' '.join(top[n].split())[:70]})" for n in imps[:10])
                              if imps else "")
                           + (("; " if imps else " ") + "module names " + ", ".join(f"`{n}` ({top[n]})" for n in own[:10])
                              if own else ""))
        except (SyntaxError, ValueError):
            pass
        # 4. who uses it, one line each
        callers = c.get("callers") or []
        refs = c.get("references") or []
        res.append(f"Used by: {len(callers)} caller(s) and {c.get('references_total', len(refs))} other use(s) "
                   f"(imports, type use, values):")
        for r in callers[:15]:
            deps = r.get("dependencies") or []
            line = deps[0]["line"] if deps else None
            what = "; ".join(dict.fromkeys(x["text"] for x in deps if x.get("aspect") in ("result", "arguments",
                                                                                           "errors")))[:200]
            res.append(f"  - `{r['caller']}` ({r['file']}{f':{line}' if line else ''})"
                       + (" [test]" if r.get("is_test") else "") + (f": {what}" if what else ""))
        if len(callers) > 15:
            res.append(f"  … {len(callers) - 15} more callers")
        for r in refs[:10]:
            ln = ",".join(str(x) for x in (r.get("lines") or [])[:4])
            res.append(f"  - {'/'.join(r.get('kinds') or [])} in `{r.get('source')}` ({_relp(r.get('file'), self.wi.shadow)}"
                       f"{':' + ln if ln else ''})")
        if len(refs) > 10:
            res.append(f"  … {len(refs) - 10} more other uses")
        imp = c.get("impact") or {}
        hops = imp.get("by_hop") or {}
        if getattr(self, "honest_impact", False):
            res += _impact_menu_lines(imp)
        else:                                          # the other menu arms: as before
            res.append(f"Impact: {imp.get('transitive_callers', 0)} transitive caller(s)"
                       + (" (" + ", ".join(f"{h} hop{'s' if str(h) != '1' else ''}: {v}" for h, v in sorted(
                           hops.items(), key=lambda kv: int(kv[0]))) + ")" if hops else "")
                       + f"; tests that reach it: {imp.get('tests_total', 0)}.")
        if getattr(self, "phase2", False):
            res += self._phase2_context(q, kind, c)
        res.append(f"Every place to change, each as an editable statement: prism_find_references(\"{q}\").")
        return "\n".join(res)

    # ------------------------------------------------------------------ Phase 2 (PRISM_GW_S)
    def _wiring(self):
        from prism.graph.wiring import wiring_of
        return wiring_of(self.wi.builder, self.wi.shadow)

    def _phase2_context(self, q: str, kind: str, c: dict) -> list[str]:
        """The change context's Phase 2 sections: callees' errors / empty returns / state changes and the group's
        conventions (computed by `prism.impact.context`, dropped by the slim menu answer before), the wiring, the
        forward slice of a class or field, and the sibling exemplar of a registry or a registered handler."""
        out = []
        deps = c.get("callees") or []
        if deps:
            out.append("What it relies on in the functions it calls:")
            out += [f"  - L{d['line']} {d['text']}" + ("" if d.get("certainty") == "certain" else " [possible call]")
                    for d in deps[:P2_MAX_LINES]]
            if len(deps) > P2_MAX_LINES:
                out.append(f"  … {len(deps) - P2_MAX_LINES} more")
        conv = c.get("conventions") or []
        if conv:
            out.append("Conventions of its directory (how many of its functions follow each):")
            out += [f"  - {x['text']}" + ("" if " of " in x["text"] else f" ({x['count']}/{x['total']})")
                    for x in conv[:4]]
        try:
            wl = self._wiring_lines(q)
            if wl:
                out.append("Wiring (read from the code: registrations, routes, signals, re-exports):")
                out += wl
            out += self._forward_lines(q, kind)
            out += self._exemplar_lines(q)
        except Exception as exc:  # noqa: BLE001 - a Phase 2 section that fails never hides the change context
            out.append(f"(wiring not available: {type(exc).__name__})")
        return out

    def _wiring_lines(self, q: str) -> list[str]:
        from prism.graph.wiring import EMITS, LISTENS
        w = self._wiring()
        out = []
        for x in w.registrations_of(q)[:4]:
            what = (f"route `{x.src.split(':', 1)[1]}`" if x.relation == "ROUTES" else
                    f"on signal `{x.src.split(':', 1)[1]}`" if x.relation == "LISTENS" else
                    f"registered by `{x.src.split(':', 1)[1]}`")
            out.append(f"  - {what} at {x.file}:{x.line}" + (f" ({x.detail})" if x.detail and x.detail not in what else "")
                       + (" [by name]" if x.provenance == "lexical" else ""))
        hs = w.handlers_of(q)
        if hs:
            out.append(f"  - registers {len(hs)} handler(s), e.g. " + ", ".join(
                f"`{x.dst.rsplit('.', 1)[-1]}` ({x.file}:{x.line})" for x in hs[:4]))
        for x in w.wires_out(q, (EMITS,))[:3]:
            ls = w.wires_out(x.dst, (LISTENS,))
            out.append(f"  - emits `{x.dst.split(':', 1)[1]}` at {x.file}:{x.line}"
                       + (" -> handled by " + ", ".join(f"`{y.dst}` ({y.file}:{y.line})" for y in ls[:3]) if ls else ""))
        for x in w.wires_in(q, (LISTENS,))[:3]:
            es = w.wires_in(x.src, (EMITS,))
            out.append(f"  - runs on `{x.src.split(':', 1)[1]}` (connected at {x.file}:{x.line})"
                       + (" <- emitted by " + ", ".join(f"`{y.src}` ({y.file}:{y.line})" for y in es[:3]) if es else ""))
        for x in w.reexports_of(q)[:3]:
            out.append(f"  - re-exported by {x.file}:{x.line} ({x.detail})")
        return out

    def _forward_lines(self, q: str, kind: str) -> list[str]:
        from prism.graph.wiring import field_node
        from prism.slicer.bidirectional import forward_slice
        b, w = self.wi.builder, self._wiring()
        anchor = None
        if kind == "class" and w.fields_of(q):
            anchor = q
        elif kind == "attribute" and "." in q:
            cls, name = q.rsplit(".", 1)
            if name in w.fields_of(cls):
                anchor = field_node(w._owner_of(cls, name) or cls, name)
        if anchor is None:
            return []
        sl = forward_slice(b, self.wi.shadow, anchor, limit=P2_SLICE_ITEMS)
        if not sl.items:
            return []
        what = "its fields" if kind == "class" else "this field"
        span = (f"{len(sl.items)} of {sl.total} within distance {sl.d_max:g}" if sl.d_max is not None
                else f"{len(sl.items)} of {sl.total}")
        past = f"; {sl.beyond} more past distance {sl.d_max:g}, not listed" if sl.beyond else ""
        out = [f"Who reads, writes or builds {what} (forward slice, nearest first, by role; {span}{past}):"]
        roles: dict[str, list] = {}
        for it in sl.items:
            roles.setdefault(it.role, []).append(it)
        for role in ("declaration", "validation", "serialization", "handler", "consumer", "test"):
            items = roles.get(role)
            if items:
                out.append(f"  {role}: " + "; ".join(f"`{it.qname.rsplit('.', 2)[-2] + '.' if it.qname.count('.') > 1 else ''}"
                                                    f"{it.qname.rsplit('.', 1)[-1]}` ({it.file}:{it.lines[0]})"
                                                    for it in items[:5]) + (f"; … {len(items) - 5} more" if len(items) > 5 else ""))
        return out

    def _exemplar_lines(self, q: str) -> list[str]:
        from prism.impact.exemplar import exemplar_for, render
        w = self._wiring()
        if not (w.handlers_of(q) or w.registrations_of(q) or w.decorated_with(q)):
            return []                                 # a registry, a registered handler or a decorator family only
        ex = exemplar_for(self.wi.builder, self.wi.shadow, q, budget=P2_EXEMPLAR_BUDGET)
        return render(ex) if ex is not None else []

    def _connected_lines(self, q: str, kind: str) -> list[str]:
        """`prism_find_references`' Phase 2 block: what the wiring graph connects to the target that the reference
        list does not hold (field uses through other objects and string keys, registrations, signals, barrels)."""
        from prism.graph.wiring import field_node
        w = self._wiring()
        out = self._wiring_lines(q)
        uses = []
        if kind == "class" and w.fields_of(q):
            uses = w.consumers(q)
        elif kind == "attribute" and "." in q:
            cls, name = q.rsplit(".", 1)
            if name in w.fields_of(cls):
                uses = w.consumers(cls, name)
        own = self.wi.builder.symbol_table.get(q)
        own_file = os.path.relpath(own.file, self.wi.shadow) if own is not None and os.path.isabs(own.file) else ""
        uses = [u for u in uses if u.file != own_file]
        if uses:
            by_file: dict[str, list] = {}
            for u in sorted(uses, key=lambda u: (-u.confidence, u.file, u.line)):
                by_file.setdefault(u.file, []).append(u)
            files = sorted(by_file, key=lambda f: (self._is_test(f), -max(u.confidence for u in by_file[f]), f))
            out.append(f"  field uses outside its file: {len(uses)} in {len(files)} file(s):")
            for f in files[:P2_MAX_LINES]:
                us = by_file[f]
                names = ", ".join(dict.fromkeys(u.dst.rsplit(".", 1)[-1] for u in us))
                tier = "by name" if all(u.provenance == "lexical" for u in us) else "typed"
                out.append(f"    {f}{' [test]' if self._is_test(f) else ''}: lines "
                           + ",".join(str(u.line) for u in us[:6]) + f" ({names}; {tier})")
            if len(files) > P2_MAX_LINES:
                out.append(f"    … {len(files) - P2_MAX_LINES} more file(s)")
        if not out:
            return []
        return ["Also connected (read from the code, not counted above; check each):"] + out

    def failure_slice(self, output: str) -> str:
        """Phase 2: the backward slice from the traceback in a `run_tests` answer (empty when no frame is in the
        repository)."""
        from prism.slicer.bidirectional import traceback_slice
        try:
            sl = traceback_slice(self.wi.builder, self.wi.shadow, output, limit=P2_SLICE_ITEMS)
        except Exception:  # noqa: BLE001 - no slice rather than a broken answer
            return ""
        if not sl.items:
            return ""
        frames = [f for f in sl.frames if f.in_repo]
        out = [f"PRISM slice from this failure ({len(frames)} repository frame(s); the innermost first, then what can "
               f"have caused it - callees, callers, writers of the state it reads, what triggers it):"]
        for i, it in enumerate(sl.items[:P2_SLICE_ITEMS], 1):
            out.append(f"  {i}. `{it.qname}` ({it.file}:{it.lines[0]}-{it.lines[1]}) {it.why}")
        return "\n".join(out)

    # ------------------------------------------------------------------ PRISM_GW_T: the retrieval packet
    def _packet_corpus(self):
        """The packet's corpus: the index's Python files (the shadow's current bytes), test files left out, rebuilt
        when the index is."""
        from harness.experiments.r3.retrieval_packet import Corpus
        from harness.experiments.task_general.mine import is_test
        b = self.wi.builder
        if self._rp_corpus is None or self._rp_corpus[0] is not b:
            docs = {}
            for path, parsed in b._parsed_files.items():
                if not path.endswith(".py") or len(parsed.source) >= 2_000_000:
                    continue
                rel = os.path.relpath(path, self.wi.shadow).replace(os.sep, "/")
                if not rel.startswith(".."):
                    docs[rel] = parsed.source.decode("utf-8", "replace")
            self._rp_corpus = (b, Corpus(docs, lambda d: not is_test(d)))
        return self._rp_corpus[1]

    def _packet(self, traceback_text: str | None):
        from harness.experiments.r3 import retrieval_packet as rp
        from harness.experiments.task_general.baseline import words
        self._sync()
        corpus = self._packet_corpus()
        items = None
        if traceback_text:
            try:
                items = rp.slice_defs(self.wi.builder, self.wi.shadow, traceback_text)
            except Exception:  # noqa: BLE001 - the packet without the slice rather than none
                items = None
        count = self._toks
        return rp.build_packet(corpus, words(self.task_query), count, traceback_text, items)

    def task_packet(self) -> tuple[str, dict]:
        """The packet in front of the task: `(block, record)`."""
        p = self._packet(None)
        head = ("PRISM retrieval (lexical, no model): the best-matching definition from each of the files whose text "
                "is most similar to the task, most similar first, within 4,000 tokens. It is a starting point, not a "
                "list of what to change.")
        rec = {"tool": "retrieval_packet", "files": p.files, "tokens": p.tokens, **p.parts}
        self.packet_log.append({"when": "task", **rec})
        return f"{head}\n\n{p.text}\n---\n\n", rec

    def failure_packet(self, output: str) -> str:
        """After a failing `run_tests`: the packet again, with the traceback's identifiers and a capped backward slice
        from its repository frames first (`T_combined`). Empty when it would show the same files as the last one."""
        try:
            p = self._packet(output)
        except Exception:  # noqa: BLE001 - no packet rather than a broken answer
            return ""
        if not p.files or p.files == self._last_failure_files:
            return ""
        self._last_failure_files = list(p.files)
        self.packet_log.append({"when": "failure", "files": p.files, "tokens": p.tokens, **p.parts})
        n = p.parts.get("slice_files", 0)
        head = (f"PRISM retrieval for this failure (lexical, no model; 4,000 tokens): "
                + (f"{n} definition(s) on the failure's backward path first, then " if n else "")
                + "the best-matching definition of the files most similar to the task and the traceback.")
        return head + "\n\n" + p.text.rstrip("\n")

    # ------------------------------------------------------------------ POC 2 amendment 1: historical references
    def _bld(self):
        return self._view.builder if self._view is not None else self.wi.builder

    def _src(self, path: str) -> list[str]:
        """A file's lines: the snapshot's while an answer comes from it, else the current shadow's."""
        return self._view.lines_at(path) if self._view is not None else self._lines(path)

    def _historical_references(self, symbol: str, current_error: ToolError) -> str:
        """`prism_find_references` about a definition the current graph no longer has: the snapshot's places at the
        start of the task, each with its current state (`prism.history`). Raises the current error if the snapshot
        does not know the symbol either."""
        import time
        from prism.history import HistoryError
        t0 = time.time()
        snap = self.history
        snap.verify()
        self._view = snap
        try:
            d = self.reference_places(symbol)
        except (HistoryError, ToolError):
            raise current_error from None
        finally:
            self._view = None
        q, sym, leaf, rows = d["target"], d["sym"], d["leaf"], d["rows"]
        places = {(f, line) for (f, line, _c) in rows}
        work = self.shared.work if self.shared is not None else self.wi.workdir
        st = snap.status(places | {(f, line) for (f, line, _c) in d["possible"]}, leaf, d["file"], work)
        counts = {k: sum(1 for (f, ln, _c) in rows if st[(f, ln)]["status"] == k) for k in
                  ("gone", "still_references", "confirmed_broken")}
        by_file: dict[str, list] = {}
        for (f, line, col), (label, where) in rows.items():
            by_file.setdefault(f, []).append((line, col, label, where))
        files = sorted(by_file, key=lambda f: (self._is_test(f), f))
        n = len(rows) - 1
        out = [f"`{q}` is not in PRISM's current graph (no current definition resolves `{symbol}`). From PRISM's "
               f"snapshot of the code at the start of the task: it was a {sym.kind} at {d['file']}:{d['def_line']}, "
               f"with {n} reference(s) in {len([f for f in files if any(x[2] != 'definition' for x in by_file[f])])} "
               f"file(s). These are historical references: where the code used it at the start, not a list of "
               f"broken code.",
               f"Their state now (checked against the current files; line numbers are now -> at the start): "
               f"{counts['confirmed_broken']} confirmed broken, {counts['still_references']} still use the name "
               f"(not verified as broken), {counts['gone']} no longer present."]
        tag = {"gone": "no longer present", "still_references": "still uses the name",
               "confirmed_broken": "confirmed broken"}
        shown = 0
        for f in files:
            out.append(f + (" [test]" if self._is_test(f) else ""))
            start = snap.lines_at(f)
            for line, col, label, where in sorted(by_file[f]):
                if shown >= SEARCH_MAX_LINES:
                    break
                s_ = st[(f, line)]
                lab = self._ref_label(label.split(" ")[0]) + label[len(label.split(" ")[0]):]
                text = start[line - 1].strip() if 0 < line <= len(start) else ""
                at = f"{s_['now']} -> {line}" if s_["now"] else f"- -> {line}"
                why = f" ({s_['why']})" if s_["status"] == "confirmed_broken" else ""
                out.append(f"  {at} [{tag[s_['status']]}{why}] [{lab}] in `{where}`: {text}")
                shown += 1
        if shown < n + 1:
            out.append(f"... ({n + 1 - shown} more)")
        if d["possible"]:
            out.append(f"Possible references at the start ({len(d['possible'])}): calls of `{leaf}` on a receiver "
                       f"whose type PRISM could not determine; check each:")
            for (f, line, col), (_l, where) in sorted(d["possible"].items()):
                s_ = st[(f, line)]
                out.append(f"  {f}:{line}:{col + 1} [{tag[s_['status']]}] in `{where}`")
        other = snap.lookalikes(leaf, places | {(f, ln) for (f, ln, _c) in d["possible"]})
        if other:
            out.append(f"Not references: at the start, {other[0]} other use(s) of the name `{leaf}` in {other[1]} "
                       f"file(s) belonged to other objects (not listed).")
        snap.stats["reads"] += 1
        snap.queried.setdefault(q, {"file": d["file"], "leaf": leaf, "places": sorted(places)})
        self.last_history = {"target": q, "places": len(places), "references": n, "possible": len(d["possible"]),
                             **{k: sum(1 for pl in places if st[pl]["status"] == k) for k in counts},
                             "read_s": round(time.time() - t0, 3)}
        return "\n".join(out)

    def _other_uses(self, leaf: str, listed: set) -> tuple[int, int] | None:
        """How many lines of Python files use the word `leaf` without being a listed reference, and in how many files."""
        import subprocess
        base = self.shared.work if self.shared is not None else self.wi.shadow
        r = subprocess.run(["git", "-C", base, "grep", "-n", "-w", "-I", "--untracked", "-e", leaf, "--",
                            "*.py"], capture_output=True, text=True, errors="replace")
        n, files = 0, set()
        for ln in r.stdout.splitlines():
            f, _, rest = ln.partition(":")
            num = rest.split(":", 1)[0]
            if num.isdigit() and (f, int(num)) not in listed:
                n += 1
                files.add(f)
        return (n, len(files)) if n else None

    # ------------------------------------------------------------------ Phase D: search and read (current text)
    def _is_test(self, rel: str) -> bool:
        from prism.scanner.entrypoint_gate import is_test_file
        return is_test_file(rel.replace(os.sep, "/"), self.wi.workdir)

    def _index_enclosing(self, rel: str, line: int) -> str | None:
        """The innermost indexed definition at `rel:line` (PRISM's index; for files `ast` cannot read)."""
        b, path = self.wi.builder, os.path.join(self.wi.shadow, rel)
        inside = [(s.line_range[1] - s.line_range[0], q) for q in b._def_nodes
                  if (s := b.symbol_table.get(q)) is not None and os.path.abspath(s.file) == path
                  and s.line_range[0] <= line <= s.line_range[1]]
        return min(inside)[1] if inside else None

    def _prism_search(self, pattern: str, path: str = ".", kind: str | None = None) -> str:
        """`grep` over the working files, each hit labelled: what the matching code is (import, definition, call,
        type annotation, decorator, base class, isinstance, except, string, comment, code), the definition it is in,
        and the file's kind (test, docs, config, template). `kind` keeps only hits of that kind (or file kind)."""
        import subprocess
        from harness.experiments.r3.search_labels import PythonFile, file_kind, other_kind
        if self.shared is None:
            raise ToolError("prism_search needs the working files")
        work = self.shared.work
        p = self.shared._path(path)
        rel = os.path.relpath(p, work)
        r = subprocess.run(["git", "-C", work, "grep", "-n", "--column", "-I", "-E", "--untracked", "-e", pattern, "--",
                            rel if rel != "." else ":/", ":!node_modules"], capture_output=True, text=True,
                           errors="replace")
        if r.returncode not in (0, 1):
            raise ToolError(f"bad pattern: {r.stderr.strip()[:200]}")
        parsed: dict[str, PythonFile | None] = {}
        hits = []
        for ln in r.stdout.splitlines():
            m = re.match(r"(.+?):(\d+):(\d+):(.*)$", ln)
            if not m or "/.r3-" in ln or ln.startswith(".r3-"):
                continue
            f, line, col, text = m.group(1), int(m.group(2)), int(m.group(3)) - 1, m.group(4)
            fk = file_kind(f, self._is_test)
            if f.endswith(".py"):
                if f not in parsed:
                    try:
                        parsed[f] = PythonFile(f, open(os.path.join(work, f), "rb").read().decode("utf8", "replace"))
                    except OSError:
                        parsed[f] = None
                pf = parsed[f]
                if pf is not None and pf.ok:
                    what, where = pf.kind(line, col), pf.enclosing(line)
                else:
                    what, where = "code", self._index_enclosing(f, line)
            elif fk in ("docs", "config", "template"):
                what, where = None, None
            else:
                what, where = other_kind(text, col), self._index_enclosing(f, line)
            hits.append((f, line, fk, what, where, text))
        if kind:
            hits = [h for h in hits if kind in (h[2], h[3])]
        if not hits:
            return f"no matches for {pattern!r}" + (f" of kind {kind!r}" if kind else "")
        counts: dict[str, int] = {}
        for h in hits:
            for k in (h[3], h[2]):
                if k:
                    counts[k] = counts.get(k, 0) + 1
        files = len({h[0] for h in hits})
        head = (f"prism_search {pattern!r}: {len(hits)} hits in {files} files ("
                + ", ".join(f"{k} {n}" for k, n in sorted(counts.items(), key=lambda x: -x[1])) + ")")
        out = [head]
        for f, line, fk, what, where, text in hits[:SEARCH_MAX_LINES]:
            label = "; ".join(x for x in (fk, what, f"in `{where}`" if where else None) if x)
            out.append(f"{f}:{line}: [{label}] {self.shown_line(text, 240)}")
        if len(hits) > SEARCH_MAX_LINES:
            out.append(f"... ({len(hits) - SEARCH_MAX_LINES} more hits; narrow `path` or `kind`)")
        return "\n".join(out)

    def _prism_read(self, path: str, start: int = 1, end: int | None = None) -> str:
        """`read_file` exactly (any file: code, tests, templates, configs; the working file's current bytes, numbered
        lines, the same cut rule), then one line from PRISM: the file's kind and the definitions in the lines shown."""
        from harness.experiments.r3.search_labels import PythonFile, file_kind
        if self.shared is None:
            raise ToolError("prism_read needs the working files")
        from harness.experiments.r3.shared_tools import ToolCallError
        try:
            body = self.shared._read_file(path, start, end)
        except ToolCallError as exc:
            raise ToolError(str(exc)) from exc
        m = re.match(r"(\S+) \((?:lines (\d+)-(\d+) of \d+|lines (\d+)-(\d+) of \d+ shown)", body)
        if not m:
            return body
        rel = os.path.relpath(self.shared._path(path), self.shared.work).replace(os.sep, "/")
        a, b = (int(m.group(2)), int(m.group(3))) if m.group(2) else (int(m.group(4)), int(m.group(5)))
        defs: list[tuple[str, int, int]] = []
        if rel.endswith(".py"):
            pf = PythonFile(rel, open(self.shared._path(path), "rb").read().decode("utf8", "replace"))
            defs = pf.definitions_in(a, b) if pf.ok else []
        if not defs:
            bb, full = self.wi.builder, os.path.join(self.wi.shadow, rel)
            defs = sorted(((q, s.line_range[0], s.line_range[1]) for q in bb._def_nodes
                           if (s := bb.symbol_table.get(q)) is not None and os.path.abspath(s.file) == full
                           and s.kind in ("function", "method", "class")
                           and s.line_range[0] <= b and s.line_range[1] >= a), key=lambda d: (d[1], d[0]))
        fk = file_kind(rel, self._is_test)
        parts = [f"{fk} file" if fk else None]
        if defs:
            listed = ", ".join(f"`{q}` ({lo}-{hi})" for q, lo, hi in defs[:READ_MAX_DEFS])
            parts.append("definitions in these lines: " + listed
                         + (f" +{len(defs) - READ_MAX_DEFS} more" if len(defs) > READ_MAX_DEFS else ""))
        note = "; ".join(x for x in parts if x)
        return body + (f"\n--- PRISM: {note}" if note else "")

    def _code_block(self, qname: str) -> str:
        s = self.wi.builder.symbol_table.get(qname)
        lines = self._lines(s.file)
        lo, hi = s.line_range
        rel = os.path.relpath(s.file, self.wi.shadow).replace(os.sep, "/")
        what = f"`{qname}`, {s.kind}"
        if rel.endswith(".py"):
            # Phase 3 (the delete-05 fix): a definition nested in an `if`/`else`, `try`, ... block is shown with that
            # block, and where it sits in it, so a change sees the branch it would leave behind
            from prism.impact.enclosing import MAX_BLOCK_LINES, describe, enclosing_block
            block = enclosing_block("\n".join(lines) + "\n", lo)
            if block is not None:
                note = describe(block, qname.rsplit(".", 1)[-1])
                if block["hi"] - block["lo"] + 1 <= MAX_BLOCK_LINES:
                    return self._numbered(rel, lines, block["lo"], min(block["hi"], len(lines)),
                                          f"{what} at lines {lo}-{hi}, with its enclosing block. {note}")
                what += f". {note}"
        return self._numbered(rel, lines, lo, min(hi, len(lines)), what)

    @staticmethod
    def _lines(path: str) -> list[str]:
        with open(path, "rb") as fh:
            return fh.read().decode("utf8", "replace").splitlines()

    @staticmethod
    def _numbered(rel: str, lines: list[str], lo: int, hi: int, what: str) -> str:
        body = "\n".join(f"{i}\t{lines[i - 1]}" for i in range(lo, hi + 1))
        return f"{rel} (lines {lo}-{hi} of {len(lines)}: {what})\n{body}"

    def _prism_new_function_context(self, file: str, name: str, signature: str = "", purpose: str = "",
                                    cls: str | None = None) -> str:
        from prism.impact.newcode import NewFunctionContextBuilder, render
        if self._newfn is None:
            self._newfn = NewFunctionContextBuilder(self.wi.builder, self.wi.shadow)
        try:
            return render(self._newfn.build(file, name, signature=signature, purpose=purpose, cls=cls,
                                            budget_tokens=CAP_TOKENS))
        except (KeyError, ValueError) as exc:
            raise ToolError(str(exc)) from exc

    def _prism_digest(self, symbols: list[str]) -> str:
        from prism.summaries.digest import DigestBuilder
        if self._digests is None:
            self._digests = DigestBuilder(self.wi.builder)
        if len(symbols) > DIGEST_MAX:
            raise ToolError(f"at most {DIGEST_MAX} symbols per call")
        out = []
        for q in symbols:
            if q not in self.wi.builder.symbol_table:
                out.append(f"`{q}`: not found in the index")
                continue
            out.append(self._digests.digest(q).render())
        return "\n\n".join(out)

    def _baseline(self):
        from harness.experiments.r3.baseline_tools import BaselineTools
        if self.shared is None:
            raise ToolError("this tool needs the working tree")
        if getattr(self, "_bt", None) is None:
            self._bt = BaselineTools(self.shared.work, no_git_history=getattr(self, "no_git_history", False))
        return self._bt

    def _bt_call(self, name: str, *args) -> str:
        from harness.experiments.r3.baseline_tools import BaselineToolError
        try:
            return getattr(self._baseline(), name)(*args)
        except BaselineToolError as exc:
            raise ToolError(str(exc)) from exc

    def _semantic_search(self, query: str) -> str:
        return self._bt_call("semantic_search", query)

    def _ast_search(self, pattern: str, path: str = ".") -> str:
        return self._bt_call("ast_search", pattern, path)

    def _run_shell(self, command: str) -> str:
        return self._bt_call("run_shell", command)

    def _find_references(self, symbol: str) -> str:
        """BASELINE_LSP's language-server reference search (`lsp_tools.py`), on the working files as they are now."""
        from harness.experiments.r3.lsp_tools import LspError, LspReferences
        if self.shared is None:
            raise ToolError("find_references needs the working tree")
        if getattr(self, "_lsp", None) is None:
            self._lsp = LspReferences(self.shared.work)
        try:
            return self._lsp.find_references(symbol)
        except LspError as exc:
            raise ToolError(str(exc)) from exc

    def _related_code(self, query: str) -> str:
        """R1's control in the loop: the functions a BM25 search over the repository's production functions ranks
        highest for `query`, as code (each: its name and location, then up to 60 lines)."""
        from harness.experiments.suite.bugs import _hit_text
        from prism.query.nlq import NLQIndex, tokenize
        b = self.wi.builder
        if self._nlq is None:
            self._nlq = NLQIndex(b, self.wi.shadow, summaries=None)
        prod = {q for q in b._def_nodes if (s := b.symbol_table.get(q)) is not None
                and s.kind in ("function", "method") and not b._in_test_file(s.file)}
        ranked = [self._nlq.names[i] for i in self._nlq.bm25.rank(tokenize(query))]
        hits = [q for q in ranked if q in prod][:RELATED_MAX]
        if not hits:
            return "No matching functions."
        return "\n\n".join(_hit_text(b, self.wi.shadow, q) for q in hits)

    # ------------------------------------------------------------------ notice and cap
    def _notice_for(self, body: str) -> str:
        touched = []
        b = self.wi.builder
        for rel in self.wi.gated_files():
            if rel in body:
                touched.append(rel)
                continue
            path = os.path.join(self.wi.shadow, rel)
            if any(f"`{q}`" in body or f'"{q}"' in body for q in b._def_nodes
                   if (s := b.symbol_table.get(q)) is not None and s.file == path):
                touched.append(rel)
        return self.wi.notice(touched)

    def _cap(self, text: str) -> str:
        if self._tok is None:
            return text
        ids = self._tok.encode(text).ids
        if len(ids) <= CAP_TOKENS:
            return text
        marker = f"\n... [cut at {CAP_TOKENS:,} tokens]"
        keep = CAP_TOKENS - len(self._tok.encode(marker).ids)
        return self._tok.decode(ids[:keep]) + marker


def _dedent(code: str) -> str:
    """A definition's code, its common indentation removed (a method parses on its own)."""
    import textwrap
    return textwrap.dedent(code)


def _relp(path: str | None, root: str) -> str:
    if not path:
        return "?"
    return os.path.relpath(path, root) if os.path.isabs(path) else path


def discovery_limits(builder, qualified_name: str) -> list[dict]:
    """R2/R7: known situations where PRISM cannot establish this target's relationships. Today: a class in the target's
    own class hierarchy (its class, or the target itself if it is a class, and their known ancestors) has a base PRISM
    could not resolve (`unresolved_bases` on the class node, `concrete_builder._link_python_bases`), so inherited
    methods, overrides and calls through subclasses may be missing. Dynamic uses (getattr, strings) are a standing
    limit of every static index and are not listed per target."""
    sym = builder.symbol_table.get(qualified_name)
    if sym is None:
        return []
    cls = qualified_name if sym.kind == "class" else sym.enclosing_class
    if not cls:
        return []
    ancestors = builder._mro_ancestors(cls) if hasattr(builder, "_mro_ancestors") and cls in builder.graph else []
    out = []
    for c in [cls, *ancestors]:
        for base in (builder.graph.nodes[c].get("unresolved_bases") or []) if c in builder.graph else []:
            out.append({"kind": "unresolved_base", "class": c, "base": base,
                        "text": f"class `{c}` inherits from `{base}`, which PRISM could not resolve; methods inherited "
                                f"through it, overrides and calls through its subclasses may be missing"})
    return out


def _impact_menu_lines(imp: dict) -> list[str]:
    """The menu change context's impact line with what the walk covered (PRISM_GW_R and PRISM_GW_S,
    `ToolLayer.honest_impact`): the cap, the callers and tests past it, the callers reached through value uses, and
    for a definition with no static caller, the cues that it runs anyway (`prism.impact.reachability`)."""
    from prism.impact.reachability import Cue, no_static_path_lines
    n, cap = imp.get("transitive_callers", 0), imp.get("max_hops")
    hops = imp.get("by_hop") or {}
    by = ", ".join(f"{h} hop{'s' if str(h) != '1' else ''}: {v}" for h, v in sorted(hops.items(),
                                                                                  key=lambda kv: int(kv[0])))
    if n:
        line = f"Impact: {n} static transitive caller(s) within {cap} hops ({by})"
    else:
        line = "Impact: 0 static callers"
    if imp.get("truncated"):
        bt = imp.get("beyond_tests")
        line += (f"; cut at hop {cap}: {imp.get('beyond', 0)} more caller(s) beyond it"
                 + (f" ({bt} of them tests)" if bt else "") + ", so these counts are not the total")
    tests = imp.get("tests_total", 0)
    if n:
        line += f"; tests that reach it within {cap} hops: {tests}" if imp.get("truncated") else \
            f"; tests that reach it: {tests}"
    out = [line + "."]
    if imp.get("indirect_callers"):
        k, kt = imp["indirect_callers"], imp.get("indirect_tests", 0)
        out.append(f"  +{k} more reached through value uses (`partial(...)`, a registration call, a dispatch table)"
                   + (f", {kt} of them tests" if kt else "") + ": " + ", ".join(f"`{q}`" for q in
                                                                                imp.get("indirect_examples", [])) + ".")
    if not n and "reachability" in imp:
        out += no_static_path_lines([Cue(**x) for x in imp["reachability"]], indent="  ")
    return out


