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
Anything else is rejected with `SharedTools`'s own message, plus a bounded hint (`rejection_hint`, same switch):
- several matches or a bad `occurrence`: the match count, the valid `occurrence` values, and each match's line with a
  one-line preview (at most 8 listed);
- text not found (wrong, near, stale or non-adjacent): the closest block's line range and current text (at most 15
  lines) when it is at least 0.75 similar to `old`; otherwise a plain "no close block" statement. Never an edit.
Repeated calls: r3's loop runs a repeated call and then refuses it when its answer is byte-identical to an earlier
one (`r3/feedback.Repeats`). The hint is deterministic for a given file and call, so that detection is unchanged; no
"exact repeat" header is added, since one that appeared only on repeats would make the answers differ and delay the
refusal. Isolation: a hint reads only the file the call names, through `SharedTools._path` (inside the repository).
"""
from __future__ import annotations

import ast
import os

import difflib

from harness.experiments.r3.shared_tools import SharedTools, ToolCallError, match_lines, occurrences

#: Rejection hints (the same switch; `rejection_hint`): bounded, deterministic text appended to a rejected call's
#: own message. Deterministic for a given file text and call, so r3's repeat detector (which refuses a call whose
#: answer is byte-identical to an earlier one) keeps working.
HINT_MAX_MATCHES = 8          # several matches: at most this many listed, the rest counted
HINT_MAX_LINES = 15           # a near block: at most this many of its current lines shown
HINT_MAX_CHARS = 1500         # a hint never exceeds this
NEAR_THRESHOLD = 0.75         # a block is shown only when at least this similar to `old` (difflib ratio)
HINT_ANCHORS = 25             # candidate windows tried, by their first line's similarity
HINT_SCORE_LINES = 40         # at most this many lines of `old` (and of each window) are compared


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


def _preview(line: str, width: int = 90) -> str:
    t = line.strip()
    return t if len(t) <= width else t[:width - 3] + "..."


_TOK = __import__("re").compile(r"[A-Za-z_][A-Za-z0-9_]*|\S")


def _toks(s: str) -> set[str]:
    return set(_TOK.findall(s))


def closest_block(text: str, old: str) -> tuple[float, int, int] | None:
    """(similarity, first line, last line) of the file window most like `old` (as many lines), or None. Candidate
    windows start at the `HINT_ANCHORS` lines sharing the most tokens with `old`'s first non-blank line, or end at
    those sharing the most with its last one (a cheap set overlap); only those windows are scored with difflib."""
    fl = text.split("\n")
    ol = old.strip("\n").split("\n")
    nb = [x.strip() for x in ol if x.strip()]
    if not nb or not fl:
        return None
    k = len(ol)
    ft, lt = _toks(nb[0]), _toks(nb[-1])
    ftoks = [_toks(x) for x in fl]

    def overlap(a: set, b: set) -> float:
        return len(a & b) / len(a | b) if a or b else 0.0
    starts = sorted(range(len(fl)), key=lambda i: (-overlap(ft, ftoks[i]), i))[:HINT_ANCHORS]
    ends = sorted(range(len(fl)), key=lambda i: (-overlap(lt, ftoks[i]), i))[:HINT_ANCHORS]
    cands = sorted(set(starts) | {max(0, i - k + 1) for i in ends})
    m = min(k, HINT_SCORE_LINES)                         # long blocks: their first lines decide (bounded cost)
    want = "\n".join(x.strip() for x in ol[:m])
    best = None
    for i in cands:
        sm = difflib.SequenceMatcher(None, want, "\n".join(x.strip() for x in fl[i:i + m]), autojunk=False)
        if best is not None and sm.quick_ratio() <= best[0]:
            continue                                     # cannot beat the best so far
        r = sm.ratio()
        if best is None or r > best[0] + 1e-12:
            best = (r, i + 1, min(len(fl), i + k))
    return best


def rejection_hint(text: str | None, old: str, occurrence=None) -> str:
    """The bounded, actionable addition to a rejected `edit_file` (module doc): for several matches or a bad
    `occurrence`, every valid `occurrence` with its line and a one-line preview; for text not found, the closest
    block's lines and current text when it is at least `NEAR_THRESHOLD` similar, else a plain statement that no
    close block exists. Reads only `text` (the file the call named)."""
    if text is None or not old:
        return ""
    n = occurrences(text, old)
    lines = text.split("\n")
    if n >= 1:                                            # several matches, or an `occurrence` out of range
        at = match_lines(text, old)
        shown = "\n".join(f"  occurrence={j + 1}: line {ln}: {_preview(lines[ln - 1])}"
                          for j, ln in enumerate(at[:HINT_MAX_MATCHES]))
        more = f"\n  ... {len(at) - HINT_MAX_MATCHES} more" if len(at) > HINT_MAX_MATCHES else ""
        rng = "1" if n == 1 else f"1 to {n}"
        out = (f"hint: `old` occurs {n} time{'s' if n > 1 else ''}; valid `occurrence` values: {rng}"
               + (" (or leave it out)" if n == 1 else "") + f". Where:\n{shown}{more}")
        return out[:HINT_MAX_CHARS]
    best = closest_block(text, old)
    if best is None:
        return ""
    r, a, b = best
    if r < NEAR_THRESHOLD:
        return (f"hint: no block of the file is close to your `old` (best similarity {r:.2f}); it may not be in this "
                f"file, or the file changed. Re-read the definition you want (read_file) before editing it.")
    hi = min(b, a + HINT_MAX_LINES - 1)
    body = "\n".join(f"{i}\t{lines[i - 1]}" for i in range(a, hi + 1))
    more = f"\n... ({b - hi} more line(s) of that block)" if b > hi else ""
    out = (f"hint: the closest block is lines {a}-{b} (similarity {r:.2f}). Its current text (line number, tab, "
           f"text; copy the text only):\n{body}{more}")
    return out[:HINT_MAX_CHARS]


class TolerantTools(SharedTools):
    """`SharedTools` plus `indent_shift_fix` for a rejected multi-line `edit_file` (module doc)."""

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self.tolerant_fixes = 0

    def _edit_file(self, path: str, old: str, new: str, occurrence: int | None = None) -> str:
        try:
            return super()._edit_file(path, old, new, occurrence)
        except ToolCallError as exc:
            msg = str(exc)
            if old == "" or not ("was not found" in msg or "occurs" in msg or "`occurrence`" in msg):
                raise
            p = self._path(path)
            if not os.path.isfile(p):
                raise
            with open(p, encoding="utf8", errors="replace") as fh:
                text = fh.read()
            fix = None
            if occurrence is None and "was not found" in msg:
                fix = indent_shift_fix(text, old, new)
                if fix is not None and path.endswith(".py") and _parses(text) and not _parses(fix["text"]):
                    fix = None
            if fix is None:
                hint = rejection_hint(text, old, occurrence)
                if hint:
                    raise ToolCallError(msg + "\n" + hint) from None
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
