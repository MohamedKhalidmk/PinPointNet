"""Validate the vector extraction against the known Xylem 1710 250x200-400 datasheet values.

Reference values come from mk's friend's Xylect datasheet (BRIEF.md section 5):
  size 250-200-400, 1450 rpm, impeller 429 mm (min 342 mm)
  BEP 222.93 l/s, 56.34 m, 89.15 %; shut-off head 65.09 m; max P2 163.77 kW; ISO 9906:2012

Efficiency from the curves:  eta = rho * g * Q * H / P   (rho = 1000 kg/m3, g = 9.81 m/s2).
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RHO, G = 1000.0, 9.81

ref = dict(Q_bep_m3h=222.93 * 3.6, H_bep=56.34, eta_bep=89.15, H_shutoff=65.09, P_max=163.77)

pts = pd.read_csv(ROOT / "data/interim/xylem_1710_vector_points.csv")
meta = {p["page"]: p for p in json.load(open(ROOT / "data/interim/xylem_1710_pages.json"))}
sel = pts[(pts.page == 54) & (pts.D_mm == 429)]
H = sel[sel.quantity == "H"].sort_values("Q_m3h")
P = sel[sel.quantity == "P"].sort_values("Q_m3h")


def interp(df, q):
    return float(np.interp(q, df.Q_m3h.values, df.value.values))


q = ref["Q_bep_m3h"]
h_at = interp(H, q)
p_at = interp(P, q)
eta_at = RHO * G * (q / 3600) * h_at / (p_at * 1000) * 100

# curve-derived BEP: maximise eta over the common Q range
qq = np.linspace(max(H.Q_m3h.min(), P.Q_m3h.min(), 1), min(H.Q_m3h.max(), P.Q_m3h.max()), 2000)
hh = np.interp(qq, H.Q_m3h, H.value)
pp = np.interp(qq, P.Q_m3h, P.value)
ee = RHO * G * (qq / 3600) * hh / (pp * 1000) * 100
k = int(np.argmax(ee))

bep_marker = meta[54]["bep_marker"]
rows = [
    ("Shut-off head H(Q=0) [m]", ref["H_shutoff"], interp(H, 0.0)),
    ("Head at datasheet BEP flow [m]", ref["H_bep"], h_at),
    ("BEP marker Q [m3/h]", ref["Q_bep_m3h"], bep_marker[0]["Q"] if bep_marker else np.nan),
    ("BEP marker H [m]", ref["H_bep"], bep_marker[0]["H"] if bep_marker else np.nan),
    ("Max power on 429 mm curve [kW]", ref["P_max"], float(P.value.max())),
    ("eta at datasheet BEP flow, from H & P curves [%]", ref["eta_bep"], eta_at),
    ("Max eta of derived eta(Q) curve [%]", ref["eta_bep"], float(ee[k])),
    ("Q at max derived eta [m3/h]", ref["Q_bep_m3h"], float(qq[k])),
]
df = pd.DataFrame(rows, columns=["check", "datasheet", "extracted"])
df["abs_err"] = df.extracted - df.datasheet
df["rel_err_%"] = 100 * df.abs_err / df.datasheet
pd.set_option("display.width", 160)
print(df.to_string(index=False, float_format=lambda v: f"{v:9.3f}"))
print("\nbrochure iso-efficiency label at BEP marker: max label on page =", max(meta[54]["eff_labels"]))
out = ROOT / "data/qc/validation_1710_checkpump.csv"
out.parent.mkdir(exist_ok=True)
df.to_csv(out, index=False)
print("written", out.relative_to(ROOT))
