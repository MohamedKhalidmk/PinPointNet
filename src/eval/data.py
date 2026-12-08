"""Task table, subsets, the fixed test split, validation folds and sample weights (Stage 2 onward)."""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_data  # noqa: E402
import splits  # noqa: E402
import tasks  # noqa: E402

SERIES = ["1710", "eXC", "eNSC", "eSH", "eLNE", "HSC3"]


def _data_tag():
    """Short fingerprint of the processed data, so a cached task table is rebuilt when the data changes."""
    import hashlib
    fetch_data.ensure()                    # data folders come from the private Hugging Face dataset when missing
    h = hashlib.md5()
    for name in ("family_pumps.csv", "family_curves.csv"):
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data/processed", name), "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
    return h.hexdigest()[:8]


def task_table(cfg):
    os.makedirs(cfg["SAVES_ROOT"], exist_ok=True)
    f = os.path.join(cfg["SAVES_ROOT"], f"task_table_seed{cfg['TASK_SEED']}_{_data_tag()}.csv")
    if not os.path.exists(f):
        tasks.build(seed=cfg["TASK_SEED"]).to_csv(f, index=False)
    return read(f)


STR_COLS = {c: str for c in ["design_group", "series", "family_series", "title", "curve_label", "subset", "model"]}


def read(path):
    """CSV with the key columns kept as text (the series '1710' must not become a number)."""
    return pd.read_csv(path, dtype=STR_COLS)


def test_designs(T, cfg, seed=None):
    """Fixed held-out test designs: see splits.py (stratified by speed and size within each series)."""
    return splits.test_designs(T, cfg, seed)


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
    return splits.folds(groups, k, seed)
