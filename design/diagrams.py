"""Simple model diagrams in the LUPINet style: white, grey boxes, one crimson accent."""
import io, base64, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import style

BOX, EDGE, INK, INK2, ACC = style.BOX, style.EDGE, style.INK, style.INK2, style.ACCENT


def box(ax, x, y, w, h, title, sub=None, accent=False, dashed=False):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=ACC if accent else BOX, ec=EDGE, lw=1.3, ls="--" if dashed else "-"))
    c = "white" if accent else INK
    if sub:
        k = sub.count("\n")
        ax.text(x, y + 0.13 + 0.1 * k, title, ha="center", va="center", fontsize=11, weight="bold", color=c)
        ax.text(x, y - 0.17 + 0.02 * k, sub, ha="center", va="center", fontsize=9, color="white" if accent else INK2)
    else:
        ax.text(x, y, title, ha="center", va="center", fontsize=11, weight="bold", color=c)


def arrow(ax, a, b, dashed=False, label=None, color=EDGE):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color=color, lw=1.4, ls="--" if dashed else "-"))
    if label:
        ax.text((a[0] + b[0]) / 2 - 0.3, (a[1] + b[1]) / 2 - 0.05, label, ha="right", fontsize=9, color=INK2)


def canvas(w, h, title):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w); ax.set_ylim(0, h); ax.axis("off")
    fig.text(0.02, 0.95, title, fontsize=15, weight="bold", color=INK, va="top")
    fig.add_artist(plt.Line2D([0.02, 0.98], [0.86, 0.86], color=ACC, lw=3, transform=fig.transFigure))
    return fig, ax


def png(fig):
    b = io.BytesIO(); fig.savefig(b, format="png", dpi=110, bbox_inches="tight", facecolor="white"); plt.close(fig)
    return base64.b64encode(b.getvalue()).decode()


def chain(title, items, accent_last=True):
    """items: list of (title, sub). Boxes left to right with arrows."""
    n = len(items); w = 2.9 * n + 0.6
    fig, ax = canvas(w, 2.6, title)
    xs = [1.7 + 2.9 * i for i in range(n)]
    for i, (t, s) in enumerate(items):
        box(ax, xs[i], 1.0, 2.45, 0.9, t, s, accent=(accent_last and i == n - 1))
        if i:
            arrow(ax, (xs[i - 1] + 1.25, 1.0), (xs[i] - 1.25, 1.0))
    return png(fig)


def split():
    fig, ax = canvas(13, 3.6, "How the pumps are split")
    box(ax, 1.8, 1.5, 2.6, 1.0, "258 designs", "1,863 curves, 6 series")
    box(ax, 5.6, 2.3, 2.8, 0.9, "51 test designs", "never trained on")
    box(ax, 5.6, 0.8, 2.8, 0.9, "207 designs", "for training and validation")
    box(ax, 9.9, 0.8, 4.2, 0.9, "5 groups of whole designs", "train on 4, validate on 1, rotate", accent=True)
    arrow(ax, (3.1, 1.6), (4.2, 2.2)); arrow(ax, (3.1, 1.4), (4.2, 0.9)); arrow(ax, (7.0, 0.8), (7.8, 0.8))
    return png(fig)


def mlp(size, title):
    return chain(title, [("Nameplate", "flow, head, speed,\nmotor power, shut-off"), (f"Layer of {size}", "neurons"),
                         (f"Layer of {size}", "neurons"), ("Efficiency curve", "15 flow points")])


def teacher():
    fig, ax = canvas(13, 4.2, "Teacher and student")
    box(ax, 2.0, 2.4, 3.2, 0.9, "Nameplate + extra", "head curve, impeller diameter")
    box(ax, 6.2, 2.4, 2.4, 0.9, "Teacher network", "16 × 16")
    box(ax, 10.6, 2.4, 2.6, 0.9, "Efficiency curve", "used only in training")
    box(ax, 2.0, 0.8, 3.2, 0.9, "Nameplate only")
    box(ax, 6.2, 0.8, 2.4, 0.9, "Student network", "16 × 16")
    box(ax, 10.6, 0.8, 2.6, 0.9, "Efficiency curve", "what the user gets", accent=True)
    arrow(ax, (3.65, 2.4), (4.95, 2.4)); arrow(ax, (7.45, 2.4), (9.25, 2.4))
    arrow(ax, (3.65, 0.8), (4.95, 0.8)); arrow(ax, (7.45, 0.8), (9.25, 0.8))
    arrow(ax, (10.6, 1.9), (7.0, 1.3), dashed=True, label="student copies the teacher")
    return png(fig)


def three_nets(kind="network", title="Three networks chained", sizes=("16 × 16", "128 × 128")):
    fig, ax = canvas(14, 4.4, title)
    box(ax, 1.8, 1.7, 2.6, 0.9, "Nameplate")
    box(ax, 5.4, 2.9, 2.6, 0.9, f"Head {kind}", f"{sizes[0]} → head curve")
    box(ax, 5.4, 0.5, 2.6, 0.9, f"Power {kind}", f"{sizes[1]} → power curve")
    box(ax, 9.3, 1.7, 2.8, 0.9, "Network 3" if kind == "network" or kind == "net" else "Third transformer", "nameplate + head + power")
    box(ax, 12.6, 1.7, 2.2, 0.9, "Efficiency curve", accent=True)
    arrow(ax, (3.15, 1.9), (4.05, 2.8)); arrow(ax, (3.15, 1.5), (4.05, 0.6))
    arrow(ax, (6.75, 2.8), (7.85, 1.9)); arrow(ax, (6.75, 0.6), (7.85, 1.5)); arrow(ax, (3.15, 1.7), (7.85, 1.7))
    arrow(ax, (10.75, 1.7), (11.45, 1.7))
    return png(fig)


def peak_first(curve="Curve network", sub="16 × 16", title="Peak first, then the curve"):
    return chain(title, [("Nameplate", None), ("Peak model", "squared linear"),
                                                ("Nameplate + peak", None), (curve, sub),
                                                ("Efficiency curve", "15 flow points")])


def transformer():
    fig, ax = canvas(14, 4.6, "Transformer with measured points")
    box(ax, 1.9, 3.1, 2.8, 0.8, "Nameplate token")
    for i, (lab, sub) in enumerate([("Point token 1", "value + shown?"), ("Point token 2", "value + shown?"), ("…  15 point tokens", "one per flow point")]):
        box(ax, 1.9, 2.0 - i * 0.95, 2.8, 0.8, lab, sub)
    box(ax, 6.6, 1.6, 3.2, 1.4, "2 attention layers", "every token looks at every other\n2 heads, width 32")
    box(ax, 11.4, 1.6, 3.0, 0.9, "Efficiency curve", "all 15 flow points", accent=True)
    for yy in (3.1, 2.0, 1.05, 0.1):
        arrow(ax, (3.35, yy), (4.95, 1.6 + (yy - 1.6) * 0.3))
    arrow(ax, (8.25, 1.6), (9.85, 1.6))
    ax.text(1.9, -0.55, "a point not measured is hidden: value 0, shown = no", ha="center", fontsize=9, color=INK2)
    ax.set_ylim(-0.8, 4.6)
    return png(fig)


def tf_teacher(extra="Nameplate + 3 true points", student="Nameplate + 0 or 1 point", ssub="1 point: near rated flow, noisy", title="Transformer teacher and student", kind="transformer"):
    fig, ax = canvas(13, 4.2, title)
    box(ax, 2.2, 2.4, 3.6, 0.9, extra)
    box(ax, 6.6, 2.4, 2.6, 0.9, f"Teacher {kind}")
    box(ax, 10.6, 2.4, 2.6, 0.9, "Efficiency curve", "used only in training")
    box(ax, 2.2, 0.8, 3.6, 0.9, student, ssub)
    box(ax, 6.6, 0.8, 2.6, 0.9, f"Student {kind}")
    box(ax, 10.6, 0.8, 2.6, 0.9, "Efficiency curve", "what the user gets", accent=True)
    arrow(ax, (4.05, 2.4), (5.25, 2.4)); arrow(ax, (7.95, 2.4), (9.25, 2.4))
    arrow(ax, (4.05, 0.8), (5.25, 0.8)); arrow(ax, (7.95, 0.8), (9.25, 0.8))
    arrow(ax, (10.6, 1.9), (7.3, 1.3), dashed=True, label="student copies the teacher")
    return png(fig)


def height_shape():
    import numpy as np
    q = np.linspace(0.4, 1.1, 50); real = 80 - 60 * (q - 0.95) ** 2
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(q, real, color=INK, lw=2.5, label="real curve")
    ax.plot(q, real - 2.5, color=ACC, lw=2.5, ls="--", label="predicted: right shape, 2.5 points too low")
    ax.annotate("", xy=(0.95, 77.5), xytext=(0.95, 80), arrowprops=dict(arrowstyle="<->", color=INK2))
    ax.text(0.965, 78.5, "height error", fontsize=10, color=INK2)
    ax.set_xlabel("flow / rated flow"); ax.set_ylabel("efficiency (%)"); style.clean(ax); ax.legend(frameon=False, loc="lower center")
    fig.text(0.02, 1.0, "What goes wrong: the height, not the shape (illustration)", fontsize=15, weight="bold", color=INK, va="bottom")
    return png(fig)


def tf_teacher_peak():
    return tf_teacher("Nameplate + real peak", "Nameplate only", None, "Teacher that knows the peak", kind="network")


def hidden_train():
    fig, ax = canvas(14, 4.4, "Training with hidden points")
    ax.text(0.3, 3.35, "Training: every pump, every epoch", fontsize=11, weight="bold", color=INK)
    box(ax, 2.3, 2.5, 3.6, 0.9, "Nameplate + 0 … K true points", "picked at random, new each epoch")
    box(ax, 6.9, 2.5, 2.6, 0.9, "Transformer")
    box(ax, 11.2, 2.5, 3.6, 0.9, "All 15 flow points", "checked against the real curve")
    arrow(ax, (4.15, 2.5), (5.55, 2.5)); arrow(ax, (8.25, 2.5), (9.35, 2.5))
    ax.text(0.3, 1.35, "Test: the same model", fontsize=11, weight="bold", color=INK)
    box(ax, 2.3, 0.5, 3.6, 0.9, "Nameplate + 0, 1 or 2 points", "measured, noise 1.5")
    box(ax, 6.9, 0.5, 2.6, 0.9, "Transformer")
    box(ax, 11.2, 0.5, 3.6, 0.9, "Efficiency curve", "scored on the hidden points only", accent=True)
    arrow(ax, (4.15, 0.5), (5.55, 0.5)); arrow(ax, (8.25, 0.5), (9.35, 0.5))
    ax.text(7, -0.45, "K = 0: the normal transformer, never sees a point.   K = 1, 2, 3: hidden-point training",
            ha="center", fontsize=9, color=INK2)
    ax.set_ylim(-0.7, 4.4)
    return png(fig)


def roadmap():
    """The order things were tried, one box per chapter, with its result."""
    steps = [
        ("1. Data", "1,864 curves, 258 designs"),
        ("2. Physics formulas", "best 4.25 (EU, fitted C)"),
        ("3. Simple models", "squared linear 3.24; trees ≈ 3.8"),
        ("4. Student net 64×64", "3.05, then overfits"),
        ("5. Head-curve teacher", "teacher 2.77, student 2.99"),
        ("6. Head and power", "as targets: no gain, ~3.0"),
        ("7. Three chained nets", "3.27, worse than 3.20"),
        ("8. Diagnosis", "shape 1.5 solved, height off 2.5"),
        ("9. Peak teacher", "teacher 1.52, student 2.95"),
        ("10. Predict the peak", "peak 2.42, curve 2.98"),
        ("11. Peak, all 5 groups", "plain 3.23, best 3.06"),
        ("12. Measured points", "1 point 1.81, 2 points 1.45"),
        ("13. As transformers", "all ≈ 3.3; teachers don't transfer"),
        ("14. Where we stand", "nameplate ≈ 3; one point → 2.0"),
        ("15. Hidden-point training", "0 → 3.27, 1 → 1.81, 2 → 1.47"),
    ]
    cols, bw, bh, gx, gy = 3, 3.9, 0.95, 4.5, 1.45
    rows = (len(steps) + cols - 1) // cols
    W, H = cols * gx + 0.4, rows * gy + 1.0
    fig, ax = canvas(W, H, "Roadmap: what we tried, in order")
    pos = []
    for i, (t, s) in enumerate(steps):
        r, c = divmod(i, cols)
        if r % 2: c = cols - 1 - c                     # snake, so each step sits next to the one before
        x, y = 0.2 + gx / 2 + c * gx, H - 1.25 - r * gy
        pos.append((x, y))
        box(ax, x, y, bw, bh, t, s, accent=t.startswith(("12.", "15.")))
    for (x0, y0), (x1, y1) in zip(pos, pos[1:]):
        if abs(y0 - y1) < 1e-6:
            d = 1 if x1 > x0 else -1
            arrow(ax, (x0 + d * bw / 2, y0), (x1 - d * bw / 2, y1))
        else:
            arrow(ax, (x0, y0 - bh / 2), (x1, y1 + bh / 2))
    ax.text(0.25, 0.2, "Each score is the result line of that chapter. Error in efficiency points; noise floor 1.5. Crimson: a measured point is used.",
            fontsize=9, color=INK2)
    return png(fig)


ALL = {"split": split, "mlp64": lambda: mlp(64, "Student network"), "teacher": teacher,
       "three": three_nets, "peak": peak_first, "transformer": transformer, "tfteach": tf_teacher,
       "height": height_shape, "peakteach": lambda: tf_teacher_peak(),
       "tfthree": lambda: three_nets("transformer", "Three transformers chained", ("nameplate", "nameplate")),
       "tfpeak": lambda: peak_first("Curve transformer", "peak as a token", "Peak first, then a transformer"),
       "tfpeakteach": lambda: tf_teacher("Nameplate + real peak", "Nameplate only", None, "Transformer teacher that knows the peak"),
       "hidden": hidden_train,
       "roadmap": roadmap,
       "headc": lambda: chain("Same study, only the target changes", [("Nameplate", "the same 5 values"), ("+ 0 … K head points", "hidden-point training"), ("Same transformer", "same split, same settings"), ("Head curve", "% of rated head, 15 points")]),
       "power": lambda: chain("Same study, only the target changes", [("Nameplate", "the same 5 values"), ("+ 0 … K power points", "hidden-point training"), ("Same transformer", "same split, same settings"), ("Power curve", "% of motor rating, 15 points")]),
       "peaktests": lambda: chain("The peak tests, on all 5 groups", [("Nameplate", "± plate values"), ("Peak model", "linear, net, physics, GP"), ("Curve model", "linear or 16 × 16 net"), ("Efficiency curve", "15 flow points")]),
       "plateleak": lambda: chain("Why the plate values give the answer away", [("Brochure ηp", "printed hydraulic efficiency"), ("Our label curve", "scaled so its peak = ηp"), ("ηp as an input", "the student gets its peak")]),
       "tfplain": lambda: chain("Transformer, nameplate only", [("Nameplate token", None), ("15 empty point tokens", "nothing shown"), ("2 attention layers", "2 heads, width 32"), ("Efficiency curve", "15 flow points")])}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."      # folder for diag_<name>.png
    for k, f in ALL.items():
        open(os.path.join(out, f"diag_{k}.png"), "wb").write(base64.b64decode(f()))
    print("ok")
