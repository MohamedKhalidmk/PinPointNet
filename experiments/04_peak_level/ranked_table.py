"""Ranked table of every experiment-04 setup (mean validation error, 5 groups x 3 seeds), from the saved results.
Run after run_tests.py: .venv/bin/python -I experiments/04_peak_level/ranked_table.py  ->  RESULTS_ROOT/04_peak_level/ranked_results.csv
Columns: val / test error (pts), test % within 1.5 and 3 pts, test R2, peak-level / shape split (val), gain over the
plain student network (nameplate only), runs better (of 15), Wilcoxon p, and whether the pre-registered rule passes.
Linear models: the configuration with the lowest mean validation error (grid degree 1-3 x ridge 0, 0.1, 1, 10).
"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "src/models"))
import peak_tests as pt  # noqa: E402

V = {"nameplate": "nameplate", "plate": "+ plate"}
R = {v: pt.load_result(f"pass1_{v}") for v in V}
R2 = {v: pt.load_result(f"pass2_{v}") for v in V}
REF = [r["student"] for r in R["nameplate"]]
rows = []


def grid(Rv, part, setup):
    keys = sorted({k for r in Rv for (s, k) in r[part] if s == setup})
    return {k: [r[part][(setup, k)] for r in Rv if (setup, k) in r[part]] for k in keys}


def best(g, metric=lambda x: x["val"]["mae"]):
    score = {k: np.mean([metric(x) for x in v]) for k, v in g.items()}
    k = min(score, key=score.get)
    return k, g[k]


def curve(task, name, rr, privileged=False):
    s = pt.summarize(rr, REF)
    eps = [r["epoch"] for r in rr if r.get("epoch")]
    rows.append(dict(task=task, setup=name, kind="teacher (sees extra info at val/test)" if privileged else "student",
                     output="curve", val=s["val"], test=s["test"], test_within_1p5_pct=s["w15"], test_within_3_pct=s["w3"],
                     test_r2=s["r2"], val_peak_level=s["val_level"], val_shape=s["val_shape"], test_peak_level=s["test_level"],
                     test_shape=s["test_shape"], val_group1=s["val_group1"], gain_vs_plain_pts=s["gain"],
                     gain_vs_plain_pct=s["gain_pct"], runs_better_of_15=s["runs_better"], wilcoxon_p=s["p"],
                     passes_rule=s["passes_rule"], median_epoch=int(np.median(eps)) if eps else np.nan))


def peak(task, name, rr):
    rows.append(dict(task=task, setup=name, kind="student", output="peak only",
                     val=np.mean([r["peak_val"] for r in rr]), test=np.mean([r["peak_test"] for r in rr]),
                     val_peak_level=np.mean([r["peak_val"] for r in rr]), test_peak_level=np.mean([r["peak_test"] for r in rr]),
                     val_group1=np.mean([r["peak_val"] for r in rr if r["group"] == 1]),
                     learn_oof_peak=np.nanmean([r["peak_oof"] for r in rr])))


for v, lab in V.items():
    Rv = R[v]
    take = lambda n: [r[n] for r in Rv]
    curve("2", f"Plain student network ({lab})", take("student"))
    peak("2", f"Peak model, degree 2 linear ({lab})", take("peak_lin"))
    peak("2", f"Peak model, network 64x64 ({lab})", take("peak_net"))
    curve("2", f"Chain A: linear peak + curve net trained on real peak ({lab})", take("chain_A"))
    curve("2", f"Chain B: linear peak + curve net trained on predicted peak ({lab})", take("chain_B"))
    curve("2", f"Teacher with real peak, net ({lab})", take("teacher_peak"), privileged=True)
    curve("3", f"Student distilled from real-peak teacher, net ({lab})", take("distilled_net"))
    for setup, name, priv in [("student", "Linear student", False), ("chained", "Chained head->power->efficiency, linear", False),
                              ("LL_B", "Linear peak + linear curve, B", False), ("LL_A", "Linear peak + linear curve, A", False),
                              ("NL_B", "Network peak + linear curve, B", False), ("NL_A", "Network peak + linear curve, A", False),
                              ("teacher_D", "Teacher with diameter + head curve, linear", True),
                              ("distilled_D", "Student distilled from diameter teacher, linear", False),
                              ("teacher_peak_lin", "Teacher with real peak, linear", True),
                              ("distilled_peak", "Student distilled from real-peak teacher, linear", False)]:
        k, rr = best(grid(Rv, "grid", setup))
        curve("3", f"{name}, {k} ({lab})", rr, priv)
    g = grid(Rv, "grid", "chained")
    phys = {kk: [dict(x["physics_only"], design_val=x["design_val"], group=x["group"], seed=x["seed"]) for x in vv] for kk, vv in g.items()}
    k, rr = best(phys)
    curve("3", f"Physics step alone, eta = 100 x h / p from linear head and power, {k} ({lab})", rr)
    k, rr = best(grid(Rv, "grid", "peak_grid"), metric=lambda x: x["peak_val"])
    peak("3", f"Peak model, linear, best of grid {k} ({lab})", rr)
    for name in ["phys_features", "residual_gulich", "residual_eu", "gp", "gp_phys"]:
        k, rr = best(grid(Rv, "expl", name), metric=lambda x: x["peak_val"])
        peak("4", f"EXPLORATORY peak: {name}, {k} ({lab})", rr)
    b = R2[v]["best"]
    gc = {kk: [r["expl_chain"][(b[0], b[1], kk)] for r in Rv if (b[0], b[1], kk) in r["expl_chain"]]
          for kk in [f"d{d}_r{r:g}" for d, r in pt.LIN_GRID]}
    if b[0].startswith("gp"):                    # Gaussian process ran for seed 0 only: repeat to pair with the seeds
        gc = {kk: [dict(x, seed=s) for x in vv for s in pt.SEEDS] for kk, vv in gc.items()}
    k, rr = best(gc)
    curve("4", f"EXPLORATORY {b[0]} peak + linear curve, B, {k} ({lab})", rr)
    curve("4", f"EXPLORATORY {b[0]} peak + curve net, B ({lab})", [r["B"] for r in R2[v]["runs"]])
    curve("4", f"EXPLORATORY {b[0]} peak + curve net, A ({lab})", [r["A"] for r in R2[v]["runs"]])

D = pd.DataFrame(rows).sort_values(["output", "val"]).reset_index(drop=True)
D.insert(0, "rank_in_output", D.groupby("output").cumcount() + 1)
f = os.path.join(pt.OUT, "ranked_results.csv")
D.round(4).to_csv(f, index=False)
print(D[["rank_in_output", "output", "setup", "val", "test", "val_peak_level", "val_shape", "gain_vs_plain_pts", "passes_rule"]].round(2).to_string())
print("saved", f)
