"""Experiment 02: does a teacher (nameplate + head curve and/or diameter) beat its no-teacher twin?

Same model, same tuning grid, same folds for every feature set; only the inputs differ.
Feature sets: S (student), TH (+ head curve), TD (+ diameter), THD (+ both; the main teacher).
Models: ridge on quadratic features, random forest, small MLP (2 x 64).
Outer: 5-fold grouped CV over whole designs, 10 seeds. Inner: 3-fold grouped CV for tuning (equal grids).
Datasets: full family set and the set without e-XC.
Writes experiments/02_teacher_test/run-01/: predictions.parquet-like CSV, per-curve errors, summary tables.
Run: .venv/bin/python -I src/models/teacher_test.py
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "eval"))
import tasks  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "experiments/02_teacher_test/run-01"
SEEDS = list(range(10))
K_OUT, K_IN = 5, 3
FSETS = ["S", "TH", "TD", "THD"]
GRIDS = {
    "ridge": [dict(alpha=a) for a in (0.01, 0.1, 1.0, 10.0)],
    "forest": [dict(min_samples_leaf=m) for m in (1, 3, 5, 10)],
    "mlp": [dict(alpha=a) for a in (1e-4, 1e-3, 1e-2, 1e-1)],
}


def make(model, hp, seed):
    if model == "ridge":
        return make_pipeline(StandardScaler(), PolynomialFeatures(2), Ridge(**hp))
    if model == "forest":
        return RandomForestRegressor(n_estimators=300, max_features=0.5, random_state=seed, n_jobs=1, **hp)
    return make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(64, 64), max_iter=1500, early_stopping=True,
                                                        validation_fraction=0.15, n_iter_no_change=40,
                                                        random_state=seed, **hp))


class Fitted:
    """Multi-output fit on complete target rows; targets standardised for the MLP."""

    def __init__(self, model, hp, seed):
        self.model, self.hp, self.seed = model, hp, seed

    def fit(self, X, Y):
        ok = ~np.isnan(Y).any(axis=1)
        X, Y = X[ok], Y[ok]
        self.mu, self.sd = Y.mean(0), Y.std(0) + 1e-9
        self.m = make(self.model, self.hp, self.seed).fit(X, (Y - self.mu) / self.sd)
        return self

    def predict(self, X):
        return self.m.predict(X) * self.sd + self.mu


def tune_and_fit(model, X, Y, groups, seed):
    folds = tasks.group_folds(groups, K_IN, seed + 1000)
    best, best_e = None, np.inf
    for hp in GRIDS[model]:
        errs = []
        for f in range(K_IN):
            tr, va = folds != f, folds == f
            pred = Fitted(model, hp, seed).fit(X[tr], Y[tr]).predict(X[va])
            errs.append(np.nanmean(tasks.curve_mae(Y[va], pred)))
        if np.mean(errs) < best_e:
            best, best_e = hp, np.mean(errs)
    return Fitted(model, best, seed).fit(X, Y), best


def run_one(T, dname, seed, model):
    Y = T[tasks.ETA].to_numpy(float)
    groups = T.design_group.to_numpy()
    folds = tasks.group_folds(groups, K_OUT, seed)
    out = []
    Xs = {f: tasks.features(T, f) for f in FSETS}
    for f in range(K_OUT):
        tr, te = folds != f, folds == f
        # no-information reference: mean training curve
        mean_curve = np.nanmean(Y[tr], axis=0)
        out.append(pd.DataFrame(dict(dataset=dname, seed=seed, fold=f, model="mean curve", fset="-", row=np.where(te)[0],
                                     hp="-", **{c: mean_curve[i] for i, c in enumerate(tasks.ETA)})))
        for fs in FSETS:
            m, hp = tune_and_fit(model, Xs[fs][tr], Y[tr], groups[tr], seed)
            pred = m.predict(Xs[fs][te])
            d = pd.DataFrame(pred, columns=tasks.ETA)
            d.insert(0, "hp", json.dumps(hp)); d.insert(0, "row", np.where(te)[0]); d.insert(0, "fset", fs)
            d.insert(0, "model", model); d.insert(0, "fold", f); d.insert(0, "seed", seed); d.insert(0, "dataset", dname)
            out.append(d)
    return pd.concat(out, ignore_index=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    T = tasks.build(seed=0)
    T.to_csv(OUT / "task_table.csv", index=False)
    data = {"full": T, "no_eXC": T[T.family_series != "eXC"].reset_index(drop=True)}
    data["no_eXC"].to_csv(OUT / "task_table_no_eXC.csv", index=False)
    jobs = [(d, s, m) for d in data for s in SEEDS for m in GRIDS]
    t0 = time.time()
    res = Parallel(n_jobs=-1, verbose=5)(delayed(run_one)(data[d], d, s, m) for d, s, m in jobs)
    P = pd.concat(res, ignore_index=True)
    P = P.drop_duplicates(subset=["dataset", "seed", "fold", "model", "fset", "row"])  # mean curve repeated per model
    P.to_csv(OUT / "predictions.csv.gz", index=False)
    print(f"done in {(time.time() - t0) / 60:.1f} min, {len(P)} prediction rows")


if __name__ == "__main__":
    main()
