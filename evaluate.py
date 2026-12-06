"""
evaluate.py: efficiency error in points, overall and by region, for validation and test, per series.

Usage:
    python3 evaluate.py --model ridge_a10 --subset every
    python3 evaluate.py --model all --subset every          # every trained model
Writes RESULTS_ROOT/metrics/<subset>/<model>.csv and RESULTS_ROOT/results_table.csv (all runs so far).
Error per curve = mean |predicted - labelled efficiency| over the grid points the curve draws; reported as the mean
over curves. 'series' = 'all' is the whole subset; other rows break the same predictions down by series.
"""
import argparse
import glob
import os
import sys

import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore", message="Mean of empty slice")

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ROOT, os.path.join(ROOT, "src/eval")]
import data  # noqa: E402
from configs.base_config import BASE  # noqa: E402


def curve_errors(preds, T, cfg):
    key = ["family_series", "design_group", "title", "curve_label", "rpm"]
    m = preds.merge(T[key + [f"eta_{g:.2f}" for g in cfg["GRID"]]], on=key, how="left", validate="one_to_one")
    Y = m[[f"eta_{g:.2f}" for g in cfg["GRID"]]].to_numpy(float)
    P = m[[f"pred_{g:.2f}" for g in cfg["GRID"]]].to_numpy(float)
    E = np.abs(Y - P)
    out = pd.DataFrame({"family_series": m.family_series, "design_group": m.design_group})
    out["all"] = np.nanmean(E, axis=1)
    ok = ~np.isnan(Y) & ~np.isnan(P)
    out["n_pts"] = ok.sum(axis=1)
    out["hit_1p5"] = np.where(ok, E <= 1.5, False).sum(axis=1)   # points within the 1.5-pt noise floor
    out["hit_3"] = np.where(ok, E <= 3.0, False).sum(axis=1)     # points within 3 pts
    out["sse"] = np.nansum(np.where(ok, (Y - P) ** 2, np.nan), axis=1)
    out["sum_y"] = np.nansum(np.where(ok, Y, np.nan), axis=1)
    out["sum_y2"] = np.nansum(np.where(ok, Y ** 2, np.nan), axis=1)
    g = np.asarray(cfg["GRID"])
    for r, (lo, hi) in cfg["REGIONS"].items():
        sel = (g >= lo - 1e-9) & (g <= hi + 1e-9)
        out[r] = np.nanmean(np.where(np.isnan(Y[:, sel]), np.nan, E[:, sel]), axis=1)
    return out


def metrics(model_dir, subset, model, T, cfg):
    rows = []
    for split in ("val", "test"):
        f = os.path.join(model_dir, f"preds_{split}.csv")
        if not os.path.exists(f):
            continue
        e = curve_errors(data.read(f), T, cfg)
        for s, g in [("all", e)] + list(e.groupby("family_series")):
            r = dict(model=model, subset=subset, split=split, series=s, n_curves=len(g), n_designs=g.design_group.nunique())
            for c in ["all"] + list(cfg["REGIONS"]):
                r[c] = round(float(g[c].mean()), 3)
            r["above_noise_floor"] = round(r["all"] - cfg["NOISE_FLOOR"], 3)
            n = g.n_pts.sum()
            r["acc_within_1p5"] = round(100 * g.hit_1p5.sum() / n, 1)   # % of curve points within 1.5 efficiency points
            r["acc_within_3"] = round(100 * g.hit_3.sum() / n, 1)       # % of curve points within 3 efficiency points
            r["r2"] = round(1 - g.sse.sum() / (g.sum_y2.sum() - g.sum_y.sum() ** 2 / n), 3)
            rows.append(r)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help="a model name or 'all'")
    ap.add_argument("--subset", default="every")
    a = ap.parse_args()
    cfg = dict(BASE)
    T = data.task_table(cfg)
    subsets = cfg["SUBSETS"] if a.subset == "every" else a.subset.split(",")
    rows = []
    for s in subsets:
        dirs = sorted(glob.glob(os.path.join(cfg["SAVES_ROOT"], s, "*"))) if a.model == "all" else [os.path.join(cfg["SAVES_ROOT"], s, a.model)]
        for d in dirs:
            if os.path.isdir(d):
                rows += metrics(d, s, os.path.basename(d), T, cfg)
    R = pd.DataFrame(rows)
    if R.empty:
        sys.exit("nothing to evaluate: run train.py first")
    os.makedirs(os.path.join(cfg["RESULTS_ROOT"], "metrics"), exist_ok=True)
    for (s, m), g in R.groupby(["subset", "model"]):
        os.makedirs(os.path.join(cfg["RESULTS_ROOT"], "metrics", s), exist_ok=True)
        g.to_csv(os.path.join(cfg["RESULTS_ROOT"], "metrics", s, f"{m}.csv"), index=False)
    allf = sorted(glob.glob(os.path.join(cfg["RESULTS_ROOT"], "metrics", "*", "*.csv")))
    pd.concat([data.read(f) for f in allf]).to_csv(os.path.join(cfg["RESULTS_ROOT"], "results_table.csv"), index=False)
    show = R[R.series == "all"].pivot_table(index=["model", "subset"], columns="split",
                                             values=["all", "acc_within_1p5", "acc_within_3", "r2"])
    show = show.rename(columns={"all": "error_pts", "acc_within_1p5": "acc_1.5pt_%", "acc_within_3": "acc_3pt_%"}, level=0)
    print(f"error = mean absolute error in efficiency points (noise floor {cfg['NOISE_FLOOR']}); "
          "acc = % of curve points within 1.5 or 3 points of the catalogue; r2 = R squared")
    print(show.round(2).to_string())


if __name__ == "__main__":
    main()
