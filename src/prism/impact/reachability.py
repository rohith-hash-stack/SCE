"""Why a definition with no static caller may still run (docs/architecture/SINGLE_VS_MULTI_TURN_AUDIT.md, C4).

PRISM's caller walk follows calls. A method reached by `getattr(self, f"_first_of_{unit}")`, a protocol method Python
calls itself (`__iter__`, `__deepcopy__`), a function handed to `partial(...)` or to a registration call, or a public
name other packages import, has no static caller - and "0 callers, 0 tests" would read as "nothing depends on this".

`indirect_cues(builder, root, qname)` lists the static cues that it may run anyway, each with where it was found:

| kind | the cue |
|---|---|
| `protocol` | a dunder name (other than `__init__`, which constructors reach) |
| `value` | a value use in the reference graph: passed (`partial(f)`, `register(T, f)`), stored (`{"k": f}`), returned |
| `decorator_use` | it is itself used as a decorator: it runs when the decorated definition is created (at import) |
| `decorated` | a decorator other than the builtins (`property`, `staticmethod`, ...) on its definition: the decorator may register it or call it |
| `registered` | a registration the wiring graph holds (`prism.graph.wiring`), when that graph is already built |
| `exported` | named in an `__all__`, or imported by a package `__init__.py` |
| `dynamic_name` | a `getattr` whose attribute name is built from literal pieces the name fits (`f"_first_of_{unit}"`, `x + "_sql"`), or names it exactly |

No cue means none of these was found: the helper is likely unused (reported as such, never as "safe"), unless a
lookup with a fully computed name reaches it (`getattr(obj, name)`, a framework's proxy), which no static cue shows.
Uses other than calls are indexed for Python only (`prism.graph.references`): for another language the answer says
PRISM cannot tell (`unindexed`), not that the definition is unused. A cue is a
reason to look, not a proof of a caller. Name fragments shorter than `MIN_FRAGMENT` characters are ignored, so a
generic `f"_{name}"` does not mark every private name.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass

#: Literal characters a dynamic attribute name must fix (prefix + suffix) before a name is said to fit it.
MIN_FRAGMENT = 3
MAX_CUES = 4

PROTOCOL_HINTS = {
    "__iter__": "`for` loops, `iter()`, unpacking", "__next__": "`next()` and `for` loops",
    "__len__": "`len()` and truth tests", "__bool__": "truth tests", "__contains__": "`in`",
    "__getitem__": "`x[k]`", "__setitem__": "`x[k] = v`", "__delitem__": "`del x[k]`",
    "__eq__": "`==`", "__ne__": "`!=`", "__lt__": "`<` and sorting", "__le__": "`<=`", "__gt__": "`>`",
    "__ge__": "`>=`", "__hash__": "`hash()`, dict keys and sets", "__repr__": "`repr()`", "__str__": "`str()`",
    "__copy__": "`copy.copy()`", "__deepcopy__": "`copy.deepcopy()`", "__enter__": "`with`", "__exit__": "`with`",
    "__call__": "calling the instance", "__getattr__": "attribute lookup", "__reduce__": "pickling",
    "__new__": "instantiation", "__post_init__": "dataclass instantiation", "__init_subclass__": "subclassing",
}
DECORATOR_BUILTINS = {"property", "setter", "getter", "deleter", "staticmethod", "classmethod", "cached_property",
                      "abstractmethod", "overload", "override", "final", "wraps", "lru_cache", "cache",
                      "dataclass", "total_ordering", "deprecated", "no_type_check", "contextmanager",
                      "asynccontextmanager"}

_GETATTR = r"getattr\(\s*[^,()]+?,\s*"
_F_STRING = re.compile(_GETATTR + r"f([\"'])([^\"'\n]*)\1")
_PREFIX_PLUS = re.compile(_GETATTR + r"([\"'])(\w*)\1\s*\+")
_PLUS_SUFFIX = re.compile(_GETATTR + r"[\w.\[\]()]+\s*\+\s*([\"'])(\w*)\1")
_EXACT = re.compile(_GETATTR + r"([\"'])(\w+)\1\s*[,)]")


@dataclass
class Cue:
    kind: str
    text: str
    where: str = ""

    def to_dict(self) -> dict:
        return {"kind": self.kind, "text": self.text, "where": self.where}


def _rel(path: str, root: str) -> str:
    try:
        return os.path.relpath(path, root) if path and os.path.isabs(path) else path
    except ValueError:
        return path


def dynamic_name_patterns(builder) -> list[tuple[str, str, str, int, str]]:
    """`(prefix, suffix, file, line, text)` for every `getattr` with a built or literal name in the indexed sources
    (an exact name has `suffix` None-like: `prefix` is the whole name and `suffix` is `"\\0"`). Read once per index and
    kept on the builder."""
    cached = getattr(builder, "_prism_dynamic_names", None)
    if cached is not None:
        return cached
    out = []
    for path, parsed in sorted(getattr(builder, "_parsed_files", {}).items()):
        try:
            text = parsed.source.decode("utf8", "replace")
        except AttributeError:
            continue
        if "getattr(" not in text:
            continue
        line_starts = [0] + [m.end() for m in re.finditer("\n", text)]

        def line_of(pos):
            lo, hi = 0, len(line_starts) - 1
            while lo < hi:
                mid = (lo + hi + 1) // 2
                if line_starts[mid] <= pos:
                    lo = mid
                else:
                    hi = mid - 1
            return lo + 1
        for m in _F_STRING.finditer(text):
            body = m.group(2)
            if "{" not in body:
                out.append((body, "\0", path, line_of(m.start()), m.group(0)))
                continue
            out.append((body.split("{", 1)[0], body.rsplit("}", 1)[-1], path, line_of(m.start()), m.group(0)))
        for m in _PREFIX_PLUS.finditer(text):
            out.append((m.group(2), "", path, line_of(m.start()), m.group(0)))
        for m in _PLUS_SUFFIX.finditer(text):
            out.append(("", m.group(2), path, line_of(m.start()), m.group(0)))
        for m in _EXACT.finditer(text):
            out.append((m.group(2), "\0", path, line_of(m.start()), m.group(0)))
    builder._prism_dynamic_names = out
    return out


def _fits(leaf: str, prefix: str, suffix: str) -> bool:
    if suffix == "\0":
        return leaf == prefix
    if len(prefix) + len(suffix) < MIN_FRAGMENT or len(leaf) <= len(prefix) + len(suffix):
        return False
    return leaf.startswith(prefix) and leaf.endswith(suffix)


def _decorators(builder, qname: str) -> list[tuple[int, str]]:
    """The decorator lines above or at the start of `qname`'s definition: `(line, text)`."""
    s = builder.symbol_table.get(qname)
    if s is None:
        return []
    parsed = builder.parsed_file(s.file)
    if parsed is None:
        return []
    lines = parsed.source.decode("utf8", "replace").splitlines()
    lo, hi = s.line_range
    out = []
    i = lo - 1                                       # the range may start at the first decorator, or at the `def`
    while 0 <= i < len(lines) and i < hi and lines[i].lstrip().startswith("@"):
        out.append((i + 1, lines[i].strip()))
        i += 1
    j = lo - 2
    while j >= 0 and lines[j].lstrip().startswith("@"):
        out.insert(0, (j + 1, lines[j].strip()))
        j -= 1
    return out


def indirect_cues(builder, root: str, qname: str, limit: int = MAX_CUES) -> list[Cue]:
    """The static cues that `qname` runs without a static caller (see the module docstring), strongest first."""
    from prism.graph.references import references_to
    root = os.path.abspath(root)
    s = builder.symbol_table.get(qname)
    if s is None:
        return []
    leaf = qname.rsplit(".", 1)[-1]
    cues: list[Cue] = []
    lang = str(getattr(s, "language_id", "") or "").lower()
    if "python" not in lang and not str(s.file or "").endswith((".py", ".pyi")):
        return [Cue("unindexed", f"uses other than calls (imports, values, exports) are not indexed for this file's "
                                 f"language, so whether it runs indirectly cannot be checked")]
    if leaf.startswith("__") and leaf.endswith("__") and leaf != "__init__":
        hint = PROTOCOL_HINTS.get(leaf, "the matching operator or builtin")
        cues.append(Cue("protocol", f"`{leaf}` is a protocol method: Python calls it itself ({hint})"))
    refs = references_to(builder, qname, include_tests=True)
    for r in refs:
        f = _rel(r["file"], root) if r["file"] else ""
        line = r["lines"][0] if r["lines"] else None
        where = f"{f}:{line}" if f and line else f
        if "value" in r["kinds"]:
            src = "module level" if r["is_module"] else f"`{r['source']}`"
            cues.append(Cue("value", f"passed or stored as a value in {src} (e.g. `partial(...)`, a registration "
                                     f"call, a dispatch table): it runs wherever that value is called", where))
            break
    for r in refs:
        if "decorator" in r["kinds"] and not r["is_module"]:
            f = _rel(r["file"], root) if r["file"] else ""
            line = r["lines"][0] if r["lines"] else None
            cues.append(Cue("decorator_use", f"used as a decorator on `{r['source']}`: it runs when that definition "
                                             f"is created (at import)", f"{f}:{line}" if line else f))
            break
    for line, text in _decorators(builder, qname):
        head = text.lstrip("@").split("(", 1)[0].strip().rsplit(".", 1)[-1]
        if head and head not in DECORATOR_BUILTINS:
            cues.append(Cue("decorated", f"decorated with `{text[:80]}`: the decorator may register it or call it",
                            f"{_rel(s.file, root)}:{line}"))
            break
    w = getattr(builder, "_prism_wiring", None)            # only when the wiring graph is already built
    if w is not None:
        try:
            regs = w.registrations_of(qname)
        except Exception:  # noqa: BLE001 - no wiring answer: no cue from it
            regs = []
        if regs:
            r0 = regs[0]
            cues.append(Cue("registered", f"registered through `{r0.src.split(':', 1)[-1]}`", f"{r0.file}:{r0.line}"))
    for r in refs:
        f = _rel(r["file"], root) if r["file"] else ""
        if "export" in r["kinds"] or ("import" in r["kinds"] and os.path.basename(f) == "__init__.py"):
            line = r["lines"][0] if r["lines"] else None
            cues.append(Cue("exported", "part of its package's public names (re-exported or in `__all__`): code "
                                        "outside the repository may call it", f"{f}:{line}" if line else f))
            break
    for prefix, suffix, path, line, text in dynamic_name_patterns(builder):
        if _fits(leaf, prefix, suffix):
            cues.append(Cue("dynamic_name", f"its name fits a dynamic lookup `{text.strip()[:90]}`",
                            f"{_rel(path, root)}:{line}"))
            break
    return cues[:limit]


def no_static_path_lines(cues: list[Cue], indent: str = "  ") -> list[str]:
    """The note for a definition with 0 static callers: the cues, or that none was found."""
    if not cues:
        return [f"{indent}No static caller, and no indirect use found either (no value use, decorator, export, protocol "
                f"name or dynamic-name match): likely unused - unless reached by a lookup with a fully computed name "
                f"(`getattr(obj, name)`, a framework proxy), which no static cue shows."]
    if all(c.kind == "unindexed" for c in cues):
        return [f"{indent}No static caller; PRISM cannot tell whether it runs indirectly: {cues[0].text}."]
    out = [f"{indent}No static caller, but it may run indirectly:"]
    out += [f"{indent}- {c.text}" + (f" ({c.where})" if c.where else "") for c in cues]
    return out
