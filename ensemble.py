"""
ensemble.py: every combination of pinned models (simple average), chosen on validation, test only watched.
Then a seed check: the top single model and the top ensemble retrained on SEEDS different splits.

Usage:
    python3 ensemble.py --subset every --seeds 10
Writes RESULTS_ROOT/ensembles.csv (every combination) and RESULTS_ROOT/seedcheck.csv.
"""
import argparse
import itertools
import os
import sys

import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore", message="Mean of empty slice")

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ROOT, os.path.join(ROOT, "src/eval")]
import data  # noqa: E402
import train  # noqa: E402
from configs.base_config import BASE  # noqa: E402
from evaluate import curve_errors  # noqa: E402

KEY = ["family_series", "design_group", "title", "curve_label", "rpm"]


def load(d, split):
    return data.read(os.path.join(d, f"preds_{split}.csv"))


def combo_error(dirs, split, T, cfg):
    frames = [load(d, split) for d in dirs]
    base = frames[0][KEY].copy()
    cols = [f"pred_{g:.2f}" for g in cfg["GRID"]]
    stack = np.stack([f.merge(base, on=KEY, how="right")[cols].to_numpy(float) for f in frames])
    avg = pd.concat([base, pd.DataFrame(np.nanmean(stack, axis=0), columns=cols)], axis=1)
    e = curve_errors(avg, T, cfg)
    return float(e["all"].mean()), e


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subset", default="every")
    ap.add_argument("--seeds", type=int, default=10)
    a = ap.parse_args()
    cfg = dict(BASE)
    T = data.task_table(cfg)
    P = pd.read_csv(os.path.join(cfg["RESULTS_ROOT"], "pinned.csv"), dtype={"subset": str})
    subsets = cfg["SUBSETS"] if a.subset == "every" else a.subset.split(",")
    ens_rows, seed_rows = [], []
    for s in subsets:
        pinned = sorted(P[P.subset == s].model.unique())
        if not pinned:
            continue
        res = []
        for k in range(1, len(pinned) + 1):
            for combo in itertools.combinations(pinned, k):
                dirs = [os.path.join(cfg["SAVES_ROOT"], s, m) for m in combo]
                v, _ = combo_error(dirs, "val", T, cfg)
                t, _ = combo_error(dirs, "test", T, cfg)
                res.append(dict(subset=s, members=" + ".join(combo), size=k, val=round(v, 3), test=round(t, 3)))
        R = pd.DataFrame(res).sort_values("val")
        R["rank_val"] = range(1, len(R) + 1)
        ens_rows.append(R)
        top_single = R[R["size"] == 1].iloc[0].members
        top_ens = R.iloc[0].members
        print(f"{s:7s} best single {top_single} (val {R[R.members == top_single].val.iloc[0]:.2f}); "
              f"best combination {top_ens} (val {R.iloc[0].val:.2f}, test {R.iloc[0].test:.2f})")
        for name, members in [("top single", [top_single]), ("top combination", top_ens.split(" + "))]:
            errs = []
            for seed in range(a.seeds):
                for m in members:
                    train.run(m, s, split_seed=seed, quiet=True)
                dirs = [os.path.join(cfg["SAVES_ROOT"], "seedcheck", s, f"{m}_s{seed}") for m in members]
                errs.append(combo_error(dirs, "test", T, cfg)[0])
            seed_rows.append(dict(subset=s, which=name, members=" + ".join(members), seeds=a.seeds,
                                  test_mean=round(float(np.mean(errs)), 3), test_sd=round(float(np.std(errs, ddof=1)), 3),
                                  test_min=round(min(errs), 3), test_max=round(max(errs), 3)))
    pd.concat(ens_rows).to_csv(os.path.join(cfg["RESULTS_ROOT"], "ensembles.csv"), index=False)
    S = pd.DataFrame(seed_rows)
    S.to_csv(os.path.join(cfg["RESULTS_ROOT"], "seedcheck.csv"), index=False)
    print(S.to_string(index=False))


if __name__ == "__main__":
    main()
