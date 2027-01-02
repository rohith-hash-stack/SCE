"""`edit_file` with one more deterministic tolerance (Track B, branch `track-b/edit-file-fix`; NO_ANCHOR_DESIGN.md
§16.28). Off by default: `phase_b.run(edit_file_tolerant=True)` builds `TolerantTools` instead of `SharedTools`, for
every arm alike. `harness/experiments/r3` is frozen, so this subclasses `SharedTools` instead of changing it.

**What the sweep's failures justify** (replay of all 5,085 `.py` `edit_file` calls of the 432 runs on their start
trees; 99.7 % of outcomes reproduced): nearly all rejected calls are wrong or stale text, several matches, or lines
that are not together, none of which a deterministic rule can fix safely. One small class can be: a **multi-line**
`old` whose every line equals a whole file line once its indentation is shifted by one constant amount (and trailing
whitespace ignored) - the agent re-typed a block at the wrong depth. 20 rejected calls (11 BASE_IDE, 9 PRISM_GW_U).
One-line indentation slips are already handled by `edit_fix` (`shared_tools.whitespace_fix`).

**The rule** (`indent_shift_fix`), tried only after `SharedTools` rejected the call as not found:
- `old` has at least 2 lines; `occurrence` was not given; `old` is not empty;
- it matches exactly **one** window of whole file lines, line for line, after stripping each line's whitespace;
  blank lines match blank lines;
- every non-blank pair has the same indentation difference `d` (spaces only: a tab in either indentation refuses);
- `new` is shifted by the same `d` line by line (a line that would need more spaces removed than it has refuses);
- `old` and `new` end with a newline alike (else the line structure would change: refuses);
- on a `.py` file that parses, the result must still parse (`TolerantTools`). In the replay, 5 of 24 candidate
  calls (all BASE_IDE deletions with an empty `new`) failed this and are refused: an exact match of the same `old`
  would have broken the file too.
Anything else is rejected exactly as before, with `SharedTools`'s own message.
"""
from __future__ import annotations

import ast

from harness.experiments.r3.shared_tools import SharedTools, ToolCallError


def _parses(text: str) -> bool:
    try:
        ast.parse(text)
        return True
    except (SyntaxError, ValueError, RecursionError):
        return False


def _lead(s: str) -> str:
    return s[:len(s) - len(s.lstrip(" \t"))]


def indent_shift_fix(text: str, old: str, new: str) -> dict | None:
    """`{"line", "lines", "shift", "text"}` for the one whole-line window `old` matches up to a constant indentation
    shift, with `new` shifted alike; None when the rule does not apply."""
    if not old.strip() or old.endswith("\n") != new.endswith("\n") and new != "":
        return None
    o = old[:-1] if old.endswith("\n") else old
    n = new[:-1] if new.endswith("\n") else new
    ol = o.split("\n")
    if len(ol) < 2:
        return None
    fl = text.split("\n")
    want = [x.strip() for x in ol]
    hits = [i for i in range(len(fl) - len(ol) + 1) if all(fl[i + j].strip() == want[j] for j in range(len(ol)))]
    if len(hits) != 1:
        return None
    i = hits[0]
    shifts = set()
    for j, x in enumerate(ol):
        if not x.strip():
            continue
        a, b = _lead(fl[i + j]), _lead(x)
        if "\t" in a or "\t" in b:
            return None
        shifts.add(len(a) - len(b))
    if len(shifts) != 1:
        return None
    d = shifts.pop()
    out = []
    for x in (n.split("\n") if n != "" else []):
        if not x.strip():
            out.append("")
            continue
        lead = _lead(x)
        if "\t" in lead or (d < 0 and len(lead) < -d):
            return None
        out.append(" " * (len(lead) + d) + x.lstrip(" "))
    new_lines = fl[:i] + out + fl[i + len(ol):]
    return {"line": i + 1, "lines": len(ol), "shift": d, "text": "\n".join(new_lines), "new_lines": len(out)}


class TolerantTools(SharedTools):
    """`SharedTools` plus `indent_shift_fix` for a rejected multi-line `edit_file` (module doc)."""

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self.tolerant_fixes = 0

    def _edit_file(self, path: str, old: str, new: str, occurrence: int | None = None) -> str:
        try:
            return super()._edit_file(path, old, new, occurrence)
        except ToolCallError as exc:
            if occurrence is not None or old == "" or "was not found" not in str(exc):
                raise
            p = self._path(path)
            with open(p, encoding="utf8", errors="replace") as fh:
                text = fh.read()
            fix = indent_shift_fix(text, old, new)
            if fix is None or (path.endswith(".py") and _parses(text) and not _parses(fix["text"])):
                raise
            with open(p, "w", encoding="utf8") as fh:
                fh.write(fix["text"])
            self.tolerant_fixes += 1
            self._seen_version(path, fix["text"])
            d = fix["shift"]
            how = f"{abs(d)} space{'s' if abs(d) != 1 else ''} {'deeper' if d > 0 else 'shallower'}"
            return (f"edited {path} at line {fix['line']}: replaced {fix['lines']} lines with {fix['new_lines']}. "
                    f"Your `old` matched lines {fix['line']}-{fix['line'] + fix['lines'] - 1} except that the file's "
                    f"indentation is {how} throughout, so `new` was indented the same way."
                    + self._edit_warning(path, text, fix["text"]))
