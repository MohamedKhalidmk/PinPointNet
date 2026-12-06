# Sources of real impeller geometry paired with measured curves (searched 2026-11-18)

Search coverage:
- **UVic, through mk's Chrome:** Compendex/Inspec (2 queries), Web of Science (2 queries), ProQuest Dissertations (1 query, 15 theses), ScienceDirect (*Data in Brief*, *HardwareX*).
- **Open web:** Zenodo, Figshare, GitHub, Harvard Dataverse, DataverseNO, 4TU, DataCite, NASA NTRS, OpenAlex and open-access publishers.
- **Failed or blocked:** the Mendeley Data API, OSF search, and MDPI/Elsevier/Springer HTML. MDPI was read through its PDF mirror.

Legend:
- **Curves:** M = measured on a test rig; CFD = simulated; BEP = best-efficiency point only; full = full H/P/η vs Q curve.
- **Evidence:** [FT] = full text read; [Abs] = abstract or metadata only.

## A. Multi-pump sets (many distinct pumps, but data unreleased)

| Source | Pumps | Geometry fields | Curves | Access | Note |
|---|---|---|---|---|---|
| Yu et al. 2024, *AIP Adv.* 14:125214 [FT] | 141 | D2, d1, wrap angle, n (9 fields analysed: d1, d2, n, Z, wrap angle, b2, β2, S8, Dd) | M, **shut-off head only** | Data "on request" | Chongqing Pump hydraulic-model database |
| Chai et al. 2025, *Energy* 326:136290 [FT] | 63 | Q, D2, b2, β2, D3, b3, F8, wrap angle, Z; **no rpm** | M (from the Shenyang Pump Research Institute), **design point only** | **Table A.1 published.** Extracted to `extracted/chai2025_tableA1_63pumps.csv` | Only multi-pump geometry set we already hold |
| Han et al. 2019, *Energies* 12:2709 [FT] | 44 training + 5 test | ns, Q, n, Dj, dh, D2, b2, Z | M, BEP only | Partial table in the paper; CC-BY | Data from Chinese manufacturers and institutes |
| Luo et al. 2022, *Energies* 15:3309 [FT] | 30 | 9 geometry parameters (Dj, dh, D2, b2, β2, z, φ, D3, b3) | M, **full curves**, 535 points | Data "on request" | **Best unreleased target**: full curves plus volute |
| Huang et al. 2020, *Energy* 213:119005 [FT] | 10 | D0, D1, D2, b2, β2, z, Ft | M, full curves (441 points), ISO 9906 level 1 | Not released | Email candidate |

## B. Single-rig parametric studies (open access; geometry tabulated, curves must be digitised)

| Source | Impellers | Geometry fields | Curves | Access |
|---|---|---|---|---|
| Li, *JAFM* 4(2), 2011, 65Y60 oil pump [FT, values spot-checked] | 4 (β2 = 15/25/45/60°) | D2 = 213, b2 = 7.5, D1 = 62, b1 = 16 mm, z = 5, volute F8 = 858 mm², D3, b3 | M, full H/P/η, in water and in oils of several viscosities | OA (CC BY-NC-ND). The same author has more JAFM papers of this kind. |
| Abuchar-Curi et al., *Fluids* 8:217, 2023 [FT] | 7 | d2 = 180, d1 = 46.3, z = 5, β1/β2 per impeller; **b2 not found** | M, full, at 1400/1700/1900 rpm | CC-BY |
| Nycz, Skrzypacz & Szulc, *Energies* 18:2867, 2025 [FT] | 8 (3D-printed) | d2 = 150, d1 = 36, β1 = 45°, β2 = 30°, z = 7, gap parameters | M, ISO 9906 class-1 rig | CC-BY. **CAD and data "on request".** |
| Wang et al., *Energies* 13:1628, 2020 [FT] | Up to 16 slot variants (number actually tested unclear) | D2 = 174 + slot parameters | M, 0.6–1.4 Q | CC-BY |
| Shigemitsu et al., IOP EES 15:072001, 2012 [FT] | About 3–4 | D1 = 27, D2 = 55, B = 4.7 mm, β1, β2, volute | M, full H and torque | IOP OA |
| Varley 1957, *Trans. ASME* (Caltech) [FT]; Acosta 1952 thesis [Abs] | 4 + 1; plus 2/4/6-blade impellers | β1, β2, r1/r2, b2/D2, z, D2 | M (overall performance) | Free PDFs |
| Miller & Soltis, NASA TN D-4613, 1968 [FT] | 1 (shrouded and unshrouded) | Detailed tables | M, full range | Public domain |
| IOP MSE 745:012076, 2020; EU-JR Eng. 2021; Noureldin *JEAS* 2026 [FT/Abs] | 2 / ? / several | Partial (D2 or blade angles only) | M | CC-BY; weak |
| Reddy 1968, IIT Bombay thesis, "Parameters Affecting the Performance of Centrifugal Pumps" (ProQuest 30274162) [Abs] | Unknown (likely several) | Unknown | Likely M | PDF in ProQuest via UVic; not opened |

## C. Benchmark pumps with public geometry

| Source | Impellers | Geometry | Curves | Access |
|---|---|---|---|---|
| ERCOFTAC "U3" pump (Ubaldi 1996; Petit & Nilsson 2013) [FT] | 1 + vaned diffuser | D1 = 240, D2 = 420, b = 40 mm, z = 7, blade coordinates; **no volute** | M at about one operating point (flow field, not an H-Q curve) | CC-BY paper |
| SHF pump (Bayeul-Lainé et al. 2015) [FT] | 1 + vaned diffuser | R1, R2, B2, z = 7, 8 diffuser vanes | M in air and water | Repository copy; dimensions differ between sources |
| FDA benchmark blood pump (Ponnaluri et al. 2022) [FT] | 1 | **Full 3D CAD public** (nciphub.org, not opened) | M, head only at 6 points; **no efficiency** | Public |
| HardwareX open test rig (Semenzin et al. 2020, doi 10.1016/j.ohx.2020.e00140) [FT] | 1 design (printed 4×) | **Full CAD/STL on OSF**: D2 = 50, eye 10, z = 6, β1 = 35°, β2 = 22.5°, b2 = 1.5 mm, volute | M, P-Q and hydraulic efficiency (electrical-power basis) | CC BY 4.0 (OSF 10.17605/OSF.IO/9T2Z6) |
| McCrory, Purdue thesis 2026 (Franklin Electric BC92) [FT] | 1 | 3D-scanned (CMM); **CAD not released** | M, with uncertainty | CC-BY thesis |
| Bicycle irrigation pump, Figshare 6429635 + 6352517 [Abs] | 1 | Full STEP CAD | Human-powered tests (not a standard curve) | CC-BY |

## D. Geometry with CFD only (not real performance; at most usable for pretraining)

| Source | Size | Note |
|---|---|---|
| SHIFT-Pump (Luminary Cloud, Hugging Face `luminary-shift/Pump`) | More than 5,600 impeller+volute configurations | STL plus parameters plus CFD torque/pressure. CC-BY-NC-4.0, login required. **CFD, so it fails the real-data rule as training targets.** |
| Ghaderi et al. 2015, *Proc. IMechE A* 229:431 (WoS) [Abs] | More than 70 impellers | CFD slip-factor study |
| Univ. Oviedo Zenodo 17886442 / 18929882 / 18500146 | 3 radii (CFD) + 1 pump measured | The measured NPSH/characteristic data are for one pump; geometry is only in the papers |

## Totals (honest estimate)

- **Released, real, measured, multi-pump geometry and curve datasets:** none found.
- **Usable today without contacting anyone:**
  - Chai Table A.1: 63 pumps, but **design point only**.
  - Open-access parametric papers: about **30–45 impellers** from roughly 10–15 rigs or families, needing figure digitisation. Mining more such papers could plausibly reach **60–100** (an estimate, not a count).
- **Full 3D CAD plus measured curve:** about **1–3** pumps (HardwareX rig, FDA pump, bicycle pump), all small or non-industrial.
- **Biggest wins would need emails, which mk sends himself:**
  - Luo 2022 (30 pumps, full curves plus volute).
  - Huang 2020 (10 pumps).
  - Yu 2024 (141 pumps, shut-off head only).
  - Nycz 2025 (8 CAD models).
