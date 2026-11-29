# MAPPING: how each injected candidate acts on the model

> Speculative architecture-testbed modelling. No clinical claims. Traditional-medicine entries are model inputs, not recommendations or evidence of benefit.

## 1. Engine (unchanged)
The base is a copy of the bio-grounded 3D ecosystem (`code/eco.py`, `bio.py`, `cilia.py`, copied unchanged from `oroboro-metastasis-ecosystem-bio`):
- 24×24×24 voxel tank with seven mass-scaled organs and a shared circulation;
- simultaneous (snapshot) update of every cell each month;
- the v4 calibrated parameters are jointly varied per tank;
- Poisson mid-run shocks: inflammation, permeability shift, immune dip, seed wave and parameter jump;
- cilia carpet with strings, sourced organ physiology and cell shading;
- monthly delta reconciliation.

The arm configuration is CC_OFF / CC_ON: the full ecosystem plus the carpet, with the sponge off or on.

## 2. Injection layer (`code/wall.py`)
Each tank draws every candidate jointly from its own RNG stream, keyed by seed and k:
- inclusion ~ Bernoulli(0.5);
- if included, a dose or strength is drawn:
  - TM: dose ~ U(0,1);
  - EL: availability ~ U(−1, +1);
  - AS: strength ~ U(0,1);
  - RV: rate = U(0,1)/12 per month.

All included candidates act at the same time, every month, inside the same simultaneous update. Nothing runs sequentially. Their effects add on a log scale per channel, and each channel multiplies one model mechanism:

| Channel | Model mechanism multiplied |
|---|---|
| circ_clear | circulating-cell clearance probability `circ_clear_p` |
| dorm_clear | dormant-cell clearance `dorm_clear_p` (no candidate maps here directly) |
| immune | systemic and organ immune multiplier, which scales both clearances |
| wake | dormancy exit hazard `exit_p` (down = deeper dormancy) |
| col | colonisation acceptance `col_accept` (establishment) |
| perm | organ permissiveness (all organs; receptiveness / "soil") |
| detach | shedding multiplier `shed_mult` (static per tank) |
| levy | Levy-weighted signal sources (`sig_src_scale`, `sig_mass`) |
| homing, homing_sd, crowd | 3D landing: homing probability, homing scatter, crowding repulsion |
| sponge | sponge entry gates (only matters with the sponge on) |
| carpet | cilia sweep strength `c_sweep` |

**Paired design.**
- The baseline tank uses the same seed, the same base-parameter draws and the same shock schedule, but no injection.
- Preflight shows that a no-injection tank is bit-identical to `eco.run_tank`.
- Preflight also shows that every non-injected parameter and the shock schedule match within each pair.

## 3. Magnitudes (all assumptions)
- **TM and EL: β = 0.15 log-units per mapped channel at full dose**, i.e. a multiplier of e^(±0.15) ≈ ×0.86 or ×1.16.
  - This is one uniform weak prior for every candidate and channel.
  - It is **not** an effect size from any study. The sources give mechanism directions in cell or animal work, and none of them gives a number that could be transferred to this model.
- **Redox analog (EL):** elements with two or more non-zero oxidation states in PubChem (Mn, Fe, Cu, Se) also add 0.5·β·availability on the `levy` channel, as a ROS-like signal analog. This is a pure analog.
- **Astronomy analogs:** oscillator amplitude 0.3·strength (log-units); capture gain 0.5·strength; n-body −1·strength on homing_sd and crowd; nova ×(1+2s) on wake for 3 months; white dwarf ×(1−0.5s) on wake from τ onward.
- **Pop-ups:** each lasts 1–3 months, with intensity U(0.5, 1.5) times the base log-effect:

  | Pop-up | Base log-effect |
  |---|---|
  | fever_pulse | immune +0.3 |
  | hypoxia_pulse | wake +0.4 |
  | hormone_surge | perm +0.3 |
  | circadian_disruption | wake +0.2, immune −0.2 |
  | angiogenic_burst | col +0.3 |
  | signal_storm | levy +0.5 |
  | carpet_stall | carpet −0.7 |
  | sponge_flush | sponge −0.7 |

## 4. Direction mapping rules (from abstract wording to channel)

| Wording in the cited abstract | Channel and sign |
|---|---|
| inhibits migration / invasion / EMT / "suppresses metastasis" | detach − |
| inhibits angiogenesis / metastatic niche / fewer metastases in vivo | col − (niche: perm −) |
| enhances immune function / immunomodulation / NK or CD8 activity | immune + |
| induces apoptosis / captures circulating tumour cells | circ_clear + |
| inhibits proliferation / growth arrest | wake − |
| element required for proliferation (Fe, Cu) | wake + × availability |
| element required for metastasis (Cu) | col + × availability |
| element required for immune function (Zn, Se, Mg, Mn) | immune + × availability |
| store-operated Ca entry needed for migration (Ca, ANALOG) | detach + × availability |

Two channels were deliberately left neutral:
- **Resveratrol:** the cited abstract is about chemosensitisation. There is no chemotherapy in the model, so only its EMT direction is mapped.
- **Fe:** the abstract says iron has "a role in metastasis" without a direction, so col is not mapped.

## 5. Per-candidate table
See `CANDIDATES.csv`, which gives each candidate's channels, signs, dose law, evidence phrase, sources and PubChem properties.

## 6. Uncertainty rules
- **Redstone torch.** This is the v4 `update_sequence.torch`, used unchanged and read-only, with its log written only here. It runs:
  1. every month, when any effective probability (circ_clear_p, dorm_clear_p, col_accept, sponge gates) leaves [0, 1] or becomes non-finite, or the blood-signal field becomes non-finite;
  2. once per tank, when included candidates push one channel in opposite directions (a "conflicting mapping"); the resolution is log-additive, followed by the torch;
  3. after any monthly reconciliation mismatch;
  4. on every parameter-jump shock (inherited behaviour).
- **fixSyntax** (`code/fixsyntax.py`, a documented stand-in). It handles:
  - repair of the loose spec file's text (comments, quotes, trailing commas);
  - alias and direction-word normalisation; unknown channels and duplicate IDs are dropped;
  - a labelled neutral default for any invalid entry;
  - a multiplier plausibility band of [0.1, 10];
  - clamping of the homing probability to [0, 1].

  Numeric checks then go through the v4 torch.

Every event is logged in `TORCH_FIXSYNTAX_LOG.jsonl.gz` and counted in `TORCH_FIXSYNTAX_LOG.md`.
