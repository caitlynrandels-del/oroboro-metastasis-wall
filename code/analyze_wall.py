#!/usr/bin/env python3
"""Analysis of the wall run (paired baseline vs joint injection). Writes ../data/analysis/*.csv + wall_results.json.
Speculative modeling only; no clinical claims."""
import os, sys, json, gzip, pickle, math, collections
import numpy as np, pandas as pd
from scipy import stats
import wall, fixsyntax as FX, eco
HERE = os.path.dirname(os.path.abspath(__file__)); RUNS = os.environ.get("WALL_RUNS", os.path.join(HERE, "..", "data", "runs"))
OUT = os.environ.get("WALL_OUT", os.path.join(HERE, "..", "data", "analysis")); os.makedirs(OUT, exist_ok=True)
CID = wall.CID; FAM = {c["id"]: c["family"] for c in wall.CANDS}
RES = {}
def wilson(x, n, z=1.96):
    if n == 0: return (np.nan, np.nan)
    p = x / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return (c - h, c + h)
def pdiff(a, b):
    d = np.asarray(a, float) - np.asarray(b, float); m = d.mean(); se = d.std(ddof=1) / math.sqrt(len(d)); return m, m - 1.96 * se, m + 1.96 * se
def outcomes(df, t):
    o = pd.DataFrame(index=df.index)
    o["overt_any"] = (df[f"{t}_overt"] > 0).astype(float)
    o["eliminated"] = ((df[f"{t}_overt"] == 0) & (df[f"{t}_dorm_alive"] == 0) & (df[f"{t}_sponge_alive"] == 0)).astype(float)
    o["reservoir"] = ((df[f"{t}_dorm_alive"] + df[f"{t}_sponge_alive"]) > 0).astype(float)
    tot = (df[f"{t}_shed"]).clip(lower=1); o["clear_frac"] = df[f"{t}_cleared"] / tot
    o["n_overt"] = df[f"{t}_overt"].astype(float)
    o["n_dormant"] = df[f"{t}_dorm_alive"].astype(float)
    return o
OUTS = ["overt_any", "eliminated", "reservoir", "clear_frac", "n_overt", "n_dormant"]
def ols(y, X, names):
    X = np.asarray(X, float); y = np.asarray(y, float); XtX = np.linalg.pinv(X.T @ X); b = XtX @ X.T @ y; e = y - X @ b
    V = XtX @ (X.T * e ** 2) @ X @ XtX; se = np.sqrt(np.maximum(np.diag(V), 0)); t = b / np.where(se > 0, se, np.nan)
    p = 2 * stats.norm.sf(np.abs(t)); r2 = 1 - (e ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return pd.DataFrame(dict(term=names, coef=b, se=se, lo=b - 1.96 * se, hi=b + 1.96 * se, p=p)), e, r2, V
def design(df, extra=None):
    cols = [np.ones(len(df)), df.sponge.astype(float).values]; names = ["const", "sponge_on"]
    for c in sorted(df.cancer.unique())[1:]: cols.append((df.cancer == c).astype(float).values); names.append(f"cancer_{c}")
    for c in CID: cols.append(df[f"x_{c}"].values); names.append(c)
    if extra is not None:
        for n_, v in extra.items(): cols.append(v); names.append(n_)
    return np.column_stack(cols), names
def bh(p):
    p = np.asarray(p); n = len(p); o = np.argsort(p); q = np.empty(n); prev = 1.0
    for i in range(n - 1, -1, -1): prev = min(prev, p[o[i]] * n / (i + 1)); q[o[i]] = prev
    return q
def holm(p):
    p = np.asarray(p); n = len(p); o = np.argsort(p); a = np.empty(n); mx = 0
    for i, j in enumerate(o): mx = max(mx, min(1, p[j] * (n - i))); a[j] = mx
    return a

W = pickle.load(open(os.path.join(RUNS, "W.pkl"), "rb")); df = pd.DataFrame(W["rows"]); meta = W["meta"]
B = outcomes(df, "b"); J = outcomes(df, "w"); Dl = J - B
RES["run"] = dict(pairs=len(df), tanks=2 * len(df), seeds_per_type=meta["seeds_per_type"], stop=meta["stop"], runtime_s=meta["runtime_s"], history=meta["history"],
                  recon_fail_base=int(df.b_recon_fail.sum()), recon_fail_inj=int(df.w_recon_fail.sum()), recon_checks=int(df.b_recon_checks.sum() + df.w_recon_checks.sum()),
                  shade_recon_bad=int(df.b_shade_recon_bad.sum() + df.w_shade_recon_bad.sum()))
# ---------------- 1 overall paired effects
rows = []
for sp in (None, False, True):
    for can in [None] + sorted(df.cancer.unique()):
        m = np.ones(len(df), bool)
        if sp is not None: m &= (df.sponge == sp).values
        if can is not None: m &= (df.cancer == can).values
        for o in OUTS:
            d, lo, hi = pdiff(J[o][m], B[o][m]); r = dict(sponge="all" if sp is None else ("ON" if sp else "OFF"), cancer=can or "all", outcome=o, n=int(m.sum()),
                                                        base=B[o][m].mean(), inj=J[o][m].mean(), delta=d, lo=lo, hi=hi)
            if o in ("overt_any", "eliminated", "reservoir"):
                r["base_ci"] = wilson(B[o][m].sum(), m.sum()); r["inj_ci"] = wilson(J[o][m].sum(), m.sum())
            rows.append(r)
ov = pd.DataFrame(rows); ov.to_csv(os.path.join(OUT, "overall_paired.csv"), index=False)
RES["overall"] = ov[(ov.cancer == "all")].to_dict("records")
# MAX stress arm
fm = os.path.join(RUNS, "MAX.pkl")
if os.path.exists(fm):
    M = pd.DataFrame(pickle.load(open(fm, "rb"))["rows"]); MB = outcomes(M, "b"); MJ = outcomes(M, "w"); rr = []
    for sp in (False, True):
        m = (M.sponge == sp).values
        for o in OUTS:
            d, lo, hi = pdiff(MJ[o][m], MB[o][m]); rr.append(dict(sponge="ON" if sp else "OFF", outcome=o, n=int(m.sum()), base=MB[o][m].mean(), inj=MJ[o][m].mean(), delta=d, lo=lo, hi=hi))
    mx = pd.DataFrame(rr); mx.to_csv(os.path.join(OUT, "max_arm_paired.csv"), index=False); RES["max_arm"] = mx.to_dict("records")
    RES["max_arm_events"] = dict(torch_calls=int(M.torch_calls.sum()), torch_corr_wall=int(M.torch_corr_wall.sum()), fixsyntax=int(M.n_fixsyntax.sum()), conflicts=int(M.n_conflict.sum()), recon_fail=int(M.w_recon_fail.sum()))
# ---------------- 2 attribution (joint sampling -> linear model on paired deltas; Shapley-like shares)
X, names = design(df); att = []; resid = {}; r2s = {}; shap = []
for o in OUTS:
    tab, e, r2, V = ols(Dl[o], X, names); resid[o] = e; r2s[o] = r2
    t = tab[tab.term.isin(CID)].copy(); t["outcome"] = o
    for half in (0, 1):
        mk = (df.k % 2 == half).values; th, *_ = ols(Dl[o][mk], X[mk], names); th = th.set_index("term")
        t[f"coef_block{half}"] = t.term.map(th.coef); t[f"p_block{half}"] = t.term.map(th.p)
    for sp in (False, True):
        mk = (df.sponge == sp).values; ts, *_ = ols(Dl[o][mk], X[mk], names); ts = ts.set_index("term")
        t[f"coef_sponge{'ON' if sp else 'OFF'}"] = t.term.map(ts.coef); t[f"lo_sponge{'ON' if sp else 'OFF'}"] = t.term.map(ts.lo); t[f"hi_sponge{'ON' if sp else 'OFF'}"] = t.term.map(ts.hi)
    # Shapley-like: in an additive model phi_c = coef_c * (x_c - mean x_c); share of the variance of the fitted delta
    yhat = X @ np.linalg.pinv(X.T @ X) @ X.T @ Dl[o].values; vy = np.var(Dl[o].values)
    t["shapley_var_share_of_delta"] = [float(np.var(row.coef * (df[f"x_{row.term}"] - df[f"x_{row.term}"].mean())) / vy) for row in t.itertuples()]
    t["mean_abs_phi"] = [float(np.mean(np.abs(row.coef * (df[f"x_{row.term}"] - df[f"x_{row.term}"].mean())))) for row in t.itertuples()]
    att.append(t)
att = pd.concat(att); att["family"] = att.term.map(FAM)
att["q_bh"] = bh(att.p.values); att["p_holm"] = holm(att.p.values)
att["robust_blocks"] = (np.sign(att.coef_block0) == np.sign(att.coef_block1)) & (att.p_block0 < 0.05) & (att.p_block1 < 0.05) & (np.sign(att.coef_block0) == np.sign(att.coef))
att["stuck"] = (att.q_bh < 0.05) & att.robust_blocks
att.to_csv(os.path.join(OUT, "attribution.csv"), index=False)
RES["r2_candidates_on_delta"] = r2s
RES["stuck"] = att[att.stuck][["term", "family", "outcome", "coef", "lo", "hi", "q_bh", "p_holm"]].to_dict("records")
RES["n_tests"] = int(len(att)); RES["n_bh"] = int((att.q_bh < 0.05).sum()); RES["n_holm"] = int((att.p_holm < 0.05).sum())
# family totals at the sampled mean dose: sum_c coef_c * E[x_c]
fam = []
for o in OUTS:
    tab, e, r2, V = ols(Dl[o], X, names)
    for F in ("TM", "EL", "AS", "RV"):
        w = np.zeros(len(names))
        for c in CID:
            if FAM[c] == F: w[names.index(c)] = df[f"x_{c}"].mean()
        est = float(w @ tab.coef.values); se = float(math.sqrt(w @ V @ w))
        w1 = np.array([1.0 if (nm in FAM and FAM[nm] == F) else 0.0 for nm in names]); e1 = float(w1 @ tab.coef.values); s1 = float(math.sqrt(w1 @ V @ w1))
        fam.append(dict(outcome=o, family=F, effect_at_mean_design=est, lo=est - 1.96 * se, hi=est + 1.96 * se, effect_all_members_x1=e1, lo_x1=e1 - 1.96 * s1, hi_x1=e1 + 1.96 * s1))
pd.DataFrame(fam).to_csv(os.path.join(OUT, "family_effects.csv"), index=False); RES["family"] = fam
# channel-level decomposition (mean log-multiplier per channel)
CH = [c for c in FX.CHANNELS if df[f"chan_{c}"].std() > 0]
Xc = np.column_stack([np.ones(len(df)), df.sponge.astype(float)] + [(df.cancer == c).astype(float) for c in sorted(df.cancer.unique())[1:]] + [df[f"chan_{c}"] for c in CH])
nc = ["const", "sponge_on"] + [f"cancer_{c}" for c in sorted(df.cancer.unique())[1:]] + CH; chan = []
for o in OUTS:
    tab, e, r2, V = ols(Dl[o], Xc, nc); t = tab[tab.term.isin(CH)].copy(); t["outcome"] = o; t["r2"] = r2; chan.append(t)
chan = pd.concat(chan); chan.to_csv(os.path.join(OUT, "channel_effects.csv"), index=False); RES["channels"] = chan.to_dict("records")
# interaction screen among the 8 strongest candidates on overt_any
top = att[att.outcome == "overt_any"].assign(a=lambda z: z.coef.abs() / z.se).sort_values("a", ascending=False).term.head(8).tolist()
inter = {}
for i in range(len(top)):
    for j in range(i + 1, len(top)): inter[f"{top[i]}*{top[j]}"] = (df[f"x_{top[i]}"] * df[f"x_{top[j]}"]).values
Xi, ni = design(df, inter); ti, *_ = ols(Dl["overt_any"], Xi, ni); ti = ti[ti.term.isin(list(inter))].copy(); ti["q_bh"] = bh(ti.p.values)
ti.to_csv(os.path.join(OUT, "interactions_overt.csv"), index=False); RES["interactions_sig"] = ti[ti.q_bh < 0.05].to_dict("records"); RES["interactions_tested"] = len(ti)
# popup types and stellar subtypes
pp = df[df.inc_popups]; Xp = np.column_stack([np.ones(len(pp)), pp.sponge.astype(float)] + [pp[f"pop_{t}"] for t in wall.POPUP_NAMES])
tp, *_ = ols(Dl["overt_any"][pp.index], Xp, ["const", "sponge_on"] + wall.POPUP_NAMES); tp = tp.iloc[2:].copy(); tp["q_bh"] = bh(tp.p.values)
tp.to_csv(os.path.join(OUT, "popup_type_effects.csv"), index=False); RES["popup_types"] = tp.to_dict("records")
st = []
for kind in ("nova", "white_dwarf", ""):
    m = (df.stellar == kind).values
    for o in ("overt_any", "eliminated", "reservoir"):
        d, lo, hi = pdiff(J[o][m], B[o][m]); st.append(dict(stellar=kind or "not included", outcome=o, n=int(m.sum()), delta=d, lo=lo, hi=hi))
pd.DataFrame(st).to_csv(os.path.join(OUT, "stellar_effects.csv"), index=False); RES["stellar"] = st
# ---------------- 3 torch / fixSyntax / conflict events
ev = collections.Counter(); evarm = collections.Counter(); conflict_ch = collections.Counter(); torch_rules = collections.Counter(); fx_rules = collections.Counter(); ntorch_corr = 0
logf = os.path.join(HERE, "..", "TORCH_FIXSYNTAX_LOG.jsonl.gz"); nlog = 0
with gzip.open(logf, "wt") as g:
    rv = os.path.join(HERE, "..", "data", "review_events.jsonl")
    if os.path.exists(rv):
        for line in open(rv):
            e = json.loads(line); g.write(json.dumps(e) + "\n"); nlog += 1; fx_rules["[review] " + e["kind"] + ": " + e["rule"]] += 1
    for e in wall.SPEC_EVENTS:
        g.write(json.dumps(dict(stage="spec load", **e), default=float) + "\n"); nlog += 1; fx_rules["[spec load] " + e["rule"]] += 1
    for tag in ("W", "MAX"):
        f = os.path.join(RUNS, f"{tag}_events.jsonl.gz")
        if tag == "W" and os.path.exists(os.path.join(RUNS, "LEDGER_events.jsonl.gz")):
            for line in gzip.open(os.path.join(RUNS, "LEDGER_events.jsonl.gz"), "rt"):
                e = json.loads(line); arm = e.get("arm", "ledger-setup"); ev[("LEDGER", str(arm).split("_")[0], e["kind"])] += 1
                if e["kind"] == "torch": torch_rules[("LEDGER", e["rule"])] += 1
                if e["kind"] == "fixSyntax": fx_rules["[LEDGER] " + e["rule"]] += 1
                g.write(json.dumps(dict(run="LEDGER", **e), default=float) + "\n"); nlog += 1
        if not os.path.exists(f): continue
        for line in gzip.open(f, "rt"):
            e = json.loads(line); ev[(tag, e["arm"], e["kind"])] += 1
            if e["kind"] == "conflict": conflict_ch[(tag, e["channel"])] += 1; continue
            if e["kind"] == "torch": torch_rules[(tag, e["rule"])] += 1; ntorch_corr += e.get("n_corr", 0)
            if e["kind"] == "fixSyntax": fx_rules[(f"[{tag}] " + e["rule"].split(" clamped")[0] + (" clamped" if "clamped" in e["rule"] else ""))] += 1
            if e["kind"] in ("torch", "fixSyntax"): g.write(json.dumps(dict(run=tag, **e), default=float) + "\n"); nlog += 1
RES["events"] = dict(by_kind={f"{a}|{b}|{c}": v for (a, b, c), v in ev.items()}, conflict_by_channel={f"{a}|{b}": v for (a, b), v in conflict_ch.items()},
                     torch_rules={f"{a}|{b}": v for (a, b), v in torch_rules.items()}, fixsyntax_rules={str(k): v for k, v in fx_rules.items()},
                     torch_corr_from_shock_param_jumps_inj=int(df.torch_corr_shock_w.sum()), torch_corr_from_shock_param_jumps_base=int(df.b_torch_corr.sum()),
                     torch_calls_inj=int(df.torch_calls.sum()), torch_calls_base=int(df.b_torch_calls.sum()), logged_lines=nlog,
                     tanks_with_torch_correction=int((df.torch_corr_wall > 0).sum()))
# ---------------- 4 locked edges
lk = []
for nm, f in (("frozen dormant pool (any organ)", lambda t: (df[f"{t}_frozen_dormant_organs"] > 0).astype(float)), ("niche closed >= 12 months", lambda t: df[f"{t}_niche_closed_any12"].astype(float)),
              ("sponge-locked store", lambda t: df[f"{t}_sponge_locked_store"].astype(float)), ("membrane closed >= 12 months", lambda t: df[f"{t}_membrane_closed_any12"].astype(float)),
              ("cilia tether locked edges (mean of 11)", lambda t: df[f"{t}_cil_locked_edges"].astype(float)), ("lung carpet wave lock", lambda t: df[f"{t}_cil_wavelock_lung"].astype(float)),
              ("motile carpet order R (mean)", lambda t: df[f"{t}_cil_R_mean_motile"].astype(float)), ("carpet sweeps per tank", lambda t: df[f"{t}_cil_swept_total"].astype(float))):
    for sp in (False, True):
        m = (df.sponge == sp).values; b, j = f("b")[m], f("w")[m]; d, lo, hi = pdiff(j, b); lk.append(dict(metric=nm, sponge="ON" if sp else "OFF", base=b.mean(), inj=j.mean(), delta=d, lo=lo, hi=hi))
lk = pd.DataFrame(lk); lk.to_csv(os.path.join(OUT, "locked_edges.csv"), index=False); RES["locked"] = lk.to_dict("records")
la = []
for nm, col in (("frozen_dormant_any", "frozen_dormant_organs"), ("cil_locked_edges", "cil_locked_edges"), ("carpet_sweeps", "cil_swept_total")):
    y = (df[f"w_{col}"] > 0).astype(float) - (df[f"b_{col}"] > 0).astype(float) if nm == "frozen_dormant_any" else df[f"w_{col}"].astype(float) - df[f"b_{col}"].astype(float)
    tab, *_ = ols(y, X, names); t = tab[tab.term.isin(CID)].copy(); t["metric"] = nm; la.append(t)
la = pd.concat(la); la["q_bh"] = bh(la.p.values); la.to_csv(os.path.join(OUT, "locked_edges_attribution.csv"), index=False); RES["locked_attr_sig"] = la[la.q_bh < 0.05].to_dict("records")
# ---------------- 5 clusters: spatial (DBSCAN on settled cells), trajectory (k-means), candidate-effect clusters (hierarchical)
from sklearn.cluster import DBSCAN, KMeans
from sklearn.metrics import silhouette_score
sc = []
for c in W["cells"]:
    pos = np.asarray(c["pos"], float); org = np.asarray(c["org"]); ncl = 0; incl = 0; mixedband = 0
    for o in np.unique(org):
        p_ = pos[org == o]
        if len(p_) >= 3:
            lab = DBSCAN(eps=0.03, min_samples=3).fit_predict(p_); ncl += len(set(lab) - {-1}); incl += int((lab >= 0).sum())
            bb = np.asarray(c["band"])[org == o]
            for L_ in set(lab) - {-1}: mixedband += len(set(bb[lab == L_])) > 1
    sc.append(dict(cancer=c["cancer"], k=c["k"], sponge=c["sponge"] == "ON", tag=c["tag"], n_settled=len(org), n_clusters=ncl, frac_in_clusters=incl / max(1, len(org)), mixed_band_clusters=mixedband))
sc = pd.DataFrame(sc); sc.to_csv(os.path.join(OUT, "spatial_clusters_per_tank.csv"), index=False)
pv = sc.pivot_table(index=["cancer", "k", "sponge"], columns="tag", values=["n_clusters", "frac_in_clusters", "n_settled"]).fillna(0)
spat = dict(tanks_with_cells=int(len(pv)), clusters_base=float(pv[("n_clusters", "b")].mean()), clusters_inj=float(pv[("n_clusters", "w")].mean()),
            delta_clusters=pdiff(pv[("n_clusters", "w")], pv[("n_clusters", "b")]), frac_in_clusters_base=float(sc[sc.tag == "b"].frac_in_clusters.mean()), frac_in_clusters_inj=float(sc[sc.tag == "w"].frac_in_clusters.mean()),
            mixed_band_cluster_share_inj=float(sc[sc.tag == "w"].mixed_band_clusters.sum() / max(1, sc[sc.tag == "w"].n_clusters.sum())))
# which candidates move spatial clustering (paired, tanks with cells)
dd = df.set_index(["cancer", "k", "sponge"]).loc[pv.index]; ycl = (pv[("n_clusters", "w")] - pv[("n_clusters", "b")]).values
Xs, ns = design(dd.reset_index()); tcl, *_ = ols(ycl, Xs, ns); tcl = tcl[tcl.term.isin(CID)].copy(); tcl["q_bh"] = bh(tcl.p.values); tcl.to_csv(os.path.join(OUT, "spatial_cluster_attribution.csv"), index=False)
spat["sig_candidates"] = tcl[tcl.q_bh < 0.05][["term", "coef", "lo", "hi", "q_bh"]].to_dict("records"); RES["spatial_clusters"] = spat
# trajectory clusters on the injected tanks: census every 6 months (circ, dorm, overt, sponge), scaled
TR = W["traj"]; F = []
for t in TR:
    a = np.asarray(t["w"], float)[:, [0, 1, 2, 5]]; F.append(np.log1p(a).ravel())
F = np.array(F); Fz = (F - F.mean(0)) / (F.std(0) + 1e-9); best = None
for kk in range(2, 7):
    lab = KMeans(kk, n_init=10, random_state=0).fit_predict(Fz); s = silhouette_score(Fz, lab, sample_size=min(3000, len(Fz)), random_state=0)
    if best is None or s > best[0]: best = (s, kk, lab)
s, kk, lab = best; tdf = pd.DataFrame([dict(cancer=t["cancer"], k=t["k"], sponge=t["sponge"] == "ON") for t in TR]); tdf["regime"] = lab
tdf = tdf.merge(df[["cancer", "k", "sponge"] + [f"x_{c}" for c in CID] + ["w_overt", "w_dorm_alive"]], on=["cancer", "k", "sponge"])
reg = []
for r in range(kk):
    m = tdf.regime == r; d = dict(regime=r, n=int(m.sum()), p_overt=float((tdf.w_overt[m] > 0).mean()), mean_dorm=float(tdf.w_dorm_alive[m].mean()),
                                   cancers=dict(collections.Counter(tdf.cancer[m])))
    # candidate enrichment: mean dose in regime vs rest (t-test, BH over candidates)
    pvs = []; diffs = []
    for c in CID:
        a_, b_ = tdf[f"x_{c}"][m], tdf[f"x_{c}"][~m]; tt = stats.ttest_ind(a_, b_, equal_var=False); pvs.append(tt.pvalue); diffs.append(a_.mean() - b_.mean())
    q = bh(np.nan_to_num(pvs, nan=1.0)); d["enriched_candidates"] = [dict(candidate=c, dose_diff=float(x), q=float(qq)) for c, x, qq in zip(CID, diffs, q) if qq < 0.05]; reg.append(d)
RES["trajectory_clusters"] = dict(k=kk, silhouette=float(s), n_tanks=len(F), regimes=reg)
# candidate-effect clusters: hierarchical clustering of the 24 candidates by their t-statistics across the 5 outcomes
from scipy.cluster.hierarchy import linkage, fcluster
Tm = att.pivot(index="term", columns="outcome", values="coef").loc[CID]; Sm = att.pivot(index="term", columns="outcome", values="se").loc[CID]; Z = (Tm / Sm).fillna(0)
Lk = linkage(Z.values, "ward"); grp = fcluster(Lk, 4, "maxclust"); cg = pd.DataFrame(dict(candidate=CID, family=[FAM[c] for c in CID], effect_cluster=grp)).join(Z.reset_index(drop=True))
cg.to_csv(os.path.join(OUT, "candidate_effect_clusters.csv"), index=False); RES["candidate_clusters"] = cg.groupby("effect_cluster").candidate.apply(list).to_dict()
# ---------------- 6 overlaps
chs = {c["id"]: {k for k, v in c["channels"].items() if v != 0.0} for c in wall.CANDS}
J_ = pd.DataFrame([[len(chs[a] & chs[b]) / max(1, len(chs[a] | chs[b])) for b in CID] for a in CID], index=CID, columns=CID); J_.to_csv(os.path.join(OUT, "channel_overlap_jaccard.csv"))
RES["overlaps"] = dict(
    channel_overlap_pairs_ge_0_5=int(((J_.values >= 0.5).sum() - len(CID)) / 2),
    tm_mean_pairwise_jaccard=float(J_.loc[[c for c in CID if FAM[c] == "TM"], [c for c in CID if FAM[c] == "TM"]].values[np.triu_indices(10, 1)].mean()),
    concordance_overt_any=float((B.overt_any == J.overt_any).mean()), concordance_eliminated=float((B.eliminated == J.eliminated).mean()),
    overt_count_dist_overlap=float(np.minimum(np.bincount(df.b_overt.clip(upper=30), minlength=31) / len(df), np.bincount(df.w_overt.clip(upper=30), minlength=31) / len(df)).sum()),
    conflict_tank_share=float((df.n_conflict > 0).mean()), conflicts_per_tank=float(df.n_conflict.mean()))
# ---------------- 7 residuals
rs_ = []
e = resid["overt_any"]; base_load = np.log1p(df.b_shed.values)
for nm, v in (("log(1+baseline shed)", base_load), ("baseline overt_any", B.overt_any.values), ("frailty-driven shed in inj tank", np.log1p(df.w_shed.values))):
    r_ = np.corrcoef(e, v)[0, 1]; rs_.append(dict(predictor=nm, corr_with_residual=float(r_), r2=float(r_ ** 2)))
lev = pd.DataFrame(dict(resid=e, cancer=df.cancer, sponge=df.sponge, bo=B.overt_any)).groupby(["cancer", "sponge"]).resid.agg(["mean", "std"]).reset_index()
lev.to_csv(os.path.join(OUT, "residuals_by_group.csv"), index=False)
# how much of the injected-tank outcome is explained by candidates vs by the paired baseline (= seed, base parameters, shocks)
y = J.overt_any.values; X0 = np.column_stack([np.ones(len(df)), B.overt_any.values]); r2_seed = ols(y, X0, ["c", "b"])[2]; r2_cand = ols(y, X, names)[2]
X2 = np.column_stack([X, B.overt_any.values]); r2_both = ols(y, X2, names + ["b"])[2]
RES["residuals"] = dict(r2_inj_overt_by_paired_baseline=r2_seed, r2_inj_overt_by_candidates_plus_group=r2_cand, r2_both=r2_both, residual_corr=rs_,
                        delta_nonzero_share=float((Dl.overt_any != 0).mean()), delta_up_share=float((Dl.overt_any > 0).mean()), delta_down_share=float((Dl.overt_any < 0).mean()),
                        resid_sd_by_group=lev.to_dict("records"))
# ---------------- 8 shading
SB = np.zeros((2, 2, eco.NO + 1, eco.NB))
for s_ in W["shadecm"]:
    i = 1 if s_["sponge"] == "ON" else 0; SB[i, 0] += s_["b"]; SB[i, 1] += s_["w"]
sh = []
for i, sp in enumerate(("OFF", "ON")):
    for j, tg in enumerate(("base", "inj")):
        for o in range(eco.NO + 1):
            tot = SB[i, j, o].sum()
            if tot == 0: continue
            sh.append(dict(sponge=sp, arm=tg, organ=(eco.ORG + ["circulation"])[o], **{b: SB[i, j, o, q] / tot for q, b in enumerate(eco.BAND)}, cell_months=int(tot)))
sh = pd.DataFrame(sh); sh.to_csv(os.path.join(OUT, "shade_bands.csv"), index=False)
dark_share = lambda t: df[f"{t}_shade_dark"] / (df[[f"{t}_shade_{b}" for b in eco.BAND]].sum(1)).clip(lower=1)
act_share = lambda t: df[f"{t}_shade_active"] / (df[[f"{t}_shade_{b}" for b in eco.BAND]].sum(1)).clip(lower=1)
RES["shading"] = dict(dark_share_delta=pdiff(dark_share("w"), dark_share("b")), active_share_delta=pdiff(act_share("w"), act_share("b")),
                      shade_last12_delta=pdiff(df.w_shade_last12, df.b_shade_last12), recon_bad=int(df.b_shade_recon_bad.sum() + df.w_shade_recon_bad.sum()))
ts_ = []
for nm, f in (("dark share", dark_share), ("active share", act_share)):
    y = f("w") - f("b"); tab, *_ = ols(y, X, names); t = tab[tab.term.isin(CID)].copy(); t["metric"] = nm; ts_.append(t)
ts_ = pd.concat(ts_); ts_["q_bh"] = bh(ts_.p.values); ts_.to_csv(os.path.join(OUT, "shade_attribution.csv"), index=False); RES["shade_attr_sig"] = ts_[ts_.q_bh < 0.05].to_dict("records")
# ---------------- 9 timing / first-overt observations (hide vs purge classes: see analyze_ledger.py, the single definition)
# timing: the stellar-lifecycle analog is the only candidate with a random ONSET month (tau = 24 + int(84*aux), recomputed from the seed)
tim = []
for r in df[df.stellar != ""].itertuples():
    d_ = wall.sample_design(wall.mdb.SEEDS[r.cancer] * 1000 + r.k, r.k)["stellar_lifecycle"]; tim.append(dict(idx=r.Index, kind=r.stellar, tau=24 + int(84 * d_["aux"])))
tim = pd.DataFrame(tim); tt = []
if len(tim):
    for kind in ("nova", "white_dwarf"):
        for lo_, hi_ in ((24, 52), (52, 80), (80, 108)):
            m = tim[(tim.kind == kind) & (tim.tau >= lo_) & (tim.tau < hi_)].idx.values
            if len(m) > 30:
                for o in ("overt_any", "reservoir", "n_dormant"):
                    d, l, h = pdiff(J[o][m], B[o][m]); tt.append(dict(kind=kind, onset_months=f"{lo_}-{hi_-1}", outcome=o, n=len(m), delta=d, lo=l, hi=h))
pd.DataFrame(tt).to_csv(os.path.join(OUT, "archive_timing_stellar_onset.csv"), index=False); RES["archive_timing"] = tt
both = (df.b_first_overt_month > 0) & (df.w_first_overt_month > 0)
RES["archive_first_overt_shift"] = dict(n=int(both.sum()), delta_months=pdiff(df.w_first_overt_month[both], df.b_first_overt_month[both]) if both.sum() > 2 else None)
RES["archive_second_arrival"] = "not recorded per niche in this run (would need per-organ arrival histories); not analysed"
json.dump(RES, open(os.path.join(OUT, "wall_results.json"), "w"), indent=1, default=lambda x: x.tolist() if hasattr(x, "tolist") else (list(x) if isinstance(x, tuple) else str(x)))
print("analysis written", OUT, "pairs", len(df))
