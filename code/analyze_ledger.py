#!/usr/bin/env python3
"""Analysis of the ledger extension (state-archive framing; launcher/knowledge/state_archive_potato.md):
 A ledger effect itself; B ledger x joint injection; C attribution with the ledger on + updated 'stuck' criteria;
 D second-arrival establishment conditioned on niche history; E hide vs overwrite/purge classes; F timing sweep.
Writes ../data/analysis/ledger_*.csv and ledger_results.json. Speculative modeling only; no clinical claims."""
import os, json, pickle, math
import numpy as np, pandas as pd
from scipy import stats
import wall
HERE = os.path.dirname(os.path.abspath(__file__)); RUNS = os.environ.get("WALL_RUNS", os.path.join(HERE, "..", "data", "runs")); OUT = os.environ.get("WALL_OUT", os.path.join(HERE, "..", "data", "analysis"))
CID = wall.CID; FAM = {c["id"]: c["family"] for c in wall.CANDS}; RES = {}
def wilson(x, n, z=1.96):
    if n == 0: return (np.nan, np.nan)
    p = x / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return (c - h, c + h)
def pdiff(a, b):
    d = np.asarray(a, float) - np.asarray(b, float); m = d.mean(); se = d.std(ddof=1) / math.sqrt(len(d)); return (m, m - 1.96 * se, m + 1.96 * se)
def outcomes(df, t):
    o = pd.DataFrame(index=df.index); o["overt_any"] = (df[f"{t}_overt"] > 0).astype(float)
    o["eliminated"] = ((df[f"{t}_overt"] == 0) & (df[f"{t}_dorm_alive"] == 0) & (df[f"{t}_sponge_alive"] == 0)).astype(float)
    o["reservoir"] = ((df[f"{t}_dorm_alive"] + df[f"{t}_sponge_alive"]) > 0).astype(float); o["clear_frac"] = df[f"{t}_cleared"] / df[f"{t}_shed"].clip(lower=1)
    o["n_overt"] = df[f"{t}_overt"].astype(float); o["n_dormant"] = df[f"{t}_dorm_alive"].astype(float); return o
OUTS = ["overt_any", "eliminated", "reservoir", "clear_frac", "n_overt", "n_dormant"]
def ols(y, X, names):
    X = np.asarray(X, float); y = np.asarray(y, float); XtX = np.linalg.pinv(X.T @ X); b = XtX @ X.T @ y; e = y - X @ b
    V = XtX @ (X.T * e ** 2) @ X @ XtX; se = np.sqrt(np.maximum(np.diag(V), 0)); p = 2 * stats.norm.sf(np.abs(b / np.where(se > 0, se, np.nan)))
    return pd.DataFrame(dict(term=names, coef=b, se=se, lo=b - 1.96 * se, hi=b + 1.96 * se, p=p))
def design(df):
    cols = [np.ones(len(df)), df.sponge.astype(float).values]; names = ["const", "sponge_on"]
    for c in sorted(df.cancer.unique())[1:]: cols.append((df.cancer == c).astype(float).values); names.append(f"cancer_{c}")
    for c in CID: cols.append(df[f"x_{c}"].values); names.append(c)
    return np.column_stack(cols), names
def bh(p):
    p = np.asarray(p); n = len(p); o = np.argsort(p); q = np.empty(n); prev = 1.0
    for i in range(n - 1, -1, -1): prev = min(prev, p[o[i]] * n / (i + 1)); q[o[i]] = prev
    return q
W = pd.DataFrame(pickle.load(open(os.path.join(RUNS, "W.pkl"), "rb"))["rows"]); LD = pickle.load(open(os.path.join(RUNS, "LEDGER.pkl"), "rb")); L = pd.DataFrame(LD["rows"]); meta = LD["meta"]
RES["meta"] = dict(runtime_s=meta["runtime_s"], N_LW=meta["N_LW"], N_T=meta["N_T"], windows=meta["windows"], blockers=meta["blockers"], ledger_params=meta["ledger_params"], extra_arms=meta["extra"],
                   arm_rows=L.arm.value_counts().to_dict(), recon_fail=int(L.b_recon_fail.sum() + L.w_recon_fail.fillna(0).sum()), shade_recon_bad=int(L.b_shade_recon_bad.sum() + L.w_shade_recon_bad.fillna(0).sum()))
key = ["cancer", "k", "sponge"]
LW = L[L.arm == "LW"].reset_index(drop=True); Wm = W.merge(LW[key], on=key).set_index(key).loc[LW.set_index(key).index].reset_index()
# A ledger effect on the un-injected tank: LW baseline (ledger ON) - W baseline (ledger OFF), same seeds
BA = outcomes(LW, "b"); B0 = outcomes(Wm, "b"); A = []
for sp in (None, False, True):
    m = np.ones(len(LW), bool) if sp is None else (LW.sponge == sp).values
    for o in OUTS: d = pdiff(BA[o][m], B0[o][m]); A.append(dict(sponge="all" if sp is None else ("ON" if sp else "OFF"), outcome=o, off=B0[o][m].mean(), on=BA[o][m].mean(), delta=d[0], lo=d[1], hi=d[2]))
A = pd.DataFrame(A); A.to_csv(os.path.join(OUT, "ledger_A_effect_on_baseline.csv"), index=False); RES["A_ledger_effect"] = A.to_dict("records")
RES["A_changed_tanks_share"] = float(((LW.b_overt != Wm.b_overt) | (LW.b_dorm_alive != Wm.b_dorm_alive) | (LW.b_cleared != Wm.b_cleared)).mean())
# B ledger x injection: DiD = (inj-base | ledger on) - (inj-base | ledger off)
JA = outcomes(LW, "w"); J0 = outcomes(Wm, "w"); Bt = []
for o in OUTS:
    on = (JA[o] - BA[o]).values; off = (J0[o] - B0[o]).values; d = pdiff(on, off)
    Bt.append(dict(outcome=o, injection_effect_ledger_off=off.mean(), injection_effect_ledger_on=on.mean(), did=d[0], lo=d[1], hi=d[2]))
Bt = pd.DataFrame(Bt); Bt.to_csv(os.path.join(OUT, "ledger_B_injection_x_ledger.csv"), index=False); RES["B_did"] = Bt.to_dict("records")
# C attribution with the ledger on, and W attribution on the same seeds
X, names = design(LW); X0, _ = design(Wm); C = []
for o in OUTS:
    t1 = ols((JA[o] - BA[o]).values, X, names); t0 = ols((J0[o] - B0[o]).values, X0, names)
    t = t1[t1.term.isin(CID)].copy().rename(columns=dict(coef="coef_on", se="se_on", lo="lo_on", hi="hi_on", p="p_on")); t0 = t0.set_index("term")
    t["coef_off_same_seeds"] = t.term.map(t0.coef); t["p_off_same_seeds"] = t.term.map(t0.p); t["outcome"] = o; C.append(t)
C = pd.concat(C); C["q_on"] = bh(C.p_on.values); C.to_csv(os.path.join(OUT, "ledger_C_attribution_ledger_on.csv"), index=False)
# E hide vs overwrite/purge + updated stuck criteria (W full sample = primary; ledger-on = robustness)
att = pd.read_csv(os.path.join(OUT, "attribution.csv")); a2 = att.set_index(["term", "outcome"]); c2 = C.set_index(["term", "outcome"]); E = []
thr_map = {c["id"]: any(ch in ("col", "perm") and isinstance(v, float) and v != 0 for ch, v in c["channels"].items()) for c in wall.CANDS}
for c in CID:
    ov = a2.loc[(c, "n_overt")]; oa = a2.loc[(c, "overt_any")]; dm = a2.loc[(c, "n_dormant")]; rv = a2.loc[(c, "reservoir")]; el = a2.loc[(c, "eliminated")]
    overt_down = (ov.q_bh < 0.05 and ov.coef < 0) or (oa.q_bh < 0.05 and oa.coef < 0); overt_up = (ov.q_bh < 0.05 and ov.coef > 0) or (oa.q_bh < 0.05 and oa.coef > 0)
    dorm_down = (dm.q_bh < 0.05 and dm.coef < 0) or (rv.q_bh < 0.05 and rv.coef < 0); dorm_up = (dm.q_bh < 0.05 and dm.coef > 0) or (rv.q_bh < 0.05 and rv.coef > 0)
    if overt_down and dorm_down: cls = "overwrite/purge: dormant archive cleared"
    elif overt_down and thr_map[c]: cls = "overwrite: threshold shift (col/perm) with archive flat"
    elif overt_down: cls = "hide: overt down, archive flat"
    elif dorm_down: cls = "purge only: archive cleared, overt n.s."
    elif overt_up or dorm_up: cls = "expose/feed: overt or archive up"
    else: cls = "no detectable effect"
    stuck_w = bool(att[(att.term == c) & att.stuck].shape[0] > 0)
    rob = [o for o in OUTS if (a2.loc[(c, o)].stuck) and (c2.loc[(c, o)].q_on < 0.05) and np.sign(c2.loc[(c, o)].coef_on) == np.sign(a2.loc[(c, o)].coef)]
    purge_score = float(-dm.coef / dm.se) if dm.se > 0 else 0.0; hide_score = float(-ov.coef / ov.se) if ov.se > 0 else 0.0
    E.append(dict(candidate=c, family=FAM[c], archive_class=cls, threshold_shift_by_mapping=thr_map[c], purge_z_n_dormant=purge_score, overt_z_n_overt=hide_score,
                  stuck_W=stuck_w, stuck_outcomes_W=";".join(att[(att.term == c) & att.stuck].outcome), robust_with_ledger_on=";".join(rob),
                  stuck_v2=bool(stuck_w and len(rob) > 0), stuck_v2_class=(cls if stuck_w and len(rob) > 0 else "")))
E = pd.DataFrame(E); E.to_csv(os.path.join(OUT, "ledger_E_hide_vs_purge.csv"), index=False); RES["E_classes"] = E.to_dict("records")
# D second-arrival establishment (pooled cell counts); ledger off (OBS, recorded only) vs on (LW baseline, same seeds k < N_T)
OB = L[L.arm == "OBS"]; LWb = LW[LW.k < meta["N_T"]]; D = []
for nm, d_, t in (("ledger OFF (recorded only)", OB, "b"), ("ledger ON", LWb, "b")):
    for cls, a_, e_ in (("first arrival", "arr_first", "est_first"), ("second arrival", "arr_second", "est_second"), ("second, history score >= 0.5", "arr_second_hiL", "est_second_hiL"), ("second, history score < 0.5", "arr_second_loL", "est_second_loL")):
        n = int(d_[f"{t}_L_{a_}"].sum()); x = int(d_[f"{t}_L_{e_}"].sum()); lo, hi = wilson(x, n); D.append(dict(arm=nm, arrival=cls, arrivals=n, established=x, p=x / max(1, n), lo=lo, hi=hi))
D = pd.DataFrame(D); D.to_csv(os.path.join(OUT, "ledger_D_second_arrival.csv"), index=False); RES["D_second_arrival"] = D.to_dict("records")
RES["D_archive"] = dict(dormant_in_history_voxels_share_on=float(LWb.b_L_dormant_in_history_voxels.sum() / max(1, LWb.b_L_dormant_total.sum())),
                        archive_voxels_mean_on=float(LWb.b_L_archive_voxels.mean()), archive_voxels_mean_off=float(OB.b_L_archive_voxels.mean()))
# F timing sweep
F = []
for arm in sorted(L.arm.unique()):
    if not arm.startswith("T_"): continue
    d_ = L[L.arm == arm]; s, e = int(d_.start.iloc[0]), int(d_.stop.iloc[0]); Bb = outcomes(d_, "b"); Jj = outcomes(d_, "w")
    for sp in (None, False, True):
        m = np.ones(len(d_), bool) if sp is None else (d_.sponge == sp).values
        for o in OUTS + ["archive_voxels", "dormant_in_history_voxels"]:
            if o in OUTS: a_, b_ = Jj[o][m], Bb[o][m]
            else: a_, b_ = d_[f"w_L_{o}"][m], d_[f"b_L_{o}"][m]
            dd = pdiff(a_, b_); F.append(dict(window=f"{s}-{e-1}", start=s, stop=e, sponge="all" if sp is None else ("ON" if sp else "OFF"), outcome=o, n=int(m.sum()), base=float(np.mean(b_)), inj=float(np.mean(a_)), delta=dd[0], lo=dd[1], hi=dd[2]))
F = pd.DataFrame(F); F.to_csv(os.path.join(OUT, "ledger_F_timing.csv"), index=False); RES["F_timing"] = F[F.sponge == "all"].to_dict("records")
cut = {}
for o in ("reservoir", "n_dormant", "overt_any"):
    s_ = F[(F.sponge == "all") & (F.outcome == o) & (F.stop == 121)].sort_values("start"); fail = s_[(s_.hi >= 0) | (s_.delta.abs() < (0.01 if o != "n_dormant" else 0.05))]
    cut[o] = dict(first_start_without_detectable_reduction=(int(fail.start.iloc[0]) if len(fail) else None), starts_tested=s_.start.tolist())
RES["F_cutoff"] = cut
json.dump(RES, open(os.path.join(OUT, "ledger_results.json"), "w"), indent=1, default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x))
print("ledger analysis written")
