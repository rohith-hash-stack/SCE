"""R3 (harness version 2, every arm): a neutral, static before/after comparison of what the free names of moved or
changed functions and classes are bound to.

Independent of PRISM: it reads Python files with `ast` and maps files to module names by their paths only; it never
uses PRISM's graph, index or reference lists, so it is the same check in every arm (`docs/R1_R7_IMPLEMENTATION.md`).

**What it compares.** For every top-level function or class defined at the start in a changed file, it finds the same
definition now (in the same file, or, if it moved, in the one changed file that newly defines it), and for each name
the definition uses but does not bind itself, compares the object the name is bound to at module level before and now.
A binding is followed through in-repository modules (`from pkg.a import X` where `pkg/a.py` itself imports `X` from
`pkg.b` resolves to `pkg.b.X`), so a re-export of the same object is not a change. Definitions that moved together
(start `a.helper` -> now `b.helper`) count as the same object.

**What it reports.**
- `confirmed`: the name is now unbound at module level; or both sides resolve to in-repository objects and they
  differ (another definition, a local alias replacing an imported class, a duplicated class).
- `confirmed` also: a name imported from an in-repository module that does not define it (an ImportError).
- `uncertain`: an external module is involved and the source differs (`typing.NamedTuple` -> `typing_extensions.
  NamedTuple`): whether the two are one object at run time cannot be decided statically (it may depend on the Python
  version), so it is reported for the agent to judge, never as certain.
It never changes a file and never proposes a replacement.

**Limits** (documented, not silently claimed): names bound inside `if`/`try` blocks are taken as bound by the last
such statement; star imports, `globals()`, `sys.modules` edits, `getattr`-based imports and monkey-patching are not
followed; a name used before an `import` inside the function body is treated as local.
"""
from __future__ import annotations

import ast
import builtins
import os
from dataclasses import dataclass

BUILTINS = frozenset(dir(builtins)) | {"__file__", "__name__", "__doc__", "__spec__", "__package__", "__path__",
                                       "__builtins__", "__loader__", "__debug__"}
SOURCE_ROOTS = ("src/", "lib/", "")
MAX_FOLLOW = 12


@dataclass(frozen=True)
class Finding:
    kind: str           # "confirmed" | "uncertain"
    file: str           # where the definition is now
    definition: str     # its name
    name: str           # the free name
    before: str
    now: str

    def text(self) -> str:
        if self.kind == "uncertain":
            return (f"`{self.definition}` in {self.file}: `{self.name}` was `{self.before}`, now `{self.now}`; whether "
                    f"these are the same object cannot be decided statically (different external modules, or a star "
                    f"import): check that it is intended")
        return f"`{self.definition}` in {self.file}: `{self.name}` was bound to `{self.before}`, now to `{self.now}`"


def module_of(path: str) -> list[str]:
    """The module names a file can be imported as (`src/pkg/a.py` -> ["pkg.a", "src.pkg.a"])."""
    if not path.endswith(".py"):
        return []
    out = []
    for root in SOURCE_ROOTS:
        if root and not path.startswith(root):
            continue
        parts = path[len(root):-3].split("/")
        if parts[-1] == "__init__":
            parts = parts[:-1]
        if parts and all(p.isidentifier() for p in parts):
            out.append(".".join(parts))
    return out


def _parse(text: str | None):
    if text is None:
        return None
    try:
        return ast.parse(text)
    except (SyntaxError, ValueError):
        return None


class Snapshot:
    """One side (start or now): file texts by path, read lazily."""

    def __init__(self, read, paths: list[str]):
        self._read = read
        self.paths = [p for p in paths if p.endswith(".py")]
        self.by_module: dict[str, str] = {}
        for p in self.paths:
            for m in module_of(p):
                self.by_module.setdefault(m, p)
        self._trees: dict[str, object] = {}
        self._bindings: dict[str, dict] = {}
        self._stars: dict[str, bool] = {}

    def tree(self, path: str):
        if path not in self._trees:
            self._trees[path] = _parse(self._read(path))
        return self._trees[path]

    def bindings(self, path: str) -> dict[str, tuple]:
        """Module-level names -> ("local", module, name) / ("import", module, attr) / ("module", module)."""
        if path in self._bindings:
            return self._bindings[path]
        out: dict[str, tuple] = {}
        tree = self.tree(path)
        mods = module_of(path)
        mod = mods[0] if mods else path
        is_pkg = path.endswith("__init__.py")
        pkg = mod if is_pkg else mod.rpartition(".")[0]

        def absolute(node: ast.ImportFrom) -> str:
            if not node.level:
                return node.module or ""
            base = pkg.split(".") if pkg else []
            base = base[: len(base) - (node.level - 1)] if node.level > 1 else base
            return ".".join(base + ([node.module] if node.module else []))

        def walk(body):
            for n in body:
                if isinstance(n, ast.ImportFrom):
                    src = absolute(n)
                    for a in n.names:
                        if a.name != "*":
                            out[a.asname or a.name] = ("import", src, a.name)
                        else:
                            self._stars[path] = True
                elif isinstance(n, ast.Import):
                    for a in n.names:
                        if a.asname:
                            out[a.asname] = ("module", a.name)
                        else:
                            out[a.name.split(".")[0]] = ("module", a.name.split(".")[0])
                elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    out[n.name] = ("local", mod, n.name)
                elif isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                    targets = n.targets if isinstance(n, ast.Assign) else [n.target]
                    for t in targets:
                        for x in ast.walk(t):
                            if isinstance(x, ast.Name):
                                out[x.id] = ("local", mod, x.id)
                elif isinstance(n, (ast.If, ast.Try, ast.With)) or type(n).__name__ == "TryStar":
                    walk(getattr(n, "body", []))
                    for h in getattr(n, "handlers", []):
                        walk(h.body)
                    walk(getattr(n, "orelse", []))
                    walk(getattr(n, "finalbody", []))
        if tree is not None:
            walk(tree.body)
        self._bindings[path] = out
        return out

    def resolve(self, binding: tuple, depth: int = 0) -> tuple:
        """A binding followed through in-repository modules: ("repo", module, name), ("repo-module", module),
        ("external", module, name) or ("external-module", module)."""
        if binding[0] == "local":
            return ("repo", binding[1], binding[2])
        if binding[0] == "module":
            return ("repo-module", binding[1]) if binding[1] in self.by_module else ("external-module", binding[1])
        _k, module, attr = binding
        if depth >= MAX_FOLLOW:
            return ("repo", module, attr)
        path = self.by_module.get(module)
        if path is None:
            return ("external", module, attr)
        b = self.bindings(path).get(attr)
        if b is None:
            sub = f"{module}.{attr}"
            if sub in self.by_module:
                return ("repo-module", sub)
            if self._stars.get(path):
                return ("repo-unknown", module, attr)     # may come from a star import, which is not followed
            return ("missing", module, attr)             # the module does not define it: an ImportError
        if b[0] == "local":
            return ("repo", module, attr)
        return self.resolve(b, depth + 1)


def free_names(node) -> set[str]:
    """Names a definition loads but does not bind itself (parameters, assignments, nested definitions, imports)."""
    bound: set[str] = set()
    loads: set[str] = set()
    for x in ast.walk(node):
        if isinstance(x, ast.arg):
            bound.add(x.arg)
        elif isinstance(x, ast.Name):
            (bound if isinstance(x.ctx, (ast.Store, ast.Del)) else loads).add(x.id)
        elif isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and x is not node:
            bound.add(x.name)
        elif isinstance(x, (ast.Import, ast.ImportFrom)):
            for a in x.names:
                bound.add((a.asname or a.name).split(".")[0])
        elif isinstance(x, ast.ExceptHandler) and x.name:
            bound.add(x.name)
        elif isinstance(x, (ast.Global, ast.Nonlocal)):
            loads.update(x.names)
    return loads - bound - BUILTINS


def _defs(tree) -> dict[str, ast.AST]:
    if tree is None:
        return {}
    return {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}


def _show(r: tuple) -> str:
    if r[0] == "missing":
        return f"`{r[2]}` imported from `{r[1]}`, which does not define it (ImportError)"
    return r[1] if r[0] in ("repo-module", "external-module") else f"{r[1]}.{r[2]}"


def compare(start: Snapshot, now: Snapshot, changed: list[str]) -> list[Finding]:
    changed = [p for p in changed if p.endswith(".py")]
    start_defs = {p: _defs(start.tree(p)) for p in changed}
    now_defs = {p: _defs(now.tree(p)) for p in changed}
    # moves: a definition that left its start file and is newly defined in exactly one changed file
    moved: dict[tuple[str, str], str] = {}
    for p, defs in start_defs.items():
        for name in defs:
            if name in now_defs.get(p, {}):
                continue
            dest = [q for q in changed if q != p and name in now_defs.get(q, {}) and name not in start_defs.get(q, {})]
            if len(dest) == 1:
                moved[(p, name)] = dest[0]
    same_object: dict[tuple, tuple] = {}
    for (p, name), q in moved.items():                     # the canonical (first) module names, as `bindings` uses
        if module_of(p) and module_of(q):
            same_object[("repo", module_of(p)[0], name)] = ("repo", module_of(q)[0], name)
    findings: list[Finding] = []
    for p, defs in start_defs.items():
        for name, node0 in defs.items():
            q = moved.get((p, name), p)
            node1 = now_defs.get(q, {}).get(name)
            if node1 is None:
                continue
            b0, b1 = start.bindings(p), now.bindings(q)
            for fn in sorted(free_names(node1) & free_names(node0)):
                was = b0.get(fn)
                if was is None:
                    continue                          # not a module-level binding at the start either
                is_ = b1.get(fn)
                r0 = start.resolve(was)
                if is_ is None:
                    findings.append(Finding("confirmed", q, name, fn, _show(r0), "unbound (NameError when used)"))
                    continue
                r1 = now.resolve(is_)
                if r1 == r0 or same_object.get(r0) == r1:
                    continue
                undecidable = any(r[0].startswith("external") or r[0] == "repo-unknown" for r in (r0, r1))
                findings.append(Finding("uncertain" if undecidable and r1[0] != "missing" else "confirmed", q, name,
                                        fn, _show(r0), _show(r1)))
    return findings


def check_tree(work: str, start_version, changed: list[str], all_now: list[str]) -> list[Finding]:
    """The done gate's entry point: `start_version(path)` gives a file's start text (None: absent); `all_now` lists
    the working tree's files (for module resolution)."""
    def read_now(path):
        p = os.path.join(work, path)
        if not os.path.isfile(p):
            return None
        with open(p, encoding="utf8", errors="replace") as fh:
            return fh.read()
    start = Snapshot(start_version, all_now)
    now = Snapshot(read_now, all_now)
    return compare(start, now, changed)
