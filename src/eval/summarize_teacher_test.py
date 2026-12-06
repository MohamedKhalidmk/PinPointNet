"""Summarise experiment 02 (teacher test): tables and one chart in the LUPINet theme.
Reads experiments/02_teacher_test/run-01/{predictions.csv.gz, task_table*.csv}; writes summary CSVs and
experiments/02_teacher_test/run-01/teacher_test.png."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import wilcoxon  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tasks  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "experiments/02_teacher_test/run-01"
NOISE = 1.5
REG = {"all": slice(None), "part load": [i for i, g in enumerate(tasks.GRID) if g <= 0.70 + 1e-9],
       "near rated": [i for i, g in enumerate(tasks.GRID) if 0.80 - 1e-9 <= g <= 1.00 + 1e-9],
       "overload": [i for i, g in enumerate(tasks.GRID) if g >= 1.05 - 1e-9]}

P = pd.read_csv(RUN / "predictions.csv.gz")
tabs = {"full": pd.read_csv(RUN / "task_table.csv"), "no_eXC": pd.read_csv(RUN / "task_table_no_eXC.csv")}
rows = []
for (d, model, fs), g in P.groupby(["dataset", "model", "fset"]):
    T = tabs[d]
    Y = T[tasks.ETA].to_numpy(float)[g.row.to_numpy()]
    Yh = g[tasks.ETA].to_numpy(float)
    e = pd.DataFrame({"dataset": d, "model": model, "fset": fs, "seed": g.seed.to_numpy(), "row": g.row.to_numpy(),
                      "design": T.design_group.to_numpy()[g.row.to_numpy()],
                      "series": T.family_series.to_numpy()[g.row.to_numpy()]})
    for r, idx in REG.items():
        cols = None if r == "all" else idx
        e[r] = tasks.curve_mae(Y, Yh, cols)
    rows.append(e)
E = pd.concat(rows, ignore_index=True)
E.to_csv(RUN / "errors_per_curve.csv.gz", index=False)

# per seed means, then mean and sd over seeds
S = E.groupby(["dataset", "model", "fset", "seed"])[list(REG)].mean().reset_index()
tab = S.groupby(["dataset", "model", "fset"])[list(REG)].agg(["mean", "std"]).round(2)
tab.to_csv(RUN / "summary_by_model.csv")

dec = []
for (d, model), g in E[E.fset.isin(["S", "THD", "TH", "TD"])].groupby(["dataset", "model"]):
    per = g.groupby(["fset", "design"])["all"].mean().unstack(0)
    seed = g.groupby(["fset", "seed"])["all"].mean().unstack(0)
    for t in ("TH", "TD", "THD"):
        x = per[["S", t]].dropna()
        p = wilcoxon(x["S"], x[t]).pvalue
        dec.append(dict(dataset=d, model=model, teacher=t, student=seed["S"].mean(), teacher_err=seed[t].mean(),
                        gain_pts=seed["S"].mean() - seed[t].mean(), gain_pct=100 * (1 - seed[t].mean() / seed["S"].mean()),
                        seeds_better=int((seed[t] < seed["S"]).sum()), wilcoxon_p=p, n_designs=len(x)))
D = pd.DataFrame(dec)
D["clearly_better"] = (D.gain_pct >= 10) & (D.gain_pts >= 0.3) & (D.wilcoxon_p < 0.01) & (D.seeds_better >= 9)
D.round(4).to_csv(RUN / "teacher_vs_student.csv", index=False)

ser = (E[(E.dataset == "full") & E.fset.isin(["S", "THD"])].groupby(["model", "series", "fset"])["all"].mean()
       .unstack("fset").round(2))
ser["gain"] = (ser.S - ser.THD).round(2)
ser.to_csv(RUN / "by_series_full.csv")
mean_ref = E[E.model == "mean curve"].groupby("dataset")["all"].mean().round(2)

pd.set_option("display.width", 220)
print("mean-curve reference:", mean_ref.to_dict())
print(tab.to_string())
print(D.round(3).to_string(index=False))
print(ser.to_string())

# ---- chart (design/THEME.md) ----
BG, BOX, EDGE = "#FFFFFF", "#E8ECEE", "#4A4A4A"
INK, INK2, INK3, ACCENT = "#1A1A1A", "#5B5B5B", "#8A8A8A", "#C0143C"
plt.rcParams.update({"font.family": "DejaVu Sans"})
fig, axes = plt.subplots(1, 2, figsize=(12, 5.2), dpi=200, sharey=True)
fig.patch.set_facecolor(BG)
labels = {"S": "Student", "TH": "+ head curve", "TD": "+ diameter", "THD": "Teacher (both)"}
models = ["ridge", "forest", "mlp"]
for ax, d in zip(axes, ["full", "no_eXC"]):
    ax.set_facecolor(BG)
    for i, m in enumerate(models):
        for j, fs in enumerate(["S", "TH", "TD", "THD"]):
            v = S[(S.dataset == d) & (S.model == m) & (S.fset == fs)]["all"]
            x = i + (j - 1.5) * 0.2
            ax.bar(x, v.mean(), width=0.18, color=ACCENT if fs == "THD" else BOX, edgecolor=EDGE, lw=1.2, zorder=3)
            ax.text(x, v.mean() + 0.08, f"{v.mean():.1f}", ha="center", fontsize=7.5, color=INK, weight="bold")
    ax.axhline(NOISE, color=INK2, ls="--", lw=1)
    ax.text(2.55, NOISE + 0.06, "noise floor 1.5", color=INK2, fontsize=8, ha="right")
    ax.set_xticks(range(len(models))); ax.set_xticklabels(["Ridge", "Random forest", "MLP 2x64"], color=INK, fontsize=10)
    ax.set_title("Full set" if d == "full" else "Without e-XC", loc="left", color=INK2, fontsize=11)
    for s_ in ax.spines.values():
        s_.set_visible(False)
    ax.tick_params(axis="y", colors=INK3, labelsize=9, length=0); ax.tick_params(axis="x", length=0)
    ax.grid(axis="y", color=BOX, lw=0.8, zorder=0)
axes[0].set_ylabel("Efficiency error [points]", color=INK2)
fig.text(0.03, 0.93, "Teacher test: nameplate only vs nameplate plus privileged information", fontsize=15, weight="bold", color=INK)
fig.add_artist(plt.Line2D([0.03, 0.97], [0.9, 0.9], color=ACCENT, lw=3, transform=fig.transFigure))
fig.text(0.03, 0.03, "Bars left to right: student, + head curve, + diameter, teacher with both (crimson). Mean over 10 seeds, designs held out.",
         fontsize=9, color=INK2)
plt.subplots_adjust(left=0.07, right=0.98, top=0.8, bottom=0.14, wspace=0.06)
plt.savefig(RUN / "teacher_test.png", facecolor=BG)
