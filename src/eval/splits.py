"""Shared split code: the fixed held-out test designs and grouped validation folds. Settings live in
configs/base_config.py (TEST_FRACTION, SPLIT_SEED, STRATIFY, N_FOLDS). Whole design groups are always held out.

Test designs, per series:
  1. Each design gets a speed signature (the set of speed classes it is drawn at, e.g. {2-pole 50 Hz, 4-pole 50 Hz})
     and a size (median ln(Q_rated / n), which is independent of speed; Q/n ~ D^3).
  2. The series' test count k = round(TEST_FRACTION x designs), at least 1, is shared over speed signatures in
     proportion to their size (largest remainder).
  3. Within a signature, designs are sorted by size and taken at evenly spaced positions with a seeded random offset,
     so the test set spans small to large pumps.
  4. Coverage rules: every speed class in a series' test designs must also appear in that series' training designs,
     and the series' smallest and largest designs stay in training (size range covered). A pick that would break a
     rule is skipped and the next design in the series is tried.
Speed classes group nominal speeds that differ by a few rpm (HSC3 prints actual speeds such as 1455-1485 rpm).
"""
import numpy as np

SPEED_CLASSES = [("8-pole 50 Hz", 700, 800), ("6-pole 50 Hz", 900, 1100), ("4-pole 50 Hz", 1300, 1550),
                 ("4-pole 60 Hz", 1650, 1850), ("2-pole 50 Hz", 2700, 3100), ("2-pole 60 Hz", 3300, 3700)]


def speed_class(rpm):
    for name, lo, hi in SPEED_CLASSES:
        if lo <= rpm <= hi:
            return name
    return f"{int(round(rpm, -1))} rpm"


def _design_table(T):
    d = T.assign(sc=T.rpm.map(speed_class), size=np.log(T.Q_rated / T.rpm))
    return d.groupby(["family_series", "design_group"]).agg(sig=("sc", lambda s: tuple(sorted(set(s)))),
                                                            classes=("sc", lambda s: set(s)), size=("size", "median")).reset_index()


def test_designs(T, cfg, seed=None):
    rng = np.random.default_rng(cfg["SPLIT_SEED"] if seed is None else seed)
    stratify = cfg.get("STRATIFY", ("speed", "size"))
    D = _design_table(T)
    out = set()
    for s, g in D.groupby("family_series", sort=True):
        g = g.reset_index(drop=True)
        k = max(1, int(round(cfg["TEST_FRACTION"] * len(g))))
        strata = g.groupby("sig").groups if "speed" in stratify else {("all",): g.index}
        sizes = {key: len(ix) for key, ix in strata.items()}
        quota = {key: k * n / len(g) for key, n in sizes.items()}
        alloc = {key: int(np.floor(q)) for key, q in quota.items()}
        for key in sorted(quota, key=lambda kk: (quota[kk] - alloc[kk], rng.random()), reverse=True)[:k - sum(alloc.values())]:
            alloc[key] += 1
        order = []
        for key, ix in strata.items():
            sub = g.loc[list(ix)].sort_values("size") if "size" in stratify else g.loc[list(ix)].sample(frac=1, random_state=int(rng.integers(1 << 30)))
            q = alloc[key]
            if q == 0:
                continue
            pos = np.unique(np.floor((np.arange(q) + rng.random()) * len(sub) / q).astype(int))
            order += list(sub.index[pos])
        rest = [i for i in rng.permutation(len(g)) if i not in order]
        # size coverage: the series' smallest and largest designs stay in training (when the series is big enough)
        edge = set(g["size"].nsmallest(1).index) | set(g["size"].nlargest(1).index) if "size" in stratify and len(g) >= k + 3 else set()
        chosen = []
        for i in [j for j in order + rest if j not in edge]:   # preferred picks first, then replacements
            if len(chosen) == k:
                break
            trial = chosen + [i]
            train_classes = set().union(*[g.classes[j] for j in g.index if j not in trial])
            test_classes = set().union(*[g.classes[j] for j in trial])
            if test_classes <= train_classes:
                chosen.append(i)
        out |= set(g.design_group[chosen])
    return out


def folds(groups, k, seed):
    """Grouped K-fold for validation: whole designs to folds at random (seeded)."""
    u = np.array(sorted(set(groups)))
    f = dict(zip(u, np.random.default_rng(seed).permutation(len(u)) % k))
    return np.array([f[g] for g in groups])


def coverage_report(T, cfg, seed=None):
    """Per series: test designs, and speed classes in test vs training (all test classes must be in training)."""
    test = test_designs(T, cfg, seed)
    rows = []
    for s, g in T.groupby("family_series"):
        te, tr = g[g.design_group.isin(test)], g[~g.design_group.isin(test)]
        tc, rc = set(te.rpm.map(speed_class)), set(tr.rpm.map(speed_class))
        rows.append(dict(series=s, designs=g.design_group.nunique(), test_designs=te.design_group.nunique(),
                         test_curves=len(te), test_speeds=", ".join(sorted(tc)), all_test_speeds_trained=tc <= rc,
                         test_size_range=f"{np.exp(np.log(te.Q_rated / te.rpm).min()):.3f}-{np.exp(np.log(te.Q_rated / te.rpm).max()):.3f}",
                         train_size_range=f"{np.exp(np.log(tr.Q_rated / tr.rpm).min()):.3f}-{np.exp(np.log(tr.Q_rated / tr.rpm).max()):.3f}"))
    import pandas as pd
    return pd.DataFrame(rows)
