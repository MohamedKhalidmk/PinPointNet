# Related work (Phase 1 draft)

Status: draft for mk, 2026-11-18. Every claim carries an evidence tag. **[FT]** means the full text was read. **[Abs]** means only the abstract or metadata was read. **[Sec]** means a secondary source (a citing paper or search snippet). Tags [Abs] and [Sec] must be checked before submission. The full table of methods is in `methods_table.csv`, and the search log is in `search_log.md`.

---

## 0. Motivation (added 2026-11-18 at mk's request)

**Engineers often have no usable curve.**
- Practitioners describe holding only a scanned or paper Q–H curve from an old project or catalogue. The original data is gone, and "sometimes the OEM product line itself is no longer active" [FT].
- Their workarounds are hand-digitising with WebPlotDigitizer or Engauge, then rescaling with the affinity laws.
- Source: arundhamodharan et al., "Working With Old/paper Pump Performance Curves — How Do You Convert and Re-rate Them", Cheresources.com Community, Industrial Professionals forum, Aug 2026, https://www.cheresources.com/invision/topic/32958-working-with-oldpaper-pump-performance-curves-%E2%80%94-how-do-you-convert-and-re-rate-them/
- This is a single recent thread with 4 posts. It is anecdotal, so cite it as an illustration, not as evidence of prevalence.

**Efficiency often cannot be measured on site.**
- Many pumping systems have no shaft-power or input-power meter.
- Wang & Song propose separating pump and motor efficiency curves from routine data instead: flow, head, and VFD-reported speed and power.
- Source: G. Wang and L. Song, "Assessment of Pump and Motor Efficiencies of Pumping Systems Under Routine Operation Without Additional Meters to Identify Degraded Components and Detect Operation Faults", SSRN preprint 5245956, posted 7 May 2025 [Sec: SSRN listing only; the page was bot-blocked]. Related project: SERDP/ESTCP EW25-8465, PI Gang Wang, University of Miami [FT].
- **Before citing, mk must open the SSRN page to confirm the abstract.**

**The existing practitioner tool estimates only "achievable" efficiency.**
- The US DOE Pumping System Assessment Tool (PSAT) compares a measured operating efficiency, estimated from motor power or current, with an "optimal" efficiency. That optimum comes from flow rate, pump style, a specific-speed correction and a viscosity correction, using Hydraulic Institute-based correlations.
- PSAT is free; its last standalone version is 2008. It now lives in DOE's MEASUR suite [Sec].
- The coefficients are published in ORNL's open-source MEASUR code, https://github.com/ORNL-AMO/MEASUR-Tools-Suite (permissive UT-Battelle licence, maintained as of 2026-11; files `OptimalPrePumpEff.cpp`, `OptimalSpecificSpeedCorrection.cpp`) [FT, code].
- **We add it as a nameplate-only baseline** for η_BEP. It gives no curve shape, so we pair it with the parabola or a normalised-polynomial shape.
- Whether the code matches the 2008 PSAT manual and the exact HI standard it cites is still unconfirmed.

**Why privileged information fits the industry.**
- Manufacturers own the 3D impeller and volute geometry and keep it confidential. Datasheets give D2 at most (see `reports/`).
- Under LUPI, a manufacturer could train a *teacher* on its private geometry and test data, then release only a *student* that needs nameplate inputs.
- Customers would get better efficiency-curve predictions for old, undocumented or discontinued pumps without the designs being revealed.
- This rests on one assumption: that the student does not leak the geometry. Our probing experiments (BRIEF §7) measure exactly how much geometry is linearly decodable from the student. **A design-privacy claim therefore needs an explicit leakage test.** It is also a dual-use point to state carefully.

## 1. Predicting pump performance curves with ML

Mapping impeller geometry to pump performance is a mature area. Most of this work trains surrogates (BP-ANN, Kriging, SVR) on CFD designs of a single family. The few papers that pool many *real* pumps are the ones that matter here.

**Physics-embedded networks.** Huang et al. (2020) compute the theoretical head from Euler's equation with a Wiesner slip factor. They also compute three losses analytically: inlet, incidence and disk friction. A BP network then predicts only the *remaining* head and power losses, so this is a residual-over-physics design like ours [FT].
- Inputs: 7 geometry parameters plus Qd, n and Q.
- Data: 441 measured points from 10 pumps.
- Result: efficiency mean ARE 0.35%, versus 1.3% for a plain NN [FT].
- The paper sets aside 132 of the 441 points as the test set but **never says how they were chosen** [FT]. One figure plots a whole test-pump curve, which suggests whole pumps may have been held out, but nothing says those pumps were unseen in training. "Point-level random split" is therefore our inference, not a fact. The draft must say "split not stated", not "random split".

Chai et al. (2025) make the last hidden layer of a GA-optimised network a "transition layer" [FT]. Its neurons are the parameters of a fixed formula: H = H_st + ΔP/ρg, or η = η_m·η_v·η_h. The abstract's efficiency MRE of 1.24% comes from **one pump** tested on held-out speeds, with speed and valve opening as inputs [FT].

The 63-pump experiment is different [FT]:
- Inputs: 9 *design* parameters (Q, D2, b2, β2, D3, b3, F8, wrap angle, Z).
- Output: only the **design-point** H and η.
- Split: a pump-level 51/6/6 split chosen by hand.
- Result: test efficiency MRE 2.33%, max 4.88%.

So it is a geometry-to-BEP model, not a curve model, and it is not a direct competitor. Its Table A.1 publishes all 63 pumps with real geometry and design-point efficiency. We extracted it to `extracted/chai2025_tableA1_63pumps.csv` as a possible geometry-privileged side dataset. Sun et al. (2024, EAAI, same group) model one pump's efficiency across speeds with segmented local Gaussian processes, like Liu 2022 [Abs].

**Multi-pump regressors.** Most need geometry at prediction time. Most also split by point, which leaks information within a pump.

| Paper | What it predicts | Data | Split |
|---|---|---|---|
| Luo et al. 2022 [FT] | Full H and P curves; η through a physical constraint | 30 pumps, 535 points | Random 4:1 by point |
| Han et al. 2019 [FT] | BEP head and efficiency only | 44 training pumps, from ns, Q, n, D2, b2, Z and inlet geometry | 5 pumps from another manufacturer held out (MRE 2.94%) |
| Yu et al. 2024 [FT] | Shut-off head only | 141 measured volute pumps, inputs D2, wrap angle, inlet diameter and n | 20 test pumps held out (ARE 3.9%) |

Luo et al. 2025 (EAAI) re-uses the 30-pump, 535-point design [FT]:
- It is a 428/107 point split, and differential evolution tunes the input weights against **test-set R²**.
- On 19 extra points from 2 pumps it reports efficiency MARE 6.63%, against 0.44% for head. The paper does not say whether these 2 pumps were held out.
- This confirms that efficiency is the hard target.

**Non-geometric inputs.** None of these predicts efficiency for an unseen pump.
- Yu et al. (2023) predict complete four-quadrant Suter head and torque curves from specific speed plus a known part of the curve. They use 28 published curves and do not predict efficiency [FT].
- Li et al. (2021) go from rated H, Q and n through specific speed, empirical regressions and an Euler model to complete characteristics. They use 8 pumps, and efficiency is only implicit [FT].
- Ke et al. (2025) pretrain an (n, Q) → (H, η) MLP on one pump and fine-tune it on another. Test points come from the same target pump, so there is no test on an unseen pump [FT].
- Liu et al. (2022) model one pump at 10 speeds. They keep the Sârbu–Borza speed law at high flow and switch to a local Gaussian process at low flow, testing on held-out speeds. Efficiency RMSE is 0.5–0.9 points, against 1.6–3.3 for the affinity law alone [FT]. This is the only data-driven affinity correction we found, and it covers speed, not size.

**Pump-as-turbine (PAT) prediction** is the nearest *task* analogue: from pump-mode datasheet or BEP data to a full curve.
- **Generic polynomials** of η/η_BEP against Q/Q_BEP are fitted to 113–181 machines (Novara & McNabola 2018 [Abs]; Pérez-Sánchez et al. 2020 [FT]). They are evaluated in-sample.
- **ANN and XGBoost models** (Rossi & Renzi 2018 [Abs]; Telikani et al. 2023 [FT]; Brisbois & Dziedzic 2023 [FT]) use random splits by sample. Rossi & Renzi hold out one PAT.
- Brisbois & Dziedzic report R² of 0.909 for the efficiency curve against 0.997 for head [FT]. This supports the brief's point that efficiency is harder to predict than head.
- Venturini et al. (2018) compare white-, grey- and black-box PAT models. The black-box model extrapolates poorly, with up to 14.1% worst-case error [FT]. This motivates predicting a residual over physics.

**Turbines and HVAC.**
- Gordon (2001) predicts peak efficiency *and* the shape of the efficiency curve of hydraulic turbines from nameplate data: rated head, flow, speed, runner size and commissioning year [Abs]. This is the closest structural analogue to our task, and it suggests a "peak + shape" baseline.
- Vadadkar et al. (2026) use TabPFN to transfer heat-pump and compressor performance maps across variants and manufacturers from 1–2 target points [Abs]. TabPFN is a cheap, strong small-data baseline we should add.

**Gap.** We found no paper that predicts the full η(Q) curve of a pump it never saw, from nameplate or BEP fields alone, and evaluates it with a pump-level holdout. The closest are:
- Gordon 2001: turbines, in-sample fit.
- PAT correlations: reverse mode, in-sample or random splits.
- Han 2019 and Yu 2024: pump-level holdout, but they need geometry and predict a single point.

## 2. Physics and regulatory baselines

- **Generic parabola η = η_max·q(2 − q):** a common textbook form. We found no validation of it against measured curves.
- **EU 547/2012, Annex III:** BEP efficiency as a quadratic in ln(ns) and ln(Q), minus a constant C. It adds part-load and overload anchors of 0.947 and 0.985 × η_BEP,min [FT].
  - On legislation.gov.uk the polynomial is an **image**, so its coefficients were not checked as text.
  - The same functional form is published as text in **US DOE 10 CFR 431 Subpart Y, Appendix A**, in US units (gpm and US specific speed) [FT]. We will check the coefficients against both before implementing.
  - These formulas are **market-percentile minimums**, not expected values. That is why the brief says to tune C.
- **HI 20.3 (attainable efficiency):** a BEP estimate with a deviation band. It gives nothing on curve shape [Sec].
- **Gülich, *Centrifugal Pumps*:** correlations for η_opt(nq, Q). Not checked; it needs Springer access through UVic.
- **Speed:** the affinity laws plus the Sârbu & Borza (1998) correction η₂ = 1 − (1 − η₁)(n₁/n₂)^0.1, confirmed in the original paper [FT].
  - Simpson & Marchi (2013) show that assuming efficiency is invariant under the affinity laws is biased for small pumps [Abs].
- **Trim:**
  - Classic D2-ratio laws.
  - Detert Oude Weme et al. (2018): a better trim prediction for low-specific-speed pumps, validated on many measured pumps at 80–110% of BEP [Abs].
  - Šavar et al. (2009): similarity-law errors of about ±4% in head and ±5% in power for one trimmed impeller [Sec].

We found **no** paper that learns an ML residual over the affinity, trim or MEI laws *across pump sizes*.

## 3. Learning using privileged information (LUPI)

**Foundations.**
- Vapnik & Vashist (2009) introduce LUPI and SVM+, including the regression variant SVR+ [Sec].
- Vapnik & Izmailov (2015) separate two mechanisms [FT]:
  - **Similarity control.**
  - **Knowledge transfer:** regress privileged features from x, then predict from the transferred features. This is a two-stage precursor of our chained variant. In one example it recovered "almost 70%" of the gap in error rate.
- Pechyony & Vapnik (2010) give conditions for faster learning rates [Abs]. Sharoni & Sabato (2023) give a counterexample to its capacity claim [Sec].
- Lapin et al. (2014) show that SVM+ is equivalent to a weighted SVM [Sec].

**Distillation.** Lopez-Paz et al. (2016) unify LUPI and Hinton distillation as *generalized distillation*. A teacher is trained on x*, and the student learns from (1 − λ)·hard targets + λ·soft targets [FT]. This is the template for our variant 2. Two neighbours:
- Xu et al. (2020; **KDD**, not NeurIPS as some sources say): the teacher sees both regular and privileged features [Abs].
- Yang et al. (NeurIPS 2022): a privileged feature that is *too* predictive can make the student worse. They include a self-distillation baseline [Sec].

**Neural and GP variants.**
- TRAM (Collier et al. 2022): a shared trunk with a privileged head used only in training [Abs]. This is architecturally close to our variant 1.
- Heteroscedastic dropout (Lambert et al. 2018): gains appear only at small n, and at 200K images a multi-task baseline is best [FT].
- GPC+ (Hernández-Lobato et al. 2014): privileged information models the GP noise. A GP-regression analogue suits our small n [FT].
- Ortiz-Jimenez et al. (2023): privileged information that fully determines the label makes PI methods do *worse* than no-PI baselines [FT]. That is a warning for our oracle, since the head curve plus the power curve fixes efficiency exactly.

**LUPI for regression** is less common.
- SVR+ [Sec].
- Twin-SVR variants. These make privileged information by arbitrarily splitting the columns [FT].
- A meta-loss for neural regression (Asif et al.) [Sec].
- Coupled training with privileged information (Shi et al. 2026, Parkinson's telemonitoring) [FT, partial].
- **Predicting the privileged information** for height estimation (Sarafianos et al. 2016) [Sec].
- LuPTS (Karlsson et al. 2022): a provably efficient chain of regressions through privileged intermediate states [FT].

**Chained models (our variant 3).**
- The closest prior is MTP (Martínez-García et al., *Pattern Recognition* 2026). It trains x → x̂* → y jointly, but for classification, with point estimates and an artificial single-feature privileged input [FT].
- Related ideas:
  - Hoffman et al. (2016), modality hallucination [Sec].
  - Concept bottleneck models (Koh et al. 2020), with independent, sequential and joint training, and test-time intervention [Abs]. ProbCBM (Kim et al. 2023) predicts concepts as distributions [Sec].
  - RMA (Kumar et al. 2021), which predicts a privileged latent and feeds it to a privileged policy [Sec].

We found no model that predicts a *distribution* over privileged information, feeds it to a teacher, and trains the chain end to end for regression.

**Multi-task learning as a way to use privileged information.** Caruana & de Sa (1996, 2003) show that some inputs work better as extra *outputs* [Abs]. This is the direct ancestor of variant 1. Jonschkowski et al. (2016) put multi-task learning, multi-view learning and LUPI in one framework [Abs].

**Fair evaluation (Provodin et al. 2025, TMLR) [FT, arXiv v1]:**
- Earlier gains from generalized distillation and TRAM disappear when baselines are trained to convergence.
- On SARCOS, the distillation gain is a target-scaling artifact: a teacher that outputs all zeros does best.
- "TRAM zeros", which replaces the privileged information with zeros, matches TRAM.
- On four real datasets there was no gain from privileged information, even though the teacher was far better.
- Their conclusion: there is "no solid empirical or theoretical evidence" that knowledge transfer works in realistic settings.

Related cautions:
- Serra-Toro et al. (2014): random features used as privileged information gave the same SVM+ gain [Sec].
- Stanton et al. (2021): students often do not match their teachers [Sec].
- Mobahi et al. (2020): self-distillation in kernel regression acts as extra regularisation [Sec]. This is why a self-distillation control is needed.

**Metric: LUPI gain.** Our planned "gap closed" metric already exists as the **LUPI gain**, (B − A)/(B − C), where:
- B is the no-PI model's error;
- A is the student's error;
- C is the oracle's error.

The idea comes from Vapnik & Izmailov (2015), who report recovering about 70% of the error gap. Martínez-García et al. (2025) give the formal definition [FT]. **Decision (mk, 2026-11-18):** we use the name "LUPI gain" and cite Vapnik & Izmailov (2015).

**Privileged information in engineering.** Uses are rare:
- Photovoltaic forecasting [Sec].
- A winding-machine process [Sec].
- Building energy [Sec].
- Seismic design, using pushover-curve embeddings as privileged information (Zaker Esteghamati & Bakhtiari 2026) [Sec].
- **Mazloom et al. (2026, EAAI): the closest engineering-surrogate LUPI paper** [FT].
  - A teacher fuses primary inputs with training-only "privileged modalities".
  - A **representation-level** distillation loss passes its latent to a primary-only student.
  - Benchmarks: cylinder drag from sparse probes, stress concentration in a plate, and slope stability.
  - They compare teacher, student and a primary-only baseline over 3-fold CV × 5 seeds, and report up to 30% lower error, mostly at low data.
  - We saw no self-distillation or PI-zeroed control.
  - It touches neither pumps nor nameplate-to-curve prediction. Its representation-level distillation is worth testing as a fourth student variant.
- Tang et al. (2026, RESS) use a simulated bearing-dynamics model as "high-fidelity privileged information" for remaining-useful-life regression [Abs].

In turbomachinery, privileged information and distillation appear only for **fault or health monitoring**:
- Gas-turbine vibration fault detection with a teacher that sees privileged context (arXiv:2604.14766) [Abs].
- Gear-pump fault diagnosis with modalities missing in flight, PGMTKD (Li et al. 2025, MSSP) [Abs].
- Axial-piston-pump wear and fault diagnosis [Sec].
- Zhou et al. (2026, *Measurement*) estimate flow and head for one pump system and use distillation **only for model compression** [Abs].

## 4. Novelty and name

- **Novelty.** We found no prior use of privileged information, teacher–student distillation, or geometry-auxiliary multi-task learning for predicting the performance curve of an *unseen* pump or turbomachine from nameplate data. We searched arXiv, Semantic Scholar, OpenAlex, Crossref and about 30 web queries, including Chinese terms.
  - **Update, 2026-11-18:** Compendex/Inspec (2 queries, 43 + 26 records) and Web of Science Core Collection (3 queries, 12 + 6 + 9 records) were searched through UVic. They found **no new overlap**. The only new pump papers were Sun 2024 (a single-pump GP) and Zhang 2026 (a CFD-based efficiency-curve model for pump-turbines).
  - The four papers flagged earlier (Mazloom 2026, Zhou 2026, PGMTKD 2025, Tang 2026) are now read, and none overlaps.
  - **Still not searched:** Scopus, CNKI, Google Scholar.
- **Name.** "LUPINet", "LUPI-Net" and "LupiNet" returned nothing on arXiv, Semantic Scholar, OpenAlex, Crossref, Zenodo, PyPI, npm, CRAN, Hugging Face or GitHub names. The exact string belongs to an unrelated Finnish broadband company (Lupinet Oy). Near collisions: **LUPIN** (a precipitation-nowcasting CNN, arXiv:2402.10747) and LumiNet (knowledge distillation, arXiv:2310.03669). PUMPNET (Ma et al., *Energy Informatics* 2021) detects pool-pump operation from smart-meter data. "PiNet" is used by at least four ML works. **Verdict: free for academic use.** Google Scholar and DBLP could not be checked.

## 5. Implications for our design

1. **Report the split as the contribution.** Most prior work splits by point, splits at random, or works in-sample. A leave-whole-size-out benchmark on real catalog curves is new on its own.
2. **Baselines to reimplement** (all on nameplate inputs, with grouped CV by size):
   - Physics prior: affinity, trim and MEI laws plus the parabola.
   - Pooled normalised polynomial (PAT line).
   - Gordon-style "peak + shape" parameter regression.
   - XGBoost on dimensionless features (Brisbois).
   - Small MLP (Rossi & Renzi).
   - Constrained SVR (Luo 2022).
   - Liu-style GP correction of the physics prior.
   - Ke-style pretrain-then-fine-tune (few-shot only).
   - Huang-style residual-loss network (geometry subset only).
   - TabPFN.
3. **Fairness checklist** (Provodin et al. and related work):
   - Equal tuning budget, and train every model to convergence.
   - No-privileged-information twins with matched capacity.
   - Privileged information replaced by zeros or a constant, permuted across sizes, and random-feature privileged information as controls.
   - A self-distillation control.
   - No temperature on regression targets.
   - At least 10 seeds.
   - Learning curves against the number of training sizes.
   - Show that the oracle is significantly better before reporting LUPI gain, and always report raw errors too.
4. **The oracle must not be trivial.** Privileged information containing the power curve gives efficiency exactly, so it stays an ablation (BRIEF §6). Even the head curve alone may be "too predictive" (Ortiz-Jimenez 2023; Yang 2022). Report teacher quality explicitly.
5. **Secondary benchmarks, approved by mk on 2026-11-18.** All use real data with natural privileged information, mostly for regression:
   - SARCOS, where the privileged information is the other joint torques. It replicates the Lopez-Paz and Provodin setup.
   - Parkinson's Telemonitoring (UCI 189, CC BY 4.0), which has few subjects and many recordings, like our few sizes with many curves.
   - PM2.5 Five Chinese Cities (UCI 394, CC BY 4.0), where the privileged information is intermediate hourly states; LuPTS is the chained baseline.

## 6. Still to verify before writing the paper

- ~~Chai 2025 and Luo 2025 full texts~~: done (see `paywalled_papers_notes.md`).
- ~~Compendex and Web of Science pass~~: done. CNKI and Scopus remain optional.
- EU 547/2012 coefficients against the DOE text form; units.
- Gülich's η_opt correlations. Needs SpringerLink through UVic.
- Vapnik & Vashist 2009 full text: which benchmarks were used.
- Provodin TMLR camera-ready versus arXiv v1.
- The four unread papers in §4.
- A Compendex, Web of Science and CNKI pass with the strings in `search_log.md`.
