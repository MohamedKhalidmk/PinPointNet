# DATA CARD: LUPINet pump curve dataset

Status: **Phase 2, first family done (Xylem/Goulds Series 1710, 50 Hz).** KSB Etanorm, solaR `pumpCoef` and the TU Darmstadt catalogue are not yet collected (see §8). Last updated 2026-12-06 (Stage 1 decisions in §10).

## 1. Source

| Field | Value |
|---|---|
| Document | Goulds Water Technology / Xylem, *Series 1710 Technical Specification, 50 Hz*, publication 90036901 rev. 1.0 (PDF metadata author: Xylem Water Solutions Singapore Pte Ltd; created 2023-12-03; modified 2024-04-29) |
| URL | https://www.xylem.com/siteassets/brand/goulds-water-technology/resources/technical-brochure/1710-series-50-hz-technical-brochure.pdf |
| Local file | `data/raw/xylem_1710/1710-series-50-hz-technical-brochure.pdf` (unmodified) |
| SHA-256 | `9284b1d371d3c5d3e100b26d9b64eab8264197ac219cd68fa979c96fee4ee84b` |
| Downloaded | 2026-11-18 12:07 UTC, by `curl`, HTTP 200, 4,475,635 bytes |
| Test standard printed on every chart | ISO 9906:2012 Grade 3B |

**Terms of use** (xylem.com Terms & Conditions, "Limited License", read 2026-11-18):
- You may view, download and copy material for informational and non-commercial or personal use.
- Copyright notices must be kept.
- Material must not be publicly displayed or distributed, or modified.

Consequences for us:
- The raw PDF stays private (`data/raw/`).
- **Publishing the extracted curve tables needs mk's decision, and possibly Xylem's permission.** Releasing code plus derived features is the safe default.

**Interactive tool.** Xylect has become **Xylem Solver** (solver.xylem.com). The 1710 series is listed there only in some markets: it was not found under United Kingdom, but 31–32 models appear under Singapore. Solver was not scraped. The brochure, an official download, is the source of every number below.

## 2. Contents

- **45 curve pages** (PDF pages 10–54). Each has three panels sharing the Q axis (m³/h):
  - head H(Q), with 5 impeller diameters, dashed iso-efficiency contours and a BEP marker;
  - NPSH3(Q), for the largest and smallest diameter only;
  - shaft power Pp(Q), with 5 diameters.
- **There are no η(Q) curves per diameter.** Efficiency is printed only as iso-efficiency contours and a BEP label.
- **After de-duplication:**
  - 44 pages, **28 sizes**, **220 curves** (size × speed × diameter).
  - 1450 rpm: 27 sizes. 2900 rpm: 17 sizes.
  - Speed is nominal; the frequency is 50 Hz.
- **Impeller diameters:** 5 per page. Trimmed curves have D/D_max from 0.80 to 0.97 (median 0.88).

| File | Rows | Content |
|---|---|---|
| `data/processed/pumps.csv` | 220 | One row per curve. Size code (suction DN, discharge DN, nominal impeller), rpm, D, D_max, D_min, trim ratio, full-diameter flag, Q range, BEP (Q, H, η, P), shut-off head, P_max, NPSH-curve flag, printed BEP label (full diameter only), BEP-marker Q, QC flags, source page/URL/date, extraction method. |
| `data/processed/curves.csv` | 4,400 | Each curve resampled at q = Q/Q_BEP = 0.30, 0.35, …, 1.25 (20 points). Columns: Q, H, P, η, NPSHr (where drawn) and the QC flag. A grid point outside the drawn flow range is NaN; nothing is extrapolated. There are 4,252 non-NaN η values. |
| `data/interim/xylem_1710_vector_points.csv` | 142,996 | Raw densely sampled vector points for every curve (before corrections). |
| `data/interim/xylem_1710_pages.json` | 45 | Per-page axis calibrations, diameter labels, efficiency labels, BEP markers. |
| `data/interim/xylem_1710_contours.csv` | — | Iso-efficiency contour dash centroids with their level. |

## 3. Extraction method

Run order (1710):
1. `src/extract/extract_xylem_1710.py`
2. `src/build/build_xylem_1710_dataset.py`
3. `src/extract/validate_1710_checkpump.py`
4. `src/build/check_eta_consistency_1710.py`
5. `src/build/independence_check_1710.py`
6. `design/plot_overlay_1710.py`

Run order (Xylem family, section 11): `src/extract/parse_lowara_tables.py`, `src/extract/extract_lowara.py`, `src/extract/extract_hsc3.py`, `src/build/build_xylem_family.py`, `design/plot_cleaning_pipeline.py`.

How the extraction works:
1. **Vector paths, no image digitising.** Curves are thick stroked cubic Béziers (1.13–1.44 pt). They are read with PyMuPDF and sampled at 25 points per segment.
2. **Axis calibration on tick marks, not on label text.** The printed tick labels drift relative to the ticks; for example, Q labels are spaced 30.6 pt apart while ticks are 29.35 pt apart. Using label positions would bias Q by up to about 4%. Ticks are matched to labels by rank, which was possible on all 270 axes (tick count = label count). A linear fit follows.
3. **Diameter labels** are assigned to curve end points by optimal (Hungarian) matching. Each panel is then checked: head and power must increase with diameter.
4. **Efficiency target:** η(Q) = ρ g Q H(Q) / P(Q), with ρ = 1000 kg/m³ and g = 9.81 m/s².
   - The brochure prints "density = 0.1 kg/dm³", an obvious typo for 1.0.
   - Q_BEP is the argmax of η(Q) on each curve.

## 4. Extraction error (validated)

**Axis calibration:** maximum residual 0.105% of the axis range (median 0.025%).

**Known datasheet: 250-200-400, 1450 rpm, 429 mm** (values from the brief: mk's friend's Xylect datasheet). Output file: `data/qc/validation_1710_checkpump.csv`.

| Quantity | Datasheet | Extracted | Error |
|---|---|---|---|
| Shut-off head | 65.09 m | 65.084 m | −0.006 m (−0.01%) |
| Head at datasheet BEP flow (802.5 m³/h) | 56.34 m | 56.283 m | −0.06 m (−0.10%) |
| Max shaft power on 429 mm curve | 163.77 kW | 163.85 kW | +0.08 kW (+0.05%) |
| BEP flow (printed marker) | 802.5 m³/h | 792.7 m³/h | −1.2% |
| BEP efficiency | 89.15% | **91.27%** from H/P; 88.29% printed label | see §5 |

**BEP markers vs extracted head curves:** all 44 pages, median |ΔH| = 0.014 m, max 0.50 m (0.54%).

**Visual check:** `reports/figures/overlay_page{10,35,54}.png` overlay the extracted curves on the rendered PDF.
- Pages 10 and 54 match.
- On page 35, the hatching on the head panel is an artefact of plotting the interim (uncorrected) duplicate "291" label. The processed data are corrected.

**Conclusion:** head and power are extracted to about 0.1%. Efficiency inherits this error, which is about ±0.15 points at BEP.

## 5. Efficiency: catalogue inconsistency (OPEN, needs mk)

The brochure contains two efficiency sources that do not agree. Output files: `data/qc/eta_consistency_1710.csv` and `data/qc/eta_consistency_1710_bep.csv`.

- **Iso-efficiency contours vs η from H and P.** η = ρgQH/P from the head and power curves was compared with the printed contours at 1,123 contour–curve crossings.

  | Q/Q_BEP | Mean (η_HP − contour level) | SD | n |
  |---|---|---|---|
  | below 0.7 | +0.03 pts | 1.9 | 342 |
  | 0.7–0.9 | +1.8 pts | 1.8 | 246 |
  | 0.9–1.1 | +2.2 pts | 1.9 | 142 |
  | above 1.1 | +1.3 pts | 2.6 | 393 |

- **Printed BEP labels:** η_HP at the BEP marker exceeds the printed label by a median of +1.2 pts (SD 1.4, range −1.8 to +3.9). The ratio is 1.018.
- **Check pump:** the three sources give three different values.
  - η_HP = 91.3%
  - printed label = 88.29%
  - Xylect datasheet = 89.15%

So the head and power curves imply efficiencies about 2 points higher near BEP than the brochure's own η contours. They agree at part load. The extraction is not the cause, since head and power both match the datasheet to about 0.1%.

**Current choice:** the target `eta_pct` is η_HP, because it is a full, continuous curve for every diameter. The printed BEP label is kept in `pumps.csv`. **This choice must be confirmed by mk** (see PROGRESS.md). The friend's original Xylect datasheet file would help settle it, because it shows P at the duty point.

## 6. Measured vs calculated curves (independence check)

Output files: `data/qc/independence_speed_1710.csv`, `data/qc/independence_trim_1710.csv` and `data/qc/independence_trim_1710_bypage.csv`.

**Speed (16 sizes, 80 curves at both 1450 and 2900 rpm).** Each 2900 rpm curve was compared with the 1450 rpm curve scaled by the affinity laws.
- Best-fit speed ratio: 1.997 ± 0.010.
- Head RMS difference: 0.86% median with the best-fit ratio; 1.45% with exactly 2.
- Power: 1.3% median.
- η: 1.1 pts RMS, mean −0.02 pts.

This is about 10× the extraction error, so **the 2900 rpm curves are not plain affinity copies of the 1450 rpm curves.** They may be separately tested, or modelled with corrections; they are at most semi-independent.

**Trim (44 size-speed pages, 176 trimmed curves).** Each trimmed curve was compared with the full-diameter curve scaled by Q ∝ x^a, H ∝ x^b, P ∝ x^c, where x = D/D_max.

| Class | Pages (size × speed) | Trimmed curves | Criterion |
|---|---|---|---|
| Classic trim law, calculated | 11 | 44 | Classic law (a = 1, b = 2, c ≈ 3) reproduces head within 0.1% RMS. Median fitted b = 2.000, c = 3.00. η is then identical at corresponding points, so these curves carry **no new efficiency information.** |
| Generalised similarity law, calculated | 5 | 20 | One power-law per curve fits within 0.15% RMS |
| Not a single similarity law | 28 | 112 | Head residual 0.2–1.0% with fitted exponents. These are measured or modelled differently. |

**Independent count:**
- **28 hydraulic sizes**, which is the number of truly independent full-diameter designs. That is below the 30–80 expected in the brief.
- 16 of them also have a semi-independent 2900 rpm curve.
- 112 trimmed curves are not explained by a single similarity law.
- 64 trimmed curves are law-generated (flagged by page in `independence_trim_1710_bypage.csv`).

**Ground truth (per BRIEF §5):** the full-diameter curve at the rated speed, `is_full_diameter == True`. For 1450 rpm pages that gives 27 curves, plus 80×65-160 at 2900 rpm.

## 7. Corrections and QC flags

| Issue | Action |
|---|---|
| Page 28 is a near-duplicate of page 29. Both are titled "80x65-160 2900 rpm", and their curves agree within 0.12 m³/h on Q and 0.03 on H/P. The drawing IDs differ (WS014585B vs WS014587A), and page 29 has finer Q tick labels. | Page 28 dropped, page 29 kept. **The 80×65-160 1450 rpm curve is missing from the brochure.** |
| Page 35 (100×65-315, 2900 rpm) prints diameter label "291" twice | The second-highest curve is relabelled 325 mm, consistent with page 34 and with curve order. Flag `label_corrected`. |
| Page 23 has a doubled BEP marker 1 m³/h apart | The mean is used |
| `qc_eta_outlier` (η_BEP > 3 pts from the mean of the neighbouring diameters) | 4 curves flagged: 100×65-315 at 2900 rpm, D 274 and 291; 125×100-315 at 2900 rpm, D 325 and 342. These are brochure inconsistencies (e.g., 291 mm: η_BEP 64.6% vs about 69–73% for its neighbours, and its power is 4.5% above affinity from 1450 rpm). **They are not corrected, only flagged.** |
| NPSH | Drawn only for D_max and D_min. The brochure notes that NPSH values are laboratory values and adds 0.5 m for practical use; the stored values are **as printed**, without the margin. |

## 8. Not yet collected

- **TU Darmstadt TUdatalib "Pump System Test Instances and Electronical Pump Catalogues"**, 296 pump types, CC BY 4.0, handle tudatalib/3435, dataset DOI 10.48328/tudatalib-833.
  - The site sits behind an "Anubis" bot check that did not complete in the automated browser tab. **It needs mk to download it manually** into `data/raw/tudatalib_3435/`.
  - mk checked it on 2026-11-18. It has pump types, characteristic curves and purchase prices, but **no geometry**. Decision: use it as extra real curve data, not as a geometry source.
- **KSB Etanorm/Etabloc 50 Hz curve booklet** (second family).
- **solaR `pumpCoef`**: collected 2026-12-06, see §10. Only 7 usable efficiency curves.
- **DOE/HI data** (lower priority).
- **Side dataset from the literature:** Chai et al. 2025, Table A.1, gives 63 real pumps with geometry (Q, D2, b2, β2, D3, b3, F8, wrap angle, Z) and design-point H and η, but no rpm. It is in `lit_review/extracted/chai2025_tableA1_63pumps.csv` and is a candidate geometry-privileged side benchmark.
- **Known bad data, not used:** the friend's digitised Excel (BRIEF §5).

## 9. Honest limits (to carry into the paper)

- Catalogue curves carry the ISO 9906 Grade 3B tolerance and are smoothed manufacturer curves.
- Within a page, at least 64 of 176 trimmed curves are law-generated.
- The brochure's own efficiency sources disagree by about 2 points near BEP (§5). This is larger than the extraction error and close to the size of the effects we hope to measure.
- One family has 28 sizes, which is a small N for leave-size-out learning curves.

## 10. Stage 1 decisions (2026-12-06)

Decided by mk:
- **Pumps only.** Propellers are dropped.
- **Nameplate power = motor rating** (IEC standard size), not shaft power at the rated point. No existing code assumed shaft power: no model code exists yet, and BRIEF §6 lists no power input at all. `P_bep_kW` and `P_max_kW` in `pumps.csv` are shaft powers read from the curves; they are **not** student inputs.
- **1710 efficiency label:** level from the datasheet η_BEP, shape from η = ρgQH/P. Only one datasheet exists (250-200-400, 1450 rpm, 89.15 %), so the level rule needs more datasheets (open item S1-1).
- **Calculated trim curves** (64, `independence_trim_1710_bypage.csv`) are flagged; results are reported with and without them.
- **Noise floor:** ISO 9906:2012 Grade 3B, efficiency tolerance −7 % relative (≈ −5.6 points at η = 80 %). The source spread on the check pump is 3 points (88.3–91.3 %); extraction error is ±0.15 points.

Proposed, awaiting mk:
- **Student input set B ("engineered plate", main):** rated Q, rated H, n, motor rating P_motor, actual impeller D, size code (DN suction, DN discharge, nominal impeller), stages. This matches the KSB Etanorm plate (Q, H, n, Ø) and EN 733 type codes. Shut-off head H0 is an optional input (Grundfos CR, Pedrollo, Calpeda and Ebara plates show it).
- **Student input set A ("small-pump plate", ablation):** Q range, H range, n, P_motor; no D, no size code. This matches the Pedrollo/Calpeda/Ebara plates that dominate Egyptian retail.
- **Never a student input:** printed η and MEI. EU 547/2012 Annex II puts the MEI and the trimmed-impeller hydraulic efficiency on or near the plate, and KSB Etanorm plates print η, but this would hand the student the label level.
- **Rated point:** sampled per curve at Q/Q_BEP ∈ U(0.8, 1.1) with a fixed seed (the API 610 preferred region), H read from the curve. Rated = BEP is an ablation only.
- **P_motor rule:** the smallest IEC standard rating ≥ P_max over the drawn curve (non-overloading selection). Margin practice varies, so this is a modelling assumption.
- **Output grid:** η at Q/Q_rated (known to the student), not Q/Q_BEP. `curves.csv` must be re-gridded.
- **Privileged information:** full H(Q) (main); sweep NPSHr → (Q_BEP/Q_rated, H_BEP/H_rated) → H(Q); P(Q) as a leakage ablation only. NPSHr exists for only 88 of 220 curves (D_max and D_min), so that step needs a missing-PI rule or a restricted subset.
- **Groups:** hydraulic family = size (28): all diameters and speeds together. Leave-manufacturer-out needs a second maker (TU Darmstadt).

### 10b. Final split for the paper (mk, 2026-12-06)

- **Data:** ~~Xylem 1710 only~~ superseded on 2026-12-06 by section 11 (Xylem family, deduplicated).
- **Student input:** ~~rated Q, rated H, n, motor rating P_motor, actual impeller D~~ superseded by section 11: D is teacher-only.
- **Teacher (training only):** student input + full head curve H on the Q/Q_rated grid 0.40–1.10 (15 points).
- **Target:** η on the same Q/Q_rated grid. 22 of 3,300 target points lie beyond the drawn curve and are masked.
- **Sanity check** (`experiments/01_input_split/sanity_check_inputs_1710.py`, output `experiments/01_input_split/sanity_inputs_1710.csv`): no duplicate student rows; the motor-rating proxy ρgQH/P_motor correlates 0.77 with η at the rated point (a real field signal, not an exact leak); a linear leave-family-out map from the H shape cuts η-shape error only from 1.89 to 1.49 points, so H(Q) is informative but far from an oracle.

## 11. Scope: Xylem family, deduplicated (mk, 2026-12-06)

Replaces "1710 only". Built by `src/extract/extract_lowara.py`, `src/extract/parse_lowara_tables.py`, `src/extract/extract_hsc3.py` and `src/build/build_xylem_family.py`; outputs `data/processed/family_pumps.csv` (one row per curve, with `kept` and `drop_reason`), `family_curves.csv` (q = Q/Q_BEP grid 0.30–1.25) and `family_designs.csv`; QC summary in `data/qc/family_qc.txt`. The 1710 files `pumps.csv` / `curves.csv` are unchanged.

**Sources** (all downloaded 2026-12-06; SHA-256 in each folder's `SHA256SUMS`)

| Series | File | Pump type | ISO 9906 grade |
|---|---|---|---|
| 1710 (Goulds) | data/raw/xylem_1710/1710-series-50-hz-technical-brochure.pdf | end suction | 3B |
| e-NSC (Lowara) | data/raw/xylem_lowara/191002951_nsc-50hz_en.pdf | end suction | 3B |
| e-SH (Lowara) | data/raw/xylem_lowara/19100296u_esh-50hz_uk.pdf | end suction | 3B |
| e-XC (Lowara) | data/raw/xylem_lowara/19100362u-exc-50hz-uk.pdf | double-suction split case | 2B |
| e-LNE (Lowara) | data/raw/xylem_lowara/19100743m_k_07-2023_lne-50hz_sv-light.pdf (50 Hz, Swedish), 191017201_c_w05-2020_lne-60hz_en.pdf (60 Hz) | in-line | 3B |
| HSC3 / HSC-S (Bell & Gossett) | data/raw/xylem_bg/bx-560g.pdf | double-suction split case | not stated |

The ISO grade is recorded per curve (`iso_grade`).

**Input split (mk, 2026-12-06)**
- Student (nameplate): rated Q, rated H, speed n, motor rating P_motor.
- Teacher only (privileged information): impeller diameter D and the full head curve H(Q).
- Diameter sources: chart labels (1710, e-SH, e-XC, HSC3); e-NSC and e-LNE from the hydraulic performance tables (`D_source`). The tables cover only part of the e-NSC/e-LNE range: D is missing for 103 of 254 e-NSC and 40 of 102 e-LNE curves (no diameter is printed anywhere for those models). Missing D is left empty, not imputed.

**Efficiency label rule**
- Shape: η(Q) = ρgQH/P from the extracted head and power curves of the same trim.
- Level: the printed best-efficiency value when one exists. Lowara prints one per curve on the chart; e-NSC/e-LNE also list one per model in the tables. When the two printed values disagree by more than 1 point (6 curves), the one closer to the H/P peak is used and the curve is flagged (`printed_sources_disagree`).
- 1710: a printed value exists only for the largest diameter; every curve of that chart is scaled by the same printed/H-P ratio.
- HSC3: no printed values; the level is H/P. Every trim is checked against the chart's own iso-efficiency contours at the points where the contours cross the trim's head curve.
- Columns: `eta_bep_pct` (label level), `eta_hp_bep_pct` (H/P check), `eta_source`, `qc_gap_pts`.

**Drop rules**
- Lowara: |H/P peak − printed value| > 3 points (19 curves).
- HSC3: median contour error > 3 points (none after the axis fix below). 7 HSC3 trims have no contour crossing and are kept unchecked (`contour_check_n = 0`).
- 13 Lowara curves have no printed value and are kept with the H/P level (`eta_source = "H/P (no printed value)"`).
- Charts without a power curve per trim are not extractable: the four older HSC3 "performance characteristic charts" (4x6x10A, 4x6x12A, 4x6x14A, 6x8x10A) draw iso-kW lines only.

**Reader fixes found during extraction (documented, not data edits)**
- HSC3: the metric tick labels are printed one minor grid division (3.5 pt) above the major line they label. Axes are calibrated on the major grid lines. Before this fix the contour check failed by 4–18 points; after it, every trim agrees within 0.5 points (median 0.1). The "93.8 %" size (10x12x12XL) was this reading error; its top trim is 88.4 %.
- e-XC 200-190 (page 78): its power-axis labels are printed rounded (0 1 1 2 2 for 0, 0.5, 1.0, 1.5, 2.0). Evenly spaced true values are recovered from the rounded labels; the chart is kept.
- Lowara: trims never cross, so power curves are paired with head curves by vertical rank. Labels are ordered by diameter, table diameter or motor kW when the text placement is ambiguous. Curves drawn twice are removed.
- Validation against the tick-calibrated 1710 extraction: median error 1.2 % (H) and 0.7 % (P) per trim curve.

**Deduplication: one copy per design**
- A design is one size code (all trims and speeds).
- Two designs are the same hydraulics when their largest-trim H and P curves, scaled to 2900 rpm with the affinity laws, differ by ≤ 3 % (worse of the median |ΔH|/H and |ΔP|/P over the shared flow range, ≥ 60 % overlap), the nominal impeller matches within 2 %, and the pump type is the same.
- Threshold justification (duplicate check, 2026-12-06): reader noise is about 1–2 %. Known same-hydraulics pairs at another speed give a median of 1.3 % (1710) and 1.9 % (e-XC). Known-different pairs within a series never fall below 7.7 %.
- Kept copy: 1710 > e-XC > e-SH > e-NSC > e-LNE > HSC3, and within a series the first size code. 41 designs dropped (list in `family_designs.csv` and `data/qc/family_qc.txt`), including:
  - 1710 internal twins: 65x40-200 (= 50x32-200) and 80x50-315 (= 65x40-315); 20 curves dropped.
  - e-SH 32-xxx (= 25-xxx).
  - Most of e-LNE: e-NSC hydraulics in an in-line casing, one flange size up. Only 10 e-LNE designs remain.
- Splits hold out whole designs (`design_group`). Every design appears once, at all its speeds and trims.

**Result (kept)**

| Series | Designs | Curves | Speeds (rpm) | Label level |
|---|---|---|---|---|
| 1710 | 26 | 200 | 1450, 2900 | printed (chart ratio) |
| e-XC | 141 | 1050 | 750, 1000, 1500, 3000 | printed |
| e-NSC | 43 | 254 | 1450–2950 | printed |
| e-SH | 17 | 89 | 1450, 2900 | printed |
| e-LNE | 10 | 102 | 1450, 1750, 2900, 3500 | printed |
| HSC3 | 21 | 169 | 1450–2970 (actual) | H/P, contour-checked |
| **Full set** | **258** | **1864** | | 1710 = 11 % of curves |
| **Without e-XC** | **117** | **814** | | 1710 = 25 % of curves |

**Limits**
- e-XC is 56 % of all curves, all double-suction split case at grade 2B, which shifts the population toward large pumps. Report results with and without e-XC.
- All series are one manufacturer group, so leave-manufacturer-out is still not possible.
- Union of duplicate pairs is transitive, so a design can be merged through a chain of ≤ 3 % pairs.

## 12. Shut-off head (2026-12-06)

Shut-off head is read from every kept head curve at zero flow (`src/extract/read_shutoff.py`; column `H_shutoff_m`, source in `H_shutoff_source`).
- **curve:** the extracted curve already reaches Q ≤ 2 % of its maximum flow, so the value is read there. This covers all 1710, HSC3 and nearly all e-XC curves, plus 134 e-NSC, 32 e-LNE and 1 e-SH curve.
- **traced:** the main extractor missed the dashed low-flow part of many e-SH, e-NSC and e-LNE curves (the charts draw it to Q = 0). It is traced from the curve's left end along the drawn dashes to Q = 0. Traced: e-NSC 120, e-LNE 70, e-SH 87, e-XC 10.
- **traced (wide):** one e-SH curve (40-160/05), traced with a wider tolerance. It reads 9.23 m, matching the chart.
- **Validation:** on 1,522 curves whose zero-flow head is known, the trace was started from 40 % of maximum flow and compared with that value. Absolute error: median 0.05 %, 95th percentile 0.34 %, max 3.3 % (`data/qc/shutoff_check.csv`).
- **Coverage:** every kept curve now has a shut-off head; no missing flag is needed. Shut-off/BEP head ratio: 1710 1.14, e-NSC 1.21, e-LNE 1.22, e-SH 1.29, e-XC 1.28, HSC3 1.30 (medians).
