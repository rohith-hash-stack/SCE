"""Text mentions of a target that PRISM's code graph does not resolve (the PRISM_GW_M arm's `prism_find_references`).

Deterministic and repository-agnostic: the target's name, its module file, its package (the outermost package
directory on the module's path) and `git grep -w` over the working tree (edits and untracked files included). Every
whole-word match that is not a listed reference gets one tier:

- **T1 stub**: a line of a `.pyi` file that stubs the target's own module (same module path), or the module the
  target's module imports the name from. A `.pyi` of another module that declares the same name is not T1 (counted
  with T4: a same-named object elsewhere).
- **T2 code in text**: an import of the name from the target's package (`from pkg[.mod] import ... name`, also in
  parentheses over several lines, or `import pkg[.mod].name`) inside a non-Python file (templates, docs code) or
  inside a string literal of a `.py` file; and, in a non-docs file or a string holding such an import, the name's
  other uses there (the import binds them to the target).
- **T3 qualified mention**: a dotted path ending in the name whose first part is the package (`pkg.mod.name`,
  `~pkg.name`), or `Class.name` for a method, in docs, docstrings, other strings or comments; and imports of it in
  docstrings (examples are documentation).
- **T4 bare word**: everything else, counted by kind only.

Matches in Python *code* that are not listed references are counted apart ("code lines that use the name and do not
resolve to the target"): they may be other objects or uses PRISM could not resolve; nothing is claimed about them.
"""
from __future__ import annotations

import io
import os
import re
import subprocess
import tokenize
from collections import Counter, defaultdict

T3_MAX_LINES = 12
T12_MAX_LINES = 20


def package_of(root: str, rel: str) -> tuple[str, str]:
    """(package, dotted module) of a repository-relative `.py` path: the outermost directory with `__init__.py` on
    the path is the package (`src/` and similar layout directories are skipped)."""
    parts = rel.replace("\\", "/").split("/")
    dirs = parts[:-1]
    start = None
    for i in range(len(dirs)):
        if os.path.isfile(os.path.join(root, *dirs[:i + 1], "__init__.py")):
            start = i
            break
    stem = parts[-1].rsplit(".", 1)[0]
    if start is None:
        mod = [stem]
    else:
        mod = dirs[start:] + ([] if stem == "__init__" else [stem])
    return mod[0], ".".join(mod)


def kind_of(rel: str) -> str:
    low = rel.lower()
    if low.endswith(".pyi"):
        return "stub"
    if low.endswith(".py"):
        return "python"
    if low.endswith((".rst", ".md", ".mdx", ".txt", ".adoc")):
        return "docs"
    if low.endswith((".tmpl", ".jinja", ".jinja2", ".j2", ".tpl", ".mako")) or "/templates/" in "/" + low:
        return "template"
    return "other"


def _import_re(pkg: str, leaf: str) -> re.Pattern:
    p, n = re.escape(pkg), re.escape(leaf)
    return re.compile(rf"from\s+{p}(?:\.\w+)*\s+import\s+(?:\([^)]*\b{n}\b[^)]*\)|[^\n]*\b{n}\b)"
                      rf"|import\s+{p}(?:\.\w+)*\.{n}\b")


def _qual_re(pkg: str, leaf: str, owner: str | None) -> re.Pattern:
    alt = rf"|\b{re.escape(owner)}\.{re.escape(leaf)}\b" if owner else ""
    return re.compile(rf"\b{re.escape(pkg)}(?:\.\w+)*\.{re.escape(leaf)}\b{alt}")


def _line_spans(text: str, pattern: re.Pattern) -> set[int]:
    """Line numbers covered by matches of `pattern` in `text`."""
    out = set()
    for m in pattern.finditer(text):
        a = text.count("\n", 0, m.start()) + 1
        b = text.count("\n", 0, m.end()) + 1
        out.update(range(a, b + 1))
    return out


def _py_text_tokens(text: str) -> dict[int, list[tuple[int, int, str, int]]]:
    """{line: [(first line, last line, token text, token type)]} for the string and comment tokens of a .py file."""
    out: dict[int, list] = defaultdict(list)
    try:
        for start, end, string, ttype in _string_tokens(text):
            for ln in range(start, end + 1):
                out[ln].append((start, end, string, ttype))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return out


#: Python 3.12+ splits an f-string (3.14+: a t-string) into START, MIDDLE pieces, the `{...}` expressions' tokens, and
#: END. Before 3.12 it is one STRING token. Rebuilt here as one STRING token, so a string reads the same on every
#: Python (the harness runs on whatever Python the host has).
_FSTART = {getattr(tokenize, n) for n in ("FSTRING_START", "TSTRING_START") if hasattr(tokenize, n)}
_FEND = {getattr(tokenize, n) for n in ("FSTRING_END", "TSTRING_END") if hasattr(tokenize, n)}


def _string_tokens(text: str):
    """(first line, last line, source text, STRING or COMMENT) for each string and comment of a .py file, f-strings
    whole on every Python version."""
    lines = text.splitlines(keepends=True)
    offsets = [0]
    for ln in lines:
        offsets.append(offsets[-1] + len(ln))

    def src(a, b):
        return text[offsets[a[0] - 1] + a[1]: offsets[b[0] - 1] + b[1]]

    stack = []
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type in _FSTART:
            stack.append(tok.start)
        elif tok.type in _FEND and stack:
            start = stack.pop()
            if not stack:                              # the outermost f-string: one token, as before 3.12
                yield start[0], tok.end[0], src(start, tok.end), tokenize.STRING
        elif stack:
            continue                                   # pieces and expressions inside an f-string
        elif tok.type in (tokenize.STRING, tokenize.COMMENT):
            yield tok.start[0], tok.end[0], tok.string, tok.type


def _docstring_lines(text: str) -> set[int]:
    """Lines of the module's, classes' and functions' docstrings (documentation, like docs files)."""
    import ast
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return set()
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant) and \
                    isinstance(first.value.value, str):
                out.update(range(first.lineno, (first.end_lineno or first.lineno) + 1))
    return out


def _stub_modules(root: str, target_rel: str, leaf: str) -> set[str]:
    """Dotted modules whose `.pyi` may stub the target: its own module, and the module(s) its module imports the
    name from."""
    import ast
    pkg, mod = package_of(root, target_rel)
    mods = {mod}
    try:
        tree = ast.parse(open(os.path.join(root, target_rel), encoding="utf8", errors="replace").read())
    except (OSError, SyntaxError, ValueError):
        return mods
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and any(a.name == leaf for a in node.names):
            if node.level:
                base = mod.split(".")[: -node.level] if not target_rel.endswith("__init__.py") else \
                    mod.split(".")[: len(mod.split(".")) - node.level + 1]
                mods.add(".".join(base + ([node.module] if node.module else [])))
            elif node.module:
                mods.add(node.module)
    return mods


#: Directories PRISM itself generates inside a repository (`.prism/`: flow, contract and index caches). Never a
#: mention: their contents vary from run to run (docs/architecture/OPTION_A_VERIFY.md, the `.prism/` nondeterminism).
GENERATED_DIRS = (".prism",)


def _generated(rel: str) -> bool:
    return any(part in GENERATED_DIRS for part in rel.replace("\\", "/").split("/"))


def mentions(root: str, target_rel: str, leaf: str, owner: str | None, listed: set[tuple[str, int]]) -> dict:
    """The tiers for a target defined in `target_rel` (repository-relative), its name `leaf`, its class `owner` (for
    a method) and the (file, line) pairs already listed as references."""
    pkg, _mod = package_of(root, target_rel)
    imp, qual = _import_re(pkg, leaf), _qual_re(pkg, leaf, owner)
    stub_mods = _stub_modules(root, target_rel, leaf)
    excludes = [f":(exclude,glob)**/{d}/**" for d in GENERATED_DIRS]
    r = subprocess.run(["git", "-C", root, "grep", "-n", "-w", "-I", "--untracked", "-e", leaf, "--", ".", *excludes],
                       capture_output=True, text=True, errors="replace")
    hits: dict[str, list[int]] = defaultdict(list)
    for ln in r.stdout.splitlines():
        f, _, rest = ln.partition(":")
        num, _, _text = rest.partition(":")
        if num.isdigit() and not _generated(f):
            hits[f].append(int(num))
    tiers: dict[str, list[dict]] = {"T1": [], "T2": [], "T3": []}
    bare: Counter = Counter()
    code_unresolved: Counter = Counter()
    for f in sorted(hits):
        k = kind_of(f)
        try:
            text = open(os.path.join(root, f), encoding="utf8", errors="replace").read()
        except OSError:
            continue
        lines = text.splitlines()
        imp_lines = _line_spans(text, imp) if k != "python" else set()
        qual_lines = _line_spans(text, qual) if k not in ("python", "stub") else set()
        toks = _py_text_tokens(text) if k == "python" else {}
        docs = _docstring_lines(text) if k == "python" else set()
        stub_ok = False
        if k == "stub":
            _p, smod = package_of(root, f)
            stub_ok = smod in stub_mods or any(m.endswith("." + smod) or smod.endswith("." + m) for m in stub_mods)
        for n in hits[f]:
            if (f, n) in listed:
                continue
            raw = lines[n - 1] if 0 < n <= len(lines) else ""
            item = {"file": f, "line": n, "kind": k, "text": raw.strip()[:160], "raw": raw.strip()}
            if k == "stub":
                (tiers["T1"].append(item) if stub_ok else bare.update(["stub of another module"]))
            elif k == "python":
                segs = [t for t in toks.get(n, []) if re.search(rf"\b{re.escape(leaf)}\b", t[2])]
                if not segs:
                    code_unresolved[f] += 1
                    continue
                seg = " ".join(t[2] for t in segs)
                if n in docs:                         # a docstring is documentation: T3 at most, never required
                    (tiers["T3"].append({**item, "kind": "python docstring"}) if qual.search(seg) or imp.search(seg)
                     else bare.update(["python docstrings"]))
                elif any(t[3] == tokenize.STRING for t in segs) and imp.search(seg):
                    tiers["T2"].append({**item, "kind": "python string"})
                elif qual.search(seg):
                    tiers["T3"].append({**item, "kind": "python " + ("comment" if all(
                        t[3] == tokenize.COMMENT for t in segs) else "string")})
                else:
                    bare.update(["python strings/comments"])
            elif n in imp_lines or imp_lines and k != "docs":
                # a non-Python file that imports the name from the package: its other uses are that object too
                tiers["T2"].append(item)
            elif n in qual_lines:
                tiers["T3"].append(item)
            else:
                bare.update([k])
    return {"package": pkg, "tiers": tiers, "bare": dict(bare),
            "code_unresolved": (sum(code_unresolved.values()), len(code_unresolved))}


def render(leaf: str, m: dict) -> list[str]:
    """The text-mentions section, after the code graph's references. Empty when there is nothing to say."""
    t1, t2, t3 = m["tiers"]["T1"], m["tiers"]["T2"], m["tiers"]["T3"]
    n_bare, (n_code, n_code_files) = sum(m["bare"].values()), m["code_unresolved"]
    if not (t1 or t2 or t3 or n_bare or n_code):
        return []
    out = [f"Text mentions of `{leaf}` - not resolved by the code graph; check each before you finish:"]
    if t1:
        out.append(f"Stubs (.pyi) of this module ({len(t1)}): update them with the code:")
        out += [f"  {x['file']}:{x['line']}: {x['text']}" for x in t1[:T12_MAX_LINES]]
    if t2:
        out.append(f"Code inside templates, strings or docs that imports it from `{m['package']}` ({len(t2)}): "
                   f"this code breaks if the name changes:")
        out += [f"  {x['file']}:{x['line']} [{x['kind']}]: {x['text']}" for x in t2[:T12_MAX_LINES]]
        if len(t2) > T12_MAX_LINES:
            out.append(f"  ... and {len(t2) - T12_MAX_LINES} more")
    if t3:
        files = Counter(x["file"] for x in t3)
        out.append(f"Qualified mentions in docs, docstrings or comments ({len(t3)} in {len(files)} file(s)); "
                   f"the first {min(len(t3), T3_MAX_LINES)}:")
        out += [f"  {x['file']}:{x['line']} [{x['kind']}]: {x['text']}" for x in t3[:T3_MAX_LINES]]
        if len(t3) > T3_MAX_LINES:
            rest = Counter(x["file"] for x in t3[T3_MAX_LINES:])
            out.append("  ... and " + ", ".join(f"{f} ({c})" for f, c in rest.most_common(6))
                       + (" ..." if len(rest) > 6 else ""))
    if n_bare:
        out.append(f"Bare word `{leaf}`: {n_bare} more mention(s) ("
                   + ", ".join(f"{k} {v}" for k, v in sorted(m["bare"].items(), key=lambda kv: -kv[1]))
                   + "); not checked, may be other things.")
    if n_code:
        out.append(f"Python code: {n_code} line(s) in {n_code_files} file(s) use the name `{leaf}` but do not "
                   f"resolve to this definition in PRISM's graph (other objects, or uses PRISM could not resolve); "
                   f"not listed.")
    return out
