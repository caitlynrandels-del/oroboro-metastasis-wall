# RESULTS_SUMMARY: wide-variable ('wall') 3D metastasis ecosystem run

> Speculative computational modelling only. No clinical claims. Traditional-medicine entries are model inputs with an assumed weak prior, not recommendations and not evidence of benefit.

All numbers below are read from `data/analysis/*.csv`, `wall_results.json` and `ledger_results.json`, written by `code/analyze_wall.py` and `code/analyze_ledger.py` through the launcher (`launcher/jobs/wall`). Times in MT.

## 1. What was run

- **W arm (main).** 1500 seeds per cancer type x 5 cancer types x sponge OFF/ON = **15000 paired tanks** (30000 tanks: one injected, one un-injected baseline per pair, same seed, same base-parameter draws, same shock schedule). Stop rule: `precision` (adaptive precision). Runtime 1352 s.
- **Injection.** 24 candidate inputs sampled jointly per tank (each included with probability 0.5; 10 traditional-medicine entries, 7 elements, 6 astronomy-analog entries and 1 pop-up shock set), all acting simultaneously each month. Magnitudes are one uniform weak prior (0.15 log-units per mapped channel at full dose), **not** effect sizes from any study (see `MAPPING.md`, `CANDIDATES.csv`, `SOURCES.md`).
- **MAX arm.** 400 seeds per type, every candidate included at full strength (2000 tanks per sponge setting).
- **Ledger extension** (`run_ledger.py`, paired extras on the same seeds): LW (ledger coupling on, 1000 seeds per type), OBS (ledger recorded only, 400 seeds), and a timing sweep with 7 windows (400 seeds per type each). Rows per arm: {'LW': 10000, 'OBS': 4000, 'T_1_121': 4000, 'T_13_121': 4000, 'T_25_121': 4000, 'T_49_121': 4000, 'T_73_121': 4000, 'T_97_121': 4000, 'T_1_61': 4000}. The `params/extra_arms.json5` hook was empty (0 extra arms).
- **Integrity.** Monthly delta reconciliation: 3600000 checks, failures base/injected = 0/0. Shade reconciliation failures: 0 (W) and 0 (ledger arms). Ledger-arm reconciliation failures: 0. Preflight 13/13 PASS, ledger preflight PASS, protected source directories unchanged (guard = True, 17:16:47 MT).

## 2. Overall paired effect of the joint injection (injected minus un-injected, same seeds)

| sponge | outcome | pairs | baseline | injected | paired difference [95% CI] |
|---|---|---|---|---|---|
| all | overt_any | 15000 | 0.1896 | 0.1352 | -0.0544 [-0.0583, -0.0505] |
| all | eliminated | 15000 | 0.5267 | 0.5761 | +0.0495 [+0.0458, +0.0531] |
| all | reservoir | 15000 | 0.4347 | 0.3931 | -0.0417 [-0.0456, -0.0378] |
| all | clear_frac | 15000 | 0.4652 | 0.4952 | +0.0300 [+0.0274, +0.0326] |
| all | n_overt | 15000 | 0.8065 | 0.4385 | -0.3681 [-0.4013, -0.3348] |
| all | n_dormant | 15000 | 0.9158 | 0.6517 | -0.2641 [-0.2834, -0.2448] |
| OFF | overt_any | 7500 | 0.2372 | 0.1779 | -0.0593 [-0.0648, -0.0538] |
| OFF | eliminated | 7500 | 0.6297 | 0.6869 | +0.0572 [+0.0517, +0.0627] |
| OFF | reservoir | 7500 | 0.2979 | 0.2555 | -0.0424 [-0.0485, -0.0363] |
| OFF | clear_frac | 7500 | 0.5292 | 0.5597 | +0.0306 [+0.0269, +0.0343] |
| OFF | n_overt | 7500 | 1.2344 | 0.6847 | -0.5497 [-0.6120, -0.4875] |
| OFF | n_dormant | 7500 | 0.9933 | 0.7071 | -0.2863 [-0.3156, -0.2570] |
| ON | overt_any | 7500 | 0.1420 | 0.0925 | -0.0495 [-0.0550, -0.0439] |
| ON | eliminated | 7500 | 0.4236 | 0.4653 | +0.0417 [+0.0370, +0.0464] |
| ON | reservoir | 7500 | 0.5716 | 0.5307 | -0.0409 [-0.0458, -0.0361] |
| ON | clear_frac | 7500 | 0.4011 | 0.4306 | +0.0295 [+0.0259, +0.0331] |
| ON | n_overt | 7500 | 0.3787 | 0.1923 | -0.1864 [-0.2091, -0.1637] |
| ON | n_dormant | 7500 | 0.8383 | 0.5963 | -0.2420 [-0.2671, -0.2169] |

Definitions: `overt_any` = at least one overt colony at the end of the run; `reservoir` = at least one dormant or sponge-held cell still alive (the dormant reservoir); `eliminated` = no overt colony and no dormant/sponge cell; `clear_frac` = cleared cells / shed cells; `n_overt`, `n_dormant` = counts at the end of the run.

**MAX arm (all candidates at full strength):**

| sponge | outcome | pairs | baseline | injected | paired difference [95% CI] |
|---|---|---|---|---|---|
| OFF | overt_any | 2000 | 0.2410 | 0.0320 | -0.2090 [-0.2269, -0.1911] |
| OFF | eliminated | 2000 | 0.6265 | 0.9260 | +0.2995 [+0.2794, +0.3196] |
| OFF | reservoir | 2000 | 0.2925 | 0.0510 | -0.2415 [-0.2609, -0.2221] |
| OFF | clear_frac | 2000 | 0.5388 | 0.6789 | +0.1401 [+0.1262, +0.1540] |
| OFF | n_overt | 2000 | 1.2335 | 0.0405 | -1.1930 [-1.4006, -0.9854] |
| OFF | n_dormant | 2000 | 0.9680 | 0.0650 | -0.9030 [-1.0174, -0.7886] |
| ON | overt_any | 2000 | 0.1370 | 0.0105 | -0.1265 [-0.1411, -0.1119] |
| ON | eliminated | 2000 | 0.4220 | 0.6780 | +0.2560 [+0.2366, +0.2754] |
| ON | reservoir | 2000 | 0.5720 | 0.3200 | -0.2520 [-0.2714, -0.2326] |
| ON | clear_frac | 2000 | 0.4160 | 0.5904 | +0.1744 [+0.1599, +0.1889] |
| ON | n_overt | 2000 | 0.3430 | 0.0115 | -0.3315 [-0.3934, -0.2696] |
| ON | n_dormant | 2000 | 0.8470 | 0.0645 | -0.7825 [-0.8905, -0.6745] |

Max-arm events: {'torch_calls': 4000, 'torch_corr_wall': 0, 'fixsyntax': 0, 'conflicts': 12000, 'recon_fail': 0}.

## 3. Which injected candidates stuck

The linear attribution model regresses each tank's paired difference on every candidate's sampled dose, with cancer type and sponge setting as covariates. 144 candidate-by-outcome tests; **26 'stuck'**: Benjamini-Hochberg q < 0.05 **and** the same sign with p < 0.05 in both halves of the seeds (even/odd k). 50 tests have q < 0.05 before the split-half requirement; 27 survive Holm correction.

Coefficient units: change in the outcome per +1 of the sampled dose (TM and AS: 0 to 1; EL: availability, -1 to +1, so the coefficient is per +1 of availability and the sign reverses for depleted availability). Probabilities for `overt_any`, `reservoir`, `eliminated`, `clear_frac`; counts for `n_overt`, `n_dormant`.

| candidate | overt_any | reservoir | n_dormant | clear_frac | eliminated | n_overt |
|---|---|---|---|---|---|---|
| curcumin | -0.029 [-0.042, -0.017] **stuck** | -0.021 [-0.034, -0.008] (q=0.005, not split-half robust) | -0.105 [-0.168, -0.041] (q=0.005, not split-half robust) | +0.010 [+0.001, +0.018] | +0.023 [+0.011, +0.035] (q=0.001, not split-half robust) | -0.171 [-0.285, -0.057] (q=0.013, not split-half robust) |
| ginsenoside_Rg3 | -0.044 [-0.057, -0.031] **stuck** | -0.020 [-0.032, -0.007] (q=0.011, not split-half robust) | -0.207 [-0.274, -0.141] **stuck** | +0.020 [+0.011, +0.028] **stuck** | +0.033 [+0.021, +0.045] **stuck** | -0.242 [-0.350, -0.134] **stuck** |
| EGCG | -0.033 [-0.046, -0.021] **stuck** | -0.005 [-0.017, +0.007] | -0.040 [-0.101, +0.020] | +0.004 [-0.004, +0.012] | +0.006 [-0.006, +0.017] | -0.119 [-0.222, -0.015] |
| Mn | -0.014 [-0.024, -0.005] **stuck** | -0.018 [-0.028, -0.008] (q=0.001, not split-half robust) | -0.120 [-0.170, -0.070] **stuck** | +0.020 [+0.014, +0.027] **stuck** | +0.017 [+0.008, +0.026] **stuck** | -0.038 [-0.102, +0.025] |
| artemisinin_DHA | -0.029 [-0.042, -0.016] (q=0.000, not split-half robust) | -0.022 [-0.035, -0.009] **stuck** | -0.220 [-0.289, -0.150] **stuck** | +0.018 [+0.009, +0.026] **stuck** | +0.026 [+0.014, +0.038] **stuck** | -0.267 [-0.381, -0.154] **stuck** |
| astragalus_APS | -0.018 [-0.031, -0.005] (q=0.017, not split-half robust) | -0.022 [-0.034, -0.009] (q=0.004, not split-half robust) | -0.104 [-0.163, -0.045] (q=0.003, not split-half robust) | +0.024 [+0.016, +0.033] **stuck** | +0.026 [+0.014, +0.038] **stuck** | -0.042 [-0.144, +0.060] |
| Se | -0.008 [-0.018, +0.001] | -0.016 [-0.026, -0.007] **stuck** | -0.068 [-0.114, -0.022] (q=0.013, not split-half robust) | +0.021 [+0.015, +0.027] **stuck** | +0.017 [+0.008, +0.026] **stuck** | -0.009 [-0.076, +0.059] |
| popups | -0.002 [-0.014, +0.010] | -0.014 [-0.026, -0.001] | +0.035 [-0.024, +0.095] | +0.000 [-0.008, +0.009] | +0.017 [+0.006, +0.029] **stuck** | +0.082 [-0.020, +0.183] |
| Mg | -0.005 [-0.014, +0.005] | -0.020 [-0.029, -0.010] **stuck** | -0.094 [-0.142, -0.046] **stuck** | +0.017 [+0.011, +0.024] **stuck** | +0.018 [+0.009, +0.028] (q=0.001, not split-half robust) | -0.008 [-0.095, +0.079] |
| mistletoe_VA | -0.017 [-0.030, -0.005] (q=0.022, not split-half robust) | -0.010 [-0.023, +0.002] | -0.070 [-0.133, -0.008] | +0.021 [+0.013, +0.029] **stuck** | +0.012 [+0.000, +0.023] | -0.033 [-0.136, +0.069] |

Stuck entries (any outcome) in plain terms:
- **curcumin** (TM): overt_any -0.029
- **ginsenoside_Rg3** (TM): overt_any -0.044, eliminated +0.033, clear_frac +0.020, n_overt -0.242, n_dormant -0.207
- **EGCG** (TM): overt_any -0.033
- **Mn** (EL): overt_any -0.014, eliminated +0.017, clear_frac +0.020, n_dormant -0.120
- **artemisinin_DHA** (TM): eliminated +0.026, reservoir -0.022, clear_frac +0.018, n_overt -0.267, n_dormant -0.220
- **astragalus_APS** (TM): eliminated +0.026, clear_frac +0.024
- **Se** (EL): eliminated +0.017, reservoir -0.016, clear_frac +0.021
- **popups** (RV): eliminated +0.017
- **Mg** (EL): reservoir -0.020, clear_frac +0.017, n_dormant -0.094
- **mistletoe_VA** (TM): clear_frac +0.021

Family-level reading (`family_effects.csv`, overt_any, effect at the mean design): the traditional-medicine family is the only one whose interval excludes zero (-0.049 [-0.060, -0.039]); elements, astronomy analogs and pop-ups are centred near zero. Candidates whose mapped direction increases a channel in the harmful direction in this model: **Cu** (raises n_overt, overt_any; q < 0.05 in the overt tests, not on the stuck list) and **grav_capture** (raises n_overt). The remaining astronomy-analog candidates show no detectable effect on the overt or dormant outcomes (annual_orbit has a small effect on the frozen-dormant-pool metric, section 6).

**Not stuck although listed:** berberine, resveratrol, baicalin, triptolide, Fe, Zn, Ca and all astronomy analogs except as noted; their effects are not distinguishable from zero after correction or are not consistent across halves. Within these results the pop-up set contributes one stuck entry (`eliminated`, +0.017) and nothing on overt or dormant outcomes.

**Pairwise interactions** (28 pairs tested on `overt_any`): 0 significant after BH correction. The candidate regression explains little of the paired difference (R2: overt_any 0.018, eliminated 0.013, reservoir 0.010, clear_frac 0.019, n_overt 0.032, n_dormant 0.023).

**Important reading note.** Each candidate's direction and size is an input assumption (the mapping from abstract wording to channel sign, one weak prior magnitude). A candidate that sticks shows which *mapped channels* propagate to the outcomes inside this architecture, and by how much under that prior. It is not an independent estimate of any real-world effect size.

## 4. Hide versus purge classification

Rule (from `analyze_ledger.py`, applied to the W attribution): *overt down* = q < 0.05 with negative coefficient on `n_overt` or `overt_any`; *dormant down* = q < 0.05 with negative coefficient on `n_dormant` or `reservoir`. Both down -> overwrite/purge; overt down only with a col/perm threshold channel -> overwrite (threshold shift); overt down only otherwise -> hide; dormant down only -> purge only; overt or dormant up -> expose/feed. `z` columns are coefficient / standard error. The v2 'stuck' flag also requires the same sign to hold in the ledger-on run (q < 0.05).

| candidate | family | class | z (fewer overt lesions) | z (fewer dormant cells) | stuck v2 |
|---|---|---|---|---|---|
| curcumin | TM | overwrite/purge: dormant archive cleared | +2.94 | +3.24 | yes |
| berberine | TM | purge only: archive cleared, overt n.s. | +2.22 | +3.74 | no |
| artemisinin_DHA | TM | overwrite/purge: dormant archive cleared | +4.61 | +6.18 | yes |
| ginsenoside_Rg3 | TM | overwrite/purge: dormant archive cleared | +4.40 | +6.12 | yes |
| EGCG | TM | overwrite: threshold shift (col/perm) with archive flat | +2.24 | +1.30 | yes |
| resveratrol | TM | purge only: archive cleared, overt n.s. | +2.28 | +2.64 | no |
| baicalin | TM | purge only: archive cleared, overt n.s. | +1.64 | +2.43 | no |
| triptolide | TM | purge only: archive cleared, overt n.s. | +2.17 | +2.77 | no |
| astragalus_APS | TM | overwrite/purge: dormant archive cleared | +0.80 | +3.44 | yes |
| mistletoe_VA | TM | hide: overt down, archive flat | +0.64 | +2.20 | yes |
| Cu | EL | expose/feed: overt or archive up | -2.64 | +0.15 | no |
| Se | EL | purge only: archive cleared, overt n.s. | +0.25 | +2.91 | yes |
| Mg | EL | purge only: archive cleared, overt n.s. | +0.18 | +3.83 | yes |
| Ca | EL | expose/feed: overt or archive up | -1.76 | -2.73 | no |
| Mn | EL | overwrite/purge: dormant archive cleared | +1.18 | +4.69 | yes |
| grav_capture | AS | expose/feed: overt or archive up | -2.68 | -0.63 | no |
| popups | RV | no detectable effect | -1.58 | -1.17 | yes |

Class counts over 24 candidates: {'no detectable effect': 8, 'purge only: archive cleared, overt n.s.': 6, 'overwrite/purge: dormant archive cleared': 5, 'expose/feed: overt or archive up': 3, 'overwrite: threshold shift (col/perm) with archive flat': 1, 'hide: overt down, archive flat': 1}. Among the candidates that stuck (v2): curcumin = overwrite/purge: dormant archive cleared; artemisinin_DHA = overwrite/purge: dormant archive cleared; ginsenoside_Rg3 = overwrite/purge: dormant archive cleared; EGCG = overwrite: threshold shift (col/perm) with archive flat; astragalus_APS = overwrite/purge: dormant archive cleared; mistletoe_VA = hide: overt down, archive flat; Se = purge only: archive cleared, overt n.s.; Mg = purge only: archive cleared, overt n.s.; Mn = overwrite/purge: dormant archive cleared; popups = no detectable effect.

Note: `archive_hide_vs_purge.csv` in `data/analysis/` was written by an earlier version of `analyze_wall.py` (16:42 MT) before the classification moved to `analyze_ledger.py`; it was not regenerated and its labels differ in places (for example EGCG 'hide' there, 'overwrite: threshold shift' here). The `ledger_E_hide_vs_purge.csv` table above is the current one.

## 5. Emergent clusters

**Candidate-effect clusters** (hierarchical clustering of each candidate's z-profile across the 6 outcomes, `candidate_effect_clusters.csv`):
- cluster 1: artemisinin_DHA, ginsenoside_Rg3
- cluster 2: curcumin, berberine, EGCG, astragalus_APS, mistletoe_VA, Se, Mg, Mn
- cluster 3: resveratrol, baicalin, triptolide, resonance_2to1, stellar_lifecycle
- cluster 4: Fe, Cu, Zn, Ca, annual_orbit, lunar_cycle, grav_capture, nbody_cluster, popups

**Trajectory regimes** (k-means on 6-monthly census of injected tanks, 4000 tanks, k = 2, silhouette 0.62):
- regime 0: n = 3624, P(overt) = 0.069, mean dormant = 0.26; enriched candidates: none
- regime 1: n = 376, P(overt) = 0.755, mean dormant = 4.25; enriched candidates: none

**Spatial clusters** (DBSCAN on settled cells, 537 tanks with cells): mean clusters per tank 0.216 baseline vs 0.101 injected (paired difference -0.115 [-0.172, -0.059]); share of settled cells inside clusters 0.033 vs 0.025; share of injected-tank clusters that mix shade bands 0.704; candidates with a significant effect on cluster count: none.

## 6. Locked edges

| metric | sponge | baseline | injected | paired difference [95% CI] |
|---|---|---|---|---|
| frozen dormant pool (any organ) | OFF | 0.0536 | 0.0492 | -0.0044 [-0.0089, +0.0001] |
| frozen dormant pool (any organ) | ON | 0.0469 | 0.0431 | -0.0039 [-0.0078, +0.0001] |
| niche closed >= 12 months | OFF | 0.0216 | 0.0116 | -0.0100 [-0.0126, -0.0074] |
| niche closed >= 12 months | ON | 0.0175 | 0.0108 | -0.0067 [-0.0089, -0.0044] |
| sponge-locked store | OFF | 0.0000 | 0.0000 | +0.0000 [+0.0000, +0.0000] |
| sponge-locked store | ON | 0.0292 | 0.0265 | -0.0027 [-0.0051, -0.0002] |
| membrane closed >= 12 months | OFF | 0.0000 | 0.0000 | +0.0000 [+0.0000, +0.0000] |
| membrane closed >= 12 months | ON | 0.0001 | 0.0001 | +0.0000 [+0.0000, +0.0000] |
| cilia tether locked edges (mean of 11) | OFF | 4.1191 | 4.1191 | +0.0000 [+0.0000, +0.0000] |
| cilia tether locked edges (mean of 11) | ON | 4.1095 | 4.1095 | +0.0000 [+0.0000, +0.0000] |
| lung carpet wave lock | OFF | 0.0140 | 0.0140 | +0.0000 [+0.0000, +0.0000] |
| lung carpet wave lock | ON | 0.0173 | 0.0173 | +0.0000 [+0.0000, +0.0000] |
| motile carpet order R (mean) | OFF | 0.5402 | 0.5402 | +0.0000 [+0.0000, +0.0000] |
| motile carpet order R (mean) | ON | 0.5412 | 0.5412 | +0.0000 [+0.0000, +0.0000] |
| carpet sweeps per tank | OFF | 1.9967 | 1.4644 | -0.5323 [-0.5736, -0.4909] |
| carpet sweeps per tank | ON | 1.1620 | 0.8707 | -0.2913 [-0.3190, -0.2637] |

The cilia-carpet quantities (tether locked edges, lung wave lock, order parameter R) are identical between paired tanks (difference exactly 0), so they do not respond to the injection in this model; the paired tanks do differ in the number of carpet sweeps. Attribution results with q < 0.05 (`locked_edges_attribution.csv`):
- annual_orbit -> frozen_dormant_any: +0.013 [+0.004, +0.022], q = 0.0488
- curcumin -> carpet_sweeps: -0.129 [-0.209, -0.050], q = 0.0151
- artemisinin_DHA -> carpet_sweeps: -0.358 [-0.445, -0.270], q = 0.0000
- ginsenoside_Rg3 -> carpet_sweeps: -0.152 [-0.232, -0.073], q = 0.0026
- EGCG -> carpet_sweeps: -0.230 [-0.321, -0.139], q = 0.0000
- baicalin -> carpet_sweeps: -0.213 [-0.301, -0.124], q = 0.0001
- triptolide -> carpet_sweeps: -0.124 [-0.202, -0.046], q = 0.0168
- Ca -> carpet_sweeps: +0.118 [+0.052, +0.185], q = 0.0060
- Mn -> carpet_sweeps: -0.151 [-0.230, -0.072], q = 0.0026

## 7. Overlaps

- Channel-overlap pairs with Jaccard >= 0.5: **50**; mean pairwise Jaccard among traditional-medicine entries: 0.369 (`channel_overlap_jaccard.csv`).
- Share of injected tanks with at least one conflicting mapping (opposite directions on one channel): 0.900; mean conflicts per tank 2.02.
- Concordance of paired outcomes: overt_any 0.9375, eliminated 0.9464; overlap of the overt-count distributions 0.9455.

## 8. Residual patterns

- Only 0.0625 of pairs change `overt_any` at all (down 0.0585, up 0.0041); the rest are unchanged. Most of the variation in the injected tank's outcome comes from the paired baseline: R2 of injected overt by baseline = 0.620; by candidates plus group = 0.070; both = 0.627.
- Residual correlations: log(1+baseline shed) r = -0.230 (R2 0.053); baseline overt_any r = -0.486 (R2 0.237); frailty-driven shed in inj tank r = -0.190 (R2 0.036).
- Residual standard deviation by cancer and sponge group ranges from 0.117 to 0.291 (`residuals_by_group.csv`); the group means are within +/-0.019 of zero.

## 9. Redstone torch and fixSyntax events

| run / arm / kind | count |
|---|---|
| LEDGER / ledger-setup / fixSyntax | 6 |
| LEDGER / LW / torch | 10536 |
| W / joint / conflict | 30318 |
| W / joint / torch | 15448 |
| W / joint / astro_event | 7532 |
| MAX / max / conflict | 12000 |
| MAX / max / torch | 4000 |
| MAX / max / astro_event | 4000 |

Torch rules: LEDGER: conflicting candidate mappings (static set) = 9014; LEDGER: effective probability out of [0,1] or non-finite = 1522; W: conflicting candidate mappings (static set) = 13500; W: effective probability out of [0,1] or non-finite = 1948; MAX: conflicting candidate mappings (static set) = 4000.

fixSyntax rules: [spec load] strict JSON parse failed -> text repair = 1; [spec load] strip // comments = 1; [spec load] single quotes -> double quotes = 1; [spec load] trailing commas removed = 1; [spec load] direction word -> signed number = 55; [spec load] channel alias -> canonical = 5; [spec load] neutral channel (no evidence) kept as 0 = 2; [LEDGER] strict JSON parse failed -> text repair = 1; [LEDGER] strip // comments = 2; [LEDGER] single quotes -> double quotes = 2; [LEDGER] trailing commas removed = 1.

Torch calls on injected tanks (W): 15448; torch corrections traced to parameter-jump shocks: 400 injected and 400 baseline (inherited behaviour, same shock schedule in both); tanks with a torch correction: 244. Logged torch/fixSyntax lines in `TORCH_FIXSYNTAX_LOG.jsonl.gz`: 30056 (see `TORCH_FIXSYNTAX_LOG.md`). Conflict events are counted separately from torch events (a conflict triggers one torch call per tank).

## 10. Cell shading (provisional four-band shading: dark / quiet / active / overt)

- Dark share of cell-months, injected minus baseline: +0.0173 [+0.0151, +0.0194]; active share: -0.0005 [-0.0008, -0.0002]; mean shade index over the last 12 months: -0.0357 [-0.0379, -0.0335]. Shade reconciliation failures: 0.
- Cell-month-weighted band shares over the seven organs (excluding circulation), from `shade_bands.csv`:

| sponge | arm | dark | quiet | active | overt |
|---|---|---|---|---|---|
| OFF | base | 0.116 | 0.440 | 0.038 | 0.407 |
| OFF | inj | 0.178 | 0.456 | 0.038 | 0.328 |
| ON | base | 0.333 | 0.457 | 0.047 | 0.163 |
| ON | inj | 0.373 | 0.466 | 0.045 | 0.117 |

- Candidates with a significant effect on dark share (BH q < 0.05): artemisinin_DHA (+0.0152), ginsenoside_Rg3 (+0.0116), astragalus_APS (+0.0182), mistletoe_VA (+0.0160), Se (+0.0154), Mg (+0.0113), Mn (+0.0170).

## 11. Ledger extension (niche state-history ledger, assumed modest coupling k_L = 0.03)

**A. Ledger effect on the un-injected tank** (ledger on minus off, same seeds, all tanks): overt_any +0.0007 [+0.0002, +0.0012]; eliminated -0.0001 [-0.0003, +0.0001]; reservoir -0.0007 [-0.0012, -0.0002]; clear_frac -0.0001 [-0.0002, +0.0001]; n_overt +0.0184 [+0.0110, +0.0258]; n_dormant -0.0053 [-0.0096, -0.0010]. Share of tanks whose baseline outcome changed at all: 0.0112.

**B. Injection x ledger** (difference in injection effect, ledger on minus off): overt_any -0.0005 [-0.0011, +0.0001]; eliminated +0.0001 [-0.0001, +0.0003]; reservoir +0.0004 [-0.0002, +0.0010]; clear_frac -0.0000 [-0.0002, +0.0001]; n_overt -0.0105 [-0.0179, -0.0031]; n_dormant +0.0023 [-0.0023, +0.0069].

**D. Establishment of first vs second arrivals in a niche**:

| ledger | arrival | arrivals | established | P(establish) [95% Wilson] |
|---|---|---|---|---|
| ledger OFF (recorded only) | first arrival | 7735 | 2727 | 0.353 [0.342, 0.363] |
| ledger OFF (recorded only) | second arrival | 979 | 426 | 0.435 [0.404, 0.466] |
| ledger OFF (recorded only) | second, history score >= 0.5 | 396 | 180 | 0.455 [0.406, 0.504] |
| ledger OFF (recorded only) | second, history score < 0.5 | 583 | 246 | 0.422 [0.383, 0.462] |
| ledger ON | first arrival | 7751 | 2774 | 0.358 [0.347, 0.369] |
| ledger ON | second arrival | 972 | 425 | 0.437 [0.406, 0.469] |
| ledger ON | second, history score >= 0.5 | 398 | 180 | 0.452 [0.404, 0.501] |
| ledger ON | second, history score < 0.5 | 574 | 245 | 0.427 [0.387, 0.468] |

Share of dormant cells that sit in voxels with a history: 0.949; mean archive voxels per tank 1.938 (ledger on) vs 1.934 (off).

**F. Timing sweep** (blocker set = the 8 candidates that reduced overt, reservoir or dormant count in W, present only in the window; paired with the ledger-on baseline; 4000 pairs per window; mean paired difference [95% CI]). The blockers were selected from the W results, so sizes here are not independent estimates; the sweep concerns timing only.

| window (months) | overt_any | reservoir | n_dormant | clear_frac |
|---|---|---|---|---|
| 1-60 | -0.061 [-0.069, -0.053] | -0.051 [-0.059, -0.044] | -0.344 [-0.384, -0.305] | +0.029 [+0.024, +0.034] |
| 1-120 | -0.142 [-0.153, -0.131] | -0.162 [-0.174, -0.150] | -0.715 [-0.783, -0.647] | +0.130 [+0.121, +0.138] |
| 13-120 | -0.134 [-0.145, -0.124] | -0.155 [-0.167, -0.144] | -0.700 [-0.766, -0.634] | +0.133 [+0.125, +0.141] |
| 25-120 | -0.121 [-0.132, -0.111] | -0.145 [-0.157, -0.134] | -0.680 [-0.746, -0.615] | +0.132 [+0.124, +0.140] |
| 49-120 | -0.091 [-0.100, -0.082] | -0.124 [-0.135, -0.114] | -0.594 [-0.650, -0.537] | +0.126 [+0.119, +0.133] |
| 73-120 | -0.061 [-0.069, -0.053] | -0.095 [-0.105, -0.085] | -0.471 [-0.520, -0.422] | +0.109 [+0.103, +0.115] |
| 97-120 | -0.027 [-0.032, -0.022] | -0.058 [-0.066, -0.049] | -0.307 [-0.343, -0.271] | +0.082 [+0.077, +0.087] |

Every window, including the one starting at month 97, shows a detectable reduction on all three tested outcomes (cutoff result: {'reservoir': {'first_start_without_detectable_reduction': None, 'starts_tested': [1, 13, 25, 49, 73, 97]}, 'n_dormant': {'first_start_without_detectable_reduction': None, 'starts_tested': [1, 13, 25, 49, 73, 97]}, 'overt_any': {'first_start_without_detectable_reduction': None, 'starts_tested': [1, 13, 25, 49, 73, 97]}}); the effect shrinks as the window starts later or ends at month 60.

## 12. Other model-internal checks

- Stellar-lifecycle analog (paired difference in overt_any): nova -0.0477 [-0.0551, -0.0403]; white_dwarf -0.0620 [-0.0702, -0.0537]; not included -0.0540 [-0.0595, -0.0485].
- Pop-up shock types on overt_any: none reached q < 0.05 (smallest q = 0.212).
- First overt month shifts later by 7.76 months [6.92, 8.60] among 1967 pairs with overt colonies in both tanks (selected on an outcome, so interpret with care).

## 13. Failures, gaps and caveats

- No stage failed. All downstream stages ran through `launcher/oro python launcher/jobs/wall` with return code 0; no ordering or syntax bug appeared, so the torch and fixSyntax mechanisms were not needed for repairs in the downstream stages (see `ITERATION_LOG.md`).
- The optional `review` stage (`review_pass.py`) left an incomplete record: its log has 2 PASS lines, it wrote no `review_status.txt`, and it is not in the launcher manifest. It was not re-run because it re-simulates tanks and no arm was to be re-run.
- `params/predator.json5` and `params/predator_arms.json5` exist in the folder but are read by no code in this run; no predator arm was run and none is part of these results.
- Candidate directions come from reading abstracts only; magnitudes are a single assumed prior; the timing-sweep blocker set was chosen from W; the outcome definitions and the 'stuck' rule are those in the code and may be changed in a later pass.
- Second-arrival statistics per niche are only available for the ledger arms (section 11 D); the W arm did not record them.
