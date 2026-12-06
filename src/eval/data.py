"""Task table, subsets, the fixed test split, validation folds and sample weights (Stage 2 onward)."""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tasks  # noqa: E402

SERIES = ["1710", "eXC", "eNSC", "eSH", "eLNE", "HSC3"]


def task_table(cfg):
    os.makedirs(cfg["SAVES_ROOT"], exist_ok=True)
    f = os.path.join(cfg["SAVES_ROOT"], f"task_table_seed{cfg['TASK_SEED']}.csv")
    if not os.path.exists(f):
        tasks.build(seed=cfg["TASK_SEED"]).to_csv(f, index=False)
    return read(f)


STR_COLS = {c: str for c in ["design_group", "series", "family_series", "title", "curve_label", "subset", "model"]}


def read(path):
    """CSV with the key columns kept as text (the series '1710' must not become a number)."""
    return pd.read_csv(path, dtype=STR_COLS)


def test_designs(T, cfg, seed=None):
    """Fixed held-out designs: TEST_FRACTION of each series' designs (at least one), drawn with SPLIT_SEED."""
    rng = np.random.default_rng(cfg["SPLIT_SEED"] if seed is None else seed)
    out = set()
    for s in SERIES:
        d = np.array(sorted(T[T.family_series == s].design_group.unique()))
        k = max(1, int(round(cfg["TEST_FRACTION"] * len(d))))
        out |= set(rng.choice(d, size=k, replace=False))
    return out


def subset(T, name):
    if name == "all":
        return T
    if name == "no_exc":
        return T[T.family_series != "eXC"]
    if name in SERIES:
        return T[T.family_series == name]
    raise ValueError(f"unknown subset {name}; use all, no_exc or one of {SERIES}")


def features(T, names):
    cols = {"lnQ": np.log(T.Q_rated), "lnH": np.log(T.H_rated), "lnn": np.log(T.rpm), "lnP": np.log(T.P_motor)}
    return np.c_[tuple(cols[n].to_numpy(float) for n in names)]


def targets(T, cfg):
    return T[[f"eta_{g:.2f}" for g in cfg["GRID"]]].to_numpy(float)


def weights(T, cfg):
    """BALANCE_SERIES: every series gets the same total weight, shared equally by its designs. Else all ones."""
    if not cfg["BALANCE_SERIES"]:
        return np.ones(len(T))
    nd = T.groupby("family_series").design_group.transform("nunique")
    nr = T.groupby("design_group").design_group.transform("size")
    w = 1.0 / (nd * nr)
    return (w / w.mean()).to_numpy(float)


def folds(groups, k, seed):
    u = np.array(sorted(set(groups)))
    f = dict(zip(u, np.random.default_rng(seed).permutation(len(u)) % k))
    return np.array([f[g] for g in groups])
