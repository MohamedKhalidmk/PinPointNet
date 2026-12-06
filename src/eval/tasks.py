"""Task table for LUPINet experiments: one row per curve, student and teacher features, efficiency targets.

Student (nameplate): rated flow Q_rated, rated head H_rated, speed n, motor rating P_motor.
Teacher (training only): student + head curve H(Q)/H_rated on the target grid and/or impeller diameter D.
Target: efficiency (label level, see DATA_CARD section 11) on the grid Q/Q_rated = 0.40 ... 1.10 (15 points).

Rated point: Q_rated = r * Q_BEP with r ~ U(0.8, min(1.1, last drawn point)), seed 0, one draw per curve.
Motor rating: smallest IEC standard rating at or above the curve's peak shaft power.
Grid points outside the drawn curve are NaN (masked in every metric).
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
GRID = np.round(np.arange(0.40, 1.101, 0.05), 2)
IEC_KW = [0.12, 0.18, 0.25, 0.37, 0.55, 0.75, 1.1, 1.5, 2.2, 3, 4, 5.5, 7.5, 11, 15, 18.5, 22, 30, 37, 45, 55, 75, 90,
          110, 132, 160, 200, 250, 315, 355, 400, 450, 500, 560, 630, 710, 800, 900, 1000, 1120, 1250, 1400, 1600,
          1800, 2000, 2240, 2500, 2800, 3150]
KEY = ["series", "page", "title", "curve_label"]


def build(seed=0):
    P = pd.read_csv(ROOT / "data/processed/family_pumps.csv")
    C = pd.read_csv(ROOT / "data/processed/family_curves.csv", low_memory=False)
    P = P[P.kept].reset_index(drop=True)
    C = C[C.kept.astype(bool)]
    rng = np.random.default_rng(seed)
    groups = {k: g.sort_values("q") for k, g in C.groupby(KEY)}
    rows = []
    for _, p in P.iterrows():
        g = groups.get(tuple(p[k] for k in KEY))
        if g is None:
            continue
        g = g.dropna(subset=["eta_pct", "H_m"])
        if len(g) < 4:
            continue
        q, eta, H = g.q.to_numpy(), g.eta_pct.to_numpy(), g.H_m.to_numpy()
        r = rng.uniform(0.8, min(1.1, q.max()))
        if r <= q.min():
            continue
        row = dict(series=p.series, family_series=p.family_series, design_group=p.design_group, title=p.title,
                   curve_label=p.curve_label, rpm=p.rpm, iso_grade=p.iso_grade, r_rated_over_bep=r,
                   Q_rated=r * p.Q_bep_m3h, H_rated=float(np.interp(r, q, H)),
                   P_motor=next(k for k in IEC_KW if k >= p.P_max_kW), D_mm=p.D_mm,
                   H_shutoff=p.H_shutoff_m, eta_bep=p.eta_bep_pct)
        for gg in GRID:
            x = gg * r
            inside = q.min() <= x <= q.max()
            row[f"eta_{gg:.2f}"] = float(np.interp(x, q, eta)) if inside else np.nan
            row[f"h_{gg:.2f}"] = float(np.interp(x, q, H)) / row["H_rated"] if inside else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


ETA = [f"eta_{g:.2f}" for g in GRID]
HC = [f"h_{g:.2f}" for g in GRID]


def features(T, which):
    """which: 'S' student, 'TH' + head curve, 'TD' + diameter, 'THD' + both."""
    X = pd.DataFrame({"lnQ": np.log(T.Q_rated), "lnH": np.log(T.H_rated), "lnn": np.log(T.rpm), "lnP": np.log(T.P_motor)})
    if "H" in which:
        h = T[HC].copy()
        X[HC] = h.T.fillna(h.mean(axis=1)).T.fillna(1.0)   # rare edge gaps: row mean, never the target
        X["h_missing"] = T[HC].isna().mean(axis=1)
    if "D" in which:
        X["lnD"] = np.log(T.D_mm.fillna(T.D_mm.median()))
        X["D_missing"] = T.D_mm.isna().astype(float)
    return X.to_numpy(float)


def group_folds(groups, k, seed):
    """Assign whole designs to k folds at random (seeded)."""
    u = np.array(sorted(set(groups)))
    rng = np.random.default_rng(seed)
    f = dict(zip(u, rng.permutation(len(u)) % k))
    return np.array([f[g] for g in groups])


def curve_mae(Y, Yhat, cols=None):
    """Mean absolute error in efficiency points per curve over observed grid points."""
    m = ~np.isnan(Y)
    if cols is not None:
        sel = np.zeros(Y.shape[1], bool); sel[cols] = True; m &= sel
    e = np.where(m, np.abs(Y - Yhat), np.nan)
    return np.nanmean(e, axis=1)
