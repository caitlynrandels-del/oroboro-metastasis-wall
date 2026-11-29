# LAUNCHER_NOTE: how this was run through the Oroboro launcher (`oro`), honestly

**What was used.** This was an unmodified copy of the launcher at `launcher/`: `oro`, `lib/gen_xcode.py`, `Makefile`, `PROCESS.md` and `README.md`. `launcher/ORIGINAL_SHA256.txt` holds the SHA-256 of each file, and the guard stage re-checks that the original launcher directory was not touched.

**How the job ran.** Every production stage ran as **`launcher/oro python launcher/jobs/eco-bio`**:
- `oro`'s Python path finds `main.py`, changes into that directory and runs `python3 main.py`.
- `main.py` then runs the stages as child processes: tune → preflight → runs → analyze → charts → cilia → shading → guard → zip. Each child's output is teed into `launcher/logs/eco-bio_<stage>.log` with Mountain Time stamps.

**Evidence.** Every invocation appends to `launcher/logs/eco-bio_manifest.json`: start time (MT), stages, Python version, platform and the **parent process chain**. That chain shows `bash launcher/oro python launcher/jobs/eco-bio` as the parent of each run. The console output of each `oro` invocation is in `launcher/logs/oro_console_run*.log`.

**Invocations (all 2026-11-28, MT):**

| Run | Started | Stages | Outcome | Console log |
|---|---|---|---|---|
| run1 | 12:16 | tune → … | **Aborted by me** during tuning. Nelder–Mead had stalled because scipy's default initial simplex is tiny for zero-valued coordinates; I switched the tuner to a compass search with a rescore (ITERATION_LOG.md). Nothing from run1 was used except the archived history `data/tune/tune_history_attempt1_nm_small_simplex.csv`. | `oro_console_run1.log` |
| run2 | 12:41 | tune → … | **Tune completed** (145 evaluations, 2520 s) and wrote `params/bio_couplings_tuned.json`. **Preflight then FAILED**, as designed: a source-key typo in `params/organ_properties.json` (`CARREAU2011_T2_venous` instead of `CARREAU2011_T2`) and a variable-name clash in `preflight.py`. The job stopped there, so no production runs came from run2. | `oro_console_run2.log` |
| run3 | 13:43 | preflight → runs → analyze → charts → … | Started after both fixes; it reuses run2's tuned couplings. Preflight PASS (34/34). **All 34 arms ran** (runs 15:25, 6041 s; verify_bad 0). analyze1, analyze2 and compare: ok. **The charts stage FAILED** (15:28): `charts_eco.py` reads `midi/encoding_summary.json`, but `main.py` ran the MIDI encoder *after* charts. This was a stage-order bug of mine. The job stopped there. | `oro_console_run3.log` |
| run4 | 15:36 | charts → cilia → shading → guard | I swapped the order in `main.py` so midi runs before charts. `oro` has no resume-from-stage option of its own; the job's `ORO_STAGES` variable selects stages, so run4 was again **`launcher/oro python launcher/jobs/eco-bio`** with `ORO_STAGES=charts,cilia,shading,guard`. It reused run3's pickles; **no simulation arm was re-run**. All stages ok; guard: protected directories unchanged. | `oro_console_run4.log` |
| run5 | — | zip | Packaging, through `oro` with `ORO_STAGES=zip`. | see the manifest |

**Code that was loaded mid-run.** The carpet and shading code was written while run2 was tuning. Run2's tuner workers had already loaded the earlier `eco.py`. This does not change any tuning result:
- the tuning arm, C_OFF, has no carpet, and the carpet code leaves non-carpet arms bit-identical (preflight check);
- shading is purely observational, and outcomes were bit-identical with and without it (ITERATION_LOG.md).

Every production stage (preflight onward) ran in fresh processes with the final code.

**What ran outside the launcher.** Development smoke tests ran directly with `python3` and are not part of the results: unit checks of `bio.py`, `cilia.py` and the shading code; small test runs in `/tmp`; a MIDI test. No number in RESULTS_SUMMARY.md comes from them.

**What the launcher could NOT do here.** The box is Linux. Captured in `launcher/logs/oro_doctor.log`, `oro doctor` reports:
- python3: OK;
- xcodebuild, visionOS SDK, visionOS runtime and xcodegen: SKIP ("not macOS — cannot run");
- "A compiled .app cannot be produced on Linux."

So `oro vision` (a Swift/visionOS build in a Vision Pro simulator) was **not** run, and no .app was built. The "3D environment" is:
1. the simulation itself: a 24×24×24 voxel tank holding seven mass-scaled organ ellipsoids, a circulation compartment and the cilia carpets;
2. a 3D viewer, `viewer/index.html` (plain JavaScript, no dependencies), served with `launcher/oro serve viewer` (see below).

**`oro serve` check** (14:42 MT by the job clock). I ran `launcher/oro serve --port 8765 viewer` under a 20 s timeout. It printed "==> HTML app … using existing viewer/index.html … serving", and `curl http://127.0.0.1:8765/index.html` returned HTTP 200 (79,772 bytes). Log: `launcher/logs/oro_serve_check.log`. To view it yourself, run `launcher/oro serve viewer` and open the printed URL.

**Edits made while run3 was in progress.**
- `analyze_eco.py`, `analyze_eco2.py` and `export_compact.py` were changed to drop the per-run shading arrays on load, to save memory. This changes no number; those arrays are analysed by `analyze_shading.py`.
- The zip stage now leaves out two large CSVs to keep the zip under 20 MB: `data/eco_sampled_params_all_arms.csv.gz` (39 MB) and `data/eco_tanks_all_arms.csv.gz` (16 MB). Both remain on the box.

**Box pauses.** The box's VM was paused and resumed several times (`dmesg` shows "virtual machine fork"). The run continued after each pause; that is why wall-clock stage times are longer than the CPU work.
