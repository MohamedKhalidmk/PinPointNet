"""Extract per-trim curves from the Bell & Gossett HSC3 / HSC-S 50 Hz curve booklet (BX-560G), metric axes only.

Input : data/raw/xylem_bg/bx-560g.pdf
Output: data/interim/hsc3_points.csv, data/interim/hsc3_charts.json
Each chart: TOTAL HEAD (M) panel with one H(Q) curve per trim ("325mm A"), iso-efficiency contours labelled in %,
and a kW panel with one P(Q) curve per trim (letters A, B, ...). Q is read on the M3/H row.
The older "PERFORMANCE CHARACTERISTIC CHART" pages (iso-kW lines only, no P(Q) per trim) are skipped: they
carry no power curve, so efficiency cannot be computed.

Contour cross-check (per chart): every point of every labelled iso-efficiency contour is compared with the
efficiency field computed from the extracted curves (eta = rho g Q H / P per trim, interpolated linearly in H
between neighbouring trims at the same Q). The chart's error is the median |eta_field - contour level|.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pymupdf
from scipy.optimize import linear_sum_assignment

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_lowara import axes, spans, item_pts, centreline  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PDF = ROOT / "data/raw/xylem_bg/bx-560g.pdf"
RG = 1000 * 9.81


def subpaths(d):
    out, cur = [], []
    for it in d["items"]:
        p = item_pts(it)
        if p is None:
            continue
        if cur and np.hypot(*(p[0] - cur[-1][-1])) > 0.5:
            out.append(np.vstack(cur)); cur = []
        cur.append(p)
    if cur:
        out.append(np.vstack(cur))
    return out


def thin_function(P, width):
    if np.ptp(P[:, 0]) < 0.15 * width:
        return False
    cx, cy, rng = centreline(P, 1.0)
    return np.median(rng) <= 2.5 and np.mean(rng > 5) < 0.1 and np.ptp(cy) / np.ptp(P[:, 0]) <= 1.2


def parse(page, sp, drs, name, rpm, box):
    S = [s for s in sp if box[0] <= s["cx"] <= box[2] and box[1] <= s["cy"] <= box[3]]
    info = dict(series="HSC3", page=page.number + 1, title=name, rpm=rpm, iso_grade=None, warnings=[])
    imp = next((s["t"] for s in S if re.match(r"^P-\d+", s["t"])), None)
    info["impeller_no"] = imp
    ax = axes(S)
    if ax is None or "P" not in ax["panels"]:
        info["warnings"].append("axes not found"); return info, [], []
    # Recalibrate vertical axes on the major grid lines (0.46 pt): the metric tick labels are printed one
    # minor division above the line they label (checked against the iso-efficiency contours, see DATA_CARD).
    major = sorted({round(it[1].y, 2) for d in drs if abs((d.get("width") or 0) - 0.459) < 0.01 for it in d["items"]
                    if it[0] == "l" and abs(it[1].y - it[2].y) < 0.05 and abs(it[1].x - it[2].x) > 50
                    and box[1] <= it[1].y <= box[3]})
    info["axis_shift_pt"] = {}
    for pn_, pa_ in ax["panels"].items():
        step = abs(5 / pa_["a"]) if pa_["a"] else 0  # not used; keep for reference
        ys = [(pa_["vmax"] - pa_["b"]) / pa_["a"], (pa_["vmin"] - pa_["b"]) / pa_["a"]]
        shifts = []
        for yl in ys:
            below = [m for m in major if 0 <= m - yl <= 5]
            if below:
                shifts.append(min(below) - yl)
        if shifts:
            sh = float(np.median(shifts))
            pa_["b"] -= pa_["a"] * sh
            info["axis_shift_pt"][pn_] = sh
    qa, qb, _ = ax["Q"]
    width = ax["x1"] - ax["x0"]
    res, cont = {}, []
    for pn in ("H", "P"):
        pa = ax["panels"][pn]
        y0, y1 = pa["y0"], pa["y1"]
        curves, others = [], []
        for d in drs:
            if d["type"] != "s" or (d.get("width") or 0) < 0.7 or (d.get("dashes") not in (None, "[] 0")):
                continue
            for P in subpaths(d):
                P = P[(P[:, 0] >= ax["x0"] - 1) & (P[:, 0] <= ax["x1"] + 1) & (P[:, 1] >= y0) & (P[:, 1] <= y1)]
                if len(P) < 4:
                    continue
                if np.all(np.ptp(P, axis=0) < 0.3, axis=None) or min(np.ptp(P[:, 0]), np.ptp(P[:, 1])) < 0.3:
                    continue  # straight horizontal / vertical (grid, frame, ticks)
                (curves if thin_function(P, width) else others).append(P)
        cl = [centreline(P, 0.5)[:2] for P in curves]
        if pn == "H":
            labs = [s for s in S if re.fullmatch(r"(\d{3})\s?mm\s+([A-Z])", s["t"]) and y0 <= s["cy"] <= y1]
            labs = list({s["t"]: s for s in labs}.values())   # printed twice
            cost = np.full((len(cl), len(labs)), 1e3)
            for i, (x, y) in enumerate(cl):
                for j, s in enumerate(labs):
                    xr = s["x1"] + 5
                    if x.min() - 30 <= xr:
                        yy = np.interp(min(max(xr, x.min()), x.max()), x, y)
                        cost[i, j] = abs(yy - s["y1"]) + (0 if yy > s["cy"] else 5)
        else:
            labs = [s for s in S if re.fullmatch(r"[A-Z]", s["t"]) and y0 - 5 <= s["cy"] <= y1 + 2 and s["cx"] > ax["x0"] + 20]
            cost = np.array([[np.hypot(s["x0"] - x[-1], s["cy"] - y[-1]) for s in labs] for x, y in cl]) if cl and labs else np.zeros((0, 0))
        out = []
        if pn == "P" and "H" in res and res["H"]:
            # trims never cross: order power curves top-down and give them the head-panel letters by diameter
            hl = sorted(res["H"], key=lambda c: -(c["D"] or 0))
            ref_x = np.median([x[-1] for x, y in cl]) if cl else 0
            def level(c):
                x, y = c
                xx = min(max(ref_x * 0.6, x.min()), x.max())
                return np.interp(xx, x, y)
            order = sorted(range(len(cl)), key=lambda i: level(cl[i]))   # smallest y = highest power first
            if len(order) == len(hl):
                for i, h in zip(order, hl):
                    x, y = cl[i]
                    out.append(dict(letter=h["letter"], D=h["D"], Q=qa * x + qb, V=pa["a"] * y + pa["b"], x=x, y=y))
                res[pn] = out
                continue
            info["warnings"].append(f"P: {len(cl)} curves for {len(hl)} trims; falling back to letter labels")
        if len(cl) and len(labs):
            ri, cj = linear_sum_assignment(cost)
            for i, j in zip(ri, cj):
                if cost[i, j] > (12 if pn == "H" else 40):
                    continue
                m = re.fullmatch(r"(\d{3})\s?mm\s+([A-Z])", labs[j]["t"])
                letter = m.group(2) if m else labs[j]["t"]
                x, y = cl[i]
                out.append(dict(letter=letter, D=int(m.group(1)) if m else None, Q=qa * x + qb, V=pa["a"] * y + pa["b"], x=x, y=y))
        if len(out) != len(labs):
            info["warnings"].append(f"{pn}: {len(out)} matched of {len(labs)} labels, {len(cl)} curves")
        res[pn] = out
        if pn == "H":
            lev = [s for s in S if re.fullmatch(r"\d{2}", s["t"]) and y0 <= s["cy"] <= y1 and s["cx"] > ax["x0"] + 10]
            for P in others:
                if np.ptp(P[:, 1]) < 5:
                    continue
                ends = [P[0], P[-1], P[np.argmin(P[:, 1])]]
                best = min(((np.hypot(e[0] - s["cx"], e[1] - s["cy"]), s) for e in ends for s in lev), default=(None, None), key=lambda t: t[0])
                if best[1] is not None and best[0] < 14:
                    cont.append(dict(level=int(best[1]["t"]), Q=qa * P[:, 0] + qb, H=pa["a"] * P[:, 1] + pa["b"], x=P[:, 0].tolist(), y=P[:, 1].tolist()))
    Dmap = {c["letter"]: c["D"] for c in res.get("H", [])}
    rows = []
    for pn, out in res.items():
        for c in out:
            for q, v, px, py in zip(c["Q"], c["V"], c["x"], c["y"]):
                rows.append(dict(series="HSC3", page=page.number + 1, title=name, rpm=rpm, panel=pn, label=c["letter"],
                                 D_label=Dmap.get(c["letter"]), Q_m3h=q, value=v, solid=True, x=round(float(px), 2), y=round(float(py), 2)))
    info["n_curves"] = {k: len(v) for k, v in res.items()}
    info["D"] = Dmap
    return info, rows, cont


def contour_check(rows, cont):
    """Median |eta from H/P field - contour level| over all contour points of one chart."""
    df = pd.DataFrame(rows)
    if df.empty or not cont:
        return np.nan, 0
    tr = []
    for L, g in df.groupby("label"):
        h, p = g[g.panel == "H"].sort_values("Q_m3h"), g[g.panel == "P"].sort_values("Q_m3h")
        if len(h) < 5 or len(p) < 5:
            continue
        tr.append((h.Q_m3h.to_numpy(), h.value.to_numpy(), p.Q_m3h.to_numpy(), p.value.to_numpy()))
    errs = []
    for c in cont:
        for q, hh in zip(c["Q"][::3], c["H"][::3]):
            pts = []
            for qh, H, qp, P in tr:
                lo, hi = max(qh.min(), qp.min()), min(qh.max(), qp.max())
                if lo <= q <= hi:
                    Hq, Pq = np.interp(q, qh, H), np.interp(q, qp, P)
                    pts.append((Hq, RG * q / 3600 * Hq / (Pq * 1000) * 100))
            pts.sort()
            for (h1, e1), (h2, e2) in zip(pts, pts[1:]):
                if h1 <= hh <= h2 and h2 > h1:
                    errs.append(e1 + (e2 - e1) * (hh - h1) / (h2 - h1) - c["level"]); break
    return (float(np.median(np.abs(errs))) if errs else np.nan), len(errs)


def trim_check(rows, cont):
    """Per trim: where an iso-efficiency contour crosses the trim's H(Q) curve, compare the trim's
    eta = rho g Q H / P at that flow with the contour level. Returns {letter: (median |error|, n crossings)}."""
    df = pd.DataFrame(rows)
    out = {}
    if df.empty:
        return out
    for L, g in df.groupby("label"):
        h, p = g[g.panel == "H"].sort_values("Q_m3h"), g[g.panel == "P"].sort_values("Q_m3h")
        if len(h) < 5 or len(p) < 5:
            out[L] = (np.nan, 0); continue
        qh, H, qp, P = h.Q_m3h.to_numpy(), h.value.to_numpy(), p.Q_m3h.to_numpy(), p.value.to_numpy()
        lo, hi = max(qh.min(), qp.min(), 1e-6), min(qh.max(), qp.max())
        errs = []
        for c in cont:
            cq, cH = np.asarray(c["Q"]), np.asarray(c["H"])
            m = (cq >= lo) & (cq <= hi)
            if m.sum() < 2:
                continue
            d = cH - np.interp(cq, qh, H)
            for k in range(len(d) - 1):
                if m[k] and m[k + 1] and d[k] * d[k + 1] < 0:
                    t = d[k] / (d[k] - d[k + 1])
                    q = cq[k] + t * (cq[k + 1] - cq[k])
                    e = RG * q / 3600 * np.interp(q, qh, H) / (np.interp(q, qp, P) * 1000) * 100
                    errs.append(e - c["level"])
        out[L] = (float(np.median(np.abs(errs))) if errs else np.nan, len(errs), float(np.median(errs)) if errs else np.nan)
    return out


def main():
    doc = pymupdf.open(PDF)
    charts, allrows = [], []
    for pno in range(doc.page_count):
        page = doc[pno]
        sp = spans(page)
        titles = []
        for s in sp:
            if re.match(r"\d+x\d+x\d+[A-Z]*\s+HSC", s["t"]):
                titles.append(s)
            elif re.fullmatch(r"\d+x\d+x\d+[A-Z]*", s["t"]) and any(
                    t["t"].startswith("HSC") and abs(t["cy"] - s["cy"]) < 3 and 0 < t["x0"] - s["x1"] < 15 for t in sp):
                titles.append(dict(s, t=s["t"] + " HSC"))
        units = sorted((s for s in sp if s["t"].startswith("/H)")), key=lambda s: s["cy"])
        speeds = [s for s in sp if re.fullmatch(r"\d{4}", s["t"])]
        titles.sort(key=lambda s: s["cy"])
        drs = page.get_drawings()
        for i, s in enumerate(titles):
            rpm = int(min(speeds, key=lambda z: abs(z["cy"] - s["cy"]) + 0.1 * abs(z["cx"] - s["cx"]))["t"])
            yb = titles[i + 1]["y0"] - 20 if i + 1 < len(titles) else page.rect.height
            u = [t for t in units if t["cy"] > s["cy"]]
            if u:
                yb = min(yb, u[0]["cy"] + 25)  # stop under this chart's m3/h axis (skips older charts below)
            box = (0, s["y0"] - 40, page.rect.width, yb)
            info, rows, cont = parse(page, sp, drs, s["t"].split()[0], rpm, box)
            info["contour_err_pts"], info["contour_pts"] = contour_check(rows, cont)
            info["n_contours"] = len(cont)
            info["trim_check"] = trim_check(rows, cont)
            info["contours"] = [dict(level=c["level"], x=c["x"][::4], y=c["y"][::4]) for c in cont]
            charts.append(info); allrows += rows
    pd.DataFrame(allrows).to_csv(ROOT / "data/interim/hsc3_points.csv", index=False)
    json.dump(charts, open(ROOT / "data/interim/hsc3_charts.json", "w"), indent=1, default=float)
    for c in charts:
        tc = {k: (round(v[0], 1), v[1], round(v[2], 1)) if v[1] else None for k, v in c.get("trim_check", {}).items()}
        print(c["page"], c["title"], c["rpm"], "field err %.1f" % c["contour_err_pts"], "| per trim (|err|, n, bias):", tc)


if __name__ == "__main__":
    main()
