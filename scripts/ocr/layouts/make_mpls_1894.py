"""Write layouts/mpls_1894.json (column headers copied from the page images).

    python3 scripts/ocr/layouts/make_mpls_1894.py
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


def std(m, ohlc_m, mid_right, mid_left="blank"):
    """The usual 14 columns: Hard, No. 1 Nor. current month, (blank or one
    more contract), O/H/L/C of the active contract, two more contracts,
    No. 2 Nor., and three track grades."""
    return (["date", f(m, grade="No. 1 Hard"), f(m), mid_left] + ohlc(ohlc_m) + mid_right
            + [f(m, grade="No. 2 Northern")] + TRACK)


SPEC = [
    ("1894-01", 62, std("Jan.", "May.", [f("July."), "blank"])),
    ("1894-02", 63, std("Feb.", "May.", [f("July."), "blank"])),
    ("1894-03", 64, std("March.", "May.", [f("July."), f("Sept.")])),
    ("1894-04", 65, std("April.", "May.", [f("July."), f("Sept.")])),
    ("1894-05", 66, std("May.", "July.", [f("Sept."), "blank"])),
    ("1894-06", 67, std("June.", "July.", [f("Sept."), f("Dec.")])),
    ("1894-07", 68, std("July.", "September.", [f("Dec."), "blank"])),
    ("1894-08", 69, ["date", f("August.", grade="No. 1 Hard"), f("August."), f("Old Aug.")] + ohlc("September.")
     + [f("Dec."), f("May."), f("August.", grade="No. 2 Northern")] + OLD_TRACK + NEW_TRACK),
    ("1894-09", 70, ["date", f("Sep.", grade="No. 1 Hard"), f("Sep."), f("Old Sept.")] + ohlc("December.")
     + [f("May."), f("Sep.", grade="No. 2 Northern")] + OLD_TRACK + NEW_TRACK),
    ("1894-10", 71, ["date", f("Oct.", grade="No. 1 Hard"), f("Oct."), "blank", f("Old Oct.")] + ohlc("December.")
     + [f("May."), f("Oct.", grade="No. 2 Northern")] + TRACK),
    ("1894-11", 72, std("Nov.", "December.", [f("May"), f("July")])),
    ("1894-12", 73, std("December.", "May.", [f("July."), "blank"])),
]


def main():
    pages = [{"month": m, "leaf": leaf, "page": leaf - 7, "columns": cols} for m, leaf, cols in SPEC]
    cfg = {
        "source_id": "coo_31924096326156",
        "source_url": "https://hdl.handle.net/2027/coo.31924096326156",
        "exchange": "MPLS",
        "commodity": "wheat",
        "image_pattern": "data/raw/hathi/coo_31924096326156/coo_31924096326156_{leaf:04d}.png",
        "scan_page_field": "pdf_page",
        "notes": ("Twelfth annual report (year 1894), HathiTrust coo.31924096326156 (Cornell copy), PDF supplied by Ben. "
                  "'leaf' is the PDF page. Monthly tables 'giving the opening, highest, lowest and closing price of "
                  "Minneapolis wheat market', printed pp. 55-66, sideways. August-October also quote old-crop "
                  "contracts ('Old Aug.', 'Old Close') and old/new-crop track prices."),
        "scale": 0.58,
        "rotation": "cw",
        "weekly_totals": False,
        "min_row_prices": 3,
        "glyph_params": {"FRAC_MAX_W": 32, "FRAC_GAP": 10, "SPLIT_W": 28, "DASH_NOMERGE": True, "ARC_MAX_W": 9, "ARC_GAP": 7, "THIN_RULE_H": 12, "MIN_GLYPH_W": 3, "MAX_GLYPH_W": 17, "SPLIT_FLAT_W": 24, "INT_PITCH": 14.5, "LINE_H": 23},
        "merge_fractions_with_model": True,
        "merge_model": "scripts/ocr/models/mpls1893_glyphs.npz",  # keeps glyph cuts (and labels/) stable when mpls1894 is rebuilt
        "glyph_model": "scripts/ocr/models/mpls1894_glyphs.npz",
        "glyph_overrides": "scripts/ocr/models/coo_31924096326156_overrides.csv",
        "cell_overrides": "scripts/ocr/models/coo_31924096326156_cell_overrides.csv",
        "checks_reviewed": "scripts/ocr/models/coo_31924096326156_checks_reviewed.csv",
        "pages": pages,
    }
    out = Path(__file__).with_name("mpls_1894.json")
    json.dump(cfg, open(out, "w"), indent=1)
    print("wrote", out)


if __name__ == "__main__":
    main()
