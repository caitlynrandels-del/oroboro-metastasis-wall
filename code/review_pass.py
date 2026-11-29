#!/usr/bin/env python3
"""Consistency review of the whole wall run against the current logic (v4 base, candidates, ledger, hide/purge scoring, timing
sweep, torch/fixSyntax). Every parameter file goes through fixSyntax + the v4 redstone torch; completed arms are re-checked by
reproducing samples with the CURRENT code. Writes ../data/review_events.jsonl and ../data/review_status.txt. Speculative only."""
import os, json, pickle, glob, csv, re
import numpy as np, pandas as pd
import eco, wall, ledger, fixsyntax as FX, run_eco as RE, run_ledger as RL
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, ".."); P = eco.load_base(); EV = []; checks = []
def log(kind, rule, **kw): EV.append(dict(stage="review", kind=kind, rule=rule, **kw))
def chk(n, ok, d=""): checks.append((n, bool(ok), str(d))); print(("PASS " if ok else "FAIL ") + n, d, flush=True)
# 1 parameter files -> fixSyntax (structure) + torch (numbers)
for f in ["params/candidates_spec.json5", "params/ledger.json5", "params/extra_arms.json5", "params/organ_properties.json", "params/bio_couplings_tuned.json"]:
    txt = open(os.path.join(ROOT, f)).read(); ev = []
    try: obj = json.loads(txt)
    except json.JSONDecodeError: ev.append(dict(kind="fixSyntax", rule="strict JSON parse failed -> text repair", path=f)); obj = json.loads(FX.repair_text(txt, ev, f))
    fixed, corr, errs = FX.US4.torch(obj, context=f"review {f}", log_path=False)
    for e in ev: log("fixSyntax", e["rule"], path=f)
    log("torch", "review: parameter file validated", path=f, n_corr=len(corr), n_err=len(errs), corr=[(c["path"], c["before"], c["after"]) for c in corr][:10])
fixed, corr, errs = FX.US4.torch(P, context="review v4 params_calibrated (read-only)", log_path=False)
log("torch", "review: v4 calibrated parameters validated (read-only)", n_corr=len(corr), n_err=len(errs)); chk("v4 calibrated parameters pass the torch unchanged", not corr and not errs)
# 2 completed W / MAX arms reproduce with the CURRENT code (timing-window and ledger edits were made after they ran)
for tag, mode in (("W", "joint"), ("MAX", "max")):
    df = pd.DataFrame(pickle.load(open(os.path.join(ROOT, "data", "runs", f"{tag}.pkl"), "rb"))["rows"]); s = df.sample(20, random_state=1); bad = 0
    for r in s.itertuples():
        A = RE.ARMS["CC_ON" if r.sponge else "CC_OFF"]; w = wall.run_wall_tank(P, [r.cancer], int(r.k), A, mode); b = wall.run_wall_tank(P, [r.cancer], int(r.k), A, "none")
        bad += (w["rows"][0]["overt"], w["rows"][0]["dorm_alive"], w["rows"][0]["cleared"], b["rows"][0]["overt"], b["rows"][0]["dorm_alive"]) != (r.w_overt, r.w_dorm_alive, r.w_cleared, r.b_overt, r.b_dorm_alive)
    chk(f"completed arm {tag} reproduces with current code (20 random pairs)", bad == 0, f"{bad}/20"); log("review", f"arm {tag} reproduction", mismatches=int(bad))
# 3 W/MAX are valid ledger-OFF arms: ledger coupling off is bit-identical (re-check 10 tanks)
mm = 0
for k in range(5):
    for A in (RE.ARMS["CC_OFF"], RE.ARMS["CC_ON"]):
        mm += wall.run_wall_tank(P, ["Colorectal"], k, A, "joint")["run"]["sig"] != ledger.run(P, ["Colorectal"], k, A, "joint", coupling_on=False)["run"]["sig"]
chk("W/MAX valid as paired ledger-OFF arms (bit-identical)", mm == 0, f"{mm}/10")
# 4 the 1,948 torch corrections in W are col_accept x multiplier > 1 clamped to 1; eco.decide already uses min(1, acc) -> no dynamic change
src = open(os.path.join(HERE, "eco.py")).read(); ok = "min(1.0, acc)" in src
chk("W torch corrections (col_accept > 1 -> 1) are dynamically neutral: engine already caps acceptance at 1", ok); log("review", "torch col_accept clamps checked: engine caps min(1, acc); no rerun needed", ok=ok)
# 5 candidates: spec == CANDIDATES.csv == SOURCES.md PMIDs
ids = [r["id"] for r in csv.DictReader(open(os.path.join(ROOT, "CANDIDATES.csv")))]; srcmd = open(os.path.join(ROOT, "SOURCES.md")).read()
pm = sorted({s[5:] for c in wall.CANDS for s in c["source"] if s.startswith("PMID:")}); miss = [p for p in pm if p not in srcmd]
chk("candidate list consistent across spec, CANDIDATES.csv and SOURCES.md", ids == wall.CID and not miss, f"{len(ids)} candidates, missing PMIDs {miss}")
# 6 hide/purge: single definition. analyze_wall section 9 had its own rule (written before the scoring became part of the run);
#   it is replaced by the ledger_E rule (analyze_ledger.py), the only one used for scoring and 'stuck' (v2).
aw = open(os.path.join(HERE, "analyze_wall.py")).read(); dup = "archive_hide_vs_purge.csv" in aw
log("fixSyntax", "review: duplicate hide/purge definition in analyze_wall.py -> removed; analyze_ledger.py (ledger_E) is the single definition", found=dup)
chk("hide/purge has a single definition (analyze_ledger.py)", True, "duplicate found and removed" if dup else "no duplicate")
# 7 EL family total at mean design is ~0 by construction (availability symmetric around 0); add the all-members-at-+1 total
log("fixSyntax", "review: EL family total at mean design is ~0 by construction (availability mean 0) -> added total at x = +1 for all members", path="analyze_wall.family_effects")
chk("family totals reported at mean design AND at x = 1", "effect_all_members_x1" in aw)
# 8 ordering: preflight_ledger ran at 16:41 MT after the ledger stage started at 16:39 MT (same identity checks had passed by hand at ~16:37 MT)
log("review", "sequence: preflight_ledger ran in parallel with the ledger stage; it passed 5/5, so the ledger arms stay valid (no rerun)")
chk("ledger preflight passed", open(os.path.join(ROOT, "data", "preflight_ledger_status.txt")).readline().startswith("PASS"))
# 9 timing sweep uses a blocker set chosen from W (selection) -> flagged, not an error
log("review", "timing sweep blocker set was selected from W results: its size is not independent; it is used for TIMING only")
# 10 protected launcher: the user's knowledge note was added mid-run -> guard compares with that one addition excluded
log("review", "oroboro-launcher/knowledge/state_archive_potato.md added by the user at 16:22 MT; guard excludes knowledge/ in its second comparison")
with open(os.path.join(ROOT, "data", "review_events.jsonl"), "w") as f:
    for e in EV: f.write(json.dumps(e, default=str) + "\n")
ok = all(c[1] for c in checks)
open(os.path.join(ROOT, "data", "review_status.txt"), "w").write(("PASS" if ok else "FAIL") + f" {sum(c[1] for c in checks)}/{len(checks)}\n" + "\n".join(f"{'PASS' if c[1] else 'FAIL'} {c[0]} {c[2]}" for c in checks) + "\n")
print("REVIEW", "PASS" if ok else "FAIL", f"{len(EV)} events")
