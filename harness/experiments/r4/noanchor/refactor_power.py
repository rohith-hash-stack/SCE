"""§16.17: task-level sign-flip power (docs/r4/phase3/power.py simulate) at 13% and 20% discordance, 27-96 tasks x 3 seeds, ICC 0.44 (0.2 / 0.6 sensitivity). Run from the repository root."""
import importlib.util, json, numpy as np
spec = importlib.util.spec_from_file_location("power", "docs/r4/phase3/power.py"); P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
rng = np.random.default_rng(P.SEED)
rows=[]
for M in (27, 54, 64, 72, 80, 96):
    for d in (0.13, 0.20):
        for share in (0.75, 0.85, 1.0):
            r = P.simulate(M, 3, d*(1-share), d*share, 0.44, rng)
            rows.append(dict(M=M, S=3, disc=d, share=share, net=round(100*d*(2*share-1),1), disc_pairs=round(M*3*d,1), sf=round(r["primary_sign_flip"],3), obu=round(r["obuchowski"],3)))
for icc in (0.2, 0.6):
    for M in (54,64,72):
        r = P.simulate(M, 3, 0.13*0.15, 0.13*0.85, icc, rng)
        rows.append(dict(M=M,S=3,disc=0.13,share=0.85,icc=icc,sf=round(r["primary_sign_flip"],3)))
json.dump(rows, open("reports/task_general/phase4/noanchor/refactor_inventory/power13.json","w"), indent=1)
for x in rows: print(x)
