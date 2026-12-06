"""
train.py: train one model on one subset (or every subset), keep validation and test predictions.

Usage:
    python3 train.py --model ridge_a10 --subset all
    python3 train.py --model ridge_a10 --subset every        # all, no_exc and each series
    python3 train.py --model linreg --subset no_exc --split-seed 3

Validation: grouped K-fold over the development designs (out-of-fold predictions).
Test: one fixed set of designs (per series), never used for fitting or choosing; the final model is refit on all
development designs and predicts it once.
Saves to SAVES_ROOT/<subset>/<model>/ (seed-check runs: SAVES_ROOT/seedcheck/<subset>/<model>_s<seed>/): config.json, history.json, preds_val.csv, preds_test.csv, model.pkl
"""
import argparse
import importlib
import json
import os
import pickle
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ROOT, os.path.join(ROOT, "src/eval"), os.path.join(ROOT, "src/models/baselines")]
import data  # noqa: E402
from linear import Linear  # noqa: E402
from physics import Physics  # noqa: E402


def get_config(model):
    try:
        cfg = dict(importlib.import_module(f"configs.{model}").CONFIG)
    except ModuleNotFoundError:
        avail = sorted(f[:-3] for f in os.listdir(os.path.join(ROOT, "configs")) if f.endswith(".py") and not f.startswith(("_", "base")))
        sys.exit(f"Unknown model: {model}\nAvailable: {avail}")
    return cfg


def make(cfg):
    if cfg["KIND"] == "physics":
        return Physics(cfg["SHAPE"], cfg["GRID"], cfg.get("LEVEL", "mei04"), cfg.get("MEI", 0.40))
    return Linear(cfg["ALPHA"], cfg["DEGREE"])


CLIPPED = {"n": 0}


def fit_predict(cfg, Ttr, Tte):
    """Fit on Ttr, predict Tte. Efficiency is clipped to the physical range 0-100 % (count kept in history)."""
    m = make(cfg)
    Ytr, w = data.targets(Ttr, cfg), data.weights(Ttr, cfg)
    if cfg["KIND"] == "physics":
        P = m.fit(Ttr, Ytr, w).predict(Tte)
    else:
        m.fit(data.features(Ttr, cfg["STUDENT"]), Ytr, w)
        P = m.predict(data.features(Tte, cfg["STUDENT"]))
    CLIPPED["n"] += int(np.sum((P < 0) | (P > 100)))
    return m, np.clip(P, 0, 100)


def mae(Y, P):
    return float(np.nanmean(np.nanmean(np.where(np.isnan(Y), np.nan, np.abs(Y - P)), axis=1)))


def preds_frame(T, P, cfg):
    d = pd.DataFrame(P, columns=[f"pred_{g:.2f}" for g in cfg["GRID"]])
    for c in ["family_series", "design_group", "title", "curve_label", "rpm"]:
        d.insert(0, c, T[c].to_numpy())
    return d


def run(model, subset, split_seed=None, quiet=False):
    cfg = get_config(model)
    if split_seed is not None:
        cfg["SPLIT_SEED"] = split_seed
    t0 = time.time()
    CLIPPED["n"] = 0
    T = data.task_table(cfg)
    test = data.test_designs(T, cfg)
    S = data.subset(T, subset).reset_index(drop=True)
    dev, te = S[~S.design_group.isin(test)].reset_index(drop=True), S[S.design_group.isin(test)].reset_index(drop=True)
    k = min(cfg["N_FOLDS"], dev.design_group.nunique())
    fo = data.folds(dev.design_group.to_numpy(), k, cfg["SPLIT_SEED"])
    oof = np.full((len(dev), len(cfg["GRID"])), np.nan)
    history = {"fold_val_mae": []}
    for f in range(k):
        tr, va = fo != f, fo == f
        _, P = fit_predict(cfg, dev[tr], dev[va])
        oof[va] = P
        history["fold_val_mae"].append(mae(data.targets(dev[va], cfg), P))
    final, Pte = fit_predict(cfg, dev, te)
    history.update(val_mae=mae(data.targets(dev, cfg), oof), test_mae=mae(data.targets(te, cfg), Pte) if len(te) else None,
                   n_dev_curves=len(dev), n_dev_designs=int(dev.design_group.nunique()),
                   n_test_curves=len(te), n_test_designs=int(te.design_group.nunique()), seconds=round(time.time() - t0, 2),
                   clipped_points=CLIPPED["n"], balance_series=cfg["BALANCE_SERIES"],
                   note="closed form: no training steps; best validation step = the single fit")
    out = (os.path.join(cfg["SAVES_ROOT"], subset, model) if split_seed is None
           else os.path.join(cfg["SAVES_ROOT"], "seedcheck", subset, f"{model}_s{split_seed}"))
    os.makedirs(out, exist_ok=True)
    preds_frame(dev, oof, cfg).to_csv(os.path.join(out, "preds_val.csv"), index=False)
    preds_frame(te, Pte, cfg).to_csv(os.path.join(out, "preds_test.csv"), index=False)
    json.dump(history, open(os.path.join(out, "history.json"), "w"), indent=1)
    json.dump({k_: v for k_, v in cfg.items()}, open(os.path.join(out, "config.json"), "w"), indent=1, default=str)
    pickle.dump(final, open(os.path.join(out, "model.pkl"), "wb"))
    if not quiet:
        print(f"{model:18s} {subset:7s} val {history['val_mae']:.2f}  test {history['test_mae']:.2f} pts  "
              f"(dev {len(dev)} curves / {history['n_dev_designs']} designs, test {len(te)} / {history['n_test_designs']})")
    return history


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--subset", default="all", help="all, no_exc, a series name, or 'every'")
    ap.add_argument("--split-seed", type=int, default=None)
    a = ap.parse_args()
    subsets = get_config(a.model)["SUBSETS"] if a.subset == "every" else a.subset.split(",")
    for s in subsets:
        run(a.model, s, a.split_seed)


if __name__ == "__main__":
    main()
