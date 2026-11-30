"""Turn a hand-read table (data/interim/hand/<name>.txt) into daily_prices rows.

    python3 scripts/hand/build_hand_prices.py <layout.json> <hand.txt> [<ocr_cells.csv>]

The layout file gives what each column holds (same column specs as the OCR
pipeline: 'future|<grade>|<month label>|<open/high/low/close>', 'cash|<grade>|close',
'arrive|<grade>|close'); the hand file gives the cells. Writes
data/processed/daily_prices_<source_id>.csv and data/interim/hand/<name>_checks.csv:
  - calendar: the row's day must be a Monday-Saturday date of the month;
  - ohlc: open and close inside low-high;
  - jump: a move of more than 3c from the previous quoted day in a series;
  - spread: a cell whose spread to the same day's other quotes departs >= 1.5c from that
    pair's median over the month;
  - ocr: (if the pipeline's cells.csv is given) cells where the classifier read something else,
    as a second reading (most of these are OCR errors; the ones that are not are corrected).
Suffixes: A asked, B bid, S sellers, N nominal (noted); '!' doubtful print (noted); '?' unreadable (dropped).
"""
import csv
import datetime as dt
import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ocr"))
from hand_table import parse, to_ascii, value  # noqa: E402
from build_daily_record import contract_month, clean_price  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SUFFIX = {"A": "asked", "B": "bid", "S": "sellers", "N": "nominal"}
COLS = ["date", "exchange", "commodity", "grade", "market", "contract_month", "contract_label", "price_type",
        "price", "source_id", "page", "pdf_page", "ocr_confidence", "note"]


def main(cfg_path, hand_path, ocr_cells=None):
    cfg = json.load(open(cfg_path))
    pages = {p["month"]: p for p in cfg["pages"]}
    H = parse(hand_path)
    ocr = {}
    if ocr_cells:
        for r in csv.DictReader(open(ocr_cells)):
            ocr[(r["month"], int(r["row"]))] = r
    rows, checks = [], []
    for month, hp in sorted(H.items()):
        p = pages[month]
        year, mon = map(int, month.split("-"))
        for ri, vals in sorted(hp["rows"].items()):
            day = int(re.sub(r"\D", "", vals[0]))
            try:
                d = dt.date(year, mon, day)
                if d.weekday() == 6:
                    raise ValueError
            except ValueError:
                checks.append({"month": month, "row": ri, "col": 0, "date": "", "check": "calendar", "detail": f"day {vals[0]}"})
                continue
            for c, v in zip(hp["cols"][1:], vals[1:]):
                if v in ("-", "?"):
                    continue
                spec = p["columns"][c].split("|")
                note = ["read by hand from page image"]
                if v.endswith("!"):
                    v = v[:-1]
                    note.append("print faint or broken; reading doubtful")
                if v[-1] in SUFFIX:
                    note.append(SUFFIX[v[-1]])
                    v = v[:-1]
                ptype = spec[-1] if spec[-1] in ("open", "high", "low", "close") else "quote"
                kind = spec[0]
                grade = spec[1]
                if kind == "future":
                    market, label, cm = "future", spec[2], contract_month(spec[2], year, mon)
                elif kind == "arrive":
                    market, label, cm = "to arrive", "To arrive " + grade, ""
                else:
                    market, label, cm = "cash", "Cash " + grade, ""
                base = {"date": d.isoformat(), "exchange": cfg["exchange"], "commodity": cfg["commodity"], "grade": grade,
                        "market": market, "contract_month": cm, "contract_label": label, "source_id": cfg["source_id"],
                        "page": p["page"], "pdf_page": p["leaf"], "ocr_confidence": "", "_rc": (month, ri, c)}
                if "-" in v:  # a range printed for one price (e.g. the day's high '61¾-61⅞')
                    a, b = v.split("-")
                    lo = value(a)
                    hi = value(b) if value(b) is not None and value(b) > 20 else value(re.match(r"\d+", a).group(0) + b)
                    if lo is None or hi is None:
                        checks.append({"month": month, "row": ri, "col": c, "date": d.isoformat(), "check": "unparsed", "detail": v})
                        continue
                    for t, x in ((f"{ptype}_low" if ptype != "quote" else "range_low", lo),
                                 (f"{ptype}_high" if ptype != "quote" else "range_high", hi)):
                        rows.append({**base, "price_type": t, "price": x, "note": "; ".join(note + [f"printed {v}"])})
                else:
                    x = value(v)
                    if x is None:
                        checks.append({"month": month, "row": ri, "col": c, "date": d.isoformat(), "check": "unparsed", "detail": v})
                        continue
                    rows.append({**base, "price_type": ptype, "price": x, "note": "; ".join(note)})
                if ocr:
                    o = clean_price(ocr.get((month, ri), {}).get(f"c{c:02d}", ""))
                    h = to_ascii(vals[1 + hp["cols"][1:].index(c)]).rstrip("!BSN")
                    if o != h:
                        checks.append({"month": month, "row": ri, "col": c, "date": d.isoformat(), "check": "ocr",
                                       "detail": f"hand {h} / ocr {o}"})
    checks += value_checks(rows)
    out = ROOT / "data/processed" / f"daily_prices_{cfg['source_id']}.csv"
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r["date"], r["market"], r["grade"], r["contract_month"], r["price_type"])))
    ck = Path(hand_path).with_name(Path(hand_path).stem + "_checks.csv")
    with open(ck, "w", newline="") as f:
        w = csv.DictWriter(f, ["month", "row", "col", "date", "check", "detail"])
        w.writeheader()
        w.writerows(checks)
    n = defaultdict(int)
    for c in checks:
        n[c["check"]] += 1
    print(f"{len(rows)} prices -> {out.relative_to(ROOT)}; checks {dict(n)} -> {ck}")


def value_checks(rows):
    """ohlc, jump and spread checks over daily_prices rows (see the module docstring)."""
    checks = []
    # ohlc
    day_series = defaultdict(dict)
    for r in rows:
        day_series[(r["date"], r["grade"], r["contract_month"])][r["price_type"]] = r["price"]
    for (d, g, cm), s in day_series.items():
        lo = s.get("low", s.get("low_low"))
        hi = s.get("high", s.get("high_high"))
        if lo is None or hi is None:
            continue
        for t in ("open", "close", "open_low", "open_high"):
            if t in s and not lo <= s[t] <= hi:
                checks.append({"month": d[:7], "row": "", "col": "", "date": d, "check": "ohlc",
                               "detail": f"{g} {cm} {t} {s[t]} outside {lo}-{hi}"})
    # jumps and spreads on single-price series (close / quote)
    ser = defaultdict(dict)
    for r in rows:
        if r["price_type"] in ("close", "quote"):
            ser[(r["market"], r["grade"], r["contract_month"])][r["date"]] = r["price"]
    for k, s in ser.items():
        ds = sorted(s)
        for a, b in zip(ds, ds[1:]):
            if abs(s[b] - s[a]) > 3:
                checks.append({"month": b[:7], "row": "", "col": "", "date": b, "check": "jump",
                               "detail": f"{k}: {s[a]} on {a} -> {s[b]}"})
    keys = list(ser)
    for i, ka in enumerate(keys):
        for kb in keys[i + 1:]:
            common = sorted(set(ser[ka]) & set(ser[kb]))
            by_m = defaultdict(list)
            for d in common:
                by_m[d[:7]].append(d)
            for m, ds in by_m.items():
                if len(ds) < 8:
                    continue
                sp = [ser[ka][d] - ser[kb][d] for d in ds]
                med = statistics.median(sp)
                for d, x in zip(ds, sp):
                    if abs(x - med) >= 1.5:
                        checks.append({"month": m, "row": "", "col": "", "date": d, "check": "spread",
                                       "detail": f"{ka[1]} {ka[0]} {ka[2]} - {kb[1]} {kb[0]} {kb[2]} = {x:+.3f}, month median {med:+.3f}"})
    return checks


if __name__ == "__main__":
    main(*sys.argv[1:])
