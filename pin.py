"""
pin.py: add a model's validation-best row to RESULTS_ROOT/pinned.csv (one row per subset).

Usage:
    python3 pin.py --model ridge_a10 --subset every --note "ridge winner"
    python3 pin.py --family ridge --subset every --note "best alpha per subset"   # picks the family winner on validation
The winner is chosen on validation error only; the test column is copied for the record, never used to choose.
"""
import argparse
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from configs.base_config import BASE  # noqa: E402
import train  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--model"); g.add_argument("--family")
    ap.add_argument("--subset", default="every")
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    cfg = dict(BASE)
    R = pd.read_csv(os.path.join(cfg["RESULTS_ROOT"], "results_table.csv"), dtype={"series": str, "subset": str})
    R = R[R.series == "all"]
    R["family"] = [train.get_config(m).get("FAMILY", m) for m in R.model]
    subsets = cfg["SUBSETS"] if a.subset == "every" else a.subset.split(",")
    f = os.path.join(cfg["RESULTS_ROOT"], "pinned.csv")
    P = pd.read_csv(f, dtype={"subset": str}) if os.path.exists(f) else pd.DataFrame()
    for s in subsets:
        cand = R[(R.subset == s) & ((R.model == a.model) if a.model else (R.family == a.family))]
        val = cand[cand.split == "val"]
        if val.empty:
            print(f"{s}: nothing to pin (train and evaluate first)"); continue
        best = val.loc[val["all"].idxmin(), "model"]
        v = val[val.model == best].iloc[0]; t = cand[(cand.model == best) & (cand.split == "test")].iloc[0]
        row = dict(subset=s, family=v.family, model=best, val=v["all"], test=t["all"],
                   **{f"test_{r}": t[r] for r in cfg["REGIONS"]}, note=a.note)
        if not P.empty:
            P = P[~((P.subset == s) & (P.model == best))]
        P = pd.concat([P, pd.DataFrame([row])], ignore_index=True)
        print(f"pinned {best:18s} {s:7s} val {row['val']:.2f}  test {row['test']:.2f}")
    os.makedirs(cfg["RESULTS_ROOT"], exist_ok=True)
    P.to_csv(f, index=False)


if __name__ == "__main__":
    main()
