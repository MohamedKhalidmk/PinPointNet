"""Build the deduplicated Xylem-family dataset: 1710 + e-XC + e-SH + e-NSC + e-LNE + HSC3.

Inputs : data/processed/pumps.csv, curves.csv               (1710, built by build_xylem_1710_dataset.py)
         data/interim/lowara_points.csv, lowara_charts.json   (extract_lowara.py)
         data/interim/lowara_tables.csv                       (parse_lowara_tables.py)
         data/interim/hsc3_points.csv, hsc3_charts.json       (extract_hsc3.py)
Outputs: data/processed/family_pumps.csv   one row per curve (pump design x speed x impeller trim)
         data/processed/family_curves.csv  one row per curve x grid point (q = Q/Q_BEP, 0.30..1.25)
         data/processed/family_designs.csv one row per hydraulic design: kept/dropped, duplicate of, group id
         data/qc/family_qc.txt           QC summary

Rules (see DATA_CARD section 11):
  * eta(Q) shape = rho g Q H / P from the extracted head and power curves.
  * eta level = printed best-efficiency label where one exists for that curve (Lowara chart label at the BEP marker;
    else the e-NSC/e-LNE table value); the H/P peak is kept as a check (eta_hp_bep_pct). 1710: printed label exists
    only for the largest diameter; every curve of that chart is scaled by the same printed/H-P ratio. HSC3: no printed
    values; level = H/P, checked against the chart's iso-efficiency contours.
  * QC drop: |H/P peak - printed label| > 3 points (Lowara, 1710), or contour check > 3 points (HSC3).
  * Designs: one per size code (all trims and speeds). Duplicate designs (max-trim curves within 3 % after
    affinity scaling to 2900 rpm, same nominal impeller, same pump type) are merged and only one is kept:
    1710 > e-XC > e-SH > e-NSC > e-LNE > HSC3; within a series the first size code in sort order.
"""
import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parents[2]
RG = 1000 * 9.81
QGRID = np.round(np.arange(0.30, 1.2501, 0.05), 2)
ORDER = ["1710", "eXC", "eSH", "eNSC", "eLNE", "HSC3"]
FAM = {"eNSC": "eNSC", "eSH": "eSH", "eXC": "eXC", "eLNE50": "eLNE", "eLNE60": "eLNE", "HSC3": "HSC3", "1710": "1710"}
TYPE = {"eXC": "double-suction split case", "HSC3": "double-suction split case"}
SRC = {"eNSC": "data/raw/xylem_lowara/191002951_nsc-50hz_en.pdf", "eSH": "data/raw/xylem_lowara/19100296u_esh-50hz_uk.pdf",
       "eXC": "data/raw/xylem_lowara/19100362u-exc-50hz-uk.pdf",
       "eLNE50": "data/raw/xylem_lowara/19100743m_k_07-2023_lne-50hz_sv-light.pdf",
       "eLNE60": "data/raw/xylem_lowara/191017201_c_w05-2020_lne-60hz_en.pdf", "HSC3": "data/raw/xylem_bg/bx-560g.pdf",
       "1710": "data/raw/xylem_1710/1710-series-50-hz-technical-brochure.pdf"}
DROP_PTS = 3.0
DUP_PCT = 3.0


def size_key(series, title):
    if series == "1710":
        return title
    if series == "HSC3":
        return "HSC3 " + title
    m = re.search(r"(NSC2|NSCF|NSC|ESH|LNE|XC)\s*(\d{2,3})\s?-\s?(\d{2,4})", title)
    return f"{m.group(1)} {m.group(2)}-{m.group(3)}" if m else None


def nominal_impeller(key):
    m = re.search(r"-(\d{2,4})$", key)
    if m:
        return int(m.group(1))
    m = re.search(r"x(\d+)[A-Z]*$", key)        # HSC3 inch code, e.g. 6x8x12M
    return round(int(m.group(1)) * 25.4)


def motor_from_code(code):
    """Lowara model code suffix -> motor kW: /11 = 1.1, /15 = 1.5, /22 = 2.2, /750 = 75, /1100 = 110, /02 = 0.25."""
    if not code:
        return np.nan
    m = re.search(r"/(\d+)", code)
    if not m:
        return np.nan
    s = m.group(1)
    small = {"01": 0.18, "02": 0.25, "03": 0.37, "05": 0.55, "07": 0.75}
    if s in small:
        return small[s]
    return int(s) / 10


def curve_arrays(g):
    g = g.sort_values("Q_m3h")
    g = g[np.r_[True, np.diff(g.Q_m3h.to_numpy()) > 1e-9]]
    return g.Q_m3h.to_numpy(), g.value.to_numpy()


def build_new():
    pts = pd.concat([pd.read_csv(ROOT / "data/interim/lowara_points.csv"), pd.read_csv(ROOT / "data/interim/hsc3_points.csv")])
    charts = json.load(open(ROOT / "data/interim/lowara_charts.json")) + json.load(open(ROOT / "data/interim/hsc3_charts.json"))
    cmeta = {(c["series"], c["page"], c["title"]): c for c in charts}
    T = pd.read_csv(ROOT / "data/interim/lowara_tables.csv")
    T["prefix"] = T.prefix.fillna("")
    tab = {(r.series, r.poles, r.prefix, r.code): r for r in T.itertuples()}
    prow, crow = [], []
    for (series, page, title, rpm, label), g in pts.groupby(["series", "page", "title", "rpm", "label"]):
        c = cmeta.get((series, page, title), {})
        if "H" not in set(g.panel) or "P" not in set(g.panel):
            prow.append(dict(series=series, page=page, title=title, rpm=rpm, curve_label=label, drop_reason="no H or no P curve"))
            continue
        qH, H = curve_arrays(g[g.panel == "H"])
        qP, P = curve_arrays(g[g.panel == "P"])
        lo, hi = max(qH.min(), qP.min(), 1e-6), min(qH.max(), qP.max())
        if hi - lo < 0.2 * qH.max():
            prow.append(dict(series=series, page=page, title=title, rpm=rpm, curve_label=label, drop_reason="H and P ranges do not overlap"))
            continue
        qq = np.linspace(lo, hi, 2000)
        hh, pp = np.interp(qq, qH, H), np.interp(qq, qP, P)
        ee = RG * qq / 3600 * hh / (pp * 1000) * 100
        k = int(np.argmax(ee))
        code = label.split("|")[0] if "/" in label else None
        if code and code.endswith("/**"):
            # footnote curve: "**= 1.1 kW (/11) NSCS, ..." -> first listed motor code
            txt = " ".join(pymupdf.open(ROOT / SRC[series])[int(page) - 1].get_text().split())
            fm = re.search(r"\*\*\s*=\s*[\d,.]+\s*kW\s*\(/(\d+[A-Z]?)\)", txt)
            code = code.replace("**", fm.group(1)) if fm else None
        D = g.D_label.dropna().iloc[0] if g.D_label.notna().any() else np.nan
        D_source = "chart" if not np.isnan(D) else None
        poles = 4 if rpm < 2000 else 2
        prefix = (re.search(r"(NSC2|NSCF)", title) or [None, ""])[1] if series != "HSC3" else ""
        t = tab.get((series, poles, prefix or "", code)) if code else None
        eta_table = t.eta_table_pct if t is not None else np.nan
        if np.isnan(D) and t is not None:
            D, D_source = t.D_mm, "performance table"
        motor = t.motor_kW if t is not None else motor_from_code(code)
        bep = [b for b in c.get("bep", []) if b.get("curve") == label and b.get("eta_label")]
        eta_chart = bep[0]["eta_label"] if bep else np.nan
        q_marker = bep[0]["Q"] if bep else np.nan
        # two printed sources: the table value (tied to the model code) and the chart label at the BEP marker.
        # They agree within 1 point for most curves; when they disagree one association is wrong, and the one
        # closer to the H/P peak is used (flagged).
        printed_conflict = False
        if not np.isnan(eta_table) and not np.isnan(eta_chart) and abs(eta_table - eta_chart) > 1:
            printed_conflict = True
            printed = eta_table if abs(eta_table - ee[k]) <= abs(eta_chart - ee[k]) else eta_chart
        else:
            printed = eta_table if not np.isnan(eta_table) else eta_chart
        tc = c.get("trim_check", {}).get(label) if series == "HSC3" else None
        npsh = g[g.panel == "NPSH"]
        prow.append(dict(
            series=series, family_series=FAM[series], page=page, title=title, size_key=size_key(series, title),
            rpm=rpm, curve_label=label, model_code=code, D_mm=D, D_source=D_source, motor_kW_catalogue=motor,
            iso_grade=c.get("iso_grade") or "not stated", pump_type=TYPE.get(FAM[series], "end-suction / in-line"),
            Q_min_m3h=float(qH.min()), Q_max_m3h=float(hi), Q_bep_m3h=qq[k], H_bep_m=hh[k], P_bep_kW=pp[k],
            eta_hp_bep_pct=ee[k], eta_printed_chart_pct=eta_chart, eta_printed_table_pct=eta_table,
            eta_bep_pct=printed if not np.isnan(printed) else ee[k],
            printed_sources_disagree=printed_conflict,
            eta_source=("printed (table/chart disagree; closer to H/P)" if printed_conflict else
                        "printed table value" if not np.isnan(eta_table) else "printed chart label" if not np.isnan(eta_chart)
                        else "H/P (contour-checked)" if series == "HSC3" else "H/P (no printed value)"),
            bep_marker_Q_m3h=q_marker, H_shutoff_m=float(np.interp(0.0, qH, H)) if qH.min() <= 0.02 * qH.max() else np.nan,
            P_max_kW=float(P.max()), has_npsh_curve=bool(len(npsh)),
            contour_check_pts=tc[0] if tc else np.nan, contour_check_n=tc[1] if tc else 0,
            source_file=SRC[series], source_page=page, chart_id=c.get("chart_id") or c.get("impeller_no"),
        ))
        scale = prow[-1]["eta_bep_pct"] / ee[k]
        if npsh.empty:
            qN = None
        else:
            qN, N = curve_arrays(npsh)
        for q in QGRID:
            Q = q * qq[k]
            inside = lo <= Q <= hi
            crow.append(dict(series=series, page=page, title=title, rpm=rpm, curve_label=label, q=q,
                             Q_m3h=Q if inside else np.nan, H_m=float(np.interp(Q, qH, H)) if inside else np.nan,
                             P_kW=float(np.interp(Q, qP, P)) if inside else np.nan,
                             eta_hp_pct=float(np.interp(Q, qq, ee)) if inside else np.nan,
                             eta_pct=float(np.interp(Q, qq, ee)) * scale if inside else np.nan,
                             NPSHr_m=float(np.interp(Q, qN, N)) if qN is not None and qN.min() <= Q <= qN.max() else np.nan))
    return pd.DataFrame(prow), pd.DataFrame(crow)


def load_1710():
    p = pd.read_csv(ROOT / "data/processed/pumps.csv")
    c = pd.read_csv(ROOT / "data/processed/curves.csv")
    # chart-level printed/H-P ratio from the largest diameter of each page
    ratio = p[p.bep_label_printed.notna()].set_index("source_page").apply(lambda r: r.bep_label_printed / r.eta_bep_pct, axis=1)
    P = pd.DataFrame(dict(
        series="1710", family_series="1710", page=p.source_page, title=p["size"], size_key=p["size"], rpm=p.rpm,
        curve_label="D" + p.D_mm.astype(str), model_code=None, D_mm=p.D_mm, D_source="chart", motor_kW_catalogue=np.nan,
        iso_grade="3B", pump_type="end-suction / in-line", Q_min_m3h=p.Q_min_m3h, Q_max_m3h=p.Q_max_m3h,
        Q_bep_m3h=p.Q_bep_m3h, H_bep_m=p.H_bep_m, P_bep_kW=p.P_bep_kW, eta_hp_bep_pct=p.eta_bep_pct,
        eta_printed_chart_pct=p.bep_label_printed, eta_printed_table_pct=np.nan,
        eta_bep_pct=p.eta_bep_pct * p.source_page.map(ratio).fillna(1.0),
        eta_source=np.where(p.bep_label_printed.notna(), "printed chart label",
                            np.where(p.source_page.map(ratio).notna(), "H/P scaled by chart's printed/H-P ratio", "H/P (no printed value)")),
        bep_marker_Q_m3h=p.bep_marker_Q_m3h, H_shutoff_m=p.H_shutoff_m, P_max_kW=p.P_max_kW, has_npsh_curve=p.has_npsh_curve,
        contour_check_pts=np.nan, contour_check_n=0, source_file=p.source_file, source_page=p.source_page, chart_id=None,
        qc_eta_outlier_1710=p.qc_eta_outlier, label_corrected_1710=p.label_corrected))
    c = c.rename(columns={"size": "title"})
    c["series"] = "1710"; c["page"] = c.source_page; c["curve_label"] = "D" + c.D_mm.astype(str)
    c["eta_hp_pct"] = c.eta_pct
    c["eta_pct"] = c.eta_pct * c.page.map(ratio).fillna(1.0)
    return P, c[["series", "page", "title", "rpm", "curve_label", "q", "Q_m3h", "H_m", "P_kW", "eta_hp_pct", "eta_pct", "NPSHr_m"]]


def design_signatures(P, C):
    """Max-trim H and P curves per (design, speed), affinity-scaled to 2900 rpm."""
    sig = {}
    for (key, rpm, page, title), g in P[P.drop_reason.isna()].groupby(["size_key", "rpm", "page", "title"]):
        top = g.loc[g.H_bep_m.idxmax()]
        c = C[(C.series == top.series) & (C.page == top.page) & (C.title == top.title) & (C.curve_label == top.curve_label)].dropna(subset=["Q_m3h"])
        if len(c) < 5:
            continue
        f = 2900.0 / rpm
        sig[(key, rpm, page)] = (top.family_series, c.Q_m3h.to_numpy() * f, c.H_m.to_numpy() * f ** 2, c.P_kW.to_numpy() * f ** 3)
    return sig


def dist(a, b):
    _, qa, ha, pa = a; _, qb, hb, pb = b
    lo, hi = max(qa.min(), qb.min()), min(qa.max(), qb.max())
    span = min(np.ptp(qa), np.ptp(qb))
    if span <= 0 or hi - lo < 0.6 * span:
        return np.inf
    g = np.linspace(lo, hi, 40)
    h1, h2, p1, p2 = np.interp(g, qa, ha), np.interp(g, qb, hb), np.interp(g, qa, pa), np.interp(g, qb, pb)
    return 100 * max(np.median(np.abs(h1 - h2) / ((h1 + h2) / 2)), np.median(np.abs(p1 - p2) / ((p1 + p2) / 2)))


def main():
    Pn, Cn = build_new()
    P1, C1 = load_1710()
    P = pd.concat([P1, Pn], ignore_index=True)
    C = pd.concat([C1, Cn], ignore_index=True)
    if "drop_reason" not in P:
        P["drop_reason"] = np.nan
    # QC drops
    gap = (P.eta_hp_bep_pct - P.eta_bep_pct).where((P.series != "1710") & P.eta_source.fillna("").str.startswith("printed"))
    gap1710 = (P.eta_hp_bep_pct - P.eta_printed_chart_pct).where(P.series == "1710")
    P["qc_gap_pts"] = gap.fillna(gap1710)
    bad = P.drop_reason.isna() & (P.qc_gap_pts.abs() > DROP_PTS) & (P.series != "1710")
    P.loc[bad, "drop_reason"] = "H/P peak differs from printed label by > 3 points"
    bad = P.drop_reason.isna() & (P.series == "HSC3") & (P.contour_check_pts > DROP_PTS)
    P.loc[bad, "drop_reason"] = "contour check > 3 points"
    # designs and duplicates
    sig = design_signatures(P, C)
    keys = sorted({k[0] for k in sig})
    fam = {k: next(v[0] for kk, v in sig.items() if kk[0] == k) for k in keys}
    typ = lambda k: "DS" if fam[k] in ("eXC", "HSC3") else "ES"
    par = {k: k for k in keys}

    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    edges = []
    items = list(sig.items())
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            (ka, ra, _), a = items[i]; (kb, rb, _), b = items[j]
            if ka == kb or typ(ka) != typ(kb):
                continue
            ia, ib = nominal_impeller(ka), nominal_impeller(kb)
            if max(ia, ib) / min(ia, ib) > 1.02:
                continue
            d = dist(a, b)
            if d <= DUP_PCT:
                edges.append((ka, ra, kb, rb, d))
                x, y = f(ka), f(kb)
                if x != y:
                    par[x] = y
    rank = lambda k: (ORDER.index(fam[k]), k)
    D = []
    for k in keys:
        root = f(k)
        members = sorted([m for m in keys if f(m) == root], key=rank)
        D.append(dict(size_key=k, series=fam[k], design_group=members[0], kept=(k == members[0]),
                      duplicate_of=None if k == members[0] else members[0], n_members=len(members),
                      members="; ".join(members), nominal_impeller_mm=nominal_impeller(k), pump_type=typ(k)))
    D = pd.DataFrame(D)
    # e-LNE: also keep only designs that are new (user decision); already implied by the ranking above
    dupset = set(D[~D.kept].size_key)
    P.loc[P.drop_reason.isna() & P.size_key.isin(dupset), "drop_reason"] = "duplicate design (kept elsewhere)"
    P["design_group"] = P.size_key.map(dict(zip(D.size_key, D.design_group))).fillna(P.size_key)
    P.loc[P.drop_reason.isna() & P.size_key.notna() & ~P.size_key.isin(set(D.size_key)), "drop_reason"] = "no usable max-trim signature"
    P["kept"] = P.drop_reason.isna()
    out = ROOT / "data/processed"
    P.to_csv(out / "family_pumps.csv", index=False)
    key = ["series", "page", "title", "curve_label"]
    kept = P[P.kept][key].assign(_k=1)
    C = C.merge(kept, on=key, how="left")
    C["kept"] = C._k.eq(1); C = C.drop(columns="_k")
    C.to_csv(out / "family_curves.csv", index=False)
    D.to_csv(out / "family_designs.csv", index=False)
    pd.DataFrame(edges, columns=["design_a", "rpm_a", "design_b", "rpm_b", "D_pct"]).to_csv(ROOT / "data/qc/family_duplicate_edges.csv", index=False)
    report(P, D)


def report(P, D):
    lines = []
    w = lines.append
    w("Xylem family dataset QC (build_xylem_family.py)")
    w(f"curves extracted: {len(P)}; kept: {int(P.kept.sum())}")
    w("\ndrop reasons:\n" + P[~P.kept].groupby(["family_series", "drop_reason"]).size().to_string())
    k = P[P.kept]
    w("\nper series (kept):")
    t = k.groupby("family_series").agg(designs=("design_group", "nunique"), charts=("page", lambda s: s.size), curves=("curve_label", "size"),
                                       speeds=("rpm", lambda s: sorted(s.unique())), D_known=("D_mm", lambda s: int(s.notna().sum())),
                                       printed_label=("eta_source", lambda s: int(s.str.startswith("printed").sum())),
                                       gap_median=("qc_gap_pts", "median"), gap_abs_p90=("qc_gap_pts", lambda s: s.abs().quantile(.9)))
    t["charts"] = k.groupby("family_series").apply(lambda g: g[["page", "title", "rpm"]].drop_duplicates().shape[0])
    w(t.round(2).to_string())
    w("\nISO grade per kept curve:\n" + k.groupby(["family_series", "iso_grade"]).size().to_string())
    for name, sub in [("FULL SET", k), ("WITHOUT e-XC", k[k.family_series != "eXC"])]:
        w(f"\n{name}: designs {sub.design_group.nunique()}, curves {len(sub)}, eta_BEP mean {sub.eta_bep_pct.mean():.1f} "
          f"(range {sub.eta_bep_pct.min():.1f}-{sub.eta_bep_pct.max():.1f}), Q_BEP range {sub.Q_bep_m3h.min():.1f}-{sub.Q_bep_m3h.max():.0f} m3/h, "
          f"H_BEP range {sub.H_bep_m.min():.1f}-{sub.H_bep_m.max():.0f} m, share 1710 {np.mean(sub.series == '1710') * 100:.0f} %")
    w("\nduplicate designs dropped:\n" + D[~D.kept][["size_key", "duplicate_of"]].to_string(index=False))
    txt = "\n".join(lines)
    (ROOT / "data/qc/family_qc.txt").write_text(txt)
    print(txt)


if __name__ == "__main__":
    main()
