"""Read impeller diameter, motor kW and printed hydraulic efficiency per model from the e-NSC / e-LNE
"hydraulic performance tables".

Row layout (text order): [NSC2|NSCF] <code e.g. 40-200/110A> <motor kW> <Ø STD mm> [<Ø bronze mm> | -] [full/trim symbol] <eta %> <H values...>
The first diameter column (standard materials) is used. Output: data/interim/lowara_tables.csv
"""
import re
from pathlib import Path

import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parents[2]
FILES = {"eNSC": "191002951_nsc-50hz_en.pdf", "eLNE50": "19100743m_k_07-2023_lne-50hz_sv-light.pdf",
         "eLNE60": "191017201_c_w05-2020_lne-60hz_en.pdf"}
ROW = re.compile(r"(?:(NSC2|NSCF)\s+)?(\d{2,3}-\d{2,4}/\d+[A-Z]?)\*?\s+(\d+(?:,\d+)?)\s+(\d{2,3}(?:,\d)?)\s+"
                 r"(?:(\d{2,3}(?:,\d)?|-)\s+)?(?:([^\d\s,])\s+)?(\d{2},\d)(?=\s)")
f = lambda s: float(s.replace(",", "."))


def main():
    rows = []
    for key, fn in FILES.items():
        doc = pymupdf.open(ROOT / "data/raw/xylem_lowara" / fn)
        for i, p in enumerate(doc):
            t = " ".join(p.get_text().split())
            if not re.search(r"(PERFORMANCE TABLE|PERFORMANCE RANGE|PRESTANDA)", t, re.I):
                continue
            pol = re.search(r"(\d)\s+POL", t)
            for m in ROW.finditer(t):
                pre, code, kw, d1, d2, sym, eta = m.groups()
                rows.append(dict(series=key, page=i + 1, poles=int(pol.group(1)) if pol else None,
                                 prefix=pre or "", code=code, motor_kW=f(kw), D_mm=f(d1),
                                 D_bronze_mm=f(d2) if d2 and d2 != "-" else None,
                                 full_diameter=(sym in ("", "l")) if sym else None, eta_table_pct=f(eta)))
    T = pd.DataFrame(rows).drop_duplicates(["series", "poles", "prefix", "code"])
    T.to_csv(ROOT / "data/interim/lowara_tables.csv", index=False)
    print(T.groupby(["series", "poles"]).size().to_string())
    print("D range", T.D_mm.min(), T.D_mm.max(), "eta range", T.eta_table_pct.min(), T.eta_table_pct.max())


if __name__ == "__main__":
    main()
