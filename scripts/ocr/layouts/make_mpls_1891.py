"""Write layouts/mpls_1891.json (column headers copied from the page images).

    python3 scripts/ocr/layouts/make_mpls_1891.py

Same table as 1892: receipts, shipments, futures by grade and delivery month,
track prices and cash flax, with weekly totals.
"""
import json
from pathlib import Path

H, N1, N2 = "No. 1 Hard", "No. 1 Northern", "No. 2 Northern"
TAIL = ["track|No. 1 Hard", "track|No. 1 Northern", "track|No. 2 Northern", "cash_flax"]


def cols(hard, nor1, nor2):
    f = lambda g, ms: [f"future|{g}|{m}" if m else "blank" for m in ms]
    return ["date", "receipts", "shipments"] + f(H, hard) + f(N1, nor1) + f(N2, nor2) + TAIL


SPEC = [
    ("1891-01", 68, cols(["Jan.", "Feb.", "May."], ["Jan.", "Feb.", "May."], ["Jan.", "Feb.", "May."])),
    ("1891-02", 69, cols(["Feb.", "Mar.", "May."], ["Feb.", "Mar.", "May.", "July."], ["Feb.", "Mar.", "May."])),
    ("1891-03", 70, cols(["Mar.", "Apr.", "May."], ["Mar.", "April", "May.", "July."], ["Mar.", "April.", "May."])),
    ("1891-04", 71, cols(["April.", "May.", "June."], ["April.", "May.", "June.", "July."], ["April.", "May.", "June."])),
    ("1891-05", 72, cols(["May.", "June.", "July."], ["May.", "June.", "July.", "Sept."], ["May.", "June,", "July."])),
    ("1891-06", 73, cols(["June.", None, None], ["June.", "July.", "Sept.", "Dec."], ["June.", "July.", None])),
    ("1891-07", 74, cols(["July.", None, None], ["July.", "Sept.", "Oct.", "Dec."], ["July.", None, None])),
    ("1891-08", 75, cols(["Aug.", None], ["Aug.", "Sept.", "Oct.", "Dec."], ["Aug.", None])),
    ("1891-09", 76, cols(["Sept.", "Oct.", "Dec."], ["Sept.", "Oct.", "Dec."], ["Sept.", "Oct.", "Dec."])),
    ("1891-10", 77, cols([None, None, None], ["Oct.", "Dec.", "May."], [None, None, None])),
    ("1891-11", 78, cols(["Nov.", "Dec.", "May."], ["Nov.", "Dec.", "Jan.", "May."], ["Nov.", "Dec.", "May."])),
    ("1891-12", 79, cols(["Dec.", "Jan.", "May."], ["Dec.", "Jan.", "May."], ["Dec.", "Jan.", "May."])),
]
PAGE_SCALE = {71: 1.13}
# Column right edges (upright page after scale and rotation), measured by hand with
# tmp overlays: the rules are too faint to find and the columns are not evenly spaced.
GRID_X = {
    68: [771, 952, 1106, 1230, 1355, 1479, 1603, 1728, 1852, 1975, 2100, 2222, 2347, 2527, 2708, 2860],
    69: [571, 777, 930, 1062, 1185, 1307, 1430, 1554, 1678, 1800, 1920, 2045, 2170, 2355, 2543, 2720, 2866],
    70: [328, 539, 750, 874, 1000, 1125, 1244, 1372, 1492, 1617, 1744, 1867, 1989, 2228, 2478, 2700, 2856],
    71: [332, 540, 750, 875, 1000, 1119, 1244, 1369, 1487, 1612, 1735, 1856, 1981, 2216, 2450, 2692, 2837],
    72: [322, 531, 744, 869, 997, 1112, 1240, 1362, 1487, 1606, 1737, 1856, 1981, 2219, 2456, 2700, 2844],
    73: [322, 531, 744, 870, 985, 1095, 1218, 1400, 1515, 1650, 1748, 1862, 1975, 2217, 2450, 2680, 2837],
    74: [331, 540, 752, 881, 1000, 1119, 1250, 1365, 1487, 1612, 1740, 1869, 1987, 2225, 2469, 2696, 2850],
    75: [569, 781, 994, 1110, 1250, 1370, 1485, 1606, 1727, 1852, 1990, 2230, 2455, 2687, 2837],
    76: [616, 827, 1044, 1167, 1290, 1415, 1555, 1662, 1785, 1910, 2031, 2160, 2338, 2522, 2700, 2848],
    77: [616, 827, 1044, 1167, 1290, 1415, 1555, 1662, 1785, 1910, 2031, 2160, 2338, 2522, 2700, 2848],
    78: [487, 694, 912, 1035, 1153, 1275, 1405, 1528, 1650, 1770, 1903, 2018, 2150, 2335, 2522, 2681, 2844],
    79: [756, 945, 1097, 1212, 1335, 1462, 1587, 1718, 1837, 1956, 2078, 2206, 2370, 2515, 2690, 2845],
}  # leaf 71 is a 300 dpi colour scan; the rest are 600 dpi


def main():
    pages = []
    for m, leaf, c in SPEC:
        p = {"month": m, "leaf": leaf, "page": leaf - 7, "columns": c}
        if leaf in PAGE_SCALE:
            p["scale"] = PAGE_SCALE[leaf]
        if leaf in GRID_X:
            p["grid_x"] = GRID_X[leaf]
        pages.append(p)
    cfg = {
        "source_id": "coo_31924096326131",
        "source_url": "https://hdl.handle.net/2027/coo.31924096326131",
        "exchange": "MPLS",
        "commodity": "wheat",
        "image_pattern": "data/raw/hathi/coo_31924096326131/coo_31924096326131_{leaf:04d}.png",
        "scan_page_field": "pdf_page",
        "notes": ("Ninth annual report (year 1891), HathiTrust coo.31924096326131 (Cornell copy), PDF supplied by Ben. "
                  "'leaf' is the PDF page. Monthly tables 'a daily record of the Minneapolis wheat market', printed "
                  "pp. 61-72, sideways, same layout as 1892. Prices of a dollar or more are printed '1 04' (104 cents). "
                  "The October futures group is headed 'No. 2 Northern' twice; its quoted group sits with the "
                  "No. 1 Northern track price and is read as No. 1 Northern. August's first futures group is headed "
                  "'No. 2 Nor.' the same way."),
        "scale": 0.57,
        "rotation": "cw",
        "glyph_params": {"FRAC_MAX_W": 32, "FRAC_GAP": 10, "SPLIT_W": 34, "DASH_NOMERGE": True, "ARC_MAX_W": 9,
                         "ARC_GAP": 7, "THIN_RULE_H": 12, "MIN_GLYPH_W": 3, "MAX_GLYPH_W": 24},
        "dot_is_dash": True,
        "merge_fractions_with_model": True,
        "merge_model": "scripts/ocr/models/mpls1893_glyphs.npz",  # keeps glyph cuts (and labels/) stable
        "glyph_model": "scripts/ocr/models/mpls1891_glyphs.npz",
        "glyph_overrides": "scripts/ocr/models/coo_31924096326131_overrides.csv",
        "cell_overrides": "scripts/ocr/models/coo_31924096326131_cell_overrides.csv",
        "checks_reviewed": "scripts/ocr/models/coo_31924096326131_checks_reviewed.csv",
        "pages": pages,
    }
    out = Path(__file__).with_name("mpls_1891.json")
    json.dump(cfg, open(out, "w"), indent=1)
    print("wrote", out)


if __name__ == "__main__":
    main()
