"""Experiment 04 runner: every setup in src/models/peak_tests.py, 5 validation groups x 3 seeds, for two input sets:
"nameplate" (as in notebook 02) and "plate" (nameplate + rating-plate eta_p and MEI). Results go to
RESULTS_ROOT/04_peak_level/*.pkl and are read by chapter 11 of notebooks/05_story.ipynb.
Run: .venv/bin/python -I experiments/04_peak_level/run_tests.py   (about 15 min on 8 cores)
"""
import os
import sys
import time

import numpy as np
from joblib import Parallel, delayed

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "src/models"))
import peak_tests as pt  # noqa: E402

VARIANTS = {"nameplate": False, "plate": True}


def job(variant, g, seed):
    done = os.path.join(pt.OUT, "jobs", f"{variant}_g{g}_s{seed}.pkl")
    if os.path.exists(done):                       # finished in an earlier, interrupted run
        return pt.load_result(f"jobs/{variant}_g{g}_s{seed}")
    T, dev, te, folds = pt.load()
    c = pt.context(dev, te, folds, g, plate=VARIANTS[variant])
    out = dict(variant=variant, group=g + 1, seed=seed)
    tag = lambda r: dict(r, group=g + 1, seed=seed)
    # task 2
    out["student"] = tag(pt.net_student(c, seed))
    out["peak_lin"] = tag(pt.lin_peak(c))
    pk_lin = pt.peak_inputs(c, "linear")
    out["chain_A"] = tag(pt.chain_net_curve(c, seed, pk_lin, "real"))
    out["chain_B"] = tag(pt.chain_net_curve(c, seed, pk_lin, "predicted"))
    tch, dst = pt.net_teacher_peak(c, seed)
    out["teacher_peak"], out["distilled_net"] = tag(tch), tag(dst)
    pres, o, pb, ptt = pt.net_peak(c, seed)
    out["peak_net"] = tag(pres)
    pk_net = (o, pb, ptt)
    # task 3: linear in place of networks (deterministic: computed for every seed so runs pair with the networks)
    grid = {}
    for d, r in pt.LIN_GRID:
        k = f"d{d}_r{r:g}"
        grid[("student", k)] = tag(pt.lin_student(c, d, r)[0])
        grid[("chained", k)] = tag(pt.lin_chained(c, d, r))
        t1, s1 = pt.lin_teacher_diameter(c, d, r)
        grid[("teacher_D", k)], grid[("distilled_D", k)] = tag(t1), tag(s1)
        t2, s2 = pt.lin_teacher_peak(c, d, r)
        grid[("teacher_peak_lin", k)], grid[("distilled_peak", k)] = tag(t2), tag(s2)
        grid[("peak_grid", k)] = tag(pt.lin_peak(c, d, r))
        pki = pt.peak_inputs(c, "linear", lin_cfg=(d, r))
        for d2, r2 in pt.LIN_GRID:
            k2 = f"{k}|d{d2}_r{r2:g}"
            grid[("LL_B", k2)] = tag(pt.chain_lin_curve(c, pki, d2, r2, "predicted"))
            grid[("LL_A", k2)] = tag(pt.chain_lin_curve(c, pki, d2, r2, "real"))
        grid[("NL_B", k)] = tag(pt.chain_lin_curve(c, pk_net, d, r, "predicted"))
        grid[("NL_A", k)] = tag(pt.chain_lin_curve(c, pk_net, d, r, "real"))
    out["grid"] = grid
    # task 4: exploratory peak models (inputs: nameplate [+ plate] + cited physics features)
    cp = pt.context(dev, te, folds, g, plate=VARIANTS[variant], phys=True)
    cp["a"], cp["b"], cp["t"] = c["a"], c["b"], c["t"]
    expl, peaks = {}, {}
    for d, r in pt.LIN_GRID:
        k = f"d{d}_r{r:g}"
        expl[("phys_features", k)] = tag(pt.lin_peak(cp, d, r))
        peaks[("phys_features", k)] = pt.peak_inputs(cp, "linear", lin_cfg=(d, r))
        for name, idx in (("residual_gulich", 0), ("residual_eu", 2)):
            res, pk = pt.residual_peak(c, idx, d, r)
            expl[(name, k)], peaks[(name, k)] = tag(res), pk
    if seed == 0:                                   # Gaussian process: deterministic given the data
        for name, cc in (("gp", c), ("gp_phys", cp)):
            res, pk = pt.gp_peak(cc)
            expl[(name, "-")], peaks[(name, "-")] = tag(res), pk
    out["expl"] = expl
    out["expl_chain"] = {(n, k, f"d{d}_r{r:g}"): tag(pt.chain_lin_curve(c, pk, d, r, "predicted"))
                         for (n, k), pk in peaks.items() for d, r in pt.LIN_GRID}
    out["expl_peaks"] = peaks
    os.makedirs(os.path.dirname(done), exist_ok=True)
    pt.save(f"jobs/{variant}_g{g}_s{seed}", out)   # one file per job, so an interruption loses nothing
    return out


def chain_net_job(variant, g, seed, name, key):
    """Pass 2: network curve on the best exploratory peak (chosen by mean validation peak error)."""
    T, dev, te, folds = pt.load()
    phys = name == "phys_features" or name == "gp_phys"
    c = pt.context(dev, te, folds, g, plate=VARIANTS[variant])
    cp = pt.context(dev, te, folds, g, plate=VARIANTS[variant], phys=phys)
    cp["a"], cp["b"], cp["t"] = c["a"], c["b"], c["t"]
    if name.startswith("gp"):
        pk = pt.gp_peak(cp)[1]
    elif name == "phys_features":
        d, r = key.split("_r"); pk = pt.peak_inputs(cp, "linear", lin_cfg=(int(d[1:]), float(r)))
    else:
        d, r = key.split("_r"); pk = pt.residual_peak(c, 0 if name == "residual_gulich" else 2, int(d[1:]), float(r))[1]
    return dict(variant=variant, group=g + 1, seed=seed,
                B=dict(pt.chain_net_curve(c, seed, pk, "predicted"), group=g + 1, seed=seed),
                A=dict(pt.chain_net_curve(c, seed, pk, "real"), group=g + 1, seed=seed))


def main():
    t0 = time.time()
    jobs = [(v, g, s) for v in VARIANTS for g in range(5) for s in pt.SEEDS]
    res = Parallel(n_jobs=7, verbose=5)(delayed(job)(*j) for j in jobs)
    for v in VARIANTS:
        pt.save(f"pass1_{v}", [r for r in res if r["variant"] == v])
    print(f"pass 1 done in {(time.time() - t0) / 60:.1f} min")
    # pass 2: best exploratory peak model per variant (GP only has seed 0; its runs are repeated for the seeds)
    best = {}
    for v in VARIANTS:
        R = [r for r in res if r["variant"] == v]
        keys = {k for r in R for k in r["expl"]}
        score = {k: np.mean([r["expl"][k]["peak_val"] for r in R if k in r["expl"]]) for k in keys}
        best[v] = min(score, key=score.get)
        print(v, "best exploratory peak model:", best[v], round(score[best[v]], 3))
    res2 = Parallel(n_jobs=7, verbose=5)(delayed(chain_net_job)(v, g, s, *best[v]) for v, g, s in jobs)
    for v in VARIANTS:
        pt.save(f"pass2_{v}", dict(best=best[v], runs=[r for r in res2 if r["variant"] == v]))
    print(f"all done in {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
