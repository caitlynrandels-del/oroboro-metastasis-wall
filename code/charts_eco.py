#!/usr/bin/env python3
import os, pickle, glob, json
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import eco, mdb
HERE = os.path.dirname(os.path.abspath(__file__)); AN = os.path.join(HERE, "..", "data", "analysis"); CH = os.path.join(HERE, "..", "charts")
RUNS = os.path.join(HERE, "..", "data", "runs")
SUM = pd.read_csv(os.path.join(AN, "arm_summary.csv")); CM = pd.read_csv(os.path.join(AN, "comparisons.csv"))
# 01 arm comparison
fig, ax = plt.subplots(1, 3, figsize=(17, 5.5))
for j, (k, t) in enumerate((("overt", "P(any overt lesion by month 120)"), ("res", "P(residual reservoir: dormant or sponge-held)"), ("elim", "P(eliminated)"))):
    y = np.arange(len(SUM)); col = ["#888" if a.startswith("v4") else ("#a6c" if a.startswith("S_") else ("#36c" if a.split("_")[0] in ("A", "Alag", "B", "C0") else "#c33")) for a in SUM.arm]
    ax[j].barh(y, SUM[f"p_{k}"], color=col, xerr=[SUM[f"p_{k}"] - SUM[f"p_{k}_lo"], SUM[f"p_{k}_hi"] - SUM[f"p_{k}"]], capsize=2)
    ax[j].set_yticks(y); ax[j].set_yticklabels(SUM.arm if j == 0 else []); ax[j].invert_yaxis(); ax[j].set_title(t, fontsize=10)
fig.suptitle("Linear v4 (grey) vs ecosystem arms (blue: null / tank-fixed / variability only; red: full ecosystem incl. no-wave, async, mixed; purple: single-shock follow-ups), 95% Wilson CIs"); fig.tight_layout(); fig.savefig(os.path.join(CH, "01_arms_vs_v4.png"), dpi=110); plt.close(fig)
# 02 organ shares vs MSK-MET involvement
fig, ax = plt.subplots(1, 5, figsize=(20, 4))
for j, c in enumerate(mdb.CAN):
    orgs = mdb.ORGANS[c]; x = np.arange(4); w = 0.2
    ax[j].bar(x - 1.5 * w, [mdb.TG["organ_share_involvement"][c][o] for o in orgs], w, label="MSK-MET target", color="k")
    for q, (a, cl) in enumerate((("v4_OFF", "#888"), ("C_OFF", "#c33"), ("C_ON", "#f90"))):
        r = SUM[SUM.arm == a].iloc[0]; ax[j].bar(x + (q - 0.5) * w, [r[f"share_{o}[{c}]"] for o in orgs], w, label=a, color=cl)
    ax[j].set_xticks(x); ax[j].set_xticklabels(orgs, rotation=30); ax[j].set_title(c)
ax[0].legend(fontsize=7); fig.suptitle("Organ lesion shares: MSK-MET involvement vs v4 linear vs full ecosystem"); fig.tight_layout(); fig.savefig(os.path.join(CH, "02_organ_shares.png"), dpi=110); plt.close(fig)
# 03 3D tank scatter
fig = plt.figure(figsize=(14, 6.5))
for j, a in enumerate(("C_ON", "D_ON")):
    A = pickle.load(open(os.path.join(RUNS, f"{a}.pkl"), "rb")); ax = fig.add_subplot(1, 2, j + 1, projection="3d")
    P = np.vstack([c["pos"] for c in A["cells"]]); S = np.concatenate([c["st"] for c in A["cells"]]); Lx = np.concatenate([c["lin"] for c in A["cells"]])
    if a.startswith("D"):
        for l in range(5): m = Lx == l; ax.scatter(*P[m].T, s=2, alpha=.4, label=mdb.CAN[l])
    else:
        for s_, cl, nm in ((eco.DORM, "#36c", "dormant"), (eco.OVERT, "#c33", "overt")): m = S == s_; ax.scatter(*P[m].T, s=2, alpha=.4, c=cl, label=nm)
    for o in eco.ORG: ax.text(*eco.GEOM[o][0], o, fontsize=7)
    ax.set_title(f"{a}: settled cells at month 120, pooled over the first 400 tanks per type"); ax.legend(fontsize=7, markerscale=4)
fig.tight_layout(); fig.savefig(os.path.join(CH, "03_tank_3d.png"), dpi=110); plt.close(fig)
# 04 spatial clustering
sp = pd.read_csv(os.path.join(AN, "spatial_clusters.csv"))
fig, ax = plt.subplots(figsize=(8, 4)); y = np.arange(len(sp))
ax.errorbar(sp.ce_ratio_median, y, xerr=[sp.ce_ratio_median - sp.ce_ratio_q25, sp.ce_ratio_q75 - sp.ce_ratio_median], fmt="o")
ax.axvline(1, c="k", ls="--"); ax.set_yticks(y); ax.set_yticklabels(sp.arm); ax.set_xlabel("nearest-neighbour ratio vs uniform (1 = random; <1 clustered); median & IQR")
ax.set_title("Spatial clustering of settled cells per organ (organs with >=5 cells)"); fig.tight_layout(); fig.savefig(os.path.join(CH, "04_spatial_clustering.png"), dpi=110); plt.close(fig)
# 06 locked edges
lk = pd.read_csv(os.path.join(AN, "locked_edges.csv")); cols = ["membrane_closed_12mo", "sponge_saturated_12mo", "hardcap_any", "sponge_locked_store", "niche_closed_12mo", "frozen_dormant_pool", "zero_var_live_edge"]
fig, ax = plt.subplots(figsize=(13, 5)); x = np.arange(len(cols)); w = 0.8 / len(lk)
for q, r in lk.iterrows(): ax.bar(x + q * w, [r[c] for c in cols], w, label=r.arm)
ax.set_xticks(x + 0.4); ax.set_xticklabels(cols, rotation=20); ax.set_ylabel("fraction of tanks"); ax.legend(fontsize=6, ncol=4); ax.set_title("Locked-edge indicators by arm")
fig.tight_layout(); fig.savefig(os.path.join(CH, "06_locked_edges.png"), dpi=110); plt.close(fig)
# 09 decomposition of the v4 -> ecosystem difference
sel = CM[CM.label.isin(["update scheme (sequential stages -> simultaneous snapshot)", "3D coupling + layers (sync)", "joint parameter variability", "mid-run shocks", "v4 linear baseline -> FULL ecosystem", "self-inclusion of newcomers in the concurrent snapshot", "solo tank -> mixed five-lineage tank", "async vs sync (full ecosystem)"])]
fig, ax = plt.subplots(figsize=(10, 4.5)); y = np.arange(len(sel))
for q, (k, cl) in enumerate((("overt", "#c33"), ("elim", "#36c"))):
    ax.errorbar(sel[f"d_{k}"], y + q * 0.25, xerr=[sel[f"d_{k}"] - sel[f"d_{k}_lo"], sel[f"d_{k}_hi"] - sel[f"d_{k}"]], fmt="o", c=cl, label=f"Δ P({k})")
ax.axvline(0, c="k", lw=.6); ax.set_yticks(y + .12); ax.set_yticklabels(sel.label, fontsize=8); ax.legend(); ax.set_title("Paired step-by-step differences (sponge OFF), 95% CI")
fig.tight_layout(); fig.savefig(os.path.join(CH, "09_stepwise_decomposition.png"), dpi=110); plt.close(fig)
print("charts ok")
# 10 piano roll of the MIDI encodings
import mido, json as _j
enc = _j.load(open(os.path.join(HERE, "..", "midi", "encoding_summary.json")))
fig, axs = plt.subplots(len(enc), 1, figsize=(12, 1.6 * len(enc)), sharex=True)
for ax, e in zip(axs, enc):
    mf = mido.MidiFile(os.path.join(HERE, "..", "midi", e["midi"]))
    for tr in mf.tracks[1:]:
        t = 0
        for msg in tr:
            t += msg.time
            if msg.type == "note_on": ax.scatter(t / 480 + 1, msg.note, s=8 + msg.velocity, c=[[msg.velocity / 127, 0.2, 1 - msg.velocity / 127]])
    ax.set_ylabel(e["name"].replace("_", " "), fontsize=6, rotation=0, ha="right"); ax.set_ylim(30, 76)
axs[-1].set_xlabel("month (1 beat = 1 month)"); fig.suptitle("MIDI sonification (pitch = organ, size/colour = velocity = Levy released); an encoding, not a finding", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(CH, "10_midi_piano_roll.png"), dpi=110); plt.close(fig)
print("piano roll ok")
