# SOURCES — bio-grounded organ environment

Every organ property in `params/organ_properties.json` is listed here with its source key. I opened each page or PDF during this run, on 2026-11-28 (MT), and checked the quoted numbers against the text. Local text copies are in `sources/`; the ICRP PDF itself is left out of the zip because of its size.

Values marked **PROXY**, **NONE** or **ASSUMPTION** in the JSON have no direct measurement behind them. They are listed at the end of this file.

| Key | Reference | URL | What was used |
|---|---|---|---|
| [CARREAU2011_T2] | Carreau A, El Hafny-Rahbi B, Matejuk A, Grillon C, Kieda C. *Why is the partial oxygen pressure of human tissues a crucial parameter? Small molecules and hypoxia.* J Cell Mol Med 15(6):1239–1253 (2011). doi:10.1111/j.1582-4934.2011.01258.x | https://pmc.ncbi.nlm.nih.gov/articles/PMC4373326/ | Table 2 tissue pO2 (mmHg): brain 33.8±2.6; lung 42.8; liver 40.6±5.4; skin dermal papillae 24±6.4 (sub-papillary plexus 35.2±8, superficial 8±3.2); bone marrow 48.9±4.5; venous blood 40 (proxy for lymph node and peritoneum) |
| [MCKEOWN2014] | McKeown SR. *Defining normoxia, physoxia and hypoxia in tumours — implications for treatment response.* Br J Radiol 87:20130676 (2014). doi:10.1259/bjr.20130676 | https://pmc.ncbi.nlm.nih.gov/articles/PMC4064601/ | Cross-check only (Table 2 normal-tissue medians: brain 26.0, lung 42.8, liver 30.0 mmHg). Not used in the model. |
| [ICRP89_T2_40] | ICRP (2002). *Basic Anatomical and Physiological Data for Use in Radiological Protection: Reference Values.* ICRP Publication 89, Ann ICRP 32(3–4). Table 2.40 | https://psec.uchicago.edu/Simulation/icrpp89.pdf (publisher page: https://icrp.org/publication.asp?id=icrp+publication+89) | Adult male regional blood flow, % of cardiac output: brain 12; liver 6.5 arterial / 25.5 total; bronchial 2.5; skin 5.0; skeleton 5.0 (red marrow 3.0); lymph nodes 1.7; large intestine 4.0 |
| [ICRP89_T2_8] | ICRP Publication 89, Table 2.8 (same document) | same | Adult male masses (g): brain 1450; liver 1800; lung with blood 1200 (tissue only 500); skin 3300; active marrow 1170 |
| [ICRP89_T2_15] | ICRP Publication 89, Table 2.15 (same document) | same | Mass of "fixed" lymphatic tissue, adult male: 730 g |
| [HENNIGS2021] | Hennigs JK, Matuszcak C, Trepel M, Körbelin J. *Vascular Endothelial Cells: Heterogeneity and Targeting Approaches.* Cells 10:2712 (2021). doi:10.3390/cells10102712 | https://pmc.ncbi.nlm.nih.gov/articles/PMC8534745/ | "A discontinuous endothelium can be found in sinusoids from liver, bone marrow and spleen"; the blood–brain barrier as a specialised endothelium |
| [MASSAGUE2016] | Massagué J, Obenauf AC. *Metastatic colonization by circulating tumour cells.* Nature 529:298 (2016). doi:10.1038/nature17038 | https://pmc.ncbi.nlm.nih.gov/articles/PMC5029466/ | "Circulation patterns dictate the first capillary bed that CTCs will encounter … venous circulation leads to the right cardiac ventricle and on to the lungs, whereas the mesenteric venous system from the gut first drains into the liver"; liver and bone-marrow sinusoids (fenestrated, discontinuous basal lamina) vs lung tight junctions vs brain BBB; metastatic inefficiency (0.02% of portal-injected melanoma cells formed liver macrometastases) |
| [GUIMARAES2020_S1] | Guimarães CF, Gasperini L, Marques AP, Reis RL. *The stiffness of living tissues and its implications for tissue engineering.* Nat Rev Mater (2020). doi:10.1038/s41578-019-0169-1. Supplementary Table S1 | https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41578-019-0169-1/MediaObjects/41578_2019_169_MOESM1_ESM.pdf | Brain AFM 0.4–3.0 kPa (mouse), human MRE shear 1–3 kPa; human lung AFM 1.96 kPa; human liver SWE 4.0–6.5 kPa; human skin SWE 60–130 kPa |
| [JANSEN2015] | Jansen LE, Birch NP, Schiffman JD, Crosby AJ, Peyton SR. *Mechanics of intact bone marrow.* J Mech Behav Biomed Mater 50:299 (2015). doi:10.1016/j.jmbbm.2015.06.023 | https://pmc.ncbi.nlm.nih.gov/articles/PMC4554886/ | Intact (porcine) marrow effective Young's modulus 0.25–24.7 kPa at 35 °C |
| [NECKSWE2017] | *Shear wave elastography parameters of normal soft tissues of the neck.* Biomed Pap Med Fac Univ Palacky Olomouc (2017). doi:10.5507/bp.2017.024, PMID 28546639 | https://pubmed.ncbi.nlm.nih.gov/28546639/ | Normal cervical lymph node 9.5 ± 4.6 kPa (128 healthy volunteers) |
| [SOLASS2016] | Solass W, Horvath P, et al. *Functional vascular anatomy of the peritoneum in health and disease.* Pleura Peritoneum 1:145 (2016). doi:10.1515/pp-2016-0015 | https://pmc.ncbi.nlm.nih.gov/articles/PMC6328070/ | Peritoneal surface area approximates skin (1.5–2 m²). This is the reason peritoneal geometry stays schematic. |
| [GUAN2025] | Guan F, Wang R, et al. *Tissue macrophages: origin, heterogeneity, biological functions, diseases and therapeutic targets.* Signal Transduct Target Ther 10:93 (2025). doi:10.1038/s41392-025-02124-y | https://pmc.ncbi.nlm.nih.gov/articles/PMC11889221/ | Kupffer cells "approximately 80% to 90% of the resident macrophage population"; large peritoneal macrophages predominate at steady state; Langerhans cells; microglia |
| [GAO_RADAEVA] | Gao B, Radaeva S. *Natural killer and natural killer T cells in liver fibrosis.* Biochim Biophys Acta 1832:1061 (epub 2012). doi:10.1016/j.bbadis.2012.09.008 | https://pmc.ncbi.nlm.nih.gov/articles/PMC3552008/ | "human liver lymphocytes are approximately 30–50% NK cells" |
| [AEGERTER2022] | Aegerter H, Lambrecht BN, Jakubzick CV. *Biology of lung macrophages in health and disease.* Immunity 55:1564 (2022). doi:10.1016/j.immuni.2022.08.010 | https://pmc.ncbi.nlm.nih.gov/articles/PMC9533769/ | "the upper lobe of the human lung already contains 1.5 × 10^9 AMs" |

Targets (unchanged from v4): MSK-MET organ involvement and first-site shares, incidence anchors, T_DTC, T_EVER_DORM and multi-organ fractions, as recorded in `../oroboro-multidb-sim-v4/data/targets/targets.json` together with their v4 provenance notes.

## Proxies, missing values and assumptions (no direct measurement)
- Lymph node and peritoneal **pO2**: no human tissue value was found in this pass. Both use venous blood, 40 mmHg [CARREAU2011_T2], as a proxy.
- **Peritoneum** has no ICRP blood flow or mass. In the model it is reached only by a transcoelomic route (direct shedding), not through the blood. Its signal uptake from blood uses large-intestine flow (4.0% CO) as a proxy. Its ellipsoid stays at the schematic size, and its niche slots use the median organ mass.
- Peritoneal **ECM stiffness**: no value was found, so it uses the median of the other six organs (3.9 kPa).
- **Stiffness** values come from different modalities (AFM, SWE, MRE, rheology) and species. The model uses only their log-scale order, rescaled to 0–1.
- The **resident-immune score** (0/1/2) is an ordinal assumption built from the qualitative facts above. No source gives cross-organ tumour-cell killing rates.
- The **"bone"** organ is the red-marrow compartment, where skeletal metastases seed, not mineralised bone (GPa).
- The **lymph node** organ is reached by the lymphatic route; its share is a free coupling.
- All **free coupling strengths** (`f_lung`, `f_liver`, `e_sin`, `e_bbb`, `r_lymph`, `r_perit`, `b_o2`, `g_imm`, `a_perm`) are fitted, not measured. See `params/bio_couplings_tuned.json` and MAPPING.md.

## Carpet construct (cilia), added 2026-11-28 after steering. OROBORO CONSTRUCT, loosely grounded

I checked author lists, journals and volumes against NCBI eutils (esummary). I checked the quoted values against the abstract or full text saved in `sources/`. Where only the abstract could be retrieved, I say so.

- **RUTLAND1982**: Rutland J, Griffin WM, Cole PJ. *Human ciliary beat frequency in epithelium from intrathoracic and extrathoracic airways.* Am Rev Respir Dis 1982;125(1):100–5. PMID 7065498, doi:10.1164/arrd.1982.125.1.100. https://pubmed.ncbi.nlm.nih.gov/7065498/
  - Used: mean ± SD beat frequency of 14.0±1.5 (nasal), **14.2±1.3 (tracheal)**, 14.3±1.5 (lower-lobe bronchial) and 10.3±1.0 Hz (subsegmental). These are from the abstract. I used the tracheal value for the lung carpet's F0 and FSD.
- **BUSTAMANTE2017**: Bustamante-Marin XM, Ostrowski LE. *Cilia and Mucociliary Clearance.* Cold Spring Harb Perspect Biol 2017;9:a028241. PMC5378048. https://pmc.ncbi.nlm.nih.gov/articles/PMC5378048/
  - Used: cilia "beat in metachronal waves"; mucus is propelled "in a cephalad direction"; "basal CBF ranges between 10 and 20 Hz … clearance velocity of ∼5.5 mm/min"; "Actin bridges, connecting neighboring basal bodies". This last point is the grounding for the hair-to-hair string. Full text: `sources/PMC5378048.txt`.
- **TILLEY2015**: Tilley AE, Walters MS, Shaykhiev R, Crystal RG. *Cilia dysfunction in lung disease.* Annu Rev Physiol 2015;77:379–406. PMC4465242. https://pmc.ncbi.nlm.nih.gov/articles/PMC4465242/
  - Used: the mucociliary escalator moves "from the lower respiratory tract cephalad". Beat frequency "is affected by age, exercise and environmental stimuli such as cigarette smoke". This loosely grounds the slowing of the carpet under inflammation shocks; the 0.3 factor itself is an assumption.
  - Not used for any frequency number.
- **OCALLAGHAN2012**: O'Callaghan C, Sikand K, Chilvers MA. *Analysis of ependymal ciliary beat pattern and beat frequency using high speed imaging: comparison with the photomultiplier and photodiode methods.* Cilia 2012;1:8. PMC3555703. https://pmc.ncbi.nlm.nih.gov/articles/PMC3555703/
  - Used: in rat brain slices at 37 °C, high-speed video gave a mean of **36.4 Hz (95% CI 34–39.5)**. This is from the abstract (`sources/PMC3555703.txt`). It is a RODENT PROXY for the brain carpet's F0.
- **SCOPULOVIC2022**: Scopulovic L, Francis D, Pandzic E, Francis R. *Quantifying cilia beat frequency using high-speed video microscopy: Assessing frame rate requirements when imaging different ciliated tissues.* Physiol Rep 2022;10:e15349. PMC9178357. https://pmc.ncbi.nlm.nih.gov/articles/PMC9178357/
  - Used: mouse ependyma at 37 °C, **34.2 ± 9.0 Hz**; mouse airway at 37 °C, 19.2 ± 7.2 Hz. The SD of 9.0 is the per-hair spread for the brain carpet. Full text: `sources/PMC9178357.txt`.
- **SPASIC2017**: Spasic M, Jacobs CR. *Primary cilia: Cell and molecular mechanosensors directing whole tissue function.* Semin Cell Dev Biol 2017;71:42–52. PMC5922257. https://pmc.ncbi.nlm.nih.gov/articles/PMC5922257/
  - Used: primary cilia are "immotile … extending from the surface of nearly every mammalian cell". Mechanical deflection of the cilium starts signalling. This is the basis for the sensory carpets with f = 0 (abstract).
- **NAULI2013**: Nauli SM, Jin X, AbouAlaiwi WA, El-Jouni W, et al. *Non-motile primary cilia as fluid shear stress mechanosensors.* Methods Enzymol 2013;525:1–20. PMC4096622. https://pmc.ncbi.nlm.nih.gov/articles/PMC4096622/
  - Used: primary cilia act as fluid-shear mechanosensors. This is the basis for the "sense" effect (abstract).

**Not sourced; these are assumptions:**
- All coupling strengths: K_hh, alpha (π/4), K_oo, noise, c_sweep, c_hold and c_sense.
- Brain carpet coverage of 0.2. The ependyma lines only the ventricles.
- The organ-to-organ tethers, which are a pure construct.
- The 24 hairs per organ.
- The time compression: 25 × 2 ms of carpet time per model month.
