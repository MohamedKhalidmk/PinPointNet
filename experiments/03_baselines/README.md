# 03 · How do simple baselines do from the nameplate?

**Question.** How close do physics laws, linear regression and ridge get to the catalogue efficiency curve from rated flow, rated head, speed and motor rating alone, and how does the e-XC share skew the result?

**Setup.** `notebooks/02_baselines.ipynb` (run-01, 2026-12-06). Fixed test set: 20 % of each series' designs (51 designs, 377 curves), never trained on; validation by 5-fold grouped CV over the other designs. Models: physics (Guelich η_BEP × parabola, × mean training shape, or nearest pump by specific speed with the Moody step-up), linear regression (log and quadratic-log inputs), ridge on quadratic-log inputs with α = 0.1, 1, 10, 100. Winners pinned per family on validation; ensembles chosen on validation; 10-split seed check. Series balancing (`BALANCE_SERIES`) off. Predictions clipped to 0–100 %.

**Result** (test error, efficiency points; noise floor 1.5)

| Subset | Physics | Linear | Ridge |
|---|---|---|---|
| all | 5.62 | 3.69 | 3.72 |
| no e-XC | 4.74 | 3.63 | 3.73 |
| 1710 | 3.07 | 4.00 | 3.96 |
| e-XC | 5.17 | 3.81 | 3.81 |
| e-NSC | 3.16 | 2.62 | 2.74 |
| e-SH | 4.15 | 3.77 | 3.88 |
| e-LNE | 7.62 | 6.49 | 6.51 |
| HSC3 | 10.70 | 30.98 | 33.27 |

- Seed check, ridge α = 0.1 on the full set: 3.28 ± 0.22 over 10 splits (fixed split: 3.72). Ensembles add nothing on the full set.
- e-XC skew, test error per series for ridge trained on all / all but e-XC / that series alone: 1710 2.81 / 1.75 / 3.96; e-NSC 2.70 / 2.68 / 2.74; e-SH 4.11 / 3.92 / 3.88; e-LNE 3.48 / 3.64 / 6.51; HSC3 5.09 / 6.43 / 33.27. Dropping e-XC helps the 1710 by about 1 point. Training on one small series alone fails for e-LNE (10 designs) and HSC3 (its 2900 rpm test designs lie outside the speeds it trained on).
- Files: `pinned.csv`, `seedcheck.csv`.

**Decision.** Pending (mk).
