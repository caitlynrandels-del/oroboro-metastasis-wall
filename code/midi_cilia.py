#!/usr/bin/env python3
"""CONSTRUCT sonification: ciliated carpet beat and wave frequencies into MIDI (an ENCODING of model output, not a finding).
1 beat per tank month (120 bpm). Motile carpets (lung, brain): track 'beat' pitch = measured mean beat frequency transposed up 4 octaves
(x16; MIDI note 69 + 12 log2(16 f / 440)), velocity = metachronal wave order R; track 'wave' pitch = carpet-wave crest traversal rate
f_wave = f / (NH*alpha/2pi) (crests sweeping the whole carpet per second), transposed the same way. Sensory carpets: drone at the organ
pitch of midi_encode, velocity = coherence r. Percussion (ch 10): 49 crash = metachronal wave lock onset; 42 hi-hat = an organ-organ
tether enters phase lock; 38 snare = a cell swept. Speculative; Oroboro construct."""
import os, json, math, numpy as np, mido
import eco, mdb, cilia, run_eco as RE
HERE = os.path.dirname(os.path.abspath(__file__)); MD = os.path.join(HERE, "..", "midi"); os.makedirs(MD, exist_ok=True); P = eco.load_base()
PITCH = {o: p for o, p in zip(eco.ORG, [36, 48, 52, 55, 60, 64, 67])}
def note(f): return int(np.clip(round(69 + 12 * math.log2(max(f, 0.5) * 16 / 440.0)), 0, 127))
def encode(res, name, alpha):
    s = res["ser"]; T = len(s["cil_R"]); mf = mido.MidiFile(ticks_per_beat=480); meta = mido.MidiTrack(); mf.tracks.append(meta)
    meta.append(mido.MetaMessage("set_tempo", tempo=500000, time=0)); meta.append(mido.MetaMessage("track_name", name=name + " (Oroboro carpet construct)", time=0))
    nwl = cilia.NH * alpha / (2 * math.pi); summ = dict(name=name, alpha=alpha, wavelengths_on_carpet=nwl, organs={})
    for o in range(eco.NO):
        nm = eco.ORG[o]; mot = bool(cilia.MOTILE[o])
        tracks = [("beat", lambda t: s["cil_f"][t, o]), ("wave", lambda t: s["cil_f"][t, o] / max(nwl, 1e-9))] if mot else [("sense", None)]
        for lab, fn in tracks:
            tr = mido.MidiTrack(); mf.tracks.append(tr); tr.append(mido.MetaMessage("track_name", name=f"{nm} {lab}", time=0)); last = 0; notes = []
            for t in range(T):
                v = s["cil_R"][t, o] if mot else s["cil_r"][t, o]; vel = int(np.clip(round(15 + 112 * v), 1, 127)); p_ = note(fn(t)) if fn else PITCH[nm]; on = t * 480
                tr.append(mido.Message("note_on", note=p_, velocity=vel, time=on - last)); tr.append(mido.Message("note_off", note=p_, velocity=0, time=420)); last = on + 420; notes.append(p_)
            if fn: summ["organs"].setdefault(nm, {})[lab] = dict(mean_hz=float(np.mean([fn(t) for t in range(T)])), notes=sorted(set(notes)))
    pc = mido.MidiTrack(); mf.tracks.append(pc); pc.append(mido.MetaMessage("track_name", name="locks + sweeps", time=0)); ev = []
    for o in np.nonzero(cilia.MOTILE)[0]:
        b = s["cil_R"][:, o] >= cilia.WAVE_LOCK; run = 0
        for t in range(T):
            run = run + 1 if b[t] else 0
            if run == cilia.LOCK_MONTHS: ev.append((t, 49))
    dp = s["cil_dphi"]
    for e in range(dp.shape[1]):
        z = np.exp(1j * dp[:, e]); roll = np.abs(np.convolve(z, np.ones(cilia.LOCK_MONTHS) / cilia.LOCK_MONTHS, mode="valid")); lk = roll >= cilia.LOCK_PLV
        for t in range(1, len(lk)):
            if lk[t] and not lk[t - 1]: ev.append((t + cilia.LOCK_MONTHS - 1, 42))
    for t in np.nonzero(s["cil_sweep"].sum(1))[0]: ev.append((int(t), 38))
    last = 0
    for t, n_ in sorted(ev):
        on = t * 480; pc.append(mido.Message("note_on", channel=9, note=n_, velocity=100, time=max(0, on - last))); pc.append(mido.Message("note_off", channel=9, note=n_, velocity=0, time=60)); last = max(last, on) + 60
    f = os.path.join(MD, f"{name}.mid"); mf.save(f)
    summ.update(midi=os.path.basename(f), wave_lock_onsets=sum(1 for _, n_ in ev if n_ == 49), tether_lock_onsets=sum(1 for _, n_ in ev if n_ == 42), sweep_months=sum(1 for _, n_ in ev if n_ == 38))
    return summ
out = []
for arm in ("CC_ON", "CCcut_OFF"):
    A = RE.ARMS[arm]; alpha = A.get("cilia_cfg", {}).get("alpha", cilia.CIL_DEFAULT["alpha"])
    for c in ("Lung", "Colorectal"):
        for k in range(400):
            r = eco.run_tank(P, [c], k, A, record=True)
            if r["rows"][0]["overt"] > 0 and r["rows"][0]["shed"] >= 5: out.append(encode(r, f"carpet_{arm}_{c}_k{k}", alpha)); break
json.dump(out, open(os.path.join(MD, "carpet_encoding_summary.json"), "w"), indent=1, default=float); print(json.dumps(out, indent=1, default=float)[:3000]); print("carpet midi written")
