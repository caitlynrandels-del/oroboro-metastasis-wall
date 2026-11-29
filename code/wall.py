#!/usr/bin/env python3
"""'Throw it at the wall' injection layer on top of the bio-grounded 3D ecosystem (eco.py, unchanged copy).
Speculative architecture-testbed modeling only; no clinical claims; traditional-medicine entries are model inputs, not recommendations.

All candidate agents (traditional medicines, periodic-table elements, astronomy analogs, random pop-up observables) are sampled
JOINTLY per tank (inclusion ~ Bernoulli(0.5), dose/strength random) and act CONCURRENTLY, every month, on the same snapshot-based
simultaneous update of eco.py, through channel multipliers (log-additive):
  circ_clear -> circ_clear_p; dorm_clear -> dorm_clear_p; immune -> systemic+organ immune multiplier (both clearances);
  wake -> exit_p (dormancy exit hazard); col -> col_accept; perm -> organ permissiveness (all organs); detach -> shed_mult (static);
  levy -> Levy-weighted signal source (sig_src_scale, sig_mass); homing / homing_sd / crowd -> eco homing, scatter, crowding;
  sponge -> sponge circ/dorm gates; carpet -> cilia sweep strength c_sweep.
Paired design: the baseline tank (no injection) uses the same seed, the same jointly sampled base parameters (same RNG stream) and
the same shock schedule; the injection draws use a separate RNG stream.
Uncertainty rules: redstone torch (v4 update_sequence.torch, validate/autocorrect) and fixSyntax (fixsyntax.py, stand-in) - every
event is recorded per tank.
"""
import os, sys, math, json, copy
import numpy as np
import eco, mdb, fixsyntax as FX
from eco import CIRC, DORM, OVERT, SPONGE, NO, ORG
US4 = FX.US4
HERE = os.path.dirname(os.path.abspath(__file__)); PDIR = os.path.join(HERE, "..", "params")
SPEC_EVENTS = []
SPEC = FX.load_spec(os.path.join(PDIR, "candidates_spec.json5"), SPEC_EVENTS)
BETA = float(SPEC["beta"]); CANDS = SPEC["candidates"]; CID = [c["id"] for c in CANDS]
# periodic-table properties (PubChem, sources/pubchem_periodictable.csv) for the element entities
import csv
_PT = {r["Symbol"]: r for r in csv.DictReader(open(os.path.join(HERE, "..", "sources", "pubchem_periodictable.csv")))}
def element_props(sym):
    r = _PT[sym]; ox = [s.strip() for s in r["OxidationStates"].split(",") if s.strip() and s.strip() != "0"]
    return dict(Z=int(r["AtomicNumber"]), name=r["Name"], electronegativity=float(r["Electronegativity"]) if r["Electronegativity"] else None,
                oxidation_states=ox, group_block=r["GroupBlock"], redox_active=len(ox) >= 2)
ELEM = {c["id"]: element_props(c["id"]) for c in CANDS if c["family"] == "EL"}
REDOX_LEVY = 0.5   # ANALOG: redox-active elements (>=2 oxidation states, PubChem) add a ROS-like signal on the levy channel at 0.5*beta
P_INCLUDE = 0.5
POPUP_TYPES = {  # short-lived observables (ASSUMED log-effects x intensity U(0.5,1.5), duration 1-3 months)
    "fever_pulse": {"immune": 0.3}, "hypoxia_pulse": {"wake": 0.4}, "hormone_surge": {"perm": 0.3},
    "circadian_disruption": {"wake": 0.2, "immune": -0.2}, "angiogenic_burst": {"col": 0.3}, "signal_storm": {"levy": 0.5},
    "carpet_stall": {"carpet": -0.7}, "sponge_flush": {"sponge": -0.7}}
POPUP_NAMES = list(POPUP_TYPES)
LUNAR = 30.436875 / 29.530589    # lunar cycles per calendar month: sampled once a month -> aliased (period ~33.6 months)
OSC_AMP = 0.3

def sample_design(seed, k, mode="joint"):
    """Joint per-tank sample of every candidate. mode: 'joint' (inclusion ~ Bern(0.5)), 'max' (all included, full strength), 'none'."""
    rs = np.random.default_rng([int(seed), int(k), 5150])
    d = {}
    for c in CANDS:
        inc = rs.random() < P_INCLUDE; u = rs.random(); u2 = rs.random(); u3 = rs.random()
        if mode == "none": inc = False
        if mode == "max": inc = True; u = 1.0
        if c["family"] == "EL": x = (2 * u - 1) if mode != "max" else 1.0      # availability -1 (depleted) .. +1 (excess)
        else: x = u
        d[c["id"]] = dict(inc=bool(inc), x=float(x) if inc else 0.0, phase=2 * math.pi * u2, aux=u3)
    return d

def static_logmult(design, events):
    """Sum of static channel log-multipliers from TM and EL candidates (+ AS static parts). Logs conflicting directions."""
    L = {ch: 0.0 for ch in FX.CHANNELS}; contrib = {ch: [] for ch in FX.CHANNELS}
    for c in CANDS:
        dd = design[c["id"]]
        if not dd["inc"] or c["family"] not in ("TM", "EL"): continue
        for ch, v in c["channels"].items():
            if isinstance(v, float) and v != 0.0:
                e = BETA * dd["x"] * v; L[ch] += e; contrib[ch].append((c["id"], e))
        if c["family"] == "EL" and ELEM[c["id"]]["redox_active"]:
            e = REDOX_LEVY * BETA * dd["x"]; L["levy"] += e; contrib["levy"].append((c["id"] + "(redox analog)", e))
    if design.get("nbody_cluster", {}).get("inc"):
        s = design["nbody_cluster"]["x"]; L["homing_sd"] -= s; L["crowd"] -= s
    for ch, lst in contrib.items():
        pos = [i for i, e in lst if e > 0]; neg = [i for i, e in lst if e < 0]
        if pos and neg: events.append(dict(kind="conflict", rule="opposite directions on one channel -> log-additive resolution + torch", channel=ch, up=pos, down=neg, net=L[ch]))
    return L

class WallTank(eco.Tank):
    def setup_wall(self, design, events, Lstatic, rs_w):
        self.design = design; self.wev = events; self.Ls = Lstatic; self.rs_w = rs_w
        self.pm_shock = dict(self.par_mult); self.perm_shock = self.perm_mult.copy(); self.imm_shock = 1.0
        self.eco0 = dict(self.eco); self.SP0 = dict(self.SP) if self.SP else None
        self.cil_sweep0 = self.cil.p["c_sweep"] if self.cil is not None else None
        self.popups = []; self.popup_log = []; self.chan_log = np.zeros((self.months, len(FX.CHANNELS)), np.float32)
        st = design.get("stellar_lifecycle", {})
        self.stellar = None
        if st.get("inc"):
            tau = 24 + int(84 * st["aux"]); nova = st["phase"] < math.pi
            self.stellar = dict(tau=tau, kind="nova" if nova else "white_dwarf", s=st["x"])
        self.torch_calls = 0; self.torch_corr_w = 0; self.fx_events = 0
    # --- shock wrappers: shocks act on their own multiplier copies; the injection multiplies on top
    def shocks(self, m, rs):
        inj = (self.par_mult, self.perm_mult, self.imm_mult)
        self.par_mult = self.pm_shock; self.perm_mult = self.perm_shock; self.imm_mult = self.imm_shock
        out = super().shocks(m, rs)
        self.pm_shock = self.par_mult; self.perm_shock = self.perm_mult; self.imm_shock = self.imm_mult
        self.par_mult, self.perm_mult, self.imm_mult = inj
        return out
    def fields(self, m, lo, ctx):
        inj = self.imm_mult; self.imm_mult = self.imm_shock
        super().fields(m, lo, ctx)
        self.imm_shock = self.imm_mult; self.imm_mult = inj
    def _torch(self, eff, m, why):
        fixed, corr, errs = US4.torch(eff, context=f"wall month {m}: {why}", log_path=False)
        self.torch_calls += 1; self.torch_corr_w += len(corr)
        self.wev.append(dict(kind="torch", rule=why, m=m, n_corr=len(corr), n_err=len(errs), corr=[(c["path"], round(float(c["before"]), 5), c["after"]) for c in corr][:6]))
        return fixed, corr, errs
    def wall_update(self, m):
        """Compute this month's channel multipliers from all included candidates at once and apply them to the tank."""
        D = self.design; L = dict(self.Ls)
        def on(i): return D.get(i, {}).get("inc", False)
        w0, w1 = getattr(self, "win", (1, 10 ** 6))
        if not (w0 <= m < w1):   # timing sweep: candidates are not present outside their window
            L = {ch: 0.0 for ch in L}; D = {}
        if on("annual_orbit"): L["wake"] += OSC_AMP * D["annual_orbit"]["x"] * math.sin(2 * math.pi * m / 12 + D["annual_orbit"]["phase"])
        if on("lunar_cycle"): L["circ_clear"] += OSC_AMP * D["lunar_cycle"]["x"] * math.sin(2 * math.pi * m * LUNAR + D["lunar_cycle"]["phase"])
        if on("resonance_2to1"):
            ph = D["resonance_2to1"]["phase"]; a = OSC_AMP * D["resonance_2to1"]["x"]
            L["col"] += a * math.sin(2 * math.pi * m / 24 + ph); L["immune"] += a * math.sin(2 * math.pi * m / 12 + 2 * ph)
        if self.stellar and D:
            S = self.stellar
            if S["kind"] == "nova" and S["tau"] <= m < S["tau"] + 3: L["wake"] += math.log(1 + 2 * S["s"])
            if S["kind"] == "white_dwarf" and m >= S["tau"]: L["wake"] += math.log(max(1e-3, 1 - 0.5 * S["s"]))
            if m == S["tau"]: self.wev.append(dict(kind="astro_event", rule=f"stellar {S['kind']}", m=m))
        if on("popups"):   # Poisson-timed short-lived observables
            lam = D["popups"]["x"] / 12.0; n = self.rs_w.poisson(lam)
            for _ in range(n):
                ty = POPUP_NAMES[int(self.rs_w.integers(len(POPUP_NAMES)))]; inten = float(self.rs_w.uniform(0.5, 1.5)); dur = int(self.rs_w.integers(1, 4))
                self.popups.append((ty, inten, m, m + dur)); self.popup_log.append(dict(type=ty, m=m, dur=dur, intensity=inten))
            for ty, inten, m0, m1 in self.popups:
                if m0 <= m < m1:
                    for ch, v in POPUP_TYPES[ty].items(): L[ch] += v * inten
        M = {ch: math.exp(v) if math.isfinite(v) else float("nan") for ch, v in L.items()}
        for ch in M: M[ch] = FX.clamp_mult(ch, M[ch], self.wev, f"month {m} ")   # fixSyntax plausibility band (events logged inside)
        self.chan_log[m - 1] = [math.log(M[ch]) for ch in FX.CHANNELS]
        # apply
        pm = dict(self.pm_shock); pm["circ_clear_p"] *= M["circ_clear"]; pm["dorm_clear_p"] *= M["dorm_clear"]; pm["exit_p"] *= M["wake"]; pm["col_accept"] *= M["col"]
        self.perm_mult = self.perm_shock * M["perm"]; self.imm_mult = self.imm_shock * M["immune"]
        e0 = self.eco0; self.eco["sig_src_scale"] = e0["sig_src_scale"] * M["levy"]; self.eco["sig_mass"] = e0["sig_mass"] * M["levy"]
        h = e0["homing"] * M["homing"]
        if on("grav_capture"):
            om = self.a["st"] == OVERT; mass = float(self.a["mass"][om].sum()) if om.any() else 0.0
            h = h + (1 - h) * 0.5 * D["grav_capture"]["x"] * mass / (mass + e0["mass_K"])
        if not (0.0 <= h <= 1.0):
            h2 = min(1.0, max(0.0, h)) if math.isfinite(h) else e0["homing"]; self.wev.append(dict(kind="fixSyntax", rule="probability channel 'homing' out of [0,1] clamped", m=m, before=h, after=h2)); h = h2
        self.eco["homing"] = h; self.eco["homing_sd"] = e0["homing_sd"] * M["homing_sd"]; self.eco["crowd_k"] = e0["crowd_k"] * M["crowd"]
        if self.SP0: self.SP["circ_gate"] = self.SP0["circ_gate"] * M["sponge"]; self.SP["dorm_gate"] = self.SP0["dorm_gate"] * M["sponge"]
        if self.cil is not None: self.cil.p["c_sweep"] = self.cil_sweep0 * M["carpet"]
        # redstone torch: validate the effective values; fire only when something is out of range / non-finite
        eff = {"circ_clear_p": self.R["circ_clear_p"] * pm["circ_clear_p"], "dorm_clear_p": self.R["dorm_clear_p"] * pm["dorm_clear_p"],
               "col_accept": self.R["col_accept"] * pm["col_accept"]}
        if self.SP0: eff["sponge"] = {"circ_gate": self.SP["circ_gate"], "dorm_gate": self.SP["dorm_gate"]}
        flat = [eff["circ_clear_p"], eff["dorm_clear_p"], eff["col_accept"]] + ([eff["sponge"]["circ_gate"], eff["sponge"]["dorm_gate"]] if self.SP0 else [])
        if any((not math.isfinite(v)) or v < 0 or v > 1 for v in flat) or not math.isfinite(self.B):
            fixed, corr, errs = self._torch(eff, m, "effective probability out of [0,1] or non-finite")
            for kk in ("circ_clear_p", "dorm_clear_p", "col_accept"):
                base = self.R[kk]; pm[kk] = fixed[kk] / base if base else pm[kk]
            if self.SP0: self.SP["circ_gate"], self.SP["dorm_gate"] = fixed["sponge"]["circ_gate"], fixed["sponge"]["dorm_gate"]
            if errs: pm = dict(self.pm_shock)   # rejected (NaN): fall back to the un-injected multipliers for this month
        self.par_mult = pm

def run_wall_tank(P, lineages, k, arm, design_mode="joint", record=False, ls_add=None, tank_cls=None, start=1, stop=None, design_override=None, tank_kw=None):
    """One paired-design tank. design_mode='none' gives the baseline (WallTank with no candidate = eco.Tank behaviour)."""
    seed0 = mdb.SEEDS[lineages[0]] * 1000 + k
    rs_p = eco.rng_run(seed0, 7 + 1000 * len(lineages) + (0 if not arm.get("vary") else 1))
    R, ncorr = eco.build_run_params(P, lineages, k, arm, rs_p)
    events = []; design = sample_design(seed0, k, design_mode)
    if design_override is not None: design = design_override(design)
    Ls = static_logmult(design, events)
    if ls_add:   # preflight only: force extreme channel values to exercise the torch / fixSyntax paths
        for ch, v in ls_add.items(): Ls[ch] += v
    stop = R["months"] + 1 if stop is None else stop
    shed0 = R["shed_mult"]; dmul = 1.0
    if Ls["detach"] != 0.0:
        dmul = FX.clamp_mult("detach", math.exp(Ls["detach"]), events, "static ")
        if start <= 1 and stop > R["months"]: R["shed_mult"] = R["shed_mult"] * dmul   # (W behaviour: whole-run injection)
    T = (tank_cls or WallTank)(R, lineages, k, **(tank_kw or {})); T.torch_corr += ncorr; T.record_snaps = record
    T.win = (start, stop)
    rs_w = eco.rng_run(seed0, 6262)
    T.setup_wall(design, events, Ls, rs_w)
    if any(e["kind"] == "conflict" for e in events):   # conflicting mapping -> torch on the combined static set
        eff = {"circ_clear_p": T.R["circ_clear_p"] * math.exp(Ls["circ_clear"]), "dorm_clear_p": T.R["dorm_clear_p"] * math.exp(Ls["dorm_clear"]),
               "col_accept": T.R["col_accept"] * math.exp(Ls["col"]), "shed_rate": P["shed_rate"] * R["shed_mult"]}
        T._torch(eff, 0, "conflicting candidate mappings (static set)")
    rs_s = eco.rng_run(seed0, 99 + 1000 * len(lineages)); C = eco.C
    sched = []
    for j, n in enumerate(lineages):
        sd = R["lineages"][n]["seed"]; g = mdb.frailty(sd, R.get("frailty_k"))
        sc = eco.shed_counts(sd, R["months"], P["shed_rate"] * g * R["shed_mult"])
        if dmul != 1.0 and not (start <= 1 and stop > R["months"]):   # timing window: detach multiplier only in months [start, stop)
            sc2 = eco.shed_counts(sd, R["months"], P["shed_rate"] * g * shed0 * dmul)
            sc = [sc2[t] if start <= t + 1 < stop else sc[t] for t in range(R["months"])]
        sched.append(sc)
    frail = [mdb.frailty(R["lineages"][n]["seed"], R.get("frailty_k")) for n in lineages]
    census = np.zeros(eco.NS, dtype=np.int64)
    for m in range(1, R["months"] + 1):
        t = m - 1; T.flow[:] = 0; T.flow_new = 0
        for j in range(len(lineages)):
            nn = sched[j][t]
            if nn: T.add_cells(j, np.array([m * 4096 + q for q in range(nn)], dtype=np.uint64), m)
        T.shocks(m, rs_s)
        T.wall_update(m)
        n_new = T.flow_new; T.flow_new = 0
        idx = np.nonzero(np.isin(T.a["st"], (CIRC, DORM, SPONGE, OVERT)))[0]
        ctx = T.snapshot(m); Ds = [T.decide(idx, ctx)]
        lo, arr, colo, dev, nclr, ncol, nexit = T.apply(Ds, m)
        n_new += T.flow_new
        T.fields(m, lo, ctx); T.shade(m)
        rf0 = T.recon_fail
        census = T.reconcile(m, census, n_new)
        if T.recon_fail > rf0:
            T._torch({"circ_clear_p": T.R["circ_clear_p"], "dorm_clear_p": T.R["dorm_clear_p"], "col_accept": T.R["col_accept"]}, m, "reconciliation mismatch")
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
    res = eco.summarize(T, lineages, frail, record)
    res["design"] = design; res["events"] = events; res["popups"] = T.popup_log; res["stellar"] = T.stellar
    res["wall"] = dict(torch_calls=T.torch_calls, torch_corr_wall=T.torch_corr_w, torch_corr_shock=T.torch_corr - ncorr, torch_corr_build=ncorr,
                       n_conflict=sum(e["kind"] == "conflict" for e in events), n_fixsyntax=sum(e["kind"] == "fixSyntax" for e in events),
                       n_popups=len(T.popup_log), chan_mean=T.chan_log.mean(0), chan_sd=T.chan_log.std(0))
    if record: res["chan_log"] = T.chan_log
    return res
