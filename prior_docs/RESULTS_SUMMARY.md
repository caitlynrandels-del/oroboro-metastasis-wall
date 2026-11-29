# RESULTS_SUMMARY: bio-grounded 3D metastasis ecosystem, run through `oro` (2026-11-28, MT)

> **Speculative architecture-testbed modelling. No clinical claims.**
>
> - Brackets are 95% CIs: Wilson intervals for proportions, paired bootstrap or paired-difference intervals for deltas, and the bootstrap range for losses, as in the schematic ecosystem.
> - Every bio arm uses the same seeds as the matching schematic arm, so the comparisons are paired.
> - Source tables are in `data/analysis/`.

## 1. Run facts
- **Arms.** 34 arms; tanks per arm range from 1,600 to 10,000, chosen by adaptive stop (target half-width 0.01, cap 3,000 seeds per type).
- **Reconciliation.** `verify_bad` was 0 in every arm, and monthly reconciliation failures were 0 in every arm. In total 242,000 tanks and 29.04 M shade reconciliation checks ran, with 0 failures.
- **Preflight.** PASS 34/34 at run3 (13:44 MT).
- **Guard.** At 15:37 MT, all four protected directories (v3, v4, schematic ecosystem, original launcher) had unchanged hashes.
- **Torch corrections.** The redstone torch clamped a value in about 2.6–3.0% of runs (C_OFF: 271 of 10,000) and rejected none. Corrections occur only in arms that include `param_jump` shocks (C*, CC*, D*, S_param_jump), so they come from shock-driven parameter jumps. Every other arm has 0.

## 2. Retune (tuning arm C_OFF; loss = v4 fit terms without circ_loss)

| | Loss |
|---|---|
| Initial guess, held-out (seeds 200000–200999) | 14.63 |
| **Tuned, held-out** | **10.98** |
| Tuned, training block 1 (100000–100299) | 8.91 |
| Tuned, training block 2 (300000–300299) | 11.82 |
| Physiology-only diagnostic (a_perm = 0), held-out | **9.59** |

**Tuned couplings:** f_lung 0.104, f_liver 0.193, e_sin 0.62, e_bbb 0.27, r_lymph 0.13, r_perit 0.37, b_o2 0.52, g_imm 0.90, a_perm 1.06.

**Honest reading:**
- Tuning helped compared with the initial guess.
- The gap between the training blocks (8.9 vs 11.8) shows that the objective is noisy and that part of the gain is seed-specific.
- **Setting the free permissiveness exponent a_perm to 0 fitted the held-out data better than the tuned value.** The search did not find this, because a_perm sat on a flat, noisy ridge. The physiology-only mapping does at least as well as the fitted permissiveness term.

## 3. Fit vs v4 and vs the schematic ecosystem (`fit_bio_vs_schematic.csv`, chart 12)

| Arm | P(overt) schematic | P(overt) bio | Loss schematic | Loss bio | Mean involvement TVD (schem → bio) |
|---|---|---|---|---|---|
| v4 OFF (linear reference) | 0.172 [0.164–0.181] | — | 6.10 [4.53–8.13] | — | 0.047 |
| A_OFF (sim. update only) | 0.166 [0.158–0.175] | 0.165 [0.156–0.174] | 7.78 [6.44–10.07] | 9.63 [8.25–11.82] | 0.054 → 0.097 |
| C_OFF (full ecosystem) | 0.269 [0.260–0.277] | 0.268 [0.260–0.277] | 11.40 [9.57–13.77] | 12.93 [11.12–14.93] | 0.078 → 0.159 |
| C_ON | 0.158 [0.150–0.166] | 0.156 [0.149–0.163] | 15.03 [13.02–17.96] | 17.32 [14.72–20.27] | 0.086 → 0.179 |
| Cnw_OFF | 0.149 | 0.147 [0.139–0.155] | 8.18 [6.69–10.66] | 10.17 [8.41–12.93] | 0.090 → 0.173 |
| D_OFF (mixed tank) | 0.217 | 0.215 [0.206–0.223] | 8.51 [6.73–10.78] | **8.05 [6.70–10.10]** | 0.104 → 0.141 |

- **Bio grounding left the overall outcome rates essentially unchanged.** Paired bio − schematic ΔP(overt) lies between −0.004 and +0.000 in every arm; all CIs are within ±0.011 (`bio_vs_schematic_paired.csv`). In C_OFF the reservoir is slightly smaller (Δ −0.008 [−0.012, −0.005]) and elimination slightly higher (+0.008 [0.005, 0.011]).
- **Bio grounding moved where cells go, and on this loss the fit got somewhat worse.** The loss rose by about 1.5–2.3 in most arms; the CIs overlap. The involvement-share TVD roughly doubled. The exception is D_OFF, where bio is marginally better (8.05 vs 8.51; CIs overlap).
- No version beats v4's linear fit (6.10). That is unchanged from the schematic result.
- **Mechanism effects are reproduced almost exactly** (`effects_bio_vs_schematic.csv`). Examples:
  - mid-run shocks: +0.119 [0.111, 0.128] bio vs +0.120 schematic;
  - sponge ON−OFF in the ecosystem: −0.112 in both;
  - v4 → full ecosystem: +0.093 bio vs +0.095 schematic.
  So the architecture conclusions from the schematic run are robust to the bio grounding.

## 4. Held-out first-site shares (MSK-MET; never fitted; `first_site_heldout.csv`, chart 16)
Mean first-site TVD, lower is better:

| Arm | v4 | schematic | bio |
|---|---|---|---|
| OFF | 0.140 [0.120–0.176] | A_OFF 0.129 [0.110–0.165] | A_OFF 0.163 [0.139–0.198] |
| C_OFF | — | 0.143 [0.126–0.165] | 0.215 [0.193–0.239] |
| D_OFF | — | 0.123 [0.109–0.147] | 0.183 [0.161–0.210] |

- **Bio improves colorectal** (C_OFF TVD 0.254 → 0.150). This is portal drainage to the liver plus the transcoelomic route.
- **Bio worsens ER+ breast** (0.108 → 0.303) and **prostate** (0.145 → 0.321).
- Net: on the held-out first-site check the bio mapping is worse than both v4 and the schematic. Reported as is.

## 5. Patterns (bio run)
- **Clusters** (`spatial_clusters.csv`).
  - Cells cluster in the coupled arms: C_OFF has 47% of organ groups clustered (Clark–Evans median 0.81) and 89 DBSCAN clusters; A_OFF has 12% (CE 1.04).
  - D_OFF has 109 clusters, 33 of them containing more than one lineage.
- **Locked edges** (`locked_edges.csv`).
  - Frozen dormant pool: 5.3% of C_OFF runs; 12.6% in D_OFF.
  - Niche closed ≥ 12 months: 2.9% (C_OFF).
  - Sponge-locked store: 2.8% (C_ON).
  - Membrane closures: 0. Hard caps: 0.
- **Overlaps** (`stage2_key.json`).
  - In D_OFF, 28% of occupied organs host ≥ 2 lineages, and 29% of runs have ≥ 2 lineages overt.
  - v4 vs C_OFF: 0.95 overlap of the first-month distribution (KS p = 0.035) and 0.90 overlap of the overt-count distribution.
- **Residuals** (`residual_zscores.csv`). The worst terms are the same as before: multi-organ fraction (ge2) for prostate and ER+ breast (|z| ≈ 9). Trajectory regimes: k = 2 (silhouette 0.48).
- **Shocks** (`shock_effects.csv`).
  - Seed waves are the only shock with large effects, e.g. C_OFF active-cell DiD +1.55 [1.49, 1.61] and colonize +0.016 [0.014, 0.017].
  - Immune dips slightly *reduce* clearance events (clear DiD −0.007 [−0.009, −0.005]).
  - Inflammation, permeability shifts and parameter jumps: about 0.

## 6. Carpet: cilia + strings (OROBORO CONSTRUCT, loosely grounded; chart 17–19, `carpet_*.csv`)
- **Beat.** Measured beat frequencies reproduce the sourced values: lung 14.04 Hz (source 14.2 ± 1.3) and brain 36.28 Hz (rodent proxy 36.4).
- **Synchrony.**
  - Wave order (months 60+): lung R = 0.66, brain R = 0.42.
  - With the strings cut: 0.185 for both.
- **Wave lock.** Lung reaches a wave lock (R ≥ 0.9 for ≥ 12 consecutive months) in only 1.5% of CC_OFF tanks; brain never does. The noise level keeps the carpets coordinated but not locked.
- **Locked edges (tethers).**
  - CC_OFF averages 4.1 of 11 edges locked per tank.
  - With the strings cut: 0.05.
  - With the tethers removed: 3.6.
  - Honest caveat: most "locked" edges join sensory (f = 0) carpets, whose mean phases drift slowly, so their phase difference stays nearly constant even without tethers. The tethers themselves add about 0.5 locked edges. Edges touching the motile lung or brain carpets almost never lock (lung|brain 0.000).
- **Clearance and seeding.** Paired deltas (`carpet_effects.csv`):

  | Comparison | ΔP(overt) | ΔP(eliminated) | ΔP(reservoir) |
  |---|---|---|---|
  | add carpet + strings (C_OFF → CC_OFF) | **−0.029 [−0.033, −0.025]** | +0.035 [0.031, 0.040] | −0.032 [−0.037, −0.026] |
  | same with sponge ON (C_ON → CC_ON) | −0.013 [−0.016, −0.010] | +0.044 [0.040, 0.048] | — |
  | connect strings (CCcut → CC) | −0.020 [−0.024, −0.016] | — | — |
  | carpet with strings cut vs no carpet | −0.010 [−0.012, −0.007] | — | — |
  | organ-organ tethers (CCnoT → CC) | +0.001 [−0.002, 0.004] | — | — |
  | mixed tank (D_OFF → DCC_OFF) | −0.014 [−0.018, −0.010] | — | — |

  - Most of the carpet effect comes from **coordinated sweeping by the hair-to-hair strings**. The tethers do nothing measurable.
  - **Seeding shifts away from lung toward brain.** C_OFF → CC_OFF lung share: Lung type −0.039, Prostate −0.035, ER+ breast −0.024. Brain share +0.02 (ER+ breast, Lung, Melanoma).
  - Sweeps: 2.0 per tank in CC_OFF.
- **Synchrony vs outcome** (`carpet_sync_vs_outcome.csv`).
  - Within CC_ON, tanks with a more ordered motile carpet have lower P(overt): low-R tertile 0.158 [0.146–0.171] vs high-R tertile 0.131 [0.120–0.143].
  - In CC_OFF there is no clear trend (0.250 / 0.226 / 0.237).

## 7. Cell shading (PROVISIONAL; CELL_SHADING.md; charts 20–23; `shade_*.csv`)
- **Reconciliation.** Whole = sum of parts held in all 29.04 M monthly checks, with 0 failures. The Levy-by-band totals equal the Levy totals.
- **Band shares of cell-months by organ, C_OFF:**

  | Organ | dark | quiet | active | overt |
  |---|---|---|---|---|
  | lung | 0.08 | 0.41 | 0.04 | 0.48 |
  | liver | 0.15 | 0.39 | 0.02 | 0.44 |
  | bone | 0.08 | 0.57 | 0.04 | 0.30 |
  | brain | 0.02 | 0.40 | **0.15** | 0.44 |
  | lymph | 0.30 | 0.67 | 0.00 | 0.03 |
  | peritoneum | 0.07 | 0.31 | 0.06 | 0.56 |

  - Brain has the most "active" (shallow or attempting dormancy) cells, consistent with its low immune score and the BBB holding cells in dormancy.
  - With the sponge ON (C_ON), the dark share rises to 0.25–0.38 in every organ and the overt share roughly halves.
- **Monthly transitions** (C_OFF, all organs):

  | From → To | Probability |
  |---|---|
  | quiet → quiet | 0.978 |
  | quiet → active | 0.005 |
  | quiet → overt | 0.006 |
  | quiet → dark | 0.012 |
  | active → active | 0.868 |
  | active → quiet | 0.083 |
  | **active → overt** | **0.045** (about 8× the quiet → overt rate) |
  | overt | absorbing |
  | new → quiet | 0.93 |
  | new → dark | 0.07 |

  - With the sponge ON, new → dark rises to 0.185.
- **Events by band.**
  - Levy weight is booked 85% to quiet and 15% to active in C_OFF; A_OFF has 8% active.
  - Overt lesions book no Levy events.
  - The carpet lowers the active share (CC_OFF 11.5% vs 15.1%).
- **By outcome.** Mean shade over the last 12 months: 0.65 in tanks that went overt, 0.26 in dormant-only tanks, 0.001 in eliminated tanks.
- **Voxels.** More than 99% of organ voxel-months are dark: lesions are tiny relative to the 24³ grid. The lung has the brightest voxels (overt 0.47%).
  - Minor caveat: lung and peritoneum voxel-month totals exceed voxels × months by 72 and 3. This is probably boundary voxels counted for two organs; it is not investigated further and does not affect the cell-level counts.
- **3D shaded snapshots** at months 24, 60 and 120: chart 22.

## 8. Binary / MIDI (`midi/`)
- **Outcome MIDI.** 6 exemplar tanks (`*_states.txt` + `.mid`).
  - Each organ's monthly state word carries 3 state bits plus 2 shade bits (brightest band); one extra bit marks the circulation reservoir.
  - Shade tracks: pitch = organ + 24 + 3 × band; velocity = mean shade.
- **Carpet MIDI.** 4 carpet files (`carpet_*.mid`, `carpet_encoding_summary.json`).
  - Beat notes are 4 octaves above the real beat frequency. In the lung exemplar: 14.45 Hz beat and 4.82 Hz wave; brain 36.6 Hz beat and 12.2 Hz wave.
  - Percussion marks wave locks (none in the exemplars), tether locks (24 onsets in the CC_ON Lung exemplar) and sweeps.

## 9. Bottom line
- Grounding the organs in sourced physiology did not change *how much* metastasis the ecosystem produces, and it did not change any architecture effect. It did change *where* cells go:
  - better for colorectal, worse for breast and prostate;
  - overall slightly worse on the v4 targets;
  - worse on held-out first-site shares.
  The free permissiveness exponent was not useful (a_perm = 0 did best held-out).
- The cilia carpet acts mainly as a coordinated clearance mechanism: −2.9 pts P(overt) and a shift of seeding from lung toward brain. That effect needs the hair-to-hair strings; organ tethers add nothing measurable.
- Shading shows that "active" (shallow or attempting) dormant cells convert to overt about 8× faster than quiet ones, with brain the most active organ.
