"""Build processed curve tables for the Xylem/Goulds Series 1710 (50 Hz) from the vector extraction.

Inputs : data/interim/xylem_1710_vector_points.csv, data/interim/xylem_1710_pages.json
Outputs: data/processed/curves.csv  (one row per curve x grid point)
         data/processed/pumps.csv   (one row per curve: size, rpm, impeller diameter)

Decisions (logged in data/DATA_CARD.md):
  * Page 28 is a near-duplicate of page 29 (same title "80x65-160 2900 rpm", same curves within
    0.12 m3/h; different drawing id); page 28 is dropped.
  * Page 35 (100x65-315 2900 rpm) prints "291" twice; by the diameter set of the same size on page 34 and
    by curve order, the second-highest curve is 325 mm. The label is corrected and flagged.
  * Efficiency target eta(Q) = rho g Q H / P from the head and power curves of the same diameter
    (rho = 1000 kg/m3, g = 9.81 m/s2). The brochure's printed iso-efficiency contours are kept as a
    separate validation column (pumps.csv: bep_label_printed) because they disagree by ~1-2 points
    near BEP (see data/qc/eta_consistency_1710*.csv).
  * Q_BEP = argmax of eta(Q) on the curve. Grid: q = Q/Q_BEP from 0.30 to 1.25 step 0.05 (20 points),
    restricted to the drawn flow range of the curve (no extrapolation; points outside are NaN).
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RHO, G = 1000.0, 9.81
QGRID = np.round(np.arange(0.30, 1.2501, 0.05), 2)
SRC = "data/raw/xylem_1710/1710-series-50-hz-technical-brochure.pdf"
SRC_URL = ("https://www.xylem.com/siteassets/brand/goulds-water-technology/resources/technical-brochure/"
           "1710-series-50-hz-technical-brochure.pdf")
DOWNLOADED = "2026-11-18"

pts = pd.read_csv(ROOT / "data/interim/xylem_1710_vector_points.csv")
meta = {p["page"]: p for p in json.load(open(ROOT / "data/interim/xylem_1710_pages.json"))}

# --- documented corrections -------------------------------------------------------------------
pts = pts[pts.page != 28].copy()                                   # duplicate page
fix = (pts.page == 35)
for q in ("H", "P"):
    sub = pts[fix & (pts.quantity == q) & (pts.D_mm == 291)]
    # two curves labelled 291: the one with larger values is 325 mm
    groups = []
    for _, g in sub.groupby((sub.Q_m3h.diff() < 0).cumsum()):
        groups.append(g)
    if len(groups) == 2:
        hi = max(groups, key=lambda g: g.value.median())
        pts.loc[hi.index, "D_mm"] = 325
pts["label_corrected"] = fix & (pts.D_mm == 325)


def curve(page, q, D):
    s = pts[(pts.page == page) & (pts.quantity == q) & (pts.D_mm == D)].sort_values("Q_m3h")
    return s.Q_m3h.to_numpy(), s.value.to_numpy()


rows, prow = [], []
for page in sorted(pts.page.unique()):
    m = meta[page]
    size, rpm = m["size"], m["rpm"]
    s_, d_, dn = (int(x) for x in size.replace("x", "-").split("-"))
    Ds = sorted(pts[(pts.page == page) & (pts.quantity == "H")].D_mm.dropna().unique())
    Dmax, Dmin = max(Ds), min(Ds)
    npsh_D = sorted(pts[(pts.page == page) & (pts.quantity == "NPSH")].D_mm.dropna().unique())
    for D in Ds:
        qH, H = curve(page, "H", D)
        qP, P = curve(page, "P", D)
        lo, hi = max(qH.min(), qP.min()), min(qH.max(), qP.max())
        qq = np.linspace(max(lo, 1e-6), hi, 4000)
        hh, pp = np.interp(qq, qH, H), np.interp(qq, qP, P)
        ee = RHO * G * (qq / 3600) * hh / (pp * 1000) * 100
        k = int(np.argmax(ee))
        qb, hb, eb, pb = qq[k], hh[k], ee[k], pp[k]
        has_npsh = D in npsh_D
        if has_npsh:
            qN, N = curve(page, "NPSH", D)
        prow.append(dict(
            family="Xylem/Goulds 1710", size=size, suction_DN=s_, discharge_DN=d_, nominal_impeller_mm=dn,
            rpm=rpm, freq_Hz=50, D_mm=int(D), D_max_mm=int(Dmax), D_min_mm=int(Dmin), trim_ratio=D / Dmax,
            is_full_diameter=bool(D == Dmax), Q_min_m3h=float(qH.min()), Q_max_m3h=float(min(qH.max(), qP.max())),
            Q_bep_m3h=qb, H_bep_m=hb, eta_bep_pct=eb, P_bep_kW=pb, H_shutoff_m=float(np.interp(0.0, qH, H)),
            P_max_kW=float(P.max()), has_npsh_curve=has_npsh,
            bep_label_printed=(max(m["eff_labels"]) if D == Dmax else np.nan),
            bep_marker_Q_m3h=(np.mean([b["Q"] for b in m["bep_marker"]]) if (D == Dmax and m["bep_marker"]) else np.nan),
            label_corrected=bool(page == 35 and D == 325),
            source_file=SRC, source_url=SRC_URL, source_page=page, downloaded=DOWNLOADED,
            extraction="PDF vector paths (PyMuPDF), axes calibrated on tick marks; eta = rho g Q H / P",
        ))
        for q in QGRID:
            Q = q * qb
            inside = (lo <= Q <= hi)
            rows.append(dict(
                family="Xylem/Goulds 1710", size=size, rpm=rpm, D_mm=int(D), is_full_diameter=bool(D == Dmax),
                q=q, Q_m3h=Q if inside else np.nan, H_m=float(np.interp(Q, qH, H)) if inside else np.nan,
                P_kW=float(np.interp(Q, qP, P)) if inside else np.nan,
                eta_pct=float(np.interp(Q, qq, ee)) if inside else np.nan,
                NPSHr_m=float(np.interp(Q, qN, N)) if (has_npsh and qN.min() <= Q <= qN.max()) else np.nan,
                source_page=page))

pumps = pd.DataFrame(prow)
curves = pd.DataFrame(rows)

# QC flag: eta_BEP of a diameter differs by > 3 points from the mean of its neighbouring diameters
pumps["qc_eta_outlier"] = False
for (size, rpm), g in pumps.groupby(["size", "rpm"]):
    g = g.sort_values("D_mm")
    e = g.eta_bep_pct.to_numpy()
    for i, idx in enumerate(g.index):
        nb = [e[j] for j in (i - 1, i + 1) if 0 <= j < len(e)]
        if abs(e[i] - np.mean(nb)) > 3.0:
            pumps.loc[idx, "qc_eta_outlier"] = True
flag = pumps.set_index(["size", "rpm", "D_mm"]).qc_eta_outlier
curves["qc_eta_outlier"] = [flag[(s, r, d)] for s, r, d in zip(curves["size"], curves.rpm, curves.D_mm)]
print("QC eta outliers:", pumps[pumps.qc_eta_outlier][["size", "rpm", "D_mm", "eta_bep_pct"]].round(2).to_dict("records"))
out = ROOT / "data/processed"
out.mkdir(parents=True, exist_ok=True)
pumps.to_csv(out / "pumps.csv", index=False)
curves.to_csv(out / "curves.csv", index=False)
print(f"pumps.csv: {len(pumps)} curves, {pumps['size'].nunique()} sizes, rpm counts {pumps.rpm.value_counts().to_dict()}")
print(f"curves.csv: {len(curves)} rows, eta non-NaN {curves.eta_pct.notna().sum()}")
print(pumps.groupby("size").rpm.apply(lambda s: sorted(s.unique())).to_string())
