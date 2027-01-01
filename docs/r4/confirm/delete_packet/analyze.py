"""Summarise the Delete-packet replay. argv: OUT_DIR"""
import json, glob, os, sys, statistics as st
OUT = sys.argv[1]
R4 = "/home/user/SCE/reports/r4"
LEAF = {"bd-delete-01": "get_type_ref", "bd-delete-05": "_coerce_version", "bd-delete-08": "_get_args_for_reloading"}


def load(variant, src_arm, run):
    task, _a, seed = run.split("__")
    d = os.path.join(OUT, variant, src_arm, "PRISM_GW_N")
    p = os.path.join(d, f"{task}__PRISM_GW_N__{seed}")
    if not os.path.exists(p + ".replay.json"):
        return None, None
    return [json.loads(x) for x in open(p + ".jsonl")], json.load(open(p + ".replay.json"))


def is_test(f):
    return f.startswith("tests/") or "/tests/" in f or f.split("/")[-1].startswith("test_")


failed = sorted(os.path.basename(f)[:-11] for f in glob.glob(f"{R4}/confirm_shard*/bd-delete-0[158]__*.score.json")
                if not json.load(open(f))["score"]["resolved"])
rows = []
for run in failed:
    task, arm, seed = run.split("__")
    L, rep = load("P", arm, run)
    orig = [json.loads(x) for x in open(glob.glob(f"{R4}/confirm_shard*/{run}.jsonl")[0])]
    leaf = LEAF[task]
    packet = [(x["turn"], x["output"]) for x in L for g in x.get("gateway") or [] if g["type"] == "delete_packet"]
    tnotes = [(x["turn"], x["output"]) for x in L for g in x.get("gateway") or [] if g["type"] == "timeout_source_diff"]
    checks = [(x["turn"], x["output"]) for x in L for g in x.get("gateway") or [] if g["type"] == "self_edit_checklist"]
    edits = [x for x in orig if x.get("tool") == "edit_file" and (x.get("output_head") or "").startswith("edited")]
    deleted = next((x["turn"] for x in edits if f"def {leaf}" in str(x["args"].get("old", ""))), None)
    callsite = [x["turn"] for x in edits if f"def {leaf}" not in str(x["args"].get("old", ""))
                and not is_test(str(x["args"].get("path", "")))]
    timeouts = [x["turn"] for x in orig if x.get("tool") == "run_tests" and "exit 124" in (x.get("output_head") or "")]
    pt, ptext = packet[0] if packet else (None, "")
    r = {"run": run, "arm": arm, "turns": len(L), "deleted_turn": deleted, "packet_turn": pt,
         "packet_tokens_chars": len(ptext[ptext.find("PRISM gateway: `"):]) if ptext else 0,
         "first_callsite_edit": callsite[0] if callsite else None,
         "callsite_edits_before_packet": sum(1 for t in callsite if pt is None or t < pt),
         "callsite_edits_after_packet": sum(1 for t in callsite if pt is not None and t > pt),
         "body_whole": bool(ptext) and "more line(s)" not in ptext,
         "timeouts_logged": timeouts, "timeout_note_turns": [t for t, _ in tnotes],
         "checklist_turns": [t for t, _ in checks],
         "checklist_whole": all("more line(s)" not in o for _, o in checks) if checks else None}
    if task == "bd-delete-01":
        r["deps_listed"] = [n for n in ("get_origin", "get_args", "is_generic_alias", "typing_objects", "_repr",
                                        "display_as_type") if f"`{n}`" in ptext or f".{n}`" in ptext]
        r["get_ref_in_packet"] = "get_ref`" in ptext or " get_ref(" in ptext
        r["arg_refs_branch_shown"] = "arg_refs.append(arg_ref)" in ptext
        subs = [x["turn"] for x in edits if "get_ref(" in str(x["args"].get("new", "")).replace("get_type_ref(", "")]
        r["first_get_ref_substitution"] = subs[0] if subs else None
    if task == "bd-delete-05":
        r["homonym_listed"] = "src/packaging/_ranges.py:306" in ptext
    if task == "bd-delete-08":
        r["branch_176_shown"] = "return [sys.executable, *sys.orig_argv[1:]]" in ptext
        r["own_edit_flagged"] = "sys.argv" in ptext[ptext.find("Your edits so far"):] if "Your edits so far" in ptext else False
        r["timeout_note_names_caller"] = any("sys.argv" in o for _, o in tnotes)
    rows.append(r)

# token budget: all 90 PRISM_GW_N runs, P against N (N replayed only where P added a note; elsewhere P's outputs are
# N's by construction, checked by the absence of any D1-D3 intervention)
tok = []
for p in sorted(glob.glob(os.path.join(OUT, "P", "PRISM_GW_N", "PRISM_GW_N", "*.replay.json"))):
    rp = json.load(open(p))
    run = rp["run"]
    L = [json.loads(x) for x in open(p[:-12] + ".jsonl")]
    new = [g["type"] for x in L for g in x.get("gateway") or [] if g["type"] in ("delete_packet", "timeout_source_diff")]
    _Ln, rn = load("N", "PRISM_GW_N", run)
    if new and rn is None:
        continue
    pn = [r["prompt"] for r in rn["rows"]] if new else [r["prompt"] for r in rp["rows"]]
    pp = [r["prompt"] for r in rp["rows"]]
    tok.append({"run": run, "family": rp["family"], "turns": len(pp), "new_notes": len(new),
                "packet": new.count("delete_packet"), "timeout": new.count("timeout_source_diff"),
                "N_sum": sum(pn), "P_sum": sum(pp), "N_turns": len(pn), "max_extra": max([a - b for a, b in zip(pp, pn)] or [0])})
out = {"failed": rows, "tokens": tok}
json.dump(out, open(os.path.join(OUT, "summary.json"), "w"), indent=1)
for r in rows:
    print(json.dumps(r))
if tok:
    N = sum(t["N_sum"] for t in tok); P = sum(t["P_sum"] for t in tok); T = sum(t["turns"] for t in tok)
    print(f"runs {len(tok)} turns {T}  N/turn {N / T:.0f}  P/turn {P / T:.0f}  +{(P - N) / T:.0f} ({(P - N) / N * 100:+.2f}%)")
    for fam in sorted({t["family"] for t in tok}):
        s = [t for t in tok if t["family"] == fam]
        n_ = sum(t["N_sum"] for t in s); p_ = sum(t["P_sum"] for t in s); t_ = sum(t["turns"] for t in s)
        print(f"  {fam}: runs {len(s)}  N/turn {n_ / t_:.0f}  P/turn {p_ / t_:.0f}  ({(p_ - n_) / n_ * 100:+.2f}%)  "
              f"runs with a note {sum(1 for t in s if t['new_notes'])}")
    print("runs with notes:", [(t["run"], t["packet"], t["timeout"], t["max_extra"]) for t in tok if t["new_notes"]])
