"""The no-anchor track's two Phase B arms (docs/r4/phase4/NO_ANCHOR_DESIGN.md §16): `BASE_IDE` and `PRISM_GW_U`.

Exact parity (the user's rules, 2026-12-24):
- the same shared tools (`read_file`, `list_dir`, `grep`, `edit_file`, `edit_lines`, `run_tests`, `done`), model, harness
  version, flags, caps, context window (32,768) and prompt template; only the tool list differs;
- the same discovery: `semantic_search` (Dense_src: jina-embeddings-v2-base-code over non-test source chunks, files
  ranked by their best chunk, highest score first, labelled #1, #2, ...), `lexical_search` (BM25, the exact-word tool,
  the same ranking and labels), `outline` (signatures only, variant (a) of the navigation probe), the language-server
  tools `go_to_definition`, `hover` (the full docstring), `workspace_symbol`, `get_errors`, and `ast_search`,
  `run_shell` (read-only);
- BASE_IDE alone: `find_references` (jedi);
- PRISM_GW_U alone: `prism_find_references` (PRISM's resolved references; possible calls listed apart, as in arm R),
  `prism_change_context` (the contract-first change context) and the mutable-target gateway (`ugateway.UGateway`:
  completeness tracking, the live worklist, the done block, the repository-wide static guard).

Nothing under `harness/experiments/r3` or `src/prism` is edited: `install()` registers the two arms with the agent loop
by wrapping `loop.index_doc` / `loop.native_tools` for these two version names only (every other version is answered
by the original functions, unchanged), and sets the loop's context window to 32,768 in this process (both arms).
"""
from __future__ import annotations

import ast
import collections
import hashlib
import math
import os
import re
import shlex
import time

ARM_IDE, ARM_U = "BASE_IDE", "PRISM_GW_U"
ARMS = (ARM_IDE, ARM_U)
NUM_CTX = 32768                   # both arms (§15.4: the largest probe prompt was 20,829 tokens)
#: Phase B v2 (§16.12): the loop's window rule trims at this ceiling, while Ollama's `num_ctx` stays NUM_CTX. The rule
#: counts with the Qwen tokenizer and leaves out the tool schemas (~1,250 devstral tokens); devstral counts history at
#: 1.05x (p90 1.08, max 1.19): an estimate of 24,576 is about 27.8K real tokens (30.5K at the worst ratio)
WINDOW_V2 = 28672
#: Phase B v2: the shared line every arm's system prompt gets (scratch tests; `run_shell` runs no Python)
SCRATCH_NOTE = ("To check a change, you may write a small test file named `tests/test_scratch_<name>.py` with edit_file "
                "(an empty `old` creates it) and run it with run_tests(files=[...]); run_shell cannot run Python. "
                "Scratch test files are removed before your work is graded.")
SCRATCH_RE = re.compile(r"(^|/)test_scratch_[^/]*\.py$")


def is_scratch(path: str) -> bool:
    """A scratch test file of Phase B v2 (any folder): ignored by the gateway, the done gate and the final-tree record,
    and removed before review and scoring."""
    return bool(SCRATCH_RE.search(str(path).replace("\\", "/")))
SEARCH_TOP = 10                   # files per search answer
OUTLINE_SIG_CHARS = 200
WORKSPACE_MAX = 30
ERRORS_MAX = 40

_Q = '{"query": str}'
DISCOVERY_DOC = {
    "semantic_search": (_Q, "Search the code by meaning with a code-embedding model: the source files (tests left out) "
                        "whose code best matches the query, ranked #1 (best) first, each with the lines and name of "
                        "its best-matching definition. Open one with outline or read_file."),
    "lexical_search": (_Q, "Keyword search (BM25 over the exact words of identifiers, comments and strings): the source "
                       "files (tests left out) whose code contains the query's words most, ranked #1 (best) first, "
                       "each with the lines and name of its best-matching definition."),
    "outline": ('{"path": str}', "One file's outline: every class and function with its line and signature "
                "(`line: Qualified.name(signature)`), no bodies or docstrings. Read a definition with read_file."),
    "go_to_definition": ('{"symbol": str}', "A language server's Go to Definition: where a name is defined (a dotted "
                         "name, or the name used at path:line[:column]), with its definition line."),
    "hover": ('{"symbol": str}', "A language server's hover: a definition's signature and full docstring (a dotted "
              "name, or path:line[:column])."),
    "workspace_symbol": (_Q, "A language server's workspace symbol search: definitions with this name in the "
                         "project, with path:line and kind."),
    "get_errors": ('{"path": str}', "One file's static problems (pyflakes: syntax errors, undefined names, unused "
                   "imports), with line numbers."),
}
_S = {"type": "string"}
DISCOVERY_SCHEMAS = {
    "semantic_search": ({"query": _S}, ["query"]), "lexical_search": ({"query": _S}, ["query"]),
    "outline": ({"path": _S}, ["path"]), "go_to_definition": ({"symbol": _S}, ["symbol"]),
    "hover": ({"symbol": _S}, ["symbol"]), "workspace_symbol": ({"query": _S}, ["query"]),
    "get_errors": ({"path": _S}, ["path"]),
}


def arm_docs(version: str) -> dict:
    """The arm's own tools after the shared ones: the common discovery block, then the one difference."""
    from harness.experiments.r3.loop import LSP_DOC, PRISM_MENU_DOC
    common = {**DISCOVERY_DOC, "ast_search": LSP_DOC["ast_search"], "run_shell": LSP_DOC["run_shell"]}
    if version == ARM_IDE:
        return {**common, "find_references": LSP_DOC["find_references"]}
    if version == ARM_U:
        return {**common, "prism_find_references": PRISM_MENU_DOC["prism_find_references"],
                "prism_change_context": PRISM_MENU_DOC["prism_change_context"]}
    raise KeyError(version)


def arm_native_tools(version: str, guards: bool = False, line_edit: bool = False) -> list[dict]:
    from harness.experiments.r3.loop import MENU_PARAM_SCHEMAS, PARAM_SCHEMAS, shared_doc
    docs = {**shared_doc(version, guards, line_edit), **arm_docs(version)}
    out = []
    for name, (_sig, what) in docs.items():
        props, required = (DISCOVERY_SCHEMAS.get(name) or (MENU_PARAM_SCHEMAS.get(name) if name.startswith("prism_")
                                                           else None) or PARAM_SCHEMAS[name])
        if guards and name == "edit_file":
            props = {**props, "occurrence": {"type": ["integer", "null"]}}
        out.append({"type": "function", "function": {"name": name, "description": what,
                                                      "parameters": {"type": "object", "properties": props,
                                                                     "required": required}}})
    return out


def install(v2: bool = False) -> None:
    """Register the two arms with the agent loop (idempotent; this process only). `v2` (Phase B v2, §16.12): the window
    ceiling WINDOW_V2 and the shared scratch-test line in both arms' system prompts."""
    from harness.experiments.r3 import loop, mistral_raw
    if getattr(loop, "_noanchor_arms", False):
        if getattr(loop, "_noanchor_v2", False) == v2:
            return
        uninstall()
    orig_index, orig_native, orig_system = loop.index_doc, loop.native_tools, loop.system_prompt

    def index_doc(version):
        return arm_docs(version) if version in ARMS else orig_index(version)

    def native_tools(version, guards=False, line_edit=False):
        return arm_native_tools(version, guards, line_edit) if version in ARMS else orig_native(version, guards,
                                                                                                 line_edit)

    def system_prompt(version, plan=False, guards=False, line_edit=False):
        text = orig_system(version, plan, guards, line_edit)
        return text + "\n\n" + SCRATCH_NOTE if v2 and version in ARMS else text
    loop._noanchor_saved = (orig_index, orig_native, orig_system, loop.NUM_CTX, mistral_raw.NUM_CTX)
    loop.index_doc, loop.native_tools, loop.system_prompt = index_doc, native_tools, system_prompt
    loop.NUM_CTX = WINDOW_V2 if v2 else NUM_CTX        # the window rule's ceiling
    mistral_raw.NUM_CTX = NUM_CTX                      # Ollama's num_ctx (imported by name there)
    loop._noanchor_arms, loop._noanchor_v2 = True, v2


def uninstall() -> None:
    """Undo `install()` (tests: other arms' tests in the same process see the loop as it was)."""
    from harness.experiments.r3 import loop, mistral_raw
    if not getattr(loop, "_noanchor_arms", False):
        return
    (loop.index_doc, loop.native_tools, loop.system_prompt, loop.NUM_CTX,
     mistral_raw.NUM_CTX) = loop._noanchor_saved
    loop._noanchor_arms = loop._noanchor_v2 = False


# ------------------------------------------------------------------------------------------------ discovery
def is_src(path: str) -> bool:
    from harness.experiments.task_general.mine import is_test
    return path.endswith(".py") and not is_test(path)


def _ranked(best: dict, kind: str, query: str) -> str:
    """{path: (score, lo, hi, name)} -> the shared answer: files by score, highest first, labelled #1, #2, ..."""
    if not best:
        return f"No source file matches {query!r}."
    rows = sorted(best.items(), key=lambda kv: (-kv[1][0], kv[0]))[:SEARCH_TOP]
    out = [f"{kind}: {len(best)} source file(s) match; the top {len(rows)}, best first:"]
    for k, (path, (score, lo, hi, name)) in enumerate(rows, 1):
        out.append(f"#{k} {path} (score {score:.3f}): best match lines {lo}-{hi}" + (f" `{name}`" if name else ""))
    return "\n".join(out)


def _chunks_of(work: str, rel: str) -> list[tuple]:
    """A file's chunks, as the dense index made them (`dense_index.chunk_texts`: `BaselineTools._chunk`), with the
    text to embed."""
    from harness.experiments.r3.baseline_tools import BaselineTools
    bt = BaselineTools(work)
    lines = bt._read(rel)
    return [(rel, lo, hi, name, f"{rel}\n{name}\n" + "\n".join(lines[lo - 1:hi])) for lo, hi, name, _w in bt._chunk(rel)]


class DenseSearch:
    """Dense_src over the working tree: the start state's committed index (`chunks_<rev12>.jsonl`, `vectors.f16.npy`,
    built from the same chunks with the same encoder), and every source file changed since re-chunked and re-embedded
    when it is next searched (by content hash). Tests are left out, as in Phase A."""

    def __init__(self, work: str, chunk_rows: list[dict], vectors, encode, encode_many):
        import numpy as np
        self.np, self.work, self.encode, self.encode_many = np, work, encode, encode_many
        keep = [c for c in chunk_rows if is_src(c["path"])]
        self.base = [(c["path"], c["lo"], c["hi"], c["name"]) for c in keep]
        self.V = np.asarray(vectors[np.array([c["row"] for c in keep], dtype=int)], dtype=np.float32) if keep else None
        self._emb: dict[str, tuple] = {}             # text sha -> vector
        self._mt: dict[str, tuple] = {}               # path -> (mtime, sha)
        self.start = {p: self._sha(p) for p in {c[0] for c in self.base}}
        #: the smoke test's latency record (check 6): queries, re-embedded chunks and their seconds
        self.stats = {"queries": 0, "query_seconds": 0.0, "reembed_calls": 0, "reembed_chunks": 0,
                      "reembed_seconds": 0.0, "reembed_max_seconds": 0.0, "changed_files_max": 0}

    def _sha(self, rel: str) -> str | None:
        p = os.path.join(self.work, rel)
        if not os.path.isfile(p):
            return None
        st = os.stat(p)
        hit = self._mt.get(rel)
        if hit and hit[0] == (st.st_mtime_ns, st.st_size):
            return hit[1]
        h = hashlib.sha256(open(p, "rb").read()).hexdigest()
        self._mt[rel] = ((st.st_mtime_ns, st.st_size), h)
        return h

    def _src_files(self) -> list[str]:
        out = []
        for d, dirs, files in os.walk(self.work):
            dirs[:] = [x for x in dirs if not x.startswith(".")]
            for f in files:
                rel = os.path.relpath(os.path.join(d, f), self.work).replace(os.sep, "/")
                if is_src(rel) and not rel.startswith(".r3-"):
                    out.append(rel)
        return out

    def changed(self) -> list[str]:
        now = set(self._src_files())
        return sorted(p for p in now | set(self.start) if self._sha(p) != self.start.get(p))

    def query(self, query: str) -> str:
        np = self.np
        if not query.strip():
            return "error: the query is empty"
        t0 = time.time()
        changed = set(self.changed())
        self.stats["changed_files_max"] = max(self.stats["changed_files_max"], len(changed))
        rows = [(i, c) for i, c in enumerate(self.base) if c[0] not in changed]
        q = np.asarray(self.encode(query), dtype=np.float32)
        best: dict[str, tuple] = {}

        def offer(path, score, lo, hi, name):
            if path not in best or score > best[path][0]:
                best[path] = (float(score), lo, hi, name)
        if rows and self.V is not None:
            idx = np.array([i for i, _c in rows])
            sc = self.V[idx] @ q
            for (_i, c), s in zip(rows, sc):
                offer(c[0], s, c[1], c[2], c[3])
        extra = [c for p in sorted(changed) if os.path.isfile(os.path.join(self.work, p)) for c in _chunks_of(self.work, p)]
        new = [c for c in extra if hashlib.sha256(c[4].encode()).hexdigest() not in self._emb]
        if new:
            t1 = time.time()
            vecs = self.encode_many([c[4] for c in new])
            for c, v in zip(new, vecs):
                self._emb[hashlib.sha256(c[4].encode()).hexdigest()] = np.asarray(v, dtype=np.float32)
            dt = time.time() - t1
            self.stats["reembed_calls"] += 1
            self.stats["reembed_chunks"] += len(new)
            self.stats["reembed_seconds"] = round(self.stats["reembed_seconds"] + dt, 3)
            self.stats["reembed_max_seconds"] = round(max(self.stats["reembed_max_seconds"], dt), 3)
        for c in extra:
            offer(c[0], float(self._emb[hashlib.sha256(c[4].encode()).hexdigest()] @ q), c[1], c[2], c[3])
        self.stats["queries"] += 1
        self.stats["query_seconds"] = round(self.stats["query_seconds"] + time.time() - t0, 3)
        return _ranked(best, "semantic_search", query)


def lexical_search(work: str, bt, query: str) -> str:
    """BM25 (`BaselineTools`' chunks and formula, the working files as they are now), non-test source only, files by
    their best chunk: the shared answer format."""
    from harness.experiments.r3.baseline_tools import _words
    q = _words(query)
    if not q:
        return "error: the query has no searchable words"
    chunks = [c for c in bt._index() if is_src(c[0])]
    n = len(chunks)
    avg = sum(sum(c[4].values()) for c in chunks) / max(n, 1)
    df = collections.Counter(w for c in chunks for w in set(c[4]) if w in q)
    k1, b = 1.5, 0.75
    best: dict[str, tuple] = {}
    for f, lo, hi, name, words in chunks:
        length, s = sum(words.values()), 0.0
        for w in set(q):
            tf = words.get(w, 0)
            if tf:
                idf = math.log(1 + (n - df[w] + 0.5) / (df[w] + 0.5))
                s += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * length / max(avg, 1)))
        if s > 0 and (f not in best or s > best[f][0]):
            best[f] = (s, lo, hi, name)
    return _ranked(best, "lexical_search", query)


def _signature(node) -> str:
    sig = f"({ast.unparse(node.args)})" + (f" -> {ast.unparse(node.returns)}" if node.returns is not None else "")
    sig = " ".join(sig.split())
    return sig if len(sig) <= OUTLINE_SIG_CHARS else sig[:OUTLINE_SIG_CHARS - 4] + " ..."


def outline(work: str, path: str) -> str:
    """Variant (a) of the navigation probe: `line: Qualified.name(signature)` per function, `line: class Name(bases)`
    per class, in line order; no docstrings, no bodies."""
    rel = path.replace("\\", "/").removeprefix("./")
    full = os.path.normpath(os.path.join(work, rel))
    if not full.startswith(os.path.abspath(work)) or not os.path.isfile(full):
        return f"error: no such file: {path}"
    text = open(full, encoding="utf8", errors="replace").read()
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return f"error: {rel} does not parse (line {exc.lineno}: {exc.msg}); read it with read_file"
    rows = []

    def walk(node, prefix):
        for n in ast.iter_child_nodes(node):
            if isinstance(n, ast.ClassDef):
                bases = ", ".join(ast.unparse(b) for b in n.bases)
                rows.append((n.lineno, f"class {prefix}{n.name}" + (f"({' '.join(bases.split())})" if bases else "")))
                walk(n, f"{prefix}{n.name}.")
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                a = "async " if isinstance(n, ast.AsyncFunctionDef) else ""
                rows.append((n.lineno, f"{a}{prefix}{n.name}{_signature(n)}"))
                walk(n, f"{prefix}{n.name}.")
    walk(tree, "")
    n_lines = len(text.splitlines())
    if not rows:
        return f"{rel} ({n_lines} lines): no classes or functions"
    return f"{rel} ({n_lines} lines), {len(rows)} definition(s):\n" + "\n".join(f"{ln}: {t}" for ln, t in sorted(rows))


def get_errors(work: str, path: str) -> str:
    from pyflakes import api, reporter as rep
    import io
    rel = path.replace("\\", "/").removeprefix("./")
    full = os.path.normpath(os.path.join(work, rel))
    if not full.startswith(os.path.abspath(work)) or not os.path.isfile(full):
        return f"error: no such file: {path}"
    out, err = io.StringIO(), io.StringIO()
    n = api.check(open(full, encoding="utf8", errors="replace").read(), rel, rep.Reporter(out, err))
    lines = [ln for ln in (err.getvalue() + out.getvalue()).splitlines() if ln.strip()]
    if not n and not lines:
        return f"{rel}: no problems found"
    shown = lines[:ERRORS_MAX]
    return f"{rel}: {len(lines)} problem(s)\n" + "\n".join(shown) + (f"\n... ({len(lines) - ERRORS_MAX} more)"
                                                                    if len(lines) > ERRORS_MAX else "")


class Lsp:
    """`go_to_definition`, `hover`, `workspace_symbol` with jedi (the engine of `find_references`, `r3/lsp_tools.py`),
    on the working files as they are now."""

    def __init__(self, work: str):
        from harness.experiments.r3.lsp_tools import LspReferences
        self.refs = LspReferences(work)
        self.work = self.refs.work

    def _resolve(self, symbol: str) -> list:
        from harness.experiments.r3.lsp_tools import _POS, LspError, _goto
        symbol = symbol.strip().strip("`")
        m = _POS.match(symbol)
        if m:
            script, line, col = self.refs._at_position(m["path"], int(m["line"]), int(m["col"]) - 1 if m["col"] else None)
            got = _goto(script, symbol, line, col, follow_imports=True)
        else:
            got = self.refs._definitions(symbol)
        if not got:
            raise LspError(f"nothing named `{symbol}` resolves in the project")
        return got

    def _where(self, d) -> str:
        rel = self.refs._rel(d.module_path) if d.module_path else "(outside the project)"
        return f"{rel}:{d.line}"

    def _def_line(self, d) -> str:
        try:
            p = str(d.module_path)
            return open(p, encoding="utf8", errors="replace").read().splitlines()[d.line - 1].strip()
        except Exception:
            return ""

    def go_to_definition(self, symbol: str) -> str:
        defs = self._resolve(symbol)[:20]
        return "\n".join(f"{self._where(d)}: {d.type} `{d.full_name}`: {self._def_line(d)}" for d in defs)

    def hover(self, symbol: str) -> str:
        defs = self._resolve(symbol)
        d = defs[0]
        doc = (d.docstring() or "").strip()
        head = f"{self._where(d)}: {d.type} `{d.full_name}`" + (f" ({len(defs)} definitions match; the first)"
                                                                 if len(defs) > 1 else "")
        return head + "\n" + (doc or self._def_line(d) or "(no docstring)")

    def workspace_symbol(self, query: str) -> str:
        q = query.strip().strip("`").rsplit(".", 1)[-1]
        if not q:
            return "error: the query is empty"
        names = [n for n in self.refs.project.search(q, all_scopes=True)
                 if n.type in ("function", "class", "property", "statement") and n.module_path is not None
                 and str(n.module_path).startswith(self.work)]
        seen, rows = set(), []
        for n in sorted(names, key=lambda n: (self.refs._rel(n.module_path), n.line)):
            k = (str(n.module_path), n.line)
            if k not in seen:
                seen.add(k)
                rows.append(f"{self._where(n)}: {n.type} `{n.full_name}`")
        if not rows:
            return f"No definition named `{q}` in the project."
        return f"{len(rows)} definition(s) named `{q}`:\n" + "\n".join(rows[:WORKSPACE_MAX]) + (
            f"\n... ({len(rows) - WORKSPACE_MAX} more)" if len(rows) > WORKSPACE_MAX else "")


# ------------------------------------------------------------------------------------------------ run_shell's paths
_PATTERN_FIRST = {"grep", "rg", "awk"}           # their first operand is a pattern or program, not a path
_PATTERN_OPT = {"-e", "--regexp"}


def _outside_quotes(command: str) -> str:
    """The command with single-quoted text removed (bash expands `$` and `~` everywhere else)."""
    out, q = [], None
    for ch in command:
        if q == "'":
            q = None if ch == "'" else q
            continue
        if ch == "'" and q is None:
            q = "'"
            continue
        if ch == '"':
            q = None if q == '"' else '"'
        out.append(ch)
    return "".join(out)


def shell_guard(command: str, work: str | None = None) -> str | None:
    """No-anchor track, both arms (§16.8): `run_shell` reads only inside the repository. r3's read-only checks still
    apply after this; this adds that no operand may leave the working tree: no absolute path, no `..` component, no
    `~`, no `$` expansion outside single quotes, and (given `work`) no relative path whose real location is outside it.
    The first operand of grep / rg / awk (the pattern or program) and an `-e` pattern are not paths. Returns the
    refusal, or None."""
    why = ("run_shell reads only inside the repository: absolute paths, `..`, `~` and `$` expansions are not "
           "allowed; use paths relative to the repository root")
    bare = _outside_quotes(command)
    if "$" in bare or re.search(r"(^|[\s=:|;&])~", bare):
        return why
    try:
        lex = shlex.shlex(command, posix=True, punctuation_chars="|;&")
        lex.whitespace_split = True
        tokens = list(lex)
    except ValueError:
        return None                                # r3's own parser refuses it with its message
    argv: list[str] = []
    for t in tokens + [";"]:
        if t not in ("|", ";", "&&", "||", "&"):
            argv.append(t)
            continue
        if argv:
            exempt, pattern_seen, skip_next = set(), False, False
            for i, a in enumerate(argv[1:], 1):
                if skip_next:
                    exempt.add(i)
                    skip_next = False
                    continue
                if a in _PATTERN_OPT:
                    skip_next, pattern_seen = True, True
                    continue
                if argv[0] in _PATTERN_FIRST and not a.startswith("-") and not pattern_seen:
                    exempt.add(i)
                    pattern_seen = True
            for i, a in enumerate(argv[1:], 1):
                if i in exempt:
                    continue
                for v in ([a] + ([a.split("=", 1)[1]] if a.startswith("-") and "=" in a else [])):
                    if v.startswith(("/", "~")) or ".." in v.replace("\\", "/").split("/"):
                        return why
                    if work and not v.startswith("-") and os.path.lexists(os.path.join(work, v)):
                        real = os.path.realpath(os.path.join(work, v))
                        root = os.path.realpath(work)
                        if not (real == root or real.startswith(root + os.sep)):
                            return why
        argv = []
    return None


def make_layer_class():
    """The tool layer of both arms: r3's `ToolLayer` (the shared PRISM session, caps and notices, `find_references`,
    `ast_search`, `run_shell`, PRISM's menu tools) with the discovery tools above. Built lazily so that importing this
    module never imports PRISM."""
    from harness.experiments.r3.tools import ToolError, ToolLayer

    class NoAnchorLayer(ToolLayer):
        dense: DenseSearch | None = None

        def call(self, tool: str, **args) -> str:
            """r3's `ToolLayer.call`, but a call whose arguments do not fit the tool is answered with an error (as
            r3's `SharedTools` answers its own tools) instead of ending the run: the no-anchor menu has seven new
            tools for the model to misname an argument of. Errors inside a tool still end the run (check 1)."""
            import inspect
            fn = getattr(self, "_" + tool, None)
            if fn is not None:
                try:
                    inspect.signature(fn).bind(**args)
                except TypeError as exc:
                    return f"error: bad arguments for {tool}: {exc}"
            return super().call(tool, **args)

        def _work(self) -> str:
            if self.shared is None:
                raise ToolError("this tool needs the working tree")
            return self.shared.work

        def _semantic_search(self, query: str) -> str:
            if self.dense is None:
                raise ToolError("semantic_search has no index for this repository state")
            out = self.dense.query(query)
            if out.startswith("error: "):
                raise ToolError(out[7:])
            return out

        def _lexical_search(self, query: str) -> str:
            out = lexical_search(self._work(), self._baseline(), query)
            if out.startswith("error: "):
                raise ToolError(out[7:])
            return out

        def _outline(self, path: str) -> str:
            out = outline(self._work(), path)
            if out.startswith("error: "):
                raise ToolError(out[7:])
            return out

        def _get_errors(self, path: str) -> str:
            out = get_errors(self._work(), path)
            if out.startswith("error: "):
                raise ToolError(out[7:])
            return out

        def _lsp_call(self, name: str, arg: str) -> str:
            from harness.experiments.r3.lsp_tools import LspError
            if getattr(self, "_lsp2", None) is None:
                self._lsp2 = Lsp(self._work())
            try:
                return getattr(self._lsp2, name)(arg)
            except LspError as exc:
                raise ToolError(str(exc)) from exc

        def _go_to_definition(self, symbol: str) -> str:
            return self._lsp_call("go_to_definition", symbol)

        def _hover(self, symbol: str) -> str:
            return self._lsp_call("hover", symbol)

        def _workspace_symbol(self, query: str) -> str:
            return self._lsp_call("workspace_symbol", query)

        def _run_shell(self, command: str) -> str:
            why = shell_guard(command, self.shared.work if self.shared is not None else None)
            if why:
                raise ToolError(why)
            return super()._run_shell(command)

    return NoAnchorLayer
