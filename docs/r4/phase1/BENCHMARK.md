# Task-general offline benchmark (scaffold)

**Status:** scaffold built and scored with a lexical baseline. No model runs, no GPU jobs. This is the
deterministic baseline that Phase 2 measures PRISM's slices against (`docs/architecture/TASK_GENERAL_PRISM_AUDIT.md`
section 5).

## What it is

The instances are upstream commits mined from the first-parent git history of the 15 repositories indexed for R4.
Each instance starts from the commit's parent. Its ground truth is what the commit actually changed.

| Track | A commit that | Ground truth |
|---|---|---|
| `bugfix` | Says it fixes something and changes at least one non-test Python source file and at least one test file. | The source files and functions it changed. The test files and test functions it added or changed (the anchor that a traceback slice starts from). |
| `field` | Adds, removes or renames a field of a class (an annotated class attribute, or a `Field(...)` / `fields.X(...)` / `attr.ib(...)` assignment), outside tests, and changes at least one other file. | The class and the field. Every other Python file the commit changed: the consumers a contract-anchored slice should reach. |
| `feature` | Adds a function or class that is registered (a decorator that registers, or a registration call in the same commit) and changes a test file. | The new definition, the registration lines, the test files, and the other source files it changed (wiring, barrels, config). |

**Mining rules:**

- **Small, coherent changes only.** A commit may touch at most 12 files. Subjects that name lint, format, typing, bump, release, docs or chore work are skipped.
- **Fields are detected with the AST, not regexes.** Annotated class attributes count. Upper-case constants, `ClassVar` and `Final` do not, and neither does anything inside a docstring.
- **Decorators that register nothing do not make a `feature`.** Examples are `property`, `cache`, `dataclass`, `overload`, `no_type_check` and `pytest.fixture`.
- **Selection is deterministic.** For each repository and track, the newest qualifying commits come first, at most three of them. Two runs over the same clones produced byte-identical output.

## Files

| Path | Content |
|---|---|
| `harness/experiments/task_general/mine.py` | The miner: `python -B -m harness.experiments.task_general.mine CLONES_DIR OUT.jsonl --per-track 3` |
| `harness/experiments/task_general/baseline.py` | The lexical baseline: `python -B -m harness.experiments.task_general.baseline CLONES_DIR INSTANCES.jsonl OUT.json` |
| `reports/task_general/instances.jsonl` | The 108 instances. Fields: `repo`, `commit`, `parent`, `subject`, `files`, `track`, `gold_files`, `gold_functions`, `test_files`, `test_functions`, plus per-track fields (`fields`/`declaring_files` for `field`; `new_definitions`/`registrations`/`definition_files` for `feature`). |
| `reports/task_general/baseline_bm25.json` | Per-instance rankings and the summary below. |

**Instances:** 108 across 15 repositories (aiohttp, arrow, cattrs, fastmcp, instructor, litestar, marshmallow, packaging, pendulum, pydantic, pydantic-ai, rich, scrapy, sqlglot, werkzeug).

| Track | Instances |
|---|---|
| bugfix | 45 |
| field | 37 |
| feature | 26 |

## Baseline: BM25, no PRISM

The baseline uses BM25 over the repository's Python files at the parent commit. Files and queries share one identifier tokenizer, which splits on `_` and on case.

The query for each track:

| Track | Query |
|---|---|
| `bugfix` | The identifiers on the test lines the commit added or changed. This is what a failing test names; Phase 2 replaces it with a real traceback. |
| `field` | The class and field names. |
| `feature` | The new definition's decorator and its file's name. |

Gold files that do not exist at the parent are left out of the denominator. That is why one `field` instance is unscored.

| Track | Scored | Recall@1 | Recall@3 | Recall@5 | Recall@10 |
|---|---|---|---|---|---|
| bugfix | 45 | 0.456 | 0.743 | 0.800 | 0.872 |
| field | 36 | 0.121 | 0.257 | 0.336 | 0.523 |
| feature | 26 | 0.196 | 0.336 | 0.392 | 0.408 |

**Reading:**

- **`bugfix` is already easy lexically.** The changed test names the code it tests, so a PRISM slice has to beat 0.80 at 5 files to be worth its tokens.
- **`field` and `feature` are where text search falls short.** A field's consumers, and the wiring that registers a new handler, rarely share words with the field or handler. This is the headroom a contract-anchored or registration-anchored slice is meant to close.

## How Phase 2 uses it

For each instance, Phase 2 runs the proposed PRISM entry point and scores recall@k against the same gold files and the
same denominator, side by side with this baseline:

- the traceback slice for `bugfix`;
- the contract/field slice for `field`;
- the registration-site finder for `feature`.

**Results:** `docs/r4/phase2/PHASE2_VERIFY.md` (PRISM_GW_R before Phase 2, PRISM_GW_S after, against this baseline).

**No model is needed.** The benchmark measures whether the right files reach the prompt, which is the precondition the audit found missing, not end-to-end resolution.

## Limits

- **Python only.** The miner reads Python ASTs, and the JS/TS repositories are not mined.
- **The ground truth is the upstream change.** A commit that also tidies nearby code adds gold files that no tool should be expected to find. The 12-file cap and the subject filters reduce this but do not remove it.
- **Per-repository caps make the tracks uneven.** Not every repository has three qualifying commits per track (pendulum and arrow have few).
