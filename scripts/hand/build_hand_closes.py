"""Turn a hand-read file of daily futures closes into daily_prices rows.

    python3 scripts/hand/build_hand_closes.py <closes.txt> <source_id> <exchange> <grade>

For statements that print only one close per contract per day (e.g. the Duluth
Board of Trade's "Closing prices of the active wheat futures in the principal
markets", 1892-1894). File format:

    @ <YYYY-MM> pdf <pdf page> page <printed page> <contract> <contract> ...
    <day> <close> <close> ... [free-text note]

A month may have several '@' blocks when the quoted contracts roll mid-month.
Closes use unicode fractions with an optional A/B/S/N suffix (asked, bid,
sellers, nominal), '!' for a doubtful print, '-' for no quote, and 'a-b' for a
range. Writes data/processed/daily_prices_<source_id>.csv and
<closes>_checks.csv (calendar, jump, spread checks as in build_hand_prices).
"""
import csv
import datetime as dt
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ocr"))
from hand_table import value  # noqa: E402
from build_daily_record import contract_month  # noqa: E402
from build_hand_prices import COLS, SUFFIX, value_checks  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def parse(path):
    blocks, cur = [], None
    for n, ln in enumerate(open(path, encoding="utf-8"), 1):
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        if ln.startswith("@"):
            t = ln.split()
            cur = {"month": t[1], "pdf": int(t[3]), "page": int(t[5]), "contracts": t[6:], "rows": []}
            blocks.append(cur)
            continue
        t = ln.split()
        k = len(cur["contracts"])
        if len(t) < 1 + k:
            raise ValueError(f"{path}:{n}: {len(t) - 1} values for {k} contracts: {ln}")
        cur["rows"].append((n, int(t[0]), t[1:1 + k], " ".join(t[1 + k:])))
    return blocks


def main(path, source_id, exchange, grade):
    rows, checks = [], []
    seen = set()
    for b in parse(path):
        year, mon = map(int, b["month"].split("-"))
        for n, day, vals, extra in b["rows"]:
            try:
                d = dt.date(year, mon, day)
                if d.weekday() == 6 or (b["month"], day) in seen:
                    raise ValueError
            except ValueError:
                checks.append({"month": b["month"], "row": n, "col": "", "date": "", "check": "calendar", "detail": f"day {day}"})
                continue
            seen.add((b["month"], day))
            for label, v in zip(b["contracts"], vals):
                if v in ("-", "?"):
                    continue
                note = ["read by hand from page image"]
                if "!" in v:
                    v = v.replace("!", "")
                    note.append("print faint or broken; reading doubtful" + (f" ({extra})" if extra else ""))
                if v[-1] in SUFFIX:
                    note.append(SUFFIX[v[-1]])
                    v = v[:-1]
                base = {"date": d.isoformat(), "exchange": exchange, "commodity": "wheat", "grade": grade,
                        "market": "future", "contract_month": contract_month(label, year, mon), "contract_label": label,
                        "source_id": source_id, "page": b["page"], "pdf_page": b["pdf"], "ocr_confidence": ""}
                if "-" in v:
                    a, c = v.split("-")
                    lo, hi = value(a), value(c)
                    if lo is None or hi is None:
                        checks.append({"month": b["month"], "row": n, "col": label, "date": d.isoformat(), "check": "unparsed", "detail": v})
                        continue
                    for t, x in (("close_low", lo), ("close_high", hi)):
                        rows.append({**base, "price_type": t, "price": x, "note": "; ".join(note + [f"printed {v}"])})
                else:
                    x = value(v)
                    if x is None:
                        checks.append({"month": b["month"], "row": n, "col": label, "date": d.isoformat(), "check": "unparsed", "detail": v})
                        continue
                    rows.append({**base, "price_type": "close", "price": x, "note": "; ".join(note)})
    checks += value_checks(rows)
    out = ROOT / "data/processed" / f"daily_prices_{source_id}.csv"
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r["date"], r["contract_month"], r["price_type"])))
    ck = Path(path).with_name(Path(path).stem + "_checks.csv")
    with open(ck, "w", newline="") as f:
        w = csv.DictWriter(f, ["month", "row", "col", "date", "check", "detail"])
        w.writeheader()
        w.writerows(checks)
    cnt = defaultdict(int)
    for c in checks:
        cnt[c["check"]] += 1
    print(f"{len(rows)} prices -> {out.relative_to(ROOT)}; checks {dict(cnt)} -> {ck}")


if __name__ == "__main__":
    main(*sys.argv[1:])
