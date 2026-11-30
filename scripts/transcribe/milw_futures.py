"""Build daily_prices_<source_id>.csv for Milwaukee from hand transcriptions.

    python3 scripts/transcribe/milw_futures.py data/interim/transcriptions/milw_1897.txt

The Milwaukee Chamber of Commerce tables print each futures cell as a daily
range 'low a high' with stacked fractions. The cells were read by eye from the
page images (crops with row numbers from scripts/transcribe/crop_rows.py) and
typed into a plain text file, one line per table row:

    # comment
    S <source_id> <hathitrust id> <year>      volume header
    P <pdf page> <printed page>              page the following rows are on
    G <grade>                                contract grade (default 'No. 2 spring')
    C <contract month label>                 column heading as printed (May, July, Sept., Dec.);
                                             several futures columns side by side: 'C May | July'
    M <yyyy-mm>                              month of the rows that follow
    <row> <day> <value> [note]               row = row index on the crop sheet

With k columns a row line carries k values. A note that starts with 'N:' (or
'?N:') applies only to the N-th column (1-based); otherwise to the whole row.

value: 'low-high' or a single price, or '-' for no quote. An evident misprint is
written 'printed>used' (e.g. '71e-82h>71e-72h'): the price columns get the
corrected value and the note records what was printed, as for the Chicago
volumes. Misprints without one clear correction are kept as printed. Fractions are
letters: e=1/8 q=1/4 t=3/8 h=1/2 f=5/8 r=3/4 s=7/8 (so 83q-84s = 83 1/4 a 84 7/8).
A note starting with '?' marks a doubtful glyph; any other note is copied to
the output (e.g. 'printed 82 1/2, probably 72 1/2': the value is kept as printed).

Checks (written to data/interim/transcriptions/<source_id>_checks.csv):
  calendar  the printed day is a weekday of that month (no Sundays), days increase
  range     high >= low and high - low <= 5 cents
  jump      a day's low moves > 3 cents from both neighbours while they agree
  chicago   Milwaukee minus Chicago (same delivery month, range midpoints) departs
            > 2.5 cents from that contract's median difference
"""
import csv
import datetime as dt
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FR = {"e": .125, "q": .25, "t": .375, "h": .5, "f": .625, "r": .75, "s": .875}
MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
PRICE = re.compile(r"^(\d{2,3})([eqthfrs])?$")
FRAC_TXT = {.125: "1/8", .25: "1/4", .375: "3/8", .5: "1/2", .625: "5/8", .75: "3/4", .875: "7/8"}


def price(tok):
    m = PRICE.match(tok)
    if not m:
        raise ValueError(f"bad price {tok!r}")
    return int(m[1]) + (FR[m[2]] if m[2] else 0.0)


def show(v):
    def one(t):
        p = price(t)
        w, f = int(p), p - int(p)
        return f"{w} {FRAC_TXT[f]}" if f else str(w)
    lo, _, hi = v.partition("-")
    return one(lo) + (" a " + one(hi) if hi else "")


def contract_month(label, year, month):
    cm = MONTHS[label.lower().strip(".")[:3]]
    return f"{year if cm >= month else year + 1}-{cm:02d}"


def parse(path):
    meta, rows = {}, []
    page = printed = grade = label = month = None
    grade = "No. 2 spring"
    for ln, line in enumerate(open(path), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        tag, rest = line.split(None, 1) if " " in line else (line, "")
        if tag == "S":
            sid, htid, year = rest.split()
            meta = {"source_id": sid, "htid": htid, "year": int(year)}
        elif tag == "P":
            page, printed = map(int, rest.split())
        elif tag == "G":
            grade = rest
        elif tag == "C":
            label = [x.strip() for x in rest.split("|")]
        elif tag == "M":
            month = rest
        else:
            k = len(label)
            parts = line.split(None, 2 + k)
            r, day, vals = int(parts[0]), int(parts[1]), parts[2:2 + k]
            if len(vals) < k:
                raise ValueError(f"line {ln}: expected {k} values")
            note = parts[2 + k] if len(parts) > 2 + k else ""
            m_col = re.match(r"^(\??)(\d):\s*(.*)$", note)
            y, m = map(int, month.split("-"))
            for j, (lab, val) in enumerate(zip(label, vals), 1):
                if m_col:
                    n = m_col[1] + m_col[3] if int(m_col[2]) == j else ""
                else:
                    n = note
                printed_val, _, used = val.partition(">")
                rows.append({"line": ln, "first": j == 1, "pdf_page": page, "page": printed, "row": r,
                             "date": dt.date(y, m, day), "grade": grade, "label": lab, "val": used or val,
                             "printed_val": printed_val if used else None, "note": n})
    return meta, rows


def chicago(year):
    out = defaultdict(dict)
    for f in (ROOT / "data/processed").glob("daily_prices_*.csv"):
        for r in csv.DictReader(open(f)):
            if r["exchange"] != "CBOT" or r["market"] != "future" or not r["date"].startswith(str(year)):
                continue
            out[(r["date"], r["contract_month"])].setdefault(r["price_type"], float(r["price"]))
    mid = {}
    for k, v in out.items():
        if "range_low" in v and "range_high" in v:
            mid[k] = (v["range_low"] + v["range_high"]) / 2
        elif "quote" in v:
            mid[k] = v["quote"]
    return mid


def main(path):
    meta, rows = parse(path)
    sid = meta["source_id"]
    checks, prices = [], []
    prev = None
    for r in rows:
        d = r["date"]
        if r["first"]:
            if d.weekday() == 6:
                checks.append({**r, "check": "calendar", "detail": f"{d} is a Sunday"})
            if prev and d <= prev:
                checks.append({**r, "check": "calendar", "detail": f"{d} not after {prev}"})
            prev = d
        r["cm"] = contract_month(r["label"], d.year, d.month)
        if r["val"] == "-":
            continue
        lo_t, _, hi_t = r["val"].partition("-")
        lo = price(lo_t)
        hi = price(hi_t) if hi_t else None
        r["lo"], r["hi"] = lo, hi
        if hi is not None and not 0 <= hi - lo <= 5:
            checks.append({**r, "check": "range", "detail": f"low {lo} high {hi}"})
        note = r["note"]
        doubt = note.startswith("?")
        out_note = ["read by eye from page image"]
        if r.get("printed_val"):
            out_note.append(f"printed '{show(r['printed_val'])}'; evidently a misprint for '{show(r['val'])}'")
        if doubt:
            out_note.append("doubtful glyph: " + note[1:].strip())
        elif note:
            out_note.append(note)
        base = {"date": d.isoformat(), "exchange": "MILW", "commodity": "wheat", "grade": r["grade"], "market": "future",
                "contract_month": r["cm"], "contract_label": r["label"], "source_id": sid, "page": r["page"],
                "pdf_page": r["pdf_page"], "ocr_confidence": 0.5 if doubt else 1.0, "note": "; ".join(out_note)}
        if hi is None:
            prices.append({**base, "price_type": "quote", "price": lo})
        else:
            prices.append({**base, "price_type": "range_low", "price": lo})
            prices.append({**base, "price_type": "range_high", "price": hi})
    # jumps, per contract
    by = defaultdict(list)
    for r in rows:
        if "lo" in r:
            by[r["cm"]].append(r)
    for cm, rs in by.items():
        for a, b, c in zip(rs, rs[1:], rs[2:]):
            if abs(b["lo"] - a["lo"]) > 3 and abs(b["lo"] - c["lo"]) > 3 and abs(a["lo"] - c["lo"]) <= 3:
                checks.append({**b, "check": "jump", "detail": f"low {a['lo']} -> {b['lo']} -> {c['lo']}"})
    # Chicago comparison
    chi = chicago(meta["year"])
    diffs = defaultdict(list)
    for r in rows:
        if "lo" in r and (r["date"].isoformat(), r["cm"]) in chi:
            m = (r["lo"] + (r["hi"] if r["hi"] is not None else r["lo"])) / 2
            r["dchi"] = m - chi[(r["date"].isoformat(), r["cm"])]
            diffs[r["cm"]].append(r["dchi"])
    med = {k: statistics.median(v) for k, v in diffs.items()}
    for r in rows:
        if "dchi" in r and abs(r["dchi"] - med[r["cm"]]) > 2.5:
            checks.append({**r, "check": "chicago", "detail": f"MILW - CBOT {r['dchi']:+.2f} vs median {med[r['cm']]:+.2f} for {r['cm']}"})
    cols = ["date", "exchange", "commodity", "grade", "market", "contract_month", "contract_label", "price_type", "price",
            "source_id", "page", "pdf_page", "ocr_confidence", "note"]
    out = ROOT / f"data/processed/daily_prices_{sid}.csv"
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(sorted(prices, key=lambda p: (p["date"], p["contract_month"], p["price_type"])))
    cpath = ROOT / f"data/interim/transcriptions/{sid}_checks.csv"
    with open(cpath, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "contract_label", "pdf_page", "row", "check", "detail", "value", "note"])
        for c in checks:
            w.writerow([c["date"], c["label"], c["pdf_page"], c["row"], c["check"], c["detail"], c["val"], c["note"]])
    days = len({p["date"] for p in prices})
    print(f"{sid}: {len(prices)} prices on {days} days, {len(checks)} checks -> {out.name}")
    for k, v in sorted(diffs.items()):
        print(f"  {k}: n={len(v)} median MILW-CBOT {statistics.median(v):+.2f}")
    for c in checks:
        print("  ", c["date"], c["label"], f"p{c['pdf_page']} r{c['row']}", c["check"], c["detail"], c["note"])


if __name__ == "__main__":
    main(sys.argv[1])
