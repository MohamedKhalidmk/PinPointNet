"""LUPINet chart style for notebooks and scripts (design/THEME.md, matched to the data cleaning diagram)."""
import matplotlib.pyplot as plt

BG, BOX, EDGE = "#FFFFFF", "#E8ECEE", "#4A4A4A"
INK, INK2, INK3 = "#1A1A1A", "#5B5B5B", "#8A8A8A"
ACCENT = "#C0143C"            # crimson: the title rule and the one thing to look at
GREYS = ["#1A1A1A", "#4A4A4A", "#6E6E6E", "#8A8A8A", "#A9AEB1", "#C4CACE"]

plt.rcParams.update({"font.family": "DejaVu Sans", "figure.facecolor": BG, "axes.facecolor": BG,
                     "axes.edgecolor": EDGE, "axes.labelcolor": INK2, "xtick.color": INK3, "ytick.color": INK3,
                     "axes.titlecolor": INK2, "axes.titlesize": 11, "axes.titlelocation": "left"})


def header(fig, title, y=0.95, rule=0.915):
    fig.text(0.03, y, title, fontsize=16, weight="bold", color=INK)
    fig.add_artist(plt.Line2D([0.03, 0.97], [rule, rule], color=ACCENT, lw=3, transform=fig.transFigure))


def clean(ax, grid_axis="y"):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(EDGE)
    ax.tick_params(length=0, labelsize=9)
    if grid_axis:
        ax.grid(axis=grid_axis, color=BOX, lw=0.8, zorder=0)
    ax.set_axisbelow(True)


def footnote(fig, text):
    fig.text(0.03, 0.02, text, fontsize=9, color=INK2)
