"""Internal consistency of efficiency in the Series 1710 brochure.

For each curve page and impeller diameter we compare two efficiency sources printed in the same chart:
  (a) eta_HP(Q) = rho g Q H(Q) / P(Q), from that diameter's head and power curves;
  (b) the printed iso-efficiency contour lines (dashed), where they cross that diameter's head curve.

Each dashed contour is one PDF drawing path. It is labelled with the nearest printed efficiency value
(see extract_xylem_1710.py). Crossings with a head curve = dash centroids within TOL pt of the head
polyline, clustered along Q. The page's highest label is the BEP value at the filled square marker.

Writes data/qc/eta_consistency_1710.csv and data/qc/eta_consistency_1710_summary.csv.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RHO, G, TOL = 1000.0, 9.81, 1.6

pts = pd.read_csv(ROOT / "data/interim/xylem_1710_vector_points.csv")
cont = pd.read_csv(ROOT / "data/interim/xylem_1710_contours.csv")
meta = {p["page"]: p for p in json.load(open(ROOT / "data/interim/xylem_1710_pages.json"))}


def eta_curve(H, P, n=3000):
    qq = np.linspace(max(H.Q_m3h.min(), P.Q_m3h.min(), 1.0), min(H.Q_m3h.max(), P.Q_m3h.max()), n)
    ee = RHO * G * (qq / 3600) * np.interp(qq, H.Q_m3h, H.value) / (np.interp(qq, P.Q_m3h, P.value) * 1000) * 100
    return qq, ee


rows, bep_rows = [], []
for page, m in meta.items():
    ax, ay = m["axes"]["H"]["x"], m["axes"]["H"]["y"]
    sub = pts[pts.page == page]
    cd = cont[cont.page == page]
    for D in sorted(sub[sub.quantity == "H"].D_mm.dropna().unique()):
        H = sub[(sub.quantity == "H") & (sub.D_mm == D)].sort_values("Q_m3h")
        P = sub[(sub.quantity == "P") & (sub.D_mm == D)].sort_values("Q_m3h")
        if H.empty or P.empty:
            continue
        qq, ee = eta_curve(H, P)
        hx = (H.Q_m3h.to_numpy() - ax["b"]) / ax["a"]
        hy = (H.value.to_numpy() - ay["b"]) / ay["a"]
        for cid, g in cd.groupby("cid"):
            C = g[["x", "y"]].to_numpy()
            d = np.min(np.hypot(C[:, None, 0] - hx[None, :], C[:, None, 1] - hy[None, :]), axis=1)
            near = C[d < TOL]
            if len(near) == 0:
                continue
            qn = np.sort(ax["a"] * near[:, 0] + ax["b"])
            groups = np.split(qn, np.where(np.diff(qn) > 6 * abs(ax["a"]))[0] + 1)
            for grp in groups:
                q = float(grp.mean())
                rows.append(dict(page=page, size=m["size"], rpm=m["rpm"], D_mm=D, cid=cid,
                                 level=float(g.level.iloc[0]), Q_m3h=q,
                                 eta_HP=float(np.interp(q, qq, ee)), eta_HP_max=float(ee.max()),
                                 Q_etaHP_max=float(qq[np.argmax(ee)])))
    # BEP marker check (max diameter = first H curve with highest shut-off head)
    if m.get("bep_marker") and m["eff_labels"]:
        Hs = sub[sub.quantity == "H"]
        Dmax = Hs.D_mm.max()
        H = Hs[Hs.D_mm == Dmax].sort_values("Q_m3h")
        P = sub[(sub.quantity == "P") & (sub.D_mm == Dmax)].sort_values("Q_m3h")
        qq, ee = eta_curve(H, P)
        b = m["bep_marker"][0]
        bep_rows.append(dict(page=page, size=m["size"], rpm=m["rpm"], D_max=Dmax, bep_label=max(m["eff_labels"]),
                             Q_marker=b["Q"], H_marker=b["H"], H_curve_at_marker=float(np.interp(b["Q"], H.Q_m3h, H.value)),
                             eta_HP_at_marker=float(np.interp(b["Q"], qq, ee)),
                             eta_HP_max=float(ee.max()), Q_etaHP_max=float(qq[np.argmax(ee)])))

df = pd.DataFrame(rows)
df["diff"] = df.eta_HP - df.level
df.to_csv(ROOT / "data/qc/eta_consistency_1710.csv", index=False)
bep = pd.DataFrame(bep_rows)
bep["diff_at_marker"] = bep.eta_HP_at_marker - bep.bep_label
bep["ratio_at_marker"] = bep.eta_HP_at_marker / bep.bep_label
bep.to_csv(ROOT / "data/qc/eta_consistency_1710_bep.csv", index=False)

print(f"contour crossings: {len(df)} on {df.page.nunique()} pages")
print("eta_HP - contour level [pts]: mean %.2f median %.2f sd %.2f p5 %.2f p95 %.2f"
      % (df["diff"].mean(), df["diff"].median(), df["diff"].std(), df["diff"].quantile(.05), df["diff"].quantile(.95)))
df["rel_pos"] = df.Q_m3h / df.Q_etaHP_max
for lo, hi in ((0, .7), (.7, .9), (.9, 1.1), (1.1, 9)):
    s = df[(df.rel_pos >= lo) & (df.rel_pos < hi)]["diff"]
    print(f"  Q/Q_bep in [{lo},{hi}): n={len(s):4d} mean diff {s.mean():5.2f}  sd {s.std():4.2f}")
print("\nBEP marker: eta_HP at marker - printed BEP label [pts]: mean %.2f median %.2f sd %.2f min %.2f max %.2f"
      % (bep.diff_at_marker.mean(), bep.diff_at_marker.median(), bep.diff_at_marker.std(), bep.diff_at_marker.min(), bep.diff_at_marker.max()))
print("ratio eta_HP/label at marker: median %.4f" % bep.ratio_at_marker.median())
print("BEP marker vs head curve: max |H_marker - H_curve| = %.3f m" % (bep.H_marker - bep.H_curve_at_marker).abs().max())
pd.set_option("display.width", 200)
print(bep[["page", "size", "rpm", "D_max", "bep_label", "eta_HP_at_marker", "diff_at_marker", "Q_marker", "Q_etaHP_max"]]
      .round(2).to_string(index=False))
