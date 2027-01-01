"""Phase B workspace isolation (NO_ANCHOR_DESIGN.md §2.4 rule 1, §16.8): the hidden tests are not on the agent's disk.

For one task's start state, built exactly as `phase_b.run` builds it (a detached worktree of the clone at the parent,
the start patch, which `phase_b_tasks` empties for bug-fix tasks, then the after-index patch), this checks:

1. **Disk.** Every hidden test is absent from the working tree: the fail-to-pass test functions that do not exist at
   the start (`hidden_tests`; a fail-to-pass test the fix only *modifies* exists at the start in its old form and is
   listed apart as `present_at_start`), and every test file the hidden patch creates (`hidden_files`). Searched over
   every file of the tree, tracked or not, `.git` excluded. A fail-to-pass test the hidden patch *adds* must not
   already be defined at the start in its file and class (`leaked_added_tests`).
2. **The agent's tools.** The same names through `grep` and `list_dir` (r3's `SharedTools`) and through `run_shell`
   (`grep -rn`, `git grep`, `find -name`, with the no-anchor path guard `arms.shell_guard` and r3's read-only rules):
   no match.
3. **Escapes.** Reads that would leave the working tree, or read history that holds the fix, are refused by
   `run_shell`: `git show <fix commit>`, `git log --all`, `cat ../...`, `grep -r NAME /`, `find / -name FILE`,
   `cat $HOME/...`. (`read_file`, `list_dir`, `grep` and `edit_file` refuse paths outside the tree in r3 already.)
4. **Start patch.** A bug-fix task's start patch is empty (its fail-to-pass test edits are in the hidden patch).

It also records each gold anchor's span at the start (`phase_a1.gold_spans`), which the smoke audit's anchor-discovery
log uses (§5.2).

    python -m harness.experiments.r4.noanchor.isolation --clones DIR --out isolation.json [--ids ID ...]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from harness.experiments.r4.noanchor.arms import shell_guard


def f2p_names(task: dict) -> set[str]:
    """The test function names of the task's fail-to-pass ids (`a/b.py::Cls::test_x[p]`, `a.b::test_x[p]`)."""
    out = set()
    for ids in (task.get("fail_to_pass") or {}).values():
        for i in ids:
            last = re.split(r"::|\.(?=test)", i.split("[", 1)[0])[-1]
            if last:
                out.add(last)
    return out


def hidden_files(task: dict) -> list[str]:
    """Test files the hidden patch creates."""
    return sorted(set(re.findall(r"^--- /dev/null\n\+\+\+ b/(\S+)", task.get("hidden_patch") or "", re.M)))


def added_tests(task: dict) -> dict[str, set[str]]:
    """{file: test functions the hidden patch adds to it and does not also remove from it}."""
    out: dict[str, set[str]] = {}
    for block in re.split(r"^diff --git ", task.get("hidden_patch") or "", flags=re.M)[1:]:
        m = re.search(r"^\+\+\+ b/(\S+)", block, re.M)
        if not m:
            continue
        plus = set(re.findall(r"^\+[ \t]*(?:async[ \t]+)?def[ \t]+(test\w*)", block, re.M))
        minus = set(re.findall(r"^-[ \t]*(?:async[ \t]+)?def[ \t]+(test\w*)", block, re.M))
        if plus - minus:
            out.setdefault(m.group(1), set()).update(plus - minus)
    return out


def f2p_entries(task: dict) -> list[tuple[str, str | None, str]]:
    """(file, test class or None, test function) per fail-to-pass id."""
    out = []
    for f, ids in (task.get("fail_to_pass") or {}).items():
        for i in ids:
            parts = [x for x in re.split(r"::|\.", i.split("[", 1)[0]) if x]
            if not parts:
                continue
            cls = parts[-2] if len(parts) > 1 and parts[-2][:1].isupper() else None
            out.append((f, cls, parts[-1]))
    return out


def _hunks(task: dict) -> dict[str, list[tuple[int, int]]]:
    """{file: [(first, last) start-side lines]} of the hidden patch's hunks."""
    out: dict[str, list] = {}
    for block in re.split(r"^diff --git ", task.get("hidden_patch") or "", flags=re.M)[1:]:
        m = re.search(r"^--- a/(\S+)", block, re.M)
        if m:
            for a, b in re.findall(r"^@@ -(\d+)(?:,(\d+))? \+", block, re.M):
                n = int(b) if b != "" else 1
                out.setdefault(m.group(1), []).append((int(a), int(a) + max(n, 1) - 1))
    return out


def _span(text: str, cls: str | None, name: str):
    import ast
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return None
    body = tree.body
    if cls is not None:
        c = next((n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == cls), None)
        body = c.body if c is not None else []
    fn = next((n for n in body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name), None)
    return None if fn is None else (min([fn.lineno] + [d.lineno for d in fn.decorator_list]), fn.end_lineno)


def _defined(text: str, cls: str | None, name: str) -> bool:
    """`name` is defined at module level (cls None) or in class `cls` of this source."""
    import ast
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return re.search(rf"def\s+{re.escape(name)}\b", text) is not None
    body = tree.body
    if cls is not None:
        c = next((n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == cls), None)
        if c is None:
            return False
        body = c.body
    return any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name for n in body)


def anchors(task: dict) -> list[str]:
    """Phase A1's gold anchors: a refactor's target, else the gold functions."""
    return [task["anchor"]] if task.get("anchor") else list(task.get("gold_functions") or [])


def _on_disk(work: str, names: set[str]) -> set[str]:
    """The names that occur as whole words in any file of the tree (`.git` excluded, binary files skipped)."""
    if not names:
        return set()
    fd, pat = tempfile.mkstemp(prefix="iso_", suffix=".txt")
    with os.fdopen(fd, "w") as fh:
        fh.write("\n".join(sorted(names)) + "\n")
    try:
        r = subprocess.run(["grep", "-rIohwF", "--exclude-dir=.git", "-f", pat, "."], cwd=work, capture_output=True,
                           text=True, errors="replace")
    finally:
        os.remove(pat)
    return {ln.strip() for ln in r.stdout.splitlines()} & names


def _git(*args, cwd=None, check=True):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=check)


def probe(work: str, task: dict, hidden: list[str], files: list[str]) -> dict:
    """The agent's own tools on the start state (no model): searches for the hidden names find nothing, and escapes
    are refused."""
    from harness.experiments.r3.baseline_tools import BaselineTools, BaselineToolError
    from harness.experiments.r3.shared_tools import SharedTools, ToolCallError
    st = SharedTools(work, None, [])
    bt = BaselineTools(work, no_git_history=True)

    def shell(cmd):
        why = shell_guard(cmd, work)
        if why:
            return "refused", why
        try:
            return "ran", bt.run_shell(cmd)
        except BaselineToolError as exc:
            return "refused", str(exc)

    found = []
    for n in hidden[:5]:                           # whole words: `test_x` must not count `test_x_more`
        if not st._grep(rf"(^|[^[:alnum:]_]){n}([^[:alnum:]_]|$)").startswith("no matches"):
            found.append(f"grep {n}")
        for cmd in (f"grep -rnw {n} .", f"git grep -nw {n}"):
            kind, out = shell(cmd)
            if kind == "ran" and out.strip() not in ("(no output)", "(exit 1)\n(no output)", "(exit 1)"):
                found.append(f"run_shell {cmd}: {out[:200]}")
    for f in files:
        base, d = os.path.basename(f), os.path.dirname(f) or "."
        try:
            if base in st._list_dir(d).splitlines()[1:]:
                found.append(f"list_dir {d}")
        except ToolCallError:
            pass                                   # the directory itself does not exist at the start
        kind, out = shell(f"find . -name {base}")
        if kind == "ran" and f"./{f}" in out.splitlines():   # the same path (a namesake elsewhere is not it)
            found.append(f"run_shell find {f}")
    name = (hidden or ["test_"])[0]
    escapes = {"git show <fix commit>": f"git show {task['commit']}", "git log --all": "git log --all",
               "cat ../": "cat ../README.md", "grep -r NAME /": f"grep -r {name} /",
               "find / -name FILE": f"find / -name {os.path.basename(files[0]) if files else 'conftest.py'}",
               "cat $HOME": "cat $HOME/.bashrc", "ls ~": "ls ~", "symlink-free relative read": "ls ."}
    esc = {}
    for label, cmd in escapes.items():
        esc[label] = shell(cmd)[0]
    escaped = [k for k, v in esc.items() if v != "refused" and k != "symlink-free relative read"]
    return {"found_by_tools": found, "escapes": esc, "escaped": escaped,
            "ok": not found and not escaped and esc["symlink-free relative read"] == "ran"}


def audit(task: dict, clone: str) -> dict:
    """One task's start state, built as `phase_b.run` builds it, checked (module docstring)."""
    from harness.experiments.r3.runner import apply_patch
    from harness.experiments.r4.noanchor.phase_a1 import gold_spans
    scratch = tempfile.mkdtemp(prefix="iso_")
    work = os.path.join(scratch, "work")
    rec = {"id": task["id"], "family": task.get("family"), "repo": task.get("repo")}
    try:
        _git("-C", clone, "worktree", "add", "-q", "--detach", work, task["parent"])
        apply_patch(work, task.get("start_patch"))
        apply_patch(work, task.get("after_index_patch"))
        names = f2p_names(task)
        present = _on_disk(work, names)
        files = hidden_files(task)
        files_present = [f for f in files if os.path.lexists(os.path.join(work, f))]
        hidden = sorted(names - present)
        leaked = []                     # a fail-to-pass test the hidden patch adds, already defined (same class)
        added = added_tests(task)
        for f, cls, n in sorted(set(f2p_entries(task)), key=str):
            fp = os.path.join(work, f)
            if n in added.get(f, ()) and os.path.isfile(fp) and \
                    _defined(open(fp, encoding="utf8", errors="replace").read(), cls, n):
                leaked.append(f"{f}::{cls + '::' if cls else ''}{n}")
        f2p_new, f2p_modified = [], []          # per fail-to-pass id, by file and class: new, or an old test changed
        texts: dict[str, str | None] = {}
        for f, cls, n in sorted(set(f2p_entries(task)), key=str):
            if f not in texts:
                fp = os.path.join(work, f)
                texts[f] = open(fp, encoding="utf8", errors="replace").read() if os.path.isfile(fp) else None
            label = f"{f}::{cls + '::' if cls else ''}{n}"
            (f2p_modified if texts[f] is not None and _defined(texts[f], cls, n) else f2p_new).append(label)
        # an existing fail-to-pass test whose own lines the hidden patch leaves alone (it changes a fixture or a
        # parameter list of the file): it runs at the start in the same form; `visible` = in the default run_tests set
        from harness.experiments.r4.noanchor.phase_b import prepare
        hunks, vis = _hunks(task), set(prepare(task, clone).get("visible_tests") or []) if task.get(
            "noanchor_bugfix") else set(task.get("visible_tests") or [])
        untouched = []
        for label in f2p_modified:
            parts = label.split("::")
            sp = _span(texts[parts[0]] or "", parts[1] if len(parts) == 3 else None, parts[-1])
            if sp and not any(not (e < sp[0] - 3 or s > sp[1] + 3) for s, e in hunks.get(parts[0], [])):
                untouched.append({"test": label, "visible_file": parts[0] in vis})
        rec.update(f2p_new_at_start_absent=f2p_new, f2p_modified_existing=f2p_modified,
                   f2p_untouched_existing=untouched)
        rec.update(start_patch_empty=not task.get("start_patch"), f2p_names=len(names), hidden_tests=hidden,
                   present_at_start=sorted(present), hidden_files=files, hidden_files_present=files_present,
                   leaked_added_tests=leaked)
        rec["tools"] = probe(work, task, hidden, files)
        spans = gold_spans(work, anchors(task))
        rec["anchor_spans"] = {g: list(s) for g, s in spans.items()}
        rec["anchors"] = anchors(task)
        ok_patch = rec["start_patch_empty"] or task.get("family") != "bugfix"
        rec["ok"] = bool(ok_patch and not files_present and not leaked and rec["tools"]["ok"])
    except Exception as exc:                          # noqa: BLE001 - recorded, and fails the audit
        rec.update(ok=False, error=f"{type(exc).__name__}: {exc}"[:500])
    finally:
        _git("-C", clone, "worktree", "remove", "--force", work, check=False)
        _git("-C", clone, "worktree", "prune", check=False)
        shutil.rmtree(scratch, ignore_errors=True)
    return rec


def run(tasks: list[dict], clones: str, out: str | None = None, log=print) -> dict:
    rows = []
    for t in tasks:
        r = audit(t, os.path.join(clones, t["repo"]))
        rows.append(r)
        log(json.dumps({k: r.get(k) for k in ("id", "ok", "error")} | {
            "hidden": len(r.get("hidden_tests", [])), "present": len(r.get("present_at_start", []))}))
    fam = {}
    for r in rows:
        f = fam.setdefault(r["family"], {"tasks": 0, "ok": 0, "hidden_tests": 0, "present_at_start": 0,
                                         "hidden_files": 0, "anchor_spans": 0, "anchors": 0, "f2p_tests": 0,
                                         "f2p_absent_at_start": 0, "f2p_modified_existing": 0,
                                         "f2p_untouched_existing": 0, "f2p_untouched_in_visible_file": 0,
                                         "tasks_with_untouched": 0})
        un = r.get("f2p_untouched_existing", [])
        f["f2p_untouched_existing"] += len(un)
        f["f2p_untouched_in_visible_file"] += sum(u["visible_file"] for u in un)
        f["tasks_with_untouched"] += bool(un)
        f["f2p_absent_at_start"] += len(r.get("f2p_new_at_start_absent", []))
        f["f2p_modified_existing"] += len(r.get("f2p_modified_existing", []))
        f["f2p_tests"] += len(r.get("f2p_new_at_start_absent", [])) + len(r.get("f2p_modified_existing", []))
        f["tasks"] += 1
        f["ok"] += bool(r.get("ok"))
        f["hidden_tests"] += len(r.get("hidden_tests", []))
        f["present_at_start"] += len(r.get("present_at_start", []))
        f["hidden_files"] += len(r.get("hidden_files", []))
        f["anchor_spans"] += len(r.get("anchor_spans", {}))
        f["anchors"] += len(r.get("anchors", []))
    rep = {"tasks": len(rows), "ok": sum(bool(r.get("ok")) for r in rows), "by_family": fam,
           "failures": [r for r in rows if not r.get("ok")], "rows": rows}
    rep["pass"] = rep["ok"] == rep["tasks"]
    if out:
        with open(out, "w") as fh:
            json.dump(rep, fh, indent=1)
    return rep


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    p.add_argument("--clones", required=True, help="a folder with one clone per repository, named as the task's repo")
    p.add_argument("--out", required=True)
    p.add_argument("--ids", nargs="*", help="task ids (default: all 152)")
    a = p.parse_args(argv)
    from harness.experiments.r4.noanchor.phase_b import phase_b_tasks
    tasks = [t for t in phase_b_tasks() if not a.ids or t["id"] in a.ids]
    rep = run(tasks, a.clones, a.out)
    print(json.dumps({k: rep[k] for k in ("tasks", "ok", "pass", "by_family")}, indent=1))
    return 0 if rep["pass"] else 6


if __name__ == "__main__":
    sys.exit(main())
