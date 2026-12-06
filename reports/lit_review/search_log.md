# Phase 1 search log

Searches were run on 2026-11-18. Four parallel search passes were made, and their results were spot-checked against the extracted full texts.

## What was searched

| Pass | Sources | Approx. queries | Full texts read |
|---|---|---|---|
| Seed-paper verification | Publisher, DOI and MDPI PDFs, the IMECH repository, RePEc, Crossref, OpenAlex | ~60 | Huang 2020, Yu 2023, Yu 2024, Ke 2025, Liu 2022 |
| Pump / turbomachinery curve ML | Web search, mdpi-res.com PDFs, OpenAlex API, Semantic Scholar API, institutional repositories, legislation.gov.uk, eCFR | ~120 | Han 2019, Luo 2022, Li 2021, Brisbois 2023, Pérez-Sánchez 2020, Telikani 2023, Venturini 2018, Fontanella 2020, Balacco 2018, Renzi 2020, Amelio 2020, Reeh 2023, Macías Ávila 2021, Sârbu & Borza 1998, EU 547/2012 Annex III, DOE 10 CFR 431 Subpart Y App. A |
| LUPI / distillation | arXiv, ar5iv, JMLR, PMLR, NeurIPS proceedings, open repository PDFs | ~140 | Vapnik & Izmailov 2015, Lopez-Paz 2016, Provodin 2024 (arXiv v1), Lambert 2018, Ortiz-Jimenez 2023, GPC+ 2014, Karlsson 2022, Martínez-García 2025 and 2026, Yan 2023, Kumari & Tanveer 2024, Shi 2026 (partial) |
| Novelty and name | arXiv API (~40 queries), OpenAlex (35), Semantic Scholar bulk (20), Crossref, Zenodo, GitHub API, PyPI, npm, CRAN, conda-forge, crates.io, Hugging Face, ~30 web searches (including Chinese) | ~150 | Abstracts and metadata only |

## UVic database pass (2026-11-18, in mk's Chrome via the UVic EZproxy)

| Database | Query (abbreviated) | Records | Relevant new |
|---|---|---|---|
| Compendex+Inspec+GEOBASE+Patents (EV) | PI/distillation terms WN KY AND (pump\*, turbomachin\*, compressor\*, turbine\*, fan\*, blower\*, chiller\*, impeller\*) | 216 | not screened one by one; dominated by fault/defect detection and "FAN" acronyms, so the query was narrowed |
| same | as above AND performance/efficiency/curve terms NOT fault/diagnos\*/anomal\*/RUL/prognos\* | 61 | page 1 (25) screened: none |
| same | PI/distillation AND (pump/turbomachin\*/compressor\*/impeller\*/hydraulic turbine/PAT) NOT fault/defect terms | 43 | all screened: none (model compression, wear recognition, aero-engine digital twin) |
| same | (centrifugal/rotodynamic pump OR PAT) AND curve terms AND ML terms AND (catalog/nameplate/datasheet/specific speed/BEP/multi-pump) | 26 | all screened. Known papers, plus Sun 2024 EAAI (single-pump segmented GP) |
| Web of Science Core | TS=(PI/distillation) AND (pump\$/turbomachin\*/compressor\$/impeller\$/hydraulic turbine\$) NOT fault terms | 12 | none |
| Web of Science Core | TS=(centrifugal pump/PAT) AND curve terms AND ML terms AND (catalog/nameplate/specific speed/BEP/different pumps/unseen) | 6 | none new |
| Web of Science Core | TS=(privileged information/LUPI) AND (regression/surrogate/performance prediction) AND (engineering/physic\*/fluid\*/energy/mechanical/hydraulic\*) | 9 | Mazloom 2026 and Tang 2026 (both already flagged), plus an LUPI feature-selection paper and a building-energy LUPI paper |
| ScienceDirect (follow-up) | title search | - | Zhang et al. 2026, Renew. Energy, doi:10.1016/j.renene.2025.124328: CFD-based theoretical efficiency-curve model for pump-turbines (curve-shape reference) |

**Not run:** CNKI (optional) and Scopus.

**Result:** no prior use of privileged information or distillation for curve prediction of unseen pumps or turbomachines.

## The six paywalled papers

All six were read on ScienceDirect via UVic. The notes are in `paywalled_papers_notes.md`.

**PDF copies were NOT saved.** Chrome's PDF viewer download button produced no file in `~/Downloads`, probably because a native Save dialog opened that the browser tools cannot see. The files can be saved manually from the UVic links if needed.

## Not accessible (limits of the first, open-web search)

- **Login required, not used:**
  - Compendex/Inspec, Web of Science, Scopus.
  - SpringerLink (Gülich).
  - Full texts on ScienceDirect, which covers Chai 2025, Luo 2025 and most Elsevier papers.
- **Blocked by bot checks:** Google Scholar, DBLP, OpenReview (Provodin camera-ready), ResearchGate, SSRN.
- **Not reachable:** CNKI.

## Spot checks done on agent findings

These were checked against the extracted full text:
- Vapnik & Izmailov 2015: "almost 70% of the error rate gap".
- Martínez-García 2025: LUPI gain = (B − A)/(B − C).
- Provodin: "no solid empirical or theoretical evidence".
- Provodin: the TRAM-zeros and zero-teacher results.

## Search strings for mk to run on UVic databases

**Compendex (Engineering Village, Expert search)**
1. `((("privileged information" OR "privileged learning" OR LUPI OR "SVM+" OR "generalized distillation" OR "knowledge distillation" OR "teacher-student") WN KY) AND ((pump* OR turbomachin* OR compressor* OR turbine* OR fan OR fans OR blower* OR chiller* OR impeller*) WN KY))`
2. `((("performance curve*" OR "characteristic curve*" OR "efficiency curve*" OR "performance map*") WN KY) AND ((nameplate OR "rating data" OR catalog* OR catalogue* OR datasheet* OR "specific speed" OR "best efficiency point") WN KY) AND (("neural network*" OR "machine learning" OR "transfer learning" OR "multi-task" OR "gaussian process*") WN KY))`
3. `((("affinity law*" OR "similarity law*" OR "impeller trim*") WN KY) AND ((correct* OR "data-driven" OR "gaussian process" OR "machine learning") WN KY) AND (efficienc* WN KY))`

**Web of Science (Advanced search)**
1. `TS=(("privileged information" OR "learning using privileged" OR "generalized distillation" OR "knowledge distillation" OR "teacher-student") AND (pump* OR turbomachin* OR compressor* OR turbine* OR fan$ OR blower* OR impeller*))`
2. `TS=(("performance curve$" OR "characteristic curve$" OR "efficiency curve$") AND (nameplate OR "rating data" OR catalog* OR datasheet* OR "specific speed" OR "best efficiency point") AND ("neural network$" OR "machine learning" OR "transfer learning" OR "multi-task"))`
3. `TS=(("privileged information" OR LUPI) AND (physics OR engineering OR fluid OR energy OR surrogate))`

**CNKI (optional)**
- `特权信息 AND (泵 OR 压缩机 OR 风机 OR 透平)`
- `知识蒸馏 AND 泵 AND 性能曲线`

## Papers to read in full before claiming novelty (DONE 2026-11-18, see paywalled_papers_notes.md)

Their abstracts or full texts could not be opened:
1. Mazloom et al. 2026, "Learning from more to predict with less…", *EAAI* 165:113398, doi:10.1016/j.engappai.2025.113398.
2. Zhou, Liu, Qiu, Fu 2026, centrifugal pump flow/head virtual measurement with edge AI, *Measurement* 293:123695, doi:10.1016/j.measurement.2026.123695.
3. Li et al. 2025, PGMTKD (gear pump, missing modality), *MSSP* 239:113296, doi:10.1016/j.ymssp.2025.113296.
4. Tang et al. 2026, physics-informed multi-projection regression for roller bearing RUL, *RESS* 275:112708.
5. Chai et al. 2025, *Energy* 326:136290 (closest competitor).
6. Luo et al. 2025, *EAAI* 145:110247.

## Data sources noticed during Phase 1 (for Phase 2)

- **TU Darmstadt TUdatalib**, "Pump System Test Instances and Electronical Pump Catalogues" (Müller et al. 2022): 296 pump types with characteristic curves, in CSV, under CC BY 4.0. Dataset DOI 10.48328/tudatalib-833 [Sec]. Record: https://b2find.eudat.eu/dataset/7799cf2b-1c8e-513e-b4f1-3e857c4abf7a
- **Brisbois & Dziedzic 2023 supplement:** 145 BEP records and 196 curve records for pumps as turbines (PAT).
- **Pérez-Sánchez 2020 Table S1:** a list of 181 PATs.
- **REDAWN database** (Fontanella 2020): 34 pump models, including KSB Etanorm 32-125. Access route not verified.
- **solaR `pumpCoef`:** 124 Grundfos pumps, GPL-3.
