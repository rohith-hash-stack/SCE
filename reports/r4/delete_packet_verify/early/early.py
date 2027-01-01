"""Early-trigger replay summary: packet turn/trigger vs first call-site edit and deletion; tokens vs N and vs the
deletion-only P (dp/out). argv: DP2_OUT DP_OUT"""
import json, glob, os, sys
NEW, OLD = sys.argv[1], sys.argv[2]
R4 = "/home/user/SCE/reports/r4"
rows = []
for p in sorted(glob.glob(os.path.join(NEW, "P", "*", "PRISM_GW_N", "*.replay.json"))):
    src_arm = p.split("/")[-3]
    rp = json.load(open(p)); run = rp["run"]
    L = [json.loads(x) for x in open(p[:-12] + ".jsonl")]
    O = [json.loads(x) for x in open(glob.glob(f"{R4}/confirm_shard*/{run}.jsonl")[0])]
    task = run.split("__")[0]
    leaf = None
    pk = [(x["turn"], g.get("trigger"), x["output"]) for x in L for g in x.get("gateway") or [] if g["type"] == "delete_packet"]
    t, trig, out = pk[0] if pk else (None, None, "")
    ed = [x for x in O if x.get("tool") == "edit_file" and (x.get("output_head") or "").startswith("edited")
          and not str(x["args"].get("path", "")).startswith("tests/")]
    first_src = ed[0]["turn"] if ed else None
    resolved = json.load(open(glob.glob(f"{R4}/confirm_shard*/{run}.score.json")[0]))["score"]["resolved"]
    n = glob.glob(os.path.join(OLD, "N", src_arm, "PRISM_GW_N", run.replace(src_arm, "PRISM_GW_N") + ".replay.json"))
    old = glob.glob(os.path.join(OLD, "P", src_arm, "PRISM_GW_N", run.replace(src_arm, "PRISM_GW_N") + ".replay.json"))
    pp = [r["prompt"] for r in rp["rows"]]
    pn = [r["prompt"] for r in json.load(open(n[0]))["rows"]] if n else None
    po = [r["prompt"] for r in json.load(open(old[0]))["rows"]] if old else None
    old_turn = None
    if old:
        Lo = [json.loads(x) for x in open(old[0][:-12] + ".jsonl")]
        old_turn = next((x["turn"] for x in Lo for g in x.get("gateway") or [] if g["type"] == "delete_packet"), None)
    rows.append({"run": run, "arm": src_arm, "resolved": resolved, "packet_turn": t, "trigger": trig,
                 "deletion_only_turn": old_turn, "first_source_edit": first_src,
                 "packet_by_first_source_edit": t is not None and first_src is not None and t <= first_src,
                 "homonym_ranges": "_ranges.py:306" in out, "line176": "*sys.orig_argv[1:]]" in out,
                 "no_get_ref": "get_ref`" not in out, "turns": len(pp), "P_sum": sum(pp),
                 "N_sum": sum(pn) if pn else None, "Pold_sum": sum(po) if po else None})
json.dump(rows, open(os.path.join(NEW, "early_summary.json"), "w"), indent=1)
for r in rows:
    print(r["run"], r["arm"][:4], "res" if r["resolved"] else "FAIL", "packet", r["packet_turn"], r["trigger"],
          "| deletion-only", r["deletion_only_turn"], "| first src edit", r["first_source_edit"],
          "| by first edit", r["packet_by_first_source_edit"])
pr = [r for r in rows if r["arm"] == "PRISM_GW_N" and r["N_sum"]]
T = sum(r["turns"] for r in pr)
print("PRISM delete runs", len(pr), "turns", T, "N/turn %.0f  P(deletion-only)/turn %.0f  P(early)/turn %.0f" % (
    sum(r["N_sum"] for r in pr) / T, sum(r["Pold_sum"] for r in pr) / T, sum(r["P_sum"] for r in pr) / T))
