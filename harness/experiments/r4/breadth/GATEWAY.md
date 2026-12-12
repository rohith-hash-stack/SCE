# PRISM's gateway on every family of the breadth study (2026-11-28)

**Status:** implemented and tested; validated on all 32 tasks, 160 of 160 dry runs passing (section 5). Approved by
the user to proceed: "Extend and validate the gateway, correct and revalidate the six prompts, then present the updated
task list and experiment details for review before the pilot and freeze." Frozen with the main study, 2026-11-30
(`AMENDMENTS.md`, the breadth study's section).

## 1. Why

The breadth study's admission (`TASKS.md`, finding 1) showed that PRISM's gateway tracked places on rename tasks only.
On signature, move and delete tasks it made the syntax check alone ("not a rename task: only the syntax check
applies"). So on 24 of the 32 tasks, the PRISM arm had no worklist, no stall notes and no `done` block. Without this
change, the study could not measure "PRISM's tools and its gateway".

## 2. What changed

**`prism.gateway.Gateway(..., families=True)`,** or `enable_families(prompt)` after construction. The harness flag is
`--gateway-families` (`r3/runner.py`, `r3/pilot_run.py`, `r4/phase2_dryrun.py`).

**Off by default:**
- POC 2's and Phase 3b's gateway is unchanged; their tests pass as before (`tests/test_prism_gateway.py`,
  `tests/test_phase3b.py`).
- The runner's Phase 3b construction lines are kept verbatim, and the switch is applied after them.

**What each family tracks:**

| Family | Recognised by | A place | Pending while | Look-alikes |
|---|---|---|---|---|
| rename | "Rename ..." | unchanged | unchanged | unchanged |
| delete | "Remove ..." | each line PRISM lists as a use of the target (`prism_find_references`' rows, the definition included; name-only matches excluded). For a module-level target, only those that resolve to it at the start (below) | a module-level target: the line still resolves to the target, or the file does not parse. A method: the line still holds the name more often than its look-alike uses (the word rule) | counted, **never protected**: a delete often rewrites the code around its target |
| signature | "Make the parameter `P` of ... keyword-only" | the definition; each call site PRISM resolves to the target (name-only matches excluded) that passes `P` positionally at the start | the definition still takes `P` positionally; a call to the name on that line still passes more positional arguments than come before `P` (no `*args`) | none: the edit keeps the name |
| move | "Move the function `N` from `OLD` ... into a new module `NEW`" | the definition in `OLD`; each `from OLD import N` and `OLD.N` through `import OLD`, in any file with the word `N`; `N` defined in `NEW` | `OLD` still defines `N` at its top level; the line still imports `N` from `OLD`; `NEW` does not define `N` yet | none |

**Shared with the rename gateway, unchanged:** the interventions (`suggest_tool`, `search_augment`, `wrong_target`,
`worklist`, `stall`, `block_syntax`, `block_done`, `block_lookalike`), their outcomes, the `"confirm": true` override,
and `finish`.

**How the checks work:**
- Signature and move places are checked by parsing the file (`ast`), never by the name's text.
- **Delete, a module-level target** (`_start_delete`, `_target_ref_lines`): a line is a use when it resolves to the
  target:
  - the bare name in the target's own module, or its `def`;
  - a name bound to the target by an import (`from M import name`, `... as alias`), now or at the start: removing an
    import does not hide a use left behind;
  - `alias.name` through an import of the module;
  - an import line of the name;
  - a string with `"M.name"` (as in `mock.patch`), or `"name"` in its own module.

  `M` is the target's module, plus one level of re-export from a package's `__init__.py`. So `x.isoformat()`, or another
  module's `isoformat`, is not a use of `marshmallow.utils.isoformat` (bd-delete-10).
- **Delete, a method:** the word rule, as for a rename: `obj.name` cannot be resolved without types.
- **Start places:** the pending places when the gateway starts, recorded in `finish()` as `start_places` (families on).
- The helpers mirror the derived tasks' static check (`r4/derived_checks.py`: `positional_calls`, `old_imports`).
  They are not imported from it: the gateway has no harness code.

**What the model is told:** the worklist and the `done` block say what is pending in each family's terms. For example:
- signature: "3 of 5 place(s) still take or pass `name` positionally for `arrow.locales.get_locale`";
- move: "... still define or import `raise_error` from `src/cattrs/fns.py`, or the new module
  `src/cattrs/fns_raise_error.py` does not define it yet".

**The exact-text note** (arm C, Phase 3b) is a rename's alone: it knows only how to rename a line. On other families,
PRISM_GW_C is PRISM_GW with families on.

## 3. Unit tests

`tests/test_gateway_families.py`, 15 tests:
- the switch off is as before;
- `enable_families` equals the constructor switch, start places included, in every family;
- a rename is unchanged by the switch;
- per family: the start state, the worklist count, the `done` block and its release;
- a look-alike edit on a delete is counted, not blocked;
- a delete's use that keeps the word for another object (`Store().load`) is done; a `mock.patch` string is a use;
- a method's delete keeps the word rule;
- a method's `self` skipped;
- name-only matches ignored;
- a call moved by an edit followed;
- relative imports;
- the syntax block and overrides in every family;
- no exact-text note outside renames.

Run with `test_prism_gateway.py`, `test_phase3b.py`, `test_poc2_report.py` and `test_edit_fix.py`: 78 passed.

## 4. Validation on the 32 tasks

Each task through the real runner (`phase2_dryrun --guards --edit-fix --empty-every-arm --all-families
--gateway-families --partial`), in BASELINE_LSP and PRISM_GW_C, with three scripts:

| Script | Must |
|---|---|
| **gold:** the answer key, through `edit_file` | resolve, with no gateway block of a gold edit (`prevented_edits` 0) and no `done` block (`prevented_tool_calls` 0): the gateway's places all done when the gold change is |
| **empty:** `done` at once | not resolve: stuck at the done gate (baseline) or blocked by the gateway (PRISM) |
| **partial** (PRISM only): the answer key in the first half of its files (sorted), then `done` | `done` blocked exactly when one of the gateway's start places is in a file the script did not finish, and no listed place in a file it finished: no false pending place |

**The partial check, restated** (before any model run). It first said "be blocked". On bd-signature-03, bd-delete-03 and
-07 every start place is in a file the script finishes, so nothing is left to block, and an unblocked `done` is right.

## 5. Results (`admission/dry_runs.json`)

**160 of 160 runs pass** (32 tasks × gold and empty in both arms, plus partial in PRISM_GW_C), on the final code:

| Family | Gold: resolved, 0 edits and 0 `done` blocked | Empty: not resolved | Partial: check passes | Start places per task |
|---|---|---|---|---|
| rename | 8 / 8 | 8 / 8 | 8 / 8 | 19–25 |
| signature | 8 / 8 | 8 / 8 | 8 / 8 | 1–25 |
| move | 8 / 8 | 8 / 8 | 8 / 8 | 3–9 |
| delete | 8 / 8 | 8 / 8 | 8 / 8 | 1–8 |

**What was found and fixed on the way** (each a fix to the gateway or the task list, decided from the answer key's
replay, never from a model's run):

| Found | Fix |
|---|---|
| bd-delete-02: the developer hoisted the method into a base class; 3 answer-key edits blocked as look-alikes, uses left pending | **the task is excluded** (`TASKS.md`, departure 5): the change binds the name again, so it is not a delete |
| bd-delete-03, -05, -09: look-alike blocks on correct edits | a delete's look-alikes are counted, never protected |
| bd-delete-09 (a spare): the function replaced by an import alias of the same name | excluded by the same rule, widened to imports |
| bd-delete-10: `utils.isoformat(x)` became `x.isoformat()`; the word rule left it pending | name resolution for module-level targets |
| the partial check on 3 tasks (above) | restated |
| the renames' `start_places` empty: the runner switches families on after building Phase 3b's gateway, and a rename returned early | recorded on that path too (reporting only) |

**Coverage, for the report** (the gateway tracks fewer places than the static check on some tasks; it never blocks a
correct change):
- bd-signature-03 (`Arrow.astimezone`): 1 place, the definition. The static check also counts 4 calls, which PRISM
  matches by name only, so the gateway skips them.
- Look-alikes changed by the answer key, at the end: bd-delete-03 5, -05 5, -07 1, -10 3; 0 on every other task.

**The reference replay's turns:** most take 9–31; bd-delete-01 48 (PRISM_GW_C 45), bd-delete-05 39 (36), of 60.
