"""Write layouts/mpls_1889.json (column headers copied from the page images).

    python3 scripts/ocr/layouts/make_mpls_1889.py

Seventh annual report (year 1889): "Daily record of the Minneapolis wheat
market", one sideways page per month. Columns: date, receipts, shipments,
stocks (weekly, on the total rows only; not read), four columns for each of
No. 1 Hard, No. 1 Northern and No. 2 Northern (futures; in August the first is
cash; a column headed with dots is empty), and No. 1 Hard on track.
"""
import json
from pathlib import Path

H, N1, N2 = "No. 1 Hard", "No. 1 Northern", "No. 2 Northern"
HEAD = ["date", "receipts", "shipments", "blank"]  # 'blank' = stocks column, printed on total rows only
TAIL = ["track|No. 1 Hard"]


def grade(g, months):
    out = []
    for m in months:
        if m is None:
            out.append("blank")
        elif m == "Cash.":
            out.append(f"cash|{g}")
        else:
            out.append(f"future|{g}|{m}")
    return out


def cols(hard, nor1=None, nor2=None):
    nor1 = nor1 or hard
    nor2 = nor2 or hard
    return HEAD + grade(H, hard) + grade(N1, nor1) + grade(N2, nor2) + TAIL


SPEC = [  # month, PDF page, columns (None = headed with dots)
    ("1889-01", 60, cols(["Jan.", "Feb.", None, "May."])),
    ("1889-02", 61, cols(["Feb.", "Mar.", "May.", None], ["Feb.", "Mar.", "May.", "July."], ["Feb.", "Mar.", "May.", "July."])),
    ("1889-03", 62, cols(["Mar.", "April.", "May.", "July."])),
    ("1889-04", 63, cols(["April.", "May.", "July.", None])),
    ("1889-05", 64, cols(["May.", "July.", None, None], ["May.", "July.", "Sept.", None], ["May.", "July.", "Sept.", None])),
    ("1889-06", 65, cols([None, "June.", "July.", None], ["June.", "July.", "Sept.", "Dec."], ["June.", "July.", None, None])),
    ("1889-07", 66, cols(["July.", None, None, None], ["July.", "Aug.", "Sept.", "Dec."], ["July.", None, None, None])),
    ("1889-08", 67, cols(["Cash.", "Aug.", "Sept.", "Dec."])),
    ("1889-09", 68, cols(["Sept.", "Oct.", "Dec.", "May."])),
    ("1889-10", 69, cols(["Oct.", "Nov.", "Dec.", "May."])),
    ("1889-11", 70, cols(["Nov.", "Dec.", "May.", None])),
    ("1889-12", 71, cols(["Dec.", "Jan.", "May.", None])),
]
# From June 24 the fourth No. 1 Northern column, headed Dec., carries Aug. instead:
# "Aug." is printed in that column on the 24th, and its one later quote (86 on the
# 29th, between July 98 and Sept. 84 1/2) is the August contract.
COLUMNS_FROM = {
    "1889-06": [{"day": 24, "columns": cols([None, "June.", "July.", None], ["June.", "July.", "Sept.", "Aug."], ["June.", "July.", None, None])}],
}
# Column right edges on the upright page after scale and deskew, 3 px right of
# the printed bar/rule (figures run right up to it). Receipts, shipments and
# stocks from the bars after the weekly totals, read by eye; the twelve price
# columns are of equal width (about 113 px), fitted to the rule fragments seen
# in the gaps between rows; the right end is the table's right rule.
GRID_X = {
    60: [555, 752, 949, 1131, 1245, 1359, 1472, 1586, 1700, 1813, 1927, 2042, 2155, 2267, 2382, 2492, 2786],
    61: [566, 763, 960, 1141, 1255, 1368, 1481, 1595, 1709, 1821, 1936, 2049, 2163, 2276, 2387, 2503, 2801],
    62: [533, 731, 925, 1113, 1224, 1337, 1453, 1566, 1679, 1792, 1905, 2019, 2132, 2245, 2359, 2472, 2750],
    63: [548, 747, 941, 1128, 1241, 1355, 1470, 1582, 1696, 1809, 1922, 2036, 2146, 2261, 2374, 2490, 2768],
    64: [530, 727, 921, 1119, 1231, 1345, 1457, 1571, 1678, 1791, 1911, 2024, 2137, 2250, 2364, 2478, 2760],
    65: [545, 743, 937, 1121, 1235, 1348, 1461, 1575, 1689, 1799, 1915, 2029, 2140, 2256, 2369, 2483, 2768],
    66: [534, 734, 928, 1114, 1226, 1341, 1455, 1568, 1681, 1795, 1909, 2022, 2135, 2249, 2363, 2476, 2769],
    67: [559, 754, 950, 1145, 1258, 1369, 1481, 1593, 1703, 1816, 1930, 2042, 2153, 2265, 2377, 2489, 2775],
    68: [540, 736, 932, 1119, 1232, 1345, 1457, 1569, 1685, 1798, 1909, 2027, 2136, 2249, 2362, 2475, 2774],
    69: [551, 747, 943, 1129, 1241, 1354, 1468, 1580, 1695, 1806, 1922, 2035, 2148, 2261, 2375, 2488, 2773],
    70: [544, 740, 936, 1122, 1233, 1347, 1459, 1574, 1687, 1798, 1910, 2026, 2139, 2252, 2364, 2478, 2760],
    71: [548, 745, 940, 1130, 1242, 1355, 1470, 1582, 1695, 1809, 1922, 2034, 2147, 2259, 2374, 2486, 2748],
}


def main():
    pages = []
    for m, leaf, c in SPEC:
        pages.append({"month": m, "leaf": leaf, "page": leaf - 5, "columns": c, "grid_x": GRID_X[leaf]})
        if m in COLUMNS_FROM:
            pages[-1]["columns_from"] = COLUMNS_FROM[m]
    cfg = {
        "source_id": "coo_31924096326123",
        "source_url": "https://hdl.handle.net/2027/coo.31924096326123",
        "exchange": "MPLS",
        "commodity": "wheat",
        "image_pattern": "data/raw/hathi/coo_31924096326123/coo_31924096326123_{leaf:04d}.png",
        "scan_page_field": "pdf_page",
        "notes": ("Seventh annual report (year 1889), HathiTrust coo.31924096326123 (Cornell copy). 'leaf' is the PDF "
                  "page; page images from branch raw/mpls-table-pages (raw_pages/mpls/mpls_1889_pp*.pdf, lossless "
                  "extracts of Ben's HathiTrust PDF). Monthly tables 'Daily record of the Minneapolis wheat market', "
                  "printed pp. 55-66, sideways. Columns: receipts, shipments, stocks (total rows only, not read), "
                  "futures by grade and delivery month (cash in August), No. 1 Hard on track. Prices of a dollar or "
                  "more are printed '1 04' (104 cents)."),
        "scale": 0.57,
        "rotation": "cw",
        "glyph_params": {"FRAC_MAX_W": 32, "FRAC_GAP": 10, "SPLIT_W": 34, "DASH_NOMERGE": True, "ARC_MAX_W": 9,
                         "ARC_GAP": 7, "THIN_RULE_H": 12, "MIN_GLYPH_W": 3, "MAX_GLYPH_W": 24},
        "dot_is_dash": True,
        "merge_fractions_with_model": True,
        "merge_model": "scripts/ocr/models/mpls1893_glyphs.npz",
        "glyph_model": "scripts/ocr/models/mpls1889_glyphs.npz",  # mpls1890 + 650 labelled 1889 glyphs (models/labels/mpls1889/)
        "glyph_overrides": "scripts/ocr/models/coo_31924096326123_overrides.csv",
        "cell_overrides": "scripts/ocr/models/coo_31924096326123_cell_overrides.csv",
        "checks_reviewed": "scripts/ocr/models/coo_31924096326123_checks_reviewed.csv",
        "pages": pages,
    }
    out = Path(__file__).with_name("mpls_1889.json")
    json.dump(cfg, open(out, "w"), indent=1)
    print("wrote", out)


if __name__ == "__main__":
    main()
