"""Overlay extracted curves on the rendered brochure page (visual QA) and plot derived eta(Q).

Usage: .venv/bin/python -I design/plot_overlay_1710.py 54 30 49
Writes reports/figures/overlay_page<N>.png
"""

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data/raw/xylem_1710/1710-series-50-hz-technical-brochure.pdf"
pts = pd.read_csv(ROOT / "data/interim/xylem_1710_vector_points.csv")
meta = {p["page"]: p for p in json.load(open(ROOT / "data/interim/xylem_1710_pages.json"))}
curves = pd.read_csv(ROOT / "data/processed/curves.csv")
pumps = pd.read_csv(ROOT / "data/processed/pumps.csv")
outdir = ROOT / "reports/figures"
outdir.mkdir(parents=True, exist_ok=True)
DPI = 110
# LUPINet theme (design/THEME.md): white, greys, crimson for the one thing to look at
BG, BOX, EDGE = "#FFFFFF", "#E8ECEE", "#4A4A4A"
INK, INK2, INK3, ACCENT = "#1A1A1A", "#5B5B5B", "#8A8A8A", "#C0143C"
plt.rcParams.update({"font.family": "DejaVu Sans"})

for page in [int(a) for a in sys.argv[1:]] or [10, 35, 54]:
    doc = pymupdf.open(PDF)
    pix = doc[page - 1].get_pixmap(dpi=DPI)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
    s = DPI / 72.0
    m = meta[page]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 10), gridspec_kw=dict(width_ratios=[1.15, 1]))
    fig.patch.set_facecolor(BG)
    fig.text(0.02, 0.955, f"1710 {m['size']}, {m['rpm']} rpm: extraction check (page {page})", fontsize=17, weight="bold", color=INK)
    fig.add_artist(plt.Line2D([0.02, 0.98], [0.935, 0.935], color=ACCENT, lw=3, transform=fig.transFigure))
    a1.imshow(img, alpha=0.55)
    for q, ax_ in m["axes"].items():
        sub = pts[(pts.page == page) & (pts.quantity == q)]
        for D, g in sub.groupby("D_mm"):
            g = g.sort_values("Q_m3h")
            x = (g.Q_m3h - ax_["x"]["b"]) / ax_["x"]["a"] * s
            y = (g.value - ax_["y"]["b"]) / ax_["y"]["a"] * s
            a1.plot(x, y, color=ACCENT, lw=1.0)
    a1.set_title("Extracted curves (crimson) over the brochure page", fontsize=11, color=INK2, loc="left")
    a1.axis("off")
    c = curves[(curves.source_page == page)]
    Ds = sorted(c.D_mm.unique())
    greys = [INK3, "#767676", INK2, "#3A3A3A", INK][-len(Ds):] if len(Ds) <= 5 else [INK2] * len(Ds)
    for (D, g), col in zip(c.groupby("D_mm"), greys):
        a2.plot(g.Q_m3h, g.eta_pct, color=col, lw=1.6, marker="o", ms=3)
        last = g.dropna(subset=["Q_m3h"]).iloc[-1]
        a2.text(last.Q_m3h, last.eta_pct, f"  {D} mm", fontsize=9, color=col, va="center")
    pb = pumps[(pumps.source_page == page) & pumps.is_full_diameter]
    if len(pb) and not np.isnan(pb.bep_label_printed.iloc[0]):
        v = pb.bep_label_printed.iloc[0]
        a2.axhline(v, ls="--", color=ACCENT, lw=1.2)
        a2.text(a2.get_xlim()[0], v + 0.6, f" printed best efficiency {v:.1f} %", color=ACCENT, fontsize=9)
    a2.set_xlabel("Flow Q [m³/h]", color=INK2); a2.set_ylabel("Efficiency ρgQH/P [%]", color=INK2)
    a2.set_title("Efficiency per impeller diameter", fontsize=11, color=INK2, loc="left")
    for sp_ in ("top", "right"):
        a2.spines[sp_].set_visible(False)
    for sp_ in ("left", "bottom"):
        a2.spines[sp_].set_color(EDGE)
    a2.tick_params(colors=INK3, labelsize=9)
    a2.grid(color=BOX, lw=0.8)
    fig.subplots_adjust(left=0.02, right=0.97, top=0.9, bottom=0.07, wspace=0.12)
    f = outdir / f"overlay_page{page}.png"
    fig.savefig(f, dpi=90, facecolor=BG)
    plt.close(fig)
    print("written", f.relative_to(ROOT))
