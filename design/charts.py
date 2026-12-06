"""LUPINet chart style, matched to the data cleaning diagram.
Example: curves kept per Xylem series after deduplication (family build, 6 Dec 2026)."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

D = os.path.dirname(os.path.abspath(__file__))
plt.rcParams.update({"font.family": "DejaVu Sans"})

# ---- THEME (from the diagram) ----
BG, BOX, EDGE = "#FFFFFF", "#E8ECEE", "#4A4A4A"
INK, INK2, INK3 = "#1A1A1A", "#5B5B5B", "#8A8A8A"
ACCENT = "#C0143C"   # crimson: title rule and the one thing to look at
# Boxes and bars: light grey fill, dark grey edge. Crimson only for emphasis.


def header(fig, title):
    fig.text(0.03, 0.93, title, fontsize=17, weight="bold", color=INK)
    fig.add_artist(plt.Line2D([0.03, 0.97], [0.895, 0.895], color=ACCENT, lw=3, transform=fig.transFigure))


rows = [("Lowara e-XC", 1050), ("Lowara e-NSC", 254), ("Goulds 1710", 200),
        ("B&G HSC3", 169), ("Lowara e-LNE", 102), ("Lowara e-SH", 89)][::-1]

fig, ax = plt.subplots(figsize=(9, 4.8), dpi=200)
fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
for i, (lab, n) in enumerate(rows):
    ax.barh(i, n, height=0.56, color=BOX, edgecolor=EDGE, lw=1.4, zorder=3)
    ax.text(n + 15, i, f"{n}", va="center", fontsize=10, weight="bold", color=INK)
ax.set_yticks(range(len(rows)))
ax.set_yticklabels([r[0] for r in rows], fontsize=10.5, color=INK)
ax.set_xlim(0, 1200)
for s in ax.spines.values():
    s.set_visible(False)
ax.tick_params(axis="x", colors=INK3, labelsize=9, length=0); ax.tick_params(axis="y", length=0, pad=8)
header(fig, "Curves per series after deduplication")
fig.text(0.03, 0.04, "1,864 curves from 258 unique pump designs. Each design kept once.", fontsize=9, color=INK2)
plt.subplots_adjust(left=0.2, right=0.96, top=0.82, bottom=0.14)
plt.savefig(os.path.join(D, "..", "assets", "example_chart.png"), facecolor=BG)
print("ok")
