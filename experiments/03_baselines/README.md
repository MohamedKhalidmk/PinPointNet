# 03 · How do simple baselines do from the nameplate?

**Question.** How close do physics laws, linear regression and ridge get to the catalogue efficiency curve from rated flow, rated head, speed and motor rating alone, and how does the e-XC share skew the result?

**Setup.** `notebooks/02_baselines.ipynb`, run-02 (2026-12-06).
- Test set: about 20 % of each series' designs (51 designs), never trained on. Drawn in `src/eval/splits.py` (settings in `configs/base_config.py`) per series, stratified by speed signature and size. Every test speed class is also in training, and each series' smallest and largest designs stay in training.
- Validation: 5-fold grouped CV over the other designs.
- Physics: Commission Regulation (EU) No 547/2012, Annex I and III (https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32012R0547).
  - η_BEP = 88.59x + 13.46y − 11.48x² − 0.85y² − 0.38xy − C, with x = ln n_s and y = ln Q [m³/h].
  - The regulation's part-load (0.947 at 75 % Q) and overload (0.985 at 110 % Q) ratios set the shape.
  - Variants: published C at MEI 0.40; the mean training shape; C fitted per pump type; nearest pump carried over.
  - Out of the regulation's scope here: 65 % of curves by pump type (e-XC, HSC3 are split case), 35 % by speed (750, 1000, 1750, 3500 rpm), and every trimmed impeller.
  - Gülich: added after run-02 as `physics_gulich` (*Centrifugal Pumps*, 4th ed., Springer 2020): Table 3.9 "Statistical efficiency data and efficiency scaling", p. 163, Eqs. T3.9.1 (single entry) and T3.9.4 (double entry); n_q from Table 3.4, Eq. T3.4.15, p. 154; f_q from the list of symbols, p. xv. The book's list of symbols (pp. xiii–xxi) does not define "log"; base 10 is assumed. Not yet run.
- Linear models: linear regression (log and quadratic-log inputs); ridge on quadratic-log inputs, α = 0.1, 1, 10, 100.
- Winners pinned per family on validation; ensembles chosen on validation; 10-split seed check.
- Series balancing off. Predictions clipped to 0–100 % (no clipping was needed in this run).

**Result** (test error, efficiency points; noise floor 1.5)

| Subset | Physics | Linear | Ridge |
|---|---|---|---|
| all | 4.22 | 3.29 | 3.31 |
| no e-XC | 3.95 | 3.23 | 3.23 |
| 1710 | 3.58 | 2.58 | 2.56 |
| e-XC | 4.35 | 3.32 | 3.32 |
| e-NSC | 3.32 | 2.80 | 2.71 |
| e-SH | 2.39 | 3.12 | 3.00 |
| e-LNE | 2.98 | 4.72 | 7.16 |
| HSC3 | 6.58 | 3.38 | 2.68 |

- Seed check, full set (linear regression, quadratic): 3.40 ± 0.21 over 10 splits.
- e-XC skew, ridge test error per series when trained on all / all but e-XC / that series alone:

| Series | All | No e-XC | Own series |
|---|---|---|---|
| 1710 | 3.12 | 2.71 | 2.56 |
| e-XC | 3.25 | – | 3.32 |
| e-NSC | 3.12 | 2.99 | 2.71 |
| e-SH | 3.84 | 3.34 | 3.00 |
| e-LNE | 3.23 | 2.75 | 7.16 |
| HSC3 | 3.97 | 4.32 | 2.68 |

- Run-01 (old split, Guelich physics) is superseded: its HSC3 test designs ran at speeds missing from training.
- Files: `pinned.csv`, `seedcheck.csv`.

**Decision.** Pending (mk).
