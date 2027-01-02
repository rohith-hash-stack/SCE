"""Neutral post-edit checks (Track B, branch `track-b/post-sweep-fixes`; NO_ANCHOR_DESIGN.md §16.28). Pure functions
of the repository's files, advisory only: they never block an edit or `done`, and read nothing from the task. Each is
used only where a caller turns its switch on (`UGateway(package_shadow_check=..., hygiene_guard=...)`); every switch
is off by default, so the pinned arms are unchanged.

- `package_shadow`: an edit that makes a directory `a/b/` a package (or adds a file to it) while the module `a/b.py`
  exists. Python imports the package, not the module, so every `import a.b` / `from a.b import x` in the repository
  now reads `a/b/__init__.py` (`bd-move-08-na` PRISM 911 / 913: `sqlglot/transforms/__init__.py`, empty, next to
  `sqlglot/transforms.py`; `ImportError: cannot import name 'eliminate_distinct_on' from 'sqlglot.transforms'`).
- `new_hygiene_issues`: an edited file's **newly introduced** unused imports (pyflakes F401) outside `__init__.py`,
  and names in `__all__` it no longer defines (F822), against the file's text before the run's first edit of it.
  Left out, by design: every issue already present before (compared by message, line numbers ignored); F401 in an
  `__init__.py` (re-exports); an `import x as x` / `from m import x as x` alias (the explicit re-export idiom); a name
  listed in `__all__`; a module that defines a module-level `__getattr__` (its `__all__` may name lazy attributes);
  and F822 for a name that is an implicit submodule (`pkg/name.py` or `pkg/name/`) of an `__init__.py`'s package.
  pyflakes (and ruff outside preview) do not check `__all__` in an `__init__.py`; `_init_undefined_exports` does,
  skipping a module with a star import and counting names bound under `if` / `try` as defined.
"""
from __future__ import annotations

import ast
import os
import re

SKIP_DIRS = {".git", ".prism", "node_modules", "__pycache__", ".venv", "venv", ".tox", ".mypy_cache"}


# ------------------------------------------------------------------------------------------------ package shadowing
def package_shadow(root: str, rel: str) -> dict | None:
    """`{"package", "module", "importers"}` when the edited file `rel` lies in a directory `D/` (at any depth) that is
    now a package while `D.py` exists; None otherwise. `importers`: repository `.py` files importing `D`'s dotted name."""
    rel = rel.replace("\\", "/").removeprefix("./")
    parts = rel.split("/")[:-1]
    for i in range(len(parts), 0, -1):
        d = "/".join(parts[:i])
        mod = d + ".py"
        if os.path.isfile(os.path.join(root, mod)) and os.path.isdir(os.path.join(root, d)):
            dotted = _dotted(d)
            return {"package": d + "/", "module": mod, "dotted": sorted(dotted),
                    "importers": _importers(root, dotted, exclude=(mod,))}
    return None


def _dotted(d: str) -> set[str]:
    m = d.replace("/", ".")
    return {m} | {m[len(p):] for p in ("src.", "lib.") if m.startswith(p)}


def _py_files(root: str):
    for dp, dns, fns in os.walk(root):
        dns[:] = [x for x in dns if x not in SKIP_DIRS]
        for fn in fns:
            if fn.endswith(".py"):
                yield os.path.relpath(os.path.join(dp, fn), root).replace(os.sep, "/")


def _importers(root: str, dotted: set[str], exclude=()) -> list[str]:
    pat = re.compile(r"^\s*(?:from\s+(%s)(?:\s|\.)|import\s+(%s)\b)" % (("|".join(map(re.escape, dotted)),) * 2), re.M)
    out = []
    for f in _py_files(root):
        if f in exclude:
            continue
        try:
            if pat.search(open(os.path.join(root, f), encoding="utf8", errors="replace").read()):
                out.append(f)
        except OSError:
            continue
    return sorted(out)


def shadow_note(s: dict) -> str:
    n = len(s["importers"])
    shown = ", ".join(s["importers"][:3]) + (f" (+{n - 3} more)" if n > 3 else "")
    return (f"note: `{s['package']}` is now a package next to the module `{s['module']}`. Python imports the package, "
            f"not the module, so `import {s['dotted'][0]}` / `from {s['dotted'][0]} import ...` now read "
            f"`{s['package']}__init__.py`" + (f"; {n} file(s) import it: {shown}." if n else "."))


# ------------------------------------------------------------------------------------------------ hygiene (F401/F822)
def _pyflakes_messages(text: str, rel: str) -> list:
    from pyflakes import checker
    try:
        tree = ast.parse(text, filename=rel)
    except (SyntaxError, ValueError):
        return []
    return list(checker.Checker(tree, filename=rel).messages)


def _aliased_reexports(tree) -> set[str]:
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                if a.asname and a.asname == a.name.rsplit(".", 1)[-1]:
                    out.add(a.asname)
    return out


def _all_names(tree) -> set[str]:
    out = set()
    for n in tree.body:
        if isinstance(n, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
            targets = n.targets if isinstance(n, ast.Assign) else [n.target]
            if any(isinstance(t, ast.Name) and t.id == "__all__" for t in targets) and n.value is not None:
                for e in ast.walk(n.value):
                    if isinstance(e, ast.Constant) and isinstance(e.value, str):
                        out.add(e.value)
    return out


def _has_module_getattr(tree) -> bool:
    return any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == "__getattr__" for n in tree.body)


def _init_undefined_exports(tree) -> list[tuple[str, int]]:
    """F822 for an `__init__.py` (pyflakes, like ruff outside preview, skips these files): `__all__` names with no
    module-level binding. None at all when the module has a star import (its names are unknown)."""
    bound, all_line = set(), None
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bound.add(n.name)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            if any(a.name == "*" for a in n.names):
                return []
            bound |= {a.asname or a.name.split(".")[0] for a in n.names}
        elif isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                for e in ast.walk(t):
                    if isinstance(e, ast.Name):
                        bound.add(e.id)
                        if e.id == "__all__" and all_line is None:
                            all_line = n.lineno
        elif isinstance(n, (ast.If, ast.Try)):                 # conditional imports / definitions: count them bound
            for e in ast.walk(n):
                if isinstance(e, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    bound.add(e.name)
                elif isinstance(e, (ast.Import, ast.ImportFrom)):
                    bound |= {a.asname or a.name.split(".")[0] for a in e.names}
                elif isinstance(e, ast.Name) and isinstance(e.ctx, ast.Store):
                    bound.add(e.id)
    return [(x, all_line or 1) for x in sorted(_all_names(tree) - bound)]


def _issues(text: str, rel: str, root: str | None) -> list[dict]:
    from pyflakes import messages as M
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return []
    init = rel.endswith("__init__.py")
    aliased, exported = _aliased_reexports(tree), _all_names(tree)
    lazy = _has_module_getattr(tree)
    pkg_dir = os.path.dirname(rel)
    out = []
    for m in _pyflakes_messages(text, rel):
        if isinstance(m, M.UnusedImport):
            name = m.message_args[0]
            leaf = name.split(" as ")[-1].rsplit(".", 1)[-1]
            if init or leaf in aliased or leaf in exported or name in exported:
                continue
            out.append({"code": "F401", "name": name, "line": m.lineno, "text": f"`{name}` imported but unused"})
        elif isinstance(m, M.UndefinedExport):
            name = m.message_args[0]
            if lazy:
                continue
            if init and root is not None and (os.path.isfile(os.path.join(root, pkg_dir, name + ".py")) or
                                              os.path.isdir(os.path.join(root, pkg_dir, name))):
                continue                                       # an implicit submodule of the package
            out.append({"code": "F822", "name": name, "line": m.lineno,
                        "text": f"`{name}` is listed in `__all__` but not defined"})
    if init and not lazy:                                      # F822 with ruff's preview semantics for `__init__.py`
        for name, line in _init_undefined_exports(tree):
            if root is not None and (os.path.isfile(os.path.join(root, pkg_dir, name + ".py")) or
                                     os.path.isdir(os.path.join(root, pkg_dir, name))):
                continue                                       # an implicit submodule of the package
            out.append({"code": "F822", "name": name, "line": line,
                        "text": f"`{name}` is listed in `__all__` but not defined"})
    return out


def new_hygiene_issues(before: str | None, after: str, rel: str, root: str | None = None) -> list[dict]:
    """Issues of `after` (see module doc) that `before` (the file before the run's first edit; None for a new file)
    did not have. Matched by (code, name), so a pre-existing issue that only moved lines is not new."""
    if not rel.endswith(".py"):
        return []
    old = {(x["code"], x["name"]) for x in (_issues(before, rel, root) if before else [])}
    return [x for x in _issues(after, rel, root) if (x["code"], x["name"]) not in old]


def hygiene_note(rel: str, issues: list[dict]) -> str:
    items = "; ".join(f"line {x['line']}: {x['text']}" for x in issues[:5])
    more = f" (+{len(issues) - 5} more)" if len(issues) > 5 else ""
    return f"note (not blocking): your edits left in `{rel}`: {items}{more}."
