"""R3's shared tools, identical in both versions (pre-registration, "The loop and its parity"):
`read_file`, `list_dir`, `grep`, `edit_file`, `run_tests`, `done`.

    env = make_env(clone, rev, workdir, cache)     # the JS/TS (`jsbuild.Env`) or Python (`pybuild.PyEnv`) builder
    env.setup()
    tools = SharedTools(workdir, env, visible_tests, tokenizer_path)
    text = tools.call("read_file", path="src/a.py", start=1, end=80)

- **The disk tools** (`read_file`, `list_dir`, `grep`) read the working tree as it is now, and are never gated
  (amendment R3-5).
- **`edit_file`** replaces one exact, unique span in a file, or creates a new file when `old` is empty and the file
  does not exist. It never runs code.
- **`run_tests`** runs the given test files (default: the task's visible tests) through the revision's builder. It
  reports per-file counts and the failing tests' names and output. It never reveals hidden tests: they are not in the
  working tree during the run, and are added only for scoring.
- **`done`** ends the run.

Every output is cut at the per-call cap: 4,000 Qwen2.5 tokens, the same cap as the index-backed tools.
"""
from __future__ import annotations

import os
import re
import subprocess

CAP_TOKENS = 4000
GREP_MAX_LINES = 200
FAIL_TAIL_CHARS = 1500
TIMEOUT_TAIL_CHARS = 300     # R4: the progress line shown after a timeout report (the stack and test name carry the detail)


def language_of(workdir: str) -> str:
    if os.path.exists(os.path.join(workdir, "package.json")) and not os.path.exists(os.path.join(workdir, "pyproject.toml")):
        return "js"
    if os.path.exists(os.path.join(workdir, "pyproject.toml")) or os.path.exists(os.path.join(workdir, "setup.py")):
        return "python"
    return "js" if os.path.exists(os.path.join(workdir, "package.json")) else "python"


def make_env(clone: str, rev: str, workdir: str, cache: str):
    """The builder for this repository's language, with the shared interface: setup(), test_files(), run_test()."""
    if language_of(workdir) == "js":
        from harness.experiments.r3.jsbuild import Env
        return Env(clone, rev, workdir, cache)
    from harness.experiments.r3.pybuild import PyEnv
    return PyEnv(clone, rev, workdir, cache)


class ToolCallError(Exception):
    pass


def occurrences(text: str, span: str) -> int:
    """How many places `span` starts in `text`, overlapping ones included (`str.count` skips them, so a span that
    occurs twice, overlapping, would pass as unique and the first place would be edited)."""
    n, i = 0, text.find(span)
    while i != -1:
        n += 1
        i = text.find(span, i + 1)
    return n


READ_MARGIN_TOKENS = 120     # room for read_file's header and its cut note (R4-SANITY-3)
CLOSEST_MAX_LINES = 15


def match_lines(text: str, span: str) -> list[int]:
    """1-based line numbers where `span` starts in `text` (overlapping matches included)."""
    out, i = [], text.find(span)
    while i != -1:
        out.append(text.count("\n", 0, i) + 1)
        i = text.find(span, i + 1)
    return out


def expected_lines(expected: str, count: int) -> list[str]:
    """R5: `edit_lines`' `expected` as lines: its text split at newlines, a single trailing newline optional (two
    blank lines may be sent as "\n" or "\n\n"); the reading with `count` lines wins."""
    readings = [expected.split("\n")]
    if expected.endswith("\n"):
        readings.append(expected[:-1].split("\n"))
    return next((r for r in readings if len(r) == count), readings[-1])


def replacement_lines(new: str) -> list[str]:
    """R5: `edit_lines`' `new` as lines ("" removes the lines; one trailing newline is not an extra line)."""
    if new == "":
        return []
    return new.removesuffix("\n").split("\n")


def closest_lines(text: str, old: str) -> str:
    """R4-SANITY-3: the file's lines closest to `old` (by its first non-blank line), numbered as read_file shows them."""
    import difflib
    want = [ln for ln in old.splitlines() if ln.strip()]
    lines = text.splitlines()
    if not want or not lines:
        return "Read the file to see its current text."
    key = want[0].strip()
    scores = [(difflib.SequenceMatcher(None, key, ln.strip()).ratio(), i) for i, ln in enumerate(lines)]
    best, at = max(scores)
    if best < 0.5:
        return f"No line in the file is close to its first line ({key[:80]!r}); read the file to see its current text."
    n = min(CLOSEST_MAX_LINES, max(len(old.splitlines()), 1) + 1)
    lo, hi = at, min(len(lines), at + n)
    shown = "\n".join(f"{i + 1}\t{lines[i]}" for i in range(lo, hi))
    return (f"The closest lines in the file, from line {at + 1} (each line is its number, a tab, then the text; copy "
            f"the text only):\n{shown}")


def whitespace_matches(text: str, old: str) -> list[int]:
    """1-based line numbers where `old` matches `text` line by line once leading and trailing whitespace is ignored.

    The first line of `old` may end a file line and the last may begin one, as an exact span may.
    """
    want = [ln.strip() for ln in old.strip("\n").split("\n")]
    if not any(want):
        return []
    have = [ln.strip() for ln in text.split("\n")]
    k, hits = len(want), []
    for i in range(len(have) - k + 1):
        win = have[i:i + k]
        if k == 1:
            ok = want[0] in win[0]
        else:
            ok = (win[0].endswith(want[0]) and win[-1].startswith(want[-1]) and win[1:-1] == want[1:-1])
        if ok:
            hits.append(i + 1)
    return hits


def whitespace_fix(text: str, old: str, new: str) -> dict | None:
    """The breadth study's edit-fix rule (rule v2 of `r4/phase3b_edit_replay.py`, validated offline on Phase 3b's
    refused edits: 169 intended, 0 unintended, 0 parse breaks). For an `old` that is not found exactly:
    - it applies only when `old` and `new` are each one line (one trailing newline aside) and `old`, with its leading
      whitespace removed, equals exactly one whole file line with that line's leading whitespace removed;
    - that line is replaced by `new` with `new`'s leading whitespace replaced by the file line's own; an empty `new`
      deletes the line (and its newline, if `old` ended with one).
    Returns {"line": N, "text": the new file text, "deleted": bool}, or None when the rule does not apply (several
    matching lines, part of a line, other differences, or several lines): the edit is then refused as before."""
    o, o_nl = (old[:-1], True) if old.endswith("\n") else (old, False)
    n, n_nl = (new[:-1], True) if new.endswith("\n") else (new, False)
    if "\n" in o or "\n" in n or not o.strip():
        return None
    lines = text.split("\n")
    hits = [i for i, ln in enumerate(lines) if ln.lstrip() == o.lstrip()]
    if len(hits) != 1:
        return None
    i = hits[0]
    indent = lines[i][:len(lines[i]) - len(lines[i].lstrip())]
    start = sum(len(ln) + 1 for ln in lines[:i])
    span = len(lines[i]) + (1 if o_nl and i < len(lines) - 1 else 0)
    repl = (indent + n.lstrip() if n.strip() else "") + ("\n" if o_nl and n_nl else "")
    return {"line": i + 1, "text": text[:start] + repl + text[start + span:], "deleted": not n.strip()}


class SharedTools:
    NAMES = ("read_file", "list_dir", "grep", "edit_file", "run_tests", "done", "edit_lines")

    def __init__(self, workdir: str, env, visible_tests: list[str], tokenizer_path: str | None = None,
                 explicit: bool = False, expected: dict[str, list[str]] | None = None, feedback: bool = False,
                 guards: bool = False, edit_fix: bool = False, edit_feedback: bool = False, line_edit: bool = False):
        """`explicit`: amendment R4-SANITY-3's tool messages (a cut read says so and where to continue; edit errors show
        the closest lines, the duplicates' lines, and what an empty `old` means). Off for R3a and sanity runs 1-2."""
        self.work, self.env, self.visible = os.path.abspath(workdir), env, list(visible_tests)
        self.explicit = explicit
        # Phase 2 C1-C2 (`r3/feedback.py`; every arm): edit_file warns when an edit leaves a file that does not parse
        # (the edit is applied), and run_tests shows the first real error of a failing run. Off for earlier runs.
        self.feedback = feedback
        # POC 2 guards (every arm): `edit_file(occurrence=k)` replaces the k-th of several identical spans (the Phase 3
        # POC's pydantic runs could not edit one of several identical blocks). Off for every earlier run.
        self.guards = guards
        # The breadth study (every arm alike): a one-line edit whose `old` matches one file line apart from its leading
        # whitespace is applied with the file's own indentation (`whitespace_fix`). Off for every earlier run.
        self.edit_fix = edit_fix
        self.edit_fixes = 0
        # R5 (harness version 2, every arm): a refused edit says why (`_not_found`), and `edit_lines` replaces lines a-b
        # given their expected current text. The harness never chooses a change: both act only on the agent's own
        # request, with the agent's own text. `_versions` keeps each file's texts seen in this run (stale detection).
        self.edit_feedback, self.line_edit = edit_feedback, line_edit
        self._versions: dict[str, list[str]] = {}
        # R4-SANITY-4 (bug 3): the tests each visible file ran at the start (delete: visible_start_pass; feature: the
        # listed tests), and the most each file has reported in this run, so that tests which stop running are named
        self.expected = expected or {}
        self._seen: dict[str, int] = {}
        self.last_results: dict[str, dict] = {}   # R4-SANITY-4 ledger: each file's latest run_tests result
        self.done_summary = None
        self._tok = None
        if tokenizer_path:
            from tokenizers import Tokenizer
            self._tok = Tokenizer.from_file(tokenizer_path)

    # ------------------------------------------------------------------ dispatch
    def call(self, tool: str, **args) -> str:
        if tool not in self.NAMES or (tool == "edit_lines" and not self.line_edit):
            return f"error: unknown tool {tool!r}"
        try:
            return self._cap(getattr(self, "_" + tool)(**args))
        except ToolCallError as exc:
            return f"error: {exc}"
        except TypeError as exc:
            return f"error: bad arguments for {tool}: {exc}"

    def _path(self, rel: str) -> str:
        path = os.path.realpath(os.path.join(self.work, rel))
        if not (path == self.work or path.startswith(self.work + os.sep)):
            raise ToolCallError(f"{rel!r} is outside the repository")
        if os.sep + ".git" + os.sep in path + os.sep or os.sep + ".r3-" in path:
            raise ToolCallError(f"{rel!r} is not part of the project")
        return path

    def _cap(self, text: str) -> str:
        if self._tok is None:
            return text
        ids = self._tok.encode(text).ids
        if len(ids) <= CAP_TOKENS:
            return text
        marker = f"\n... [cut at {CAP_TOKENS:,} tokens]"
        return self._tok.decode(ids[:CAP_TOKENS - len(self._tok.encode(marker).ids)]) + marker

    # ------------------------------------------------------------------ the tools
    def _read_file(self, path: str, start: int = 1, end: int | None = None) -> str:
        p = self._path(path)
        if not os.path.isfile(p):
            raise ToolCallError(f"no file {path!r}")
        with open(p, "rb") as fh:
            lines = fh.read().decode("utf8", "replace").splitlines()
        start = max(1, int(start))
        end = len(lines) if end is None else min(len(lines), int(end))
        if self.explicit and self._tok is not None:
            # R4-SANITY-3: show only the lines that fit under the cap, and say so (the cap would otherwise cut the
            # text silently under a header that claims every line)
            budget, used, last = CAP_TOKENS - READ_MARGIN_TOKENS, 0, start - 1
            for i in range(start, end + 1):
                used += len(self._tok.encode(f"{i}\t{lines[i - 1]}\n").ids)
                if used > budget:
                    break
                last = i
            if last < end:
                body = "\n".join(f"{i}\t{lines[i - 1]}" for i in range(start, last + 1))
                note = (f"lines {start}-{last} of {len(lines)} shown (cut at {CAP_TOKENS:,} tokens); continue with "
                        f"start={last + 1}")
                return f"{path} ({note})\n{body}\n... [{note}]"
        # The number and the line are separated by one tab: indentation is spaces, so the prefix cannot be read as
        # part of it (the qwen notice check, 2026-11-06: a space gutter was copied into `edit_file`'s `old` text).
        body = "\n".join(f"{i}\t{lines[i - 1]}" for i in range(start, end + 1))
        return f"{path} (lines {start}-{end} of {len(lines)})\n{body}"

    def _list_dir(self, path: str = ".") -> str:
        p = self._path(path)
        if not os.path.isdir(p):
            raise ToolCallError(f"no directory {path!r}")
        out = []
        for name in sorted(os.listdir(p)):
            if name in (".git", "node_modules") or name.startswith(".r3-"):
                continue
            out.append(name + ("/" if os.path.isdir(os.path.join(p, name)) else ""))
        return f"{path}:\n" + "\n".join(out)

    def _grep(self, pattern: str, path: str = ".") -> str:
        p = self._path(path)
        rel = os.path.relpath(p, self.work)
        r = subprocess.run(["git", "-C", self.work, "grep", "-n", "-I", "-E", "--untracked", "-e", pattern, "--",
                            rel if rel != "." else ":/", ":!node_modules"], capture_output=True, text=True,
                           errors="replace")
        if r.returncode not in (0, 1):
            raise ToolCallError(f"bad pattern: {r.stderr.strip()[:200]}")
        lines = [ln[:300] for ln in r.stdout.splitlines() if "/.r3-" not in ln and not ln.startswith(".r3-")]
        if not lines:
            return f"no matches for {pattern!r}"
        more = f"\n... ({len(lines) - GREP_MAX_LINES} more lines)" if len(lines) > GREP_MAX_LINES else ""
        return "\n".join(lines[:GREP_MAX_LINES]) + more

    def _edit_file(self, path: str, old: str, new: str, occurrence: int | None = None) -> str:
        if occurrence is not None and not self.guards:
            raise TypeError("_edit_file() got an unexpected keyword argument 'occurrence'")
        p = self._path(path)
        if old == "":
            if os.path.exists(p):
                if self.explicit:
                    raise ToolCallError(
                        f"{path} already exists, so `old` cannot be empty: an empty `old` only creates a new file. To "
                        f"change this file, read the lines you want to change, then give them exactly in `old` (without "
                        f"the line numbers read_file shows) and their replacement in `new`")
                raise ToolCallError(f"{path} exists: give the exact text to replace")
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf8") as fh:
                fh.write(new)
            return f"created {path} ({new.count(chr(10)) + 1} lines)" + self._edit_warning(path, None, new)
        if not os.path.isfile(p):
            raise ToolCallError(f"no file {path!r}")
        with open(p, encoding="utf8", errors="replace") as fh:
            text = fh.read()
        self._seen_version(path, text)
        n = occurrences(text, old)
        if n == 0 and self.edit_fix:
            fix = whitespace_fix(text, old, new)
            if fix is not None:
                with open(p, "w", encoding="utf8") as fh:
                    fh.write(fix["text"])
                self.edit_fixes += 1
                self._seen_version(path, fix["text"])
                what = "removed it" if fix["deleted"] else "kept the file's own indentation for `new`"
                return (f"edited {path} at line {fix['line']}: replaced 1 lines with {0 if fix['deleted'] else 1}. "
                        f"Your `old` matched line {fix['line']} except for its leading whitespace, so the edit "
                        f"{what}." + self._edit_warning(path, text, fix["text"]))
        if n == 0:
            near = whitespace_matches(text, old)
            if len(near) == 1 and self.explicit:
                # R4-SANITY-4 (bug 1): show the file's own lines, so the indentation can be copied, not guessed
                lines = text.splitlines()
                n_old = max(1, len(old.rstrip("\n").split("\n")))
                lo, hi = near[0] - 1, min(len(lines), near[0] - 1 + min(n_old, CLOSEST_MAX_LINES))
                shown = "\n".join(f"{i + 1}\t{lines[i]}" for i in range(lo, hi))
                raise ToolCallError(
                    f"the text to replace was not found in {path}: it matches once apart from whitespace (indentation), "
                    f"at line {near[0]}. These are the file's lines there (each is its number, a tab, then the text; "
                    f"copy the text exactly, with its spaces):\n{shown}")
            if len(near) == 1:
                raise ToolCallError(
                    f"the text to replace was not found in {path}, but it matches once apart from whitespace, at line "
                    f"{near[0]}. Copy the indentation exactly; the line-number prefix that read_file shows (the number "
                    f"and a tab) is not part of the file")
            if self.edit_feedback:                       # R5 (version 2): why it was not found
                raise ToolCallError(self._not_found(path, text, old))
            if self.explicit:
                raise ToolCallError(f"the text to replace was not found in {path}. " + closest_lines(text, old))
            raise ToolCallError(f"the text to replace was not found in {path}")
        at_i = text.index(old)
        if occurrence is not None:
            try:
                k = int(occurrence)
            except (TypeError, ValueError):
                raise ToolCallError(f"`occurrence` must be a number from 1 to {n}")
            if not 1 <= k <= n:
                raise ToolCallError(f"the text to replace occurs {n} time{'s' if n > 1 else ''} in {path}; "
                                    f"`occurrence` must be 1{f' to {n}' if n > 1 else ''}")
            starts = [at_i]
            while len(starts) < n:
                starts.append(text.find(old, starts[-1] + 1))
            if any(b - a < len(old) for a, b in zip(starts, starts[1:])):
                raise ToolCallError(f"the text to replace occurs {n} times in {path}, and some of them overlap; give a "
                                    f"longer span instead of `occurrence`")
            at_i = starts[k - 1]
        if n > 1 and occurrence is None:
            if self.guards:
                at = match_lines(text, old)
                raise ToolCallError(f"the text to replace occurs {n} times in {path}, at lines "
                                    f"{', '.join(map(str, at[:20]))}. Include a line before or after it to pick one, "
                                    f"or give `occurrence` (1 = the first)")
            if self.explicit:
                at = match_lines(text, old)
                raise ToolCallError(f"the text to replace occurs {n} times in {path}, at lines "
                                    f"{', '.join(map(str, at[:20]))}. Include a line before or after it to pick one")
            raise ToolCallError(f"the text to replace occurs {n} times in {path}; give a longer, unique span")
        after = text[:at_i] + new + text[at_i + len(old):]
        with open(p, "w", encoding="utf8") as fh:
            fh.write(after)
        self._seen_version(path, after)
        line = text[:at_i].count("\n") + 1
        return (f"edited {path} at line {line}: replaced {old.count(chr(10)) + 1} lines with {new.count(chr(10)) + 1}"
                + self._edit_warning(path, text, after))

    # ------------------------------------------------------------------ R5 (harness version 2)
    def _seen_version(self, path: str, text: str) -> None:
        if not self.edit_feedback and not self.line_edit:
            return
        vs = self._versions.setdefault(path, [])
        if not vs or vs[-1] != text:
            vs.append(text)

    def _not_found(self, path: str, text: str, old: str) -> str:
        """Why `old` is not in the file, most specific first: stale (it was there earlier in this run), its lines exist
        but not together, or where it first differs from the best-matching span. Always ends with the file's own lines."""
        lines = text.splitlines()
        earlier = [v for v in self._versions.get(path, [])[:-1] if old in v]
        if earlier:
            return (f"the text to replace was not found in {path} [stale]: it was in this file earlier in this run, "
                    f"before a later edit changed it; the file's current text differs. "
                    + closest_lines(text, old))
        want = [ln for ln in old.splitlines()]
        stripped = {ln.strip() for ln in lines}
        nonblank = [ln.strip() for ln in want if ln.strip()]
        if len(nonblank) > 1 and all(ln in stripped for ln in nonblank):
            return (f"the text to replace was not found in {path} [not contiguous]: each of its lines is in the file, "
                    f"but not together in this order (as one block). " + closest_lines(text, old))
        best = (0, 0)                                   # (lines of `old` matched in order, file index of the first)
        for i, ln in enumerate(lines):
            if want and ln == want[0]:
                k = 0
                while k < len(want) and i + k < len(lines) and lines[i + k] == want[k]:
                    k += 1
                best = max(best, (k, -i))
        k, i = best[0], -best[1]
        if k and k < len(want) and i + k < len(lines):
            a, b = lines[i + k], want[k]
            c = next((j for j in range(min(len(a), len(b))) if a[j] != b[j]), min(len(a), len(b)))
            return (f"the text to replace was not found in {path} [differs]: its first {k} line(s) match lines "
                    f"{i + 1}-{i + k}, then its line {k + 1} differs from line {i + k + 1} at character {c + 1}: the "
                    f"file has {a[max(0, c - 20):c + 40]!r}, your `old` has {b[max(0, c - 20):c + 40]!r}.")
        if k and i + k >= len(lines):
            return (f"the text to replace was not found in {path} [differs]: its first {k} line(s) match the file's "
                    f"last lines, but `old` continues past the end of the file.")
        return f"the text to replace was not found in {path} [differs]. " + closest_lines(text, old)

    def _edit_lines(self, path: str, start: int, end: int, expected: str, new: str) -> str:
        """R5 (version 2): replace lines `start`-`end` (1-based, inclusive) with `new`, only if they still read exactly
        `expected`. A mismatch changes nothing: it says where the expected text is now (if it is there exactly once)
        or how the lines differ. `new = ""` removes the lines."""
        try:
            start, end = int(start), int(end)
        except (TypeError, ValueError):
            raise ToolCallError("`start` and `end` must be line numbers")
        p = self._path(path)
        if not os.path.isfile(p):
            raise ToolCallError(f"no file {path!r}")
        with open(p, encoding="utf8", errors="replace") as fh:
            text = fh.read()
        self._seen_version(path, text)
        lines = text.split("\n")
        trailing = text.endswith("\n")
        body = lines[:-1] if trailing else lines
        if not 1 <= start <= end <= len(body):
            raise ToolCallError(f"lines {start}-{end} are not in {path}, which has {len(body)} lines")
        want = expected_lines(expected, end - start + 1)
        have = [ln.rstrip("\r") for ln in body[start - 1:end]]
        if have != [w.rstrip("\r") for w in want]:
            n = len(want)
            at = [i + 1 for i in range(len(body) - n + 1) if [x.rstrip("\r") for x in body[i:i + n]] == want]
            if len(at) == 1:
                raise ToolCallError(
                    f"not changed [stale]: lines {start}-{end} of {path} no longer read `expected`; that text is now at "
                    f"lines {at[0]}-{at[0] + n - 1} (the file changed since you read it). Send the edit again with those "
                    f"lines.")
            shown = "\n".join(f"{i}\t{body[i - 1]}" for i in range(start, min(end, start + CLOSEST_MAX_LINES - 1) + 1))
            diff = next((j for j in range(min(len(have), len(want))) if have[j] != want[j]), min(len(have), len(want)))
            where = (f"they first differ at line {start + diff}" if diff < max(len(have), len(want))
                     else "the number of lines differs")
            more = f"; `expected` occurs {len(at)} times in the file" if len(at) > 1 else ""
            raise ToolCallError(f"not changed [mismatch]: lines {start}-{end} of {path} do not read `expected` "
                                f"({where}{more}). These are the file's lines there (each is its number, a tab, then "
                                f"the text):\n{shown}")
        repl = replacement_lines(new)
        out_lines = body[:start - 1] + repl + body[end:]
        after = "\n".join(out_lines) + ("\n" if trailing else "")
        with open(p, "w", encoding="utf8") as fh:
            fh.write(after)
        self._seen_version(path, after)
        return (f"edited {path} at line {start}: replaced {end - start + 1} lines with {len(repl)}"
                + self._edit_warning(path, text, after))

    def _edit_warning(self, path: str, before: str | None, after: str) -> str:
        if not self.feedback:
            return ""
        from harness.experiments.r3.feedback import edit_warning
        return edit_warning(path, before, after)

    def _first_error(self, r: dict) -> str:
        """Phase 2 C2: the run's first real error, when the output's tail does not already show it."""
        if not self.feedback:
            return ""
        from harness.experiments.r3.feedback import first_error
        fe = first_error(r.get("text") or r.get("tail") or "", self.work)
        if not fe or fe.splitlines()[-1].strip() in (r.get("tail") or "")[-FAIL_TAIL_CHARS:]:
            return ""
        return "\nfirst error in the output:\n" + fe

    def _run_tests(self, files: list[str] | None = None) -> str:
        files = list(files) if files else list(self.visible)
        if not files:
            raise ToolCallError("no test files given, and the task has no visible tests")
        out = []
        ensure = getattr(self.env, "ensure_current_build", None)
        if ensure is not None:
            try:
                ensure()      # tests that use built output see the agent's edits
            except Exception as exc:
                return f"the build failed, so the tests were not run:\n{str(exc)[-FAIL_TAIL_CHARS:]}"
        for rel in files:
            self._path(rel)
            if not os.path.isfile(os.path.join(self.work, rel)):
                out.append(f"{rel}: no such test file")
                continue
            r = self.env.run_test(rel)
            self.last_results[rel] = r
            if not r.get("parsed") and r.get("timeout"):
                # R4 (harness version 2): which test was running when the run was stopped, and where it was
                out.append(f"{rel}: the test run produced no results (exit {r.get('rc')}): it was stopped after "
                           f"{r['timeout']}s" + (f" while running `{r['running_test']}`" if r.get("running_test")
                                                  else " (the running test could not be determined)")
                           + (f"\nwhere that test was (innermost last):\n{r['stack']}" if r.get("stack") else
                              "\n(no stack was captured)")
                           + f"\n{r.get('tail', '')[-TIMEOUT_TAIL_CHARS:]}")
                continue
            if not r.get("parsed"):
                out.append(f"{rel}: the test run produced no results (exit {r.get('rc')})" + self._first_error(r)
                           + f"\n{r.get('tail', '')[-FAIL_TAIL_CHARS:]}")
                continue
            failing = [t for t, s in (r.get("tests") or {}).items() if s == "failed"]
            line = f"{rel}: {r['passed']} passed, {r['failed']} failed, {r['skipped']} skipped"
            if self.explicit:
                line += self._vanished(rel, r)
            if failing:
                line += "\nfailing:\n" + "\n".join(f"- {t}" for t in failing[:30])
                line += self._first_error(r)
                line += "\n" + re.sub(r"\x1b\[[0-9;]*m", "", r.get("tail", ""))[-FAIL_TAIL_CHARS:]
            out.append(line)
        return "\n\n".join(out)

    def _vanished(self, rel: str, r: dict) -> str:
        """R4-SANITY-4 (bug 3): a warning when tests that ran before did not run now."""
        from harness.experiments.r3.runner import id_status
        tests = r.get("tests") or {}
        gone = [t for t in self.expected.get(rel, []) if id_status(tests, t, self.work) == "missing"]
        n_now = len(tests)
        prev = self._seen.get(rel)
        self._seen[rel] = max(prev or 0, n_now)
        out = ""
        if gone:
            out += (f"\nwarning: {len(gone)} tests in this file that ran at the start did not run now (e.g. "
                    f"{', '.join(gone[:3])}). The file, or code it imports, may fail to load or compile; a test that "
                    f"did not run is not a pass")
        elif prev is not None and n_now < prev:
            out += (f"\nwarning: this file reported {prev} tests earlier in this task and {n_now} now. The file, or "
                    f"code it imports, may fail to load or compile")
        return out

    def _done(self, summary: str = "") -> str:
        self.done_summary = summary or "(no summary)"
        return "done"
