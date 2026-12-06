# LUPINet progress log

Running log: what was done, what's next, open questions. Newest entries at the top of each section.

## Status

- **Current phase:** 2 (data collection) is in progress. mk approved it on 2026-11-18.
- **Phase 1:** closed. Paywalled papers were read and the UVic databases searched.

## Decisions (mk, 2026-11-18)

- Add the TU Darmstadt pump catalogue dataset (296 pump types) as a Phase 2 source.
- Secondary benchmarks: SARCOS, Parkinson's Telemonitoring, PM2.5 Five Chinese Cities.
- The metric is called **LUPI gain** and cites Vapnik & Izmailov (2015). This replaces "gap closed" in BRIEF §7. BRIEF.md is not edited; this log records the change.

## Log

### 2026-11-18: Geometry-source search and motivation (requested by mk)

- **Motivation section** added to `lit_review/related_work.md` §0. It covers the Cheresources thread, Wang & Song (SSRN; the abstract still needs mk to confirm it), PSAT/MEASUR, and the manufacturer-teacher argument with a leakage caveat.
- **PSAT/MEASUR** is added as a baseline in `methods_table.csv`. The coefficients are in ORNL's open-source code.
- **TU Darmstadt:** no geometry. It will be used as extra curve data. mk to download it.
- **Geometry search:** results are in `lit_review/geometry_sources.md`. No released multi-pump geometry-plus-measured-curve dataset exists.
  - Open-access parametric papers give about 30–45 impellers, curves to be digitised.
  - Chai's Table A.1 gives 63 pumps at design point only.
  - Full CAD with measured curves exists for 1–3 small pumps.

### 2026-11-18: Phase 2, part 1: Xylem 1710 extracted (checkpoint for mk)

- **Source:** the official Xylem/Goulds *Series 1710 Technical Specification, 50 Hz* PDF from xylem.com, saved unmodified to `data/raw/`.
  - Xylect has become **Xylem Solver**. The 1710 is listed there only in some markets (Singapore yes, UK no).
  - Solver was not scraped. Xylem's terms allow informational, non-commercial use, with no public redistribution.
- **Extraction:** exact vector paths, with no image digitising, in `src/extract_xylem_1710.py`.
  - Axes are calibrated on tick marks. The printed labels drift by up to about 4% and would have biased Q.
  - Validated on the 250-200-400 check pump against the datasheet: shut-off head −0.006 m, head at BEP −0.06 m, P_max +0.08 kW.
- **Dataset:** 28 sizes, 220 curves, 4,252 η values on the q grid. Files: `data/processed/{pumps,curves}.csv` and `data/DATA_CARD.md`.
- **Findings that need decisions:**
  1. **The efficiency sources disagree.**
     - The brochure prints no η(Q) per diameter.
     - η from head ÷ power is about 2 pts above the printed iso-efficiency lines near BEP, and agrees at part load.
     - Check pump: 91.3% (H/P), 88.29% (printed), 89.15% (Xylect datasheet).
  2. **Independence.**
     - There are only **28 independent sizes**, fewer than the 30–80 expected.
     - 64 of 176 trimmed curves exactly follow the trim laws (calculated).
     - The 2900 rpm curves are *not* plain affinity copies of the 1450 rpm curves.
  3. **Brochure errors.** Fixed: a near-duplicate page and a duplicated label. Flagged only: 4 curves with η outliers.
- **Blocked:** the TU Darmstadt dataset sits behind a bot check ("Anubis") that never finished in the automated tab. mk needs to download it manually.
- **Not started:** KSB Etanorm, solaR `pumpCoef`.

### 2026-11-18: Phase 1 follow-up (UVic access)

- **Six paywalled papers read** through UVic in mk's Chrome. Notes are in `lit_review/paywalled_papers_notes.md`.
  - **Chai 2025 is not a curve model.** Its 1.24% is from one pump on unseen speeds. The 63-pump part is geometry to design-point H and η, with a hand-picked pump-level split.
  - Its Table A.1 (63 real pumps with geometry and design-point η) was extracted to `lit_review/extracted/chai2025_tableA1_63pumps.csv` and checked row by row.
  - **Luo 2025:** the 6.63% efficiency figure is confirmed (2 pumps, 19 points). The model is tuned on the test set.
  - Mazloom 2026, Zhou 2026, PGMTKD 2025 and Tang 2026: none overlaps with our task. Mazloom 2026 is the closest engineering LUPI-distillation paper.
- **Database searches:** Compendex/Inspec (4 queries) and Web of Science (3 queries) found no new overlap. Logged in `lit_review/search_log.md`.
- **PDFs not saved:** Chrome's PDF viewer download did not produce files. The papers were read as HTML full text.
- Updated `related_work.md` and `methods_table.csv` (now 34 rows).

### 2026-11-18: Phase 1 draft done

- Wrote `lit_review/related_work.md`, `lit_review/methods_table.csv` (32 methods) and `lit_review/search_log.md`.
- **Novelty:** we found no prior use of privileged information, distillation, or geometry-auxiliary multi-task learning for curve prediction on unseen pumps or turbomachinery. We also found no paper that predicts the full η(Q) curve of an unseen pump from nameplate fields alone.
- **Name:** "LUPINet" looks free for academic use. The only exact match is a Finnish broadband company.
- **Corrections to BRIEF.md:**
  - Huang 2020's split is *not stated* in the paper, so we cannot call it "point-level random".
  - Luo 2025's 6.6% efficiency figure is not confirmed.
  - The privileged-features distillation paper by Xu et al. 2020 appeared at KDD, not NeurIPS.
  - "Gap closed" already exists in the literature as the "LUPI gain".

### 2026-11-18: Phase 1 started

- Created the folder layout from BRIEF.md §9.
- Copied the brief and the two background reports from `~/Downloads` into `BRIEF.md` and `reports/` (copies, byte-identical; originals untouched).
- Started the literature search (pump/turbomachinery curve ML, LUPI methods, novelty, name check).

## Open questions for mk

0. **Efficiency ground truth for Xylem 1710.** Choose one:
   - η = ρgQH/P (full curves; current default);
   - the printed iso-efficiency contour points (sparse);
   - get Xylem Solver datasheets per model (31 models in the Singapore market, entered by hand).

   Also: can you share your friend's original Xylect datasheet file? It would settle which source is right.

0b. **TU Darmstadt dataset.** Please download it manually from https://tudatalib.ulb.tu-darmstadt.de/handle/tudatalib/3435 into `data/raw/tudatalib_3435/`.

0c. **Publishing the extracted 1710 curves.** Xylem's terms forbid public redistribution of their material. Should we release only code and derived features, or ask Xylem for permission?

1. **PDF copies.** Do you want PDF copies of the six papers? If so, save them from the UVic links yourself, or dismiss any Save dialog left open in Chrome and I'll try again.
2. **Chai 2025 Table A.1.** Use it as a small geometry-privileged side dataset? It has 63 real pumps but no rpm, and gives design-point values only.
3. **CFD as privileged information.** Is simulated data acceptable as *privileged information* (training-time only), as Tang 2026 does? BRIEF §1 forbids CFD as training data. My default is no.

## 2026-12-06 · Stage 3 plan addition (mk)
Add a fourth LUPI variant adapted from π-Distill (ICML 2026, arXiv 2602.04942): one shared network trained jointly as a teacher when the head curve and diameter are given, and as a student when they're masked out, with the student also matching the teacher's predictions. Run it first with linear models, then small MLPs, under the same controls as the other three variants.
