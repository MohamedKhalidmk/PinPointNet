# Notes on the six paywalled papers (read through UVic, 2026-11-18)

**Access method.** Each paper was read as full-text HTML on ScienceDirect, through the UVic EZproxy in mk's Chrome. [FT] means the full text was read.

**PDF copies.** Saving the PDFs from Chrome's PDF viewer did not produce a file in `~/Downloads`. Status per paper is given below.

---

## 1. Chai et al. 2025, *Energy* 326:136290, doi:10.1016/j.energy.2025.136290 [FT]

**Method ("mechanism-embedded" network)**
- The network's last hidden layer is a "transition layer". Its neurons are the parameters of a fixed mechanism formula.
  - Head: H = H_st + (P_out − P_in)/(ρg).
  - Efficiency: η = η_m · η_v · η_h.
- The output error is split among the transition neurons in proportion to the formula's partial derivatives. Ordinary backpropagation runs from there.
- A genetic algorithm (GA) picks the depth (1–3 layers), the widths and the activation functions.
- Head and efficiency are separate models.

**Experiment 1: single pump (the source of the abstract's numbers)**
- One self-priming pump, ZW11100-100-15: 100 m³/h, 15 m, 2900 rpm.
- 210 measured points over 14 speeds (1030–2900 rpm) and valve openings of 30–100%.
- Inputs: **n and valve opening only**.
- Split: **leave-speeds-out**, with 4 test speeds (S3, S6, S9, S12). The remaining points are split 80/20 at random into training and validation.
- Efficiency results (Table 2):
  - MERE 1.240%, MARE 5.319%, RMSE 0.810, R² 0.992.
  - Baselines: mechanism model 4.553%, BPNN 3.186%, multilayer hybrid 2.102%.
- Head result (Table 1): MERE 0.795%.
- **The abstract's "1.240% efficiency error" comes from this one-pump, unseen-speed test, not from the 63 pumps.**

**Experiment 2: 63 commercial pumps (Section 4)**
- Source: 63 single-stage pumps from the Shenyang Pump Research Institute.
- Inputs: 9 *design* parameters.
  - Q (design flow), D2, b2, β2.
  - D3 (volute base diameter), b3 (volute inlet width), F8 (eighth-section area of the volute).
  - Wrap angle φ, blade count Z.
  - Speed is **not** an input and is not listed.
- Outputs: **design-point H and η only**, one value each per pump. **These are not curves.**
- Split: **pump-level**, 51 training / 6 validation / 6 test pumps, "selected to cover the whole range". The selection was by hand, not random.
- Efficiency test results (Table 3): MERE 2.334%, MARE 4.880%, RMSE 1.830 points, R² 0.997.
- Head test results: MERE 3.625%, MARE 7.757%.
- Not reported: seeds, repeated splits, uncertainty.

**Data**
- **Table A.1 lists all 63 pumps** (11 geometry/design fields plus H and η).
- Extracted to `lit_review/extracted/chai2025_tableA1_63pumps.csv` and checked row by row against the web page.
- Data statement: "Data will be made available on request."
- Likely typo: pump 19 has D3 = 2234 mm, probably 223.4.

**Relevance to LUPINet**
- **Not a competitor for our task.** It needs full geometry at prediction time and predicts one design point, not the η(Q) curve.
- Its multi-pump test *is* a pump-level holdout, which is good practice.
- **Possible use:** real geometry (D2, b2, β2, Z, φ, volute) paired with real design-point η for 63 pumps. This could be:
  - a geometry-privileged side benchmark, where design-point η comes from nameplate-like (Q, H, D2) inputs and b2, β2, Z, φ, D3, b3, F8 are the privileged information;
  - a check on whether geometry adds information beyond nameplate data.
- **Caveats:** there is no rpm, so specific speed cannot be computed without assuming a speed. The data is from a different population (Chinese manufacturers, small pumps).

**PDF:** not saved (see the note at the top).

---

## 2. Luo et al. 2025, *EAAI* 145:110247, doi:10.1016/j.engappai.2025.110247 [FT]

**Method**
- "LRG" feature ranking: Lasso, random forest and grey relational analysis combined.
- An RBF-SVR (C = 5000, γ = 2) whose input feature weights are tuned by differential evolution (DE). The DE objective is **R² on the test set**, which is test-set leakage.

**Data**
- The same kind of data as Luo 2022: 30 single-stage, single-suction pumps.
- 14–20 operating points per curve, 535 points in total.
- 11 inputs: Q, n, Dj, dh, D2, b2, β2, z, φ, D3, b3.

**Split**
- 428 training / 107 test **points**. The paper does not say how they were chosen; the counts match Luo 2022's random point-level 4:1 split.
- A further set of 19 "multi-operation condition" points from 2 pumps (ns 46.2 and 90.7). The paper does not say whether these pumps were excluded from training.

**Results**
- Test set: R² 0.995, MSE 2.99, efficiency MAR 1.658 (from 5.244 for plain SVR).
- On the 19 points: efficiency **MARE 6.63%** (plain SVR 9.70%), head 0.443%, power 1.07%.
- **The brief's "6.6%" is confirmed.** It is the mean absolute relative error on 19 points from 2 pumps.

**Data statement:** "The authors do not have permission to share data."

**Relevance:** confirms that efficiency is much harder to predict than head (6.63% vs 0.44%). Geometry inputs plus a point-level split plus DE tuned on the test set make the numbers optimistic.

**PDF:** not saved.

---

## 3. Mazloom, Shafieezadeh, Hur, Jung, Ha, Hahm 2026, *EAAI* 165:113398, doi:10.1016/j.engappai.2025.113398 [FT, key sections]

**Method:** "Learning from more to predict with less".
- A multimodal teacher–student framework built for training–inference data asymmetry in surrogate modelling.
- The teacher fuses the primary inputs with auxiliary modalities through a "residual fusion" latent, structured as an augmentation of the primary embedding.
- The student learns that latent through a **representation-level distillation loss**.
- The authors explicitly treat the auxiliary modalities as privileged information.

**Benchmarks:** none are pumps or turbomachinery.
- Flow past a cylinder: drag from sparse pressure probes, with velocity-field (PIV-type) data as privileged information.
- Elastic plate with a hole: stress concentration, with displacement fields as privileged information.
- Slope stability: factor of safety.
- The data appear to be simulation or experiment-style field data. Their exact provenance was not checked.

**Controls**
- Teacher vs Student vs Baseline, where the Baseline is the same primary-only learner trained with supervised loss.
- 3-fold CV × 5 seeds, at hidden widths 32 and 64.
- **No self-distillation control or "privileged information replaced by zeros/noise" control was seen** in the sections read.

**Results:** up to 30% lower error. The student beats the teacher in low-data regimes.

**Overlap with LUPINet**
- **Same technique family, different task.** This is the closest engineering-surrogate LUPI distillation paper.
- It **must be cited and compared conceptually**: representation-level distillation is a fourth student design we could add.
- It does **not** predict pump curves or use nameplate data.

## 4. Zhou, Liu, Qiu, Fu 2026, *Measurement* 293:123695, doi:10.1016/j.measurement.2026.123695 [Abs]

**Task:** "MDST-PumpNet", joint flow-rate and head estimation for one centrifugal pump system (virtual sensing).
- Inputs: n, V, I, P.
- Split: leave-speeds-out ("rotational-speed group hold-out"), 5 seeds.

**How distillation is used:** only to **compress** the model for MCU/NPU edge deployment, together with pruning and quantization. **It is not privileged information.**

The authors themselves state that independent soft sensing across different pump systems is unvalidated.

**Overlap:** none. Different task (operating-point sensing of one pump) and a different use of distillation.

## 5. Li et al. 2025, PGMTKD, *MSSP* 239:113296, doi:10.1016/j.ymssp.2025.113296 [Abs]

**Task:** physics-guided multi-teacher knowledge distillation for **fault diagnosis** of an aircraft external gear pump. Some sensor modalities are available in the lab but missing on board, so this is privileged-information-like.

**Overlap:** same technique, different task (classification). Same category as the gas-turbine vibration paper (arXiv:2604.14766).

## 6. Tang et al. 2026, PIMPR, *RESS* 275:112708, doi:10.1016/j.ress.2026.112708 [Abs]

**Task:** remaining useful life (RUL) of roller bearings.
- A four-degree-of-freedom bearing dynamic model with a Paris-law crack term supplies **"high-fidelity privileged information"** to a multi-projection support-matrix regression.

**Overlap:** none for our task (bearings, prognostics).

**Note:** it is a precedent for **simulation-derived privileged information** in regression. That is relevant if CFD is ever used as privileged information, which BRIEF §1 forbids as *training data* but does not address as privileged information. Raise this with mk.

---

## Verdict after reading all six

- **No overlap with our task.** None of the six predicts η(Q) curves of unseen pumps from nameplate data with training-only privileged information.
- **Two citations change:**
  - **Chai 2025** is a **design-point**, full-geometry model, not a curve model. Its 1.24% efficiency error is single-pump and unseen-speed.
  - **Mazloom 2026** is the closest LUPI-for-engineering-surrogates paper.
- **Byproduct dataset:** Chai's Table A.1 gives 63 real pumps with geometry and design-point η.
