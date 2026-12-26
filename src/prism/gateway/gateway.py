"""PRISM's per-turn gateway (POC 2's PRISM_GW arm; `harness/experiments/r4/AMENDMENTS.md`, "Phase 3, POC 2").

The gateway sits between an agent and its tools. On every turn it sees the call the agent is about to make, and the
answer after it ran. It knows one thing the agent does not: PRISM's graph of the task's target, i.e. every place that
uses the definition the task names (the places `prism_find_references` lists) and every other use of the same name
(look-alikes: other objects' names). From that it does seven things, each logged as an *intervention*:

| type | when | what | blocking |
|---|---|---|---|
| `suggest_tool` | the first answer, and a search for the target's name before `prism_find_references` was asked | names the tool that lists every place | no |
| `search_augment` | a search whose hits include tracked lines | which hits are the target's places, which are look-alikes | no |
| `wrong_target` | a PRISM query about a look-alike of the target (same name, other object) | says it is not the task's target | no |
| `worklist` | after each applied edit to a Python file | the places that still use the old name; look-alikes changed | no |
| `stall` | 5 calls without an applied edit while places are pending, or a call the harness refused as a loop | the next pending places | no |
| `block_lookalike` | an edit that would change a look-alike's use of the name | not applied; says why | yes |
| `block_syntax` | an edit that would leave a Python file that parsed unparseable (e.g. a branch with no body); every task | not applied; says why | yes |
| `block_done` | `done` while places are pending or look-alikes changed | not accepted; lists them | yes |

Every block can be overridden: the same call sent again with `"confirm": true` is let through. The outcome of each
intervention is recorded:
- a block is **prevented** when the agent does not override it within the next `WINDOW` calls (or the run ends), and
  **ignored** when it does;
- guidance (`suggest_tool`, `worklist`, `stall`, `wrong_target`) is **followed** when the agent does what it points
  to within `WINDOW` calls (asks `prism_find_references` about the target; makes an edit that reduces the pending
  count), else **ignored**;
- `search_augment` is **ignored** if a look-alike it named is later changed, else **followed**.

At the end (`finish`) each intervention also records whether the places it named are correct in the final tree
(renamed / removed places, unchanged look-alikes): `places_ok`. Whether an intervention *contributed* to a solved
task is decided in the report, which knows the hidden tests' verdict (`rebaseline_report.gateway_effectiveness`).

How places are tracked: the gateway counts, on each tracked line, the uses of the name at the start (place lines:
every occurrence of the word; look-alike lines: the name's own tokens, never strings or comments). Each applied edit
maps the file's old lines to its new ones (`difflib`), so the counts follow the lines as they move. A place line is
**pending** while it still holds more occurrences than its look-alike uses; a look-alike line is **changed** when it
holds fewer name tokens than at the start, or was deleted.

**Which tasks:** by default (POC 2, Phase 3b), only a rename: the place tracking, the worklist, the look-alike blocks
and the `done` block apply to tasks whose prompt starts with "Rename". On any other task the gateway makes only the
syntax check, and records why in `error`.

**`families=True`** (the breadth study, `harness/experiments/r4/breadth/GATEWAY.md`) adds three task families, each
with its own places. Everything else (the interventions, their outcomes, the overrides, `finish`) is the same:

| family | prompt | a place | pending while |
|---|---|---|---|
| delete | "Remove ..." | as a rename: each line PRISM lists as a use of the target (its definition included); look-alikes counted, but neither an edit nor `done` is blocked over them (removing a target often rewrites the code around it) | a module-level target: the line still refers to it, by name resolution (its bare name in its own module; a name imported from its module; `<alias>.name` through an import of its module; a string naming its dotted path; one level of re-export), so a line that keeps the word for another object (`x.isoformat()`) is done. A method: the line still holds the name (more often than its look-alike uses), as for a rename |
| signature | "Make the parameter `P` of ... keyword-only" | the definition, and each call site PRISM resolves to the target that passes `P` positionally | the definition still takes `P` positionally; a call to the name on that line still passes more positional arguments than come before `P` (no `*args`) |
| move | "Move the function `N` from `OLD` ... into a new module `NEW`" | the definition in `OLD`, each `from OLD import N` (and `OLD.N` through `import OLD`) in any file, and `N` being defined in `NEW` | `OLD` still defines `N` at its top level; the line still imports `N` from `OLD`; `NEW` does not define `N` yet |

A signature or move place is checked by parsing the file (`ast`), never by the name's text; these families track no
look-alikes (their edits keep the name). The exact-text note (arm C) stays a rename's.

The gateway has no harness code in it. It reads the working tree (`root`) and asks `refs(symbol)` (a callable
returning `prism_find_references`' places as data: `target`, `leaf`, `rows`, `possible`; the harness passes
`ToolLayer.reference_places`) about the target, once at the start and to resolve PRISM queries' symbols.
"""
from __future__ import annotations

import ast
import difflib
import io
import json
import os
import re
import subprocess
import tokenize
from dataclasses import dataclass

WINDOW = 3                  # calls within which guidance counts as followed, and a block as overridden
MAX_POSSIBLE_LISTED = 8     # R2: possible references listed in one message
MAX_LIMITS_LISTED = 3       # R2: known discovery limits listed in one message
POSSIBLE_REASON = "receiver type unknown; matched by name"
EDIT_TOOLS = ("edit_file", "edit_lines")   # R5: `edit_lines` (harness version 2) is an edit like `edit_file`   # R2: a possible reference's reason when none is recorded
STALL_CALLS = 5             # calls without an applied edit, while places are pending, before a `stall` note
MAX_LISTED = 12             # places listed in one message
MAX_SUGGEST = 2             # `suggest_tool` notes per run
SEARCH_TOOLS = ("grep", "prism_search", "semantic_search", "ast_search")
QUERY_TOOLS = ("prism_find_references", "prism_change_context", "prism_blast_radius", "prism_read_code",
               "find_references")
PREFIX = "PRISM gateway: "
_HIT = re.compile(r"^([^\s:]+\.py):(\d+):", re.M)
RENAME = re.compile(r"\s*Rename\b")
REMOVE = re.compile(r"\s*Remove\b")
SIGNATURE = re.compile(r"\s*Make the parameter `(\w+)` of .*?\bkeyword-only", re.S)
MOVE = re.compile(r"\s*Move the function `(\w+)` from `([\w./-]+\.py)`.*?\binto a new module `([\w./-]+\.py)`", re.S)


def family_of(prompt: str, families: bool) -> str | None:
    """The task family the gateway tracks places for (None: the syntax check only)."""
    if RENAME.match(prompt):
        return "rename"
    if not families:
        return None
    if REMOVE.match(prompt):
        return "delete"
    if SIGNATURE.match(prompt):
        return "signature"
    if MOVE.match(prompt):
        return "move"
    return None


def _module_names(rel: str) -> set[str]:
    """The dotted names a file can be imported by (with and without a leading `src.` / `lib.`)."""
    m = rel[:-3].replace("/", ".")
    m = m[:-9] if m.endswith(".__init__") else m
    return {m} | {m[len(p):] for p in ("src.", "lib.") if m.startswith(p)}


def _find_def(tree, qualname: str):
    """The `def`/`class` node at `qualname` (`Class.method`) within a module, and whether its parent is a class."""
    body, node, in_class = (tree.body if tree is not None else []), None, False
    for part in qualname.split("."):
        in_class = isinstance(node, ast.ClassDef)
        node = next((n for n in body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                     and n.name == part), None)
        if node is None:
            return None, False
        body = node.body
    return node, in_class


def _tree(text: str | None):
    if text is None:
        return None
    try:
        return ast.parse(text)
    except (SyntaxError, ValueError, RecursionError):
        return None


def _positional_lines(tree, name: str, limit: int) -> set[int]:
    """The lines of calls to `name` (`name(...)`, `x.name(...)`) passing more than `limit` positional arguments and no
    `*args`: the call's own line and its name's line."""
    out: set[int] = set()
    for c in ast.walk(tree) if tree is not None else ():
        if isinstance(c, ast.Call):
            f = c.func
            callee = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
            if callee == name and len(c.args) > limit and not any(isinstance(a, ast.Starred) for a in c.args):
                out |= {c.lineno, f.end_lineno or c.lineno}
    return out


def _call_lines(tree, name: str, limit: int) -> set[int]:
    """F5: the lines where a call to `name` passing more than `limit` positional arguments starts."""
    out: set[int] = set()
    for c in ast.walk(tree) if tree is not None else ():
        if isinstance(c, ast.Call):
            f = c.func
            callee = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
            if callee == name and len(c.args) > limit and not any(isinstance(a, ast.Starred) for a in c.args):
                out.add(f.end_lineno or c.lineno)
    return out


def _stdlib_bound_names(tree) -> set[str]:
    """F5: the names a file binds to standard-library modules or their members (`import datetime`,
    `from datetime import datetime as dt_datetime`)."""
    import sys as _sys
    std = set(getattr(_sys, "stdlib_module_names", ()))
    out: set[str] = set()
    for node in ast.walk(tree) if tree is not None else ():
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] in std:
                    out.add((a.asname or a.name).split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and (node.module or "").split(".")[0] in std:
            out |= {a.asname or a.name for a in node.names}
    return out


def _receiver_root(tree, name: str, line: int) -> str | None:
    """F5: the root name of the receiver of a `x.name(...)` call on `line` (`dt_datetime.now().astimezone()` ->
    `dt_datetime`; `self._datetime.astimezone(tz)` -> `self`); None for a bare call or none found."""
    for c in ast.walk(tree) if tree is not None else ():
        if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr == name and \
                (c.func.end_lineno or c.lineno) == line:
            v = c.func.value
            while isinstance(v, (ast.Attribute, ast.Call, ast.Subscript)):
                v = v.func if isinstance(v, ast.Call) else v.value
            return v.id if isinstance(v, ast.Name) else None
    return None


def _resolve_from(rel: str, module: str | None, level: int) -> str:
    """The absolute module a `from` import in file `rel` names."""
    if level == 0:
        return module or ""
    pkg = rel[:-3].replace("/", ".").split(".")[:-1]
    base = pkg[:len(pkg) - (level - 1)] if level > 1 else pkg
    return ".".join(base + ([module] if module else []))


def _old_import_lines(tree, rel: str, old: set[str], name: str) -> set[int]:
    """Lines importing `name` from a module in `old`: `from <old> import name`, and `<alias>.name` through
    `import <old> [as alias]` or `from <pkg> import <old's last part>`."""
    out, aliases = set(), set()
    for node in ast.walk(tree) if tree is not None else ():
        if isinstance(node, ast.ImportFrom):
            mod = _resolve_from(rel, node.module, node.level)
            for a in node.names:
                if mod in old and a.name == name:
                    out.add(getattr(a, "lineno", None) or node.lineno)
                if f"{mod}.{a.name}" in old:
                    aliases.add(a.asname or a.name)
        elif isinstance(node, ast.Import):
            aliases |= {a.asname or a.name for a in node.names if a.name in old}
    for node in ast.walk(tree) if tree is not None and aliases else ():
        if isinstance(node, ast.Attribute) and node.attr == name:
            try:
                recv = ast.unparse(node.value)
            except Exception:
                continue
            if recv in aliases:
                out.add(node.lineno)
    return out


def _exports(tree, rel: str, mods: set[str], name: str) -> bool:
    """The file imports `name` from a module in `mods` at its top level (a re-export, e.g. a package's `__init__`)."""
    return any(isinstance(n, ast.ImportFrom) and _resolve_from(rel, n.module, n.level) in mods
               and any(a.name == name for a in n.names) for n in (tree.body if tree is not None else ()))


def _bindings(tree, rel: str, mods: set[str], name: str) -> tuple[set[str], set[str]]:
    """The names a file binds to the target (`from <module> import name [as x]`) and to its module (`import <module>
    [as m]`, `from <pkg> import <module's last part>`)."""
    bound, aliases = set(), set()
    for node in ast.walk(tree) if tree is not None else ():
        if isinstance(node, ast.ImportFrom):
            mod = _resolve_from(rel, node.module, node.level)
            for a in node.names:
                if mod in mods and a.name == name:
                    bound.add(a.asname or a.name)
                if f"{mod}.{a.name}" in mods:
                    aliases.add(a.asname or a.name)
        elif isinstance(node, ast.Import):
            aliases |= {a.asname or a.name for a in node.names if a.name in mods}
    return bound, aliases


def _target_ref_lines(tree, rel: str, mods: set[str], own: bool, name: str,
                      start: tuple[set[str], set[str]] = (set(), set())) -> set[int]:
    """Delete, a module-level target: the lines that still refer to it, by name resolution, not by the word.
    - the imports of it, and `<alias>.name` through an import of its module (`_old_import_lines`);
    - a name bound to it, or an alias of its module, now or at the start (`start`: removing the import does not make
      the uses below it done);
    - in its own module (`own`), the bare name;
    - a string naming it: `"<module>.name"` anywhere; `"name"` in its own module (`__all__`)."""
    out = set(_old_import_lines(tree, rel, mods, name))
    bound, aliases = _bindings(tree, rel, mods, name)
    bound, aliases = bound | start[0] | ({name} if own else set()), aliases | start[1]
    dotted = {f"{m}.{name}" for m in mods}
    for node in ast.walk(tree) if tree is not None else ():
        if isinstance(node, ast.Attribute) and node.attr == name and aliases:
            try:
                if ast.unparse(node.value) in aliases:
                    out.add(node.lineno)
            except Exception:
                pass
        if isinstance(node, ast.Name) and node.id in bound:
            out.add(node.lineno)
        elif own and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == name:
            out.add(node.lineno)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and (
                any(d in node.value for d in dotted) or (own and node.value == name)):
            out.add(node.lineno)
    return out


@dataclass
class Decision:
    """`before`'s verdict on a call: `block` (with the message the agent gets instead of the tool's answer)."""
    block: bool
    message: str = ""
    intervention: int | None = None


def infer_target(prompt: str) -> list[str]:
    """The symbols the task names, in the order to try: `path.py:line` from "`path.py` (it is defined at line N)",
    then each backticked name before the first "to `...`"."""
    out = []
    for m in re.finditer(r"`([\w./-]+\.py)`[^`\n]{0,40}?\bline (\d+)", prompt):
        out.append(f"{m.group(1)}:{m.group(2)}")
    head = prompt.split(" to `", 1)[0]
    out += [n for n in re.findall(r"`([A-Za-z_][\w.]*)`", head) if not n.endswith(".py")]
    return out


def _word_counts(text: str, leaf: str) -> dict[int, int]:
    """Occurrences of the word `leaf` per line (strings and comments included)."""
    pat = re.compile(rf"\b{re.escape(leaf)}\b")
    return {i + 1: n for i, ln in enumerate(text.splitlines()) if (n := len(pat.findall(ln)))}


def _name_counts(text: str, leaf: str) -> dict[int, int] | None:
    """`leaf` as a NAME token per line (never in strings or comments); None if the text does not tokenize."""
    out: dict[int, int] = {}
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type == tokenize.NAME and tok.string == leaf:
                out[tok.start[0]] = out.get(tok.start[0], 0) + 1
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return None
    return out


def _parses(text: str) -> str | None:
    """None if `text` parses as Python, else the error (line and message)."""
    try:
        ast.parse(text)
        return None
    except SyntaxError as exc:
        return f"line {exc.lineno}: {exc.msg}"


def _line_map(a: list[str], b: list[str]) -> dict[int, int | None]:
    """Each 1-based line of `a` to its line in `b` (None: deleted). A replaced block maps line by line, its extra lines
    to the block's last new line."""
    out: dict[int, int | None] = {}
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        for k in range(i2 - i1):
            if op == "equal":
                out[i1 + k + 1] = j1 + k + 1
            elif op == "replace":
                out[i1 + k + 1] = j1 + min(k, j2 - j1 - 1) + 1
            else:                                         # delete
                out[i1 + k + 1] = None
    return out


def _changed_lines(f: str, before: str | None, after: str | None, per_edit: int = 3) -> list[tuple[str, str, str]]:
    """F2: (file, line text, note) for the lines an applied edit changed or added (non-blank, at most `per_edit`); for a
    pure deletion, the line after it, noted "lines removed above"."""
    import difflib
    if before is None or after is None:
        return []
    a, b = before.splitlines(), after.splitlines()
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag in ("replace", "insert"):
            out += [(f, x, "") for x in b[j1:j2] if x.strip()][:per_edit]
        elif tag == "delete":
            nxt = next((x for x in b[j1:] if x.strip()), None)    # the next line with text after the removed ones
            if nxt is not None:
                out.append((f, nxt, f"{i2 - i1} line(s) removed above"))
    return out[:per_edit * 2]


_EDITED_AT = re.compile(r"^edited (\S+) at line (\d+): replaced (\d+) lines? with (\d+)")


def _edit_sig(args: dict) -> tuple:
    """(path, old, new, the numeric arguments) of an edit_file call (F3)."""
    nums = tuple(sorted((k, v) for k, v in args.items() if isinstance(v, int) and not isinstance(v, bool)))
    return (str(args.get("path", "")), str(args.get("old", "")), str(args.get("new", "")), nums)


def _all_offsets(text: str, sub: str) -> list[int]:
    """Every start offset of `sub` in `text`, overlapping ones included (edit_file's own count)."""
    out, i = [], text.find(sub) if sub else -1
    while i != -1:
        out.append(i)
        i = text.find(sub, i + 1)
    return out


def _simulate_edit(text: str, old: str, new: str, occurrence) -> str | None:
    """`edit_file`'s result on `text`, or None if the tool would refuse the edit (not found, ambiguous)."""
    if old == "":
        return None
    starts, i = [], text.find(old)
    while i != -1:
        starts.append(i)
        i = text.find(old, i + 1)
    if not starts:
        return None
    if len(starts) > 1:
        try:
            k = int(occurrence) if occurrence is not None else None
        except (TypeError, ValueError):
            return None
        if k is None or not 1 <= k <= len(starts):
            return None
        at = starts[k - 1]
    else:
        at = starts[0]
    return text[:at] + new + text[at + len(old):]


def _simulate_line_edit(text: str, start, end, expected: str, new: str) -> str | None:
    """`SharedTools._edit_lines`'s result on `text`, or None when the harness would refuse it (the same rule: lines
    start-end must read exactly `expected`). Used only to check the result before it runs; it changes no file."""
    try:
        start, end = int(start), int(end)
    except (TypeError, ValueError):
        return None
    lines = text.split("\n")
    trailing = text.endswith("\n")
    body = lines[:-1] if trailing else lines
    if not 1 <= start <= end <= len(body):
        return None
    readings = [expected.split("\n")] + ([expected[:-1].split("\n")] if expected.endswith("\n") else [])
    want = next((r for r in readings if len(r) == end - start + 1), readings[-1])
    if [ln.rstrip("\r") for ln in body[start - 1:end]] != [w.rstrip("\r") for w in want]:
        return None
    repl = [] if new == "" else new.removesuffix("\n").split("\n")
    return "\n".join(body[:start - 1] + repl + body[end:]) + ("\n" if trailing else "")


#: Phase 2: a `run_tests` answer that reports failing or erroring tests
_FAILED_RUN = re.compile(r"\b(\d+ failed|\d+ errors?|FAILED |ERROR |Traceback \(most recent call last\))")

class Gateway:
    def __init__(self, root: str, prompt: str, refs, is_test=None, exact_fix: bool = False, keep_indent: bool = False,
                 families: bool = False, stall_on_refusal: bool = True, uncertainty: bool = False):
        """`root`: the agent's working tree. `refs(symbol)`: PRISM's places of a symbol (see the module doc); it may
        raise when the symbol does not resolve.

        Phase 3b's two switches (AMENDMENTS "Phase 3b"), each off by default, never both on in one arm:
        - `exact_fix` (arm C): after a refused `edit_file`, an `exact_fix` note (`_exact_fix`). It changes no file and
          no decision; it is added after everything else the gateway says.
        - `keep_indent` (arm E): the source lines the gateway quotes keep their own leading whitespace (`_shown`).

        `families` (the breadth study): delete, signature and move tasks get their own places too (module doc).

        The R1-R7 roadmap's two switches (harness version 2's gateway arms; both default to the breadth study's
        behaviour):
        - `stall_on_refusal=False` (R1): a refused repeat no longer triggers a `stall` note; the harness's shared
          recovery note covers no-progress episodes in every arm. The `stall` after `STALL_CALLS` calls without an
          edit is unchanged.
        - `uncertainty=True` (R2): worklists and the done block also report PRISM's possible references (with their
          reason) and its known discovery limits, never as pending places and never as complete discovery."""
        self.root, self.refs = os.path.abspath(root), refs
        self.families = families
        self.stall_on_refusal, self.uncertainty = stall_on_refusal, uncertainty
        self.family = family_of(prompt, families)
        self.param = self.limit = self.qual = self.own = None   # signature: the parameter, positional args before it
        self.move = None                                         # move: {"name", "old", "new", "old_modules"}
        self.del_own, self.del_mods, self.del_start = None, set(), {}   # delete, a module-level target: file, modules, bindings
        self.exact_fix, self.keep_indent = exact_fix, keep_indent
        self.new_name = None                         # arm C: the name the task renames the target to
        self.is_test = is_test or (lambda f: "test" in f.split("/")[-1] or f.startswith(("tests/", "test/")))
        self.interventions: list[dict] = []
        self.calls = 0                               # tool calls seen (the gateway's clock)
        self.refs_asked = False                      # prism_find_references about the target, seen
        self.suggested = 0
        self.since_edit = 0
        self.last_stall = -STALL_CALLS
        self._snap: dict[str, str] = {}              # file -> text before the edit now running
        self._new: list[int] = []                    # interventions created in the current turn
        self.target = self.leaf = None
        self.error = None
        self.lines: dict[str, dict[int, dict]] = {}  # file -> line -> {"kind", "place", "keep", "start"}
        self.gone: list[dict] = []                   # tracked lines deleted by edits
        # R2 (`uncertainty`): PRISM's possible references (file -> line -> {"start", "reason", "edited"}) and its known
        # discovery limits for the target, recorded at the start in every gateway (no effect unless `uncertainty`)
        self.possible: dict[str, dict[int, dict]] = {}
        self.limits: list[dict] = []
        # The PRISM_GW_M arm (docs/r4/TOOL_MENU_AUDIT.md), off by default: one live worklist instead of a list after
        # every edit. With `live_worklist`, an applied edit gets one short line (the uncertainty note only the first
        # time); the places themselves are in `status()`, which the harness appends to the newest message every turn
        # (rebuilt, never kept in the history), each as its current statement with a unique-target hint.
        self.live_worklist = False
        self.edits_applied = 0
        # PRISM_GW_M, second pin (docs/r4/main_menu/AMENDMENT_1.md): the text mentions of tiers 1-3 (stubs, code in
        # templates or strings that imports the name, qualified mentions) that `prism_find_references` listed. The
        # live worklist lists each one whose line is still in its file, in its own section; they never count as
        # places and never block `done` (the code graph does not resolve them). Bare-word counts (tier 4) never.
        self.text_mentions: list[dict] = []
        # The PRISM_GW_N arm (docs/r4/main_menu/LOOP_AUDIT.md, fixes F1-F3), off by default (`loop_fixes`):
        # - F1: after any failed `edit_file` (every task family), the nearest pending place's exact current statement
        #   as a unique `old` (with its occurrence count), and where the agent's own `old` occurs now;
        # - F2: a pre-edit snapshot of the target (its code, callers and callees), frozen before the agent's first call
        #   (`capture_pre_snapshot`); a one-line pointer in the live worklist once the definition has changed; and,
        #   when `done` is rejected on tests with no place left, a checklist of the agent's own edits
        #   (`after_rejection`);
        # - F3: an `edit_file` whose `old` and `new` already failed on the last 2 calls, with only a number
        #   (`occurrence`) changed, is not sent (`before`); the note says where the text occurs now.
        self.loop_fixes = False
        self.pre_snapshot: dict | None = None
        self.edit_log: list[tuple[str, str, str]] = []           # applied edits' changed lines: (file, text, note)
        self._failed_edits: list[tuple] = []                     # consecutive failed edit_file calls
        self._disclaimed = False
        # The Delete-packet prototype (docs/r4/confirm/DELETE_PACKET_OFFLINE_VERIFY.md), off by default
        # (`delete_packet`, on top of `loop_fixes`; no arm turns it on yet):
        # - D1: on the edit that removes a delete task's target from its file, its full pre-edit code and what it used
        #   (the imports and module-level helpers its body names, and the callees PRISM's graph resolved), with the
        #   agent's own edits so far (`capture_delete_facts`, `_delete_packet`); F2's checklist also shows the code whole;
        # - D2: in the same note, other definitions in the repository with the target's name (PRISM's symbol index,
        #   test files left out): existing code that may be imported instead of rewritten at each call site;
        # - D3: a `run_tests` answer that says the run was stopped (a timeout) after source files changed names the
        #   changed source lines (`_timeout_note`), every task family.
        self.delete_packet = False
        # D3 alone (`timeout_warning`, the PRISM_GW_Q arm, docs/r4/delete_ablation/REPORT.md): the test-timeout
        # source-diff note without D1/D2. `delete_packet` turns D3 on as well (PRISM_GW_P, unchanged).
        self.timeout_warning = False
        self.symbol_facts = None                                 # callable(qname) -> {"callees", "homonyms"}
        self.del_facts: dict | None = None
        self._packet_sent = False
        self._orig: dict[str, str] = {}                          # file -> its text before the run's first edit of it
        self._last_timeout: tuple | None = None
        self._call_starts: set[tuple[str, int]] = set()
        self._packet_trigger: str | None = None                  # "call site" / "deletion": what fired D1
        # Phase 1 (docs/r4/phase1/PHASE1_VERIFY.md; the PRISM_GW_R arm), each off by default:
        # - `static_guard`: a callable(path) -> note, run after every applied edit (Proposal 1,
        #   `prism.gateway.static_guard` through the tool layer's `static_check`), in every task family;
        # - `delta_status` (Proposal 2): the live worklist in full only when due (first time, new places, every
        #   `STATUS_FULL_EVERY` turns); otherwise one compact line with the count, what was resolved since the last full
        #   list and the next place;
        # - `compact_references` (Proposal 2): a `prism_find_references` answer about the target, once an edit was
        #   applied after it, is replaced in the prompt by a pointer to the live worklist (`compact_reference_outputs`).
        self.static_guard = None
        # Phase 2 (docs/r4/phase2/PHASE2_VERIFY.md; the PRISM_GW_S arm), off by default: `failure_slice`, a
        # callable(run_tests output) -> note, the backward slice from a failing run's traceback
        # (`prism.slicer.bidirectional.traceback_slice` through the tool layer's `failure_slice`).
        self.failure_slice = None
        self.delta_status = False
        self.compact_references = False
        self._st_calls = 0
        self._st_last_full_call = None
        self._st_last_full_pend: set | None = None
        self._st_last_extra = None
        self._applied_turns: list[int] = []
        self._ref_target_cache: dict[str, str | None] = {}
        self._start(prompt)
        self.start_places = [f"{f}:{ln}" for f, ln in self.pending()] if families else []

    # ------------------------------------------------------------------ the start state
    def _start(self, prompt: str):
        if self.family is None and self.families:
            self.error = "not a task family the gateway tracks: only the syntax check applies"
            return
        if self.family is None:
            # what must change is known only for a rename (every use of the target takes the new name); a deletion's
            # fix may leave uses that the task's tests drop. Any other task gets the syntax check only.
            self.error = "not a rename task: only the syntax check applies"
            return
        d, tried = None, infer_target(prompt)
        for sym in tried:
            try:
                d = self.refs(sym)
                break
            except Exception as exc:                 # the next candidate
                self.error = f"{sym}: {type(exc).__name__}: {exc}"[:300]
        if d is None:
            self.error = self.error or "no target named in the task"
            return
        self.error = None
        self.target, self.leaf = d["target"], d["leaf"]
        self._record_uncertainty(d)
        if self.family in ("signature", "move"):
            self._start_ast(prompt, d)
            return
        if self.exact_fix and self.family == "rename":                           # "... to `NEW`.": the same split `infer_target` uses
            m = re.match(r"([A-Za-z_]\w*)`", prompt.split(" to `", 1)[1]) if " to `" in prompt else None
            self.new_name = m.group(1) if m else None
        places: dict[tuple[str, int], int] = {}
        for (f, line, _col) in d["rows"]:
            places[(f, line)] = places.get((f, line), 0) + 1
        possible = {(f, line) for (f, line, _c) in d.get("possible", {})}
        texts: dict[str, str] = {}
        for f in {f for f, _ in places} | self._files_with_word():
            p = os.path.join(self.root, f)
            if f.endswith(".py") and os.path.isfile(p):
                texts[f] = open(p, encoding="utf8", errors="replace").read()
        for f, text in texts.items():
            words = _word_counts(text, self.leaf)
            names = _name_counts(text, self.leaf) or {}
            for line, n in words.items():
                if (f, line) in places:
                    keep = max(0, n - places[(f, line)])
                    self.lines.setdefault(f, {})[line] = {"kind": "place", "place": places[(f, line)], "keep": keep,
                                                         "start": line}
                elif (f, line) not in possible and names.get(line):
                    self.lines.setdefault(f, {})[line] = {"kind": "lookalike", "keep": names[line], "start": line}
        if self.family == "delete":
            self._start_delete(d, texts)
            # D1's early trigger: the start lines of PRISM's confirmed uses that are not the definition, an import or
            # an export (its call sites and other references in code)
            self._call_starts = {(f, line) for (f, line, _c), (label, _w) in d["rows"].items()
                                 if label != "definition" and not label.startswith(("import", "export"))}
        self.places_total = sum(1 for f in self.lines for e in self.lines[f].values() if e["kind"] == "place")

    def _start_delete(self, d: dict, texts: dict[str, str]):
        """A module-level target's uses are checked by name resolution (`_target_ref_lines`); a place PRISM lists that
        does not resolve to the target at the start (a comment, a docstring) is not tracked. A method keeps the
        word rule: `obj.name` cannot be resolved without types."""
        own = d.get("file")
        q = d["target"]
        mods = _module_names(own) if own and own.endswith(".py") else set()
        for m in sorted(mods, key=len, reverse=True):
            if q.startswith(m + "."):
                q = q[len(m) + 1:]
                break
        if not mods or "." in q:
            return
        self.del_own = own
        self.del_mods = set(mods)
        for f, text in texts.items():                     # one level of re-export (a package's `__init__`)
            if f != own and f.endswith("__init__.py") and _exports(_tree(text), f, mods, self.leaf):
                self.del_mods |= _module_names(f)
        for f, text in texts.items():
            tree = _tree(text)
            self.del_start[f] = _bindings(tree, f, self.del_mods, self.leaf)
            refs = _target_ref_lines(tree, f, self.del_mods, f == own, self.leaf, self.del_start[f])
            for line in [ln for ln, e in self.lines.get(f, {}).items() if e["kind"] == "place" and ln not in refs]:
                del self.lines[f][line]

    def enable_families(self, prompt: str):
        """`families=True` after construction (the harness's switch): a task the default gateway does not track (it
        made no place, `target` is None) is started again as its family. A rename is unchanged."""
        self.families = True
        if self.family is not None:                       # a rename: already started; its start places recorded here
            self.start_places = [f"{f}:{ln}" for f, ln in self.pending()]
            return
        self.family, self.error, self.target, self.leaf, self.lines = family_of(prompt, True), None, None, None, {}
        self.del_own, self.del_mods, self.del_start = None, set(), {}
        self._start(prompt)
        self.start_places = [f"{f}:{ln}" for f, ln in self.pending()]

    def _start_ast(self, prompt: str, d: dict):
        """A signature or move task's places (module doc), found by parsing the files."""
        if self.family == "signature":
            self.param = SIGNATURE.match(prompt).group(1)
            self.own = d.get("file")
            text = self._text(self.own) if self.own else None
            q = d["target"]
            for m in sorted(_module_names(self.own), key=len, reverse=True) if self.own else ():
                if q.startswith(m + "."):
                    q = q[len(m) + 1:]
                    break
            self.qual = q
            node, in_class = _find_def(_tree(text), q)
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.target = None
                self.error = f"signature: `{q}` is not a function in {self.own}"
                return
            params = [a.arg for a in node.args.posonlyargs + node.args.args]
            if in_class and not any(isinstance(x, ast.Name) and x.id == "staticmethod" for x in node.decorator_list):
                params = params[1:]
            if self.param not in params:
                self.target = None
                self.error = f"signature: `{self.param}` is not a positional parameter of `{q}`"
                return
            self.limit = params.index(self.param)
            self.lines.setdefault(self.own, {})[node.lineno] = {"kind": "place", "sub": "def", "place": 1, "keep": 0,
                                                                "start": node.lineno}
            possible = {(f, line) for (f, line, _c) in d.get("possible", {})}
            calls = {(f, line) for (f, line, _c) in d["rows"] if (f, line) not in possible and f.endswith(".py")}
            trees: dict = {}
            for f, line in sorted(calls):
                if f not in trees:
                    trees[f] = _positional_lines(_tree(self._text(f)), self.leaf, self.limit)
                if line in trees[f] and line not in self.lines.get(f, {}):
                    self.lines.setdefault(f, {})[line] = {"kind": "place", "sub": "call", "place": 1, "keep": 0,
                                                          "start": line}
        else:
            name, old, new = MOVE.match(prompt).groups()
            self.move = {"name": name, "old": old, "new": new, "old_modules": _module_names(old)}
            node, _ = _find_def(_tree(self._text(old)), name)
            if node is None:
                self.target = None
                self.error = f"move: `{name}` is not defined in {old}"
                return
            self.lines.setdefault(old, {})[node.lineno] = {"kind": "place", "sub": "def", "place": 1, "keep": 0,
                                                           "start": node.lineno}
            for f in sorted(self._files_with_word()):
                if f == new:
                    continue
                for line in sorted(_old_import_lines(_tree(self._text(f)), f, self.move["old_modules"], name)):
                    self.lines.setdefault(f, {}).setdefault(line, {"kind": "place", "sub": "import", "place": 1,
                                                                   "keep": 0, "start": line})
        self.places_total = sum(1 for f in self.lines for e in self.lines[f].values() if e["kind"] == "place") + (
            1 if self.family == "move" else 0)

    def _status_ast(self, f: str, text: str | None) -> dict[int, str]:
        """A signature or move file's tracked lines now: "pending" / "done" (module doc)."""
        entries = self.lines.get(f, {})
        if text is None:
            return {line: "done" for line in entries}
        tree = _tree(text)
        if tree is None:                                  # unparseable: nothing counts as done there yet
            return {line: "pending" for line in entries}
        out = {}
        if self.family == "signature":
            calls = _positional_lines(tree, self.leaf, self.limit)
            for line, e in entries.items():
                if e["sub"] == "def":
                    node, _ = _find_def(tree, self.qual)
                    still = isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and self.param in [
                        a.arg for a in node.args.posonlyargs + node.args.args]
                    out[line] = "pending" if still else "done"
                else:
                    out[line] = "pending" if line in calls else "done"
        else:
            imports = _old_import_lines(tree, f, self.move["old_modules"], self.move["name"])
            for line, e in entries.items():
                if e["sub"] == "def":
                    out[line] = "pending" if _find_def(tree, self.move["name"])[0] is not None else "done"
                else:
                    out[line] = "pending" if line in imports else "done"
        return out

    def _new_defined(self) -> bool:
        """Move: `N` is defined at the top level of the new module."""
        return _find_def(_tree(self._text(self.move["new"])), self.move["name"])[0] is not None

    def _phrase(self, n: int) -> str:
        """`n` of the task's places, as the worklist and the done block say it (a rename: as before). With R2's
        `uncertainty`: "resolved place(s)", since the count covers what PRISM resolved, not every possible use."""
        w = "resolved " if self.uncertainty else ""
        if self.family == "signature":
            return (f"{n} of {self.places_total} {w}place(s) still take or pass `{self.param}` positionally for "
                    f"`{self.target}`")
        if self.family == "move":
            return (f"{n} of {self.places_total} {w}place(s) still define or import `{self.move['name']}` from "
                    f"`{self.move['old']}`, or the new module `{self.move['new']}` does not define it yet")
        if self.family == "delete":
            return f"{n} of {self.places_total} {w}place(s) still use `{self.leaf}` for `{self.target}`, which is removed"
        return f"{n} of {self.places_total} {w}place(s) still use `{self.leaf}` for `{self.target}`"

    def _files_with_word(self) -> set[str]:
        r = subprocess.run(["git", "-C", self.root, "grep", "-l", "-w", "-I", "--untracked", "-e", self.leaf, "--",
                            "*.py"], capture_output=True, text=True, errors="replace")
        return {ln for ln in r.stdout.splitlines() if ln and "/.r3-" not in ln and not ln.startswith(".r3-")}

    # ------------------------------------------------------------------ state
    def _text(self, f: str) -> str | None:
        p = os.path.join(self.root, f)
        return open(p, encoding="utf8", errors="replace").read() if os.path.isfile(p) else None

    def _status(self, f: str, text: str | None = None) -> dict[int, str]:
        """Each tracked line of `f` now: "pending" / "done" (places), "intact" / "changed" (look-alikes)."""
        text = self._text(f) if text is None else text
        if self.family in ("signature", "move"):
            return self._status_ast(f, text)
        if text is None:
            return {line: ("done" if e["kind"] == "place" else "changed") for line, e in self.lines.get(f, {}).items()}
        words = _word_counts(text, self.leaf)
        names = _name_counts(text, self.leaf)
        refs = None
        if self.del_mods:                                 # delete, a module-level target: by name resolution
            tree = _tree(text)
            refs = (_target_ref_lines(tree, f, self.del_mods, f == self.del_own, self.leaf,
                                      self.del_start.get(f, (set(), set()))) if tree is not None else None)
        out = {}
        for line, e in self.lines.get(f, {}).items():
            if e["kind"] == "place" and self.del_mods:
                out[line] = "pending" if refs is None or line in refs else "done"     # unparseable: pending
            elif e["kind"] == "place":
                out[line] = "pending" if words.get(line, 0) > e["keep"] else "done"
            else:
                n = (names if names is not None else words).get(line, 0)
                out[line] = "changed" if n < e["keep"] else "intact"
        return out

    def pending(self) -> list[tuple[str, int]]:
        out = sorted((f, line) for f in self.lines for line, s in self._status(f).items() if s == "pending")
        if self.family == "move" and self.target is not None and not self._new_defined():
            out.append((self.move["new"], 0))             # line 0: "not defined there yet"
        return out

    def changed(self) -> list[tuple[str, int]]:
        out = [(f, line) for f in self.lines for line, s in self._status(f).items() if s == "changed"]
        return sorted(out + [(g["file"], g["was"]) for g in self.gone if g["kind"] == "lookalike"])

    # ------------------------------------------------------------------ R2: uncertainty
    def _record_uncertainty(self, d: dict):
        """PRISM's possible references and known limits for the target, from `refs` (`reference_places`)."""
        reasons = d.get("possible_reasons") or {}
        self.possible = {}
        for (f, line, _c) in d.get("possible") or {}:
            self.possible.setdefault(f, {})[line] = {"start": line, "edited": False,
                                                     "reason": reasons.get((f, line)) or POSSIBLE_REASON}
        self.limits = list(d.get("limits") or [])

    def _remap_possible(self, f: str, before: str, after: str):
        """Follow possible lines through an edit; a line the edit changed or removed is marked `edited` (which says
        only that the agent changed it, never that it was resolved)."""
        m = _line_map(before.splitlines(), after.splitlines())
        old_lines, new_lines = before.splitlines(), after.splitlines()
        moved = {}
        for line, e in self.possible[f].items():
            new = m.get(line, line)
            if new is None:
                moved.setdefault(-e["start"], {**e, "edited": True, "gone": True})
                continue
            was = old_lines[line - 1] if 0 < line <= len(old_lines) else None
            now = new_lines[new - 1] if 0 < new <= len(new_lines) else None
            moved[new] = {**e, "edited": e["edited"] or was != now}
        self.possible[f] = moved

    def open_possible(self) -> list[tuple[str, int, dict]]:
        """Possible references not counted as places, ranked: the target's own file first, then production files,
        then tests; each (file, current line or -start if removed, entry)."""
        places = {(f, ln) for f, ln in self.pending()} | {(f, ln) for f in self.lines for ln, e in self.lines[f].items()
                                                         if e["kind"] == "place"}
        own = getattr(self, "own", None) or (self.del_own if self.del_own else None)
        items = [(f, ln, e) for f in self.possible for ln, e in self.possible[f].items() if (f, ln) not in places]
        return sorted(items, key=lambda x: (x[0] != own, self.is_test(x[0]), x[0], abs(x[1])))

    def _uncertainty_text(self) -> str:
        """R2: what PRISM could not confirm, never counted as places and never claimed complete."""
        items = self.open_possible()
        out = []
        if items:
            edited = sum(1 for _f, _l, e in items if e["edited"])
            out.append(f"{len(items)} possible reference(s) PRISM could not confirm (not counted above; check each: "
                       f"{edited} changed by your edits, {len(items) - edited} unchanged; an edit does not confirm "
                       f"them):")
            for f, ln, e in items[:MAX_POSSIBLE_LISTED]:
                text = (self._text(f) or "").splitlines()
                src = self._shown(text[ln - 1]) if 0 < ln <= len(text) else "(line removed)"
                out.append(f"  {f}:{abs(ln)}: {src}  [{e['reason']}{'; changed' if e['edited'] else ''}]")
            if len(items) > MAX_POSSIBLE_LISTED:
                out.append(f"  ... and {len(items) - MAX_POSSIBLE_LISTED} more (prism_find_references lists them)")
        for lim in self.limits[:MAX_LIMITS_LISTED]:
            out.append(f"Known discovery limit: {lim.get('text', lim)}.")
        if not items and not self.limits:
            out.append("PRISM has no unconfirmed references and no known limit for this target; its places are the "
                       "references it resolved, not a proof that nothing else uses it (dynamic uses are not covered).")
        return "\n".join(out)

    def _note_uncertainty(self):
        """R2: the counts behind the newest intervention's message, for measurement (no effect on decisions)."""
        if self.uncertainty and self.interventions:
            items = self.open_possible()
            self.interventions[-1]["possible_open"] = len(items)
            self.interventions[-1]["possible_edited"] = sum(1 for _f, _l, e in items if e["edited"])
            self.interventions[-1]["limits"] = len(self.limits)

    def _remap(self, f: str, before: str, after: str):
        m = _line_map(before.splitlines(), after.splitlines())
        moved = {}
        for line, e in self.lines.get(f, {}).items():
            new = m.get(line, line)
            if new is None:
                self.gone.append({"file": f, "was": line, "kind": e["kind"], "start": e["start"]})
            elif new in moved:                       # two tracked lines merged into one: keep the place
                if e["kind"] == "place":
                    moved[new] = e
            else:
                moved[new] = e
        self.lines[f] = moved

    def _shown(self, raw: str, cap: int = 100) -> str:
        """A quoted source line: stripped and cut at `cap` (as before), with its own leading whitespace put back in
        arm E (`keep_indent`)."""
        text = raw.strip()[:cap]
        if self.keep_indent and text:
            return raw[:len(raw) - len(raw.lstrip())] + text
        return text

    def _listing(self, items: list[tuple[str, int]]) -> str:
        out = []
        for f, line in items[:MAX_LISTED]:
            if line == 0:                                 # move: the new module, which must define the function
                out.append(f"  {f}: `{self.move['name']}` is not defined there yet")
                continue
            text = (self._text(f) or "").splitlines()
            src = self._shown(text[line - 1]) if 0 < line <= len(text) else ""
            out.append(f"  {f}:{line}: {src}")
        if len(items) > MAX_LISTED:
            out.append(f"  ... and {len(items) - MAX_LISTED} more")
        return "\n".join(out)

    # ------------------------------------------------------------------ interventions
    def _add(self, turn: int, kind: str, message: str, blocking: bool = False, key: str | None = None,
             places=(), lookalikes=()) -> int:
        self.interventions.append({
            "id": len(self.interventions), "turn": turn, "call": self.calls, "type": kind, "blocking": blocking,
            "key": key, "places": [f"{f}:{ln}" for f, ln in places], "lookalikes": [f"{f}:{ln}" for f, ln in lookalikes],
            "_track": [(f, ln) for f, ln in places], "_track_look": [(f, ln) for f, ln in lookalikes],
            "pending_at": len(self.pending()), "outcome": None, "resolved_call": None, "repeats": 0,
            "chars": len(message)})
        self._new.append(len(self.interventions) - 1)
        return len(self.interventions) - 1

    def _resolve(self, i: int, outcome: str):
        iv = self.interventions[i]
        if iv["outcome"] is None:
            iv["outcome"], iv["resolved_call"] = outcome, self.calls

    def _tick(self, tool: str, args: dict, applied_edit: bool, pending_now: int, confirmed_key: str | None):
        """Resolve open interventions against the call just made."""
        for iv in self.interventions:
            if iv["outcome"] is not None or iv["call"] == self.calls:
                continue
            age = self.calls - iv["call"]
            t = iv["type"]
            if iv["blocking"]:
                if confirmed_key is not None and confirmed_key == iv["key"]:
                    self._resolve(iv["id"], "ignored")
                elif age >= WINDOW:
                    self._resolve(iv["id"], "prevented")
            elif t in ("suggest_tool", "wrong_target"):
                if self.refs_asked and tool == "prism_find_references":
                    self._resolve(iv["id"], "followed")
                elif age >= WINDOW:
                    self._resolve(iv["id"], "ignored")
            elif t in ("worklist", "stall"):
                if applied_edit and pending_now < iv["pending_at"]:
                    self._resolve(iv["id"], "followed")
                elif iv["pending_at"] == 0 and tool == "done":
                    self._resolve(iv["id"], "followed")
                elif age >= WINDOW:
                    self._resolve(iv["id"], "ignored")
            elif t == "search_augment":
                if set(iv["_track_look"]) & set(self.changed()):
                    self._resolve(iv["id"], "ignored")
            elif t == "exact_fix":                    # arm C only: did the model send the exact text?
                if applied_edit and tool == "edit_file" and str(args.get("old", "")).rstrip("\n") == iv["fix_old"] \
                        and str(args.get("new", "")).rstrip("\n") == iv["fix_new"]:
                    iv["response"] = "exact"
                    self._resolve(iv["id"], "followed")
                elif applied_edit and self._entry_done(iv):
                    iv["response"] = "different"
                    self._resolve(iv["id"], "followed")
                elif age >= WINDOW:
                    iv["response"] = "none"
                    self._resolve(iv["id"], "ignored")

    @staticmethod
    def _key(tool: str, args: dict) -> str:
        import json
        return tool + "|" + json.dumps({k: v for k, v in args.items() if k != "confirm"}, sort_keys=True, default=str)

    def new_interventions(self) -> list[dict]:
        """The interventions made since the last call of this method (for the turn log), without internal fields."""
        out = [{k: v for k, v in self.interventions[i].items() if not k.startswith("_")} for i in self._new]
        self._new = []
        return out

    # ------------------------------------------------------------------ the two hooks
    def before(self, turn: int, tool: str, args: dict) -> Decision:
        """The verdict on a call about to run. `args` may carry `confirm: true` (an override of an earlier block)."""
        self.calls += 1
        confirm = args.get("confirm") is True
        key = self._key(tool, args)
        self._confirmed = key if confirm else None
        self._snap = {}
        if self.target is None and tool not in EDIT_TOOLS:
            return Decision(False)
        open_block = next((iv for iv in self.interventions if iv["blocking"] and iv["outcome"] is None
                           and iv["key"] == key), None)
        if tool in EDIT_TOOLS:
            f = str(args.get("path", "")).replace("\\", "/").removeprefix("./")
            before = self._text(f)
            if before is not None:
                self._snap[f] = before
            self._orig.setdefault(f, before if before is not None else "")
            if self.loop_fixes and tool == "edit_file" and not confirm and self._numeric_repeat(args):
                return self._block(turn, "numeric_loop", self._numeric_loop_note(args), key, open_block)
            if confirm or before is None or not f.endswith(".py"):
                return Decision(False)
            if tool == "edit_lines":                  # R5 (harness version 2): the agent's line-addressed edit
                after = _simulate_line_edit(before, args.get("start"), args.get("end"), str(args.get("expected", "")),
                                            str(args.get("new", "")))
            else:
                after = _simulate_edit(before, str(args.get("old", "")), str(args.get("new", "")),
                                       args.get("occurrence"))
            if after is None:
                return Decision(False)
            err = _parses(after)
            if err is not None and _parses(before) is None:
                msg = (f"{PREFIX}not applied: this edit would leave {f} unparseable ({err}). A block (an `if`/`else`, "
                       f"a `def`, a `class`) left with no statements needs a body, e.g. `pass`; or remove the block's "
                       f"header too. If you are sure, send the same call again with \"confirm\": true.")
                return self._block(turn, "block_syntax", msg, key, open_block)
            # a delete's look-alikes are counted, never protected: removing a target often removes or rewrites the code
            # around it too (the parameter that fed it, a sibling copy), which a rename never does
            if self.target is not None and f in self.lines and self.family != "delete":
                m = _line_map(before.splitlines(), after.splitlines())
                names = _name_counts(after, self.leaf)
                names = names if names is not None else _word_counts(after, self.leaf)
                hit = []
                for line, e in self.lines[f].items():
                    if e["kind"] != "lookalike":
                        continue
                    new = m.get(line, line)
                    if new is None or names.get(new, 0) < e["keep"]:
                        hit.append((f, line))
                if hit:
                    msg = (f"{PREFIX}not applied: this edit changes `{self.leaf}` on line(s) where it belongs to "
                           f"another object, not to `{self.target}`:\n{self._listing(hit)}\nLeave those uses "
                           f"unchanged and edit only the uses of `{self.target}`. If you are sure, send the same call "
                           f"again with \"confirm\": true.")
                    return self._block(turn, "block_lookalike", msg, key, open_block, lookalikes=hit)
            return Decision(False)
        if tool == "done" and not confirm:
            pend, chg = self.pending(), self.changed()
            chg = chg if self.family != "delete" else []
            if pend or chg:
                parts = []
                if pend and self.family != "rename":
                    parts.append(f"{self._phrase(len(pend))}:\n{self._listing(pend)}")
                elif pend:
                    parts.append(f"{len(pend)} of {self.places_total} {'resolved ' if self.uncertainty else ''}place(s) still use `{self.leaf}` where it means "
                                 f"`{self.target}`:\n{self._listing(pend)}")
                if chg:
                    parts.append(f"{len(chg)} use(s) of `{self.leaf}` that belong to other objects were changed:\n"
                                 f"{self._listing(chg)}")
                if self.uncertainty:
                    parts.append(self._uncertainty_text())
                msg = (f"{PREFIX}not finished yet. " + "\n".join(parts) + "\nIf you are sure, call done again with "
                       f"\"confirm\": true.")
                decision = self._block(turn, "block_done", msg, key, open_block, places=pend, lookalikes=chg)
                self._note_uncertainty()
                return decision
        return Decision(False)

    def _block(self, turn, kind, msg, key, open_block, places=(), lookalikes=()) -> Decision:
        if open_block is not None:                    # the same call blocked again: one intervention
            open_block["repeats"] += 1
            return Decision(True, msg, open_block["id"])
        return Decision(True, msg, self._add(turn, kind, msg, True, key, places, lookalikes))

    def after(self, turn: int, tool: str, args: dict, output: str, blocked: bool = False) -> str:
        """What to add to the answer the agent gets (empty: nothing). Called after every call, blocked ones too."""
        applied = False
        extra: list[str] = []
        guard_note = ""
        if self.static_guard is not None and not blocked and tool in EDIT_TOOLS and \
                output.startswith(("edited", "created")):
            self._applied_turns.append(turn)
            gpath = str(args.get("path", "")).replace("\\", "/").removeprefix("./")
            guard_note = self.static_guard(gpath) or ""
            if guard_note:
                self._add(turn, "static_check", guard_note, places=[])
        if self.failure_slice is not None and not blocked and tool == "run_tests" and _FAILED_RUN.search(output or ""):
            slice_note = self.failure_slice(output) or ""          # Phase 2: the backward slice from the traceback
            if slice_note:
                self._add(turn, "failure_slice", slice_note, places=[])
                guard_note = (guard_note + "\n\n" + slice_note) if guard_note else slice_note
        if self.target is None:
            self._tick(tool, args, False, 0, self._confirmed)
            note = self._timeout_note(turn, tool, output) if self._d3_on() and not blocked else ""
            notes = [n for n in (note, guard_note) if n]
            return ("\n\n" + "\n\n".join(notes)) if notes else ""
        if self.loop_fixes and tool == "edit_file" and not blocked:
            m = _EDITED_AT.match(output)
            if m:
                f = m.group(1)
                self.edit_log += _changed_lines(f, self._snap.get(f), self._text(f))
                self._failed_edits = []
            elif output.startswith("error"):
                self._failed_edits.append(_edit_sig(args))
        if not blocked and tool in EDIT_TOOLS and output.startswith(("edited", "created")):
            f = str(args.get("path", "")).replace("\\", "/").removeprefix("./")
            now = self._text(f)
            if self.delete_packet and not self._packet_sent and self._packet_trigger is None and now is not None \
                    and self._touches_call_site(f, self._snap.get(f), now):
                self._packet_trigger = "call site"          # before `_remap`: the tracked lines' numbers before the edit
            if f in self.lines and f in self._snap and now is not None:
                self._remap(f, self._snap[f], now)
            if f in self.possible and f in self._snap and now is not None:
                self._remap_possible(f, self._snap[f], now)
            applied = True
            self.since_edit = 0
            self.edits_applied += 1
        elif not blocked:
            self.since_edit += 1
        if not blocked and tool in QUERY_TOOLS:
            sym = args.get("symbol")
            q = None
            if isinstance(sym, str):
                try:
                    q = self.refs(sym)["target"]
                except Exception:
                    q = None
            if q == self.target and tool == "prism_find_references":
                self.refs_asked = True
            elif q is not None and q != self.target and q.rsplit(".", 1)[-1] == self.leaf:
                msg = (f"{PREFIX}`{q}` is another object named `{self.leaf}`, not the task's target `{self.target}`. "
                       + ("Its uses are look-alikes: leave them unchanged." if self.family != "delete" else
                          "Its uses are not uses of the target."))
                self._add(turn, "wrong_target", msg)
                extra.append(msg)
        pend = self.pending()
        self._tick(tool, args, applied, len(pend), self._confirmed)
        if blocked:
            return ""
        if applied and str(args.get("path", "")).endswith(".py") and self.live_worklist:
            chg = self.changed() if self.family != "delete" else []
            if pend or chg:                               # one short line; the places are in the live worklist
                msg = (f"{PREFIX}{len(pend)} place(s) left" + (f", {len(chg)} look-alike(s) to restore" if chg else "")
                       + " (live worklist at the end of the prompt).")
            else:
                tmo = self.open_text_mentions()
                msg = PREFIX + self._phrase(0) + (f"; {len(tmo)} text mention(s) still to check (live worklist at the "
                                                  f"end of the prompt)." if tmo else ".")
            if self.uncertainty and not self._disclaimed:
                self._disclaimed = True
                msg += "\n" + self._uncertainty_text()
            self._add(turn, "worklist", msg, places=pend, lookalikes=chg)
            self._note_uncertainty()
            extra.append(msg)
        elif applied and str(args.get("path", "")).endswith(".py"):
            chg = self.changed() if self.family != "delete" else []
            msg = PREFIX + self._phrase(len(pend))
            msg += (":\n" + self._listing(pend)) if pend else "."
            if chg:
                msg += (f"\n{len(chg)} use(s) of `{self.leaf}` that belong to other objects were changed (restore "
                        f"them):\n{self._listing(chg)}")
            if self.uncertainty:
                msg += "\n" + self._uncertainty_text()
            self._add(turn, "worklist", msg, places=pend, lookalikes=chg)
            self._note_uncertainty()
            extra.append(msg)
        if tool in SEARCH_TOOLS and not output.startswith("error"):
            pattern = str(args.get("pattern") or args.get("query") or "")
            hits = {(f, int(n)) for f, n in _HIT.findall(output)}
            places = sorted(h for h in hits if self.lines.get(h[0], {}).get(h[1], {}).get("kind") == "place")
            looks = sorted(h for h in hits if self.lines.get(h[0], {}).get(h[1], {}).get("kind") == "lookalike")
            if places or looks:
                msg = (f"{PREFIX}of these hits, {len(places)} are uses of `{self.target}` and {len(looks)} belong to "
                       f"other objects named `{self.leaf}`" + (f" (leave them unchanged):\n{self._listing(looks)}"
                                                               if looks else "."))
                self._add(turn, "search_augment", msg, places=places, lookalikes=looks)
                extra.append(msg)
            if not self.refs_asked and self.suggested < MAX_SUGGEST and self.leaf in pattern:
                extra.append(self._suggest(turn))
        if self.calls == 1 and not self.refs_asked and self.suggested < MAX_SUGGEST and not extra:
            extra.append(self._suggest(turn))
        if pend and not applied and ((self.stall_on_refusal and output.startswith("not answered again")) or (
                self.since_edit >= STALL_CALLS and self.calls - self.last_stall >= STALL_CALLS)):
            self.last_stall = self.calls
            what = (f"{len(pend)} place(s) still use `{self.leaf}` for `{self.target}`" if self.family == "rename" else
                    self._phrase(len(pend)))
            msg = (f"{PREFIX}no change has been made for {self.since_edit} call(s); {what}. Next:\n"
                   f"{self._listing(pend[:5])}") if not self.live_worklist else (
                f"{PREFIX}no change has been made for {self.since_edit} call(s); {what}. The live worklist at the "
                f"end of the prompt shows each place as it reads now; the next is {pend[0][0]}:{pend[0][1]}.")
            self._add(turn, "stall", msg, places=pend[:5])
            extra.append(msg)
        if self.exact_fix and self.family == "rename" and tool == "edit_file" and \
                output.startswith(("error", "not answered again")):
            note = self._exact_fix(turn, args, output)        # arm C: after every other decision, changing none
            if note:
                extra.append(note)
            elif self.loop_fixes:
                note = self._recovery_fix(turn, args, output)
                if note:
                    extra.append(note)
        elif self.loop_fixes and tool == "edit_file" and output.startswith(("error", "not answered again")):
            note = self._recovery_fix(turn, args, output)     # F1: every family
            if note:
                extra.append(note)
        if self.delete_packet and self.loop_fixes and applied and not self._packet_sent and self.del_facts \
                and (self._packet_trigger == "call site" or self._pre_changed()):
            # D1 + D2: once, on whichever comes first: the first edit of a confirmed call site, or the edit that
            # removed the target from its file
            self._packet_trigger = self._packet_trigger or "deletion"
            extra.append(self._delete_packet(turn))
        if self._d3_on():
            note = self._timeout_note(turn, tool, output)  # D3
            if note:
                extra.append(note)
        if guard_note:
            extra.append(guard_note)
        return ("\n\n" + "\n\n".join(extra)) if extra else ""

    # ------------------------------------------------------------------ PRISM_GW_M: the live worklist
    LIVE_FULL, LIVE_LINES = 6, 20

    TEXT_MENTIONS_TITLE = "Text mentions (not resolved by code graph — check before done)"
    LIVE_TEXT_LINES = 12

    def note_text_mentions(self, items: list[dict]) -> None:
        """Keep the tier 1-3 text mentions `prism_find_references` listed (once per file and line)."""
        seen = {(x["file"], x["line"]) for x in self.text_mentions}
        for x in items:
            if x.get("tier") in ("T1", "T2", "T3") and (x["file"], x["line"]) not in seen:
                seen.add((x["file"], x["line"]))
                self.text_mentions.append(x)

    def open_text_mentions(self) -> list[dict]:
        """The text mentions whose original line is still in its file (unchanged: not handled yet)."""
        out, cache = [], {}
        for x in self.text_mentions:
            if x["file"] not in cache:
                cache[x["file"]] = {ln.strip() for ln in (self._text(x["file"]) or "").splitlines()}
            if (x.get("raw") or x["text"]) in cache[x["file"]]:
                out.append(x)
        return out

    STATUS_FULL_EVERY = 8

    def status(self) -> str:
        """The live worklist; with `delta_status` (Proposal 2), the full list only when due and a compact line
        otherwise (`_status_compact`)."""
        full = self._status_full()
        if not self.delta_status:
            return full
        self._st_calls += 1
        if not full:
            self._st_last_full_pend = None
            return ""
        pend = self.pending()
        ids = {self._place_id(f, ln) for f, ln in pend}
        extra = (len(self.changed()) if self.family != "delete" else 0, len(self.open_text_mentions()),
                 len(self.open_possible()) if self.uncertainty else 0, bool(self.pre_snapshot_pointer()) if self.loop_fixes else False)
        due = (self._st_last_full_pend is None or ids - self._st_last_full_pend or extra != self._st_last_extra
               or self._st_calls - (self._st_last_full_call or 0) >= self.STATUS_FULL_EVERY or not pend)
        if due:
            self._st_last_full_call, self._st_last_full_pend, self._st_last_extra = self._st_calls, ids, extra
            return full
        return self._status_compact(pend, len(self._st_last_full_pend - ids), self._st_calls - self._st_last_full_call)

    def _place_id(self, f: str, line: int):
        e = self.lines.get(f, {}).get(line)
        return (f, e["start"]) if e else (f, line)

    def _status_compact(self, pend, resolved: int, ago: int) -> str:
        from prism.gateway import snippet as sn
        f, line = pend[0]
        nxt = sn.one_line(self._text(f) or "", line) if line else f"  {f}: `{self.move['name']}` is not defined there yet"
        return (f"PRISM live worklist (compact; full list {ago} turn(s) ago, again every {self.STATUS_FULL_EVERY} "
                f"turns or when places are added): {self._phrase(len(pend))}"
                + (f"; {resolved} resolved since that list" if resolved else "") + f". Next: {f}\n{nxt}")

    def compact_reference_outputs(self, history: list[dict]) -> list[dict]:
        """Proposal 2: `prism_find_references` answers about the target, followed by an applied edit, become a pointer
        to the live worklist (which holds every place, as it reads now). Other entries are returned as they are."""
        if not self.compact_references:
            return history
        if self.target is None or not self._applied_turns:
            return self._drop_superseded_notes(history)
        out = []
        for m in history:
            if m.get("tool_output") and m.get("tool") == "prism_find_references" and \
                    any(t > m.get("turn", 0) for t in self._applied_turns):
                sym = str((m.get("args") or {}).get("symbol", ""))
                if sym not in self._ref_target_cache:
                    try:
                        self._ref_target_cache[sym] = self.refs(sym)["target"]
                    except Exception:  # noqa: BLE001
                        self._ref_target_cache[sym] = None
                if self._ref_target_cache[sym] == self.target:
                    m = {**m, "content": f"(PRISM: this list of the places of `{self.target}` is now tracked by the live "
                                         f"worklist at the end of the prompt, as they read now; "
                                         f"prism_find_references(\"{self.target}\") lists them all again.)"}
            out.append(m)
        return self._drop_superseded_notes(out)

    _CHECK_NOTE = re.compile(r"\n\n(PRISM check(?: after this edit \(not blocking\))?:.*?)(?=\n\nPRISM |\Z)", re.S)
    _LEFT_NOTE = re.compile(r"\n\nPRISM gateway: \d+ place\(s\) left[^\n]*\(live worklist at the end of the prompt\)\.")

    def _drop_superseded_notes(self, history: list[dict]) -> list[dict]:
        """Proposal 2: in tool outputs before the newest one that carries the same kind of note, the post-edit check's
        note and the worklist's "N place(s) left" line are dropped (the newest note and the live worklist hold the
        current state: open problems, places left)."""
        last_check = max((i for i, m in enumerate(history) if m.get("tool_output") and "PRISM check" in m["content"]),
                         default=None)
        last_left = max((i for i, m in enumerate(history) if m.get("tool_output") and self._LEFT_NOTE.search(m["content"])),
                        default=None)
        out = []
        for i, m in enumerate(history):
            if m.get("tool_output"):
                c = m["content"]
                if last_check is not None and i < last_check and "PRISM check" in c:
                    c = self._CHECK_NOTE.sub("", c)
                if last_left is not None and i < last_left:
                    c = self._LEFT_NOTE.sub("", c)
                if c != m["content"]:
                    m = {**m, "content": c}
            out.append(m)
        return out

    def _status_full(self) -> str:
        """The live worklist (`live_worklist` only): the places still pending, each as its current statement with a
        unique-target hint (the first `LIVE_FULL`), then one line each (up to `LIVE_LINES`); look-alikes changed;
        open possible references. Shown once the agent has asked for the references or applied an edit. Empty when
        there is nothing to show."""
        if not self.live_worklist or self.target is None or not (self.refs_asked or self.edits_applied):
            return ""
        from prism.gateway import snippet as sn
        pend = self.pending()
        chg = self.changed() if self.family != "delete" else []
        poss = self.open_possible() if self.uncertainty else []
        tmo = self.open_text_mentions()
        ptr = self.pre_snapshot_pointer() if self.loop_fixes else ""
        if not (pend or chg or tmo):
            return ptr
        out = [f"PRISM live worklist (rebuilt every turn; earlier lists are out of date): {self._phrase(len(pend))}"
               + (":" if pend else ".")]
        shown_file = None
        for i, (f, line) in enumerate(pend[: self.LIVE_LINES]):
            if line == 0:
                out.append(f"  {f}: `{self.move['name']}` is not defined there yet")
                continue
            text = self._text(f) or ""
            snip = sn.snippet(text, line, max_lines=3)
            if f != shown_file:
                out.append(f"{f}")
                shown_file = f
            if i < self.LIVE_FULL:
                out += sn.render(f, snip, show_path=False)
            else:
                out.append(sn.one_line(text, line))
        if len(pend) > self.LIVE_LINES:
            out.append(f"  ... and {len(pend) - self.LIVE_LINES} more")
        if chg:
            out.append(f"{len(chg)} use(s) of `{self.leaf}` that belong to other objects were changed (restore them):")
            out.append(self._listing(chg))
        if poss:
            out.append(f"{len(poss)} possible reference(s) PRISM could not confirm (not counted above; check each):")
            for f, ln, e in poss[:5]:
                t = (self._text(f) or "").splitlines()
                src = self._shown(t[ln - 1]) if 0 < ln <= len(t) else "(line removed)"
                out.append(f"  {f}:{abs(ln)}: {src}  [{e['reason']}{'; changed' if e['edited'] else ''}]")
        if tmo:
            out.append(f"{self.TEXT_MENTIONS_TITLE} ({len(tmo)}):")
            out += [f"  {x['file']}:{x['line']} [{x['kind']}]: {x['text']}" for x in tmo[: self.LIVE_TEXT_LINES]]
            if len(tmo) > self.LIVE_TEXT_LINES:
                out.append(f"  ... and {len(tmo) - self.LIVE_TEXT_LINES} more")
        if ptr:
            out.append(ptr)
        return "\n".join(out)

    # ------------------------------------------------------------------ arm C: the exact replacement
    # ------------------------------------------------------------------ PRISM_GW_N: F1-F3 (LOOP_AUDIT.md)
    def _place_text(self, f: str, line: int) -> tuple[str, int, int, int, int] | None:
        """(the whole statement holding `line` as the file has it now, its first line, its last line, how often that
        text occurs in the file (edit_file's count, overlapping), which occurrence this one is)."""
        from prism.gateway import snippet as sn
        text = self._text(f)
        if text is None:
            return None
        lines = text.splitlines()
        if not 0 < line <= len(lines):
            return None
        lo, hi = sn.statement_span(text, line)
        old = "\n".join(lines[lo - 1:hi])
        offs = _all_offsets(text, old)
        start = sum(len(x) + 1 for x in lines[:lo - 1])
        k = offs.index(start) + 1 if start in offs else 1
        return old, lo, hi, len(offs), k

    def _recovery_fix(self, turn: int, args: dict, output: str, record: bool = True) -> str | None:
        """F1: after a failed `edit_file`, the nearest pending place in that file (else the next one anywhere) as an
        exact, unique `old`; and where the agent's own `old` occurs in the file now. Guidance only."""
        f = str(args.get("path", "")).replace("\\", "/").removeprefix("./")
        text = self._text(f)
        if self.target is None or text is None:
            return None
        own = str(args.get("old", ""))
        own_at = [text.count("\n", 0, o) + 1 for o in _all_offsets(text, own)] if own else []
        pend = self.pending()
        here = [ln for pf, ln in pend if pf == f and ln > 0]
        m = re.search(r"\b(?:at|from) lines? (\d+)", output)
        ref = int(m.group(1)) if m else (own_at[0] if own_at else None)
        parts = [f"{PREFIX}the edit was not applied."]
        occ = args.get("occurrence")
        if own and isinstance(occ, int) and len(own_at) < occ:
            where = ", ".join(map(str, own_at[:6])) if own_at else "nowhere"
            parts.append(f"Your `old` occurs {len(own_at)} time(s) in {f} now (line(s) {where}), so occurrence {occ} "
                         f"does not exist" + (f"; 1 copy remains, at line {own_at[0]}: use occurrence 1 or leave "
                                               f"`occurrence` out." if len(own_at) == 1 else "."))
        if here:
            line = min(here, key=lambda ln: (abs(ln - ref), ln)) if ref is not None else here[0]
            pf = f
        elif pend:
            pf, line = next((p for p in pend if p[1] > 0), (None, None))
            if pf is None:
                return " ".join(parts) if len(parts) > 1 else None
            parts.append(f"No place is left in {f}.")
        else:
            return " ".join(parts) if len(parts) > 1 else None
        got = self._place_text(pf, line)
        if got is None:
            return " ".join(parts) if len(parts) > 1 else None
        old, lo, hi, count, k = got
        count_note = ("it occurs once in the file: leave `occurrence` out" if count == 1 else
                      f"it occurs {count} times in the file; this place is occurrence {k}: pass \"occurrence\": {k}")
        parts.append(f"The nearest place still to change is {pf}:{line}" + (f" (statement {lo}-{hi})" if hi > lo else "")
                     + f"; its exact current text, to copy as `old` (the whole statement with its indentation; the "
                       f"quotes are JSON's) - {count_note}:\nold: {json.dumps(old, ensure_ascii=False)}")
        msg = " ".join(parts[:-1]) + "\n" + parts[-1]
        if record:
            self._add(turn, "recovery_fix", msg, key=self._key("edit_file", args), places=[(pf, line)])
        return msg

    def _numeric_repeat(self, args: dict) -> bool:
        """F3: this call's `old` and `new` failed on each of the last 2 edit_file calls, and only a number changed."""
        sig = _edit_sig(args)
        last = self._failed_edits[-2:]
        # the call that drops the number (what the note advises) always goes through, and so does any call that would
        # succeed on the file as it is now: only a call bound to fail again is held back
        if not (bool(sig[3]) and len(last) == 2 and all(x[:3] == sig[:3] for x in last)
                and any(x[3] != sig[3] for x in last)):
            return False
        text = self._text(sig[0].replace("\\", "/").removeprefix("./"))
        if text is None:
            return False
        count, occ = len(_all_offsets(text, sig[1])), args.get("occurrence")
        return count == 0 or (isinstance(occ, int) and not 1 <= occ <= count) or (occ is None and count > 1)

    def _numeric_loop_note(self, args: dict) -> str:
        head = (f"{PREFIX}not sent: the last 2 edits with this same `old` and `new` failed and only "
                f"{', '.join(sorted(k for k, v in args.items() if isinstance(v, int) and not isinstance(v, bool))) or 'a number'}"
                f" changed; changing the number again fails the same way.")
        note = self._recovery_fix(0, args, "", record=False) or ""
        lead = PREFIX + "the edit was not applied."
        body = note[len(lead):].strip() if note.startswith(lead) else note
        return head + ("\n" + body if body else "")

    def capture_pre_snapshot(self) -> None:
        """F2: the target's code as it is now (before the agent's first call), its callers and its callees."""
        if self.target is None:
            return
        try:
            d = self.refs(self.target)
        except Exception:                             # noqa: BLE001 - no snapshot, nothing else changes
            return
        own, def_line = d.get("file"), d.get("def_line")
        text = self._text(own) if own else None
        if not text or not def_line:
            return
        import ast as _ast
        try:
            tree = _ast.parse(text)
        except SyntaxError:
            return
        node = next((x for x in _ast.walk(tree) if isinstance(x, (_ast.FunctionDef, _ast.AsyncFunctionDef,
                                                                     _ast.ClassDef)) and x.lineno == def_line), None)
        if node is None:
            return
        lo = min([dd.lineno for dd in node.decorator_list] + [node.lineno])
        hi = node.end_lineno or node.lineno
        lines = text.splitlines()
        callees = []
        for x in _ast.walk(node):
            if isinstance(x, _ast.Call):
                nm = x.func.id if isinstance(x.func, _ast.Name) else (x.func.attr if isinstance(x.func, _ast.Attribute)
                                                                      else None)
                if nm and nm not in callees:
                    callees.append(nm)
        callers = []
        for (f, line, _c), (label, where) in sorted(d["rows"].items()):
            if label != "definition" and not label.startswith("import") and (f, line, where) not in callers:
                callers.append((f, line, where))
        body_lo = node.body[0].lineno if node.body else hi
        self.pre_snapshot = {"qname": d["target"], "file": own, "lo": lo, "hi": hi,
                             "code": "\n".join(lines[lo - 1:hi]), "header": lines[node.lineno - 1],
                             "body": "\n".join(lines[body_lo - 1:hi]),
                             "callers": callers, "callees": callees[:12]}

    def _pre_changed(self) -> bool:
        """The target's definition is gone from its file (deleted or moved away): no `def`/`class` of its name is left
        there, and its original body is not there either (a renamed definition keeps its body). A definition that is
        still there, edited or renamed, is read from the file as usual."""
        p = self.pre_snapshot
        if not p:
            return False
        now = self._text(p["file"])
        if now is None:
            return True
        leaf = p["qname"].rsplit(".", 1)[-1]
        named = re.search(rf"^[ \t]*(?:async[ \t]+def|def|class)[ \t]+{re.escape(leaf)}\b", now, re.M)
        return not named and p.get("body", "") not in now

    def pre_snapshot_pointer(self) -> str:
        """F2: one line, once the target's definition is gone from its file."""
        p = self.pre_snapshot
        if not p or not self._pre_changed():
            return ""
        return (f"Pre-edit snapshot: `{p['qname']}` is no longer in {p['file']}; prism_read_code(\"{p['qname']}\") "
                f"shows its original code, its {len(p['callers'])} use(s) and what it calls.")

    PRE_BODY_LINES = 30

    def after_rejection(self, turn: int, verdict: str) -> str:
        """What PRISM adds to a rejected `done` when no place it tracks is left (empty otherwise):
        - F2, the check names failing tests: the agent's own edits as they read now (outside tests first) and, once
          the target's definition is gone, its pre-edit code (at most `PRE_BODY_LINES` lines) next to them;
        - F5, the check counts remaining calls or uses: the candidates PRISM did not resolve (`_unresolved_note`), calls
          on standard-library names apart."""
        if not self.loop_fixes or self.target is None or self.pending():
            return ""
        parts = []
        if re.search(r"now fail|fails to load|fail to load|tests? .*fail", verdict):
            parts.append(self._test_checklist(turn))
        if re.search(r"\d+ (?:call|use|import)\(s\)[^\n]*still|still used in \d+ place", verdict):
            note = self._unresolved_note(turn)
            if note:
                parts.append(note)
        return "\n\n".join(p for p in parts if p)

    def _pre_body(self) -> list[str]:
        """F2 (bounded): the target's pre-edit code, numbered as it was, once its definition is gone."""
        p = self.pre_snapshot
        if not p or not self._pre_changed():
            return []
        code = p["code"].split("\n")
        cap = self.PACKET_BODY_LINES if self.delete_packet else self.PRE_BODY_LINES
        out = [f"`{p['qname']}` as it was before your edits ({p['file']}:{p['lo']}-{p['hi']}, PRISM's pre-edit "
               f"snapshot); compare each replacement with it:"]
        out += [f"  {i}\t{ln}" for i, ln in enumerate(code[:cap], p["lo"])]
        if len(code) > cap:
            out.append(f"  … ({len(code) - cap} more line(s); prism_read_code(\"{p['qname']}\") "
                       f"shows them all)")
        return out

    # ------------------------------------------------------------------ the Delete-packet prototype (D1-D3)
    PACKET_BODY_LINES = 200     # D1: the deleted code is shown whole up to this many lines (a guard, not a summary)
    PACKET_DEPS = 16            # D1: names it used, listed
    PACKET_HELPER_LINES = 12    # D1: a same-file helper's code is shown whole up to this many lines, else its header
    PACKET_HOMONYMS = 6         # D2: other definitions with the target's name, listed
    PACKET_EDITS = 8            # D1: the agent's own edits so far, listed
    TIMEOUT_RANGES = 8          # D3: changed source ranges listed

    def capture_delete_facts(self) -> None:
        """D1/D2, on the start state (after `capture_pre_snapshot`): what the delete task's target uses and other
        definitions with its name. Nothing is shown until the target is removed from its file."""
        p = self.pre_snapshot
        if not (self.delete_packet and p and self.family == "delete"):
            return
        text = self._text(p["file"]) or ""
        tree = _tree(text)
        if tree is None:
            return
        leaf = p["qname"].rsplit(".", 1)[-1]
        node = next((x for x in ast.walk(tree) if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                     and x.name == leaf and p["lo"] <= x.lineno <= p["hi"]), None)
        if node is None:
            return
        lines = text.splitlines()
        imports, defs, consts = {}, {}, {}

        def scan(body):                                    # module level, and inside `if` / `try` blocks there
            for st in body:
                if isinstance(st, (ast.Import, ast.ImportFrom)):
                    seg = " ".join((ast.get_source_segment(text, st) or "").split())
                    for a in st.names:
                        bound = a.asname or a.name.split(".")[0]
                        imports.setdefault(bound, (st.lineno, seg[:160]))
                elif isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    defs.setdefault(st.name, st)
                elif isinstance(st, (ast.Assign, ast.AnnAssign)):
                    for t in (st.targets if isinstance(st, ast.Assign) else [st.target]):
                        if isinstance(t, ast.Name):
                            consts.setdefault(t.id, st)
                elif isinstance(st, ast.If):
                    scan(st.body + st.orelse)
                elif isinstance(st, ast.Try):
                    scan(st.body + [x for h in st.handlers for x in h.body] + st.orelse + st.finalbody)
        scan(tree.body)
        local = {a.arg for a in ast.walk(node.args) if isinstance(a, ast.arg)} if not isinstance(node, ast.ClassDef) else set()
        local |= {x.id for x in ast.walk(node) if isinstance(x, ast.Name) and isinstance(x.ctx, (ast.Store, ast.Del))}
        local |= {x.name for x in ast.walk(node) if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef,
                                                                   ast.ClassDef)) and x is not node}
        import builtins
        used = []
        for x in ast.walk(node):
            if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load) and x.id not in local and x.id != leaf \
                    and not hasattr(builtins, x.id) and x.id not in used:
                used.append(x.id)
        used.sort(key=lambda nm: min(x.lineno for x in ast.walk(node) if isinstance(x, ast.Name) and x.id == nm))
        deps, seen_stmt = [], set()
        for nm in used:
            if nm in imports:
                ln, seg = imports[nm]
                if ln in seen_stmt:
                    continue
                seen_stmt.add(ln)
                deps.append({"kind": "import", "names": [nm], "file": p["file"], "line": ln, "text": seg})
            elif nm in defs:
                d = defs[nm]
                head_end = d.body[0].lineno - 1 if d.body else d.lineno
                code = lines[d.lineno - 1:(d.end_lineno or d.lineno)]
                short = len(code) <= self.PACKET_HELPER_LINES
                deps.append({"kind": "helper", "names": [nm], "file": p["file"], "line": d.lineno,
                             "text": "\n".join(code if short else lines[d.lineno - 1:max(head_end, d.lineno)]),
                             "whole": short})
            elif nm in consts:
                st = consts[nm]
                deps.append({"kind": "constant", "names": [nm], "file": p["file"], "line": st.lineno,
                             "text": lines[st.lineno - 1].strip()[:160]})
        for dd in deps:                                    # an import statement: every name the body uses from it
            if dd["kind"] == "import":
                dd["names"] = [nm for nm in used if imports.get(nm, (None,))[0] == dd["line"]]
        facts = {}
        if self.symbol_facts is not None:
            try:
                facts = self.symbol_facts(p["qname"]) or {}
            except Exception:                              # noqa: BLE001 - the index's part is left out
                facts = {}
        for c in facts.get("callees", []):                 # what PRISM's graph resolved the body's calls to
            if c["file"] == p["file"] and c["qname"].rsplit(".", 1)[-1] in defs:
                continue                                   # a same-file helper: listed above
            src = (self._text(c["file"]) or "").splitlines()
            ln = c.get("line") or 0
            deps.append({"kind": "callee", "names": [c["qname"]], "file": c["file"], "line": ln,
                         "text": src[ln - 1].strip()[:160] if 0 < ln <= len(src) else ""})
        if "homonyms" in facts:
            homs = [(h["file"], h.get("line") or 0, h["qname"]) for h in facts["homonyms"]]
        else:                                              # no index given: definitions found by their text
            r = subprocess.run(["git", "-C", self.root, "grep", "-n", "-I", "-E",
                                rf"^\s*(async\s+)?def\s+{re.escape(leaf)}\b", "--", "*.py"],
                               capture_output=True, text=True, errors="replace")
            homs = []
            for row in r.stdout.splitlines():
                f, ln, _t = row.split(":", 2)
                homs.append((f, int(ln), f"{f}:{ln}"))
        hom_out = []
        for f, ln, q in sorted(set(homs)):
            if q == p["qname"] or (f == p["file"] and p["lo"] <= ln <= p["hi"]) or self.is_test(f) \
                    or "/.r3-" in f or f.startswith(".r3-"):
                continue
            src = (self._text(f) or "").splitlines()
            hom_out.append({"qname": q, "file": f, "line": ln,
                            "text": src[ln - 1].strip()[:160] if 0 < ln <= len(src) else ""})
        self.del_facts = {"deps": deps, "homonyms": hom_out}

    def _d3_on(self) -> bool:
        return self.delete_packet or self.timeout_warning

    def _touches_call_site(self, f: str, before: str | None, after: str) -> bool:
        """D1's early trigger: an applied edit of `f` changed or removed a line that holds one of PRISM's confirmed
        uses of the target (not its definition, an import or an export), as the lines were numbered before the edit."""
        if before is None or not self._call_starts:
            return False
        tracked = {ln for ln, e in self.lines.get(f, {}).items()
                   if e["kind"] == "place" and (f, e["start"]) in self._call_starts}
        if not tracked:
            return False
        for tag, i1, i2, _j1, _j2 in difflib.SequenceMatcher(None, before.splitlines(), after.splitlines(),
                                                              autojunk=False).get_opcodes():
            if tag in ("replace", "delete") and any(i1 < ln <= i2 for ln in tracked):
                return True
        return False

    def _delete_packet(self, turn: int) -> str:
        """D1 + D2 (once): on the first edit of a confirmed call site, or on the edit that removed the target."""
        self._packet_sent = True
        p, facts = self.pre_snapshot, self.del_facts
        code = p["code"].split("\n")
        if self._packet_trigger == "call site" and not self._pre_changed():
            out = [f"{PREFIX}you are replacing a use of `{p['qname']}`, which this task removes. Every use you replace "
                   f"must still do what it did. Its full code ({p['file']}:{p['lo']}-{p['hi']}, as it was at the start):"]
        else:
            out = [f"{PREFIX}`{p['qname']}` is no longer in {p['file']}. Every use you replace must still do what it "
                   f"did. Its full code before your edit ({p['file']}:{p['lo']}-{p['hi']}):"]
        out += [f"  {i}\t{ln}" for i, ln in enumerate(code[:self.PACKET_BODY_LINES], p["lo"])]
        if len(code) > self.PACKET_BODY_LINES:
            out.append(f"  … ({len(code) - self.PACKET_BODY_LINES} more line(s); prism_read_code(\"{p['qname']}\"))")
        deps = facts["deps"]
        if deps:
            out.append("What it used, as PRISM resolved it before your edit (code that replaces it at a call site "
                       "needs the same names, imported in that file):")
            for d in deps[:self.PACKET_DEPS]:
                names = ", ".join(f"`{n}`" for n in d["names"])
                if d["kind"] == "import":
                    out.append(f"  - {names}: imported at {d['file']}:{d['line']}: {d['text']}")
                elif d["kind"] == "constant":
                    out.append(f"  - {names}: defined at {d['file']}:{d['line']}: {d['text']}")
                elif d["kind"] == "callee":
                    out.append(f"  - calls {names}, {d['file']}:{d['line']}: {d['text']}")
                else:
                    body = d["text"].split("\n")
                    out.append(f"  - {names}: a helper in the same file, {d['file']}:{d['line']}"
                               + (":" if d.get("whole") else " (its header):"))
                    out += [f"      {x}" for x in body]
            if len(deps) > self.PACKET_DEPS:
                out.append(f"  ... and {len(deps) - self.PACKET_DEPS} more")
        homs = facts["homonyms"]
        if homs:
            out.append(f"Other definitions named `{self.leaf}` in the repository (test files left out). One may already "
                       f"do what the deleted code did; read it before you choose between importing it and rewriting the "
                       f"code at each call site:")
            out += [f"  - {h['file']}:{h['line']}: {h['text']}" for h in homs[:self.PACKET_HOMONYMS]]
            if len(homs) > self.PACKET_HOMONYMS:
                out.append(f"  ... and {len(homs) - self.PACKET_HOMONYMS} more")
        seen, rows = set(), []
        for f, raw, note in self.edit_log:
            if self.is_test(f) or note:                 # a pure removal (the target's own) is not a replacement
                continue
            now = (self._text(f) or "").splitlines()
            ln = next((i for i, x in enumerate(now, 1) if x == raw and (f, i) not in seen), None)
            if ln is not None:
                seen.add((f, ln))
                rows.append((f, ln, raw))
        if rows:
            out.append("Your edits so far outside tests, as they read now (compare each with the code above):")
            out += [f"  - {f}:{ln}: {self._shown(raw, 120)}" for f, ln, raw in rows[:self.PACKET_EDITS]]
        msg = "\n".join(out)
        i = self._add(turn, "delete_packet", msg, places=[(h["file"], h["line"]) for h in homs[:self.PACKET_HOMONYMS]])
        self.interventions[i]["trigger"] = self._packet_trigger
        return msg

    _TIMEOUT = re.compile(r"(?:produced no results \(exit 124\)|it was stopped after \d|\(stopped after \d+ ?s\))")

    def _source_changes(self) -> list[tuple[str, int, int, list[str], int]]:
        """(file, first line, last line, the changed lines as they read now, lines removed) for each range of a non-test
        Python file that differs from its text before the run's first edit of it; ranges at most 2 lines apart are
        merged. A pure removal is a range of no lines at the line after it."""
        out = []
        for f in sorted(self._orig):
            if self.is_test(f) or not f.endswith(".py"):
                continue
            now = self._text(f)
            if now is None or now == self._orig[f]:
                continue
            b = now.splitlines()
            spans: list[list] = []                       # [first, last (inclusive, first - 1 if none), removed]
            for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, self._orig[f].splitlines(), b,
                                                                autojunk=False).get_opcodes():
                if tag == "equal":
                    continue
                gone = max(0, (i2 - i1) - (j2 - j1))
                if spans and j1 + 1 <= spans[-1][1] + 3:
                    spans[-1][1] = max(spans[-1][1], j2)
                    spans[-1][2] += gone
                else:
                    spans.append([j1 + 1, j2, gone])
            out += [(f, lo, hi, b[lo - 1:hi], gone) for lo, hi, gone in spans]
        return out

    def _timeout_note(self, turn: int, tool: str, output: str) -> str:
        """D3: a `run_tests` answer that says the run was stopped, after source files changed."""
        if tool != "run_tests" or not self._TIMEOUT.search(output or ""):
            return ""
        ranges = self._source_changes()
        if not ranges:
            return ""
        key = tuple((f, a, b, g) for f, a, b, _x, g in ranges)
        if key == self._last_timeout:
            msg = (f"{PREFIX}the test run was stopped again, with the same source changes as before (listed in the "
                   f"earlier note); a hang points to how that code behaves now.")
            self._add(turn, "timeout_source_diff", msg)
            return msg
        self._last_timeout = key
        out = [f"{PREFIX}the test run was stopped (timeout) after you changed source files. A test that hangs usually "
               f"means changed source code now behaves differently (it waits, loops, or starts something that never "
               f"comes up), not that the test file is wrong. Your source changes, as they read now:"]
        for f, a, b, now, gone in ranges[:self.TIMEOUT_RANGES]:
            removed = f"{gone} line(s) removed" if gone else ""
            text = [x for x in now if x.strip()]
            if not text:
                out.append(f"  - {f}:{a}: {removed or 'blank line(s)'} here")
                continue
            out.append(f"  - {f}:{a}" + (f"-{b}" if b > a else "") + (f" ({removed})" if removed else "") + ":")
            out += [f"      {self._shown(x, 120)}" for x in text[:3]]
            if len(text) > 3:
                out.append("      …")
        if len(ranges) > self.TIMEOUT_RANGES:
            out.append(f"  ... and {len(ranges) - self.TIMEOUT_RANGES} more range(s)")
        msg = "\n".join(out)
        self._add(turn, "timeout_source_diff", msg, places=[(f, a) for f, a, *_x in ranges[:self.TIMEOUT_RANGES]])
        return msg

    def _unresolved_note(self, turn: int) -> str:
        """F5: the done check still counts calls or uses that no place PRISM tracks covers. The candidates PRISM did
        not resolve, as they read now: its possible references not edited yet and, for a signature change, every call
        of the name that still passes the parameter positionally (the check's own rule), in every file that has the
        name (`git grep`, only when done is rejected). Calls whose receiver is visibly a standard-library name in that
        file are listed apart: they are not the target, but a check that matches the call's name counts them too."""
        cands: dict[tuple[str, int], str] = {}
        for f, ln, e in self.open_possible():
            if ln > 0 and not e["edited"]:
                cands[(f, ln)] = e.get("reason") or "possible reference"
        if self.family == "signature" and self.limit is not None:
            files = {self.own} | set(self.lines) | set(self.possible) | self._files_with_word()
            for f in sorted(x for x in files if x and x.endswith(".py")):
                text = self._text(f)
                tree = _tree(text) if text else None
                for ln in sorted(_call_lines(tree, self.leaf, self.limit)):
                    cands.setdefault((f, ln), f"passes `{self.param}` positionally")
        kept, dropped = [], []
        stdlib_names: dict[str, set] = {}
        for (f, ln), why in sorted(cands.items(), key=lambda kv: (kv[0][0] != self.own, self.is_test(kv[0][0]), kv[0])):
            text = self._text(f) or ""
            if f not in stdlib_names:
                stdlib_names[f] = _stdlib_bound_names(_tree(text))
            root = _receiver_root(_tree(text), self.leaf, ln)
            (dropped if root in stdlib_names[f] else kept).append((f, ln, why, root))
        if not kept and not dropped:
            return ""
        lines = (self._text(kept[0][0]) or "").splitlines() if kept else []
        what = (f"calls of `{self.leaf}` that pass `{self.param}` positionally" if self.family == "signature"
                else f"uses of `{self.leaf}`")
        out = [f"{PREFIX}the done check still counts {what} that no place PRISM tracks covers. PRISM did not resolve "
               f"these (their receiver's type is unknown); as they read now, check each:"]
        for f, ln, why, _r in kept[:10]:
            src = (self._text(f) or "").splitlines()
            out.append(f"  {f}:{ln}: {self._shown(src[ln - 1], 110) if 0 < ln <= len(src) else ''}  [{why}]")
        if len(kept) > 10:
            out.append(f"  ... and {len(kept) - 10} more")
        if dropped:
            roots = sorted({r for *_x, r in dropped})
            out.append(f"Apart: {len(dropped)} call(s) on standard-library names ({', '.join(roots[:4])}). They are other "
                       f"objects' `{self.leaf}`, not the target, but the done check counts them too (it matches the "
                       f"name); change only these lines, not other `{self.leaf}` calls:")
            for f, ln, _why, _r in dropped[:10]:
                src = (self._text(f) or "").splitlines()
                out.append(f"  {f}:{ln}: {self._shown(src[ln - 1], 110) if 0 < ln <= len(src) else ''}")
            if len(dropped) > 10:
                out.append(f"  ... and {len(dropped) - 10} more")
        msg = "\n".join(out)
        self._add(turn, "unresolved_candidates", msg, places=[(f, ln) for f, ln, _w, _r in kept[:10]])
        return msg

    def _test_checklist(self, turn: int) -> str:
        seen, rows = set(), []
        for f, raw, note in reversed(self.edit_log):            # the most recent edits first
            text = self._text(f)
            if text is None:
                continue
            ln = next((i for i, x in enumerate(text.splitlines(), 1) if x == raw and (f, i) not in seen), None)
            if ln is None:                                       # overwritten by a later edit: that one is listed
                continue
            seen.add((f, ln))
            rows.append((self.is_test(f), f, ln, raw + (f"  ({note})" if note else "")))
        rows.sort(key=lambda r: (r[0], r[1], r[2]))
        out = [f"{PREFIX}the done check failed on tests although no place PRISM tracks is left. The failures may come "
               f"from how you replaced the uses of `{self.leaf}`, not from the test files. Your own edits, as they read "
               f"now (outside tests first); check that each does what the code before it did:"]
        out += [f"  {f}:{ln}: {self._shown(raw, 120)}" for _t, f, ln, raw in rows[:8]]
        if len(rows) > 8:
            out.append(f"  ... and {len(rows) - 8} more")
        body = self._pre_body()
        if body:
            out += body
        elif self.pre_snapshot:
            out.append(f"prism_read_code(\"{self.pre_snapshot['qname']}\") shows its code as it was before your edits.")
        msg = "\n".join(out)
        self._add(turn, "self_edit_checklist", msg, places=[(f, ln) for _t, f, ln, _r in rows[:8]])
        return msg

    def _exact_fix(self, turn: int, args: dict, output: str) -> str | None:
        """Arm C (Phase 3b): after an `edit_file` the tool refused (its error, or the loop breaker's refusal of a
        repeated call), the exact `old` and `new` for the nearest pending place in that file. Guidance only: no file
        is changed and no other decision depends on it. None (no note) when no place qualifies unambiguously:
        - a place qualifies when every use of the name on its line is the target's (no look-alike use to keep), its
          whole line occurs exactly once in the file (so `old` matches once), and the task's new name is known;
        - the reference point is the line the tool's error names ("at line N", "from line N"); for a loop refusal, the
          line of the last note given for the same call; with neither, a note only if one place qualifies;
        - two qualifying places at the same distance from the reference point: no note (ambiguous)."""
        f = str(args.get("path", "")).replace("\\", "/").removeprefix("./")
        key = self._key("edit_file", args)
        text = self._text(f)
        if self.new_name is None or text is None or f not in self.lines:
            return None
        lines = text.splitlines()
        status = self._status(f, text)
        cands = []
        for line, s in sorted(status.items()):
            e = self.lines[f][line]
            if s != "pending" or e["kind"] != "place" or e["keep"] != 0 or not 0 < line <= len(lines):
                continue
            raw = lines[line - 1]
            new = re.sub(rf"\b{re.escape(self.leaf)}\b", self.new_name, raw)
            if new != raw and text.count(raw) == 1:
                cands.append((line, raw, new))
        if not cands:
            return None
        m = re.search(r"\b(?:at|from) line (\d+)", output)
        ref = int(m.group(1)) if m else None
        if ref is None:
            prev = next((iv for iv in reversed(self.interventions) if iv["type"] == "exact_fix" and iv["key"] == key),
                        None)
            ref = int(prev["places"][0].rsplit(":", 1)[1]) if prev else None
        if ref is None:
            if len(cands) != 1:
                return None
            pick = cands[0]
        else:
            cands.sort(key=lambda c: (abs(c[0] - ref), c[0]))
            if len(cands) > 1 and abs(cands[0][0] - ref) == abs(cands[1][0] - ref):
                return None
            pick = cands[0]
        line, raw, new = pick
        msg = (f"{PREFIX}the exact text for the nearest place that still uses `{self.leaf}` for `{self.target}`, "
               f"{f}:{line}. To change it, call edit_file with exactly these as `old` and `new` (each is the whole "
               f"line, its indentation included; the quotes are JSON's, not part of the text):\n"
               f"old: {json.dumps(raw, ensure_ascii=False)}\nnew: {json.dumps(new, ensure_ascii=False)}")
        i = self._add(turn, "exact_fix", msg, key=key, places=[(f, line)])
        self.interventions[i].update({
            "warning_type": "actionable_correction", "refusal": output[:300],
            "refused_old": str(args.get("old", ""))[:300], "fix_old": raw, "fix_new": new, "response": None,
            "_entry": self.lines[f][line], "_file": f})
        return msg

    def _entry_done(self, iv: dict) -> bool:
        """Whether the place an `exact_fix` note named is done now (followed through edits by its tracked entry)."""
        f = iv["_file"]
        for line, e in self.lines.get(f, {}).items():
            if e is iv["_entry"]:
                return self._status(f).get(line) == "done"
        return True                                   # the line was deleted

    def _suggest(self, turn: int) -> str:
        self.suggested += 1
        files = len({f for f in self.lines for e in self.lines[f].values() if e["kind"] == "place"})
        looks = sum(1 for f in self.lines for e in self.lines[f].values() if e["kind"] == "lookalike")
        if self.family in ("signature", "move"):
            msg = (f"{PREFIX}this task changes {self.places_total} place(s) in {files} file(s) for `{self.target}`. "
                   f"prism_find_references(\"{self.target}\") lists every one of its uses, each at its line.")
        else:
            msg = (f"{PREFIX}`{self.target}` is used at {self.places_total} place(s) in {files} file(s); {looks} other "
                   f"line(s) use the name `{self.leaf}` for other objects. prism_find_references(\"{self.target}\") "
                   f"lists every one of its uses, each at its line.")
        self._add(turn, "suggest_tool", msg)
        return msg

    # ------------------------------------------------------------------ the end
    def finish(self) -> dict:
        """The gateway's record of the run: every intervention with its outcome, and the places' final state."""
        pend, chg = set(self.pending()), set(self.changed())
        for iv in self.interventions:
            if iv["outcome"] is None:
                iv["outcome"] = "prevented" if iv["blocking"] else (
                    "followed" if iv["type"] == "search_augment" else "ignored")
            if iv["type"] == "exact_fix" and iv.get("response") is None:
                iv["response"] = "none"
            iv["places_ok"] = (not (set(iv["_track"]) & pend) and not (set(iv["_track_look"]) & chg)) \
                if (iv["_track"] or iv["_track_look"]) else None
        ivs = [{k: v for k, v in iv.items() if not k.startswith("_")} for iv in self.interventions]
        count = lambda pred: sum(1 for iv in ivs if pred(iv))
        return {
            "target": self.target, "error": self.error, "places": getattr(self, "places_total", 0),
            "lookalikes": sum(1 for f in self.lines for e in self.lines[f].values() if e["kind"] == "lookalike"),
            "pending_at_end": len(pend), "lookalikes_changed_at_end": len(chg),
            **({"start_places": self.start_places} if self.families else {}),
            "interventions": len(ivs),
            "prevented_tool_calls": count(lambda iv: iv["type"] == "block_done" and iv["outcome"] == "prevented"),
            "prevented_edits": count(lambda iv: iv["type"] in ("block_lookalike", "block_syntax")
                                     and iv["outcome"] == "prevented"),
            "ignored": count(lambda iv: iv["outcome"] == "ignored"),
            "followed": count(lambda iv: iv["outcome"] == "followed"),
            "by_type": {t: count(lambda iv, t=t: iv["type"] == t) for t in sorted({iv["type"] for iv in ivs})},
            "log": ivs,
        }
