"""Track B package-shadow check (`post_edit_checks.package_shadow`, UGateway `package_shadow_check`; §16.28)."""
from __future__ import annotations

import os

from harness.experiments.r4.noanchor import post_edit_checks as PC
from harness.experiments.r4.noanchor.ugateway import UGateway
from prism.gateway.gateway import Gateway

TRANSFORMS = '''def eliminate_distinct_on(e):
    return e


def remove_unique_constraints(e):
    return e
'''


def _write(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write(text)


def _sqlglot(tmp_path):
    """`bd-move-08-na`'s shape: `sqlglot/transforms.py` and a generator importing from it."""
    root = str(tmp_path)
    _write(root, "sqlglot/__init__.py", "")
    _write(root, "sqlglot/transforms.py", TRANSFORMS)
    _write(root, "sqlglot/generators/hive.py",
           "from sqlglot.transforms import eliminate_distinct_on, remove_unique_constraints\n")
    _write(root, "sqlglot/generators/__init__.py", "")
    return root


def _no_refs(_sym):
    raise KeyError(_sym)


# ------------------------------------------------------------------------------------------------ package shadowing
def test_a_new_package_next_to_its_module_is_reported(tmp_path):
    root = _sqlglot(tmp_path)
    _write(root, "sqlglot/transforms/__init__.py", "")                # what both PRISM runs created
    s = PC.package_shadow(root, "sqlglot/transforms/__init__.py")
    assert s["package"] == "sqlglot/transforms/" and s["module"] == "sqlglot/transforms.py"
    assert s["importers"] == ["sqlglot/generators/hive.py"]
    assert PC.package_shadow(root, "sqlglot/transforms/constraints.py")["package"] == "sqlglot/transforms/"


def test_no_report_without_a_same_named_module(tmp_path):
    root = _sqlglot(tmp_path)
    _write(root, "sqlglot/relocated/__init__.py", "")
    assert PC.package_shadow(root, "sqlglot/relocated/__init__.py") is None
    assert PC.package_shadow(root, "sqlglot/relocated_ops.py") is None       # the task's intended new file
    assert PC.package_shadow(root, "sqlglot/transforms.py") is None          # editing the module itself


def _create(gw, root, rel, text, turn):
    args = {"path": rel, "old": "", "new": text}
    assert not gw.before(turn, "edit_file", args).block
    _write(root, rel, text)
    return gw.after(turn, "edit_file", args, f"created {rel}", False)


def test_ugateway_notes_the_shadow_once_only_with_the_switch(tmp_path):
    root = _sqlglot(tmp_path)
    off = UGateway(root, _no_refs, fixes=True)
    assert "is now a package" not in _create(off, root, "sqlglot/transforms/__init__.py", "", 1)
    root2 = _sqlglot(tmp_path / "b")
    on = UGateway(root2, _no_refs, fixes=True, package_shadow_check=True)
    out = _create(on, root2, "sqlglot/transforms/__init__.py", "", 1)
    assert "`sqlglot/transforms/` is now a package next to the module `sqlglot/transforms.py`" in out
    assert "sqlglot/generators/hive.py" in out
    again = _create(on, root2, "sqlglot/transforms/constraints.py", TRANSFORMS, 2)
    assert "is now a package" not in again                                   # once per package
    assert [e["type"] for e in on.events].count("package_shadow") == 1


def test_a_package_init_reexport_is_already_a_move_place(tmp_path):
    """No switch needed: the move gateway already tracks `from .transforms import name` in an `__init__.py`."""
    import subprocess
    root = _sqlglot(tmp_path)
    _write(root, "sqlglot/__init__.py", "from .transforms import remove_unique_constraints\n")
    subprocess.run(["git", "init", "-q", root], check=True)                  # the gateway finds files by `git grep`
    d = {"target": "sqlglot.transforms.remove_unique_constraints", "leaf": "remove_unique_constraints",
         "file": "sqlglot/transforms.py", "rows": []}
    g = Gateway(root, "Move the function `remove_unique_constraints` from `sqlglot/transforms.py` into a new module "
                      "`sqlglot/relocated_ops.py`.", lambda _s: d, families=True)
    assert ("sqlglot/__init__.py", 1) in set(g.pending())
    assert ("sqlglot/generators/hive.py", 1) in set(g.pending())
