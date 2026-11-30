"""Find the leaves of an IA volume whose OCR text matches all given patterns.

    python3 scripts/ocr/find_pages.py <ia_id> "daily current prices" "wheat"

Uses <id>_hocr_searchtext.txt.gz and <id>_hocr_pageindex.json.gz (one entry per
jp2 leaf, in order from leaf 0) and prints leaf, printed page and the first words of each match.
"""
import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def pages(ident):
    base = ROOT / "data/raw/ia" / ident
    text = gzip.open(base / f"{ident}_hocr_searchtext.txt.gz", "rt").read()
    idx = json.load(gzip.open(base / f"{ident}_hocr_pageindex.json.gz"))
    pn = json.load(open(base / f"{ident}_page_numbers.json"))["pages"]
    leaves = [p["leafNum"] for p in pn]
    printed = {p["leafNum"]: p["pageNumber"] for p in pn}
    for k, ent in enumerate(idx):
        leaf = k  # entries follow the jp2 files in order, numbered from 0
        yield leaf, printed.get(leaf, ""), text[ent[0]:ent[1]]


if __name__ == "__main__":
    ident, pats = sys.argv[1], [re.compile(p.replace(" ", r"\s+"), re.I) for p in sys.argv[2:]]
    for leaf, pg, t in pages(ident):
        if all(p.search(t) for p in pats):
            print(leaf, pg, " ".join(t.split()[:14]), flush=True)
