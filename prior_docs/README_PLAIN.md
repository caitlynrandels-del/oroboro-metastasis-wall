# README_PLAIN: what this is, in plain words

**What it is.** This is a copy of the 3D metastasis "ecosystem" simulation in which the seven organs (bone, lung, liver, lymph nodes, brain, skin, peritoneum) were given **real, sourced body properties** instead of made-up ones:
- oxygen level and blood flow;
- organ size (mass sets the organ's volume in the 3D tank);
- capillary type and how stiff the tissue is;
- how strong the resident immune cells are;
- the order in which blood reaches each organ: veins → lung first; gut → liver first.

Sources are in SOURCES.md, and how each property is used is in MAPPING.md. The whole thing was run **through the Oroboro launcher (`oro`)**; LAUNCHER_NOTE.md says honestly what ran how.

**Added after the original request, at Caitlyn's steering:**
- A **ciliated "carpet" with "strings".** Each organ is lined with hair-like cilia. Lung airway cilia beat at about 14 Hz; brain ependymal cilia at about 36 Hz (a rodent value). Other organs have still, sensing cilia. The hairs are tied to their neighbours by "strings", so their beats form travelling waves; organs are tied to each other by "tethers". The hairs can sweep cells away, hold them, or sense flow. This is an **Oroboro construct, only loosely grounded**.
- **Cell shading** (PROVISIONAL). Every cell, and every 3D voxel, is coloured each month: dark (gone), quiet (dormant), active (stirring), overt (a lesion). See CELL_SHADING.md.

**What came out** (details and confidence intervals in RESULTS_SUMMARY.md):
1. Real physiology barely changed **how often** cells form lesions (paired differences within about ±1 percentage point). It did change **where** they go: colorectal got better, breast and prostate got worse. Overall it matched the published targets slightly worse than the schematic version, and on held-out first-site shares the bio version is worse than both v4 and the schematic. The older, simpler v4 still fits best.
2. All the "architecture" effects found before (shocks, sponge, simultaneous updating) came out the same, so those conclusions hold up.
3. The cilia carpet clears cells: about 3 percentage points fewer tanks with lesions. It shifts seeding away from the lung toward the brain. This needs the hair-to-hair strings. The organ-to-organ tethers did nothing measurable.
4. Shading: "active" dormant cells become lesions about 8 times faster per month than "quiet" ones. The brain has the most active cells.

**This is a speculative modelling testbed. It says nothing about any patient or treatment.**

**Where things are:**
- `charts/` (01–23);
- `data/analysis/*.csv`;
- `midi/` (outcome and carpet MIDI, plus binary state words);
- `viewer/index.html` (3D view; `launcher/oro serve viewer`);
- `launcher/logs/` (proof of the launcher runs).

Two very large tables are on the box but **not in the zip** (size cap):
- `data/eco_sampled_params_all_arms.csv.gz`
- `data/eco_tanks_all_arms.csv.gz`

The raw run pickles (`data/runs/`) are also on the box only.
