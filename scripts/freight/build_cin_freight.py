"""Build the Cincinnati-Chicago freight differential, 1885-1901.

No Chicago-to-Cincinnati grain rate is printed in the Cincinnati Chamber of Commerce
reports (they give only rail rates on meats to New York). Cincinnati and Chicago both
shipped grain east under the trunk-line "percentage system": through rates between New
York and the Central Freight territory were set as a fixed percentage of the New
York-Chicago rate, Cincinnati at 87 per cent (ICC, Railways in the United States in 1902,
Part II, p. 42, IA cu31924092554231 leaf 47). That passage describes west-bound tariffs;
the text above Table XLIV (p. 78) says the method of constructing rates from points other
than Chicago applies to the east-bound grain table too, "from all competitive points east
of the Mississippi River to the seaboard". Applying 87 per cent east-bound is therefore an
assumption that follows the volume's own description, not a printed Cincinnati grain rate. So, for grain moving to the seaboard, a
bushel at Cincinnati was worth the Chicago price plus 13 per cent of the Chicago-New York
all-rail rate. That difference is what this file holds (freight_sign +1 in hubs.json:
implied Cincinnati = Chicago + freight).

Chicago-New York all-rail rates on wheat, cents per 100 lb, are from the same volume,
Table XLIV, p. 79 (leaf 84). Where the table splits wheat from other grain (footnotes),
the wheat rate is used; from 1899 the domestic (not export) rate is used.

Usage: python scripts/freight/build_cin_freight.py
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/processed/freight_rates_cincinnati_chicago.csv"
SHARE = 0.13  # 1 - 0.87
LBS_PER_BU = 60

# (effective_from, Chicago-NY all-rail wheat rate c/100lb, note)
RATES = [
    ("1885-11-23", 25, ""),
    ("1886-12-20", 30, ""),
    ("1887-03-23", 25, ""),
    ("1888-01-08", 27.5, ""),
    ("1888-03-08", 25, ""),
    ("1888-10-10", 20, ""),
    ("1888-12-15", 25, ""),
    ("1889-07-13", 20, ""),
    ("1889-08-01", 25, "wheat 25, corn 20 (footnotes 1, 2)"),
    ("1890-06-09", 22.5, "22.5 on all grain except corn and oats (footnote 4)"),
    ("1890-12-29", 25, ""),
    ("1892-05-09", 20, ""),
    ("1892-06-13", 22.5, ""),
    ("1892-10-10", 25, ""),
    ("1893-12-07", 20, ""),
    ("1893-12-17", 17.5, ""),
    ("1893-12-25", 15, ""),
    ("1894-01-01", 25, ""),
    ("1894-02-27", 20, ""),
    ("1894-11-12", 25, ""),
    ("1895-02-04", 20, ""),
    ("1895-06-25", 15, ""),
    ("1895-07-08", 20, ""),
    ("1896-07-15", 20, "flour and wheat 20, corn 15 (footnotes 6, 2)"),
    ("1897-10-15", 22.5, "flour/wheat/corn columns from 1897"),
    ("1898-01-01", 20, ""),
    ("1898-06-27", 18, ""),
    ("1898-11-10", 20, ""),
    ("1899-02-01", 17.5, "domestic; export 16 from Feb 1, 12 from Apr 7"),
    ("1899-04-18", 17, "domestic; export 12"),
    ("1899-09-18", 20, "domestic; export 14"),
    ("1899-11-01", 22, "domestic; export 20"),
    ("1900-03-05", 15, "domestic; export 13, 13.5 from Apr 2"),
    ("1900-11-01", 17.5, "domestic; export 16"),
    ("1901-06-01", 15, "domestic; export 13.5"),
]
END = "1901-10-21"

COLS = ["origin", "destination", "mode", "commodity", "effective_from", "effective_to",
        "rate_cents_per_100lb", "rate_cents_per_bushel", "rate_type", "source_id", "source_url",
        "leaf", "page", "table", "note"]


def main():
    rows = []
    for i, (start, rate, note) in enumerate(RATES):
        end = RATES[i + 1][0] if i + 1 < len(RATES) else END
        diff = SHARE * rate
        rows.append({
            "origin": "Cincinnati, Ohio", "destination": "Chicago, Ill.",
            "mode": "all-rail differential to New York (percentage system)",
            "commodity": "wheat", "effective_from": start, "effective_to": end,
            "rate_cents_per_100lb": round(diff, 4),
            "rate_cents_per_bushel": round(diff * LBS_PER_BU / 100, 4),
            "rate_type": "percentage-system differential (derived)",
            "source_id": "cu31924092554231",
            "source_url": "https://archive.org/details/cu31924092554231",
            "leaf": 84, "page": 79, "table": "Table XLIV",
            "note": (f"13% of Chicago-New York all-rail wheat rate {rate} c/100lb "
                     f"(Cincinnati 87% basis, p. 42)" + (f"; {note}" if note else "")),
        })
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
