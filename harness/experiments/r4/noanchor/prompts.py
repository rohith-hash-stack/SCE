"""No-anchor prompts (docs/r4/phase4/NO_ANCHOR_DESIGN.md §3): writer requests, the scrubber, and generation.

**Writer.** An external LLM (OpenAI-compatible API: OpenAI or Groq) rewrites each task as a request a user would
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

    python -m harness.experiments.r4.noanchor.prompts dry-run <clones> <out_dir>
    python -m harness.experiments.r4.noanchor.prompts generate <clones> <out_dir> --model M [--base-url URL] --confirm

`generate` refuses to run without `--confirm`; the key comes from `NOANCHOR_API_KEY` (or the network proxy).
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
TASK_FILES = {"tasks_v4": "harness/experiments/r4/breadth/tasks_v4.json",
              "bugfix_v2_all": "harness/experiments/r4/bugfix/tasks_bugfix_v2_all.json"}
DIFF_CAP = 12_000                 # characters of each diff shown to the writer
CODE_CAP = 6_000                  # characters of a refactor target's code
MIN_WORDS, MAX_WORDS = 12, 160
NGRAM = 5
REVIEW_SAMPLE, REVIEW_SEED = 25, 907
PRICES = {                        # USD per million tokens (input, output); check the provider's current price list
    "gpt-4o-mini": (0.15, 0.60),
    "llama-3.3-70b-versatile": (0.59, 0.79),
}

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


def scrub(text: str, *, anchors: list[str], gold_functions: list[str], gold_files: list[str], repo_defs: set[str],
          allowed: list[str] = (), copy_sources: list[str] = ()) -> dict:
    """`ok` and the violations of the rules in the module docstring; `warnings` are recorded, not rejected."""
    v, warn = [], []
    allowed_set = set(allowed)
    full = text
    for a in sorted(allowed_set, key=len, reverse=True):   # the request's own names are not checked as hints
        text = re.sub(rf"(?<![\w/]){re.escape(a)}(?![\w/])", " ", text)
    text_words = {_norm(w) for w in words(text)}
    # 1. anchors: the name, every word of it, or its words run together
    for g in anchors:
        for name in _leaf_names(g):
            ws = [_norm(w) for w in words(name)]
            if not ws:
                continue
            exact = classify(text, [g], [])["exact"]
            every = all(w in text_words for w in ws)
            if exact or every:
                v.append(f"names the target `{name}`" + ("" if exact else " (every word of it)"))
    # 2. other gold functions, exactly
    others = [g for g in gold_functions if g not in anchors]
    hit = classify(text, others, []) if others else {"exact": []}
    for name in hit.get("exact", []):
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


def scrub_task(text: str, task: dict, req: dict, clone: str) -> dict:
    return scrub(text, anchors=anchors_of(task), gold_functions=task["gold_functions"], gold_files=task["gold_files"],
                 repo_defs=repo_definitions(clone, task["parent"]), allowed=req["allowed"],
                 copy_sources=req["copy_sources"])


def _tokens(text: str) -> int:
    return max(1, len(text) // 4)                   # an estimate: about 4 characters per token


def dry_run(clones: str, out_dir: str) -> dict:
    """Build every writer request, estimate tokens and cost, scrub the original prompts (all should fail), and list
    the ambiguity flags. No API call."""
    os.makedirs(out_dir, exist_ok=True)
    tasks = load_tasks()
    rows, flags_all, orig = [], {}, {"rejected": 0, "passed": [], "reasons": {}}
    tin = tout = 0
    with open(os.path.join(out_dir, "requests.jsonl"), "w") as fh:
        for t in tasks:
            clone = os.path.join(clones, t["repo"])
            req = writer_request(t, clone)
            fh.write(json.dumps({k: v for k, v in req.items() if k != "copy_sources"}) + "\n")
            tin += sum(_tokens(m["content"]) for m in req["messages"])
            tout += 150
            flags_all[t["id"]] = mechanical_flags(t, clone)
            s = scrub_task(t["prompt"], t, req, clone)
            if s["ok"]:
                orig["passed"].append(t["id"])
            else:
                orig["rejected"] += 1
                for r in s["violations"]:
                    key = re.sub(r"`[^`]*`", "`…`", r).split(":")[0]
                    orig["reasons"][key] = orig["reasons"].get(key, 0) + 1
            rows.append(t["id"])
    flagged = {k: f for k, f in flags_all.items() if f}
    by_flag: dict[str, int] = {}
    for f in flagged.values():
        for x in f:
            k = x.split(":")[0]
            by_flag[k] = by_flag.get(k, 0) + 1
    retry = 1.5                                       # assume half the prompts need the one retry
    cost = {m: round((tin * retry * pi + tout * retry * po) / 1e6, 2) for m, (pi, po) in PRICES.items()}
    summary = {"tasks": len(rows), "by_source": {s: sum(t["_source"] == s for t in tasks) for s in TASK_FILES},
               "input_tokens_est": tin, "output_tokens_est": tout, "retry_factor": retry,
               "cost_usd_est": cost, "original_prompts_scrubbed": {**orig, "passed": orig["passed"]},
               "flags_count": by_flag, "flagged_tasks": len(flagged), "flags": flagged}
    json.dump(summary, open(os.path.join(out_dir, "dryrun.json"), "w"), indent=1)
    return summary


def _call(base_url: str, model: str, messages: list[dict], key: str) -> str:
    import urllib.request
    body = json.dumps({"model": model, "messages": messages, "temperature": 0.3, "seed": REVIEW_SEED,
                       "response_format": {"type": "json_object"}}).encode()
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions", data=body, method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)["choices"][0]["message"]["content"]


def generate(clones: str, out_dir: str, model: str, base_url: str, only: str | None = None) -> dict:
    """One request per task, one retry with the violations, then accept or reject. Resumable."""
    key = os.environ.get("NOANCHOR_API_KEY", "proxy-injected")
    path = os.path.join(out_dir, "generated.jsonl")
    done = {json.loads(x)["id"] for x in open(path)} if os.path.exists(path) else set()
    with open(path, "a") as fh:
        for t in load_tasks():
            if t["id"] in done or (only and only not in t["id"]):
                continue
            clone = os.path.join(clones, t["repo"])
            req = writer_request(t, clone)
            msgs, attempts = list(req["messages"]), []
            for _ in range(2):
                raw = _call(base_url, model, msgs, key)
                try:
                    ans = json.loads(raw)
                except json.JSONDecodeError:
                    ans = {"prompt": "", "ambiguous": True, "ambiguity_reason": "unparsable answer"}
                s = scrub_task(ans.get("prompt", ""), t, req, clone)
                attempts.append({"answer": ans, "scrub": s})
                if s["ok"]:
                    break
                msgs += [{"role": "assistant", "content": raw},
                         {"role": "user", "content": "Your request breaks these rules: " + "; ".join(s["violations"])
                          + ". Rewrite it. Answer with the same JSON."}]
            last = attempts[-1]
            fh.write(json.dumps({"id": t["id"], "family": t.get("family", "bugfix"), "repo": t["repo"],
                                 "model": model, "base_url": base_url, "accepted": last["scrub"]["ok"],
                                 "prompt": last["answer"].get("prompt", ""),
                                 "writer_ambiguous": bool(last["answer"].get("ambiguous")),
                                 "writer_reason": last["answer"].get("ambiguity_reason", ""),
                                 "mechanical_flags": mechanical_flags(t, clone), "attempts": attempts,
                                 "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
            fh.flush()
    return review_file(out_dir)


def review_file(out_dir: str) -> dict:
    """A seeded random sample of accepted prompts, with their flags, for the spot-check before freezing."""
    rows = [json.loads(x) for x in open(os.path.join(out_dir, "generated.jsonl"))]
    acc = [r for r in rows if r["accepted"]]
    sample = random.Random(REVIEW_SEED).sample(acc, min(REVIEW_SAMPLE, len(acc)))
    lines = ["# No-anchor prompts: review sample", "",
             f"{len(sample)} of {len(acc)} accepted prompts ({len(rows)} generated, "
             f"{len(rows) - len(acc)} rejected by the scrubber), seed {REVIEW_SEED}.", ""]
    for r in sorted(sample, key=lambda r: r["id"]):
        lines += [f"## {r['id']} ({r['family']})", "", r["prompt"], ""]
        notes = r["mechanical_flags"] + ([f"writer: ambiguous ({r['writer_reason']})"] if r["writer_ambiguous"]
                                         else [])
        warns = r["attempts"][-1]["scrub"]["warnings"]
        lines += [f"- flag: {n}" for n in notes] + [f"- scrubber warning: {w}" for w in warns] + [""]
    open(os.path.join(out_dir, "review_sample.md"), "w").write("\n".join(lines))
    return {"generated": len(rows), "accepted": len(acc), "sample": len(sample)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("dry-run", "generate"))
    ap.add_argument("clones")
    ap.add_argument("out_dir")
    ap.add_argument("--model", default="gpt-4o-mini")
    ap.add_argument("--base-url", default="https://api.openai.com/v1")
    ap.add_argument("--only")
    ap.add_argument("--confirm", action="store_true", help="required for generate: it sends repository code out")
    a = ap.parse_args(argv)
    if a.mode == "dry-run":
        s = dry_run(a.clones, a.out_dir)
        print(json.dumps({k: v for k, v in s.items() if k != "flags"}, indent=1))
        return 0
    if not a.confirm:
        print("generate sends repository code to an external API; re-run with --confirm once approved",
              file=sys.stderr)
        return 2
    os.makedirs(a.out_dir, exist_ok=True)
    print(json.dumps(generate(a.clones, a.out_dir, a.model, a.base_url, a.only)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
