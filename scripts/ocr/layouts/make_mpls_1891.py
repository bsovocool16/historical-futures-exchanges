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
PAGE_SCALE = {71: 1.13}  # leaf 71 is a 300 dpi colour scan; the rest are 600 dpi


def main():
    pages = []
    for m, leaf, c in SPEC:
        p = {"month": m, "leaf": leaf, "page": leaf - 7, "columns": c}
        if leaf in PAGE_SCALE:
            p["scale"] = PAGE_SCALE[leaf]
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
        "glyph_model": "scripts/ocr/models/mpls1892_glyphs.npz",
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
