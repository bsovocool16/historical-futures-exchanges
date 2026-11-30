"""Write layouts/mpls_1895.json and layouts/mpls_1896.json (column headers copied from the page images).

    python3 scripts/ocr/layouts/make_mpls_1895.py

Page images: lossless extracts of Ben's HathiTrust PDFs (branch raw/mpls-table-pages), rendered to
data/raw/hathi/<source_id>/<source_id>_<pdf page:04d>.png.
"""
import json
from pathlib import Path

N = "No. 1 Northern"
TRACK = ["track|No. 1 Hard|close", "track|No. 1 Northern|close", "track|No. 2 Northern|close"]
OLD_TRACK = ["track|Old No. 1 Hard|close", "track|Old No. 1 Northern|close", "track|Old No. 2 Northern|close"]
NEW_TRACK = ["track|New No. 1 Hard|close", "track|New No. 1 Northern|close", "track|New No. 2 Northern|close"]


def f(label, pt="close", grade=N):
    return f"future|{grade}|{label}|{pt}"


def ohlc(label):
    return [f(label, t) for t in ("open", "high", "low", "close")]


def std(m, ohlc_m, right, track=TRACK):
    """Hard current month, No. 1 Nor. current month, O/H/L/C of the active
    contract, further contract closes, No. 2 Nor. current month, track."""
    return ["date", f(m, grade="No. 1 Hard"), f(m)] + ohlc(ohlc_m) + [f(x) for x in right] \
        + [f(m, grade="No. 2 Northern")] + track


SPEC = {
    1895: ("coo_31924096326164", 7, "Thirteenth", [
        ("1895-01", 58, std("January.", "May.", ["July."])),
        ("1895-02", 59, std("February.", "May.", ["July."])),
        ("1895-03", 60, std("March.", "May.", ["July.", "Sept."])),
        ("1895-04", 61, std("April.", "May.", ["July.", "Sept."])),
        ("1895-05", 62, std("May.", "July.", ["Sept."])),
        ("1895-06", 63, std("June.", "July.", ["Sept.", "Dec."])),
        ("1895-07", 64, std("July.", "September.", ["Dec."])),
        ("1895-08", 65, std("Aug.", "September.", ["Dec.", "May."], OLD_TRACK + NEW_TRACK)),
        ("1895-09", 66, std("Sept.", "December.", ["May."])),
        ("1895-10", 67, std("October.", "December.", ["May."])),
        ("1895-11", 68, std("Nov.", "December.", ["May."])),
        ("1895-12", 69, std("Dec.", "May.", [])),
    ]),
    1896: ("coo_31924096326172", 5, "Fourteenth", [
        ("1896-01", 58, std("January.", "May.", ["July."])),
        ("1896-02", 59, std("February.", "May.", ["July."])),
        ("1896-03", 60, std("March.", "May.", ["July."])),
        ("1896-04", 61, std("April.", "May.", ["Sept.", "July."])),
        ("1896-05", 62, std("May.", "July.", ["Sept."])),
        ("1896-06", 63, std("June.", "July.", ["Sept."])),
        ("1896-07", 64, std("July.", "September.", ["Dec."])),
        ("1896-08", 65, std("August.", "September.", ["Dec."], OLD_TRACK + NEW_TRACK)),
        ("1896-09", 66, std("Sept.", "December.", ["May."], OLD_TRACK + NEW_TRACK)),
        ("1896-10", 67, std("October.", "December.", ["May."], OLD_TRACK + NEW_TRACK)),
        ("1896-11", 68, std("November.", "December.", ["May."])),
        ("1896-12", 69, std("December.", "May.", ["September."])),
    ]),
}

# hand-measured column right edges (upright, scaled page px), one per column incl. the date column;
# the rules are too faint/broken for layout.column_lines on these scans
EXTRA = {
    "1895-01": {"grid_x": [703, 886, 1088, 1271, 1452, 1650, 1851, 2033, 2216, 2414, 2616, 2871]},
    "1895-02": {"grid_x": [769, 956, 1155, 1336, 1517, 1718, 1917, 2098, 2280, 2480, 2680, 2880]},
    "1895-03": {"grid_x": [718, 902, 1101, 1284, 1465, 1665, 1864, 2045, 2226, 2427, 2554, 2682, 2853]},
    "1895-04": {"grid_x": [702, 886, 1087, 1270, 1452, 1651, 1850, 2033, 2216, 2414, 2544, 2670, 2860]},
    "1895-05": {"scale": 1.16},  # this leaf was scanned at half the resolution of the others
    "1895-06": {"grid_x": [748, 933, 1132, 1314, 1495, 1695, 1903, 2085, 2266, 2466, 2593, 2721, 2880]},
    "1895-07": {"grid_x": [720, 902, 1101, 1285, 1466, 1665, 1865, 2048, 2230, 2430, 2630, 2877]},
    "1895-09": {"grid_x": [708, 893, 1095, 1277, 1460, 1659, 1859, 2041, 2223, 2420, 2624, 2869]},
    "1895-10": {"grid_x": [733, 918, 1118, 1294, 1470, 1671, 1870, 2046, 2223, 2423, 2625, 2871]},
    "1895-11": {"grid_x": [713, 897, 1097, 1280, 1462, 1661, 1861, 2044, 2226, 2425, 2627, 2871]},
    "1895-12": {"grid_x": [915, 1115, 1291, 1468, 1668, 1867, 2044, 2220, 2420, 2623, 2869]},
    "1896-01": {"grid_x": [836, 1021, 1205, 1389, 1575, 1759, 1944, 2130, 2314, 2497, 2684, 2897]},
    "1896-02": {"grid_x": [838, 1022, 1207, 1392, 1576, 1761, 1945, 2131, 2315, 2500, 2684, 2898]},
    "1896-03": {"grid_x": [818, 1003, 1188, 1373, 1557, 1742, 1926, 2113, 2297, 2481, 2665, 2879]},
    "1896-04": {"grid_x": [652, 835, 1020, 1204, 1387, 1571, 1755, 1939, 2124, 2307, 2491, 2675, 2889]},
    "1896-05": {"grid_x": [849, 1033, 1218, 1403, 1588, 1773, 1957, 2144, 2329, 2513, 2697, 2912]},
    "1896-06": {"grid_x": [847, 1031, 1215, 1400, 1584, 1770, 1954, 2141, 2324, 2507, 2692, 2906]},
    "1896-07": {"grid_x": [825, 1009, 1194, 1379, 1564, 1749, 1934, 2118, 2303, 2488, 2672, 2888]},
    "1896-08": {"grid_x": [553, 737, 919, 1104, 1288, 1472, 1657, 1851, 2035, 2161, 2295, 2423, 2549, 2685, 2870]},
    "1896-09": {"grid_x": [552, 737, 921, 1105, 1290, 1474, 1659, 1846, 2030, 2162, 2299, 2425, 2551, 2679, 2865]},
    "1896-10": {"grid_x": [567, 751, 936, 1121, 1312, 1496, 1680, 1865, 2050, 2177, 2313, 2439, 2566, 2694, 2881]},
    "1896-11": {"grid_x": [824, 1008, 1192, 1377, 1560, 1748, 1932, 2118, 2302, 2485, 2669, 2883]},
    "1896-12": {"grid_x": [851, 1035, 1220, 1405, 1590, 1775, 1959, 2147, 2330, 2514, 2699, 2912]},
}

BASE = {
    "exchange": "MPLS",
    "commodity": "wheat",
    "scan_page_field": "pdf_page",
    "scale": 0.58,
    "rotation": "cw",
    "weekly_totals": False,
    "min_row_prices": 3,
    "dot_is_dash": True,
    "glyph_params": {"FRAC_MAX_W": 32, "FRAC_GAP": 10, "SPLIT_W": 28, "DASH_NOMERGE": True, "ARC_MAX_W": 9,
                     "ARC_GAP": 7, "THIN_RULE_H": 12, "MIN_GLYPH_W": 3, "MAX_GLYPH_W": 17, "SPLIT_FLAT_W": 24,
                     "INT_PITCH": 14.5, "LINE_H": 23, "FRAC_DESC": 2},
    "merge_fractions_with_model": True,
    "merge_model": "scripts/ocr/models/mpls1893_glyphs.npz",
}
# where the text line is placed from the row centre (glyph_params LINE_AT_CY, LINE_TALL): 1895's type is broken
# (digits fall apart into short pieces); in 1896 heavy fractions run into the rows above and below
LINE_PARAMS = {1895: {"LINE_AT_CY": 1}, 1896: {"LINE_AT_CY": 0, "LINE_TALL": 4}}


def main():
    for year, (src, off, nth, spec) in SPEC.items():
        hid = src.replace("_", ".", 1)
        pages = [dict({"month": m, "leaf": leaf, "page": leaf - off, "columns": cols}, **EXTRA.get(m, {}))
                 for m, leaf, cols in spec]
        cfg = {"source_id": src, "source_url": f"https://hdl.handle.net/2027/{hid}"}
        cfg.update(json.loads(json.dumps(BASE)))
        cfg["glyph_params"].update(LINE_PARAMS[year])
        cfg.update({
            "image_pattern": f"data/raw/hathi/{src}/{src}_{{leaf:04d}}.png",
            "notes": (f"{nth} annual report (year {year}), HathiTrust {hid} (Cornell copy), PDF supplied by Ben; "
                      "the 12 table pages were extracted losslessly to branch raw/mpls-table-pages. 'leaf' is the "
                      "PDF page. Monthly tables 'giving the opening, highest, lowest and closing price of "
                      "Minneapolis wheat market', sideways. August (and in 1896 September-October) quote "
                      "old-crop and new-crop track prices."),
            "glyph_model": f"scripts/ocr/models/mpls{year}_glyphs.npz",
            "glyph_overrides": f"scripts/ocr/models/{src}_overrides.csv",
            "cell_overrides": f"scripts/ocr/models/{src}_cell_overrides.csv",
            "checks_reviewed": f"scripts/ocr/models/{src}_checks_reviewed.csv",
            "pages": pages,
        })
        out = Path(__file__).with_name(f"mpls_{year}.json")
        json.dump(cfg, open(out, "w"), indent=1)
        print("wrote", out)


if __name__ == "__main__":
    main()
