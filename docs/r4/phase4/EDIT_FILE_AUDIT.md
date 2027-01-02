# `edit_file` mismatch audit and the `edit_file_tolerant` switch (branch `track-b/edit-file-fix`)

0 GPU. Input: the 432 runs in `phase_b/sweep_v2_final/` at `01debb68`.

**Method.** Every `edit_file` call was replayed, in order, on the run's start tree (the `.py` files of the task's
start commit, from codeload), using the harness's own `SharedTools` with phase_b's flags. Each rejected call was then
classified against the exact file text at that moment.

**Fidelity.** On `.py` files, 5,071 of 5,085 calls reproduce their logged outcome (99.7 %). Non-`.py` files (docs)
are not in the start trees, so those calls are listed as unreplayable.

## The failed calls

| Bucket (one per failed call) | BASE_IDE | PRISM_GW_U |
|---|---|---|
| Loop refusal: the exact same call repeated, not executed | 240 | 214 |
| Gateway block, not executed | 0 | 45 |
| Wrong text, partial (best window 0.6–0.9 similar) | 171 | 84 |
| Wrong text, far (< 0.6) | 158 | 87 |
| Wrong text, near (≥ 0.9; a token or two differs) | 72 | 46 |
| Stale snippet (was in the file earlier in the run) | 76 | 34 |
| Several matches | 66 | 68 |
| Lines that exist but not together | 54 | 68 |
| Bad `occurrence` value | 13 | 46 |
| Whitespace inside a line | 17 | 5 |
| **Indentation, multi-line, one uniform shift** | **11** | **9** |
| Indentation, multi-line, not uniform | 12 | 6 |
| Whitespace-only, several places | 8 | 13 |
| Indentation, one line (`edit_fix`'s case) | 2 | 2 |
| Trailing newline only | 2 | 0 |
| Empty `old` on an existing file | 13 | 11 |
| Wrong path | 8 | 0 |
| Not reproduced in replay | 4 | 2 |
| Non-`.py` file, unreplayable | 119 | 35 |
| **Total failed calls** | **1,046** | **775** |

- **Executed calls.** BASE_IDE made 3,052 `edit_file` calls: 2,006 applied, 806 rejected by the tool, 240 refused as
  repeats. PRISM_GW_U made 3,106: 2,331 applied, 516 rejected, 214 refused, 45 blocked by its gateway.
- **No CRLF case** exists in either arm.

**Runs with 10+ failed edits** (BASE_IDE 37, PRISM_GW_U 24):

| | BASE_IDE | PRISM_GW_U |
|---|---|---|
| Resolved | 2 | 1 |
| Right target, unresolved (turn cap / `done` / budget) | 19 / 1 / 1 | 8 / 2 / 2 |
| Wrong target | 10 | 6 |
| No definition change recorded | 4 | 5 |
| Loop refusals among their failures | **229** | **186** |

- **Their dominant failure is repetition.** The same failing call is re-sent until the loop breaker refuses it. For
  example, `bd-move-03-na` BASE 911 had 42 refusals, as did `v2-move-01` BASE 913.
- **Why BASE_IDE fails about 1.5× as often** (806 vs 516 executed rejections):
  - more wrong text (401 vs 217) and more stale snippets (76 vs 34): its `old` is re-typed from memory;
  - more non-`.py` edits (119 vs 35).
- **PRISM_GW_U's `old` often comes from text it was shown whole.**
  - `prism_find_references` gives each place as "its whole statement as the file holds it now … copy the text after
    the tab as edit_file's `old`".
  - Its gateway added an exact-statement note to 60 of its 516 rejections.
  - Its extra failures are bad `occurrence` values (46 vs 13) and several-match errors, where it guessed a
    disambiguation.

**Examples:**
- **Uniform shift:** `bd-signature-01` PRISM 912, turn 34. A 3-line `old` in `tests/test_multipart.py` at the wrong
  depth. The error already showed the file's lines ("it matches once apart from whitespace (indentation), at line
  1555"), and the agent still mis-copied them.
- **Stale:** `bd-delete-03` PRISM 911, turn 28. It re-sent a block of `test_tool_manager.py` that an earlier edit had
  already changed (`[stale]`).
- **Near:** `bd-delete-01` BASE 913, turn 22. The first 34 lines of a 35-line `old` match; line 35 differs.
- **Several matches, then a bad `occurrence`:** `bd-delete-04` PRISM 911, turns 11 and 28.
  `validate.ContainsOnly([])([1])` occurs twice; after one was changed, `occurrence=2` no longer existed.

## The fix: only what the audit justifies

**The rule.** `TolerantTools` (`harness/experiments/r4/noanchor/tolerant_edit.py`) subclasses `SharedTools`, since
`r3` is frozen, and is enabled by `phase_b.run(edit_file_tolerant=True)` in every arm alike. It adds one rule: a
rejected multi-line `old` that matches exactly one whole-line window up to one constant indentation shift (trailing
whitespace ignored; spaces only; `new` shifted the same way; parse guard) is applied.

**Left out, on purpose:**
- **Wrong or near text, lines not together, several matches:** any rule would have to guess.
- **Bad `occurrence` values:** the agent's intent is unclear.
- **Non-uniform indentation.**
- **Better error messages:** the existing feedback already names the failure (`[stale]`, `[differs]` at the
  character, closest lines, match lines). The loss is in repetition, which the loop breaker already refuses.

**Offline check** (a faithful replay, with the rule tried on every rejected `.py` call that had a reconstructable
state: 600 BASE_IDE and 383 PRISM_GW_U):

| | BASE_IDE | PRISM_GW_U |
|---|---|---|
| The rule applies | 15 | 9 |
| …refused by the parse guard (deletions with an empty `new`; an exact match would have broken the file too) | 5 | 0 |
| **Recovered** | **10** | **9** |
| …the agent later landed the same lines itself | 9 | 7 |
| Ambiguous or wrong-spot edits | 0 (a unique whole-line window is required) | 0 |

- **Compatibility with `pre_edit_start`.** A tolerant edit cannot be simulated before it applies, so `UGateway` sees
  it only after the fact. With `pre_edit_start=True` the change is attributed correctly; a test covers a
  multi-line-header parameter removal applied by the rule.

**Verdict.** The switch is safe but small: 19 of about 1,320 executed rejections. The large losses (repeats and wrong
or stale text) are model behaviour that a deterministic matcher cannot fix safely.
