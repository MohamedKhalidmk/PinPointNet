"""Rating-plate efficiency information per kept curve: hydraulic pump efficiency at BEP (eta_p) and MEI.

Regulation (EU) No 547/2012, Annex II, point 2 requires the minimum efficiency index (MEI) and the hydraulic pump
efficiency to be given in the product information, and point 1 requires the MEI on or near the rating plate
(https://legislation.gov.uk/eur/2012/547/annex/II/2020-01-31). The Lowara brochures say where each value is printed:
  e-NSC p. 39 and e-SH p. 26, items 1 and 6: "MEI values in specific tables on following page" and "Hydraulic pump
  efficiency with trimmed impeller: see eta_p and Ø columns in the tables in the Hydraulic performance section";
  e-LNE (50 Hz, Swedish) p. 26, same items. Rating plate legends (e-NSC, e-SH p. 9; e-LNE 60 Hz p. 9; e-XC p. 11)
  list "Hydraulic efficiency in best efficiency point (50 Hz)"; only the 547/2012 series also list the MEI.
The 1710 and HSC3 brochures mention neither (searched: no "MEI", "547/2012" or "hydraulic efficiency").

eta_p per curve (column eta_plate_pct):
  1. the eta_p column of the hydraulic performance table for the curve's model code and pole count
     (e-NSC, e-LNE: already in family_pumps.csv as eta_printed_table_pct; e-SH: read here, same row layout);
  2. otherwise the efficiency printed at the curve's best-efficiency marker on the chart (eta_printed_chart_pct),
     for the series whose rating plate carries the field (e-NSC, e-SH, e-LNE, e-XC);
  3. otherwise missing (all 1710 and HSC3 curves).
MEI per curve (columns mei, mei_censored): from the MEI table of the curve's pump size and pole count, first
  version column (NSC/NSCE, ESH/ESHE, LNEE), the second column when the first shows "---". "≥0,40" and ">0,70" are
  stored as 0.40 / 0.70 with mei_censored = 1 (a lower bound). Pages: e-NSC p. 40, e-SH p. 27 (drawn as graphics:
  every entry is "≥0,40", read from the rendered page), e-LNE 50 Hz p. 27. 60 Hz e-LNE curves take the 4-pole
  entry of their size (the plate MEI is stated for 50 Hz).
Note: in the curve labels (src/build/build_xylem_family.py) each efficiency curve is scaled so that its BEP equals
  the printed value (table first, chart label second). eta_plate_pct is therefore the label's own BEP efficiency
  wherever it is printed.
Output: data/interim/plate_info.csv, data/interim/mei_tables.csv. Run: .venv/bin/python -I src/extract/read_plate_info.py
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/xylem_lowara"
KEY = ["series", "page", "title", "curve_label"]
PLATE_ETA_SERIES = {"eNSC", "eSH", "eLNE", "eXC"}
ROW = re.compile(r"(\d{2,3}-\d{2,4}/\d+[A-Z]?)\*?\s+(\d+(?:,\d+)?)\s+(\d{2,3}(?:,\d)?)\s+(?:([^\d\s,])\s+)?(\d{2},\d)(?=\s)")
VAL = r"(≥\s?0,\d+|>\s?0,\d+|0,\d+|---)"


def esh_table():
    doc = pymupdf.open(RAW / "19100296u_esh-50hz_uk.pdf")
    rows = []
    for i, p in enumerate(doc):
        t = " ".join(p.get_text().split())
        if "PERFORMANCE TABLE" not in t.upper():
            continue
        pol = re.search(r"(\d)\s+POLES", t)
        for m in ROW.finditer(t):
            code, kw, d, sym, eta = m.groups()
            rows.append(dict(page=i + 1, poles=int(pol.group(1)), code=code, eta=float(eta.replace(",", "."))))
    return pd.DataFrame(rows).drop_duplicates(["poles", "code"])


def parse_mei(text, single_poles):
    """Rows 'size v1 v2' in text order. A size listed twice: first = 2-pole table, second = 4-pole table.
    A size listed once: pole count from single_poles(size) (read off the rendered page)."""
    hits = re.findall(r"(?:NSC2\s+)?(\d{2,3}-\d{3}(?:/[\d,]+)?)\s+" + VAL + r"\s+" + VAL, text)
    out, seen = [], {}
    for size, a, b in hits:
        base = size.split("/")[0]
        seen.setdefault(base, []).append((size, a, b))
    for base, lst in seen.items():
        poles = [2, 4] if len(lst) >= 2 else [single_poles(base)]
        for (size, a, b), pl in zip([lst[0], lst[-1]] if len(lst) >= 2 else lst, poles):
            out.append(dict(size=base, poles=pl, col1=a, col2=b))
    return pd.DataFrame(out)


def mei_value(a, b):
    v = a if a != "---" else b
    if v == "---":
        return np.nan, np.nan
    num = float(re.sub(r"[≥>\s]", "", v).replace(",", "."))
    return num, float(v[0] in "≥>")


def mei_tables():
    nsc = pymupdf.open(RAW / "191002951_nsc-50hz_en.pdf")[39].get_text()
    nsc = re.sub(r"NSC2 32-250\s+---\s+---", "", " ".join(nsc.split()))           # two-impeller model: out of scope
    # sizes listed once on e-NSC p. 40: all in the 4-pole table except 100-316 (2-pole table only)
    N = parse_mei(nsc, lambda s: 2 if s == "100-316" else 4).assign(family_series="eNSC", page=40)
    lne = " ".join(pymupdf.open(RAW / "19100743m_k_07-2023_lne-50hz_sv-light.pdf")[26].get_text().split())
    # sizes listed once on e-LNE p. 27 are at the end of the 4-pole table
    L = parse_mei(lne, lambda s: 4).assign(family_series="eLNE", page=27)
    # e-SH p. 27 (graphics, read from the rendered page): every size, both pole counts, both columns "≥0,40"
    S = pd.DataFrame([dict(size=s, poles=pl, col1="≥0,40", col2="≥0,40") for s in
                      ["25-125", "25-160", "25-200", "25-250", "32-125", "32-160", "32-200", "32-250", "40-125",
                       "40-160", "40-200", "40-250", "50-125", "50-160", "50-200", "50-250", "65-160", "65-200",
                       "65-250", "80-160", "80-200", "80-250"] for pl in (2, 4)]).assign(family_series="eSH", page=27)
    M = pd.concat([N, L, S], ignore_index=True)
    M[["mei", "mei_censored"]] = [mei_value(a, b) for a, b in zip(M.col1, M.col2)]
    return M


def main():
    P = pd.read_csv(ROOT / "data/processed/family_pumps.csv", low_memory=False)
    P = P[P.kept].copy()
    poles = np.where(P.rpm < 2000, 4, 2)
    E = esh_table()
    esh = {(r.poles, r.code): r.eta for r in E.itertuples()}
    eta_tab = P.eta_printed_table_pct.copy()
    is_esh = P.family_series.eq("eSH")
    eta_tab[is_esh] = [esh.get((pl, c), np.nan) for pl, c in zip(poles[is_esh], P.model_code[is_esh])]
    on_plate = P.family_series.isin(PLATE_ETA_SERIES)
    P["eta_plate_pct"] = np.where(on_plate, eta_tab.fillna(P.eta_printed_chart_pct), np.nan)
    P["eta_plate_source"] = np.where(~on_plate, "not on plate", np.where(eta_tab.notna(), "performance table",
                                     np.where(P.eta_printed_chart_pct.notna(), "chart label at BEP marker", "missing")))
    M = mei_tables()
    mei = {(r.family_series, r.size, r.poles): (r.mei, r.mei_censored) for r in M.itertuples()}
    size = P.title.str.extract(r"(\d{2,3}-\d{3})")[0]
    vals = [mei.get((f, s, pl), (np.nan, np.nan)) for f, s, pl in zip(P.family_series, size, poles)]
    P["mei"], P["mei_censored"] = [v[0] for v in vals], [v[1] for v in vals]
    out = P[KEY + ["family_series", "rpm", "model_code", "eta_plate_pct", "eta_plate_source", "mei", "mei_censored"]]
    out.to_csv(ROOT / "data/interim/plate_info.csv", index=False)
    M.to_csv(ROOT / "data/interim/mei_tables.csv", index=False)
    d = P.groupby("family_series")
    cov = pd.DataFrame({"curves": d.size(), "designs": d.design_group.nunique(),
                        "eta_p (table)": d.eta_plate_source.apply(lambda s: int((s == "performance table").sum())),
                        "eta_p (chart label)": d.eta_plate_source.apply(lambda s: int((s == "chart label at BEP marker").sum())),
                        "MEI": d.mei.apply(lambda s: int(s.notna().sum())),
                        "MEI exact (not a bound)": d.mei_censored.apply(lambda s: int((s == 0).sum()))})
    print(cov.to_string())
    print(f"\ne-SH table rows read: {len(E)}; MEI table rows: {len(M)}")


if __name__ == "__main__":
    main()
