"""Minneapolis deviation from Chicago under a Duluth-route freight basis.

    python3 scripts/analysis/mpls_duluth_route.py

Country wheat paid the same rate to Minneapolis or to Duluth: the railroads
treated the two as common points (Minneapolis 1893 report, Secretary's review,
coo.31924096326149 p. 19-20; ICC "Railways in the US in 1902", IA
cu31924092554231, Table CLVIII, rates "to St. Paul or Duluth"). So a bushel
bound for the East could reach Duluth for the same freight as Minneapolis and
then go by lake. On that route the Minneapolis-equivalent cost of reaching the
Chicago market is the Duluth lake differential (Duluth-Buffalo minus
Chicago-Buffalo), the same freight series the map uses for Duluth.

Takes MPLS rows of data/processed/terrain_deviation.csv, joins the DLTH freight
used on the same day, and recomputes deviation = MPLS - (Chicago - lake
differential). Writes data/processed/mpls_deviation_duluth_route.csv.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "data/processed"


def main():
    t = pd.read_csv(P / "terrain_deviation.csv", dtype={"contract_month": str})
    lake = (t[t.hub == "DLTH"][["date", "freight", "freight_basis"]]
            .drop_duplicates("date").rename(columns={"freight": "lake_differential",
                                                      "freight_basis": "lake_basis"}))
    m = t[t.hub == "MPLS"].merge(lake, on="date")
    m["implied_duluth_route"] = m.chicago - m.lake_differential
    m["deviation_duluth_route"] = m.local - m.implied_duluth_route
    cols = ["date", "contract_month", "local", "chicago", "freight", "deviation",
            "lake_differential", "lake_basis", "implied_duluth_route", "deviation_duluth_route"]
    out = m[cols].rename(columns={"freight": "rail_tariff", "deviation": "deviation_rail_tariff"})
    out.to_csv(P / "mpls_deviation_duluth_route.csv", index=False)
    s = out.assign(year=out.date.str[:4]).groupby("year").agg(
        n=("date", "size"), lake=("lake_differential", "median"),
        dev_rail_tariff=("deviation_rail_tariff", "median"),
        dev_duluth_route=("deviation_duluth_route", "median"),
        share_above=("deviation_duluth_route", lambda v: (v > 0).mean()))
    print(s.round(2).to_string())


if __name__ == "__main__":
    main()
