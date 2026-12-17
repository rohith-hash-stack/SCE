"""R3 (harness version 2, every arm): the neutral before/after binding comparison (`r4/binding_check.py`), independent
of PRISM, and its place in the done gate (`docs/R1_R7_IMPLEMENTATION.md`, R3). The cases mirror the breadth study's
bd-move-02 (typing -> typing_extensions) and bd-move-05 (a class replaced by a tuple alias, or duplicated)."""
import os
import subprocess

from harness.experiments.r4.binding_check import (
    Snapshot,
    compare,
    free_names,
    module_of,
)

START = {
    "src/pkg/__init__.py": "",
    "src/pkg/cols.py": ("from typing import NamedTuple\n\nfrom .compat import is_subclass\n\n\n"
                        "def is_namedtuple(t):\n    return is_subclass(t, tuple) and NamedTuple in getattr(t, '__orig_bases__', ())\n"),
    "src/pkg/compat.py": "def is_subclass(a, b):\n    return isinstance(a, type) and issubclass(a, b)\n",
    "src/pkg/triplet.py": "from typing import NamedTuple\n\n\nclass Triplet(NamedTuple):\n    r: int\n",
    "src/pkg/color.py": ("from .triplet import Triplet\n\n\ndef blend(a, b):\n    return Triplet(a.r + b.r)\n\n\n"
                         "def helper():\n    return 1\n\n\ndef uses_helper():\n    return helper()\n"),
    "src/pkg/consts.py": "TABLE = [1, 2]\n",
    "src/pkg/helpers.py": "from pkg.consts import TABLE\n",
    "src/pkg/days.py": "from pkg.consts import TABLE\n\n\ndef day(i):\n    return TABLE[i]\n",
}


def _snap(files):
    return Snapshot(lambda p: files.get(p), sorted(files))


def _run(changes, removed=()):
    now = {k: v for k, v in START.items() if k not in removed}
    now.update(changes)
    return compare(_snap(START), _snap(now), sorted(set(changes) | set(removed)))


def test_module_names():
    assert module_of("src/pkg/cols.py") == ["pkg.cols", "src.pkg.cols"]
    assert module_of("src/pkg/__init__.py")[0] == "pkg"


def test_free_names():
    import ast
    fn = ast.parse("def f(a):\n    b = g(a)\n    import os\n    return os.path, b, h, len\n").body[0]
    assert free_names(fn) == {"g", "h"}


def test_bd_move_02_external_source_change_is_uncertain():
    new = "from typing_extensions import NamedTuple\n\nfrom .compat import is_subclass\n\n\ndef is_namedtuple(t):\n" \
          "    return is_subclass(t, tuple) and NamedTuple in getattr(t, '__orig_bases__', ())\n"
    f = _run({"src/pkg/cols_nt.py": new, "src/pkg/cols.py": "from .cols_nt import is_namedtuple\n"})
    assert [(x.kind, x.name, x.before, x.now) for x in f] == [
        ("uncertain", "NamedTuple", "typing.NamedTuple", "typing_extensions.NamedTuple")]
    assert f[0].file == "src/pkg/cols_nt.py" and "cannot be decided statically" in f[0].text()


def test_same_object_through_an_in_repo_re_export_is_not_a_change():
    new_days = "from pkg.helpers import TABLE\n\n\ndef day(i):\n    return TABLE[i]\n"
    assert _run({"src/pkg/days.py": new_days}) == []


def test_bd_move_05_class_replaced_by_an_alias_is_confirmed():
    moved = "from typing import Tuple\n\nTriplet = Tuple[int, int, int]\n\n\ndef blend(a, b):\n    return Triplet(a.r + b.r)\n"
    f = _run({"src/pkg/blend.py": moved, "src/pkg/color.py": "from .blend import blend\n\n\ndef helper():\n    return 1\n\n\n"
              "def uses_helper():\n    return helper()\n"})
    assert [(x.kind, x.name, x.before, x.now) for x in f] == [("confirmed", "Triplet", "pkg.triplet.Triplet",
                                                               "pkg.blend.Triplet")]


def test_bd_move_05_duplicated_class_is_confirmed():
    moved = ("from typing import NamedTuple\n\n\nclass Triplet(NamedTuple):\n    r: int\n\n\n"
             "def blend(a, b):\n    return Triplet(a.r + b.r)\n")
    f = _run({"src/pkg/blend.py": moved, "src/pkg/color.py": "def helper():\n    return 1\n\n\n"
              "def uses_helper():\n    return helper()\n"})
    assert len(f) == 1 and f[0].kind == "confirmed" and f[0].now == "pkg.blend.Triplet"


def test_unbound_name_is_confirmed():
    moved = "def blend(a, b):\n    return Triplet(a.r + b.r)\n"
    f = _run({"src/pkg/blend.py": moved, "src/pkg/color.py": "def helper():\n    return 1\n\n\n"
              "def uses_helper():\n    return helper()\n"})
    assert len(f) == 1 and f[0].kind == "confirmed" and f[0].now.startswith("unbound")


def test_moving_a_helper_together_is_the_same_object():
    new_mod = "def helper():\n    return 1\n\n\ndef uses_helper():\n    return helper()\n"
    color = "from .triplet import Triplet\n\n\ndef blend(a, b):\n    return Triplet(a.r + b.r)\n"
    assert _run({"src/pkg/util.py": new_mod, "src/pkg/color.py": color}) == []


def test_importing_back_from_the_old_module_is_the_same_object():
    new_mod = "from .color import helper\n\n\ndef uses_helper():\n    return helper()\n"
    color = ("from .triplet import Triplet\n\n\ndef blend(a, b):\n    return Triplet(a.r + b.r)\n\n\n"
             "def helper():\n    return 1\n")
    assert _run({"src/pkg/util.py": new_mod, "src/pkg/color.py": color}) == []


def test_unchanged_definitions_are_quiet():
    assert _run({"src/pkg/color.py": START["src/pkg/color.py"] + "\n\nX = 1\n"}) == []


def test_validator_does_not_import_prism():
    import harness.experiments.r4.binding_check as bc
    src = open(bc.__file__).read()
    assert "import prism" not in src and "from prism" not in src


# ---------------------------------------------------------------------------------------------- in the done gate
def _repo(tmp_path):
    work = str(tmp_path)
    for p, text in START.items():
        os.makedirs(os.path.dirname(os.path.join(work, p)), exist_ok=True)
        open(os.path.join(work, p), "w").write(text)
    for cmd in (["init", "-q"], ["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"]):
        subprocess.run(["git", *cmd], cwd=work, check=True)
    from harness.experiments.r3.runner import snapshot_tree
    return work, snapshot_tree(work)


class _Env:
    def run_test(self, rel, ids=None):
        return {"parsed": True, "tests": {}}


def test_done_gate_challenges_once_then_accepts(tmp_path):
    from harness.experiments.r4.done_gate import DoneGate
    work, start = _repo(tmp_path)
    open(os.path.join(work, "src/pkg/blend.py"), "w").write(
        "from typing import Tuple\n\nTriplet = Tuple[int, int, int]\n\n\ndef blend(a, b):\n    return Triplet(a.r + b.r)\n")
    open(os.path.join(work, "src/pkg/color.py"), "w").write("def helper():\n    return 1\n\n\ndef uses_helper():\n"
                                                            "    return helper()\n")
    task = {"id": "t", "family": "B", "visible_start_pass": {}}
    assert DoneGate(task, work, _Env(), start).check() == (True, "done")          # version 1: no binding check
    gate = DoneGate(task, work, _Env(), start, binding=True)
    ok, msg = gate.check()
    assert not ok and "Changed (each now refers to a different object)" in msg and "pkg.triplet.Triplet" in msg
    assert "call done again" in msg and gate.last_binding[0]["kind"] == "confirmed"
    assert gate.check() == (True, "done")                                          # the same findings: accepted


def test_import_from_a_module_that_does_not_define_the_name_is_confirmed():
    moved = "from .consts import Triplet\n\n\ndef blend(a, b):\n    return Triplet(a.r + b.r)\n"
    f = _run({"src/pkg/blend.py": moved, "src/pkg/color.py": "def helper():\n    return 1\n\n\n"
              "def uses_helper():\n    return helper()\n"})
    assert len(f) == 1 and f[0].kind == "confirmed" and "does not define it (ImportError)" in f[0].now


def test_a_star_import_makes_it_uncertain():
    moved = "from .consts import Triplet\n\n\ndef blend(a, b):\n    return Triplet(a.r + b.r)\n"
    f = _run({"src/pkg/blend.py": moved, "src/pkg/consts.py": "from .other import *\nTABLE = [1, 2]\n",
              "src/pkg/color.py": "def helper():\n    return 1\n\n\ndef uses_helper():\n    return helper()\n"})
    assert len(f) == 1 and f[0].kind == "uncertain"
