#!/usr/bin/env python3
"""Bio-grounded organ environment for the ecosystem tank. Speculative architecture-testbed modeling only; no clinical claims.

Reads ../params/organ_properties.json (sourced values, see SOURCES.md) and ../params/bio_couplings*.json (free coupling strengths,
tuned by tune_bio.py). Every mapping from a property to a mechanism is an explicit formula below (also listed in MAPPING.md).
"""
import os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PDIR = os.path.join(HERE, "..", "params")
ORG = ["bone", "lung", "liver", "lymph", "brain", "skin", "peritoneum"]; NO = len(ORG); OI = {o: i for i, o in enumerate(ORG)}
PROPS = json.load(open(os.path.join(PDIR, "organ_properties.json")))
def val(table, o): return PROPS[table][o][0]

# ---- free coupling strengths (NOT measured; tuned against the v4 public targets). Initial values are guesses.
BIO_INIT = dict(
    f_lung=0.50,    # fraction of venous-borne arresting cells captured in the lung on first pass (all venous return passes the lung)
    f_liver=0.60,   # fraction of portal-borne (colorectal) arresting cells captured in the liver on first pass
    e_sin=2.0,      # extravasation multiplier for sinusoidal (discontinuous) capillaries: liver, bone marrow
    e_bbb=0.30,     # extravasation multiplier for blood-brain-barrier capillaries (continuous = 1)
    r_lymph=0.30,   # share of a prostate lineage's arrests that travel by the lymphatic route to lymph nodes
    r_perit=0.20,   # share of a colorectal lineage's arrests that seed the peritoneum transcoelomically
    b_o2=0.0,       # wake hazard x (pO2 / 40 mmHg) ** b_o2
    g_imm=0.30,     # dormant clearance x max(0.1, 1 + g_imm * (immune_score - 1))
    a_perm=0.50,    # arrival also x (v4 lineage-organ permissiveness) ** a_perm  ("seed-soil" affinity; 0 = anatomy/physiology only)
)
PROB = ("f_lung", "f_liver", "r_lymph", "r_perit"); POS = ("e_sin", "e_bbb", "a_perm"); LIN = ("b_o2", "g_imm")
def load_couplings():
    f = os.path.join(PDIR, "bio_couplings_tuned.json")
    if os.path.exists(f):
        d = json.load(open(f)); return {k: float(d["values"][k]) for k in BIO_INIT}
    return dict(BIO_INIT)

# ---- derived static quantities (sourced inputs only)
PO2 = np.array([val("pO2_mmHg", o) for o in ORG], float)
_bf = PROPS["blood_flow_pct_CO"]
# systemic ARTERIAL delivery a circulating cell sees (% CO): lung = bronchial, liver = hepatic artery, bone = red marrow, peritoneum 0 (no hematogenous entry)
Q_ART = np.array([_bf["bone"][0], _bf["lung"][0], _bf["liver_arterial"][0], _bf["lymph"][0], _bf["brain"][0], _bf["skin"][0], 0.0], float)
# medium (well-mixed blood) signal uptake share: lung sees the whole cardiac output, liver its total flow; peritoneum PROXY = large intestine
Q_UPT = np.array([_bf["skeleton_total"][0], 100.0, _bf["liver_total"][0], _bf["lymph"][0], _bf["brain"][0], _bf["skin"][0], _bf["large_intestine"][0]], float)
UPT_SHARE = Q_UPT / Q_UPT.sum()
CAP = [PROPS["capillary_type"][o][0] for o in ORG]
_mass = [PROPS["mass_g"][o][0] for o in ORG]
_mk = [m for m in _mass if m is not None]
MASS = np.array([m if m is not None else float(np.median(_mk)) for m in _mass], float)   # peritoneum: median PROXY (niche slots only)
MASS_KNOWN = np.array([m is not None for m in _mass])
_e = [PROPS["ecm_kPa"][o][0] for o in ORG]; _ek = [x for x in _e if x is not None]
E_KPA = np.array([x if x is not None else float(np.median(_ek)) for x in _e], float)
LOGE = np.log10(E_KPA); STIFF = (LOGE - LOGE.min()) / (LOGE.max() - LOGE.min())      # 0 (softest) .. 1 (stiffest) replaces v4's schematic ECM stiffness
IMM = np.array([PROPS["resident_immune_score"][o][0] for o in ORG], float)

def scaled_geom(GEOM):
    """Ellipsoid volumes proportional to reference mass (ICRP 89), keeping each organ's schematic centre and axis ratios.
    The absolute scale keeps the summed volume of the mass-referenced organs equal to the schematic tank (so the layout still fits).
    Peritoneum (no mass reference) keeps its schematic size."""
    vol = {o: 4 / 3 * math.pi * np.prod(GEOM[o][1]) for o in ORG}
    ks = [o for o in ORG if MASS_KNOWN[OI[o]]]; tot = sum(vol[o] for o in ks); msum = sum(MASS[OI[o]] for o in ks)
    out = {}
    for o in ORG:
        c, r = GEOM[o]
        if MASS_KNOWN[OI[o]]:
            f = (tot * MASS[OI[o]] / msum / vol[o]) ** (1 / 3); out[o] = (tuple(c), tuple(float(x * f) for x in r))
        else: out[o] = (tuple(c), tuple(r))
    return out

def extrav(b):
    return np.array([b["e_sin"] if c == "sinusoidal" else (b["e_bbb"] if c == "bbb" else 1.0) for c in CAP])

def route_dist(lineage_name, orgs_idx, b):
    """Arrival distribution over a lineage's model organs (sums to 1), from circulation order:
       venous primaries: lung first pass (f_lung), survivors distributed by arterial flow x extravasation;
       colorectal: portal -> liver first pass (f_liver), then lung (f_lung), then arterial;
       lung primary: enters ARTERIAL blood directly (pulmonary veins); lung gets arterial share + recirculation f_lung*(1-f_lung);
       prostate: lymphatic route share r_lymph -> lymph nodes; colorectal: transcoelomic share r_perit -> peritoneum."""
    idx = list(orgs_idx); a = np.zeros(NO); w = Q_ART * extrav(b)
    for i in idx: a[i] = w[i]
    hem = [i for i in idx if Q_ART[i] > 0 and ORG[i] not in ("lymph",)]
    art = np.zeros(NO); s = sum(a[i] for i in hem)
    for i in hem: art[i] = a[i] / s if s > 0 else 0.0
    L, H = OI["lung"], OI["liver"]
    if lineage_name == "Lung":
        rho = b["f_lung"] * (1 - b["f_lung"]); D = (1 - rho) * art; D[L] += rho
    elif lineage_name == "Colorectal":
        D = np.zeros(NO); D[H] += b["f_liver"]; rest = 1 - b["f_liver"]; D[L] += rest * b["f_lung"]; D += rest * (1 - b["f_lung"]) * art
    else:
        D = np.zeros(NO); D[L] += b["f_lung"] if L in idx else 0.0; D += (1 - (b["f_lung"] if L in idx else 0.0)) * art
    if lineage_name == "Prostate" and OI["lymph"] in idx: D = (1 - b["r_lymph"]) * D; D[OI["lymph"]] += b["r_lymph"]
    if lineage_name == "Colorectal" and OI["peritoneum"] in idx: D = (1 - b["r_perit"]) * D; D[OI["peritoneum"]] += b["r_perit"]
    D = np.where(np.isin(np.arange(NO), idx), D, 0.0); return D / D.sum()

def wake_o2(b): return (PO2 / 40.0) ** b["b_o2"]
def imm_res(b): return np.maximum(0.1, 1 + b["g_imm"] * (IMM - 1))
def niche_slots(base): return np.clip(np.round(base * MASS / np.median(MASS)), 1, 20)

def table():
    rows = []
    for i, o in enumerate(ORG):
        rows.append(dict(organ=o, pO2_mmHg=PO2[i], Q_arterial_pctCO=Q_ART[i], uptake_share=round(UPT_SHARE[i], 4), mass_g=(MASS[i] if MASS_KNOWN[i] else None),
                         capillary=CAP[i], ecm_kPa=E_KPA[i], stiffness_index=round(STIFF[i], 3), immune_score=IMM[i]))
    return rows
