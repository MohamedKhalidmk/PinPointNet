"""Extract pump curves from the vector paths of the Xylem/Goulds Series 1710 50 Hz brochure.

Source: data/raw/xylem_1710/1710-series-50-hz-technical-brochure.pdf (publication 90036901 rev 1.0).

Each curve page has three stacked panels that share the Q axis (m3/h, bottom labels):
  1. H [m] vs Q    - thick (1.35 pt) Bezier per impeller diameter, iso-efficiency dashed contours, BEP marker
  2. NPSH [m] vs Q - thick curves (usually max and min diameter only)
  3. Pp [kW] vs Q  - thick curve per impeller diameter

Method
  * Panels  = clusters of thin grid-line paths.
  * Axes    = linear fit of grid-line coordinate -> label value. Every numeric tick label is matched to
              the nearest full-length grid line; this avoids the ~1 pt text-box offset of labels.
  * Curves  = thick stroked paths inside a panel; cubic Beziers sampled at 25 points per segment.
  * Diameter labels (integers >= 100 inside a panel) are assigned to the nearest curve end point.
  * Iso-efficiency contours are dashed lines drawn as filled dash shapes; dash centroids are collected
    and labelled with the nearest efficiency label (used only for validation).

Run:  .venv/bin/python -I src/extract/extract_xylem_1710.py
Writes data/interim/xylem_1710_vector_points.csv, data/interim/xylem_1710_pages.json and
data/interim/xylem_1710_contours.csv.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parents[2]
PDF = ROOT / "data/raw/xylem_1710/1710-series-50-hz-technical-brochure.pdf"
OUT = ROOT / "data/interim"

THICK = 1.0          # stroke width threshold for performance curves (curves are 1.13-1.44 pt; grid <= 0.72)
GRID_MAX_W = 0.9     # grid/axis lines are 0.22-0.72 pt (scale differs slightly between pages)
NUM_RE = re.compile(r"^-?\d+(\.\d+)?$")


# ----------------------------------------------------------------------------- helpers
def bezier(p0, p1, p2, p3, n=25):
    t = np.linspace(0.0, 1.0, n)[:, None]
    P = [np.array([p.x, p.y]) for p in (p0, p1, p2, p3)]
    return ((1 - t) ** 3) * P[0] + 3 * ((1 - t) ** 2) * t * P[1] + 3 * (1 - t) * t ** 2 * P[2] + t ** 3 * P[3]


def path_points(drawing, n=25):
    pts = []
    for it in drawing["items"]:
        if it[0] == "l":
            seg = np.array([[it[1].x, it[1].y], [it[2].x, it[2].y]])
        elif it[0] == "c":
            seg = bezier(it[1], it[2], it[3], it[4], n)
        else:
            continue
        if pts and np.allclose(pts[-1][-1], seg[0], atol=1e-3):
            seg = seg[1:]
        pts.append(seg)
    return np.vstack(pts) if pts else np.zeros((0, 2))


def spans(page):
    out = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                t = s["text"].strip()
                if t:
                    x0, y0, x1, y1 = s["bbox"]
                    out.append(dict(text=t, size=s["size"], x0=x0, y0=y0, x1=x1, y1=y1,
                                    cx=(x0 + x1) / 2, cy=(y0 + y1) / 2, horiz=abs(l["dir"][0]) > 0.9))
    return out


def grid_lines(drawings):
    """Return lists of (x, y0, y1) vertical and (y, x0, x1) horizontal thin line segments."""
    vert, horz = [], []
    for d in drawings:
        if d["type"] != "s" or (d.get("width") or 0) > GRID_MAX_W:
            continue
        for it in d["items"]:
            if it[0] != "l":
                continue
            a, b = it[1], it[2]
            if abs(a.x - b.x) < 0.05 and abs(a.y - b.y) > 2:
                vert.append((a.x, min(a.y, b.y), max(a.y, b.y)))
            elif abs(a.y - b.y) < 0.05 and abs(a.x - b.x) > 2:
                horz.append((a.y, min(a.x, b.x), max(a.x, b.x)))
    return vert, horz


def find_panels(vert, horz):
    """Panels = clusters of long vertical grid lines with the same (y0, y1) span."""
    spans_ = {}
    for x, y0, y1 in vert:
        if y1 - y0 < 60:
            continue
        key = (round(y0), round(y1))
        spans_.setdefault(key, []).append(x)
    panels = []
    for (y0, y1), xs in spans_.items():
        if len(xs) >= 5:
            panels.append(dict(y0=y0, y1=y1, x0=min(xs), x1=max(xs)))
    # merge near-duplicate spans
    panels.sort(key=lambda p: p["y0"])
    merged = []
    for p in panels:
        if merged and abs(p["y0"] - merged[-1]["y0"]) < 3 and abs(p["y1"] - merged[-1]["y1"]) < 3:
            merged[-1]["x0"] = min(merged[-1]["x0"], p["x0"]); merged[-1]["x1"] = max(merged[-1]["x1"], p["x1"])
        else:
            merged.append(p)
    return merged


def fit_axis(label_pos, label_val, line_pos, tol=4.0):
    """Map tick marks to label values, then least-squares value = a*coord + b.

    The brochure's tick labels drift relative to the tick marks (e.g. Q labels are spaced 30.6 pt
    while ticks are 29.35 pt apart), so when the number of distinct ticks equals the number of labels,
    ticks and labels are matched by rank (sorted by position). Otherwise each label snaps to the
    nearest tick within `tol`.
    """
    line_pos = np.asarray(sorted(line_pos))
    # merge ticks closer than 0.5 pt (duplicated strokes)
    uniq = []
    for x in line_pos:
        if not uniq or x - uniq[-1] > 0.5:
            uniq.append(x)
    line_pos = np.array(uniq)
    order = np.argsort(label_pos)
    lp, lv = np.asarray(label_pos)[order], np.asarray(label_val)[order]
    if len(line_pos) == len(lp) and len(lp) >= 3:
        coords, vals = line_pos, lv
        method = "rank"
    else:
        coords, vals = [], []
        for c, v in zip(lp, lv):
            j = np.argmin(np.abs(line_pos - c))
            if abs(line_pos[j] - c) <= tol:
                coords.append(line_pos[j]); vals.append(v)
        coords, vals = np.array(coords), np.array(vals)
        method = "nearest"
    if len(coords) < 3:
        raise ValueError("too few axis labels")
    A = np.vstack([coords, np.ones_like(coords)]).T
    (a, b), *_ = np.linalg.lstsq(A, vals, rcond=None)
    resid = vals - (a * coords + b)
    step = np.median(np.diff(np.sort(vals))) if len(vals) > 1 else 1.0
    return dict(a=a, b=b, n=len(vals), max_resid=float(np.max(np.abs(resid))), step=float(step),
                vmin=float(vals.min()), vmax=float(vals.max()), method=method,
                n_ticks=int(len(line_pos)), n_labels=int(len(lp)))


# ----------------------------------------------------------------------------- page parser
def parse_page(page, pno):
    text = page.get_text()
    m = re.search(r"1710\s+(\d+)\s*[xX]\s*(\d+)\s*-\s*(\d+)", text)
    r = re.search(r"(\d{3,4})\s*rpm", text)
    if not (m and r):
        return None
    size = f"{m.group(1)}x{m.group(2)}-{m.group(3)}"
    rpm = int(r.group(1))
    drawings = page.get_drawings()
    sp = spans(page)
    vert, horz = grid_lines(drawings)
    panels = find_panels(vert, horz)
    if len(panels) != 3:
        raise RuntimeError(f"page {pno}: found {len(panels)} panels")
    names = ["H", "NPSH", "P"]
    nums = [s for s in sp if s["horiz"] and NUM_RE.match(s["text"])]
    out = dict(page=pno, size=size, rpm=rpm, panels={}, warnings=[])

    for name, pan in zip(names, panels):
        # y labels: right-aligned just left of panel, within its vertical span
        ylab = [s for s in nums if s["x1"] < pan["x0"] - 1 and s["x1"] > pan["x0"] - 25
                and pan["y0"] - 8 <= s["cy"] <= pan["y1"] + 8 and s["size"] > 7]
        # major y positions = short tick marks left of the panel (only drawn at labelled values);
        # the panel's top/bottom frame lines are added because the end ticks can merge with the frame
        hl = [y for y, x0, x1 in horz if pan["y0"] - 1.5 <= y <= pan["y1"] + 1.5
              and x1 <= pan["x0"] + 0.6 and x0 >= pan["x0"] - 6]
        # a text bbox centre sits ~1 pt above the baseline-centred tick; snap to nearest tick
        yax = fit_axis([s["cy"] + 1.0 for s in ylab], [float(s["text"]) for s in ylab], hl, tol=2.5)
        # x labels: first row of labels directly below the panel (m3/h axis of this panel)
        below = [s for s in nums if pan["y1"] + 1 < s["y0"] < pan["y1"] + 12 and s["size"] > 7]
        # major x positions: full-height grid lines and the short tick marks below the panel
        vl = [x for x, y0, y1 in vert if pan["x0"] - 1.5 <= x <= pan["x1"] + 30
              and y0 >= pan["y1"] - 0.6 and y1 <= pan["y1"] + 6]
        xax = fit_axis([s["cx"] for s in below], [float(s["text"]) for s in below], vl, tol=2.5)
        # curves
        curves = []
        for d in drawings:
            if d["type"] != "s" or (d.get("width") or 0) < THICK or d.get("dashes") not in (None, "[] 0"):
                continue
            rct = d["rect"]
            if rct.y0 < pan["y0"] - 2 or rct.y1 > pan["y1"] + 2 or rct.x0 < pan["x0"] - 2:
                continue
            pts = path_points(d)
            if len(pts) < 5:
                continue
            Q = xax["a"] * pts[:, 0] + xax["b"]
            V = yax["a"] * pts[:, 1] + yax["b"]
            o = np.argsort(Q)
            curves.append(dict(Q=Q[o], V=V[o], px=pts[o]))
        # diameter labels (integers >= 100 inside the panel)
        dlab = [s for s in sp if s["horiz"] and re.fullmatch(r"\d{3}", s["text"]) and 100 <= int(s["text"]) <= 700
                and pan["x0"] - 2 <= s["cx"] <= pan["x1"] + 2 and pan["y0"] - 2 <= s["cy"] <= pan["y1"] + 2]
        assign = {}
        if curves and dlab:
            cost = np.zeros((len(curves), len(dlab)))
            for i, c in enumerate(curves):
                ends = np.array([c["px"][0], c["px"][-1]])
                for j, s in enumerate(dlab):
                    cost[i, j] = np.min(np.hypot(ends[:, 0] - s["cx"], ends[:, 1] - s["cy"]))
            from scipy.optimize import linear_sum_assignment
            ri, cj = linear_sum_assignment(cost)
            for i, j in zip(ri, cj):
                assign[i] = (int(dlab[j]["text"]), float(cost[i, j]))
        pc = []
        for i, c in enumerate(curves):
            dia, dist = assign.get(i, (None, None))
            if dia is None:
                out["warnings"].append(f"{name}: curve {i} has no diameter label")
            elif dist > 25:
                out["warnings"].append(f"{name}: curve {i} label {dia} is {dist:.0f} pt from curve end")
            pc.append(dict(D=dia, label_dist=dist, Q=c["Q"].tolist(), V=c["V"].tolist()))
        out["panels"][name] = dict(rect=pan, xaxis=xax, yaxis=yax, curves=pc)

    # BEP marker: small filled square inside H panel
    hp = out["panels"]["H"]
    for d in drawings:
        r_ = d["rect"]
        if "f" in d["type"] and d.get("fill") == (0.0, 0.0, 0.0) \
                and 1.5 < r_.width < 6 and 1.5 < r_.height < 6 and abs(r_.width - r_.height) < 0.6 \
                and hp["rect"]["x0"] < r_.x0 < hp["rect"]["x1"] and hp["rect"]["y0"] < r_.y0 < hp["rect"]["y1"]:
            cx, cy = (r_.x0 + r_.x1) / 2, (r_.y0 + r_.y1) / 2
            hp.setdefault("bep_marker", []).append(
                dict(Q=hp["xaxis"]["a"] * cx + hp["xaxis"]["b"], H=hp["yaxis"]["a"] * cy + hp["yaxis"]["b"]))

    # efficiency labels and dashed contour dashes (validation only)
    pan = hp["rect"]
    elab = [s for s in sp if s["horiz"] and NUM_RE.match(s["text"]) and s["size"] < 7.5 and float(s["text"]) < 100
            and pan["x0"] <= s["cx"] <= pan["x1"] and pan["y0"] <= s["cy"] <= pan["y1"]]
    out["eff_labels"] = sorted({float(s["text"]) for s in elab})
    dashes = []
    for cid, d in enumerate(drawings):
        if d["type"] != "f" or d.get("fill") not in ((0.0, 0.0, 0.0), None):
            continue
        r_ = d["rect"]
        if not (pan["x0"] <= r_.x0 and r_.x1 <= pan["x1"] + 1 and pan["y0"] - 1 <= r_.y0 and r_.y1 <= pan["y1"] + 1):
            continue
        if r_.width < 6 and r_.height < 6:
            continue  # BEP marker
        # split into dash pieces: each closed sub-path starts with a move; approximate by item groups
        pts = path_points(d, n=4)
        if len(pts) == 0:
            continue
        # cluster consecutive points into dashes by gaps > 1.5 pt
        gaps = np.hypot(*np.diff(pts, axis=0).T)
        cuts = np.where(gaps > 1.5)[0] + 1
        for g in np.split(pts, cuts):
            if len(g):
                cx, cy = g.mean(axis=0)
                dashes.append((cid, cx, cy))
    rows = []
    if dashes and elab:
        # one drawing path = one dashed contour line; label it with the nearest efficiency label
        D = pd.DataFrame(dashes, columns=["cid", "x", "y"])
        for cid, g in D.groupby("cid"):
            best = min(elab, key=lambda s: np.min(np.hypot(g.x - s["cx"], g.y - s["cy"])))
            dist = float(np.min(np.hypot(g.x - best["cx"], g.y - best["cy"])))
            for x, y in zip(g.x, g.y):
                rows.append(dict(cid=int(cid), level=float(best["text"]), label_dist=dist, x=x, y=y,
                                 Q=hp["xaxis"]["a"] * x + hp["xaxis"]["b"], H=hp["yaxis"]["a"] * y + hp["yaxis"]["b"]))
    out["contour_dashes"] = rows
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(PDF)
    pages, rows, crow = [], [], []
    for i in range(doc.page_count):
        res = parse_page(doc[i], i + 1)
        if res is None:
            continue
        pages.append(res)
        for pname, pan in res["panels"].items():
            for c in pan["curves"]:
                for q, v in zip(c["Q"], c["V"]):
                    rows.append(dict(page=res["page"], size=res["size"], rpm=res["rpm"], quantity=pname,
                                     D_mm=c["D"], Q_m3h=q, value=v))
        for d in res["contour_dashes"]:
            crow.append(dict(page=res["page"], size=res["size"], rpm=res["rpm"], **d))
    pd.DataFrame(rows).to_csv(OUT / "xylem_1710_vector_points.csv", index=False)
    pd.DataFrame(crow).to_csv(OUT / "xylem_1710_contours.csv", index=False)
    meta = []
    for p in pages:
        meta.append(dict(page=p["page"], size=p["size"], rpm=p["rpm"], warnings=p["warnings"],
                         eff_labels=p["eff_labels"], bep_marker=p["panels"]["H"].get("bep_marker"),
                         axes={k: dict(x=v["xaxis"], y=v["yaxis"]) for k, v in p["panels"].items()},
                         n_curves={k: len(v["curves"]) for k, v in p["panels"].items()},
                         diameters={k: [c["D"] for c in v["curves"]] for k, v in p["panels"].items()}))
    (OUT / "xylem_1710_pages.json").write_text(json.dumps(meta, indent=1))
    print(f"pages parsed: {len(pages)}; points: {len(rows)}")
    for p in meta:
        ax = p["axes"]
        worst = max(max(a["x"]["max_resid"] / a["x"]["step"], a["y"]["max_resid"] / a["y"]["step"]) for a in ax.values())
        print(p["page"], p["size"], p["rpm"], p["n_curves"], "D:", p["diameters"]["H"],
              "| axis resid/step %.4f" % worst, "| warn:", "; ".join(p["warnings"])[:120])


if __name__ == "__main__":
    sys.exit(main())
