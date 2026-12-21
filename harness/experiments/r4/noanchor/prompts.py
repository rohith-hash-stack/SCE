"""No-anchor prompts (docs/r4/phase4/NO_ANCHOR_DESIGN.md §3): writer requests, the scrubber, and generation.

**Writer.** An LLM rewrites each task as a request a user would
make, with no symbol name, file path, line number or code. It sees what it needs to describe the change: for a
refactor, the original instruction and the target's code; for a bug-fix, the fix's source diff and the test diff. It
never sees PRISM's summary cards or any engine's output. Name-freeness is not trusted to the writer: every output
goes through `scrub`, with one retry that lists the violations, and is rejected if it still fails.

**Scrubber** (`scrub`). A prompt is rejected if it:

- names an anchor (every gold function of a bug-fix; the target of a refactor). This is the held-out retrieval
  sets' paraphrase rule: the name, or every word of it, or its words run together (`name_hints`), with a plural `s`
  ignored;
- names any other gold function exactly;
- contains a repository identifier that looks like code: a definition name in the repository with `_`, an inner
  capital or a digit (`get_type_ref`, `MultipartWriter`), unless the request itself needs it (`allowed`);
- contains a file path, `.py`, a line number, or backticks;
- copies five consecutive words from an anchor's docstring, or from a line the fix added;
- is shorter than 12 or longer than 160 words.

Recorded but not rejected: a gold module stem as a plain word (`partial_hint`), and code-like tokens that are not
repository names.

**Ambiguity flags** (`mechanical_flags`, plus the writer's own `ambiguous` field): a refactor target whose name is
defined more than once in the repository; a target with no docstring and at most 3 body lines; a requested name that
contains the target's name (`TransformImpl` for `Transform`, a move destination `fns_raise_error.py`), so the task
must be re-derived with a neutral one; a signature change (the parameter name stays in the request); a bug-fix
touching more than 3 functions. The request's own names are removed before the name checks. Flagged tasks are listed for review, never silently dropped.

    python -m harness.experiments.r4.noanchor.prompts export <clones> <inputs_dir>          (local, no model)
    python -m harness.experiments.r4.noanchor.prompts generate <inputs_dir> <out_dir> --model gemma3:27b   (Kaggle)

The frozen set is written by a local open model on Kaggle (`ollama` backend, `kaggle/noanchor_prompts_index_cell.py`),
a different family from the Phase B solver (Mistral) and from the summary-card writer (Qwen). The `openai` backend is
kept for comparison only and refuses to run without `--confirm`.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import random
import re
import subprocess
import sys
import time

from harness.experiments.r4.name_hints import classify, words

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
TASK_FILES = {"tasks_v4_noanchor": "harness/experiments/r4/noanchor/tasks_v4_noanchor.json",   # 16 + 14 re-derived
              "bugfix_v2_all": "harness/experiments/r4/bugfix/tasks_bugfix_v2_all.json"}
INPUTS = "writer_inputs.jsonl"     # `export`'s output: everything the writer and the scrubber need, no clone required
REPO_DEFS = "repo_definitions.json"
DIFF_CAP = 12_000                 # characters of each diff shown to the writer
CODE_CAP = 6_000                  # characters of a refactor target's code
MIN_WORDS, MAX_WORDS = 12, 160
NGRAM = 5
REVIEW_SAMPLE, REVIEW_SEED = 25, 907
OLLAMA_OPTIONS = {"temperature": 0.3, "seed": REVIEW_SEED, "num_ctx": 12288, "num_predict": 600}

WRITER_SYSTEM = """You write requests that a developer would type to a coding assistant, for a repository the \
developer knows only as a user. You are shown what must change. Write the request in plain English, describing \
behaviour: what the code does today, and what should change or what goes wrong.

Hard rules:
- Never write a function, method, class, variable, parameter or module name from the repository, unless it is \
listed under "allowed names". Describe the code by what it does instead.
- Never write a file path, a file name, a line number, code, or backticks.
- Do not copy sentences from docstrings or comments in the code you are shown.
- 20 to 120 words. One request, no headings, no lists.
- If the change cannot be described unambiguously without naming the code (for example two different functions do \
the same thing), still write your best request, and say so in "ambiguous".

Answer with JSON only: {"prompt": "...", "ambiguous": true|false, "ambiguity_reason": "..."}"""


def _git(clone: str, *args: str) -> str:
    return subprocess.run(["git", "-C", clone, *args], capture_output=True, text=True).stdout


_DEFS: dict[tuple[str, str], set[str]] = {}


def repo_definitions(clone: str, rev: str) -> set[str]:
    """Every `def` / `class` name in the repository's Python files at `rev`."""
    key = (clone, rev)
    if key not in _DEFS:
        out = _git(clone, "grep", "-h", "-E", r"^\s*(async\s+def|def|class)\s+[A-Za-z_]\w*", rev, "--", "*.py")
        _DEFS[key] = set(re.findall(r"(?:def|class)\s+([A-Za-z_]\w*)", out))
    return _DEFS[key]


def definition_count(clone: str, rev: str, name: str) -> int:
    out = _git(clone, "grep", "-h", "-c", "-E", rf"^\s*(async\s+def|def|class)\s+{re.escape(name)}\b", rev, "--",
               "*.py")
    return sum(int(x) for x in out.split() if x.isdigit())


def find_definition(source: str, qual: str):
    """The ast node of `qual` (`Class.method` or `func`) in `source`, or None."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    nodes = [tree]
    node = None
    for part in qual.split("."):
        node = next((n for parent in nodes for n in ast.iter_child_nodes(parent)
                     if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == part), None)
        if node is None:
            return None
        nodes = [node]
    return node


def definition_text(clone: str, rev: str, gold: str) -> tuple[str, str]:
    """(code, docstring) of a gold function `path::Qual.name` at `rev`; ("", "") if not found."""
    path, _, qual = gold.partition("::")
    src = _git(clone, "show", f"{rev}:{path}")
    node = find_definition(src, qual)
    if node is None:
        return "", ""
    lines = src.splitlines()
    start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
    return "\n".join(lines[start - 1:node.end_lineno]), ast.get_docstring(node) or ""


def anchors_of(task: dict) -> list[str]:
    """The definitions a no-anchor prompt must not name: a refactor's target, a bug-fix's gold functions."""
    return [task["anchor"]] if task.get("anchor") else list(task["gold_functions"])


def _leaf_names(gold: str) -> list[str]:
    qual = gold.split("::", 1)[-1]
    parts = [p for p in qual.split(".") if p]
    out = [] if not parts or (parts[-1].startswith("__") and parts[-1].endswith("__")) else [parts[-1]]
    return out + [p for p in parts[:-1] if p[:1].isupper()]


def requested_names(task: dict) -> list[str]:
    """Names the request itself must keep: a rename's new name, a signature's parameter, a move's destination."""
    p = task.get("prompt", "")
    fam = task.get("family", "")
    if fam.startswith("rename") and " to `" in p:
        m = re.match(r"([A-Za-z_]\w*)`", p.split(" to `", 1)[1])
        return [m.group(1)] if m else []
    if fam == "signature":
        m = re.search(r"parameter `(\w+)`", p)
        return [m.group(1)] if m else []
    if fam == "move":
        m = re.search(r"into a new module `([\w./-]+)`", p)
        return [m.group(1)] if m else []
    return []


def _norm(w: str) -> str:
    return w[:-1] if len(w) > 3 and w.endswith("s") else w


def _ngrams(text: str, n: int = NGRAM) -> set[tuple[str, ...]]:
    ws = re.findall(r"[a-z0-9]+", text.lower())
    return {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}


CLASS_RULES = ("every_word", "verbatim")


def _parts(gold: str) -> tuple[str | None, list[str]]:
    """(the function or method's own name, or None for a dunder; its enclosing class names)."""
    qual = gold.split("::", 1)[-1]
    parts = [p for p in qual.split(".") if p]
    if not parts:
        return None, []
    leaf = parts[-1]
    dunder = leaf.startswith("__") and leaf.endswith("__")
    classes = [p for p in parts[:-1] if p[:1].isupper()]
    if leaf[:1].isupper() and len(parts) == 1:           # the gold is a class itself
        return None, [leaf]
    return (None if dunder else leaf), classes


def class_verbatim(text: str, name: str) -> bool:
    """The class name written as the identifier: case-sensitive, a whole token. A one-word name (`Date`, `Request`)
    at the start of a sentence is an English word, not the identifier, and does not count."""
    for m in re.finditer(rf"(?<![\w]){re.escape(name)}(?![\w])", text):
        multi = len(words(name)) > 1 or "_" in name or any(c.isdigit() for c in name)
        start = m.start() == 0 or re.search(r"[.!?:]\s+$|\n\s*$", text[:m.start()])
        if multi or not start:
            return True
    return False


def scrub(text: str, *, anchors: list[str], gold_functions: list[str], gold_files: list[str], repo_defs: set[str],
          allowed: list[str] = (), copy_sources: list[str] = (), class_rule: str = "every_word") -> dict:
    """`ok` and the violations of the rules in the module docstring; `warnings` are recorded, not rejected.

    `class_rule` (Pass 2, NO_ANCHOR_DESIGN.md §10): "every_word" (Pass 1) applies the name / every-word /
    run-together rule to a target's enclosing class names too; "verbatim" applies it to the function or method's own
    name only, and bans class names only as written (`class_verbatim`), so domain words such as "date", "time" or
    "request" stay usable."""
    if class_rule not in CLASS_RULES:
        raise ValueError(class_rule)
    v, warn = [], []
    allowed_set = set(allowed)
    full = text
    for a in sorted(allowed_set, key=len, reverse=True):   # the request's own names are not checked as hints
        text = re.sub(rf"(?<![\w/]){re.escape(a)}(?![\w/])", " ", text)
    text_words = {_norm(w) for w in words(text)}
    # 1. anchors: the name, every word of it, or its words run together
    for g in anchors:
        if class_rule == "every_word":
            checked, verbatim = [(n, g) for n in _leaf_names(g)], []
        else:
            leaf, classes = _parts(g)
            checked, verbatim = ([(leaf, f"x::{leaf}")] if leaf else []), classes
        for name, probe in checked:
            ws = [_norm(w) for w in words(name)]
            if not ws:
                continue
            exact = classify(text, [probe], [])["exact"]
            every = all(w in text_words for w in ws)
            if exact or every:
                v.append(f"names the target `{name}`" + ("" if exact else " (every word of it)"))
        for name in verbatim:
            if name not in allowed_set and class_verbatim(text, name):
                v.append(f"names the target `{name}` (the class, as written)")
    # 2. other gold functions, exactly
    others = [g for g in gold_functions if g not in anchors]
    if class_rule == "every_word":
        hit = classify(text, others, []) if others else {"exact": []}
        names = hit.get("exact", [])
    else:
        leaves = [f"x::{lf}" for lf in {_parts(g)[0] for g in others} if lf]
        names = list(classify(text, leaves, []).get("exact", [])) if leaves else []
        names += sorted({c for g in others for c in _parts(g)[1] if class_verbatim(text, c)})
    for name in names:
        if name not in allowed_set:
            v.append(f"names a function that must change: `{name}`")
    # 3. code-like repository identifiers
    for tok in sorted(set(re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", text))):
        codey = "_" in tok.strip("_") or re.search(r"[a-z][A-Z]", tok) or re.search(r"[A-Za-z]\d", tok)
        if not codey or tok in allowed_set:
            continue
        (v if tok in repo_defs else warn).append(f"code-like token `{tok}`" + ("" if tok in repo_defs else
                                                                               " (not a repository name)"))
    # 4. paths, line numbers, backticks (an allowed destination path was removed above)
    if "`" in full:
        v.append("backticks")
    if re.search(r"\.py\b|\b[\w.-]+/[\w./-]+\b", text):
        v.append("a file path")
    if re.search(r"\bline\s+\d+|\blines\s+\d+", text, re.I):
        v.append("a line number")
    # 5. copied docstring / fix text
    grams = _ngrams(text)
    for src in copy_sources:
        common = grams & _ngrams(src)
        if common:
            v.append("copies text from the code: " + " ".join(sorted(common)[0]))
            break
    # 6. length
    n = len(full.split())
    if not MIN_WORDS <= n <= MAX_WORDS:
        v.append(f"{n} words (allowed {MIN_WORDS}-{MAX_WORDS})")
    label = classify(text, gold_functions, gold_files)["label"]     # without the request's own names
    if label == "partial_hint":
        warn.append("partial_hint: a gold module stem or half a gold name's words")
    return {"ok": not v, "violations": v, "warnings": warn, "hint_label": label}


def mechanical_flags(task: dict, clone: str) -> list[str]:
    fam, rev = task.get("family", "bugfix"), task["parent"]
    flags = []
    if task.get("anchor"):
        leaf = task["anchor"].split("::", 1)[-1].split(".")[-1]
        if definition_count(clone, rev, leaf) > 1:
            flags.append(f"homonyms: `{leaf}` is defined more than once in the repository")
        code, doc = definition_text(clone, rev, task["anchor"])
        if not doc and code.count("\n") <= 3:
            flags.append("little to describe: no docstring and at most 3 body lines")
    for name in requested_names(task):
        leaves = [x.lower() for g in anchors_of(task) for x in _leaf_names(g)]
        if any(leaf in name.lower().replace("_", "") for leaf in leaves) or \
                any(leaf in name.lower() for leaf in leaves):
            flags.append(f"reveals the target: the requested name `{name}` contains it; the task needs a neutral "
                         "new name or destination (re-derive and re-gate)")
    if fam == "signature":
        flags.append("signature: the parameter name stays in the request")
    if fam == "bugfix" and len(task["gold_functions"]) > 3:
        flags.append(f"multi-site fix: {len(task['gold_functions'])} functions")
    return flags


def writer_request(task: dict, clone: str) -> dict:
    """What the writer is shown (as one user message), and what the scrubber checks against."""
    rev = task["parent"]
    allowed = requested_names(task)
    copy_sources = []
    if task.get("anchor"):                           # a tasks_v4 refactor
        code, doc = definition_text(clone, rev, task["anchor"])
        copy_sources.append(doc)
        body = (f"The change to request (original wording, which names the code; your request must not):\n"
                f"{task['prompt'].split(chr(10))[0]}\n\n"
                f"The code it applies to:\n{code[:CODE_CAP]}")
    else:                                            # a bug-fix: the fix and the tests that show the bug
        src_files = [f for f in task["gold_files"]]
        fix = _git(clone, "diff", rev, task["commit"], "--", *src_files)[:DIFF_CAP]
        for g in task["gold_functions"]:
            copy_sources.append(definition_text(clone, rev, g)[1])
        copy_sources.append("\n".join(ln[1:] for ln in fix.splitlines() if ln.startswith("+") and
                                      not ln.startswith("+++")))
        body = ("A bug the developer has noticed. Describe the wrong behaviour a user sees and what they expect "
                "instead, not the fix.\n\nThe fix that was made (for your understanding only):\n" + fix +
                "\n\nTests that fail before the fix:\n" + (task.get("start_patch") or "")[:DIFF_CAP])
    if allowed:
        body += "\n\nallowed names (the request needs them): " + ", ".join(allowed)
    return {"id": task["id"], "family": task.get("family", "bugfix"), "repo": task["repo"], "allowed": allowed,
            "messages": [{"role": "system", "content": WRITER_SYSTEM}, {"role": "user", "content": body}],
            "copy_sources": copy_sources}


def load_tasks() -> list[dict]:
    out = []
    for name, rel in TASK_FILES.items():
        data = json.load(open(os.path.join(ROOT, rel)))
        for t in data.get("tasks", data) if isinstance(data, dict) else data:
            out.append({**t, "_source": name})
    return out


def _tokens(text: str) -> int:
    return max(1, len(text) // 4)                   # an estimate: about 4 characters per token


def export(clones: str, out_dir: str) -> dict:
    """Everything the writer and the scrubber need, per task, so the generation job needs no repository clone:
    `writer_inputs.jsonl` (messages, allowed names, copy sources, anchors, gold, flags) and `repo_definitions.json`
    (per repository, the union of its definition names at the tasks' revisions: slightly stricter than one
    revision's). Also scrubs the original prompts (all should fail) and estimates the size. No model call."""
    os.makedirs(out_dir, exist_ok=True)
    tasks = load_tasks()
    defs: dict[str, set] = {}
    orig = {"rejected": 0, "passed": [], "reasons": {}}
    flags_all, tin = {}, 0
    with open(os.path.join(out_dir, INPUTS), "w") as fh:
        for t in tasks:
            clone = os.path.join(clones, t["repo"])
            req = writer_request(t, clone)
            defs.setdefault(t["repo"], set()).update(repo_definitions(clone, t["parent"]))
            flags = mechanical_flags(t, clone)
            flags_all[t["id"]] = flags
            row = {**req, "anchors": anchors_of(t), "gold_functions": t["gold_functions"],
                   "gold_files": t["gold_files"], "mechanical_flags": flags, "source": t["_source"]}
            fh.write(json.dumps(row) + "\n")
            tin += sum(_tokens(m["content"]) for m in req["messages"])
            s = scrub_row(t["prompt"], row, defs[t["repo"]])
            if s["ok"]:
                orig["passed"].append(t["id"])
            else:
                orig["rejected"] += 1
                for r in s["violations"]:
                    key = re.sub(r"`[^`]*`", "`…`", r).split(":")[0]
                    orig["reasons"][key] = orig["reasons"].get(key, 0) + 1
    json.dump({k: sorted(v) for k, v in defs.items()}, open(os.path.join(out_dir, REPO_DEFS), "w"))
    by_flag: dict[str, int] = {}
    for f in flags_all.values():
        for x in f:
            by_flag[x.split(":")[0]] = by_flag.get(x.split(":")[0], 0) + 1
    summary = {"tasks": len(tasks), "by_source": {s: sum(t["_source"] == s for t in tasks) for s in TASK_FILES},
               "input_tokens_est": tin, "max_input_tokens_est": None, "original_prompts_scrubbed": orig,
               "flags_count": by_flag, "flagged_tasks": sum(bool(f) for f in flags_all.values()),
               "inputs_sha256": _sha(os.path.join(out_dir, INPUTS)),
               "repo_definitions_sha256": _sha(os.path.join(out_dir, REPO_DEFS))}
    rows = [json.loads(x) for x in open(os.path.join(out_dir, INPUTS))]
    summary["max_input_tokens_est"] = max(sum(_tokens(m["content"]) for m in r["messages"]) for r in rows)
    json.dump(summary, open(os.path.join(out_dir, "export.json"), "w"), indent=1)
    return summary


def _sha(path: str) -> str:
    import hashlib
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def scrub_row(text: str, row: dict, repo_defs, class_rule: str = "every_word") -> dict:
    return scrub(text, anchors=row["anchors"], gold_functions=row["gold_functions"], gold_files=row["gold_files"],
                 repo_defs=set(repo_defs), allowed=row["allowed"], copy_sources=row["copy_sources"],
                 class_rule=class_rule)


# ---------------------------------------------------------------------------------------------- the writer backends
def ollama_backend(model: str, host: str = "http://127.0.0.1:11434", timeout: int = 600):
    """A local Ollama server (the Kaggle job): /api/chat, JSON-constrained, fixed options."""
    import urllib.request

    def call(messages: list[dict]) -> tuple[str, dict]:
        body = json.dumps({"model": model, "messages": messages, "stream": False, "format": "json",
                           "options": OLLAMA_OPTIONS}).encode()
        req = urllib.request.Request(host.rstrip("/") + "/api/chat", data=body, method="POST",
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.load(r)
        meta = {k: d.get(k) for k in ("total_duration", "load_duration", "prompt_eval_count", "prompt_eval_duration",
                                      "eval_count", "eval_duration", "done_reason")}
        return d["message"]["content"], meta
    return call


def openai_backend(model: str, base_url: str):
    """An OpenAI-compatible API (not used for the frozen set; kept for comparison runs, behind --confirm)."""
    import urllib.request
    key = os.environ.get("NOANCHOR_API_KEY", "proxy-injected")

    def call(messages: list[dict]) -> tuple[str, dict]:
        body = json.dumps({"model": model, "messages": messages, "temperature": 0.3, "seed": REVIEW_SEED,
                           "response_format": {"type": "json_object"}}).encode()
        req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions", data=body, method="POST",
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
        with urllib.request.urlopen(req, timeout=120) as r:
            d = json.load(r)
        return d["choices"][0]["message"]["content"], {"usage": d.get("usage")}
    return call


def generate(inputs_dir: str, out_dir: str, call, model: str, only: str | None = None,
             deadline: float | None = None, limit: int | None = None) -> dict:
    """One request per task, one retry with the violations, then accept or reject. Each finished task is appended
    to `generated.jsonl` at once (the checkpoint): a restarted job skips it. Stops cleanly at `deadline` (epoch s)."""
    os.makedirs(out_dir, exist_ok=True)
    defs = json.load(open(os.path.join(inputs_dir, REPO_DEFS)))
    rows = [json.loads(x) for x in open(os.path.join(inputs_dir, INPUTS))]
    path = os.path.join(out_dir, "generated.jsonl")
    done = {json.loads(x)["id"] for x in open(path)} if os.path.exists(path) else set()
    n_new = 0
    with open(path, "a") as fh:
        for row in rows:
            if row["id"] in done or (only and only not in row["id"]):
                continue
            if (deadline is not None and time.time() > deadline) or (limit is not None and n_new >= limit):
                break
            msgs, attempts = list(row["messages"]), []
            t0 = time.time()
            for _ in range(2):                           # the first answer, and at most one retry
                try:
                    raw, meta = call(msgs)
                except Exception as exc:                 # a failed call is recorded, the task left for a rerun
                    attempts.append({"error": f"{type(exc).__name__}: {str(exc)[:300]}"})
                    break
                try:
                    ans = json.loads(raw)
                    ans = ans if isinstance(ans, dict) else {}
                except json.JSONDecodeError:
                    ans = {}
                if not isinstance(ans.get("prompt"), str):
                    ans = {"prompt": "", "ambiguous": True, "ambiguity_reason": "unparsable answer"}
                s = scrub_row(ans["prompt"], row, defs[row["repo"]])
                attempts.append({"raw": raw, "answer": ans, "scrub": s, "meta": meta})
                if s["ok"]:
                    break
                msgs += [{"role": "assistant", "content": raw},
                         {"role": "user", "content": "Your request breaks these rules: " + "; ".join(s["violations"])
                          + ". Rewrite it. Answer with the same JSON."}]
            if "error" in attempts[-1]:
                print(row["id"], "call failed:", attempts[-1]["error"], flush=True)
                continue
            last = attempts[-1]
            fh.write(json.dumps({"id": row["id"], "family": row["family"], "repo": row["repo"], "model": model,
                                 "accepted": last["scrub"]["ok"], "prompt": last["answer"].get("prompt", ""),
                                 "writer_ambiguous": bool(last["answer"].get("ambiguous")),
                                 "writer_reason": last["answer"].get("ambiguity_reason", ""),
                                 "mechanical_flags": row["mechanical_flags"], "attempts": attempts,
                                 "seconds": round(time.time() - t0, 1),
                                 "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
            fh.flush()
            n_new += 1
            print(row["id"], "accepted" if last["scrub"]["ok"] else "REJECTED", f"{time.time() - t0:.1f}s",
                  flush=True)
    return {**review_file(out_dir), "new": n_new, "total": len(rows)}


PASS2_MAX_TRIES = 3          # try 1 as Pass 1 (no hint), then up to 2 retries that name the offending words


def offending_words(violations: list[str]) -> list[str]:
    """The exact words a retry must avoid, from the scrubber's violations (Pass 2's hint)."""
    out = []
    for v in violations:
        m = re.search(r"`([^`]+)`", v)
        if "(every word of it)" in v and m:
            out += [w for w in words(m.group(1))]
        elif m:
            out.append(m.group(1))
        elif v == "backticks":
            out.append("backticks (`)")
        elif v.startswith("copies text"):
            out.append("the phrase \"" + v.split(": ", 1)[-1] + "\"")
        else:
            out.append(v)
    return list(dict.fromkeys(out))


def generate_pass2(inputs_dir: str, pass1_path: str, out_dir: str, call, model: str,
                   override_ids: list[str] = (), deadline: float | None = None,
                   max_tries: int = PASS2_MAX_TRIES, limit: int | None = None) -> dict:
    """Pass 2 (NO_ANCHOR_DESIGN.md §10): rewrite Pass 1's rejected tasks, plus `override_ids` (accepted Pass 1
    prompts flagged in review), with the relaxed scrubber (`class_rule="verbatim"`). Try 1 is Pass 1's request
    unchanged; each retry names the exact offending words and asks for the symptom, not the code. Every finished task
    is appended to `pass2.jsonl` at once (the checkpoint). `generated.jsonl` in `out_dir` is then the merged set:
    every other Pass 1 row unchanged except for `prompt_pass: 1`, and the Pass 2 rows."""
    os.makedirs(out_dir, exist_ok=True)
    defs = json.load(open(os.path.join(inputs_dir, REPO_DEFS)))
    rows = {r["id"]: r for r in map(json.loads, open(os.path.join(inputs_dir, INPUTS)))}
    p1 = [json.loads(x) for x in open(pass1_path)]
    unknown = sorted(set(override_ids) - {r["id"] for r in p1})
    if unknown:
        raise ValueError(f"override ids not in Pass 1: {unknown}")
    targets = [r["id"] for r in p1 if not r["accepted"] or r["id"] in set(override_ids)]
    ck = os.path.join(out_dir, "pass2.jsonl")
    done = {json.loads(x)["id"] for x in open(ck)} if os.path.exists(ck) else set()
    n_new = 0
    with open(ck, "a") as fh:
        for tid in targets:
            if tid in done:
                continue
            if (deadline is not None and time.time() > deadline) or (limit is not None and n_new >= limit):
                break
            row = rows[tid]
            msgs, attempts, t0 = list(row["messages"]), [], time.time()
            for k in range(max_tries):
                try:
                    raw, meta = call(msgs)
                except Exception as exc:                 # recorded; the task is left for a rerun
                    attempts.append({"error": f"{type(exc).__name__}: {str(exc)[:300]}"})
                    break
                try:
                    ans = json.loads(raw)
                    ans = ans if isinstance(ans, dict) else {}
                except json.JSONDecodeError:
                    ans = {}
                if not isinstance(ans.get("prompt"), str):
                    ans = {"prompt": "", "ambiguous": True, "ambiguity_reason": "unparsable answer"}
                sc = scrub_row(ans["prompt"], row, defs[row["repo"]], class_rule="verbatim")
                attempts.append({"raw": raw, "answer": ans, "scrub": sc, "meta": meta, "hint_shown": k > 0})
                if sc["ok"] or k == max_tries - 1:
                    break
                bad = offending_words(sc["violations"])
                msgs += [{"role": "assistant", "content": raw},
                         {"role": "user", "content": "Your request uses words the developer would not know or must "
                          "not see: " + "; ".join(bad) + ". Rewrite it without them. Describe the symptom a user "
                          "sees and what they expect, not the code. Answer with the same JSON."}]
            if "error" in attempts[-1]:
                print(tid, "call failed:", attempts[-1]["error"], flush=True)
                continue
            last = attempts[-1]
            old = next(r for r in p1 if r["id"] == tid)
            fh.write(json.dumps({
                "id": tid, "family": row["family"], "repo": row["repo"], "model": model,
                "accepted": last["scrub"]["ok"], "prompt": last["answer"].get("prompt", ""),
                "writer_ambiguous": bool(last["answer"].get("ambiguous")),
                "writer_reason": last["answer"].get("ambiguity_reason", ""),
                "mechanical_flags": row["mechanical_flags"], "attempts": attempts,
                "seconds": round(time.time() - t0, 1), "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "prompt_pass": 2, "retry_count": len(attempts) - 1,
                "banned_hint_shown": any(a.get("hint_shown") for a in attempts), "class_rule": "verbatim",
                "reason": "override" if old["accepted"] else "pass 1 rejected",
                "pass1": {"accepted": old["accepted"], "prompt": old["prompt"]}}) + "\n")
            fh.flush()
            n_new += 1
            print(tid, "accepted" if last["scrub"]["ok"] else "REJECTED", f"{time.time() - t0:.1f}s", flush=True)
    return {**merge_pass2(pass1_path, ck, out_dir, targets), "new": n_new}


def merge_pass2(pass1_path: str, pass2_path: str, out_dir: str, targets: list[str]) -> dict:
    """`generated.jsonl` = Pass 1's rows in order, each target replaced by its Pass 2 row when there is one."""
    p2 = {r["id"]: r for r in map(json.loads, open(pass2_path))} if os.path.exists(pass2_path) else {}
    with open(os.path.join(out_dir, "generated.jsonl"), "w") as fh:
        for r in map(json.loads, open(pass1_path)):
            fh.write(json.dumps(p2[r["id"]] if r["id"] in p2 else {**r, "prompt_pass": 1}) + "\n")
    rev = review_file(out_dir)
    lines = ["# No-anchor prompts: Pass 2", "",
             f"{len(p2)} of {len(targets)} target tasks rewritten ({sum(r['accepted'] for r in p2.values())} "
             f"accepted), relaxed scrubber (class names banned only as written), at most {PASS2_MAX_TRIES} tries.",
             ""]
    for r in sorted(p2.values(), key=lambda r: (r["accepted"], r["id"])):
        sc = r["attempts"][-1]["scrub"]
        lines += [f"## {r['id']} ({r['family']}){'' if r['accepted'] else ' - REJECTED'}", "",
                  r["prompt"] or "(empty)", "",
                  f"- tries: {len(r['attempts'])}; banned-word hint shown: {r['banned_hint_shown']}; "
                  f"reason: {r['reason']}"]
        lines += [f"- flag: {f}" for f in r["mechanical_flags"]] + [f"- violation: {v}" for v in sc["violations"]]
        lines += [f"- scrubber warning: {w}" for w in sc["warnings"]] + [""]
    open(os.path.join(out_dir, "review_pass2.md"), "w").write("\n".join(lines))
    return {**rev, "pass2_targets": len(targets), "pass2_done": len(p2),
            "pass2_accepted": sum(r["accepted"] for r in p2.values())}


FLAG_KINDS = ("multi-site fix", "signature", "homonyms", "little to describe", "reveals the target")


def review_file(out_dir: str) -> dict:
    """`review_sample.md`: a seeded random sample of accepted prompts; `review_flagged.md`: every flagged task
    (multi-site, signature, homonym, little to describe, writer-ambiguous) and every rejection, with its prompt."""
    rows = [json.loads(x) for x in open(os.path.join(out_dir, "generated.jsonl"))]
    acc = [r for r in rows if r["accepted"]]
    sample = random.Random(REVIEW_SEED).sample(acc, min(REVIEW_SAMPLE, len(acc)))

    def block(r):
        notes = r["mechanical_flags"] + ([f"writer: ambiguous ({r['writer_reason']})"] if r["writer_ambiguous"]
                                         else [])
        sc = r["attempts"][-1]["scrub"]
        out = [f"## {r['id']} ({r['family']}){'' if r['accepted'] else ' - REJECTED'}", "", r["prompt"] or "(empty)",
               ""]
        out += [f"- flag: {n}" for n in notes] + [f"- scrubber warning: {w}" for w in sc["warnings"]]
        out += [f"- violation: {v}" for v in sc["violations"]] + [f"- attempts: {len(r['attempts'])}", ""]
        return out

    lines = ["# No-anchor prompts: review sample", "",
             f"{len(sample)} of {len(acc)} accepted prompts ({len(rows)} generated, {len(rows) - len(acc)} rejected "
             f"by the scrubber), drawn with seed {REVIEW_SEED}.", ""]
    for r in sorted(sample, key=lambda r: r["id"]):
        lines += block(r)
    open(os.path.join(out_dir, "review_sample.md"), "w").write("\n".join(lines))
    flagged = [r for r in rows if r["mechanical_flags"] or r["writer_ambiguous"] or not r["accepted"]]
    lines = ["# No-anchor prompts: flagged and rejected", "",
             f"{len(flagged)} tasks: every rejection, every writer-ambiguous answer, and every mechanical flag "
             f"({', '.join(FLAG_KINDS)}).", ""]
    for r in sorted(flagged, key=lambda r: (r["accepted"], r["id"])):
        lines += block(r)
    open(os.path.join(out_dir, "review_flagged.md"), "w").write("\n".join(lines))
    return {"generated": len(rows), "accepted": len(acc), "rejected": len(rows) - len(acc), "sample": len(sample),
            "flagged": len(flagged)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("export", "generate"))
    ap.add_argument("inputs_dir", help="export: the clones directory; generate: export's output directory")
    ap.add_argument("out_dir")
    ap.add_argument("--backend", choices=("ollama", "openai"), default="ollama")
    ap.add_argument("--model", default="gemma3:27b")
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--base-url", default="https://api.openai.com/v1")
    ap.add_argument("--only")
    ap.add_argument("--confirm", action="store_true", help="required for the openai backend: it sends code out")
    a = ap.parse_args(argv)
    if a.mode == "export":
        print(json.dumps(export(a.inputs_dir, a.out_dir), indent=1))
        return 0
    if a.backend == "openai" and not a.confirm:
        print("the openai backend sends repository code to an external API; re-run with --confirm once approved",
              file=sys.stderr)
        return 2
    call = ollama_backend(a.model, a.host) if a.backend == "ollama" else openai_backend(a.model, a.base_url)
    print(json.dumps(generate(a.inputs_dir, a.out_dir, call, a.model, a.only)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
