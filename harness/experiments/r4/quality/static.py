"""Dimension B: static code quality and security, the same tools and rules for every run and both arms.

Each tool runs on a copy of the analysed files of one state (START, FINAL, or GOLD, the reference change), never in
the results folder. A finding is NEW only if FINAL has it and START does not: findings are matched as a multiset on
(tool, rule, file, the source line's text without surrounding whitespace); what is left is then matched on
(tool, rule, file) (a pre-existing finding whose line was edited), and then on (tool, rule, text) in any analysed
START file (code moved between files). Only what remains is new. The same matching on GOLD gives the control: what the
reference change itself introduces under the same rules.

Tools (versions recorded by `evaluate.versions`), always as `python -m <tool>` of `--tool-python`:
- ruff, `--isolated` (the repository's own configuration ignored, so every task is held to the same rules), rules
  `E4,E7,E9,F,B` (pycodestyle errors, pyflakes, flake8-bugbear). Severity: high for what cannot run as written
  (syntax errors, undefined names; but an undefined name on a `def` or annotation line of a module with
  `from __future__ import annotations` is medium, never evaluated at run time), low for unused imports and variables
  and style, medium otherwise;
- bandit (security); B101 (`assert`) is skipped in test files, where it is the norm;
- radon cc (cyclomatic complexity per function);
- mypy, optional (`--mypy`), on the changed files in the reconstructed worktree with the task environment's Python.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from collections import Counter

RUFF_RULES = "E4,E7,E9,F,B"
#: ruff rules that mean the code cannot run as written (syntax errors, undefined names, invalid comparisons)
RUFF_HIGH = re.compile(r"^(E9\d\d|F63\d|F7\d\d|F82\d)$")
RUFF_LOW = re.compile(r"^(F401|F841|F811|E4\d\d|E7\d\d|F541)$")
TEST_FILE = re.compile(r"(^|/)(tests?/|test_[^/]*\.py$|[^/]*_test\.py$|conftest\.py$)")
TIMEOUT = 600


def is_test(path: str) -> bool:
    return bool(TEST_FILE.search(path))


def _run(cmd: list[str], cwd: str, timeout: int = TIMEOUT) -> tuple[int, str, str]:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout, r.stderr


def _line(root: str, rel: str, n: int | None) -> str:
    try:
        with open(os.path.join(root, rel), encoding="utf8", errors="replace") as fh:
            lines = fh.read().splitlines()
        return lines[n - 1].strip() if n and 0 < n <= len(lines) else ""
    except OSError:
        return ""


FUTURE = re.compile(r"^from __future__ import [^\n]*\bannotations\b", re.M)
ANNOTATION_LINE = re.compile(r"^\s*(async\s+)?def\b|^\s*[\w.]+\s*:\s*[^=]")


def _postponed(root: str, rel: str, text: str) -> bool:
    """An undefined name on a `def` or annotated-assignment line of a module with postponed annotations: most likely
    only in an annotation, never evaluated at run time (a type checker, or `typing.get_type_hints`, still fails)."""
    try:
        src = open(os.path.join(root, rel), encoding="utf8", errors="replace").read()
    except OSError:
        return False
    return bool(FUTURE.search(src) and ANNOTATION_LINE.match(text))


def ruff(py: str, root: str, files: list[str]) -> list[dict]:
    if not files:
        return []
    rc, out, err = _run([py, "-m", "ruff", "check", "--isolated", "--no-cache", "--select", RUFF_RULES,
                         "--output-format", "json", "--exit-zero", *files], root)
    if rc != 0:
        raise RuntimeError(f"ruff rc {rc}: {err[-400:]}")
    res = []
    for f in json.loads(out or "[]"):
        rel = os.path.relpath(f["filename"], root)
        code = f.get("code") or "E999"            # a syntax error has no code in some versions
        n = (f.get("location") or {}).get("row")
        text = _line(root, rel, n)
        sev = "high" if RUFF_HIGH.match(code) else "low" if RUFF_LOW.match(code) else "medium"
        x = {"tool": "ruff", "rule": code, "file": rel, "line": n, "message": f.get("message", ""), "severity": sev,
             "text": text}
        if code == "F821" and _postponed(root, rel, text):
            x.update(severity="medium", note="annotation only, under `from __future__ import annotations`")
        res.append(x)
    return res


def bandit(py: str, root: str, files: list[str]) -> list[dict]:
    if not files:
        return []
    res = []
    for group, skip in (([f for f in files if not is_test(f)], []), ([f for f in files if is_test(f)], ["B101"])):
        if not group:
            continue
        cmd = [py, "-m", "bandit", "-q", "-f", "json", *(["-s", ",".join(skip)] if skip else []), *group]
        rc, out, err = _run(cmd, root)
        if rc not in (0, 1):                         # 1: issues found
            raise RuntimeError(f"bandit rc {rc}: {err[-400:]}")
        doc = json.loads(out or "{}")
        if doc.get("errors"):
            raise RuntimeError(f"bandit errors: {doc['errors'][:3]}")
        for f in doc.get("results", []):
            rel = os.path.normpath(f["filename"])
            n = f.get("line_number")
            res.append({"tool": "bandit", "rule": f.get("test_id"), "file": rel, "line": n,
                        "message": f.get("issue_text", ""), "severity": str(f.get("issue_severity", "LOW")).lower(),
                        "confidence": str(f.get("issue_confidence", "")).lower(), "text": _line(root, rel, n)})
    return res


def radon(py: str, root: str, files: list[str]) -> dict[str, dict]:
    """{file::qualified name: {complexity, rank, line}}."""
    if not files:
        return {}
    rc, out, err = _run([py, "-m", "radon", "cc", "-j", *files], root)
    if rc != 0:
        raise RuntimeError(f"radon rc {rc}: {err[-400:]}")
    res = {}
    for rel, blocks in json.loads(out or "{}").items():
        if isinstance(blocks, dict):               # {"error": ...}: radon could not parse the file
            continue
        stack = list(blocks)
        while stack:
            b = stack.pop()
            name = f"{b['classname']}.{b['name']}" if b.get("classname") else b["name"]
            res[f"{os.path.normpath(rel)}::{name}"] = {"complexity": b["complexity"], "rank": b["rank"],
                                                        "line": b["lineno"]}
            stack.extend(b.get("closures") or [])
            if b.get("type") == "class":
                stack.extend(b.get("methods") or [])
    return res


def mypy(py: str, env_py: str, root: str, files: list[str]) -> list[dict]:
    if not files:
        return []
    rc, out, err = _run([py, "-m", "mypy", "--python-executable", env_py, "--follow-imports=silent",
                         "--ignore-missing-imports", "--no-error-summary", "--show-error-codes", "--no-incremental",
                         "--cache-dir", os.devnull, *files], root, timeout=1200)
    if rc not in (0, 1):
        raise RuntimeError(f"mypy rc {rc}: {(err or out)[-400:]}")
    res = []
    for ln in out.splitlines():
        m = re.match(r"^(.+?):(\d+): error: (.*?)(?:  \[([\w-]+)\])?$", ln)
        if m:
            rel, n = os.path.normpath(m.group(1)), int(m.group(2))
            res.append({"tool": "mypy", "rule": m.group(4) or "error", "file": rel, "line": n,
                        "message": m.group(3), "severity": "medium", "text": _line(root, rel, n)})
    return res


def new_findings(before: list[dict], after: list[dict]) -> tuple[list[dict], dict]:
    """The findings in `after` not matched in `before` (see the module's docstring), each with `status` "new"; and
    counts of the matched ones by how they matched, and of those in `before` not in `after` ("removed")."""
    def keyed(xs, key):
        d: dict = {}
        for x in xs:
            d.setdefault(key(x), []).append(x)
        return d
    left_a, left_b = list(after), list(before)
    counts = Counter()
    for label, key in (("same_line", lambda x: (x["tool"], x["rule"], x["file"], x["text"])),
                       ("same_file", lambda x: (x["tool"], x["rule"], x["file"])),
                       ("moved", lambda x: (x["tool"], x["rule"], x["text"]))):
        bb = keyed(left_b, key)
        rest_a = []
        for x in left_a:
            pool = bb.get(key(x))
            if pool:
                pool.pop()
                counts[label] += 1
            else:
                rest_a.append(x)
        left_a, left_b = rest_a, [x for v in bb.values() for x in v]
    counts["removed"] = len(left_b)
    return [{**x, "status": "new"} for x in left_a], dict(counts)


def complexity_changes(before: dict, after: dict) -> list[dict]:
    """Functions in `after` that are new (not matched by name, nor as a rename of a removed function with the same
    complexity) at rank C or worse, or whose complexity rose."""
    gone = Counter(v["complexity"] for k, v in before.items() if k not in after)
    res = []
    for k, v in sorted(after.items()):
        file, name = k.split("::", 1)
        if k in before:
            d = v["complexity"] - before[k]["complexity"]
            if d > 0:
                res.append({"tool": "radon", "rule": "complexity_increase", "file": file, "line": v["line"],
                            "message": f"{name}: complexity {before[k]['complexity']} -> {v['complexity']} "
                                       f"(rank {before[k]['rank']} -> {v['rank']})",
                            "severity": "medium" if v["rank"] >= "C" and d >= 2 else "low", "status": "new"})
        elif gone[v["complexity"]]:
            gone[v["complexity"]] -= 1             # a renamed or moved function
        elif v["rank"] >= "C":
            res.append({"tool": "radon", "rule": "new_complex_function", "file": file, "line": v["line"],
                        "message": f"{name}: complexity {v['complexity']} (rank {v['rank']})", "severity": "medium",
                        "status": "new"})
    return res
