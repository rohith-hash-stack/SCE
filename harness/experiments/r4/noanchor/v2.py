"""Phase B v2 (NO_ANCHOR_DESIGN.md §16.12): the fixes after the smoke test, the same in both arms, all inside the
no-anchor modules (r3, `src/prism` and the frozen records are untouched; temperature stays 0.2).

- `CycleDetector`: a sliding-window cycle trigger for harness version 3's existing loop breaker (`r3/loop_breaker.py`;
  V3 Step 1 re-sampling, unchanged). V3 fires only on the 4th *identical* call; the smoke's stalls were long-period
  cycles (16-20 distinct calls, each repeated at most 3 times), so it fired 0 times in 30 runs. This adds: a call is
  stuck when, within the last `CYCLE_WINDOW` executed calls since the last applied edit, a read of a range an earlier
  read already covered (same file) or the same search / lookup call already ran. It wraps the breaker's own `stuck()`
  on the instance, so it decides both when V3 re-samples and which re-sampled candidates are accepted (`judge`). No
  text is added to the agent's prompt (V3's rule: "do not add text; change the sample").
- `GuardedRawChat`: r3's raw Ollama client with M1's truncation guard (`harness/pipeline.py`
  `server_prompt_shortfall`): a call whose server prompt count is above `PROMPT_HARD_MAX`, or below 95 % of the
  harness's own count of the rendered prompt *where a cut is possible* (`cut_suspected`), raises: the run ends as a
  model error (check 1 and check 3 fail loudly). Ollama 0.34.0 cuts a prompt only when it exceeds num_ctx - 1 tokens,
  and then to num_ctx - (num_ctx - num_keep)/2 = 16,386 (`llm/llama_server.go`). §16.16: the ungated 95 % rule killed
  4 re-smoke runs at 5-7K tokens, where devstral legitimately counts 0.93-0.95 of the Qwen estimate; the rule now
  applies only when the estimate is >= `CUT_POSSIBLE_EST`, or the server count fell suddenly into the band around
  16,386. Low ratios outside the gate are counted (`stats["shortfall_ungated"]`), not raised.
- `retarget_move`: Move Option (a). The blind prompts of the 8 move tasks do not name the destination module, which
  the hidden tests import from (`<pkg>.relocated_ops` / `shared_ops`). If the agent moved the target into a module it
  created, the hidden patch's added lines and the derived move check are pointed at that module before scoring.
- Scratch tests (`arms.is_scratch`): listed and removed before review and scoring (`remove_scratch`).
"""
from __future__ import annotations

import json
import os
import re
import subprocess

from harness.experiments.r4.noanchor.arms import is_scratch

CYCLE_WINDOW = 24
KEEP_RECENT = 6                    # r3 compaction's whole outputs (`compaction.KEEP_RECENT`): older ones are summarised
PROMPT_HARD_MAX = 30720
SHORTFALL_RATIO = 0.95             # M1's rule
OLLAMA_NUM_CTX, OLLAMA_NUM_KEEP = 32768, 4
CUT_TARGET = OLLAMA_NUM_CTX - (OLLAMA_NUM_CTX - OLLAMA_NUM_KEEP) // 2    # 16,386: what a cut prompt is reduced to
CUT_BAND = 600                     # server counts within this of CUT_TARGET look like a cut
CUT_DROP = 2048                    # ... when they also fell at least this much since the previous call
CUT_POSSIBLE_EST = 20000           # estimates at or above this could exceed num_ctx on the server (max ratio seen 1.19)
EDIT_TOOLS = ("edit_file", "edit_lines")
LOOKUP_TOOLS = ("grep", "lexical_search", "semantic_search", "workspace_symbol", "outline", "ast_search",
                "find_references", "prism_find_references", "prism_change_context", "go_to_definition", "hover",
                "get_errors", "list_dir", "run_shell")


# ------------------------------------------------------------------------------------------------ cycles
def _span(args: dict):
    try:
        lo = int(args.get("start") or 1)
    except (TypeError, ValueError):
        lo = 1
    end = args.get("end")
    try:
        hi = int(end) if end not in (None, "") else None
    except (TypeError, ValueError):
        hi = None
    return str(args.get("path", "")).replace("\\", "/").removeprefix("./"), lo, hi


def _covers(a, b) -> bool:
    """Read span `a` covers read span `b` (same file; `hi` None = to the end of the file)."""
    if a[0] != b[0] or a[1] > b[1]:
        return False
    if a[2] is None:
        return True
    return b[2] is not None and b[2] <= a[2]


class CycleDetector:
    """Wraps one `LoopBreaker` instance (and the run's `_break_loop`) in place; `record()` is the run's telemetry."""

    def __init__(self, agent_run, window: int = CYCLE_WINDOW):
        from harness.experiments.r3.loop_breaker import NEVER_STUCK, canonical_key
        self.br, self.window, self.key, self.never = agent_run.breaker, window, canonical_key, NEVER_STUCK
        self.calls: list[tuple] = []          # executed: (tool, key, read span or None)
        self.last_edit = 0                    # index into calls after the last applied edit
        self.triggers: list[dict] = []
        self.in_break = False
        self._stuck, self._executed, self._edited = self.br.stuck, self.br.executed, self.br.edited
        self.br.stuck, self.br.executed, self.br.edited = self.stuck, self.executed, self.edited
        orig_break = agent_run._break_loop

        def break_loop(msgs, turn, est, tool, args, reply0, rule=None):
            pending = self.triggers[-1] if self.triggers and self.triggers[-1].get("turn") is None else None
            self.in_break = True
            try:
                out = orig_break(msgs, turn, est, tool, args, reply0, rule) if rule is not None else \
                    orig_break(msgs, turn, est, tool, args, reply0)
            finally:
                self.in_break = False
            if pending is not None:
                pending["turn"] = turn
                pending["outcome"] = (out[2] or {}).get("outcome")
            return out
        agent_run._break_loop = break_loop

    def match(self, tool: str, args: dict):
        recent = list(enumerate(self.calls))[max(self.last_edit, len(self.calls) - self.window):]
        if tool == "read_file":
            sp = _span(args)
            return next((i for i, c in reversed(recent) if c[2] is not None and _covers(c[2], sp)), None)
        if tool in LOOKUP_TOOLS:
            k = self.key(tool, args)
            return next((i for i, c in reversed(recent) if c[1] == k), None)
        return None

    def stuck(self, tool: str, args: dict) -> bool:
        if self._stuck(tool, args):
            return True
        if tool in self.never or tool in EDIT_TOOLS:
            return False
        j = self.match(tool, args)
        if j is None:
            return False
        if not self.in_break:                     # the run's own call, not a re-sampled candidate being judged
            self.triggers.append({"turn": None, "tool": tool, "args": json.dumps(args, sort_keys=True)[:200],
                                  "calls_since_match": len(self.calls) - j,
                                  "compacted": len(self.calls) - j > KEEP_RECENT, "outcome": None})
        return True

    def executed(self, tool: str, args: dict):
        self._executed(tool, args)
        self.calls.append((tool, self.key(tool, args), _span(args) if tool == "read_file" else None))

    def edited(self, path, before, after):
        self._edited(path, before, after)
        if path and before != after:
            self.last_edit = len(self.calls)

    def record(self) -> dict:
        out: dict = {"window": self.window, "triggers": self.triggers, "fired": len(self.triggers),
                     "on_compacted": sum(t["compacted"] for t in self.triggers)}
        for o in ("step1", "fallback", "cap"):
            out[o] = sum(t["outcome"] == o for t in self.triggers)
        return out


# ------------------------------------------------------------------------------------------------ truncation
class PromptOverflow(RuntimeError):
    pass


class PromptShortfall(RuntimeError):
    pass


def cut_suspected(pt: int, est: int, prev_pt: int | None) -> str | None:
    """Why the shortfall rule applies to this call (None: no cut is possible, so a low ratio is not a cut)."""
    if est >= CUT_POSSIBLE_EST:
        return f"estimate {est} >= {CUT_POSSIBLE_EST}"
    if prev_pt is not None and abs(pt - CUT_TARGET) <= CUT_BAND and prev_pt - pt >= CUT_DROP:
        return f"server count fell {prev_pt} -> {pt}, near the num_ctx/2 cut ({CUT_TARGET})"
    return None


def guarded_chat_class():
    from harness.experiments.r3.mistral_raw import OllamaRawChat, render

    class GuardedRawChat(OllamaRawChat):
        """r3's raw client plus the truncation guard (module docstring). `count(text)`: the harness's tokenizer."""

        def __init__(self, *a, count=None, **kw):
            super().__init__(*a, **kw)
            self.count = count
            self.prev_pt = None
            self.stats = {"calls": 0, "max_prompt": 0, "min_ratio": None, "shortfall_ungated": 0,
                          "gated_calls": 0}

        def __call__(self, messages, seed, temperature=None, exclude_tools=None):
            r = super().__call__(messages, seed, temperature=temperature, exclude_tools=exclude_tools)
            pt = int(r.get("prompt_tokens") or 0)
            self.stats["calls"] += 1
            self.stats["max_prompt"] = max(self.stats["max_prompt"], pt)
            if pt > PROMPT_HARD_MAX:
                raise PromptOverflow(f"prompt_eval_count {pt} > {PROMPT_HARD_MAX}")
            prev, self.prev_pt = self.prev_pt, (pt or self.prev_pt)
            if self.count is not None and pt:
                shown = self.tools if not exclude_tools else [t for t in self.tools
                                                              if t["function"]["name"] not in exclude_tools]
                est = self.count(render(messages, shown))
                ratio = pt / est if est else None
                if ratio is not None:
                    m = self.stats["min_ratio"]
                    self.stats["min_ratio"] = round(ratio if m is None else min(m, ratio), 4)
                    why = cut_suspected(pt, est, prev)
                    self.stats["gated_calls"] += why is not None
                    if ratio < SHORTFALL_RATIO:
                        if why is None:
                            self.stats["shortfall_ungated"] += 1
                        else:
                            raise PromptShortfall(f"the server counted {pt} prompt tokens, {ratio:.2f} of the "
                                                  f"{est} sent ({why}): Ollama cut the prompt")
            return r
    return GuardedRawChat


# ------------------------------------------------------------------------------------------------ moves
def module_of(path: str, work: str | None = None) -> str:
    """The module a file is imported as. With `work` (§16.18), the path from the topmost directory that still has an
    `__init__.py` (`derive_tasks.importable`), so nested layouts such as `pydantic_ai_slim/pydantic_ai/` import as
    `pydantic_ai.*`; for `src/` and flat layouts this equals the fallback below (a leading `src/` stripped)."""
    if work is not None and path.endswith(".py") and os.path.isfile(
            os.path.join(work, os.path.dirname(path), "__init__.py")):
        from harness.experiments.r4.derive_tasks import importable
        return importable(work, path)
    p = path[:-3] if path.endswith(".py") else path
    p = p.removeprefix("src/")
    p = p[:-len("/__init__")] if p.endswith("/__init__") else p
    return p.replace("/", ".")


def retarget_move(task: dict, def_changes: list[dict], work: str, start_tree: str) -> tuple[dict, dict | None]:
    """Move Option (a). Returns (the task to score, a record or None when not a move task)."""
    d = task.get("derived") or {}
    if d.get("kind") != "move":
        return task, None
    exp, leaf = d["new_file"], d["name"]
    moved = [c for c in def_changes if c["family"] == "move" and c["qual"] == leaf and c.get("new_file")]
    if not moved:
        return task, {"retargeted": False, "reason": "the target was not moved", "expected": exp}
    new = moved[0]["new_file"]
    if new == exp:
        return task, {"retargeted": False, "reason": "the expected module", "expected": exp}
    existed = subprocess.run(["git", "cat-file", "-e", f"{start_tree}:{new}"], cwd=work, capture_output=True).returncode == 0
    if existed:
        return task, {"retargeted": False, "reason": "moved into a module that already existed", "expected": exp,
                      "to": new}
    old_mod, new_mod = module_of(exp, work), module_of(new, work)
    old_leaf, new_leaf = old_mod.rsplit(".", 1)[-1], new_mod.rsplit(".", 1)[-1]
    lines, n = [], 0
    for ln in (task.get("hidden_patch") or "").split("\n"):
        if ln.startswith("+") and not ln.startswith("+++"):
            new_ln = ln.replace(exp, new).replace(old_mod, new_mod)
            new_ln = re.sub(rf"(?<![\w.]){re.escape(old_leaf)}(?!\w)", new_leaf, new_ln)
            n += new_ln != ln
            ln = new_ln
        lines.append(ln)
    t = json.loads(json.dumps(task))
    t["hidden_patch"] = "\n".join(lines)
    t["derived"]["new_file"] = new
    return t, {"retargeted": True, "expected": exp, "to": new, "modules": [old_mod, new_mod], "lines_rewritten": n}


# ------------------------------------------------------------------------------------------------ scratch tests
def remove_scratch(work: str, start_tree: str) -> list[str]:
    """Delete the scratch test files the run created (not in the start tree); returns them."""
    r = subprocess.run(["git", "ls-files", "--others", "--exclude-standard", "--modified"], cwd=work,
                       capture_output=True, text=True)
    out = []
    for f in sorted(set(r.stdout.split())):
        if is_scratch(f) and subprocess.run(["git", "cat-file", "-e", f"{start_tree}:{f}"], cwd=work,
                                            capture_output=True).returncode != 0:
            os.remove(os.path.join(work, f))
            out.append(f)
    return out
