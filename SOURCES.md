# SOURCES

> Speculative architecture-testbed modelling. No clinical claims. Traditional-medicine entries are model inputs, not recommendations.

All bibliographic records below were retrieved from NCBI PubMed E-utilities (esearch/esummary/efetch) on 2026-11-28; the raw search results are in `sources/pubmed_search_raw.json`, the selected records in `sources/selected_meta.json`, and the abstracts actually read for the mechanism mapping in `sources/abstracts_selected.txt`. **Only the abstracts were used** to set mechanism *directions*. No effect size was taken from any source: every magnitude is a uniform weak prior (MAPPING.md).

## Candidate sources (PubMed)

| Candidate | First author, year | Title | Journal | PMID | PMC (open full text) |
|---|---|---|---|---|---|
| curcumin | Wang Y 2020 | The roles of curcumin in regulating the tumor immunosuppressive microenvironment. | Oncol Lett | 32256807 | PMC7074405 |
| curcumin | Zoi V 2024 | The Role of Curcumin in Cancer: A Focus on the PI3K/Akt Pathway. | Cancers (Basel) | 38672636 | PMC11048628 |
| berberine | Xiong RG 2022 | Anticancer Effects and Mechanisms of Berberine from Medicinal Herbs: An Update Review. | Molecules | 35889396 | PMC9316001 |
| artemisinin_DHA | Dai X 2021 | Dihydroartemisinin: A Potential Natural Anticancer Drug. | Int J Biol Sci | 33613116 | PMC7893584 |
| ginsenoside_Rg3 | Oh HM 2022 | Experimental Evidence for the Anti-Metastatic Action of Ginsenoside Rg3: A Systematic Review. | Int J Mol Sci | 36012338 | PMC9409359 |
| ginsenoside_Rg3 | Xia J 2022 | Versatile ginsenoside Rg3 liposomes inhibit tumor metastasis by capturing circulating tumor cells and destroying metastatic niches. | Sci Adv | 35148178 | PMC8836824 |
| EGCG | Singh BN 2011 | Green tea catechin, epigallocatechin-3-gallate (EGCG): mechanisms, perspectives and clinical applications. | Biochem Pharmacol | 21827739 | PMC4082721 |
| resveratrol | Brockmueller A 2024 | Resveratrol as sensitizer in colorectal cancer plasticity. | Cancer Metastasis Rev | 37507626 | PMC11016130 |
| baicalin | Wang J 2024 | Multiple roles of baicalin and baicalein in the regulation of colorectal cancer. | Front Pharmacol | 38375035 | PMC10875017 |
| triptolide | Reno TA 2015 | Triptolide Inhibits Lung Cancer Cell Migration, Invasion, and Metastasis. | Ann Thorac Surg | 26298168 | PMC4630145 |
| astragalus_APS | He Z 2024 | Anticancer Mechanism of Astragalus Polysaccharide and Its Application in Cancer Immunotherapy. | Pharmaceuticals (Basel) | 38794206 | PMC11124422 |
| mistletoe_VA | Oei SL 2019 | Mistletoe and Immunomodulation: Insights and Implications for Anticancer Therapies. | Evid Based Complement Alternat Med | 31118962 | PMC6500636 |
| Fe | Torti SV 2013 | Iron and cancer: more ore to be mined. | Nat Rev Cancer | 23594855 | PMC4036554 |
| Cu | Ge EJ 2022 | Connecting copper and cancer: from transition metal signalling to metalloplasia. | Nat Rev Cancer | 34764459 | PMC8810673 |
| Zn | Wessels I 2017 | Zinc as a Gatekeeper of Immune Function. | Nutrients | 29186856 | PMC5748737 |
| Se | Avery JC 2018 | Selenium, Selenoproteins, and Immunity. | Nutrients | 30200430 | PMC6163284 |
| Mg | Lötscher J 2022 | Magnesium sensing via LFA-1 regulates CD8(+) T cell effector function. | Cell | 35051368 | none (abstract on PubMed only) |
| Ca | Yang S 2009 | Orai1 and STIM1 are critical for breast tumor cell migration and metastasis. | Cancer Cell | 19185847 | none (abstract on PubMed only) |
| Mn | Lv M 2020 | Manganese is critical for antitumor immune responses via cGAS-STING and improves the efficacy of clinical immunotherapy. | Cell Res | 32839553 | PMC7785004 |

## Element properties

- PubChem periodic table, CSV download `https://pubchem.ncbi.nlm.nih.gov/rest/pug/periodictable/CSV` (saved as `sources/pubchem_periodictable.csv`, retrieved 2026-11-28): atomic number, electronegativity, oxidation states, group block for Mg, Ca, Mn, Fe, Cu, Zn, Se.

## Inherited model inputs (unchanged)

- v4 calibrated parameters and public targets: `/workspace/oroboro-multidb-sim-v4` (MSK-MET calibration; metsDB, TCGA, SEER, MetMap comparisons). Read-only.
- Organ physiology (ICRP 89 masses and blood flow, pO2, stiffness, capillary type, resident immune cells), cilia beat frequencies: see `prior_docs/SOURCES.md` (copied from the eco-bio run).

## Astronomy analogs and random pop-ups

- No biological source. They are labelled pure analogs; the only physical number used is the synodic month (29.530589 days) for the lunar oscillator and a mean calendar month of 30.436875 days.

## Oroboro method sources consulted for the uncertainty rules

- `/workspace/oroboro-multidb-sim-v4/code/update_sequence.py` (redstone torch = validate/autocorrect; used unchanged, read-only).
- `/workspace/oroboro-method/METHOD.md` section 7 and `/workspace/oroboro-method/repos/Oroboro/consciousness-mapping/Operational_Update_Sequence.md` (quick fix -> UPDATE ALL -> undo -> Timestamp -> do it again -> syntax to autocorrect). No standalone fixSyntax implementation was found in `oroboro-method/repos` or `oroboro-research`; `code/fixsyntax.py` is a documented stand-in.
- Background note added during the run: `launcher/knowledge/state_archive_potato.md` (interpretation only; its linked discussion was not reviewed).
