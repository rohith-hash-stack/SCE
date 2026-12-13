"""The PRISM_GW_N arm (docs/r4/main_menu/LOOP_AUDIT.md): F1 failed-edit recovery, F2 pre-edit snapshot and the
self-edit checklist, F3 the numeric-argument loop guard, F4 the high fan-out form of `prism_find_references`.
Every switch is off by default: PRISM_GW_M and the other arms are unchanged."""
import subprocess

import pytest

from prism.gateway import Gateway

# `load` is called from pkg/v.py on the same text twice (a repeated line) and once elsewhere
U = "def load(path, mode):\n    return (path, mode)\n"
V = ("from pkg.u import load\n\n\n"
     "def run():\n    a = load('p', 'r')\n    a = load('p', 'r')\n    b = load('q', 'w')\n    return a, b\n")


def _refs(sym):
    if sym in ("pkg/u.py:1", "pkg.u.load"):
        rows = {("pkg/u.py", 1, 4): ("definition", "pkg.u"), ("pkg/v.py", 1, 18): ("import", "<module>"),
                ("pkg/v.py", 5, 8): ("call", "pkg.v.run"), ("pkg/v.py", 6, 8): ("call", "pkg.v.run"),
                ("pkg/v.py", 7, 8): ("call", "pkg.v.run")}
        return {"target": "pkg.u.load", "leaf": "load", "rows": rows, "possible": {}, "file": "pkg/u.py",
                "def_line": 1}
    raise KeyError(sym)


SIG = ("Make the parameter `mode` of the function `load` in `pkg/u.py` (it is defined at line 1) keyword-only: callers "
       "must pass it as `mode=...`. Update every call that passes it positionally.")
DELETE = "Remove the function `load` from `pkg/u.py` (it is defined at line 1). Remaining tests must still pass."


@pytest.fixture
def repo(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "u.py").write_text(U)
    (tmp_path / "pkg" / "v.py").write_text(V)
    (tmp_path / "pkg" / "__init__.py").write_text("")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


def _gw(repo, prompt, on=True):
    gw = Gateway(str(repo), prompt, _refs, exact_fix=True, families=True)
    gw.uncertainty, gw.live_worklist = True, True
    if on:
        gw.loop_fixes = True
        gw.capture_pre_snapshot()
    return gw


def _call(gw, repo, turn, path, old, new, occurrence=None):
    """edit_file as the harness runs it: the gateway's verdict, then the tool (edit_file's own error rules)."""
    args = {"path": path, "old": old, "new": new, **({"occurrence": occurrence} if occurrence is not None else {})}
    d = gw.before(turn, "edit_file", args)
    if d.block:
        return d.message + gw.after(turn, "edit_file", args, d.message, blocked=True)
    p = repo / path
    text = p.read_text()
    n = text.count(old)
    if n == 0:
        out = f"error: the text to replace was not found in {path}"
    elif occurrence is None and n > 1:
        out = f"error: the text to replace occurs {n} times in {path}; pass `occurrence`"
    elif occurrence is not None and occurrence > n:
        out = f"error: the text to replace occurs {n} time in {path}; `occurrence` must be {n}"
    else:
        k = (occurrence or 1)
        i = -1
        for _ in range(k):
            i = text.find(old, i + 1)
        line = text.count("\n", 0, i) + 1
        p.write_text(text[:i] + new + text[i + len(old):])
        out = f"edited {path} at line {line}: replaced 1 lines with 1"
    return out + gw.after(turn, "edit_file", args, out)


def test_f1_names_the_remaining_copy_and_the_nearest_place(repo):
    gw = _gw(repo, SIG)
    _call(gw, repo, 1, "pkg/u.py", "def load(path, mode):", "def load(path, *, mode):")
    _call(gw, repo, 2, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=1)
    out = _call(gw, repo, 3, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=2)
    assert out.startswith("error") and "occurs 1 time(s) in pkg/v.py now (line(s) 6)" in out
    assert "1 copy remains, at line 6" in out
    assert "nearest place still to change is pkg/v.py:6" in out and "leave `occurrence` out" in out
    assert 'old: "    a = load(\'p\', \'r\')"' in out


def test_f3_blocks_the_third_numeric_variant_and_says_where_the_text_is(repo):
    gw = _gw(repo, SIG)
    _call(gw, repo, 1, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=1)
    a = _call(gw, repo, 2, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=3)
    b = _call(gw, repo, 3, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=4)
    assert a.startswith("error") and b.startswith("error")
    c = _call(gw, repo, 4, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=5)
    assert c.startswith("PRISM gateway: not sent") and "only occurrence changed" in c and "line 6" in c
    # a different edit is never blocked, and a success clears the streak
    assert _call(gw, repo, 5, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')").startswith("edited")


def test_f2_snapshot_is_served_once_the_definition_is_gone_and_the_checklist_lists_own_edits(repo):
    gw = _gw(repo, DELETE)
    p = gw.pre_snapshot
    assert p["qname"] == "pkg.u.load" and p["code"] == "def load(path, mode):\n    return (path, mode)"
    assert p["lo"] == 1 and p["hi"] == 2 and len(p["callers"]) == 3
    assert gw.pre_snapshot_pointer() == ""                       # unchanged: nothing shown
    _call(gw, repo, 1, "pkg/u.py", "def load(path, mode):\n    return (path, mode)\n", "")
    for t in (2, 3):
        _call(gw, repo, t, "pkg/v.py", "    a = load('p', 'r')\n", "    a = ('p', 'r')\n", occurrence=1)
    _call(gw, repo, 4, "pkg/v.py", "    b = load('q', 'w')\n", "    b = ('w', 'q')\n")
    _call(gw, repo, 5, "pkg/v.py", "from pkg.u import load\n", "")
    ptr = gw.pre_snapshot_pointer()
    assert "Pre-edit snapshot: `pkg.u.load` is no longer in pkg/u.py" in ptr and 'prism_read_code("pkg.u.load")' in ptr
    assert gw.pending() == [] and ptr in gw.status()
    note = gw.after_rejection(6, "Done rejected: the task is not complete.\n- 1 test that passed at the start now "
                                 "fails: tests/test_v.py::test_run")
    assert "Your own edits, as they read now" in note and "pkg/v.py:" in note and "b = ('w', 'q')" in note
    assert "`pkg.u.load` as it was before your edits (pkg/u.py:1-2" in note and "  1\tdef load(path, mode):" in note
    assert gw.after_rejection(7, "Done rejected: `load` is still defined") == ""     # not a test failure


def test_f2_tool_serves_the_snapshot_only_for_the_target_after_it_changed(repo):
    from harness.experiments.r3 import tools as T
    gw = _gw(repo, DELETE)

    class Stub:
        pre_gateway = gw
    get = lambda t: T.ToolLayer._pre_snapshot_for(Stub(), t)
    assert get("pkg.u.load") is None                             # still as it was: the normal answer
    (repo / "pkg" / "u.py").write_text("")
    out = get("pkg.u.load")
    assert out.startswith("pkg/u.py:1-2: `pkg.u.load` as it was before your edits") and "1\tdef load(path, mode):" in out
    (repo / "pkg" / "u.py").write_text("def load(path, *, mode):\n    return 1\n")
    assert get("pkg.u.load") is None                             # still defined (edited): read from the file
    (repo / "pkg" / "u.py").write_text("")
    assert "pkg/v.py:5 in `pkg.v.run`" in out
    assert get("pkg.u.other") is None


def test_switches_off_by_default(repo):
    gw = Gateway(str(repo), SIG, _refs, exact_fix=True, families=True)
    assert gw.loop_fixes is False and gw.pre_snapshot is None
    gw.uncertainty, gw.live_worklist = True, True
    out = _call(gw, repo, 1, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=9)
    assert "nearest place" not in out
    for t in (2, 3, 4):
        out = _call(gw, repo, t, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=9 + t)
        assert out.startswith("error")                          # never blocked without the switch


def test_f4_fanout_lists_test_files_as_line_numbers_above_40(monkeypatch):
    from harness.experiments.r3 import tools as T

    class Sym:
        kind = "class"

    rows = {("pkg/a.py", 1, 0): ("definition", "pkg.a")}
    rows.update({("pkg/b.py", 3, 0): ("import", "<module>")})
    rows.update({(f"tests/test_{i % 3}.py", 10 + i, 0): ("call", f"tests.test_{i % 3}.t") for i in range(45)})
    texts = {"pkg/a.py": "class A:\n    pass\n", "pkg/b.py": "\n\nfrom pkg.a import A\n"}
    for k in range(3):
        texts[f"tests/test_{k}.py"] = "\n" * 9 + "".join(f"A({i})\n" for i in range(45))

    class Stub:
        fanout_compact = True
        shared = None
        last_text_mentions = last_pointers = None

        class wi:
            shadow = "/nonexistent"
        _work_text = staticmethod(lambda f: texts[f])
        _ref_label = staticmethod(lambda k: k)
        _is_test = staticmethod(lambda f: f.startswith("tests/"))
        _toks = staticmethod(lambda s: len(s) // 4)

    d = {"target": "pkg.a.A", "sym": Sym(), "leaf": "A", "rows": rows, "possible": {}, "file": "pkg/a.py",
         "def_line": 1, "truncated": 0, "limits": []}
    out = T.ToolLayer._menu_find_references(Stub(), d)
    assert "more than 40 references" in out and "tests/test_0.py [test]: 10, 13, 16" in out
    assert "3\tfrom pkg.a import A" in out                       # non-test places stay whole statements
    Stub.fanout_compact = False
    assert "[test]: 10" not in T.ToolLayer._menu_find_references(Stub(), d)


def test_f3_never_blocks_a_call_that_would_succeed(repo):
    gw = _gw(repo, SIG)
    _call(gw, repo, 1, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=3)
    _call(gw, repo, 2, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=4)
    out = _call(gw, repo, 3, "pkg/v.py", "load('p', 'r')", "load('p', mode='r')", occurrence=2)   # 2 copies: valid
    assert out.startswith("edited")


RENAME = ("Rename the function `load` in `pkg/u.py` (it is defined at line 1) to `load_all`. Update every use of it "
          "across the repository and its tests. When your changes are complete, call done.")


def test_f2_pointer_is_not_shown_for_a_renamed_definition(repo):
    gw = _gw(repo, RENAME)
    assert gw.pre_snapshot is not None
    _call(gw, repo, 1, "pkg/u.py", "def load(path, mode):", "def load_all(path, mode):")
    assert gw.pre_snapshot_pointer() == "" and not gw._pre_changed()     # same body, new name: not gone


# F5: a signature change whose calls PRISM could not resolve; one receiver is a standard-library name
U5 = "class Clock:\n    def shift(self, tz):\n        return self._dt.shift(tz)\n"
V5 = ("from datetime import datetime as dt_datetime\nfrom pkg.u import Clock\n\n\n"
      "def run(c, x):\n    a = c.shift(1)\n    b = dt_datetime.now().shift(2)\n    return x.shift(3)\n")
SIG5 = ("Make the parameter `tz` of the method `Clock.shift` in `pkg/u.py` (it is defined at line 2) keyword-only: "
        "callers must pass it as `tz=...`. Update every call that passes it positionally.")


def _refs5(sym):
    if sym in ("pkg/u.py:2", "pkg.u.Clock.shift"):
        rows = {("pkg/u.py", 2, 8): ("definition", "pkg.u.Clock")}
        possible = {("pkg/v.py", 6, 8): ("possible", "pkg.v.run"), ("pkg/v.py", 8, 13): ("possible", "pkg.v.run")}
        return {"target": "pkg.u.Clock.shift", "leaf": "shift", "rows": rows, "possible": possible,
                "file": "pkg/u.py", "def_line": 2}
    raise KeyError(sym)


def test_f5_lists_unresolved_calls_and_leaves_out_standard_library_receivers(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "u.py").write_text(U5)
    (tmp_path / "pkg" / "v.py").write_text(V5)
    (tmp_path / "pkg" / "__init__.py").write_text("")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    gw = Gateway(str(tmp_path), SIG5, _refs5, exact_fix=True, families=True)
    gw.uncertainty, gw.live_worklist, gw.loop_fixes = True, True, True
    gw.capture_pre_snapshot()
    _call(gw, tmp_path, 1, "pkg/u.py", "    def shift(self, tz):", "    def shift(self, *, tz):")
    assert gw.pending() == []
    note = gw.after_rejection(2, "Done rejected: the task is not complete.\n- 4 call(s) still pass `tz` positionally")
    assert "the done check still counts calls of `shift` that pass `tz` positionally" in note
    assert "pkg/u.py:3: return self._dt.shift(tz)" in note             # inside the target's own body (self: kept)
    assert "pkg/v.py:6: a = c.shift(1)" in note and "pkg/v.py:8: return x.shift(3)" in note
    head, _, apart = note.partition("Apart: 1 call(s) on standard-library names (dt_datetime)")
    assert "dt_datetime.now().shift(2)" not in head and "pkg/v.py:7: b = dt_datetime.now().shift(2)" in apart
    assert gw.after_rejection(3, "Done rejected: `tz` is not keyword-only") == ""     # not a count of calls
