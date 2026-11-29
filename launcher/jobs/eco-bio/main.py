#!/usr/bin/env python3
"""oro job: bio-grounded 3D ecosystem metastasis testbed. Run with:  launcher/oro python launcher/jobs/eco-bio
(`oro python` finds this main.py, cds here and runs it with python3; see LAUNCHER_NOTE.md).
Stages (select with ORO_STAGES=comma list; default = all except zip): tune, preflight, runs, analyze, charts, cilia, shading, guard, zip.
Each stage is a python3 subprocess in ../../../code; output is appended to ../../logs/eco-bio_<stage>.log with MT timestamps.
Speculative modeling only; no clinical claims."""
import os, sys, subprocess, time, json, hashlib, glob, datetime, platform, zipfile
from zoneinfo import ZoneInfo
JOB = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(JOB, "..", "..", "..")); CODE = os.path.join(ROOT, "code")
LOGS = os.path.join(ROOT, "launcher", "logs"); os.makedirs(LOGS, exist_ok=True); MT = ZoneInfo("America/Denver")
def now(): return datetime.datetime.now(MT).strftime("%Y-%m-%d %H:%M:%S %Z")
MAN = os.path.join(LOGS, "eco-bio_manifest.json"); man = json.load(open(MAN)) if os.path.exists(MAN) else dict(stages=[])
def ancestry(n=5):
    out = []; pid = os.getppid()
    for _ in range(n):
        try:
            cmd = open(f"/proc/{pid}/cmdline", "rb").read().replace(b"\0", b" ").decode().strip(); out.append(dict(pid=pid, cmd=cmd[:200]))
            pid = int(open(f"/proc/{pid}/stat").read().split(")")[1].split()[1])
        except Exception: break
    return out
def say(msg): print(f"[oro-job eco-bio {now()}] {msg}", flush=True)
def run(stage, args):
    lf = os.path.join(LOGS, f"eco-bio_{stage}.log"); t0 = time.time(); say(f"stage {stage}: python3 {' '.join(args)}")
    with open(lf, "a") as f:
        f.write(f"\n===== {now()} python3 {' '.join(args)} (cwd {CODE})\n"); f.flush()
        p = subprocess.Popen(["python3", "-u"] + args, cwd=CODE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in p.stdout:
            f.write(line); f.flush()
            if any(t in line for t in ("DONE", "PREFLIGHT", "[tune]", "Error", "Traceback", "FAIL", "written", "unchanged")): print("    " + line.rstrip(), flush=True)
        rc = p.wait()
    rec = dict(stage=stage, cmd=args, rc=rc, start_mt=None, seconds=round(time.time() - t0), end_mt=now(), log=os.path.relpath(lf, ROOT)); man["stages"].append(rec)
    json.dump(man, open(MAN, "w"), indent=1)
    if rc != 0: say(f"stage {stage} FAILED rc={rc}; see {lf}"); sys.exit(rc)
    say(f"stage {stage} ok ({rec['seconds']} s)")
def dirhash(d):
    H = hashlib.sha256()
    for f in sorted(glob.glob(d + "/**/*", recursive=True)):
        if os.path.isfile(f) and "/data/runs/" not in f and "__pycache__" not in f: H.update(f.encode()); H.update(open(f, "rb").read())
    return H.hexdigest()
def guard():
    before = json.load(open(os.path.join(ROOT, "data", "protected_dirs_hash_before.json"))); after = {d: dirhash("/workspace/" + d) for d in before}
    ok = all(before[d] == after[d] for d in before); json.dump(dict(before=before, after=after, unchanged=ok, checked_mt=now()), open(os.path.join(ROOT, "data", "protected_dirs_check.json"), "w"), indent=1)
    say(f"protected dirs (v3, v4, schematic ecosystem, original launcher) unchanged={ok}");
    if not ok: sys.exit(3)
def make_zip():
    out = "/workspace/oroboro-metastasis-ecosystem-bio-results.zip"; n = 0
    with zipfile.ZipFile(out + ".tmp", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(glob.glob(ROOT + "/**/*", recursive=True)):
            r = os.path.relpath(f, ROOT)
            if os.path.isdir(f) or "__pycache__" in r or r.startswith("data/runs/") or r.endswith(".pdf") or r.endswith(".html") and r.startswith("sources/"): continue
            if r.startswith("data/analysis/_stage1.pkl"): continue
            if r in ("data/eco_sampled_params_all_arms.csv.gz", "data/eco_tanks_all_arms.csv.gz"): continue   # size cap: kept on the box, listed in README_PLAIN.md
            z.write(f, "oroboro-metastasis-ecosystem-bio/" + r); n += 1
    os.replace(out + ".tmp", out); mb = os.path.getsize(out) / 1e6; say(f"zip written {out} files={n} size={mb:.1f} MB")
    if mb >= 20: say("zip >= 20 MB"); sys.exit(4)
if __name__ == "__main__":
    st = os.environ.get("ORO_STAGES", "tune,preflight,runs,analyze,charts,cilia,shading,guard").split(",")
    man.setdefault("invocations", []).append(dict(start_mt=now(), stages=st, argv=sys.argv, cwd=os.getcwd(), python=sys.version.split()[0], platform=platform.platform(),
                                                  launched_by=os.environ.get("ORO_LAUNCHED", "unknown"), parent_processes=ancestry()))
    json.dump(man, open(MAN, "w"), indent=1)
    say(f"start; root={ROOT}; stages={st}; cwd={os.getcwd()}")
    if "tune" in st: run("tune", ["tune_bio.py"])
    if "preflight" in st:
        run("preflight", ["preflight.py"])
        s = open(os.path.join(ROOT, "data", "preflight_status.txt")).readline()
        if "PASS" not in s: say("preflight did not pass; stopping"); sys.exit(2)
    if "runs" in st: run("runs", ["run_eco.py"])
    if "analyze" in st:
        run("analyze1", ["analyze_eco.py"]); run("analyze2", ["analyze_eco2.py"]); run("compare", ["compare_bio.py"])
    if "charts" in st:
        run("midi", ["midi_encode.py"]); run("charts", ["charts_eco.py"]); run("charts_bio", ["charts_bio.py"]); run("viewer", ["make_viewer.py"]); run("export", ["export_compact.py"])
    if "cilia" in st:
        run("analyze_cilia", ["analyze_cilia.py"]); run("midi_cilia", ["midi_cilia.py"])
    if "shading" in st:
        run("analyze_shading", ["analyze_shading.py"])
    if "guard" in st: guard()
    if "zip" in st: make_zip()
    say("job finished")
