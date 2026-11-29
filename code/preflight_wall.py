#!/usr/bin/env python3
"""Preflight gate for the wall run. Writes ../data/preflight_status.txt. Speculative modeling only."""
import os, json, hashlib, glob, io, math
import numpy as np
import eco, mdb, wall, fixsyntax as FX, run_eco as RE
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "..", "data")
checks = []
def chk(name, ok, detail=""): checks.append((name, bool(ok), str(detail))); print(("PASS " if ok else "FAIL ") + name, detail, flush=True)
def dirhash(d):
    H = hashlib.sha256()
    for f in sorted(glob.glob(d + "/**/*", recursive=True)):
        if os.path.isfile(f) and "__pycache__" not in f: H.update(f.encode()); H.update(open(f, "rb").read())
    return H.hexdigest()
P = eco.load_base(); CC = RE.ARMS["CC_OFF"]; CCON = RE.ARMS["CC_ON"]
# 1 fixSyntax on the spec + fixtures
chk("fixSyntax: spec normalised to 24 candidates", len(wall.CANDS) == 24, f"{len(wall.SPEC_EVENTS)} load events")
ev = []; bad = "{'beta': 'x', 'candidates': [{'id': 'a', 'family': 'tm', 'channels': {'clearance': 'up', 'bogus': 'down', 'wake': 'sideways',},}, {'id': 'a'},],}"
try: json.loads(bad); strict = True
except Exception: strict = False
import tempfile; tf = tempfile.NamedTemporaryFile("w", suffix=".json5", delete=False); tf.write(bad); tf.close()
s = FX.load_spec(tf.name, ev); rules = [e["rule"] for e in ev]
chk("fixSyntax fixture: repairs quotes/trailing commas, alias, drops unknown channel + duplicate, neutral for bad direction & beta",
    (not strict) and len(s["candidates"]) == 1 and s["candidates"][0]["channels"] == {"circ_clear": 1.0, "wake": 0.0} and s["beta"] == 0.15 and s["candidates"][0]["family"] == "TM"
    and "duplicate id dropped" in rules and "unknown channel dropped" in rules, f"{len(ev)} events")
e2 = []; v1 = FX.clamp_mult("x", float("nan"), e2); v2 = FX.clamp_mult("x", 50.0, e2); v3 = FX.clamp_mult("x", 2.0, e2)
chk("fixSyntax multiplier band: NaN->1, 50->10, 2 unchanged", (v1, v2, v3) == (1.0, 10.0, 2.0) and len(e2) == 2)
# 2 torch self-test (v4 module)
fixed, corr, errs = wall.US4.torch(dict(circ_clear_p=1.3, col_accept="0.5", dorm_clear_p=float("nan")), log_path=False)
chk("redstone torch (v4 update_sequence.torch) self-test: clamp, numeric string, NaN rejected", len(corr) == 2 and len(errs) == 1)
# 3 baseline == eco engine, bit for bit
mm = n = 0
for A in (CC, CCON):
    for c in mdb.CAN:
        for k in range(4):
            a = eco.run_tank(P, [c], k, A); b = wall.run_wall_tank(P, [c], k, A, "none")
            mm += (a["run"]["sig"] != b["run"]["sig"]) or (a["run"]["shade_sig"] != b["run"]["shade_sig"]) or bool(b["wall"]["torch_calls"]) or bool(b["events"]); n += 1
chk(f"baseline (no injection) is bit-identical to eco.run_tank (CC_OFF/CC_ON), no torch/fixSyntax events", mm == 0, f"{mm}/{n} mismatches")
# 4 determinism + pairing + reconciliation on injected tanks
dm = pm = sm = rf = n = 0
for A in (CC, CCON):
    for c in mdb.CAN:
        for k in range(4):
            w1 = wall.run_wall_tank(P, [c], k, A, "joint"); w2 = wall.run_wall_tank(P, [c], k, A, "joint"); b = wall.run_wall_tank(P, [c], k, A, "none")
            dm += w1["run"]["sig"] != w2["run"]["sig"]
            pm += any(w1["params"][q] != b["params"][q] for q in [q for q in b["params"] if q not in ("shed_mult", "homing", "crowd_k")] if b["params"][q] == b["params"][q])
            sm += [(e["m"], e["type"]) for e in w1["shocks"]] != [(e["m"], e["type"]) for e in b["shocks"]]
            rf += w1["run"]["recon_fail"] + w1["run"]["shade_recon_bad"]; n += 1
chk("injected tanks deterministic", dm == 0, f"{dm}/{n}"); chk("pairing: identical base parameter draws (all non-injected keys) in baseline and injected tank", pm == 0, f"{pm}/{n}")
chk("pairing: identical mid-run shock schedule", sm == 0, f"{sm}/{n}"); chk("injected tanks: reconciliation + shade reconciliation failures 0", rf == 0, rf)
# 5 forced extremes fire the torch and fixSyntax, and the tank still reconciles
w = wall.run_wall_tank(P, ["Lung"], 1, CCON, "max", ls_add=dict(circ_clear=5.0, col=-9.0, sponge=3.0, homing=4.0))
kinds = {(e["kind"]) for e in w["events"]}
chk("forced extremes: torch fires and corrects, fixSyntax clamps, reconciliation 0", w["wall"]["torch_corr_wall"] > 0 and "fixSyntax" in kinds and w["run"]["recon_fail"] == 0,
    f"torch calls {w['wall']['torch_calls']}, corrections {w['wall']['torch_corr_wall']}, fixSyntax {w['wall']['n_fixsyntax']}")
# 6 design sampling: joint inclusion ~ 0.5, element availability symmetric
X = [wall.sample_design(77000 + k, k) for k in range(2000)]
inc = np.mean([[d[c]["inc"] for c in wall.CID] for d in X]); xs = np.array([d["Fe"]["x"] for d in X if d["Fe"]["inc"]])
chk("joint design: mean inclusion ~0.5, Fe availability spans -1..+1", abs(inc - 0.5) < 0.02 and xs.min() < -0.9 and xs.max() > 0.9, f"{inc:.3f}")
# 7 MIDI writer
import mido
mf = mido.MidiFile(); tr = mido.MidiTrack(); mf.tracks.append(tr); tr.append(mido.Message("note_on", note=60, velocity=64, time=0)); tr.append(mido.Message("note_off", note=60, velocity=0, time=480))
bb = io.BytesIO(); mf.save(file=bb); bb.seek(0); chk("MIDI writer round trip", len(mido.MidiFile(file=bb).tracks[0]) >= 2)
# 8 protected dirs unchanged so far
before = json.load(open(os.path.join(D, "protected_dirs_hash_before.json")))
now = {d: dirhash("/workspace/" + d) for d in before}
chk("protected source dirs unchanged (v4, eco-bio, schematic eco, launcher)", all(now[d] == before[d] for d in before))
ok = all(c[1] for c in checks)
open(os.path.join(D, "preflight_status.txt"), "w").write(("PASS" if ok else "FAIL") + f" {sum(c[1] for c in checks)}/{len(checks)}\n" + "\n".join(f"{'PASS' if c[1] else 'FAIL'} {c[0]} {c[2]}" for c in checks) + "\n")
print("PREFLIGHT", "PASS" if ok else "FAIL", f"{sum(c[1] for c in checks)}/{len(checks)}")
