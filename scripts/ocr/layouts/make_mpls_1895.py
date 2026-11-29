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

BASE = {
    "exchange": "MPLS",
    "commodity": "wheat",
    "scan_page_field": "pdf_page",
    "scale": 0.58,
    "rotation": "cw",
    "weekly_totals": False,
    "min_row_prices": 3,
    "glyph_params": {"FRAC_MAX_W": 32, "FRAC_GAP": 10, "SPLIT_W": 28, "DASH_NOMERGE": True, "ARC_MAX_W": 9,
                     "ARC_GAP": 7, "THIN_RULE_H": 12, "MIN_GLYPH_W": 3, "MAX_GLYPH_W": 17, "SPLIT_FLAT_W": 24,
                     "INT_PITCH": 14.5, "LINE_H": 23},
    "merge_fractions_with_model": True,
    "merge_model": "scripts/ocr/models/mpls1893_glyphs.npz",
    "glyph_model": "scripts/ocr/models/mpls1894_glyphs.npz",
}


def main():
    for year, (src, off, nth, spec) in SPEC.items():
        hid = src.replace("_", ".", 1)
        pages = [{"month": m, "leaf": leaf, "page": leaf - off, "columns": cols} for m, leaf, cols in spec]
        cfg = {"source_id": src, "source_url": f"https://hdl.handle.net/2027/{hid}"}
        cfg.update(BASE)
        cfg.update({
            "image_pattern": f"data/raw/hathi/{src}/{src}_{{leaf:04d}}.png",
            "notes": (f"{nth} annual report (year {year}), HathiTrust {hid} (Cornell copy), PDF supplied by Ben; "
                      "the 12 table pages were extracted losslessly to branch raw/mpls-table-pages. 'leaf' is the "
                      "PDF page. Monthly tables 'giving the opening, highest, lowest and closing price of "
                      "Minneapolis wheat market', sideways. August (and in 1896 September-October) quote "
                      "old-crop and new-crop track prices."),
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
