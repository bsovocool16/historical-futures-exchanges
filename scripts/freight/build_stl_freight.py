"""Build the St. Louis-Chicago freight differential, 1885-1901.

Grain from St. Louis and from Chicago went east to the seaboard under the trunk-line
"percentage system". Rates from the Mississippi River (St. Louis) to New York were 116
per cent of the Chicago-New York rate (ICC, Railways in the United States in 1902, Part
II, IA cu31924092554231: p. 42, leaf 47, "St. Louis, Mo., 116 per cent"; and pp. 106-107,
on east-bound grain: "the rates eastward from the Mississippi River to the
seaboard are constructed upon a percentage basis of the Chicago rate; at present this
percentage is 116"). The p. 106 passage says 116 "at present" (1902); the p. 42 passage
says the differentials "may ... be considered as applicable to the entire period" since
1877. Using 116 for 1886-1900 follows that statement.

So a bushel of wheat bound for New York was worth 16 per cent of the Chicago-New York
all-rail rate less at St. Louis than at Chicago. That difference is what this file holds
(freight_sign -1 in hubs.json: implied St. Louis = Chicago - freight). It is a
differential, not the cost of shipping St. Louis to Chicago.

Chicago-New York all-rail wheat rates (c/100 lb) are the ones in build_cin_freight.py
(Table XLIV, p. 79, leaf 84).

Usage: python scripts/freight/build_stl_freight.py
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_cin_freight import RATES, END, COLS, LBS_PER_BU  # noqa: E402

OUT = ROOT / "data/processed/freight_rates_stlouis_chicago.csv"
SHARE = 0.16  # 1.16 - 1


def main():
    rows = []
    for i, (start, rate, note) in enumerate(RATES):
        end = RATES[i + 1][0] if i + 1 < len(RATES) else END
        diff = SHARE * rate
        rows.append({
            "origin": "St. Louis, Mo.", "destination": "Chicago, Ill.",
            "mode": "all-rail differential to New York (percentage system)",
            "commodity": "wheat", "effective_from": start, "effective_to": end,
            "rate_cents_per_100lb": round(diff, 4),
            "rate_cents_per_bushel": round(diff * LBS_PER_BU / 100, 4),
            "rate_type": "percentage-system differential (derived)",
            "source_id": "cu31924092554231",
            "source_url": "https://archive.org/details/cu31924092554231",
            "leaf": 84, "page": 79, "table": "Table XLIV",
            "note": (f"16% of Chicago-New York all-rail wheat rate {rate} c/100lb "
                     f"(St. Louis 116% basis, pp. 42, 106)" + (f"; {note}" if note else "")),
        })
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
