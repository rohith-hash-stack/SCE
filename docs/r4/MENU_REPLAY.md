# PRISM_GW_M: the 3-tool menu and output upgrades, verified offline

The four task-agnostic upgrades from `OUTPUT_AUDIT.md` and `TOOL_MENU_AUDIT.md` are implemented in a **new arm,
`PRISM_GW_M`**:
- the 3-tool menu;
- whole-statement references with text mentions;
- a slim `change_context` with a single live worklist;
- the eval-hygiene changes.

The comparison stays clean:
- **BASELINE_LSP and PRISM_GW_C are unchanged.** Their tool lists and prompts are pinned by `tests/test_prism_menu.py`
  and the existing tests.
- **The shared harness is untouched** (6-output compaction, double tool listing). The only harness addition is a hook
  that appends the gateway's live worklist to the newest message. It runs only when the arm's gateway has the
  `live_worklist` switch on.

## 1. What changed

| Upgrade | Where | What the model now sees |
|---|---|---|
| **1. 3-tool menu** | `loop.py` (`PRISM_MENU_DOC`, `MENU_PARAM_SCHEMAS`) | `prism_change_context`, `prism_find_references`, `prism_read_code`, each described as "Use when / Returns / Do NOT use", with every parameter described and an example (see the table after this one) |
| **2. Editable references** | `tools.py` `_menu_find_references`, `prism/gateway/snippet.py` | Each place as its whole current statement in `read_file`'s numbered format. Long statements show their first line plus the lines around the place. When the text repeats in the file, a hint says "occurs n times; it is occurrence k" (counted exactly as `edit_file` counts). "Possible" (name-only) calls are listed apart. |
| **2. Text mentions + bug fix** | `prism/gateway/text_mentions.py` | The false "Not references: … belong to other objects" line is gone (see the tier table below). |
| **3. Slim `change_context`** | `tools.py` `_menu_change_context` | Contract first: header, then the exact return/raise/yield lines with their conditions. Then the code, the names it needs from its module, one line per caller and other use, and impact counts by distance. **Removed:** repository overview, group summary, style conventions, sibling code, callers' bodies. |
| **3. Live worklist** | `prism/gateway/gateway.py` (`live_worklist`, `status()`), `loop.py` tail | An applied edit gets one line ("N place(s) left (live worklist at the end of the prompt)"). The list itself is rebuilt every turn at the end of the newest message, so it is never re-sent from history and never compacted away: the first 6 places as statements, the rest one line each with indentation and an exact hint. The R2 disclaimer is printed once. |
| **4. Eval hygiene** | `r4/text_places.py`, `breadth/make_tasks_v4.py` → `tasks_v4.json`, `runner.score`, `main_v3/report_tables.py`, `TASK_FLAGS.md` | See §4 |

The menu folds the old tools in like this:
- `prism_digest`, `prism_blast_radius` and `prism_new_function_context` go into `change_context`;
- `prism_search`'s labelling goes into `find_references`' text mentions;
- `prism_ask` and `prism_read` are dropped; `read_file` (shared) covers raw ranges.

The text mentions come in four tiers:

| Tier | What it covers | How it is shown |
|---|---|---|
| T1 | `.pyi` stubs of the target's own module (matched by module, not by name) | Listed |
| T2 | Imports of the target from its package inside templates, strings or docs, plus that file's other uses | Listed |
| T3 | Qualified names in docs, docstrings and comments | First 12 listed |
| T4 | Bare words | Counted only |
| Python code lines that use the name but do not resolve | | Counted, with no claim about them |

All of it is labelled "not resolved by the code graph", after the AST references.

## 2. Offline replay check: method

`docs/r4/output_audit/replay_menu.py` replays every one of the 90 logged PRISM_GW_C runs twice through the harness's
own `run_task` (study flags, harness version 3), using a scripted model that returns the recorded replies:
- **PRISM_GW_C:** the recorded calls, unchanged.
- **PRISM_GW_M:** each recorded call mapped onto the menu (`prism_read` → `read_file`, `prism_search` → `grep`,
  `prism_digest` / `prism_blast_radius` → `prism_change_context`).

The agent's actions are therefore held fixed and only PRISM's outputs change. This measures cost and content, not
behaviour: whether the model picks the structural tools and re-reads less needs model runs.

Two parts are not rebuilt offline:
- the test environment: `run_tests` returns the recorded answer's head, and the done gate its recorded verdict, the
  same in both arms;
- the loop breaker's extra samples: the logged figure is added back to both arms.

Each prompt is measured as the model received it: `mistral_raw.render` with the arm's tool schemas, counted with the
harness tokenizer, then scaled to the server's count by PRISM_GW_C's ratio of logged to replayed tokens (1.025).

**Fidelity:**
- all 180 replays ran every logged turn (90/90 runs in each arm, 0 errors);
- 2,042 of the 2,073 PRISM_GW_C prompts compared are byte-identical to the Kaggle log, up to each run's first
  `run_tests` or done-gate answer, where the replay substitutes recorded answers.

## 3. Results (`reports/r4/menu_replay/menu_report.json`)

| Per turn, 90 runs, 2,609 turns | Logged BASELINE_LSP | PRISM_GW_C (replayed) | **PRISM_GW_M** |
|---|---|---|---|
| **Tokens per turn** (server scale, loop-breaker samples included) | **5,651** | **8,555** | **6,998 (−18%)** |
| Tokens per turn without loop-breaker samples | – | 7,891 | 6,334 |
| Fixed prompt: system + tool definitions + task (turn 1) | – | 1,951 | **1,464** |
| Gateway text re-sent from history | – | 1,678 | **227** (one-line notes) |
| Live worklist (rebuilt, not accumulated) | – | – | 246 |
| Worklist copies in one prompt (mean) | – | 6.34 | **0.8** (one-line counts, no lists) |
| `prism_change_context`: mean size | – | 2,669 | **1,235** |
| `prism_change_context`: **cut at 4,000 tokens** | – | **6 of 50** | **0 of 53** |
| Any tool output cut | – | 8 | **0** |

Two figures from the table:
- The PRISM tool definitions cost 670 tokens per turn (text plus schema), against 1,278 before.
- **Per run**, with the same 29.0 turns, PRISM_GW_M uses about **203K tokens**, against PRISM_GW_C's 248K and
  BASELINE_LSP's 211K (37.3 turns). In the same runs, PRISM's per-turn overhead now costs less than the turns it
  saves.

By family, tokens per turn (server scale, loop breaker included):

| Family | PRISM_GW_C | PRISM_GW_M | `change_context` cut (C → M) |
|---|---|---|---|
| Rename | 9,835 | **7,297** (−26%) | 3 → 0 |
| Signature | 8,135 | **6,283** (−23%) | 3 → 0 |
| Move | 6,393 | **5,847** (−9%) | – |
| Delete | 8,685 | **7,852** (−10%) | 0 → 0 |

Delete gains least because its cost is re-reading, which the replay holds fixed. That part can only change if the
model stops re-reading.

### p3-hidden-07: what `prism_find_references` now shows (all 3 seeds, 1,995 tokens, not cut)

```
Text mentions of `Rule` - not resolved by the code graph; check each before you finish:
Code inside templates, strings or docs that imports it from `scrapy` (7): this code breaks if the name changes:
  docs/topics/spiders.rst:561 [docs]: from scrapy.spiders import CrawlSpider, Rule
  scrapy/templates/spiders/crawl.tmpl:3 [template]: from scrapy.spiders import CrawlSpider, Rule
  scrapy/templates/spiders/crawl.tmpl:11 [template]: rules = (Rule(LinkExtractor(allow=r"Items/"), callback="parse_item", follow=True),)
  tests/test_command_parse.py:31 [python string]: from scrapy.spiders import CrawlSpider, Rule
  tests/test_command_parse.py:164 [python string]: Rule(LinkExtractor(allow=r'/html'), callback='parse_item', follow=True),
  tests/test_command_parse.py:165 [python string]: Rule(LinkExtractor(allow=r'/text'), follow=True),
  tests/test_command_parse.py:184 [python string]: Rule(LinkExtractor(allow=r'/html'), callback='parse_item', follow=True),
Qualified mentions in docs, docstrings or comments (9 in 3 file(s)); the first 9:
  docs/news.rst:3834 [docs]: :class:`~scrapy.spiders.Rule` will no longer be ignored.
  … (8 more)
Bare word `Rule`: 16 more mention(s) (docs 16); not checked, may be other things.
```

These are the exact places behind the 29 broken repo tests and the broken `genspider` template. The old "Not
references: 5 other use(s) … belong to other objects" line is gone in all 3 seeds.

Other samples are in `reports/r4/menu_replay/samples/`:
- the new `change_context` for bd-delete-08: the `orig_argv` return line is now line 2 of the output, under "Exits";
- bd-signature-05's live worklist: line 447 reads "occurrence 2 of 4", where the logged run failed 12 edits;
- the one-line edit note.

## 4. Evaluation hygiene

1. **p3-hidden-07 is fixed in `tasks_v4.json`** (built by `make_tasks_v4.py`; the frozen `tasks.json` and the V3 plan's
   SHA are untouched):
   - the 29 tests of `tests/test_command_parse.py` that passed at every quality START are scored (`pass_to_pass`,
     `tests_run`);
   - the template and string places are required `text_places`, checked by `runner.score`;
   - their files are added to `gold_files`.

   It is flagged in `TASK_FLAGS.md`.
2. **"Solved and clean"** means solved, with no repo test broken: no A2 regression and no test file that fails to run.
   Expected removals of a deleted target's own tests do not count. It is now in `report_tables.py`. On V3:

   | Arm | Solved and clean |
   |---|---|
   | BASELINE_LSP | **68 / 90** (72 solved) |
   | PRISM_GW_C | **73 / 90** (77 solved) |

   p3-hidden-07 is 0 of 3 for PRISM_GW_C by this measure.
3. **Out-of-scope files by kind** (docs, stub, template, test, code, other), per run on V3:

   | Kind | BASELINE_LSP | PRISM_GW_C |
   |---|---|---|
   | Docs | 0.54 | 0.01 |
   | Test | 0.24 | 0.00 |
   | Code | 0.07 | 0.01 |
   | Stub | 0.04 | 0.00 |
   | Template | 0.03 | 0.00 |

   Most of BASELINE's "out of scope" edits are docs.
4. **The docs prompt and the answer key now follow one rule** in all 16 rename and move tasks:
   - Each prompt now says: *"Uses inside templates, `.pyi` stubs and code inside strings count as uses and must be
     updated too; updating documentation is optional."*
   - Code that runs outside the code graph (T1 stubs; T2 in templates, other non-docs files and non-docstring
     strings) is required and scored.
   - Documentation (docs files, docstrings, comments) is optional: never required, and not counted out of scope.

   Applied to the current tasks, the rule makes **only p3-hidden-07** require text places. The other text hits are
   documentation, including the docstring examples in p3-hidden-08 and -14. This matches the V3 evidence: p3-hidden-07
   was the only task where text uses broke tests.

## 5. Tests

- `tests/test_prism_menu.py` (13 tests):
  - snippets and the exact occurrence count;
  - the tiers on a small repository (module-matched stub, template, string code, docstring, docs, bare words);
  - the text-places rule and check;
  - the live worklist (shown once engaged, one line per edit, disclaimer once);
  - the default gateway unchanged;
  - the menu's descriptions and parameters;
  - the other arms unchanged;
  - the runner's switches.
- `tests/test_prism_history.py`: the PRISM arms that get the deletion snapshot now include PRISM_GW_M.

## 6. Next step (needs approval)

The replay shows the cost and content side. Whether the 24B model:
- now uses the structural tools,
- stops re-reading, and
- updates text places

can only be shown with model runs. The next step is a Kaggle study of PRISM_GW_M against BASELINE_LSP, with "solved and clean"
pre-registered beside "solved".

Which tasks file to use is a choice:
- **`tasks_v4.json`:** its prompts changed for rename and move tasks, so BASELINE_LSP has to be re-run on it too.
- **The frozen `tasks.json`:** this reuses the existing V3 BASELINE_LSP runs, and scores p3-hidden-07 with
  "solved and clean".
