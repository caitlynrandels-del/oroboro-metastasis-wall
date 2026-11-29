# ITERATION_LOG: bio-grounded ecosystem (2026-11-28; times in MT)

1. **Setup.**
   - Copied the schematic ecosystem code into `code/` and the launcher into `launcher/`.
   - Recorded hashes of the protected directories (v3, v4, the schematic ecosystem, the original launcher) in `data/protected_dirs_hash_before.json`.
2. **Organ properties.** Collected and verified the sources (SOURCES.md; local copies in `sources/`). Bibliographic details I had first written from memory (page ranges, an author list) were removed or corrected against NCBI eutils/PMC metadata. Gaps are labelled PROXY, NONE or ASSUMPTION:
   - peritoneum mass and flow;
   - lymph and peritoneum pO2;
   - peritoneum ECM;
   - the ordinal immune score.
3. **Geometry.** Organ volumes were scaled by ICRP mass. On the 16³ grid some voxelised volumes were off by more than 25%, so I switched to a **24³ grid**. The signal diffusion sig_D is scaled by (24/16)² to keep physical diffusion. Preflight checks that the voxel volume is within 25% of the target and that organs do not overlap.
4. **Tuning attempt 1** (oro run1, 12:16). An LHS screen, then scipy Nelder–Mead. It stalled: the default initial simplex perturbs zero coordinates (b_o2 = 0) by 0.00025, so it explored nothing. **Aborted.** History archived as `data/tune/tune_history_attempt1_nm_small_simplex.csv`.
5. **Tuning attempt 2** (oro run2, started 12:41; tuning ended 13:23).
   - Search: a 24-point LHS, then a compass search (step 0.6→0.075, minimum improvement 0.15, at most 120 evaluations), 145 evaluations in total.
   - The 5 best points were rescored on a second training block. Their losses: block 1 = 8.9–9.2, **block 2 = 11.8–13.6**. Part of the block-1 improvement is seed-specific; the objective is noisy at n = 300.
   - Point chosen by the 2-block mean: f_lung 0.104, f_liver 0.193, e_sin 0.623, e_bbb 0.272, r_lymph 0.129, r_perit 0.375, b_o2 0.525, g_imm 0.901, a_perm 1.056.
   - Held-out loss: **10.98**, vs 14.63 for the initial guess.
6. **Steering at 12:44.** "Basically cilia, but also connections." Added `cilia.py`: hair carpets with sourced beat frequencies, metachronal waves, strings and tethers. Added the arms CC_OFF/ON, CCnw_OFF/ON, CCcut_OFF, CCnoT_OFF and DCC_OFF.
   - Unit checks: K_hh = 40 gives wave order R ≈ 0.75 (lung) and 0.36 (brain); cutting the strings gives ≈ 0.19. Measured frequencies are ≈ 13.1 Hz and 36.5 Hz.
   - Fixed a MIDI argument bug in `midi_cilia.py`.
   - Removed a "10–20 Hz" attribution to Tilley 2015 that I could not find in its text; that range is cited to Bustamante-Marin 2017 only.
7. **Steering at 1:05.** Cell shading. Added PROVISIONAL four-band shading, adapted from the epilepsy testbed.
   - Verified that outcomes are **bit-identical** to the pre-shading `eco.py` for A_OFF, C_ON, CC_ON and D_OFF, across sync, decomposed and async runs (2 seeds × 5 types each).
   - Shade reconciliation failures: 0.
   - Added preflight checks, binary/MIDI shade bits and tracks, and `analyze_shading.py`, smoke-tested on a small run in `/tmp`.
8. **Preflight failure in run2** (13:24). Two problems:
   - a source key in `organ_properties.json` (`CARREAU2011_T2_venous`) did not match SOURCES.md; corrected to `CARREAU2011_T2`, which does give venous blood 40 mmHg in Table 2;
   - `preflight.py` reused the variable name `D` (the data directory) inside a check.
   Both were fixed.
9. **oro run3** (13:43). Preflight PASS 34/34. Then runs → analyze → charts → cilia → shading → guard.
10. **run3 runs** (13:44–15:25). 34 arms, 6041 s, verify_bad 0 everywhere. analyze1, analyze2 and compare: ok. To save memory, `analyze_eco*.py` and `export_compact.py` were changed (while the runs were in progress, before those stages started) to drop the per-run shading arrays on load. No numeric change.
11. **Stage-order bug** (15:28). The charts stage failed: `charts_eco.py` needs `midi/encoding_summary.json`, which the midi stage, scheduled after charts, had not yet written. Fix: in `main.py`, midi now runs before charts. **run4** (15:36) went through `oro` with `ORO_STAGES=charts,cilia,shading,guard`. It reused the run3 pickles and re-ran no simulation arm. All ok; guard unchanged=True.
12. **Results caveats** found during the write-up:
    - a_perm = 0 fits the held-out data better than the tuned a_perm;
    - most locked tether edges connect f = 0 sensory carpets, and they lock even without tethers;
    - lung and peritoneum voxel-month totals exceed voxels × months by 72 and 3;
    - torch corrections are traced to param_jump shocks.
    All are reported in RESULTS_SUMMARY.md.
13. **Packaging.** Two large CSVs are kept off the zip (size cap). The zip was built through `oro` with `ORO_STAGES=zip`.
