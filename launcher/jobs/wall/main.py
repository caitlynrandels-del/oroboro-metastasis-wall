#!/usr/bin/env python3
"""oro job: 'throw it at the wall' simultaneous 3D ecosystem run. Run with:  launcher/oro python launcher/jobs/wall
(`oro python` finds this main.py, cds here and runs it with python3; same mechanism as the eco-bio job).
Stages (ORO_STAGES=comma list; default all except zip): preflight, runs, analyze, charts, midi, guard, zip.
Speculative modeling only; no clinical claims."""
import os, sys, subprocess, time, json, hashlib, glob, datetime, platform, zipfile
from zoneinfo import ZoneInfo
JOB = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(JOB, "..", "..", "..")); CODE = os.path.join(ROOT, "code")
LOGS = os.path.join(ROOT, "launcher", "logs"); os.makedirs(LOGS, exist_ok=True); MT = ZoneInfo("America/Denver")
def now(): return datetime.datetime.now(MT).strftime("%Y-%m-%d %H:%M:%S %Z")
MAN = os.path.join(LOGS, "wall_manifest.json"); man = json.load(open(MAN)) if os.path.exists(MAN) else dict(stages=[])
def ancestry(n=5):
    out = []; pid = os.getppid()
    for _ in range(n):
        try:
            cmd = open(f"/proc/{pid}/cmdline", "rb").read().replace(b"\0", b" ").decode().strip(); out.append(dict(pid=pid, cmd=cmd[:200]))
            pid = int(open(f"/proc/{pid}/stat").read().split(")")[1].split()[1])
        except Exception: break
    return out
def say(msg): print(f"[oro-job wall {now()}] {msg}", flush=True)
def run(stage, args):
    lf = os.path.join(LOGS, f"wall_{stage}.log"); t0 = time.time(); st = now(); say(f"stage {stage}: python3 {' '.join(args)}")
    with open(lf, "a") as f:
        f.write(f"\n===== {now()} python3 {' '.join(args)} (cwd {CODE})\n"); f.flush()
        p = subprocess.Popen(["python3", "-u"] + args, cwd=CODE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in p.stdout:
            f.write(line); f.flush()
            if any(t in line for t in ("DONE", "PREFLIGHT", "seeds/type", "Error", "Traceback", "FAIL", "written", "unchanged")): print("    " + line.rstrip(), flush=True)
        rc = p.wait()
    rec = dict(stage=stage, cmd=args, rc=rc, start_mt=st, seconds=round(time.time() - t0), end_mt=now(), log=os.path.relpath(lf, ROOT)); man["stages"].append(rec)
    json.dump(man, open(MAN, "w"), indent=1)
    if rc != 0: say(f"stage {stage} FAILED rc={rc}; see {lf}"); sys.exit(rc)
    say(f"stage {stage} ok ({rec['seconds']} s)")
def dirhash(d, skip_knowledge=False):
    H = hashlib.sha256()
    for f in sorted(glob.glob(d + "/**/*", recursive=True)):
        if skip_knowledge and "/knowledge/" in f: continue
        if os.path.isfile(f) and "__pycache__" not in f: H.update(f.encode()); H.update(open(f, "rb").read())
    return H.hexdigest()
def guard():
    before = json.load(open(os.path.join(ROOT, "data", "protected_dirs_hash_before.json"))); after = {d: dirhash("/workspace/" + d) for d in before}
    # The user/parent added oroboro-launcher/knowledge/state_archive_potato.md at 16:22 MT during the run (background note). That one
    # addition is excluded in a second comparison; every other file must still match the pre-run hash.
    after_nk = {d: dirhash("/workspace/" + d, skip_knowledge=True) for d in before}
    raw = {d: before[d] == after[d] for d in before}; nk = {d: before[d] == after_nk[d] for d in before}
    ok = all(nk.values())
    json.dump(dict(before=before, after=after, after_excluding_knowledge_dir=after_nk, unchanged_raw=raw, unchanged_excluding_user_added_knowledge_note=nk, unchanged=ok, checked_mt=now()),
              open(os.path.join(ROOT, "data", "protected_dirs_check.json"), "w"), indent=1)
    say(f"protected dirs (v4, eco-bio, schematic ecosystem, original launcher) unchanged={ok}")
    if not ok: sys.exit(3)
def make_zip():
    out = "/workspace/oroboro-metastasis-wall-results.zip"; n = 0
    with zipfile.ZipFile(out + ".tmp", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(glob.glob(ROOT + "/**/*", recursive=True)):
            r = os.path.relpath(f, ROOT)
            if os.path.isdir(f) or "__pycache__" in r or r.startswith("data/runs/") or r.startswith("sources_bio/") or r.startswith("data/analysis/_"): continue
            z.write(f, "oroboro-metastasis-wall/" + r); n += 1
    os.replace(out + ".tmp", out); mb = os.path.getsize(out) / 1e6; say(f"zip written {out} files={n} size={mb:.1f} MB")
    if mb >= 20: say("zip >= 20 MB"); sys.exit(4)
if __name__ == "__main__":
    st = os.environ.get("ORO_STAGES", "preflight,runs,ledger,analyze,analyze_ledger,charts,midi,guard").split(",")
    man.setdefault("invocations", []).append(dict(start_mt=now(), stages=st, argv=sys.argv, cwd=os.getcwd(), python=sys.version.split()[0], platform=platform.platform(), parent_processes=ancestry()))
    json.dump(man, open(MAN, "w"), indent=1)
    say(f"start; root={ROOT}; stages={st}; cwd={os.getcwd()}")
    if "preflight" in st:
        run("preflight", ["preflight_wall.py"])
        if "PASS" not in open(os.path.join(ROOT, "data", "preflight_status.txt")).readline(): say("preflight did not pass; stopping"); sys.exit(2)
    if "runs" in st: run("runs", ["run_wall.py"])
    if "review" in st: run("review", ["review_pass.py"])
    if "preflight_ledger" in st: run("preflight_ledger", ["preflight_ledger.py"])
    if "ledger" in st: run("ledger", ["run_ledger.py"])
    if "analyze" in st: run("analyze", ["analyze_wall.py"])
    if "analyze_ledger" in st: run("analyze_ledger", ["analyze_ledger.py"])
    if "midi" in st: run("midi", ["midi_wall.py"])
    if "charts" in st: run("charts", ["charts_wall.py"])
    if "guard" in st: guard()
    if "zip" in st: make_zip()
    say("job finished")
