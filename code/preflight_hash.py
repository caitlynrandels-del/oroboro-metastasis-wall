import os, glob, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); V4D = os.path.abspath(os.path.join(HERE, "..", "..", "oroboro-multidb-sim-v4"))
h = hashlib.sha256()
for f in sorted(glob.glob(os.path.join(V4D, "code", "*.py")) + [os.path.join(V4D, "params_calibrated.json")]): h.update(open(f, "rb").read())
before = open(os.path.join(HERE, "..", "data", "v4_code_hash_before.txt")).read().strip()
msg = f"v4 code+params hash before={before[:16]} after={h.hexdigest()[:16]} unchanged={before == h.hexdigest()}"
open(os.path.join(HERE, "..", "data", "v4_unchanged_check.txt"), "w").write(msg + "\n"); print(msg)
