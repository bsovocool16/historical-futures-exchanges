"""Build daily_prices_<source_id>.csv for St. Louis cash No. 2 red winter wheat.

    python3 scripts/transcribe/stl_cash.py data/interim/transcriptions/stl_1892.txt [...]

The St. Louis Merchants' Exchange annual statements (1886-1900) print no daily
futures. They print "Daily cash prices of No. 2 grain", whose wheat column is
No. 2 red winter, the St. Louis contract grade. Each cell is a day's range
'low @ high' (the '@' is printed only on the first row of each month) or one
price. Cells were read by eye from page images and typed into a text file:

    # comment
    S <source_id> <volume id> <year>    volume header
    P <scan page> <printed page>        page the following rows are on (scan page = PDF page,
                                        or IA leaf for Internet Archive scans)
    C cash | hard | 1896-05 May ...     columns: cash No. 2 red, cash No. 2 hard winter, futures months
    M <yyyy-mm>                         month of the rows that follow
    <day> <value> [flags] [? note | # note]

value: 'a-b' (two prices) or a single price. Fractions are letters:
e=1/8 q=1/4 t=3/8 h=1/2 f=5/8 r=3/4 s=7/8. An evident misprint is written
'printed>used' (e.g. '68s-96>68s-69'); the note records what was printed.
flags: n (nominal), b (bid), a (asked), f (f.o.b.), as printed after the cell.
A note starting with '?' marks a doubtful glyph (ocr_confidence 0.5).

Output: two rows per two-price cell (range_low, range_high, taken as min and max
of the two printed prices; when the first printed is the larger the note says
so) or one row with price_type 'quote'.

Checks (data/interim/transcriptions/<source_id>_checks.csv):
  calendar  no Sundays, days increase within the volume
  cash      the current-month future is within 6c of No. 2 red or No. 2 hard cash
            (later months are not checked: new-crop months can sit far below old-crop cash)
  range     high - low <= 3 cents (the larger price printed first is common and only noted)
  jump      the day's midpoint moves > 3 cents from both neighbours while they agree
  chicago   St. Louis cash minus Chicago cash No. 2 spring (range midpoints) departs
            > 2.5 cents from its median over the 11 surrounding trading days (the
            difference itself moves with the crop year: red winter and spring wheat
            moved apart with the crop year)
"""
import csv
import datetime as dt
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FR = {"e": .125, "q": .25, "t": .375, "h": .5, "f": .625, "r": .75, "s": .875}
PRICE = re.compile(r"^(\d{2,3})([eqthfrs])?$")
FRAC_TXT = {.125: "1/8", .25: "1/4", .375: "3/8", .5: "1/2", .625: "5/8", .75: "3/4", .875: "7/8"}
HARD = "No. 2 hard winter"
HARD_LABEL = "No. 2 hard winter, cash (Daily range of cash No. 2 wheat)"
FLAGS = {"n": "nominal", "b": "bid", "a": "asked", "f": "f.o.b."}
FIELDS = ["date", "exchange", "commodity", "grade", "market", "contract_month", "contract_label",
          "price_type", "price", "source_id", "page", "pdf_page", "ocr_confidence", "note"]


def price(tok):
    m = PRICE.match(tok)
    if not m:
        raise ValueError(f"bad price {tok!r}")
    return int(m[1]) + (FR[m[2]] if m[2] else 0.0)


def show(tok):
    def one(t):
        p = price(t)
        w = int(p)
        return f"{w} {FRAC_TXT[p - w]}" if p != w else str(w)
    return " @ ".join(one(t) for t in tok.split("-"))


def parse(path):
    meta, rows = {}, []
    page = pdf = None
    month = None
    cols = [("cash", "")]
    label = "No. 2 red winter, cash (Daily cash prices of No. 2 grain)"
    for ln, raw in enumerate(Path(path).read_text().splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        note = ""
        doubtful = False
        for sep in (" ? ", " # "):
            if sep in line:
                line, note = line.split(sep, 1)
                doubtful = sep == " ? "
                break
        f = line.split()
        if f[0] == "S":
            meta = dict(source_id=f[1], volume=f[2], year=int(f[3]))
        elif f[0] == "P":
            pdf, page = int(f[1]), int(f[2])
        elif f[0] == "L":
            label = line[2:].strip()
        elif f[0] == "C":
            # C cash | 1895-05 May | 1895-07 July
            cols = []
            for c in line[2:].split("|"):
                c = c.strip().split(None, 1)
                if c[0] in ("cash", "hard"):
                    cols.append((c[0], ""))
                else:
                    cols.append((c[0], c[1] if len(c) > 1 else c[0]))
        elif f[0] == "M":
            month = dt.date.fromisoformat(f[1] + "-01")
        else:
            day = int(f[0])
            rest = line.split(None, 1)[1]
            if "|" in rest:
                cells = [c.strip() for c in rest.split("|")]
            else:
                t = rest.split()
                cells = [t[0] + (":" + "".join(t[1:]) if len(t) > 1 else "")]
            if len(cells) != len(cols):
                raise ValueError(f"{path}:{ln}: {len(cells)} cells for {len(cols)} columns")
            note_col = None
            m = re.match(r"^(\d+):\s*(.*)$", note.strip())
            if m and len(cols) > 1:
                note_col, note = int(m[1]), m[2]
            for i, (cell, (cm, clabel)) in enumerate(zip(cells, cols), 1):
                if cell in ("-", ""):
                    continue
                printed = None
                if ">" in cell:
                    printed, cell = cell.split(">")
                    printed = printed.partition(":")[0]
                val, _, fl = cell.partition(":")
                applies = note_col in (None, i)
                rows.append(dict(date=month.replace(day=day), val=val, printed=printed,
                                 flags=[FLAGS[x] for x in fl], note=note.strip() if applies else "",
                                 doubtful=doubtful and applies, page=page, pdf=pdf, line=ln,
                                 market="cash" if cm in ("cash", "hard") else "future",
                                 grade=HARD if cm == "hard" else None,
                                 contract_month="" if cm in ("cash", "hard") else cm,
                                 label=(label if cm == "cash" else HARD_LABEL if cm == "hard"
                                        else f"No. 2 red winter {clabel}")))
    return meta, rows


def chicago_cash():
    """Chicago cash wheat (No. 2 spring), range midpoint, by date."""
    out = {}
    for p in sorted((ROOT / "data/processed").glob("daily_prices_*.csv")):
        by = {}
        with open(p) as fh:
            for r in csv.DictReader(fh):
                if (r["exchange"] == "CBOT" and r["market"] == "cash" and r["commodity"] == "wheat"
                        and r["grade"] == "No. 2 spring"):
                    by.setdefault(r["date"], []).append(float(r["price"]))
        for d, v in by.items():
            out[d] = ("cash No. 2 spring", (min(v) + max(v)) / 2)
    return out


def main(paths):
    chi = chicago_cash()
    for path in paths:
        meta, rows = parse(path)
        sid = meta["source_id"]
        out, checks = [], []
        prev = None
        mids = {}
        for r in rows:
            d = r["date"]
            if r["grade"] is None and (r["market"] == "cash" or not mids):
                if d.weekday() == 6:
                    checks.append(dict(date=d, check="calendar", detail="Sunday", line=r["line"]))
                if prev and d < prev:
                    checks.append(dict(date=d, check="calendar", detail=f"before {prev}", line=r["line"]))
                prev = d
            toks = r["val"].split("-")
            ps = [price(t) for t in toks]
            notes = []
            if r["printed"]:
                notes.append(f"printed {show(r['printed'])}, read {show(r['val'])}")
            if r["note"]:
                notes.append(r["note"])
            if len(ps) == 2 and ps[0] > ps[1]:
                notes.append("larger price printed first")
            if len(ps) == 2 and abs(ps[1] - ps[0]) > 3:
                checks.append(dict(date=d, check="range", detail=f"wide {show(r['val'])}", line=r["line"]))
            if r["flags"]:
                notes.append("printed " + ", ".join(r["flags"]))
            notes.append("read by eye from page image")
            note = "; ".join(notes)
            base = dict(date=d.isoformat(), exchange="STL", commodity="wheat", grade=r["grade"] or "No. 2 red winter",
                        market=r["market"], contract_month=r["contract_month"], contract_label=r["label"],
                        source_id=sid, page=r["page"], pdf_page=r["pdf"],
                        ocr_confidence=0.5 if r["doubtful"] else 1.0, note=note)
            if len(ps) == 2:
                out.append(dict(base, price_type="range_low", price=min(ps)))
                out.append(dict(base, price_type="range_high", price=max(ps)))
            else:
                out.append(dict(base, price_type="quote", price=ps[0]))
            mids.setdefault(r["contract_month"] or ("hard" if r["grade"] else "cash"), []).append((d, (min(ps) + max(ps)) / 2, r["line"]))
        for key, ser in mids.items():
            for i in range(1, len(ser) - 1):
                a, b, c = ser[i - 1][1], ser[i][1], ser[i + 1][1]
                if abs(b - a) > 3 and abs(b - c) > 3 and abs(a - c) <= 1.5:
                    checks.append(dict(date=ser[i][0], check="jump", detail=f"{key}: {a} {b} {c}", line=ser[i][2]))
        # futures vs cash: against the nearer of No. 2 red and No. 2 hard (the futures track one or the other)
        cashm = {}
        for k in ("cash", "hard"):
            for d, m, _ in mids.get(k, []):
                cashm.setdefault(d, []).append(m)
        for key, ser in mids.items():
            if key in ("cash", "hard"):
                continue
            for d, m, ln in ser:
                ahead = (int(key[:4]) - d.year) * 12 + int(key[5:7]) - d.month
                if ahead == 0 and d in cashm and min(abs(m - c) for c in cashm[d]) > 6:
                    checks.append(dict(date=d, check="cash", detail=f"{key} {m} vs cash {cashm[d]}", line=ln))
        diffs = [(d, m - chi[d.isoformat()][1], ln) for d, m, ln in mids.get("cash", []) if d.isoformat() in chi]
        med = statistics.median(x for _, x, _ in diffs) if diffs else None
        for i, (d, x, ln) in enumerate(diffs):
            win = [y for _, y, _ in diffs[max(0, i - 5):i + 6]]
            local = statistics.median(win)
            if abs(x - local) > 2.5:
                checks.append(dict(date=d, check="chicago",
                                   detail=f"STL-CHI cash {x:+.3f} vs 11-day median {local:+.3f} ({chi[d.isoformat()][0]})",
                                   line=ln))
        dest = ROOT / f"data/processed/daily_prices_{sid}.csv"
        with open(dest, "w", newline="") as fh:
            w = csv.DictWriter(fh, FIELDS)
            w.writeheader()
            w.writerows(out)
        cdest = ROOT / f"data/interim/transcriptions/{sid}_checks.csv"
        with open(cdest, "w", newline="") as fh:
            w = csv.DictWriter(fh, ["date", "check", "detail", "line"])
            w.writeheader()
            w.writerows(sorted(checks, key=lambda c: (c["date"], c["check"])))
        print(f"{dest.name}: {len(mids.get('cash', []))} cash days, {sum(len(v) for k, v in mids.items() if k not in ('cash', 'hard'))} futures cells, {len(mids.get('hard', []))} hard days, {len(out)} prices, {len(checks)} checks"
              + (f", median STL-CHI cash {med:+.2f}" if diffs else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
