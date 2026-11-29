#!/usr/bin/env python3
"""Bio-grounded ecosystem vs schematic ecosystem vs v4. Reads the schematic ecosystem's outputs READ-ONLY.
Writes ../data/analysis/bio_vs_schematic_*.csv, first_site_heldout.csv, effects_bio_vs_schematic.csv. Speculative modeling only."""
import os, glob, pickle, math, json
import numpy as np, pandas as pd
import eco, mdb, fitscore as FS
HERE = os.path.dirname(os.path.abspath(__file__)); AN = os.path.join(HERE, "..", "data", "analysis")
SCH = os.path.abspath(os.path.join(HERE, "..", "..", "oroboro-metastasis-ecosystem")); V4S = os.path.join(HERE, "..", "..", "oroboro-multidb-sim-v4", "data", "sweep")
TG = mdb.TG; CAN = mdb.CAN; rng = np.random.default_rng(11)
COLS = ["cancer", "k", "tank", "overt", "dorm_alive", "sponge_alive", "first_overt_organ", "first_overt_month", "overt_org", "shed"]
def rows_of(d):
    out = {}
    for f in sorted(glob.glob(os.path.join(d, "data", "runs", "*.pkl"))):
        a = os.path.basename(f)[:-4]; x = pickle.load(open(f, "rb")); out[a] = pd.DataFrame(x["rows"])[COLS]; del x
    return out
BIO = rows_of(os.path.join(HERE, "..")); SC = rows_of(SCH)
v4b = pd.read_csv(os.path.join(V4S, "raw_00_baseline.csv.gz")); v4a = pd.read_csv(os.path.join(V4S, "raw_08_layer_ablation.csv.gz"))
V4 = {"v4_OFF": v4b[v4b.condition == "baseline[OFF]"], "v4_ON": v4b[v4b.condition == "baseline[ON]"]}
for k in V4: V4[k] = V4[k].assign(first_overt_organ=V4[k].first_overt_organ.fillna(""))
def fl(m, s): return dict(overt=(m["overt" + s] > 0).values.astype(float), res=((m["dorm_alive" + s] + m["sponge_alive" + s]) > 0).values.astype(float),
                          elim=((m["overt" + s] == 0) & (m["dorm_alive" + s] == 0) & (m["sponge_alive" + s] == 0)).values.astype(float))
# ---- 1. paired bio - schematic per arm (same arm definition, same seeds k, same cancer)
P = []
for a in sorted(set(BIO) & set(SC)):
    m = SC[a].merge(BIO[a], on=["cancer", "k", "tank"], suffixes=("_s", "_b")); r = dict(arm=a, n_pairs=len(m))
    fs, fb = fl(m, "_s"), fl(m, "_b")
    for key in ("overt", "res", "elim"):
        d = fb[key] - fs[key]; se = d.std(ddof=1) / math.sqrt(len(d)); r[f"schem_{key}"] = fs[key].mean(); r[f"bio_{key}"] = fb[key].mean()
        r[f"d_{key}"] = d.mean(); r[f"d_{key}_lo"] = d.mean() - 1.96 * se; r[f"d_{key}_hi"] = d.mean() + 1.96 * se
    P.append(r)
PD = pd.DataFrame(P); PD.to_csv(os.path.join(AN, "bio_vs_schematic_paired.csv"), index=False)
# ---- 2. held-out target: first-site organ shares (never used by v4 calibration loss nor by the bio retune)
def first_tvd(df):
    out = {}
    for c in CAN:
        d = df[(df.cancer == c) & (df.first_overt_organ != "")]; vc = d.first_overt_organ.value_counts(); n = vc.sum()
        tg = TG["organ_share_first_site"][c]; out[c] = 0.5 * sum(abs((vc.get(o, 0) / n if n else 0) - tg[o]) for o in tg) if n else np.nan
    return out
def boot_first(df, B=300):
    g = {c: df[df.cancer == c] for c in CAN}; v = []
    for _ in range(B):
        bs = pd.concat([x.iloc[rng.integers(0, len(x), len(x))] for x in g.values()]); v.append(np.nanmean(list(first_tvd(bs).values())))
    return np.percentile(v, [2.5, 97.5])
F = []
for src, dd in (("v4", V4), ("schematic", SC), ("bio", BIO)):
    for a, df in dd.items():
        if src != "v4" and a not in ("A_OFF", "A_ON", "B_OFF", "B_ON", "C_OFF", "C_ON", "Cnw_OFF", "Cnw_ON", "D_OFF", "D_ON"): continue
        t = first_tvd(df); lo, hi = boot_first(df); F.append(dict(source=src, arm=a, first_tvd_mean=float(np.nanmean(list(t.values()))), lo=lo, hi=hi, **{f"tvd_first[{c}]": t[c] for c in CAN}))
FD = pd.DataFrame(F); FD.to_csv(os.path.join(AN, "first_site_heldout.csv"), index=False)
# ---- 3. effects: same contrast computed in schematic and in bio
cb = pd.read_csv(os.path.join(AN, "comparisons.csv")); cs = pd.read_csv(os.path.join(SCH, "data", "analysis", "comparisons.csv"))
E = cs.merge(cb, on=["a", "b", "label"], suffixes=("_schem", "_bio"))
E = E[["label", "a", "b"] + [f"{p}_{s}" for s in ("schem", "bio") for p in ("d_overt", "d_overt_lo", "d_overt_hi", "d_res", "d_elim", "d_elim_lo", "d_elim_hi")]]
E.to_csv(os.path.join(AN, "effects_bio_vs_schematic.csv"), index=False)
# ---- 4. arm-level fit table (loss with bootstrap CI) side by side
sb = pd.read_csv(os.path.join(AN, "arm_summary.csv")); ss = pd.read_csv(os.path.join(SCH, "data", "analysis", "arm_summary.csv"))
keep = ["arm", "p_overt", "p_overt_lo", "p_overt_hi", "p_res", "p_elim", "first_overt_median", "loss_no_circ", "loss_lo", "loss_hi", "tvd_mean"]
FT = ss[keep].merge(sb[keep], on="arm", how="outer", suffixes=("_schem", "_bio")); FT.to_csv(os.path.join(AN, "fit_bio_vs_schematic.csv"), index=False)
pd.set_option("display.width", 250)
print(FT.round(4).to_string()); print(PD.round(4).to_string()); print(FD.round(4).to_string()); print(E.round(4).to_string())
