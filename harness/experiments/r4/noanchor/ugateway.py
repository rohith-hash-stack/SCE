"""Arm PRISM_GW_U's gateway: arm R's gateway with a mutable target and no prompt parsing (NO_ANCHOR_DESIGN.md §1.3,
§16.2). It composes the frozen `prism.gateway.Gateway`; nothing in `src/prism` is changed.

- **No prompt parsing.** The task prompt is never read: the base gateway is built with an empty prompt, so it has no
  target and gives what arm R gives every task: the post-edit static guard (repository-wide), the edit-safety blocks
  (an edit that would leave a file unparseable; F3), and the D3 timeout note.
- **Tentative target.** A `prism_find_references` / `prism_change_context` answer about a symbol makes it the
  tentative target (announced once); a later lookup of another symbol, with no edit in between, replaces it. A
  tentative target never blocks anything.
- **Committed target.** An applied edit that changes a definition's identity commits it, with the family read from the
  edit itself (before and after, by parsing):
  - the definition's name changed in place -> rename;
  - the definition is gone, and a top-level definition of that name now exists in a file this run created or
    edited -> move (old file -> that file);
  - the definition is gone otherwise -> delete;
  - one positional parameter of a function is no longer positional (keyword-only or removed) -> signature.
  Any other edit commits nothing (the static guard only). A committed target gets its own family gateway, started on
  the pre-edit state with a synthesized internal statement of the change (never shown to the model) and PRISM's
  places from the pre-edit index: its places are tracked in the live worklist and its pending places block `done`
  (once; "confirm": true overrides), exactly as arm R tracks a named target. A later edit of another definition
  commits a second target.
- **Dropped.** A committed target whose change is undone (every one of its places pending again) is dropped and
  announced.
- **Possible references** (calls matched only by name) stay as in arm R: listed apart, never pending, never blocking.

**Phase B v2 fixes** (`fixes=True`, set by `phase_b.run` under `--v2` only; NO_ANCHOR_DESIGN.md §16.20). Without
`fixes` the gateway behaves exactly as above (smoke 1 / smoke 2 replays):
1. **Start-tree definitions only.** A classified change commits a target only if the definition existed in the start
   tree (`start_text(file)`: `phase_b.start_text_reader`, `git show <start tree>:<file>`, where a file absent at the
   start reads None and never falls back; without `start_text`, the file's text at its first edit, `base._orig`).
   Removing, renaming, moving or
   re-signing a definition the run itself added (a helper in a file it created, or a temporary helper added to an
   existing file) commits nothing; it is logged as `def_change` with status `not_in_start`. (Smoke 1's
   `bd-move-05-na` U run: removing its own copy of `ColorTriplet` committed a `delete` that blocked `done` for 40
   turns.)
2. **Blocked-`done` cap.** At most `DONE_BLOCK_CAP` (3) consecutive gateway `done` blocks with no applied edit
   between them; the next `done` is let through to the neutral done gate (as `"confirm": true` would be), logged
   `blocked_done_cap`. Any applied edit resets the count, except an edit of a scratch test (`tests/test_scratch_*.py`). (A gateway block never counts toward the loop's
   3-rejections exit, `r3/loop.py:1071,1118`, so without this the run loops on `done` until the turn cap.)
3. **Pre-edit lookups for whitespace-fixed edits.** `_actual_changes` runs before `base.after`, whose static guard
   re-indexes: a definition the edit removed is still resolved on the pre-edit index.
4. **No static-guard notes on scratch tests** (`arms.is_scratch`).

**Track B switches** (branch `track-b/post-sweep-fixes`; each off by default, so the pinned PRISM_GW_U is unchanged):
- `pre_edit_start` (§16.28, Check 5's one finding): a family gateway is started on the committing edit's pre-edit
  text, as documented above. Without it, a change found only after the edit was applied (an edit applied with the
  harness's whitespace fix, typical of a one-parameter line in a multi-line header) started its signature gateway on
  the post-edit file, where the parameter is no longer positional, so it found no target (`target_unresolved`,
  `v2-delete-11__PRISM_GW_U__912` turn 18).
- `package_shadow_check`: after an applied edit, a note when the edited file's directory `D/` is now a package next to
  an existing module `D.py` (`post_edit_checks.package_shadow`; `bd-move-08-na` PRISM 911 / 913). Once per package.
  Re-exports in a package `__init__.py` need no switch: the move gateway already tracks `from .old import name`
  (`_old_import_lines` resolves relative imports).
- `hygiene_guard`: after an applied edit, a note listing the file's newly introduced unused imports (F401, not in
  `__init__.py`) and stale `__all__` names (F822), against its text before the run's first edit
  (`post_edit_checks.new_hygiene_issues`). Repeated only when the file's set of issues changes. Never blocks.
- `graph_test_picker` ("suggest" or "auto"; `test_picker.py`, PRISM-only): after an applied edit of a non-test
  file, the start-tree test files that exercise the definitions it changed, ranked from PRISM's graph (the pre-edit
  index); "auto" also runs the vetted ones. Needs `picker` (see `_picker_pre`). Never blocks.
- `finish_signal` ("settle" or "places"; `finish_signal.py`): a note in the live worklist asking the agent to run the
  tests and call `done` once its edits have settled, or once every tracked place is done. Never blocks.
"""
from __future__ import annotations

import ast
import difflib
import os

from harness.experiments.r4.noanchor.arms import is_scratch
from prism.gateway.gateway import (EDIT_TOOLS, MAX_SUGGEST, PREFIX, Decision, Gateway, _find_def, _simulate_edit,
                                   _simulate_line_edit, _tree)

LOOKUP_TOOLS = ("prism_find_references", "prism_change_context")
DONE_BLOCK_CAP = 3                 # v2 fix 2: consecutive gateway `done` blocks with no applied edit between them


class _PreEditGateway(Gateway):
    """A family gateway whose start (`_start`, run inside `Gateway.__init__`) reads `pre=(file, text)` for that file;
    every later read is of the file on disk, as in `Gateway`."""

    def __init__(self, *args, pre: tuple[str, str] | None = None, **kw):
        self._pre_start = pre
        try:
            super().__init__(*args, **kw)
        finally:
            self._pre_start = None

    def _text(self, f: str) -> str | None:
        pre = getattr(self, "_pre_start", None)
        if pre is not None and f == pre[0]:
            return pre[1]
        return super()._text(f)


def _defs(tree, prefix: str = "") -> list[tuple[str, ast.AST, bool]]:
    """(qualified name within the module, node, parent is a class) for every def/class, outermost first."""
    out = []

    def walk(node, pre, in_class):
        for n in ast.iter_child_nodes(node):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                out.append((pre + n.name, n, in_class))
                walk(n, pre + n.name + ".", isinstance(n, ast.ClassDef))
    walk(tree, prefix, False)
    return out


def _positional(node, in_class: bool) -> list[str]:
    params = [a.arg for a in node.args.posonlyargs + node.args.args]
    static = any(isinstance(x, ast.Name) and x.id == "staticmethod" for x in node.decorator_list)
    return params[1:] if in_class and not static and params else params


def classify(before: str, after: str, other_new_defs=lambda name: None) -> list[dict]:
    """The definitions an edit renames, removes, moves or re-signs: [{"family", "qual", "line", ...}], outermost only.
    `other_new_defs(name)`: a file (not this one) where this run created a top-level definition `name`, or None."""
    A, B = _tree(before), _tree(after)
    if A is None or B is None:
        return []
    a_lines, b_lines = before.splitlines(), after.splitlines()
    changed, amap = set(), {}
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a_lines, b_lines, autojunk=False).get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                amap[i1 + k + 1] = j1 + k + 1
        else:
            changed.update(range(i1 + 1, i2 + 1))
            if tag == "replace":
                for k in range(min(i2 - i1, j2 - j1)):
                    amap[i1 + k + 1] = j1 + k + 1
    b_defs = {q: (n, c) for q, n, c in _defs(B)}
    out, covered = [], []
    for qual, node, in_class in _defs(A):
        if any(qual.startswith(c + ".") for c in covered):
            continue
        header = set(range(node.lineno, (node.body[0].lineno if node.body else node.lineno) + 1))
        nb = b_defs.get(qual)
        if nb is None:
            parent = qual.rsplit(".", 1)[0] + "." if "." in qual else ""
            line = amap.get(node.lineno)
            renamed = next((q for q, (n, _c) in b_defs.items() if line is not None and n.lineno == line and
                            q.startswith(parent) and q.count(".") == qual.count(".") and q != qual and
                            _find_def(A, q)[0] is None), None)
            if renamed is not None:
                out.append({"family": "rename", "qual": qual, "line": node.lineno, "new": renamed.rsplit(".", 1)[-1]})
            elif "." not in qual and (dest := other_new_defs(node.name)):
                out.append({"family": "move", "qual": qual, "line": node.lineno, "new_file": dest})
            else:
                out.append({"family": "delete", "qual": qual, "line": node.lineno})
            covered.append(qual)
        elif not isinstance(node, ast.ClassDef) and header & changed and isinstance(nb[0], (ast.FunctionDef,
                                                                                              ast.AsyncFunctionDef)):
            gone = [p for p in _positional(node, in_class) if p not in _positional(nb[0], nb[1])]
            if len(gone) == 1:
                out.append({"family": "signature", "qual": qual, "line": node.lineno, "param": gone[0]})
    return out


def statement(c: dict, path: str, q: str) -> str:
    """The family gateway's internal statement of the change (`prism.gateway.family_of` / `infer_target` read it);
    built from the agent's own edit, never shown to the model."""
    if c["family"] == "rename":
        return f"Rename `{q}` to `{c['new']}`."
    if c["family"] == "delete":
        return f"Remove `{q}`."
    if c["family"] == "signature":
        return f"Make the parameter `{c['param']}` of `{q}` keyword-only."
    return f"Move the function `{c['qual']}` from `{path}` into a new module `{c['new_file']}`."


class UGateway:
    """The interface `r3/loop.AgentRun` uses (`before`, `after`, `status`, `new_interventions`,
    `compact_reference_outputs`, `note_text_mentions`, `after_rejection`, `finish`)."""

    live_worklist = True
    compact_references = True
    loop_fixes = True

    def __init__(self, root: str, refs, static_guard=None, is_test=None, fixes: bool = False, start_text=None,
                 pre_edit_start: bool = False, package_shadow_check: bool = False, finish_signal: str | None = None,
                 hygiene_guard: bool = False, graph_test_picker: str | None = None, picker: dict | None = None):
        """`refs(symbol)`: the tool layer's `reference_places` (PRISM's places of a symbol, on the index as it is now).
        `static_guard`: the tool layer's `static_check` (arm R's post-edit guard). `fixes`: the Phase B v2 fixes
        (module docstring); `start_text(rel)`: a file's text in the start tree (None: absent), for fix 1."""
        self.root, self.refs, self.is_test = os.path.abspath(root), refs, is_test
        self.fixes, self.start_text = fixes, start_text
        self.pre_edit_start = pre_edit_start                   # Track B switches (module doc), each off by default
        self.package_shadow_check, self.hygiene_guard = package_shadow_check, hygiene_guard
        self._shadows_noted: set[str] = set()
        self._hygiene_noted: dict[str, frozenset] = {}
        if graph_test_picker not in (None, "suggest", "auto"):
            raise ValueError(f"unknown graph_test_picker {graph_test_picker!r}")
        if graph_test_picker and not picker:
            raise ValueError("graph_test_picker needs `picker` (graph, index_root, is_test, start_text, visible, ...)")
        self.graph_test_picker, self._picker = graph_test_picker, picker or {}
        self._picked_last: tuple | None = None
        self.picker_log: list[dict] = []
        self._finish = None
        if finish_signal:
            from harness.experiments.r4.noanchor.finish_signal import make
            self._finish = make(finish_signal, self)
        self._turn = 0
        self.done_blocks = 0                                   # fix 2: consecutive, since the last applied edit
        if fixes and static_guard is not None:                 # fix 4: no static-guard note on a scratch test
            raw = static_guard
            static_guard = lambda path: "" if is_scratch(path) else raw(path)   # noqa: E731
        b = self.base = Gateway(root, "", refs, is_test=is_test, exact_fix=True)
        b.stall_on_refusal, b.uncertainty = False, True        # harness version 2's gateway switches
        b.live_worklist = b.loop_fixes = b.timeout_warning = True
        b.delta_status = b.compact_references = True
        b.static_guard = static_guard
        self.targets: list[dict] = []                          # committed: {"q", "family", "file", "gw", "turn"}
        self.dropped: list[dict] = []
        self.tentative: str | None = None
        self.events: list[dict] = []
        self._new_events: list[dict] = []
        self._pending: list[dict] = []
        self._pre: tuple | None = None
        self._query: str | None = None
        self._mentions: dict[str, list] = {}

    # ------------------------------------------------------------------ helpers
    def _event(self, turn: int, kind: str, **kw) -> dict:
        e = {"turn": turn, "type": kind, **kw}
        self.events.append(e)
        self._new_events.append(e)
        return e

    def _resolve(self, symbol) -> str | None:
        try:
            return self.refs(symbol)["target"] if isinstance(symbol, str) and symbol.strip() else None
        except Exception:
            return None

    def _text(self, rel: str) -> str | None:
        p = os.path.join(self.root, rel)
        return open(p, encoding="utf8", errors="replace").read() if os.path.isfile(p) else None

    def _created_def(self, this_file: str):
        def find(name: str) -> str | None:
            for f, orig in sorted(self.base._orig.items()):
                if f == this_file or not f.endswith(".py") or is_scratch(f):
                    continue
                now = self._text(f)
                if now is not None and _find_def(_tree(now), name)[0] is not None and \
                        _find_def(_tree(orig or ""), name)[0] is None:
                    return f
            return None
        return find

    def _in_start(self, f: str, qual: str) -> bool:
        """Fix 1: whether `qual` was defined in `f` in the start tree. With `start_text`, a file absent there (None)
        is not in the start tree, and `base._orig` (a file's text at its first edit) is never consulted."""
        text = self.start_text(f) if self.start_text is not None else self.base._orig.get(f)
        return bool(text) and _find_def(_tree(text), qual)[0] is not None

    def _family_gateway(self, prompt: str, d: dict, f: str, before: str, family: str) -> Gateway | None:
        kw = dict(is_test=self.is_test, exact_fix=family == "rename", families=True, stall_on_refusal=False,
                  uncertainty=True)
        if self.pre_edit_start:
            g = _PreEditGateway(self.root, prompt, lambda _s, d=d: d, pre=(f, before), **kw)
        else:
            g = Gateway(self.root, prompt, lambda _s, d=d: d, **kw)
        if g.target is None:
            return None
        g.live_worklist = g.delta_status = g.compact_references = True
        g.suggested = MAX_SUGGEST                               # no `prism_find_references` suggestions
        g.refs_asked = True
        g._snap = {f: before}                                   # the committing edit's pre-edit text (`after` remaps)
        g._orig.setdefault(f, before)
        g._confirmed = None                                     # set by `before`, which this edit did not pass through
        return g

    def _candidate(self, turn: int, c: dict, f: str, before: str) -> dict | None:
        """One classified change -> a committable candidate (its family gateway on PRISM's places from the index as
        it is now), or None with a logged `target_unresolved` event."""
        d, err = None, None
        mod = f[:-3].replace("/", ".")
        mod = mod[:-9] if mod.endswith(".__init__") else mod
        for sym in (f"{f}:{c['line']}", f"{mod}.{c['qual']}"):      # the pre-edit index: PRISM's places of it
            try:
                d = self.refs(sym)
                break
            except Exception as exc:
                err = exc
        if d is None:
            self._event(turn, "target_unresolved", file=f, qual=c["qual"], family=c["family"],
                        error=str(err)[:200])
            return None
        g = self._family_gateway(statement(c, f, d["target"]), d, f, before, c["family"])
        if g is None:
            self._event(turn, "target_unresolved", file=f, qual=c["qual"], family=c["family"],
                        error="the family gateway found no target in the statement")
            return None
        return {**c, "q": d["target"], "file": f, "gw": g}

    def _candidates(self, turn: int, tool: str, args: dict) -> list[dict]:
        f = str(args.get("path", "")).replace("\\", "/").removeprefix("./")
        before = self._text(f)
        self._pre = (f, before)
        if before is None or not f.endswith(".py") or is_scratch(f):   # scratch tests (Phase B v2) are not the code
            return []
        if tool == "edit_lines":
            after = _simulate_line_edit(before, args.get("start"), args.get("end"), str(args.get("expected", "")),
                                        str(args.get("new", "")))
        else:
            after = _simulate_edit(before, str(args.get("old", "")), str(args.get("new", "")), args.get("occurrence"))
        if after is None:                       # e.g. an edit the harness will apply with its whitespace fix:
            return []                           # classified from the real result in `after`
        tracked = {(t["file"], t["qual"]) for t in self.targets}
        out = []
        for c in classify(before, after, self._created_def(f)):
            if self.fixes and not self._in_start(f, c["qual"]):
                continue                                       # fix 1: logged in `_actual_changes`
            if (f, c["qual"]) not in tracked and (x := self._candidate(turn, c, f, before)) is not None:
                out.append({**x, "source": "simulated"})
        return out

    def _actual_changes(self, turn: int) -> list[dict]:
        """The applied edit's real definition changes (pre-edit text vs the file now). Changes the simulation did not
        predict (an edit applied with the harness's whitespace fix) become candidates here; every change is logged as
        a `def_change` event (the smoke test's check 5)."""
        f, before = self._pre or (None, None)
        if f is None or before is None or not f.endswith(".py") or is_scratch(f):
            return []
        now = self._text(f)
        if now is None:
            now = ""
        tracked = {(t["file"], t["qual"]) for t in self.targets}
        pending = {c["qual"] for c in self._pending}
        extra = []
        for c in classify(before, now, self._created_def(f)):
            if self.fixes and not self._in_start(f, c["qual"]):
                status = "not_in_start"                        # fix 1: a definition this run added
            elif (f, c["qual"]) in tracked:
                status = "already_tracked"
            elif c["qual"] in pending:
                status = "candidate"
            else:
                x = self._candidate(turn, c, f, before)
                status = "candidate" if x is not None else "unresolved"
                if x is not None:
                    extra.append({**x, "source": "actual"})
            self._event(turn, "def_change", file=f, qual=c["qual"], family=c["family"], status=status)
        return extra

    # ------------------------------------------------------------------ the hooks
    def before(self, turn: int, tool: str, args: dict) -> Decision:
        self._pending, self._pre = [], None
        d = self.base.before(turn, tool, args)
        if tool in LOOKUP_TOOLS:
            self._query = self._resolve(args.get("symbol"))
        if d.block:
            return d
        for t in self.targets:
            dt = t["gw"].before(turn, tool, args)
            if dt.block:
                if self.fixes and tool == "done":
                    if self.done_blocks >= DONE_BLOCK_CAP:       # fix 2: let it through to the neutral gate
                        self._event(turn, "blocked_done_cap", target=t["q"], blocks=self.done_blocks)
                        return Decision(False)
                    self.done_blocks += 1
                    if self.done_blocks == DONE_BLOCK_CAP:
                        return Decision(True, dt.message + f"\n(PRISM will not block done again until you edit a "
                                                           f"file: this is its {DONE_BLOCK_CAP}rd block in a row.)",
                                        dt.intervention)
                return dt
        if tool in EDIT_TOOLS:
            self._pending = self._candidates(turn, tool, args)
        return d

    def after(self, turn: int, tool: str, args: dict, output: str, blocked: bool = False) -> str:
        self._turn = turn
        if self._finish is not None:
            self._finish.observe(turn, None if blocked else tool, args, output)
        applied = not blocked and tool in EDIT_TOOLS and output.startswith(("edited", "created"))
        early = None
        if applied and self.fixes:                            # fix 3: before the static guard re-indexes
            early = self._actual_changes(turn)
            if not is_scratch(str(args.get("path", "")).replace("\\", "/").removeprefix("./")):
                self.done_blocks = 0                          # fix 2: an applied edit (not a scratch test) resets it
        picked = self._picker_pre(turn) if applied and self.graph_test_picker else None   # on the pre-edit index
        text = self.base.after(turn, tool, args, output, blocked)
        extra = []
        if picked is not None:
            extra += self._picker_note(turn, picked)
        for t in self.targets:
            s = t["gw"].after(turn, tool, args, output, blocked)
            if s.strip():
                extra.append(s.strip())
        if applied:
            self._pending += early if early is not None else self._actual_changes(turn)
            for c in self._pending:
                g = c["gw"]
                note = g.after(turn, tool, args, output, False).strip()
                n = len(g.pending())
                t = {"q": c["q"], "family": c["family"], "file": c["file"], "qual": c["qual"], "gw": g, "turn": turn}
                self.targets.append(t)
                for x in self._mentions.pop(c["q"], []):
                    g.note_text_mentions(x)
                verb = {"rename": "renames", "delete": "removes", "signature": "changes the signature of",
                        "move": "moves"}[c["family"]]
                msg = (f"{PREFIX}this edit {verb} `{c['q']}`: PRISM now tracks every use of it "
                       f"({n} place(s) left; live worklist at the end of the prompt).")
                self._event(turn, "target_commit", target=c["q"], family=c["family"], file=c["file"],
                            qual=c["qual"], places_total=g.places_total, pending=n, source=c.get("source"),
                            via_tentative=c["q"] == self.tentative, in_start=self._in_start(c["file"], c["qual"]))
                extra.append(msg + (("\n" + note) if note and "place(s) left" not in note else ""))
            for t in list(self.targets):                      # undone: every place pending again
                g = t["gw"]
                if t["turn"] != turn and g.places_total and len(g.pending()) >= g.places_total:
                    self.targets.remove(t)
                    self.dropped.append(t)
                    self._event(turn, "target_drop", target=t["q"], family=t["family"])
                    extra.append(f"{PREFIX}`{t['q']}`'s change was undone: PRISM no longer tracks its uses.")
        if applied and (self.package_shadow_check or self.hygiene_guard):
            extra += self._post_edit_notes(turn, str(args.get("path", "")).replace("\\", "/").removeprefix("./"))
        self._pending, self._pre = [], None
        if not blocked and tool in LOOKUP_TOOLS and not output.startswith("error"):
            q = self._query
            if q is not None and q != self.tentative and q not in {t["q"] for t in self.targets}:
                prev, self.tentative = self.tentative, q           # a later lookup replaces it
                self._event(turn, "tentative", target=q, replaced=prev)
                extra.append(f"{PREFIX}if you change `{q}`'s definition (rename, remove, move or re-sign it), "
                             f"PRISM will track every use of it.")
        return text + (("\n\n" + "\n\n".join(extra)) if extra else "")

    def _picker_pre(self, turn: int) -> dict | None:
        """The ranked tests for the definitions this edit changed, from the index as it was before the edit (the static
        guard re-indexes in `base.after`, so a removed or renamed definition is still there). `picker`: `graph()` (the
        builder now), `index_root` (the indexed copy's root), `is_test(rel)`, `start_text(rel)`, `visible`, optional
        `baseline(rel)`, `run_file(rel)` (auto mode) and `k`."""
        from harness.experiments.r4.noanchor import test_picker as TP
        f, before = self._pre or (None, None)
        P = self._picker
        if not f or before is None or not f.endswith(".py") or is_scratch(f) or P["is_test"](f):
            return None
        now = self._text(f) or ""
        changed: set[int] = set()
        for tag, i1, i2, _j1, _j2 in difflib.SequenceMatcher(None, before.splitlines(), now.splitlines(),
                                                             autojunk=False).get_opcodes():
            if tag != "equal":
                changed |= set(range(i1 + 1, max(i2, i1 + 1) + 1))
        if not changed:
            return None
        b = P["graph"]()
        path = os.path.abspath(os.path.join(P["index_root"], f))
        seeds = sorted(q for q in b._def_nodes if (s := b.symbol_table.get(q)) is not None and s.file
                       and os.path.abspath(s.file) == path and any(s.line_range[0] <= ln <= s.line_range[1]
                                                                   for ln in changed))
        if not seeds:
            return None
        res = TP.rank_tests(b, P["index_root"], seeds, is_test=P["is_test"], start_text=P["start_text"],
                            visible=P.get("visible") or (), baseline=P.get("baseline"), k=P.get("k", TP.DEFAULT_K))
        res["seeds"] = seeds
        return res

    def _picker_note(self, turn: int, res: dict) -> list[str]:
        from harness.experiments.r4.noanchor import test_picker as TP
        key = tuple(e["file"] for e in res["selected"])
        self.picker_log.append({"turn": turn, "seeds": res["seeds"][:10], "selected": list(key),
                                "candidates": res["candidates"], "beyond": res["beyond"]})
        if not key or key == self._picked_last:
            return []
        self._picked_last = key
        self._event(turn, "test_picker", mode=self.graph_test_picker, selected=list(key), beyond=res["beyond"])
        out = [PREFIX + TP.suggest_note(res)]
        if self.graph_test_picker == "auto" and self._picker.get("run_file") is not None:
            note, ran = TP.auto_note(res, self._picker["run_file"])
            if note:
                out.append(PREFIX + note)
        return out

    def _post_edit_notes(self, turn: int, rel: str) -> list[str]:
        from harness.experiments.r4.noanchor import post_edit_checks as PC
        out = []
        if not rel or is_scratch(rel):
            return out
        if self.package_shadow_check:
            sh = PC.package_shadow(self.root, rel)
            if sh is not None and sh["package"] not in self._shadows_noted:
                self._shadows_noted.add(sh["package"])
                self._event(turn, "package_shadow", package=sh["package"], module=sh["module"],
                            importers=len(sh["importers"]))
                out.append(PREFIX + PC.shadow_note(sh))
        if self.hygiene_guard and rel.endswith(".py"):
            now = self._text(rel)
            if now is not None:
                before = self.start_text(rel) if self.start_text is not None else self.base._orig.get(rel)
                issues = PC.new_hygiene_issues(before, now, rel, self.root)
                key = frozenset((x["code"], x["name"]) for x in issues)
                if key != self._hygiene_noted.get(rel, frozenset()):
                    self._hygiene_noted[rel] = key
                    if issues:
                        self._event(turn, "hygiene", file=rel, issues=[f"{x['code']} {x['name']}" for x in issues])
                        out.append(PREFIX + PC.hygiene_note(rel, issues))
        return out

    def status(self) -> str:
        parts = [t["gw"].status() for t in self.targets]
        if self._finish is not None:
            parts.append(self._finish.tail(self._turn + 1))
        return "\n\n".join(p for p in parts if p)

    def new_interventions(self) -> list[dict]:
        out = self.base.new_interventions()
        for t in self.targets:
            out += [{**iv, "target": t["q"]} for iv in t["gw"].new_interventions()]
        out += [{"type": e["type"], **{k: v for k, v in e.items() if k != "type"}} for e in self._new_events]
        self._new_events = []
        return out

    def compact_reference_outputs(self, history: list[dict]) -> list[dict]:
        for t in self.targets:
            history = t["gw"].compact_reference_outputs(history)
        return history

    def note_text_mentions(self, items: list[dict]) -> None:
        q = self._query
        for t in self.targets:
            if t["q"] == q:
                t["gw"].note_text_mentions(items)
                return
        if q is not None:
            self._mentions.setdefault(q, []).append(items)

    def after_rejection(self, turn: int, verdict: str) -> str:
        return self.base.after_rejection(turn, verdict)

    def pending(self) -> list[tuple[str, int]]:
        return [p for t in self.targets for p in t["gw"].pending()]

    def finish(self) -> dict:
        def one(t):
            return {"target": t["q"], "family": t["family"], "file": t["file"], "turn": t["turn"],
                    "finish": t["gw"].finish()}
        return {"base": self.base.finish(), "targets": [one(t) for t in self.targets],
                "dropped": [one(t) for t in self.dropped], "tentative": self.tentative, "events": self.events}
