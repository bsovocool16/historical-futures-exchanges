"""Duluth's lake freight disadvantage against Chicago at Buffalo, week by week.

    python3 scripts/freight/build_lake_differential.py

Duluth wheat did not go to Chicago: it went down the lakes to Buffalo (and on by
canal or rail to New York), the same market Chicago's lake wheat went to. Two
cargoes meeting at Buffalo put Duluth at

    Duluth price = Chicago price - (lake Duluth->Buffalo - lake Chicago->Buffalo)

so the freight that separates the two markets is the difference of the two lake
rates, not a Duluth-Chicago rate. For each week in
freight_rates_lake_duluth_buffalo.csv this takes the Chicago-Buffalo rate in force
on the Duluth week-ending date (freight_rates_lake_chicago_buffalo.csv) and writes
the difference to data/processed/freight_rates_lake_duluth_chicago_differential.csv
(same columns as freight_rates_stpaul_chicago.csv; freight_sign -1 on the terrain map).
Weeks with no Chicago rate in force are left out.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "data/processed"
COLS = ["origin", "destination", "mode", "commodity", "effective_from", "effective_to",
        "rate_cents_per_100lb", "rate_cents_per_bushel", "rate_type", "source_id", "source_url",
        "leaf", "page", "table", "note"]


def main():
    dl = list(csv.DictReader(open(P / "freight_rates_lake_duluth_buffalo.csv")))
    ch = list(csv.DictReader(open(P / "freight_rates_lake_chicago_buffalo.csv")))
    rows = []
    for d in dl:
        x = d["effective_from"]
        hit = [c for c in ch if c["effective_from"] <= x < c["effective_to"]]
        if not hit:
            continue
        c = hit[-1]
        diff = float(d["rate_cents_per_bushel"]) - float(c["rate_cents_per_bushel"])
        rows.append({
            "origin": "Duluth, Minn.", "destination": "Chicago, Ill.", "mode": "lake differential via Buffalo",
            "commodity": "wheat", "effective_from": d["effective_from"], "effective_to": d["effective_to"],
            "rate_cents_per_100lb": round(diff * 100 / 60, 3), "rate_cents_per_bushel": round(diff, 4),
            "rate_type": "lake differential at Buffalo (weekly)",
            "source_id": f"{d['source_id']}; {c['source_id']}",
            "source_url": f"{d['source_url']}; {c['source_url']}",
            "leaf": f"{d['leaf']}; {c['leaf']}", "page": f"{d['page']}; {c['page']}",
            "table": f"{d['table']}; {c['table']}",
            "note": (f"Duluth-Buffalo {float(d['rate_cents_per_bushel']):g} (week ending {d['effective_from']}) less "
                     f"Chicago-Buffalo {float(c['rate_cents_per_bushel']):g} (week ending {c['effective_from']}), "
                     "cents per bushel")})
    out = P / "freight_rates_lake_duluth_chicago_differential.csv"
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, COLS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} of {len(dl)} Duluth weeks matched -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
