# C. Privileged-information candidates, hand reconstruction, and fair evaluation (LUPINet)

Prepared 2026-12-06. Context read first: `lit_review/geometry_sources.md`, `lit_review/related_work.md`.

Evidence tags follow the project convention:
- **[FT]**: full text or full page read this session.
- **[Abs]**: abstract, publisher metadata or index record read this session.
- **[Sec]**: claim seen only in a search snippet or a third-party summary.
- **[Reason]**: my own engineering or ML argument; no source.
- **UNVERIFIED**: no live source found.

---

## 1. Privileged-information (PI) candidates

**Definitions.**
- PI means available when training, but not in the field.
- The field input is the nameplate: rated Q, H, n, P, D2.
- The target is the measured η(Q) curve.

**How each candidate is rated.**
- **Signal:** expected information about the η curve *beyond the nameplate*.
- **Leakage:** risk that the PI fixes η trivially, which makes the teacher an oracle (cf. Ortiz-Jimenez et al. 2023; Yang et al. 2022, below).
- **Public availability:** how easily it can be found in catalogues or papers.
- Rating scale: H = high, M = medium, L = low.

| # | Candidate | Signal for η curve | Leakage risk | Public availability | Notes / sources |
|---|---|---|---|---|---|
| 1 | **Full power curve P(Q)** | H | **Total** | H, in catalogues | η = ρgQH/P. With H(Q), η follows exactly, so it is a degenerate oracle. **Ruled out as PI; ablation only** [Reason; already in BRIEF §6]. |
| 2 | **Full head curve H(Q)** | H | **High** | H: catalogue curves give H, P, η and NPSH for each trim | Slope and shut-off rise correlate with ns and blade-angle choices, and so with the shape of η. It does not give η alone. Ortiz-Jimenez et al. (ICML 2023) find that PI too predictive of the label makes most PI methods worse than no-PI baselines [Abs, https://proceedings.mlr.press/v202/ortiz-jimenez23a.html]. Yang et al. (NeurIPS 2022) find that the most predictive privileged features did not give the best student ("non-monotonicity") [Sec, https://papers.neurips.cc/paper_files/paper/2022/file/aa31dc84098add7dd2ffdd20646f2043-Paper-Conference.pdf]. Use it, but report teacher error and an H-only-teacher ablation. |
| 3 | **NPSHr curve** | L–M | L | H: catalogue curves carry NPSH (KSB Etaline defines it at a 3 % head drop) [Sec, https://siurbliai.lt/wp-content/uploads/2020/10/ksb_etabloc_etanorm_curves.pdf] | Mostly set by inlet geometry (eye diameter, inlet blade angle). It tells about the suction design and the design-flow choice, and weakly about the BEP location. The link to η is indirect [Reason]. A good *weak, non-leaky* PI that can test the "too predictive" hypothesis. |
| 4 | **Shut-off head H0 (point)** | M | L–M | H: the first point on every catalogue curve | Yu et al. 2024 model H0 alone for 141 pumps (see related_work). It carries curve-steepness information. It is low-dimensional, so it is safer than the full H(Q) [Reason]. |
| 5 | **BEP location (Q_BEP, H_BEP, η_BEP)** | **H** | **High** for η_BEP; M for Q_BEP and H_BEP | H, from catalogue curves | η_BEP is a point of the label itself, so it is effectively the label's peak and leaks. Q_BEP/Q_rated is legitimate PI when rated ≠ BEP [Reason]. Keep η_BEP out of PI, or use it only as an "oracle peak" ablation. |
| 6 | **Real 1D impeller geometry** (D1, b2, β2, Z, wrap angle, volute throat area / area ratio) | M–H | L | **L**: Chai 2025 has 63 pumps, design point only; Luo 2022 has 30 pumps but "on request" (see geometry_sources.md) | It carries designer choices that the nameplate does not fix. Jekat's chart of 1/Y (area ratio) against Ns shows "the considerable range of area ratios which are used in actual pump designs" [FT, Henshaw, *Pumps & Systems* 2011, https://www.pumpsandsystems.com/article/impact-area-ratio/]. The best PI conceptually; the data are scarce. |
| 7 | **Hand-reconstructed 1D geometry** (from Q, H, n and design rules) | **≈0 beyond the nameplate** | L | Unlimited (computed) | A deterministic function of the nameplate. It is **feature engineering, not PI** (§2.4). |
| 8 | **Loss breakdown** (hydraulic, volumetric, mechanical, disk friction; Gülich-style) | M if it comes from real geometry or tests; ≈0 if from rules alone | **Medium–high**: the losses add up to 1 − η, so a *measured* breakdown determines η | L: rarely published; mostly single-pump CFD/ELM papers, e.g. Xue et al. 2022 [Abs, doi:10.3390/app12157435] | Gülich (2003) relates disk-friction power to Re, roughness and leakage; at nq ≈ 10, disk friction is about 50 % of useful power [Sec, doi:10.1007/s10010-003-0111-x; abstract not opened, Springer redirect]. Use only *fractions* or *rankings* of losses, never totals. |
| 9 | **Number of stages** | M | L | H: in the catalogue/type code | Usually known in the field, so it is **not PI**: add it as a nameplate feature [Reason]. |
| 10 | **Impeller type** (closed / semi-open / open; single / double suction) | M | L | M–H: type series docs | Open impellers have tip-clearance losses. It is often known in the field, so treat it as a feature if available at deployment [Reason]. |
| 11 | **Casing type** (volute / double volute / diffuser; end-suction / inline / split case) | M | L | M–H | As for #10 [Reason]. |
| 12 | **Test tolerance grade** (ISO 9906 1B/2B/3B) | L for the signal, **H for noise modelling** | none | M: catalogues state it | ISO 9906:2012 grades: 1B: Q ±5 %, H ±3 %, η −3 %; 2B: ±8 / ±5 / −5 %; 3B: ±9 / ±7 / −7 % [Sec: table reproduced in a slide deck, https://www.slideshare.net/slideshow/pumps-testing/62612123; ISO text not opened, https://www.iso.org/standard/41202.html]. KSB Etanorm curves are stated as ISO 9906 **class 3B** [Sec, https://siurbliai.lt/wp-content/uploads/2020/10/ksb_etabloc_etanorm_curves.pdf]. **Implication:** catalogue η may be −7 % below the curve and still in tolerance. This sets a noise floor, and it is a natural PI for the *noise* (GPC+-style heteroscedastic PI, see related_work §3). |
| 13 | **Manufacturer ID** | M: house design style | L, but a **group-leakage risk** in CV | H | A proxy for design rules and catalogue conservatism. Use it as a CV group, not as an input, if the student must generalise across makers [Reason]. |
| 14 | **Year / design vintage** | L–M | L | M | Gordon (2001) uses commissioning year for turbines (related_work) [carried over]. |
| 15 | **Impeller-diameter range** (max/min trim) | M | L–M | H: catalogue family curves | The rated D2 relative to Dmax tells the trim, and trimming moves the BEP and lowers η. Often derivable at deployment if the catalogue is known, so it may be a feature [Reason]. |
| 16 | **Impeller material** | L–M | L | M | KSB's booklet says efficiency and power of cast-steel impellers must be multiplied by correction factors [Sec, same KSB booklet]. |
| 17 | **Surface roughness** | L–M | L | **L** | He et al. 2020 (sewage pump) report a critical roughness of about 50 µm; impeller roughness matters most [Abs, doi:10.3390/en13020464]. A double-suction CFD study reports about 3 % η loss [Sec]. Rarely published for catalogue pumps. |
| 18 | **Wear-ring clearance** | M, strong at low nq | L | **L** | Head and η fall as clearance grows [Sec: Wei, Zhao & Cui 2021, vertical pump, https://doaj.org/article/d6b578006eec4774a01ca62d911e2551]. One numerical study validated by experiment reports −20 % head and −15 % η at design [Sec, https://doaj.org/article/f254ac0cff764f2eb27d25ad633c7a89; page 403-blocked; UNVERIFIED in full]. Another study finds no significant η drop [Sec, via a Frontiers 2022 review, https://frontiersin.org/articles/10.3389/fenrg.2022.861134/pdf]. |
| 19 | **CFD-derived quantities** (loss maps, slip, recirculation onset) | M | M: CFD η can stand in for the label | L for real pumps; SHIFT-Pump has more than 5,600 CFD designs but no measurement (geometry_sources §D) | CFD η is accurate to a few % only after calibration. In Hassan et al. 2024 the validated CFD gave about 1 % head and under 3 % η deviation on one impeller [FT, doi:10.1038/s41598-024-62808-3]. Usable as PI *for pretraining*; never as the label. |
| 20 | **Slip factor** | L–M | L | Computed (Wiesner) | Wiesner (1967), *J. Eng. Power* 89:558–572 [Sec, https://public.ucrlib.aspace.cdlib.org/repositories/5/archival_objects/584669]. From real β2 and Z it carries a little extra information. From rule-based β2 and Z it is again just a nameplate function [Reason]. |
| 21 | Additional: **efficiency-correction class / MEI** | L | L | H for EU pumps | MEI is a regulatory pass/fail number derived from η at 0.75, 1.0 and 1.1 Q_BEP. It **leaks** η, so it is ablation only [Reason]. |
| 22 | Additional: **trim and speed variants of the same hydraulic** | H, as a multi-curve family | High if the same hydraulic is on both sides of a split | H | Must define CV groups (§3) [Reason]. |
| 23 | Additional: **multiple test repeats / test uncertainty** | none for the signal; noise | none | L | A PI for heteroscedastic noise (GPC+ style) [Reason]. |

**Shortlist (recommended).** Ranked to keep both signal and non-triviality:
1. Real geometry, where it exists.
2. Q_BEP/Q_rated plus H0, a low-dimensional curve summary.
3. NPSHr curve: weak, a non-leaky control.
4. Full H(Q): strong, but report it as an "almost oracle".
5. Tolerance grade: used for noise, not the mean.

Never use as PI: P(Q), η_BEP, MEI, or any measured loss *total*.

---

## 2. Hand / 1D reconstruction of geometry and performance

### 2.1 Feasibility
- **Standard practice.** Rebuilding the main 1D impeller dimensions from (Q, H, n) is standard textbook practice.
  - Gülich, *Centrifugal Pumps*, 4th ed., Springer 2020, ch. 7 "Design of the hydraulic components": the hydraulic design of impellers, diffusers and volutes "is based on empirical methods such as described in this chapter" [Abs, doi:10.1007/978-3-030-14788-4_7, https://rd.springer.com/chapter/10.1007/978-3-030-14788-4_7].
  - Lobanoff & Ross, *Centrifugal Pumps: Design and Application* (2nd ed., Butterworth-Heinemann; the ToC lists "Specific Speed Charts" and impeller layout and vane development) [Abs, https://shop.elsevier.com/books/centrifugal-pumps/lobanoff/978-0-08-050085-0].
  - Anderson's area-ratio method: Anderson 1938/1961; ASME 1980 "Prediction of Head, Quantity and Efficiency in Pumps – the Area Ratio Principle"; *Centrifugal Pumps*, 3rd ed. 1980 [FT reference list in Henshaw 2011, URL above].
  - Stepanoff (1957) and Pfleiderer: standard references, but not opened this session (**UNVERIFIED** here).
- **Automated tools take the same inputs.**
  - Hassan et al. (2024, *Sci. Rep.* 14:13014) take BEP head, flow and speed. They output ns, hydraulic and total efficiency, shaft diameter, D1, D2, Z, blade angles and b2 [FT, doi:10.1038/s41598-024-62808-3].
  - CFturbo's first dialog takes the design point (Q, H, n, ρ) and can generate an automatic primary design [Sec, CFturbo tutorial summary, https://www.scribd.com/document/393479336/52687-pdf].
  - Ansys Vista CPD (by PCA Engineers) is "a 1D approach for the preliminary design of pumps", covering Ns ≈ 500–5500 [Abs, https://ansyshelp.ansys.com/public/views/secured/corp/v261/en/wb_bm/bm_vista_cpd.html].
  - PUMPAL / PUMPA: NASA's PUMPA meanline code predicts off-design performance. Its rotor-efficiency and slip correction factors "can be modified to match test data", meaning it is calibrated per pump [Sec, Veres 1994 NASA, https://www.scribd.com/doc/63177667/Veres-1994]. **No PUMPAL accuracy figure was found (UNVERIFIED).**

### 2.2 Time per pump
- **No published time figure was found** for a hand or 1D-tool reconstruction of one pump. Searches covered CFturbo, Vista CPD, PUMPAL, textbooks and theses. **UNVERIFIED.**
  - The only speed claim found concerns an "Agile" meanline system that shows the response to a geometry change "within milliseconds" [Sec, TASK Quarterly, https://journal.mostwiedzy.pl/TASKQuarterly/article/download/2262/2173].
- **Estimate (not sourced; label it as such in the paper):**
  - About 0.5–2 h per pump for an experienced engineer with a textbook and a spreadsheet: main dimensions, velocity triangles, slip, a few loss terms.
  - Minutes with a 1D tool once the inputs are typed in.
  - Days if blade and volute layout are drawn.
- To use this in the paper, **measure it**: time-box the engineers in the expert study (§3.4) and report the actual times.

### 2.3 Accuracy of 1D / loss-model prediction against tests

| Study | Pumps | Inputs | Reported error | Tag |
|---|---|---|---|---|
| Fatsis et al. 2008, *Appl. Eng. Agric.* 24(2):153–157, "A practical method to predict performance curves of centrifugal water pumps" | **30**, tested | D2, discharge diameter, b2, n plus empirical coefficients (K1 = 0.6, K2 = 0.3, K3 = 2.5) | Measured at max flow. Head: mean 5.16 %, max 9.55 %. Power: mean 10.6 %, max 11.3 %. **Efficiency: mean 7.3 %, max 11 %.** All maxima < 12 %. | [FT via SlideShare copy, https://www.slideshare.net/slideshow/a-practical-method-to-predict-performance-curves-of-centrifugal-water-pumps/250203631] |
| Liu et al. 2019, *Energy* 172:712–732, "Theoretical model of energy performance prediction and BEP determination for centrifugal pump as turbine" | 3 (ns 103, 131, 187) | Geometry plus loss model | Pump mode: mean relative error **H 6.12 %, η 5.51 %**. Turbine mode: 5.40 % / 3.63 %. | [Abs, doi:10.1016/j.energy.2019.01.162]. The first author is from search snippets, so the author list is UNVERIFIED. |
| Xue et al. 2022, *Appl. Sci.* 12:7435 | 1 (high-speed, low ns) | ELM fed by **CFD** | ELM/CFD: H < 2 %, η < 5 %. "The empirical correlation method failed to accurately predict" this pump. | [Abs, doi:10.3390/app12157435] |
| Fu et al., *J. NW Polytech. Univ.* 2018 (aero fuel pump) | 1 | Integrated loss model (hydraulic, volumetric, friction, mechanical) | Efficiency relative error < 2.8 % | [Sec, https://www.jnwpu.org/10.1051/jnwpu/20183650807, 403 on fetch] |
| Oh & Chung 1997, *Trans. KSAE* 5(6):103–110 | single- and double-suction | Mean-streamline loss analysis | "Agree well" over almost the full range; **no number given** | [Abs, https://koreascience.or.kr/article/JAKO199711920264733.page] |
| Aly & Al-Zubaidy 1992, SAE 921731 | 7 rotors | Compressor-derived loss correlations | Results "encouraging"; no number | [Abs, https://saemobilus.sae.org/papers/performance-prediction-method-centrifugal-pumps-921731] |
| Li et al. 2021 (related_work) | 8 | Rated H, Q, n → ns → regressions → Euler | η implicit only | carried over [FT earlier] |

**Takeaways.**
- A *generic* 1D method checked on many pumps gives about **5 % head and about 7 % efficiency mean relative error, worst case about 11–12 %** (Fatsis, 30 pumps).
- Single-pump, tuned loss models reach 2–5 %, but only after per-pump calibration or CFD input.
- That is the same order as the ISO 9906 grade 3B tolerance (η −7 %) on the catalogue labels themselves.
- So 1D prediction is **a credible baseline, not an oracle**.
- The common "±3–5 % head, several points η" folklore is **consistent** with these numbers. No single source states it in that form.

### 2.4 Does reconstructed geometry carry information beyond the nameplate?

**Argument [Reason, supported by the sources cited].**
1. If x = (Q, H, n, P, D2) and the reconstruction is g = R(x) for a fixed rule set R (Gülich, Stepanoff or Lobanoff charts), then g is a deterministic function of x.
   - In LUPI terms, the "privileged" space X* = R(X) adds no information. I(y; g | x) = 0.
   - Any gain from "teacher on g" over a well-tuned student on x must come from **inductive bias**, the physics prior in R, not from privileged knowledge.
   - That is exactly the confound Provodin et al. warn about: gains from "modifications in model design" rather than PI [FT, https://arxiv.org/html/2408.14319v1].
2. Real geometry differs from R(x) because designers choose within a band. Jekat's area-ratio band shows "the considerable range of area ratios which are used in actual pump designs" at a given Ns [FT, Henshaw 2011].
   - That residual, g_real − R(x), is the only genuinely privileged part.
3. Sources of extra information in a *hand* reconstruction:
   - **D2**: already on the nameplate here, so not extra.
   - **Engineer judgement**: choices of ψ, b2/D2, β2 or Z from experience with the maker or type, the impeller-type guess, and so on.
   - **Information looked up** that is not on the nameplate: type series, impeller type, number of stages.
   - Judgement is a noisy, unrepeatable function. If it helps, that is "expert prior" PI, and it must be shown with inter-rater agreement (§3.4).
4. P on the nameplate gives an η_rated estimate directly (η ≈ ρgQH/P if P is shaft power at rated), so the nameplate already contains a strong η anchor.
   - Check whether P is motor rating or shaft power. A motor rating is rounded up to a standard frame size, so it gives only a lower bound on η [Reason].

**Conclusion.**
- **Rule-based reconstructed geometry is best used as (a) features and (b) a physics baseline, not as PI.**
  - (a) Concatenate R(x): ns, ψ, φ, b2/D2, β2, Z, slip σ, area-ratio Y.
  - (b) Run a 1D loss model on R(x) to get η_1D(Q), and learn the residual.
- Feed it to *all* models, including the no-PI twin, so that the comparison isolates PI.
- **Real geometry** (Chai, Luo, Huang, parametric papers) is legitimate PI.
- **Engineer-judgement geometry** is PI only if engineers had information not in x. Otherwise call it "expert features".
- A clean ablation: teacher(R(x)) vs teacher(g_real) vs student(x + R(x)). If teacher(R(x)) ≈ student(x + R(x)), the "PI" was feature engineering.

---

## 3. Fair evaluation, given Provodin et al. (TMLR 2025)

### 3.1 What Provodin et al. did
Provodin, van den Akker, Katsimerou, Kaptein & Pechenizkiy, "Rethinking Knowledge Transfer in Learning Using Privileged Information", TMLR 2025 [Abs, https://mlanthology.org/tmlr/2025/provodin2025tmlr-rethinking; FT of arXiv v1, https://arxiv.org/html/2408.14319v1].

**Controls they used:**
- "TRAM zeros": PI replaced by a zero vector. It matches TRAM.
- A zero teacher on SARCOS. It reproduces the original "gain", which is a scaling artifact.
- Longer training. The GD gain on MNIST vanishes.
- Sample-size sweeps. The gain vanishes beyond about 1,000 samples in their replication.
- 10 seeds and a timestamp split.

**Findings:**
- On four real datasets, neither GD nor TRAM beat the no-PI baseline, although the PI teacher was better.
- They urge caution about "unintended inductive biases caused by experiment setup or dataset anomalies".

### 3.2 Baselines and controls reviewers will demand

| Control | Why | Source |
|---|---|---|
| **Converged no-PI twin**: same architecture, capacity, features (including R(x)), epochs and tuning budget | GD and TRAM gains vanished against converged baselines | Provodin 2025 [FT] |
| **PI-zeroed / constant PI** (TRAM-zeros analogue) | Separates the architecture effect from the PI | Provodin 2025 [FT] |
| **Permuted PI** (shuffled across pumps) and **random-feature PI** | SVM+ gains matched with random features | Serra-Toro, Traver & Pla 2014, *Pattern Recognit. Lett.*, doi:10.1016/j.patrec.2014.01.013 [Abs via index] |
| **Zero / constant teacher** for distillation variants | SARCOS artifact | Provodin 2025 [FT] |
| **Self-distillation** (teacher on x only → student) and Born-Again twin | Self-distillation acts as regularisation; same-architecture students beat teachers | Mobahi, Farajtabar & Bartlett, NeurIPS 2020, arXiv:2002.05715 [Abs]; Furlanello et al., ICML 2018, PMLR 80:1607–1616 [Abs] |
| **Teacher–student fidelity** reported | Students often do not match teachers even with enough capacity | Stanton et al., NeurIPS 2021, arXiv:2106.05945 [Abs] |
| **Oracle-significance check**: teacher significantly better than the no-PI model before reporting LUPI gain; also report raw errors | LUPI gain (B − A)/(B − C) is unstable when B ≈ C | related_work §3 [carried over] |
| **"Too predictive" sweep**: weak (NPSH), medium (H0, Q_BEP) and strong (full H(Q)) PI | Non-monotonic PI usefulness | Ortiz-Jimenez 2023 [Abs]; Yang 2022 [Sec] |
| **Equal tuning budgets, nested CV** | Selection overfitting can rival algorithm differences | Cawley & Talbot 2010, JMLR 11:2079–2107 [Abs, https://www.jmlr.org/papers/v11/cawley10a.html] |
| **Grouped CV** by hydraulic family (all trims and speeds of one hydraulic), by size, and by manufacturer (leave-one-maker-out) | Random CV underestimates error under hierarchical dependence; blocking is recommended wherever dependence exists | Roberts et al. 2017, *Ecography* 40:913–929, doi:10.1111/ecog.02881 [Abs]. Leave-one-cluster-out CV for extrapolation: Meredig et al. 2018, *Mol. Syst. Des. Eng.* 3:819, doi:10.1039/C8ME00012C [Abs]. Leakage taxonomy: Kapoor & Narayanan 2023, *Patterns* 4:100804, PMC10499856 [Abs] |
| **≥ 10 seeds**, reporting variance across seeds *and* splits | Data sampling, init and HPO variance can flip conclusions | Bouthillier et al., MLSys 2021, arXiv:2103.03098 [Abs] |
| **Paired tests over pumps or folds**: Wilcoxon signed-rank on per-pump errors; corrected resampled t-test for repeated CV | Naive t-tests on resampled CV inflate Type I error | Demšar 2006, JMLR 7:1–30 [Abs]; Nadeau & Bengio 2003, *Mach. Learn.* 52:239–281 [Sec, via correctR docs, https://cran.r-project.org/web/packages/correctR/readme/README.html] |
| **Learning curves** against the number of training pumps or families | LUPI gains appear only at small n (Provodin; Lambert 2018) | Provodin 2025 [FT]; related_work |
| **Calibrated physics baselines**: affinity, trim and parabola with fitted C; MEI/EU form with tuned C; PSAT/MEASUR optimal-η; 1D model on R(x) with a tuned global correction (Fatsis-style coefficients refit on the training folds) | Uncalibrated physics baselines are strawmen. Fatsis's generic coefficients already give about 7 % η error | Fatsis 2008 [FT]; related_work §2 |
| **Strong tabular baselines**: GBM, GP, TabPFN on x + R(x) | Standard for small n | related_work §5 |
| **Noise floor**: compare errors with the ISO 9906 grade tolerance of the labels (3B, η −7 %) | Gains smaller than label tolerance are not meaningful for engineering | ISO 9906 tables [Sec]; KSB 3B statement [Sec] |
| **Report per-region errors**: part load, BEP, overload | 1D and ML errors grow away from BEP | Heliyon 2024 PAT [Sec]; Fatsis [FT] |

### 3.3 Guidance papers specifically on evaluating LUPI or distillation
- **Provodin et al. 2025 (TMLR)** is the main one. It gives the protocol and the controls [FT].
- Serra-Toro et al. 2014: the random-PI control [Abs].
- Stanton et al. 2021: separate fidelity from generalisation [Abs].
- Mobahi et al. 2020 and Furlanello et al. 2018: the self-distillation control [Abs].
- Ortiz-Jimenez et al. 2023: when PI is too predictive [Abs].
- **No dedicated "evaluation guideline for LUPI regression" paper was found** (UNVERIFIED that none exists).

### 3.4 Evaluating against "expert estimates from engineers"

**Literature basis.**
- *Mechanical vs clinical prediction:* mechanical methods are about 10 % more accurate on average (Grove et al. 2000, *Psychol. Assess.* 12:19–30, doi:10.1037/1040-3590.12.1.19) [Abs].
- *Expert estimation guidelines* in an engineering estimation task: Jørgensen 2004, *J. Syst. Softw.* 70:37–60 [Abs, https://www.simula.no/research/review-studies-expert-estimation-software-development-effort].
- *Structured expert judgement with seed (calibration) questions:* Cooke's Classical Model; Colson & Cooke 2018, *Rev. Environ. Econ. Policy* 12:113–132, doi:10.1093/reep/rex022 [Abs].
- *Agreement statistics:* ICC form selection and reporting, Koo & Li 2016, *J. Chiropr. Med.* 15:155–163, doi:10.1016/j.jcm.2016.02.012 [Abs].

**Protocol design** [Reason, built on these sources]:
1. **Same information as the student.** Engineers get only the nameplate and the allowed references (textbooks, charts). Pre-register whether they may consult catalogues; if they may, the student must also be allowed that metadata.
2. **Blinding.** Engineers never see the target pump's curve, its maker or its model number. Pumps whose catalogue is publicly findable by nameplate are either excluded or anonymised (rounded values). The scorer is blind to the source of each estimate (expert, model or physics).
3. **Time-boxing.** Fix a budget per pump, e.g. 30 min. Record actual times; this also answers §2.2 empirically.
4. **Elicitation format.** Ask for η at fixed Q/Q_rated points (for example 0.25, 0.5, 0.75, 1.0, 1.1, 1.25) plus a 90 % interval. That allows calibration and interval scoring (Classical Model style).
5. **Seed questions.** Include 3–5 pumps with known curves, scored but not revealed, to weight and calibrate the experts.
6. **Inter-rater agreement.** At least 3 engineers on a common subset. Report ICC(2,1) absolute agreement with a CI, per Koo & Li. Also report the mean of the experts, which is usually better than individuals.
7. **Same test set and metrics** as the models: curve MAE in η points, plus BEP error. Paired comparison per pump (Wilcoxon).
8. **Report expertise and conflicts**: years in pump design, and affiliation.
9. **Pre-register** the protocol before data collection.

---

## 4. Bottom line for the paper
1. **PI to use:** real geometry (scarce); low-dimensional curve summaries (H0, Q_BEP/Q_rated); NPSHr as a weak, non-leaky PI; full H(Q) labelled as a near-oracle.
2. **Never PI:** P(Q), η_BEP, MEI, loss totals.
3. **Rule-based reconstructed geometry and 1D loss output are features or baselines for every model.** They are not PI.
4. **Positioning.** Expected 1D-generic accuracy is about 7 % mean η error on 30 pumps (Fatsis 2008), comparable to the grade 3B tolerance of catalogue labels. LUPINet must beat a *calibrated* 1D + ML-residual baseline, not a raw one.
5. **Protocol.** Follow the Provodin-style controls in §3.2. Without them, a reviewer can attribute any gain to inductive bias.
