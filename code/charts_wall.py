#!/usr/bin/env python3
"""Charts for the wall run. Speculative modeling only; no clinical claims."""
import os, json, pickle
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import wall, eco
HERE = os.path.dirname(os.path.abspath(__file__)); AN = os.environ.get("WALL_OUT", os.path.join(HERE, "..", "data", "analysis"))
RUNS = os.environ.get("WALL_RUNS", os.path.join(HERE, "..", "data", "runs")); CH = os.environ.get("WALL_CHARTS", os.path.join(HERE, "..", "charts")); os.makedirs(CH, exist_ok=True)
R = json.load(open(os.path.join(AN, "wall_results.json"))); FC = {"TM": "#2e7d32", "EL": "#1565c0", "AS": "#6a1b9a", "RV": "#ef6c00"}
NOTE = "Speculative architecture-testbed model output. Not clinical evidence; traditional-medicine entries are model inputs, not recommendations."
def save(fig, n): fig.text(0.01, 0.005, NOTE, fontsize=6, color="gray"); fig.savefig(os.path.join(CH, n), dpi=110, bbox_inches="tight"); plt.close(fig)
# 1 overall paired deltas
ov = pd.read_csv(os.path.join(AN, "overall_paired.csv")); ov = ov[ov.cancer == "all"]
fig, ax = plt.subplots(1, 1, figsize=(8, 4)); outs = ["overt_any", "eliminated", "reservoir", "clear_frac"]
for i, sp in enumerate(["OFF", "ON", "all"]):
    s = ov[ov.sponge == sp].set_index("outcome").loc[outs]; x = np.arange(len(outs)) + (i - 1) * 0.25
    ax.errorbar(x, s.delta, yerr=[s.delta - s.lo, s.hi - s.delta], fmt="o", capsize=3, label=f"sponge {sp}")
ax.axhline(0, color="k", lw=0.7); ax.set_xticks(range(len(outs))); ax.set_xticklabels(outs); ax.set_ylabel("paired delta (injected - baseline)"); ax.legend(); ax.set_title("01 Joint injection vs paired baseline (95% CI)")
save(fig, "01_overall_paired_deltas.png")
# 2/3 forest plots
att = pd.read_csv(os.path.join(AN, "attribution.csv"))
for j, o in enumerate(["overt_any", "eliminated", "clear_frac", "reservoir"]):
    t = att[att.outcome == o].set_index("term").loc[wall.CID[::-1]]
    fig, ax = plt.subplots(figsize=(7, 8)); y = np.arange(len(t))
    ax.errorbar(t.coef, y, xerr=[t.coef - t.lo, t.hi - t.coef], fmt="none", ecolor="gray", capsize=2)
    ax.scatter(t.coef, y, c=[FC[f] for f in t.family], zorder=3, s=[60 if s else 20 for s in t.stuck])
    for yy, (q, s) in enumerate(zip(t.q_bh, t.stuck)):
        if q < 0.05: ax.text(ax.get_xlim()[1] if False else t.hi.max() * 1.05 + 1e-4, yy, "stuck" if s else "BH<0.05", fontsize=7, va="center")
    ax.axvline(0, color="k", lw=0.7); ax.set_yticks(y); ax.set_yticklabels(t.index, fontsize=8)
    ax.set_xlabel(f"effect on paired delta {o} per unit dose (EL: per unit availability)"); ax.set_title(f"{2+j:02d} Candidate attribution: {o}\n(green TM, blue EL, purple AS analog, orange RV; big dot = stuck)")
    save(fig, f"{2+j:02d}_attribution_{o}.png")
# 6 Shapley-like variance shares
t = att[att.outcome == "overt_any"].sort_values("shapley_var_share_of_delta", ascending=True)
fig, ax = plt.subplots(figsize=(7, 7)); ax.barh(t.term, t.shapley_var_share_of_delta, color=[FC[f] for f in t.family]); ax.set_xlabel("share of variance of paired delta P(overt) (additive Shapley-like)")
ax.set_title(f"06 How much of the per-tank change each candidate explains\n(all candidates together: R2 = {R['r2_candidates_on_delta']['overt_any']:.3f})"); save(fig, "06_shapley_shares_overt.png")
# 7 channel effects
ce = pd.read_csv(os.path.join(AN, "channel_effects.csv")); fig, axs = plt.subplots(1, 2, figsize=(10, 4.5))
for ax, o in zip(axs, ["overt_any", "eliminated"]):
    t = ce[ce.outcome == o]; y = np.arange(len(t)); ax.errorbar(t.coef, y, xerr=[t.coef - t.lo, t.hi - t.coef], fmt="o", capsize=2); ax.axvline(0, color="k", lw=0.7)
    ax.set_yticks(y); ax.set_yticklabels(t.term); ax.set_title(f"{o}: per unit mean log-multiplier")
fig.suptitle("07 Mechanism channels (what actually moves the outcome)"); save(fig, "07_channel_effects.png")
# 8 family effects
fe = pd.read_csv(os.path.join(AN, "family_effects.csv")); fig, ax = plt.subplots(figsize=(7, 4))
for i, o in enumerate(["overt_any", "eliminated", "reservoir"]):
    t = fe[fe.outcome == o]; x = np.arange(4) + (i - 1) * 0.25
    ax.errorbar(x, t.effect_at_mean_design, yerr=[t.effect_at_mean_design - t.lo, t.hi - t.effect_at_mean_design], fmt="o", capsize=3, label=o)
ax.set_xticks(range(4)); ax.set_xticklabels(["TM medicines", "EL elements", "AS analogs", "RV pop-ups"]); ax.axhline(0, color="k", lw=0.7); ax.legend(); ax.set_title("08 Family totals at the sampled mean design")
save(fig, "08_family_effects.png")
# 9 torch / fixSyntax / conflict counts
E = R["events"]; items = {}
for k, v in E["by_kind"].items():
    run, arm, kind = k.split("|"); items[f"{run} {arm}: {kind}"] = v
items["shock param-jump torch corrections (inj tanks)"] = E["torch_corr_from_shock_param_jumps_inj"]; items["shock param-jump torch corrections (base tanks)"] = E["torch_corr_from_shock_param_jumps_base"]
fig, ax = plt.subplots(figsize=(8, 4.5)); ks = sorted(items, key=items.get); ax.barh(ks, [items[k] for k in ks]); ax.set_xscale("symlog"); ax.set_title("09 Redstone torch / fixSyntax / conflict events (counts)")
save(fig, "09_torch_fixsyntax_counts.png")
# 10 locked edges
lk = pd.read_csv(os.path.join(AN, "locked_edges.csv")); fig, ax = plt.subplots(figsize=(8, 4.5)); y = np.arange(len(lk))
ax.errorbar(lk.delta, y, xerr=[lk.delta - lk.lo, lk.hi - lk.delta], fmt="o", capsize=2); ax.axvline(0, color="k", lw=0.7); ax.set_yticks(y); ax.set_yticklabels([f"{m} [sp {s}]" for m, s in zip(lk.metric, lk.sponge)], fontsize=7)
ax.set_title("10 Locked edges: paired delta (injected - baseline)"); save(fig, "10_locked_edges.png")
# 11 shading
sh = pd.read_csv(os.path.join(AN, "shade_bands.csv")); fig, axs = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
for ax, sp in zip(axs, ["OFF", "ON"]):
    s = sh[(sh.sponge == sp) & (sh.organ != "circulation")]; orgs = [o for o in eco.ORG if o in set(s.organ)]; x = np.arange(len(orgs))
    for j, (arm, off) in enumerate((("base", -0.2), ("inj", 0.2))):
        q = s[s.arm == arm].set_index("organ").loc[orgs]; bottom = np.zeros(len(orgs))
        for b, col in zip(eco.BAND, ["#222", "#5c6bc0", "#ffb300", "#d32f2f"]):
            ax.bar(x + off, q[b], 0.38, bottom=bottom, color=col, label=b if (j == 0 and ax is axs[0]) else None, edgecolor="w" if arm == "inj" else None, hatch="//" if arm == "inj" else None); bottom += q[b].values
    ax.set_xticks(x); ax.set_xticklabels(orgs, rotation=30); ax.set_title(f"sponge {sp}: left base, right (hatched) injected")
axs[0].legend(fontsize=7); fig.suptitle("11 Cell shading (PROVISIONAL) band shares of cell-months by organ"); save(fig, "11_shading_bands.png")
# 12 trajectory regimes
W = pickle.load(open(os.path.join(RUNS, "W.pkl"), "rb")); TR = W["traj"]; tc = R["trajectory_clusters"]
F = np.array([np.log1p(np.asarray(t["w"], float)[:, [0, 1, 2, 5]]).ravel() for t in TR]); Fz = (F - F.mean(0)) / (F.std(0) + 1e-9)
from sklearn.cluster import KMeans
lab = KMeans(tc["k"], n_init=10, random_state=0).fit_predict(Fz); fig, axs = plt.subplots(1, 3, figsize=(12, 3.8)); mo = np.arange(6, 121, 6)
for ax, (si, nm) in zip(axs, ((1, "dormant"), (2, "overt"), (0, "circulating"))):
    for r in range(tc["k"]):
        a = np.array([np.asarray(t["w"], float)[:, si] for t, l in zip(TR, lab) if l == r]); ax.plot(mo, a.mean(0), label=f"regime {r} (n={len(a)})")
    ax.set_title(nm); ax.set_xlabel("month")
axs[0].legend(fontsize=7); fig.suptitle(f"12 Trajectory regimes of injected tanks (k-means, k={tc['k']}, silhouette {tc['silhouette']:.2f})"); save(fig, "12_trajectory_regimes.png")
# 13 3D snapshot of settled cells, base vs injected (exemplar with most cells among tanks with cells)
cells = W["cells"]; key = max({(c["cancer"], c["k"], c["sponge"]) for c in cells}, key=lambda q: sum(len(c["org"]) for c in cells if (c["cancer"], c["k"], c["sponge"]) == q))
fig = plt.figure(figsize=(10, 4.8))
for i, tag in enumerate(("b", "w")):
    ax = fig.add_subplot(1, 2, i + 1, projection="3d"); c = [c for c in cells if (c["cancer"], c["k"], c["sponge"]) == key and c["tag"] == tag]
    if c:
        c = c[0]; p = np.asarray(c["pos"]); ax.scatter(p[:, 0], p[:, 1], p[:, 2], c=np.asarray(c["band"]), cmap=matplotlib.colors.ListedColormap(["#222", "#5c6bc0", "#ffb300", "#d32f2f"]), vmin=0, vmax=3, s=8)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.set_zlim(0, 1); ax.set_title(("baseline" if tag == "b" else "injected") + f" {key[0]} k{key[1]} sponge {key[2]}")
fig.suptitle("13 Settled cells at month 120 in the 3D tank, coloured by shade band"); save(fig, "13_tank3d_pair.png")
# 14 adaptive stop history
h = pd.DataFrame(R["run"]["history"])
if len(h):
  fig, ax = plt.subplots(figsize=(6, 3.5)); ax.plot(h.seeds_per_type, h.max_coef_hw, "o-", label="max coefficient CI half-width (target 0.015)"); ax.plot(h.seeds_per_type, h.wilson_hw, "s-", label="Wilson half-width P(overt) (target 0.01)")
  ax.axhline(0.015, ls="--", color="C0"); ax.axhline(0.01, ls="--", color="C1"); ax.set_xlabel("seeds per cancer type"); ax.legend(fontsize=7); ax.set_title("14 Adaptive precision stop"); save(fig, "14_adaptive_stop.png")
# 15 candidate effect clusters heatmap
cg = pd.read_csv(os.path.join(AN, "candidate_effect_clusters.csv")).sort_values(["effect_cluster", "family"]); cols = ["overt_any", "eliminated", "reservoir", "clear_frac", "n_overt"]
fig, ax = plt.subplots(figsize=(6, 8)); v = cg[cols].values; m = np.abs(v).max(); im = ax.imshow(v, cmap="RdBu_r", vmin=-m, vmax=m, aspect="auto")
ax.set_yticks(range(len(cg))); ax.set_yticklabels([f"{c} [{f}] g{g}" for c, f, g in zip(cg.candidate, cg.family, cg.effect_cluster)], fontsize=7); ax.set_xticks(range(len(cols))); ax.set_xticklabels(cols, rotation=30)
plt.colorbar(im, label="t statistic"); ax.set_title("15 Candidate effect clusters (Ward, 4 groups)"); save(fig, "15_candidate_effect_clusters.png")
print("charts written", CH)
# ---------------- ledger extension charts (if present)
LR = os.path.join(AN, "ledger_results.json")
if os.path.exists(LR):
    F = pd.read_csv(os.path.join(AN, "ledger_F_timing.csv")); F = F[F.sponge == "all"]
    fig, axs = plt.subplots(1, 4, figsize=(15, 3.8))
    for ax, o in zip(axs, ["reservoir", "n_dormant", "overt_any", "dormant_in_history_voxels"]):
        s = F[(F.outcome == o) & (F.stop == 121)].sort_values("start"); ax.errorbar(s.start, s.delta, yerr=[s.delta - s.lo, s.hi - s.delta], fmt="o-", capsize=3, label="from start to month 120")
        w = F[(F.outcome == o) & (F.stop == 61)]
        if len(w): ax.errorbar([1], w.delta, yerr=[w.delta - w.lo, w.hi - w.delta], fmt="s", color="C3", capsize=3, label="months 1-60 then withdrawn")
        ax.axhline(0, color="k", lw=0.7); ax.set_xlabel("blocker start month"); ax.set_title(o)
    axs[0].legend(fontsize=7); axs[0].set_ylabel("paired delta vs ledger-on baseline"); fig.suptitle("16 Timing sweep: when does blocking new archive storage stop working? (blocker set, ledger on)")
    save(fig, "16_timing_sweep.png")
    D = pd.read_csv(os.path.join(AN, "ledger_D_second_arrival.csv")); fig, ax = plt.subplots(figsize=(8, 4)); lab = D.arrival.unique(); x = np.arange(len(lab))
    for i, arm in enumerate(D.arm.unique()):
        s = D[D.arm == arm].set_index("arrival").loc[lab]; ax.errorbar(x + (i - 0.5) * 0.25, s.p, yerr=[s.p - s.lo, s.hi - s.p], fmt="o", capsize=3, label=arm)
    ax.set_xticks(x); ax.set_xticklabels(lab, rotation=15, fontsize=8); ax.set_ylabel("share of arrivals that later colonised"); ax.legend(fontsize=7); ax.set_title("17 Establishment by arrival history (Wilson 95% CI)")
    save(fig, "17_second_arrival.png")
    E = pd.read_csv(os.path.join(AN, "ledger_E_hide_vs_purge.csv")); fig, ax = plt.subplots(figsize=(7, 6))
    for r in E.itertuples():
        ax.scatter(r.overt_z_n_overt, r.purge_z_n_dormant, c=FC[r.family], s=60 if r.stuck_v2 else 18); ax.annotate(r.candidate, (r.overt_z_n_overt, r.purge_z_n_dormant), fontsize=6)
    for v in (-2.6, 2.6): ax.axhline(v, ls=":", color="gray"); ax.axvline(v, ls=":", color="gray")
    ax.set_xlabel("z: reduces overt lesion count  (right = fewer lesions)"); ax.set_ylabel("z: clears the dormant archive  (up = fewer dormant cells)")
    ax.set_title("18 Hide (right, flat) vs purge (right, up); big dot = stuck (v2)"); save(fig, "18_hide_vs_purge.png")
    print("ledger charts written")
