"""Experiment 02, run-02: teacher test with the stratified split, shut-off head in the student, and a compact head curve.

Every setting comes from the cfg dict (configs/teacher_test.py; the teacher test is chapter 5 of notebooks/05_story.ipynb).
Each function is one step of the notebook, so its output can be inspected before the next step runs.

Inputs
  Student S : ln Q_rated, ln H_rated, ln n, ln P_motor, H_shutoff / H_rated. Shut-off head is read from every head
              curve at zero flow (src/extract/read_shutoff.py); no curve lacks it.
  Teacher   : student + the head curve and/or impeller diameter.
              Head curve (main): the full curve, h = H/H_rated at the 15 grid points x = Q/Q_rated = 0.40-1.10.
              Head curve (extra comparison, "5"): least-squares quadratic h(x) = c0 + c1 x + c2 x^2 over the drawn grid
              points, plus slope h'(1) = c1 + 2 c2 and curvature h''(1) = 2 c2 at the rated point.
              Diameter: ln D (+ missing flag; e-NSC/e-LNE tables do not cover every model).
  Feature sets: S; TH (+ full head curve), TD (+ diameter), THD (+ both: the main teacher);
                TH5, THD5 (the same with the five-number head curve: extra comparison).
  Grid points beyond the drawn curve are filled with the training median of that point.
Splits: src/eval/splits.py. Per seed, a fixed test set of whole designs (stratified by speed and size within each
  series, every test speed also in training); tuning by grouped K-fold over the remaining designs. Seeds change the
  test set.
Rule (fixed before run-01, unchanged; applied to THD, the main teacher): the teacher clearly beats the student if, for the best model, THD error is at
  least 10 % and 0.3 points below S, Wilcoxon signed-rank p < 0.01 across held-out designs (errors averaged over the
  seeds in which each design was tested), and THD is better in at least 9 of 10 seeds.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "src/eval")]
import data  # noqa: E402
import splits  # noqa: E402

KEY = ["family_series", "design_group", "title", "curve_label", "rpm"]


# ----------------------------------------------------------------------------- step: inputs
def head_curve_fit(T, cfg):
    """Quadratic fit of h = H/H_rated over x = Q/Q_rated for every curve; returns coefficients and fit quality."""
    g = np.asarray(cfg["GRID"])
    H = T[[f"h_{x:.2f}" for x in g]].to_numpy(float)
    rows = []
    for h in H:
        m = ~np.isnan(h)
        if m.sum() < 3:
            rows.append((np.nan,) * 6); continue
        c2, c1, c0 = np.polyfit(g[m], h[m], 2)
        fit = c0 + c1 * g[m] + c2 * g[m] ** 2
        rmse = float(np.sqrt(np.mean((fit - h[m]) ** 2)))
        rows.append((c0, c1, c2, c1 + 2 * c2, 2 * c2, rmse))
    return pd.DataFrame(rows, columns=["hc_c0", "hc_c1", "hc_c2", "hc_slope_rated", "hc_curv_rated", "hc_fit_rmse"], index=T.index)


def inputs(T, cfg):
    """All candidate input columns (before missing-value filling, which uses training rows only)."""
    X = pd.DataFrame(index=T.index)
    X["lnQ"], X["lnH"], X["lnn"], X["lnP"] = np.log(T.Q_rated), np.log(T.H_rated), np.log(T.rpm), np.log(T.P_motor)
    X["shutoff_ratio"] = T.H_shutoff / T.H_rated
    for c in cfg["HEAD_CURVE_FULL"]:
        X[c] = T[c]
    hc = head_curve_fit(T, cfg)
    for c in cfg["HEAD_CURVE_COMPACT"]:
        X[c] = hc[c]
    X["lnD"] = np.log(T.D_mm)
    X["D_missing"] = T.D_mm.isna().astype(float)
    return X, hc


def feature_columns(cfg):
    S, F, C, D = list(cfg["STUDENT_FEATURES"]), list(cfg["HEAD_CURVE_FULL"]), list(cfg["HEAD_CURVE_COMPACT"]), ["lnD", "D_missing"]
    return {"S": S, "TH": S + F, "TD": S + D, "THD": S + F + D,     # main: full head curve
            "TH5": S + C, "THD5": S + C + D}                         # extra comparison: five-number head curve


def fill(Xtr, Xte):
    """Fill missing inputs with the training median (never with anything from the test rows)."""
    med = Xtr.median()
    return Xtr.fillna(med).to_numpy(float), Xte.fillna(med).to_numpy(float)


# ----------------------------------------------------------------------------- step: models
def make(model, hp, seed):
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.linear_model import Ridge
    from sklearn.neural_network import MLPRegressor
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import PolynomialFeatures, StandardScaler
    if model == "ridge":
        return make_pipeline(StandardScaler(), PolynomialFeatures(2), StandardScaler(), Ridge(**hp))
    if model == "forest":
        return RandomForestRegressor(n_estimators=300, max_features=0.5, random_state=seed, n_jobs=-1, **hp)
    return make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(64, 64), max_iter=1500, early_stopping=True,
                                                        validation_fraction=0.15, n_iter_no_change=40,
                                                        random_state=seed, **hp))


def fit_predict(model, hp, seed, Xtr, Ytr, Xte):
    ok = ~np.isnan(Ytr).any(axis=1)                       # train on curves drawn at every grid point
    mu, sd = Ytr[ok].mean(0), Ytr[ok].std(0) + 1e-9
    m = make(model, hp, seed).fit(Xtr[ok], (Ytr[ok] - mu) / sd)
    return m.predict(Xte) * sd + mu


def curve_mae(Y, P):
    return np.nanmean(np.where(np.isnan(Y), np.nan, np.abs(Y - P)), axis=1)


def tune(model, X, Y, groups, cfg, seed):
    """Choose the hyper-parameter on grouped K-fold over the development designs (same grid for every feature set)."""
    fo = splits.folds(groups, cfg["N_FOLDS"], seed + 1000)
    scores = []
    for hp in cfg["GRIDS"][model]:
        e = []
        for f in range(cfg["N_FOLDS"]):
            tr, va = fo != f, fo == f
            Xa, Xb = fill(X[tr], X[va])
            e.append(np.nanmean(curve_mae(Y[va], fit_predict(model, hp, seed, Xa, Y[tr], Xb))))
        scores.append(float(np.mean(e)))
    return cfg["GRIDS"][model][int(np.argmin(scores))], scores


# ----------------------------------------------------------------------------- step: one seed
def run_seed(T, X, cfg, dataset, seed, model):
    """Train every feature set on the development designs of this seed's split and predict its test designs."""
    c = dict(cfg); c["SPLIT_SEED"] = seed
    test = data.test_designs(T, c)
    S = data.subset(T, dataset)
    dev, te = S[~S.design_group.isin(test)].index, S[S.design_group.isin(test)].index
    Y = data.targets(T, c)
    out = []
    sets = feature_columns(cfg)
    for fs in cfg.get("FEATURE_SETS", list(sets)):
        cols = sets[fs]
        hp, scores = tune(model, X.loc[dev, cols], Y[dev], T.design_group[dev].to_numpy(), c, seed)
        Xa, Xb = fill(X.loc[dev, cols], X.loc[te, cols])
        P = fit_predict(model, hp, seed, Xa, Y[dev], Xb)
        d = T.loc[te, KEY].copy()
        d["dataset"], d["seed"], d["model"], d["fset"], d["hp"] = dataset, seed, model, fs, json.dumps(hp)
        d["err"] = curve_mae(Y[te], P)
        g = np.asarray(cfg["GRID"])
        for r, (lo, hi) in cfg["REGIONS"].items():
            sel = (g >= lo - 1e-9) & (g <= hi + 1e-9)
            d[f"err_{r}"] = curve_mae(Y[te][:, sel], P[:, sel])
        for i, x in enumerate(g):
            d[f"pred_{x:.2f}"] = P[:, i]
        out.append(d)
    return pd.concat(out, ignore_index=True)


# ----------------------------------------------------------------------------- step: decision
def summary(E):
    seed = E.groupby(["dataset", "model", "fset", "seed"]).err.mean().reset_index()
    return seed.groupby(["dataset", "model", "fset"]).err.agg(["mean", "std"]).round(3).unstack("fset")


def decide(E, cfg):
    """Apply the rule (fixed before run-01) to every dataset, model and teacher feature set."""
    rows = []
    for (d, m), g in E.groupby(["dataset", "model"]):
        seed = g.groupby(["fset", "seed"]).err.mean().unstack(0)
        per = g.groupby(["fset", "design_group"]).err.mean().unstack(0)
        for t in [f for f in seed.columns if f != "S"]:
            x = per[["S", t]].dropna()
            gain = seed["S"].mean() - seed[t].mean()
            rows.append(dict(dataset=d, model=m, teacher=t, student_err=seed["S"].mean(), teacher_err=seed[t].mean(),
                             gain_pts=gain, gain_pct=100 * gain / seed["S"].mean(),
                             seeds_better=int((seed[t] < seed["S"]).sum()), n_seeds=len(seed),
                             wilcoxon_p=float(wilcoxon(x["S"], x[t]).pvalue) if len(x) > 5 else np.nan, n_designs=len(x)))
    D = pd.DataFrame(rows)
    r = cfg["RULE"]
    D["clearly_better"] = ((D.gain_pct >= r["min_gain_pct"]) & (D.gain_pts >= r["min_gain_pts"]) &
                           (D.wilcoxon_p < r["max_p"]) & (D.seeds_better >= r["min_seeds_better"]))
    return D.round(4)
