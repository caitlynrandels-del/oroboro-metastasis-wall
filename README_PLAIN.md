# README_PLAIN: what the "wall" run was and what it showed

> Speculative computer modelling only. This is not medical information, it makes no clinical claims, and nothing here is advice. The herbs and minerals in the run are inputs to a model, set by an assumption, not recommendations.

## What this run was
A computer model of cancer cells spreading through a small 3D "body" with seven organs, a shared bloodstream and a protective lining of tiny moving hairs (the cilia carpet). To test many ideas at once, the run threw 24 different inputs at the model together: 10 plant-based compounds, 7 minerals, 6 sky-pattern analogies (orbits, a collapsing star and so on) and a set of random sudden events (fever, hormone surge, and similar).

Every simulated body was run twice with the same random starting point: once without the inputs and once with a random mix of them. Comparing the two copies shows what the inputs changed. In total there were 15,000 such pairs, plus 2,000 pairs per sponge setting where every input was switched on at full strength, plus extra runs that tested a "memory" of earlier cell arrivals in each spot and the timing of when inputs are present.

## The main findings, in plain words
- **Overall, the mix lowered the chance of visible tumours in the model.** The share of simulated bodies with a visible tumour at the end fell from 18.96% to 13.52% (a drop of about 5.4 percentage points, 95% range 5.1 to 5.8). The share with no cells left at all rose from 52.7% to 57.6%.
- **Where all 24 inputs were on at full strength** the share with visible tumours fell from 24.1% to 3.2% (sponge off) and from 13.7% to about 1% (sponge on).
- **Which inputs made a lasting difference (the ones that "stuck")?** These held up statistically and in both halves of the data: ginsenoside Rg3, artemisinin (DHA), curcumin, EGCG, astragalus, mistletoe, and the minerals Mn, Mg and Se. Rg3 and artemisinin were the strongest, acting on tumour count, leftover dormant cells and cell clearance together. Curcumin and EGCG mainly lowered the chance of any visible tumour. The mineral and astragalus entries mainly raised clearance and lowered the leftover dormant pool. Exact numbers with ranges are in RESULTS_SUMMARY.md, section 3.
- **Two inputs went the wrong way in the model:** copper (raises tumour counts) and one sky-pattern analogy (gravitational capture, raises tumour counts). Calcium raised the dormant count slightly.
- **Hide or clear?** An input can lower visible tumours while leaving a hidden dormant reserve ("hide"), or it can also reduce that reserve ("purge"). In the model, Rg3, artemisinin, curcumin, astragalus and Mn did both (purge). EGCG lowered visible tumours by making colonisation harder but left the dormant reserve unchanged. Mistletoe showed the "hide" pattern. Se and Mg cleared the dormant reserve without clearly changing visible tumours.
- **Timing matters.** In the timing test, the eight blocker inputs lowered tumour chances even when they only started at month 97 of 120, but the effect was much smaller than when they were present from the start (chance of tumour down by 14.2 points when present all 120 months versus 2.7 points when present only for the last 24). Because those eight were picked from the main results, treat the sizes as a guide to timing only.
- **The "memory" of earlier arrivals in a spot changed almost nothing** at the strength assumed here.
- **Most pairs did not change at all.** Only 6.3% of pairs differed in whether a tumour appeared, and the candidates together explain only a small part of the variation. Most of the outcome is set by the starting random draw.

## Important cautions
- The strength of every input was set by one assumed small number, and the direction of each came from reading study summaries. So the run shows how those assumptions travel through the model. It is not a measurement of how big any real effect would be.
- No single input moved the chance of a visible tumour by more than about 4.4 points (the largest was Rg3); only the all-inputs-on arm produced large changes.
- Nothing failed. The checks that confirm the cell counts add up (3.6 million of them) all passed.

## Where to look
- `RESULTS_SUMMARY.md`: all the numbers with ranges.
- `charts/`: 18 pictures (start with 01, 15, 16 and 18).
- `midi/`: four before/after pairs turned into sound files, with text state files.
- `MAPPING.md`, `CANDIDATES.csv`, `SOURCES.md`: how each input was set and where it came from.
- `TORCH_FIXSYNTAX_LOG.md` and `.jsonl.gz`: the log of every automatic range check and text repair.
- `ITERATION_LOG.md`: the step-by-step record of how the run was carried out.
