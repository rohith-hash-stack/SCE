"""Replay confirmation runs (their recorded replies) through PRISM_GW_N's gateway, with (P) or without (N) the
Delete-packet prototype. argv: CLONES OUT VARIANT(N|P) JOBS RUN..."""
import sys, json, os
from multiprocessing import Pool
sys.path[:0] = ["/home/user/SCE", "/home/user/SCE/src", "/home/user/SCE/docs/r4/output_audit"]
import replay_menu as RM
RM.TASKS = {t["id"]: t for t in json.load(open("/home/user/SCE/harness/experiments/r4/breadth/tasks_v4.json"))["tasks"]}
g = RM.glob.glob
RM.glob.glob = lambda p: g(p.replace("v3_main_shard[1-6]", "confirm_shard[1-6]"))


def job(a):
    clones, out, variant, run = a
    from harness.experiments.r3 import runner
    if variant == "P":
        orig = runner.loop_fix_gateway

        def lf(gateway, layer):
            orig(gateway, layer)
            gateway.delete_packet = True
            gateway.symbol_facts = layer.symbol_facts
            gateway.capture_delete_facts()
        runner.loop_fix_gateway = lf
    o = os.path.join(out, variant, run.split("__")[1])
    return RM.one((clones, o, run, "PRISM_GW_N"))


if __name__ == "__main__":
    clones, out, variant, jobs = sys.argv[1:5]
    with Pool(int(jobs), maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(job, [(clones, out, variant, r) for r in sys.argv[5:]]):
            print(variant, r, flush=True)
