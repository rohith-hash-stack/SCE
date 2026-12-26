"""Editable snippets of reference places (the PRISM_GW_M arm: `prism_find_references`, `prism_read_code` and the
gateway's live worklist).

A place is shown as the whole statement that holds it, as the file holds it now (indentation kept), with line
numbers, and with how to target it uniquely with `edit_file`:
- the statement is the innermost simple statement containing the line; for a compound statement (`if`, `def`,
  `class`, `with`, ...) only its header (up to the line before its body); a decorator line is its decorator;
- the statement is cut at `max_lines` (the rest is said, not shown);
- when the statement's text occurs more than once in the file, `occurrence k of n` (the k `edit_file` takes); when
  only its first line repeats, a note to use the whole statement as `old`.
Pure functions over a file's text; a file that does not parse falls back to the line itself.
"""
from __future__ import annotations

import ast
import functools


def occurrences(text: str, span: str) -> list[int]:
    """Start offsets of `span` in `text`, overlapping ones included (as `edit_file` counts them)."""
    out, i = [], text.find(span)
    while i != -1 and span:
        out.append(i)
        i = text.find(span, i + 1)
    return out


@functools.lru_cache(maxsize=64)
def _spans(text: str) -> tuple[tuple[int, int, int], ...] | None:
    """(first line, last line, size) of every statement's editable span, or None if the text does not parse."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return None
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.stmt):
            continue
        lo, hi = node.lineno, getattr(node, "end_lineno", node.lineno) or node.lineno
        for dec in getattr(node, "decorator_list", ()) or ():
            out.append((dec.lineno, dec.end_lineno or dec.lineno, 0))
        body = getattr(node, "body", None)
        if isinstance(body, list) and body and isinstance(body[0], ast.AST):
            first = min([body[0].lineno] + [getattr(d, "lineno", body[0].lineno)
                                            for d in getattr(body[0], "decorator_list", ()) or ()])
            hi = max(lo, first - 1)
        out.append((lo, hi, hi - lo))
    return tuple(out)


def statement_span(text: str, line: int) -> tuple[int, int]:
    """The editable span (first, last line) of the statement holding `line`; the line itself when none is found."""
    spans = _spans(text)
    if not spans:
        return line, line
    best = None
    for lo, hi, size in spans:
        if lo <= line <= hi and (best is None or size < best[2]):
            best = (lo, hi, size)
    return (best[0], best[1]) if best else (line, line)


def snippet(text: str, line: int, max_lines: int = 4) -> dict:
    """The statement holding `line`: {lo, hi, lines: [(n, raw)], cut: int, hint: str}. `hint` is empty when the shown
    text is unique in the file."""
    src = text.splitlines()
    if not 0 < line <= len(src):
        return {"lo": line, "hi": line, "lines": [], "cut": 0, "hint": "(line no longer in the file)"}
    lo, hi = statement_span(text, line)
    shown_hi = min(hi, lo + max_lines - 1)
    lines = [(n, src[n - 1]) for n in range(lo, shown_hi + 1)]
    if line > shown_hi:                  # a long statement: its first line and the lines around the place itself
        a, b = max(lo + 1, line - 1), min(hi, line + 1)
        lines = [(lo, src[lo - 1])] + [(n, src[n - 1]) for n in range(a, b + 1)]
        shown_hi = b
    hint = ""
    if shown_hi == hi and len(lines) == hi - lo + 1:
        seg = "\n".join(src[lo - 1:hi])
        starts = occurrences(text, seg)
        here = sum(len(s) + 1 for s in src[:lo - 1])
        if len(starts) > 1 and here in starts:
            hint = f"this text occurs {len(starts)} times in the file; it is occurrence {starts.index(here) + 1}"
        elif len(starts) <= 1:
            first = src[lo - 1].strip()
            if first and len(occurrences(text, first)) > 1 and hi > lo:
                hint = "its first line alone repeats in the file: use the whole statement as `old`"
            elif first and len(occurrences(text, first)) > 1:
                hint = (f"this line occurs {len(occurrences(text, first))} times in the file; include the line before "
                        f"or after it as `old`")
    return {"lo": lo, "hi": hi, "lines": lines, "cut": (hi - lo + 1) - len(lines), "hint": hint}


def line_hint(text: str, line: int) -> str:
    """The unique-target hint for one line as the file holds it (indentation included), as `edit_file` counts it."""
    src = text.splitlines()
    if not 0 < line <= len(src) or not src[line - 1].strip():
        return ""
    raw = src[line - 1]
    starts = occurrences(text, raw)
    here = sum(len(x) + 1 for x in src[:line - 1])
    if len(starts) > 1 and here in starts:
        return f"this line occurs {len(starts)} times in the file; it is occurrence {starts.index(here) + 1}"
    return ""


def one_line(text: str, line: int, label: str = "", indent: str = "  ") -> str:
    """A place in one line: `line N [label]`, then the line as the file holds it in read_file's format (number, tab,
    text with its indentation), and the hint for exactly that line."""
    src = text.splitlines()
    raw = src[line - 1] if 0 < line <= len(src) else "(line no longer in the file)"
    hint = line_hint(text, line)
    return (f"{indent}line {line}" + (f" [{label}]" if label else "") + (f"  ({hint})" if hint else "")
            + f"\n{indent}  {line}\t{raw}")


def render(rel: str, snip: dict, label: str = "", indent: str = "  ", show_path: bool = True) -> list[str]:
    """Lines for one place: a header `path:lo-hi [label]` (`lines lo-hi` under a file heading), the numbered lines
    (read_file's format: number, tab, text), the cut and the hint."""
    span = f"{snip['lo']}" if snip["lo"] == snip["hi"] else f"{snip['lo']}-{snip['hi']}"
    head = (f"{indent}{rel}:{span}" if show_path else f"{indent}line{'s' if '-' in span else ''} {span}") + (
        f" [{label}]" if label else "") + (f"  ({snip['hint']})" if snip["hint"] else "")
    out = [head]
    prev = None
    for n, raw in snip["lines"]:
        if prev is not None and n != prev + 1:
            out.append(f"{indent}  …")
        out.append(f"{indent}  {n}\t{raw}")
        prev = n
    if snip["cut"]:
        out.append(f"{indent}  … (this statement has {snip['cut']} more line(s) not shown; "
                   f"prism_read_code(\"{rel}:{snip['lo']}\") shows it whole)")
    return out
