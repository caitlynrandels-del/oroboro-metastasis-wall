#!/usr/bin/env python3
"""Wall-run runner: paired (baseline vs joint injection) tanks on the full bio ecosystem + cilia carpet (CC arm config), sponge OFF and ON
in the same batches. Adaptive precision stop: after each batch (>= min seeds) stop when (a) the pooled Wilson 95% half-width of
P(overt) in the injection arm <= 0.01 and (b) every per-candidate attribution coefficient on paired dP(overt) has a 95% CI
half-width <= 0.015; caps: 3000 seeds/type or the wall-clock budget. Then a fixed 'MAX' stress arm (all candidates on at full
strength, 400 seeds/type). Speculative modeling only; no clinical claims."""
import os, sys, time, json, pickle, gzip
import numpy as np, pandas as pd
from multiprocessing import Pool
import eco, mdb, wall, run_eco as RE
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "data", "runs"); os.makedirs(OUT, exist_ok=True)
P = eco.load_base()
ARMS = {"OFF": dict(RE.ARMS["CC_OFF"]), "ON": dict(RE.ARMS["CC_ON"])}
STOP = dict(batch=500, min_seeds=1000, cap=3000, coef_hw=0.015, wilson_hw=0.01, budget_s=float(os.environ.get("WALL_BUDGET_S", 5400)))
NCELLS = 150; NTRAJ = 400
OUTC = ["overt", "dorm_alive", "sponge_alive", "cleared", "lost", "shed", "shed_secondary", "first_overt_month", "ever_dorm_cells"]
RUNK = ["frozen_dormant_organs", "niche_closed_any12", "sponge_locked_store", "membrane_closed_any12", "cil_locked_edges", "cil_wavelock_lung",
        "cil_swept_total", "cil_R_mean_motile", "recon_fail", "recon_checks", "shade_recon_bad", "shade_last12", "n_shocks", "shock_seed_wave", "torch_corr", "levy"]

def flat(r, tag):
    row = r["rows"][0]; run = r["run"]; d = {f"{tag}_{k}": row[k] for k in OUTC}
    d.update({f"{tag}_{k}": (float(run[k]) if k in run else np.nan) for k in RUNK})
    sc = np.asarray(run["shade_cm"]).sum(0); d.update({f"{tag}_shade_{b}": int(sc[i]) for i, b in enumerate(eco.BAND)})
    lb = np.asarray(run["levy_band"]); d.update({f"{tag}_levyband_{b}": float(lb[i]) for i, b in enumerate(eco.BAND)})
    d[f"{tag}_overt_org"] = row["overt_org"]; d[f"{tag}_first_overt_organ"] = row["first_overt_organ"]
    return d

def task(args):
    cancer, k0, k1, mode = args; out = dict(rows=[], events=[], cells=[], traj=[], popups=[], shadecm=[])
    for k in range(k0, k1):
        for sp in ("OFF", "ON"):
            A = ARMS[sp]
            b = wall.run_wall_tank(P, [cancer], k, A, "none"); w = wall.run_wall_tank(P, [cancer], k, A, mode)
            row = dict(cancer=cancer, k=k, sponge=sp == "ON", mode=mode); row.update(flat(b, "b")); row.update(flat(w, "w"))
            for cid, dd in w["design"].items(): row[f"x_{cid}"] = dd["x"]; row[f"inc_{cid}"] = dd["inc"]
            ww = w["wall"]; row.update(torch_calls=ww["torch_calls"], torch_corr_wall=ww["torch_corr_wall"], torch_corr_shock_w=ww["torch_corr_shock"],
                                       torch_corr_build=ww["torch_corr_build"], n_conflict=ww["n_conflict"], n_fixsyntax=ww["n_fixsyntax"], n_popups=ww["n_popups"],
                                       stellar=(w["stellar"] or {}).get("kind", ""), b_torch_calls=b["wall"]["torch_calls"], b_n_fixsyntax=b["wall"]["n_fixsyntax"])
            for i, ch in enumerate(wall.FX.CHANNELS): row[f"chan_{ch}"] = float(ww["chan_mean"][i]); row[f"chansd_{ch}"] = float(ww["chan_sd"][i])
            for ty in wall.POPUP_NAMES: row[f"pop_{ty}"] = sum(p["type"] == ty for p in w["popups"])
            out["rows"].append(row)
            for e in b["events"]: out["events"].append(dict(cancer=cancer, k=k, sponge=sp, arm="base", **e))
            for e in w["events"]: out["events"].append(dict(cancer=cancer, k=k, sponge=sp, arm=mode, **e))
            for p in w["popups"]: out["popups"].append(dict(cancer=cancer, k=k, sponge=sp, **p))
            out["shadecm"].append(dict(cancer=cancer, k=k, sponge=sp, b=np.asarray(b["run"]["shade_cm"]), w=np.asarray(w["run"]["shade_cm"])))
            if k < NCELLS:
                for tag, r in (("b", b), ("w", w)):
                    c = r["cells"]
                    if len(c["org"]): out["cells"].append(dict(cancer=cancer, k=k, sponge=sp, tag=tag, pos=c["pos"], org=c["org"], band=c["band"], st=c["st"]))
            if k < NTRAJ: out["traj"].append(dict(cancer=cancer, k=k, sponge=sp, b=b["traj"], w=w["traj"]))
    return out

XC = [c for c in wall.CID]
def coef_hw(df):
    d = df.copy(); y = (d.w_overt > 0).astype(float) - (d.b_overt > 0).astype(float)
    X = np.column_stack([np.ones(len(d)), d.sponge.astype(float)] + [pd.get_dummies(d.cancer, drop_first=True).astype(float).values] + [d[[f"x_{c}" for c in XC]].values])
    beta, *_ = np.linalg.lstsq(X, y.values, rcond=None); e = y.values - X @ beta
    XtX = np.linalg.pinv(X.T @ X); V = XtX @ (X.T * e ** 2) @ X @ XtX
    se = np.sqrt(np.diag(V))[-len(XC):]; return float((1.96 * se).max())

def run(mode, fixed=None, tag="W"):
    f = os.path.join(OUT, f"{tag}.pkl")
    if os.path.exists(f): print(f"[{tag}] checkpoint exists, skip", flush=True); return
    acc = dict(rows=[], events=[], cells=[], traj=[], popups=[], shadecm=[]); k = 0; t0 = time.time(); stop = None; hist = []
    with Pool(8) as pool:
        while True:
            b = fixed or (STOP["min_seeds"] if k == 0 else STOP["batch"])
            tasks = [(c, s, min(s + 10, k + b), mode) for s in range(k, k + b, 10) for c in mdb.CAN]
            for res in pool.imap_unordered(task, tasks):
                for kk in acc: acc[kk] += res[kk]
            k += b; df = pd.DataFrame(acc["rows"]); n = len(df)
            lo, hi = mdb.wilson(int((df.w_overt > 0).sum()), n); whw = (hi - lo) / 2; chw = coef_hw(df)
            hist.append(dict(seeds_per_type=k, pairs=n, wilson_hw=whw, max_coef_hw=chw, t=time.time() - t0))
            print(f"[{tag}] seeds/type={k} pairs={n} P(overt) inj hw={whw:.4f} max coef hw={chw:.4f} t={time.time()-t0:.0f}s", flush=True)
            if fixed: stop = "fixed"; break
            if k >= STOP["min_seeds"] and whw <= STOP["wilson_hw"] and chw <= STOP["coef_hw"]: stop = "precision"; break
            if k >= STOP["cap"]: stop = "cap"; break
            el = time.time() - t0; per = el / k
            if el + per * STOP["batch"] > STOP["budget_s"]: stop = "budget"; break
    acc["meta"] = dict(tag=tag, mode=mode, seeds_per_type=k, stop=stop, runtime_s=time.time() - t0, history=hist, stop_rule=STOP)
    ev = acc.pop("events")
    with gzip.open(os.path.join(OUT, f"{tag}_events.jsonl.gz"), "wt") as g:
        for e in ev: g.write(json.dumps(e, default=float) + "\n")
    acc["n_events"] = len(ev)
    pickle.dump(acc, open(f + ".tmp", "wb")); os.replace(f + ".tmp", f)
    print(f"[{tag}] DONE stop={stop} seeds/type={k} pairs={len(acc['rows'])} events={len(ev)} recon_fail b/w={int(pd.DataFrame(acc['rows']).b_recon_fail.sum())}/{int(pd.DataFrame(acc['rows']).w_recon_fail.sum())} runtime={time.time()-t0:.0f}s", flush=True)

if __name__ == "__main__":
    which = sys.argv[1:] or ["W", "MAX"]
    if "W" in which: run("joint", tag="W")
    if "MAX" in which: run("max", fixed=400, tag="MAX")
