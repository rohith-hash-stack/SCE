"""The post-edit static guardrail (Phase 1, Proposal 1 of docs/architecture/TASK_GENERAL_PRISM_AUDIT.md; the
PRISM_GW_R arm).

After every applied edit, the edited file and the files importing its module are checked against the index as it is
now (the incremental re-index has just run) and as it was before the edit, and the problems the edit *introduced* are
reported in the same turn's answer. Nothing is blocked.

| kind | how | languages |
|---|---|---|
| `syntax` | Python: `ast.parse` of the file as it is now (its error line and message); others: the working index gated the file (Tree-sitter error nodes rose) | all |
| `undefined` | names pyflakes reports undefined in the edited file now and not before the edit | Python (pyflakes, when installed) |
| `import` | an import binding of a checked file whose target resolved before the edit (a definition, a repository module, or through PRISM's export registry, `symbol_table.resolve_export`) and no longer does | Python, JS/TS (the builder's import maps) |
| `arity` | a call between a changed definition and its callers or callees (confident `CALLS` edges of the new index) that cannot bind to the callee's current parameters: `prism.impact.breaks.bind` with the same signature on both sides, so only `fails` problems remain (too many positional arguments, an unknown keyword, a required parameter not passed, a value given twice) | Python, JS/TS |

For an undefined name, up to `SUGGESTIONS` definitions of that name in the repository (PRISM's symbol index; close
spellings when none matches exactly) are listed as import statements, so the agent has a recovery target. That is a
*where it is defined* fact, not a claim that importing it is the right fix.

Open problems are kept between edits: an edit's note lists the new ones, how many earlier ones it fixed, and how many
are still open. An edit that neither introduces nor fixes anything adds nothing.
"""
from __future__ import annotations

import ast
import difflib
import os
from dataclasses import dataclass

SUGGESTIONS = 3
LISTED = 6               # problems listed in one note (the rest counted)


@dataclass(frozen=True)
class Problem:
    file: str            # repo-relative
    line: int
    kind: str            # syntax | undefined | import | arity
    key: str             # what identifies it across edits (line numbers move)
    text: str            # one line, as shown


def _undefined(text: str) -> dict[str, int] | None:
    """name -> first line, for the names pyflakes reports undefined; None when pyflakes is not installed or the text
    does not parse."""
    try:
        import pyflakes.api
        import pyflakes.messages as pm
        import pyflakes.reporter
    except ImportError:
        return None

    class _Rep(pyflakes.reporter.Reporter):
        def __init__(self):
            self.msgs, self.bad = [], False

        def flake(self, m):
            self.msgs.append(m)

        def syntaxError(self, *a):            # noqa: N802 - pyflakes' API
            self.bad = True

        def unexpectedError(self, *a):        # noqa: N802
            self.bad = True

    r = _Rep()
    pyflakes.api.check(text, "x.py", r)
    if r.bad:
        return None
    out: dict[str, int] = {}
    for m in r.msgs:
        if isinstance(m, pm.UndefinedName):
            out.setdefault(m.message_args[0], m.lineno)
    return out


class StaticGuard:
    def __init__(self, root: str, is_test=None):
        self.root = os.path.abspath(root)
        self._mods_cache = (None, {})
        self.is_test = is_test or (lambda f: "test" in f.rsplit("/", 1)[-1] or f.startswith(("tests/", "test/")))
        self.open: dict[tuple, Problem] = {}
        self.checks = 0
        self.reported = 0
        self._leaf_index = None
        self._leaf_index_of = None

    # ------------------------------------------------------------------ helpers
    def _rel(self, path: str) -> str:
        return os.path.relpath(path, self.root) if os.path.isabs(path) else path

    def _abs(self, rel: str) -> str:
        return os.path.join(self.root, rel)

    def _modules(self, b, path_abs: str) -> set[str]:
        parsed = b.parsed_file(path_abs)
        if parsed is None:
            return set()
        try:
            return {b._module_for_file(parsed)}
        except Exception:  # noqa: BLE001
            return set()

    def importers(self, b, rel: str) -> set[str]:
        """Repo-relative files whose import map names `rel`'s module (or something in it)."""
        mods = self._modules(b, self._abs(rel))
        out = set()
        for path, imap in getattr(b, "_import_maps", {}).items():
            targets = list(imap.aliases.values()) + list(getattr(imap, "wildcard_targets", []))
            if any(t == m or t.startswith(m + ".") for t in targets for m in mods):
                out.add(self._rel(path))
        out.discard(rel)
        return out

    @staticmethod
    def _repo_module(b, name: str) -> bool:
        mods = getattr(b, "_repo_modules_cache", None)
        if not mods:
            mods = set()
            for s in b.symbol_table:
                parts = (s.module or "").split(".")
                mods.update(".".join(parts[:i]) for i in range(1, len(parts) + 1))
            b._repo_modules_cache = mods
        return name in mods

    def _module_paths(self, b) -> dict[str, str]:
        """Module name (a package as `pkg` and `pkg.__init__`) to file, for `b`."""
        if self._mods_cache[0] is not b:
            out = {}
            for path in b._import_maps:
                parsed = b.parsed_file(path)
                try:
                    m = b._module_for_file(parsed) if parsed is not None else None
                except Exception:  # noqa: BLE001
                    m = None
                if m:
                    out[m] = path
                    if m.endswith(".__init__"):
                        out[m[:-9]] = path
            self._mods_cache = (b, out)
        return self._mods_cache[1]

    def _resolves(self, b, target: str, depth: int = 0) -> bool | None:
        """True / False for a target inside the repository; None for one outside it (not checked)."""
        from prism.graph.symbol_table import resolve_export
        if target in b.symbol_table or self._repo_module(b, target):
            return True
        if "." not in target:
            return None
        module, name = target.rsplit(".", 1)
        if not self._repo_module(b, module):
            return None
        try:
            if resolve_export(module, name, b.export_registry, b.symbol_table) is not None:
                return True
        except Exception:  # noqa: BLE001 - an unresolvable chain: not resolved
            pass
        # a name the module binds by its own import (`from pkg import expressions as exp` in `pkg/__init__.py`)
        path = self._module_paths(b).get(module)
        imap = b._import_maps.get(path) if path else None
        bound = imap.aliases.get(name) if imap is not None else None
        if bound and bound != target and depth < 4:
            return self._resolves(b, bound, depth + 1) is not False
        return False

    # ------------------------------------------------------------------ the checks
    def _syntax(self, rel: str, text: str, gated: bool) -> list[Problem]:
        if rel.endswith(".py"):
            try:
                ast.parse(text)
            except SyntaxError as exc:
                return [Problem(rel, exc.lineno or 0, "syntax", "syntax",
                                f"{rel}:{exc.lineno}: the file does not parse ({exc.msg})")]
            return []
        if gated:
            return [Problem(rel, 0, "syntax", "syntax", f"{rel}: the file does not parse (syntax errors rose with "
                                                         f"this edit; PRISM shows its last parsable version)")]
        return []

    def _undefined(self, rel: str, before: str | None, after: str) -> list[Problem] | None:
        if not rel.endswith(".py"):
            return []
        now = _undefined(after)
        if now is None:
            return None
        was = _undefined(before) if before is not None else {}
        out = []
        for name, line in sorted(now.items(), key=lambda kv: kv[1]):
            if was is not None and name in was:
                continue
            out.append(Problem(rel, line, "undefined", f"undefined:{name}",
                               f"{rel}:{line}: `{name}` is not defined or imported in this file"))
        return out

    def _imports(self, prev, b, rels: set[str]) -> list[Problem]:
        out = []
        for rel in sorted(rels):
            p = self._abs(rel)
            imap, pimap = b._import_maps.get(p), prev._import_maps.get(p)
            if imap is None:
                continue
            for local, target in sorted(imap.aliases.items()):
                if self._resolves(b, target) is not False:
                    continue
                # introduced: the same binding resolved before this edit (or did not exist, in an edited file)
                before = pimap.aliases.get(local) if pimap is not None else None
                if before == target and self._resolves(prev, target) is False:
                    continue
                mod, name = target.rsplit(".", 1)
                out.append(Problem(rel, 0, "import", f"import:{local}:{target}",
                                   f"{rel} imports `{name}` from `{mod}`, which no longer defines it"))
        return out

    def _arity(self, prev, b, rel: str) -> list[Problem]:
        from prism.impact.breaks import FAILS, _arguments, _call_sites, _lang, _receiver, _text, bind, signature
        p = self._abs(rel)

        def code(builder, q):
            node = builder.def_node(q)
            s = builder.symbol_table.get(q)
            parsed = builder.parsed_file(s.file) if s is not None else None
            return _text(node, parsed.source) if node is not None and parsed is not None else None

        changed = set()
        for q in b._def_nodes:
            s = b.symbol_table.get(q)
            if s is None or s.file != p or s.kind not in ("function", "method"):
                continue
            if code(b, q) != (code(prev, q) if q in prev._def_nodes else None):
                changed.add(q)
        if not changed:
            return []

        def problems(builder) -> set[tuple]:
            found = set()
            pairs = set()
            for q in changed:
                if q not in builder.graph:
                    continue
                for u, v, d in list(builder.graph.in_edges(q, data=True)) + list(builder.graph.out_edges(q, data=True)):
                    if d.get("relation") == "CALLS" and d.get("kind") != "TENTATIVE_CALL" and d.get("via") != "name_match":
                        pairs.add((u, v))
            for caller, callee in sorted(pairs):
                cs, es = builder.symbol_table.get(caller), builder.symbol_table.get(callee)
                if cs is None or es is None:
                    continue
                ccode = code(builder, callee)
                if ccode is None:
                    continue
                lang = _lang(es.language_id)
                sig = signature(ccode, lang)
                cnode, parsed = builder.def_node(caller), builder.parsed_file(cs.file)
                if sig is None or cnode is None or parsed is None:
                    continue
                cls = callee.rsplit(".", 2)[-2] if sig.is_method and "." in callee else None
                for call in _call_sites(builder, cnode, parsed, callee):
                    src = parsed.source
                    positional, keywords, star, dstar = _arguments(call, src)
                    if cls and _receiver(call, src).rsplit(".", 1)[-1] == cls and positional:
                        positional = positional[1:]
                    for sev, problem in bind(sig, sig, positional, keywords, star, dstar, lang):
                        if sev == FAILS:
                            text = " ".join(_text(call, src).split())[:80]
                            found.add((self._rel(cs.file), call.start_point[0] + 1, callee.rsplit(".", 1)[-1], text,
                                       problem, caller, callee))
            return found

        def sig_of(builder, q):
            c = code(builder, q) if q in builder._def_nodes else None
            s = builder.symbol_table.get(q)
            return repr(signature(c, _lang(s.language_id))) if c is not None and s is not None else None

        before = {(f, c, t, pr) for f, _l, c, t, pr, _u, _v in problems(prev)}
        out = []
        for f, line, callee, text, problem, u, v in sorted(problems(b)):
            if (f, callee, text, problem) in before:
                continue
            # Introduced by this edit only if the call was (re)written here, or the callee's signature changed under
            # a call already resolved to it; a call that merely resolves elsewhere now (a name-based fallback moving
            # after an unrelated change) is not something the edit broke.
            # Within an edited caller, a call whose text was already there is drift too, not a rewrite.
            old = code(prev, u) if u in prev._def_nodes else None
            written = u in changed and (old is None or text not in " ".join(old.split()))
            if not written and not (v in changed and prev.graph.has_edge(u, v) and sig_of(prev, v) != sig_of(b, v)):
                continue
            out.append(Problem(f, line, "arity", f"arity:{callee}:{text}:{problem}",
                               f"{f}:{line}: `{text}` {problem}"))
        return out

    # ------------------------------------------------------------------ suggestions
    def suggestions(self, b, name: str) -> list[str]:
        if self._leaf_index_of is not b:
            idx: dict[str, list[str]] = {}
            for s in b.symbol_table:
                if s.kind in ("function", "class", "attribute") and not s.enclosing_class:
                    idx.setdefault(s.qualified_name.rsplit(".", 1)[-1], []).append(s.qualified_name)
            self._leaf_index, self._leaf_index_of = idx, b
        idx = self._leaf_index
        names = [name] if name in idx else difflib.get_close_matches(name, list(idx), n=SUGGESTIONS, cutoff=0.8)
        out = []
        for n in names:
            for q in sorted(idx[n], key=lambda q: (self.is_test(self._rel(b.symbol_table.get(q).file)), len(q))):
                s = b.symbol_table.get(q)
                mod = s.module or q.rsplit(".", 1)[0]
                mod = mod[4:] if mod.startswith("src.") else mod
                out.append(f"`from {mod} import {n}` ({self._rel(s.file)}:{s.line_range[0]})")
                if len(out) >= SUGGESTIONS:
                    return out
        return out

    # ------------------------------------------------------------------ one edit
    def check(self, prev, b, rel: str, before_text: str | None, after_text: str | None, gated: bool = False) -> str:
        """The note for an applied edit of `rel` (repo-relative): `prev` and `b` are the indexes before and after it,
        `before_text` / `after_text` the file's text."""
        self.checks += 1
        if after_text is None:
            return ""
        new: list[Problem] = []
        new += self._syntax(rel, after_text, gated)
        und = None
        if not new:
            und = self._undefined(rel, before_text, after_text) or []
            new += und
            try:
                scope = {rel} | self.importers(b, rel) | {p.file for p in self.open.values() if p.kind == "import"}
                new += self._imports(prev, b, scope)
                new += self._arity(prev, b, rel)
            except Exception:  # noqa: BLE001 - a check that cannot run says nothing
                pass
        # problems still open: re-check the edited file's (undefined / syntax) against its current text
        fixed = 0
        now_undef = _undefined(after_text) if rel.endswith(".py") else None
        for k, p in list(self.open.items()):
            gone = False
            if p.file == rel and p.kind == "syntax":
                gone = not any(x.kind == "syntax" for x in new)
            elif p.file == rel and p.kind == "undefined" and now_undef is not None:
                gone = p.key.split(":", 1)[1] not in now_undef
            elif p.kind == "import":
                gone = not any(x.key == p.key for x in new) and p.file in ({rel} | self.importers(b, rel))
            elif p.kind == "arity" and p.file == rel:
                gone = not any(x.key == p.key for x in new)
            if gone:
                del self.open[k]
                fixed += 1
        fresh = [p for p in new if (p.file, p.key) not in self.open]
        for p in fresh:
            self.open[(p.file, p.key)] = p
        if not fresh and not fixed:
            return ""
        self.reported += len(fresh)
        lines = []
        if fresh:
            lines.append(f"PRISM check after this edit (not blocking): {len(fresh)} new problem(s):")
            for p in fresh[:LISTED]:
                line = f"  - {p.text}"
                if p.kind == "undefined":
                    sug = self.suggestions(b, p.key.split(":", 1)[1])
                    line += (". Defined in the repository: " + "; ".join(sug)) if sug else \
                        ". No definition of that name in the repository."
                lines.append(line)
            if len(fresh) > LISTED:
                lines.append(f"  ... and {len(fresh) - LISTED} more")
        tail = []
        if fixed:
            tail.append(f"{fixed} earlier problem(s) fixed")
        tail.append(f"{len(self.open)} open")
        lines.append(("PRISM check: " if not fresh else "  ") + "; ".join(tail) + ".")
        older = [p for k, p in self.open.items() if p not in fresh]
        if older:                         # this note replaces the earlier ones in the prompt: it carries what is open
            lines.append("  Still open from earlier edits: " + "; ".join(p.text for p in older[:3])
                         + (f"; ... and {len(older) - 3} more" if len(older) > 3 else ""))
        return "\n".join(lines)
