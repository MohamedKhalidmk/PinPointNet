# 02 · Does a teacher beat a no-teacher twin?

**Question.** Does a model that also sees the full head curve and the impeller diameter predict the efficiency curve clearly better than an identical model given the nameplate only? A LUPI gain can only be claimed if it does.

**Setup.** Xylem family, deduplicated (DATA_CARD section 11). Held-out unit: whole designs (`design_group`). Errors in efficiency points, compared with the label noise. Results on the full set, without e-XC, and per series.

**Design (run-01, fixed before results).**
- Student S: ln Q_rated, ln H_rated, ln n, ln P_motor.
- Teachers: TH (+ head curve H/H_rated on the 15-point grid), TD (+ ln D and a missing-D flag), THD (+ both; the main teacher).
- Models: ridge on quadratic features, random forest (300 trees), MLP 2 x 64. Every feature set gets the same model, the same 4-value tuning grid (inner 3-fold grouped CV) and the same outer folds.
- Outer: 5-fold grouped CV over whole designs, 10 seeds. Datasets: full and without e-XC.
- Reference: the mean training curve.
- Metric: mean absolute efficiency error per curve over observed grid points, in points. Regions: part load (Q/Q_rated 0.40–0.70), near rated (0.80–1.00), overload (1.05–1.10). Noise floor: 1.5 points.
- Rule for "the teacher clearly beats the student": for the best model, THD error at least 10 % and 0.3 points below S, Wilcoxon signed-rank p < 0.01 across held-out designs (errors averaged over seeds), and THD better in at least 9 of 10 seeds. Only then is a LUPI gain worth chasing.
- Training uses curves with every target point drawn (1,671 of 1,863); every curve is scored on its drawn points.

**Result** (run-01, 31 min; files in `run-01/`: `teacher_vs_student.csv`, `summary_by_model.csv`, `by_series_full.csv`, `teacher_test.png`)

No teacher passes the pre-stated rule, on either dataset or with any model.

| Model | Student S | + diameter | + head curve | Teacher (both) |
|---|---|---|---|---|
| Ridge, full | 3.47 | 3.44 | 10.68 | 10.05 |
| Forest, full | 3.97 | 3.94 | 3.85 | 3.79 |
| MLP, full | 3.38 | 3.31 | 4.84 | 4.56 |
| Ridge, no e-XC | 3.31 | 3.27 | 6.79 | 6.27 |
| Forest, no e-XC | 3.90 | 3.87 | 3.94 | 3.90 |
| MLP, no e-XC | 3.44 | 3.30 | 5.28 | 5.14 |

Mean training curve (no inputs): 6.66 full, 8.08 without e-XC.

- Diameter adds 0.03–0.15 points (best: MLP, full, 0.07 points, p = 0.001, 10 of 10 seeds). That is real but far below the 0.3-point, 10 % rule.
- The head curve makes ridge and the MLP much worse. The 15 extra head-curve inputs (225+ quadratic terms for ridge) overfit under the fixed tuning grid. This says more about how the curve was encoded than about its information content.
- The forest, which copes with many inputs, gains 0.18 points (4.5 %) from the head curve on the full set and nothing without e-XC.

Caveats: this run predates the stratified test split (it uses 5-fold grouped CV over all designs). The head curve entered as 15 raw points.

**Decision.** Pending (mk). Teacher not clearly better as run; LUPI gain is not to be quoted.

---

## run-02 (built 2026-12-06, not yet run)

**Notebook.** `notebooks/03_teacher_test.ipynb` (HTAN style). Every setting is in the config cell (defaults in `configs/teacher_test.py`), each step is in its own cell, and inputs, splits, per-pump errors and the decision table are shown along the way. Code: `src/models/teacher.py`.

**Changes from run-01**
- Split: the stratified test split from `src/eval/splits.py`. Whole designs are held out per series, stratified by speed and size; every test speed is also in training, and each series' smallest and largest designs stay in training. Each of the 10 seeds is a different test set. Tuning is grouped 5-fold inside the development designs.
- Student: shut-off head added as H_shutoff / H_rated. It is read from every head curve at zero flow (`src/extract/read_shutoff.py`, DATA_CARD section 12), so no curve lacks it and there is no missing flag.
- Main teacher (THD): the full head curve (H/H_rated at the 15 grid points) plus impeller diameter. Grid points beyond the drawn curve (2 %) are filled with the training median of that point.
- Extra comparison (TH5, THD5): the head curve as five numbers: a quadratic fit c0 + c1 x + c2 x² of H/H_rated over x = Q/Q_rated, plus slope (c1 + 2c2) and curvature (2c2) at the rated point.
- Ridge: inputs are standardised again after the quadratic expansion.
- The rule is applied to THD; THD5 is reported alongside for comparison.

**Unchanged:** the three models, their tuning grids, the datasets (full and without e-XC), and the decision rule.

**Result.** Pending (mk runs the notebook).
