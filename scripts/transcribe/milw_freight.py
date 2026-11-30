"""Milwaukee-to-Chicago freight equivalent for the terrain map, from lake rates to Buffalo.

    python3 scripts/transcribe/milw_freight.py

No printed Milwaukee-to-Chicago grain rate was found for 1886-1897 (grain did
not move that way in volume: both cities shipped east by lake). Both cities did
ship wheat to Buffalo by lake, and both Chambers printed the weekly rate. If
Milwaukee and Chicago wheat both price off Buffalo,

    P_MKE = P_BUF - f_MKE,  P_CHI = P_BUF - f_CHI  =>  P_MKE = P_CHI - (f_MKE - f_CHI)

so the hub's freight with freight_sign -1 is the differential d = f_MKE - f_CHI.

Inputs
  data/interim/freight/milwaukee_buffalo_lake_wheat.txt   read by eye (Milwaukee reports)
  data/interim/freight/chicago_buffalo_lake_wheat_weekly.csv (CBOT reports)
Outputs
  data/interim/freight/milwaukee_buffalo_lake_wheat_weekly.csv
  data/processed/freight_rates_milwaukee_chicago.csv  (columns of freight_rates_stpaul_chicago.csv)

Two rate types are written:
  'weekly lake differential via Buffalo'   in force for the 7 days ending on the
      Milwaukee week-ended date, when a Chicago weekly rate is printed within 4 days.
  'season median lake differential via Buffalo'  the median of that year's weekly
      differentials, in force for the whole calendar year, so that days outside the
      navigation season (when no lake rate is printed) still get a freight. This is
      an assumption, not a printed rate; the terrain map records which type it used.
Ranges ('low-high') are taken at their midpoint.
"""
import csv
import datetime as dt
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "data/interim/freight/milwaukee_buffalo_lake_wheat.txt"
CHI = ROOT / "data/interim/freight/chicago_buffalo_lake_wheat_weekly.csv"
WEEKLY = ROOT / "data/interim/freight/milwaukee_buffalo_lake_wheat_weekly.csv"
OUT = ROOT / "data/processed/freight_rates_milwaukee_chicago.csv"
URL = "https://hdl.handle.net/2027/{}"
HTID = {"umn_31951002235448w": "umn.31951002235448w", "umn_319510022354371": "umn.319510022354371",
        "umn_319510022354355": "umn.319510022354355", "osu_32435052573086": "osu.32435052573086"}
LB_PER_BU = 60


def mid(v):
    lo, _, hi = v.partition("-")
    return (float(lo) + float(hi or lo)) / 2


def read_milwaukee():
    rows, meta = [], None
    for line in open(SRC):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 2)
        if parts[0] == "S":
            sid, leaf, page, year = line.split()[1:]
            meta = {"source_id": sid, "leaf": int(leaf), "page": int(page)}
            continue
        note = parts[2] if len(parts) > 2 else ""
        rows.append({**meta, "week_ended": dt.date.fromisoformat(parts[0]), "printed": parts[1],
                     "rate": mid(parts[1]), "note": note})
    return rows


def read_chicago():
    out = []
    for r in csv.DictReader(open(CHI)):
        if r["rate_cents_per_bushel"]:
            out.append((dt.date.fromisoformat(r["week_ended"]), float(r["rate_cents_per_bushel"]), r))
    return out


def main():
    mke, chi = read_milwaukee(), read_chicago()
    with open(WEEKLY, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["week_ended", "origin", "destination", "mode", "commodity", "rate_printed",
                     "rate_cents_per_bushel", "source_id", "leaf", "page", "table", "note"])
        for r in mke:
            note = ("doubtful glyph: " + r["note"][1:].strip()) if r["note"].startswith("?") else r["note"]
            w.writerow([r["week_ended"], "Milwaukee, Wis.", "Buffalo, N.Y.", "lake", "wheat", r["printed"],
                        r["rate"], r["source_id"], r["leaf"], r["page"],
                        "Freights by lake and canal, To Buffalo, Wheat per bus.", note])
    weekly, by_year = [], defaultdict(list)
    for r in mke:
        near = [c for c in chi if abs((c[0] - r["week_ended"]).days) <= 4]
        if not near:
            continue
        c = min(near, key=lambda c: abs((c[0] - r["week_ended"]).days))
        d = round(r["rate"] - c[1], 4)
        weekly.append((r, c, d))
        by_year[r["week_ended"].year].append(d)
    cols = ["origin", "destination", "mode", "commodity", "effective_from", "effective_to", "rate_cents_per_100lb",
            "rate_cents_per_bushel", "rate_type", "source_id", "source_url", "leaf", "page", "table", "note"]
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r, c, d in weekly:
            we = r["week_ended"]
            note = (f"Milwaukee-Buffalo {r['printed']} (mid {r['rate']:g}) minus Chicago-Buffalo {c[1]:g} "
                    f"(CBOT week ended {c[0]}, {c[2]['source_id']} leaf {c[2]['leaf']})")
            w.writerow(["Milwaukee, Wis.", "Chicago, Ill.", "lake differential via Buffalo", "wheat",
                        we - dt.timedelta(days=6), we + dt.timedelta(days=1), round(d * 100 / LB_PER_BU, 4), d,
                        "weekly lake differential via Buffalo", r["source_id"], URL.format(HTID[r["source_id"]]),
                        r["leaf"], r["page"], "Freights by lake and canal, To Buffalo, Wheat per bus.", note])
        for y, ds in sorted(by_year.items()):
            m = round(statistics.median(ds), 4)
            sid = next(r["source_id"] for r, _, _ in weekly if r["week_ended"].year == y)
            leaf, page = next((r["leaf"], r["page"]) for r, _, _ in weekly if r["week_ended"].year == y)
            w.writerow(["Milwaukee, Wis.", "Chicago, Ill.", "lake differential via Buffalo", "wheat",
                        dt.date(y, 1, 1), dt.date(y + 1, 1, 1), round(m * 100 / LB_PER_BU, 4), m,
                        "season median lake differential via Buffalo", sid, URL.format(HTID[sid]), leaf, page,
                        "Freights by lake and canal, To Buffalo, Wheat per bus.",
                        f"median of {len(ds)} weekly differentials in {y}; assumed for the whole year, "
                        "including the closed season"])
    for y, ds in sorted(by_year.items()):
        print(f"{y}: {len(ds)} weeks matched, differential median {statistics.median(ds):+.3f}, "
              f"range {min(ds):+.3f} to {max(ds):+.3f} c/bu")


if __name__ == "__main__":
    main()
