#!/usr/bin/env python3
"""Retune the free BIO coupling strengths (bio.BIO_INIT keys) against the SAME public targets used for v4 (fitscore.terms without the
circ_loss term: MSK-MET organ involvement shares (TVD), incidence anchors, ever-dormant fraction, ER+ breast DTC prevalence, multi-organ
fraction). Tuned on the FULL ecosystem arm C_OFF with training seeds k in [100000, 100000+NTRAIN); common random numbers across
evaluations. Held-out checks: (a) fresh seeds k in [200000, 200000+NHOLD); (b) first-site organ shares (MSK-MET), never used in the fit.
Writes ../params/bio_couplings_tuned.json through the logged update sequence, and ../data/tune/*. Speculative modeling only."""
import os, sys, json, time, math, copy
import numpy as np, pandas as pd
from multiprocessing import Pool
import eco, mdb, bio, fitscore as FS, update_sequence_eco as US, run_eco as RE
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__)); TD = os.path.join(HERE, "..", "data", "tune"); os.makedirs(TD, exist_ok=True)
PF = os.path.join(HERE, "..", "params", "bio_couplings_tuned.json")
P = eco.load_base(); CAN = mdb.CAN; TG = mdb.TG
NTRAIN = int(os.environ.get("TUNE_NTRAIN", 300)); NHOLD = int(os.environ.get("TUNE_NHOLD", 1000)); MAXFEV = int(os.environ.get("TUNE_MAXFEV", 120))
NLHS = int(os.environ.get("TUNE_NLHS", 24))
KEYS = list(bio.BIO_INIT)
def to_x(b): return np.array([math.log(b[k] / (1 - b[k])) if k in bio.PROB else (math.log(b[k]) if k in bio.POS else b[k]) for k in KEYS])
def to_b(x):
    out = {}
    for k, v in zip(KEYS, x):
        if k in bio.PROB: out[k] = float(1 / (1 + math.exp(-max(-12, min(12, v)))))
        elif k in bio.POS: out[k] = float(math.exp(max(-5, min(3, v))))
        else: out[k] = float(max(-3, min(3, v)))
    return out

def _task(args):
    b, c, k0, k1, arm = args; A = dict(RE.ARMS[arm], bio_override=b); rows = []
    for k in range(k0, k1):
        r = eco.run_tank(P, [c], k, A)
        for x in r["rows"]: rows.append({kk: x[kk] for kk in ("cancer", "k", "overt", "dorm_alive", "sponge_alive", "shed", "ever_dorm_cells", "overt_org", "ov60", "first_overt_organ", "first_overt_month")})
    return rows

def evaluate_rows(df):
    A = {}
    for c in CAN:
        d = df[df.cancer == c]; orgs = mdb.ORGANS[c]
        oc = np.array([[int(x) for x in s.split("|")] for s in d.overt_org]) if len(d) else np.zeros((0, 4), int)
        les = oc.sum(0); tot = int(les.sum()); inv = oc[d.overt.values > 0] > 0; nk = inv.sum(1)
        fo = d.first_overt_organ[d.first_overt_organ != ""].value_counts()
        A[c] = dict(p_dtc=float((d.dorm_alive > 0).mean()), p_ov60=float(d.ov60.mean()), p_ov120=float((d.overt > 0).mean()),
                    share={o: (les[i] / tot if tot else float("nan")) for i, o in enumerate(orgs)},
                    first_share={o: (fo.get(o, 0) / fo.sum() if fo.sum() else float("nan")) for o in orgs},
                    frac_ge2=float((nk >= 2).mean()) if len(nk) else float("nan"))
    ever = df.ever_dorm_cells.sum() / max(1, df.shed.sum())
    z = FS.terms(A, dict(circ_loss=FS.PRI["T_CIRC_LOSS"], ever_dorm=ever)); z.pop("circ_loss")
    L = float(np.mean([v * v for v in z.values()]))
    tvd_first = {c: 0.5 * sum(abs(A[c]["first_share"][o] - TG["organ_share_first_site"][c][o]) for o in TG["organ_share_first_site"][c]) for c in CAN}
    return L, z, A, tvd_first

def run_rows(pool, b, k0, n, arm="C_OFF", chunk=25):
    tasks = [(b, c, s, min(s + chunk, k0 + n), arm) for c in CAN for s in range(k0, k0 + n, chunk)]
    rows = []
    for r in pool.imap_unordered(_task, tasks): rows += r
    return pd.DataFrame(rows)

HIST = []
def objective(pool, x, tag):
    b = to_b(x); t0 = time.time(); df = run_rows(pool, b, 100000, NTRAIN); L, z, A, tf = evaluate_rows(df)
    HIST.append(dict(tag=tag, loss=L, **b, tvd_first_mean=float(np.mean(list(tf.values()))), sec=round(time.time() - t0, 1)))
    print(f"[tune] {tag} #{len(HIST)} loss={L:.3f} " + " ".join(f"{k}={v:.3g}" for k, v in b.items()), flush=True)
    pd.DataFrame(HIST).to_csv(os.path.join(TD, "tune_history.csv"), index=False)
    return L

def main():
    t0 = time.time()
    with Pool(8) as pool:
        x0 = to_x(bio.BIO_INIT); objective(pool, x0, "init")
        # coarse Latin-hypercube screen in transformed space around the initial guesses
        rs = np.random.default_rng(20261128); lo = np.array([-2.5, -2.0, math.log(0.3), math.log(0.03), -3.0, -3.0, -1.5, -0.8, math.log(0.05)])
        hi = np.array([2.5, 3.0, math.log(8.0), math.log(1.5), 1.0, 1.0, 1.5, 0.9, math.log(4.0)])
        u = (rs.permuted(np.tile(np.arange(NLHS), (len(KEYS), 1)), axis=1).T + rs.random((NLHS, len(KEYS)))) / NLHS
        pts = lo + u * (hi - lo); vals = [objective(pool, p, "lhs") for p in pts]
        best = pts[int(np.argmin(vals))] if min(vals) < HIST[0]["loss"] else x0
        # compass (pattern) search: robust to the step-like, noisy objective (attempt 1 with scipy Nelder-Mead stalled because its
        # default initial simplex uses 0.00025 steps for zero-valued coordinates; history kept in tune_history_attempt1_nm_small_simplex.csv)
        x = best.copy(); fx = min(HIST[0]["loss"], min(vals)); step = 0.6; nfe = 0; THR = 0.15
        while step >= 0.075 and nfe < MAXFEV:
            improved = False
            for i in range(len(KEYS)):
                for sgn in (1, -1):
                    if nfe >= MAXFEV: break
                    y = x.copy(); y[i] += sgn * step; fy = objective(pool, y, f"ps{step:.3g}"); nfe += 1
                    if fy < fx - THR: x, fx, improved = y, fy, True; break
            if not improved: step /= 2
        # re-score the 5 best training candidates on a SECOND training seed set (limits winner's curse), pick the best
        H = pd.DataFrame(HIST).sort_values("loss").drop_duplicates(subset=KEYS).head(5); cand = []
        for _, r in H.iterrows():
            b = {k: float(r[k]) for k in KEYS}; d2 = run_rows(pool, b, 300000, NTRAIN); L2 = evaluate_rows(d2)[0]; cand.append((0.5 * (r.loss + L2), b, r.loss, L2))
            print(f"[tune] rescore loss_train1={r.loss:.3f} loss_train2={L2:.3f}", flush=True)
        cand.sort(key=lambda t: t[0]); bb = cand[0][1]
        pd.DataFrame([dict(mean=c[0], train1=c[2], train2=c[3], **c[1]) for c in cand]).to_csv(os.path.join(TD, "tune_rescore.csv"), index=False)
        # held-out evaluation: training-best vs initial guesses, fresh seeds
        dh = run_rows(pool, bb, 200000, NHOLD); Lh, zh, Ah, tfh = evaluate_rows(dh)
        dt = run_rows(pool, bb, 100000, NTRAIN); Lt, zt, At, tft = evaluate_rows(dt)
        di = run_rows(pool, dict(bio.BIO_INIT), 200000, NHOLD); Li, zi, Ai, tfi = evaluate_rows(di)
        d0 = run_rows(pool, dict(bb, a_perm=0.0), 200000, NHOLD); L0, z0, A0, tf0 = evaluate_rows(d0)
    out = dict(values=bb, keys_meaning={k: v for k, v in zip(KEYS, ["lung first-pass capture", "liver first-pass capture (portal)", "sinusoid extravasation x",
               "BBB extravasation x", "prostate lymphatic route share", "colorectal transcoelomic share", "wake ~ (pO2/40)^b", "dormant clearance immune gain", "arrival x permissiveness^a"])},
               fit=dict(arm="C_OFF", train_seeds=[100000, 100000 + NTRAIN], rescore_seeds=[300000, 300000 + NTRAIN], optimizer="24-pt LHS + compass search (step 0.6 -> 0.075, accept if loss drops > 0.15) + top-5 rescore on second seed set", loss_train=Lt, holdout_seeds=[200000, 200000 + NHOLD], loss_holdout=Lh,
                        loss_holdout_init_guess=Li, loss_holdout_physiology_only_a_perm0=L0, z_holdout_physiology_only=z0, shares_holdout_physiology_only={c: A0[c]["share"] for c in CAN}, z_holdout=zh, tvd_first_holdout=tfh, tvd_first_holdout_init=tfi,
                        shares_holdout={c: Ah[c]["share"] for c in CAN}, first_share_holdout={c: Ah[c]["first_share"] for c in CAN},
                        n_evals=len(HIST), runtime_s=round(time.time() - t0)),
               note="free coupling strengths, NOT measurements; tuned by tune_bio.py (speculative modeling)")
    US.apply_update(PF, json.loads(json.dumps(out, default=float)), context="tune_bio: commit tuned BIO couplings")
    print(f"[tune] DONE best train loss={pd.DataFrame(HIST).loss.min():.3f} re-eval train={Lt:.3f} holdout={Lh:.3f} (init guess holdout={Li:.3f}) evals={len(HIST)} t={time.time()-t0:.0f}s", flush=True)

if __name__ == "__main__":
    if os.path.exists(PF) and "--force" not in sys.argv: print("[tune] tuned couplings exist, skip (use --force)"); sys.exit(0)
    main()
