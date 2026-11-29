# Background knowledge: niche state archive (the "potato" framing)

Status: background reference only. It informs interpretation and analysis and
does not change parameters or the structure of active runs.
Speculative computational modelling only; no clinical claims.

## Core idea
What a cell is doing is only part of the missing link. The other part is a ledger:
where the cell settled, what conditions were present when it arrived, and how the
local environment recorded and preserved that state.

- Analogy: a potato is a local storage organ. It physically archives the conditions
  of the patch of ground it grew in (nutrients, moisture, stress, history) and holds
  them quietly until conditions trigger growth.
- Model counterpart: the dormant reservoir. Disseminated cells settle into a tissue
  niche and remain as a latent record of past dissemination. Post-settling barriers
  (the sponge and maintenance layers) hold back visible outgrowth without clearing
  the stored seeds.
- A niche and cell pair is a localized state archive. It encodes receptiveness,
  prior exposure and micro-environmental history.
- Long-range signals (Levy-weighted) indicate activity somewhere. Unobserved space
  is unmonitored state space. The local substrate is where residual memory lives.
- Damping downstream growth alone leaves the archive intact. An effective
  interloper has to do one of two things upstream: raise the establishment
  threshold or lower organ receptiveness, or disrupt and clear stored dormant seeds
  before the niche locks them in.

## Testable framings (computational and conceptual only)
1. State-history encoding. Compare a niche that has prior sub-threshold encounters,
   or a local repair or heat history, with a pristine niche of the same baseline
   receptiveness. Does it behave differently on a second arrival?
   Suggested observable: second-arrival establishment probability, conditioned on
   niche history.
2. Threshold versus archive clearance. Classify each intervention as one of:
   - "hide": overt colonies go down while the dormant count stays flat;
   - "overwrite or purge": the establishment threshold shifts, or dormant cells
     are cleared.
   Suggested observables: the joint change in overt counts and dormant-reservoir
   size, and the size of the reservoir after the intervention is withdrawn.
3. Perturbation timing. When can an interloper no longer block new "soil storage"
   because the reservoir has already stabilized?
   Suggested observable: intervention effect as a function of start month, and the
   month at which the effect on reservoir size falls below the precision threshold.

## Mapping to existing constructs
- dormant reservoir / reservoir_any: the stored archive.
- sponge, maintenance layers: suppress the archive without clearing it ("hide").
- niche lock, frozen dormant pool (locked edges): the archive locked in.
- cell shading: quiet = archived; active and overt = archive expressed;
  dark = cleared.
- redstone torch and fixSyntax: unchanged; they still apply to any parameter edits
  this framing suggests.

## Reference
- User-provided discussion link (not reviewed here; context only):
  https://share.gemini.google/qWQOZj1jK5Ur
