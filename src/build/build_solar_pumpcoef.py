"""Build curve tables from solaR `pumpCoef` (Grundfos SP submersibles, 50 Hz).

Input : data/interim/solar_pumpcoef.csv (exported from data/raw/solar_pumpcoef/pumpCoef.RData with Rscript)
Output: data/processed/solar_pumps.csv, data/processed/solar_curves.csv

Equations from the solaR documentation (man/pumpCoef.Rd, solaR 0.47, GPL-3):
  H   = a*f^2 + b*f*Q + c*Q^2        (f in Hz, Q in m3/h, H in m)
  eta = j*Q^2 + k*Q + l              (pump efficiency, fraction, 50 Hz)
Notes found on 2026-12-06:
  * eta coefficients are identical for every row of a Qn family, so there are only
    9 distinct pump efficiency curves (one per hydraulic family), not 124.
  * Families Qn=46 and Qn=60 have j=k=l=0 (no efficiency data); they are dropped here.
  * Curves are quadratic fits of Grundfos selection-tool data, not measurements.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "data/interim/solar_pumpcoef.csv"
F_HZ = 50.0
Q_REL = [round(0.30 + 0.05 * i, 2) for i in range(20)]  # Q/Qn grid, same spacing as the 1710 set


def main():
    rows = list(csv.DictReader(open(SRC)))
    pumps, curves = [], []
    for r in rows:
        a, b, c, j, k, l = (float(r[x]) for x in "abcjkl")
        qn, qmax = float(r["Qn"]), float(r["Qmax"])
        if j == k == l == 0:
            continue
        pid = f"SP{r['Qn']}-{r['stages']}"
        pumps.append({"family": "Grundfos SP (solaR)", "pump_id": pid, "hydraulic_family": f"SP{r['Qn']}",
                      "Qn_m3h": qn, "Qmax_m3h": qmax, "stages": int(r["stages"]),
                      "P_motor_W": int(r["Pmn"]), "H_shutoff_m": a * F_HZ ** 2,
                      "H_at_Qn_m": a * F_HZ ** 2 + b * F_HZ * qn + c * qn ** 2})
        for qr in Q_REL:
            q = qr * qn
            if q > qmax:
                continue
            curves.append({"pump_id": pid, "q_rel_rated": qr, "Q_m3h": q,
                           "H_m": a * F_HZ ** 2 + b * F_HZ * q + c * q ** 2,
                           "eta_pct": 100 * (j * q ** 2 + k * q + l)})
    out = ROOT / "data/processed"
    for name, data in (("solar_pumps.csv", pumps), ("solar_curves.csv", curves)):
        with open(out / name, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)
    fams = {p["hydraulic_family"] for p in pumps}
    print(f"{len(pumps)} pumps, {len(fams)} hydraulic families with efficiency data, {len(curves)} curve points")


if __name__ == "__main__":
    main()
