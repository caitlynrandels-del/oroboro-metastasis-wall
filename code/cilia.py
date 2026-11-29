#!/usr/bin/env python3
"""OROBORO CONSTRUCT, loosely grounded: a ciliated lining ('carpet') with 'strings' (connections). Speculative; no clinical claims.

The carpet: every organ is lined by a row of NH hair-like projections (phase oscillators).
  * MOTILE carpets beat with a sourced frequency and form metachronal waves (neighbours phase-shifted by alpha along the effective
    stroke): lung airway cilia 14.2 +/- 1.3 Hz trachea / 10.3 +/- 1.0 Hz subsegmental (Rutland 1982), 10-20 Hz basal range
    (Bustamante-Marin & Ostrowski 2017; cephalad direction: Tilley 2015); brain ependymal cilia 36.4 Hz at 37 C (rat, O'Callaghan 2012) / 34.2 +/- 9.0 Hz
    (mouse, Scopulovic 2022) -> RODENT PROXY. Direction: lung effective stroke cephalad (mucus out = clearance), ependyma along the
    ventricle wall (CSF flow).
  * SENSORY carpets (liver cholangiocyte, bone osteocyte primary cilia: Spasic & Jacobs 2017; most cells carry a non-motile primary
    cilium that senses fluid shear: Nauli 2013) do not beat (natural frequency 0); they bend with flow, i.e. they are only driven
    through strings plus noise.
The strings (connections):
  * hair-to-hair: nearest-neighbour coupling K_hh with phase lag alpha (motile) -> coordinates the wave (grounding: actin bridges
    between neighbouring basal bodies propagate the metachronal wave, Bustamante-Marin & Ostrowski 2017);
  * organ-to-organ tethers: each organ's mean phase is coupled (K_oo) to its 2 nearest organs in the 3D tank;
  * hair-to-cell: adhesion that holds arriving cells (arrival weight x (1 + c_hold * A_o)); A_o = 1 - wave order for motile carpets
    (a disordered carpet holds, a coordinated one sweeps) and = sensory coherence for sensory carpets.
Effects (all strengths are ASSUMPTIONS, not tuned): sweep (motile): a cell landing in organ o is cleared with
p_sweep_o = c_sweep * coverage_o * R_wave_o * (f_o / f_ref_o); sense (sensory): wake hazard x (1 + c_sense * S_o), S_o = coherence x
blood-flow share (normalised). Inflammation shocks slow the target carpet (beat frequency x (1 - 0.3*amp/4)) and add phase noise; recovery
10%/month (loose grounding: CBF is modulated by inflammatory/environmental stimuli, Tilley 2015).
Time: each tank month integrates NSTEP steps of DT seconds of carpet time (phases persist month to month).
"""
import numpy as np, math
ORG = ["bone", "lung", "liver", "lymph", "brain", "skin", "peritoneum"]; NO = len(ORG)
NH = 24; DT = 0.002; NSTEP = 25
F0 = np.array([0.0, 14.2, 0.0, 0.0, 36.4, 0.0, 0.0])          # Hz (motile: lung, brain); sensory = 0
FSD = np.array([0.0, 1.3, 0.0, 0.0, 9.0, 0.0, 0.0])           # per-hair spread (Rutland 1982 SD; Scopulovic 2022 SD)
MOTILE = F0 > 0
COVER = np.array([1.0, 1.0, 1.0, 1.0, 0.2, 1.0, 1.0])         # ASSUMPTION: ependyma lines ventricles only (brain coverage 0.2)
CIL_DEFAULT = dict(K_hh=40.0, alpha=math.pi / 4, K_oo=4.0, noise=6.0, c_sweep=0.15, c_hold=0.30, c_sense=0.20)
LOCK_PLV = 0.9; LOCK_MONTHS = 12; WAVE_LOCK = 0.9

class Carpet:
    def __init__(self, par, seed, cen, upt_share):
        self.p = dict(par); self.rs = np.random.default_rng([int(seed), 777, 31])
        self.f = F0[:, None] + FSD[:, None] * self.rs.standard_normal((NO, NH))            # natural frequencies (Hz)
        self.th = self.rs.uniform(0, 2 * np.pi, (NO, NH)); self.fmult = np.ones(NO); self.extra_noise = np.zeros(NO)
        d = np.sqrt(((cen[:, None, :] - cen[None, :, :]) ** 2).sum(-1)); np.fill_diagonal(d, np.inf)
        E = set()
        for o in range(NO):
            for q in np.argsort(d[o])[:2]: E.add(tuple(sorted((o, int(q)))))
        self.edges = sorted(E); self.A = np.zeros((NO, NO))
        for a, b in self.edges: self.A[a, b] = self.A[b, a] = 1.0
        self.flow = upt_share / upt_share.max(); self.lag = np.where(MOTILE, self.p["alpha"], 0.0)[:, None]
        self.R = np.zeros(NO); self.r = np.zeros(NO); self.fhat = np.zeros(NO); self.plv = np.zeros(len(self.edges)); self.step_month()
    def inflame(self, o, amp):
        self.fmult[o] *= max(0.3, 1 - 0.3 * amp / 4.0); self.extra_noise[o] += 2.0 * amp
    def step_month(self):
        p = self.p; th = self.th; w = 2 * np.pi * self.f * self.fmult[:, None]; sq = math.sqrt(DT)
        acc_pl = np.zeros(len(self.edges), complex); acc_R = np.zeros(NO); acc_r = np.zeros(NO); th0 = th.copy()
        ea = np.array([a for a, b in self.edges]); eb = np.array([b for a, b in self.edges]); nz = (p["noise"] + self.extra_noise)[:, None]
        for _ in range(NSTEP):
            right = np.roll(th, -1, 1); left = np.roll(th, 1, 1)
            hh = np.sin(right - th - self.lag) + np.sin(left - th + self.lag); hh[:, -1] -= np.sin(right[:, -1] - th[:, -1] - self.lag[:, 0]); hh[:, 0] -= np.sin(left[:, 0] - th[:, 0] + self.lag[:, 0])
            z = np.exp(1j * th).mean(1); Phi = np.angle(z)
            oo = (self.A * np.sin(Phi[None, :] - Phi[:, None])).sum(1)
            th = th + DT * (w + p["K_hh"] * hh + p["K_oo"] * oo[:, None]) + sq * nz * self.rs.standard_normal(th.shape)
            acc_pl += np.exp(1j * (Phi[ea] - Phi[eb])); acc_r += np.abs(z)
            acc_R += np.abs(np.exp(1j * (th[:, 1:] - th[:, :-1] + self.lag)).mean(1))
        self.fhat = (th - th0).mean(1) / (2 * np.pi * NSTEP * DT); self.th = np.mod(th, 2 * np.pi)
        self.R = acc_R / NSTEP; self.r = acc_r / NSTEP; self.plv = np.abs(acc_pl) / NSTEP
        self.fmult = self.fmult + 0.1 * (1 - self.fmult); self.extra_noise *= 0.9
    def effects(self):
        p = self.p; fref = np.where(MOTILE, F0, 1.0)
        sweep = np.where(MOTILE, np.clip(p["c_sweep"] * COVER * self.R * np.maximum(self.fhat, 0) / fref, 0, 0.95), 0.0)
        coh = np.where(MOTILE, 1 - self.R, self.r); hold = 1 + p["c_hold"] * coh
        S = np.where(MOTILE, 0.0, self.r * self.flow); sense = np.maximum(0.05, 1 + p["c_sense"] * S)
        return dict(sweep=sweep, hold=hold, sense=sense)
