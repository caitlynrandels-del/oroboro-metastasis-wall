# CELL_SHADING.md — cell shading in the bio-grounded metastasis ecosystem (PROVISIONAL)

Speculative architecture-testbed modeling only. No clinical claims.

## Origin
This is adapted from the epilepsy testbed's provisional definition (`../oroboro-epilepsy-sim/CELL_SHADING.md`). That file records that no existing Oroboro definition of "cell shading" was found. It reads "cell shading" in the cel-shading (toon-rendering) sense: continuous tone is quantised into a few flat bands. **The definition below is therefore PROVISIONAL.** If Caitlyn has her own definition, it should replace this one.

The schematic ecosystem (`../oroboro-metastasis-ecosystem`) and v4 had **no** cell shading. In this copy, shading was added on 2026-11-28 at the user's request.

## Definition (code: `code/eco.py`, `shade_of`, `band_of`, `Tank.shade`)
Every cell carries a **continuous shade** s ∈ [0, 1], made of a state tone plus an activity highlight. Shade and band are recomputed for every cell at the end of every month.

| State | Shade s |
|---|---|
| cleared or lost | 0 |
| held in the sponge | 0.15 |
| circulating (in transit) | 0.30 |
| dormant | 0.25 + 0.3·(1 − depth) + 0.2·[exit or fail attempt this month] |
| overt lesion | 0.75 + 0.25·min(1, lesion mass / mass_K) |

Dormancy depth starts at 0.8. An exit attempt multiplies it by 0.5, and a failed colonization attempt adds 0.2 (v4 parameters).

The shade is cut into **four cel bands** at s = 0.2 / 0.4 / 0.7:

| Band | Name | Meaning (metastasis reading) |
|---|---|---|
| 0 | **dark** | cleared, lost, or held in the sponge (absent from tissue) |
| 1 | **quiet** | deep dormancy, or circulating in transit |
| 2 | **active** | "micrometastatic / proliferating attempt": a dormant cell that is shallow (depth ≤ 0.5) or made an exit or fail attempt this month |
| 3 | **overt** | colonized lesion |

**Per-voxel shade.** Each organ voxel on the 24³ grid takes the brightest band among the settled (dormant or overt) cells inside it. Empty organ voxels are dark.

## Where shading enters the model
1. **State.** `band` is a per-cell column, and `shade_n` / `shade_mean` / `vox_band` are per-organ monthly rasters.
2. **Events.** Each Levy-weighted event (clear, detach, fail, colonize, exit, sweep) is booked to the band the cell had at the start of that month (`levy_band`). Newly shed cells count as quiet.
3. **Reconciled observables.** Every month the shade-band counts and the shade sums of the whole tank must equal the sum over the K = 4 parts, and the Levy weight summed over bands must equal the Levy total. Failures are counted in `shade_recon_bad`. In preflight, the shade and voxel-band rasters are identical between whole and decomposed (K = 4) runs.
4. **Transitions.** Month-to-month band transitions are counted per organ (from band, or "new", to band).
5. **Binary / MIDI.** Each organ's monthly state word in `midi/*_states.txt` gains 2 bits for its brightest band (00 dark, 01 quiet, 10 active, 11 overt). Each MIDI file gains one "shade" track per organ: pitch = organ pitch + 24 + 3 × brightest band, velocity = mean shade of the organ's cells.
6. **Feedback: none.** Shading is observational. Outcomes are bit-identical with and without it. This was checked during development (see ITERATION_LOG.md) against the pre-shading code on 4 arms (A_OFF, C_ON, CC_ON, D_OFF) × 5 types × 2 seeds, across sync, decomposed and async runs: the run signatures were identical. Shading draws no random numbers.

## Results
See RESULTS_SUMMARY.md §Shading, charts 20–23 and `data/analysis/shade_*.csv`.
