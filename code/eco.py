#!/usr/bin/env python3
"""Oroboro metastasis ECOSYSTEM mode ("fish tank"), BIO-GROUNDED copy. Speculative architecture-testbed modeling only; no clinical claims.

BIO version (this copy): organ geometry scaled from ICRP 89 masses, arrival from circulation order x ICRP 89 blood flow x capillary type,
pO2-dependent wake, resident-immune-dependent dormant clearance, log-kPa ECM stiffness, mass-scaled niche slots, flow-weighted medium
uptake. See bio.py, MAPPING.md and SOURCES.md. Everything else (update scheme, RNG, shocks, sponge, reconciliation) is unchanged.

Differences from the v4 linear/sequential engine (../../oroboro-multidb-sim-v4/code/oro_cascade.py), see EXECUTION_MODEL_VERDICT.md:
  * 3D body: organs are ellipsoid regions in a unit cube with a 16^3 voxel signal field; a well-mixed circulation medium
    ('blood') couples organs; the sponge is a porous reservoir (circulation compartment + one rim compartment per organ).
  * simultaneous update: every cell's transition this month is decided from ONE snapshot of the whole tank (all cells,
    organ fields, sponge fill, immune field, crowding, load) and all changes are applied together. Each cell makes at most one
    transition per month (competing risks), instead of passing through shed->circulate->arrest->dormancy->wake->colonize
    stages one after another inside a month.  mode='async' = random-order asynchronous variant (snapshot refreshed after every
    single cell's move).  mode='decomp' = K=4 parts decide against the shared snapshot independently and are recombined.
  * cross-interactions (each strength is an ASSUMPTION, see MAPPING.md): Levy-weighted signal from colonize/exit/fail events and
    from overt lesion mass diffuses locally and through the medium -> raises arrival, wake hazard and lowers colonization barrier
    in receiving organs; local crowding raises the colonization barrier; per-organ immune field is exhausted by local load and
    recovers; niche slots shared by every lineage; sponge saturation partly shared across compartments; homing of arresting cells
    toward existing cells in the organ.
  * joint variability: all parameters can be sampled per run around the v4 calibrated values; Poisson-timed mid-run shocks.
  * reconciliation every month: stock-flow census, Levy ledger vs per-part ledgers (K=4), sponge conservation.
Random numbers: v4's counter-based generator keyed by (lineage seed, cell id, month, stream), so a cell's draws do not depend on
how the tank is partitioned (this is what makes the decomposed run reproduce the whole run exactly in sync mode).
"""
import os, sys, json, math, copy, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
V4 = os.path.abspath(os.path.join(HERE, "..", "..", "oroboro-multidb-sim-v4", "code"))
if V4 not in sys.path: sys.path.insert(0, V4)
import oro_cascade as C          # read-only use: U(), poisson_inv(), shed_schedule logic
import mdb                        # read-only use: frailty(), CAN, ORGANS, wilson()
import layers as LY               # read-only use: v4 layer defaults
import sponge as SPM
import update_sequence_eco as US
import bio as BIO
import cilia as CIL   # OROBORO CONSTRUCT (ciliated lining + strings); only active in arms with cilia=True

CAN = mdb.CAN
ORG = ["bone", "lung", "liver", "lymph", "brain", "skin", "peritoneum"]; NO = len(ORG)
OI = {o: i for i, o in enumerate(ORG)}
CIRC, DORM, OVERT, CLEARED, LOST, SPONGE = 0, 1, 2, 3, 4, 5
NS = 6
STNAME = ["circ", "dorm", "overt", "cleared", "lost", "sponge"]
M64 = (1 << 64) - 1
# ---------------- 3D geometry (unit cube; x left-right, y back-front, z feet-head). Shapes are schematic ASSUMPTIONS.
GEOM = {"brain": ((0.50, 0.50, 0.90), (0.09, 0.08, 0.06)), "lung": ((0.50, 0.50, 0.70), (0.16, 0.09, 0.08)),
        "liver": ((0.40, 0.50, 0.53), (0.10, 0.08, 0.05)), "lymph": ((0.62, 0.42, 0.60), (0.04, 0.04, 0.10)),
        "bone": ((0.50, 0.78, 0.50), (0.04, 0.04, 0.38)), "skin": ((0.86, 0.50, 0.50), (0.03, 0.14, 0.30)),
        "peritoneum": ((0.50, 0.45, 0.36), (0.16, 0.12, 0.04))}
GEOM_SCHEMATIC = GEOM
GEOM = BIO.scaled_geom(GEOM_SCHEMATIC)   # BIO: volumes proportional to ICRP 89 reference masses
SPONGE_CENTER = np.array([0.50, 0.40, 0.62])   # circulation reservoir near the central circulation
G = 24   # BIO: finer grid (16 -> 24) so voxel volumes track the mass-scaled ellipsoids within ~15%
_ax = (np.arange(G) + 0.5) / G
_X, _Y, _Z = np.meshgrid(_ax, _ax, _ax, indexing="ij")
VOX = np.zeros((NO, G, G, G), dtype=bool)
for _o, (_c, _r) in GEOM.items():
    VOX[OI[_o]] = ((_X - _c[0]) / _r[0]) ** 2 + ((_Y - _c[1]) / _r[1]) ** 2 + ((_Z - _c[2]) / _r[2]) ** 2 <= 1.0
for _i in range(NO):     # tiny organs on a coarse grid: make sure each organ owns at least its centre voxel
    if not VOX[_i].any():
        c = GEOM[ORG[_i]][0]; VOX[_i][tuple(min(G - 1, int(x * G)) for x in c)] = True
VOXN = VOX.reshape(NO, -1).sum(1)
CEN = np.array([GEOM[o][0] for o in ORG]); RAD = np.array([GEOM[o][1] for o in ORG])

# ---------------- ecosystem coupling defaults (ALL are assumptions; no public data measure these)
ECO_DEFAULT = dict(
    sig_src_scale=0.05,     # signal units injected per Levy unit of colonize/exit/fail events in an organ
    sig_mass=0.02,          # signal per unit overt-lesion mass per month
    sig_D=0.15 * (24 / 16) ** 2,   # local voxel diffusion per month; BIO: rescaled for the 24^3 grid (same physical diffusion length)
    sig_decay=0.30,         # local decay per month
    blood_export=0.20,      # fraction of an organ's local signal exported to the medium per month
    blood_decay=0.50,       # medium clearance per month
    sig_half=1.0,           # saturating response s/(s+half)
    k_arrival=1.0,          # arrival weight x (1 + k * sig)
    k_wake=0.5,             # wake hazard x (1 + k * sig)
    k_col=0.03,             # colonization threshold - k * sig
    crowd_r=0.03,           # crowding radius (unit cube)
    crowd_k=0.02,           # colonization threshold + k * neighbours within radius
    homing=0.30,            # probability an arresting cell lands near an existing cell of that organ (if any)
    homing_sd=0.015,
    imm_rec=0.10,           # per-organ immune field recovery per month toward 1
    imm_exh=0.30,           # exhaustion per month at saturating local load
    imm_K=5.0,              # local-load half-saturation (cells)
    imm_gain=1.0,           # dormant clearance x (1 + gain*(I_o - 1))  (I_o=1 -> baseline)
    sp_share=0.5,           # sponge availability x (1 - share * global_fill^n): shared saturation
    mass_growth=0.15, mass_K=20.0,   # overt lesion mass, logistic (only feeds signal/reseeding pressure)
    reseed_mass=True,       # reseeding rate x mass/ mass_K*2 (capped at 2x) when the reseed layer is on
)
SHOCK_DEFAULT = dict(rate=1 / 24.0,   # Poisson rate of mid-run events per month (whole tank)
                     types=["inflammation", "perm_shift", "immune_dip", "seed_wave", "param_jump"],
                     infl_amp=(1.0, 4.0), perm_sd=0.3, dip=(0.3, 0.7), dip_months=(3, 12), wave_mean=2.0, jump_sd=0.3,
                     jump_keys=["circ_clear_p", "dorm_clear_p", "exit_p", "col_accept", "valuation_threshold", "sp_permeability"])
VAR_DEFAULT = dict(sd_log=0.25, sd_add=0.03, sd_logit=0.35)
# ---------------- CELL SHADING (PROVISIONAL, observational; adapted from ../oroboro-epilepsy-sim/CELL_SHADING.md). See CELL_SHADING.md.
# continuous shade s in [0,1] = state tone + activity highlight; 4 cel bands cut at 0.2 / 0.4 / 0.7:
#   0 dark (cleared / lost / sponge-held = absent from tissue), 1 quiet (dormant, deep; circulating in transit),
#   2 active (micrometastatic: dormant with depth <= 0.5 or an exit/fail attempt this month), 3 overt (colonized lesion).
SHADE_CUTS = (0.2, 0.4, 0.7); NB = 4; BAND = ["dark", "quiet", "active", "overt"]
def shade_of(st, d, lastev, mass, m, mass_K):
    s = np.zeros(len(st))
    s = np.where(st == SPONGE, 0.15, s); s = np.where(st == CIRC, 0.30, s)
    dm = st == DORM; s = np.where(dm, 0.25 + 0.3 * (1 - d) + 0.2 * (lastev == m), s)
    om = st == OVERT; s = np.where(om, 0.75 + 0.25 * np.minimum(1.0, mass / mass_K), s)
    return np.clip(s, 0, 1)
def band_of(s): return np.searchsorted(np.array(SHADE_CUTS), s, side="right").astype(np.int8)
LAYERS_ALL = ["immune", "niche", "ecm", "reseed", "materials", "physics", "heat"]

# ---------------- RNG
def _u64(x): return np.uint64(int(x) & M64)
def Uv(seeds, ids, month, stream):
    """v4 counter-based uniform with a per-cell seed array (identical to C.U when all seeds are equal)."""
    seeds = np.asarray(seeds, dtype=np.uint64)
    with np.errstate(over="ignore"):
        base = seeds * np.uint64(0xD1B54A32D192ED03) + _u64(month * 0x8CB92BA72F3D8DD7 + stream * 0xFF51AFD7ED558CCD)
        x = ids.astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15) + base
        x ^= x >> np.uint64(30); x *= np.uint64(0xBF58476D1CE4E5B9)
        x ^= x >> np.uint64(27); x *= np.uint64(0x94D049BB133111EB)
        x ^= x >> np.uint64(31)
    return (x >> np.uint64(11)).astype(np.float64) * (1.0 / (1 << 53))
def rng_run(seed, salt): return np.random.default_rng([int(seed), int(salt)])

# ---------------- parameters
def load_base():
    P = json.load(open(os.path.join(V4, "..", "params_calibrated.json"))); P.pop("_calibration", None); P.pop("_note", None)
    return P

def lineage_params(P, name):
    c = P["cancers"][name]; q = dict(exit_p=c.get("overrides", {}).get("exit_p", P["exit_p"]))
    orgs = list(c["organ_permissiveness"]); perm = np.zeros(NO); idx = [OI[o] for o in orgs]
    for o in orgs: perm[OI[o]] = c["organ_permissiveness"][o]
    pref = OI[c.get("preferred", orgs[int(np.argmax([c["organ_permissiveness"][o] for o in orgs]))])]
    return dict(name=name, seed0=c["seed"], orgs=orgs, idx=idx, perm=perm, pref=pref, **q)

def build_run_params(P, lineages, k, arm, rs):
    """Return the per-run parameter dict (jointly sampled if arm['vary']). Every sampled set passes the redstone torch."""
    v = arm.get("vary", False); VS = dict(VAR_DEFAULT, **arm.get("var", {}))
    def LN(x, sd=None): return float(x * math.exp(rs.normal(0, VS["sd_log"] if sd is None else sd))) if v else float(x)
    def AD(x, sd=None): return float(x + rs.normal(0, VS["sd_add"] if sd is None else sd)) if v else float(x)
    def LG(p, sd=None):
        if not v: return float(p)
        p = min(max(p, 1e-6), 1 - 1e-6); z = math.log(p / (1 - p)) + rs.normal(0, VS["sd_logit"] if sd is None else sd); return float(1 / (1 + math.exp(-z)))
    R = dict(months=P["months"], circ_clear_p=LN(P["circ_clear_p"]), dorm_clear_p=LN(P["dorm_clear_p"]), arrest_p=P["arrest_p"],
             seed_threshold=P["seed_threshold"], col_threshold_pref=AD(P["col_threshold_pref"]), col_threshold_other=AD(P["col_threshold_other"]),
             col_accept=LG(P["col_accept"]), fit_mix=list(P["fit_mix"]), cell_init=dict(P["cell_init"]), dormancy=dict(P["dormancy"]),
             salience=dict(P["salience"]), homeostasis=dict(P["homeostasis"]),
             levy_weights={kk: LN(w, 0.2) for kk, w in P["levy_weights"].items()},
             shed_mult=LN(1.0), frailty_k=P["frailty_k"])
    R["salience"]["valuation_threshold"] = AD(P["salience"]["valuation_threshold"])
    R["homeostasis"]["rest_load"] = LN(P["homeostasis"]["rest_load"])
    R["lineages"] = {}
    for n in lineages:
        L = lineage_params(P, n); perm = L["perm"].copy()
        for i in L["idx"]: perm[i] = LG(perm[i])
        R["lineages"][n] = dict(seed=L["seed0"] * 1000 + k, orgs=L["orgs"], idx=L["idx"], pref=L["pref"], exit_p=LN(L["exit_p"]),
                                organ_permissiveness={ORG[i]: float(perm[i]) for i in L["idx"]})
    if arm.get("sponge"):
        sp = dict(SPM.DEFAULT_BIO); 
        for kk in ("circ_gate", "dorm_gate", "permeability"): sp[kk] = LG(sp[kk])
        sp["capacity"] = LN(sp["capacity"]); sp["deform"] = LG(sp["deform"]); sp["kill"] = 0.0
        R["sponge"] = sp
    lay = {}
    for nm in arm.get("layers", []):
        d = copy.deepcopy(LY.DEFAULTS[nm])
        for kk, x in list(d.items()):
            if kk == "enabled" or isinstance(x, (bool, dict)): continue
            if kk in ("protection", "hysteresis", "elasticity"): d[kk] = LG(x)
            elif kk == "sat_exponent": d[kk] = LN(x, 0.15)
            else: d[kk] = LN(x)
        lay[nm] = d
    R["layers"] = lay
    eco = dict(ECO_DEFAULT)
    if arm.get("couple", True):
        for kk, x in list(eco.items()):
            if isinstance(x, bool): continue
            eco[kk] = LG(x) if kk in ("homing", "sp_share") else LN(x)
    else:
        for kk in ("k_arrival", "k_wake", "k_col", "crowd_k", "homing", "sp_share", "imm_exh", "sig_src_scale", "sig_mass"): eco[kk] = 0.0
    R["eco"] = eco
    b0 = dict(BIO.load_couplings(), **arm.get("bio_override", {})); bb = {}
    for kk, x in b0.items():
        if kk in BIO.PROB: bb[kk] = LG(x)
        elif kk in BIO.POS: bb[kk] = LN(x)
        else: bb[kk] = AD(x, 0.1 * max(0.1, abs(x)) if v else None)
    R["bio"] = bb
    if arm.get("cilia"):
        cp = dict(CIL.CIL_DEFAULT, **arm.get("cilia_cfg", {}))
        R["cilia"] = {kk: (LN(x) if x > 0 else 0.0) for kk, x in cp.items()}
    R["lag_env"] = bool(arm.get("lag_env", False))
    R["shocks"] = dict(SHOCK_DEFAULT, **arm.get("shock_cfg", {})) if arm.get("shocks") else None
    fixed, corr, errs = US.torch(R, context="eco per-run parameter sample", log_path=False)
    if errs: raise RuntimeError(f"torch errors {errs}")
    return fixed, len(corr)

# ---------------- tank
class Tank:
    def __init__(self, R, lineages, k):
        self.R = R; self.lin = lineages; self.k = k; self.months = R["months"]
        self.W = R["levy_weights"]; self.eco = R["eco"]; self.L = R["layers"]; self.SP = R.get("sponge")
        n = 0; cols = dict(id=np.uint64, seed=np.uint64, lin=np.int8, st=np.int8, org=np.int8, d=float, epi=float, ev=float, fit=float,
                           shed_m=np.int16, spc=np.int8, spw=float, wasd=bool, rel=bool, mass=float, pos=None, part=np.int8, kids=np.int32, lastev=np.int16, band=np.int8)
        self.cols = cols
        self.a = {c: (np.zeros((0, 3)) if t is None else np.zeros(0, dtype=t)) for c, t in cols.items()}
        self.lin_info = [R["lineages"][n] for n in lineages]
        self.perm = np.zeros((len(lineages), NO))
        for j, Li in enumerate(self.lin_info):
            for o, p in Li["organ_permissiveness"].items(): self.perm[j, OI[o]] = p
        self.exit_p = np.array([Li["exit_p"] for Li in self.lin_info]); self.pref = np.array([Li["pref"] for Li in self.lin_info])
        B_ = R["bio"]; self.bio = B_
        self.arr_D = np.zeros((len(lineages), NO))
        for j, Li in enumerate(self.lin_info): self.arr_D[j] = BIO.route_dist(lineages[j], Li["idx"], B_)
        self.wake_o2 = BIO.wake_o2(B_); self.imm_res = BIO.imm_res(B_)
        self.perm_a = np.where(self.perm > 0, np.maximum(self.perm, 1e-9) ** B_["a_perm"], 0.0)   # static lineage affinity (shocked perm_mult acts in gate/colonization)
        self.cil = CIL.Carpet(R["cilia"], R["lineages"][lineages[0]]["seed"], CEN, BIO.UPT_SHARE) if R.get("cilia") else None
        self.cil_swept = np.zeros(NO, dtype=np.int64)
        self.thr_shift = np.zeros(NO)    # ECM threshold shift (per lineage computed in decide)
        # ECM routing factor per lineage (layer 4c)
        self.ecm_arr = np.ones((len(lineages), NO)); self.ecm_col = np.zeros((len(lineages), NO))
        E = self.L.get("ecm")
        if E:
            for j, Li in enumerate(self.lin_info):
                s = np.array([BIO.STIFF[OI[o]] for o in Li["orgs"]]); sd = s.std() or 1.0   # BIO: log-kPa stiffness (sourced)
                for q, o in enumerate(Li["orgs"]):
                    self.ecm_arr[j, OI[o]] = max(0.05, 1 + E["arrest_k"] * (s[q] - s.mean())); self.ecm_col[j, OI[o]] = -E["colonize_k"] * (s[q] - s.mean()) / sd
        self.S = np.zeros((G, G, G)); self.B = 0.0; self.I = np.ones(NO); self.imm_mult = 1.0; self.imm_dip_until = -1
        self.perm_mult = np.ones(NO); self.par_mult = {kk: 1.0 for kk in SHOCK_DEFAULT["jump_keys"]}
        nc = NO + 1
        if self.SP:
            ms = self.L.get("materials"); scale = (ms["porosity"] / ms["porosity_ref"]) if ms else 1.0
            self.cap0 = float(self.SP["capacity"]) * scale; self.sp_cap = np.full(nc, self.cap0); self.sp_load = np.zeros(nc)
            self.sp_fill = np.zeros(nc); self.fill_prev2 = np.zeros(nc)
        self.sp_abs = np.zeros(nc); self.sp_rel = np.zeros(nc); self.sp_kill = np.zeros(nc)
        self.levy_band = np.zeros(NB); self.shade_tr = np.zeros((NO + 1, NB + 1, NB), dtype=np.int64); self.shade_cm = np.zeros((NO + 1, NB), dtype=np.int64)
        self.vox_band_cm = np.zeros((NO, NB), dtype=np.int64); self.shade_recon_bad = 0; self.shade_snaps = {}
        self.levy = 0.0; self.levy_part = np.zeros(4); self.ev = dict(clear=0, detach=0, fail=0, colonize=0, exit=0)
        self.flow = np.zeros((NS, NS), dtype=np.int64)
        self.recon_fail = 0; self.recon_checks = 0; self.torch_corr = 0
        self.shock_log = []; self.first_col = {}; self.col_count = np.zeros((len(lineages), NO), dtype=np.int64)
        self.n_children = np.zeros(len(lineages), dtype=np.int64)
        # per-month series
        T = self.months
        self.ser = dict(census=np.zeros((T, NS), dtype=np.int32), col=np.zeros(T, dtype=np.int32), clr=np.zeros(T, dtype=np.int32),
                        exit=np.zeros(T, dtype=np.int32), arr=np.zeros((T, NO), dtype=np.int16), colo=np.zeros((T, NO), dtype=np.int16),
                        dorm_o=np.zeros((T, NO), dtype=np.int16), overt_o=np.zeros((T, NO), dtype=np.int16), spg_o=np.zeros((T, NO + 1), dtype=np.int16),
                        levy_o=np.zeros((T, NO + 1)), avail=np.zeros((T, NO + 1)), fillr=np.zeros((T, NO + 1)), niche_closed=np.zeros((T, NO), dtype=bool),
                        dorm_ev=np.zeros((T, NO), dtype=np.int16), medium_flux=np.zeros((T, NO, NO), dtype=np.float32), sig=np.zeros((T, NO)),
                        imm=np.zeros((T, NO)), shade_n=np.zeros((T, NO + 1, NB), dtype=np.int32), shade_mean=np.zeros((T, NO + 1)), vox_band=np.zeros((T, NO, NB), dtype=np.int16))
        if self.cil is not None:
            ne = len(self.cil.edges)
            self.ser.update(cil_R=np.zeros((T, NO)), cil_r=np.zeros((T, NO)), cil_f=np.zeros((T, NO)), cil_dphi=np.zeros((T, ne)), cil_sweep=np.zeros((T, NO), dtype=np.int16))
        self.heat_T = np.zeros(NO + 1) if self.L.get("heat") else None
        self.prev_env = (0, 0.5)

    # ---- cells
    def add_cells(self, j, ids, m, epi=None, fit=None, pos=None):
        k = len(ids)
        if k == 0: return
        Li = self.lin_info[j]; sd = np.full(k, Li["seed"], dtype=np.uint64); ci = self.R["cell_init"]
        new = dict(id=ids.astype(np.uint64), seed=sd, lin=np.full(k, j, np.int8), st=np.full(k, CIRC, np.int8), org=np.full(k, -1, np.int8),
                   d=np.zeros(k), epi=Uv(sd, ids, 0, 1) if epi is None else epi, ev=ci["immune_evasion_lo"] + Uv(sd, ids, 0, 2) * ci["immune_evasion_span"],
                   fit=Uv(sd, ids, 0, 3) if fit is None else fit, shed_m=np.full(k, m, np.int16), spc=np.full(k, -1, np.int8), spw=np.zeros(k),
                   wasd=np.zeros(k, bool), rel=np.zeros(k, bool), mass=np.zeros(k),
                   pos=np.tile(SPONGE_CENTER, (k, 1)) if pos is None else pos, part=((ids.astype(np.uint64) % np.uint64(4)).astype(np.int8)), kids=np.zeros(k, np.int32),
                   lastev=np.full(k, -1, np.int16), band=np.full(k, -1, np.int8))
        for c in self.cols: self.a[c] = np.concatenate([self.a[c], new[c]])
        self._levy("detach", k, new["part"]); self.flow_new = getattr(self, "flow_new", 0) + k

    def _levy(self, kind, n, parts=None, band=1):
        if n == 0: return
        w = self.W[kind]; self.ev[kind] += int(n); self.levy += w * n; self.levy_band[int(band)] += w * n   # SHADING: Levy booked to the cell's band
        if parts is not None: np.add.at(self.levy_part, parts.astype(int), w)

    # ---- snapshot of the whole tank (all components at once)
    def snapshot(self, m):
        a = self.a; st = a["st"]; R = self.R; eco = self.eco
        act = (st == CIRC) | (st == DORM); n_act = int(act.sum())
        mean_epi = float(a["epi"][act].mean()) if n_act else 0.5
        if self.R.get("lag_env"):   # diagnostic: v4-style lagged load/mean-epi (previous month end, newcomers not yet counted)
            n_act, mean_epi = self.prev_env
        rl = R["homeostasis"]["rest_load"]; rest = n_act > rl; H = max(0.2, min(1.0, 1 - n_act / (2.0 * rl)))
        vt = R["salience"]["valuation_threshold"] * self.par_mult["valuation_threshold"]
        thr = vt + (R["homeostasis"]["rest_bump"] if rest else 0.0)
        w = np.array(R["salience"]["weights_tension"] if (1 - H) > R["salience"]["tension_hi"] else R["salience"]["weights"]); w = w / w.sum()
        dm = st == DORM; om = st == OVERT
        n_dorm_o = np.bincount(a["org"][dm].astype(int), minlength=NO) if dm.any() else np.zeros(NO, int)
        n_ov_o = np.bincount(a["org"][om].astype(int), minlength=NO) if om.any() else np.zeros(NO, int)
        sig_loc = np.array([self.S[VOX[i]].mean() for i in range(NO)])
        sraw = sig_loc + self.B * 1.0; sig = sraw / (sraw + eco["sig_half"])
        ctx = dict(m=m, n_act=n_act, mean_epi=mean_epi, H=H, thr=thr, w=w, n_dorm_o=n_dorm_o, n_ov_o=n_ov_o, sig=sig)
        Li = self.L.get("immune")
        ctx["imm_sys"] = (1 + Li["boost"] / (1 + n_act / Li["exhaustion_K"])) if Li else 1.0
        ctx["imm_sys"] *= self.imm_mult
        ctx["imm_org"] = (1 + eco["imm_gain"] * (self.I - 1)) * self.imm_mult
        Ln = self.L.get("niche")
        ctx["niche_open"] = (n_dorm_o < BIO.niche_slots(Ln["niche_slots"])) if Ln else np.zeros(NO, bool)   # BIO: slots scale with organ mass
        if self.SP:
            Q = self.L.get("physics"); gf = min(3.0, 1 + Q["pressure_k"] * n_act / rl) if Q else 1.0
            ms = self.L.get("materials"); x = np.clip(self.sp_fill / self.sp_cap, 0, None)
            av = np.maximum(0.0, 1.0 - (x ** ms["sat_exponent"] if ms else x))
            gx = self.sp_fill.sum() / self.sp_cap.sum()
            av = av * max(0.0, 1 - eco["sp_share"] * (gx ** (ms["sat_exponent"] if ms else 1.0)))
            f = np.ones(NO + 1)
            if ms: f = f * np.where(self.sp_fill >= self.fill_prev2, 1 - ms["hysteresis"], 1 + ms["hysteresis"])
            if Q:
                fr = self.sp_fill / self.sp_cap; f = f * np.maximum(0.0, 1 + Q["diffusion_D"] * (fr - fr.mean())) * (1 + Q["compression_k"] * np.maximum(0.0, fr - 1))
            ctx["sp"] = dict(avail=av, circ_gate=min(1.0, self.SP["circ_gate"] * gf), dorm_gate=min(1.0, self.SP["dorm_gate"] * gf),
                             perm=np.minimum(1.0, self.SP["permeability"] * self.par_mult["sp_permeability"] * f), kill=self.SP["kill"])
        # positions of settled cells for crowding / homing
        ctx["cil"] = self.cil.effects() if self.cil is not None else None
        settled = dm | om
        ctx["pos_s"] = a["pos"][settled]; ctx["org_s"] = a["org"][settled]; ctx["id_s"] = a["id"][settled]
        return ctx

    def _gate(self, idx, perm_o, ctx):
        a = self.a; epi, fit = a["epi"][idx], a["fit"][idx]; w = ctx["w"]
        nov = np.minimum(1.0, 2 * np.abs(epi - ctx["mean_epi"])); ten = 1 - np.abs(fit - ctx["H"]); coh = 0.5 * fit + 0.5 * perm_o
        res = 1 - 2 * np.abs(epi - 0.5); score = w[0] * nov + w[1] * ten + w[2] * coh + w[3] * res; thr = ctx["thr"]
        return np.where(score >= thr, 2, np.where(score >= 0.5 * thr, 1, 0))

    def _crowd(self, idx, ctx):
        a = self.a; out = np.zeros(len(idx))
        if len(ctx["pos_s"]) == 0: return out
        r2 = self.eco["crowd_r"] ** 2
        for q, i in enumerate(idx):
            same = (ctx["org_s"] == a["org"][i]) & (ctx["id_s"] != a["id"][i])
            if same.any(): out[q] = float((((ctx["pos_s"][same] - a["pos"][i]) ** 2).sum(1) < r2).sum())
        return out

    def _place(self, idx, orgs, ctx, m):
        """3D landing position inside the organ ellipsoid: homing toward an existing settled cell with prob eco.homing."""
        a = self.a; k = len(idx); sd = a["seed"][idx]; ids = a["id"][idx]
        u = np.stack([Uv(sd, ids, m, 40 + q) for q in range(5)], 1)
        dirn = np.stack([np.cos(2 * np.pi * u[:, 0]) * np.sqrt(1 - (2 * u[:, 1] - 1) ** 2), np.sin(2 * np.pi * u[:, 0]) * np.sqrt(1 - (2 * u[:, 1] - 1) ** 2), 2 * u[:, 1] - 1], 1)
        p = CEN[orgs] + dirn * (u[:, 2:3] ** (1 / 3)) * RAD[orgs]
        hom = u[:, 3] < self.eco["homing"]
        for q in np.nonzero(hom)[0]:
            cand = np.nonzero(ctx["org_s"] == orgs[q])[0]
            if len(cand):
                t = ctx["pos_s"][cand[int(u[q, 4] * len(cand)) % len(cand)]]
                g = np.stack([Uv(sd[q:q+1], ids[q:q+1], m, 50 + z) for z in range(6)]).ravel()
                nz = np.sqrt(-2 * np.log(np.maximum(g[:3], 1e-12))) * np.cos(2 * np.pi * g[3:])
                p[q] = t + nz * self.eco["homing_sd"]
        return p

    def decide(self, idx, ctx):
        """Transitions for cells idx from the snapshot ctx. Returns a list of (cell index, field, value) arrays + events. No mutation."""
        a = self.a; R = self.R; m = ctx["m"]; eco = self.eco; SP = ctx.get("sp")
        st = a["st"][idx]; sd = a["seed"][idx]; ids = a["id"][idx]; lin = a["lin"][idx].astype(int)
        D = dict(idx=idx, st=st.copy(), org=a["org"][idx].copy(), d=a["d"][idx].copy(), spc=a["spc"][idx].copy(), spw=a["spw"][idx].copy(),
                 pos=a["pos"][idx].copy(), wasd=a["wasd"][idx].copy(), rel=a["rel"][idx].copy(), ev=[], kids=[], levy_o=np.zeros(NO + 1))
        W = self.W; ci = R["cell_init"]; evn = (a["ev"][idx] - ci["immune_evasion_lo"]) / ci["immune_evasion_span"]
        perm = np.clip(self.perm[lin] * self.perm_mult[None, :], 0, 1)            # (k, NO) per-cell lineage permissiveness
        sig = ctx["sig"]
        # ---- SPONGE-held
        h = np.nonzero(st == SPONGE)[0]
        if len(h) and SP is not None:
            kill = Uv(sd[h], ids[h], m, 20) < SP["kill"]
            for q in h[kill]: D["ev"].append(("clear", q, "sponge_kill")); D["st"][q] = CLEARED
            h2 = h[~kill]; c = D["spc"][h2].astype(int)
            rel = Uv(sd[h2], ids[h2], m, 21) < SP["perm"][c]
            for q in h2[rel]:
                c0 = int(D["spc"][q]); D["ev"].append(("release", q, c0)); D["st"][q] = CIRC if c0 == 0 else DORM; D["spc"][q] = -1; D["rel"][q] = True
        # ---- CIRC
        ci_ = np.nonzero(st == CIRC)[0]
        if len(ci_):
            taken = np.zeros(len(ci_), bool)
            if SP is not None and SP["avail"][0] > 0:
                ent = Uv(sd[ci_], ids[ci_], m, 22) < SP["circ_gate"] * SP["avail"][0]
                for q in ci_[ent]: D["st"][q] = SPONGE; D["spc"][q] = 0; D["spw"][q] = W["detach"]; D["ev"].append(("absorb", q, 0))
                taken |= ent
            pc = np.minimum(0.99, R["circ_clear_p"] * self.par_mult["circ_clear_p"] * (1 - 0.5 * evn[ci_]) * ctx["imm_sys"])
            clr = (~taken) & (Uv(sd[ci_], ids[ci_], m, 10) < pc)
            for q in ci_[clr]: D["st"][q] = CLEARED; D["ev"].append(("clear", q, "circ"))
            rem = ci_[(~taken) & (~clr)]
            if len(rem):
                arr = Uv(sd[rem], ids[rem], m, 11) < R["arrest_p"]; ai = rem[arr]
                if len(ai):
                    wts = self.arr_D[lin[ai]] * self.perm_a[lin[ai]] * self.ecm_arr[lin[ai]] * (1 + eco["k_arrival"] * sig)[None, :]   # BIO: circulation order x flow x capillary
                    if ctx.get("cil") is not None: wts = wts * ctx["cil"]["hold"][None, :]          # CONSTRUCT: hair-to-cell strings hold
                    cum = np.cumsum(wts / wts.sum(1, keepdims=True), 1)
                    u = Uv(sd[ai], ids[ai], m, 12)
                    org = np.minimum((cum < u[:, None]).sum(1), NO - 1)
                    g = self._gate(idx[ai], perm[ai, org], ctx)
                    if ctx.get("cil") is not None:                                                 # CONSTRUCT: motile carpet sweeps
                        swp = Uv(sd[ai], ids[ai], m, 60) < ctx["cil"]["sweep"][org]
                        for q, o_ in zip(ai[swp], org[swp]): D["st"][q] = CLEARED; D["ev"].append(("sweep", q, int(o_)))
                        g = np.where(swp, -1, g)
                    for q in ai[g == 0]: D["st"][q] = CLEARED; D["ev"].append(("recycle", q, -1))
                    cm = g == 2; c2 = ai[cm]; o2 = org[cm]
                    if len(c2):
                        fo = a["fit"][idx[c2]] * perm[c2, o2] * (R["fit_mix"][0] + R["fit_mix"][1] * a["epi"][idx[c2]])
                        ok = fo >= R["seed_threshold"]
                        for q in c2[~ok]: D["st"][q] = LOST; D["ev"].append(("fail_seed", q, -1))
                        good = c2[ok]; og = o2[ok]
                        if len(good):
                            D["st"][good] = DORM; D["org"][good] = og; D["d"][good] = R["dormancy"]["initial_depth"]; D["wasd"][good] = True
                            D["pos"][good] = self._place(idx[good], og, ctx, m)
                            for q, o in zip(good, og): D["ev"].append(("arrest", q, int(o)))
        # ---- DORM
        di = np.nonzero(st == DORM)[0]
        if len(di):
            o = D["org"][di].astype(int)
            pdc = R["dorm_clear_p"] * self.par_mult["dorm_clear_p"] * (1 - 0.5 * evn[di]) * ctx["imm_org"][o] * self.imm_res[o]   # BIO: resident immune
            if self.L.get("immune"): pdc = pdc * ctx["imm_sys"]
            Ln = self.L.get("niche")
            prot = np.zeros(len(di), bool)
            if Ln:
                prot = (o == self.pref[lin[di]]) & ctx["niche_open"][o]; pdc = np.where(prot, pdc * (1 - Ln["protection"]), pdc)
            pdc = np.minimum(0.99, pdc)
            clr = Uv(sd[di], ids[di], m, 13) < pdc
            for q in di[clr]: D["st"][q] = CLEARED; D["ev"].append(("clear", q, "dorm"))
            sv = ~clr; dj = di[sv]; oj = o[sv]
            dd = a["d"][idx[dj]]
            h = self.exit_p[lin[dj]] * self.par_mult["exit_p"] * a["epi"][idx[dj]] * (1.25 - dd) * (0.4 + perm[dj, oj]) * (1 + eco["k_wake"] * sig[oj]) * self.wake_o2[oj] * (ctx["cil"]["sense"][oj] if ctx.get("cil") is not None else 1.0)   # BIO: pO2; CONSTRUCT: flow sensing
            wake = Uv(sd[dj], ids[dj], m, 14) < np.minimum(1.0, h)
            # depth restoration for non-waking survivors (maintenance lever = 0 at baseline; niche bonus if protected)
            if Ln:
                pr = prot[sv] & ~wake
                D["d"][dj[pr]] = np.minimum(1.0, D["d"][dj[pr]] + Ln["restore_bonus"])
            wi = dj[wake]; ow = oj[wake]
            if len(wi):
                g = self._gate(idx[wi], perm[wi, ow], ctx)
                for q in wi[g == 0]: D["st"][q] = CLEARED; D["ev"].append(("recycle", q, int(D["org"][q])))
                cm = wi[g == 2]
                if len(cm):
                    for q in cm: D["ev"].append(("exit", q, int(D["org"][q])))
                    D["d"][cm] = D["d"][cm] * R["dormancy"]["exit_factor"]
                    if SP is not None:
                        oc = D["org"][cm].astype(int); ent = Uv(sd[cm], ids[cm], m, 23) < SP["dorm_gate"] * SP["avail"][1 + oc]
                        for q in cm[ent]: D["st"][q] = SPONGE; D["spc"][q] = 1 + D["org"][q]; D["spw"][q] = W["exit"]; D["ev"].append(("absorb", q, int(1 + D["org"][q])))
                        cm = cm[~ent]
                    if len(cm):
                        oc = D["org"][cm].astype(int); L_ = lin[cm]
                        fo = a["fit"][idx[cm]] * perm[cm, oc] * (R["fit_mix"][0] + R["fit_mix"][1] * a["epi"][idx[cm]])
                        thr_c = np.where(oc == self.pref[L_], R["col_threshold_pref"], R["col_threshold_other"]) + self.ecm_col[L_, oc]
                        thr_c = thr_c - eco["k_col"] * sig[oc] + eco["crowd_k"] * self._crowd(idx[cm], ctx)
                        acc = R["col_accept"] * self.par_mult["col_accept"]
                        succ = (fo > thr_c) & (Uv(sd[cm], ids[cm], m, 15) < min(1.0, acc))
                        for q in cm[succ]: D["st"][q] = OVERT; D["ev"].append(("colonize", q, int(D["org"][q])))
                        f_ = cm[~succ]
                        D["d"][f_] = np.minimum(1.0, D["d"][f_] + R["dormancy"]["fail_gain"])
                        for q in f_: D["ev"].append(("fail", q, int(D["org"][q])))
        # ---- OVERT: secondary seeding (layer 5), decided now, cells appear at month end
        Lr = self.L.get("reseed")
        oi = np.nonzero(st == OVERT)[0]
        if Lr and len(oi):
            u = Uv(sd[oi], ids[oi], m, 30)
            mf = np.minimum(2.0, 2 * a["mass"][idx[oi]] / self.eco["mass_K"]) if self.eco.get("reseed_mass") else np.ones(len(oi))
            for q, uu, f in zip(oi, u, mf):
                kk = C.poisson_inv(float(uu), Lr["rate"] * max(f, 0.05))
                if kk: D["kids"].append((q, kk))
        return D

    def apply(self, Ds, m):
        a = self.a; W = self.W
        old = a["st"].copy(); bold = a["band"].copy(); bold[bold < 0] = 1   # SHADING: band at the start of the month (new cells: quiet)
        for D in Ds:
            ix = D["idx"]
            for c in ("st", "org", "d", "spc", "spw", "pos", "wasd", "rel"): a[c][ix] = D[c]
        lo = np.zeros(NO + 1); arr = np.zeros(NO, int); colo = np.zeros(NO, int); dev = np.zeros(NO, int)
        nclr = ncol = nexit = 0
        for D in Ds:
            ix = D["idx"]
            for kind, q, info in D["ev"]:
                i = ix[q]; part = a["part"][i:i+1]
                if kind == "clear":
                    self._levy("clear", 1, part, bold[i]); nclr += 1; lo[NO if a["org"][i] < 0 or info == "circ" else a["org"][i]] += W["clear"]
                    if info == "sponge_kill":
                        c = int(a["spc"][i]); self.sp_kill[c] += a["spw"][i]; a["spc"][i] = -1; a["spw"][i] = 0.0
                elif kind == "recycle": self._levy("clear", 1, part, bold[i]); nclr += 1
                elif kind == "sweep": self._levy("clear", 1, part, bold[i]); nclr += 1; lo[info] += W["clear"]; self.cil_swept[info] += 1; self.ser["cil_sweep"][m - 1, info] += 1
                elif kind == "fail_seed": self._levy("fail", 1, part, bold[i])
                elif kind == "arrest": arr[info] += 1
                elif kind == "exit": self._levy("exit", 1, part, bold[i]); a["lastev"][i] = m; nexit += 1; lo[info] += W["exit"]; dev[info] += 1
                elif kind == "colonize":
                    self._levy("colonize", 1, part, bold[i]); ncol += 1; lo[info] += W["colonize"]; colo[info] += 1
                    a["mass"][i] = 1.0; j = int(a["lin"][i]); self.col_count[j, info] += 1; self.first_col.setdefault((j, info), m)
                elif kind == "fail": self._levy("fail", 1, part, bold[i]); a["lastev"][i] = m; lo[info] += W["fail"]; dev[info] += 1
                elif kind == "absorb": self.sp_abs[info] += a["spw"][i]
                elif kind == "release":
                    self.sp_rel[info] += W["detach"] if info == 0 else W["exit"]; a["spw"][i] = 0.0
        # stock-flow ledger
        new = a["st"]; ch = old != new
        np.add.at(self.flow, (old[ch].astype(int), new[ch].astype(int)), 1)
        # secondary seeding
        for D in Ds:
            for q, kk in D["kids"]:
                i = D["idx"][q]; j = int(a["lin"][i]); Lr = self.L["reseed"]
                if self.n_children[j] >= Lr["max_children"]: continue
                kk = int(min(kk, Lr["max_children"] - self.n_children[j]))
                jj = np.arange(kk, dtype=np.uint64)
                with np.errstate(over="ignore"):
                    nid = (np.uint64(a["id"][i]) * np.uint64(0x9E3779B97F4A7C15) + np.uint64(m) * np.uint64(0xBF58476D1CE4E5B9) + jj * np.uint64(0x94D049BB133111EB))
                nid = (nid >> np.uint64(2)) | np.uint64(1 << 62)
                fit = np.full(kk, a["fit"][i]) if Lr["inherit_fit"] else None
                self.add_cells(j, nid, m, epi=np.full(kk, a["epi"][i]), fit=fit, pos=np.tile(a["pos"][i], (kk, 1)))
                self.n_children[j] += kk; lo[a["org"][i]] += W["detach"] * kk
        return lo, arr, colo, dev, nclr, ncol, nexit

    def fields(self, m, lo, ctx):
        """Month-end update of the shared fields (signal, medium, immune, sponge body, heat)."""
        eco = self.eco; a = self.a; t = m - 1
        src = np.zeros((G, G, G))
        om = a["st"] == OVERT
        if om.any(): a["mass"][om] = a["mass"][om] + eco["mass_growth"] * a["mass"][om] * (1 - a["mass"][om] / eco["mass_K"])
        mass_o = np.bincount(a["org"][om].astype(int), weights=a["mass"][om], minlength=NO) if om.any() else np.zeros(NO)
        inj = eco["sig_src_scale"] * lo[:NO] + eco["sig_mass"] * mass_o
        for i in range(NO):
            if inj[i] > 0: src[VOX[i]] += inj[i] / VOXN[i]
        S = self.S + src
        lap = sum(np.roll(S, s, ax) for ax in range(3) for s in (1, -1)) - 6 * S
        S = S + eco["sig_D"] / 6 * lap - eco["sig_decay"] * S
        exp_o = np.array([S[VOX[i]].sum() for i in range(NO)]) * eco["blood_export"]
        for i in range(NO):
            if exp_o[i] > 0: S[VOX[i]] *= (1 - eco["blood_export"])
        # medium: well-mixed blood; uptake into organs proportional to voxel volume (flux matrix logged for edge analysis)
        upt = BIO.UPT_SHARE   # BIO: medium uptake proportional to organ blood flow (ICRP 89)
        self.ser["medium_flux"][t] = np.outer(exp_o, upt).astype(np.float32)
        self.B = self.B * (1 - eco["blood_decay"]) + exp_o.sum()
        self.S = np.maximum(S, 0.0)
        if self.cil is not None:
            self.cil.step_month(); s_ = self.ser
            s_["cil_R"][t] = self.cil.R; s_["cil_r"][t] = self.cil.r; s_["cil_f"][t] = self.cil.fhat
            Phi = np.angle(np.exp(1j * self.cil.th).mean(1)); s_["cil_dphi"][t] = [Phi[a_] - Phi[b_] for a_, b_ in self.cil.edges]
        # immune field per organ: exhausted by local load, recovers toward 1
        occ = ctx["n_dorm_o"] + ctx["n_ov_o"]
        self.I = self.I + eco["imm_rec"] * (1 - self.I) - eco["imm_exh"] * occ / (eco["imm_K"] + occ) * self.I
        if m >= self.imm_dip_until: self.imm_mult = 1.0
        # sponge body (v4 deformable rule) on the new fill
        if self.SP:
            h = a["st"] == SPONGE; fill = np.zeros(NO + 1)
            if h.any(): np.add.at(fill, a["spc"][h].astype(int), a["spw"][h])
            ms = self.L.get("materials"); rr = 0.4 * ms["elasticity"] if ms else 0.2
            hard = self.cap0 * float(self.SP["hardcap_mult"])
            self.sp_load = 0.8 * self.sp_load + 0.2 * np.minimum(1.0, fill / self.sp_cap)
            target = np.clip(self.cap0 * (1.0 + float(self.SP["deform"]) * self.sp_load * (float(self.SP["hardcap_mult"]) - 1.0)), self.cap0, hard)
            self.sp_cap = np.clip(self.sp_cap + rr * (target - self.sp_cap), self.cap0, hard)
            self.fill_prev2 = self.sp_fill; self.sp_fill = fill
            self.ser["fillr"][t] = fill / self.sp_cap
            self.ser["avail"][t] = ctx["sp"]["avail"]
            if self.heat_T is not None:
                Lh = self.L["heat"]; T_ = self.heat_T; self.heat_T = T_ + Lh["diffusion"] * (T_.mean() - T_) - Lh["dissipation"] * T_ + fill / self.sp_cap

    def shade(self, m):
        """SHADING (provisional, observational): per-cell shade/band, per-voxel band, transitions, whole = sum of parts reconciliation."""
        a = self.a; t = m - 1; st = a["st"]
        s = shade_of(st, a["d"], a["lastev"], a["mass"], m, self.eco["mass_K"]); b = band_of(s); s = np.where(np.isin(st, (CLEARED, LOST)), 0.0, s); b = np.where(np.isin(st, (CLEARED, LOST)), 0, b).astype(np.int8)
        og = a["org"].astype(int); oo = np.where(og < 0, NO, og)
        prev = a["band"].copy(); pv = np.where(prev < 0, NB, prev)
        np.add.at(self.shade_tr, (oo, pv, b), 1); a["band"] = b
        whole = np.zeros((NO + 1, NB), np.int64); np.add.at(whole, (oo, b), 1)
        parts = np.zeros((NO + 1, NB), np.int64)
        for p in range(4):
            mk = a["part"] == p; q = np.zeros((NO + 1, NB), np.int64); np.add.at(q, (oo[mk], b[mk]), 1); parts += q
        ssum = np.bincount(oo, weights=s, minlength=NO + 1); psum = sum(np.bincount(oo[a["part"] == p], weights=s[a["part"] == p], minlength=NO + 1) for p in range(4))
        ok = np.array_equal(whole, parts) and np.allclose(ssum, psum) and abs(self.levy_band.sum() - self.levy) < 1e-6 * max(1.0, self.levy)
        self.shade_recon_bad += (not ok); self.recon_checks += 0
        self.shade_cm += whole; self.ser["shade_n"][t] = whole; cnt = whole.sum(1); self.ser["shade_mean"][t] = np.where(cnt > 0, ssum / np.maximum(cnt, 1), 0.0)
        # per-voxel band = brightest band among settled cells in the voxel (empty organ voxel = dark)
        settled = (st == DORM) | (st == OVERT)
        vb = np.zeros((NO, NB), np.int64)
        if settled.any():
            ix = np.clip((a["pos"][settled] * G).astype(int), 0, G - 1); key = (ix[:, 0] * G + ix[:, 1]) * G + ix[:, 2]
            best = {}
            for kk, o_, bb in zip(key, og[settled], b[settled]): best[(o_, kk)] = max(best.get((o_, kk), 0), int(bb))
            for (o_, kk), bb in best.items(): vb[o_, bb] += 1
        vb[:, 0] = np.maximum(VOXN - vb[:, 1:].sum(1), 0)
        self.vox_band_cm += vb; self.ser["vox_band"][t] = vb
        if m in (24, 60, 120) and getattr(self, "record_snaps", False):
            self.shade_snaps[m] = dict(pos=a["pos"][settled].astype(np.float32), band=b[settled], org=og[settled])

    def shocks(self, m, rs):
        """Poisson-timed mid-run events ('random variables popping up'). Logged; parameter changes go through the torch."""
        S = self.R["shocks"]
        if not S: return []
        n = rs.poisson(S["rate"]); out = []
        orgs_all = sorted(set(i for Li in self.lin_info for i in Li["idx"]))
        for _ in range(n):
            typ = S["types"][rs.integers(len(S["types"]))]; rec = dict(m=m, type=typ)
            if typ == "inflammation":
                o = orgs_all[rs.integers(len(orgs_all))]; amp = rs.uniform(*S["infl_amp"])
                self.S[VOX[o]] += amp / VOXN[o]; rec.update(target=ORG[o], mag=amp)
                if self.cil is not None: self.cil.inflame(o, amp)
            elif typ == "perm_shift":
                o = orgs_all[rs.integers(len(orgs_all))]; f = math.exp(rs.normal(0, S["perm_sd"])); self.perm_mult[o] *= f; rec.update(target=ORG[o], mag=f)
            elif typ == "immune_dip":
                f = 1 - rs.uniform(*S["dip"]); dur = int(rs.integers(S["dip_months"][0], S["dip_months"][1] + 1))
                self.imm_mult = f; self.imm_dip_until = m + dur; self.I = self.I * f; rec.update(target="systemic", mag=f, dur=dur)
            elif typ == "seed_wave":
                j = int(rs.integers(len(self.lin_info))); kk = int(rs.poisson(S["wave_mean"]))
                if kk:
                    ids = (np.uint64(1 << 61) | np.uint64(m * 4096 + 2048) + np.arange(kk, dtype=np.uint64) + np.uint64(len(self.shock_log) * 64))
                    self.add_cells(j, ids, m)
                rec.update(target=self.lin[j], mag=kk)
            elif typ == "param_jump":
                key = S["jump_keys"][rs.integers(len(S["jump_keys"]))]; f = math.exp(rs.normal(0, S["jump_sd"]))
                if key == "sp_permeability" and not self.SP: rec.update(target=key, mag=f, inert=True)
                else:
                    prop = dict(self.par_mult); prop[key] *= f
                    eff = {"circ_clear_p": self.R["circ_clear_p"] * prop["circ_clear_p"], "dorm_clear_p": self.R["dorm_clear_p"] * prop["dorm_clear_p"],
                           "col_accept": self.R["col_accept"] * prop["col_accept"], "valuation_threshold": self.R["salience"]["valuation_threshold"] * prop["valuation_threshold"]}
                    fixed, corr, errs = US.torch(eff, context="mid-run param jump", log_path=False)
                    self.torch_corr += len(corr)
                    for kk_ in eff:   # torch-clamped effective value -> multiplier actually used
                        base = self.R["salience"]["valuation_threshold"] if kk_ == "valuation_threshold" else self.R[kk_]
                        prop[kk_] = fixed[kk_] / base if base else prop[kk_]
                    self.par_mult = prop; rec.update(target=key, mag=f, torch_corrections=len(corr))
            out.append(rec)
        self.shock_log += out
        return out

    def reconcile(self, m, prev_census, n_new):
        """Delta reconciliation: whole-tank observables vs sum of K=4 parts; stock-flow; Levy ledger; sponge conservation."""
        a = self.a; st = a["st"]; ok = True
        census = np.bincount(st.astype(int), minlength=NS)
        partc = sum(np.bincount(st[a["part"] == p].astype(int), minlength=NS) for p in range(4))
        ok &= bool(np.array_equal(census, partc))
        exp = prev_census + self.flow.sum(0) - self.flow.sum(1); exp[CIRC] += n_new
        ok &= bool(np.array_equal(census, exp))
        ok &= abs(self.levy - self.levy_part.sum()) < 1e-6 * max(1.0, self.levy)
        ok &= abs(self.levy - sum(self.W[k] * v for k, v in self.ev.items())) < 1e-6 * max(1.0, self.levy)
        h = st == SPONGE; held = np.zeros(NO + 1)
        if h.any(): np.add.at(held, a["spc"][h].astype(int), a["spw"][h])
        ok &= bool(np.all(np.abs(self.sp_abs - self.sp_rel - self.sp_kill - held) < 1e-6))
        ok &= census.sum() == len(st)
        self.recon_checks += 1; self.recon_fail += (not ok)
        return census

def shed_counts(seed, months, rate):
    return [C.poisson_inv(float(C.U(seed, np.array([0xFFFFFF]), m, 99)[0]), rate) for m in range(1, months + 1)]

def run_tank(P, lineages, k, arm, mode="sync", record=False):
    """One ecosystem run (a 'patient tank'). lineages: list of cancer names (1 = solo tank, 5 = mixed tank)."""
    rs_p = rng_run(mdb.SEEDS[lineages[0]] * 1000 + k, 7 + 1000 * len(lineages) + (0 if not arm.get("vary") else 1))
    R, ncorr = build_run_params(P, lineages, k, arm, rs_p)
    T = Tank(R, lineages, k); T.torch_corr += ncorr; T.record_snaps = record
    rs_s = rng_run(mdb.SEEDS[lineages[0]] * 1000 + k, 99 + 1000 * len(lineages))
    rs_o = rng_run(mdb.SEEDS[lineages[0]] * 1000 + k, 4242)
    sched = []
    for j, n in enumerate(lineages):
        sd = R["lineages"][n]["seed"]; g = mdb.frailty(sd, R.get("frailty_k"))
        sched.append(shed_counts(sd, R["months"], P["shed_rate"] * g * R["shed_mult"]))
    frail = [mdb.frailty(R["lineages"][n]["seed"], R.get("frailty_k")) for n in lineages]
    census = np.zeros(NS, dtype=np.int64)
    for m in range(1, R["months"] + 1):
        t = m - 1; T.flow[:] = 0; T.flow_new = 0
        for j in range(len(lineages)):
            nn = sched[j][t]
            if nn: T.add_cells(j, np.array([m * 4096 + q for q in range(nn)], dtype=np.uint64), m)
        T.shocks(m, rs_s)
        n_new = T.flow_new; T.flow_new = 0
        idx = np.nonzero(np.isin(T.a["st"], (CIRC, DORM, SPONGE, OVERT)))[0]
        if mode == "async":
            order = rs_o.permutation(idx); Ds = []; agg = [np.zeros(NO + 1), np.zeros(NO, int), np.zeros(NO, int), np.zeros(NO, int), 0, 0, 0]
            ctx0 = T.snapshot(m)
            for i in order:
                ctx = T.snapshot(m); D = T.decide(np.array([i]), ctx); r = T.apply([D], m)
                for q in range(7): agg[q] = agg[q] + r[q]
            lo, arr, colo, dev, nclr, ncol, nexit = agg; ctx = ctx0
        else:
            ctx = T.snapshot(m)
            if mode == "decomp":
                Ds = [T.decide(idx[T.a["part"][idx] == p], ctx) for p in range(4)]
            else:
                Ds = [T.decide(idx, ctx)]
            lo, arr, colo, dev, nclr, ncol, nexit = T.apply(Ds, m)
        n_new += T.flow_new
        T.fields(m, lo, ctx)
        T.shade(m)   # SHADING (observational)
        census = T.reconcile(m, census, n_new)
        s = T.ser; s["census"][t] = census; s["col"][t] = ncol; s["clr"][t] = nclr; s["exit"][t] = nexit; s["arr"][t] = arr; s["colo"][t] = colo
        st = T.a["st"]; og = T.a["org"].astype(int)
        for c, key in ((DORM, "dorm_o"), (OVERT, "overt_o")):
            mk = st == c
            if mk.any(): s[key][t] = np.bincount(og[mk], minlength=NO)
        mk = st == SPONGE
        if mk.any(): s["spg_o"][t] = np.bincount(T.a["spc"][mk].astype(int), minlength=NO + 1)
        s["levy_o"][t] = lo; s["dorm_ev"][t] = dev; s["sig"][t] = ctx["sig"]; s["imm"][t] = T.I
        s["niche_closed"][t] = ~ctx["niche_open"] if T.L.get("niche") else False
        act = (st == CIRC) | (st == DORM); T.prev_env = (int(act.sum()), float(T.a["epi"][act].mean()) if act.any() else 0.5)
    return summarize(T, lineages, frail, record)

def summarize(T, lineages, frail, record):
    a = T.a; st = a["st"]; out = []
    sig = hashlib.sha1(np.sort(a["id"]).tobytes() + st[np.argsort(a["id"], kind="stable")].tobytes() + a["org"][np.argsort(a["id"], kind="stable")].tobytes()).hexdigest()
    locks = lock_metrics(T)
    if T.cil is not None: locks.update(cilia_metrics(T))
    locks.update(shade_recon_bad=int(T.shade_recon_bad), shade_tr=T.shade_tr.astype(np.int32), shade_cm=T.shade_cm.astype(np.int32), levy_band=T.levy_band.copy(),
                 vox_band_cm=T.vox_band_cm.astype(np.int32), shade_last12=float(T.ser["shade_mean"][-12:, :NO][T.ser["shade_n"][-12:, :NO].sum(-1) > 0].mean()) if (T.ser["shade_n"][-12:, :NO].sum(-1) > 0).any() else 0.0,
                 shade_sig=hashlib.sha1(T.ser["shade_n"].tobytes() + T.ser["vox_band"].tobytes()).hexdigest())
    for j, n in enumerate(lineages):
        mk = a["lin"] == j; s = st[mk]; Li = T.lin_info[j]
        oc = [int(T.col_count[j, OI[o]]) for o in mdb.ORGANS[n]]
        fc = {o: mm for (jj, o), mm in T.first_col.items() if jj == j}
        fm = min(fc.values()) if fc else -1
        fo = ORG[min(o for o, v in fc.items() if v == fm)] if fc else ""
        ov = int((s == OVERT).sum())
        r = dict(cancer=n, k=T.k, seed=Li["seed"], frailty=frail[j], shed=int(mk.sum()), shed_secondary=int(T.n_children[j]),
                 circ_alive=int((s == CIRC).sum()), dorm_alive=int((s == DORM).sum()), overt=ov, sponge_alive=int((s == SPONGE).sum()),
                 cleared=int((s == CLEARED).sum()), lost=int((s == LOST).sum()), ever_dorm_cells=int(a["wasd"][mk].sum()),
                 overt_org="|".join(map(str, oc)), first_overt_month=fm, first_overt_organ=fo, ov60=bool(fm > 0 and fm <= 60),
                 overt_preferred=int(T.col_count[j, Li["pref"]]))
        out.append(r)
    run = dict(levy=T.levy, recon_checks=T.recon_checks, recon_fail=T.recon_fail, torch_corr=T.torch_corr, sig=sig,
               n_shocks=len(T.shock_log), **locks)
    for ty in SHOCK_DEFAULT["types"]: run[f"shock_{ty}"] = sum(1 for e in T.shock_log if e["type"] == ty)
    res = dict(rows=out, run=run, shocks=T.shock_log, traj=T.ser["census"][5::6].copy(),
               col=T.ser["col"].copy(), clr=T.ser["clr"].copy(), exit=T.ser["exit"].copy(), act=(T.ser["census"][:, CIRC] + T.ser["census"][:, DORM]).copy(),
               params=dict(R_circ=T.R["circ_clear_p"], R_dorm=T.R["dorm_clear_p"], vt=T.R["salience"]["valuation_threshold"], col_accept=T.R["col_accept"],
                           shed_mult=T.R["shed_mult"], exit_mult=float(np.mean([T.lin_info[j]["exit_p"] for j in range(len(lineages))])),
                           rest_load=T.R["homeostasis"]["rest_load"], homing=T.eco["homing"], k_arrival=T.eco["k_arrival"], k_wake=T.eco["k_wake"],
                           crowd_k=T.eco["crowd_k"], imm_exh=T.eco["imm_exh"], sp_capacity=(T.SP["capacity"] if T.SP else np.nan),
                           sp_perm=(T.SP["permeability"] if T.SP else np.nan), **{"bio_" + kk: vv for kk, vv in T.bio.items()}))
    settled = (st == DORM) | (st == OVERT)
    res["cells"] = dict(pos=a["pos"][settled].astype(np.float32), org=a["org"][settled], lin=a["lin"][settled], st=st[settled], shed_m=a["shed_m"][settled])
    res["cells"]["band"] = a["band"][settled]
    if record: res["ser"] = T.ser; res["lin_names"] = lineages; res["shade_snaps"] = T.shade_snaps
    return res

def lock_metrics(T):
    s = T.ser; L = {}
    def longest(b):
        best = cur = 0
        for x in b:
            cur = cur + 1 if x else 0; best = max(best, cur)
        return best
    if T.SP:
        closed = s["avail"] <= 1e-9; L["membrane_closed_any12"] = bool(any(longest(closed[:, c]) >= 12 for c in range(NO + 1)))
        L["membrane_closed_months"] = int(closed.any(1).sum())
        sat = s["fillr"] >= 0.95; L["sponge_saturated_any12"] = bool(any(longest(sat[:, c]) >= 12 for c in range(NO + 1)))
        L["hardcap_months"] = int((s["fillr"] >= float(T.SP["hardcap_mult"]) - 1e-9).any(1).sum())
        held = s["spg_o"]; rel_any = False
        # sponge compartment that holds cells for the last 60 months with no release and no absorption change = locked store
        L["sponge_locked_store"] = bool(any((held[60:, c] > 0).all() and np.ptp(held[60:, c]) == 0 for c in range(NO + 1)))
    else:
        L.update(membrane_closed_any12=False, membrane_closed_months=0, sponge_saturated_any12=False, hardcap_months=0, sponge_locked_store=False)
    nc = s["niche_closed"]; L["niche_closed_any12"] = bool(any(longest(nc[:, o]) >= 12 for o in range(NO)))
    # frozen dormant pool: organ holds dormant cells through months 61-120 with zero exit/fail events and constant count
    d = s["dorm_o"]; ev = s["dorm_ev"]
    L["frozen_dormant_organs"] = int(sum(1 for o in range(NO) if (d[60:, o] > 0).all() and ev[60:, o].sum() == 0 and np.ptp(d[60:, o]) == 0))
    L["zero_var_live_edges"] = int(sum(1 for o in range(NO) if (d[60:, o] > 0).all() and np.ptp(d[60:, o]) == 0))
    fx = s["medium_flux"].reshape(len(d), -1); act = fx.max(0) > 0
    L["medium_edges_active"] = int(act.sum()); L["medium_edges_zero_var_late"] = int(((fx[60:].std(0) == 0) & act & (fx[60:].max(0) > 0)).sum())
    return L

def cilia_metrics(T):
    """CONSTRUCT summaries: beat synchrony, metachronal wave lock (within organ) and phase-locked organ-organ tethers ('locked edges')."""
    s = T.ser; C_ = T.cil; out = {}
    def longest(b):
        best = cur = 0
        for x in b:
            cur = cur + 1 if x else 0; best = max(best, cur)
        return best
    for o in range(NO):
        nm = ORG[o]; out[f"cil_R_{nm}"] = float(s["cil_R"][60:, o].mean()); out[f"cil_r_{nm}"] = float(s["cil_r"][60:, o].mean())
        out[f"cil_f_{nm}"] = float(s["cil_f"][60:, o].mean()); out[f"cil_wavelock_{nm}"] = bool(longest(s["cil_R"][:, o] >= CIL.WAVE_LOCK) >= CIL.LOCK_MONTHS)
        out[f"cil_swept_{nm}"] = int(T.cil_swept[o])
    dp = s["cil_dphi"]; nlock = 0
    for e, (a_, b_) in enumerate(C_.edges):
        z = np.exp(1j * dp[:, e]); roll = np.abs(np.convolve(z, np.ones(CIL.LOCK_MONTHS) / CIL.LOCK_MONTHS, mode="valid"))
        lk = bool((roll >= CIL.LOCK_PLV).any()); out[f"cil_edge_{ORG[a_]}|{ORG[b_]}"] = lk; out[f"cil_edgefrac_{ORG[a_]}|{ORG[b_]}"] = float((roll >= CIL.LOCK_PLV).mean()); nlock += lk
    out["cil_locked_edges"] = nlock; out["cil_swept_total"] = int(T.cil_swept.sum())
    out["cil_R_mean_motile"] = float(s["cil_R"][60:][:, CIL.MOTILE].mean())
    return out
