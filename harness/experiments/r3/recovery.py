"""R1 (harness version 2, every arm): no-progress episodes and one neutral recovery note per episode.

Definitions (`docs/R1_R7_IMPLEMENTATION.md`, R1):
- **progress**: an applied edit (`edit_file`/`edit_lines` answered "edited"/"created"), or an answer the run has not
  seen before (its hash is new). A refused repeat is never progress; nor is an answer identical to an earlier one.
- **no-progress episode**: `no_progress_calls` calls in a row without progress, or a refusal episode reaching
  `recovery_refusals` refusals. It ends at the next progress.
- **recovery**: progress within `recovery_window` calls after the episode's note.
- **refusal episode**: refusals of one identical call with no different answer in between (`feedback.Repeats`).

The note states one fact and the kinds of action the tools offer. It never names a file, a line, a place or a
replacement, never chooses for the agent, and blocks nothing: the agent may keep investigating.
"""
from __future__ import annotations

import hashlib

from harness.experiments.r3.harness_version import (
    NO_PROGRESS_CALLS,
    RECOVERY_REFUSALS,
    RECOVERY_WINDOW,
)

EDIT_TOOLS = ("edit_file", "edit_lines")


def note_text(calls: int, edit_tools: tuple[str, ...] = ("edit_file",)) -> str:
    return (f"\n\nnote (harness): your last {calls} calls returned nothing you had not already seen. The kinds of action "
            f"available are: change a file ({' or '.join(f'`{t}`' for t in edit_tools)}), run the tests (`run_tests`), "
            f"read a different part of a file or a different file, search for something else, or call `done`. "
            f"Which one, and what to change, is your decision.")


class Recovery:
    def __init__(self, no_progress_calls: int = NO_PROGRESS_CALLS, recovery_refusals: int = RECOVERY_REFUSALS,
                 recovery_window: int = RECOVERY_WINDOW, edit_tools: tuple[str, ...] = ("edit_file",)):
        self.n, self.k, self.window = no_progress_calls, recovery_refusals, recovery_window
        self.edit_tools = edit_tools
        self.seen: set[str] = set()
        self.calls = 0
        self.novel = 0                      # non-edit calls whose answer was new (novel-output share's numerator)
        self.counted = 0                    # non-edit calls (its denominator)
        self.streak = 0                     # calls in a row without progress
        self.refusals = 0                   # refusals in the current refusal episode
        self.refused_after_refusal = 0      # a refusal whose previous call was a refusal of the same call
        self.refusal_episodes: list[int] = []   # the length (refusals) of each finished refusal episode
        self._last_refused_key = None
        self.episode = None                 # the open no-progress episode
        self.episodes: list[dict] = []

    def observe(self, turn: int, tool: str, key: str, output: str, refused: bool, applied_edit: bool) -> str:
        """Account for one answered call; returns the note to append to its answer (empty: none)."""
        self.calls += 1
        digest = hashlib.sha256(output.encode("utf8", "replace")).hexdigest()
        new = not refused and digest not in self.seen
        self.seen.add(digest)
        if tool not in EDIT_TOOLS and tool != "done":
            self.counted += 1
            self.novel += new
        if refused:
            if self._last_refused_key == key:
                self.refused_after_refusal += 1
                self.refusals += 1
            else:
                self._close_refusals()
                self.refusals = 1
            self._last_refused_key = key
        else:
            self._close_refusals()
        progress = applied_edit or new
        if progress:
            self.streak = 0
            if self.episode is not None:
                ep = self.episode
                ep["end_turn"], ep["length"] = turn, turn - ep["start_turn"]
                if ep.get("note_turn") is not None:
                    ep["recovered"] = turn - ep["note_turn"] <= self.window
                self.episodes.append(ep)
                self.episode = None
            return ""
        self.streak += 1
        if self.episode is None and (self.streak >= self.n or self.refusals >= self.k):
            self.episode = {"start_turn": turn - self.streak + 1, "trigger": "refusals" if self.refusals >= self.k
                            else "no_progress", "note_turn": turn, "recovered": False}
            return note_text(self.streak, self.edit_tools)
        return ""

    def _close_refusals(self):
        if self.refusals:
            self.refusal_episodes.append(self.refusals)
        self.refusals, self._last_refused_key = 0, None

    def summary(self) -> dict:
        eps = list(self.episodes) + ([{**self.episode, "end_turn": None, "length": None, "recovered": False,
                                       "open_at_end": True}] if self.episode is not None else [])
        ref = self.refusal_episodes + ([self.refusals] if self.refusals else [])
        noted = [e for e in eps if e.get("note_turn") is not None]
        return {"calls": self.calls, "novel_output_share": round(self.novel / self.counted, 3) if self.counted else None,
                "no_progress_episodes": len(eps), "notes": len(noted),
                "recovered": sum(1 for e in noted if e.get("recovered")),
                "refusal_episodes": len(ref), "refusal_episode_lengths": ref,
                "refused_after_refusal": self.refused_after_refusal, "episodes": eps,
                "thresholds": {"no_progress_calls": self.n, "recovery_refusals": self.k, "recovery_window": self.window}}
