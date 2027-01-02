"""The finish signal (Track B, branch `track-b/post-sweep-fixes`; NO_ANCHOR_DESIGN.md §16.28). Off by default: the
loop uses it only when `AgentRun.finish_signal` is set, so the pinned arms are unchanged.

Why: 37 PRISM_GW_U runs ended at the 60-turn cap with every tracked place done (13 passing every hidden test), and 11
BASE_IDE turn-cap runs passed both the hidden tests and the structural check: finished work, never submitted.

Two triggers, one message shape. Each fires at most once per "settled" state (re-armed by a later applied edit), at
most `MAX_NUDGES` times a run, never after a `done`:

- **`SettleTrigger` (neutral; the one to use in both arms of an A/B).** After at least one applied edit of a non-scratch
  file, `k` consecutive turns (default 5) with no applied edit. It reads only the loop's own record of tool calls
  (which tool, whether an edit applied), the same in every arm, and no task or PRISM state, so it is fair to BASE_IDE.
- **`PlacesZeroTrigger` (PRISM's; part of the PRISM treatment).** A committed gateway target exists and every one has
  0 pending places, after an applied edit. It reads `UGateway.targets`, which only PRISM arms have. Comparing arms with
  it on PRISM only measures PRISM-with-nudge against BASE-without; for an unbiased A/B give BASE `SettleTrigger` (or
  give both arms `SettleTrigger` only).

The message never claims the change is correct; it asks the agent to check and decide:
    "Note: <why>. If your change is complete, run the tests and then call `done`; if not, continue."

**How it reaches the prompt** (`harness/experiments/r3` is frozen, so the loop is not changed): through the gateway
interface the loop already calls every turn (`after` after each call; `status()` appended to the newest message).
- PRISM_GW_U: `UGateway(finish_signal="settle" | "places")`.
- BASE_IDE: `NeutralFinishGateway("settle")`, a gateway with no PRISM state that never blocks and only carries the
  note (`phase_b.run(finish_signal=...)` builds either). Side effect of giving BASE a gateway object at all: the loop
  strips a `confirm` argument from tool calls when any gateway is set (`r3/loop.py` around line 1035); BASE's tools do
  not take one, so a model that sends it gets the call run instead of an argument error.
"""
from __future__ import annotations

from harness.experiments.r4.noanchor.arms import is_scratch

MAX_NUDGES = 2
EDIT_TOOLS = ("edit_file", "edit_lines")


def _applied(tool: str, args: dict, output: str) -> bool:
    return (tool in EDIT_TOOLS and str(output).startswith(("edited", "created"))
            and not is_scratch(str((args or {}).get("path", ""))))


def message(why: str) -> str:
    return f"Note: {why}. If your change is complete, run the tests and then call `done`; if not, continue."


class _Base:
    def __init__(self):
        self.edits = 0
        self.last_edit: int | None = None
        self.done_after_edit = False
        self.armed = False                      # a settled state not yet announced
        self.fired: list[int] = []

    def observe(self, turn: int, tool: str | None, args: dict | None, output: str) -> None:
        if tool is None:
            return
        if _applied(tool, args or {}, output):
            self.edits += 1
            self.last_edit = turn
            self.done_after_edit = False
            self.armed = True
        elif tool == "done":
            self.done_after_edit = True

    def _ready(self, turn: int) -> str | None:
        raise NotImplementedError

    def tail(self, turn: int) -> str:
        """The note to append to the prompt of turn `turn` (the next one), or ""."""
        if not self.armed or self.done_after_edit or len(self.fired) >= MAX_NUDGES:
            return ""
        why = self._ready(turn)
        if why is None:
            return ""
        self.armed = False
        self.fired.append(turn)
        return message(why)


def make(kind: str, gateway=None) -> _Base:
    if kind == "settle":
        return SettleTrigger()
    if kind == "places":
        if gateway is None:
            raise ValueError("the places-zero trigger needs PRISM's gateway")
        return PlacesZeroTrigger(gateway)
    raise ValueError(f"unknown finish signal {kind!r}")


class SettleTrigger(_Base):
    def __init__(self, k: int = 5):
        super().__init__()
        self.k = k

    def _ready(self, turn: int) -> str | None:
        if self.edits and self.last_edit is not None and turn - 1 - self.last_edit >= self.k:
            return f"you have not changed any file in the last {self.k} turns"
        return None


class PlacesZeroTrigger(_Base):
    def __init__(self, gateway):
        super().__init__()
        self.gateway = gateway

    def _ready(self, turn: int) -> str | None:
        targets = getattr(self.gateway, "targets", None) or []
        if targets and all(len(t["gw"].pending()) == 0 for t in targets):
            return "every place PRISM tracks for your change is done"
        return None


class NeutralFinishGateway:
    """The loop's gateway interface with nothing but the finish signal (BASE_IDE's side of an A/B; module doc)."""

    live_worklist = True                        # the loop calls `status()` every turn only when this is set
    compact_references = False
    loop_fixes = False

    def __init__(self, kind: str = "settle"):
        if kind != "settle":
            raise ValueError("BASE_IDE has no PRISM state: only the settle trigger is available")
        self.trigger = make(kind)
        self._turn = 0

    def before(self, turn, tool, args):
        from prism.gateway.gateway import Decision
        self._turn = turn
        return Decision(False)

    def after(self, turn, tool, args, output, blocked=False) -> str:
        self.trigger.observe(turn, None if blocked else tool, args, output)
        return ""

    def status(self) -> str:
        return self.trigger.tail(self._turn + 1)

    def new_interventions(self) -> list:
        return []

    def note_text_mentions(self, items) -> None:
        return None

    def compact_reference_outputs(self, history):
        return history

    def after_rejection(self, turn, verdict) -> str:
        return ""

    def finish(self) -> dict:
        return {"finish_signal": {"kind": "settle", "fired": list(self.trigger.fired)}}
