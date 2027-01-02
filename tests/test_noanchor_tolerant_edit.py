"""`edit_file_tolerant` (Track B, `tolerant_edit.py`): a rejected multi-line `old` that matches one whole-line window
up to a constant indentation shift is applied with `new` shifted alike; everything else is rejected as before."""
from __future__ import annotations

import os

import pytest

from harness.experiments.r3.shared_tools import SharedTools
from harness.experiments.r4.noanchor.tolerant_edit import TolerantTools, indent_shift_fix

SRC = '''class Group:
    def close(self):
        if self.open:
            self.open = False
            return True
        return False


def other():
    if x:
        return 1
'''


def _tools(tmp_path, cls, text=SRC, name="m.py"):
    (tmp_path / name).write_text(text)
    return cls(str(tmp_path), None, [], None, explicit=True, guards=True, edit_fix=True, edit_feedback=True)


SHIFTED_OLD = "    if self.open:\n        self.open = False\n        return True\n"      # 4 spaces too shallow
SHIFTED_NEW = "    if self.open:\n        self.open = False\n        self.closed = True\n        return True\n"


def test_uniform_shift_is_applied_with_new_shifted(tmp_path):
    t = _tools(tmp_path, TolerantTools)
    out = t.call("edit_file", path="m.py", old=SHIFTED_OLD, new=SHIFTED_NEW)
    assert out.startswith("edited m.py at line 3: replaced 3 lines with 4") and "4 spaces deeper" in out
    text = (tmp_path / "m.py").read_text()
    assert "            self.closed = True\n            return True\n        return False" in text
    assert t.tolerant_fixes == 1


def test_trailing_whitespace_only_is_a_zero_shift(tmp_path):
    t = _tools(tmp_path, TolerantTools)
    out = t.call("edit_file", path="m.py", old="def other():   \n    if x:\n", new="def other():\n    if y:\n")
    assert out.startswith("edited m.py at line 9") and "if y:" in (tmp_path / "m.py").read_text()


def test_default_sharedtools_still_rejects(tmp_path):
    t = _tools(tmp_path, SharedTools)
    assert t.call("edit_file", path="m.py", old=SHIFTED_OLD, new=SHIFTED_NEW).startswith("error: the text to replace "
                                                                                           "was not found")
    assert (tmp_path / "m.py").read_text() == SRC


@pytest.mark.parametrize("old,new,why", [
    ("if a:\n    return 1\n", "if a:\n    return 2\n", "two windows"),                      # ambiguous
    ("    if self.open:\n      self.open = False\n", "x\ny\n", "non-uniform shift"),
    ("    if self.open:\n        self.open = True\n", "x\ny\n", "text differs"),          # wrong text
    ("\tif self.open:\n\t    self.open = False\n", "x\ny\n", "tab indentation"),
    ("    if self.open:\n        self.open = False\n", "    if z:\n        pass", "newline ending differs"),
])
def test_negative_cases_still_reject(tmp_path, old, new, why):
    text = SRC + "\n\ndef dup():\n    if a:\n        return 1\n\n\ndef dup2():\n    if a:\n        return 1\n"
    t = _tools(tmp_path, TolerantTools, text)
    assert t.call("edit_file", path="m.py", old=old, new=new).startswith("error:"), why
    assert (tmp_path / "m.py").read_text() == text and t.tolerant_fixes == 0


def test_one_line_slips_stay_with_edit_fix(tmp_path):
    t = _tools(tmp_path, TolerantTools)
    out = t.call("edit_file", path="m.py", old="            if self.open:\n", new="            if not self.open:\n")
    assert "except for its leading whitespace" in out and t.tolerant_fixes == 0 and t.edit_fixes == 1


def test_wrong_file_and_occurrence_are_untouched(tmp_path):
    t = _tools(tmp_path, TolerantTools)
    assert t.call("edit_file", path="nope.py", old=SHIFTED_OLD, new=SHIFTED_NEW).startswith("error: no file")
    assert t.call("edit_file", path="m.py", old=SHIFTED_OLD, new=SHIFTED_NEW, occurrence=1).startswith("error:")


def test_a_shift_that_would_break_parsing_is_refused(tmp_path):
    t = _tools(tmp_path, TolerantTools)
    bad = "    if self.open:\n        self.open = False\n        return True\n"
    assert t.call("edit_file", path="m.py", old=bad, new="    if self.open:\n").startswith("error:")
    assert (tmp_path / "m.py").read_text() == SRC


def test_negative_shift_cannot_remove_more_than_a_line_has():
    text = "def f():\n    if a:\n        b()\n"
    assert indent_shift_fix(text, "        if a:\n            b()\n", "        if a:\n  c()\n") is None


def test_exact_matches_never_take_the_tolerant_path(tmp_path):
    t = _tools(tmp_path, TolerantTools)
    out = t.call("edit_file", path="m.py", old="            return True\n", new="            return 1\n")
    assert out.startswith("edited") and t.tolerant_fixes == 0


def test_pre_edit_start_attributes_a_tolerant_header_edit(tmp_path):
    """With `pre_edit_start`, a signature change applied by the tolerant rule (so not predictable before the edit) is
    committed to its function, not left `target_unresolved`."""
    from harness.experiments.r4.noanchor.ugateway import UGateway
    deps = ("async def resolve_dependency(\n    dependency,\n    cleanup_group,\n    signature_model,\n):\n"
            "    return dependency\n")
    (tmp_path / "deps.py").write_text(deps)
    (tmp_path / "caller.py").write_text("from deps import resolve_dependency\n\n\nasync def h(d, g, m):\n"
                                        "    return await resolve_dependency(d, g, m)\n")

    def refs(sym):
        if sym.startswith("deps.py:") or sym == "deps.resolve_dependency":
            return {"target": "deps.resolve_dependency", "leaf": "resolve_dependency", "file": "deps.py",
                    "rows": [("caller.py", 5, "x")], "possible": {}}
        raise KeyError(sym)
    tools = TolerantTools(str(tmp_path), None, [], None, explicit=True, guards=True, edit_fix=True,
                          edit_feedback=True)
    old = "        dependency,\n        cleanup_group,\n"                                  # 4 spaces too deep
    for pre, want in ((False, []), (True, [("deps.resolve_dependency", "signature")])):
        (tmp_path / "deps.py").write_text(deps)
        gw = UGateway(str(tmp_path), refs, fixes=True, pre_edit_start=pre)
        args = {"path": "deps.py", "old": old, "new": "        dependency,\n"}
        assert not gw.before(1, "edit_file", args).block
        out = tools.call("edit_file", **args)
        assert "shallower" in out
        gw.after(1, "edit_file", args, out, False)
        assert [(t["q"], t["family"]) for t in gw.targets] == want
    assert os.path.exists(tmp_path / "deps.py")


# ------------------------------------------------------------------------------------------------ rejection hints
from harness.experiments.r4.noanchor import tolerant_edit as TE  # noqa: E402

DUP = "".join(f"def f{i}():\n    validate.ContainsOnly([])([1])\n\n\n" for i in range(12))


def test_several_matches_list_valid_occurrences_capped(tmp_path):
    t = _tools(tmp_path, TolerantTools, DUP)
    out = t.call("edit_file", path="m.py", old="    validate.ContainsOnly([])([1])\n", new="    pass\n")
    assert out.startswith("error: the text to replace occurs 12 times")
    assert "hint: `old` occurs 12 times; valid `occurrence` values: 1 to 12" in out
    assert "occurrence=1: line 2: validate.ContainsOnly([])([1])" in out and "occurrence=8: line 30:" in out
    assert "occurrence=9" not in out and "... 4 more" in out


def test_bad_occurrence_value_gets_the_valid_range(tmp_path):
    t = _tools(tmp_path, TolerantTools, "x = 1\ny = 2\n")
    out = t.call("edit_file", path="m.py", old="y = 2\n", new="y = 3\n", occurrence=2)
    assert "`occurrence` must be 1" in out and "valid `occurrence` values: 1 (or leave it out)" in out
    assert "occurrence=1: line 2: y = 2" in out


def test_near_miss_shows_the_closest_block(tmp_path):
    t = _tools(tmp_path, TolerantTools)
    old = "    def close(self):\n        if self.open:\n            self.open = Flase\n"       # a typo
    out = t.call("edit_file", path="m.py", old=old, new="x\n")
    assert "hint: the closest block is lines 2-4" in out and "4\t            self.open = False" in out


def test_far_miss_gets_no_random_lines(tmp_path):
    t = _tools(tmp_path, TolerantTools)
    out = t.call("edit_file", path="m.py", old="async def totally_unrelated(payload):\n    await send(payload)\n",
                 new="x\n")
    assert "hint: no block of the file is close to your `old`" in out and "closest block is" not in out


def test_stale_snippet_points_to_the_current_block(tmp_path):
    t = _tools(tmp_path, TolerantTools)
    t.call("edit_file", path="m.py", old="            return True\n", new="            return 'closed'\n")
    out = t.call("edit_file", path="m.py", old="            self.open = False\n            return True\n", new="x\n")
    assert "[stale]" in out and "hint: the closest block is lines 4-5" in out and "return 'closed'" in out


def test_near_block_excerpt_is_capped():
    text = "\n".join(f"    value_{i} = compute({i})" for i in range(60)) + "\n"
    old = "\n".join(f"    value_{i} = compute({i})" for i in range(10, 40)).replace("value_20 =", "valu_20 =") + "\n"
    h = TE.rejection_hint(text, old)
    assert h.startswith("hint: the closest block is lines 11-40") and h.count("\n") <= TE.HINT_MAX_LINES + 2
    assert "more line(s) of that block" in h and len(h) <= TE.HINT_MAX_CHARS


def test_default_sharedtools_message_is_byte_identical(tmp_path):
    for old, kw in (("    def close(self):\n        if self.open:\n            self.open = Flase\n", {}),
                    ("x = 1\n", {"occurrence": 3})):
        (tmp_path / "a").mkdir(exist_ok=True)
        (tmp_path / "b").mkdir(exist_ok=True)
        base = _tools(tmp_path / "a", SharedTools, SRC + "x = 1\n")
        tol = _tools(tmp_path / "b", TolerantTools, SRC + "x = 1\n")
        b_out = base.call("edit_file", path="m.py", old=old, new="y\n", **kw)
        t_out = tol.call("edit_file", path="m.py", old=old, new="y\n", **kw)
        assert t_out.startswith(b_out) and "\nhint: " in t_out[len(b_out):]             # pinned text kept, then a hint


def test_hints_are_deterministic_so_repeats_are_still_caught(tmp_path):
    t = _tools(tmp_path, TolerantTools)
    call = dict(path="m.py", old="    def close(self):\n        if self.open:\n            self.open = Flase\n", new="x\n")
    assert t.call("edit_file", **call) == t.call("edit_file", **call)


def test_hints_never_read_outside_the_repository(tmp_path):
    t = _tools(tmp_path, TolerantTools)
    assert t.call("edit_file", path="../outside.py", old="a\nb\n", new="c\n").startswith("error: '../outside.py' is "
                                                                                         "outside the repository")
