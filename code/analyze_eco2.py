#!/usr/bin/env python3
"""Stage 2: emergent clusters (spatial + trajectory regimes), locked edges, overlaps, residual patterns, shock effects, charts."""
import os, json, pickle, math, glob
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from sklearn.cluster import DBSCAN, KMeans
from sklearn.metrics import silhouette_score
from sklearn.linear_model import LogisticRegression
import eco, mdb
HERE = os.path.dirname(os.path.abspath(__file__)); RUNS = os.path.join(HERE, "..", "data", "runs")
AN = os.path.join(HERE, "..", "data", "analysis"); CH = os.path.join(HERE, "..", "charts")
rng = np.random.default_rng(7)
def _slim(x):   # memory: drop per-run shading arrays (analysed separately in analyze_shading.py)
    for r in x["runs"]:
        for kk in ("shade_tr", "shade_cm", "levy_band", "vox_band_cm", "shade_sig"): r.pop(kk, None)
    return x
ARM = {os.path.basename(f)[:-4]: _slim(pickle.load(open(f, "rb"))) for f in sorted(glob.glob(os.path.join(RUNS, "*.pkl")))}
st1 = pickle.load(open(os.path.join(AN, "_stage1.pkl"), "rb")); SUM, CM = st1["SUM"], st1["CM"]
K = {}
# ================= 1. spatial clusters
def ce_ratio(p, o, nsim=20):
    """Clark-Evans style ratio: observed mean nearest-neighbour distance / mean under uniform placement in the same organ ellipsoid."""
    n = len(p)
    def mnn(x):
        d = np.sqrt(((x[:, None, :] - x[None, :, :]) ** 2).sum(-1)); np.fill_diagonal(d, np.inf); return d.min(1).mean()
    obs = mnn(p); sims = []
    for _ in range(nsim):
        u = rng.random((n, 3)); v = rng.normal(size=(n, 3)); v /= np.linalg.norm(v, axis=1, keepdims=True)
        sims.append(mnn(eco.CEN[o] + v * (u[:, :1] ** (1 / 3)) * eco.RAD[o]))
    return obs / np.mean(sims)
SP = []
for a in [x for x in ("A_OFF", "A_ON", "B_OFF", "B_ON", "C_OFF", "C_ON", "D_OFF", "D_ON") if x in ARM]:
    ratios = []; ncl = []; incl = []; multi_lin = 0; multi_clone = 0; nclusters = 0; groups = 0
    for c in ARM[a]["cells"]:
        for o in np.unique(c["org"]):
            m = c["org"] == o
            if m.sum() < 5: continue
            p = c["pos"][m].astype(float); groups += 1
            ratios.append(ce_ratio(p, int(o)))
            lab = DBSCAN(eps=0.02, min_samples=3).fit_predict(p)
            cl = [q for q in set(lab) if q >= 0]; nclusters += len(cl); incl.append((lab >= 0).mean())
            for q in cl:
                mm = lab == q
                if len(set(c["lin"][m][mm].tolist())) > 1: multi_lin += 1
                if len(set(c["shed_m"][m][mm].tolist())) > 1: multi_clone += 1
    r = np.array(ratios)
    SP.append(dict(arm=a, organ_groups_ge5=groups, ce_ratio_median=float(np.median(r)) if len(r) else np.nan,
                   ce_ratio_q25=float(np.percentile(r, 25)) if len(r) else np.nan, ce_ratio_q75=float(np.percentile(r, 75)) if len(r) else np.nan,
                   frac_groups_clustered=float((r < 0.8).mean()) if len(r) else np.nan, dbscan_clusters=nclusters,
                   frac_cells_in_clusters=float(np.mean(incl)) if incl else np.nan, clusters_multi_lineage=multi_lin, clusters_multi_clone=multi_clone))
SPd = pd.DataFrame(SP); SPd.to_csv(os.path.join(AN, "spatial_clusters.csv"), index=False); print(SPd.round(3).to_string())
# ================= 2. trajectory regimes (k-means on 20x6 census trajectories of runs that shed >= 1 cell)
TA = [a for a in ("A_OFF", "A_ON", "B_OFF", "B_ON", "C_OFF", "C_ON") if a in ARM]
X, lab_arm = [], []
for a in TA:
    rr = pd.DataFrame(ARM[a]["runs"]); tr = np.array(ARM[a]["traj"])                 # (runs, 20, 6) census every 6 months
    keep = tr[:, -1, :].sum(1) > 0
    f = np.log1p(tr[keep][:, :, [eco.CIRC, eco.DORM, eco.OVERT, eco.SPONGE]]).reshape(keep.sum(), -1)
    X.append(f); lab_arm += [a] * keep.sum()
X = np.vstack(X); lab_arm = np.array(lab_arm)
sub = rng.choice(len(X), min(6000, len(X)), replace=False); sil = {}
for kk in range(2, 7):
    km = KMeans(kk, n_init=5, random_state=0).fit(X[sub]); sil[kk] = float(silhouette_score(X[sub], km.labels_, sample_size=3000, random_state=0))
kbest = max(sil, key=sil.get); km = KMeans(kbest, n_init=10, random_state=0).fit(X); lab = km.labels_
cent = km.cluster_centers_.reshape(kbest, 20, 4)
REG = []
for q in range(kbest):
    m = lab == q; c = np.expm1(cent[q])
    REG.append(dict(regime=q, n=int(m.sum()), dorm_m60=c[9, 1], dorm_m120=c[-1, 1], overt_m120=c[-1, 2], sponge_m120=c[-1, 3], circ_m120=c[-1, 0],
                    **{f"share_{a}": float((lab[lab_arm == a] == q).mean()) for a in TA}))
REGd = pd.DataFrame(REG); REGd.to_csv(os.path.join(AN, "trajectory_regimes.csv"), index=False)
K["regimes"] = dict(silhouette=sil, k=kbest); print("silhouette", sil); print(REGd.round(3).to_string())
fig, ax = plt.subplots(1, 4, figsize=(16, 3.6)); tt = np.arange(6, 121, 6)
for j, nm in enumerate(["circulating", "dormant", "overt", "sponge-held"]):
    for q in range(kbest): ax[j].plot(tt, np.expm1(cent[q][:, j]), label=f"regime {q} (n={REG[q]['n']})")
    ax[j].set_title(nm); ax[j].set_xlabel("month")
ax[0].legend(fontsize=7); fig.suptitle("Run-trajectory regimes (k-means centroids, runs with >=1 cell; arms A/B/C)"); fig.tight_layout(); fig.savefig(os.path.join(CH, "05_trajectory_regimes.png"), dpi=110); plt.close(fig)
# ================= 3. locked edges
LK = []
for a, v in ARM.items():
    r = pd.DataFrame(v["runs"]); n = len(r)
    LK.append(dict(arm=a, runs=n, membrane_closed_12mo=r.membrane_closed_any12.mean(), sponge_saturated_12mo=r.sponge_saturated_any12.mean(),
                   hardcap_any=(r.hardcap_months > 0).mean(), sponge_locked_store=r.sponge_locked_store.mean(), niche_closed_12mo=r.niche_closed_any12.mean(),
                   frozen_dormant_pool=(r.frozen_dormant_organs > 0).mean(), zero_var_live_edge=(r.zero_var_live_edges > 0).mean(),
                   medium_edge_zero_var_late=(r.medium_edges_zero_var_late > 0).mean(), recon_fail_runs=(r.recon_fail > 0).sum(), recon_checks=int(r.recon_checks.sum()),
                   torch_corrections=int(r.torch_corr.sum())))
LKd = pd.DataFrame(LK); LKd.to_csv(os.path.join(AN, "locked_edges.csv"), index=False); print(LKd.round(4).to_string())
# ================= 4. overlaps
OV = {}
for a in ("D_OFF", "D_ON", "Dnw_OFF", "Dnw_ON"):
    if a not in ARM: continue
    co = []; tot = 0
    for c in ARM[a]["cells"]:
        for o in np.unique(c["org"]):
            m = c["org"] == o; tot += 1; co.append(len(set(c["lin"][m].tolist())) > 1)
    rr = pd.DataFrame(ARM[a]["rows"]); per = rr.groupby("k").apply(lambda g: int(((g.dorm_alive + g.overt + g.sponge_alive) > 0).sum()))
    ovl = rr.groupby("k").apply(lambda g: int((g.overt > 0).sum()))
    OV[a] = dict(organ_groups=tot, frac_organs_cooccupied_by_2plus_lineages=float(np.mean(co)) if co else np.nan,
                 frac_runs_2plus_lineages_present=float((per >= 2).mean()), frac_runs_2plus_lineages_overt=float((ovl >= 2).mean()))
def ovl_coef(x, y, bins):
    hx, _ = np.histogram(x, bins, density=True); hy, _ = np.histogram(y, bins, density=True); w = np.diff(bins); return float(np.sum(np.minimum(hx, hy) * w))
v4 = pd.read_csv(os.path.join(HERE, "..", "..", "oroboro-multidb-sim-v4", "data", "sweep", "raw_00_baseline.csv.gz"))
for s, ref in (("OFF", "baseline[OFF]"), ("ON", "baseline[ON]")):
    d4 = v4[v4.condition == ref]; dc = pd.DataFrame(ARM[f"C_{s}"]["rows"])
    x, y = d4.first_overt_month[d4.first_overt_month > 0], dc.first_overt_month[dc.first_overt_month > 0]
    from scipy.stats import ks_2samp
    OV[f"v4_vs_C_{s}"] = dict(first_month_overlap=ovl_coef(x, y, np.arange(0, 125, 6)), first_month_ks_p=float(ks_2samp(x, y).pvalue),
                             overt_count_overlap=ovl_coef(d4.overt.clip(upper=10), dc.overt.clip(upper=10), np.arange(-0.5, 11.5, 1)),
                             reservoir_count_overlap=ovl_coef((d4.dorm_alive + d4.sponge_alive).clip(upper=20), (dc.dorm_alive + dc.sponge_alive).clip(upper=20), np.arange(-0.5, 21.5, 1)))
K["overlaps"] = OV; print(json.dumps(OV, indent=1))
# ================= 5. residual patterns
RES = {}
z = SUM.set_index("arm")[[c for c in SUM.columns if c.startswith("z_")]]
z.to_csv(os.path.join(AN, "residual_zscores.csv")); RES["worst_terms_C_ON"] = z.loc["C_ON"].abs().sort_values(ascending=False).head(6).round(2).to_dict() if "C_ON" in z.index else {}
RES["worst_terms_v4_ON"] = z.loc["v4_ON"].abs().sort_values(ascending=False).head(6).round(2).to_dict()
# residual dormancy pool by organ (settled DORM/SPONGE at month 120 from saved cells; k<400)
pool = {}
for a in ("C_OFF", "C_ON", "A_OFF", "A_ON"):
    cnt = np.zeros(eco.NO); n = 0
    for c in ARM[a]["cells"]:
        m = c["st"] == eco.DORM; np.add.at(cnt, c["org"][m].astype(int), 1)
    pool[a] = {eco.ORG[i]: int(cnt[i]) for i in range(eco.NO)}
RES["dormant_pool_by_organ_k<400"] = pool
# autocorrelation of residual monthly colonization (pooled per arm; residual = series - centred 13-month moving average)
def acf(x, L=12):
    x = x - x.mean(); d = (x * x).sum(); return [float((x[:-l] * x[l:]).sum() / d) for l in range(1, L + 1)]
AC = {}
fig, ax = plt.subplots(1, 2, figsize=(12, 4))
for a in ("A_OFF", "B_OFF", "C0_OFF", "C_OFF", "A_ON", "C_ON", "D_ON"):
    if a not in ARM: continue
    s = ARM[a]["colser"] / len(ARM[a]["runs"]); ma = np.convolve(s, np.ones(13) / 13, mode="same"); r = (s - ma)[6:-6]
    AC[a] = acf(r); ax[0].plot(np.arange(1, 121), s * 1000, label=a); ax[1].plot(range(1, 13), AC[a], marker="o", label=a)
ax[0].set_title("Monthly colonizations per 1000 tanks"); ax[0].set_xlabel("month"); ax[1].axhline(0, c="k", lw=.5)
ax[1].axhline(1.96 / math.sqrt(108), ls="--", c="gray"); ax[1].axhline(-1.96 / math.sqrt(108), ls="--", c="gray"); ax[1].set_title("ACF of detrended residual (lags 1-12)")
ax[0].legend(fontsize=7); fig.tight_layout(); fig.savefig(os.path.join(CH, "08_residual_acf.png"), dpi=110); plt.close(fig)
RES["acf_residual"] = {a: [round(v, 3) for v in x] for a, x in AC.items()}; RES["acf_band_95"] = round(1.96 / math.sqrt(108), 3)
# variance explained in the full ecosystem: logistic models for P(overt) per tank
EXP = {}
for a in ("C_OFF", "C_ON", "Cnw_OFF", "Cnw_ON"):
    rr = pd.DataFrame(ARM[a]["rows"]); ru = pd.DataFrame(ARM[a]["runs"]); pp = pd.DataFrame(ARM[a]["params"])
    m = rr.merge(ru.drop(columns=["arm"]), on=["tank", "k"]).merge(pp.drop(columns=["arm"]), on=["tank", "k"])
    y = (m.overt > 0).values.astype(int)
    def mcf(Xm):
        lr = LogisticRegression(max_iter=2000, C=1e4).fit(Xm, y); p = np.clip(lr.predict_proba(Xm)[:, 1], 1e-9, 1 - 1e-9)
        ll = np.sum(y * np.log(p) + (1 - y) * np.log(1 - p)); p0 = y.mean(); ll0 = len(y) * (p0 * math.log(p0) + (1 - p0) * math.log(1 - p0)); return 1 - ll / ll0, lr
    typ = pd.get_dummies(m.cancer).values.astype(float)
    shed = np.log1p(m.shed.values)[:, None]
    pcols = ["R_circ", "R_dorm", "vt", "col_accept", "shed_mult", "exit_mult", "rest_load", "homing", "k_arrival", "k_wake", "crowd_k", "imm_exh"] + (["sp_capacity", "sp_perm"] if a.endswith("ON") else [])
    Pm = np.column_stack([np.log(m[c].values) if c not in ("vt", "col_accept") else m[c].values for c in pcols]); Pm = (Pm - Pm.mean(0)) / Pm.std(0)
    Sk = m[[f"shock_{t}" for t in eco.SHOCK_DEFAULT["types"]]].values.astype(float)
    r_t, _ = mcf(typ); r_p, _ = mcf(np.hstack([typ, Pm])); r_ps, lr = mcf(np.hstack([typ, Pm, Sk])); r_all, _ = mcf(np.hstack([typ, Pm, Sk, shed]))
    coef = dict(zip(pcols + [f"shock_{t}" for t in eco.SHOCK_DEFAULT["types"]], lr.coef_[0][typ.shape[1]:].round(3)))
    EXP[a] = dict(n=len(y), mcfadden_type_only=r_t, plus_sampled_params=r_p, plus_shock_counts=r_ps, plus_realized_shed=r_all, coef_params_and_shocks=coef)
RES["explained"] = EXP; K["residuals"] = RES; print(json.dumps(RES, indent=1, default=float))
# ================= 6. shock effects (event-triggered averages vs pseudo-events)
SH = []; W0 = -12
fig, axs = plt.subplots(2, 3, figsize=(15, 7)); axs = axs.ravel()
for j, a in enumerate(("C_OFF", "C_ON")):
    w = ARM[a]["wins"]; ps = w["pseudo"]
    def rate(d, sl, row): return d["s"][row, sl].sum() / d["n"][row, sl].sum()
    pre, post = slice(0, 12), slice(13, 25)
    for ty in eco.SHOCK_DEFAULT["types"]:
        if ty not in w: continue
        d = w[ty]; rec = dict(arm=a, shock=ty, n_events=int(d["n"][0, 12]))
        for row, nm in ((0, "colonize"), (1, "clear"), (2, "exit"), (3, "active")):
            e = rate(d, post, row) - rate(d, pre, row); c = rate(ps, post, row) - rate(ps, pre, row)
            # SE from per-offset sums of squares (approximate; offsets treated as independent)
            var = lambda dd, sl: (dd["s2"][row, sl].sum() / dd["n"][row, sl].sum() - rate(dd, sl, row) ** 2) / dd["n"][row, sl].sum()
            se = math.sqrt(max(0, var(d, post) + var(d, pre) + var(ps, post) + var(ps, pre)))
            rec[f"{nm}_did"] = e - c; rec[f"{nm}_lo"] = e - c - 1.96 * se; rec[f"{nm}_hi"] = e - c + 1.96 * se
            rec[f"{nm}_post_rate"] = rate(d, post, row)
        SH.append(rec)
    for ty in eco.SHOCK_DEFAULT["types"]:
        if a == "C_ON" and ty in w:
            ax = axs[eco.SHOCK_DEFAULT["types"].index(ty)]; d = w[ty]; x = np.arange(-12, 25)
            ax.plot(x, d["s"][0] / d["n"][0] * 1000, label=f"{ty} (n={int(d['n'][0,12])})"); ax.plot(x, ps["s"][0] / ps["n"][0] * 1000, c="gray", ls="--", label="pseudo-event")
            ax.axvline(0, c="r", lw=.6); ax.set_title(f"C_ON: {ty}"); ax.set_xlabel("months from event"); ax.set_ylabel("colonizations /1000 tank-months"); ax.legend(fontsize=7)
axs[-1].axis("off"); fig.tight_layout(); fig.savefig(os.path.join(CH, "07_shock_event_triggered.png"), dpi=110); plt.close(fig)
SHd = pd.DataFrame(SH); SHd.to_csv(os.path.join(AN, "shock_effects.csv"), index=False); print(SHd[["arm", "shock", "n_events", "colonize_did", "colonize_lo", "colonize_hi", "active_did", "active_lo", "active_hi", "clear_did"]].round(5).to_string())
sl = pd.concat([pd.DataFrame(v["shocks"]) for a, v in ARM.items() if v["shocks"]], ignore_index=True); sl.to_csv(os.path.join(AN, "shock_log.csv.gz"), index=False, compression="gzip")
K["shock_log_rows"] = len(sl)
json.dump(K, open(os.path.join(AN, "stage2_key.json"), "w"), indent=1, default=float)
