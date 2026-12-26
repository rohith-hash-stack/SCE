"""SYNTHETIC fixture (not a run): a V2-shaped turn log built from the code's own message wording, to exercise every
branch of smoke_evidence. The turn-1 prompt_sha is computed from the real V2 system prompt."""
import hashlib, json, os, sys, tempfile
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "/home/user/SCE", "/home/user/SCE/src"]
import smoke_evidence as se
from harness.experiments.r3.loop import system_prompt
from harness.experiments.r4.done_gate import DoneGate  # noqa: F401  (import check only)
tasks = {t["id"]: t for t in json.load(open("/home/user/SCE/harness/experiments/r4/breadth/tasks.json"))["tasks"]}
d = tempfile.mkdtemp(prefix="evsyn_")
os.makedirs(f"{d}/final_state")
def sha(arm, tid):
    m = [{"role": "system", "content": system_prompt(arm, False, True, True)}, {"role": "user", "content": tasks[tid]["prompt"]}]
    return hashlib.sha256(json.dumps(m, ensure_ascii=False).encode()).hexdigest()
def write(rid, turns, summary, resolved):
    tid, arm, seed = rid.split("__")
    open(f"{d}/{rid}.jsonl", "w").writelines(json.dumps(t) + "\n" for t in turns)
    json.dump({"run": rid, "harness_version": 2, "end": "done", "turns": len(turns), **summary}, open(f"{d}/{rid}.json", "w"))
    json.dump({"score": {"resolved": resolved}}, open(f"{d}/{rid}.score.json", "w"))
    json.dump({"python_executable_version": "3.12.13", "uv": "uv 0.13.10"}, open(f"{d}/final_state/{rid}.env.json", "w"))
chal = ("Done not yet accepted: the task's checks pass, but names used by code you moved or changed are now bound "
        "differently than at the start:\nChanged (each now refers to a different object):\n- `ColorTriplet` in "
        "rich/color.py\nIf these are intended, call done again; otherwise fix them and then call done.")
b = "bd-move-05__BASELINE_LSP__501"
write(b, [
    {"turn": 1, "prompt_sha": sha("BASELINE_LSP", "bd-move-05"), "tool": "read_file", "args": {"path": "a.py"}, "output_head": "a.py ..."},
    {"turn": 2, "tool": "read_file", "args": {"path": "a.py"}, "loop_refused": True, "reshow": True, "repeat_of_turn": 1,
     "output_head": "not answered again: ... Its answer is repeated below once, and kept in your history;"},
    {"turn": 3, "tool": "read_file", "args": {"path": "a.py"}, "loop_refused": True, "repeat_of_turn": 1, "recovery_note": True, "output_head": "not answered again ..."},
    {"turn": 4, "tool": "edit_lines", "args": {"path": "a.py", "start": 3, "end": 4}, "refresh": {"changed": []},
     "output_head": "not changed [stale]: lines 3-4 of a.py no longer read `expected`; that text is now at 5-6"},
    {"turn": 5, "tool": "edit_file", "args": {"path": "a.py"}, "refresh": {"changed": ["a.py"]}, "output_head": "edited a.py"},
    {"turn": 6, "tool": "done", "args": {}, "gate": {"accepted": False, "message": chal}, "output_head": chal[:300]},
    {"turn": 7, "tool": "read_file", "args": {"path": "rich/color.py"}, "output_head": "..."},
    {"turn": 8, "tool": "done", "args": {}, "gate": {"accepted": True, "message": "done"}, "output_head": "done"}],
    {"recovery": {"notes": 1, "recovered": 1}}, True)
g = "bd-signature-07__PRISM_GW_C__501"
write(g, [
    {"turn": 1, "prompt_sha": sha("PRISM_GW_C", "bd-signature-07"), "tool": "prism_find_references", "args": {},
     "output_head": "13 resolved place(s)", "gateway": [{"type": "worklist", "possible_open": 2, "limits": 0}]},
    {"turn": 2, "tool": "done", "args": {}, "gateway_blocked": True, "output_head": "PRISM gateway: not finished yet. 0 of 13 resolved place(s)... 2 possible reference(s) PRISM could not confirm",
     "gateway": [{"type": "block_done", "possible_open": 2, "limits": 0}, {"type": "stall"}], "loop_refused": True}],
    {"gateway": {"target": "x", "places": 13, "start_places": ["f:%d" % i for i in range(13)]}}, False)
doc = se.collect(d, "/home/user/SCE", 2)
r = {x["run"]: x for x in doc["runs"]}
B, G = r[b], r[g]
checks = {
 "version_all_2": doc["all_expected_version"],
 "turn1_prompt_v2_verified": B["prompt"]["turn1_prompt_matches_v2"] and not B["prompt"]["turn1_prompt_matches_v1"],
 "edit_lines_offered_in_v2_prompt": B["prompt"]["v2_system_prompt_has_edit_lines"],
 "baseline_v2_prompt_no_prism": B["prompt"]["v2_system_prompt_prism_terms"] == 0,
 "r1_refusals": B["r1"]["refusal_turns"] == [2, 3] and B["r1"]["reshow_turns"] == [2] and B["r1"]["max_reshows_of_one_answer"] == 1,
 "r1_note": B["r1"]["recovery_note_turns"] == [3] and B["r1"]["old_wording_occurrences"] == 0,
 "r5_edit_lines": B["r5"]["edit_lines_calls"] == 1 and B["r5"]["refused"][0]["categories"] == ["[stale]"] and not B["r5"]["refused_but_files_changed"],
 "r3_challenge": len(B["r3"]["challenges"]) == 1 and B["r3"]["challenges"][0]["findings"] == ["`ColorTriplet` in rich/color.py"]
                 and B["r3"]["challenges"][0]["next_done"]["accepted"] is True and not B["r3"]["challenges"][0]["prism_terms"],
 "isolation_clean": B["isolation"]["hits"] == [],
 "r2_possible": G["r2_r7"]["possible_open_reported"] == [2] and G["r2_r7"]["limits_reported"] == [0] and len(G["r2_r7"]["start_places"]) == 13,
 "r2_wording": G["r2_r7"]["resolved_wording_in_heads"] == 2 and G["r2_r7"]["possible_wording_in_heads"] == 1,
 "r1_stall_on_refusal_detected": G["r1"]["gateway_stall_on_refusal_turns"] == [2],
 "python_recorded": B["python"] == "3.12.13",
}
print(json.dumps(checks, indent=1)); print(se.summary_md(doc))
sys.exit(0 if all(checks.values()) else 1)
