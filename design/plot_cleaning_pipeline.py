"""Data-cleaning pipeline diagram for the Xylem family dataset (style of the AuditMind dataset figures).

Counts are computed from data/processed/family_pumps.csv and family_designs.csv.
Output: reports/figures/data_cleaning_pipeline.png and .svg
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
P = pd.read_csv(ROOT / "data/processed/family_pumps.csv")
D = pd.read_csv(ROOT / "data/processed/family_designs.csv")
NAMES = {"1710": "Goulds 1710 (end suction)", "eXC": "Lowara e-XC (double-suction split case)",
         "eNSC": "Lowara e-NSC (end suction)", "eSH": "Lowara e-SH (end suction, stainless)",
         "eLNE": "Lowara e-LNE (in-line, 50 + 60 Hz)", "HSC3": "B&G HSC3 / HSC-S (double-suction split case)"}
ORDER = ["1710", "eXC", "eNSC", "eSH", "eLNE", "HSC3"]

FILL, EDGE, INK, RED = "#e8ecee", "#4a4a4a", "#1a1a1a", "#c0143c"
W, H = 20.0, 0.0  # figure units: 1 unit = 100 px


def counts(df):
    return [(int((df.family_series == s).sum()), NAMES[s]) for s in ORDER if (df.family_series == s).sum()]


ext = P
qc_drop = P[P.drop_reason.fillna("").str.contains("printed label|contour")]
after_qc = P[~P.index.isin(qc_drop.index)]
dup = after_qc[after_qc.drop_reason.fillna("").str.startswith("duplicate")]
other = after_qc[after_qc.drop_reason.notna() & ~after_qc.index.isin(dup.index)]
kept = P[P.kept]
assert len(kept) == len(after_qc) - len(dup) - len(other)
nd_drop = int((~D.kept).sum())
k_noxc = kept[kept.family_series != "eXC"]

steps = [
    dict(n=len(ext), title="Curves extracted (pump size x speed x impeller trim)", sub=counts(ext)),
    dict(n=len(after_qc), title="Passed efficiency check", sub=[
        (int(after_qc.eta_source.fillna("").str.startswith("printed").sum()), "level from printed best-efficiency value"),
        (int((after_qc.eta_source == "H/P scaled by chart's printed/H-P ratio").sum()), "1710 trims, chart printed/H-P ratio"),
        (int((after_qc.series == "HSC3").sum()), "HSC3, H/P checked against efficiency contours"),
        (int((after_qc.eta_source == "H/P (no printed value)").sum()), "no printed value, H/P level")]),
    dict(n=len(kept), title=f"Deduplicated: {kept.design_group.nunique()} unique pump designs", sub=counts(kept)),
]
drops = [
    dict(n=4, title="Charts skipped (no power curve per trim)", sub=[(None, "HSC3 4x6x10A, 4x6x12A, 4x6x14A, 6x8x10A")], at=0, before=True),
    dict(n=len(qc_drop), title="Dropped (H/P peak > 3 pts from printed value)", sub=counts(qc_drop), at=0),
    dict(n=len(dup) + len(other), title=f"Dropped (duplicate designs: {nd_drop} designs)", sub=counts(pd.concat([dup, other])), at=1),
]

LH, SUBH, PAD = 0.62, 0.42, 0.35
LEFT_X, LEFT_W, RIGHT_X, RIGHT_W, GAP = 0.18, 9.0, 10.6, 8.7, 1.0


def box_h(item):
    return PAD + 0.25 + SUBH * len(item["sub"]) + 0.35


ys, y = [], 1.55
for i, s in enumerate(steps):
    ys.append(y)
    y += box_h(s) + (GAP + max(box_h(d) for d in drops if d["at"] == i) if i < len(steps) - 1 else 0)
total_h = y + 1.0
fig = plt.figure(figsize=(W, total_h), dpi=100)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(total_h, 0); ax.axis("off")
ax.text(0.18, 0.42, "Xylem Family Dataset", fontsize=26, fontweight="bold", color=INK, va="center")
ax.plot([0.18, 19.2], [0.78, 0.78], color=RED, lw=4)
ax.plot([0.18, 19.2], [1.05, 1.05], color=INK, lw=1.5)


def draw(x, y0, w, item, unit=""):
    h = box_h(item)
    ax.add_patch(Rectangle((x, y0), w, h, facecolor=FILL, edgecolor=EDGE, lw=2))
    ty = y0 + PAD + 0.12
    ax.text(x + 0.27, ty, f"{item['n']}", fontsize=19, fontweight="bold", color=INK, va="center")
    ax.text(x + 1.05 + (0.2 if item["n"] >= 1000 else 0), ty, (unit + " " if unit else "") + item["title"], fontsize=19, color=INK, va="center")
    for k, (n, lab) in enumerate(item["sub"]):
        yy = ty + 0.5 + SUBH * k
        if n is not None:
            ax.text(x + 1.05, yy, f"{n}", fontsize=15, fontweight="bold", color=INK, va="center", ha="right")
        ax.text(x + 1.25, yy, lab, fontsize=15, color=INK, va="center")
    return h


heights = [draw(LEFT_X, ys[i], LEFT_W, s) for i, s in enumerate(steps)]
cx = LEFT_X + LEFT_W / 2
for i in range(len(steps) - 1):
    y_top, y_bot = ys[i] + heights[i], ys[i + 1]
    ax.annotate("", xy=(cx, y_bot), xytext=(cx, y_top), arrowprops=dict(arrowstyle="-|>", color=EDGE, lw=2, mutation_scale=18))
    side = [d for d in drops if d["at"] == i]
    yd = y_top + 0.25
    for d in side:
        h = draw(RIGHT_X, yd, RIGHT_W, d, d.get("unit", ""))
        ym = yd + PAD + 0.12
        ax.annotate("", xy=(RIGHT_X, ym), xytext=(cx, ym), arrowprops=dict(arrowstyle="-|>", color=EDGE, lw=2, mutation_scale=18))
        yd += h + 0.25

note = (f"Without e-XC: {len(k_noxc)} curves, {k_noxc.design_group.nunique()} designs. "
        f"Splits hold out whole designs (all speeds and trims together).")
ax.text(LEFT_X, ys[-1] + heights[-1] + 0.3, note, fontsize=14, color=INK, va="top")
out = ROOT / "reports/figures"
out.mkdir(parents=True, exist_ok=True)
fig.savefig(out / "data_cleaning_pipeline.png", facecolor="white")
fig.savefig(out / "data_cleaning_pipeline.svg", facecolor="white")
print("wrote", out / "data_cleaning_pipeline.png")
