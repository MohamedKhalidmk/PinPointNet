"""Shut-off head (head at zero flow) for every kept curve, read from the head curve itself.

Most charts draw each head curve down to Q = 0, the low-flow part dashed. The main extractor keeps the dashed part
for 1710, e-XC and HSC3, but often misses it on e-SH, e-NSC and e-LNE pages. This script traces it:
from the left end of the extracted head curve, step left through the page's drawn paths in 3 pt windows, following
points within 2.5 pt of the current height (dash gaps up to 9 pt are bridged), until the panel's Q = 0 edge.
Each step predicts the height from the recent slope and keeps the nearest point cluster.
Shut-off head = H at the traced left end, converted with the chart's own axis fit.

Sources per curve (column H_shutoff_source in data/processed/family_pumps.csv):
  "curve"  the extracted curve already reaches Q <= 2 % of its maximum flow (value interpolated to Q = 0)
  "traced" read by the trace above
  "traced (wide)" read by the same trace with a wider tolerance (3.5 pt) and dash gap (12 pt), used only when the
           default trace fails; validated separately
  missing  could not be traced (reported; none expected)
Validation: on curves whose extracted curve already reaches Q = 0, the trace is run from the point where the curve
crosses 40 % of its maximum flow, and compared with the known value (results/qc printout and data/qc/shutoff_check.csv).
Run: .venv/bin/python -I src/extract/read_shutoff.py
"""
import os
import sys

import numpy as np
import pandas as pd
import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "src/extract"))
import extract_lowara as E  # noqa: E402

KEY = ["series", "page", "title", "curve_label"]


def trace(Ppts, x_start, y_start, x_edge, win=3.0, tol=2.5, max_gap=9.0):
    """Follow drawn points leftwards from (x_start, y_start) to x_edge. Returns the y at the edge, or None.
    Each step predicts the height from the recent slope and takes the point cluster nearest that prediction, so lines
    that touch the curve (iso-efficiency contours) are not followed."""
    x, y, gap, slope = x_start, y_start, 0.0, 0.0
    hist = [(x, y)]
    while x > x_edge + 0.5:
        pred = y - slope * win
        sel = (Ppts[:, 0] < x) & (Ppts[:, 0] >= x - win) & (np.abs(Ppts[:, 1] - pred) <= tol + 0.5 * gap)
        if sel.any():
            ys = Ppts[sel, 1]
            near = ys[np.abs(ys - ys[np.argmin(np.abs(ys - pred))]) <= 1.5]
            y = float(np.median(near)); gap = 0.0
            hist.append((x - win / 2, y))
            if len(hist) >= 3:
                (xa, ya), (xb, yb) = hist[-3], hist[-1]
                slope = (ya - yb) / (xa - xb) if xa != xb else 0.0
                slope = float(np.clip(slope, -1.5, 1.5))
        else:
            gap += win
            if gap > max_gap:
                return None
            y = pred
        x -= win
    return y


def page_points(drs, box):
    pts = []
    for o in E.curve_objects(drs, box):
        pts.append(o["pts"])
    return np.vstack(pts) if pts else np.zeros((0, 2))


def main():
    P = pd.read_csv(os.path.join(ROOT, "data/processed/family_pumps.csv"))
    L = pd.concat([pd.read_csv(os.path.join(ROOT, "data/interim/lowara_points.csv"),
                               usecols=["series", "page", "title", "panel", "label", "Q_m3h", "value", "x", "y"]),
                   pd.read_csv(os.path.join(ROOT, "data/interim/hsc3_points.csv"),
                               usecols=["series", "page", "title", "panel", "label", "Q_m3h", "value", "x", "y"])])
    H = L[L.panel == "H"].rename(columns={"label": "curve_label"})
    groups = {k: g.sort_values("x") for k, g in H.groupby(KEY)}
    docs, cache = {}, {}
    out, check = [], []
    for i, p in P.iterrows():
        if p.series == "1710":                       # 1710 curves are extracted to Q = 0 (pumps.csv)
            out.append((i, p.H_shutoff_m, "curve" if pd.notna(p.H_shutoff_m) else None)); continue
        g = groups.get(tuple(p[k] for k in KEY))
        if g is None or g.empty:
            out.append((i, np.nan, None)); continue
        q, h = g.Q_m3h.to_numpy(), g.value.to_numpy()
        o = np.argsort(q); q, h = q[o], h[o]
        reaches = q.min() <= 0.02 * q.max()
        # axis map for this chart, from the extracted points (value = a*y + b, Q = c*x + d)
        A = np.polyfit(g.y, g.value, 1); B = np.polyfit(g.x, g.Q_m3h, 1)
        x_edge = (0.0 - B[1]) / B[0]
        ck = (p.series, int(p.page), p.title)
        if ck not in cache:
            if p.series not in docs:
                pdf = os.path.join(ROOT, "data/raw/xylem_bg/bx-560g.pdf") if p.series == "HSC3" else str(E.RAW / E.SERIES[p.series])
                docs[p.series] = pymupdf.open(pdf)
            page = docs[p.series][int(p.page) - 1]
            allH = H[(H.series == p.series) & (H.page == p.page) & (H.title == p.title)]   # every head curve of the chart
            box = (x_edge - 5, allH.y.min() - 40, allH.x.max() + 5, allH.y.max() + 40)
            cache[ck] = page_points(page.get_drawings(), box)
        pts = cache[ck]
        if reaches:
            h0 = float(np.interp(0.0, q, h)) if q.min() > 0 else float(h[np.argmin(np.abs(q))])
            out.append((i, h0, "curve"))
            # validation: start the trace from 40 % of the maximum flow
            xs = float(np.interp(0.4 * q.max(), g.Q_m3h.to_numpy()[np.argsort(g.Q_m3h.to_numpy())], g.x.to_numpy()[np.argsort(g.Q_m3h.to_numpy())]))
            ys = float(np.interp(xs, g.x, g.y))
            for mode, kw in (("default", {}), ("wide", dict(tol=3.5, max_gap=12.0))):
                yt = trace(pts, xs, ys, x_edge, **kw)
                if yt is not None:
                    check.append(dict(series=p.series, page=p.page, title=p.title, curve_label=p.curve_label, mode=mode,
                                      known=h0, traced=A[0] * yt + A[1]))
            continue
        x0, y0 = float(g.x.iloc[0]), float(g.y.iloc[0])
        yt, src = trace(pts, x0, y0, x_edge), "traced"
        if yt is None:                                       # fallback: wider tolerance and dash gap (validated separately)
            yt, src = trace(pts, x0, y0, x_edge, tol=3.5, max_gap=12.0), "traced (wide)"
        out.append((i, A[0] * yt + A[1] if yt is not None else np.nan, src if yt is not None else None))
    for i, v, src in out:
        P.loc[i, "H_shutoff_m"] = v
        P.loc[i, "H_shutoff_source"] = src
    P.to_csv(os.path.join(ROOT, "data/processed/family_pumps.csv"), index=False)
    C = pd.DataFrame(check)
    C["err_pct"] = 100 * (C.traced - C.known) / C.known
    C.to_csv(os.path.join(ROOT, "data/qc/shutoff_check.csv"), index=False)
    k = P[P.kept]
    print("shut-off head per series (kept curves):")
    print(k.groupby("family_series").agg(curves=("H_shutoff_m", "size"), have=("H_shutoff_m", lambda s: int(s.notna().sum())),
                                         traced=("H_shutoff_source", lambda s: int((s == "traced").sum()))).to_string())
    print(f"\nvalidation (trace from 40 % Qmax vs known zero-flow head), {len(C)} curves:")
    print(C.groupby(["mode", "series"]).err_pct.describe(percentiles=[.5, .9]).round(2).to_string())
    for mode, c in C.groupby("mode"):
        print("{}: abs error (percent) median {:.2f}, 95th pct {:.2f}, max {:.2f}".format(mode, c.err_pct.abs().median(), c.err_pct.abs().quantile(.95), c.err_pct.abs().max()))


if __name__ == "__main__":
    main()
