"""Harness versions: which shared-harness behaviours a run uses (R1-R7 roadmap, `docs/R1_R7_IMPLEMENTATION.md`).

**Version 1** is the harness of the frozen breadth study (verdict INCONCLUSIVE; it ran at commit `394b44f3` with the
flags its `environment.jsonl` records). Every switch below is off in version 1, so a version-1 run in this tree behaves
exactly as before. **Version 2** turns on the shared-harness changes of the R1-R7 roadmap, identically in every arm:

| switch | roadmap | what changes |
|---|---|---|
| `refusal_consistency` | R1 | a refused repeat never points to an answer the prompt no longer holds (`feedback.Repeats`, `compaction.compact(pinned=...)`) |
| `recovery_note` | R1 | after a no-progress episode, one neutral note names the kinds of action available (`feedback.Recovery`) |
| `timeout_feedback` | R4 | a test run that times out keeps stderr, names the test that was running, and shows its stack (`pybuild`) |
| `binding_check` | R3 | the done gate compares the free-name bindings of moved or changed functions with the start (`r4/binding_check.py`) |
| `edit_feedback` | R5 | a refused edit says why (not found / ambiguous / not contiguous / stale / bad occurrence) and where it first differs |
| `line_edit` | R5 | the `edit_lines` tool: replace lines a-b given their expected current text (agent-initiated only) |
| `no_git_history` | fairness | BASELINE_LSP's read-only `run_shell` can no longer read repository history (`git log/show/...`) |

PRISM-specific changes are not harness switches: R2's uncertainty wording is the gateway's `uncertainty=True`, which
the runner sets for the gateway arms in version 2 only; R7 is a change to PRISM's graph itself (versioned by the index
cache schema, `prism.runtime.index_cache._SCHEMA_VERSION`). Results from version 2 are not equivalent to the breadth
study's and must not be pooled with them.

**Version 3** = version 2 plus the shared loop breaker (`r3/loop_breaker.py`, `docs/r4/V3_LOOP_BREAKER_SPEC.md`):

| switch | what changes |
|---|---|
| `loop_resample` | Step 1: a call made a 4th time with nothing it depends on changed is not executed; the model is sampled again (new seed, temperatures 0.7/0.85/1.0) until a different call; refused repeat pairs are pruned from the history |
| `loop_mask` | Step 2 (off in `V3`, `--loop-mask on`): if Step 1 fails, one more sample with the stuck call's tool class hidden from the tool schema |
| `loop_broken` | revision 2: the 2nd identical unparsable reply, or the 3rd unparsable reply in a row, is not appended; Step 1 samples again (its own cap of 15); if that fails, V2's parse-error path runs and repeated unparsable pairs are pruned from the history. No Step 2 |

Version 3 also turns R5's `edit_lines` off (`line_edit=False`; spec revision 3). `--line-edit on|off` overrides
either version 2 or 3 (Stage B runs V2 with it off too). No agent-visible text is added. Version 3 runs are not pooled
with version 1 or 2 runs.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace

#: R1: consecutive calls without new information that make a no-progress episode. 6 = compaction's `KEEP_RECENT`:
#: after six calls that added nothing, every output the agent still sees in full predates the episode. In the breadth
#: study, unresolved runs' non-edit calls returned something new 52-59% of the time against 77-79% in resolved runs
#: (PRISM_R1_R7_INVESTIGATION.md, section 3.1), so six in a row is well outside an investigating run's normal pattern.
NO_PROGRESS_CALLS = 6
#: R1: a refusal episode reaching this many refusals also triggers the note (the third identical call is the first
#: refusal; the second refusal is the fourth identical call in a row).
RECOVERY_REFUSALS = 2
#: R1: the calls after a note within which any progress counts as a recovery (the gateway's own `WINDOW` is 3; one
#: more call allows a read before the edit).
RECOVERY_WINDOW = 4


#: V3 (spec section 3.4): a call is intercepted when this many identical calls already ran with nothing they depend on
#: changed, i.e. the 4th identical attempt (V2 itself refuses the 3rd)
LOOP_THRESHOLD = 3
#: V3 Step 1: one temperature per re-sampling attempt (the run's own setting is 0.2, `loop.TEMPERATURE`)
RESAMPLE_TEMPERATURES = (0.7, 0.85, 1.0)
#: V3 Step 2: the masked sample
MASK_TEMPERATURE = 0.7
MASK_SAMPLES = 1
#: V3 per-run caps; past them the run behaves as version 2 (pruning stays on)
RESAMPLE_RUN_CAP = 30
MASK_RUN_CAP = 10
#: V3 revision 2 (spec 3.5): an unparsable reply is intercepted when this many identical (whitespace-normalised)
#: unparsable replies came before it in the run (1: the 2nd identical one) ...
BROKEN_REPEAT_THRESHOLD = 1
#: ... or when this many turns in a row before it were unparsable replies (2: the 3rd in a row)
BROKEN_STREAK_THRESHOLD = 2
#: re-samples for unparsable-reply triggers, counted apart from RESAMPLE_RUN_CAP
BROKEN_RESAMPLE_RUN_CAP = 15
V3_FIELDS = ("loop_resample", "loop_mask", "loop_threshold", "resample_temperatures", "mask_temperature",
             "mask_samples", "resample_run_cap", "mask_run_cap", "loop_broken", "broken_repeat_threshold",
             "broken_streak_threshold", "broken_resample_run_cap")


@dataclass(frozen=True)
class HarnessConfig:
    version: int = 1
    refusal_consistency: bool = False
    recovery_note: bool = False
    timeout_feedback: bool = False
    binding_check: bool = False
    edit_feedback: bool = False
    line_edit: bool = False
    no_git_history: bool = False
    no_progress_calls: int = NO_PROGRESS_CALLS
    recovery_refusals: int = RECOVERY_REFUSALS
    recovery_window: int = RECOVERY_WINDOW
    # version 3 (the loop breaker); every field is inert while `loop_resample` is off
    loop_resample: bool = False
    loop_mask: bool = False
    loop_threshold: int = LOOP_THRESHOLD
    resample_temperatures: tuple = RESAMPLE_TEMPERATURES
    mask_temperature: float = MASK_TEMPERATURE
    mask_samples: int = MASK_SAMPLES
    resample_run_cap: int = RESAMPLE_RUN_CAP
    mask_run_cap: int = MASK_RUN_CAP
    # version 3, revision 2: repeated unparsable replies (spec 3.5)
    loop_broken: bool = False
    broken_repeat_threshold: int = BROKEN_REPEAT_THRESHOLD
    broken_streak_threshold: int = BROKEN_STREAK_THRESHOLD
    broken_resample_run_cap: int = BROKEN_RESAMPLE_RUN_CAP

    def __post_init__(self):
        if self.loop_mask and not self.loop_resample:
            raise ValueError("loop_mask (Step 2) requires loop_resample (Step 1)")
        if self.loop_broken and not self.loop_resample:
            raise ValueError("loop_broken requires loop_resample (it reuses Step 1's re-sampling)")
        if self.broken_repeat_threshold < 1 or self.broken_streak_threshold < 1:
            raise ValueError("broken-reply thresholds must be >= 1 (the first unparsable reply keeps V2's reminder)")
        if self.loop_threshold < 2:
            raise ValueError("loop_threshold must be >= 2 (the 3rd identical call is V2's first refusal)")
        if not self.resample_temperatures or self.mask_samples < 1:
            raise ValueError("at least one re-sampling temperature and one masked sample")

    def record(self) -> dict:
        d = asdict(self)
        if not self.loop_resample:                # versions 1 and 2: the record is exactly as before
            for k in V3_FIELDS:
                d.pop(k)
        else:
            d["resample_temperatures"] = list(self.resample_temperatures)
        return d


V1 = HarnessConfig()
V2 = HarnessConfig(version=2, refusal_consistency=True, recovery_note=True, timeout_feedback=True, binding_check=True,
                   edit_feedback=True, line_edit=True, no_git_history=True)
# V3's base drops R5's `edit_lines` (V2_RUN_REPORT.md addendum: 35 of the 43 BASELINE edits that left a file
# unparsable were `edit_lines`); R5's edit feedback for `edit_file` stays. V2's own defaults are unchanged.
V3 = replace(V2, version=3, loop_resample=True, loop_broken=True, line_edit=False)
VERSIONS = {1: V1, 2: V2, 3: V3}


def config(version: int) -> HarnessConfig:
    try:
        return VERSIONS[int(version)]
    except (KeyError, ValueError):
        raise ValueError(f"unknown harness version {version!r}; known: {sorted(VERSIONS)}") from None


def with_line_edit(cfg: HarnessConfig, on: bool | None) -> HarnessConfig:
    """R5's `edit_lines` tool forced on or off (`--line-edit`); None keeps the version's own setting. Versions 2 and 3
    only: version 1 (the frozen breadth harness) never had it. Stage B runs every arm, V2 included, with it off."""
    if on is None:
        return cfg
    if cfg.version < 2:
        raise ValueError("--line-edit needs --harness-version 2 or 3")
    return cfg if on == cfg.line_edit else replace(cfg, line_edit=on)


def with_loop_mask(cfg: HarnessConfig, on: bool) -> HarnessConfig:
    """Version 3 with Step 2 on or off (`--loop-mask`); refused for versions 1 and 2."""
    if not on:
        return cfg
    if not cfg.loop_resample:
        raise ValueError("--loop-mask on needs --harness-version 3")
    return replace(cfg, loop_mask=True)
