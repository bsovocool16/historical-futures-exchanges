"""Write layouts/mpls_1893.json (the 1893 tables repeat one pattern with
different contract months, so the layout is generated rather than typed).

    python3 scripts/ocr/layouts/make_mpls_1893.py
"""
import json
from pathlib import Path

N = "No. 1 Northern"


def f(label, pt="close"):
    return f"future|{N}|{label}|{pt}"


def page(hard, n1a, ohlc, mid_left, mid_right, two, extra_track=False):
    cols = ["date", f"future|No. 1 Hard|{hard}|close", f(n1a), mid_left]
    cols += [f(ohlc, t) for t in ("open", "high", "low", "close")]
    cols += mid_right
    cols += [f"future|No. 2 Northern|{two}|close", "track|No. 1 Hard|close",
             "track|No. 1 Northern|close", "track|No. 2 Northern|close"]
    if extra_track:
        cols.append("track|New No. 1 Northern|close")
    return cols


SPEC = [
    ("1893-01", 67, 60, page("Jan.", "Jan.", "May.", "blank", [f("July."), "blank"], "Jan.")),
    ("1893-02", 68, 61, page("Feb.", "Feb.", "May.", "blank", [f("July."), "blank"], "Feb.")),
    ("1893-03", 69, 62, page("March.", "March.", "May.", "blank", [f("July."), "blank"], "March.")),
    ("1893-04", 70, 63, page("April.", "April.", "May.", "blank", [f("July."), f("Sept.")], "April.")),
    ("1893-05", 71, 64, page("May.", "May.", "July.", f("June."), [f("Sept."), "blank"], "May.")),
    ("1893-06", 72, 65, page("June.", "June.", "July.", "blank", [f("August."), f("Sept.")], "June.")),
    ("1893-07", 73, 66, page("July.", "July.", "September.", f("Aug."), [f("Dec."), f("May.")], "July.")),
    ("1893-08", 74, 67, page("August.", "August.", "September.", "blank", [f("Dec."), "blank"], "August.", True)),
    ("1893-09", 75, 68, page("September", "September", "December.", "blank", [f("May."), "blank"], "September")),
    ("1893-10", 76, 69, page("Oct.", "Oct.", "December.", "blank", [f("May."), "blank"], "Oct.")),
    ("1893-11", 77, 70, page("Nov.", "Nov.", "December Option.", "blank", [f("May."), f("Dec.")], "Nov.")),
    ("1893-12", 78, 71, page("December.", "December.", "May.", "blank", ["blank", "blank"], "December.")),
]


# date-column rule measured by eye (after scale + rotation) where the rules are too faint to fit
GRID_X0 = {"1893-07": 436, "1893-10": 422, "1893-11": 430}


def main():
    pages = []
    for month, leaf, printed, cols in SPEC:
        d = {"month": month, "leaf": leaf, "page": printed, "columns": cols}
        if month in GRID_X0:
            d["grid_x0"] = GRID_X0[month]
        if month == "1893-11":
            alt = [c.replace("December Option.", "May Option.") for c in cols]
            d["columns_from"] = [{"day": 16, "columns": alt,
                                  "note": "from Nov 16 the opening/highest/lowest/close block is headed 'May Option.'"}]
        pages.append(d)
    cfg = {
        "source_id": "coo_31924096326149",
        "source_url": "https://hdl.handle.net/2027/coo.31924096326149",
        "exchange": "MPLS",
        "commodity": "wheat",
        "image_pattern": "data/raw/hathi/coo_31924096326149/coo_31924096326149_{leaf:04d}.png",
        "scan_page_field": "pdf_page",
        "notes": ("Eleventh annual report (year 1893), HathiTrust coo.31924096326149 (Cornell copy), PDF supplied by Ben. "
                  "'leaf' is the PDF page. Monthly tables 'giving the opening, highest, lowest and closing price of "
                  "Minneapolis wheat market', printed pp. 60-71, sideways. No receipts/shipments on these pages. "
                  "Track 2 Nor. ranges like '61 -3' are closing ranges with the high abbreviated."),
        "scale": 0.58,
        "rotation": "cw",
        "grid": "regular",
        "col_pitch": 183.5,
        "weekly_totals": False,
        "min_row_prices": 3,
        "glyph_params": {"FRAC_MAX_W": 32, "FRAC_GAP": 10, "SPLIT_W": 34, "DASH_NOMERGE": True, "ARC_MAX_W": 9, "ARC_GAP": 7, "THIN_RULE_H": 12, "MIN_GLYPH_W": 3, "MAX_GLYPH_W": 24},
        "merge_fractions_with_model": True,
        "glyph_model": "scripts/ocr/models/mpls1893_glyphs.npz",
        "glyph_overrides": "scripts/ocr/models/coo_31924096326149_overrides.csv",
        "cell_overrides": "scripts/ocr/models/coo_31924096326149_cell_overrides.csv",
        "checks_reviewed": "scripts/ocr/models/coo_31924096326149_checks_reviewed.csv",
        "pages": pages,
    }
    out = Path(__file__).with_name("mpls_1893.json")
    json.dump(cfg, open(out, "w"), indent=1)
    print("wrote", out)


if __name__ == "__main__":
    main()
