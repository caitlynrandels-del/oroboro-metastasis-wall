#!/usr/bin/env python3
"""Binary state strings + MIDI sonification of per-organ time series (an ENCODING of model output, not a finding).
Pitch = organ, velocity = Levy weight released in that organ that month (scaled), timing = month (1 beat per month, 120 bpm)."""
import os, json, numpy as np, pandas as pd, mido, pickle
import eco, mdb
HERE = os.path.dirname(os.path.abspath(__file__)); MD = os.path.join(HERE, "..", "midi"); os.makedirs(MD, exist_ok=True)
P = eco.load_base(); import run_eco as RE
PITCH = {o: p for o, p in zip(eco.ORG, [36, 48, 52, 55, 60, 64, 67])}; PITCH_SP = 72   # bone C2 ... peritoneum G4; sponge C5
def encode(res, name):
    s = res["ser"]; T = len(s["census"]); lin = res["lin_names"]
    used = sorted(set(eco.OI[o] for n in lin for o in mdb.ORGANS[n]))
    bits = []
    for t in range(T):
        w = ""
        for o in used:
            bb = int(np.nonzero(s['shade_n'][t, o])[0].max()) if s['shade_n'][t, o].sum() else 0   # SHADING: brightest band in organ (2 bits)
            w += f"{int(s['dorm_o'][t, o] > 0)}{int(s['overt_o'][t, o] > 0)}{int(s['spg_o'][t, 1 + o] > 0)}{bb:02b}"
        bits.append(w + f"{int(s['spg_o'][t, 0] > 0)}")
    hdr = "# bits per month: for each organ in [" + ",".join(eco.ORG[o] for o in used) + "] -> (dormant present, overt present, sponge-held present, brightest PROVISIONAL shade band as 2 bits 00 dark/01 quiet/10 active/11 overt); last bit = circulation reservoir non-empty\n"
    open(os.path.join(MD, f"{name}_states.txt"), "w").write(hdr + "\n".join(f"{t+1:03d} {b}" for t, b in enumerate(bits)) + "\n")
    mf = mido.MidiFile(ticks_per_beat=480); meta = mido.MidiTrack(); mf.tracks.append(meta)
    meta.append(mido.MetaMessage("set_tempo", tempo=500000, time=0)); meta.append(mido.MetaMessage("track_name", name=name, time=0))
    lo = s["levy_o"]; vmax = max(1e-9, lo.max())
    for o in used + [eco.NO]:
        tr = mido.MidiTrack(); mf.tracks.append(tr); tr.append(mido.MetaMessage("track_name", name=(eco.ORG[o] if o < eco.NO else "circulation"), time=0))
        pitch = PITCH[eco.ORG[o]] if o < eco.NO else PITCH_SP; last = 0
        for t in range(T):
            if lo[t, o] > 0:
                v = int(np.clip(round(20 + 107 * lo[t, o] / vmax), 1, 127)); on = t * 480
                tr.append(mido.Message("note_on", note=pitch, velocity=v, time=on - last)); tr.append(mido.Message("note_off", note=pitch, velocity=0, time=440)); last = on + 440
    for o in used:   # SHADING track (provisional): pitch = organ pitch + 24 + 3 x brightest band, velocity = mean shade of the organ's cells
        tr = mido.MidiTrack(); mf.tracks.append(tr); tr.append(mido.MetaMessage("track_name", name=f"{eco.ORG[o]} shade", time=0)); last = 0
        for t in range(T):
            n_ = s["shade_n"][t, o]
            if n_.sum() == 0: continue
            bb = int(np.nonzero(n_)[0].max()); p_ = PITCH[eco.ORG[o]] + 24 + 3 * bb; v = int(np.clip(round(15 + 112 * s["shade_mean"][t, o]), 1, 127)); on = t * 480
            tr.append(mido.Message("note_on", channel=1, note=p_, velocity=v, time=on - last)); tr.append(mido.Message("note_off", channel=1, note=p_, velocity=0, time=400)); last = on + 400
    f = os.path.join(MD, f"{name}.mid"); mf.save(f)
    words = len(set(bits)); silent = int((lo.sum(1) == 0).sum()); runs_ = 1 + sum(1 for i in range(1, T) if bits[i] != bits[i - 1])
    notes = int((lo > 0).sum())
    return dict(name=name, lineages=lin, bits_per_month=len(bits[0]), distinct_state_words=words, state_changes=runs_ - 1, silent_months=silent, notes=notes,
                levy_total=float(lo.sum()), first_note_month=int(np.argmax(lo.sum(1) > 0) + 1) if notes else None, midi=os.path.basename(f))
out = []
for c in mdb.CAN:
    for k in range(400):
        r = eco.run_tank(P, [c], k, RE.ARMS["C_ON"], record=True)
        if r["rows"][0]["overt"] > 0 and r["rows"][0]["shed"] >= 5: out.append(encode(r, f"C_ON_{c.replace(' ', '').replace('+', 'p')}_k{k}")); break
for k in range(400):
    r = eco.run_tank(P, list(mdb.CAN), k, RE.ARMS["D_ON"], record=True)
    if sum(x["overt"] > 0 for x in r["rows"]) >= 2: out.append(encode(r, f"D_ON_mixed_k{k}")); break
json.dump(out, open(os.path.join(MD, "encoding_summary.json"), "w"), indent=1); print(json.dumps(out, indent=1))
