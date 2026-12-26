<p align="center">
  <img src="assets/pinpointnet.png" width="190" alt="PinPointNet: an efficiency curve, pinned at its peak by one measured point">
</p>

<h1 align="center">PinPointNet</h1>

<p align="center"><b>A pump's full efficiency, power and head curves, from its nameplate and one or two measured points.</b><br>
Points hidden during training and one noisy point in the field pin down what the nameplate cannot.</p>

<p align="center">
  <img src="https://img.shields.io/badge/method-LUPI%20%2B%20measured%20points-C0143C?style=flat-square&labelColor=E8ECEE" alt="method">
  <img src="https://img.shields.io/badge/data-Xylem%20family%2C%20deduplicated-8A8A8A?style=flat-square&labelColor=E8ECEE" alt="data">
  <img src="https://img.shields.io/badge/status-hidden--point%20study%20done-C0143C?style=flat-square&labelColor=E8ECEE" alt="status">
  <img src="https://img.shields.io/badge/license-MIT-B8BEC2?style=flat-square&labelColor=E8ECEE" alt="license">
</p>

<p align="center"><b><a href="https://pinpointnet-dashboard.vercel.app/">Try it in your browser</a></b></p>

---

Engineers in the field rarely know how efficient a pump is away from its best point. CFD needs the real geometry and days per pump. PinPointNet predicts the whole efficiency curve of a pump it has never seen, and its power and head curves too. From the nameplate alone every method we tried stops near 3 efficiency points. One or two measured points, even noisy ones, bring the error down to the 1.5-point noise floor of the catalogue data.

## ⚙️ At a glance

| | |
|---|---|
| **Data** | 1,864 curves from 258 unique designs, six Xylem series |
| **Input** | Nameplate: rated flow and head, speed, motor rating, shut-off head |
| **Output** | Efficiency, power or head at 15 flow points, 40 % to 110 % of rated flow |
| **Nameplate only** | 3.06 points at best, over 5 groups × 3 seeds |
| **+ 1 noisy measured point** | **1.81** |
| **+ 2 noisy measured points** | **1.47**, at the 1.5-point noise floor |
| **Power curve, same model** | 3.49 → **1.83** → **1.52** % of motor rating with 0, 1, 2 points |
| **Head curve, same model** | 1.40 → **1.16** → **1.07** % of rated head with 0, 1, 2 points |

These rows are cross-validation, 5 groups × 3 seeds. The final models, the ones in the dashboard, were tested on 51 pump designs kept out of training:

| Final model, 51 test pumps | 0 points | 1 point | 2 points |
|---|---:|---:|---:|
| Efficiency (points) | 3.01 | **1.61** | **1.33** |
| Power (% of motor rating) | 3.12 | **1.69** | **1.40** |
| Head (% of rated head) | 1.29 | **1.06** | **1.02** |

<p align="center"><img src="assets/test_comparison.png" width="88%" alt="Error lower than nameplate only on the 51 test pumps: with 1 point efficiency 47%, power 46%, head 18%; with 2 points 56%, 55%, 21%"></p>

## 🧭 How it works

<p align="center"><img src="assets/how_it_works.png" width="100%" alt="Training: nameplate plus 0 to K true points, a transformer predicts all 15 points. Test: the same model gets 0, 1 or 2 measured noisy points"></p>

1. **Training.** Each pump, each epoch, the transformer sees the nameplate plus 0 to K true points of its curve, picked at random. It is scored on all 15 points.
2. **Field use.** The same model gets the nameplate and whatever was measured: nothing, one point or two, each with 1.5 points of noise.
3. **Fair score.** Only the points the model was not shown count, averaged over the last 100 epochs.

The hidden points are privileged information in the LUPI sense: there in training, gone at test. Measured points are the part a field engineer can add.

## 📊 Results

<p align="center"><img src="assets/results.png" width="88%" alt="Error with 0, 1 and 2 measured points: 3.30, 3.27, 1.91, 1.81, 1.77, 1.47"></p>

| Trained with (K) | 0 points | 1 point, near rated | 1 point, random | 2 points, near rated | 2 points, random |
|---|---:|---:|---:|---:|---:|
| 0, normal transformer | 3.30 | 4.25 | 4.05 | 4.38 | 4.54 |
| 1 | 3.27 | 1.94 | 1.82 | 1.86 | 1.58 |
| **2** | **3.27** | **1.91** | **1.81** | **1.77** | **1.47** |
| 3 | 3.27 | 1.91 | 1.80 | 1.77 | 1.46 |

**Takeaway:** hidden points do not lift the nameplate-only ceiling (3.30 → 3.27). They teach one model to use whatever points it is given. The normal transformer cannot use them at all. Training with as many points as you will measure is enough; K = 3 adds nothing over K = 2.

**Final model, 51 test pumps:**

<p align="center"><img src="assets/test_efficiency.png" width="88%" alt="Efficiency error on the 51 test pumps: 3.01, 1.61, 1.33 points with 0, 1 and 2 measured points"></p>

## ⚡ Power curve

The same study again, with one change: the model predicts the power curve instead of the efficiency curve. Same pumps, nameplate, split, transformer, training and tests.

<p align="center"><img src="assets/power_study.png" width="100%" alt="Nameplate plus 0 to K power points, the same transformer, the power curve at 15 points as % of the motor rating"></p>

- **Target:** shaft power at the 15 flow points, as % of the nameplate motor rating, so small and big pumps share one scale
- **Measured points:** noise of 1.5 on that scale, to match the efficiency study (our choice, not a standard)

| Trained with (K) | 0 points | 1 point, near rated | 1 point, random | 2 points, near rated | 2 points, random |
|---|---:|---:|---:|---:|---:|
| 0, normal transformer | 3.49 | 3.61 | 4.04 | 3.73 | 4.52 |
| 1 | 3.47 | 1.98 | 1.84 | 1.90 | 1.69 |
| **2** | **3.49** | **1.96** | **1.83** | **1.86** | **1.52** |
| 3 | 3.50 | 1.97 | 1.85 | 1.88 | 1.52 |

Error in % of the motor rating, mean of 5 groups × 3 seeds, hidden flow points only.

<p align="center"><img src="assets/power_vs_efficiency.png" width="88%" alt="Error lower than nameplate only, K = 2: efficiency 1%, 45%, 55%; power 0%, 48%, 56%"></p>

| K = 2, tested with | Efficiency error (pts) | Power error (% of motor) |
|---|---:|---:|
| 0 points | 3.27 | 3.49 |
| 1 random point | 1.81 (−45 %) | 1.83 (−48 %) |
| 2 random points | 1.47 (−55 %) | 1.52 (−56 %) |

**Takeaway:** the same story on both curves. The nameplate alone stays near its ceiling, the normal transformer cannot use measured points, and the hidden-point model cuts the error about in half with one point and by more than half with two.

**Final model, 51 test pumps:**

<p align="center"><img src="assets/test_power.png" width="88%" alt="Power error on the 51 test pumps: 3.12, 1.69, 1.40 % of motor rating with 0, 1 and 2 measured points"></p>

## 📈 Head curve

The same study a third time, predicting the head curve: head at the 15 flow points, as % of the rated head. Same pumps, nameplate, split, transformer, training and tests.

<p align="center"><img src="assets/head_study.png" width="100%" alt="Nameplate plus 0 to K head points, the same transformer, the head curve at 15 points as % of the rated head"></p>

| Trained with (K) | 0 points | 1 point, near rated | 1 point, random | 2 points, near rated | 2 points, random |
|---|---:|---:|---:|---:|---:|
| 0, normal transformer | 1.40 | 1.76 | 2.18 | 2.01 | 2.59 |
| 1 | 1.38 | 1.47 | 1.18 | 1.56 | 1.15 |
| **2** | **1.38** | **1.47** | **1.16** | **1.59** | **1.07** |
| 3 | 1.39 | 1.48 | 1.15 | 1.65 | 1.04 |

Error in % of the rated head, mean of 5 groups × 3 seeds, hidden flow points only.

The nameplate already pins the head curve at both ends: head at rated flow is 100 % by definition, and the shut-off head is on the plate. So the nameplate alone is close (1.40), below the 1.5 noise on a measured point. Random measured points still help (−24 % with two); points near rated flow do not.

<p align="center"><img src="assets/three_curves.png" width="88%" alt="Error lower than nameplate only, K = 2: efficiency 1%, 45%, 55%; power 0%, 48%, 56%; head 1%, 17%, 24%"></p>

| K = 2, tested with | Efficiency (pts) | Power (% of motor) | Head (% of rated) |
|---|---:|---:|---:|
| 0 points | 3.27 | 3.49 | 1.38 |
| 1 random point | 1.81 (−45 %) | 1.83 (−48 %) | 1.16 (−17 %) |
| 2 random points | 1.47 (−55 %) | 1.52 (−56 %) | 1.07 (−24 %) |

**Takeaway:** efficiency and power gain the most from measured points, because the nameplate says little about them. Head is mostly known from the nameplate already, so points add less.

**Final model, 51 test pumps:**

<p align="center"><img src="assets/test_head.png" width="88%" alt="Head error on the 51 test pumps: 1.29, 1.06, 1.02 % of rated head with 0, 1 and 2 measured points"></p>

## 🗺️ What we tried

<p align="center"><img src="assets/roadmap.png" width="100%" alt="Fifteen steps in order, from physics formulas and simple models to teachers, peak models, transformers and measured points"></p>

| Idea | Best result | Verdict |
|---|---|---|
| Physics formulas (EU 547/2012, Gülich) | 4.25 on all pumps, 3.40 inside the EU scope | below the simple models |
| Simple models (linear, ridge, forest, boosting, XGBoost) | squared linear 3.24 | the nameplate baseline |
| Teacher with head curve and diameter | student 2.99 vs 3.07, 13 of 15 runs | fails the pre-registered rule |
| Head and power, chained networks | 3.27 vs 3.20 | worse |
| Teacher that knows the peak | teacher 1.52, student 2.95 | the peak does not transfer |
| Peak models (physics inputs, Gaussian process), all 5 groups | 3.06 vs 3.23 | real but too small for the rule |
| The same ideas as transformers | all near 3.3 | no gain |
| **Measured points** | **1 point 1.81, 2 points 1.47** | **the only big step** |
| **The same study on the power curve** | **1 point 1.83, 2 points 1.52 (% of motor)** | **the same gain** |
| **The same study on the head curve** | **0 points 1.40, 2 points 1.07 (% of rated head)** | **already close from the nameplate** |

Every run, with its code, output and per-epoch curves, is in [`notebooks/05_story.ipynb`](notebooks/05_story.ipynb).

## 🖥️ Dashboard

[pinpointnet-dashboard.vercel.app](https://pinpointnet-dashboard.vercel.app/) runs the three final models in the browser. Pick efficiency, power or head, enter the nameplate and up to two measured points, and the curve is drawn through them. It holds the model weights only, no catalogue data. The code is in [`dashboard/`](dashboard/).

## 🔭 Future work

- **New CFD dataset:** the mechanical engineering side runs CFD simulations to build a new set of full pump curves, and the model is tested against it.
- **Confidence per measured point:** let each point carry how sure the engineer is, from a lab-exact test-bench reading to a rough field reading. In training, points get different amounts of noise together with that level, so the model learns how much to trust each one; the dashboard then takes a confidence next to every point.

## 🧱 Data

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

The digitized Xylem curves (`data/processed/`, `data/interim/`, `data/qc/`) are not in this repo. They are in a private Hugging Face dataset, available on request; with access, `src/eval/fetch_data.py` downloads them into `data/` (token in `HF_TOKEN`). Brochures are not included; their links and checksums are in `data/raw/SOURCES.md`.

## 📁 What's where

| Path | What it holds |
|---|---|
| `notebooks/05_story.ipynb` | The whole study, in the order it was run |
| `notebooks/06_power_story.ipynb` | The same hidden-point study on the power curve |
| `notebooks/07_head_story.ipynb` | The same hidden-point study on the head curve |
| `data/raw/` | Source list and checksums only, no brochures |
| `data/processed/` | Clean curves, one row per point (private) |
| `data/DATA_CARD.md` | Every data decision and why |
| `src/extract/` | Brochure readers, one per series |
| `src/build/` | Dedup, labels, design groups |
| `configs/` | `base_config.py` plus one small config per model and setting |
| `train.py`, `evaluate.py`, `pin.py`, `ensemble.py` | Train on a subset, score, pin family winners, search ensembles |
| `src/models/` | Baselines, teacher, student, peak tests |
| `src/eval/` | Splits, metrics, stats tests |
| `dashboard/` | The web dashboard, one static page with the three final models |
| `experiments/` | Numbered tests, each with README, config, runs, table |
| `design/` | Theme, logo source, diagram and chart styles |
| `assets/` | Images used in this README |
| `reports/` | Write-ups for the team and the engineers |

## License

MIT for the code. Xylem's curves stay under Xylem's terms.
