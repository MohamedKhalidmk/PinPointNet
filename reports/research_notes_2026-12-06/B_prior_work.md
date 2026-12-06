# B. Prior work check for LUPINet (2026-12-06)

Scope: what is **new** relative to `/Users/mk/Desktop/mk/LUPINet/lit_review/related_work.md` (2026-11-18) and `methods_table.csv`, plus confirmation of items that file marked [Abs]/[Sec].
Tags: **[V-FT]** read full page/text live today; **[V-Abs]** live abstract/metadata only; **[V-Sec]** live secondary source (citing doc, snippet); **UNVERIFIED** = could not confirm live.

Headline: the existing review **does not mention** the Narváez-Cuadro et al. ECWS-10 paper. It is the closest prior work found so far and must be added.

---

## 1. Main threat: Narváez-Cuadro et al., ECWS-10 (Nov 2026)

**Citation [V-Abs]:** María A. Narváez-Cuadro, Oscar Coronado Hernández, Modesto Pérez Sánchez, Francisco Sánchez Romero, Helena Ramos, "Improving dimensionless centrifugal pump characteristic curve prediction through the incorporation of specific speed using Machine Learning", *Proceedings of the 10th International Electronic Conference on Water Sciences (ECWS-10)*, 24–27 Nov 2026, MDPI/Sciforum. Session S7 (Remote Sensing, AI and New Technologies in Water Sciences). Published on Sciforum **19 Nov 2026**. URL: https://sciforum.net/paper/38148 (WebFetch got 403; read via Firecrawl scrape).
- Affiliations: UPV Valencia (Narváez-Cuadro PhD programme; Pérez-Sánchez; Sánchez-Romero), Univ. of Cartagena, Colombia (Coronado-Hernández), IST/CERIS Lisbon (Ramos).
- No DOI, no full-text PDF and no proceedings-journal version found (searched exact title; Google-type web search 2x). Only the abstract is public as of today. **A full paper may appear later in an MDPI proceedings journal; re-check before submission.**

**What the abstract says (all [V-Abs]):**
- Database: **970 centrifugal pumps**, four typologies: submersible, split-case, single-stage, horizontal axial-flow.
- Curves normalised by BEP: Q/Q_BEP, H/H_BEP, e/e_BEP.
- "Regression models were developed in MATLAB". **Model family not named** in the abstract (could be anything in MATLAB's Regression Learner: GPR, trees, SVR, NN). UNVERIFIED.
- Two input sets compared: (i) Q/Q_BEP only; (ii) Q/Q_BEP + specific speed n_Q.
- Validation: "5-fold cross-validation and an independent 20% test dataset".
- Results: single-stage H/H_BEP R² 0.795 → 0.985; submersible e/e_BEP R² 0.819 → 0.960; split-case H/H_BEP R² 0.900 → 0.987; RMSE reductions "across most models"; axial-flow "negligible changes" because baseline already near-perfect.
- Claims n_Q "increases model robustness and generalization capability".

**What it does NOT do / does not state (key for positioning):**
1. **Predicts only the normalised shape** η/η_BEP(Q/Q_BEP). Its inputs require Q_BEP to be known and it never predicts the **absolute BEP efficiency level η_BEP**. The abstract contains no η_BEP model. [V-Abs: inferred from the stated inputs/outputs.]
2. **Split level not stated.** "5-fold CV" and "independent 20% test" are not said to be by pump. Because each row is a (pump, Q/Q_BEP) point, a random split very probably puts points of the same pump on both sides (point-level leakage). This is our **inference — UNVERIFIED** until the full text appears. Say "split not stated" in the paper.
3. R² on normalised curves is inflated by construction: η/η_BEP = 1 at q = 1 for every pump, and q alone explains most variance (baseline R² already 0.8–0.99). Absolute errors in efficiency points are not reported in the abstract.
4. No physics prior (no Gülich/HI/MEI level, no affinity/trim laws), no speed or diameter scaling, no uncertainty, no privileged information.
5. **No data release** is mentioned. UNVERIFIED whether the 970-pump database will be shared.
6. Typology is used as a stratification (separate models per type) — LUPINet should either do the same or include type as a nameplate feature.

**Consequences for LUPINet:**
- It pre-empts the claim "nobody has predicted normalised efficiency curves across hundreds of catalogue pumps with n_s as a feature". LUPINet's novelty must sit in: (a) predicting the **absolute** η(Q) curve (level + shape) from nameplate only; (b) **pump-level / size-level holdout**; (c) physics prior + residual; (d) privileged information.
- **Add it as a baseline:** a per-typology regression of η/η_BEP on (q, n_Q) — reimplementable as a polynomial/GPR/GBM in (q, n_Q) — combined with a nameplate η_BEP estimate (Gülich / HI / PSAT-MEASUR) to get absolute curves. Report both their metric (R² on η/η_BEP) and ours (absolute efficiency-point error, pump-level holdout), so a reviewer can see their R² ≈ 0.96 translates into what error in points.
- Cite it as concurrent work (published 19 Nov 2026, one day after the existing review was written).

### 1b. Earlier work by the same group (Pérez-Sánchez / Sánchez-Romero / López-Jiménez / Ramos)
- **Pérez-Sánchez, Sánchez-Romero, Ramos, López-Jiménez (2020)**, "Improved Planning of Energy Recovery in Water Systems Using a New Analytic Approach to PAT Performance Curves", *Water* 12(2):468, doi:10.3390/w12020468 [V-Abs via DOAJ/MDPI search snippet: https://www.mdpi.com/2073-4441/12/2/468/htm]. Predicts turbine-mode BEP from pump-mode BEP and gives empirical head/power/efficiency vs flow expressions normalised by BEP; validated on **181 PATs** (the existing review already has this as Pérez-Sánchez 2020 [FT]; consistent).
- **Macías Ávila, Sánchez-Romero, López-Jiménez, Pérez-Sánchez (2021)**, "Definition of the Operational Curves by Modification of the Affinity Laws to Improve the Simulation of PATs", *Water* 13(14):1880, doi:10.3390/w13141880 [V-Abs: https://www.mdpi.com/2073-4441/13/14/1880/htm ; repository copy https://riunet.upv.es/handle/10251/182487]. Regression-modified affinity laws for PATs at variable speed. **New for our review:** a speed-law correction (like Sârbu–Borza / Liu 2022) — cite in §2 "speed" baselines. Turbine mode, not pump mode.
- No other Narváez-Cuadro or Coronado-Hernández pump-curve ML paper found (2 searches). The ECWS-10 abstract appears to be the first ML paper from this line.

---

## 2. Physics / empirical correlations

| Item | Status | What we verified | Source |
|---|---|---|---|
| **Gülich η_opt(n_q, Q)** | [V-Sec] | A thesis quoting Gülich gives η = 1 − 0.095·(Q_ref/Q_opt)^m − 0.3·(0.35 − log(n_q/23))²·(Q_ref/Q_opt)^0.05, Q_ref = 1 m³/s (thesis eq. 3.14). The exponent m (Gülich: function of Q and n_q) and the book's stated scatter **could not be read** (book paywalled; thesis PDF not text-extractable here). Exponent shown in snippet as 0.20 — treat as UNVERIFIED. | Khan, M.F., *Design and Optimization of Low-Specific Speed Centrifugal Pump*, MASc thesis, Univ. of Waterloo, https://uwspace.uwaterloo.ca/bitstreams/7161520f-f4c1-447f-ada0-9ed55de6974b/download ; Gülich, *Centrifugal Pumps*, 4th ed., Springer 2020, ISBN 978-3-030-14787-7, https://www.springer.com/978-3-030-14787-7 |
| Gülich accuracy vs catalogues | **UNVERIFIED** | Not found online. Still needs the book (UVic SpringerLink). | — |
| **HI 20.3 (2020) attainable efficiency** | [V-FT of HI article] | BEP-only estimate from pump type, BEP flow, head/stage, speed; specific-speed reduction chart (example: Ns 959 → −6.8 points); a "normal deviation" band (example ±2.5 points at 5,000 gpm). **No curve-shape method.** Number of pumps behind the charts not stated. 2020 edition supersedes 2015. | https://www.pumps.org/2023/08/08/a-guide-for-pump-efficiency-prediction-attainable-efficiency-in-rotodynamic-pumps/ ; https://www.pumps.org/product/hi-20-3-2020-rotodynamic-pump-efficiency-prediction/ |
| **Europump "European Guide to Pump Efficiency for Single Stage Centrifugal Pumps" (2003)** | [V-FT] | Efficiency plots built from **manufacturers' catalogue curves** ("catalogue mean of best-efficiency points" at max impeller diameter, corrected for head). Specific-speed correction C; the Anderson correction and alternatives did not give an "optimum" fit, so an intermediate correction minimising scatter was chosen, "no strict theoretical justification". Underlying data: EC SAVE study 2001. | https://www.europump.net/files/Publications/Guides/EU_pumpguide_final.pdf |
| **Anderson area-ratio method** | [V-Sec] | Anderson introduced area-ratio principle (1938); Anderson 1980 ASME "Prediction of Head, Quantity and Efficiency in Pumps – the Area Ratio Principle". Needs geometry (impeller outlet vs casing throat area) → it is a **privileged-feature** method, not nameplate. Anderson's correction is the one in the Europump guide. | https://pumpsandsystems.com/impact-area-ratio ; Anderson, *Centrifugal Pumps*, Elsevier, https://shop.elsevier.com/books/centrifugal-pumps/anderson/978-0-85461-076-1 |
| **EU 547/2012 MEI** | [V-Sec] partly | Annex III: x = ln(n_s), y = ln(Q [m³/h]), C from table by type/speed/MEI; Annex II phased MEI 0.1 (2013), 0.4 (2015). The 0.947/0.985 PL/OL factors were not re-read today (existing review has them [FT]). A **revision** of 547/2012 is in progress (Council doc lists committee vote 2025; adoption possibly 2026) — check before submission whether a new regulation replaced it. | https://legislation.gov.uk/eur/2012/547/annex/III/2020-01-31 ; https://eur-lex.europa.eu/eli/reg/2012/547 ; https://data.consilium.europa.eu/doc/document/ST-8225-2025-ADD-1/en/pdf |
| **Curve shape vs n_q** | [V-FT] | KSB lexicon: H–Q steeper and η peak more pointed as n_q rises; low-n_q pumps have flat η peaks; shows normalised (% of BEP) curves vs n_s, including a Stepanoff-based chart (n_q = 35). Qualitative only — **no closed-form η/η_BEP = f(q, n_q) correlation found** in standard references online. | https://www.ksb.com/en-global/centrifugal-pump-lexicon/article/characteristic-curve-1117926 |
| Stepanoff (1948/1957), Karassik *Pump Handbook* | **UNVERIFIED** (books, cited via secondaries) | Stepanoff, *Centrifugal and Axial Flow Pumps*, Wiley 1948, cited by https://pumpsandsystems.com/centrifugal-pump-specific-speed | — |
| Sârbu–Borza | already [FT] in existing review | not re-checked | — |
| **Published accuracy of these correlations vs measured catalogues** | **Not found** | No head-to-head study of Gülich vs HI vs Anderson vs MEI on catalogue curves was found (2 searches). Europump guide only reports that existing n_s corrections fit poorly. → **A benchmark of these physics baselines on a real catalogue at pump-level is itself a contribution.** | — |

---

## 3. Hybrid physics-ML / transfer / GP / meta-learning for pump, fan, compressor curves (2023–2026)

New or newly confirmed items (none uses privileged information; none predicts unseen-pump absolute η(Q) from nameplate):
- **Ke, Xu, Ma, Wu, Zhao (2025)**, "Development of a Pump Characteristic Curve Prediction Model Using Transfer Learning", *Processes* 13(6):1682, doi:10.3390/pr13061682 [V-Abs]: pretrain on curve data, fine-tune on target pump; 5.2% vs 48.1% error with limited data. Target-pump data needed → few-shot, not zero-shot. https://mdpi.com/2227-9717/13/6/1682 (consistent with existing review).
- **Akiev, Ergür, Schirger, Müller, Hinterleitner, Bartz-Beielstein (2026)**, "Physics-based Approximation and Prediction of Speedlines in Compressor Performance Maps", arXiv:2603.11317 [V-Abs]: superellipse parameterisation of each speedline (surge, choke, curvature, shape), fitted from sparse measurements on industrial turbocharger data; proposes hybrid physics-ML mapping as future work. **New**; analogous "parametric curve + learn parameters" idea; needs measurements of the target machine. https://arxiv.org/abs/2603.11317
- **Vadadkar, Rodenbücher, Kropp, Morawietz, Henning, Lämmle, Velte-Schäfer (2026)**, "Exploring the tabular foundation model TabPFN for performance map prediction of variable-speed heat pumps and compressors", journal article [V-Sec: Fraunhofer ISE publication list, https://www.ise.fraunhofer.de/en/business-areas/energy-efficient-buildings/heat-pumps/quality-assurance.html ; record https://publica.fraunhofer.de/handle/publica/523186 (bot-blocked)]. Author list confirmed (existing review's "Vadadkar et al. 2026" is correct). **Journal and DOI UNVERIFIED.**
- Fazaa et al. (2026), IEA Heat Pump Conference paper on AI along the heat-pump value chain [V-Sec]: notes variable-speed HP maps need >100 points and that polynomial/small-NN models are machine-specific. https://heatpumpingtechnologies.org/?p=67378
- Liu et al. 2022 (*Sensors*, affinity law + local GPR, one pump, speed only) re-confirmed [V-Abs]: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9185542/
- Meta-PINNs for turbomachinery flow fields (arXiv:2603.07740, 2026) and C(NN)FD (arXiv:2503.14369) — flow-field surrogates, not curve-from-nameplate. Not overlapping.
- Fans: only measured/CFD-based regressions for specific fans (e.g., MDPI *IJTPP* 2024, polynomial vs SVR for parallel supply fans, https://www.mdpi.com/2504-186x/9/4/32). **No fan or compressor work predicting an unseen machine's map from nameplate data was found.**
- Chai et al. 2025 (*Energy*, 63 commercial pumps, mechanism-embedded NN) re-surfaced via https://ideas.repec.org/a/eee/energy/v326y2025ics0360544225019322.html — already in review.

Search coverage today: Firecrawl research index (arXiv/PubMed/other) 4 queries; web 10 queries. Google Scholar/Scopus still not searched directly.

---

## 4. LUPI / distillation / auxiliary-task learning for small tabular regression

**Confirmations of items in the existing review:**
- **Provodin, van den Akker, Katsimerou, Kaptein, Pechenizkiy**, "Rethinking Knowledge Transfer in Learning Using Privileged Information", **TMLR 2025** [V-Abs]. OpenReview id dg1tqNIWg3 (https://openreview.net/forum?id=dg1tqNIWg3); ML Anthology https://mlanthology.org/tmlr/2025/provodin2025tmlr-rethinking ; code https://github.com/danilprov/rethinking_lupi ; arXiv:2408.14319. **Also presented as a poster at the NeurIPS 2024 workshop "Scientific Methods for Understanding Neural Networks"** (https://neurips.cc/virtual/2024/103177) — the TMLR version is the one to cite. Claims confirmed in abstract: apparent gains often due to dataset anomalies or model-design changes; SOTA LUPI methods (generalized distillation, marginalisation with weight sharing/TRAM) fail to transfer knowledge across several domains. TMLR month UNVERIFIED; camera-ready vs arXiv v1 diff still unchecked.
- **Ortiz-Jimenez, Collier, Nawalgaria, D'Amour, Berent, Jenatton, Kokiopoulou**, "When does Privileged Information Explain Away Label Noise?", **ICML 2023**, PMLR 202:26646–26669 [V-Abs]. https://proceedings.mlr.press/v202/ortiz-jimenez23a.html ; arXiv:2303.01806. Confirmed: when PI is too predictive of the label, PI methods often do worse than no-PI baselines. (Classification, label-noise setting — note that transfer to our noise-free-ish regression is an analogy.)
- **Yang, Sanghavi, Rahmanian, Bakus, Vishwanathan**, "Toward Understanding Privileged Features Distillation in Learning-to-Rank", **NeurIPS 2022** main track [V-Abs]. https://papers.neurips.cc/paper_files/paper/2022/hash/aa31dc84098add7dd2ffdd20646f2043-Abstract-Conference.html ; arXiv:2209.08754. Confirmed: PFD beats no-distillation, pretrain-finetune, self-distillation and generalized distillation; **non-monotone** effect — student improves then degrades as PI predictiveness rises (teacher variance); linear-model theory. Upgrade existing tag [Sec] → [V-Abs].
- **TabPFN v2**: Hollmann et al., "Accurate predictions on small data with a tabular foundation model", *Nature* 637 (2025), doi:10.1038/s41586-024-08328-6 [V-Abs]; outperforms tuned baselines on datasets up to 10k samples. Newer: TabPFN-2.5 (arXiv:2511.08667) and **TabPFN-3 Technical Report** (arXiv:2605.13986, May 2026, updated 30 Nov 2026) [V-Abs]. Use TabPFN v2 or 2.5 as the small-data baseline and state the version and license.

**New 2023–2026 items not in the existing review:**
- **Bokov, Schmitt, Dunjko, Wang (2026)**, "Quantifying the Value of Privileged Information Using a PAC-Bayesian Approach", arXiv:2609.12891 [V-Abs]. Algorithm-agnostic upper bound on extractable PI gain, computed from training risk. **Directly relevant**: a "potential LUPI gain" diagnostic we could compute before training students; also a competitor to our "LUPI gain" framing — cite and distinguish (theirs = upper bound on potential; ours = realised fraction of oracle gap).
- **Milanesio, Ingrosso, Osella (2026)**, "An Analytical Theory of Auxiliary Learning", arXiv:2609.29774 [V-Abs]. Teacher-student analysis of auxiliary-task training; closed-form error for linear nets showing benefit depends on task correlation and label noise. Theory support for variant 1 (multi-task with PI as auxiliary targets).
- **Ding & Akoglu (2026)**, "Toward Privileged Foundation Models: LUPI for Accelerated and Improved Learning" (PIQL), arXiv:2605.07799 [V-Abs]. PI in **pretraining of tabular foundation models**; architecture reconstructs PI from context at inference (a chained/"predict the PI" design). Relevant to our chained variant and to TabPFN baselines.
- **Shi, Hagrass, Klusowski (2026)**, "Coupled Training with Privileged Information and Unlabeled Data", arXiv:2605.23268 [V-Abs] (already cited as Shi 2026 in existing review; confirmed): joint training beats Two-Stage when PI is weak/noisy, with guarantees. Note it needs **unlabeled** data.
- **Yan, Odom, Pasunuri, Kersting, Natarajan (2023)**, "Learning with privileged and sensitive information: a gradient-boosting approach", *Frontiers in AI*, doi:10.3389/frai.2023.1260583 [V-Abs]. LUPI for gradient-boosted trees (classification). A tree-based LUPI baseline option.
- Kumari & Tanveer (2023), LSTSVR-PI, arXiv:2312.02596 [V-Abs] — twin-SVR regression with PI (existing review mentions twin-SVR variants generically).
- Jung & Johansson (2022) LuPTS nonlinear extension, arXiv:2209.07067 [V-Abs] — already in review as LuPTS.
- HME-PFD (arXiv:2611.29094, Nov 2026), ads-recommendation PFD — large-scale, not small tabular; mention only if needed.

**Net picture:** For small tabular regression, the most rigorous recent evidence (Provodin TMLR 2025) is that LUPI gains are fragile; the theory papers of 2026 (Bokov; Milanesio) give conditions/bounds rather than robust empirical wins. No 2025–2026 paper was found that shows a robust LUPI gain on a real small engineering regression with pump-/group-level holdout and the Provodin controls. Mazloom et al. 2026 (EAAI, already in review) remains the closest engineering-surrogate LUPI paper.

---

## 5. What is and is not novel for LUPINet

**NOT novel (must be cited, not claimed):**
- Predicting normalised η/η_BEP and H/H_BEP curves from Q/Q_BEP + specific speed with ML on a large (970-pump) catalogue database — **Narváez-Cuadro et al., ECWS-10, 2026**.
- BEP-normalised generic curves and polynomial fits (PAT line: Pérez-Sánchez 2020; Novara & McNabola 2018).
- Nameplate/BEP-level efficiency estimates from n_s and Q (Gülich; HI 20.3; Europump 2003; EU 547/2012 MEI; PSAT/MEASUR).
- Physics + data-driven residual for a **single** pump across speeds (Liu 2022 GPR; Macías Ávila 2021 modified affinity laws; Huang 2020 loss-residual network with geometry).
- Transfer learning for pump curves with target-pump data (Ke 2025); TabPFN for compressor/heat-pump maps (Vadadkar 2026).
- Generalized distillation, PFD, TRAM, multi-task-as-PI, chained "predict-the-PI" models, the LUPI-gain ratio, and the warnings about over-predictive PI (Lopez-Paz 2016; Yang 2022; Ortiz-Jimenez 2023; Provodin 2025; Martínez-García 2025/2026; Ding & Akoglu 2026).

**Still novel (as far as today's searches show):**
1. Predicting the **absolute** efficiency curve η(Q) — level **and** shape — of an **unseen pump** from nameplate data only (Q, H, n, P, D2), evaluated with a **pump-level / size-level holdout**. Narváez-Cuadro predicts shape only, needs Q_BEP, and does not state a pump-level split.
2. A **physics prior that composes** η_BEP correlations (Gülich/HI/MEI), curve-shape priors and affinity + trim laws, with an ML **residual across sizes and pumps** (prior residual work is single-pump or geometry-based).
3. **Privileged information** (geometry, full test curves, head/power curves) used only at training time for pump/turbomachinery **performance-curve** prediction; prior turbomachinery PI/distillation is fault diagnosis or compression only.
4. A head-to-head of multi-task, teacher–student and chained variants **with the Provodin-style controls** (PI-zeroed, permuted, random-feature PI, self-distillation, equal tuning) on a real small engineering regression — this would be a useful empirical answer to Provodin 2025 whichever way it comes out.
5. A pump-level benchmark of the classical correlations (Gülich, HI, MEI, Narváez-style normalised regression) on real catalogue curves, reporting error in efficiency points — no published accuracy comparison was found.
6. (If pursued) design-privacy angle: leakage test of how much geometry the student encodes.

**Required changes to the paper/plan:**
- Add Narváez-Cuadro 2026 to related work, methods table and baselines (normalised (q, n_Q) regression per typology + nameplate η_BEP estimate).
- Report R² on η/η_BEP as well as absolute-point errors so the comparison to their R² ≈ 0.96–0.985 is explicit; state that their split level is not reported.
- Add Bokov 2026 (PI value bound) and Milanesio 2026 (auxiliary-learning theory) to §3; consider computing the Bokov metric as a diagnostic.
- Re-check before submission: Narváez-Cuadro full paper/data; Gülich η_opt exponent and stated scatter (book); EU 547/2012 revision status; Vadadkar 2026 journal/DOI; Provodin TMLR camera-ready.
