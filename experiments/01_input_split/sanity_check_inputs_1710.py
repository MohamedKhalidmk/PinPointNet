"""Stage 1 sanity check of the student / teacher input split on Xylem 1710.

Student (nameplate): Q_rated, H_rated, n, P_motor, D           (Egypt ablation: without D)
Teacher (training only): student inputs + full head curve H(Q) on the Q/Q_rated grid
Target: eta(Q) on the Q/Q_rated grid

Derived here (proposals in DATA_CARD §10):
  rated point  Q_rated = r * Q_BEP, r ~ U(0.8, 1.1), seed 0; H_rated read from the curve
  P_motor      smallest IEC standard rating >= max shaft power on the drawn curve
Writes experiments/01_input_split/sanity_inputs_1710.csv and prints the checks.
"""
import numpy as np
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IEC_KW = [0.12, 0.18, 0.25, 0.37, 0.55, 0.75, 1.1, 1.5, 2.2, 3, 4, 5.5, 7.5, 11, 15, 18.5, 22, 30, 37, 45,
          55, 75, 90, 110, 132, 160, 200, 250, 315, 355, 400, 450, 500, 560]
GRID = np.round(np.arange(0.40, 1.101, 0.05), 2)  # Q/Q_rated output grid, always inside the drawn range
RHO_G = 1000 * 9.81


def interp(xs, ys, x):
    m = ~np.isnan(ys)
    if m.sum() < 2 or x < xs[m].min() or x > xs[m].max():
        return np.nan
    return float(np.interp(x, xs[m], ys[m]))


def main():
    pumps = pd.read_csv(ROOT / "data/processed/pumps.csv")
    curves = pd.read_csv(ROOT / "data/processed/curves.csv")
    trim = pd.read_csv(ROOT / "data/qc/independence_trim_1710_bypage.csv")
    rng = np.random.default_rng(0)
    key = ["size", "rpm", "D_mm"]
    rows = []
    for _, p in pumps.iterrows():
        cv = curves[(curves["size"] == p["size"]) & (curves.rpm == p.rpm) & (curves.D_mm == p.D_mm)].sort_values("q")
        q = cv.q.to_numpy()
        q_top = q[~np.isnan(cv.eta_pct.to_numpy())].max()  # last drawn point (some curves end before 1.1)
        r = rng.uniform(0.8, min(1.1, q_top))
        h_rated = interp(q, cv.H_m.to_numpy(), r)
        p_motor = next(k for k in IEC_KW if k >= p.P_max_kW)
        row = {"size": p["size"], "rpm": p.rpm, "D_mm": p.D_mm, "D_max_mm": p.D_max_mm,
               "is_full_diameter": p.is_full_diameter, "qc_eta_outlier": p.qc_eta_outlier,
               "r_rated_over_bep": r, "Q_rated": r * p.Q_bep_m3h, "H_rated": h_rated, "P_motor_kW": p_motor,
               "P_max_kW": p.P_max_kW, "eta_bep": p.eta_bep_pct,
               "eta_rated": interp(q, cv.eta_pct.to_numpy(), r)}
        for g in GRID:
            row[f"eta_{g:.2f}"] = interp(q, cv.eta_pct.to_numpy(), g * r)
            row[f"H_{g:.2f}"] = interp(q, cv.H_m.to_numpy(), g * r)
        rows.append(row)
    d = pd.DataFrame(rows)
    # calculated-trim flag by page (size, rpm); the column names come from the independence check output
    d = d.merge(trim, on=[c for c in ["size", "rpm"] if c in trim.columns], how="left", suffixes=("", "_trim"))
    d.to_csv(Path(__file__).resolve().parent / "sanity_inputs_1710.csv", index=False)

    eta_cols = [f"eta_{g:.2f}" for g in GRID]
    h_cols = [f"H_{g:.2f}" for g in GRID]
    print(f"curves {len(d)}, sizes {d['size'].nunique()}, speeds {sorted(d.rpm.unique())}")
    print(f"missing label points on grid: {int(d[eta_cols].isna().sum().sum())} of {d[eta_cols].size}; "
          f"missing H points: {int(d[h_cols].isna().sum().sum())}")

    # 1. Does the motor rating leak efficiency?  proxy = rho g Q H / P_motor at the rated point
    proxy = RHO_G * d.Q_rated / 3600 * d.H_rated / (d.P_motor_kW * 1000) * 100
    print(f"\n[1] motor-rating proxy eta = rho g Q H / P_motor: {proxy.min():.1f}-{proxy.max():.1f} %")
    print(f"    rated point beyond drawn curve: {int(d.H_rated.isna().sum())}")
    print(f"    corr(proxy, eta_rated) = {np.corrcoef(proxy, d.eta_rated)[0, 1]:.3f}; "
          f"P_motor/P_max = {(d.P_motor_kW / d.P_max_kW).median():.2f} median "
          f"({(d.P_motor_kW / d.P_max_kW).min():.2f}-{(d.P_motor_kW / d.P_max_kW).max():.2f}); "
          f"distinct P_motor values {d.P_motor_kW.nunique()}")

    # 2. Ambiguity: nearest neighbour in another family, in log-input space, with and without D
    def nn_gap(cols):
        x = np.log(d[cols].to_numpy(float))  # no NaN: rated point is always on the drawn curve
        x = (x - x.mean(0)) / x.std(0)
        y = d[eta_cols].to_numpy(float)
        out = []
        for i in range(len(d)):
            other = (d["size"] != d["size"].iloc[i]).to_numpy()
            j = np.where(other)[0][np.argmin(((x[other] - x[i]) ** 2).sum(1))]
            out.append((np.sqrt(((x[j] - x[i]) ** 2).sum()), np.nanmean(np.abs(y[j] - y[i]))))
        return np.array(out)

    for name, cols in [("student (Q,H,n,P,D)", ["Q_rated", "H_rated", "rpm", "P_motor_kW", "D_mm"]),
                       ("Egypt ablation (Q,H,n,P)", ["Q_rated", "H_rated", "rpm", "P_motor_kW"])]:
        g = nn_gap(cols)
        print(f"\n[2] {name}: nearest other-family neighbour, median input distance {np.median(g[:, 0]):.2f}, "
              f"median |d eta| {np.median(g[:, 1]):.1f} pts, 90th pct {np.percentile(g[:, 1], 90):.1f} pts")

    # 3. Within-family duplicates: same inputs, different labels?  (2900 vs 1450 and trims)
    dup = d.duplicated(subset=["Q_rated", "H_rated", "rpm", "P_motor_kW", "D_mm"]).sum()
    print(f"\n[3] exact duplicate student-input rows: {dup}")

    # 4. Teacher leakage: H(Q) on the Q/Q_rated grid with no power curve cannot give eta exactly.
    #    How much of the eta curve shape does the H shape explain, across families (linear fit, leave-family-out)?
    hs = d[h_cols].to_numpy(float) / d.H_rated.to_numpy()[:, None]
    es = d[eta_cols].to_numpy(float) - d.eta_rated.to_numpy()[:, None]
    ok = ~np.isnan(hs).any(1) & ~np.isnan(es).any(1)
    err_h, err_0 = [], []
    for s in d["size"].unique():
        tr = ok & (d["size"] != s).to_numpy()
        te = ok & (d["size"] == s).to_numpy()
        if te.sum() == 0:
            continue
        X = np.c_[np.ones(tr.sum()), hs[tr]]
        W, *_ = np.linalg.lstsq(X, es[tr], rcond=1e-6)
        err_h.append(np.abs(np.c_[np.ones(te.sum()), hs[te]] @ W - es[te]).mean())
        err_0.append(np.abs(es[tr].mean(0) - es[te]).mean())
    print(f"\n[4] eta-shape error, leave-family-out linear map: mean-shape only {np.mean(err_0):.2f} pts, "
          f"from H shape {np.mean(err_h):.2f} pts (H(Q) is informative but not an exact oracle if > ~0.2)")

    # 5. Group structure
    print(f"\n[5] families: {d['size'].nunique()}, curves per family {d.groupby('size').size().min()}-"
          f"{d.groupby('size').size().max()}; families with both speeds {int((d.groupby('size').rpm.nunique() == 2).sum())}")
    print(f"    D_max per family unique: {d.groupby('size').D_max_mm.nunique().max() == 1}; "
          f"overlap of D ranges across families at same rpm is expected (D alone does not identify the size)")


if __name__ == "__main__":
    main()
