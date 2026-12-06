# A. Public and obtainable sources of full centrifugal-pump curves (η(Q), H(Q))

Research date: 2026-12-06. Every claim below was checked against a live source (URL given). **UNVERIFIED** marks claims that could not be confirmed.

**Bottom line:** no free, large, machine-readable, redistributable dataset of full η(Q) curves exists.
- The large public databases (DOE CCMS, 27,800 records; HI ER) hold BEP flow and BEP head, impeller diameter, speed and PEI. They hold **no curves and no efficiency**.
- The open datasets that do have curves are small:
  - TUdatalib 3435: 296 pump types, fitted coefficients.
  - solaR `pumpCoef`: 124 Grundfos SP rows, fitted coefficients.
  - Redawn PAT database: 34 pumps; release not confirmed.
- Manufacturer catalogs are the only large curve source, and their terms forbid redistribution.

---

## 0. Already-known sources: confirmed and extended

### 0.1 TU Darmstadt, TUdatalib handle 3435 (confirmed)

| Item | Finding | Source |
|---|---|---|
| Title | "Pump System Test Instances and Electronical Pump Catalogues" | https://tudatalib.ulb.tu-darmstadt.de/handle/tudatalib/3435 |
| DOI / date / licence | 10.48328/tudatalib-833; 2022-04-22; CC BY 4.0 | same page |
| Authors | T. M. Müller, M. Meck, J. Neumann, P. Leise, T. C. Meck, P. F. Pelz (TU Darmstadt, Fluid Systems group; AiF project 19725N) | same page |
| Files | `ReadMe.txt` (14 KB; describes the CSV columns); `standardised_chemical_pumps.csv` (20.9 KB); `pressure_booster_pumps_for_buildings.csv` (39.6 KB); `test_case_cooling_circuit.json`; `test_case_booster_stations_buildings.json`. The page text mentions "three .csv files" but only two CSVs are listed. The third (test-rig pumps) may be inside one of these files (UNVERIFIED) | same page |
| Content | 296 pump types: standardised chemical pumps, booster pumps for high-rise buildings, test-rig pumps with frequency converters. Gives pump types, "characteristic curves" and "possible purchase prices" | same page |
| How curves were fitted | Δp(q,n) = Σ_{m=0..2} α_m q^(2−m) n^m (quadratic), following Ulanicki et al. 2008. Power p(q,n) = Σ_{m=0..3} β_m q^(3−m) n^m (cubic). "The parameters α_m and β_m are derived from manufacturer provided component characteristics." Booster pumps are drawn from Wilo, KSB and Grundfos product ranges. **No efficiency field: η must be derived as Δp·q/p.** Whether `p` is shaft power or electrical (pump + motor + converter) input is UNVERIFIED; the paper's Fig. 1 plots "power consumption". If it is electrical, the derived η is wire-to-water, not hydraulic | Müller et al. 2021, Optim. Eng. 22:643–686, https://doi.org/10.1007/s11081-020-09553-4 (OA PDF https://d-nb.info/1221039369/34), Section 3.1 |
| Which manufacturer each row comes from | UNVERIFIED. The ReadMe sits behind an Anubis bot wall and a login redirect for automated fetches; open it in a browser | — |
| Citing papers | [1] Müller et al. 2021 (above). [2] Müller, PhD thesis "Algorithmisch gestützte Planung dezentraler Pumpensysteme/Fluidsysteme", TU Darmstadt 2022. [3] Müller, Neumann, Meck, Pelz, "Sustainable cooling cycles…", listed as under review in Applied Thermal Engineering (2022) | dataset page |
| Other TUdatalib pump items | **tudatalib/3436** (DOI 10.48328/tudatalib-834): supplementary material for Müller's thesis. Contains JSON figure files; the larger `pressure_booster_stations.zip` and `cooling_cycle.zip` are "available on request" (file access restricted). No other pump-curve dataset turned up in a site search; the other hits were heat pumps (ETA factory), pump-probe optics and similar | https://tudatalib.ulb.tu-darmstadt.de/items/22ac9916-5bc4-4eab-b4c4-39c35bc4facd |

**Effort:** low. Download the files in a browser (curl is blocked by Anubis). Rebuild η(Q) at n = 1 from the α and β coefficients.

**Caveats:**
- The data are smoothed polynomial fits. The cubic power fit means efficiency near shut-off and at runout is shaped by the fit, not by measurement.

### 0.2 Narváez-Cuadro, Coronado Hernández, Pérez-Sánchez, Sánchez Romero, Ramos (970 pumps)

| Item | Finding | Source |
|---|---|---|
| Venue | Proceedings of the 10th International Electronic Conference on Water Sciences (ECWS-10), 24–27 Nov 2026, MDPI/Sciforum, session S7. Published on Sciforum 19 Nov 2026 | https://sciforum.net/paper/38148 |
| Content | 970 centrifugal pumps in four typologies: submersible, split-case, single-stage, horizontal axial-flow. Curves normalised by BEP (Q/Q_BEP, H/H_BEP, η/η_BEP). MATLAB regressions with and without n_q. Best reported R²: e/e_BEP 0.960 for submersible pumps; H/H_BEP 0.985 for single-stage | same |
| Data released? | **No data link or availability statement on the Sciforum page.** The source of the curves (catalogs?) is not stated in the abstract. Release status is UNVERIFIED; contact the authors (M. Pérez-Sánchez, UPV) | same |

**Relevance:** this is the closest prior work to LUPINet. It is also a likely reviewer comparison and a possible data-sharing partner.

### 0.3 Xylem/Goulds 1710 50 Hz brochure

Not re-researched, per the brief. Related verified context:
- Xylem e-SV brochures state performance tests to "ISO 9906:2012 – Grade 3B": https://www.xylem.com/siteassets/brand/goulds-water-technology/resources/technical-brochure/g91012081_d_w06-2020_esv-goulds-60hz_en.pdf
- Xylem terms of use allow viewing, downloading and copying for non-commercial use only, with no public distribution or modification: https://www.xylem.com/en-us/support/terms-and-conditions/ (subagent-verified)

---

## 1. Manufacturer catalogs and selection software

Partly delegated to a subagent; claims were checked with firecrawl.

| Manufacturer | Tool | Size | Curve data export | Measured or calculated / ISO 9906 grade stated | Terms of use (scraping / redistribution) | URLs |
|---|---|---|---|---|---|---|
| **Grundfos** | Grundfos Product Center | UNVERIFIED (very large) | Curves can be "exported or printed". Whether points come out as CSV is UNVERIFIED. Saved product lists export to Excel. A 2012 VDI 3805 pump file exists on vdi3805-bim.de | Data booklets: "ISO 9906:2012 grade 3B" (Q ±9 %, H ±7 %) | ToU (in force since 1 Jul 2020): data is protected IP. Users "may not copy … modify, or create derivative works". Users may not "obtain … information through any means not intentionally made available". Danish law applies. **Prohibits scraping and redistribution** | https://www.grundfos.com/us/support/how-to-guides/how-to-get-a-pump-curve-quickly ; https://www.grundfos.com/us/legal/terms-of-use ; https://api.grundfos.com/literature/Grundfosliterature-1191206.pdf |
| **KSB** | KSB EasySelect / product configurator, HELPS, Spaix-based tools | Etanorm curve booklet is 208 pages (2900/1450/960 rpm). Model count UNVERIFIED | EasySelect downloads "data sheets, characteristic curves, tender texts, CAD files and GAEB DA XML". **A free VDI 3805 sheet-4 ZIP** (08.03.2023) covers AmaDrainer, Calio, Comeo, Compacta, Etaline. Etanorm is **not** included. Booklets are PDF | Booklet: "Characteristic curves to ISO 9906 Class 3B". Trimmed curves: method UNVERIFIED | Booklet: no distribution, copying or reproduction without written consent | https://www.ksb.com/en-nl/tools/planning-tools/ksb-easyselect ; https://www.ksb.com/de-de/tools/digitale-produktdaten/vdi-datensaetze |
| **Xylem** (Goulds, Lowara, B&G) | Xylem Solver (formerly Xylect); B&G ESP-Systemwize | UNVERIFIED | Export format UNVERIFIED; PDF brochures | e-SV: Grade 3B. Lowara e-SV: "efficiency with trimmed impeller: not applicable" | Non-commercial use only; no public distribution or modification; no deep linking | https://solver.xylem.com/ ; https://www.xylem.com/en-us/support/terms-and-conditions/ ; https://www.esp-systemwize.com/ |
| **Wilo** | Wilo Selector (US; Intelliquip; login required); Wilo-Select | UNVERIFIED | No public VDI 3805 file found; bimobject entries exist | UNVERIFIED | UNVERIFIED | https://wilo.com/us/en_us/Solutions/Wilo-Selection-Software/ |
| **Sulzer** | Sulzer Select | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | https://www.sulzer.com/en/shared/services/sulzer-select-online-pump-configuration-tool |
| **Flowserve** | Affinity selector | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | https://www.flowserve.com/support/tools/online-tools/affinity-pump-selection-tool/ |
| **Ebara** | PDF data books | UNVERIFIED | PDF | "ISO 9906:2012 – Grade 3B" | UNVERIFIED | https://ebara.cz/storage/downloads/bmhc4HvM8LXWWXCDirmFDlkAfz6cONn5AAgofyGz.pdf |
| **Pedrollo** | PDF catalog | UNVERIFIED | PDF | "EN ISO 9906 Grade 3B" | UNVERIFIED | https://www.pedrollo.com/wp-content/uploads/2024/04/F_EN_50Hz.pdf |
| **DAB** | Tech sheets | UNVERIFIED | PDF | "Curve tolerance according to ISO 9906" (no grade given) | UNVERIFIED | https://www.dabpumps.com/sites/default/files/2016-03/K%20SINGLE_TS_ENG.pdf |
| **Armstrong** | ADEPT | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | https://heatinghelp.com/news-and-media/industry-news/armstrong-fluid-technology-unveils-adept-pump-selection-software-app-for-mobile-devices/ |
| **Taco** | Taco selection tools | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | https://www.tacocomfort.com/selection-tools/ |
| **Patterson** | Own tool (login) plus PUMP-FLO | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | https://pattersonpumps.com/pump-selection-tool/ |
| **Pentair, Calpeda** | — | Not researched (UNVERIFIED) | | | | |
| **PUMP-FLO (Revalize)**, multi-manufacturer aggregator | Web selector; subscription "Premium" | AIChE: ">80 pump manufacturers' catalogs and 135,000 digitized pump curves". pump-flo.com: "licensed by over 150 pump manufacturers" | Export UNVERIFIED; a data licence would have to be negotiated | Mix of manufacturers' digitised curves | ToU UNVERIFIED | https://www.aiche.org/product/pump-flo-premium ; https://pump-flo.com/ |
| **Spaix / VSX**, aggregator | Spaix 6 | ">100 pump manufacturers" (incl. KSB) | UNVERIFIED | — | UNVERIFIED | https://www.vsx.net/en/ |
| **VDI 3805 sheet 4** (pumps; standardised HVAC product-data format, ISO 16757) | vdi3805-bim.de portal; manufacturer sites | Portal holds 96 manufacturers / 263 datasets. Pump datasets only from Biral (2010) and Grundfos (2012). KSB's own 2023 ZIP is separate | Free ZIP; machine-readable | Whether the files carry η points or only H and P points is UNVERIFIED (open a KSB ZIP) | Portal ToU UNVERIFIED | https://vdi3805-bim.de/ ; https://www.cadenas.de/en/products/bimcatalogs-perfect-product-data-AEC-BIM/multi-cad-productcatalogs/vdi-3805-for-hvac |

**Takeaways:**
- Every catalog that states a grade states **ISO 9906 grade 3B**: Grundfos, KSB, Xylem e-SV, Ebara, Pedrollo.
- No manufacturer statement was found that trimmed-impeller curves are *calculated* (UNVERIFIED either way). That claim exists only for the Xylem 1710 brochure, from earlier work.
- Grundfos, KSB and Xylem terms forbid redistribution of copied or digitised curves. Releasing such a dataset would need permission.
- The practical options are:
  - (a) digitise for internal research and release only derived models or statistics; or
  - (b) negotiate an academic licence with an aggregator (PUMP-FLO, Spaix, Intelliquip).

---

## 2. Standards and regulatory datasets

| Source | Size | Fields | Curves? | Licence / access | URL |
|---|---|---|---|---|---|
| **US DOE CCMS, "Pumps – General Pumps"** | **27,800 records**, data updated 12/04/26. 63 brand strings (Allweiler, Armstrong, B&G–Xylem, Grundfos, Goulds–Xylem, Flowserve, Patterson, Peerless, Pentair, Taco, Wilo, EBARA, Lowara, Weil and others). 5 equipment families: ESCC, ESFM, IL, RSV, ST | Brand; equipment family; nominal speed (1800/3600); operating mode (constant/variable load); basic and individual model numbers (bare pump, driver, controls); pump configuration (BP/EM/C/NC); **PEI**; **BEP head (ft)**; **BEP flow (gpm)**; **full impeller diameter (in)** | **No.** Only BEP Q and H, D2 and PEI. No efficiency is published, though η_BEP can be bounded via PEI only with motor assumptions | US government, public domain; web table with a "Download" button | https://www.regulations.doe.gov/certification-data/CCMS-4-Pumps_-_General_Pumps.html |
| DOE test procedure (10 CFR 431 Subpart Y, App. A) | — | Tests run at a minimum of 7 flow points: 40, 60, 75, 90, 100, 110 and 120 % of expected BEP flow (HI 40.6). These are **not** published in CCMS | Measured, but private | — | https://www.ecfr.gov/current/title-10/part-431/subpart-Y |
| **HI Energy Rating (ER) database** | Count UNVERIFIED. Covers C&I pumps (HI 40.5; same 5 DOE categories) and circulators (HI 41.5) | Rating ID, basic and individual model, category, test section (III–VII), configuration, full impeller diameter, stages, nominal speed, bowl diameter, motor data, "Tested @120 % BEP?", **representative flow, head and driver/control input power at 3 load points (75/100/110 % BEP, or 65/90/100 %)**, PEI, ER value, HI lab number | Partly: 3 load points are entered. Whether all 3 points are shown publicly on certificates is UNVERIFIED (the glossary says "enter the 100 % flow point and the other flow points will be calculated"). Power is driver/control input power, so the efficiency would be wire-to-water | Public search; no bulk download found (UNVERIFIED) | https://er.pumps.org/ratings/search ; glossary: https://er.pumps.org/ratings/glossary |
| **EU 547/2012 (MEI)** | No central EU product database found. Water pumps sit under ecodesign, not energy labelling; the EU product page lists no database | Manufacturers must publish MEI and product information (Annex II §2). Hydraulic efficiency is defined at BEP, PL (75 %) and OL (110 %). Annex II reportedly requires publishing performance curves including efficiency characteristics; the regulation text retrieved was truncated before Annex II, so this is **UNVERIFIED** | Per-manufacturer PDFs only (example: CIRCOR/Allweiler 547/2012 product information) | Regulation text public | https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32012R0547 ; https://energy-efficient-products.ec.europa.eu/product-list/water-pumps_en ; https://pumps.circor.com/sites/pumps/files/2024-06/192-540-product_information_acc_to_regulation_547_2012_edition_2024_06.pdf |
| Europump guideline on 547/2012 | — | Methodology only | No | Public PDF | https://www.europump.net/files/Publications/Guides/2012_09_12_Guideline_For_547-2012%20FINAL_02%20october2012_clean2b.pdf |

**Effort and use:**
- **DOE CCMS is easy to download in bulk** (one CSV, 27.8k rows). It is useful as a large set of nameplate-type BEP data (Q, H, n, D2) for distribution coverage, n_q statistics and pretraining a BEP/size prior. It is useless for η(Q) supervision.
- HI ER would need per-record scraping, and its ToU was not checked (UNVERIFIED).

---

## 3. Papers, theses and repositories

| Source | Size | Content | Measured or calculated | Licence | How to get it | Effort |
|---|---|---|---|---|---|---|
| **solaR (R/CRAN) `pumpCoef`** | **124 rows × 13 columns** (verified by loading the `.RData`) | Grundfos SP submersible pumps, 50 Hz: Qn, stages, Qmax, Pmn, H(Q) coefficients a,b,c; motor coefficients g,h,i; **efficiency coefficients j,k,l with η_b = j·Q² + k·Q + l** | Quadratic fits of Grundfos selection-tool curves ("Source: product-selection.grundfos.com") | GPL-3 (package licence; UNVERIFIED for the data itself) | `data(pumpCoef)`; https://raw.githubusercontent.com/cran/solaR/master/data/pumpCoef.RData | Trivial |
| **TUdatalib 3435** | 296 pump types | See §0.1 | Polynomial fits of manufacturer data | CC BY 4.0 | Browser download | Low |
| **Redawn PAT database** (Fontanella et al. 2020, *Water* 12:1175) | **34 pumps** (20 ESOB, of which ~18 are KSB Etanorm, plus Lowara FHE; 7 MSV; 6 MSO; 1 MSS, Caprari); 52 turbine-mode configurations | Manufacturer, model, type, diameter, stages, n_s, **pump-mode and turbine-mode characteristic curves**, BEP in both modes. The paper prints pump-mode BEP for 4 pumps (Table 3) | Experimental (literature plus manufacturers) | Paper is CC BY 4.0. **The database itself is not attached; no data link found (UNVERIFIED release)** | Contact the authors (Univ. Naples Federico II / Parthenope; REDAWN project) | Medium |
| Renzi & Rossi et al. 2020 (*Renewable Energy*) | 59 PaTs | BEP only, pump and turbine modes, collected from literature | Measured (literature) | Paywalled; data not released (UNVERIFIED) | https://www.sciencedirect.com/science/article/abs/pii/S0960148120308703 | — |
| Novara & McNabola 2018 (*Energy Convers. Manag.*) | UNVERIFIED | PAT curve extrapolation from BEP; literature PAT data | — | Paywalled | https://www.sciencedirect.com/science/article/abs/pii/S019689041830832X | — |
| Stefanizzi PhD thesis (Politecnico di Bari, 31st cycle) | UNVERIFIED | PAT tests to UNI EN ISO 9906:2012 | Measured | Open PDF | https://iris.poliba.it/retrieve/handle/11589/161180/187210/31%20Ciclo-STEFANIZZI%20Michele.pdf | Digitising needed |
| Zenodo "Centrifugal Pump Dataset" (records 15301820 / 18479728) | ~20–26 MB time series | Operating time series (motor/pump vibration, pressure, temperature) | Monitoring data, **not curves** | — | https://zenodo.org/records/15301820 | Not useful |
| Mendeley "Centrifugal Pump Multi-Fault Vibration Dataset" | 17.6 MB | Vibration / fault data | **Not curves** | — | https://data.mendeley.com/datasets/63gjxpn7s6 | Not useful |
| Kaggle / figshare / Harvard Dataverse | Nothing found | — | — | — | Searches turned up no curve datasets (absence not proven) | — |
| Zenodo API | Not reachable from this machine during the session (timeouts) | — | — | — | Re-try with `https://zenodo.org/api/records?q=pump+curves` | — |
| pvlib, EPANET, GitHub pump-curve libraries | Not researched in depth (UNVERIFIED). EPANET example networks hold a few hand-entered head curves, not catalogs | — | — | — | — | — |

---

## 4. Ground truth for the Xylem 1710 efficiency conflict

The three candidate values for the same pump and duty:
- **91.3 %**, derived from the digitised H and P curves as ρgQH/P.
- **88.29 %**, read from the printed iso-efficiency lines.
- **89.15 %**, from the Xylect/Solver datasheet.

### What constrains the choice (verified facts)

1. **ISO 9906 tolerances** (https://ib-niklas.de/en/knowledge/pump-testing-iso-9906, consistent with the ISO 9906 Table 8 excerpt at https://standards.iteh.ai/catalog/standards/iso/5ad9ff83-c68f-4d87-9b38-f1d3ab3f845a/iso-9906-2012):

   | Grade | Flow | Head | Power | Efficiency |
   |---|---|---|---|---|
   | 1B | ±5 % | ±3 % | — | −3 % |
   | 2B | ±8 % | ±5 % | +8 % | −5 % |
   | 3B | ±9 % | ±7 % | +9 % | −7 % |

   - The efficiency tolerance is a **relative** fraction of the guaranteed value (80 % guaranteed gives 76.0 % in 2B).
   - Below 10 kW the tolerances widen (Q ±10 %, H ±8 %, and an efficiency formula).
   - Catalogs mostly state 3B.
   - **The spread between the three values (88.3 to 91.3, about 3.4 % relative) sits inside a 2B/3B guarantee band.** Any of them is "compliant", and none is a measurement of a particular unit.
2. **Power curves are not systematically inflated with a margin** in ISO terms: the tolerance is on acceptance, not on the drawn curve. Whether Xylem draws P with any margin is UNVERIFIED.
   - If a margin existed, P would be high, and the H/P-derived η would come out **lower** than the true value.
   - Our derived value is the **highest** (91.3 %). So the bias is not a power margin.
   - It is more likely error from digitising two separate curves. At BEP, a 1 % under-read of P or a 1 % over-read of H shifts η by about 1 %. These errors compound, and P curves are drawn with coarse axis resolution.
3. **Iso-efficiency lines** in multi-trim selection charts are contours interpolated between trimmed-impeller curves. They are drawn only at labelled levels, and about 1/3 of the trimmed curves in this brochure are calculated. Two consequences:
   - The true peak sits *inside* the innermost closed contour, so a reading from the contours tends to be a lower-biased estimate (88.29 %).
   - The contours inherit the calculated trims, so near the full-impeller BEP they carry no independent information.
4. **The Xylect/Solver datasheet value** comes from the manufacturer's own digital curve set: the same master data the brochure was plotted from, evaluated numerically at the duty point. It has no digitisation error and is the number the manufacturer would put in a quotation and guarantee. That last part is inference: the ISO grade on the datasheet is UNVERIFIED.

### Recommendation

- **Primary label:** use the **manufacturer's digital datasheet value (Xylect/Solver, 89.15 %)** as η ground truth. More generally, for each pump use the manufacturer's numerically generated curve: selection software, VDI 3805, or vector-PDF curve geometry, in that order of preference.
- **Never use H/P-derived η as a label** from raster-digitised curves. Use it only as a consistency check, flagging pumps where |η_HP − η_datasheet| exceeds about 2 percentage points.
- **Do not use iso-efficiency contours for BEP values.** They are acceptable only as a shape constraint away from the full-impeller curve.
- **Report a label-noise floor in the paper.** The disagreement between sources (about ±1.5 points, roughly 2–3 % relative) is the same order as the ISO 9906 grade 1B/2B efficiency tolerance (−3 % / −5 %). A model RMSE on η much below about 1.5 points cannot be claimed as physical accuracy against catalog data.
- **Exclude or down-weight calculated (trimmed) curves** for η training, or include them with a "calculated" flag, because they encode the manufacturer's trim correction rather than test data.
