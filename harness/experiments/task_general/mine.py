"""The shared offline benchmark for task-general PRISM (docs/architecture/TASK_GENERAL_PRISM_AUDIT.md section 5;
docs/r4/phase1/BENCHMARK.md): instances mined deterministically from the git history of the R4 repositories.

    python -B -m harness.experiments.task_general.mine CLONES_DIR OUT.jsonl [--per-track N] [--max-commits M]

Three tracks, each instance an upstream commit on the first-parent history with its parent as the start state:

| track | a commit that | ground truth |
|---|---|---|
| `bugfix` | says it fixes something (`fix`, `bug`, `regression`, `crash`, `error`, an issue number) and changes at least one non-test Python source file and at least one test file | the source files and the functions (`def` headers whose bodies the diff touches) it changed; the test files and the test functions it added or changed (the anchor a Phase 2 traceback slice starts from) |
| `field` | adds, removes or renames a field of a class (a class-level annotated assignment `name: T = ...`, or `name = fields.X(...)` / `Field(...)` / `attr.ib(...)` in a class body) in a non-test source file, and changes at least one other file | the class and field names; every other file the commit changed (the consumers a contract-anchored slice should reach) |
| `feature` | adds a function or class that is registered (a decorator on the new definition, or a registration call naming it in the same commit) and changes at least one test file | the new definition, the registration lines, the test files, and the other source files it changed (wiring, barrels, config) |

Only commits touching at most `MAX_FILES` files (12) are kept, so the ground truth is a coherent change. Selection is
deterministic: the newest qualifying commits first, up to `--per-track` per repository and track.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess

MAX_FILES = 12
FIX = re.compile(r"\b(fix(es|ed)?|bug|regression|crash|error|issue|#\d+)\b", re.I)
DEF = re.compile(r"^(\s*)(?:async\s+)?(def|class)\s+([A-Za-z_]\w*)")
DECOR = re.compile(r"^\s*@[\w.]+")
#: decorators that do not register anything: a new definition carrying only these is not a `feature` instance
NOT_REGISTRATION = {"property", "staticmethod", "classmethod", "cached_property", "functools.cached_property",
                    "wraps", "functools.wraps", "dataclass", "dataclasses.dataclass", "overload", "typing.overload",
                    "abstractmethod", "abc.abstractmethod", "override", "typing.override", "typing_extensions.override",
                    "final", "deprecated", "total_ordering", "functools.total_ordering", "lru_cache", "cache",
                    "functools.lru_cache", "functools.cache", "contextmanager", "contextlib.contextmanager",
                    "asynccontextmanager", "contextlib.asynccontextmanager", "runtime_checkable", "attr.s", "attrs.define",
                    "define", "frozen", "attr.define", "attr.frozen", "pytest.fixture", "fixture", "setter", "getter",
                    "deleter", "no_type_check", "typing.no_type_check", "singledispatch", "functools.singledispatch", "unique", "enum.unique"}
SKIP_SUBJECT = re.compile(r"\b(pyupgrade|ruff|black|isort|flake8|lint|format(ting)?|typing|type hints?|typo|"
                          r"bump|release|changelog|docs?:|chore)\b", re.I)
FIELD_CALLS = ("field", "Field", "ib", "attrib", "fields")


def _field_name(line: str) -> str | None:
    """The name a class-body line declares as a field: `name: T [= ...]`, or `name = fields.X(...)` /
    `Field(...)` / `attr.ib(...)` / `field(...)`. None for anything else (docstrings, methods, plain constants)."""
    import ast as _ast
    try:
        node = _ast.parse(line.strip()).body[0]
    except (SyntaxError, IndexError):
        return None
    if isinstance(node, _ast.AnnAssign) and isinstance(node.target, _ast.Name):
        ann = _ast.unparse(node.annotation)
        if node.target.id.isupper() or "ClassVar" in ann or "Final" in ann:
            return None                           # a class constant, not an instance field
        return node.target.id
    if isinstance(node, _ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], _ast.Name) \
            and isinstance(node.value, _ast.Call):
        f = node.value.func
        leaf = f.attr if isinstance(f, _ast.Attribute) else f.id if isinstance(f, _ast.Name) else ""
        base = f.value.id if isinstance(f, _ast.Attribute) and isinstance(f.value, _ast.Name) else ""
        if leaf in FIELD_CALLS or base in ("fields", "attr", "attrs", "dataclasses", "ma", "mm"):
            return node.targets[0].id
    return None


def _registering(decorator: str) -> bool:
    name = decorator.split("#", 1)[0].lstrip("@").split("(", 1)[0].strip()
    low = name.rsplit(".", 1)[-1].lower()
    if any(w in low for w in ("property", "cache", "deprecat", "overload", "wraps", "dataclass", "contextmanager",
                              "abstract", "override", "fixture")):
        return False
    return name not in NOT_REGISTRATION and name.rsplit(".", 1)[-1] not in {"setter", "getter", "deleter", "register_type"} \
        and not name.startswith(("pytest.", "mock.", "patch"))


REGISTER = re.compile(r"\b(register\w*|add_url_rule|add_route|add_command|add_typer|connect|subscribe|on|route|"
                      r"include_router|add_api_route|add_middleware|entry_points?)\s*\(")


def git(repo: str, *args: str) -> str:
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, errors="replace").stdout


def is_test(path: str) -> bool:
    b = path.rsplit("/", 1)[-1]
    return path.startswith(("tests/", "test/", "testing/")) or "/tests/" in path or "/test/" in path \
        or b.startswith("test_") or b.endswith("_test.py") or b == "conftest.py"


def is_source(path: str) -> bool:
    return path.endswith(".py") and not is_test(path) and not path.startswith(("docs/", "doc/", "examples/",
                                                                               "benchmarks/", "scripts/"))


def hunks(repo: str, commit: str, path: str) -> list[dict]:
    """The commit's hunks for one file: new-file line ranges, added and removed lines."""
    diff = git(repo, "show", "--format=", "-U0", "--no-color", commit, "--", path)
    out, cur = [], None
    for line in diff.splitlines():
        m = re.match(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
        if m:
            cur = {"old_start": int(m.group(1)), "old_len": int(m.group(2) or 1), "new_start": int(m.group(3)),
                   "new_len": int(m.group(4) or 1), "added": [], "removed": []}
            out.append(cur)
        elif cur is not None and line.startswith("+") and not line.startswith("+++"):
            cur["added"].append(line[1:])
        elif cur is not None and line.startswith("-") and not line.startswith("---"):
            cur["removed"].append(line[1:])
    return out


def enclosing_defs(text: str, lines: set[int]) -> list[str]:
    """Qualified-by-nesting names (`Class.method`) of the definitions containing any of `lines` (1-based)."""
    src = text.splitlines()
    stack, out = [], set()
    for i, line in enumerate(src, 1):
        m = DEF.match(line)
        if m and line.strip():
            ind = len(m.group(1))
            while stack and stack[-1][0] >= ind:
                stack.pop()
            stack.append((ind, m.group(3)))
        elif line.strip() and not line.lstrip().startswith(("#", "@", ")", "]", "}")):
            ind = len(line) - len(line.lstrip())
            while stack and stack[-1][0] >= ind:
                stack.pop()
        if i in lines and stack:
            out.add(".".join(n for _i, n in stack))
    return sorted(out)


def changed_lines(h: list[dict]) -> set[int]:
    s = set()
    for x in h:
        s.update(range(x["new_start"], x["new_start"] + max(1, x["new_len"])))
    return s


def mine_repo(repo: str, name: str, per_track: int, max_commits: int) -> list[dict]:
    log = git(repo, "log", "--first-parent", "--no-merges", f"-n{max_commits}", "--format=%H%x00%P%x00%s",
              "HEAD").splitlines()
    found = {"bugfix": [], "field": [], "feature": []}
    for row in log:
        if all(len(v) >= per_track for v in found.values()):
            break
        commit, parents, subject = (row.split("\x00") + ["", ""])[:3]
        parent = parents.split()[0] if parents else ""
        if not parent or SKIP_SUBJECT.search(subject):
            continue
        files = [f for f in git(repo, "show", "--format=", "--name-only", commit).splitlines() if f]
        if not files or len(files) > MAX_FILES:
            continue
        src = [f for f in files if is_source(f)]
        tests = [f for f in files if is_test(f) and f.endswith(".py")]
        base = {"repo": name, "commit": commit, "parent": parent, "subject": subject[:200], "files": files}
        # ---- bugfix
        if len(found["bugfix"]) < per_track and FIX.search(subject) and src and tests:
            funcs, tfuncs = {}, {}
            for f in src:
                text = git(repo, "show", f"{commit}:{f}")
                funcs[f] = enclosing_defs(text, changed_lines(hunks(repo, commit, f)))
            for f in tests:
                text = git(repo, "show", f"{commit}:{f}")
                tfuncs[f] = [d for d in enclosing_defs(text, changed_lines(hunks(repo, commit, f)))
                             if d.rsplit(".", 1)[-1].startswith("test")]
            if any(funcs.values()) and any(tfuncs.values()):
                found["bugfix"].append({**base, "track": "bugfix", "gold_files": src,
                                        "gold_functions": {f: v for f, v in funcs.items() if v},
                                        "test_files": tests, "test_functions": {f: v for f, v in tfuncs.items() if v}})
                continue
        # ---- field
        if len(found["field"]) < per_track and len(files) >= 2:
            fields = []
            for f in src:
                h = hunks(repo, commit, f)
                text_new = git(repo, "show", f"{commit}:{f}")
                text_old = git(repo, "show", f"{parent}:{f}")
                for x in h:
                    for side, lines, text, start in (("added", x["added"], text_new, x["new_start"]),
                                                     ("removed", x["removed"], text_old, x["old_start"])):
                        for k, line in enumerate(lines):
                            if not re.match(r"^ {4}\S", line):
                                continue                   # a class body's own statements only
                            fname = _field_name(line)
                            if not fname:
                                continue
                            cls = enclosing_defs(text, {start + k})
                            if cls and "." not in cls[0] and cls[0][:1].isupper():
                                fields.append({"file": f, "class": cls[0], "field": fname, "change": side})
            pairs = {}
            for x in fields:
                pairs.setdefault((x["class"], x["field"]), set()).add(x["change"])
            # a field both removed and added (a re-declared, reformatted or retyped line) is left out: only fields
            # that appear or disappear (added, removed, renamed) count
            fields = [x for x in fields if pairs[(x["class"], x["field"])] != {"added", "removed"}]
            names = {(x["class"], x["field"]) for x in fields}
            if fields and len(names) <= 6:
                decl = sorted({x["file"] for x in fields})
                others = [f for f in files if f not in decl and f.endswith(".py")]
                if others:
                    found["field"].append({**base, "track": "field", "fields": fields, "declaring_files": decl,
                                           "gold_files": others})
                    continue
        # ---- feature
        if len(found["feature"]) < per_track and tests and src:
            new_defs, regs = [], []
            for f in src:
                for x in hunks(repo, commit, f):
                    added = x["added"]
                    for k, line in enumerate(added):
                        m = DEF.match(line)
                        if m and not x["removed"] or (m and m.group(3) not in " ".join(x["removed"])):
                            if m and k > 0 and DECOR.match(added[k - 1]) and _registering(added[k - 1].strip()):
                                new_defs.append({"file": f, "name": m.group(3), "kind": m.group(2),
                                                 "decorator": added[k - 1].strip()[:120]})
                        if REGISTER.search(line) and not line.lstrip().startswith("#"):
                            regs.append({"file": f, "line": line.strip()[:160]})
            names = {d["name"] for d in new_defs}
            regs = [r for r in regs if any(n in r["line"] for n in names)] or regs
            if new_defs and (regs or any(d["decorator"] for d in new_defs)):
                found["feature"].append({**base, "track": "feature", "new_definitions": new_defs[:6],
                                         "registrations": regs[:6], "test_files": tests,
                                         "gold_files": [f for f in src if f not in {d["file"] for d in new_defs}],
                                         "definition_files": sorted({d["file"] for d in new_defs})})
    return [x for v in found.values() for x in v]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("clones")
    ap.add_argument("out")
    ap.add_argument("--per-track", type=int, default=3)
    ap.add_argument("--max-commits", type=int, default=1500)
    a = ap.parse_args(argv)
    rows = []
    for name in sorted(os.listdir(a.clones)):
        repo = os.path.join(a.clones, name)
        if os.path.isdir(os.path.join(repo, ".git")):
            got = mine_repo(repo, name, a.per_track, a.max_commits)
            rows += got
            print(name, {t: sum(1 for x in got if x["track"] == t) for t in ("bugfix", "field", "feature")}, flush=True)
    with open(a.out, "w") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    print(len(rows), "instances ->", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
