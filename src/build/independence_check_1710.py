"""Are the Series 1710 catalogue curves measured or calculated?

1. Speed (17 sizes printed at 1450 and 2900 rpm): compare each 2900 rpm curve with the 1450 rpm curve
   of the same size and diameter, scaled by the affinity laws with speed ratio r:
       Q2 = r Q1,  H2 = r^2 H1,  P2 = r^3 P1,  eta2(Q2) = eta1(Q1).
   r is fitted per curve (least squares on head); r = 2 exactly would mean nominal-speed scaling.
2. Trim (every size and speed): compare each trimmed curve with the full-diameter curve of the same
   page scaled by a generalised trim law  Q_d = Q_D x^a,  H_d = H_D x^b,  P_d = P_D x^c,  x = d/D,
   with (a, b, c) fitted per curve. A residual near the extraction error and exponents that are the same
   for every trim would indicate law-generated curves.

Residuals are reported as RMS over the overlapping flow range, head in % of H_BEP, power in % of
P_BEP and efficiency in points. Extraction error is ~0.1 % (head, power) from the validation step.

Writes data/qc/independence_speed_1710.csv and data/qc/independence_trim_1710.csv.
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

ROOT = Path(__file__).resolve().parents[2]
RHO, G = 1000.0, 9.81
pts = pd.read_csv(ROOT / "data/interim/xylem_1710_vector_points.csv")
pumps = pd.read_csv(ROOT / "data/processed/pumps.csv")
pts = pts[pts.page != 28]
# apply the page-35 label correction exactly as in build_xylem_1710_dataset.py
for q in ("H", "P"):
    sub = pts[(pts.page == 35) & (pts.quantity == q) & (pts.D_mm == 291)]
    groups = [g for _, g in sub.groupby((sub.Q_m3h.diff() < 0).cumsum())]
    if len(groups) == 2:
        pts.loc[max(groups, key=lambda g: g.value.median()).index, "D_mm"] = 325


def get(page, q, D):
    s = pts[(pts.page == page) & (pts.quantity == q) & (pts.D_mm == D)].sort_values("Q_m3h")
    return s.Q_m3h.to_numpy(), s.value.to_numpy()


page_of = pumps.groupby(["size", "rpm"]).source_page.first().to_dict()

# ------------------------------------------------------------------ 1. speed
srows = []
for size in sorted(pumps["size"].unique()):
    if (size, 1450) not in page_of or (size, 2900) not in page_of:
        continue
    p1, p2 = page_of[(size, 1450)], page_of[(size, 2900)]
    for D in sorted(pumps[(pumps["size"] == size) & (pumps.rpm == 1450)].D_mm):
        q1, h1 = get(p1, "H", D); q2, h2 = get(p2, "H", D)
        _, P1 = get(p1, "P", D); qP2, P2 = get(p2, "P", D)
        qP1, _ = get(p1, "P", D)
        if len(q2) == 0 or len(q1) == 0:
            continue

        Q1g = np.linspace(q1.min(), min(q1.max(), 0.95 * q2.max() / 2.2), 200)  # fixed grid on 1450 curve

        def res(r):
            return np.interp(r * Q1g, q2, h2) - r ** 2 * np.interp(Q1g, q1, h1)
        r = float(least_squares(lambda v: res(v[0]), [2.0]).x[0])
        row = dict(size=size, D_mm=D, r_fit=r)
        for lab, rr in (("r2", 2.0), ("rfit", r)):
            Q = q2[(q2 >= rr * q1.min()) & (q2 <= rr * q1.max())]
            QP = qP2[(qP2 >= rr * qP1.min()) & (qP2 <= rr * qP1.max())]
            hb = pumps[(pumps["size"] == size) & (pumps.rpm == 2900) & (pumps.D_mm == D)].H_bep_m.iloc[0]
            pb = pumps[(pumps["size"] == size) & (pumps.rpm == 2900) & (pumps.D_mm == D)].P_bep_kW.iloc[0]
            dh = np.interp(Q, q2, h2) - rr ** 2 * np.interp(Q / rr, q1, h1)
            dp = np.interp(QP, qP2, P2) - rr ** 3 * np.interp(QP / rr, qP1, P1)
            # efficiency on common range
            Qc = QP[(QP >= max(q2.min(), rr * q1.min(), 0.25 * QP.max())) & (QP <= min(q2.max(), rr * q1.max()))]
            e2 = RHO * G * Qc / 3600 * np.interp(Qc, q2, h2) / (np.interp(Qc, qP2, P2) * 1000) * 100
            e1 = RHO * G * (Qc / rr) / 3600 * np.interp(Qc / rr, q1, h1) / (np.interp(Qc / rr, qP1, P1) * 1000) * 100
            row[f"H_rms_pct_{lab}"] = 100 * np.sqrt(np.mean(dh ** 2)) / hb
            row[f"P_rms_pct_{lab}"] = 100 * np.sqrt(np.mean(dp ** 2)) / pb
            row[f"eta_rms_pts_{lab}"] = float(np.sqrt(np.mean((e2 - e1) ** 2)))
            row[f"eta_mean_pts_{lab}"] = float(np.mean(e2 - e1))
        srows.append(row)
speed = pd.DataFrame(srows)
speed.to_csv(ROOT / "data/qc/independence_speed_1710.csv", index=False)

# ------------------------------------------------------------------ 2. trim
trows = []
for (size, rpm), page in page_of.items():
    sub = pumps[(pumps["size"] == size) & (pumps.rpm == rpm)]
    Dmax = sub.D_mm.max()
    qF, hF = get(page, "H", Dmax); qFP, pF = get(page, "P", Dmax)
    hbF = sub[sub.D_mm == Dmax].H_bep_m.iloc[0]; pbF = sub[sub.D_mm == Dmax].P_bep_kW.iloc[0]
    for D in sorted(sub.D_mm):
        if D == Dmax:
            continue
        x = D / Dmax
        qd, hd = get(page, "H", D); qdP, pd_ = get(page, "P", D)

        QFg = np.linspace(qF.min(), min(qF.max(), 0.95 * qd.max() / x ** 1.3), 200)  # fixed grid on full curve

        def rh(v):
            a, b = v
            return (np.interp(x ** a * QFg, qd, hd) - x ** b * np.interp(QFg, qF, hF)) / hbF

        a, b = least_squares(rh, [1.0, 2.0]).x

        QFPg = np.linspace(max(qFP.min(), 1e-6), min(qFP.max(), 0.95 * qdP.max() / x ** 1.3), 200)

        def rp(v):
            (c,) = v
            return (np.interp(x ** a * QFPg, qdP, pd_) - x ** c * np.interp(QFPg, qFP, pF)) / pbF

        c = least_squares(rp, [3.0]).x[0]
        r_classic = rh([1.0, 2.0])
        trows.append(dict(size=size, rpm=rpm, D_mm=D, D_max=Dmax, trim_ratio=x, a_Q=a, b_H=b, c_P=c,
                          H_rms_pct_fit=100 * np.sqrt(np.mean(rh([a, b]) ** 2)),
                          P_rms_pct_fit=100 * np.sqrt(np.mean(rp([c]) ** 2)),
                          H_rms_pct_classic_1_2=100 * np.sqrt(np.mean(r_classic ** 2))))
trim = pd.DataFrame(trows)
trim.to_csv(ROOT / "data/qc/independence_trim_1710.csv", index=False)

pd.set_option("display.width", 200)
print("=== SPEED (2900 vs affinity-scaled 1450), %d curves on %d sizes" % (len(speed), speed["size"].nunique()))
print(speed[["r_fit", "H_rms_pct_r2", "P_rms_pct_r2", "eta_rms_pts_r2", "eta_mean_pts_r2",
             "H_rms_pct_rfit", "eta_rms_pts_rfit"]].describe().round(3).to_string())
print("\n=== TRIM (trimmed vs scaled full-diameter curve), %d curves" % len(trim))
print(trim[["trim_ratio", "a_Q", "b_H", "c_P", "H_rms_pct_fit", "P_rms_pct_fit", "H_rms_pct_classic_1_2"]].describe().round(3).to_string())
print("\nper-size exponent spread (sd of a_Q, b_H across trims):")
print(trim.groupby(["size", "rpm"])[["a_Q", "b_H", "c_P"]].std().describe().round(3).to_string())
