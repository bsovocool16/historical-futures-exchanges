"""Toledo cash wheat, 1886-1900, from the daily Toledo grain telegram reprinted in newspapers.

No Toledo Produce Exchange annual report for these years is online (see docs/toledo.md), so the Toledo
quotations are read from the "TOLEDO, <date>.—Wheat ..." market telegram that the Indianapolis Journal
(LCCN sn82015679) printed almost every day, with the New-York Tribune (sn83030214) as a second source.
Both are on Chronicling America. Each telegram was cropped from the page image (IIIF) and the cash price
read by eye; data/interim/toledo/readings.csv holds one row per telegram read, with the page id and the
crop region, so any reading can be checked against the image.

    python3 scripts/transcribe/toledo_newspapers.py

Writes data/processed/daily_prices_toledo_newspapers.csv in the daily_prices schema:
  exchange TOL, commodity wheat, grade "No. 2 red winter", market cash, contract_label as printed
  (e.g. "cash", "cash and May"), price_type quote (one price) or range_low / range_high (a printed
  range such as "89@90c").
Rules:
  * The trade date is the telegram's dateline (the paper printed it the next morning). A dateline
    repeated in the next issue with different prices is a misprint and the reading carries the
    corrected date with a note.
  * One source per day: the Indianapolis Journal where it has a reading, else the New-York Tribune.
    Repeated telegrams (the Monday paper often reprinted Saturday's) are collapsed.
  * The telegram's plain "cash" is Toledo's No. 2 red winter wheat, the exchange's contract grade;
    the Journal often says "No. 2, cash" outright. Quotes for other grades (e.g. "No. 2 Soft") are kept
    with the grade noted in `note`.
"""
import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "data/interim/toledo/readings.csv"
OUT = ROOT / "data/processed/daily_prices_toledo_newspapers.csv"
COLS = ["date", "exchange", "commodity", "grade", "market", "contract_month", "contract_label", "price_type",
        "price", "source_id", "page", "pdf_page", "ocr_confidence", "note"]
PAPER_RANK = {"Indianapolis Journal": 0, "New-York Tribune": 1}
LCCN = {"Indianapolis Journal": "sn82015679", "New-York Tribune": "sn83030214"}


def frac(s):
    parts = s.split()
    v = float(parts[0])
    if len(parts) > 1:
        a, b = parts[1].split("/")
        v += int(a) / int(b)
    return round(v, 4)


def main():
    rows = list(csv.DictReader(SRC.open()))
    by_day = defaultdict(list)
    for r in rows:
        if r["trade_date"] < "1886-01-01" or r["trade_date"] > "1900-12-31" or r.get("exclude"):
            continue
        by_day[r["trade_date"]].append(r)
    out = []
    for d in sorted(by_day):
        cands = sorted(by_day[d], key=lambda r: (PAPER_RANK[r["paper"]], r["pub_date"]))
        r = cands[0]
        txt = r["price_text"].strip()
        label = r["contract_label"] or "cash"
        others = sorted({c["paper"] for c in cands if c["paper"] != r["paper"]})
        note = "; ".join(x for x in [
            "read by eye from page image",
            f"{r['paper']} {r['pub_date']}",
            r["note"],
            ("also in " + ", ".join(others)) if others else "",
        ] if x)
        base = dict(date=d, exchange="TOL", commodity="wheat", grade="No. 2 red winter", market="cash",
                    contract_month="", contract_label=label, source_id=f"{LCCN[r['paper']]}:{r['page_id']}",
                    page=r["page_in_issue"], pdf_page="", ocr_confidence="", note=note)
        if "@" in txt:
            lo, hi = txt.split("@")
            out.append({**base, "price_type": "range_low", "price": frac(lo)})
            out.append({**base, "price_type": "range_high", "price": frac(hi)})
        else:
            out.append({**base, "price_type": "quote", "price": frac(txt)})
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        w.writerows(out)
    print(f"wrote {len(out)} rows, {len(by_day)} days, to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
