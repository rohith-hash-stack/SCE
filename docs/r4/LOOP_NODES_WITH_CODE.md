# Where the agents looped, with the code (2026-12-05)

**Read-only:**
- no model call, no run;
- harness V2 and every frozen artifact unchanged.

**Inputs:**
- the 28 turn-exhausted V1 runs (`discovered_not_completed`), from the frozen breadth logs;
- for each run, its longest wasted streak (refused repeats plus failed edits, as in `THRASHING_VS_STALL_AUDIT.md`).

**How the code is shown:** each file is shown exactly as it stood when the streak began. The run's start tree was
rebuilt, then the run's own applied edits were replayed up to that turn, using the harness's edit functions.

**Script and data:** `docs/r4/consumption_audit/loop_nodes.py` and `loop_nodes.json`.

## The four loop types

| Type | Runs | Turns in their longest streaks | What the agent kept doing |
|---|---|---|---|
| **A. Re-reads the line it must change** | 7 | 205 | It reads the exact unfinished place, then reads it again. It never edits it |
| **B. Re-sends a failing edit** | 12 | 86 | It sends the same edit that just failed, unchanged, ignoring the error's instructions |
| **C. Broke the file itself, cannot repair it** | 2 | 45 | It has made the file unparseable, then re-reads it or sends no-op edits (old = new) |
| **D. Repeats a search** | 7 | 152 | It runs the same `grep` again, often one that returned "no matches" or an error |

## A. Re-reads the line it must change (7 runs)

### `bd-delete-01`, PRISM_GW_C seed 401: 37 refused re-reads (turns 23–59)

**Task:** remove `get_type_ref` from `pydantic/_internal/_core_utils.py`.

**Before the loop:**
- turn 17: the agent deleted the function;
- the PRISM gateway listed the 7 places that still use it;
- turn 22: it changed the import to `get_ref`, a **different** function with a different signature.

**The loop:** from turn 23 to turn 59, it requested the same lines 37 times:
`prism_read _decorators.py 255–270`.

**Node:** `Decorator.build`. The line it needed to change is 260:

```text
  259 |         return Decorator(
  260 |             cls_ref=get_type_ref(cls_),        <- unfinished answer-key place
  261 |             cls_var_name=cls_var_name,
```

Every refusal said: *"not answered again: you made this exact call at turns 5, 18, 23, 24 … Do something different:
… make the edit."*

**Reading:** the agent found the place but had no replacement for the deleted function. Deleting `get_type_ref` means
its logic has to be inlined or replaced at each caller. It never decided how. **The same wall appears in 4 of the 4
looping `bd-delete-01` runs, in both arms** (BASELINE 402 and PRISM 401/402/403).

### `bd-delete-05`, PRISM_GW_C seed 403: 42 refused re-reads (turns 18–59)

**Task:** remove `_coerce_version` from `src/packaging/specifiers.py`.

**The loop:** it requested `prism_read specifiers.py 1–100` (the imports and the module header) **42 times**. 7
usages, all in the same file, stayed unfinished.

**Possible cause:** `_ranges.py` defines its own `_coerce_version` (found at turn 8). Importing it from there is one
plausible fix. The agent appears to have been deciding whether to import it, and never acted.

### The others in this group

- **`bd-signature-07`** (BASELINE 403 and PRISM 402):
  - BASELINE 403 re-read `metadata.py 875–885`, in `Metadata.from_raw`;
  - PRISM 402 re-read `dependency_groups.py 243–253`, in `DependencyGroupResolver._parse_group`.
  - Both are `errors.error(...)` call sites that need the changed signature.

## B. Re-sends a failing edit (12 runs)

### `p3-hidden-12`, PRISM_GW_C seed 403: 20 wasted turns (turns 18–37) on one edit

**Node:** `ClientSession._request` in `aiohttp/client.py`.

**What the agent sent as the text to replace:**

```text
                                raise ClientPayloadError(
                                    "Cannot follow redirect with a consumed request "
                                    "body. Use bytes, a seekable file-like object, "
                                    "or set allow_redirects=False.")
```

**What the file actually contains:**

```text
  808 |                                 raise ClientPayloadError(
  809 |                                     "Cannot follow redirect with a consumed request "
  810 |                                     "body. Use bytes, a seekable file-like object, "
  811 |                                     "or set allow_redirects=False."
  812 |                                 )
```

**The mismatch:** the closing `)` is on its own line (812), and the agent put it on line 811.

- The error showed the exact real lines, numbered.
- The agent read lines 808–812 **three times** (turns 11, 14, 17) and saw them.
- It still re-sent the identical wrong text.

### `p3-hidden-12`, PRISM_GW_C seeds 401 and 402: 21 and 17 wasted turns

**Node:** `test_async_iterable_payload_redirect`.

**The error:** *"the text to replace occurs 2 times … at lines 4969, 5005. Include a line before or after it to pick
one, or give `occurrence` (1 = the first)."*

The agent re-sent the same call without `occurrence`, again and again. Adding `"occurrence": 1` would have fixed it.

### The others in this group

| Run | What went wrong |
|---|---|
| `p3-hidden-07` (BASELINE 402, 403) | `"occurrence": 2` when the text occurs once, re-sent unchanged |
| `p3-hidden-08` (×3), `p3-hidden-09`, `p3-hidden-11` (×2), `bd-signature-05` | Same pattern, but the streaks were short (1–4 turns): these runs lost their turns mainly to slow progress on large renames, not to one loop |

## C. Broke the file itself (2 runs)

### `bd-move-02`, BASELINE_LSP seed 401: 34 wasted turns (turns 23–56)

**The trigger:** at turn 9, while moving `is_namedtuple`, the agent's own edit broke `src/cattrs/converters.py`.

**The state it then looped on:**

```text
   75 | from .cols_is_namedtuple import is_namedtuple
   76 | from .cols import namedtuple_unstructure_factory)     <- stray ")" (its own edit)
   77 | from .disambiguators import create_default_dis_func, is_supported_union
```

**The harness said each time:** *"still does not parse after this edit (line 76: unmatched ')')."*

**What the agent then did:**
1. from turn 20, it alternated a **no-op edit** (old = new = `from .cols import namedtuple_unstructure_factory)`)
   with re-reading lines 63–85;
2. both calls were then refused, over and over.

The 3 answer-key places it never reached were in other files.

### `bd-delete-05`, BASELINE_LSP seed 402: 11 wasted turns

The agent wrote invalid Python, a `try:` inside a generator expression (`specifiers.py` 759–774). It then sent a no-op
edit (old = new, the same broken 16 lines) until the run ended.

## D. Repeats a search (7 runs)

| Run | Repeated call | Streak | What the first answer was |
|---|---|---|---|
| `p3-hidden-12` BASELINE 402 | `grep "ClientPayloadError" aiohttp/http_writer.py` | **41** | `no matches` |
| `p3-hidden-05` BASELINE 401 | `grep "Transform\b(?!\(|\.|:|,|;|\s*Impl)"` | 27 | **an error**: the regex is invalid for `git grep` |
| `p3-hidden-10` BASELINE 403 | `grep "Data\("` | 24 | a list of matches, mostly irrelevant (`MetaData()`, `NeedData`) |
| `p3-hidden-05` BASELINE 403 | `grep "Transform\b" …/async_provider.py` | 17 | `no matches` |
| `p3-hidden-10` BASELINE 402 | `grep "Data\("` | 17 | the same list |
| `p3-hidden-07` BASELINE 401 | `grep "Rule\(" .` | 14 | a list of matches |
| `bd-signature-07` BASELINE 401 | `grep "\.error\([^)]*\b\w+\b[^)]*\)" src/packaging` | 12 | a list of matches |

In the longest example (`p3-hidden-12` BASELINE 402), the agent got "no matches" at turn 17 and a "same answer as turn
17" note at turn 18. It then asked the identical question **41 more times**, until turn 59.

## After a refusal: the next call (all 192 runs)

| Arm, refused tool | Refusals | Same call again | Something different |
|---|---|---|---|
| BASELINE_LSP, `grep` | 336 | **308 (92%)** | 28 |
| BASELINE_LSP, `read_file` | 276 | **236 (86%)** | 40 |
| BASELINE_LSP, `edit_file` | 101 | 66 (65%) | 35 |
| BASELINE_LSP, `run_tests` | 1 | 0 | 1 |
| **BASELINE_LSP, all** | **714** | **610 (85%)** | **104** |
| PRISM_GW_C, `prism_read` | 444 | **417 (94%)** | 27 |
| PRISM_GW_C, `edit_file` | 72 | 61 (85%) | 11 |
| PRISM_GW_C, `read_file` | 11 | 10 (91%) | 1 |
| PRISM_GW_C, `grep` | 1 | 0 | 1 |
| **PRISM_GW_C, all** | **528** | **488 (92%)** | **40** |

**Longest unbroken chains of the identical refused call:**

| Run | Chain |
|---|---|
| `bd-delete-05` PRISM 403 | 42 |
| `bd-delete-06` PRISM 403 | 41 |
| `p3-hidden-12` BASELINE 402 | 41 |
| `bd-move-04` BASELINE 402 | 40 |
| `bd-delete-01` PRISM 401, PRISM 402; `bd-delete-07` BASELINE 403 | 37 |

- **Reads and searches are repeated most** (86–94%).
- **Failed edits are repeated less** (65–85%): the agent sometimes changes the edit, but often not.

## Reading [I]

1. **It is not that the agent cannot find the places.** In type A, the agent is looking at the unfinished line. In type
   B, the error shows it the exact fix. **It stalls at a decision or a precise text-copy step**, then repeats its last
   action.
2. **The refusal text does not change its behaviour** (85–92% repeat).
   - The model sees the same prompt and the same seed, so it tends to produce the same reply. This is exactly what
     duplicate-call re-sampling targets.
   - Context compaction may also have summarised the earlier answer away, so the "in your history" claim may not hold
     at that turn. V2's R1 re-show addresses this. Prompts are logged by hash only, so this is not verifiable from V1
     data.
3. **Type B and C need different help from type A.**
   - B and C: re-sampling plus V2's `edit_lines` (edit by line number, no text copy) and the no-op/parse warnings.
   - A (the agent does not know *what* to write, e.g. after deleting a function with callers): more a model-capability
     limit. Re-sampling may only break it sometimes.
