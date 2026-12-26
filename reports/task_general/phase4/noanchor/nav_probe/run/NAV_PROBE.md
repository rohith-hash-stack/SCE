# Navigation ablation probe (91 pilot tasks x 3 outline variants x 2 file orders)

**NO-GO** - NO-GO: no cards; arm U and BASE_IDE both use outline variant a_bare.

Calls answered 546/546; parse failures {'a_bare': 0.0, 'b_docstring': 0.016, 'c_cards': 0.011}; truncated 0.

| check | pass |
|---|---|
| c_beats_b_sign | False |
| c_beats_a_sign | False |
| gain_vs_b_at_least_0.05 | False |
| pick3_guardrail | True |
| parse_failures_at_most_5pct | True |

### all (n = 91)

| variant | Pick@1 | Pick@3 |
|---|---|---|
| a_bare | 0.269 | 0.44 |
| b_docstring | 0.297 | 0.44 |
| c_cards | 0.302 | 0.456 |

| paired (Pick@1, per task, mean of 2 orders) | wins | losses | sign p |
|---|---|---|---|
| c_cards vs b_docstring | 6 | 4 | 0.7539 |
| c_cards vs a_bare | 5 | 1 | 0.2188 |
| b_docstring vs a_bare | 6 | 4 | 0.7539 |

### gold_has_docstring (n = 41)

| variant | Pick@1 | Pick@3 |
|---|---|---|
| a_bare | 0.341 | 0.512 |
| b_docstring | 0.415 | 0.524 |
| c_cards | 0.378 | 0.5 |

| paired (Pick@1, per task, mean of 2 orders) | wins | losses | sign p |
|---|---|---|---|
| c_cards vs b_docstring | 1 | 3 | 0.625 |
| c_cards vs a_bare | 2 | 0 | 0.5 |
| b_docstring vs a_bare | 4 | 0 | 0.125 |

### gold_no_docstring (n = 50)

| variant | Pick@1 | Pick@3 |
|---|---|---|
| a_bare | 0.21 | 0.38 |
| b_docstring | 0.2 | 0.37 |
| c_cards | 0.24 | 0.42 |

| paired (Pick@1, per task, mean of 2 orders) | wins | losses | sign p |
|---|---|---|---|
| c_cards vs b_docstring | 5 | 1 | 0.2188 |
| c_cards vs a_bare | 3 | 1 | 0.625 |
| b_docstring vs a_bare | 2 | 4 | 0.6875 |

### gold_file_in_top5 (n = 78)

| variant | Pick@1 | Pick@3 |
|---|---|---|
| a_bare | 0.314 | 0.513 |
| b_docstring | 0.346 | 0.513 |
| c_cards | 0.353 | 0.532 |

| paired (Pick@1, per task, mean of 2 orders) | wins | losses | sign p |
|---|---|---|---|
| c_cards vs b_docstring | 6 | 4 | 0.7539 |
| c_cards vs a_bare | 5 | 1 | 0.2188 |
| b_docstring vs a_bare | 6 | 4 | 0.7539 |

### gold_file_ge20_functions (n = 60)

| variant | Pick@1 | Pick@3 |
|---|---|---|
| a_bare | 0.25 | 0.417 |
| b_docstring | 0.275 | 0.4 |
| c_cards | 0.308 | 0.425 |

| paired (Pick@1, per task, mean of 2 orders) | wins | losses | sign p |
|---|---|---|---|
| c_cards vs b_docstring | 6 | 2 | 0.2891 |
| c_cards vs a_bare | 5 | 0 | 0.0625 |
| b_docstring vs a_bare | 4 | 3 | 1.0 |

### not_trimmed (n = 82)

| variant | Pick@1 | Pick@3 |
|---|---|---|
| a_bare | 0.268 | 0.439 |
| b_docstring | 0.299 | 0.439 |
| c_cards | 0.305 | 0.457 |

| paired (Pick@1, per task, mean of 2 orders) | wins | losses | sign p |
|---|---|---|---|
| c_cards vs b_docstring | 6 | 4 | 0.7539 |
| c_cards vs a_bare | 5 | 1 | 0.2188 |
| b_docstring vs a_bare | 6 | 4 | 0.7539 |

### Audits

- Gold functions: 184 (160 present), 70 with a docstring; 25 had the `digest.py:1604` leading-letter loss in their card input (tasks: bd-delete-10, bd-move-04-na, bd-move-05-na, bd-move-07-na, bd-signature-02, bd-signature-03, bd-signature-08, bf-aiohttp-0373445e, bf-aiohttp-5d49a2be, bf-aiohttp-9332972c, bf-aiohttp-ced8133e, bf-aiohttp-e11d2836, bf-arrow-403c29fd, bf-marshmallow-65374df0, bf-marshmallow-8f493e66, bf-packaging-b1c439b0, bf-rich-59b1aca6, bf-rich-5a999f49).
- Trimmed tasks (> 16000 est. tokens): 9; a gold function dropped in 0 (none).
