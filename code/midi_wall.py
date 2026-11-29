#!/usr/bin/env python3
"""Wall run: binary state strings + MIDI for exemplar PAIRS (baseline vs injected, same seed) - an ENCODING of model output, not a finding.
Organ tracks and shade tracks as in the eco-bio encoder (copied unchanged below); added: one 'candidate channel' track per active
channel (pitch 84+i, velocity = |log multiplier|, a note in each month where |log multiplier| > 0.05) and a percussion track
(channel 10: pop-up observable starts = 38, stellar event = 49, torch correction = 56). Speculative modeling only."""
import os, json, pickle, numpy as np, pandas as pd, mido
import eco, mdb, wall, fixsyntax as FX, run_eco as RE
HERE = os.path.dirname(os.path.abspath(__file__)); MD = os.environ.get("WALL_MIDI", os.path.join(HERE, "..", "midi")); os.makedirs(MD, exist_ok=True); RUNS = os.environ.get("WALL_RUNS", os.path.join(HERE, "..", "data", "runs"))
P = eco.load_base()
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

def add_wall_tracks(res, name):
    f = os.path.join(MD, f"{name}.mid"); mf = mido.MidiFile(f); n_ch = 0
    if "chan_log" in res:
        L = res["chan_log"]
        for i, ch in enumerate(FX.CHANNELS):
            if np.abs(L[:, i]).max() <= 0.05: continue
            tr = mido.MidiTrack(); mf.tracks.append(tr); tr.append(mido.MetaMessage("track_name", name=f"channel {ch}", time=0)); last = 0; n_ch += 1
            for t in range(len(L)):
                if abs(L[t, i]) > 0.05:
                    v = int(np.clip(round(20 + 100 * min(1.0, abs(L[t, i]))), 1, 127)); on = t * 480; p_ = 84 + i
                    tr.append(mido.Message("note_on", channel=2, note=p_, velocity=v, time=on - last)); tr.append(mido.Message("note_off", channel=2, note=p_, velocity=0, time=200)); last = on + 200
    hits = [(p["m"], 38) for p in res.get("popups", [])] + [(e["m"], 49) for e in res.get("events", []) if e["kind"] == "astro_event"] + [(e["m"], 56) for e in res.get("events", []) if e["kind"] == "torch" and e.get("n_corr", 0) > 0]
    if hits:
        tr = mido.MidiTrack(); mf.tracks.append(tr); tr.append(mido.MetaMessage("track_name", name="events", time=0)); last = 0
        for m, p_ in sorted(hits):
            on = max(0, (m - 1) * 480)
            if on < last: on = last
            tr.append(mido.Message("note_on", channel=9, note=p_, velocity=100, time=on - last)); tr.append(mido.Message("note_off", channel=9, note=p_, velocity=0, time=120)); last = on + 120
    mf.save(f); return dict(channel_tracks=n_ch, event_hits=len(hits))
W = pd.DataFrame(pickle.load(open(os.path.join(RUNS, "W.pkl"), "rb"))["rows"])
out = []
def pair(row, mode, label):
    A = RE.ARMS["CC_ON" if row.sponge else "CC_OFF"]; c = row.cancer; k = int(row.k)
    for tag, md in (("base", "none"), ("inj", mode)):
        r = wall.run_wall_tank(P, [c], k, A, md, record=True); nm = f"{label}_{c.replace(' ', '').replace('+', 'p')}_k{k}_{'spON' if row.sponge else 'spOFF'}_{tag}"
        d = encode(r, nm); d.update(add_wall_tracks(r, nm)); d.update(arm=tag, overt=int(r["rows"][0]["overt"]), included=[cid for cid, v in r["design"].items() if v["inc"]] if tag == "inj" else [])
        out.append(d)
sel = W[(W.sponge == False) & (W.b_overt > 0) & (W.w_overt == 0) & (W.b_shed >= 5)].sort_values("k").head(1)
for r in sel.itertuples(): pair(r, "joint", "pair_prevented")
sel = W[(W.sponge == False) & (W.b_overt == 0) & (W.w_overt > 0) & (W.b_shed >= 5)].sort_values("k").head(1)
for r in sel.itertuples(): pair(r, "joint", "pair_induced")
sel = W[(W.sponge == True) & (W.b_overt > 0) & (W.w_overt > 0) & (W.n_popups > 0)].sort_values("k").head(1)
for r in sel.itertuples(): pair(r, "joint", "pair_both_overt")
fm = os.path.join(RUNS, "MAX.pkl")
if os.path.exists(fm):
    M = pd.DataFrame(pickle.load(open(fm, "rb"))["rows"]); sel = M[(M.sponge == False) & (M.b_overt > 0)].sort_values("k").head(1)
    for r in sel.itertuples(): pair(r, "max", "pair_MAX")
json.dump(out, open(os.path.join(MD, "encoding_summary.json"), "w"), indent=1, default=str); print(json.dumps(out, indent=1, default=str)); print("midi written", len(out))
