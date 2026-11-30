"""Parse a hand-read table file (data/interim/hand/*.txt) into cells.

Format: '@ <month> cols <c0> <c1> ...' starts a page (column indices of the layout);
'<row>: <v0> <v1> ...' gives one row's cells in that column order. Values use
unicode fractions (61⅛), ranges 'a-b' (61¾-61⅞, 61¾-⅞ style not used), '-' for
no quote, a trailing B/S/N (bid/sellers/nominal) and '!' (doubtful print).
"""
import re
from fractions import Fraction

UF = {"⅛": "1/8", "¼": "1/4", "⅜": "3/8", "½": "1/2", "⅝": "5/8", "¾": "3/4", "⅞": "7/8"}


def to_ascii(v):
    """'61⅛' -> '611/8' (the pipeline's cell text), keeping '-', B/S/N and '!'."""
    for k, a in UF.items():
        v = v.replace(k, a)
    return v


def value(v):
    """Cents as float for a single figure like '61⅛' (no suffixes)."""
    m = re.fullmatch(r"(\d{1,3})([⅛¼⅜½⅝¾⅞])?", v)
    if not m:
        return None
    x = Fraction(int(m.group(1)))
    if m.group(2):
        x += Fraction(UF[m.group(2)])
    return float(x)


def parse(path):
    pages, cur = {}, None
    for ln in open(path, encoding="utf-8"):
        ln = ln.split("#")[0].strip()
        if not ln:
            continue
        if ln.startswith("@"):
            _, month, _, *cols = ln.split()
            cur = pages.setdefault(month, {"cols": [int(c) for c in cols], "rows": {}})
            if cur["cols"] != [int(c) for c in cols]:
                raise ValueError(f"{month}: column list changed")
            continue
        r, rest = ln.split(":", 1)
        vals = rest.split()
        if len(vals) != len(cur["cols"]):
            raise ValueError(f"{path}: row {r} has {len(vals)} values for {len(cur['cols'])} columns: {ln}")
        cur["rows"][int(r)] = vals
    return pages
