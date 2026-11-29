#!/usr/bin/env python3
"""Analysis of the ecosystem run. Writes ../data/analysis/*.csv|json and ../charts/*.png. Speculative modeling only."""
import os, sys, json, pickle, math, glob
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import eco, mdb, fitscore as FS
HERE = os.path.dirname(os.path.abspath(__file__)); RUNS = os.path.join(HERE, "..", "data", "runs")
AN = os.path.join(HERE, "..", "data", "analysis"); CH = os.path.join(HERE, "..", "charts"); os.makedirs(AN, exist_ok=True); os.makedirs(CH, exist_ok=True)
V4 = os.path.join(HERE, "..", "..", "oroboro-multidb-sim-v4", "data", "sweep")
TG = mdb.TG; CAN = mdb.CAN; rng = np.random.default_rng(20261128)
KN = {}
def wil(x, n): lo, hi = mdb.wilson(int(x), int(n)); return lo, hi
def flags(df):
    return dict(overt=(df.overt > 0).values, res=((df.dorm_alive + df.sponge_alive) > 0).values,
                elim=((df.overt == 0) & (df.dorm_alive == 0) & (df.sponge_alive == 0)).values, dorm=(df.dorm_alive > 0).values)
# ------------------------------------------------ load
def _slim(x):   # memory: drop per-run shading arrays (analysed separately in analyze_shading.py)
    for r in x["runs"]:
        for kk in ("shade_tr", "shade_cm", "levy_band", "vox_band_cm", "shade_sig"): r.pop(kk, None)
    return x
ARM = {}
for f in sorted(glob.glob(os.path.join(RUNS, "*.pkl"))):
    a = os.path.basename(f)[:-4]; ARM[a] = _slim(pickle.load(open(f, "rb")))
rows = pd.concat([pd.DataFrame(v["rows"]) for v in ARM.values()], ignore_index=True)
runs = pd.concat([pd.DataFrame(v["runs"]) for v in ARM.values()], ignore_index=True)
pars = pd.concat([pd.DataFrame(v["params"]) for v in ARM.values()], ignore_index=True)
v4b = pd.read_csv(os.path.join(V4, "raw_00_baseline.csv.gz")); v4a = pd.read_csv(os.path.join(V4, "raw_08_layer_ablation.csv.gz"))
V4REF = {"v4_OFF": v4b[v4b.condition == "baseline[OFF]"], "v4_ON": v4b[v4b.condition == "baseline[ON]"],
         "v4_allL_OFF": v4a[v4a.condition == "all[OFF]"], "v4_allL_ON": v4a[v4a.condition == "all[ON]"]}
for k, d in V4REF.items(): V4REF[k] = d.assign(ov60=(d.first_overt_month > 0) & (d.first_overt_month <= 60), first_overt_organ=d.first_overt_organ.fillna(""))
def armdf(a): return V4REF[a] if a in V4REF else rows[rows.arm == a]
# ------------------------------------------------ evaluation vs public-data targets (same basis for v4 and eco; circ_loss term omitted: see RESULTS_SUMMARY)
def evaluate(df):
    A = {}
    for c in CAN:
        d = df[df.cancer == c]; orgs = mdb.ORGANS[c]
        oc = np.array([[int(x) for x in s.split("|")] for s in d.overt_org]) if len(d) else np.zeros((0, 4), int)
        les = oc.sum(0); tot = int(les.sum()); inv = oc[d.overt.values > 0] > 0; nk = inv.sum(1)
        A[c] = dict(p_dtc=float((d.dorm_alive > 0).mean()), p_ov60=float(d.ov60.mean()), p_ov120=float((d.overt > 0).mean()),
                    share={o: (les[i] / tot if tot else float("nan")) for i, o in enumerate(orgs)},
                    frac_ge2=float((nk >= 2).mean()) if len(nk) else float("nan"))
    ever = df.ever_dorm_cells.sum() / max(1, df.shed.sum())
    z = FS.terms(A, dict(circ_loss=FS.PRI["T_CIRC_LOSS"], ever_dorm=ever)); z.pop("circ_loss")
    return float(np.mean([v * v for v in z.values()])), z, A
def boot_loss(df, B=200):
    out = []
    g = {c: df[df.cancer == c] for c in CAN}
    for _ in range(B):
        bs = pd.concat([x.iloc[rng.integers(0, len(x), len(x))] for x in g.values()]); out.append(evaluate(bs)[0])
    return np.percentile(out, [2.5, 97.5])
def first_med(df):
    x = df.first_overt_month[df.first_overt_month > 0].values
    if len(x) == 0: return float("nan"), (float("nan"), float("nan"))
    bs = [np.median(x[rng.integers(0, len(x), len(x))]) for _ in range(500)]
    return float(np.median(x)), tuple(np.percentile(bs, [2.5, 97.5]))
order = ["v4_OFF", "v4_ON", "v4_allL_OFF", "v4_allL_ON", "A_OFF", "A_ON", "Alag_OFF", "B_OFF", "B_ON", "C0_OFF", "C0_ON", "C_OFF", "C_ON", "Cnw_OFF", "Cnw_ON", "Dnw_OFF", "Dnw_ON", "Cas_OFF", "Cas_ON", "D_OFF", "D_ON"] + [f"S_{t}_{s}" for s in ("OFF", "ON") for t in ("inflammation", "perm_shift", "immune_dip", "seed_wave", "param_jump")]
order += ["CC_OFF", "CC_ON", "CCnw_OFF", "CCnw_ON", "CCcut_OFF", "CCnoT_OFF", "DCC_OFF"]
order = [a for a in order if a in V4REF or a in ARM]
S = []
for a in order:
    d = armdf(a); F = flags(d); n = len(d); s = dict(arm=a, n_rows=n)
    for k, v in F.items(): s[f"p_{k}"] = v.mean(); s[f"p_{k}_lo"], s[f"p_{k}_hi"] = wil(v.sum(), n)
    s["first_overt_median"], ci = first_med(d); s["first_lo"], s["first_hi"] = ci
    L, z, A = evaluate(d); s["loss_no_circ"] = L; s["loss_lo"], s["loss_hi"] = boot_loss(d)
    s["tvd_mean"] = float(np.mean([z[f"tvd[{c}]"] * FS.TOL["tvd"] for c in CAN]))
    s["shed_mean"] = d.shed.mean(); s["p_shed0"] = (d.shed == 0).mean(); s["ever_dorm_frac"] = d.ever_dorm_cells.sum() / max(1, d.shed.sum())
    s["overt_mean"] = d.overt.mean(); s["reservoir_cells_mean"] = (d.dorm_alive + d.sponge_alive).mean()
    if a in ARM: s.update(seeds_per_type=ARM[a]["meta"]["seeds_per_type"], stop=ARM[a]["meta"]["stop"], runtime_s=round(ARM[a]["meta"]["runtime_s"]),
                          verify=f"{ARM[a]['ver']['bad']}/{ARM[a]['ver']['n']}", desc=ARM[a]["meta"]["desc"])
    for c in CAN:
        dc = d[d.cancer == c]; s[f"p_overt[{c}]"] = (dc.overt > 0).mean(); s[f"p_elim[{c}]"] = flags(dc)["elim"].mean()
        for o, v in A[c]["share"].items(): s[f"share_{o}[{c}]"] = v
    for k, v in z.items(): s[f"z_{k}"] = v
    S.append(s)
SUM = pd.DataFrame(S); SUM.to_csv(os.path.join(AN, "arm_summary.csv"), index=False)
# ------------------------------------------------ pairwise differences (paired on cancer,k where both have the same seeds)
def _fl(m, s):
    return dict(overt=(m["overt" + s] > 0).values.astype(float), res=((m["dorm_alive" + s] + m["sponge_alive" + s]) > 0).values.astype(float),
                elim=((m["overt" + s] == 0) & (m["dorm_alive" + s] == 0) & (m["sponge_alive" + s] == 0)).values.astype(float))
def paired(a, b):
    cols = ["cancer", "k", "overt", "dorm_alive", "sponge_alive"]
    m = armdf(a)[cols].merge(armdf(b)[cols], on=["cancer", "k"], suffixes=("_a", "_b")); out = dict(a=a, b=b, n_pairs=len(m))
    fa, fb = _fl(m, "_a"), _fl(m, "_b")
    for key in ("overt", "res", "elim"):
        dlt = fb[key] - fa[key]; se = dlt.std(ddof=1) / math.sqrt(len(dlt)); out[f"d_{key}"] = dlt.mean(); out[f"d_{key}_lo"] = dlt.mean() - 1.96 * se; out[f"d_{key}_hi"] = dlt.mean() + 1.96 * se
    return out
def unpaired(a, b):
    da, db = armdf(a), armdf(b); out = dict(a=a, b=b, n_a=len(da), n_b=len(db))
    for key in ("overt", "res", "elim"):
        pa, pb = flags(da)[key].mean(), flags(db)[key].mean(); se = math.sqrt(pa * (1 - pa) / len(da) + pb * (1 - pb) / len(db))
        out[f"d_{key}"] = pb - pa; out[f"d_{key}_lo"] = pb - pa - 1.96 * se; out[f"d_{key}_hi"] = pb - pa + 1.96 * se
    return out
CMP = [("v4_OFF", "A_OFF", "update scheme (sequential stages -> simultaneous snapshot)", paired), ("v4_ON", "A_ON", "update scheme, sponge ON", paired),
       ("Alag_OFF", "A_OFF", "self-inclusion of newcomers in the concurrent snapshot", paired),
       ("v4_allL_OFF", "B_OFF", "v4 all-layers -> 3D tank with all layers + coupling", paired), ("v4_allL_ON", "B_ON", "same, sponge ON", paired),
       ("A_OFF", "B_OFF", "3D coupling + layers (sync)", paired), ("A_ON", "B_ON", "3D coupling + layers, ON", paired),
       ("B_OFF", "C0_OFF", "joint parameter variability", paired), ("B_ON", "C0_ON", "joint variability, ON", paired),
       ("C0_OFF", "C_OFF", "mid-run shocks", paired), ("C0_ON", "C_ON", "mid-run shocks, ON", paired),
       ("v4_OFF", "C_OFF", "v4 linear baseline -> FULL ecosystem", paired), ("v4_ON", "C_ON", "v4 linear baseline -> FULL ecosystem, ON", paired),
       ("C_OFF", "C_ON", "sponge ON-OFF inside the full ecosystem", paired), ("v4_OFF", "v4_ON", "sponge ON-OFF in v4", paired),
       ("C_OFF", "Cas_OFF", "async vs sync (full ecosystem)", paired), ("C_ON", "Cas_ON", "async vs sync, ON", paired),
       ("C_OFF", "D_OFF", "solo tank -> mixed five-lineage tank", paired), ("C_ON", "D_ON", "solo -> mixed, ON", paired), ("D_OFF", "D_ON", "sponge ON-OFF in mixed tank", paired)]
for _sp in ("OFF", "ON"):
    for _ty in ("inflammation", "perm_shift", "immune_dip", "seed_wave", "param_jump"): CMP.append((f"C0_{_sp}", f"S_{_ty}_{_sp}", f"only {_ty} shocks vs none ({_sp})", paired))
    CMP.append((f"C0_{_sp}", f"Cnw_{_sp}", f"all shocks except seed waves vs none ({_sp})", paired)); CMP.append((f"Cnw_{_sp}", f"C_{_sp}", f"adding seed waves to the other shocks ({_sp})", paired))
CMP += [("v4_OFF", "Cnw_OFF", "v4 linear -> full ecosystem WITHOUT seed waves", paired), ("v4_ON", "Cnw_ON", "v4 linear -> full ecosystem without seed waves, ON", paired),
        ("Cnw_OFF", "Cnw_ON", "sponge ON-OFF in full ecosystem without seed waves", paired),
        ("Cnw_OFF", "Dnw_OFF", "solo -> mixed tank, both without seed waves", paired), ("Cnw_ON", "Dnw_ON", "solo -> mixed, without seed waves, ON", paired)]
CMP += [("C_OFF", "CC_OFF", "CARPET: adding the ciliated carpet + strings (OFF)", paired), ("C_ON", "CC_ON", "CARPET: adding carpet + strings (ON)", paired),
        ("Cnw_OFF", "CCnw_OFF", "CARPET: adding carpet, no seed waves (OFF)", paired), ("Cnw_ON", "CCnw_ON", "CARPET: adding carpet, no seed waves (ON)", paired),
        ("CCcut_OFF", "CC_OFF", "CARPET: connecting the strings (cut -> intact)", paired), ("CCnoT_OFF", "CC_OFF", "CARPET: adding organ-organ tethers", paired),
        ("C_OFF", "CCcut_OFF", "CARPET: carpet with strings cut vs no carpet", paired), ("D_OFF", "DCC_OFF", "CARPET: mixed tank + carpet", paired),
        ("CC_OFF", "CC_ON", "CARPET: sponge ON-OFF with carpet", paired)]
CM = []
for a, b, lab, fn in CMP:
    if (a in ARM or a in V4REF) and (b in ARM or b in V4REF): r = fn(a, b); r["label"] = lab; CM.append(r)
CMd = pd.DataFrame(CM); CMd.to_csv(os.path.join(AN, "comparisons.csv"), index=False)
print(SUM[["arm", "n_rows", "p_overt", "p_overt_lo", "p_overt_hi", "p_res", "p_elim", "first_overt_median", "loss_no_circ", "tvd_mean"]].round(4).to_string())
print(CMd[["label", "n_pairs", "d_overt", "d_overt_lo", "d_overt_hi", "d_res", "d_elim", "d_elim_lo", "d_elim_hi"]].round(4).to_string())
pickle.dump(dict(SUM=SUM, CM=CMd), open(os.path.join(AN, "_stage1.pkl"), "wb"))
