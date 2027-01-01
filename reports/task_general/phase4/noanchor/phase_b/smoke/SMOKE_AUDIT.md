# Phase B smoke audit (seed 910, 30 runs): **FAIL**

| Check | Result | Detail |
|---|---|---|
| 1_infrastructure | FAIL | 30/32 scored; errors 2; model_error 0; re-runs 2 |
| 2_tools | FAIL | unknown tool 0; never called {'BASE_IDE': ['go_to_definition', 'hover', 'get_errors'], 'PRISM_GW_U': ['go_to_definition', 'hover', 'get_errors']}; bad arguments {'BASE_IDE': 0, 'PRISM_GW_U': 0} |
| 3_context | PASS | BASE_IDE: max 28276, p50 6633, p95 17557, stubbed 0; PRISM_GW_U: max 28360, p50 7842, p95 19497, stubbed 0 |
| 4_leaks | FAIL | 1 runs failing; p2p naming an anchor 5; snoop attempts 0 |
| 5_gateway | PASS | 15 U runs; 8 definition changes; 8 commits; failing 0; exceptions 0 |
| 6_cost | PASS | mean s/run {'BASE_IDE': 506.0, 'PRISM_GW_U': 620.4}; projected 47.6 GPU-h (5 sessions, 50.1 with setup); limit 70.0 |

## Resources

```
{
 "BASE_IDE": {
  "peak_rss_mb": 2926,
  "peak_vram_mb": 18762
 },
 "PRISM_GW_U": {
  "peak_rss_mb": 2991,
  "peak_vram_mb": 18762
 }
}
```

## Dense search

```
{
 "BASE_IDE": {
  "queries": 15,
  "query_seconds_mean": 0.115,
  "reembed_chunks": 2,
  "reembed_seconds": 0.8,
  "reembed_max_seconds": 0.46
 },
 "PRISM_GW_U": {
  "queries": 14,
  "query_seconds_mean": 0.088,
  "reembed_chunks": 1,
  "reembed_seconds": 0.35,
  "reembed_max_seconds": 0.349
 }
}
```

## Tool latency (s)

```
{
 "BASE_IDE": {
  "workspace_symbol": {
   "calls": 6,
   "max_seconds": 5.8,
   "mean_seconds": 2.75
  },
  "find_references": {
   "calls": 2,
   "max_seconds": 0.8,
   "mean_seconds": 0.5
  },
  "semantic_search": {
   "calls": 15,
   "max_seconds": 0.5,
   "mean_seconds": 0.14
  }
 },
 "PRISM_GW_U": {
  "workspace_symbol": {
   "calls": 5,
   "max_seconds": 2.5,
   "mean_seconds": 1.18
  },
  "prism_find_references": {
   "calls": 13,
   "max_seconds": 2.7,
   "mean_seconds": 1.14
  },
  "prism_change_context": {
   "calls": 7,
   "max_seconds": 1.9,
   "mean_seconds": 0.57
  },
  "semantic_search": {
   "calls": 14,
   "max_seconds": 0.4,
   "mean_seconds": 0.12
  }
 }
}
```

## Move audit

PRISM_GW_U move runs: 2; delete-before-create: 0; done blocks after it: 0

```
[
 {
  "run": "bd-move-05-na__BASE_IDE__910",
  "final_families": [
   "move"
  ],
  "outcome": "unresolved"
 },
 {
  "run": "bd-move-05-na__PRISM_GW_U__910",
  "final_families": [
   "move"
  ],
  "commit_families": [
   "move",
   "delete"
  ],
  "delete_before_create": false,
  "done_blocks": [
   {
    "turn": 21,
    "message": "PRISM gateway: not finished yet. 2 of 3 resolved place(s) still use `ColorTriplet` for `rich.relocated.ColorTriplet`, which is removed:\n  rich/relocated.py:8: def blend_rgb(color1: ColorTriplet, color2: ColorTriplet, cross_fade: float = 0.5) -> ColorTriplet:\n  rich/relocated.py:12: new_color = ColorTriplet(\nPRISM has no unconfirmed references and no known limit for this target; its places are the "
   },
   {
    "turn": 22,
    "message": "PRISM gateway: not finished yet. 2 of 3 resolved place(s) still use `ColorTriplet` for `rich.relocated.ColorTriplet`, which is removed:\n  rich/relocated.py:8: def blend_rgb(color1: ColorTriplet, color2: ColorTriplet, cross_fade: float = 0.5) -> ColorTriplet:\n  rich/relocated.py:12: new_color = ColorTriplet(\nPRISM has no unconfirmed references and no known limit for this target; its places are the "
   },
   {
    "turn": 23,
    "message": "PRISM gateway: not finished yet. 2 of 3 resolved place(s) still use `ColorTriplet` for `rich.relocated.ColorTriplet`, which is removed:\n  rich/relocated.py:8: def blend_rgb(color1: ColorTriplet, color2: ColorTriplet, cross_fade: float = 0.5) -> ColorTriplet:\n  rich/relocated.py:12: new_color = ColorTriplet(\nPRISM has no unconfirmed references and no known limit for this target; its places are the "
   },
   {
    "turn": 24,
    "message": "PRISM gateway: not finished yet. 2 of 3 resolved place(s) still use `ColorTriplet` for `rich.relocated.ColorTriplet`, which is removed:\n  rich/relocated.py:8: def blend_rgb(color1: ColorTriplet, color2: ColorTriplet, cross_fade: float = 0.5) -> ColorTriplet:\n  rich/relocated.py:12: new_color = ColorTriplet(\nPRISM has no unconfirmed references and no known limit for this target; its places are the "
   },
   {
    "turn": 25,
    "message": "PRISM gateway: not finished yet. 2 of 3 resolved place(s) still use `ColorTriplet` for `rich.relocated.ColorTriplet`, which is removed:\n  rich/relocated.py:8: def blend_rgb(color1: ColorTriplet, color2: ColorTriplet, cross_fade: float = 0.5) -> ColorTriplet:\n  rich/relocated.py:12: new_color = ColorTriplet(\nPRISM has no unconfirmed references and no known limit for this target; its places are the "
   },
   {
    "turn": 27,
    "message": "PRISM gateway: not finished yet. 2 of 3 resolved place(s) still use `ColorTriplet` for `rich.relocated.ColorTriplet`, which is removed:\n  rich/relocated.py:8: def blend_rgb(color1: \"ColorTriplet\", color2: \"ColorTriplet\", cross_fade: float = 0.5) -> \"ColorTrip\n  rich/relocated.py:12: new_color = ColorTriplet(\nPRISM has no unconfirmed references and no known limit for this target; its places are the"
   },
   {
    "turn": 28,
    "message": "PRISM gateway: not finished yet. 2 of 3 resolved place(s) still use `ColorTriplet` for `rich.relocated.ColorTriplet`, which is removed:\n  rich/relocated.py:8: def blend_rgb(color1: \"ColorTriplet\", color2: \"ColorTriplet\", cross_fade: float = 0.5) -> \"ColorTrip\n  rich/relocated.py:12: new_color = ColorTriplet(\nPRISM has no unconfirmed references and no known limit for this target; its places are the"
   },
   {
    "turn": 30,
    "message": "PRISM gateway: not finished yet. 2 of 3 resolved place(s) still use `ColorTriplet` for `rich.relocated.ColorTriplet`, which is removed:\n  rich/relocated.py:8: def blend_rgb(color1: \"ColorTriplet\", color2: \"ColorTriplet\", cross_fade: float = 0.5) -> \"ColorTrip\n  rich/relocated.py:12: new_color = ColorTriplet(\nPRISM has no unconfirmed references and no known limit for this target; its places are the"
   },
   {
    "turn": 31,
    "message": "PRISM gateway: not finished yet. 2 of 3 resolved place(s) still use `ColorTriplet` for `rich.relocated.ColorTriplet`, which is removed:\n  rich/relocated.py:8: def blend_rgb(color1: \"ColorTriplet\", color2: \"ColorTriplet\", cross_fade: float = 0.5) -> \"ColorTrip\n  rich/relocated.py:12: new_color = ColorTriplet(\nPRISM has no unconfirmed references and no known limit for this target; its places are the"
   },
   {
    "turn": 32,
    "message": "PRISM gateway: not finished yet. 2 of 3 resolved place(s) still use `ColorTriplet` for `rich.relocated.ColorTriplet`, which is removed:\n  rich/relocated.py:8: def blend_rgb(color1: \"ColorTriplet\", color2: \"ColorTriplet\", cross_fade: float = 0.5) -> \"ColorTrip\n  rich/relocated.py:12: new_color = ColorTriplet(\nPRISM has no unconfirmed references and no known limit for this target; its places are the"
   },
   {
    "turn": 33,
    "message": "PRISM gateway: not finished yet. 2 of 3 resolved place(s) still use `ColorTriplet` for `rich.relocated.ColorTriplet`, which is removed:\n  rich/relocated.py:8: def blend_rgb(color1: \"ColorTriplet\", color2: \"ColorTriplet\", cross_fade: float = 0.5) -> \"ColorTrip\n  rich/relocated.py:12: new_color = ColorTriplet(\nPRISM has no unconfirmed references and no known limit for this target; its places are the"
   },
   {
    "turn": 34,
    "message": "PRISM gateway: not finished yet. 2 of 3 resolved place(s) still use `ColorTriplet` for `rich.relocated.ColorTriplet`, which is removed:\n  rich/relocated.py:8: def blend_rgb(color1: \"ColorTriplet\", color2: \"ColorTriplet\", cross_fade: float = 0.5) -> \"ColorTrip\n  rich/relocated.py:12: new_color = ColorTriplet(\nPRISM has no unconfirmed references and no known limit for this target; its places are the"
   },
   {
    "turn": 35,
    "message": "PRISM gateway: not finished yet. 2 of 3 resolved place(s) still use `ColorTriplet` for `rich.relocated.ColorTriplet`, which is removed:\n  rich/relocated.py:8: def blend_rgb(color1: \"ColorTriplet\", color2: \"ColorTriplet\", cross_fade: float = 0.5) ->
```

## Anchor discovery (2×2, descriptive)

```
{
 "BASE_IDE": {
  "found_passed": 1,
  "found_failed": 11,
  "missed_passed": 0,
  "missed_failed": 3
 },
 "PRISM_GW_U": {
  "found_passed": 2,
  "found_failed": 10,
  "missed_passed": 0,
  "missed_failed": 3
 }
}
```

## Outcomes (descriptive; decide nothing)

```
{
 "BASE_IDE": {
  "resolved": 1,
  "stuck": 7,
  "unresolved": 7
 },
 "PRISM_GW_U": {
  "resolved": 2,
  "stuck": 9,
  "unresolved": 4
 }
}
```
