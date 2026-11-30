"""Build Chicago weekly cash wheat by grade from the hand transcriptions of the annual reports'
"Prices of wheat in store" table (lowest and highest cash price each week).

    python3 scripts/transcribe/cbot_weekly_cash.py

Reads data/interim/transcriptions/cbot_weekly/{red,n1n,n2n}_<year>.txt (format in mk.py there) and writes
data/processed/weekly_cash_cbot.csv in the daily_prices long format; `date` is the week-ended date.
A single printed price is `quote`; a range is `range_low` / `range_high`. Runs the checks at the end.
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
T = ROOT / "data/interim/transcriptions/cbot_weekly"
GRADES = {"red": "No. 2 red winter", "n1n": "No. 1 northern spring", "n2n": "No. 2 northern spring"}
# source volume and printed page of the weekly table, by report year
SRC = {1886: ("annualreportoftr2918chic", 131), 1887: ("5222970_30", 135), 1888: ("annualreportoftr3118chic", 137),
       1889: ("annualreportoftr3218chic", 95), 1890: ("annualreportoftr3318chic", 7), 1891: ("annualreportoftr3418chic", 7),
       1892: ("annualreportoftr3518chic", 8), 1893: ("annualreportoftr3618chic", 8), 1894: ("5222970_37", 8),
       1895: ("5222970_38", 8), 1896: ("annualreportoftr3918chic", 8), 1897: ("annualreportoftr4018chic", 8),
       1898: ("5222970-41", 8), 1899: ("annualreportoftr4218chic", 8), 1900: ("5222970-43", 8)}


def rows():
    sys.path.insert(0, str(T))
    from mk import parse
    for f in sorted(T.glob("*_*.txt")):
        key, year = f.stem.split("_")
        src, page = SRC[int(year)]
        for date, lo, hi, note in parse(f)[0]:
            grade = GRADES[key]
            label = "Cash " + grade + (", in store" if int(year) < 1899 or key == "red" else ", to go to store")
            base = dict(date=date, exchange="CBOT", commodity="wheat", grade=grade, market="cash", contract_month="",
                        contract_label=label, source_id=src, page=page, pdf_page="", ocr_confidence="",
                        note="; ".join(x for x in ("weekly lowest and highest cash price, week ended", note,
                                                   "read by hand from page image") if x))
            if hi:
                yield {**base, "price_type": "range_low", "price": lo}
                yield {**base, "price_type": "range_high", "price": hi}
            else:
                yield {**base, "price_type": "quote", "price": lo}


def main():
    cols = ["date", "exchange", "commodity", "grade", "market", "contract_month", "contract_label", "price_type",
            "price", "source_id", "page", "pdf_page", "ocr_confidence", "note"]
    rs = sorted(rows(), key=lambda r: (r["grade"], r["date"], r["price_type"]))
    with open(ROOT / "data/processed/weekly_cash_cbot.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(rs)
    # checks: low <= high, week-to-week moves over 8c, gaps of the expected 7 days
    import pandas as pd
    d = pd.DataFrame(rs); d.price = d.price.astype(float)
    mid = d.groupby(["grade", "date"]).price.mean().reset_index()
    bad = d.pivot_table(index=["grade", "date"], columns="price_type", values="price").dropna(subset=["range_low"])
    print("low > high:", bad[bad.range_low > bad.range_high].index.tolist())
    for g, m in mid.groupby("grade"):
        m = m.assign(t=pd.to_datetime(m.date)).sort_values("t")
        j = m[(m.price.diff().abs() > 8) & (m.t.diff().dt.days <= 7)]
        print(g, len(m), "weeks;", "jumps >8c:", list(zip(j.date, m.price.shift().loc[j.index].round(2), j.price.round(2))))
    print("rows", len(rs))


if __name__ == "__main__":
    main()
