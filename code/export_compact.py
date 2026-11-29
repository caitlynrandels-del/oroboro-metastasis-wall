import pickle, glob, os, pandas as pd, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "..", "data")
rows, runs, pars = [], [], []
for f in sorted(glob.glob(os.path.join(D, "runs", "*.pkl"))):
    a = pickle.load(open(f, "rb")); [r.pop(kk, None) for r in a["runs"] for kk in ("shade_tr", "shade_cm", "levy_band", "vox_band_cm", "shade_sig")]; rows += a["rows"]; runs += a["runs"]; pars += a["params"]
pd.DataFrame(rows).to_csv(os.path.join(D, "eco_rows_all_arms.csv.gz"), index=False, compression="gzip")
pd.DataFrame(runs).drop(columns=["sig", "shade_tr", "shade_cm", "levy_band", "vox_band_cm", "shade_sig"], errors="ignore").to_csv(os.path.join(D, "eco_tanks_all_arms.csv.gz"), index=False, compression="gzip")
pd.DataFrame(pars).to_csv(os.path.join(D, "eco_sampled_params_all_arms.csv.gz"), index=False, compression="gzip")
import preflight_hash
