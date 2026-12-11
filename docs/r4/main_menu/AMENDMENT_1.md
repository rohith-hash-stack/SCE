# Menu study, amendment 1: the second pin, and wave 1 re-run (2026-12-10)

**Approved:** by the user, 2026-12-10. They chose Option 1 (fix, new pin, re-run wave 1) and gave the scope:
- "treat lightweight `file:line` pointers (instead of bulky code dumps) as an explicit hypothesis to test in Wave 1";
- "if the 24B model ignores the `file:line` pointers and fails to read the files, we will remove that approach
  afterward";
- "Go ahead with Option 1: implement these changes, cut the new pin, and update the Wave 1 cell so I can re-run
  Seed 901 on Kaggle."

## 1. Why

The first wave 1 (pin `b189a36a`; `reports/r4/menu_main_shard1..2`; checkpoint `reports/r4/menu_main_wave1/`)
found two PRISM bugs and one gap in the PRISM_GW_M arm:

| # | What | Evidence |
|---|---|---|
| 1 | `prism_read_code("path:line")` on the first line of a long definition returned all of it. | bd-delete-06 turn 16: `src/werkzeug/test.py:181`, a 593-line class, was cut at 4,000 tokens. |
| 2 | The text-mentions scanner missed code inside f-strings on Python 3.12+. Python 3.12+ tokenizes an f-string in pieces (`FSTRING_START` / `MIDDLE` / `END`), and the Kaggle harness runs on 3.12; the local tests and the replay ran on 3.11. | p3-hidden-07: the four `tests/test_command_parse.py` places were not shown. Rebuilt offline under 3.12, the answer matches the live log's `output_sha` exactly. |
| 3 | Text mentions were shown once, in the `prism_find_references` answer. | p3-hidden-07: the template lines were listed. The model never edited them and called `done` after the 22 code-graph places, when the worklist said "0 of 22 resolved place(s)". |

## 2. The changes (commit `727926d3`; trees `src` `5ec793ac…`, `harness` `4a2db9de…`)

1. **Outline pointers instead of code dumps (`prism_read_code`).**
   - **Applies to:** a definition longer than 80 lines (by `path:line` or by name), and a whole `.py` file longer than
     80 lines. 80 lines is `prism_change_context`'s method-list threshold.
   - **Returns an outline, not the code:**
     - the header and the docstring's first line;
     - each part with its `file:line` range: methods, properties, setters, nested classes, assignments, imports; for a
       function, its top-level statements;
     - at most 40 parts;
     - a line saying how to read a part: `read_file(path, start, end)` or `prism_read_code("path:LINE")`.
   - **Shorter definitions:** shown whole, as before.
   - **This is the hypothesis under test** (§4).
2. **f-strings on every Python.** `text_mentions` rebuilds each f-string (and 3.14's t-strings) as one string token.
   - Tests run the scanner under `python3.12` and `python3.13` on a fixture shaped like `test_command_parse.py`.
     They fail on the old code and pass on the new.
   - Checked on all 16 rename and move tasks: the tiers and required places are identical under 3.11 and 3.12, and
     match `tasks_v4.json` (only p3-hidden-07 has required places, 6).
3. **Text mentions in the live worklist.**
   - **What is listed:** tier 1–3 mentions from `prism_find_references` (stubs; code in templates or strings that
     imports the name; qualified mentions).
   - **Where:** their own worklist section, "Text mentions (not resolved by code graph — check before done)", up to
     12 lines.
   - **When:** for as long as the original line is unchanged in its file.
   - **Never:** counted as places, or used to block `done`. Bare-word counts (tier 4) are never listed.
   - **Edit notes:** the note after an edit says "N text mention(s) still to check" once no code-graph place is left.
4. **Pointer logging.**
   - Every turn record carries `prism_pointers`: the `file:line` pointers that answer gave (`outline` /
     `text_mention`).
   - `wave1_check.py` adds **pointer follow-through**: of the pointers given (including the worklist's text-mention
     section), how many the model then read, edited without reading first, or left untouched; per kind, per run and in
     total. A pointer counts as read when a later `read_file` overlaps its lines, or a later `prism_read_code` targets
     a line in it.

**Not changed:** BASELINE_LSP, the shared harness (compaction, tool listing), the task file, the seeds, the shards,
the analysis rule.

## 3. Offline check (the 30 first-pin PRISM_GW_M runs of seed 901, replayed with their own recorded replies)

- **Completeness:** 30/30 replayed to their last turn, with no errors.
- **Cut-offs:** 0 cut outputs. bd-delete-06's `prism_read_code` answer is now a 929-token outline with 40 pointers.
- **Tokens per turn:** 7,085 at the server's scale, against 6,986 logged (+1.4%). The live worklist averages 308
  tokens per turn.
- **p3-hidden-07:**
  - `prism_find_references` lists all 6 required places;
  - from the next turn on, the live worklist carries the 16 tier 1–3 mentions (12 shown), the 6 first after a docs
    line;
  - they stay there after the 22 code-graph places are done.
- **Pointers:** 158 logged, so the follow-through code works. The replayed replies are the first pin's, so this
  offline figure says nothing about the hypothesis.
- **Tests:** the menu tests pass, 19 of them, 6 new. The full test suite on this code: 3,840 passed, 62 skipped, 17 xfailed, 1 failed. The failure is `test_index_cache_consistency::test_cache_hit_rehydrates_every_def_node` (PRISM's index cache, untouched here; a known flaky test from before this work). Run alone, it is xfailed as marked.

## 4. The hypothesis and how wave 1 informs it

**Hypothesis:** given `file:line` pointers instead of code, the 24B model follows them: it reads the pointed lines
(or edits them) instead of ignoring them.

**Measure:** `wave1_check.py`'s `pointer_follow_through`, for PRISM_GW_M, seed 901:
- read share (`read_file` or `prism_read_code` on the pointed lines);
- followed share (read or edited);
- per kind (`outline`, `text_mention`, `worklist_text_mention`).

**The user decides after wave 1** whether to keep the pointer-only approach. If the model ignores the pointers, it is
removed before wave 2. That would be a further pin and amendment, and wave 1 would be re-run again if it changed.
Nothing about this decision enters the study's verdict.

## 5. Plan changes

- **Pin:** the commit that adds this file. Its `src` / `harness` trees are those of `727926d3`, checked by
  `make_plan.py`, `analysis.py` and the cell.
- **`plan.json` regenerated:** the same tasks, seeds, shards and blocks. Only `code_base` and `trees` change, so its
  sha changes.
- **Results:** `reports/r4/menu_main_p2_shard1..6/`. The first pin's `menu_main_shard1..2` are kept as a pilot and
  never enter the analysis. `analysis.py` reads only the `p2` folders.
- **Wave 1 checkpoint:**
  - `wave1_check.py --stage menu_main_p2` (the default);
  - check 3's reference becomes this amendment's 7,085 tokens per turn (±15%), with 0 cut outputs;
  - checks 1, 2 and 4 are unchanged;
  - pointer follow-through is added, descriptive.
- **Cell:** `kaggle/r4_menu_wave1_cell.py`, updated in place: the new pin, trees, plan sha and results folders.
  Shards 1 and 2 only, as before.

## 6. Wave 1 result and the user's decisions (2026-12-11)

**Wave 1 on this pin** (`reports/r4/menu_main_wave1/wave1_check.json`): all four checks passed.
- **Outline answers:** the model read or edited the outlined definition after 9 of 9 of them.
- **Required text mentions:** 6 of 6 edited (p3-hidden-07: 2 template lines, 4 string lines).
- **Cut outputs:** 0.
- **Tokens per turn:** 7,303.

**Decisions:** "1. Keep the `file:line` pointer approach as implemented. 2. Skip the optional 25-line signature tweak
so pin `4cf9279d` stays frozen and we don't need to re-run Wave 1. 3. Approve Wave 2: Generate and push the Wave 2
Kaggle cell restricted to Shards 3–6 (Seeds 902 and 903, 120 runs) on pin `4cf9279d`."

**Wave 2 cell:** `kaggle/r4_menu_wave2_cell.py`. It is the wave 1 cell, with only the accepted shards (3–6), its
comments and its final message changed.
- **Config:** wave 1's, kept byte-identical. That includes its `"wave": 1` field, because the analysis requires one
  config across all shards. Its sha `fe51e3fe…` is checked at start.
- **The wave a shard belongs to:** recorded in `plan.json`, and checked.
