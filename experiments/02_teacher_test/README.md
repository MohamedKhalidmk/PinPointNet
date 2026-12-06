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

**Result.** Pending.

**Decision.** Pending.
