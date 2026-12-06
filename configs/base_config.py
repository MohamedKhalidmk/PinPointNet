"""Shared by every model and subset. Model configs copy BASE and change only what differs."""
import os
import random

import numpy as np

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_OUT = os.environ.get("LUPINET_OUT", _ROOT)          # set to a Drive folder on Colab so runs survive a disconnect

BASE = {
    # Data
    "PROCESSED":     os.path.join(_ROOT, "data/processed"),
    "GRID":          [round(0.40 + 0.05 * i, 2) for i in range(15)],   # Q/Q_rated, 0.40 ... 1.10
    "TASK_SEED":     0,          # rated point: Q_rated = r * Q_BEP, r ~ U(0.8, min(1.1, last drawn point))
    "STUDENT":       ["lnQ", "lnH", "lnn", "lnP"],   # rated flow, rated head, speed, motor rating (nameplate)

    # Splits (src/eval/splits.py): whole designs (design_group). One fixed test set never trained on, drawn per
    # series and stratified by speed signature and size; every test speed class also appears in training.
    # Grouped K-fold over the remaining designs for validation.
    "SPLIT_SEED":    0,
    "TEST_FRACTION": 0.20,       # of designs, per series (at least one design per series)
    "STRATIFY":      ("speed", "size"),
    "N_FOLDS":       5,
    "SEEDS":         list(range(10)),   # for the seed check

    # Training (iterative models; closed-form models ignore these)
    "STEPS":         1000,
    "LOG_EVERY":     50,

    # Sample weighting: give every series the same total weight, split equally over its designs. Off by default.
    "BALANCE_SERIES": False,

    # Evaluation
    "NOISE_FLOOR":   1.5,        # efficiency points
    "REGIONS":       {"part load": (0.40, 0.70), "near BEP": (0.80, 1.00), "overload": (1.05, 1.10)},
    "SUBSETS":       ["all", "no_exc", "1710", "eXC", "eNSC", "eSH", "eLNE", "HSC3"],

    # Paths
    "SAVES_ROOT":    os.path.join(_OUT, "saves"),
    "RESULTS_ROOT":  os.path.join(_OUT, "results"),
}


def set_seed(seed: int):
    random.seed(seed)
    np.random.seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)
