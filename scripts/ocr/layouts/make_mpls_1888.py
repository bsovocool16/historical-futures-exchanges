"""Write layouts/mpls_1888.json (column headers copied from the page images).

    python3 scripts/ocr/layouts/make_mpls_1888.py

Sixth annual report (year 1888): "Daily record of the Minneapolis wheat
market", one sideways page per month. Columns: date, receipts, shipments,
stocks (weekly, on the total rows only; not read), four futures columns for each
of No. 1 Hard, No. 1 Northern and No. 2 Northern (a column headed with dots is
empty), and No. 1 Hard on track. No flax column.
"""
import json
from pathlib import Path

H, N1, N2 = "No. 1 Hard", "No. 1 Northern", "No. 2 Northern"
HEAD = ["date", "receipts", "shipments", "blank"]  # 'blank' = stocks column, printed on total rows only
TAIL = ["track|No. 1 Hard"]


def cols(months):
    """Same delivery months for all three grades (None = column headed with dots)."""
    f = lambda g: [f"future|{g}|{m}" if m else "blank" for m in months]
    return HEAD + f(H) + f(N1) + f(N2) + TAIL


SPEC = [  # month, PDF page, delivery months as printed
    ("1888-01", 56, ["Jan.", "Feb.", None, "May."]),
    ("1888-02", 57, ["Feb.", "Mar.", None, "May."]),
    ("1888-03", 58, ["Mar.", "Apr.", "May.", "June."]),
    ("1888-04", 59, ["April.", "May.", "June.", "July."]),  # middle group misprinted "No. 2 Northern"
    ("1888-05", 60, ["May.", "June.", "July.", None]),
    ("1888-06", 61, ["June.", "July.", "Aug.", None]),
    ("1888-07", 62, ["July.", "Aug.", "Sept.", None]),
    ("1888-08", 63, ["Aug.", "Sep.", "Oct.", None]),
    ("1888-09", 64, ["Sep.", "Oct.", "Nov.", None]),
    ("1888-10", 65, ["Oct.", "Nov.", "Dec.", "May."]),
    ("1888-11", 66, ["Nov.", "Dec.", "May.", None]),
    ("1888-12", 67, ["Dec.", "Jan.", "Feb.", "May."]),  # middle group misprinted "No. 2 Northern"
]
# 300 dpi scans among the 600 dpi bilevel pages: scaled up to the same size
PAGE_SCALE = {58: 1.14, 61: 1.14}
# Column right edges on the upright page after scale and deskew: a template from
# page 56 fitted (shift and stretch) to the long vertical rule segments of each
# page, each edge then snapped to the nearest rule; overlays checked by eye.
GRID_X = {
    56: [909, 1061, 1213, 1367, 1460, 1555, 1651, 1745, 1840, 1935, 2030, 2125, 2220, 2316, 2411, 2507, 2645],
    57: [915, 1069, 1219, 1371, 1466, 1564, 1660, 1752, 1849, 1944, 2040, 2132, 2228, 2323, 2421, 2517, 2654],
    58: [877, 1031, 1183, 1335, 1431, 1526, 1620, 1715, 1809, 1904, 1999, 2095, 2190, 2286, 2380, 2476, 2614],
    59: [888, 1044, 1197, 1345, 1443, 1535, 1633, 1725, 1821, 1918, 2012, 2107, 2201, 2298, 2393, 2489, 2628],
    60: [870, 1022, 1176, 1329, 1425, 1520, 1615, 1710, 1807, 1902, 1997, 2092, 2188, 2283, 2378, 2475, 2614],
    61: [881, 1028, 1185, 1337, 1431, 1527, 1619, 1716, 1809, 1907, 1999, 2097, 2192, 2285, 2380, 2475, 2615],
    62: [881, 1029, 1180, 1338, 1432, 1527, 1620, 1716, 1811, 1907, 2004, 2097, 2195, 2288, 2384, 2479, 2621],
    63: [876, 1029, 1180, 1332, 1428, 1525, 1618, 1714, 1809, 1903, 1999, 2093, 2190, 2285, 2380, 2475, 2615],
    64: [881, 1034, 1182, 1337, 1434, 1529, 1624, 1715, 1816, 1912, 2006, 2101, 2198, 2293, 2390, 2483, 2623],
    65: [872, 1024, 1178, 1331, 1427, 1522, 1619, 1713, 1807, 1904, 2000, 2095, 2190, 2286, 2382, 2477, 2616],
    66: [872, 1024, 1176, 1328, 1424, 1519, 1614, 1709, 1805, 1900, 1994, 2091, 2185, 2281, 2375, 2472, 2611],
    67: [873, 1030, 1182, 1334, 1426, 1520, 1620, 1715, 1810, 1902, 1999, 2096, 2187, 2283, 2381, 2473, 2614],
}


def main():
    pages = []
    for m, leaf, months in SPEC:
        p = {"month": m, "leaf": leaf, "page": leaf - 5, "columns": cols(months), "grid_x": GRID_X[leaf]}
        if leaf in PAGE_SCALE:
            p["scale"] = PAGE_SCALE[leaf]
        pages.append(p)
    cfg = {
        "source_id": "coo_31924096326115",
        "source_url": "https://hdl.handle.net/2027/coo.31924096326115",
        "exchange": "MPLS",
        "commodity": "wheat",
        "image_pattern": "data/raw/hathi/coo_31924096326115/coo_31924096326115_{leaf:04d}.png",
        "scan_page_field": "pdf_page",
        "notes": ("Sixth annual report (year 1888), HathiTrust coo.31924096326115 (Cornell copy). 'leaf' is the PDF "
                  "page; page images from branch raw/mpls-table-pages (raw_pages/mpls/mpls_1888_pp*.pdf, lossless "
                  "extracts of Ben's HathiTrust PDF). Monthly tables 'Daily record of the Minneapolis wheat market', "
                  "printed pp. 51-62, sideways. Columns: receipts, shipments, stocks (total rows only, not read), "
                  "futures by grade and delivery month, No. 1 Hard on track. Prices of a dollar or more are printed "
                  "'1 04' (104 cents)."),
        "scale": 0.57,
        "rotation": "cw",
        "cell_pad": [4, 0],  # figures run up to the rule; the default 3 px right pad clipped the last 0
        "glyph_params": {"INT_PITCH": 15, "INT_SPLIT_GAP": 9, "INT_RUNS": ["receipts", "shipments"], "FRAC_MAX_W": 32, "FRAC_GAP": 10, "SPLIT_W": 27, "SPLIT_RUN_PENALTY": 2, "DASH_NOMERGE": True,
                         "ARC_MAX_W": 9, "ARC_GAP": 7, "COMMA_NOMERGE": True, "THIN_RULE_H": 12, "MIN_GLYPH_W": 3,
                         "MAX_GLYPH_W": 24},
        "dot_is_dash": True,
        "merge_fractions_with_model": True,
        "count_parens": True,  # a ( or ) in receipts/shipments is half a 0 or a comma
        "merge_model": "scripts/ocr/models/mpls1891_glyphs.npz",
        "glyph_model": "scripts/ocr/models/mpls1888_glyphs.npz",
        "glyph_overrides": "scripts/ocr/models/coo_31924096326115_overrides.csv",
        "cell_overrides": "scripts/ocr/models/coo_31924096326115_cell_overrides.csv",
        "checks_reviewed": "scripts/ocr/models/coo_31924096326115_checks_reviewed.csv",
        "pages": pages,
    }
    out = Path(__file__).with_name("mpls_1888.json")
    json.dump(cfg, open(out, "w"), indent=1)
    print("wrote", out)


if __name__ == "__main__":
    main()
