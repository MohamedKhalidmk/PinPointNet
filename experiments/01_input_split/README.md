# 01 · Is the student's input split fair?

**Question.** Does any nameplate input give the efficiency curve away, and is the head curve a fair teacher signal rather than an oracle?

**Setup.** Xylem 1710, 220 curves, 28 sizes (run before the family build). Rated point sampled at 0.8–1.1 × Q_BEP (seed 0); motor rating = smallest IEC kW at or above the curve's peak power. Targets on the Q/Q_rated grid 0.40–1.10. Script: `sanity_check_inputs_1710.py`; output `sanity_inputs_1710.csv` (run-01).

**Result.**
- No two curves share the same student inputs.
- The motor-rating proxy ρgQH/P_motor correlates 0.77 with efficiency at the rated point. That is a real field signal, not an exact leak: P_motor/P_max has a median of 1.14 and ranges 1.00–1.46.
- Nearest other-size neighbour: median efficiency gap 4.3 points with diameter, 4.2 without.
- A leave-size-out linear map from the head-curve shape cuts efficiency-shape error only from 1.89 to 1.49 points. The head curve is informative, not an oracle.

**Decision.** Split approved. Later change (mk, 2026-12-06): diameter moved to teacher-only (DATA_CARD section 11).
