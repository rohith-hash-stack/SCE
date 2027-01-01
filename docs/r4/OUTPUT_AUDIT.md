# PRISM output and awareness audit (read-only)

This audit covers the V3 main study: 180 runs, 90 per arm. It makes no harness or PRISM code changes. Its scripts read
logs and clones only.

| Script | Output | What it does |
|---|---|---|
| `docs/r4/output_audit/token_budget.py` | `reports/r4/output_audit/token_budget.json` | Every run's tokens, split by where they come from. |
| `docs/r4/output_audit/replay_outputs.py` | `reports/r4/output_audit/samples/` | Regenerates the exact prompts and outputs of a logged run through the harness's own `run_task`, using a scripted model that replays the recorded replies. |
| `docs/r4/output_audit/text_refs_scan.py` | `reports/r4/output_audit/text_refs_scan.json` | A prototype of the Priority 2 classifier, run on the 30 tasks' start commits. |

Replay fidelity: 3 runs (66 turns) were replayed. All 66 prompts and 66 outputs match the SHA-256 recorded on Kaggle.
The samples below are therefore exactly what the model read.

## 0. One correction to the framing

The ~8.6K "tokens per turn" figure is **not PRISM's output per turn**. It is the **average prompt size**. Every turn
re-sends the whole conversation: system prompt, tool definitions, task, every earlier reply, and every earlier tool
output that compaction kept.

| Per turn | BASELINE | PRISM |
|---|---|---|
| Tokens used (prompt + answer + loop-breaker resamples) | 5,651 | 8,555 (+51%) |
| *New* tool output added | 181 | 324 |

PRISM's tools are not verbose turn by turn. The cost comes from what is **kept and re-sent**. The fix is mostly in how
PRISM output persists in history, not only in how long each answer is.

## 1. Where the tokens go (Priority 1)

### 1.1 All 180 runs

Exact totals: for every run, the parts below add up to its logged `used_tokens` (0 mismatches). The split of history
between earlier outputs is an estimate, because the logs keep only 300 characters of each output. Each turn's measured
history is shared out over the earlier outputs in proportion to their size at that point, following compaction's
rules.

| Per turn (tokens) | BASELINE | PRISM | PRISM − BASELINE |
|---|---|---|---|
| Fixed: system prompt + tool definitions + task | 1,533 | 2,035 | **+502** |
| History: the model's own earlier replies | 1,353 | 1,524 | +171 |
| History: **gateway text** (worklists etc.) | 0 | **1,445** | **+1,445** |
| History: file reads (`read_file` / `prism_read`) | 753 | 1,137 | +384 |
| History: reference lists (`find_references`) | 33 | 542 | +509 |
| History: `prism_change_context` | – | 388 | +388 |
| History: `grep` | 698 | 53 | −645 |
| History: `edit_file` results (own text) | 309 | 146 | −163 |
| History: loop refusals, `run_tests`, other tools | 182 | 295 | +113 |
| Progress ledger | 258 | 237 | −21 |
| Loop-breaker resamples (V3) | 446 | 663 | +217 |
| Answers | 83 | 85 | +2 |
| **Total** | **5,651** | **8,555** | **+2,904** |

As shares of PRISM's tokens: fixed 23.8%, replies 17.8%, **gateway text 16.9%**, reads 13.3%, references 6.3%,
change_context 4.5%, loop breaker 7.8%.

Where the +2.9K per turn comes from:
1. **Gateway text: +1.45K (50%).**
2. Reference lists and `change_context`: +0.9K. Grep savings offset part of this.
3. Larger tool definitions: +0.5K. PRISM's system prompt is 167 tokens longer, and its 9 PRISM tool schemas add 420.
   Four schemas went almost unused across 2,609 turns:

   | Tool | Calls |
   |---|---|
   | `prism_ask` | 0 |
   | `prism_new_function_context` | 0 |
   | `prism_digest` | 1 |
   | `prism_blast_radius` | 2 |

   Together these four cost about 322 tokens on every turn.

By family (PRISM, tokens per turn, largest items):

| Family | Per turn | Top items |
|---|---|---|
| Rename | 9,875 (BASELINE 6,093) | **gateway 2,915**, fixed 2,077, replies 1,868, references 1,038 |
| Signature | 8,123 (BASELINE 4,999) | fixed 2,014, replies 1,903, gateway 1,165, change_context 661 |
| Move | 6,513 (BASELINE 4,472) | fixed 2,048, replies 1,285, gateway 764, loop breaker 524 |
| Delete | 8,586 (BASELINE 6,291) | **prism_read 2,488**, fixed 1,998, loop breaker 1,255, replies 996 |

In Delete runs the cost is re-reading, not gateway text (see §1.4).

### 1.2 Why gateway text dominates: the worklist is reprinted after every successful edit and never compacted

- **The worklist is reprinted after every applied edit:** 1,038 times in 90 runs, about 819 characters (~230 tokens)
  each.
- **Each new worklist differs from the previous one by a single line**: one place fewer. In 88 cases the pending list
  was identical to the one before.
- **Compaction never shortens `edit_file` outputs**, because edits count as "short outputs, kept". The worklist rides
  inside the edit output, so **every worklist stays in the prompt for the rest of the run**.

A real prompt shows the effect: bd-signature-05, seed 802, turn 31 (`samples/G_full_prompt_bd-signature-05_t31.json`).
- It is 12,990 tokens long.
- It contains **9 copies of the same 25-place list**: 7 worklists from applied edits and 2 stall messages that repeat
  it. That is 3,282 tokens of gateway text in all (25% of the prompt).
- The model is reading the same 12 lines nine times. The one copy that matters, the newest, is just one of the nine.

What the worklist is made of (30 worklists from the replays):

| Part | Share |
|---|---|
| Place lines | 77% |
| Header | 10% |
| Disclaimer, identical every time | 13% |

The disclaimer reads: *"PRISM has no unconfirmed references and no known limit for this target; its places are the
references it resolved, not a proof that nothing else uses it (dynamic uses are not covered)."*

### 1.3 Raw samples (exact, regenerated and SHA-verified)

All samples are in `reports/r4/output_audit/samples/`.

**Sample A: `prism_change_context`, p3-hidden-07, seed 801, turn 1 (1,872 tokens; abridged below where marked)**

Section sizes:

| Section | Tokens |
|---|---|
| §1 Codebase | 406 |
| §2 Group | 207 |
| §3 Anchor | 395 |
| §4 Who depends on it | 117 |
| §5 | 20 |
| §6 Style | **613** |
| §8 | 17 |
| Gateway | 68 |

```
# Change context: `scrapy.spiders.crawl.Rule`
scrapy/spiders/crawl.py, lines 63-95

## 1. Codebase
1793 functions in 23 directories; 0 registered entry points; languages: python 1793

Largest directories (functions, entry points):
- `scrapy/utils`: 344 functions
- `scrapy`: 334 functions
  … (10 more lines like these)
Strongest calls between directories:
- `scrapy` -> `scrapy/utils`: 101 calls
  … (11 more lines like these)

## 2. Group `scrapy/spiders`
52 functions, 6 classes in 4 files.
Called from other directories (its API): `scrapy.spiders.Spider.update_settings` (3), …
Depends on: `scrapy/utils` (15 calls), …
Used by: `scrapy` (5 calls), `scrapy/core` (2 calls), …

## 3. Anchor
```python
class Rule:
    def __init__( … 19 lines … )
    def _compile(self, spider: Spider) -> None: … 11 lines …
```
Digest (what its code does, line by line):
L64-82 defines nested method __init__
L84-95 defines nested method _compile

## 4. Who depends on it
No calls to it in the index; its other uses are listed below.

Other uses (not calls) - each place breaks if it is renamed, moved or removed:
- `scrapy.spiders` (module, scrapy/spiders/__init__.py:186, 193): imports it; lists it in `__all__`
- `scrapy.spiders.crawl.CrawlSpider` (scrapy/spiders/crawl.py:99, 100): uses it as a type annotation

## 5. What it depends on
No resolved callee raises, returns nothing or changes state.

## 6. Style to follow
Conventions in `scrapy/spiders`:
- errors are raised as `NotImplementedError` (3 of 6 raises here)
- `scrapy.http.request.Request` is a shared helper here: called by 4 of 52 functions
  … (5 more convention lines)
Sibling `scrapy.spiders.crawl.CrawlSpider.parse_with_rules` (scrapy/spiders/crawl.py:171; same file):
  … 19 lines of code …
Sibling `scrapy.spiders.crawl.Rule.__init__` (scrapy/spiders/crawl.py:64; same file):
  … the same 19 lines of `__init__` already printed in §3 …

## 8. Wider impact
0 transitive callers; by distance: 

PRISM gateway: `scrapy.spiders.crawl.Rule` is used at 22 place(s) in 4 file(s); 0 other line(s) use the name `Rule` for other objects. prism_find_references("scrapy.spiders.crawl.Rule") lists every one of its uses, each at its line.
```

For a rename, roughly 1,200 of the 1,872 tokens do not bear on the task:
- the repository overview (§1);
- the group summary (§2);
- style conventions and siblings (§6), one of which **repeats the anchor's own `__init__`**;
- an empty §8.

The one fact the rename needs, its 22 places, sits in the last line.

**Sample B: `prism_find_references`, p3-hidden-07, seed 801, turn 2 (926 tokens, exact; middle abridged)**

```
`scrapy.spiders.crawl.Rule` (class, scrapy/spiders/crawl.py:63): 21 reference(s) in 4 file(s) (instantiation 10, used in a call 5, import 3, type annotation 2, __all__ 1); 17 in test files
scrapy/spiders/__init__.py
  186:47 [import] in `<module>`: from scrapy.spiders.crawl import CrawlSpider, Rule
  193:6 [__all__] in `<module>`: "Rule",
scrapy/spiders/crawl.py
  63:7 [definition] in `scrapy.spiders.crawl`: class Rule:
  99:21 [type annotation] in `scrapy.spiders.crawl.CrawlSpider`: rules: Sequence[Rule] = ()
  100:18 [type annotation] in `scrapy.spiders.crawl.CrawlSpider`: _rules: list[Rule]
tests/spiders.py [test]
  21:47 [import] in `<module>`: from scrapy.spiders.crawl import CrawlSpider, Rule
  481:14 [used in a call] in `tests.spiders.CrawlSpiderWithParseMethod`: rules = (Rule(LinkExtractor(), callback="parse", follow=True),)
  … (4 more in tests/spiders.py)
tests/test_spider_crawl.py [test]
  13:41 [import] in `<module>`: from scrapy.spiders import CrawlSpider, Rule, Spider
  46:22 [instantiation] in `tests.test_spider_crawl.TestCrawlSpider._CrawlSpider`: rules = (Rule(),)
  … (9 more)
Not references: 5 other use(s) of the name `Rule` in 2 file(s) belong to other objects (not listed).
```

The list itself is clean and useful. **The last line is wrong and caused the miss.**
- The "5 other uses" are found by `_other_uses` (`harness/experiments/r3/tools.py:546`). It word-greps `*.py` files
  and labels every unlisted match "belongs to other objects" **without checking**.
- The matches include the spider source embedded as a string in `tests/test_command_parse.py`
  (`from scrapy.spiders import CrawlSpider, Rule`). That is the same class, and it is what broke 29 repo tests.
- The gateway's own line in Sample A says "0 other line(s) use the name `Rule` for other objects". **The two PRISM
  outputs contradict each other.**

**Sample C: edit result plus worklist, bd-signature-05, seed 802, turn 3 (427 tokens, exact)**

```
edited src/cattrs/_compat.py at line 408: replaced 1 lines with 1

PRISM gateway: 24 of 25 resolved place(s) still take or pass `type` positionally for `src.cattrs._compat.is_generic`:
  src/cattrs/_compat.py:436: return is_generic(type) and has(type.__origin__)
  src/cattrs/_generics.py:25: else (deep_copy_with(a, mapping, self_is) if is_generic(a) else a)
  src/cattrs/converters.py:1391: attribs = fields(origin or cl if is_generic(cl) else cl)
  src/cattrs/gen/__init__.py:162: elif is_generic(t) and not is_bare(t) and not is_annotated(t):
  src/cattrs/gen/__init__.py:299: if is_generic(cl):
  src/cattrs/gen/__init__.py:447: elif is_generic(t) and not is_bare(t) and not is_annotated(t):
  src/cattrs/gen/__init__.py:591: elif is_generic(t) and not is_bare(t) and not is_annotated(t):
  src/cattrs/gen/__init__.py:659: elif is_generic(t) and not is_bare(t) and not is_annotated(t):
  src/cattrs/gen/__init__.py:811: if is_generic(cl):
  src/cattrs/gen/__init__.py:818: if is_generic(base) and not str(base).startswith("typing.Generic"):
  src/cattrs/gen/_generics.py:53: elif is_generic(cl):
  src/cattrs/gen/typeddicts.py:67: if is_generic(cl):
  ... and 12 more
PRISM has no unconfirmed references and no known limit for this target; its places are the references it resolved, not a proof that nothing else uses it (dynamic uses are not covered).
```

This block is repeated after every applied edit in the run, and all copies stay in the prompt.

It also shows an attention trap. Lines 162, 447, 591 and 659 are **textually identical**. The model tried to edit
them with that single line as `old`. The result was 5 "occurs N times" errors and 7 "not found" errors in turns 8–30,
and the turn cap was reached with 5 places pending. The worklist printed the four lines without anything telling them
apart.

**Sample D (in file): `prism_change_context`, bd-signature-05, turn 1 (4,053 tokens, cut at the 4,000 cap).**
- §4 "Who depends on it" (1,391 tokens) lists every caller with "passes 1 positional argument" on each line.
- §7 "Callers' code" (1,562 tokens) then reprints those callers' full bodies.
- The output is cut in the middle of a digest.
- 6 of PRISM's 50 `change_context` calls in the study were cut.

**Sample F (in file): `prism_change_context`, bd-delete-08, seed 801, turn 10 (3,026 tokens).**
- The anchor's critical line, `return [sys.executable, *sys.orig_argv[1:]]`, is line 8 of a 57-line block.
- That block sits below 473 tokens of codebase overview.
- The model had already read the same lines at turn 5 with `prism_read`.
- At turn 15 it wrote `sys.argv[1:]`.

### 1.4 Attention signals

| | BASELINE | PRISM |
|---|---|---|
| Reads whose lines were all read before in the same run | 236 / 817 (29%) | **361 / 878 (41%)** |
| …while the earlier read was still visible in full (one of the 6 newest outputs) | 87 (11%) | **140 (16%)**, 48.6K tokens |
| Edit failures: old text not found | 12% | 9% |
| Edit failures: ambiguous ("occurs N times") | 3% | 4% |

The PRISM model re-reads what is already on screen more often than BASELINE does. Delete runs show it most: re-reads
are the largest item there, at 2,488 tokens per turn. This fits a prompt where the useful facts are buried among
repeated text.

### 1.5 What to cut and how to restructure (task-agnostic; nothing below is family-specific)

Savings are estimated from §1.1 and apply to every task family.

| # | Change | Where | Est. saving per turn |
|---|---|---|---|
| 1 | **One live worklist instead of one per edit.** Strip the worklist from edit outputs once a newer one exists, or move it into a single "PRISM status" block appended at the end of the newest message and rebuilt each turn, as the harness already does for its progress ledger. The newest list then sits where the model reads last. | gateway + history | ~1,200 (14%) |
| 2 | **Print the disclaimer once**, on the first worklist, or only when something changes (possible references, limits). | gateway | ~45 per worklist |
| 3 | **Make each worklist entry directly editable.** Where the line text is not unique in its file, show the extra context that makes it unique, or the `occurrence` index the edit tool already accepts, e.g. `gen/__init__.py:447 (occurrence 2 of 4)`. This is generic edit help, not task-specific. | gateway | fewer failed edits |
| 4 | **Slim `change_context` to the change's needs.** Drop §1 Codebase and §2 Group by default (available on request). Drop siblings that repeat the anchor. Print §4 callers once (not §4 plus §7 bodies). Drop empty sections. Put the anchor's *contract lines* first (signature, return expression, raised errors), then the body. | `prism_change_context` | ~40–60% of each call (~150–200 history tokens per turn) and no 4K cuts |
| 5 | **Fix the "Not references" line** (Sample B). Never claim an unverified word match belongs to another object. Classify matches as in Priority 2 below, and report the rest as "N unverified mentions" rather than "not references". | `prism_find_references` | correctness, not tokens |
| 6 | **Drop the 4 unused PRISM tool schemas** (`prism_ask`, `prism_new_function_context`, `prism_digest`, `prism_blast_radius`), or fold them into one. | fixed prompt | ~320 |
| 7 | **Do not repeat code already in context.** When `change_context` or `prism_read` would print lines the model read in one of its last 6 outputs, print a pointer ("lines 169–225 unchanged since your read at turn 5") instead. | PRISM tools | a share of the 48.6K re-read tokens |

Together, items 1, 2, 4, 6 and 7 cut PRISM from about 8.6K to about 6.8–7.0K tokens per turn. That is roughly a
quarter of the per-run gap to BASELINE's 5.7K plus PRISM's lower turn count, which would put PRISM at or below
BASELINE's total tokens.

Two items are harness-neutral and affect both arms, so they are noted but out of PRISM's scope:
- **Old `edit_file` call arguments** (the model's own `old`/`new` text) are re-sent forever. Edit calls make up 60% of
  reply tokens, and replies are 18–24% of all tokens.
- **The V3 loop breaker's resamples** cost 8% in both arms.

## 2. Non-AST repository awareness (Priority 2)

### 2.1 Proposal: a separate "text mentions" layer with evidence tiers

**Deterministic and repository-agnostic.** It needs only the target's qualified name, its package (the first package
directory on its path), and `git grep -w`. It sits beside the AST references and is never mixed into them.

| Tier | What qualifies | Why it is safe | How it is shown |
|---|---|---|---|
| **T1 stub** | A `.pyi` file that *stubs the target's module* (same module path), or one whose module the target's module imports the name from | `.pyi` is Python syntax, so it is parsed like `.py` and its definition and imports are checked against the target's module | Listed with lines, as references ("stub") |
| **T2 code in text** | An import of the name from the target's package (`from scrapy.spiders import … Rule`, `import pkg.….name`) inside a non-Python file (templates, docs code blocks) or inside a **string literal** of a `.py` file (split from code with `tokenize`) | An import statement naming the package is near-certain evidence of the same object | Listed with lines, under **"Text mentions: code inside templates, strings and docs"** |
| **T3 qualified mention** | A dotted path ending in the name whose first part is the target's package (`:class:\`~scrapy.spiders.Rule\``, `scrapy.spiders.crawl.Rule`), or `Class.name` for methods, in docs, docstrings or comments | A fully qualified path is unambiguous | Grouped by file with counts; at most ~12 lines shown |
| **T4 bare word** | Everything else | Too noisy to list | **Counted only**: "N further mentions of the bare word in M files (docs 16, templates 1, …); not checked" |

Output rules:
- Text mentions go *after* the AST references and are labelled "not resolved by the code graph".
- The gateway may include T1 and T2 in its worklist as their own category ("text places"). It never blocks `done` on
  them.
- This replaces the current "Not references … belong to other objects" line.

### 2.2 Prototype run on the 30 main-study tasks (start commits)

| Tier | Hits | Tasks | Tasks with files outside the answer key |
|---|---|---|---|
| T1 stub | 2 | 2 | 2 |
| T2 code in text | 19 | 6 | 5 |
| T3 qualified | 59 | 5 | 5 |
| T4 bare word (counted only) | 439 | 21 | – |

Notable tasks:
- **p3-hidden-07 (`Rule`):**
  - T2 finds `scrapy/templates/spiders/crawl.tmpl:3,11`, `tests/test_command_parse.py:31,164` (inside strings) and
    the `docs/topics/spiders.rst` code block. These are the exact places behind the 29 broken tests and the broken
    `genspider` template.
  - T3 finds `docs/news.rst`, `docs/topics/link-extractors.rst` and a docstring in `lxmlhtml.py`.
  - T4 holds back 18 bare mentions, e.g. `sep/sep-014.rst`, a design doc about a *different*, hypothetical `Rule`
    class.
- **p3-hidden-09 (`AbstractAgent`):** T3 finds 37 qualified mentions in 13 files, 8 of them docs; BASELINE edited
  docs here. This is also the noisiest case, so the ~12-line cap matters.
- **p3-hidden-11, p3-hidden-12, p3-hidden-14, p3-hidden-05, bd-move-01, bd-move-02:** T2/T3 hits in docs and changelogs.
  These match the 49 docs edits BASELINE made "outside the answer key".
- **bd-delete-03 (`Context.request`):** 138 bare mentions of `request`; every one stays in T4 and none is listed. The
  tiers keep a common name from drowning the output.
- **bd-move-03 and bd-move-04 (pendulum):** the `.pyi` hit is `_pendulum.pyi`, the stub of the Rust extension
  `pendulum._pendulum`. It declares a *same-named* function for a different module. A word-match stub pass would
  wrongly include it; this is why T1 must resolve stubs by module, not by name.

### 2.3 What it will not do

It does not guess at dynamic uses (`getattr` strings, registries) or report bare words as places. Those stay counted
and labelled "not checked", so the model knows they exist without being told to edit them.

## 3. Evaluation hygiene (Recommendation 5)

1. **p3-hidden-07 answer key.**
   - Add `scrapy/templates/spiders/crawl.tmpl` and `tests/test_command_parse.py` to `gold_files` and the gold patch,
     and their uses to `places`.
   - Add `tests/test_command_parse.py` to `tests_run` and pass-to-pass.
   - Its visible tests (4 downloader-middleware files) cannot detect a broken spider rename.
   - Re-check the probes (`definition_only`, `token_rename`) after the change.
   - Until fixed, flag it in `docs/r4/TASK_FLAGS.md` as "resolved can coexist with broken repo tests".
2. **The prompt and the answer key disagree on text uses.**
   - Rename prompts say "Update every use … across the repository so nothing refers to it by the old name", and
     BASELINE did update docs.
   - Pick one rule and apply it to all tasks: either the key includes T2/T3 text places (docs and templates), or the
     prompt says "Python code and code embedded in templates/strings; docs optional".
   - The §2.2 scan lists the affected tasks: p3-hidden-05, -07, -09, -11, -12, -14 and bd-move-01, -02.
3. **Count broken repo tests in the outcome.**
   - Pre-register a secondary outcome **resolved_clean = resolved AND no A2 regression AND no test file that fails to
     run**. The quality evaluator's A2 already runs the suite twice at START and FINAL, which rules out flaky tests.
   - Expected deletions (`tests_removed_or_renamed`, e.g. bd-delete-04 and -06) stay out of it.
   - Report it per arm and per family beside `resolved`.
   - In this study it changes PRISM's count: 3 resolved runs (all p3-hidden-07) and 1 more (bd-delete-06 802) broke repo
     tests. BASELINE has 4 such resolved runs too (bd-signature-04 ×2, bd-signature-08, bd-move-05).
4. **Split "out-of-scope files" by kind.** Report docs, stubs, templates, tests and code separately, so useful doc and
   stub updates are not counted against an arm.
5. **Optional new awareness metric:** *text-place coverage*, the share of a task's T1/T2 places each run updated. It
   measures repository-wide awareness directly, independent of the answer key.
6. **Run the same evaluator on the next study.** Run the quality evaluator on every run as part of the study, not
   after it, and freeze `report_tables.py` (with the out-of-scope split) before the study starts.

## 4. Suggested order (for approval; no code written)

1. **Worklist persistence and dedup** (items 1–3): the biggest token saving and an attention fix; it touches PRISM's
   gateway output only.
2. **Fix the "Not references" line and add the T1–T4 text layer** (item 5 and §2): the awareness gap.
3. **Slim `change_context`** and drop the unused tool schemas (items 4, 6, 7).
4. **Eval hygiene** (§3) before the next run, so the change in item 2 can actually show up in the scores.

Validation before any new GPU study: replay the 90 PRISM runs offline with `replay_outputs.py`, which gives exact
prompts, and measure prompt tokens per turn before and after each change. That shows the token effect for free. The
behavioural effect still needs model runs.
