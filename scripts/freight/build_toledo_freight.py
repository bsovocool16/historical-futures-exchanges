"""Toledo-Chicago freight differential for the terrain map (freight_sign +1).

Under the trunk-line percentage system, all-rail rates from Toledo to New York were a fixed share of
the Chicago-New York rate: 78 per cent (Ripley, Railroads: Rates and Regulation, 1912, p. 373, table
"Basis ... Detroit, Toledo, Sandusky, Cleveland": 78 on 13 Apr 1876, 81.5 on 23 Jun 1879, 75.5 on
14 Apr 1880, 78 "present (1900)"). So wheat at Toledo saved 22 per cent of the Chicago-New York rate
on the way east, and the law of one price puts Toledo at Chicago + 0.22 x rate.

Chicago-New York all-rail grain rates come from ICC, Railways in the United States in 1902, part II,
Table XLIV, p. 79 (IA cu31924092554231, leaf n84), transcribed in
data/interim/freight/chicago_newyork_allrail_wheat_icc1902.csv.

Caveats (also in docs/toledo.md): these are published tariffs, which were often cut; when the
percentage moved from 75.5 back to 78 between 1880 and 1900 is not stated, so 78 is assumed for
1886-1900; lake shipment from Toledo to Buffalo is not modelled.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "data/interim/freight/chicago_newyork_allrail_wheat_icc1902.csv"
OUT = ROOT / "data/processed/freight_rates_toledo_chicago.csv"
PCT = 0.78
LBS_PER_BU = 60

COLS = ["origin", "destination", "mode", "commodity", "effective_from", "effective_to", "rate_cents_per_100lb",
        "rate_cents_per_bushel", "rate_type", "source_id", "source_url", "leaf", "page", "table", "note"]


def main():
    rows = list(csv.DictReader(SRC.open()))
    out = []
    for i, r in enumerate(rows):
        to = rows[i + 1]["effective_from"] if i + 1 < len(rows) else "1902-04-01"
        chi = float(r["rate_cents_per_100lb"])
        diff100 = round(chi * (1 - PCT), 3)
        out.append({
            "origin": "Toledo, Ohio", "destination": "Chicago, Ill.", "mode": "all-rail differential to New York (percentage system)",
            "commodity": "wheat", "effective_from": r["effective_from"], "effective_to": to,
            "rate_cents_per_100lb": diff100, "rate_cents_per_bushel": round(diff100 * LBS_PER_BU / 100, 3),
            "rate_type": "percentage-system differential (derived)",
            "source_id": "cu31924092554231; railroadsratesre1912ripl",
            "source_url": "https://archive.org/details/cu31924092554231; https://archive.org/details/railroadsratesre1912ripl",
            "leaf": "n84; n400", "page": "79; 373", "table": "Table XLIV; trunk-line basis percentages",
            "note": f"Chicago-New York all rail {chi:g} c/100lb ({r['applies_to']}) x (1 - 0.78 Toledo basis)"
                    + (f"; {r['note']}" if r["note"] else ""),
        })
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        w.writerows(out)
    print(f"wrote {len(out)} rows to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
