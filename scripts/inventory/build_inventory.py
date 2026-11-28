"""Merge the HathiTrust and Internet Archive volume lists into sources/inventory.csv
(one row per exchange and report year, best available copy) and docs/inventory_matrix.md.

    python3 scripts/inventory/build_inventory.py data/interim/hathi_volumes.csv data/interim/ia_volumes.csv

Rows already in sources/inventory.csv with a `checked` date keep their manual
has_daily_futures / has_freight / notes values. Other rows take the screening result
(likely / possible / not found) from data/interim/content_signals.csv when present;
`unknown` means no page text was available.
"""
import csv, re, sys, os, collections, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exchanges import EXCHANGES

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INV = os.path.join(ROOT, "sources", "inventory.csv")
MATRIX = os.path.join(ROOT, "docs", "inventory_matrix.md")
COLS = ["exchange", "report_title", "report_year", "holder", "identifier", "url", "access",
        "has_daily_futures", "has_freight", "checked", "notes"]
CORE = ["CBOT", "MPLS", "MILW", "STL", "KC", "DLTH", "TOL", "CIN", "OMA"]
Y0, Y1 = 1848, 1940
# Commercial years: a two-year span on a single numbered volume is one report.
# Cincinnati's year ended Aug 31, so label by the end year; others by the start year.
END_YEAR_LABEL = {"CIN"}
SINGLE_VOL = re.compile(r"^\s*(v\.?\s*|V|no\.?\s*)?\d+(st|nd|rd|th)?\b(?![-,/]\d)", re.I)


def report_years(code, y0, y1, desc):
    y0, y1 = int(y0), int(y1)
    if y1 - y0 == 1 and SINGLE_VOL.search(desc or ""):
        return [y1 if code in END_YEAR_LABEL else y0], True
    return list(range(y0, y1 + 1)), False


def load(hathi_path, ia_path):
    copies = collections.defaultdict(list)  # (code, year) -> list of dicts
    undated = collections.Counter()
    for r in csv.DictReader(open(hathi_path)):
        if not r["year_start"]:
            undated[r["exchange"]] += 1
            continue
        ys, merged = report_years(r["exchange"], r["year_start"], r["year_end"], r["description"])
        for y in ys:
            copies[(r["exchange"], y)].append(dict(
                holder="HathiTrust", identifier=r["htid"], url=r["url"], title=r["title"],
                access="full" if r["access"] == "allow" else "limited",
                span=len(ys), desc=r["description"], merged=merged))
    for r in csv.DictReader(open(ia_path)):
        if not r["year_start"]:
            undated[r["exchange"]] += 1
            continue
        ys = list(range(int(r["year_start"]), int(r["year_end"]) + 1))
        for y in ys:
            copies[(r["exchange"], y)].append(dict(
                holder="Internet Archive", identifier=r["identifier"], url=r["url"], title=r["title"],
                access="full", span=len(ys), desc=r["volume"], merged=False,
                year_source=r["year_source"]))
    return copies, undated


def best(cs):
    # full view first, single-year volumes before bound runs, IA (downloadable PDFs) last tiebreak
    return sorted(cs, key=lambda c: (c["access"] != "full", c["span"], c["holder"] != "HathiTrust"))[0]


def main(hathi_path, ia_path):
    copies, undated = load(hathi_path, ia_path)
    manual = {}
    if os.path.exists(INV):
        for r in csv.DictReader(open(INV)):
            if r.get("checked"):
                manual[(r["exchange"], int(r["report_year"]))] = r
    rows = []
    for (code, y), cs in sorted(copies.items()):
        if not (Y0 <= y <= Y1):
            continue
        b = best(cs)
        n_full = len({c["identifier"] for c in cs if c["access"] == "full"})
        holders = sorted({c["holder"] for c in cs})
        notes = [f"{len({c['identifier'] for c in cs})} copies ({n_full} full view) at {', '.join(holders)}"]
        if b["span"] > 1:
            notes.append(f"best copy is a bound run ({b['desc']})")
        if b.get("merged"):
            notes.append(f"volume labelled '{b['desc']}', treated as one commercial-year report")
        if b.get("year_source") == "item_year":
            notes.append("year from IA item date, may be publication year")
        row = dict(exchange=code, report_title=b["title"], report_year=y, holder=b["holder"],
                   identifier=b["identifier"], url=b["url"], access=b["access"],
                   has_daily_futures="unknown", has_freight="unknown", checked="",
                   notes="; ".join(notes))
        if (code, y) in manual:
            m = manual.pop((code, y))
            row.update({k: m[k] for k in ("has_daily_futures", "has_freight", "checked")})
            row["notes"] = m["notes"] + " | " + row["notes"]
            if m["identifier"] != row["identifier"]:
                row.update({k: m[k] for k in ("report_title", "holder", "identifier", "url", "access")})
        rows.append(row)
    rows += list(manual.values())  # keep checked rows with no catalog match
    # Screening results from content_signals.py (page-heading keyword screen), for unchecked rows
    sig_path = os.path.join(ROOT, "data", "interim", "content_signals.csv")
    if os.path.exists(sig_path):
        sig = {r["identifier"]: r for r in csv.DictReader(open(sig_path))}
        for row in rows:
            s_ = sig.get(row["identifier"])
            if row["checked"] or not s_ or s_["error"]:
                continue
            row["has_daily_futures"] = s_["futures_screen"]
            row["has_freight"] = s_["freight_screen"]
            row["notes"] += (f"; text screen: {s_['daily_pages']} daily-market pages, "
                             f"{s_['futures_table_pages']} futures-price pages, {s_['freight_rate_pages']} freight-rate pages")
    rows.sort(key=lambda r: (r["exchange"], int(r["report_year"])))
    with open(INV, "w", newline="") as f:
        w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows(rows)

    # Matrix: F = full view, L = limited (search-only), . = none found
    by = {(r["exchange"], int(r["report_year"])): r["access"] for r in rows}
    codes = CORE + sorted({r["exchange"] for r in rows} - set(CORE))
    out = [f"# Annual report coverage by exchange and year\n",
           f"Generated {datetime.date.today()} by `scripts/inventory/build_inventory.py` from the HathiTrust "
           f"hathifile and the Internet Archive search API. `F` = at least one full-view copy, `L` = limited "
           f"(search only) copies only, `.` = none found. Content columns are in `sources/inventory.csv`.\n",
           "| Exchange | Years with full view | Years limited only | First-last year | Undated volumes |",
           "| --- | --- | --- | --- | --- |"]
    for c in codes:
        ys = sorted(y for (e, y) in by if e == c)
        if not ys: continue
        f_ = sum(by[(c, y)] == "full" for y in ys)
        out.append(f"| {c} ({EXCHANGES[c][0]}) | {f_} | {len(ys) - f_} | {ys[0]}-{ys[-1]} | {undated.get(c, 0)} |")
    out.append("\n```")
    decades = list(range(1840, Y1 + 1, 10))
    out.append("      " + "".join(f"{d:<11}" for d in decades))
    for c in codes:
        line = "".join(
            ("F" if by.get((c, y)) == "full" else "L" if by.get((c, y)) == "limited" else "." if y >= Y0 else " ")
            for d in decades for y in range(d, d + 10) if y <= Y1 or True)
        line = " ".join(line[i:i + 10] for i in range(0, len(line), 10))
        out.append(f"{c:<5} {line}")
    out.append("```\n")
    open(MATRIX, "w").write("\n".join(out))
    print(f"{len(rows)} exchange-years written")


if __name__ == "__main__":
    main(*sys.argv[1:3])
