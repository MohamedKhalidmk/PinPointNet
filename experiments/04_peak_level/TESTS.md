# Experiment 04: peak-level tests

What each test is, and where every formula or method comes from. Code: `src/models/peak_tests.py` (models), `experiments/04_peak_level/run_tests.py` (runner), `experiments/04_peak_level/ranked_table.py` (table).

## Common to every test
- **Data, split, groups:** the task table, test designs and 5 validation groups of `notebooks/05_story.ipynb` chapter 3 (`src/eval/data.py`, `src/eval/splits.py`, settings in `configs/base_config.py`). Each test runs on 5 groups × 3 seeds (0, 1, 2). Group g: train on the other four groups, validate on g, and predict the test designs with the same model.
- **Student inputs (nameplate):** ln Q_rated, ln H_rated, ln n, ln P_motor, H_shutoff/H_rated (notebook 02).
- **Plate inputs ("+ plate" rows):** hydraulic pump efficiency η_p and MEI, as required in the product information by EU Regulation 547/2012, Annex II (https://legislation.gov.uk/eur/2012/547/annex/II/2020-01-31). Values come from the Lowara brochures, located as follows:
  - e-NSC: MEI p. 40, η_p in the performance tables;
  - e-SH: MEI p. 27, η_p in the performance tables;
  - e-LNE: MEI p. 27, η_p in the performance tables;
  - e-XC: η_p from the chart label at the best-efficiency point.

  Reader: `src/extract/read_plate_info.py`. 1710 and HSC3 have neither field. **Caveat:** each label curve was scaled so its BEP equals this printed η_p (`src/build/build_xylem_family.py`), so η_p is the label's own peak wherever it is printed.
- **Networks:** scikit-learn `MLPRegressor`, Adam, learning rate 0.001, trained one epoch at a time, target (η − 70)/10, as in notebook 02. The reported epoch is the one with the lowest validation error, also as in notebook 02, which makes val slightly optimistic. Test error is read at that epoch.
- **Linear models:** `PolynomialFeatures(degree)` → `StandardScaler` → `Ridge(alpha)` (scikit-learn), degree 1, 2, 3 × alpha 0, 0.1, 1, 10. Alpha 0 is stored as 1e-6, as in notebook 02's peak-model cell. The configuration with the lowest mean validation error is reported.
- **Metrics:**
  - Mean absolute error in efficiency points, % of points within 1.5 and 3 points, and R² (notebook 02).
  - Peak level = |real peak − predicted peak|. Shape = the error after aligning both curves on their own peaks (notebook 02, "where the efficiency error sits").
- **Rule:** fixed before run-01 (`experiments/02_teacher_test/README.md`). At least 10 % and 0.3 points better than the plain student network, nameplate only. Wilcoxon signed-rank p < 0.01 over validation designs (`scipy.stats.wilcoxon`; Wilcoxon 1945, *Biometrics Bulletin* 1(6):80–83). Better in ≥ 9 of 10 seeds, read here as ≥ 90 % of the 15 runs (14 of 15).

## Task 2: the four notebook-02 tests
1. **Plain student network:** nameplate → efficiency curve; 16×16 network, weight decay 1.0, 1000 epochs (notebook 02).
2. **Peak model:** nameplate → peak efficiency.
   - Degree-2 polynomial, least squares (notebook 02).
   - 64×64 network, weight decay 1.0 (notebook 02). Its out-of-fold predictions use a fixed 700 epochs, the notebook's best epoch on group 1.
3. **Peak → curve chain:** degree-2 linear peak, then a curve network (16×16) on nameplate + peak (notebook 02).
   - A: the curve net is trained on the real peak.
   - B: trained on the out-of-fold predicted peak.

   Both use the predicted peak at val and test.
4. **Teacher with the real peak:** curve network on nameplate + real peak, at val and test too (notebook 02). A ceiling, not a usable student.

## Task 3: linear models in place of the networks
- **Linear student:** reference.
- **Chained head → power → efficiency:**
  1. Head curve h = H/H_rated and power p = x·h/η are predicted from the nameplate (out of fold for the learn pumps).
  2. Efficiency is predicted from nameplate + predicted h + p.
  3. "Physics step alone": η = 100·x·h/p. This is the definition of hydraulic pump efficiency, hydraulic power over shaft power (EU 547/2012, Annex I definitions; see also Gülich, *Centrifugal Pumps*, 4th ed., Springer 2020).

  The setup is from notebook 02 (chained networks).
- **Peak → curve chain with linear parts:** linear peak + linear curve (both grids, 12 × 12), linear peak + network curve (task 2, item 3), network peak + linear curve. A and B as in task 2.
- **Teacher with the diameter:** nameplate + head curve (15 points) + ln D + missing flag (notebook 02, "Teacher, squared linear").
- **Teacher with the real peak:** linear.
- **Distilled students:** nameplate only, target = ½ teacher prediction + ½ label (notebook 02, IMITATE = 0.5). This is generalized distillation: Lopez-Paz, Bottou, Schölkopf and Vapnik, *Unifying distillation and privileged information*, ICLR 2016, arXiv:1511.03643, building on Hinton, Vinyals and Dean, arXiv:1503.02531, and on Vapnik and Vashist, *Neural Networks* 22(5–6), 2009. Built from the diameter teacher and from the real-peak teacher (linear), plus the network version from notebook 02.

## Task 4: exploratory (peak level from the nameplate only)
- **E1, physics features:**
  - Gülich, *Centrifugal Pumps*, 4th ed., Springer 2020 (doi 10.1007/978-3-030-14788-4): best-efficiency correlation, Table 3.9, Eqs. T3.9.1 (single entry) and T3.9.4 (double entry), p. 163; ln n_q from Table 3.4, Eq. T3.4.15, p. 154. log is base 10.
  - EU 547/2012 Annex III polynomial minus C at MEI 0.40 (https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32012R0547).

  These are added as inputs to the linear peak model (grid). The inputs used are Q, H, n and pump type (single or double entry), all on the plate.
- **E2, residual on a physics prior:** peak = Gülich (or EU) estimate + a linear correction fitted to the difference (grid). This is the residual form of hybrid physics–ML models (Willard, Jia, Xu, Steinbach and Kumar, *Integrating Scientific Knowledge with Machine Learning for Engineering and Environmental Systems*, ACM Computing Surveys 55(4), 2023, doi 10.1145/3514228).
- **E3, Gaussian-process regression of the peak:** anisotropic RBF kernel (one length scale per input) + white noise, hyper-parameters by marginal likelihood (Rasmussen and Williams, *Gaussian Processes for Machine Learning*, MIT Press 2006, ch. 2 and 5, https://gaussianprocess.org/gpml/; scikit-learn `GaussianProcessRegressor`). Run with and without the E1 features. Deterministic, so it ran once (seed 0) and its runs are repeated for the three seeds.
- **Best exploratory peak → curve:** the exploratory peak model with the lowest mean val peak error feeds the chain, with a linear curve (grid, B) and with the 16×16 curve network (A and B).
