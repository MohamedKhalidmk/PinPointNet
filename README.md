<p align="center">
  <img src="assets/lupinet.png" width="190" alt="LUPINet: a big gear (teacher) driving a small gear (student), each with an impeller, under an efficiency curve and its dotted copy">
</p>

<h1 align="center">LUPINet</h1>

<p align="center"><b>A pump's full efficiency curve, from its nameplate alone.</b><br>
A teacher that sees more during training helps a student that only sees what a field engineer has.</p>

<p align="center">
  <img src="https://img.shields.io/badge/method-LUPI-C0143C?style=flat-square&labelColor=E8ECEE" alt="LUPI">
  <img src="https://img.shields.io/badge/data-Xylem%20family%2C%20deduplicated-8A8A8A?style=flat-square&labelColor=E8ECEE" alt="data">
  <img src="https://img.shields.io/badge/status-teacher%20test-C0143C?style=flat-square&labelColor=E8ECEE" alt="status">
  <img src="https://img.shields.io/badge/license-MIT-B8BEC2?style=flat-square&labelColor=E8ECEE" alt="license">
</p>

---

Engineers in the field rarely know how efficient a pump is away from its best point. CFD needs the real geometry and days per pump. LUPINet predicts the whole efficiency curve of a pump it has never seen, from the nameplate only. During training, a teacher also sees the full head curve and the impeller diameter, and passes what it learns to the student.

## ⚙️ The idea

| Who | Sees | Used when |
|---|---|---|
| **Student** | Nameplate: rated flow and head, speed, motor rating, shut-off head | Training and in the field |
| **Teacher** | Nameplate plus the full head curve and impeller diameter | Training only |

The test is simple: does the student beat an identical model trained without a teacher?

## 🧭 How it works

Four ways to use the teacher are compared: **multi-task** (predict both curves), **teacher-student** (copy the teacher's predictions), **chained** (predict the head curve, then efficiency), and **shared network** (adapted from π-Distill, ICML 2026, arXiv 2602.04942: one network trained as the teacher when the head curve and diameter are given and as the student when they are masked out, the student also matching the teacher's predictions; first with linear models, then small MLPs). All four run under the same controls.

## Data

<p align="center"><img src="assets/data_cleaning_pipeline.png" width="100%" alt="Data cleaning pipeline: extraction per series, duplicate check, design groups, labels, final counts"></p>

<p align="center"><img src="assets/example_chart.png" width="80%" alt="Curves per series after deduplication"></p>

| | |
|---|---|
| **Curves** | 1,864 from 258 unique pump designs |
| **Series** | Goulds 1710, Lowara e-XC, e-NSC, e-SH, e-LNE, B&G HSC3 |
| **Labels** | Printed best efficiency sets the level, head over power sets the shape |
| **Physics reference** | Commission Regulation (EU) No 547/2012, Annex III minimum-efficiency polynomial ([EUR-Lex](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32012R0547)); also Gülich, *Centrifugal Pumps*, 4th ed. (Springer 2020), Table 3.9 p. 163, Eqs. T3.9.1/T3.9.4, with n_q from Table 3.4 p. 154 (`physics_gulich`) |
| **Noise floor** | About 1.5 efficiency points between printed and head-over-power efficiency (90th percentile 0.8–1.5 per series); ISO 9906 grade 3B itself allows up to −7 % of efficiency |

<p align="center"><img src="assets/physics_coverage.png" width="88%" alt="Share of curves inside each physics formula's scope: Gülich 83%, EU 547/2012 by speed 65%, by pump type 35%"></p>

The physics formulas only cover part of the data. Gülich is valid for 83% of curves. The EU formula covers 65% by speed (1450 and 2900 rpm only) and 35% by pump type (end-suction and in-line only, so not e-XC or HSC3). Outside its scope, a formula is extrapolated, so physics results are compared with that in mind.

`data/processed/` holds digitized Xylem curves. **Remove it before this repo is made public.** Brochures are not included; their links and checksums are in `data/raw/SOURCES.md`.

## 🧪 Experiments

Every test has a README (Question · Setup · Result · Decision). Old runs are never edited: a rerun is a new `run-NN`.

| Test | Question | Result | Decision |
|---|---|---|---|
| 01 | Is the student's input split fair? | no input gives the answer away | split approved |
| 02 | Does a teacher beat a no-teacher twin? | run-01: not clearly better (head curve as 15 raw points overfit); run-02 ready in `notebooks/03_teacher_test.ipynb` | – |
| 03 | How do plain baselines do from the nameplate? | linear/ridge 3.3 pts on test (3.4 ± 0.2 over 10 splits), physics (EU 547/2012) 4.2 | simple models done; decision pending |

## 🗺️ Status

- [x] Data: six Xylem series extracted, deduplicated and checked
- [ ] Teacher test on the combined set
- [x] Baselines, simple: physics laws, linear regression, ridge (`notebooks/02_baselines.ipynb`)
- [ ] Baselines: neural nets, trees, TabPFN
- [ ] Four LUPI variants with all controls (multi-task, teacher-student, chained, shared network)
- [ ] Expert study with the mechanical engineers

## 📁 What's where

| Path | What it holds |
|---|---|
| `data/raw/` | Source list and checksums only, no brochures |
| `data/processed/` | Clean curves, one row per point (private) |
| `data/DATA_CARD.md` | Every data decision and why |
| `src/extract/` | Brochure readers, one per series |
| `src/build/` | Dedup, labels, design groups |
| `configs/` | `base_config.py` plus one small config per model and setting |
| `train.py`, `evaluate.py`, `pin.py`, `ensemble.py` | Train on a subset, score, pin family winners, search ensembles |
| `src/models/` | Baselines, teacher, student, LUPI variants |
| `src/eval/` | Splits, metrics, stats tests |
| `experiments/` | Numbered tests, each with README, config, runs, table |
| `notebooks/` | Colab notebooks for each stage |
| `design/` | Theme, logo source, diagram and chart styles |
| `assets/` | Images used in this README |
| `reports/` | Write-ups for the team and the engineers |

## License

MIT for the code. Xylem's curves stay under Xylem's terms.
