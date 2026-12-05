# oroboro-metastasis-wall

Wide-variable ("wall") run of a concurrent three-dimensional stochastic model of metastatic dissemination.

> **Speculative computational modelling only. No clinical claims.** Traditional-medicine entries, elements and astronomy analogs are model inputs with one assumed weak prior; they are not recommendations and not evidence of benefit.

## What this is

15,000 paired simulated bodies (same seed, with and without a joint set of 24 candidate inputs) across five cancer types, with the sponge compartment off and on, plus an all-inputs-on arm, a "history ledger" extension, and a timing sweep. The model is the bio-grounded 24x24x24 seven-organ ecosystem with a ciliated-lining layer, per-cell shading, and the update-sequence validator ("redstone torch") and syntax auto-fix ("fixSyntax") checks.

Start here:

- `README_PLAIN.md`: plain-language summary of what was run and what it showed.
- `RESULTS_SUMMARY.md`: every number, with 95% intervals.
- `MAPPING.md`, `CANDIDATES.csv`, `SOURCES.md`: how each input was mapped to model channels and where the direction came from.
- `ITERATION_LOG.md`, `TORCH_FIXSYNTAX_LOG.md`: how the run was assembled and the validator counts.
- `charts/`: 18 charts (SVG wrappers with the PNG embedded).
- `viewer/index.html`: self-contained results viewer.
- `data/analysis/`: analysis CSV/JSON used by the summary.
- `code/`, `params/`, `launcher/`: model, analysis and run code, parameter files, and the launcher job and logs.
- `prior_docs/`: earlier versions of the docs carried over from the previous run folder.
- `SKIPPED_FILES.md`: what was left out and why.

## Important notes

- **Unused predator files.** `params/predator.json5` and `params/predator_arms.json5` are present in the folder but are read by no code in this run. **No predator arm was run**, and none of the results here involve one. `launcher/knowledge/claude_share_predator_carpet.md` is background notes only.
- **Effect sizes reflect assumed strengths**, so they show which channels carry through the model, not real-world potency.
- Most of the outcome in each pair is already set by the starting random draw (only about 6% of pairs flip), so the candidate effects are small relative to baseline variation.
- Raw run dumps (`data/runs/*.pkl`, event logs), `.mid` files and the compressed validator log were not uploaded (see `SKIPPED_FILES.md`). The MIDI state text files and the encoding summary are included.

## Copyright / License
Copyright (c) 2026 Caitlyn Connor Randels. All rights reserved.

Viewing and interacting with the site at https://ccrandels.com/ is permitted. Copying, modifying, redistributing, or reusing the code, design, data, or concepts (including Oroboro, Orb logic, Unified System, and RMF) without written permission is prohibited.
