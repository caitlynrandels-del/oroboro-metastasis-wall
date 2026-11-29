#!/usr/bin/env python3
"""Ledger extension (state-archive framing), run as PAIRED EXTRAS to the finished W/MAX arms (same seeds, nothing re-run or discarded).
 LW  (seeds 0..999/type, sponge OFF+ON): baseline and joint-injection tanks with the niche ledger coupling ON. Pair with W (ledger off).
 OBS (seeds 0..399): baseline with ledger coupling OFF but recorded (bit-identical to the W baseline) -> second-arrival statistics.
 T   (seeds 0..399): timing sweep. 'Blocker' design = the 8 candidates that reduced P(overt), reservoir or dormant count in W
     (BH q < 0.05: ginsenoside_Rg3, EGCG, curcumin, artemisinin_DHA, astragalus_APS at full dose; Mn, Mg, Se at availability +1)
     present only in months [start, stop): starts 1, 13, 25, 49, 73, 97 (to month 120) plus a withdrawal window 1-60. Ledger ON.
     Paired with the LW ledger-on baseline. NOTE: blockers were selected from W, so their size is not an independent estimate;
     the sweep is about TIMING.
 EXTRA: params/extra_arms.json5 hook (empty now).
Speculative modeling only; no clinical claims."""
import os, sys, time, json, pickle, gzip, math
import numpy as np, pandas as pd
from multiprocessing import Pool
import eco, mdb, wall, ledger, fixsyntax as FX, run_wall as RW
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "data", "runs")
P = eco.load_base(); ARMS = RW.ARMS
BLOCKERS = ["ginsenoside_Rg3", "EGCG", "curcumin", "artemisinin_DHA", "astragalus_APS", "Mn", "Mg", "Se"]
WINDOWS = [(1, 121), (13, 121), (25, 121), (49, 121), (73, 121), (97, 121), (1, 61)]
N_LW = int(os.environ.get("LW_SEEDS", 1000)); N_T = int(os.environ.get("T_SEEDS", 400))
SETUP_EVENTS = []
def check_window(s, e, where):
    s2, e2 = s, e
    if not isinstance(s, int) or s < 1 or s > 121: s2 = min(121, max(1, int(s) if isinstance(s, (int, float)) and math.isfinite(s) else 1)); SETUP_EVENTS.append(dict(kind="fixSyntax", rule="start month outside [1,121] clamped", path=where, before=s, after=s2))
    if not isinstance(e, int) or e < s2 or e > 121: e2 = min(121, max(s2, int(e) if isinstance(e, (int, float)) and math.isfinite(e) else 121)); SETUP_EVENTS.append(dict(kind="fixSyntax", rule="stop month invalid clamped", path=where, before=e, after=e2))
    return s2, e2
WINDOWS = [check_window(s, e, f"window{i}") for i, (s, e) in enumerate(WINDOWS)]
def load_extra():
    ev = []; txt = open(os.path.join(HERE, "..", "params", "extra_arms.json5")).read()
    try: d = json.loads(txt)
    except json.JSONDecodeError: d = json.loads(FX.repair_text(txt, ev, "extra_arms.json5"))
    SETUP_EVENTS.extend(ev); out = []
    for i, a in enumerate(d.get("arms", [])):
        des = a.get("design", "none")
        if isinstance(des, list):
            bad = [c for c in des if c not in wall.CID]
            if bad: SETUP_EVENTS.append(dict(kind="fixSyntax", rule="unknown candidate in extra arm dropped", path=f"arms[{i}]", before=bad)); des = [c for c in des if c in wall.CID]
        s, e = check_window(a.get("start", 1), a.get("stop", 121), f"extra[{i}]")
        out.append(dict(name=str(a.get("name", f"X{i}")), design=des, coupling_on=bool(a.get("coupling_on", True)), start=s, stop=e, seeds=int(a.get("seeds", N_T))))
    return out
EXTRA = load_extra()
def fixed_design(ids):
    def f(d):
        d = {k: dict(v) for k, v in d.items()}
        for c in wall.CID:
            on = c in ids; d[c]["inc"] = on; d[c]["x"] = 1.0 if on else 0.0
        return d
    return f
def led(r, tag):
    return {f"{tag}_L_{k}": v for k, v in r["ledger"].items()}
def task(args):
    cancer, k0, k1 = args; rows = []; events = []
    for k in range(k0, k1):
        for sp in ("OFF", "ON"):
            A = ARMS[sp]; base = dict(cancer=cancer, k=k, sponge=sp == "ON")
            b = ledger.run(P, [cancer], k, A, "none", coupling_on=True); w = ledger.run(P, [cancer], k, A, "joint", coupling_on=True)
            row = dict(base, arm="LW"); row.update(RW.flat(b, "b")); row.update(RW.flat(w, "w")); row.update(led(b, "b")); row.update(led(w, "w"))
            for cid, dd in w["design"].items(): row[f"x_{cid}"] = dd["x"]
            row.update(torch_calls=w["wall"]["torch_calls"], torch_corr_wall=w["wall"]["torch_corr_wall"], n_conflict=w["wall"]["n_conflict"], n_fixsyntax=w["wall"]["n_fixsyntax"])
            rows.append(row)
            for e in w["events"]:
                if e["kind"] in ("torch", "fixSyntax"): events.append(dict(arm="LW_inj", cancer=cancer, k=k, sponge=sp, **e))
            if k < N_T:
                o = ledger.run(P, [cancer], k, A, "none", coupling_on=False)
                r2 = dict(base, arm="OBS"); r2.update(RW.flat(o, "b")); r2.update(led(o, "b")); rows.append(r2)
                for (s, e) in WINDOWS:
                    t = ledger.run(P, [cancer], k, A, "none", coupling_on=True, start=s, stop=e, design_override=fixed_design(BLOCKERS))
                    r3 = dict(base, arm=f"T_{s}_{e}", start=s, stop=e); r3.update(RW.flat(b, "b")); r3.update(RW.flat(t, "w")); r3.update(led(b, "b")); r3.update(led(t, "w"))
                    r3.update(torch_calls=t["wall"]["torch_calls"], torch_corr_wall=t["wall"]["torch_corr_wall"], n_fixsyntax=t["wall"]["n_fixsyntax"]); rows.append(r3)
                    for ev in t["events"]:
                        if ev["kind"] in ("torch", "fixSyntax"): events.append(dict(arm=f"T_{s}_{e}", cancer=cancer, k=k, sponge=sp, **ev))
            for X in EXTRA:
                if k < X["seeds"]:
                    des = X["design"]; dm = des if isinstance(des, str) else "none"; ov = fixed_design(des) if isinstance(des, list) else None
                    t = ledger.run(P, [cancer], k, A, dm, coupling_on=X["coupling_on"], start=X["start"], stop=X["stop"], design_override=ov)
                    r4 = dict(base, arm=f"X_{X['name']}"); r4.update(RW.flat(b, "b")); r4.update(RW.flat(t, "w")); r4.update(led(b, "b")); r4.update(led(t, "w")); rows.append(r4)
    return dict(rows=rows, events=events)
if __name__ == "__main__":
    f = os.path.join(OUT, "LEDGER.pkl")
    if os.path.exists(f): print("[LEDGER] checkpoint exists, skip"); sys.exit(0)
    t0 = time.time(); rows = []; events = list(ledger.LEDGER_EVENTS) + SETUP_EVENTS
    tasks = [(c, s, min(s + 10, N_LW)) for s in range(0, N_LW, 10) for c in mdb.CAN]
    tasks.sort(key=lambda x: -(x[1] < N_T))   # heavy (timing) tasks first
    with Pool(8) as pool:
        for i, res in enumerate(pool.imap_unordered(task, tasks)):
            rows += res["rows"]; events += res["events"]
            if (i + 1) % 50 == 0: print(f"[LEDGER] seeds/type progress tasks={i+1}/{len(tasks)} rows={len(rows)} t={time.time()-t0:.0f}s", flush=True)
    df = pd.DataFrame(rows)
    with gzip.open(os.path.join(OUT, "LEDGER_events.jsonl.gz"), "wt") as g:
        for e in events: g.write(json.dumps(e, default=float) + "\n")
    pickle.dump(dict(rows=rows, meta=dict(runtime_s=time.time() - t0, N_LW=N_LW, N_T=N_T, windows=WINDOWS, blockers=BLOCKERS, extra=EXTRA, ledger_params=ledger.LP)), open(f + ".tmp", "wb")); os.replace(f + ".tmp", f)
    print(f"[LEDGER] DONE rows={len(df)} arms={df.arm.value_counts().to_dict()} recon_fail={int(df.w_recon_fail.fillna(0).sum() + df.b_recon_fail.sum())} events={len(events)} runtime={time.time()-t0:.0f}s", flush=True)
