"""Build Cincinnati weekly cash wheat prices from hand transcriptions.

The Cincinnati Chamber of Commerce printed no futures prices. Its annual reports give
"Quotations for No. 2 Red Winter Wheat ... at Cincinnati, on Tuesday of each week, in
three years", one page per report. This script reads the page transcriptions in
data/interim/transcriptions/cin_<report year>.txt and writes

  data/processed/daily_prices_<source_id>.csv   one file per report volume
  data/interim/transcriptions/cin_overlap_checks.csv   every date printed in two reports

Transcription format (see the files): header lines `source_id:`, `page:`, `pdf_page:`,
`basis:` (calendar or commercial) and `years:` (column headings in printed order), then one
line per table row: `MM-DD | col1 | col2 | col3`. The row label is the lead (first) column's
date. Cells:
  - `71`, `106` (cents), fractions as letters: e=1/8 q=1/4 t=3/8 h=1/2 f=5/8 r=3/4 s=7/8
  - `71@72h` is a printed range (low@high)
  - `+1d ` prefix: printed with "*", "No session of the Chamber. Quotations of the following day."
  - `*` or `†` prefix: printed "New" (first quotation for new-crop wheat)
  - `?` after a number: doubtful reading

Row dates. Row k of a column is the k-th Tuesday of that column's year, counted from the
first Tuesday on or after 1 January (calendar years, from 1892) or 1 September (commercial
years, to 1891-92), continuing past the year's end when the table has more rows than the
year has Tuesdays (the 1895 table's 53rd row for 1894 is 1 January 1895, and matches the 1895
column). This was checked against the holidays the reports mark with "*" (election days,
Christmas, New Year's Day, Washington's Birthday, 30 April 1889) and against the overlaps.
Exception: the 1885-86 column has 52 rows although that year has 53 Tuesdays; its "*" falls
on the row that is 13 October 1885 (Ohio's October state election) if the column starts on
8 September 1885, so it is taken to start there.

Where a date is printed in more than one report, the report in which that year is the lead
column is used, then the earlier report. Disagreements are listed in the checks file.

Usage: python scripts/transcribe/cin_weekly.py
"""
import csv
import datetime as dt
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TX = ROOT / "data/interim/transcriptions"
OUT = ROOT / "data/processed"
FRAC = {"e": 0.125, "q": 0.25, "t": 0.375, "h": 0.5, "f": 0.625, "r": 0.75, "s": 0.875}
START_OVERRIDE = {"1885-86": dt.date(1885, 9, 8)}
COLS = ["date", "exchange", "commodity", "grade", "market", "contract_month", "contract_label",
        "price_type", "price", "source_id", "page", "pdf_page", "ocr_confidence", "note"]


def first_tuesday(d):
    return d + dt.timedelta((1 - d.weekday()) % 7)


def column_start(label):
    if label in START_OVERRIDE:
        return START_OVERRIDE[label]
    if "-" in label:
        return first_tuesday(dt.date(int(label[:4]), 9, 1))
    return first_tuesday(dt.date(int(label), 1, 1))


def num(s):
    m = re.fullmatch(r"(\d+)([eqthfrs]?)(\??)", s)
    if not m:
        raise ValueError(f"bad number {s!r}")
    return int(m.group(1)) + FRAC.get(m.group(2), 0), bool(m.group(3))


def parse_cell(cell):
    notes, doubt = [], False
    shift = 0
    if cell.startswith("+1d "):
        shift, cell = 1, cell[4:]
        notes.append("no session on Tuesday; quotation of the following day")
    if cell[:1] in "*†":
        cell = cell[1:]
        notes.append("marked New (new-crop wheat)")
    parts = cell.split("@")
    vals = []
    for p in parts:
        v, d = num(p)
        vals.append(v)
        doubt |= d
    if doubt:
        notes.append("doubtful reading")
    return vals, shift, notes, doubt


def read_file(path):
    meta, rows = {}, []
    for line in path.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        m = re.match(r"(source_id|page|pdf_page|basis|years):\s*(.*)", line)
        if m:
            meta[m.group(1)] = m.group(2).strip()
            continue
        rows.append([c.strip() for c in line.split("|")])
    meta["years"] = meta["years"].split()
    return meta, rows


def main():
    obs = defaultdict(list)  # date -> list of observations
    for path in sorted(TX.glob("cin_[0-9]*.txt")):
        meta, rows = read_file(path)
        for ci, label in enumerate(meta["years"]):
            start = column_start(label)
            for k, row in enumerate(rows):
                if ci == 0:
                    expect = start + dt.timedelta(7 * k)
                    assert row[0] == f"{expect:%m-%d}", (path.name, row[0], expect)
                if len(row) <= ci + 1 or not row[ci + 1]:
                    continue
                vals, shift, notes, doubt = parse_cell(row[ci + 1])
                date = start + dt.timedelta(7 * k + shift)
                obs[date].append({
                    "vals": vals, "notes": notes, "doubt": doubt, "lead": ci == 0,
                    "report": path.stem, "meta": meta, "label": label,
                })

    by_source = defaultdict(list)
    checks = []
    for date in sorted(obs):
        cands = sorted(obs[date], key=lambda o: (not o["lead"], o["report"]))
        best = cands[0]
        if len(cands) > 1:
            for o in cands[1:]:
                checks.append({"date": date.isoformat(), "used": best["report"],
                               "used_value": "@".join(f"{v:g}" for v in best["vals"]),
                               "other": o["report"],
                               "other_value": "@".join(f"{v:g}" for v in o["vals"]),
                               "agree": best["vals"] == o["vals"]})
        m = best["meta"]
        sid = m["source_id"]
        types = ["quote"] if len(best["vals"]) == 1 else ["range_low", "range_high"]
        note = "; ".join(["read by eye from page image", f"column {best['label']}"] + best["notes"])
        for t, v in zip(types, best["vals"]):
            by_source[sid].append({
                "date": date.isoformat(), "exchange": "CIN", "commodity": "wheat",
                "grade": "No. 2 red winter", "market": "cash", "contract_month": "",
                "contract_label": "No. 2 Red Winter Wheat (Tuesday quotation)", "price_type": t,
                "price": v, "source_id": sid, "page": m["page"], "pdf_page": m["pdf_page"],
                "ocr_confidence": 0.5 if best["doubt"] else 1.0, "note": note,
            })

    for sid, rows in sorted(by_source.items()):
        p = OUT / f"daily_prices_{sid}.csv"
        with open(p, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            w.writeheader()
            w.writerows(rows)
        dates = sorted({r["date"] for r in rows})
        print(f"{p.relative_to(ROOT)}: {len(dates)} Tuesdays {dates[0]}..{dates[-1]}, {len(rows)} prices")
    with open(TX / "cin_overlap_checks.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["date", "used", "used_value", "other", "other_value", "agree"])
        w.writeheader()
        w.writerows(checks)
    bad = [c for c in checks if not c["agree"]]
    print(f"{len(obs)} dates; {len(checks)} overlapping readings, {len(bad)} disagree")
    for c in bad:
        print("  ", c)


if __name__ == "__main__":
    main()
