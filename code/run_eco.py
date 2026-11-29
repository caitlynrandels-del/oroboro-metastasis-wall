#!/usr/bin/env python3
"""Ecosystem-mode runner: arms, adaptive precision stop rule (pooled Wilson 95% half-width <= 0.01 on P(overt), P(reservoir),
P(eliminated); batches of 200 seeds/type, min 400, cap 3000), multiprocessing, per-batch checkpoints. Speculative modeling only."""
import os, sys, json, time, pickle
import numpy as np, pandas as pd
from multiprocessing import Pool
import eco, mdb
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "data", "runs"); os.makedirs(OUT, exist_ok=True)
L = eco.LAYERS_ALL
ARMS = {
 "A_OFF": dict(sponge=False, layers=[], couple=False, desc="sync-null: simultaneous update only (no 3D coupling, no layers, fixed params, no shocks)"),
 "A_ON": dict(sponge=True, layers=[], couple=False, desc="sync-null + sponge"),
 "Alag_OFF": dict(sponge=False, layers=[], couple=False, lag_env=True, desc="diagnostic: sync-null with v4-style lagged load/mean-epi"),
 "B_OFF": dict(sponge=False, layers=L, couple=True, desc="tank-fixed: 3D + all cross-interactions + all layers, calibrated params, no shocks"),
 "B_ON": dict(sponge=True, layers=L, couple=True, desc="tank-fixed + sponge"),
 "C0_OFF": dict(sponge=False, layers=L, couple=True, vary=True, desc="tank + joint parameter variability, no shocks"),
 "C0_ON": dict(sponge=True, layers=L, couple=True, vary=True, desc="tank + joint variability + sponge, no shocks"),
 "C_OFF": dict(sponge=False, layers=L, couple=True, vary=True, shocks=True, desc="FULL ecosystem: tank + joint variability + mid-run shocks"),
 "C_ON": dict(sponge=True, layers=L, couple=True, vary=True, shocks=True, desc="FULL ecosystem + sponge"),
 "Cas_OFF": dict(sponge=False, layers=L, couple=True, vary=True, shocks=True, mode="async", fixed=400, desc="FULL ecosystem, random-order asynchronous update"),
 "Cas_ON": dict(sponge=True, layers=L, couple=True, vary=True, shocks=True, mode="async", fixed=400, desc="FULL ecosystem + sponge, asynchronous"),
 "D_OFF": dict(sponge=False, layers=L, couple=True, vary=True, shocks=True, mixed=True, desc="MIXED tank: all five lineages in one body, full ecosystem"),
 "D_ON": dict(sponge=True, layers=L, couple=True, vary=True, shocks=True, mixed=True, desc="MIXED tank + sponge"),
}
for _sp in ("OFF", "ON"):   # follow-up arms (added after the first analysis showed a large shock effect): one shock type at a time, same per-type rate as C
    for _ty in ("inflammation", "perm_shift", "immune_dip", "seed_wave", "param_jump"):
        ARMS[f"S_{_ty}_{_sp}"] = dict(sponge=_sp == "ON", layers=L, couple=True, vary=True, shocks=True, shock_cfg=dict(types=[_ty], rate=1 / 120.0),
                                       desc=f"follow-up: joint variability + only '{_ty}' shocks at rate 1/120 per month")
    ARMS[f"Cnw_{_sp}"] = dict(sponge=_sp == "ON", layers=L, couple=True, vary=True, shocks=True,
                               shock_cfg=dict(types=["inflammation", "perm_shift", "immune_dip", "param_jump"], rate=4 / 120.0),
                               desc="follow-up: full ecosystem without seed waves (other four shock types at the same per-type rate)")
for _sp in ("OFF", "ON"):
    ARMS[f"Dnw_{_sp}"] = dict(sponge=_sp == "ON", layers=L, couple=True, vary=True, shocks=True, mixed=True,
                               shock_cfg=dict(types=["inflammation", "perm_shift", "immune_dip", "param_jump"], rate=4 / 120.0),
                               desc="follow-up: mixed tank without seed waves (clean solo-vs-mixed contrast against Cnw)")
for _sp in ("OFF", "ON"):   # CONSTRUCT follow-up (user clarification 2026-11-28): ciliated lining ('carpet') + strings, on top of the full ecosystem
    ARMS[f"CC_{_sp}"] = dict(sponge=_sp == "ON", layers=L, couple=True, vary=True, shocks=True, cilia=True, desc="FULL ecosystem + ciliated carpet with strings (Oroboro construct)")
    ARMS[f"CCnw_{_sp}"] = dict(sponge=_sp == "ON", layers=L, couple=True, vary=True, shocks=True, cilia=True,
                                shock_cfg=dict(types=["inflammation", "perm_shift", "immune_dip", "param_jump"], rate=4 / 120.0), desc="carpet + strings, no seed waves (vs Cnw)")
ARMS["CCcut_OFF"] = dict(sponge=False, layers=L, couple=True, vary=True, shocks=True, cilia=True, cilia_cfg=dict(K_hh=0.0, K_oo=0.0, c_hold=0.0),
                         desc="carpet with all strings cut (no hair-hair, organ-organ or hair-cell coupling): hairs beat independently")
ARMS["CCnoT_OFF"] = dict(sponge=False, layers=L, couple=True, vary=True, shocks=True, cilia=True, cilia_cfg=dict(K_oo=0.0), desc="carpet, organ-organ tethers cut only")
ARMS["DCC_OFF"] = dict(sponge=False, layers=L, couple=True, vary=True, shocks=True, mixed=True, cilia=True, desc="MIXED tank + carpet + strings")
STOP = dict(target_hw=0.01, batch=200, min_seeds=400, cap=3000)
NVERIFY = 3; NCELLS = 400; WIN = (-12, 24)
P = eco.load_base()

def _windows(res, rs):
    w0, w1 = WIN; L_ = w1 - w0 + 1; T = len(res["col"]); out = []
    series = np.stack([res["col"], res["clr"], res["exit"], res["act"]]).astype(float)
    evs = [(e["type"], e["m"]) for e in res["shocks"]] + [("pseudo", int(rs.integers(1, T + 1)))]
    for ty, m in evs:
        win = np.full((4, L_), np.nan); t0 = m - 1
        for q in range(L_):
            t = t0 + w0 + q
            if 0 <= t < T: win[:, q] = series[:, t]
        out.append((ty, win))
    return out

def task(args):
    arm, cancers, k0, k1 = args
    A = ARMS[arm]; mode = A.get("mode", "sync"); rows = []; runs = []; params = []; traj = []; wins = {}; cells = []; colser = np.zeros(120); ver = dict(n=0, bad=0)
    shocks = []
    for k in range(k0, k1):
        groups = [list(mdb.CAN)] if A.get("mixed") else [[c] for c in cancers]
        for lin in groups:
            r = eco.run_tank(P, lin, k, A, mode=mode)
            tag = "MIXED" if A.get("mixed") else lin[0]
            if k < NVERIFY and mode == "sync":
                b = eco.run_tank(P, lin, k, A, mode="decomp"); ver["n"] += 1; ver["bad"] += (b["run"]["sig"] != r["run"]["sig"]) or b["run"]["recon_fail"] > 0
            for x in r["rows"]: x.update(arm=arm, tank=tag); rows.append(x)
            runs.append(dict(arm=arm, tank=tag, k=k, **r["run"])); params.append(dict(arm=arm, tank=tag, k=k, **r["params"]))
            traj.append(r["traj"]); colser += r["col"]
            rs = np.random.default_rng([k, len(tag), 31337])
            for ty, w in _windows(r, rs):
                d = wins.setdefault(ty, dict(s=np.zeros_like(w), s2=np.zeros_like(w), n=np.zeros_like(w)))
                ok = ~np.isnan(w); d["s"][ok] += w[ok]; d["s2"][ok] += w[ok] ** 2; d["n"][ok] += 1
            shocks += [dict(arm=arm, tank=tag, k=k, **e) for e in r["shocks"]]
            if k < NCELLS:
                c = r["cells"]
                if len(c["org"]): cells.append(dict(tank=tag, k=k, **c))
    return dict(rows=rows, runs=runs, params=params, traj=traj, wins=wins, cells=cells, colser=colser, ver=ver, shocks=shocks)

def hw(df):
    el = (df.overt == 0) & (df.dorm_alive == 0) & (df.sponge_alive == 0); res = (df.dorm_alive + df.sponge_alive) > 0; n = len(df); o = {}
    for key, s in (("overt_any", df.overt > 0), ("reservoir_any", res), ("eliminated", el)):
        lo, hi = mdb.wilson(int(s.sum()), n); o[key] = (hi - lo) / 2
    return o

def run_arm(arm, pool):
    f = os.path.join(OUT, f"{arm}.pkl")
    if os.path.exists(f): print(f"[{arm}] checkpoint exists, skip", flush=True); return
    A = ARMS[arm]; t0 = time.time(); acc = None; k = 0; stop = None
    while True:
        b = STOP["batch"] if k >= STOP["min_seeds"] or A.get("fixed") else STOP["min_seeds"]
        if A.get("fixed"): b = A["fixed"]
        chunk = 10 if not A.get("mixed") else 5
        tasks = [(arm, mdb.CAN, s, min(s + chunk, k + b)) for s in range(k, k + b, chunk)]
        if A.get("mode") == "async": tasks = [(arm, [c], s, min(s + 5, k + b)) for c in mdb.CAN for s in range(k, k + b, 5)]
        for res in pool.imap_unordered(task, tasks):
            if acc is None: acc = {kk: (v if not isinstance(v, np.ndarray) else v.copy()) for kk, v in res.items()}; acc["ver"] = dict(res["ver"])
            else:
                for kk in ("rows", "runs", "params", "traj", "cells", "shocks"): acc[kk] += res[kk]
                for ty, d in res["wins"].items():
                    if ty not in acc["wins"]: acc["wins"][ty] = {q: v.copy() for q, v in d.items()}
                    else:
                        for q in d: acc["wins"][ty][q] += d[q]
                acc["colser"] += res["colser"]; acc["ver"]["n"] += res["ver"]["n"]; acc["ver"]["bad"] += res["ver"]["bad"]
        k += b
        df = pd.DataFrame(acc["rows"]); h = hw(df)
        print(f"[{arm}] seeds/type={k} runs={len(acc['runs'])} hw={ {x: round(v, 4) for x, v in h.items()} } t={time.time()-t0:.0f}s", flush=True)
        if A.get("fixed"): stop = "fixed"; break
        if max(h.values()) <= STOP["target_hw"]: stop = "precision"; break
        if k >= STOP["cap"]: stop = "cap"; break
    acc["meta"] = dict(arm=arm, desc=A["desc"], seeds_per_type=k, stop=stop, runtime_s=time.time() - t0, hw=h, cfg={kk: v for kk, v in A.items() if kk != "desc"})
    pickle.dump(acc, open(f + ".tmp", "wb")); os.replace(f + ".tmp", f)
    print(f"[{arm}] DONE stop={stop} seeds/type={k} rows={len(acc['rows'])} verify_bad={acc['ver']['bad']}/{acc['ver']['n']} runtime={time.time()-t0:.0f}s", flush=True)

if __name__ == "__main__":
    arms = sys.argv[1:] or list(ARMS)
    with Pool(8) as pool:
        for a in arms: run_arm(a, pool)
