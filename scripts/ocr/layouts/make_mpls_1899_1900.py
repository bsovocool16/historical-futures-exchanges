"""Write layouts/mpls_1899.json and mpls_1900.json (column headers copied from the page images).

    python3 scripts/ocr/layouts/make_mpls_1899_1900.py

Page images: lossless extracts of the HathiTrust PDFs Ben supplied (branch raw/mpls-table-pages,
raw_pages/mpls/mpls_1899_pp57-68.pdf and mpls_1900_pp65-76.pdf), rendered to
data/raw/hathi/<source_id>/<source_id>_<pdf page:04d>.png (largest image per page, as fetch_pdf_pages.py).
"""
import json
from pathlib import Path

N = "No. 1 Northern"
TRACK = ["track|No. 1 Hard|close", "track|No. 1 Northern|close", "track|No. 2 Northern|close"]


def f(label, pt="close", grade=N):
    return f"future|{grade}|{label}|{pt}"


def ohlc(label):
    return [f(label, t) for t in ("open", "high", "low", "close")]


def std(m, ohlc_m, more):
    """Hard current month, No. 1 Nor. current month, O/H/L/C of the active contract,
    one or two more No. 1 Nor. contracts, No. 2 Nor. current month, three track grades."""
    return ["date", f(m, grade="No. 1 Hard"), f(m)] + ohlc(ohlc_m) + [x if x.startswith("future|") else f(x) for x in more] + [f(m, grade="No. 2 Northern")] + TRACK


SPEC = {
    "1899": [
        ("1899-01", 57, std("Jan.", "May.", ["July."])),
        ("1899-02", 58, std("Feb.", "May.", ["July."])),
        ("1899-03", 59, std("March.", "May.", ["July."])),
        ("1899-04", 60, std("April.", "May.", ["July.", "Sept."])),
        ("1899-05", 61, std("May.", "July.", ["Sept."])),
        ("1899-06", 62, std("June.", "July.", ["Sept."])),
        # the column after the September block is headed "July." as printed (dots on July 1)
        ("1899-07", 63, std("July.", "September.", [f("July.") + "|unclear=headed 'July.' a second time as printed; "
                                                       "the contract is not named (it trades about 1-2c over July)"])),
        ("1899-08", 64, std("Aug.", "September.", ["Dec.", "May."])),
        ("1899-09", 65, std("Sept.", "December.", ["May."])),
        ("1899-10", 66, std("Oct.", "December.", ["May."])),
        ("1899-11", 67, std("Nov.", "December.", ["May.", "July."])),
        ("1899-12", 68, std("Dec.", "May.", ["July."])),
    ],
    "1900": [
        ("1900-01", 65, std("Jan.", "May.", ["July."])),
        ("1900-02", 66, std("Feb.", "May.", ["July."])),
        ("1900-03", 67, std("March.", "May.", ["July.", "Sept."])),
        ("1900-04", 68, std("April.", "May.", ["July.", "Sept."])),
        ("1900-05", 69, std("May.", "July.", ["Sept."])),
        ("1900-06", 70, std("June.", "July.", ["Sept."])),
        ("1900-07", 71, std("July.", "September.", ["Dec."])),
        ("1900-08", 72, std("Aug.", "September.", ["Dec."])),
        ("1900-09", 73, std("Sept.", "December.", ["May."])),
        ("1900-10", 74, std("Oct.", "December.", ["May."])),
        ("1900-11", 75, std("Nov.", "December.", ["May."])),
        ("1900-12", 76, std("Dec.", "May.", ["July."])),
    ],
}
# column right edges measured by hand (scaled, upright page) where the automatic rule finder fails
GRID_X = {
    "1900-10": [796, 990, 1185, 1368, 1552, 1737, 1921, 2105, 2290, 2474, 2668, 2881],
}
META = {
    "1899": ("coo_31924096326206", "coo.31924096326206", "Seventeenth", 5, "52-63"),
    "1900": ("coo_31924096326214", "coo.31924096326214", "Eighteenth", 7, "58-69"),
}


def main():
    for year, spec in SPEC.items():
        src, hid, nth, off, pp = META[year]
        pages = [{"month": m, "leaf": leaf, "page": leaf - off, "columns": cols} for m, leaf, cols in spec]
        for pg in pages:
            if pg["month"] in GRID_X:
                pg["grid_x"] = GRID_X[pg["month"]]
        cfg = {
            "source_id": src,
            "source_url": f"https://hdl.handle.net/2027/{hid}",
            "exchange": "MPLS",
            "commodity": "wheat",
            "image_pattern": f"data/raw/hathi/{src}/{src}_{{leaf:04d}}.png",
            "scan_page_field": "pdf_page",
            "notes": (f"{nth} annual report (year {year}), HathiTrust {hid} (Cornell copy), PDF supplied by Ben; "
                      "page images from the lossless extracts on branch raw/mpls-table-pages. 'leaf' is the PDF page. "
                      "Monthly tables 'giving the opening, highest, lowest and closing price of Minneapolis wheat "
                      f"market', printed pp. {pp}, sideways."),
            "scale": 0.58,
            "rotation": "cw",
            "cell_clip": [13, 17],
            "weekly_totals": False,
            "min_row_prices": 3,
            "falling_range_kinds": ["track"],
            "glyph_params": {"INT_PITCH": 15.5, "DIGIT_H": [18, 26], "FRAC_MAX_W": 32, "FRAC_GAP": 10, "SPLIT_W": 32, "SPLIT_LEFT_RUN": [20, 18], "NUM_DEN_MERGE": 4, "SLIVER_W": 6, "SPLIT_RUN_PENALTY": 10, "DASH_NOMERGE": True, "ARC_MAX_W": 9,
                             "ARC_GAP": 7, "THIN_RULE_H": 12, "MIN_GLYPH_W": 3, "MAX_GLYPH_W": 24},
            "merge_fractions_with_model": True,
            "merge_model": "scripts/ocr/models/mpls1899_merge.npz",
            "split_model": "scripts/ocr/models/mpls1899_split.npz",
            "glyph_model": "scripts/ocr/models/mpls1899_1900_glyphs.npz",
            "glyph_overrides": f"scripts/ocr/models/{src}_overrides.csv",
            "cell_overrides": f"scripts/ocr/models/{src}_cell_overrides.csv",
            "checks_reviewed": f"scripts/ocr/models/{src}_checks_reviewed.csv",
            "pages": pages,
        }
        out = Path(__file__).with_name(f"mpls_{year}.json")
        json.dump(cfg, open(out, "w"), indent=1)
        print("wrote", out)


if __name__ == "__main__":
    main()
