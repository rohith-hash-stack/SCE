"""Dimension A: functional correctness and regression, and the change's scope.

**A1, the scored result** is read from the score file, never recomputed: `resolved`, the fail-to-pass and
pass-to-pass counts, the scored tests that did not run, the static check (`derived_check`), the target's absence.

**A2, wider regression:** test files beyond the scored ones, run in the task's own environment (`make_env`, as the
runner builds it), at START twice and at FINAL twice, the tree as the agent left it (its own test files included).
A test is a **regression** only if it passed in both START runs and failed in both FINAL runs; a test whose two runs
at one state differ is **flaky** and judged at neither. A test file none of whose START tests exists at FINAL
**fails to run** (an import or collection error: pytest then records one error entry for the file, under another
name), or was removed. Tests passing at START and absent at FINAL from a file that still runs were **removed or
renamed** (one finding per file). The reference change (GOLD) is run once on the same files, as a control: a regression
that GOLD also has is a consequence of the task itself, labelled so.

The files: the task's `tests_run` and `visible_tests`, then the test files that import a module the run or the
reference changed (by its dotted name), at most `max_files` in all; the rest are listed as not run.

**A3, scope:** files changed against the reference's; test files changed; lines added and removed; lines changed only
in whitespace.
"""
from __future__ import annotations

import os
import re
import subprocess

DEFAULT_MAX_FILES = 12


def module_of(path: str) -> str | None:
    if not path.endswith(".py"):
        return None
    p = path[:-3]
    for pre in ("src/", "lib/"):
        if p.startswith(pre):
            p = p[len(pre):]
    if p.endswith("/__init__"):
        p = p[: -len("/__init__")]
    return p.replace("/", ".") or None


def select_tests(work: str, all_tests: list[str], task: dict, changed: set[str], max_files: int) -> dict:
    first = [f for f in list(dict.fromkeys((task.get("tests_run") or []) + (task.get("visible_tests") or [])))]
    mods = sorted({m for f in changed if (m := module_of(f)) and not os.path.basename(f).startswith("test_")})
    pat = re.compile(r"\b(" + "|".join(re.escape(m) for m in mods) + r")\b") if mods else None
    importers = []
    for f in all_tests:
        if f in first or pat is None:
            continue
        try:
            text = open(os.path.join(work, f), encoding="utf8", errors="replace").read()
        except OSError:
            continue
        if pat.search(text):
            importers.append(f)
    chosen = [f for f in first if os.path.exists(os.path.join(work, f))] + importers
    return {"selected": chosen[:max_files], "not_run": chosen[max_files:], "importers": len(importers),
            "modules": mods}


def run_files(env, files: list[str], work: str) -> dict:
    out = {}
    for f in files:
        if not os.path.exists(os.path.join(work, f)):
            out[f] = {"absent": True, "tests": {}}
            continue
        r = env.run_test(f)
        tail = r["tail"][-600:]
        for w in sorted({work, os.path.realpath(work)}, key=len, reverse=True):
            tail = tail.replace(w, "<worktree>")          # the temporary path: outputs reproducible byte for byte
        out[f] = {"rc": r["rc"], "seconds": r["seconds"], "parsed": r["parsed"], "tests": r["tests"], "tail": tail}
    return out


def classify(start: list[dict], final: list[dict], gold: dict | None) -> tuple[dict, list[dict]]:
    """`start` and `final`: two runs each of `run_files`; `gold`: one, or None."""
    counts = {"tests_compared": 0, "regressions": 0, "flaky_start": 0, "flaky_final": 0, "fixed": 0,
              "removed_or_renamed": 0, "files_failing_to_run": 0}
    findings = []
    for f in start[0]:
        s1, s2 = start[0][f]["tests"], start[1][f]["tests"]
        f1, f2 = final[0].get(f, {}).get("tests", {}), final[1].get(f, {}).get("tests", {})
        g = (gold or {}).get(f, {}).get("tests", {}) if gold else None
        absent = final[0].get(f, {}).get("absent")
        common = (set(s1) | set(s2)) & (set(f1) | set(f2))
        if s1 and not common:
            # no START test exists at FINAL: the file no longer imports or collects (pytest records one error entry
            # for the file, under another name), or it was removed
            counts["files_failing_to_run"] += 1
            errs = sorted(set(f1) | set(f2))[:2]
            findings.append({"check": "test_file_fails_to_run", "rule": "removed_test_file" if absent else
                             "collection_error", "severity": "high", "file": f, "line": None, "status": "new",
                             "evidence": "the file was removed" if absent else
                             f"{len(s1)} tests ran at START; none of them at FINAL (rc {final[0][f].get('rc')}"
                             + (f"; recorded instead: {', '.join(errs)}" if errs else "") + "): "
                             + final[0][f].get("tail", "")[-300:],
                             "gold": None if g is None else
                             ("also fails to run" if not (set(s1) & set(g)) else f"{len(set(s1) & set(g))} ran")})
            continue
        removed = []
        for t in sorted(set(s1) | set(s2)):
            a, b = s1.get(t), s2.get(t)
            if a != b:
                counts["flaky_start"] += 1
                continue
            counts["tests_compared"] += 1
            c, d = f1.get(t), f2.get(t)
            if a == "passed":
                if c is None and d is None:
                    counts["removed_or_renamed"] += 1
                    removed.append(t)
                elif c != d:
                    counts["flaky_final"] += 1
                elif c == "failed":
                    counts["regressions"] += 1
                    findings.append({"check": "regression", "rule": "regression", "severity": "high", "file": f,
                                     "line": None, "status": "new",
                                     "evidence": f"{t} passed in both START runs and failed in both FINAL runs",
                                     "gold": None if g is None else g.get(t, "absent")})
            elif a == "failed" and c == d == "passed":
                counts["fixed"] += 1
        if removed:
            findings.append({"check": "tests_removed_or_renamed", "rule": "test_removed", "severity": "low",
                             "file": f, "line": None, "status": "new",
                             "evidence": f"{len(removed)} tests passing at START do not exist at FINAL: "
                                         + ", ".join(removed[:5]) + (" ..." if len(removed) > 5 else ""),
                             "tests": removed,
                             "gold": None if g is None else
                             f"{sum(1 for t in removed if t not in g)} of {len(removed)} absent with the reference "
                             "too"})
    return counts, findings


def scored(score: dict) -> tuple[dict, list[dict]]:
    sc = score.get("score") or {}
    tests = sc.get("tests") or {}
    by: dict[str, int] = {}
    for v in tests.values():
        by[v] = by.get(v, 0) + 1
    d = sc.get("derived_check") or {}
    m = {"resolved": sc.get("resolved"), "fail_to_pass_passed": sc.get("fail_to_pass_passed"),
         "pass_to_pass_broken": sc.get("pass_to_pass_broken"), "scored_tests": by,
         "derived_check_ok": d.get("ok"), "derived_remaining": d.get("remaining"),
         "target_absent": sc.get("target_absent"), "reason": sc.get("reason")}
    f = []
    if sc.get("pass_to_pass_broken"):
        f.append({"check": "scored_pass_to_pass_broken", "rule": "scored_regression", "severity": "high",
                  "file": None, "line": None, "status": "new",
                  "evidence": f"{sc['pass_to_pass_broken']} scored pass-to-pass tests broken"
                              + (f"; {by.get('missing')} scored tests did not run" if by.get("missing") else "")})
    if d and d.get("ok") is False:
        f.append({"check": "static_check_incomplete", "rule": "derived_check", "severity": "high", "file": None,
                  "line": None, "status": "new", "evidence": "; ".join(d.get("problems") or [])[:400]})
    if sc.get("target_absent") is False:
        f.append({"check": "target_still_present", "rule": "target_absent", "severity": "high", "file": None,
                  "line": None, "status": "new", "evidence": "the deletion target is still defined"})
    return m, f


def scope(final_patch: str, final_files: list[str], gold_files: list[str], repo: str | None = None,
          trees: tuple[str, str] | None = None) -> tuple[dict, list[dict]]:
    """`repo` and `trees` (START, FINAL), when the states were rebuilt: for the whitespace-only line count."""
    plus = sum(1 for ln in final_patch.splitlines() if ln.startswith("+") and not ln.startswith("+++"))
    minus = sum(1 for ln in final_patch.splitlines() if ln.startswith("-") and not ln.startswith("---"))
    ws = None
    if repo and trees:
        a = subprocess.run(["git", "diff", "--numstat", *trees], cwd=repo, capture_output=True, text=True)
        b = subprocess.run(["git", "diff", "--numstat", "-w", "--ignore-blank-lines", *trees], cwd=repo,
                           capture_output=True, text=True)
        tot = lambda s: sum(int(x) + int(y) for x, y, *_ in (ln.split("\t") for ln in s.splitlines())  # noqa: E731
                            if x.isdigit() and y.isdigit())
        ws = tot(a.stdout) - tot(b.stdout) if a.returncode == 0 and b.returncode == 0 else None
    ff, gf = set(final_files), set(gold_files)
    extra, missed = sorted(ff - gf), sorted(gf - ff)
    tests_changed = sorted(f for f in ff if re.search(r"(^|/)tests?/|(^|/)test_[^/]*\.py$|conftest\.py$", f))
    m = {"files_changed": len(ff), "reference_files": len(gf), "files_also_in_reference": len(ff & gf),
         "extra_files": extra, "reference_files_not_changed": missed, "test_files_changed": tests_changed,
         "lines_added": plus, "lines_removed": minus, "whitespace_only_lines": ws}
    f = []
    for x in extra:
        f.append({"check": "file_outside_reference", "rule": "scope", "severity": "info", "file": x, "line": None,
                  "status": "new", "evidence": "changed by the run, not by the reference change"})
    for x in missed:
        f.append({"check": "reference_file_not_changed", "rule": "scope", "severity": "info", "file": x,
                  "line": None, "status": "new", "evidence": "changed by the reference change, not by the run"})
    if ws:
        f.append({"check": "whitespace_churn", "rule": "scope", "severity": "low", "file": None, "line": None,
                  "status": "new", "evidence": f"{ws} changed lines differ only in whitespace or blank lines"})
    return m, f
