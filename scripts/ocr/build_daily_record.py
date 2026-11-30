"""Turn classified glyphs into the daily_prices and daily_movements tables.

    python3 scripts/ocr/build_daily_record.py scripts/ocr/layouts/mpls_1892.json

Reads data/interim/ocr/<source_id>/glyphs.npz (from extract_glyphs.py), the
glyph model and the per-glyph overrides, and writes:
  data/interim/ocr/<source_id>/cells.csv        every cell as read, with row type and date
  data/interim/ocr/<source_id>/checks.csv       validation failures to review
  data/processed/daily_prices_<source_id>.csv
  data/processed/daily_movements_<source_id>.csv
"""
import calendar
import csv
import datetime as dt
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classify import classify, load_model  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MONTHS = {"jan": 1, "feb": 2, "mar": 3, "april": 4, "apr": 4, "may": 5, "june": 6, "july": 7,
          "aug": 8, "sept": 9, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
FRAC = {"1/8": 0.125, "1/4": 0.25, "3/8": 0.375, "1/2": 0.5, "5/8": 0.625, "3/4": 0.75, "7/8": 0.875}
FR = r"(?:1/2|1/4|3/4|[1357]/8)"
PRICE = re.compile(r"^(?P<i>\d{2,3})(?P<f>" + FR + r")?$")
RANGE = re.compile(r"^(?P<i>\d{2,3})(?P<f>" + FR + r")?[-@](?P<j>\d{1,3})?(?P<g>" + FR + r")?$")
PRICE_COLS = ("future", "track", "cash", "arrive")  # column spec prefixes that hold prices
PRICE_TYPES = {"open", "high", "low", "close"}  # optional last part of a column spec
INT = re.compile(r"^\d{1,3}(,\d{3})*$")


def cell_text(glyphs):
    """Join glyph labels left to right. Fractions are kept as 'n/d' tokens."""
    s = ""
    for lab in glyphs:
        lab = {"C": ",", "x": "?"}.get(lab, lab)
        s += lab.replace(" ", "")
    s = s.replace("()", "0")
    # halves of a fraction cut apart (labels '1^' numerator, '^2' denominator; MPLS 1891)
    s = s.replace("^^", "/").replace("^", "/")
    return s


def clean_price(s):
    """Drop leader dots and commas, and unreadable specks at either end of
    the cell (a figure needs 2-3 digits to parse, so a lost leading digit still
    fails)."""
    s = s.replace(".", "").replace(",", "")
    return s.strip("?()")


def paren_int(s):
    """A '(' or ')' in a bushel figure is half of a broken 0 or a comma (MPLS
    1886): try 0, comma and nothing for each, keep the readings that group as
    a figure, preferring printed commas, then the most zeros."""
    s = s.replace(".", ",").strip("?,-")
    ps = [i for i, ch in enumerate(s) if ch in "()"]
    if not ps or len(ps) > 4:
        return s
    best = None
    for k in range(3 ** len(ps)):
        t, zeros = list(s), 0
        for j, i in enumerate(ps):
            t[i] = "0,"[k // 3 ** j % 3] if k // 3 ** j % 3 < 2 else ""
            zeros += t[i] == "0"
        t = "".join(t).strip(",")
        if t[:1] == "0" or not t:
            continue
        if INT.match(t) and "," in t:
            score = (1, zeros)
        elif re.fullmatch(r"\d{4,7}", t):
            score = (0, zeros)
        elif re.fullmatch(r"\d{1,3}", t):
            score = (0, zeros)
        else:
            continue
        if best is None or score > best[0]:
            best = (score, t)
    return best[1] if best else s


def clean_int(s, parens=False):
    """Bushel figures: a comma read as '.' or lost, and specks at either end."""
    if parens:
        s = paren_int(s)
    s = s.replace(".", ",").strip("?(),-")
    if re.fullmatch(r"\d{4,7}", s):
        s = f"{int(s):,}"
    return s


def parse_price(s):
    """'86' -> 86.0, '863/4' -> 86.75, '1011/2' -> 101.5 (flax printed '1 01½')."""
    m = PRICE.match(s)
    if not m:
        return None
    v = float(m["i"]) + (FRAC[m["f"]] if m["f"] else 0.0)
    return v


def parse_range(s):
    """'80-84' -> (80, 84); abbreviated high '76-7' -> (76, 77); '64-5' -> (64, 65);
    fraction-only high '715/8-3/4' -> (71.625, 71.75)."""
    m = RANGE.match(s)
    if not m or not (m["j"] or m["g"]):
        return None
    lo = float(m["i"]) + (FRAC[m["f"]] if m["f"] else 0.0)
    j = m["j"] or m["i"]
    hi_int = int(m["i"][: len(m["i"]) - len(j)] + j) if len(j) < len(m["i"]) else int(j)
    hi = hi_int + (FRAC[m["g"]] if m["g"] else 0.0)
    return lo, hi, len(j) < len(m["i"]) or not m["j"]


def row_columns(pcfg, day):
    """Column spec for one row: a page may switch contracts part way through the
    month ("columns_from": [{"day": 16, "columns": [...]}])."""
    cols = pcfg["columns"]
    for seg in pcfg.get("columns_from", []):
        if day is not None and day.day >= seg["day"]:
            cols = seg["columns"]
    return cols


def contract_month(label, year, month):
    key = label.lower().replace("old ", "").replace(" option", "").replace(".", "").replace(",", "").strip()
    if key == "year":
        # Chicago 'year' contract (1889-1891 reports): delivery at seller's option in any month
        # up to the end of the calendar year, so it has no single contract month.
        return ""
    cm = MONTHS.get(key) or MONTHS[key[:3]]
    cy = year if cm >= month else year + 1
    return f"{cy}-{cm:02d}"


def expected_rows(year, month, totals=True):
    seq = []
    for d in range(1, calendar.monthrange(year, month)[1] + 1):
        day = dt.date(year, month, d)
        if day.weekday() == 6:
            continue
        seq.append(("day", day))
        if totals and day.weekday() == 5:
            seq.append(("total", None))
    if totals and seq[-1][0] != "total":
        seq.append(("total", None))
    return seq


DAYNUM = re.compile(r"(\d{1,2})\.*$")


def day_number(date_cell):
    m = DAYNUM.search(date_cell.replace(",", "."))
    if m and 1 <= int(m.group(1)) <= 31:
        return int(m.group(1))
    return None


def digits(s):
    return re.sub(r"\D", "", s)


def row_kind(vals, cols, min_prices=1):
    """'day' (a dated row, quoted or holiday), 'total' (weekly total of
    receipts/shipments, no date) or 'other' (header text)."""
    prices = [v for v, c in zip(vals, cols) if c.startswith(PRICE_COLS)
              and (PRICE.match(clean_price(v)) or parse_range(clean_price(v)))
              and (min_prices == 1 or "?" not in v)]  # strict mode: header text read as specks + digits
    dn = day_number(vals[0])
    if len(prices) >= min_prices:
        return "day"
    if "receipts" in cols and len(digits(vals[cols.index("receipts")])) >= 5:
        return "total"
    if dn is not None and not any(digits(v) for v in vals[1:]):
        return "holiday"
    return "other"


def main(cfg_path):
    cfg = json.load(open(cfg_path))
    src = cfg["source_id"]
    idir = ROOT / "data/interim/ocr" / src
    z = np.load(idir / "glyphs.npz")
    model = load_model(ROOT / cfg["glyph_model"])
    lab, dist, vote = classify(model, z["feat"], z["parts"])
    rec = z["rec"]
    ov_path = ROOT / cfg["glyph_overrides"]
    overrides = {}
    if ov_path.exists():
        for r in csv.DictReader(open(ov_path)):
            overrides[(r["month"], int(r["row"]), int(r["col"]), int(r["glyph"]))] = r["label"]
    cell_ov = {}
    cov_path = ROOT / cfg["cell_overrides"]
    if cov_path.exists():
        for r in csv.DictReader(open(cov_path)):
            cell_ov[(r["month"], int(r["row"]), int(r["col"]))] = (r["value"].replace(" ", ""), r["note"])
    cells = defaultdict(list)
    conf = defaultdict(list)
    for i, r in enumerate(rec):
        key = (str(r["month"]), int(r["row"]), int(r["col"]), int(r["gi"]))
        L = overrides.get(key, lab[i])
        if L == "drop":
            continue
        cells[key[:3]].append((key[3], L))
        conf[key[:3]].append(1.0 if key in overrides else vote[i])

    prices, moves, cell_rows, checks, low_conf = [], [], [], [], []
    for p in cfg["pages"]:
        cols, month = p["columns"], p["month"]
        year, mon = map(int, month.split("-"))
        nrows = 1 + max(k[1] for k in cells if k[0] == month)
        table = []
        for r in range(nrows):
            vals = [cell_text([l for _, l in sorted(cells.get((month, r, c), []))]) for c in range(len(cols))]
            if cfg.get("dot_is_dash"):  # a short range dash read as '.' between two figures (MPLS 1891)
                vals = [v if cols[c] in ("date", "receipts", "shipments") else re.sub(r"(?<=[\d/])\.+(?=\d)", "-", v)
                        for c, v in enumerate(vals)]
            for c in range(len(cols)):
                if (month, r, c) in cell_ov:
                    vals[c] = cell_ov[(month, r, c)][0]
            table.append(vals)
        kinds = [row_kind(v, cols, cfg.get("min_row_prices", 1)) for v in table]
        # data start at the first row with a well-formed receipts figure; a
        # holiday row (date, no figures) directly above it belongs to the data
        if "receipts" in cols:
            first = next(i for i, v in enumerate(table) if kinds[i] in ("day", "total")
                         and INT.match(v[cols.index("receipts")].replace(".", ",")))
        else:
            first = next(i for i in range(nrows) if kinds[i] in ("day", "holiday"))
        while first > 0 and kinds[first - 1] == "holiday":
            first -= 1
        data = [i for i in range(first, nrows) if kinds[i] in ("day", "total", "holiday")]
        exp = expected_rows(year, mon, cfg.get("weekly_totals", True))
        feats = []
        for i in data:
            priced = kinds[i] == "day"
            dn = day_number(table[i][0])
            kind = "total" if kinds[i] == "total" else "day"
            feats.append((kind, dn, priced))
        matched, score = align(feats, exp)
        assign = [(data[k], e) for k, e in matched]
        if len(assign) != len(data):
            checks.append({"month": month, "date": "", "column": "", "check": "calendar",
                           "detail": f"{len(data) - len(assign)} detected rows could not be placed in the {month} calendar"})
        for k, (kind, day) in matched:
            r = feats[k]
            if kind == "day" and r[0] == "total":
                checks.append({"month": month, "date": day.isoformat(), "column": "", "check": "no_quotes", "row": data[k],
                               "detail": "dated row with receipts/shipments but no prices (market closed?)"})
        week_rec, week_shp, week_start = 0, 0, None
        for i, (kind, day) in assign:
            if week_start is None:
                week_start = i
            vals = table[i]
            if kind == "day" and vals[0].strip("."):
                dn = day_number(vals[0])
                if dn is not None and dn != day.day:
                    checks.append({"month": month, "date": day.isoformat(), "column": "date", "check": "day_number",
                                   "detail": f"row aligned to {day} but its date cell reads {vals[0]!r}", "row": i, "col": 0})
            row_conf = {c: (min(conf[(month, i, c)]) if conf[(month, i, c)] else 1.0) for c in range(len(cols))}
            for c in range(len(cols)):
                if (month, i, c) in cell_ov:
                    row_conf[c] = 1.0
                elif row_conf[c] < 1.0 and kind == "day":
                    low_conf.append({"month": month, "row": i, "col": c, "conf": round(row_conf[c], 2)})
            cell_rows.append({"month": month, "row": i, "kind": kind, "date": day.isoformat() if day else "",
                              **{f"c{c:02d}": v for c, v in enumerate(vals)}})
            rv = clean_int(vals[cols.index("receipts")], cfg.get("count_parens")) if "receipts" in cols else ""
            sv = clean_int(vals[cols.index("shipments")], cfg.get("count_parens")) if "shipments" in cols else ""
            r_int = int(rv.replace(",", "")) if INT.match(rv) else None
            s_int = int(sv.replace(",", "")) if INT.match(sv) else None
            if kind == "total":
                for name, got, want in (("receipts", r_int, week_rec), ("shipments", s_int, week_shp)):
                    if got != want:
                        checks.append({"month": month, "date": "", "column": name, "check": "weekly_total",
                                       "detail": f"printed total {vals[cols.index(name)]!r} vs sum of days {want}",
                                       "row": f"{week_start}-{i}", "col": cols.index(name)})
                week_rec, week_shp, week_start = 0, 0, None
                continue
            week_rec += r_int or 0
            week_shp += s_int or 0
            if r_int is not None or s_int is not None:
                moves.append({"date": day.isoformat(), "exchange": cfg["exchange"], "commodity": cfg["commodity"],
                              "received_bu": r_int if r_int is not None else "", "shipped_bu": s_int if s_int is not None else "",
                              "source_id": src, "page": p["page"]})
            for c, col in enumerate(row_columns(p, day)):
                if not col.startswith(PRICE_COLS):
                    continue
                raw = clean_price(vals[c])
                if not re.search(r"\d", raw):
                    continue  # no digit at all: leader dots, a rule fragment or half of a broken glyph
                parts = col.split("|")
                commodity = cfg["commodity"]
                if parts[-1].startswith("commodity="):
                    commodity = parts.pop()[len("commodity="):]
                unclear = None  # 'unclear=<note>': a heading that does not name the contract (MPLS 1899-07)
                if parts[-1].startswith("unclear="):
                    unclear = parts.pop()[len("unclear="):]
                ptype = parts.pop() if parts[-1] in PRICE_TYPES else None
                if col == "cash_flax":
                    commodity, grade, market, cmonth, label = "flax", "", "cash", "", "Flax"
                elif parts[0] == "future":
                    grade, market, label = parts[1], "future", parts[2]
                    cmonth = contract_month(label, year, mon)
                    if unclear is not None:
                        cmonth, label = "", label + " (second column)"
                elif parts[0] == "cash":
                    market, cmonth, label, grade = "cash", "", "Cash " + parts[1], parts[1]
                elif parts[0] == "arrive":  # cash grain sold for arrival within a few days (Duluth "to arrive")
                    market, cmonth, label, grade = "to arrive", "", "To arrive " + parts[1], parts[1]
                else:
                    market, cmonth, label = "cash", "", "Track " + parts[1]
                    grade = parts[1]
                note = [unclear] if unclear else []
                if (month, i, c) in cell_ov:
                    note.append("read by hand from page image" + (": " + cell_ov[(month, i, c)][1] if cell_ov[(month, i, c)][1] else ""))
                if label.lower().startswith("old"):
                    note.append("old-crop contract")
                if market == "future" and label.lower() == "year":
                    note.append("'year' contract: delivery any month to end of calendar year at seller's option")
                if grade.startswith("New "):
                    grade = grade[4:]
                    note.append("new-crop wheat")
                elif grade.startswith("Old "):
                    grade = grade[4:]
                    note.append("old-crop wheat")
                base = {"date": day.isoformat(), "exchange": cfg["exchange"], "commodity": commodity, "grade": grade,
                        "market": market, "contract_month": cmonth, "contract_label": label,
                        "source_id": src, "page": p["page"], "ocr_confidence": round(row_conf[c], 2)}
                if cfg.get("scan_page_field"):
                    base[cfg["scan_page_field"]] = p["leaf"]
                v = parse_price(raw)
                if v is not None:
                    prices.append({**base, "price_type": ptype or "quote", "price": v, "note": "; ".join(note), "_rc": (i, c)})
                    continue
                rg = parse_range(raw)
                if rg is not None:
                    n = note + (["high printed abbreviated"] if rg[2] else [])
                    if parts[0] in cfg.get("falling_range_kinds", ()) and not rg[2] and rg[0] > rg[1]:
                        # MPLS 1899-1900 track quotes print both figures in full, high first ("69⅞—68⅞")
                        rg = (rg[1], rg[0], rg[2])
                        n = n + ["range printed high first"]
                    if not 0 <= rg[1] - rg[0] <= cfg.get("max_daily_range", 5):
                        checks.append({"month": month, "date": day.isoformat(), "column": col, "check": "range",
                                       "detail": f"low {rg[0]} / high {rg[1]} read from {vals[c]!r}", "row": i, "col": c})
                    lo_t, hi_t = (f"{ptype}_low", f"{ptype}_high") if ptype else ("range_low", "range_high")
                    prices.append({**base, "price_type": lo_t, "price": rg[0], "note": "; ".join(n), "_rc": (i, c)})
                    prices.append({**base, "price_type": hi_t, "price": rg[1], "note": "; ".join(n), "_rc": (i, c)})
                    continue
                checks.append({"month": month, "date": day.isoformat(), "column": col, "check": "unreadable",
                               "detail": f"cell read as {vals[c]!r}", "row": i, "col": c})
    checks += continuity(prices)
    checks += ohlc(prices)
    checks += spreads(prices)
    rv_path = ROOT / cfg["checks_reviewed"]
    reviewed = {}
    if rv_path.exists():
        for r in csv.DictReader(open(rv_path)):
            reviewed[(r["month"], r["row"], r["col"], r["check"])] = r["resolution"]
    for ch in checks:
        ch["resolution"] = reviewed.get((ch["month"], str(ch.get("row", "")), str(ch.get("col", "")), ch["check"]), "")
    write(idir / "cells.csv", cell_rows, ["month", "row", "kind", "date"] + [f"c{c:02d}" for c in range(max(len(p["columns"]) for p in cfg["pages"]))])
    write(idir / "low_confidence.csv", low_conf, ["month", "row", "col", "conf"])
    write(idir / "checks.csv", checks, ["month", "date", "column", "check", "detail", "row", "col", "resolution"])
    for r in prices:
        r.pop("_rc", None)
    pcols = ["date", "exchange", "commodity", "grade", "market", "contract_month", "contract_label", "price_type",
             "price", "source_id", "page"] + ([cfg["scan_page_field"]] if cfg.get("scan_page_field") else []) + ["ocr_confidence", "note"]
    write(ROOT / f"data/processed/daily_prices_{src}.csv", sorted(prices, key=lambda r: (r["date"], r["market"], r["grade"], r["contract_month"], r["contract_label"], r["price_type"])), pcols)
    if moves:  # Chicago's price pages carry no receipts/shipments
        write(ROOT / f"data/processed/daily_movements_{src}.csv", moves)
    open_ = [c for c in checks if not c["resolution"] and c["check"] != "day_number"]
    print(f"{len(prices)} prices, {len(moves)} movement rows, {len(checks)} checks, {len(open_)} unresolved")
    for c in open_:
        print("  ", c["month"], c["date"], c["column"], c["check"], c["detail"])


def align(rows, exp):
    """Match detected rows to the month's calendar (trading days Mon-Sat, a
    total row after each Saturday and at month end) by dynamic programming.

    rows: list of (kind, day_number_or_None, has_prices). Expected days may be
    skipped (a holiday printed with only a date and dots is often not found);
    detected rows are only skipped at a high cost. Returns [(row_index,
    (kind, date))] or None."""
    INF = 1e9
    n, m = len(rows), len(exp)

    def cost(r, e):
        kind, dn, priced = r
        ekind, eday = e
        if ekind == "total":
            if priced:
                return 20.0
            return (0.0 if kind == "total" else 2.0) + (1.0 if dn is not None else 0.0)
        c = 0.0
        if kind == "total":
            c += 1.5  # no prices: a closed-market day or a misread total
        if dn is not None:
            c += 0.0 if dn == eday.day else 2.5
        return c

    D = np.full((n + 1, m + 1), INF)
    B = {}
    D[0, :] = [sum(1.0 if exp[k][0] == "day" else 8.0 for k in range(j)) for j in range(m + 1)]
    for i in range(1, n + 1):
        D[i, 0] = D[i - 1, 0] + 8.0
        B[(i, 0)] = "skip_row"
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            opts = [(D[i - 1, j - 1] + cost(rows[i - 1], exp[j - 1]), "match"),
                    (D[i, j - 1] + (1.0 if exp[j - 1][0] == "day" else 8.0), "skip_exp"),
                    (D[i - 1, j] + 8.0, "skip_row")]
            D[i, j], B[(i, j)] = min(opts)
    for j in range(m + 1):
        if j and (0, j) not in B:
            B[(0, j)] = "skip_exp"
    i, j, out = n, m, []
    while i > 0 or j > 0:
        mv = B[(i, j)]
        if mv == "match":
            out.append((i - 1, exp[j - 1])); i, j = i - 1, j - 1
        elif mv == "skip_exp":
            j -= 1
        else:
            i -= 1
    out.reverse()
    return out, D[n, m]


def continuity(prices, max_jump=3.0):
    """Flag a quote that differs from both the day before and the day after
    by more than max_jump cents while those two agree with each other."""
    series = defaultdict(list)
    for r in prices:
        series[(r["commodity"], r["grade"], r["market"], r["contract_month"], r["contract_label"], r["price_type"])].append(r)
    out = []
    for k, rows in series.items():
        rows.sort(key=lambda r: r["date"])
        for a, b, c in zip(rows, rows[1:], rows[2:]):
            if abs(b["price"] - a["price"]) > max_jump and abs(b["price"] - c["price"]) > max_jump and abs(a["price"] - c["price"]) <= max_jump:
                out.append({"month": b["date"][:7], "date": b["date"], "column": "|".join(k[:5]), "check": "price_jump",
                            "detail": f"{a['price']} -> {b['price']} -> {c['price']}", "row": b["_rc"][0], "col": b["_rc"][1]})
    return out


def ohlc(prices):
    """Where a contract has opening, highest, lowest and closing prices for a
    day, the high must be the largest and the low the smallest of them."""
    day = defaultdict(dict)
    for r in prices:
        t = r["price_type"]
        base = t.split("_")[0]
        if base in ("open", "high", "low", "close"):
            k = (r["date"], r["commodity"], r["grade"], r["contract_month"], r["contract_label"])
            d = day[k].setdefault(base, [])
            d.append(r)
    out = []
    for k, d in day.items():
        if "high" not in d or "low" not in d:
            continue
        hi = max(r["price"] for r in d["high"])
        lo = min(r["price"] for r in d["low"])
        bad = [r for t in ("open", "close", "high", "low") for r in d.get(t, []) if not lo <= r["price"] <= hi]
        if bad:
            r = bad[0]
            out.append({"month": k[0][:7], "date": k[0], "column": f"{k[4]} {k[2]}", "check": "ohlc",
                        "detail": f"{r['price_type']} {r['price']} outside low {lo} / high {hi}",
                        "row": r["_rc"][0], "col": r["_rc"][1]})
    return out


def spreads(prices, min_days=8, tol=0.99):
    """Units-digit misreads (65 for 66) are too small for the jump check, but
    most series here move in lockstep with another (No. 1 Hard is usually
    No. 1 Northern + 1). For every pair of series whose daily difference is
    nearly constant, flag a day where the difference moves by >= 1 cent from
    the median of the 8 surrounding days while most of those days agree."""
    S = defaultdict(dict)
    for r in prices:
        if r["price_type"] in ("quote", "range_low", "close", "close_low"):
            S[(r["commodity"], r["grade"], r["market"], r["contract_month"], r["contract_label"])][r["date"]] = r
    keys = sorted(S)
    out = []
    for ai, a in enumerate(keys):
        for b in keys[ai + 1:]:
            common = sorted(set(S[a]) & set(S[b]))
            if len(common) < min_days:
                continue
            d = [S[a][t]["price"] - S[b][t]["price"] for t in common]
            if np.std(d) > 1.0:
                continue
            for i, t in enumerate(common):
                w = d[max(0, i - 4):i] + d[i + 1:i + 5]
                med = float(np.median(w))
                if abs(d[i] - med) >= tol and sum(abs(x - med) < 0.3 for x in w) >= 6:
                    ra, rb = S[a][t], S[b][t]
                    out.append({"month": t[:7], "date": t, "column": f"{a[4]} {a[1]} vs {b[4]} {b[1]}", "check": "spread",
                                "detail": f"{ra['price']} vs {rb['price']}: difference {d[i]:+.3f}, usually {med:+.3f}",
                                "row": f"{ra['_rc'][0]}", "col": f"{ra['_rc'][1]}/{rb['_rc'][1]}"})
    return out


def write(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or (list(rows[0].keys()) if rows else [])
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, restval="")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1])
