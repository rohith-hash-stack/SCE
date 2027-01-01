"""R7 compatibility: resolve a pre-R7 (index schema <= 12) name of a member of a Python nested class.

Before R7 a method `m` of `class Inner` nested in `class Outer` (module `pkg.mod`) was registered as `pkg.mod.Inner.m`
(the nearest class only), and the nested class itself as the "method" `pkg.mod.Outer.Inner`. From R7 on its members
are `pkg.mod.Outer.Inner.m` (`docs/R1_R7_IMPLEMENTATION.md`, "Nested-class identity and migration"). Names recorded
before R7 (historical task files, ground truth, reports) are never rewritten; this maps such a name to the current
one when exactly one current symbol has that legacy form. It is only consulted after an exact lookup failed, so a
name that exists today always wins.
"""
from __future__ import annotations


def legacy_form(symbol) -> str | None:
    """The pre-R7 name of a symbol whose enclosing class is itself nested in a class (`pkg.mod.Inner.m`), or None."""
    encl = getattr(symbol, "enclosing_class", None)
    module = getattr(symbol, "module", None) or ""
    if not encl or not module or not encl.startswith(module + "."):
        return None
    path = encl[len(module) + 1:]
    if "." not in path:
        return None                                   # not nested: the name did not change
    leaf = symbol.qualified_name.rsplit(".", 1)[-1]
    return f"{module}.{path.rsplit('.', 1)[-1]}.{leaf}"


def resolve_legacy(symbol_table, name: str) -> str | None:
    """The current name for a pre-R7 nested-class member name, if exactly one symbol has it; else None."""
    if not name or symbol_table.get(name) is not None:
        return None
    hits = [s.qualified_name for s in symbol_table if legacy_form(s) == name]
    return hits[0] if len(hits) == 1 else None
