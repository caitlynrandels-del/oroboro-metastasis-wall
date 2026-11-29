#!/usr/bin/env python3
"""Niche state-history ledger on top of the wall tank (background framing: launcher/knowledge/state_archive_potato.md).
Speculative modeling only; no clinical claims.

Each voxel niche (24^3 grid, inside an organ) keeps a ledger:
  arrivals_v  - number of cells that have arrested (settled) there, and arrival conditions sig_mem_v = sum of the organ's
                signal level s in [0,1) at each earlier arrival;
  enc_v       - prior sub-threshold encounters: failed colonisation attempts and dormant cells cleared/recycled in the voxel;
  rep_v       - repair/heat history: inflammation shocks to the organ (amp/4 per shock, every voxel of the organ) and, with the
                sponge on, w_heat x the organ-rim heat each month.
Ledger score L_v = w_enc*enc + w_rep*rep + w_arr*sig_mem;  h_v = L_v / (L_v + H0).
COUPLING (ASSUMED, modest): a dormant cell attempting colonisation in voxel v faces threshold - k_L * h_v (k_L = 0.03, the size of
the existing signal coupling k_col). The ledger is always RECORDED; coupling_on=False sets k_L = 0, so the ledger-off tank is
bit-identical to the wall tank (preflight). A 'second arrival' = a cell arresting in a voxel that already has arrivals_v > 0.
Implementation note: eco.Tank.decide adds crowd_k * _crowd(...) to the colonisation threshold and calls _crowd only there, so the
ledger shift enters through an override of _crowd (shift / crowd_k is added; crowd_k > 0 always). Documented in MAPPING.md.
"""
import os, math, json
import numpy as np
import eco, wall, fixsyntax as FX
from eco import G, VOX, NO, OVERT, DORM
HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER_EVENTS = []
def load_ledger_params():
    ev = []; txt = open(os.path.join(HERE, "..", "params", "ledger.json5")).read()
    try: d = json.loads(txt)
    except json.JSONDecodeError: ev.append(dict(kind="fixSyntax", rule="strict JSON parse failed -> text repair", path="ledger.json5")); d = json.loads(FX.repair_text(txt, ev, "ledger.json5"))
    out = {}
    for k, dflt in (("k_L", 0.03), ("H0", 1.0), ("w_encounter", 1.0), ("w_repair", 0.5), ("w_arrival", 1.0), ("heat_gain", 0.05)):
        v = d.get(k, dflt)
        if isinstance(v, str):
            try: v = float(v); ev.append(dict(kind="fixSyntax", rule="numeric string -> number", path=k))
            except ValueError: ev.append(dict(kind="fixSyntax", rule="invalid -> labelled default", path=k, before=v, after=dflt)); v = dflt
        if not (isinstance(v, (int, float)) and math.isfinite(v) and v >= 0): ev.append(dict(kind="fixSyntax", rule="invalid/negative -> labelled default", path=k, before=str(v), after=dflt)); v = dflt
        out[k] = float(v)
    fixed, corr, errs = FX.US4.torch(dict(restore_bonus=out["k_L"]), context="ledger k_L validation", log_path=False)   # k_L is a probability-scale threshold shift
    if corr: ev.append(dict(kind="torch", rule="ledger k_L clamped", n_corr=len(corr))); out["k_L"] = fixed["restore_bonus"]
    LEDGER_EVENTS.extend(ev); return out
LP = load_ledger_params()

class LedgerTank(wall.WallTank):
    def __init__(self, R, lineages, k, coupling_on=True):
        super().__init__(R, lineages, k)
        self.kL = LP["k_L"] if coupling_on else 0.0
        self.enc = np.zeros((G, G, G)); self.rep = np.zeros((G, G, G)); self.sigmem = np.zeros((G, G, G)); self.arrv = np.zeros((G, G, G))
        self.arr_class = {}; self.arr_L = {}; self.colonized = set(); self.second_first_month = {}; self._sig = np.zeros(NO)
        # torch on the edited threshold (parameter edit by this framing): effective thresholds must stay in [0, 1]
        fixed, corr, errs = wall.US4.torch(dict(col_threshold_pref=R["col_threshold_pref"] - self.kL, col_threshold_other=R["col_threshold_other"] - self.kL), context="ledger threshold edit", log_path=False)
        self.ledger_torch_corr = len(corr)
    def _vox(self, pos): return tuple(np.clip((np.asarray(pos) * G).astype(int), 0, G - 1).T)
    def score(self, v):
        L = LP["w_encounter"] * self.enc[v] + LP["w_repair"] * self.rep[v] + LP["w_arrival"] * self.sigmem[v]; return L / (L + LP["H0"])
    def snapshot(self, m):
        ctx = super().snapshot(m); self._sig = ctx["sig"]; return ctx
    def _crowd(self, idx, ctx):
        base = super()._crowd(idx, ctx)
        if self.kL == 0.0 or len(idx) == 0: return base
        h = self.score(self._vox(self.a["pos"][idx])); ck = self.eco["crowd_k"]
        return base - self.kL * h / ck if ck > 0 else base
    def shocks(self, m, rs):
        out = super().shocks(m, rs)
        for e in out:
            if e["type"] == "inflammation": self.rep[VOX[eco.OI[e["target"]]]] += e["mag"] / 4.0
        if self.heat_T is not None:
            for o in range(NO): self.rep[VOX[o]] += LP["heat_gain"] * max(0.0, float(self.heat_T[1 + o]))
        return out
    def apply(self, Ds, m):
        r = super().apply(Ds, m); a = self.a
        for D in Ds:
            ix = D["idx"]
            for kind, q, info in D["ev"]:
                i = ix[q]
                if kind == "arrest":
                    v = self._vox(a["pos"][i]); cid = int(a["id"][i])
                    self.arr_class[cid] = "second" if self.arrv[v] > 0 else "first"; self.arr_L[cid] = float(self.score(v))
                    self.arrv[v] += 1; self.sigmem[v] += float(self._sig[info])
                elif kind in ("fail",) or (kind == "clear" and info == "dorm") or (kind == "recycle" and info >= 0):
                    self.enc[self._vox(a["pos"][i])] += 1
                elif kind == "colonize": self.colonized.add(int(a["id"][i]))
        return r
    def ledger_stats(self):
        cl = self.arr_class; n1 = [c for c, k in cl.items() if k == "first"]; n2 = [c for c, k in cl.items() if k == "second"]
        e1 = sum(c in self.colonized for c in n1); e2 = sum(c in self.colonized for c in n2)
        st = self.a["st"]; ids = self.a["id"].astype(np.int64); dm = st == DORM; v_hist = 0
        if dm.any():
            vv = self._vox(self.a["pos"][dm]); v_hist = int((self.score(vv) > 0).sum())
        hi = [c for c in n2 if self.arr_L[c] >= 0.5]; lo = [c for c in n2 if self.arr_L[c] < 0.5]
        return dict(arr_first=len(n1), arr_second=len(n2), est_first=e1, est_second=e2, arr_second_hiL=len(hi), est_second_hiL=sum(c in self.colonized for c in hi),
                    arr_second_loL=len(lo), est_second_loL=sum(c in self.colonized for c in lo), archive_voxels=int((self.arrv > 0).sum()),
                    enc_total=float(self.enc.sum()), rep_total=float(self.rep.sum()), dormant_in_history_voxels=v_hist, dormant_total=int(dm.sum()), ledger_torch_corr=self.ledger_torch_corr)

def run(P, lineages, k, arm, design_mode="none", coupling_on=True, **kw):
    T_holder = {}
    class _T(LedgerTank):
        def __init__(self, R, lin, kk): super().__init__(R, lin, kk, coupling_on=coupling_on); T_holder["T"] = self
    r = wall.run_wall_tank(P, lineages, k, arm, design_mode, tank_cls=_T, **kw)
    r["ledger"] = T_holder["T"].ledger_stats(); return r
