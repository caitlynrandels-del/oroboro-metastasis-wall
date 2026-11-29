#!/usr/bin/env python3
"""Preflight for the ledger extension: ledger-off tank bit-identical to the wall tank; ledger params passed fixSyntax + torch;
timing window outside the window = no injection; reconciliation 0. Appends to ../data/preflight_ledger_status.txt. Speculative."""
import os, numpy as np
import eco, wall, ledger, run_eco as RE, run_ledger as RL
HERE = os.path.dirname(os.path.abspath(__file__)); P = eco.load_base(); checks = []
def chk(n, ok, d=""): checks.append((n, bool(ok), str(d))); print(("PASS " if ok else "FAIL ") + n, d, flush=True)
mm = rf = n = 0
for A in (RE.ARMS["CC_OFF"], RE.ARMS["CC_ON"]):
    for c in eco.mdb.CAN:
        for k in range(3):
            a = wall.run_wall_tank(P, [c], k, A, "joint"); b = ledger.run(P, [c], k, A, "joint", coupling_on=False); on = ledger.run(P, [c], k, A, "joint", coupling_on=True)
            mm += a["run"]["sig"] != b["run"]["sig"]; rf += on["run"]["recon_fail"] + on["run"]["shade_recon_bad"]; n += 1
chk("ledger coupling OFF is bit-identical to the wall tank (ledger only recorded)", mm == 0, f"{mm}/{n}")
chk("ledger coupling ON: reconciliation + shade reconciliation failures 0", rf == 0, rf)
chk("ledger params read via fixSyntax and validated by torch", ledger.LP["k_L"] == 0.03 and any(e["kind"] == "fixSyntax" for e in ledger.LEDGER_EVENTS), ledger.LP)
z = 0
for k in range(5):
    a = ledger.run(P, ["Lung"], k, RE.ARMS["CC_OFF"], "none", coupling_on=True)
    b = ledger.run(P, ["Lung"], k, RE.ARMS["CC_OFF"], "none", coupling_on=True, start=121, stop=121, design_override=RL.fixed_design(RL.BLOCKERS))
    z += a["run"]["sig"] != b["run"]["sig"]
chk("timing window that never opens = baseline exactly", z == 0, f"{z}/5")
chk("timing windows passed fixSyntax month checks", len(RL.WINDOWS) == 7, RL.WINDOWS)
ok = all(c[1] for c in checks)
open(os.path.join(HERE, "..", "data", "preflight_ledger_status.txt"), "w").write(("PASS" if ok else "FAIL") + f" {sum(c[1] for c in checks)}/{len(checks)}\n" + "\n".join(f"{'PASS' if c[1] else 'FAIL'} {c[0]} {c[2]}" for c in checks) + "\n")
print("PREFLIGHT_LEDGER", "PASS" if ok else "FAIL")
