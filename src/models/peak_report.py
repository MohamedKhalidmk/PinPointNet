"""Printing and plotting for chapter 11 of notebooks/05_story.ipynb (results from experiments/04_peak_level/run_tests.py)."""
import numpy as np
import pandas as pd

import peak_tests as pt

ROWS = []          # every setup shown, for the closing ranked table


def runs(R, name):
    return [r[name] for r in R]


def grid_runs(R, part, setup):
    keys = sorted({k for r in R for (s, k) in r[part] if s == setup})
    return {k: [r[part][(setup, k)] for r in R if (setup, k) in r[part]] for k in keys}


def best(grid, metric=lambda x: x["val"]["mae"]):
    score = {k: np.mean([metric(x) for x in v]) for k, v in grid.items()}
    k = min(score, key=score.get)
    return k, grid[k], score


def grid_table(grid, val=lambda x: x["val"]["mae"], test=lambda x: x["test"]["mae"]):
    rows = [dict(config=k, val=np.mean([val(x) for x in v]), test=np.mean([test(x) for x in v])) for k, v in grid.items()]
    return pd.DataFrame(rows).sort_values("val").round(2).reset_index(drop=True)


def show(title, rr, ref, task, plot=True, every=100, rank=True):
    """One test: val and test error, % within 1.5 / 3, R2, peak-level / shape split, comparison with 2.99 and with
    the pre-registered rule; per-epoch train / val curves when the model trains by epochs."""
    s = pt.summarize(rr, ref)
    eps = [r["epoch"] for r in rr if r.get("epoch")]
    print(title)
    print(f"  val  error {s['val']:.2f} pts   (group 1: {s['val_group1']:.2f}; plain student group 1: {pt.REF_GROUP1:.2f})")
    print(f"  test error {s['test']:.2f} pts | within 1.5: {s['w15']:.0f}% | within 3: {s['w3']:.0f}% | R² {s['r2']:.2f}")
    print(f"  split (val)   peak level {s['val_level']:.2f} | shape {s['val_shape']:.2f}")
    print(f"  split (test)  peak level {s['test_level']:.2f} | shape {s['test_shape']:.2f}")
    if eps:
        print(f"  chosen epoch (lowest val): median {int(np.median(eps))}, range {min(eps)}-{max(eps)}")
    if "gain" in s:
        print(f"  vs plain student (5 groups x 3 seeds): gain {s['gain']:+.2f} pts ({s['gain_pct']:+.0f}%), "
              f"better in {s['runs_better']} of {s['n_runs']} runs, Wilcoxon p = {s['p']:.2g}  ->  "
              f"{'PASSES' if s['passes_rule'] else 'does not pass'} the rule (needs ≥10%, ≥0.30 pts, p<0.01, ≥14 of 15)")
    if rank:
        ROWS.append(dict(task=task, setup=title, val=s["val"], test=s["test"], val_level=s["val_level"],
                         val_shape=s["val_shape"], gain=s.get("gain", 0.0), rule="pass" if s.get("passes_rule") else "no"))
    if plot and rr[0].get("log") is not None:
        curves(title, rr, every)
    return s


def curves(title, rr, every=100):
    import matplotlib.pyplot as plt
    L = np.stack([r["log"] for r in rr])           # runs x epochs x (train, val)
    m, lo, hi = L.mean(0), L.min(0), L.max(0)
    print("  epoch    train    val   (mean over runs)")
    for e in range(0, L.shape[1], every):
        print(f"  {e + 1:5d}    {m[e, 0]:.2f}    {m[e, 1]:.2f}")
    fig, ax = plt.subplots(figsize=(7, 3.2))
    x = np.arange(1, L.shape[1] + 1)
    for i, lab in enumerate(["train", "val"]):
        ax.plot(x, m[:, i], label=f"{lab} (mean of {len(rr)} runs)")
        ax.fill_between(x, lo[:, i], hi[:, i], alpha=0.15)
    ax.axhline(pt.REF_GROUP1, ls="--", c="grey", lw=1, label="plain student, group 1 (2.99)")
    ax.set_xlabel("epoch"); ax.set_ylabel("error (pts)"); ax.set_title(title, fontsize=10)
    ax.set_ylim(min(1.0, m.min() - 0.2), max(5.0, m[50:].max() + 0.3) if len(m) > 50 else 6)
    ax.legend(fontsize=8); plt.tight_layout(); plt.show()


def show_peak(title, rr, task):
    v = np.mean([r["peak_val"] for r in rr]); t = np.mean([r["peak_test"] for r in rr])
    o = np.nanmean([r["peak_oof"] for r in rr])
    g1 = np.mean([r["peak_val"] for r in rr if r["group"] == 1])
    print(title)
    print(f"  peak error: val {v:.2f} pts (group 1: {g1:.2f}) | test {t:.2f} | learn pumps out of fold {o:.2f}")
    eps = [r["epoch"] for r in rr if r.get("epoch")]
    if eps:
        print(f"  chosen epoch (lowest val): median {int(np.median(eps))}, range {min(eps)}-{max(eps)}")
    ROWS.append(dict(task=task, setup=title + " [peak only]", val=v, test=t, val_level=v, val_shape=np.nan, gain=np.nan, rule="n/a"))
    if rr[0].get("log") is not None:
        curves(title, rr)


def ranked():
    D = pd.DataFrame(ROWS).drop_duplicates("setup", keep="last")
    D = D.sort_values("val").reset_index(drop=True)
    D.index += 1
    return D.round(2)
