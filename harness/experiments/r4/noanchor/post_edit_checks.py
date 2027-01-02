"""Neutral post-edit checks (Track B, branch `track-b/post-sweep-fixes`; NO_ANCHOR_DESIGN.md §16.28). Pure functions
of the repository's files, advisory only: they never block an edit or `done`, and read nothing from the task. Each is
used only where a caller turns its switch on (`UGateway(package_shadow_check=...)`); every switch
is off by default, so the pinned arms are unchanged.

- `package_shadow`: an edit that makes a directory `a/b/` a package (or adds a file to it) while the module `a/b.py`
  exists. Python imports the package, not the module, so every `import a.b` / `from a.b import x` in the repository
  now reads `a/b/__init__.py` (`bd-move-08-na` PRISM 911 / 913: `sqlglot/transforms/__init__.py`, empty, next to
  `sqlglot/transforms.py`; `ImportError: cannot import name 'eliminate_distinct_on' from 'sqlglot.transforms'`).
"""
from __future__ import annotations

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
