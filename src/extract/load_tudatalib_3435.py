"""Loader for TU Darmstadt TUdatalib 3435 (Mueller et al. 2022, CC BY 4.0, DOI 10.48328/tudatalib-833).

Put the browser-downloaded files, unmodified, in data/raw/tudatalib_3435/:
  ReadMe.txt, standardised_chemical_pumps.csv, pressure_booster_pumps_for_buildings.csv

Model (Mueller et al. 2021, Optim. Eng. 22:643-686, Sec. 3.1):
  dp(q, n) = sum_{m=0..2} alpha_m * q^(2-m) * n^m
  p(q, n)  = sum_{m=0..3} beta_m  * q^(3-m) * n^m
  eta      = dp * q / p      (no efficiency column in the data)

The column names and units are not known until ReadMe.txt is read, so this script
first prints what it finds and stops. Fill COLUMN_MAP from the ReadMe, then rerun.
OPEN QUESTION to settle from the ReadMe: is p shaft power or electrical input power?
If electrical, eta is wire-to-water and must not be mixed with hydraulic eta labels.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/tudatalib_3435"
FILES = ["standardised_chemical_pumps.csv", "pressure_booster_pumps_for_buildings.csv"]

# Fill from ReadMe.txt: our name -> column name in the CSV (None = not yet known)
COLUMN_MAP = {"pump_id": None, "manufacturer": None, "n_nominal": None,
              "alpha0": None, "alpha1": None, "alpha2": None,
              "beta0": None, "beta1": None, "beta2": None, "beta3": None,
              "q_min": None, "q_max": None}
POWER_IS_SHAFT = None  # set True/False after reading the ReadMe


def inspect():
    if not RAW.exists():
        sys.exit(f"Missing {RAW}. Download the files in a browser (scripts are blocked by a bot check).")
    for f in ["ReadMe.txt", *FILES]:
        p = RAW / f
        print(f"{f}: {'found' if p.exists() else 'MISSING'}")
    for f in FILES:
        p = RAW / f
        if p.exists():
            sample = p.read_text(errors="replace")[:4000]
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
            reader = csv.reader(p.open(errors="replace"), dialect)
            header = next(reader)
            n = sum(1 for _ in reader)
            print(f"\n{f}: {n} rows, delimiter {dialect.delimiter!r}\ncolumns: {header}")


def main():
    if any(v is None for v in COLUMN_MAP.values()) or POWER_IS_SHAFT is None:
        inspect()
        sys.exit("\nCOLUMN_MAP / POWER_IS_SHAFT not filled yet: read ReadMe.txt, fill them in, rerun.")
    raise NotImplementedError("Curve building is written once the column meanings are confirmed.")


if __name__ == "__main__":
    main()
