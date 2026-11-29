"""Write layouts/mpls_1890.json (column headers copied from the page images).

    python3 scripts/ocr/layouts/make_mpls_1890.py

Eighth annual report (year 1890): receipts, shipments, stocks (weekly, on the
total rows only; not read), futures by grade and delivery month, No. 1 Hard on
track (old and new crop in August and September) and cash flax.
"""
import json
from pathlib import Path

H, N1, N2 = "No. 1 Hard", "No. 1 Northern", "No. 2 Northern"
HEAD = ["date", "receipts", "shipments", "blank"]  # 'blank' = stocks column, printed on total rows only
TAIL = ["track|No. 1 Hard", "cash_flax"]
TAIL_OLD_NEW = ["track|Old No. 1 Hard", "track|New No. 1 Hard", "cash_flax"]


def cols(hard, nor1, nor2, tail=TAIL):
    f = lambda g, ms: [f"future|{g}|{m}" if m else "blank" for m in ms]
    return HEAD + f(H, hard) + f(N1, nor1) + f(N2, nor2) + tail


SPEC = [
    ("1890-01", 62, cols(["Jan.", "Feb.", "May.", None], ["Jan.", "Feb.", "May.", "June."], ["Jan.", "Feb.", "May.", None])),
    ("1890-02", 63, cols(["Feb.", "Mar.", "May.", "June."], ["Feb.", "Mar.", "May.", "June."], ["Feb.", "Mar.", "May.", "June."])),
    ("1890-03", 64, cols(["Mar.", "April.", "May.", "July."], ["Mar.", "April.", "May.", "July."], ["Mar.", "April.", "May.", "July."])),
    ("1890-04", 65, cols(["April.", "May.", "June.", "July."], ["April.", "May.", "June.", "July."], ["April.", "May.", "June.", "July."])),
    ("1890-05", 66, cols(["May.", "June.", "July.", None], ["May.", "June.", "July.", None], ["May.", "June.", "July.", None])),
    ("1890-06", 67, cols(["June.", "July.", None, None], ["June.", "July.", "Aug.", "Sept."], ["June.", "July.", None, None])),
    ("1890-07", 68, cols(["July.", "Aug.", "Sept.", "Dec."], ["July.", "Aug.", "Sept.", "Dec."], ["July.", "Aug.", "Sept.", "Dec."])),
    ("1890-08", 69, cols(["Aug.", "Sept."], ["Aug.", "Sept.", "Dec.", None], ["Aug.", "Sept."], TAIL_OLD_NEW)),
    ("1890-09", 70, cols(["Sept.", "Oct."], ["Sept.", "Oct.", "Dec.", "May."], ["Sept.", "Oct."], TAIL_OLD_NEW)),
    ("1890-10", 71, cols(["Oct.", "Nov.", "Dec.", "May."], ["Oct.", "Nov.", "Dec.", "May."], ["Oct.", "Nov.", "Dec.", "May."])),
    ("1890-11", 72, cols(["Nov.", "Dec.", None, "May."], ["Nov.", "Dec.", None, "May."], ["Nov.", "Dec.", None, "May."])),
    ("1890-12", 73, cols(["Dec.", "Jan.", None, "May."], ["Dec.", "Jan.", None, "May."], ["Dec.", "Jan.", None, "May."])),
]
# Column right edges (upright page after scale and rotation). The rules are too faint to
# find in the body, so rough edges were measured by hand and snapped to the gaps in the
# rule under the column headers (tmp overlays checked by eye).
GRID_X = {
    62: [458, 656, 852, 1049, 1167, 1285, 1404, 1522, 1641, 1759, 1880, 1996, 2115, 2234, 2352, 2471, 2682, 2860],
    63: [462, 658, 858, 1062, 1168, 1290, 1405, 1525, 1645, 1765, 1885, 1998, 2116, 2234, 2352, 2470, 2685, 2860],
    64: [445, 643, 840, 1035, 1154, 1272, 1391, 1510, 1628, 1746, 1866, 1983, 2102, 2223, 2340, 2459, 2672, 2845],
    65: [464, 662, 857, 1053, 1172, 1292, 1409, 1528, 1647, 1764, 1885, 2005, 2120, 2239, 2357, 2476, 2690, 2860],
    66: [467, 664, 859, 1056, 1175, 1294, 1412, 1533, 1650, 1768, 1887, 2006, 2124, 2246, 2361, 2480, 2692, 2865],
    67: [496, 693, 887, 1083, 1202, 1320, 1438, 1557, 1675, 1794, 1912, 2031, 2149, 2269, 2387, 2505, 2718, 2885],
    68: [497, 695, 890, 1085, 1205, 1323, 1442, 1561, 1681, 1800, 1918, 2036, 2155, 2273, 2391, 2510, 2722, 2895],
    69: [666, 862, 1055, 1250, 1372, 1490, 1615, 1730, 1846, 1965, 2084, 2196, 2453, 2700, 2860],
    70: [674, 870, 1066, 1259, 1380, 1500, 1617, 1734, 1855, 1974, 2093, 2207, 2462, 2715, 2880],
    71: [476, 674, 870, 1066, 1185, 1303, 1422, 1541, 1660, 1778, 1897, 2016, 2134, 2253, 2372, 2491, 2702, 2870],
    72: [478, 675, 871, 1068, 1186, 1305, 1424, 1544, 1663, 1782, 1900, 2019, 2138, 2257, 2376, 2494, 2706, 2875],
    73: [467, 665, 860, 1056, 1175, 1294, 1412, 1531, 1650, 1769, 1888, 2007, 2126, 2246, 2364, 2483, 2700, 2870],
}


def main():
    pages = []
    for m, leaf, c in SPEC:
        p = {"month": m, "leaf": leaf, "page": leaf - 5, "columns": c, "grid_x": GRID_X[leaf]}
        pages.append(p)
    cfg = {
        "source_id": "hvd_hb2uye",
        "source_url": "https://hdl.handle.net/2027/hvd.hb2uye",
        "exchange": "MPLS",
        "commodity": "wheat",
        "image_pattern": "data/raw/hathi/hvd_hb2uye/hvd_hb2uye_{leaf:04d}.png",
        "scan_page_field": "pdf_page",
        "notes": ("Eighth annual report (year 1890), HathiTrust hvd.hb2uye (Harvard copy), PDF supplied by Ben. "
                  "'leaf' is the PDF page. Monthly tables 'The annexed table gives a daily record of the "
                  "Minneapolis wheat market', printed pp. 57-68, sideways. Columns: receipts, shipments, stocks "
                  "(total rows only, not read), futures by grade, No. 1 Hard on track (old and new crop in Aug.-Sept.) "
                  "and cash flax. Prices of a dollar or more are printed '1 04' (104 cents)."),
        "scale": 0.57,
        "rotation": "cw",
        "glyph_params": {"FRAC_MAX_W": 32, "FRAC_GAP": 10, "SPLIT_W": 34, "DASH_NOMERGE": True, "ARC_MAX_W": 9,
                         "ARC_GAP": 7, "THIN_RULE_H": 12, "MIN_GLYPH_W": 3, "MAX_GLYPH_W": 24},
        "dot_is_dash": True,
        "merge_fractions_with_model": True,
        "merge_model": "scripts/ocr/models/mpls1893_glyphs.npz",  # keeps glyph cuts (and labels/) stable
        "glyph_model": "scripts/ocr/models/mpls1890_glyphs.npz",
        "glyph_overrides": "scripts/ocr/models/hvd_hb2uye_overrides.csv",
        "cell_overrides": "scripts/ocr/models/hvd_hb2uye_cell_overrides.csv",
        "checks_reviewed": "scripts/ocr/models/hvd_hb2uye_checks_reviewed.csv",
        "pages": pages,
    }
    out = Path(__file__).with_name("mpls_1890.json")
    json.dump(cfg, open(out, "w"), indent=1)
    print("wrote", out)


if __name__ == "__main__":
    main()
