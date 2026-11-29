# MAPPING — from organ properties to mechanisms (bio-grounded ecosystem)

Speculative architecture-testbed modeling only; no clinical claims.

This copy keeps everything in the schematic ecosystem: the 3D tank, the one-snapshot simultaneous update, the counter-based RNG, Levy-weighted signal, the well-mixed blood medium, crowding, homing, the immune field, the sponge, the layers, shocks, joint variability and monthly reconciliation. See `../oroboro-metastasis-ecosystem/MAPPING.md`. Only the items below differ. The code is in `code/bio.py`, and the hooks in `code/eco.py` are marked `# BIO:`.

Notation: o = organ, j = lineage (cancer type). Q = ICRP 89 blood flow (% cardiac output). pO2 is in mmHg. b = free coupling strengths (`params/bio_couplings_tuned.json`). The schematic version is shown in brackets after each item.

| # | Property (source) | Mechanism | Formula |
|---|---|---|---|
| 1 | Reference organ mass (ICRP 89 Table 2.8 / 2.15) | 3D geometry | Ellipsoid volume V_o ∝ mass_o. The centre and axis ratios of each organ are kept, and the total volume of the mass-referenced organs equals the schematic total. The grid goes from 16³ to 24³ so voxel counts track V_o within 25%; diffusion per voxel is rescaled ×(24/16)² to keep the same physical length. Peritoneum (no mass reference) keeps its schematic size. [schematic: hand-drawn sizes, 16³] |
| 2 | Circulation order (Massagué & Obenauf 2016) | Where an arresting circulating cell lands | Venous primaries (prostate, breast, melanoma): D_lung = f_lung, and the rest (1−f_lung) is spread by arterial weight. Colorectal (portal): D_liver = f_liver, then lung f_lung, then arterial. Lung primary enters arterial blood directly: D = (1−ρ)·arterial + ρ·lung, with ρ = f_lung(1−f_lung) for recirculation. |
| 3 | Arterial blood flow share (ICRP 89 Table 2.40) × capillary type (Hennigs 2021; Massagué & Obenauf 2016) | Arterial weight | w_o = Q_art,o × e_o. Q_art values: brain 12, liver 6.5 (hepatic artery), red marrow 3.0, skin 5.0, lung 2.5 (bronchial), lymph nodes 1.7. e_o = e_sin for sinusoidal (liver, marrow), e_bbb for blood–brain barrier, 1 for continuous. Normalised over the lineage's organs. |
| 4 | Lymphatic / transcoelomic routes (assumption; Solass 2016 for the peritoneal surface) | Non-hematogenous routes | Prostate: D = (1−r_lymph)·D + r_lymph·δ_lymph. Colorectal: D = (1−r_perit)·D + r_perit·δ_peritoneum. |
| 5 | v4 lineage–organ permissiveness (calibrated "seed–soil" affinity) | Kept, with tunable weight in arrival | Arrival weight = D_o × perm_jo^a_perm × ECM routing × (1 + k_arrival·signal_o). Permissiveness still enters the gate, wake and colonization exactly as before. [schematic: arrival = perm × ECM × (1 + k·signal)] |
| 6 | Tissue pO2 (Carreau 2011 Table 2) | Dormancy exit | Wake hazard ×(pO2_o / 40 mmHg)^b_o2. The sign of b_o2 is fitted, not assumed. |
| 7 | Resident immune make-up (Kupffer 80–90% of resident macrophages; liver lymphocytes 30–50% NK; alveolar macrophages; brain behind the BBB) → ordinal score (brain 0; lung, marrow, skin, peritoneum 1; liver, lymph node 2) | Dormant-cell clearance | p_clear ×max(0.1, 1 + g_imm·(score_o − 1)), on top of the dynamic immune field (exhaustion/recovery), which is unchanged. |
| 8 | ECM stiffness in kPa (Guimarães 2020; Jansen 2015; neck SWE 2017) | ECM layer (arrest routing, colonization threshold) | stiffness index s_o = (log10 E_o − min) / (max − min) over the 7 organs. It replaces v4's schematic stiffness (bone 1.0 … brain 0.1) inside the unchanged v4 ECM-layer formula. Skin (95 kPa) is now stiffest; marrow (2.5 kPa) is soft. |
| 9 | Organ mass | Dormant niche capacity (niche layer) | slots_o = clip(round(5 × mass_o / median mass), 1, 20). [schematic: 5 everywhere] |
| 10 | Blood flow (ICRP 89 Table 2.40) | Signal uptake from the well-mixed blood medium | uptake share ∝ lung 100 (all cardiac output), liver 25.5 (total), skeleton 5, brain 12, skin 5, lymph 1.7, peritoneum 4.0 (large-intestine proxy). [schematic: ∝ voxel volume] |

## Free coupling strengths (fitted, not measured)
`f_lung`, `f_liver`, `e_sin`, `e_bbb`, `r_lymph`, `r_perit`, `b_o2`, `g_imm`, `a_perm`.

`code/tune_bio.py` tunes them on the full-ecosystem arm C_OFF, using training seeds 100000–100299 (n = 300 tanks per evaluation) and the v4 loss (fitscore terms minus circ_loss): MSK-MET involvement-share TVD, incidence anchors, ever-dormant fraction, ER+ breast DTC, and multi-organ fraction. The search starts with a 24-point Latin-hypercube screen, then runs a compass (pattern) search for at most 120 evaluations: step 0.6 on the transformed scale (logit for probabilities, log for multipliers, identity for the exponents), halved down to 0.075, accepting a move only if the loss improves by > 0.15. Common random numbers are used throughout. The 5 best points are then rescored on a second training block (seeds 300000–300299), and the point with the best mean of the two blocks wins; this guards against picking a seed-lucky point. A first attempt with scipy Nelder–Mead stalled: its default initial simplex steps for zero-valued coordinates are tiny. That attempt was abandoned (see ITERATION_LOG.md).

Held-out checks:
- (a) fresh seeds 200000–200999;
- (b) MSK-MET **first-site** shares, which no fit ever used.

In variability arms (C0/C/D…), each coupling is jittered per run like the other parameters: logit sd 0.35 for probabilities, log sd 0.25 for multipliers, and an additive sd of 0.1·max(0.1, |x|) for the linear exponents b_o2 and g_imm.

The unchanged schematic-ecosystem couplings (signal, crowding, homing, immune exhaustion, sponge share, mass growth) were **not** retuned, so the bio effect is not mixed up with a re-fit of those assumptions.

## Carpet ("basically cilia, but also connections"): an OROBORO CONSTRUCT, loosely grounded
Added after the user's steering at 12:44 PM MT. Code: `code/cilia.py`; hooks in `code/eco.py` (search for `CARPET`). The carpet is **on only in the CC\*/DCC arms**. Every other arm is bit-identical to the carpet-free code, and preflight checks this.

**Hairs.** Each organ is lined by NH = 24 hairs. Each hair is a phase oscillator θ, integrated with Euler–Maruyama over 25 steps of 2 ms each per model month. Phases carry over from month to month.

**Beat.** dθ_i/dt = 2π f_i + Σ strings + noise. Natural frequencies are f_i ~ N(F0, FSD):
- lung (airway, motile): 14.2 ± 1.3 Hz (RUTLAND1982 tracheal);
- brain (ependyma, motile): 36.4 Hz (OCALLAGHAN2012, rat) with spread 9.0 Hz (SCOPULOVIC2022, mouse). This is a RODENT PROXY. Coverage is 0.2, an ASSUMPTION: ependyma lines only the ventricles;
- bone, liver, lymph, skin, peritoneum (primary/sensory cilia; SPASIC2017, NAULI2013): f = 0. These hairs do not beat; they only follow the strings and noise.

**Strings (connections).**

| String | Formula | Grounding |
|---|---|---|
| hair↔hair | K_hh · [sin(θ_{i+1} − θ_i − α) + sin(θ_{i−1} − θ_i + α)] on an open chain (end hairs have one neighbour); the lag α = π/4 (motile carpets only; 0 for sensory) makes a **metachronal wave** | actin bridges between basal bodies (BUSTAMANTE2017) |
| organ↔organ tether | K_oo · sin(Φ_q − Φ_o), where Φ is the organ's mean phase and q runs over the 2 nearest organs in the 3D tank (11 unique edges) | pure construct |
| hair↔cell | arriving cells' landing weight × (1 + c_hold · A_o). A_o = 1 − R_wave for motile carpets (a disordered carpet traps; a coordinated one sweeps); A_o = coherence r for sensory carpets | construct |

**Observables, per organ per month.**
- **Wave order R_wave** = |mean_i exp(i(θ_{i+1} − θ_i + α))|, averaged over the month's 25 steps: how uniformly neighbouring hairs keep the wave's phase step.
- **Coherence r** = |mean_i exp(iθ_i)|, averaged over the steps.
- **Measured beat frequency f̂** = mean phase advance / (2π · 25 · 2 ms).
- **Edge phase difference ΔΦ_ab(t)**: the difference between the organs' mean phases at the end of month t. Summary values R, r and f̂ are averaged over months 60–119.

**Effects on cells.**
- **Sweep (clearance):** a cell landing in motile organ o is cleared with p = min(0.95, c_sweep · coverage · R_wave · max(f̂, 0) / F0). This uses its own random-number stream (60) and is booked as a Levy clear event.
- **Hold (adhesion):** applied through the landing weights (see the strings table).
- **Sense (flow sensing):** for sensory organs, wake hazard × max(0.05, 1 + c_sense · r · flow), where flow = uptake share / max uptake share. Motile organs get 1.
- **Inflammation shocks:** the target carpet's frequency multiplier is scaled by max(0.3, 1 − 0.3 · amp/4) and phase noise +2·amp is added. Each month the multiplier recovers 10% of the way back to 1 and the extra noise decays by a factor of 0.9.

**Locks.**
- A **wave lock** means R_wave ≥ 0.9 for at least 12 consecutive months.
- A **locked edge** is a tether edge whose rolling PLV = |mean over 12 consecutive months of exp(iΔΦ_ab)| reaches ≥ 0.9 in at least one window. `cil_edgefrac` is the fraction of windows that are locked.

**MIDI.**
- `midi/carpet_*.mid`: beat pitch = 69 + 12·log2(16 f̂ / 440), i.e. the beat frequency raised 4 octaves; velocity comes from R_wave.
- A wave track carries the wave frequency f̂ / (NH·α / 2π), i.e. the carpet shows 3 wavelengths.
- Sensory carpets play drones.
- Percussion: 49 = wave lock, 42 = tether lock, 38 = sweep.

**Strengths.** K_hh = 40, α = π/4, K_oo = 4, noise = 6, c_sweep = 0.15, c_hold = 0.30, c_sense = 0.20. These are **ASSUMPTIONS, not tuned**. They are jittered per run (log sd 0.25) in variability arms.

**Arms.**

| Arm | Description |
|---|---|
| CC_OFF / CC_ON | ecosystem + carpet, shocks off / on |
| CCnw_OFF / CCnw_ON | carpet without the seed-wave layer |
| CCcut_OFF | strings cut: K_hh = K_oo = c_hold = 0 |
| CCnoT_OFF | no organ tethers |
| DCC_OFF | mixed tank + carpet |

## Cell shading (PROVISIONAL)
See CELL_SHADING.md. Shading is purely observational: it is a monthly per-cell shade and band, plus a per-voxel band. It changes no outcome. It is reconciled as whole = sum of parts, and it feeds the binary state words and the MIDI shade tracks.
