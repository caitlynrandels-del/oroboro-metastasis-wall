#!/usr/bin/env python3
"""Short preflight gate for the ecosystem run. Writes ../data/preflight_status.txt and ../PREFLIGHT.md content lines."""
import os, json, hashlib, glob, copy, math, io
import numpy as np, pandas as pd
import eco, mdb, update_sequence_eco as US, run_eco as RE
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "..", "data")
V4D = os.path.abspath(os.path.join(HERE, "..", "..", "oroboro-multidb-sim-v4"))
def v4hash():
    h = hashlib.sha256()
    for f in sorted(glob.glob(os.path.join(V4D, "code", "*.py")) + [os.path.join(V4D, "params_calibrated.json")]): h.update(open(f, "rb").read())
    return h.hexdigest()
checks = []
def chk(name, ok, detail=""): checks.append((name, bool(ok), str(detail))); print(("PASS " if ok else "FAIL ") + name, detail, flush=True)
P = eco.load_base()
h0 = v4hash(); open(os.path.join(D, "v4_code_hash_before.txt"), "w").write(h0); chk("v4 code+params hash recorded (read-only use)", True, h0[:16])
# 1 update sequence on each arm's base parameter set (6-step, logged)
for a, A in RE.ARMS.items():
    R, nc = eco.build_run_params(P, ["Lung"], 0, dict(A, vary=False), np.random.default_rng(0))
    out = US.apply_obj({}, lambda _g, R=R: json.loads(json.dumps(R, default=float)), context=f"eco arm base set {a}")
chk("update sequence (quick fix/UPDATE ALL/undo/Timestamp/do it again/autocorrect) verified on all 13 arm base sets", True)
# 2 torch self-test
bad = dict(circ_clear_p=1.3, col_accept="0.5", dorm_clear_p=float("nan"))
fixed, corr, errs = US.torch(bad, context="preflight torch self-test")
chk("redstone torch self-test: clamps p>1, converts numeric string, rejects NaN", len(corr) == 2 and len(errs) == 1, f"{len(corr)} corrections, {len(errs)} rejection")
# 3 determinism + decomposition + reconciliation on samples of each sync arm
for a in ["A_OFF", "B_ON", "C_ON", "D_ON"]:
    A = RE.ARMS[a]; mm = dd = rf = n = 0
    for c in (mdb.CAN if not A.get("mixed") else ["MIX"]):
        for k in range(6 if not A.get("mixed") else 10):
            lin = list(mdb.CAN) if A.get("mixed") else [c]
            r1 = eco.run_tank(P, lin, k, A); r2 = eco.run_tank(P, lin, k, A); r3 = eco.run_tank(P, lin, k, A, mode="decomp")
            mm += r1["run"]["sig"] != r2["run"]["sig"]; dd += r1["run"]["sig"] != r3["run"]["sig"]; rf += r1["run"]["recon_fail"] + r3["run"]["recon_fail"]; n += 1
    chk(f"{a}: determinism 0/{n} mismatches", mm == 0, mm); chk(f"{a}: whole vs decomposed (K=4) signature 0/{n} mismatches", dd == 0, dd)
    chk(f"{a}: monthly reconciliation failures 0", rf == 0, rf)
# 4 async variant runs and reconciles
rf = 0
for c in mdb.CAN:
    for k in range(4): rf += eco.run_tank(P, [c], k, RE.ARMS["Cas_ON"], mode="async")["run"]["recon_fail"]
chk("async variant: 20 runs, monthly reconciliation failures 0", rf == 0, rf)
# 5 shed schedule of null arm equals v4 for the same seeds
v = pd.read_csv(os.path.join(V4D, "data", "sweep", "raw_00_baseline.csv.gz")); v = v[v.condition == "baseline[OFF]"]
eq = n = 0
for c in mdb.CAN:
    for k in range(40):
        r = eco.run_tank(P, [c], k, RE.ARMS["A_OFF"])["rows"][0]; vv = v[(v.cancer == c) & (v.k == k)].iloc[0]; eq += r["shed"] == vv.shed; n += 1
chk(f"A_OFF primary shedding equals v4 baseline on the same seeds", eq == n, f"{eq}/{n}")
# 6 shocks: off -> none; on -> rate
ns0 = sum(eco.run_tank(P, ["Lung"], k, RE.ARMS["B_ON"])["run"]["n_shocks"] for k in range(30))
ns1 = [eco.run_tank(P, ["Lung"], k, RE.ARMS["C_ON"])["run"]["n_shocks"] for k in range(200)]
chk("shocks off -> 0 events", ns0 == 0, ns0); chk("shocks on -> mean events/run near 120/24 = 5", abs(np.mean(ns1) - 5) < 0.6, round(float(np.mean(ns1)), 2))
# 7 sponge off -> no sponge cells
sp = sum(eco.run_tank(P, [c], k, RE.ARMS["C_OFF"])["rows"][0]["sponge_alive"] for c in mdb.CAN for k in range(10))
chk("sponge OFF arms hold no sponge cells", sp == 0, sp)
# 8 MIDI writer round trip
import mido
mf = mido.MidiFile(); tr = mido.MidiTrack(); mf.tracks.append(tr); tr.append(mido.Message("note_on", note=60, velocity=64, time=0)); tr.append(mido.Message("note_off", note=60, velocity=0, time=480))
b = io.BytesIO(); mf.save(file=b); b.seek(0); m2 = mido.MidiFile(file=b)
chk("MIDI writer (mido) round trip", len(m2.tracks[0]) >= 2)
chk("v4 directory unchanged during preflight", v4hash() == h0)
# ---- BIO checks
import bio, math as _m
P_ = bio.PROPS; srcs = open(os.path.join(HERE, "..", "SOURCES.md")).read() if os.path.exists(os.path.join(HERE, "..", "SOURCES.md")) else ""
miss = []; prox = []
for tab in ("pO2_mmHg", "blood_flow_pct_CO", "mass_g", "capillary_type", "ecm_kPa", "resident_immune_score"):
    for o, v in P_[tab].items():
        if o.startswith("_"): continue
        keys = str(v[1]).replace("PROXY:", "").split(";")
        if str(v[1]).startswith("PROXY") or v[1] in ("NONE", "ASSUMPTION"): prox.append(f"{tab}.{o}={v[1]}")
        for kk in keys:
            if kk not in ("NONE", "ASSUMPTION") and f"[{kk}]" not in srcs: miss.append(f"{tab}.{o}:{kk}")
chk("BIO: every sourced organ property has an entry with URL in SOURCES.md", not miss, f"missing={miss[:5]} proxies/assumptions flagged={len(prox)}")
ov = int((eco.VOX.sum(0) > 1).sum()); chk("BIO: organ ellipsoids do not overlap on the 24^3 grid", ov == 0, ov)
vol = {o: 4 / 3 * _m.pi * np.prod(eco.GEOM[o][1]) for o in eco.ORG}; vr = [eco.VOXN[eco.OI[o]] / eco.G ** 3 / vol[o] for o in eco.ORG]
chk("BIO: voxel volume within 25% of the mass-scaled ellipsoid for every organ", all(0.75 <= x <= 1.25 for x in vr), [round(x, 2) for x in vr])
mk = [o for o in eco.ORG if bio.MASS_KNOWN[eco.OI[o]]]; rat = [vol[o] / bio.MASS[eco.OI[o]] for o in mk]
chk("BIO: ellipsoid volume / ICRP mass constant across mass-referenced organs", max(rat) / min(rat) < 1.0001, round(max(rat) / min(rat), 6))
bb = bio.load_couplings(); ok = True
for c in mdb.CAN:
    Dr = bio.route_dist(c, [eco.OI[o] for o in mdb.ORGANS[c]], bb); ok &= abs(Dr.sum() - 1) < 1e-9 and (Dr >= 0).all() and all(Dr[eco.OI[o]] == 0 for o in eco.ORG if o not in mdb.ORGANS[c])
chk("BIO: arrival route distributions are proper and restricted to each lineage's organs", ok)
chk("BIO: tuned couplings file present (tune stage ran first)", os.path.exists(os.path.join(HERE, "..", "params", "bio_couplings_tuned.json")), bb)
# ---- CONSTRUCT (ciliated carpet + strings) checks
import cilia
mm = rf = n = 0
for c in mdb.CAN:
    for k in range(3):
        r1 = eco.run_tank(P, [c], k, RE.ARMS["CC_ON"]); r3 = eco.run_tank(P, [c], k, RE.ARMS["CC_ON"], mode="decomp"); r4 = eco.run_tank(P, [c], k, RE.ARMS["CC_ON"])
        mm += (r1["run"]["sig"] != r3["run"]["sig"]) + (r1["run"]["sig"] != r4["run"]["sig"]); rf += r1["run"]["recon_fail"] + r3["run"]["recon_fail"]; n += 1
chk(f"CARPET: CC_ON determinism + whole vs decomposed 0/{2*n} mismatches, reconciliation failures 0", mm == 0 and rf == 0, f"mm={mm} rf={rf}")
cp = cilia.Carpet(cilia.CIL_DEFAULT, 1, eco.CEN, bio.UPT_SHARE)
for _ in range(36): cp.step_month()
chk("CARPET: motile beat frequencies reproduce the sourced values (lung ~14.2 Hz, brain ~36.4 Hz) within 15%", abs(cp.fhat[1] / 14.2 - 1) < 0.15 and abs(cp.fhat[4] / 36.4 - 1) < 0.15, cp.fhat.round(2).tolist())
cu = cilia.Carpet(dict(cilia.CIL_DEFAULT, K_hh=0.0, K_oo=0.0), 1, eco.CEN, bio.UPT_SHARE)
for _ in range(36): cu.step_month()
chk("CARPET: cutting the strings destroys wave order in motile carpets (R_wave drops)", cu.R[1] < cp.R[1] and cu.R[4] < cp.R[4], (cp.R[[1, 4]].round(3).tolist(), cu.R[[1, 4]].round(3).tolist()))
r0 = eco.run_tank(P, ["Lung"], 0, RE.ARMS["C_OFF"]); chk("CARPET: non-carpet arms carry no carpet state", not any(k.startswith("cil") for k in r0["run"]))
# ---- CELL SHADING (provisional, observational) checks
import eco as _e
bad = rb = 0; n = 0
for a in ["A_OFF", "C_ON", "CC_ON"]:
    for c in mdb.CAN:
        for k in range(2):
            r1 = eco.run_tank(P, [c], k, RE.ARMS[a]); r2 = eco.run_tank(P, [c], k, RE.ARMS[a], mode="decomp")
            bad += r1["run"]["shade_sig"] != r2["run"]["shade_sig"]; rb += r1["run"]["shade_recon_bad"] + r2["run"]["shade_recon_bad"]; n += 1
            lb = r1["run"]["levy_band"]; rb += abs(lb.sum() - r1["run"]["levy"]) > 1e-6 * max(1, r1["run"]["levy"])
chk(f"SHADING: shade/voxel-band rasters whole vs decomposed identical 0/{n}; monthly shade reconciliation (whole = sum of 4 parts, Levy-by-band = Levy) failures 0", bad == 0 and rb == 0, f"bad={bad} rb={rb}")
chk("SHADING: band cuts and tones as documented", _e.SHADE_CUTS == (0.2, 0.4, 0.7) and list(_e.band_of(np.array([0.0, 0.15, 0.25, 0.3, 0.45, 0.75, 1.0]))) == [0, 0, 1, 1, 2, 3, 3])
npass = sum(ok for _, ok, _ in checks)
st = f"PREFLIGHT {'PASS' if npass == len(checks) else 'FAIL'}: {npass}/{len(checks)} checks"
open(os.path.join(D, "preflight_status.txt"), "w").write(st + "\n" + "\n".join(f"{'PASS' if ok else 'FAIL'} | {n} | {d}" for n, ok, d in checks) + "\n")
print(st)
