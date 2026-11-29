#!/usr/bin/env python3
"""CELL SHADING analysis (PROVISIONAL, observational; see CELL_SHADING.md). Band distributions and transitions per organ and arm,
Levy weight by band, voxel bands, reconciliation totals, 3D shaded snapshots. Speculative; no clinical claims."""
import os, glob, pickle, json
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import eco, mdb, run_eco as RE
HERE = os.path.dirname(os.path.abspath(__file__)); RUNS = os.environ.get("SHADE_RUNS", os.path.join(HERE, "..", "data", "runs")); AN = os.environ.get("SHADE_AN", os.path.join(HERE, "..", "data", "analysis")); CH = os.environ.get("SHADE_CH", os.path.join(HERE, "..", "charts"))
B = eco.BAND; ON = eco.ORG + ["circulation/none"]; P = eco.load_base()
DIST, TRN, LEV, VOX, OUT, REC = [], [], [], [], [], {}
for f in sorted(glob.glob(os.path.join(RUNS, "*.pkl"))):
    a = os.path.basename(f)[:-4]; x = pickle.load(open(f, "rb")); runs = x["runs"]; rows = pd.DataFrame(x["rows"]); del x
    cm = np.sum([r["shade_cm"] for r in runs], 0); tr = np.sum([r["shade_tr"] for r in runs], 0); lb = np.sum([r["levy_band"] for r in runs], 0); vb = np.sum([r["vox_band_cm"] for r in runs], 0)
    REC[a] = dict(tanks=len(runs), shade_recon_bad=int(sum(r["shade_recon_bad"] for r in runs)), shade_checks=len(runs) * 120)
    for o in range(eco.NO + 1):
        tot = cm[o].sum()
        if tot: DIST.append(dict(arm=a, organ=ON[o], cell_months=int(tot), **{f"p_{B[b]}": cm[o, b] / tot for b in range(4)}))
        for i in range(5):
            for j in range(4):
                if tr[o, i, j]: TRN.append(dict(arm=a, organ=ON[o], frm=(B[i] if i < 4 else "new"), to=B[j], n=int(tr[o, i, j])))
    LEV.append(dict(arm=a, levy_total=float(lb.sum()), **{f"levy_share_{B[b]}": lb[b] / max(lb.sum(), 1e-9) for b in range(4)}))
    for o in range(eco.NO):
        VOX.append(dict(arm=a, organ=eco.ORG[o], voxel_months=int(vb[o].sum()), **{f"vox_{B[b]}": vb[o, b] / max(vb[o].sum(), 1) for b in range(4)}))
    rr = pd.DataFrame([dict(tank=r["tank"], k=r["k"], shade_last12=r["shade_last12"]) for r in runs])
    if "MIXED" not in set(rr.tank):
        m = rows.merge(rr, on=["tank", "k"]); 
        for lab, g in (("overt", m[m.overt > 0]), ("dormant_only", m[(m.overt == 0) & (m.dorm_alive > 0)]), ("eliminated", m[(m.overt == 0) & (m.dorm_alive == 0) & (m.sponge_alive == 0)])):
            OUT.append(dict(arm=a, outcome=lab, n=len(g), shade_last12_mean=g.shade_last12.mean() if len(g) else np.nan))
D = pd.DataFrame(DIST); T = pd.DataFrame(TRN); L = pd.DataFrame(LEV); V = pd.DataFrame(VOX); O = pd.DataFrame(OUT)
for nm, df in (("shade_band_distribution", D), ("shade_transitions", T), ("shade_levy_by_band", L), ("shade_voxel_bands", V), ("shade_by_outcome", O)): df.to_csv(os.path.join(AN, nm + ".csv"), index=False)
json.dump(REC, open(os.path.join(AN, "shade_reconciliation.json"), "w"), indent=1)
# transition probabilities (row-normalised) for C_OFF pooled over organs
def tmat(arm, organ=None):
    t = T[(T.arm == arm) & ((T.organ == organ) if organ else True)]; M = np.zeros((5, 4)); fr = B + ["new"]
    for _, r in t.iterrows(): M[fr.index(r.frm), B.index(r.to)] += r.n
    return M / np.maximum(M.sum(1, keepdims=True), 1)
# charts
KA = [a for a in ("A_OFF", "B_OFF", "C_OFF", "C_ON", "Cnw_OFF", "D_OFF", "CC_OFF") if a in set(D.arm)]
fig, ax = plt.subplots(1, len(KA), figsize=(3.2 * len(KA), 3.6), sharey=True); cols = ["#222", "#5b7fa6", "#e8a33d", "#d23a2a"]
for a_, arm in zip(np.atleast_1d(ax), KA):
    d = D[(D.arm == arm) & (D.organ != "circulation/none")].set_index("organ").reindex(eco.ORG).fillna(0); left = np.zeros(len(d))
    for b in range(4): a_.barh(d.index, d[f"p_{B[b]}"], left=left, color=cols[b], label=B[b]); left += d[f"p_{B[b]}"].values
    a_.set_title(arm, fontsize=9); a_.set_xlim(0, 1)
np.atleast_1d(ax)[-1].legend(fontsize=7, loc="upper left", bbox_to_anchor=(1.0, 1.0)); fig.suptitle("PROVISIONAL cell shading: share of cell-months per band, by organ (cells ever in the organ; cleared/lost = dark)", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(CH, "20_shade_bands_by_organ.png"), dpi=110); plt.close(fig)
fig, ax = plt.subplots(1, 3, figsize=(12, 3.6))
for a_, (arm, org) in zip(ax, (("C_OFF", None), ("C_OFF", "lung"), ("C_OFF", "liver"))):
    M = tmat(arm, org); im = a_.imshow(M, cmap="magma", vmin=0, vmax=1)
    for i in range(5):
        for j in range(4): a_.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=7, color="w" if M[i, j] < 0.6 else "k")
    a_.set_xticks(range(4)); a_.set_xticklabels(B, fontsize=8); a_.set_yticks(range(5)); a_.set_yticklabels(B + ["new"], fontsize=8); a_.set_title(f"{arm} {org or 'all organs'}: month-to-month band transitions", fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(CH, "21_shade_transitions.png"), dpi=110); plt.close(fig)
# 3D shaded snapshots from a recorded exemplar (C_OFF, first tank with >= 2 overt organs or >= 1 overt and >= 3 dormant)
snap = None
for c in ("ER+ Breast", "Lung", "Colorectal"):
    for k in range(300):
        r = eco.run_tank(P, [c], k, RE.ARMS["C_OFF"], record=True)
        if r["rows"][0]["overt"] > 0 and r["rows"][0]["dorm_alive"] >= 3: snap = (c, k, r); break
    if snap: break
if snap:
    c, k, r = snap; fig = plt.figure(figsize=(14, 4.6))
    for q, m in enumerate((24, 60, 120)):
        a_ = fig.add_subplot(1, 3, q + 1, projection="3d"); S = r["shade_snaps"].get(m)
        for o in eco.ORG:
            cc, rad = eco.GEOM[o]; u, v = np.mgrid[0:2 * np.pi:16j, 0:np.pi:8j]
            a_.plot_wireframe(cc[0] + rad[0] * np.cos(u) * np.sin(v), cc[1] + rad[1] * np.sin(u) * np.sin(v), cc[2] + rad[2] * np.cos(v), color="#bbb", lw=0.3)
            a_.text(*cc, o, fontsize=6)
        if S is not None and len(S["band"]):
            a_.scatter(S["pos"][:, 0], S["pos"][:, 1], S["pos"][:, 2], c=[cols[b] for b in S["band"]], s=[8 + 10 * b for b in S["band"]], depthshade=False)
        n = np.bincount(S["band"], minlength=4) if S is not None else np.zeros(4, int)
        a_.set_title(f"month {m}: quiet {n[1]}, active {n[2]}, overt {n[3]}", fontsize=8); lo = (eco.CEN - eco.RAD).min(0); hi = (eco.CEN + eco.RAD).max(0); a_.set_xlim(lo[0], hi[0]); a_.set_ylim(lo[1], hi[1]); a_.set_zlim(lo[2], hi[2]); a_.set_box_aspect(hi - lo); a_.set_axis_off()
    fig.suptitle(f"3D shaded tank (PROVISIONAL bands; C_OFF {c} k={k}); blue quiet, amber active, red overt", fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(CH, "22_shade_3d_snapshots.png"), dpi=110); plt.close(fig)
fig, ax = plt.subplots(figsize=(11, 3.4)); Ls = L[~L.arm.str.startswith("S_")]; left = np.zeros(len(Ls))
for b in range(4): ax.barh(Ls.arm, Ls[f"levy_share_{B[b]}"], left=left, color=cols[b], label=B[b]); left += Ls[f"levy_share_{B[b]}"].values
ax.legend(fontsize=7); ax.set_xlabel("share of Levy weight booked to the cell's band at the event"); ax.tick_params(labelsize=7); fig.tight_layout(); fig.savefig(os.path.join(CH, "23_shade_levy_by_band.png"), dpi=110); plt.close(fig)
pd.set_option("display.width", 250)
print(D[D.arm.isin(KA)].round(3).to_string()); print(L.round(3).to_string()); print(O[O.arm.isin(KA)].round(3).to_string()); print("C_OFF transitions\n", np.round(tmat("C_OFF"), 3))
print("reconciliation", {a: (v["shade_recon_bad"], v["shade_checks"]) for a, v in REC.items()}); print("shading analysis written")
