#!/usr/bin/env python3
"""Bio-specific charts (11-16). Speculative modeling only."""
import os, json
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import eco, bio, mdb
HERE = os.path.dirname(os.path.abspath(__file__)); AN = os.path.join(HERE, "..", "data", "analysis"); CH = os.path.join(HERE, "..", "charts"); TD = os.path.join(HERE, "..", "data", "tune")
TG = mdb.TG
# 11 organ property panel
T = pd.DataFrame(bio.table()); fig, ax = plt.subplots(1, 5, figsize=(17, 3.4))
for a, (col, lab) in zip(ax, [("pO2_mmHg", "tissue pO2 (mmHg)"), ("Q_arterial_pctCO", "arterial flow (% CO)"), ("mass_g", "mass (g)"), ("ecm_kPa", "ECM stiffness (kPa, log)"), ("immune_score", "resident-immune score (ordinal)")]):
    v = T[col].astype(float).fillna(0); a.barh(T.organ, v, color=["#888" if (col == "mass_g" and o == "peritoneum") else "#3a7" for o in T.organ])
    if col == "ecm_kPa": a.set_xscale("log")
    a.set_title(lab, fontsize=9)
fig.suptitle("Organ properties (sources in SOURCES.md; peritoneum/lymph pO2 and peritoneum stiffness are proxies)", fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(CH, "11_organ_properties.png"), dpi=110); plt.close(fig)
# 12 fit: loss per arm, schematic vs bio
F = pd.read_csv(os.path.join(AN, "fit_bio_vs_schematic.csv"))
F = F[F.arm.isin(["v4_OFF", "v4_ON", "v4_allL_OFF", "v4_allL_ON", "A_OFF", "A_ON", "B_OFF", "B_ON", "C0_OFF", "C0_ON", "C_OFF", "C_ON", "Cnw_OFF", "Cnw_ON", "D_OFF", "D_ON"])]
fig, ax = plt.subplots(figsize=(12, 4)); x = np.arange(len(F)); w = 0.38
for off, s, c in ((-w / 2, "schem", "#999"), (w / 2, "bio", "#2a6")):
    y = F[f"loss_no_circ_{s}"].values; lo = F[f"loss_lo_{s}"].values; hi = F[f"loss_hi_{s}"].values
    ax.bar(x + off, y, w, color=c, label="schematic ecosystem" if s == "schem" else "bio-grounded ecosystem", yerr=[y - lo, hi - y], capsize=2)
ax.set_xticks(x); ax.set_xticklabels(F.arm, rotation=45, ha="right", fontsize=8); ax.set_ylabel("fit loss (mean z^2, no circ term)"); ax.legend(fontsize=8)
ax.set_title("Fit to the v4 public targets (lower = closer); v4 rows are the same in both bars", fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(CH, "12_fit_schematic_vs_bio.png"), dpi=110); plt.close(fig)
# 13 organ involvement shares: target vs v4 vs schematic C_OFF vs bio C_OFF
sb = pd.read_csv(os.path.join(AN, "arm_summary.csv")).set_index("arm"); ss = pd.read_csv(os.path.join(HERE, "..", "..", "oroboro-metastasis-ecosystem", "data", "analysis", "arm_summary.csv")).set_index("arm")
fig, ax = plt.subplots(1, 5, figsize=(18, 3.6))
for a, c in zip(ax, mdb.CAN):
    orgs = mdb.ORGANS[c]; x = np.arange(len(orgs)); w = 0.2
    a.bar(x - 1.5 * w, [TG["organ_share_involvement"][c][o] for o in orgs], w, label="MSK-MET target", color="k")
    a.bar(x - 0.5 * w, [ss.loc["v4_OFF", f"share_{o}[{c}]"] for o in orgs], w, label="v4 OFF", color="#c84")
    a.bar(x + 0.5 * w, [ss.loc["C_OFF", f"share_{o}[{c}]"] for o in orgs], w, label="schematic C_OFF", color="#999")
    a.bar(x + 1.5 * w, [sb.loc["C_OFF", f"share_{o}[{c}]"] for o in orgs], w, label="bio C_OFF", color="#2a6")
    a.set_xticks(x); a.set_xticklabels(orgs, fontsize=8); a.set_title(c, fontsize=9)
ax[0].legend(fontsize=7); fig.suptitle("Organ involvement shares", fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(CH, "13_organ_shares_bio.png"), dpi=110); plt.close(fig)
# 14 paired bio - schematic per arm
PD = pd.read_csv(os.path.join(AN, "bio_vs_schematic_paired.csv")); PD = PD[~PD.arm.str.startswith("S_")]
fig, ax = plt.subplots(figsize=(11, 4)); y = np.arange(len(PD))
for k, (key, c) in enumerate((("overt", "#c33"), ("res", "#36c"), ("elim", "#777"))):
    ax.errorbar(PD[f"d_{key}"], y + (k - 1) * 0.25, xerr=[PD[f"d_{key}"] - PD[f"d_{key}_lo"], PD[f"d_{key}_hi"] - PD[f"d_{key}"]], fmt="o", color=c, ms=3, label=f"P({key})")
ax.axvline(0, color="k", lw=0.6); ax.set_yticks(y); ax.set_yticklabels(PD.arm, fontsize=8); ax.set_xlabel("bio - schematic (paired, same seeds), 95% CI"); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(CH, "14_bio_minus_schematic.png"), dpi=110); plt.close(fig)
# 15 tuning trace
H = pd.read_csv(os.path.join(TD, "tune_history.csv")); fig, ax = plt.subplots(figsize=(8, 3.2))
ax.plot(np.arange(len(H)), H.loss, ".", ms=4, color="#888"); ax.plot(np.arange(len(H)), H.loss.cummin(), "-", color="#2a6"); ax.set_xlabel("evaluation"); ax.set_ylabel("training loss (C_OFF, train seeds)")
tj = json.load(open(os.path.join(HERE, "..", "params", "bio_couplings_tuned.json")))["fit"]
ax.axhline(tj["loss_holdout"], color="#c33", ls="--", lw=1, label=f"held-out seeds: {tj['loss_holdout']:.2f}"); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(CH, "15_tuning_trace.png"), dpi=110); plt.close(fig)
# 16 first-site held-out TVD
FD = pd.read_csv(os.path.join(AN, "first_site_heldout.csv")); FD["lab"] = FD.source + ":" + FD.arm
fig, ax = plt.subplots(figsize=(10, 3.6)); col = {"v4": "#c84", "schematic": "#999", "bio": "#2a6"}
ax.bar(np.arange(len(FD)), FD.first_tvd_mean, color=[col[s] for s in FD.source], yerr=[FD.first_tvd_mean - FD.lo, FD.hi - FD.first_tvd_mean], capsize=2)
ax.set_xticks(np.arange(len(FD))); ax.set_xticklabels(FD.lab, rotation=55, ha="right", fontsize=7); ax.set_ylabel("mean TVD vs MSK-MET first-site shares")
ax.set_title("Held-out target (first-site shares were not used by any fit)", fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(CH, "16_first_site_heldout.png"), dpi=110); plt.close(fig)
print("bio charts written")
