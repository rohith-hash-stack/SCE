"""§16.25: outcome-blind feasibility audit of the sweep's 72 tasks (reads task records and start trees only; no run).

For each task:
- `required_new`: names the hidden tests import that exist nowhere in the start tree (the agent must create them), and
  whether the blind prompt states each one. A move's new module is exempt (Move Option (a) retargets the hidden
  tests to whatever new module the agent creates).
- `sites`: edit sites at the start, by the scoring's own derived check (`r4/derived_checks.measure` against the gold
  baseline: `remaining` on the untouched start tree); for tasks without a derived check (deletes), the lines naming
  the target outside its definition and the hidden tests (`git grep -w`). `grep_lines` is the same whole-word count
  for every task, as a cross-check.

    python -m reports...feasibility.audit  (run from the repository root: python3 reports/.../audit.py CLONES OUT.json)
"""
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path[:0] = [os.getcwd(), os.path.join(os.getcwd(), "src")]
from harness.experiments.r4.derived_checks import check  # noqa: E402
from harness.experiments.r4.noanchor import sweep as SW  # noqa: E402

IMPORT = re.compile(r"^\+\s*(?:from\s+([\w.]+)\s+import\s+(.+)|import\s+([\w.]+))")


def target_name(t):
    d = t.get("derived") or {}
    q = d.get("qualname") or d.get("name") or t.get("anchor_qname") or ""
    if not q:
        m = re.findall(r"`([^`]+)`", t.get("target_display") or "")
        q = m[0] if m else ""
    return re.split(r"[.:]", q)[-1]


def hidden_files(patch):
    return sorted(set(re.findall(r"^\+\+\+ b/(\S+)", patch or "", re.M)))


def _absent(clone, rev, name):
    return subprocess.run(["git", "-C", clone, "grep", "-q", "-w", name, rev, "--"], capture_output=True).returncode != 0


def _own_top(clone, rev):
    """The repository's own import roots: folders holding an `__init__.py` directly at the top, or under `src/` or a
    `*_slim/` folder (pydantic-ai)."""
    r = subprocess.run(["git", "-C", clone, "ls-tree", "-r", "--name-only", rev], capture_output=True, text=True)
    tops = set()
    for f in r.stdout.splitlines():
        parts = f.split("/")
        if parts[-1] != "__init__.py":
            continue
        if len(parts) == 2:
            tops.add(parts[0])
        elif len(parts) == 3 and (parts[0] == "src" or parts[0].endswith("_slim")):
            tops.add(parts[1])
    return tops - {"tests", "test", "docs", "examples"}


def required_new(t, clone):
    """Names imported by the hidden patch from the repository's own packages that occur nowhere in the start tree."""
    names = set()
    own = _own_top(clone, t["parent"])
    for ln in (t.get("hidden_patch") or "").splitlines():
        m = IMPORT.match(ln)
        if not m:
            continue
        mod = m.group(1) or m.group(3)
        if mod.split(".")[0] in sys.stdlib_module_names or mod.split(".")[0] not in own:
            continue                                            # the standard library, or another package
        if m.group(1):
            names.add(m.group(1).split(".")[-1])
            for part in re.split(r"[,()\s]+", m.group(2)):
                part = part.split(" as ")[0].strip()
                if re.fullmatch(r"[A-Za-z_]\w*", part or ""):
                    names.add(part)
        else:
            names.add(m.group(3).split(".")[-1])
    return [n for n in sorted(names) if _absent(clone, t["parent"], n)]


def gold_new_used(t, clone):
    """Mined tasks: functions the gold change adds (absent from the start tree) that the hidden tests use."""
    added = "\n".join(ln[1:] for ln in (t.get("hidden_patch") or "").splitlines() if ln.startswith("+"))
    out = []
    for g in t.get("gold_functions") or []:
        leaf = re.split(r"[.:]", g)[-1]
        if leaf and not leaf.startswith("test") and _absent(clone, t["parent"], leaf) and \
                re.search(rf"\b{re.escape(leaf)}\b", added):
            out.append(leaf)
    return sorted(set(out))


def grep_lines(t, clone, name, exclude):
    if not name:
        return None
    r = subprocess.run(["git", "-C", clone, "grep", "-n", "-w", name, t["parent"], "--", "*.py"],
                       capture_output=True, text=True)
    rows = [x for x in r.stdout.splitlines() if not any(f":{e}:" in x for e in exclude)]
    defs = [x for x in rows if re.search(rf"\b(def|class)\s+{re.escape(name)}\b", x)]
    return {"lines": len(rows), "defs": len(defs)}


def main(clones, out_path):
    tasks = SW.sweep_tasks(SW.v1_tasks(), SW.v2_tasks())
    rows = []
    for t in tasks:
        clone = os.path.join(clones, t["repo"])
        fam, name = SW.family_of(t), target_name(t)
        req = required_new(t, clone)
        exempt = []
        if fam == "move":
            new_mod = os.path.basename((t.get("derived") or {}).get("new_file", "")).removesuffix(".py")
            exempt = [n for n in req if n == new_mod]
        if fam == "rename" and (t.get("derived") or {}).get("new"):
            req = sorted(set(req) | {t["derived"]["new"]})      # a rename's new name: required, imported or not
        req = sorted(set(req) | set(gold_new_used(t, clone)))
        missing = [n for n in req if n not in exempt and not re.search(rf"\b{re.escape(n)}\b", t["prompt"])]
        hid = hidden_files(t.get("hidden_patch"))
        g = grep_lines(t, clone, name, hid)
        sites, how = None, None
        if t.get("derived"):
            with tempfile.TemporaryDirectory() as d:
                w = os.path.join(d, "w")
                subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", w, t["parent"]], check=True)
                try:
                    c = check(t["derived"], w)
                    sites, how = c["remaining"], f"derived check ({t['derived']['kind']})"
                finally:
                    subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", w])
        if sites is None:                                       # mined tasks (deletes): the developer's change
            sites, how = len(t.get("gold_functions") or []), "gold functions changed (mined task)"
        rows.append({"id": t["id"], "family": fam, "set": t["noanchor"]["set"], "repo": t["repo"], "target": name,
                     "required_new": req, "exempt_option_a": exempt, "missing_from_prompt": missing,
                     "sites": sites, "sites_how": how, "grep_lines": g})
        print(f"{t['id']:18} {fam:9} sites={sites!s:>5} grep={g and g['lines']!s:>5} missing={missing}", flush=True)
    json.dump({"tasks": rows}, open(out_path, "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
