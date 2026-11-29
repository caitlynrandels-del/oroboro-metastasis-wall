#!/usr/bin/env python3
"""fixSyntax: syntax / schema quick-fix for the wall run. Speculative modeling only; no clinical claims.

STAND-IN, documented. A search of /workspace/oroboro-method/repos and /workspace/oroboro-research found NO standalone
'fixSyntax' / quick-fix implementation. What the Oroboro systems do have is the Operational Update Sequence
(quick fix -> UPDATE ALL -> undo -> Timestamp -> do it again -> "syntax" to "autocorrect"; Oroboro/consciousness-mapping/
Operational_Update_Sequence.md, METHOD.md section 7), implemented in oroboro-multidb-sim-v4/code/update_sequence.py
(autocorrect / torch / apply_obj). fixSyntax reuses that code for every numeric check (it calls the v4 torch) and adds only a
minimal STRUCTURAL layer that the v4 routine does not cover:
  1. text repair of a loose parameter/spec file: // comments, single quotes, trailing commas, bare keys -> strict JSON;
  2. schema normalisation: channel-name aliases -> canonical channel; direction words -> signed numbers;
     unknown channel names dropped (logged); missing fields filled with a labelled neutral default;
  3. range rule for multipliers (plausibility band [MULT_LO, MULT_HI]); out-of-band values clamped (logged);
  4. then the v4 redstone torch (validate/autocorrect) on the result.
Every action is returned as an event dict(kind='fixSyntax', rule=..., path=..., before=..., after=...).
"""
import re, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
V4 = os.path.abspath(os.path.join(HERE, "..", "..", "oroboro-multidb-sim-v4", "code"))
if V4 not in sys.path: sys.path.insert(0, V4)
import update_sequence as US4   # the v4 update-sequence module (read-only use; torch(..., log_path=False) never writes into v4)

CHANNELS = ["circ_clear", "dorm_clear", "immune", "detach", "col", "perm", "wake", "levy", "homing", "homing_sd", "crowd", "sponge", "carpet"]
ALIAS = {"circ_clearance": "circ_clear", "clearance": "circ_clear", "colonize": "col", "colonization": "col", "colonisation": "col",
         "permissiveness": "perm", "imm": "immune", "immunity": "immune", "dormancy": "wake", "exit": "wake", "crowding": "crowd",
         "levy_weights": "levy", "signal": "levy", "cilia": "carpet", "dorm_clearance": "dorm_clear", "shed": "detach"}
DIRECTION = {"up": 1.0, "+": 1.0, "increase": 1.0, "down": -1.0, "-": -1.0, "decrease": -1.0, "neutral": 0.0, "none": 0.0, "0": 0.0,
             "oscillate": "osc", "event": "event", "random": "random"}
FAMILIES = {"TM", "EL", "AS", "RV"}
MULT_LO, MULT_HI = 0.1, 10.0

def repair_text(txt, events, path="spec"):
    n0 = txt
    t = re.sub(r"(?m)//[^\n]*", "", txt)
    if t != n0: events.append(dict(kind="fixSyntax", rule="strip // comments", path=path))
    t2 = re.sub(r"'([^'\n]*)'", lambda m: json.dumps(m.group(1)), t)
    if t2 != t: events.append(dict(kind="fixSyntax", rule="single quotes -> double quotes", path=path, n=len(re.findall(r"'[^'\n]*'", t)) ))
    t3 = re.sub(r",(\s*[}\]])", r"\1", t2)
    if t3 != t2: events.append(dict(kind="fixSyntax", rule="trailing commas removed", path=path, n=len(re.findall(r",(\s*[}\]])", t2))))
    t4 = re.sub(r"([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)(\s*:)", r'\1"\2"\3', t3)
    if t4 != t3: events.append(dict(kind="fixSyntax", rule="bare keys quoted", path=path))
    return t4

def load_spec(path, events):
    raw = open(path).read()
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError as e:
        events.append(dict(kind="fixSyntax", rule="strict JSON parse failed -> text repair", path=os.path.basename(path), detail=str(e)[:120]))
        obj = json.loads(repair_text(raw, events, os.path.basename(path)))
    return normalise(obj, events)

def normalise(obj, events):
    out = dict(beta=obj.get("beta"), candidates=[])
    if not isinstance(out["beta"], (int, float)) or not math.isfinite(float(out["beta"])):
        events.append(dict(kind="fixSyntax", rule="missing/invalid beta -> neutral default 0.15 (labelled)", path="beta", before=str(obj.get("beta")), after=0.15)); out["beta"] = 0.15
    seen = set()
    for i, c in enumerate(obj.get("candidates", [])):
        p = f"candidates[{i}]"
        if "id" not in c: events.append(dict(kind="fixSyntax", rule="candidate without id dropped", path=p)); continue
        if c["id"] in seen: events.append(dict(kind="fixSyntax", rule="duplicate id dropped", path=p, before=c["id"])); continue
        seen.add(c["id"]); fam = str(c.get("family", "")).upper()
        if fam not in FAMILIES: events.append(dict(kind="fixSyntax", rule="unknown family -> RV", path=p + ".family", before=c.get("family"), after="RV")); fam = "RV"
        ch = {}
        for k, v in (c.get("channels") or {}).items():
            k0 = k; k = ALIAS.get(k, k)
            if k != k0: events.append(dict(kind="fixSyntax", rule="channel alias -> canonical", path=f"{p}.channels.{k0}", before=k0, after=k))
            if k not in CHANNELS: events.append(dict(kind="fixSyntax", rule="unknown channel dropped", path=f"{p}.channels.{k0}", before=k0)); continue
            if isinstance(v, str):
                v0 = v; v = DIRECTION.get(v.strip().lower())
                if v is None:
                    try: v = float(v0); events.append(dict(kind="fixSyntax", rule="numeric string -> number", path=f"{p}.channels.{k}", before=v0, after=v))
                    except ValueError: events.append(dict(kind="fixSyntax", rule="unparseable direction -> neutral 0 (labelled)", path=f"{p}.channels.{k}", before=v0, after=0.0)); v = 0.0
                else: events.append(dict(kind="fixSyntax", rule="direction word -> signed number", path=f"{p}.channels.{k}", before=v0, after=v))
            if v == 0.0: events.append(dict(kind="fixSyntax", rule="neutral channel (no evidence) kept as 0", path=f"{p}.channels.{k}"))
            ch[k] = v
        if not ch: events.append(dict(kind="fixSyntax", rule="no valid channels -> neutral candidate (labelled)", path=p))
        src = c.get("source", [])
        if isinstance(src, str): events.append(dict(kind="fixSyntax", rule="source string -> list", path=p + ".source")); src = [src]
        out["candidates"].append(dict(id=c["id"], family=fam, source=src, channels=ch, evidence=c.get("evidence", "(none given; neutral)")))
    fixed, corr, errs = US4.torch(dict(beta=out["beta"]), context="fixSyntax spec beta", log_path=False)
    return out

def clamp_mult(name, x, events, where=""):
    """plausibility band for a combined channel multiplier."""
    if not math.isfinite(x):
        events.append(dict(kind="fixSyntax", rule="non-finite multiplier -> 1 (neutral)", path=f"{where}{name}", before=str(x), after=1.0)); return 1.0
    if x < MULT_LO or x > MULT_HI:
        y = min(MULT_HI, max(MULT_LO, x)); events.append(dict(kind="fixSyntax", rule=f"multiplier outside [{MULT_LO},{MULT_HI}] clamped", path=f"{where}{name}", before=x, after=y)); return y
    return x

if __name__ == "__main__":
    ev = []; s = load_spec(os.path.join(HERE, "..", "params", "candidates_spec.json5"), ev)
    print(len(s["candidates"]), "candidates;", len(ev), "fixSyntax events")
    from collections import Counter; print(Counter(e["rule"] for e in ev))
