"""Harness version 3: the shared loop breaker (`docs/r4/V3_LOOP_BREAKER_SPEC.md`, revisions 1 and 2).

Every arm, the identical rule; no agent-visible text is added. Used by `loop.AgentRun` only when the harness config
has `loop_resample` (Step 1: interception, refusal pruning, re-sampling) and, optionally, `loop_mask` (Step 2: the stuck
call's tool class hidden from the tool schema for one sample). With both off (versions 1 and 2) nothing here runs.

Definitions (spec section 3):
- canonical key: the call key (`feedback.Repeats._key`), except that `read_file` and `prism_read` both canonicalise to
  ("read", path, start, end), so re-reading the same lines with the other tool is the same action;
- dependency fingerprint: the edit count of the call's file (single-path tools), else the tree's edit count. Only
  applied edits that changed a file's bytes count (no-op and failed edits do not);
- prior count: earlier executed calls with the same canonical key and the same fingerprint;
- stuck: prior count >= `loop_threshold` (default 3: the 4th identical attempt is intercepted). `done` and
  `run_tests` are never stuck.

Revision 2 (`loop_broken`, spec 3.5): an unparsable reply (V2's `parse_error`) is "broken-stuck" when an identical one
(whitespace-normalised) came earlier in the run (`broken_repeat_threshold`, default 1) or when the turns just before it
were all unparsable (`broken_streak_threshold`, default 2: the 3rd in a row). The run's first unparsable reply is never
stuck, so V2's format reminder is always shown once. Only Step 1 applies (its own cap); there is no Step 2.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from collections import Counter

READ_TOOLS = ("read_file", "prism_read")
EDIT_TOOLS = ("edit_file", "edit_lines")
SINGLE_PATH_TOOLS = READ_TOOLS + EDIT_TOOLS
NEVER_STUCK = ("done", "run_tests")

# rejection reasons (telemetry)
PARSE_ERROR, SAME_CALL, OTHER_STUCK, MASK_VIOLATION = "parse error", "same call", "another stuck call", "mask violation"


def canonical_key(tool: str, args: dict) -> str:
    """The call key, with the read tools merged (spec 3.2)."""
    args = {k: v for k, v in (args or {}).items() if k != "confirm"}
    if tool in READ_TOOLS:
        start = args.get("start")
        return json.dumps(["read", args.get("path"), 1 if start in (None, "") else start, args.get("end")],
                          default=str)
    return tool + "|" + json.dumps(args, sort_keys=True, default=str)


def broken_key(text: str) -> str:
    """Identity of an unparsable reply (spec 3.5): SHA-256 of its text with every whitespace run made one space."""
    return hashlib.sha256(re.sub(r"\s+", " ", text or "").strip().encode()).hexdigest()


def attempt_seed(run_seed: int, turn: int, attempt, step: str = "") -> int:
    """Deterministic per-attempt seed (spec 4): SHA-256(run_seed ‖ turn ‖ [step ‖] attempt) mod 2^31."""
    parts = [str(run_seed), str(turn)] + ([step] if step else []) + [str(attempt)]
    return int.from_bytes(hashlib.sha256("|".join(parts).encode()).digest()[:8], "big") % (2 ** 31)


def mask_for(tool: str, available: set[str]) -> tuple[frozenset, str | None]:
    """The tools to hide for one Step 2 sample, or (empty, the reason no mask is allowed) (spec 6, revision 1).

    A read masks the whole read class; any other tool masks itself. Zero read tools for that one sample is allowed;
    zero edit tools, or no tool at all besides `done`, is not."""
    if tool in NEVER_STUCK:
        return frozenset(), "not_maskable"
    masked = frozenset(t for t in READ_TOOLS if t in available) if tool in READ_TOOLS else frozenset({tool})
    left = set(available) - masked
    if any(t in available for t in EDIT_TOOLS) and not any(t in left for t in EDIT_TOOLS):
        return frozenset(), "last_edit_path"
    if not (left - {"done"}):
        return frozenset(), "no_tools_left"
    return masked, None


class Fingerprints:
    """Per-file and tree edit counts: only applied edits that changed a file's bytes count."""

    def __init__(self):
        self.files: Counter = Counter()
        self.tree = 0

    def of(self, tool: str, args: dict):
        path = (args or {}).get("path") if tool in SINGLE_PATH_TOOLS else None
        return ("file", os.path.normpath(path), self.files[os.path.normpath(path)]) if path else ("tree", self.tree)

    def changed(self, path: str):
        self.files[os.path.normpath(path)] += 1
        self.tree += 1


class LoopBreaker:
    """State and decisions of the V3 loop breaker for one run (`AgentRun` drives the sampling)."""

    def __init__(self, cfg, run_seed: int):
        self.cfg, self.run_seed = cfg, run_seed
        self.fp = Fingerprints()
        self.count: Counter = Counter()           # (canonical key, fingerprint) -> executed calls
        self.resamples_used = 0
        self.masks_used = 0
        self.stats = Counter()
        # revision 2: unparsable replies that entered the history (V2's parse-error path), and the current streak
        self.broken_seen: Counter = Counter()
        self.broken_streak = 0
        self.broken_resamples_used = 0

    # ---------------------------------------------------------------- revision 2: unparsable replies
    def broken_stuck(self, text: str) -> str | None:
        """The rule ("repeat" / "streak") that makes this unparsable reply stuck, or None (spec 3.5)."""
        if not self.cfg.loop_broken:
            return None
        if self.broken_seen[broken_key(text)] >= self.cfg.broken_repeat_threshold:
            return "repeat"
        if self.broken_streak >= self.cfg.broken_streak_threshold:
            return "streak"
        return None

    def broken(self, text: str):
        """An unparsable reply took V2's parse-error path (it is in the history and used a turn)."""
        self.broken_seen[broken_key(text)] += 1
        self.broken_streak += 1

    def parsed(self):
        """A turn's reply parsed into a call: the unparsable streak ends."""
        self.broken_streak = 0

    def broken_budget(self) -> int:
        return max(0, min(len(self.cfg.resample_temperatures),
                          self.cfg.broken_resample_run_cap - self.broken_resamples_used))

    # ---------------------------------------------------------------- the trigger
    def state_key(self, tool: str, args: dict) -> str:
        return json.dumps([canonical_key(tool, args), self.fp.of(tool, args)], default=str)

    def prior(self, tool: str, args: dict) -> int:
        return self.count[self.state_key(tool, args)]

    def stuck(self, tool: str, args: dict) -> bool:
        return tool not in NEVER_STUCK and self.prior(tool, args) >= self.cfg.loop_threshold

    def executed(self, tool: str, args: dict):
        """Count an executed call (answered or refused by V2), at the fingerprint it ran under."""
        if tool not in NEVER_STUCK:
            self.count[self.state_key(tool, args)] += 1

    def edited(self, path: str | None, before: bytes | None, after: bytes | None):
        if path and before != after:
            self.fp.changed(path)

    # ---------------------------------------------------------------- one candidate
    def judge(self, call, stuck_key: str, masked: frozenset = frozenset()) -> str | None:
        """None if the candidate call is accepted, else the rejection reason."""
        if call is None:
            return PARSE_ERROR
        tool, args = call
        if tool in masked:
            return MASK_VIOLATION
        if canonical_key(tool, args) == stuck_key:
            return SAME_CALL
        if self.stuck(tool, args):
            return OTHER_STUCK
        return None

    # ---------------------------------------------------------------- caps
    def step1_budget(self) -> int:
        return max(0, min(len(self.cfg.resample_temperatures), self.cfg.resample_run_cap - self.resamples_used))

    def step2_budget(self) -> int:
        if not self.cfg.loop_mask:
            return 0
        return max(0, min(self.cfg.mask_samples, self.cfg.mask_run_cap - self.masks_used))

    def summary(self) -> dict:
        s = self.stats
        return {"v3_triggers": s["triggers"], "v3_step1_recoveries": s["step1"], "v3_step2_recoveries": s["step2"],
                "v3_fallbacks": s["fallback"] + s["cap"], "v3_cap_fallbacks": s["cap"],
                "v3_retries_spent": s["retries"], "v3_mask_samples": s["mask_samples"],
                "v3_mask_violations": s["mask_violations"], "v3_mask_skipped": s["mask_skipped"],
                "v3_extra_prompt_tokens": s["extra_prompt_tokens"], "v3_extra_answer_tokens": s["extra_answer_tokens"],
                "v3_extra_seconds": round(s["extra_ms"] / 1000, 1), "v3_pruned_pairs": s["pruned_pairs"],
                "v3_fallback_refused_by_v2": s["fallback_refused"], "v3_fallback_answered_by_v2": s["fallback_answered"],
                "v3_broken_triggers": s["broken_triggers"], "v3_broken_recoveries": s["broken_step1"],
                "v3_broken_fallbacks": s["broken_fallback"] + s["broken_cap"], "v3_broken_cap_fallbacks": s["broken_cap"],
                "v3_pruned_broken_pairs": s["pruned_broken_pairs"]}


# -------------------------------------------------------------------- refusal pruning (spec 5)
def prune_refusals(history: list[dict], state_key: str) -> int | None:
    """Remove the earlier non-pinned refusal pair (assistant call + refused output) of this call state, if any, so a new
    refusal pair replaces it. The first refusal (`reshow`, pinned by R1) is never removed. Returns the removed pair's
    turn, or None."""
    for i in range(len(history) - 1, 0, -1):
        m = history[i]
        if (m.get("tool_output") and m.get("refused") and not m.get("reshow") and m.get("v3_state") == state_key
                and history[i - 1].get("role") == "assistant"):
            turn = m.get("turn")
            del history[i - 1:i + 1]
            return turn
    return None


def prune_broken(history: list[dict]) -> int | None:
    """Revision 2 (spec 5.3): after an unparsable-reply trigger fell back to V2's path, its new pair (the reply + V2's
    format reminder, the last two history entries) replaces the most recent earlier unparsable pair - except the run's
    first, which is always kept. Pairs are the assistant entries marked `v3_broken` (their turn) plus the next entry.
    Returns the removed pair's turn, or None."""
    marks = [i for i in range(len(history) - 1) if history[i].get("v3_broken") is not None]
    if len(marks) < 3 or marks[-1] != len(history) - 2:      # the run's first, an earlier one, and the new one
        return None
    i = marks[-2]
    turn = history[i]["v3_broken"]
    del history[i:i + 2]
    return turn


# -------------------------------------------------------------------- offline/summary metric (spec 8.2)
def turns_lost_to_loops(records: list[dict], min_streak: int = 3, broken: bool = False) -> int:
    """Refused turns plus failed-edit turns inside wasted streaks of >= `min_streak` consecutive turns (the
    THRASHING_VS_STALL_AUDIT definition). With `broken` (revision 2), unparsable-reply turns count as wasted too. Works
    on any version's turn log."""
    def wasted(t):
        return (bool(t.get("loop_refused")) or (broken and bool(t.get("parse_error")))
                or (t.get("tool") in EDIT_TOOLS
                    and (t.get("output_head") or "").startswith(("error", "the text to replace"))))
    lost, run = 0, 0
    for t in records:
        if wasted(t):
            run += 1
        else:
            lost += run if run >= min_streak else 0
            run = 0
    return lost + (run if run >= min_streak else 0)
