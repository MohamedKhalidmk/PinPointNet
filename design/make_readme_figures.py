"""README figures for PinPointNet: how it works, results, roadmap. White, grey boxes, one crimson accent.
Run from the repo root: python3 design/make_readme_figures.py  (writes into assets/)"""
import os, sys, io, base64
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import diagrams, style

OUT = os.path.join(os.path.dirname(HERE), "assets")
os.makedirs(OUT, exist_ok=True)


def hi_res(fig):
    b = io.BytesIO(); fig.savefig(b, format="png", dpi=200, bbox_inches="tight", facecolor="white"); plt.close(fig)
    return base64.b64encode(b.getvalue()).decode()


diagrams.png = hi_res                                   # same drawings as the notebook, sharper
for name, key in [("how_it_works.png", "hidden"), ("roadmap.png", "roadmap"), ("power_study.png", "power"), ("head_study.png", "headc")]:
    open(os.path.join(OUT, name), "wb").write(base64.b64decode(diagrams.ALL[key]()))

# results: mean of 5 validation groups x 3 seeds, hidden flow points only, measured points carry noise 1.5
bars = [("Normal transformer\n0 points", 3.30, False), ("Hidden-point model\n0 points", 3.27, False),
        ("1 point\nnear rated", 1.91, True), ("1 point\nrandom flow", 1.81, True),
        ("2 points\nnear rated", 1.77, True), ("2 points\nrandom flows", 1.47, True)]
fig, ax = plt.subplots(figsize=(11, 4.8))
style.header(fig, "A few measured points pin the curve down")
x = range(len(bars))
ax.bar(x, [v for _, v, _ in bars], 0.62, color=[style.ACCENT if a else style.BOX for *_, a in bars], edgecolor=style.EDGE)
for i, (_, v, _) in enumerate(bars):
    ax.text(i, v + 0.06, f"{v:.2f}", ha="center", fontsize=11, weight="bold", color=style.INK)
ax.axhline(1.5, ls="--", c=style.INK3, lw=1); ax.text(-0.42, 1.56, "noise floor 1.5", ha="left", fontsize=9, color=style.INK2)
ax.set_xticks(list(x)); ax.set_xticklabels([n for n, *_ in bars], fontsize=9.5)
ax.set_ylabel("error on hidden flow points (pts)"); ax.set_ylim(0, 3.8); style.clean(ax)
plt.subplots_adjust(top=0.82)
fig.savefig(os.path.join(OUT, "results.png"), dpi=200, bbox_inches="tight", facecolor="white"); plt.close(fig)
# power against efficiency: the same study, K = 2 against the normal transformer with the nameplate only
# (06_power_story.ipynb and 05_story.ipynb chapter 15; mean of 5 groups x 3 seeds; the units differ, so compare the gain)
eff = {"0 points": (3.30, 3.27), "1 random point": (3.30, 1.81), "2 random points": (3.30, 1.47)}
pow_ = {"0 points": (3.49, 3.49), "1 random point": (3.49, 1.83), "2 random points": (3.49, 1.52)}
fig, ax = plt.subplots(figsize=(11, 4.8))
style.header(fig, "Power and efficiency: the same gain from measured points")
x = range(3); w = 0.36
for dx, (name, d, col) in zip([-w / 2, w / 2], [("efficiency", eff, style.BOX), ("power", pow_, style.ACCENT)]):
    v = [100 * (b - k) / b for b, k in d.values()]
    ax.bar([i + dx for i in x], v, w, color=col, edgecolor=style.EDGE, label=name)
    for i, vi in zip(x, v): ax.text(i + dx, vi + 1.2, f"{vi:.0f}%", ha="center", fontsize=11, weight="bold", color=style.INK)
ax.set_xticks(list(x)); ax.set_xticklabels(list(eff)); ax.set_ylim(0, 70)
ax.set_ylabel("% lower error than nameplate only"); style.clean(ax); ax.legend(frameon=False, loc="upper left")
plt.subplots_adjust(top=0.82)
fig.savefig(os.path.join(OUT, "power_vs_efficiency.png"), dpi=200, bbox_inches="tight", facecolor="white"); plt.close(fig)
# efficiency, power and head: K = 2 against the normal transformer with the nameplate only (05 ch 15, 06, 07)
head = {"0 points": (1.40, 1.38), "1 random point": (1.40, 1.16), "2 random points": (1.40, 1.07)}
fig, ax = plt.subplots(figsize=(11, 4.8))
style.header(fig, "Efficiency, power and head: the gain from measured points")
x = range(3); w = 0.26
for dx, (name, d, col) in zip([-w, 0, w], [("efficiency", eff, style.BOX), ("power", pow_, style.ACCENT), ("head", head, style.INK2)]):
    v = [100 * (b - k) / b for b, k in d.values()]
    ax.bar([i + dx for i in x], v, w, color=col, edgecolor=style.EDGE, label=name)
    for i, vi in zip(x, v): ax.text(i + dx, max(vi, 0) + 1.2, f"{vi:.0f}%", ha="center", fontsize=11, weight="bold", color=style.INK)
ax.set_xticks(list(x)); ax.set_xticklabels(list(eff)); ax.set_ylim(0, 70)
ax.set_ylabel("% lower error than nameplate only"); style.clean(ax); ax.legend(frameon=False, loc="upper left")
plt.subplots_adjust(top=0.82)
fig.savefig(os.path.join(OUT, "three_curves.png"), dpi=200, bbox_inches="tight", facecolor="white"); plt.close(fig)
print("written:", sorted(os.listdir(OUT)))
