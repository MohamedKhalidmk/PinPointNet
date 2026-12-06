# LUPINet: project brief

You're joining a research project as the hands-on worker. Read this whole file before doing anything. It is your instructions for the project.

Owner: **mk**, an ML M.Sc. student at UVic. mk does the ML. A mechanical engineer friend handles the pump side and the CFD.

---

## 1. Ground rules (always apply)

1. **Real data only.** No synthetic data, and no CFD results as training data. Every data point must trace back to a real source: catalog, datasheet, regulator database, or measured test.
2. **Never send emails or messages for mk.** Draft them, show them, and wait for his go-ahead.
3. **Check in at the end of every phase.** Stop, report what you did and found, and wait for mk's go-ahead before starting the next phase.
4. **Verify before you report.** Re-check numbers against their source, run code before calling it done, and open the files you produce. Never hand over anything untested.
5. **Record where everything came from.** For every curve, log the source URL or file, page, download date, and how it was extracted.
6. **Respect terms of use.** Prefer official downloads (PDF curve booklets, published exports). Don't scrape interactive selection tools if their terms forbid it. If you're unsure, ask mk.
7. **Don't modify or delete originals.** Raw downloads go in `data/raw/` and are never edited.
8. **Write in English.** Be concise. Flag uncertainty instead of guessing.

---

## 2. The research in one paragraph

We predict a **centrifugal pump's efficiency curve** (efficiency vs flow rate) from **nameplate-level data only**: impeller diameter, RPM, pump size code, and rated/BEP flow and head. During **training only**, the model also gets **privileged information** that isn't available at prediction time, such as the full head curve, NPSHr, and impeller geometry where it exists. This is **LUPI**, learning using privileged information (Vapnik). The method is called **LUPINet** (working name; confirm no existing paper uses it). The model sits **on top of physics**: it predicts the correction to classic pump laws rather than raw efficiency.

**Main claim we're aiming for:** within one real manufacturer family, LUPINet predicts efficiency curves for **pump sizes it never saw**:
- more accurately than the physics laws,
- more accurately than plain ML models,
- competitively with expert CFD, at a tiny fraction of the time and cost.

---

## 3. Paper structure (what everything feeds into)

Target venue: an ML audience, e.g. IEEE Access or an ML-for-physical-sciences workshop.

1. **Data collection** is a contribution in its own right: a clean, documented real-data dataset of one pump family.
2. **Main case study (pumps):**
   - LUPINet vs ML baselines
   - LUPINet vs physics/traditional methods
   - LUPINet vs expert CFD done by the mechanical team
3. **Two or three small secondary benchmarks** outside pumps, to show the LUPI method transfers.
4. **Analysis:** learning curves, ablations, and probing (whether the network internally recovers geometry it was never shown).

---

## 4. Phase 1: literature review (stop and report after)

**Goal:** a related-work section, plus a table of prior methods we can reimplement.

**Start from these (already found):**
- Huang et al. 2020, *Energy* 213:119005. Physics loss model embedded in a neural network. 10 real pumps, 7 geometry inputs. Its random point-level split probably means it measured interpolation, not prediction for unseen pumps.
- Chai et al. 2025, *Energy* 326:136290. Mechanism-embedded neural network, 63 commercial pumps.
- Yu et al. 2024, AIP Advances. 141 pumps, predicts shut-off head only.
- Yu et al. 2023, *Processes* 11:524. Specific speed plus partial curve as inputs.
- Ke et al. 2025, *Processes* 13:1682. Transfer learning from one pump to another, using flow and speed only.
- Liu et al. 2022, *Sensors*. Gaussian process correcting the affinity laws for one pump at different speeds.
- Luo et al. 2025, *Eng. Appl. AI* 145:110247. SVR; efficiency error 6.6%, much worse than for head.
- LUPI methods:
  - Vapnik & Vashist 2009, SVM+.
  - Lopez-Paz et al. 2016, generalized distillation, arXiv:1511.03643. The template for our teacher-student arm.
  - Provodin et al. 2025, TMLR, arXiv:2408.14319. Warns that privileged-information gains often vanish against fair baselines. **Design the experiments to survive this.**

**To do:**
- Run a wider search. If mk gives access, use UVic's Compendex, Web of Science and ScienceDirect.
- Confirm that nobody has used privileged information or teacher-student learning for pump or turbomachinery curves. So far we found none.
- Confirm the name "LUPINet" isn't taken. ("PUMPNET" (2020) and "Pinet" are taken.)

**Output:** `lit_review/related_work.md` and `lit_review/methods_table.csv`.

---

## 5. Phase 2: data collection (stop and report after)

**Scope:** single-stage **end-suction centrifugal pumps**, one manufacturer family first.

**Primary family:** **Xylem series 1710.** mk's friend has a datasheet from Xylem's selection tool:
- size 250-200-400, 1450 rpm, impeller 429 mm (min 342 mm)
- BEP 222.93 l/s, 56.34 m, 89.15%
- shut-off head 65.09 m, max P2 163.77 kW
- ISO 9906:2012

Use these values as a known check for your extraction pipeline.

**Second family (for cross-family tests):** KSB Etanorm/Etabloc. Its 50 Hz curve booklet has about 58 sizes, curves at 2900, 1450 and 960 rpm, and about 4–5 impeller diameters per size. Grundfos NK is a third option.

**Extra independent set:** Grundfos `pumpCoef`, from the R package solaR/solaR2. It covers 124 real pumps with fitted efficiency curves.

**Lower priority:** US DOE certification and Hydraulic Institute Energy Rating data. Thousands of pumps, but only 3–4 points near BEP, and 60 Hz only.

**Fields per curve:**
- family, size code (suction / discharge / nominal impeller), impeller diameter, RPM, frequency
- flow points with head, efficiency, P2 and NPSHr
- BEP flow, head and efficiency; shut-off head; min/max flow
- source, page, extraction method

**Extraction:**
1. Prefer reading curve coordinates straight from the PDF vector paths (e.g. PyMuPDF or pdfplumber).
2. Fall back to image digitizing only where needed.
3. Validate on known points, starting with the 1710 values above.
4. Report the extraction error.
5. Resample each curve onto a fixed flow grid.

**Known bad data:** mk's friend's digitized Excel is miscalibrated. Its peak efficiency shows 83% instead of 89%, and its head is about 10 m too low. **Don't use it.**

**Critical check: measured vs calculated curves.**
- Catalog curves at other speeds and trimmed diameters are probably *calculated* from one tested full-diameter curve, not measured.
- For each size, fit the affinity and trim laws between that size's curves. A near-perfect fit means the curves were calculated.
- Report how many truly independent curves exist (expected about 30–80 per family).
- **Treat the full-diameter curve at rated speed as ground truth.** Flag derived curves.

**Output:**
- `data/raw/` (untouched downloads)
- `data/processed/curves.csv`
- `data/processed/pumps.csv`
- `data/DATA_CARD.md` (sources, method, errors, independence check)

---

## 6. Phase 3: models

**Inputs at prediction time:** impeller diameter, RPM, size code, rated/BEP flow and head, and optionally shut-off head. Add derived features freely: specific speed, tip speed, head and flow coefficients, affinity-scaled values.

**Never use as inputs:** BEP efficiency or the power curve. They give away the answer.

**Target:** efficiency on a normalized flow grid (q = Q / Q_BEP), predicted as a **residual over the physics baseline**.

**Privileged information (training only):**
- Main set: the full head curve, NPSHr, and the full-diameter curve.
- Geometry (b2, blade count, blade angles, eye diameter): only for the small subset of pumps that have it.
- The power curve, as an ablation only. Head plus power gives efficiency exactly, so a teacher using it is trivially perfect.

**Physics baselines (no ML):**
1. Generic curve: η = η_max · q(2 − q).
2. EU 547/2012 minimum-efficiency formula (verified text on legislation.gov.uk). It gives:
   - BEP efficiency from ln(specific speed) and ln(flow), minus a constant C;
   - fixed anchors at 75% flow (0.947 × BEP) and 110% flow (0.985 × BEP).

   These are regulatory floors, so tune C.
3. Affinity laws, with the Sârbu & Borza efficiency correction for speed: η₂ = 1 − (1 − η₁)(N₁/N₂)^0.1.
4. The trimming law for smaller impeller diameters.

**Simple ML baselines (trained on raw inputs):**
- plain feedforward network
- XGBoost
- Gaussian process

**Reimplemented prior methods (adapted to our data):**
- Huang-style physics-embedded neural network (geometry subset only)
- Ke-style transfer learning
- Liu-style Gaussian process correction of the affinity laws

**LUPINet variants (mk's three ideas):**
1. **Multi-task:** a shared encoder reads the nameplate. One head predicts the efficiency curve; auxiliary heads predict the privileged information.
2. **Teacher-student (generalized distillation):** train a teacher on nameplate plus privileged information. Then train a student on nameplate only, using the true curves plus the teacher's soft targets.
3. **Chained:** nameplate → predicted privileged information (as a distribution) → teacher → curve, trained end to end.

**Upper bound ("oracle"):** the teacher, i.e. the model with privileged information at test time.

---

## 7. Phase 4: experiments

**Splits:**
- **Leave-whole-size-out:** hold out all trims and speeds of a size together. This is the main split.
- Leave-family-out: train on Xylem 1710, test on KSB.
- Unseen speed.
- Unseen trim.
- Never use random point-level splits.

**Metrics:**
- efficiency error in percentage points, over the whole curve and at BEP
- max error
- uncertainty calibration (Gaussian process and ensembles)
- **gap closed** = (plain error − LUPINet error) / (plain error − oracle error)

**Fairness, to survive the Provodin et al. critique:**
- tune the no-privileged-information baseline with the same budget
- add a self-distillation control (a teacher without privileged information)
- use multiple seeds
- report learning curves: error vs number of training sizes

**Probing:** freeze a trained student and fit linear probes from its hidden layers to geometry or other privileged variables. If they can be decoded, the network learned the hidden structure on its own.

**Expert CFD comparison (with the mechanical team):**
- The friend models the impeller for 1–2 pumps and runs CFD.
- Compare CFD and LUPINet **against the catalog full-diameter curve** as the referee, on accuracy, time per curve and cost.
- State clearly that the CFD geometry is the engineer's own reconstruction, not Xylem's real impeller.
- Call it "expert CFD vs AI", not "human vs AI".

**Secondary benchmarks:**
- 2–3 standard privileged-information benchmarks from the LUPI literature.
- Use the same baselines and fairness rules, at smaller scale.

**Optional:** if a real pump can be tested on a rig at a few speeds, few-shot adapt to it.

---

## 8. Phase 5: write-up

- Paper draft sections: introduction, related work, dataset, method, experiments, CFD comparison, secondary benchmarks, limitations.
- **Honest limits to state:**
  - results are within the families studied;
  - catalog curves carry ISO 9906 Grade 3B tolerance;
  - derived catalog curves aren't independent;
  - the model predicts as-new pumps, not worn ones.

---

## 9. Folder layout

```
LUPINet/
  BRIEF.md            <- this file
  reports/            <- the two earlier research reports (read them)
  lit_review/
  data/raw/  data/processed/  data/DATA_CARD.md
  src/                <- extraction, baselines, models, experiments
  results/            <- tables, figures, logs (with seeds and configs)
  paper/
  PROGRESS.md         <- running log: what was done, what's next, open questions
```

Background reading in `reports/`:
- *Pump efficiency curve ML data.md*: existing models, data sources, baselines, UVic library resources.
- *Complete pump data feasibility.md*: the decision table, explaining why one family and catalog inputs were chosen.

**Start with Phase 1. Report to mk when it's done.**
