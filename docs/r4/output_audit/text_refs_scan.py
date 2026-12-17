"""Read-only audit (docs/r4/OUTPUT_AUDIT.md, Priority 2): what a tiered text pass would find for each main-study task.

    python -B docs/r4/output_audit/text_refs_scan.py CLONES_DIR > reports/r4/output_audit/text_refs_scan.json

A prototype of the proposed classifier, run on each task's start commit (git grep, no checkout). Each whole-word
match of the target's name that is not Python *code* (code is the AST's job) gets one tier:
  T1 stub       - a `.pyi` file (Python syntax: can be parsed like a `.py` file)
  T2 code-text  - an import of the name from the target's package (`from pkg... import ...name`, `import pkg...name`)
                  inside a non-Python file (templates, docs code blocks) or inside a string literal of a `.py` file
  T3 qualified  - a dotted path ending in the name whose first part is the target's package (`scrapy.spiders.Rule`,
                  `~scrapy.spiders.crawl.Rule`) or `Class.name` for a method, in any text (docs, docstrings, comments)
  T4 bare word  - everything else (counted by file kind, never listed)
Python code lines are separated from strings and comments with `tokenize`. Each hit is compared with the task's
answer-key files (`gold_files`).
"""
import io, json, os, re, subprocess, sys, tokenize
from collections import Counter, defaultdict

SCE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TASKS = [t for t in json.load(open(os.path.join(SCE, "harness/experiments/r4/breadth/tasks.json")))["tasks"]
         if t["id"] not in ("bd-signature-07", "bd-delete-07")]
MAIN = set(json.load(open(os.path.join(SCE, "docs/r4/main_v3/plan.json")))["tasks"]) if os.path.exists(
    os.path.join(SCE, "docs/r4/main_v3/plan.json")) else None


def git(clone, *a):
    return subprocess.run(["git", "-C", clone, *a], capture_output=True, text=True, errors="replace").stdout


def target(t, clone, rev):
    """(leaf, owner class or None, import package, file) of the task's target."""
    a = t.get("anchor") or ""
    if "::" in a:
        path, name = a.split("::", 1)
    else:
        path = (t.get("derived") or {}).get("file") or a
        name = (t.get("derived") or {}).get("qualname") or (t.get("anchor_qname") or "").rsplit(".", 1)[-1]
    parts = name.split(".")
    leaf, owner = parts[-1], (parts[-2] if len(parts) > 1 else None)
    dirs = path.split("/")[:-1]
    files = set(git(clone, "ls-tree", "-r", "--name-only", rev).splitlines())
    pkg = None
    for i in range(len(dirs)):                    # the first directory that is a package
        if "/".join(dirs[: i + 1]) + "/__init__.py" in files:
            pkg = dirs[i]
            break
    return leaf, owner, pkg or (dirs[-1] if dirs else path.split(".")[0]), path


def py_text_lines(clone, rev, path):
    """{line: True if the line holds a string or comment token}, for a .py file."""
    src = git(clone, "show", f"{rev}:{path}")
    text = defaultdict(list)
    try:
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type in (tokenize.STRING, tokenize.COMMENT) or getattr(tokenize, "FSTRING_MIDDLE", -1) == tok.type:
                for ln in range(tok.start[0], tok.end[0] + 1):
                    text[ln].append((tok.start, tok.end, tok.string))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return src.splitlines(), text


def kind_of(path):
    if path.endswith(".pyi"):
        return "stub"
    if path.endswith(".py"):
        return "python"
    if path.endswith((".rst", ".md", ".txt")):
        return "docs"
    if path.endswith((".tmpl", ".jinja", ".j2", ".tpl")) or "/templates/" in path:
        return "template"
    return "other"


def scan(t, clones):
    clone = os.path.join(clones, t["repo"])
    rev = t["parent"]
    leaf, owner, pkg, own_file = target(t, clone, rev)
    word = re.compile(rf"(?<![\w]){re.escape(leaf)}(?![\w])")
    imp = re.compile(rf"(from\s+{re.escape(pkg)}(\.\w+)*\s+import\s+[^\n]*\b{re.escape(leaf)}\b|import\s+{re.escape(pkg)}(\.\w+)*\.{re.escape(leaf)}\b)")
    qual = re.compile(rf"\b{re.escape(pkg)}(\.\w+)*\.{re.escape(leaf)}\b" +
                      (rf"|\b{re.escape(owner)}\.{re.escape(leaf)}\b" if owner else ""))
    gold = set(t.get("gold_files") or [])
    out = git(clone, "grep", "-n", "-w", "-I", "-e", leaf, rev, "--")
    tiers, bare = defaultdict(list), Counter()
    pycache = {}
    for ln in out.splitlines():
        _rev, f, num, text = ln.split(":", 3)
        num = int(num)
        k = kind_of(f)
        if k == "python":
            if f not in pycache:
                pycache[f] = py_text_lines(clone, rev, f)
            _lines, txt = pycache[f]
            in_text = any(word.search(s) for (_a, _b, s) in txt.get(num, []))
            if not in_text:
                continue                          # Python code: the AST's job, not this pass
            seg = " ".join(s for (_a, _b, s) in txt.get(num, []))
            tier = "T2 code-text" if imp.search(seg) else ("T3 qualified" if qual.search(seg) else None)
        elif k == "stub":
            tier = "T1 stub"
        else:
            tier = "T2 code-text" if imp.search(text) else ("T3 qualified" if qual.search(text) else None)
        if tier is None:
            bare[k] += 1
            continue
        tiers[tier].append({"file": f, "line": num, "kind": k, "in_gold": f in gold, "text": text.strip()[:140]})
    return {"task": t["id"], "family": t.get("family"), "leaf": leaf, "package": pkg,
            "tiers": {k: {"hits": len(v), "files": len({h["file"] for h in v}),
                          "files_outside_gold": sorted({h["file"] for h in v if not h["in_gold"]}),
                          "sample": v[:4]} for k, v in sorted(tiers.items())},
            "bare_word_by_kind": dict(bare)}


def main():
    clones = sys.argv[1]
    rows = [scan(t, clones) for t in TASKS if MAIN is None or t["id"] in MAIN]
    tot = defaultdict(Counter)
    for r in rows:
        for k, v in r["tiers"].items():
            tot[k]["hits"] += v["hits"]
            tot[k]["tasks"] += 1
            tot[k]["tasks_with_files_outside_gold"] += bool(v["files_outside_gold"])
        tot["T4 bare word"]["hits"] += sum(r["bare_word_by_kind"].values())
        tot["T4 bare word"]["tasks"] += bool(r["bare_word_by_kind"])
    print(json.dumps({"tasks": len(rows), "totals": {k: dict(v) for k, v in sorted(tot.items())}, "per_task": rows},
                     indent=1))


if __name__ == "__main__":
    main()
