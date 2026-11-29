#!/usr/bin/env python3
"""CONSTRUCT analysis: ciliated carpet + strings. Beat synchrony, metachronal wave lock, organ-organ locked edges, effects on clearance
and seeding (paired vs the same arms without the carpet). Speculative; Oroboro construct, loosely grounded; no clinical claims."""
import os, glob, pickle, math, json
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import eco, mdb, cilia, bio
HERE = os.path.dirname(os.path.abspath(__file__)); RUNS = os.path.join(HERE, "..", "data", "runs"); AN = os.path.join(HERE, "..", "data", "analysis"); CH = os.path.join(HERE, "..", "charts")
CA = ["CC_OFF", "CC_ON", "CCnw_OFF", "CCnw_ON", "CCcut_OFF", "CCnoT_OFF", "DCC_OFF"]
RUN = {}; ROW = {}
for a in CA + ["C_OFF", "C_ON", "Cnw_OFF", "Cnw_ON", "D_OFF"]:
    f = os.path.join(RUNS, f"{a}.pkl")
    if os.path.exists(f): x = pickle.load(open(f, "rb")); RUN[a] = pd.DataFrame(x["runs"]); ROW[a] = pd.DataFrame(x["rows"]); del x
def wil(s): lo, hi = mdb.wilson(int(s.sum()), len(s)); return float(s.mean()), lo, hi
# 1 synchrony / wave lock / beat frequency per organ
S = []
for a in [x for x in CA if x in RUN]:
    d = RUN[a]; r = dict(arm=a, tanks=len(d), locked_edges_mean=d.cil_locked_edges.mean(), swept_per_tank=d.cil_swept_total.mean(), frac_tanks_any_sweep=(d.cil_swept_total > 0).mean())
    for o in eco.ORG:
        r[f"R_wave[{o}]"] = d[f"cil_R_{o}"].mean(); r[f"r_sync[{o}]"] = d[f"cil_r_{o}"].mean(); r[f"f_hz[{o}]"] = d[f"cil_f_{o}"].mean()
        r[f"f_hz_sd[{o}]"] = d[f"cil_f_{o}"].std(); r[f"wavelock[{o}]"] = d[f"cil_wavelock_{o}"].mean(); r[f"swept[{o}]"] = d[f"cil_swept_{o}"].mean()
    for c in d.columns:
        if c.startswith("cil_edge_"): r["edgelock[" + c[9:] + "]"] = d[c].astype(float).mean()
    S.append(r)
SD = pd.DataFrame(S); SD.to_csv(os.path.join(AN, "carpet_synchrony.csv"), index=False)
# 2 effects (paired, from comparisons.csv) and lung/brain share changes
CM = pd.read_csv(os.path.join(AN, "comparisons.csv")); EF = CM[CM.label.str.startswith("CARPET")]; EF.to_csv(os.path.join(AN, "carpet_effects.csv"), index=False)
SU = pd.read_csv(os.path.join(AN, "arm_summary.csv")).set_index("arm"); SH = []
for a, b in (("C_OFF", "CC_OFF"), ("C_ON", "CC_ON"), ("Cnw_OFF", "CCnw_OFF"), ("CCcut_OFF", "CC_OFF")):
    if a in SU.index and b in SU.index:
        for col in [c for c in SU.columns if c.startswith("share_lung[") or c.startswith("share_brain[")]:
            SH.append(dict(a=a, b=b, share=col, va=SU.loc[a, col], vb=SU.loc[b, col], diff=SU.loc[b, col] - SU.loc[a, col]))
pd.DataFrame(SH).to_csv(os.path.join(AN, "carpet_share_changes.csv"), index=False)
# 3 synchrony tertile vs outcome (CC_OFF), lineage-level rows merged with tank-level synchrony
TT = []
for a in [x for x in ("CC_OFF", "CC_ON") if x in RUN]:
    m = ROW[a].merge(RUN[a][["tank", "k", "cil_R_mean_motile", "cil_locked_edges", "cil_swept_total"]], on=["tank", "k"])
    m["tert"] = pd.qcut(m.cil_R_mean_motile, 3, labels=["low", "mid", "high"])
    for t, g in m.groupby("tert", observed=True):
        ov = wil((g.overt > 0).values); el = wil(((g.overt == 0) & (g.dorm_alive == 0) & (g.sponge_alive == 0)).values)
        TT.append(dict(arm=a, motile_wave_order=t, n=len(g), R_mean=g.cil_R_mean_motile.mean(), p_overt=ov[0], p_overt_lo=ov[1], p_overt_hi=ov[2], p_elim=el[0], p_elim_lo=el[1], p_elim_hi=el[2], swept=g.cil_swept_total.mean()))
    for nl, g in m.groupby(m.cil_locked_edges.clip(upper=8)):
        ov = wil((g.overt > 0).values); TT.append(dict(arm=a, locked_edges=int(nl), n=len(g), p_overt=ov[0], p_overt_lo=ov[1], p_overt_hi=ov[2]))
pd.DataFrame(TT).to_csv(os.path.join(AN, "carpet_sync_vs_outcome.csv"), index=False)
# charts
if len(SD):
    fig, ax = plt.subplots(1, 2, figsize=(13, 3.8)); x = np.arange(len(eco.ORG)); w = 0.8 / len(SD)
    for i, r in SD.iterrows():
        ax[0].bar(x + i * w, [r[f"R_wave[{o}]"] for o in eco.ORG], w, label=r.arm); ax[1].bar(x + i * w, [r[f"wavelock[{o}]"] for o in eco.ORG], w)
    for a_, t in zip(ax, ("metachronal wave order R (months 61-120)", "P(wave locked >= 12 consecutive months)")): a_.set_xticks(x + 0.4); a_.set_xticklabels(eco.ORG, fontsize=8); a_.set_title(t, fontsize=9)
    ax[0].legend(fontsize=7); fig.suptitle("Ciliated carpet (Oroboro construct): lung and brain carpets are motile (sourced beat frequencies); others are sensory", fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(CH, "17_carpet_synchrony.png"), dpi=110); plt.close(fig)
    ec = [c for c in SD.columns if c.startswith("edgelock[")]
    fig, ax = plt.subplots(figsize=(10, 3.6)); im = ax.imshow(SD[ec].values.astype(float), aspect="auto", cmap="viridis", vmin=0, vmax=1)
    ax.set_yticks(range(len(SD))); ax.set_yticklabels(SD.arm, fontsize=8); ax.set_xticks(range(len(ec))); ax.set_xticklabels([c[9:-1] for c in ec], rotation=50, ha="right", fontsize=7)
    plt.colorbar(im, ax=ax, label="P(tether phase-locked)"); ax.set_title("Organ-organ tethers: locked edges (12-month PLV >= 0.9)", fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(CH, "18_carpet_locked_edges.png"), dpi=110); plt.close(fig)
if len(EF):
    fig, ax = plt.subplots(figsize=(10, 3.8)); y = np.arange(len(EF))
    for k, (key, c) in enumerate((("overt", "#c33"), ("res", "#36c"), ("elim", "#777"))):
        lo = EF[f"d_{key}_lo"] if f"d_{key}_lo" in EF else EF[f"d_{key}"]; hi = EF[f"d_{key}_hi"] if f"d_{key}_hi" in EF else EF[f"d_{key}"]
        ax.errorbar(EF[f"d_{key}"], y + (k - 1) * 0.25, xerr=[EF[f"d_{key}"] - lo, hi - EF[f"d_{key}"]], fmt="o", ms=3, color=c, label=f"P({key})")
    ax.axvline(0, color="k", lw=0.6); ax.set_yticks(y); ax.set_yticklabels(EF.label.str.replace("CARPET: ", ""), fontsize=7); ax.legend(fontsize=7); ax.set_xlabel("paired difference (95% CI)")
    fig.tight_layout(); fig.savefig(os.path.join(CH, "19_carpet_effects.png"), dpi=110); plt.close(fig)
pd.set_option("display.width", 250)
print(SD[["arm", "tanks", "locked_edges_mean", "swept_per_tank", "R_wave[lung]", "R_wave[brain]", "f_hz[lung]", "f_hz[brain]", "wavelock[lung]", "wavelock[brain]", "r_sync[liver]", "r_sync[bone]"]].round(3).to_string())
print(EF[["label", "n_pairs", "d_overt", "d_overt_lo", "d_overt_hi", "d_res", "d_elim", "d_elim_lo", "d_elim_hi"]].round(4).to_string())
print(pd.DataFrame(TT).round(3).to_string()); print("carpet analysis written")
