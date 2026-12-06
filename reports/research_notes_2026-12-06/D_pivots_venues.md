# LUPINet: pivots, venues, secondary LUPI datasets (checked 2026-12-06)

Legend: **V** = checked against a live source today (URL given). **UNVERIFIED** = from memory or inference, not checked today.

## 0. Key facts checked

- **Competitor, confirmed (V).** Narváez-Cuadro, Coronado Hernández, Pérez Sánchez, Sánchez Romero, Ramos, "Improving dimensionless centrifugal pump characteristic curve prediction through the incorporation of specific speed using Machine Learning", ECWS-10 proceedings, published 19 Nov 2026. https://sciforum.net/paper/38148
  - Data: 970 pumps in four types (submersible, split-case, single-stage, horizontal axial).
  - Inputs and targets: from Q/Q_BEP alone, or from Q/Q_BEP plus n_Q, it predicts H/H_BEP and η/η_BEP. Models are MATLAB regressors.
  - Evaluation: 5-fold cross-validation plus a 20% test split. **The abstract does not say whether the split was by pump or by point.** This is the main opening.
  - Results: R² for H/H_BEP 0.795→0.985 (single-stage); η/η_BEP 0.819→0.960 (submersible); split-case H 0.900→0.987.
  - What they do not do: they assume the BEP (Q, H, η) is known and predict only the *normalized shape*. They do not predict the absolute η_BEP from nameplate data, give no uncertainty, and use no physics baseline or LUPI.
  - **Consequence for LUPINet:** we must (a) predict the absolute η curve including η_BEP, (b) split by pump or by family, and (c) report the n_Q-only shape model as a baseline.
- **LUPI critique, confirmed (V).** Provodin et al., "Rethinking Knowledge Transfer in Learning Using Privileged Information", arXiv 2408.14319; OpenReview forum dg1tqNIWg3 (TMLR). https://arxiv.org/abs/2408.14319 , https://openreview.net/forum?id=dg1tqNIWg3
- **Original LUPI paper (V).** Vapnik & Izmailov, JMLR 2015. https://jmlr.org/papers/volume16/vapnik15b/vapnik15b.pdf
- **Related in-situ work (V).**
  - Bordeasu et al., "Estimation of Centrifugal Pump Efficiency at Variable Frequency for Irrigation Systems", Sustainability 2024. https://www.mdpi.com/2071-1050/16/10/4134
  - Wang (et al.), "Data-driven energy models for existing VFD-motor-pump systems". https://www.semanticscholar.org/paper/03ca5948d5adba1d2aaf9d04134cc5f818aade7e — co-author "Song", venue and year UNVERIFIED.
- **Pumps-as-turbines ML (V).**
  - Brisbois et al., database of 145 PaT BEPs. https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4174864
  - Telikani et al., Applied Energy 2023, evolutionary ANN predicting BEP and off-design curves. https://www.sciencedirect.com/science/article/abs/pii/S0306261922015732
  - Review: https://pmc.ncbi.nlm.nih.gov/articles/PMC10881369/
- **TabPFN (V).** Hollmann et al., Nature 2025. https://www.nature.com/articles/s41586-024-08328-6
- **Conformal bands for functional data (V).** Diquigiovanni et al., JMVA 2022. https://www.sciencedirect.com/science/article/pii/S0047259X21001573

## 1. Pivot options

Scores run 1–5 (5 = best).
- **Novelty:** how new the idea is compared with the literature above.
- **Feasibility:** whether the data we have (Xylem 1710: 28 sizes and 220 curves; TU Darmstadt catalogue: 296 types) is enough.
- **Fit:** fit to an ML or IEEE venue.

| # | Framing | Nov. | Feas. | Fit | Verdict |
|---|---|---|---|---|---|
| a | Benchmark: pump-level holdout, physics vs ML for curve prediction | 3 | 4 | 3 (IEEE Access / EAAI 4; NeurIPS E&D 2) | **Strong fallback.** It turns the Narváez gap (split type unclear, BEP assumed known) into the contribution. Too small for NeurIPS E&D. **Licensing risk:** redistributing Xylem brochure curves may infringe copyright. Release code plus digitization scripts and derived features, or get permission. |
| b | Negative result: "when does LUPI help" across several engineering datasets | 4 | 4 | 4 (TMLR, IJCNN, ICMLA) | **Best ML-venue pivot.** It builds on Provodin et al. (TMLR) directly. Needs at least 5 datasets (section 3), fair baselines (same capacity, feature distillation, multi-task with PI as an auxiliary target), and a diagnostic for when PI helps. TMLR suits it: it judges claims, not novelty. |
| c | Physics residual + conformal intervals for efficiency curves | 3 | 5 | 4 | **Add this to the main paper whatever happens.** It is cheap. Use split or jackknife+ conformal with pump-level exchangeability, and functional bands (Diquigiovanni 2022). This answers "R² 0.96 but how wrong for *my* pump?" — something Narváez does not give. |
| d | Curve as output, shape-constrained (concave η, monotone H, η(0)=0) | 3 | 4 | 3 | A good method component, e.g. a parameterized curve (η = aQ + bQ² ...), shape-constrained splines, or monotone or concave networks. Neural operators are overkill at n≈300 and reviewers will notice. Use it as an ablation or design choice, not the headline. |
| e | Few-shot field calibration: nameplate + 1–2 measured points | 4 | 4 | 4 | **Strong practical angle.** Simulate it by holding out pumps and revealing k ∈ {0,1,2,3} points. Compare a meta-learned or hierarchical Bayesian prior against an affinity-law physics fit. LUPI fits naturally: the teacher sees the full curve, the student sees nameplate plus k points. Feasible with current data. |
| f | Inverse problem: in-situ efficiency from SCADA/VFD data | 3 | 1–2 | 3 | **Not feasible** without operating data. Public pump-station SCADA with a ground-truth η is rare (UNVERIFIED that none exists). Mention it as future work only. |
| g | Wider turbomachinery transfer (fans, compressors, PaT) | 4 | 2 | 3 | Data is the bottleneck. PaT has about 145 BEPs (Brisbois) and is not open. Fan and compressor maps are mostly proprietary (UNVERIFIED). A small demonstration of transfer to PaT, using the pump→turbine relationship as PI, might work as a section. |
| h | TabPFN or LLM foundation models for engineering curves | 2–3 | 5 | 3 | Must be a **baseline**, not a pivot. TabPFN targets small tabular data (<10k samples, V). If it matches LUPINet, that is a finding by itself (supports b). LLM-as-regressor is weak and fashionable — skip it or include as one row. |
| i | Privileged info as manufacturer-specific data, federated/private release | 3 | 1 | 2 | No real multi-party data; any federated setup would be simulated. Low value. Skip. |

**Recommended stack if the head-curve teacher is weak:**
- Main IEEE paper: **(a)+(c)+(e)** — "Calibrated, physics-residual efficiency-curve prediction from nameplate data with few-shot field calibration", with a pump-level benchmark and the Narváez-style n_Q-shape model as a baseline.
- ML-venue paper: **(b)** as a separate TMLR / IJCNN paper that uses the pump data as one of several datasets.

## 2. Venues

Deadlines checked today are marked V. Note: NeurIPS 2026 renamed its Datasets & Benchmarks track to "Evaluations & Datasets".

| Venue | Deadline / timing | Scope fit | Page limit / review / acceptance |
|---|---|---|---|
| **IJCNN 2027** (Cape Town, 14–18 Jun 2027) | **Regular papers 31 Jan 2027** (V); notification 15 Mar 2027 (V). https://ijcnn.org/2027/authors/call-for-papers | Good for (b) or the main paper; IEEE-published. | About 8 pages IEEE format (UNVERIFIED); acceptance about 40–50% (UNVERIFIED). Not part of WCCI in 2027; WCCI was 2026. |
| **IEEE CASE 2027** (Linz, 23–27 Aug 2027) | **Full papers 1 Mar 2027** (V); special-session proposals 15 Jan 2027 (V). https://www.ieee-ras.org/event/2027-ieee-23rd-international-conference-on-automation-science-and-engineering-case-71151/ , http://attend.ieee.org/case-2027/ | Good for industrial or automation framing, (e)+(c). The T-ASE presentation-only route exists (V, beri.net). | 6 pages plus extras (UNVERIFIED). |
| **IEEE ICMLA 2027** | ICMLA 2026 deadline was 8 Mar 2026, extended to 31 May 2026 (V: https://www.icmla-conference.org/icmla26/keydates.html). The 2027 deadline is likely March to May 2027 (UNVERIFIED). | Applied ML; a good fit, with lower prestige. | 8 pages (UNVERIFIED). |
| IEEE BigData 2027 | Usually about August, conference in December (UNVERIFIED). | Weak fit (n≈300 is not big data). | — |
| **AISTATS 2027** | **Closed.** Full papers were due 6 Oct 2026 (V). https://virtual.aistats.org/Conferences/2027/Dates | — | Target AISTATS 2028 (about Oct 2027) with (b). |
| ICLR 2027 main | Closed (25 Sep 2026, V). Workshops 29–30 Apr 2027; suggested workshop-paper deadline **about 1 Feb 2027** (V). https://iclr.cc/Conferences/2027/CallForWorkshops | Workshops (AI4Science, tabular / foundation models) suit a short (b) or (h) paper. The list of accepted workshops was not checked (UNVERIFIED). | 4 pages, non-archival. |
| **NeurIPS 2027 Evaluations & Datasets** | The 2026 deadline was 6 May 2026 (V: https://neurips.cc/Conferences/2026/CallForEvaluationsDatasets). 2027 is likely early to mid May 2027 (UNVERIFIED). | Poor fit for (a) alone: the data is too small and has licensing questions. Only plausible for (b) as a "LUPI evaluation suite". | 9 pages; about 25–35% acceptance (UNVERIFIED). |
| ML4PS | The 2026 edition is **standalone at Georgia Tech, 11 Dec 2026** (V: https://ml4physicalsciences.github.io/), not a NeurIPS workshop. 2027 format UNVERIFIED. | Physics plus ML; workshop-level. | Non-archival short paper. |
| **TMLR** | Rolling. https://jmlr.org/tmlr/ | **Best ML home for (b)**: it judges correctness, not novelty, and published Provodin. | No strict page limit (about 12 pages typical); about 2–4 months (UNVERIFIED). |
| **IEEE Access** | Rolling. | Broad; fine for (a)+(c)+(e). | About 4 weeks to decision; about 20% acceptance (V: https://ieeeaccess.ieee.org/about/rapid-peer-review/). APC about $2,160 (third-party source, V: manusights). |
| IEEE TNNLS | Rolling. | Needs real methodological novelty in neural networks; LUPI-on-pumps alone is unlikely to pass. | Long review times (6+ months, UNVERIFIED); acceptance about 15–20% (UNVERIFIED). |
| IEEE Trans. Industrial Informatics (TII) | Rolling. | Industrial ML; would need a strong industrial story (e). | Short-paper format, strict page limits (about 8–10 pages, UNVERIFIED); high desk-reject rate. |
| IEEE T-ASE | Rolling. | Automation; (e) fits. | UNVERIFIED. |
| **Engineering Applications of AI (EAAI)** | Rolling. | **Very good fit** for (a)+(c)+(e). | IF 9.0; 27 days to first decision; 85 days to decision after review; APC $3,040 (OA optional) (V: https://www.sciencedirect.com/journal/engineering-applications-of-artificial-intelligence). Reviews vary (scirev). |
| Applied Energy / Energy | Rolling. | Needs an energy-savings case study (for example kWh saved by better pump selection). | High bar on energy impact (UNVERIFIED). |
| J. Fluids Engineering (ASME) | Rolling. | Fluids audience; less ML credit. | UNVERIFIED. |
| Scientific Data / Data in Brief | Rolling. | Only if the data can legally be redistributed (Data Descriptor format, V). Brochure-derived data is risky. TU Darmstadt catalogue licence: UNVERIFIED. | — |

**Suggested timeline:**
- **31 Jan 2027:** IJCNN.
- **1 Feb 2027:** ICLR workshop as a short version (non-archival, so it does not conflict).
- **1 Mar 2027:** CASE as the backup.
- **Rolling:** journal version to EAAI or IEEE Access.
- **Spring 2027:** (b) to TMLR.

## 3. Secondary LUPI benchmarks in engineering (in addition to SARCOS, Parkinson's, PM2.5)

| Dataset | Source (V) | Natural PI split | Notes |
|---|---|---|---|
| **Severson/Attia battery cycle life** (124 LFP cells, 150–2,300 cycles) | https://github.com/rdbraatz/data-driven-prediction-of-battery-cycle-life-before-capacity-degradation ; data at https://data.matr.io/1/ | x = features from the first 100 cycles; PI = later-cycle capacity and IR trajectory (cycles 100–500); y = cycle life | **Best match**: the PI is the "full curve", just like the pump task. Small n (124) — like ours. |
| **NASA C-MAPSS (FD001–4) and N-CMAPSS** | https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/ ; https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data | x = early or partial sensor window; PI = full run-to-failure trajectory, or hidden health parameters (N-CMAPSS gives degradation states); y = RUL | N-CMAPSS health parameters are especially clean PI. |
| **UCI Combined Cycle Power Plant** (9,568 rows, 4 features) | https://archive.ics.uci.edu/dataset/294/combined+cycle+power+plant | Weak: only 4 features. You could make exhaust vacuum V the PI (a plant-internal measurement) and the ambient AT, AP, RH the x. | Easy sanity benchmark; the PI is artificial. |
| **Wind farm SCADA** (Kelmarsh, Penmanshiel, Hill of Towie) | Penmanshiel: https://windlab.hlrs.de/dataset/zenodo-16807304 ; Hill of Towie: https://windlab.hlrs.de/en/dataset/zenodo-14870023 (Kelmarsh named in the same listing) | x = nacelle wind speed/direction; PI = met-mast or lidar wind, neighbouring-turbine data, or detailed status/event logs; y = power | Power curve = an engineering curve, so it is a good counterpart to the pumps. |
| Gas turbine CO/NOx emissions (UCI) | UNVERIFIED (UCI id 551) | x = ambient conditions; PI = turbine-internal sensors (TIT, TAT, CDP) | Probably viable. |
| NASA / Calce battery, Oxford degradation | UNVERIFIED | similar to Severson | |
| Compressor / fan maps | Mostly proprietary (UNVERIFIED) | — | Not recommended. |
| PaT database (Brisbois, 145 BEPs) | https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4174864 | x = pump-mode BEP; PI = full pump curve; y = turbine-mode BEP | Availability of the data UNVERIFIED (probably on request). |

**For (b):** report results on each dataset against the fair baselines Provodin et al. recommend. Measure "PI informativeness", e.g. how much better the teacher is than the student, or the mutual information between PI and y given x. Show where the LUPI gain correlates with it. That correlation is the publishable result, whatever the sign.
