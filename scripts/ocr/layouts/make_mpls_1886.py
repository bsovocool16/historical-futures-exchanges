"""Write layouts/mpls_1886.json (column headers copied from the page images).

    python3 scripts/ocr/layouts/make_mpls_1886.py

Fourth annual report (year 1886): one sideways page per month, "closing prices".
Columns: date, receipts, shipments, wheat in store (weekly, on the total rows
only), then for No. 1 Hard, No. 1 Northern and No. 2 Northern a cash price and
three futures, then sales (cars, bushels in store), which are not read.
"""
import json
from pathlib import Path

H, N1, N2 = "No. 1 Hard", "No. 1 Northern", "No. 2 Northern"


def cols(months):
    out = ["date", "receipts", "shipments", "blank"]
    for g in (H, N1, N2):
        out += [f"cash|{g}"] + [f"future|{g}|{m}" for m in months]
    return out + ["blank", "blank"]


SPEC = [  # month, PDF page, delivery months as printed (same for all three grades)
    ("1886-01", 57, ["Feb.", "Mar.", "May."]),
    ("1886-02", 58, ["Mar.", "Apr.", "May."]),
    ("1886-03", 59, ["Apr.", "May", "June"]),
    ("1886-04", 60, ["May.", "June.", "July."]),
    ("1886-05", 61, ["June.", "July.", "Aug."]),
    ("1886-06", 62, ["July", "Aug.", "Sept."]),
    ("1886-07", 63, ["Aug.", "Sept.", "Oct."]),
    ("1886-08", 64, ["Sept.", "Oct.", "Nov."]),
    ("1886-09", 65, ["Oct.", "Nov.", "Dec."]),
    ("1886-10", 66, ["Nov.", "Dec", "May."]),
    ("1886-11", 67, ["Dec.", "Jan.", "May."]),
    ("1886-12", 68, ["Jan.", "Feb.", "May."]),
]
# 300 dpi colour scans among the 600 dpi bilevel pages: scaled up to the same size
PAGE_SCALE = {57: 1.14, 62: 1.14, 63: 1.14, 64: 1.14, 65: 1.14, 67: 1.14}
# Column right edges on the upright page after scale and deskew. Fitted to the
# rule fragments with one column template (widths from page 57) and checked on
# overlays: the rules are broken and dashed, too faint for column_lines.
GRID_X = {
    57: [769, 921, 1074, 1226, 1321, 1416, 1511, 1606, 1702, 1798, 1893, 1989, 2084, 2179, 2275, 2369, 2493, 2645],
    58: [754, 906, 1058, 1209, 1305, 1400, 1495, 1590, 1685, 1780, 1875, 1971, 2066, 2162, 2258, 2353, 2477, 2633],
    59: [780, 932, 1083, 1235, 1330, 1425, 1521, 1616, 1711, 1807, 1901, 1998, 2093, 2188, 2284, 2380, 2503, 2657],
    60: [782, 934, 1085, 1237, 1333, 1427, 1523, 1618, 1713, 1808, 1904, 1999, 2094, 2189, 2285, 2380, 2504, 2656],
    61: [778, 930, 1081, 1233, 1327, 1422, 1517, 1612, 1707, 1802, 1897, 1993, 2088, 2183, 2279, 2375, 2498, 2653],
    62: [760, 913, 1065, 1217, 1312, 1408, 1503, 1598, 1694, 1789, 1885, 1980, 2076, 2171, 2266, 2361, 2485, 2636],
    63: [755, 907, 1058, 1209, 1302, 1399, 1494, 1589, 1684, 1779, 1875, 1969, 2066, 2161, 2257, 2352, 2476, 2630],
    64: [787, 939, 1091, 1243, 1338, 1433, 1528, 1623, 1718, 1813, 1907, 2004, 2098, 2193, 2287, 2382, 2505, 2659],
    65: [778, 931, 1084, 1235, 1330, 1426, 1521, 1616, 1711, 1806, 1901, 1996, 2091, 2186, 2281, 2376, 2500, 2651],
    66: [774, 927, 1079, 1231, 1326, 1422, 1517, 1612, 1708, 1803, 1898, 1993, 2088, 2183, 2278, 2373, 2496, 2648],
    67: [774, 924, 1077, 1229, 1323, 1418, 1513, 1607, 1703, 1798, 1893, 1987, 2082, 2178, 2273, 2369, 2493, 2647],
    68: [775, 926, 1078, 1231, 1327, 1421, 1516, 1611, 1707, 1802, 1898, 1993, 2087, 2183, 2278, 2372, 2496, 2645],
}


def main():
    pages = []
    for m, leaf, months in SPEC:
        p = {"month": m, "leaf": leaf, "page": leaf - 7, "columns": cols(months), "grid_x": GRID_X[leaf]}
        if leaf in PAGE_SCALE:
            p["scale"] = PAGE_SCALE[leaf]
        pages.append(p)
    cfg = {
        "source_id": "coo_31924096326107",
        "source_url": "https://hdl.handle.net/2027/coo.31924096326107",
        "exchange": "MPLS",
        "commodity": "wheat",
        "image_pattern": "data/raw/hathi/coo_31924096326107/coo_31924096326107_{leaf:04d}.png",
        "scan_page_field": "pdf_page",
        "notes": ("Fourth annual report (year 1886), HathiTrust coo.31924096326107 (Cornell copy), PDF supplied by Ben. "
                  "'leaf' is the PDF page. Monthly tables 'a daily record of the Minneapolis wheat market', closing "
                  "prices, printed pp. 50-61, sideways. Cash and three futures for each of No. 1 Hard, No. 1 Northern "
                  "and No. 2 Northern. The 'in store' column (weekly, total rows) and the sales columns are not read."),
        "scale": 0.57,
        "rotation": "cw",
        "glyph_params": {"FRAC_MAX_W": 32, "FRAC_GAP": 10, "SPLIT_W": 27, "SPLIT_RUN_PENALTY": 2, "DASH_NOMERGE": True, "ARC_MAX_W": 9,
                         "ARC_GAP": 7, "COMMA_NOMERGE": True, "THIN_RULE_H": 12, "MIN_GLYPH_W": 3, "MAX_GLYPH_W": 24},
        "merge_fractions_with_model": True,
        "count_parens": True,  # a ( or ) in receipts/shipments is half a 0 or a comma
        "merge_model": "scripts/ocr/models/mpls1891_glyphs.npz",  # fixed, so glyph cuts (and labels/) stay stable
        "glyph_model": "scripts/ocr/models/mpls1886_glyphs.npz",
        "glyph_overrides": "scripts/ocr/models/coo_31924096326107_overrides.csv",
        "cell_overrides": "scripts/ocr/models/coo_31924096326107_cell_overrides.csv",
        "checks_reviewed": "scripts/ocr/models/coo_31924096326107_checks_reviewed.csv",
        "pages": pages,
    }
    out = Path(__file__).with_name("mpls_1886.json")
    json.dump(cfg, open(out, "w"), indent=1)
    print("wrote", out)


if __name__ == "__main__":
    main()
