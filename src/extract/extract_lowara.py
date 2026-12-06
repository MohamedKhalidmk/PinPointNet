"""Extract per-trim pump curves from Lowara-toolchain catalogues (e-NSC, e-SH, e-XC, e-LNE) and the 1710.

Inputs : data/raw/xylem_lowara/*.pdf (SHA256SUMS in the same folder), data/raw/xylem_1710/*.pdf (validation)
Outputs: data/interim/lowara_points.csv   one row per sampled point: series, page, chart, panel, curve label, Q, value
         data/interim/lowara_charts.json  one entry per chart: title, rpm, ISO grade, axes, BEP markers + printed labels,
                                          warnings
Run:     .venv/bin/python -I src/extract/extract_lowara.py [SERIES ...]      (default: eNSC eSH eXC eLNE50 eLNE60)
         .venv/bin/python -I src/extract/extract_lowara.py 1710               (validation run, writes *_1710 files)

Method (all from PDF vector paths and text, PyMuPDF):
  * Charts: one per "<model> ~ <rpm> [rpm]" title; e-XC pages carry up to four charts (2 x 2 grid).
  * Axes: linear fit of the numeric tick-label centres. Q from the row labelled m3/h; one vertical axis per
    panel (H, NPSH, P), panels split where the left-hand label column restarts. Checked against the 1710
    tick-mark calibration: median 0.7 % / max 1.9 % on H and P (data/DATA_CARD.md section 11).
  * Curve objects: black strokes >= 0.9 pt and black filled outlines (no rectangles). Charts drawn as
    thousands of tiny stroke segments are chained back into polylines first; dash pieces are chained into
    dashed lines. An object is a pump curve if it is function-like in Q (thin in y at every x), spans at
    least 15 % of the panel width and is not steeper on average than 1.2 (iso-efficiency contours fail
    these tests). Solid curves and their dashed extensions are joined end to end.
  * Labels: trim labels (O diameter, model code such as 40-200/15A, or a bare 3-digit diameter on the 1710)
    are matched to curve right-hand ends by minimum-cost assignment, separately in each panel.
  * BEP: small filled markers in the H panel, each paired with the nearest printed efficiency label with a
    decimal point (e.g. 79.5) and with the nearest curve.
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pymupdf
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/xylem_lowara"
SERIES = {
    "eNSC": "191002951_nsc-50hz_en.pdf",
    "eSH": "19100296u_esh-50hz_uk.pdf",
    "eXC": "19100362u-exc-50hz-uk.pdf",
    "eLNE50": "19100743m_k_07-2023_lne-50hz_sv-light.pdf",
    "eLNE60": "191017201_c_w05-2020_lne-60hz_en.pdf",
}
NUM = re.compile(r"^-?\d+(?:[.,]\d+)?$")
CODE = re.compile(r"(\d{2,3}-\d{2,4}/(?:\d+[A-Z]?|\*\*))")
DIA = re.compile(r"[ØΦ]\s?(\d{2,4})")
ETA = re.compile(r"^\d{2}[.,]\d{1,2}$")


# ----------------------------------------------------------------------------- text helpers
def spans(page):
    out = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                t = s["text"].strip()
                if t:
                    x0, y0, x1, y1 = s["bbox"]
                    out.append(dict(t=t, x0=x0, y0=y0, x1=x1, y1=y1, cx=(x0 + x1) / 2, cy=(y0 + y1) / 2,
                                    horiz=abs(l["dir"][0]) > 0.9, size=s["size"]))
    return out


def val(s):
    return float(s["t"].replace(",", "."))


def unround(pos, v):
    """Tick labels printed with too few decimals (0 1 1 2 2): recover the evenly spaced true values."""
    v = np.asarray(v, float)
    if len(set(v)) == len(v):
        return v
    o = np.argsort(pos)[::-1]                      # bottom (largest y) first
    lv = v[o]
    for step in (0.05, 0.1, 0.2, 0.25, 0.5, 1, 2, 2.5, 5):
        tv = lv[0] + step * np.arange(len(lv))
        if np.all(np.floor(tv + 0.5) == np.floor(lv + 0.5)) and np.all(np.floor(tv + 0.5 + 1e-9) == lv):
            out = np.empty_like(v); out[o] = tv
            return out
    return v


def fit(pos, v):
    v = unround(pos, v)
    A = np.c_[pos, np.ones(len(pos))]
    (a, b), *_ = np.linalg.lstsq(A, np.asarray(v, float), rcond=None)
    step = np.median(np.abs(np.diff(sorted(v)))) or 1
    return float(a), float(b), float(np.abs(A @ [a, b] - v).max() / step)


def label_runs(col):
    col = sorted(col, key=lambda s: s["cy"])
    out, cur = [], []
    for s in col:
        gaps = np.diff([c["cy"] for c in cur]) if len(cur) >= 3 else None
        jump = gaps is not None and s["cy"] - cur[-1]["cy"] > 1.6 * np.median(gaps)
        # a repeated label at the regular spacing is a rounded tick label (e.g. 0 1 1 2 2 for 0..2 step 0.5)
        rounded = cur and val(s) == val(cur[-1]) and len(cur) >= 2 and \
            abs((s["cy"] - cur[-1]["cy"]) - (cur[-1]["cy"] - cur[-2]["cy"])) < 1.0
        if cur and ((val(s) >= val(cur[-1]) and not rounded) or jump):
            out.append(cur); cur = []
        cur.append(s)
    if cur:
        out.append(cur)
    return [r for r in out if len(r) >= 3]


def axes(S):
    """Q map and one vertical map per panel, from tick labels. Returns None if not found."""
    nums = [s for s in S if s["horiz"] and NUM.match(s["t"])]
    rows = defaultdict(list)
    for s in nums:
        rows[round(s["cy"] / 2)].append(s)

    def prefix(r):
        r = sorted(r, key=lambda s: s["cx"]); k = 1
        while k < len(r) and val(r[k]) > val(r[k - 1]):
            k += 1
        return r[:k]
    qrows = [prefix(r) for r in rows.values()]
    qrows = [r for r in qrows if len(r) >= 4 and val(r[0]) == 0]
    if not qrows:
        return None
    xq0 = float(np.median([r[0]["cx"] for r in qrows]))
    cols = defaultdict(list)
    for s in nums:
        if xq0 - 40 < s["x1"] < xq0 + 1:
            cols[round(s["x1"] / 3)].append(s)
    if not cols:
        return None
    best = max(cols, key=lambda k: (np.mean([s["x1"] for s in cols[k]]) if len(cols[k]) >= 6 else -1e9))
    col = [s for k, v in cols.items() if abs(k - best) <= 1 for s in v]
    pans = label_runs(col)
    if len(pans) < 2:
        return None
    below = [r for r in qrows if r[0]["cy"] > max(s["cy"] for s in pans[-1])]
    units = [s for s in S if re.search(r"[mM]\s*[3³]?\s*/\s*[hH]", s["t"])]
    cand = [(min(abs(u["cy"] - r[0]["cy"]) for u in units), r) for r in below] if units else []
    cand = [c for c in cand if c[0] < 8]
    if not below:
        return None
    qr = min(cand, key=lambda c: c[0])[1] if cand else min(below, key=lambda r: r[0]["cy"])
    qa, qb, qres = fit([s["cx"] for s in qr], [val(s) for s in qr])
    names = ["H", "NPSH", "P"] if len(pans) == 3 else ["H", "P"] if len(pans) == 2 else None
    if names is None:
        return None
    out = dict(Q=(qa, qb, qres), qmax=val(qr[-1]), x0=xq0 - 2, x1=qr[-1]["cx"] + 2, panels={})
    for i, (n, run) in enumerate(zip(names, pans)):
        a, b, res = fit([s["cy"] for s in run], [val(s) for s in run])
        step = abs(np.median(np.diff(sorted(s["cy"] for s in run))))
        top = min(s["cy"] for s in run) - 0.9 * step if i == 0 else (max(s["cy"] for s in pans[i - 1]) + min(s["cy"] for s in run)) / 2
        out["panels"][n] = dict(a=a, b=b, res=res, y0=top, y1=max(s["cy"] for s in run) + 2,
                                vmin=min(val(s) for s in run), vmax=max(val(s) for s in run))
    return out


# ----------------------------------------------------------------------------- geometry helpers
def bez(p0, p1, p2, p3, n=12):
    t = np.linspace(0, 1, n)[:, None]
    P = [np.array([p.x, p.y]) for p in (p0, p1, p2, p3)]
    return (1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t ** 2 * P[2] + t ** 3 * P[3]


def item_pts(it):
    if it[0] == "l":
        a, b = it[1], it[2]
        k = max(2, int(np.hypot(a.x - b.x, a.y - b.y) * 2) + 1)
        return np.c_[np.linspace(a.x, b.x, k), np.linspace(a.y, b.y, k)]
    if it[0] == "c":
        return bez(*it[1:5])
    return None


def chain(pieces, tol):
    """Union pieces (arrays of points) whose end points lie within tol; returns merged point arrays."""
    n = len(pieces)
    if n == 0:
        return []
    ends = np.array([[p[0][0], p[0][1], p[-1][0], p[-1][1]] for p in pieces])
    E = np.r_[ends[:, :2], ends[:, 2:]]
    owner = np.r_[np.arange(n), np.arange(n)]
    par = list(range(n))

    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    key = defaultdict(list)
    for k, (x, y) in enumerate(E):
        key[(int(x // tol), int(y // tol))].append(k)
    for (gx, gy), ks in key.items():
        near = [k2 for dx in (-1, 0, 1) for dy in (-1, 0, 1) for k2 in key.get((gx + dx, gy + dy), [])]
        for k in ks:
            for k2 in near:
                if owner[k] != owner[k2] and np.hypot(*(E[k] - E[k2])) <= tol:
                    a, b = f(owner[k]), f(owner[k2])
                    if a != b:
                        par[a] = b
    groups = defaultdict(list)
    for i in range(n):
        groups[f(i)].append(pieces[i])
    return [np.vstack(g) for g in groups.values()]


def curve_objects(drs, box):
    """Candidate curve objects (point arrays + dashed flag) inside box = (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    objs, tiny = [], defaultdict(list)
    for d in drs:
        r = d["rect"]
        if r.x1 < x0 - 2 or r.x0 > x1 + 2 or r.y1 < y0 - 2 or r.y0 > y1 + 2:
            continue
        if any(it[0] in ("re", "qu") for it in d["items"]):
            continue
        typ, w = d["type"], (d.get("width") or 0)
        if "f" in typ and typ != "fs":
            f = d.get("fill") or (1, 1, 1)
            if max(f) > 0.3:
                continue
        elif w < 0.6:
            continue
        if all(it[0] == "l" and (abs(it[1].x - it[2].x) < 0.05 or abs(it[1].y - it[2].y) < 0.05) for it in d["items"]) \
                and max(r.width, r.height) >= 12:
            continue  # grid / frame / tick lines
        segs = [p for p in (item_pts(it) for it in d["items"]) if p is not None]
        if not segs:
            continue
        dashed = bool(d.get("dashes")) and d.get("dashes") not in ("[] 0", "[] 0.0")
        if typ == "s" and max(r.width, r.height) < 12:
            tiny[(round(w, 2), dashed)].append(np.vstack(segs))
            continue
        # split into sub-paths where consecutive items do not touch; long sub-paths stand alone, short ones
        # (dash pieces) are chained below
        parts, cur = [], [segs[0]]
        for s in segs[1:]:
            if np.hypot(*(s[0] - cur[-1][-1])) > 1.0:
                parts.append(np.vstack(cur)); cur = []
            cur.append(s)
        parts.append(np.vstack(cur))
        for P in parts:
            if np.ptp(P[:, 0]) >= 25 or len(parts) == 1:
                objs.append(dict(pts=P, dashed=dashed, w=w))
            else:
                objs.append(dict(pts=P, dashed=True, w=w, from_tiny=True))
    for (w, dashed), pcs in tiny.items():
        for P in chain(pcs, 0.35):
            objs.append(dict(pts=P, dashed=dashed, w=w, from_tiny=True))
    # chain short pieces (dashes of tiny-segment charts) into dashed lines
    short = [o for o in objs if np.ptp(o["pts"][:, 0]) < 25 and o.get("from_tiny")]
    rest = [o for o in objs if not (np.ptp(o["pts"][:, 0]) < 25 and o.get("from_tiny"))]
    if short:
        for P in chain([o["pts"][np.argsort(o["pts"][:, 0])] for o in short], 5.0):
            rest.append(dict(pts=P, dashed=True, w=0))
    for o in rest:
        P = o["pts"]
        o["pts"] = P[(P[:, 0] >= x0 - 1) & (P[:, 0] <= x1 + 1) & (P[:, 1] >= y0 - 1) & (P[:, 1] <= y1 + 1)]
    return [o for o in rest if len(o["pts"]) >= 4]


def centreline(P, step=0.5):
    xs = np.arange(P[:, 0].min(), P[:, 0].max() + step, step)
    idx = np.digitize(P[:, 0], xs)
    cx, cy, rng = [], [], []
    for k in np.unique(idx):
        m = idx == k
        cx.append(P[m, 0].mean()); cy.append((P[m, 1].min() + P[m, 1].max()) / 2); rng.append(np.ptp(P[m, 1]))
    return np.array(cx), np.array(cy), np.array(rng)


def is_curve(o, width, panel=None):
    P = o["pts"]
    xr = np.ptp(P[:, 0])
    if xr < 0.08 * width:
        return False
    cx, cy, rng = centreline(P, 1.0)
    if np.median(rng) > 3.5 or np.mean(rng > 6) > 0.15:
        return False
    if np.ptp(cy) / xr > (0.35 if o["dashed"] else 1.2):
        return False
    if panel == "H":
        # head never rises with flow (page y grows downward); rising dashed lines are efficiency contours
        k = max(1, len(cy) // 10)
        if np.mean(cy[-k:]) < np.mean(cy[:k]) - 2:
            return False
    return True


def join(curves):
    """Join curve pieces end to end (solid curve + dashed extension)."""
    curves = sorted(curves, key=lambda c: c["x"][0])
    changed = True
    while changed:
        changed = False
        for i in range(len(curves)):
            for j in range(len(curves)):
                if i == j:
                    continue
                a, b = curves[i], curves[j]
                if -3 <= b["x"][0] - a["x"][-1] <= 9 and abs(b["y"][0] - a["y"][-1]) <= 4:
                    curves[i] = dict(x=np.r_[a["x"], b["x"]], y=np.r_[a["y"], b["y"]],
                                     solid=np.r_[a["solid"], b["solid"]])
                    curves.pop(j); changed = True
                    break
            if changed:
                break
    return curves


# ----------------------------------------------------------------------------- charts
def chart_boxes(key, page, sp):
    W, Hh = page.rect.width, page.rect.height
    if key == "1710":
        m = re.search(r"1710\s+(\d+[xX]\d+-\d+)\s*(\d{4})\s*rpm", " ".join(page.get_text().split()))
        return [(m.group(1).replace("X", "x"), int(m.group(2)), (0, 0, W, Hh))] if m else []
    rpms = [s for s in sp if re.search(r"(\d{3,4})\s*\[rpm\]", s["t"])]
    titles = []
    for r in rpms:
        left = [s for s in sp if abs(s["cy"] - r["cy"]) < 4 and s["x1"] < r["x0"] and r["x0"] - s["x1"] < 200]
        name = " ".join(s["t"] for s in sorted(left, key=lambda s: s["cx"]))
        name = re.sub(r"ISO 9906.*?Grade \w+\s*", "", name).strip()
        titles.append((name, int(re.search(r"(\d{3,4})\s*\[rpm\]", r["t"]).group(1)), r))
    multi = len(titles) > 1
    out = []
    for name, rpm, r in titles:
        if multi:
            left_ = r["cx"] < W / 2
            xl, xr = (0, W / 2) if left_ else (W / 2, W)
            below = [t[2]["y0"] for t in titles if t[2]["y0"] > r["y1"] + 20 and (t[2]["cx"] < W / 2) == left_]
            yb = min(below) - 5 if below else Hh
        else:
            xl, xr, yb = 0, W, Hh
        out.append((name, rpm, (xl, r["y0"] - 5, xr, yb)))
    return out


def frame_right(drs, pan_box):
    x0, y0, x1, y1 = pan_box
    xs = []
    for d in drs:
        for it in d["items"]:
            if it[0] == "l" and abs(it[1].y - it[2].y) < 0.1 and y0 <= it[1].y <= y1 and abs(it[1].x - it[2].x) > 0.5 * (x1 - x0):
                xs.append(max(it[1].x, it[2].x))
            elif it[0] == "re" and it[1].height < 1.2 and y0 <= it[1].y0 <= y1 and it[1].width > 0.5 * (x1 - x0):
                xs.append(it[1].x1)
    return max(xs) if xs else x1


def trim_labels(S, pan_box, key, xr):
    x0, y0, x1, y1 = pan_box
    nums = [s for s in S if s["horiz"] and NUM.match(s["t"])]
    rows = defaultdict(list)
    for s in nums:
        rows[round(s["cy"])].append(s)
    axis_ids = {id(t) for r in rows.values() if len({round(t["cx"]) for t in r}) >= 4 for t in r}
    S = [s for s in S if id(s) not in axis_ids]
    inside = [s for s in S if x0 - 5 <= s["cx"] <= x1 + 60 and y0 - 2 <= s["cy"] <= y1 + 14 and s["horiz"]]
    labs = []
    if key == "1710":
        for s in inside:
            if re.fullmatch(r"\d{3}", s["t"]) and 100 <= int(s["t"]) <= 700 and s["x1"] <= xr + 0.5:
                labs.append(dict(code=None, D=int(s["t"]), x=s["x0"], y=s["cy"]))
        return labs
    codes = [s for s in inside if CODE.search(s["t"])]
    dias = [s for s in inside if DIA.search(s["t"])]
    used = set()
    for s in codes:
        d = None
        m = DIA.search(s["t"])
        if m:
            d = int(m.group(1))
        else:
            near = [t for t in dias if 0 < t["cy"] - s["cy"] < 14 and abs(t["cx"] - s["cx"]) < 30 and id(t) not in used]
            if near:
                t = min(near, key=lambda t: t["cy"] - s["cy"]); used.add(id(t)); d = int(DIA.search(t["t"]).group(1))
        for c in CODE.findall(s["t"]):
            labs.append(dict(code=c, D=d, x=s["x0"], y=s["cy"]))
    for t in dias:
        if id(t) not in used and not CODE.search(t["t"]):
            labs.append(dict(code=None, D=int(DIA.search(t["t"]).group(1)), x=t["x0"], y=t["cy"]))
    # several codes printed on one line share one curve (e.g. 32-250/92 32-250/110A)
    return labs


def _load_table_d():
    f = ROOT / "data/interim/lowara_tables.csv"
    if not f.exists():
        return {}
    T = pd.read_csv(f)
    return {(r.series, r.poles, r.code): r.D_mm for r in T.itertuples() if not (isinstance(r.prefix, str) and r.prefix)}


TABLE_D = _load_table_d()


def code_kw(code):
    """Motor kW from a Lowara code suffix (/02 = 0.25, /11 = 1.1, /750 = 75); used only to order trims."""
    m = re.search(r"/(\d+)", code or "")
    if not m:
        return None
    small = {"01": 0.18, "02": 0.25, "03": 0.37, "05": 0.55, "07": 0.75}
    return small.get(m.group(1), int(m.group(1)) / 10)


def rank_order(pcs):
    """Indices of curves from top (highest value) to bottom, compared at a flow common to all of them."""
    x0 = max(c["x"].min() for c in pcs); x1 = min(c["x"].max() for c in pcs)
    xr = (x0 + x1) / 2 if x1 > x0 else np.median(np.concatenate([c["x"] for c in pcs]))
    lvl = [np.interp(xr, c["x"], c["y"]) for c in pcs]
    return list(np.argsort(lvl))


def reconcile(panel_curves, info):
    """Trims never cross: a larger impeller gives a higher head curve and a higher power curve.
    1) when every head curve has a distinct diameter, labels are re-ordered by diameter top-down;
    2) power curves are paired with head curves by vertical rank (same count required)."""
    H, P = panel_curves.get("H", []), panel_curves.get("P", [])
    size = lambda c: c["D"] or c.get("D_table") or c.get("kw")
    if len(H) >= 2 and all(size(c) for c in H) and len({size(c) for c in H}) == len(H):
        order = rank_order(H)
        labs = sorted([(c["label"], c["codes"], c["D"], size(c)) for c in H], key=lambda t: -t[3])
        if [size(H[i]) for i in order] != [t[3] for t in labs]:
            info["warnings"].append("H: labels re-ordered by impeller size (diameter, table diameter or motor kW)")
        for i, (lab, codes, D, _) in zip(order, labs):
            H[i].update(label=lab, codes=codes, D=D)
    if len(H) >= 2 and len(H) == len(P):
        changed = 0
        for ih, ip in zip(rank_order(H), rank_order(P)):
            if P[ip]["label"] != H[ih]["label"]:
                changed += 1
            P[ip].update(label=H[ih]["label"], codes=H[ih]["codes"], D=H[ih]["D"])
        if changed:
            info["warnings"].append(f"P: {changed} curves re-paired with head curves by rank")
    elif len(H) != len(P):
        info["warnings"].append(f"P: {len(P)} power curves for {len(H)} head curves; paired by labels")


def parse_chart(key, page, sp, drs, name, rpm, box):
    S = [s for s in sp if box[0] <= s["cx"] <= box[2] and box[1] <= s["cy"] <= box[3]]
    ax = axes(S)
    info = dict(series=key, page=page.number + 1, title=name, rpm=rpm, box=box, warnings=[])
    gm = re.search(r"Grade\s+(\w+)", " ".join(s["t"] for s in S))
    info["iso_grade"] = gm.group(1) if gm else None
    info["chart_id"] = next((s["t"] for s in S if re.search(r"_CH$|^WS\d{6}", s["t"])), None)
    if ax is None:
        info["warnings"].append("axes not found")
        return info, []
    qa, qb, qres = ax["Q"]
    info["axis_res"] = max([qres] + [p["res"] for p in ax["panels"].values()])
    info["panels"] = list(ax["panels"])
    width = ax["x1"] - ax["x0"]
    rows, panel_curves = [], {}
    for pn, pa in ax["panels"].items():
        pbox = (ax["x0"], pa["y0"], ax["x1"], pa["y1"])
        objs = curve_objects(drs, pbox)
        cand = []
        for o in objs:
            if is_curve(o, width, pn):
                cx, cy, _ = centreline(o["pts"], 0.5)
                cand.append(dict(x=cx, y=cy, solid=np.full(len(cx), not o["dashed"])))
        curves = join(cand)
        curves = [c for c in curves if np.ptp(c["x"]) >= 0.15 * width]
        # drop curves drawn twice (identical within 1 pt over their common range)
        uniq = []
        for c in sorted(curves, key=lambda c: -np.ptp(c["x"])):
            dup = False
            for u in uniq:
                lo, hi = max(c["x"].min(), u["x"].min()), min(c["x"].max(), u["x"].max())
                if hi - lo > 0.8 * np.ptp(c["x"]):
                    xs = np.linspace(lo, hi, 30)
                    if np.max(np.abs(np.interp(xs, c["x"], c["y"]) - np.interp(xs, u["x"], u["y"]))) < 1.0:
                        dup = True; break
            if not dup:
                uniq.append(c)
        curves = uniq
        labs = trim_labels(S, pbox, key, frame_right(drs, pbox))
        # one label per printed line; drop duplicate codes on the same line (aliases)
        lines = defaultdict(list)
        for l in labs:
            lines[(round(l["y"]), round(l["x"]))].append(l)
        ents = [dict(codes=[l["code"] for l in g if l["code"]], D=next((l["D"] for l in g if l["D"]), None),
                     x=g[0]["x"], y=g[0]["y"]) for g in lines.values()]
        assigned = {}
        if curves and ents:
            cost = np.zeros((len(curves), len(ents)))
            for i, c in enumerate(curves):
                ex, ey = c["x"][-1], c["y"][-1]
                for j, e in enumerate(ents):
                    cost[i, j] = np.hypot(e["x"] - ex, (e["y"] - ey) * 1.5) + (40 if e["x"] < ex - 15 else 0)
            ri, cj = linear_sum_assignment(cost)
            for i, j in zip(ri, cj):
                assigned[i] = (ents[j], float(cost[i, j]))
        if len(curves) != len(ents):
            info["warnings"].append(f"{pn}: {len(curves)} curves vs {len(ents)} labels")
        pc = []
        for i, c in enumerate(curves):
            e, dist = assigned.get(i, (None, None))
            if e is None:
                info["warnings"].append(f"{pn}: unlabelled curve dropped"); continue
            if dist > 60:
                info["warnings"].append(f"{pn}: label {e['codes'] or e['D']} {dist:.0f} pt from curve end")
            Q = qa * c["x"] + qb
            V = pa["a"] * c["y"] + pa["b"]
            lab = "|".join(e["codes"]) if e["codes"] else f"D{e['D']}"
            code0 = e["codes"][0] if e["codes"] else None
            pc.append(dict(label=lab, codes=e["codes"], D=e["D"], Q=Q, V=V, solid=c["solid"], ymid=np.median(c["y"]),
                           x=c["x"], y=c["y"], D_table=TABLE_D.get((key, 4 if rpm < 2000 else 2, code0)) if code0 else None,
                           kw=code_kw(code0)))
        panel_curves[pn] = pc
    reconcile(panel_curves, info)
    for pn, pc in panel_curves.items():
        for c in pc:
            for q, v, so, px, py in zip(c["Q"], c["V"], c["solid"], c["x"], c["y"]):
                rows.append(dict(series=key, page=page.number + 1, title=name, rpm=rpm, panel=pn, label=c["label"],
                                 D_label=c["D"], Q_m3h=q, value=v, solid=bool(so), x=round(float(px), 2), y=round(float(py), 2)))
    # BEP markers and printed labels (H panel)
    pa = ax["panels"]["H"]
    hb = (ax["x0"], pa["y0"], ax["x1"], pa["y1"])
    marks = []
    for d in drs:
        r = d["rect"]
        round_ = all(it[0] == "c" for it in d["items"])
        if "f" in d["type"] and max(d.get("fill") or (1, 1, 1)) < 0.3 and 1.0 < r.width < 6.5 and 1.0 < r.height < 6.5 \
                and abs(r.width - r.height) < 0.6 and (r.width >= 1.5 or round_) \
                and hb[0] < r.x0 < hb[2] and hb[1] < r.y0 < hb[3]:
            c = ((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2)
            if all(np.hypot(c[0] - m[0], c[1] - m[1]) > 2 for m in marks):
                marks.append(c)
    etas = [s for s in S if s["horiz"] and ETA.match(s["t"]) and hb[0] <= s["cx"] <= hb[2] and hb[1] <= s["cy"] <= hb[3]]
    Hc = panel_curves.get("H", [])
    # one-to-one: markers <-> printed labels (distance), markers <-> curves (vertical distance at the marker)
    lab_of, cur_of = {}, {}
    if marks and etas:
        cost = np.array([[np.hypot(s["cx"] - mx, s["cy"] - my) for s in etas] for mx, my in marks])
        for i, j in zip(*linear_sum_assignment(cost)):
            if cost[i, j] < 30:
                lab_of[i] = (val(etas[j]), float(cost[i, j]))
    if marks and Hc:
        cost = np.full((len(marks), len(Hc)), 1e3)
        for i, (mx, my) in enumerate(marks):
            for j, c in enumerate(Hc):
                if c["x"].min() - 1 <= mx <= c["x"].max() + 1:
                    cost[i, j] = abs(np.interp(mx, c["x"], c["y"]) - my)
        for i, j in zip(*linear_sum_assignment(cost)):
            if cost[i, j] < 4:
                cur_of[i] = (Hc[j]["label"], float(cost[i, j]))
    beps = []
    for i, (mx, my) in enumerate(marks):
        lab, ld = lab_of.get(i, (None, np.inf))
        cur, cd = cur_of.get(i, (None, np.inf))
        beps.append(dict(Q=qa * mx + qb, H=pa["a"] * my + pa["b"], eta_label=lab, label_dist=ld, curve=cur, curve_dist=cd))
    info["bep"] = beps
    info["n_curves"] = {k: len(v) for k, v in panel_curves.items()}
    return info, rows


def run(key, pdf):
    doc = pymupdf.open(pdf)
    charts, rows = [], []
    for pno in range(doc.page_count):
        page = doc[pno]
        text = page.get_text()
        if key != "1710" and "9906" not in text:
            continue
        if key == "1710" and pno + 1 == 28:      # duplicate of page 29 (DATA_CARD)
            continue
        sp = spans(page)
        boxes = chart_boxes(key, page, sp)
        if not boxes:
            continue
        drs = page.get_drawings()
        for name, rpm, box in boxes:
            if key != "1710" and not re.search(r"\d{2,3}\s?-\s?\d{2,4}", name):
                continue  # range charts
            info, r = parse_chart(key, page, sp, drs, name, rpm, box)
            charts.append(info); rows += r
    return charts, rows


def main():
    keys = sys.argv[1:] or list(SERIES)
    out = ROOT / "data/interim"
    if keys == ["1710"]:
        charts, rows = run("1710", ROOT / "data/raw/xylem_1710/1710-series-50-hz-technical-brochure.pdf")
        suffix = "_1710check"
    else:
        charts, rows = [], []
        for k in keys:
            c, r = run(k, RAW / SERIES[k])
            charts += c; rows += r
            nw = sum(1 for x in c if x["warnings"])
            print(f"{k}: charts {len(c)}, curves(H) {sum(x.get('n_curves', {}).get('H', 0) for x in c)}, "
                  f"charts with warnings {nw}")
        suffix = ""
    pd.DataFrame(rows).to_csv(out / f"lowara_points{suffix}.csv", index=False)
    json.dump(charts, open(out / f"lowara_charts{suffix}.json", "w"), indent=1, default=float)
    print(f"points {len(rows)}, charts {len(charts)}")


if __name__ == "__main__":
    main()
