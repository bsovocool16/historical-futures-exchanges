"""Build weekly lake freight CSVs from hand transcriptions.

Each data/interim/freight/lake_<origin>_<dest>_<year>.txt holds one season:
  # <source_id> leaf <n> page <p>
  MM-DD <rate> [<high>] [| note]   week ending date, cents per bushel (wheat); two numbers = printed range low@high
Weeks printed with no wheat quote are left out.

Writes data/processed/freight_rates_lake_<origin>_<dest>.csv with the columns of
freight_rates_stpaul_chicago.csv. A week's rate holds from its week-ending date until the next
quoted week (capped at 14 days, so gaps and the closed season stay empty). Ranges are kept in
the note and the midpoint is the rate. 60 lb per bushel of wheat.

Usage: python3 scripts/freight/build_lake_freight.py chicago buffalo
"""
import csv, datetime, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLACES = {"chicago": "Chicago, Ill.", "buffalo": "Buffalo, N.Y.", "duluth": "Duluth, Minn."}
TABLES = {"chicago": "Grain freights by lake (wheat, to Buffalo)",
          "duluth": "Lake freights on wheat, Duluth to Buffalo"}
COLS = ["origin", "destination", "mode", "commodity", "effective_from", "effective_to",
        "rate_cents_per_100lb", "rate_cents_per_bushel", "rate_type", "source_id", "source_url",
        "leaf", "page", "table", "note"]


def url(source_id):
    if source_id.startswith(("chi.", "coo.", "umn.")):
        return f"https://hdl.handle.net/2027/{source_id}"
    return f"https://archive.org/details/{source_id}"


def main(origin, dest):
    rows = []
    for f in sorted((ROOT / "data/interim/freight").glob(f"lake_{origin}_{dest}_*.txt")):
        year = int(re.search(r"_(\d{4})\.txt$", f.name).group(1))
        lines = f.read_text().splitlines()
        m = re.match(r"#\s*(\S+)\s+leaf\s+(\d+)\s+page\s+(\d+)\s*(.*)", lines[0])
        source_id, leaf, page, hdr_note = m.groups()
        hdr_note = hdr_note.lstrip("| ").strip()
        weeks = []
        for ln in lines[1:]:
            ln, _, extra = ln.partition("|")
            ln = ln.split("#")[0].strip()
            if not ln:
                continue
            md, *vals = ln.split()
            d = datetime.date.fromisoformat(f"{year}-{md}")
            weeks.append((d, [float(v) for v in vals], extra.strip()))
        for i, (d, v, extra) in enumerate(weeks):
            nxt = weeks[i + 1][0] if i + 1 < len(weeks) else None
            end = nxt if nxt and (nxt - d).days <= 14 else d + datetime.timedelta(days=7)
            bu = sum(v) / len(v)
            note = f"week ending {d}; printed {v[0]:g}@{v[1]:g}, midpoint used" if len(v) == 2 else f"week ending {d}"
            if extra:
                note += "; " + extra
            if hdr_note:
                note += "; " + hdr_note
            rows.append({
                "origin": PLACES[origin], "destination": PLACES[dest], "mode": "lake",
                "commodity": "wheat", "effective_from": d.isoformat(), "effective_to": end.isoformat(),
                "rate_cents_per_100lb": round(bu * 100 / 60, 3), "rate_cents_per_bushel": bu,
                "rate_type": "reported current rate (weekly)", "source_id": source_id,
                "source_url": url(source_id), "leaf": leaf, "page": page,
                "table": TABLES.get(origin, ""), "note": note})
    out = ROOT / f"data/processed/freight_rates_lake_{origin}_{dest}.csv"
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, COLS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} weeks -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
