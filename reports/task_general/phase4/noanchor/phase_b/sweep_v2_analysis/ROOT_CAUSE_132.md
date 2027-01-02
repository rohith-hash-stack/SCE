# No-anchor v2 sweep: why both arms failed 132 of 216 pairs (read-only audit, 0 GPU)

Input: `phase_b/sweep_v2_final/` at `01debb68`. A pair = (task, seed), both arms run. Target = the task's gold
function (`anchor_qname` leaf, else the first backticked name in `target_display`). "Edited a function" = the run's
`def_changes` (no turn numbers are stored, so "first edited function" = the first entry). "Seen in search" = the
target's name appeared in a search result (`semantic_search`, `lexical_search`, `workspace_symbol`, `grep`, `outline`,
`ast_search`) before the first applied edit. For delete targets nested inside another function (`handler`, `cleanup`,
`request`), the wrong-target labels are less reliable.

## 1. Failure rates

| Group | Pairs | Both solved | BASE only | PRISM only | Neither | BASE % | PRISM % |
|---|---|---|---|---|---|---|---|
| **All** | 216 | 47 | 7 | 30 | **132** | 25.0 | 35.6 |
| move | 57 | 27 | 1 | 13 | 16 | 49.1 | 70.2 |
| rename | 54 | 7 | 2 | 11 | 34 | 16.7 | 33.3 |
| signature | 51 | 7 | 3 | 4 | 37 | 19.6 | 21.6 |
| delete | 54 | 6 | 1 | 2 | 45 | 13.0 | 14.8 |
| v1 | 81 | 18 | 2 | 14 | 47 | 24.7 | 39.5 |
| v2 | 135 | 29 | 5 | 16 | 85 | 25.2 | 33.3 |
| aiohttp | 12 | 0 | 0 | 4 | 8 | 0.0 | 33.3 |
| arrow | 9 | 1 | 2 | 0 | 6 | 33.3 | 11.1 |
| cattrs | 24 | 8 | 2 | 4 | 10 | 41.7 | 50.0 |
| fastmcp | 18 | 5 | 0 | 2 | 11 | 27.8 | 38.9 |
| instructor | 27 | 1 | 0 | 4 | 22 | 3.7 | 18.5 |
| litestar | 18 | 2 | 0 | 8 | 8 | 11.1 | 55.6 |
| marshmallow | 12 | 2 | 0 | 1 | 9 | 16.7 | 25.0 |
| packaging | 9 | 2 | 0 | 0 | 7 | 22.2 | 22.2 |
| pendulum | 9 | 5 | 1 | 3 | 0 | 66.7 | 88.9 |
| pydantic | 6 | 0 | 0 | 0 | 6 | 0.0 | 0.0 |
| pydantic-ai | 15 | 1 | 1 | 1 | 12 | 13.3 | 13.3 |
| rich | 9 | 5 | 0 | 1 | 3 | 55.6 | 66.7 |
| scrapy | 9 | 3 | 0 | 0 | 6 | 33.3 | 33.3 |
| sqlglot | 21 | 6 | 0 | 0 | 15 | 28.6 | 28.6 |
| werkzeug | 18 | 6 | 1 | 2 | 9 | 38.9 | 44.4 |

Tasks (72): **37 never solved** (0 / 3 in both arms); 25 partly solved (1 or 2 of 3 in at least one arm); 9 always solved
by both; 1 went 0 / 3 in one arm and 3 / 3 in the other.

## 2. One bucket per run for the 132 both-failed pairs (132 per arm)

Rule, first match wins:
1. the task is `p3-hidden-08`, `v2-rename-07` or `v2-delete-01` (required name absent from the prompt);
2. ended at the turn cap or token budget passing **both** the hidden tests and the structural check;
3. ended at the cap or budget with no definition edited → bucket 5;
4. definitions edited, none the target → 3a if the target was seen in search before the first edit, else 3b;
5. the target was edited, but another definition first → 3c;
6. the target was edited → 4;
7. anything else → 6.

| Bucket | BASE | PRISM | What happened | Examples |
|---|---|---|---|---|
| 1. Required name absent from the prompt | 9 | 9 | Cannot be named correctly | `p3-hidden-08`, `v2-delete-01` |
| 2. Ready to pass, never finished | 6 | 9 | Everything passed; `done` never called | `v2-delete-12` (all 6 runs), `p3-hidden-05-na` BASE 911 |
| 3a. Wrong function, target already seen in search | 21 | 26 | The model chose a neighbour | `v2-signature-16` (6 / 6), `p3-hidden-07-na` (renamed `CrawlSpider`, not `Rule`) |
| 3b. Wrong function, target not seen first | 17 | 22 | The vague prompt pointed elsewhere | `v2-rename-25` (6 / 6), `v2-signature-11` (6 / 6) |
| 3c. Another function first, target later | 4 | 0 | Corrected too late | `v2-signature-05` BASE 913 |
| 4. Right function, incomplete or broken edit | 28 | 20 | Missed callers, broke an import, changed behaviour | `v2-delete-21` (`AttributeError`), `bd-signature-08` |
| 5. Exploration stall, no definition edited | **38** | **32** | Read and searched until the cap | `bd-signature-01`, `bd-signature-04` (6 / 6 each), `v2-rename-11` |
| 6. `done` with no definition-level change recorded | 9 | 14 | Edits made, target left in place | `v2-delete-23` (5 / 6), `v2-signature-15` PRISM (only a test file) |

Noted: `v2-rename-11` was a stall in all 6 runs; `v2-rename-13` was 4 wrong-target runs (all 3 PRISM runs renamed
`Schema`) and 2 stalls. Blockers inside the buckets: ≥ 10 failed `edit_file` attempts in 22 both-failed runs per arm;
a `run_tests` output with an import, name or syntax error in 25 BASE and 17 PRISM runs; no harness crash. The cap
ended 93 BASE and 70 PRISM of these runs.

## 3. The 24 PRISM runs with every tracked place done but hidden tests failing

| Cause | Runs | Runs |
|---|---|---|
| PRISM tracked the wrong function | 16 | `p3-hidden-07-na` ×3 (tracked `CrawlSpider`); `p3-hidden-05-na` ×2 (`Provider`, not `Transform`); `v2-delete-01` ×3 (the enclosing `_make_error_handler`); `bd-delete-01` ×2; `bd-delete-04`; `v2-delete-11` 911; `v2-delete-16` ×2; `v2-delete-20` 913; `v2-move-02` 913 |
| Right function, structural check passed, behaviour broke | 6 | `bd-move-08-na` 911 / 913 (`ImportError` through the package `__init__`); `v2-delete-21` 911 (`AttributeError`, dynamic use); `bd-delete-08` 911 / 913 and `v2-delete-10` 913 (3 to 62 tests failing) |
| Required name absent from the prompt | 2 | `p3-hidden-08` 912 / 913 |

## 4. The 37 tasks neither arm solved (0 / 6)

Sites = the feasibility audit's start edit-site count. "Tests" = runs passing every hidden test.

| Task | Family | Repo | Sites | Why both arms failed |
|---|---|---|---|---|
| `v2-delete-12` | delete | marshmallow | 6 | All 6 runs passed everything but hit the cap: a finish problem |
| `bd-delete-03` | delete | fastmcp | 11 | Tests 6 / 6; nested `request` never removed |
| `bd-delete-04` | delete | marshmallow | 11 | Tests 5 / 6; wrong function removed |
| `v2-delete-22` | delete | sqlglot | 9 | Tests 6 / 6; target never removed (stalls) |
| `v2-delete-20` | delete | sqlglot | 5 | Tests 5 / 6; removed the wrong generator class |
| `v2-delete-23` | delete | sqlglot | 1 | Edited dialect call sites, left `unalias_group` defined |
| `bd-delete-01` | delete | pydantic | 23 | Target never edited; wide blast radius |
| `bd-delete-05` | delete | packaging | 16 | Wrong function every time |
| `v2-delete-01` | delete | aiohttp | 14 | Required name absent from the prompt |
| `v2-delete-10` | delete | instructor | 40 | Wide blast radius; stalls |
| `v2-delete-11` | delete | litestar | 10 | Nested `cleanup` target; removed the class |
| `v2-delete-16` | delete | pydantic | 4 | Confused with `is_pydantic_dataclass` 6 / 6 |
| `v2-delete-18` | delete | pydantic-ai | 35 | Right target, incomplete; tests 3 / 6 |
| `v2-delete-21` | delete | sqlglot | 32 | Right target; dynamic use, run-time errors |
| `bd-move-08-na` | move | sqlglot | 5 | Move broke an `__init__` re-export (`ImportError`) |
| `v2-move-02` | move | cattrs | 6 | Wrong function or stall |
| `v2-move-12` | move | pydantic-ai | 0 | Ambiguous prompt; site counter broken (see below) |
| `v2-move-15` | move | scrapy | 3 | Built a new helper instead of moving |
| `p3-hidden-07-na` | rename | scrapy | 22 | Renamed `CrawlSpider`, not `Rule` |
| `p3-hidden-08` | rename | instructor | 23 | Required name absent from the prompt |
| `v2-rename-07` | rename | instructor | 10 | Required name absent from the prompt |
| `v2-rename-08` | rename | instructor | 8 | Stalls |
| `v2-rename-11` | rename | litestar | 6 | Stalls; target seen in 1 / 6 runs |
| `v2-rename-13` | rename | marshmallow | 69 | Renamed `Schema`; huge blast radius |
| `v2-rename-20` | rename | rich | 6 | Common name `measure`; wrong one |
| `v2-rename-25` | rename | werkzeug | 13 | Wrong `File`, 6 / 6 |
| `bd-signature-01` | signature | aiohttp | 7 | Stalls 6 / 6 |
| `bd-signature-02` | signature | arrow | 13 | Stalls |
| `bd-signature-03` | signature | arrow | 11 | Wrong `astimezone` |
| `bd-signature-04` | signature | cattrs | 10 | Stalls 6 / 6 |
| `bd-signature-08` | signature | packaging | 7 | Right target, behaviour broke (12 % of tests) |
| `v2-signature-05` | signature | fastmcp | 24 | Wrong function, fixed too late |
| `v2-signature-07` | signature | fastmcp | 13 | Right target, tests 5 / 6; structural check fails on a missed caller |
| `v2-signature-10` | signature | instructor | 5 | Stalls |
| `v2-signature-11` | signature | instructor | 6 | `Maybe` never found, 6 / 6 |
| `v2-signature-15` | signature | pydantic-ai | 24 | Generic name `find`; wrong places |
| `v2-signature-16` | signature | werkzeug | 8 | Edited another function every time although `dump_header` was shown |

## 5. What would unlock the most (PRISM's 132 runs)

| Fix | Kind | PRISM runs addressed |
|---|---|---|
| Stall exit | harness | 32 (bucket 5) |
| Target check before committing (see addendum B: **not** "search's #1") | harness | up to 26 (bucket 3a) |
| Finish signal | harness | 9 (bucket 2) |
| Import / `__all__` guard | harness | a few of bucket 4 (e.g. `bd-move-08-na`) |
| — | model or prompt limit | 22 (3b) + 9 (1) + most of bucket 4 |

## Addendum A: `v2-move-12` (pydantic-ai)

- **The prompt is ambiguous.** "A function retrieves a model profile for a specific model … in a directory for model
  profiles" matches 13 look-alike functions in `profiles/` (`amazon_`, `anthropic_`, `cohere_`, `deepseek_`, `google_`,
  `grok_`, `groq_`, `harmony_`, `meta_`, `mistral_`, `moonshotai_`, `openai_`, `qwen_model_profile`). Nothing in it
  points at Grok. 4 runs moved nothing and hit the cap; the 2 PRISM runs that acted moved `mistral` and `openai` code.
- **The task and the gold check are consistent.** The scoring check resolves the gold patch and rejects the empty one.
  All 24 hidden tests are fail-to-pass (no pass-to-pass), and the hidden patch rewrites the test imports to
  `profiles.relocated_ops`, so a run that does not move `grok_model_profile` scores 0 / 24. That is the "0 tests
  passed".
- **The audit counter is broken for this repo.** `derived_checks.module_names` strips only a `src.` or `lib.` prefix,
  so the old module is named `pydantic_ai_slim.pydantic_ai.profiles.grok`, while the six providers import it as
  `pydantic_ai.profiles.grok`. `old_imports` finds 0 of them, so `sites` = 0. The same blind spot makes the move
  structural check lenient about stale imports in pydantic-ai. It does not block a correct move, and it does not
  explain the 0 / 6. Task JSONs not modified.

## Addendum B: would "you aren't editing search's #1 match" help bucket 3a?

For PRISM's 26 bucket-3a runs, the target's best rank in a `semantic_search` before the first edit versus the
first-edited wrong definition's best rank (symbol rank = the result's best-match symbol; file rank = the file):
- The target's symbol was never a best-match symbol in 18 of 26. Its file was ranked, usually 1 to 3.
- 13 of 26 wrong edits were in the target's own file (wrong symbol, same file), so a file-level cue cannot see them.
- Verdict per run, with the warning firing when the first edited file is not the first search's #1 file:
  - 15 fire, but #1 is a third file, so the warning misdirects;
  - 5 are silent, because the agent edited #1's file and it is not the target's;
  - 4 are silent, because the wrong symbol was inside #1's file and that is the target's file;
  - 2 had no `semantic_search`;
  - **0 fire in the right direction.**
- Over all 216 PRISM runs:
  - The first search's #1 file was the target's in 94 of 190 runs that searched, and its #1 symbol in 73.
  - Of the 147 runs that edited a definition, 88 edited inside #1's file.
  - The warning would fire on the other 59. In none of them was #1 the target's file; 17 of them were runs that went
    on to resolve, so those warnings are false alarms. In 37 of the 59 the agent was already editing the target's file.
- **The warning would misfire.** A useful check would have to be symbol-level and target-aware (for example "this
  definition does not match the prompt's description"), not rank-based.
