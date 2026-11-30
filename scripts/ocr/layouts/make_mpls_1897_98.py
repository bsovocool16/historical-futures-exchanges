"""Write layouts/mpls_1897.json and layouts/mpls_1898.json (the monthly tables
repeat one pattern with different contract months, so the layouts are
generated rather than typed). Column headings copied from each page image.

    python3 scripts/ocr/layouts/make_mpls_1897_98.py
"""
import json
from pathlib import Path

N = "No. 1 Northern"
TRACK = ["track|No. 1 Hard|close", "track|No. 1 Northern|close", "track|No. 2 Northern|close"]
OLD_NEW_TRACK = ["track|Old No. 1 Hard|close", "track|Old No. 1 Northern|close", "track|Old No. 2 Northern|close",
                 "track|New No. 1 Hard|close", "track|New No. 1 Northern|close", "track|New No. 2 Northern|close"]


def f(label, pt="close"):
    return f"future|{N}|{label}|{pt}"


def page(cur, ohlc, after, track=TRACK):
    """cur: current-month label; ohlc: contract with the opening/highest/lowest/close
    block; after: further No. 1 Northern contract closes."""
    cols = ["date", f"future|No. 1 Hard|{cur}|close", f(cur)]
    cols += [f(ohlc, t) for t in ("open", "high", "low", "close")]
    cols += [f(a) for a in after]
    cols += [f"future|No. 2 Northern|{cur}|close"] + track
    return cols


SPEC = {
    1897: [
        ("01", page("January.", "May.", ["July.", "Sept."])),
        ("02", page("February.", "May.", ["July.", "September."])),
        ("03", page("March.", "May.", ["July.", "September."])),
        ("04", page("April.", "May.", ["July.", "Sept."])),
        ("05", page("May.", "July.", ["Sept."])),
        ("06", page("June.", "July.", ["September."])),
        ("07", page("July.", "September.", ["Dec."])),
        ("08", page("August.", "September.", ["Dec."], OLD_NEW_TRACK)),
        ("09", page("Sept.", "December.", ["May."], OLD_NEW_TRACK)),
        ("10", page("October.", "December.", ["May."])),
        ("11", page("November.", "December.", ["May.", "July.", "January."])),
        ("12", page("December.", "May.", ["January.", "July."])),
    ],
    1898: [
        ("01", page("January.", "May.", ["July.", "Sept."])),
        ("02", page("Feb.", "May.", ["July.", "Sept."])),
        ("03", page("March.", "May.", ["July.", "September."])),
        ("04", page("April.", "May.", ["July.", "Sept.", "Dec."])),
        ("05", page("May.", "July.", ["Sept.", "Dec."])),
        ("06", page("June.", "July.", ["September.", "December."])),
        ("07", page("July.", "September.", ["Dec."])),
        ("08", page("August.", "September.", ["Dec.", "May."])),
        ("09", page("September.", "December.", ["May."])),
        ("10", page("October.", "December.", ["May."])),
        ("11", page("Nov.", "December.", ["May."])),
        ("12", page("December.", "May.", ["July."])),
    ],
}
SOURCE = {1897: ("coo_31924096326180", 58, "Fifteenth"), 1898: ("coo_31924096326198", 55, "Sixteenth")}
PAGE_NOTES = {
    (1897, "06"): "The heading over the opening/highest/lowest/close block is misprinted ('May.' above, 'NO. 1 "
                  "NORTHERN' below); the contract is July (the May option had expired; the May page quotes July).",
}
PAGE_EXTRA = {}  # (year, month) -> extra page keys (grid_x etc.), filled in while fitting the grid


def main():
    for year, spec in SPEC.items():
        src, first, nth = SOURCE[year]
        pages = []
        for k, (mm, cols) in enumerate(spec):
            d = {"month": f"{year}-{mm}", "leaf": first + k, "page": first + k - 5, "columns": cols}
            if (year, mm) in PAGE_NOTES:
                d["note"] = PAGE_NOTES[(year, mm)]
            d.update(PAGE_EXTRA.get((year, mm), {}))
            pages.append(d)
        cfg = {
            "source_id": src,
            "source_url": f"https://hdl.handle.net/2027/{src.replace('_', '.', 1)}",
            "exchange": "MPLS",
            "commodity": "wheat",
            "image_pattern": f"data/raw/hathi/{src}/{src}_{{leaf:04d}}.png",
            "scan_page_field": "pdf_page",
            "notes": (f"{nth} annual report (year {year}), HathiTrust {src.replace('_', '.', 1)} (Cornell copy). "
                      "Page images from branch raw/mpls-table-pages (lossless 12-page extracts of the PDF Ben "
                      "supplied); 'leaf' is the page number in the full PDF. Monthly tables 'giving the opening, "
                      "highest, lowest and closing price of Minneapolis wheat market', sideways, printed page = "
                      "PDF page - 5. No receipts/shipments on these pages."),
            "scale": 0.58,
            "rotation": "cw",
            "weekly_totals": False,
            "min_row_prices": 3,
            "glyph_params": {"FRAC_MAX_W": 32, "FRAC_GAP": 10, "SPLIT_W": 28, "DASH_NOMERGE": True, "ARC_MAX_W": 9,
                             "ARC_GAP": 7, "THIN_RULE_H": 12, "MIN_GLYPH_W": 3, "MAX_GLYPH_W": 17,
                             "SPLIT_FLAT_W": 24, "INT_PITCH": 14.5, "LINE_H": 23,
                             "DOLLAR_GAP": 12 if year == 1897 else 2, "PITCH_SPECKS": True},
            "merge_fractions_with_model": True,
            "merge_model": "scripts/ocr/models/mpls1893_glyphs.npz",
            "glyph_model": f"scripts/ocr/models/mpls{year}_glyphs.npz",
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
