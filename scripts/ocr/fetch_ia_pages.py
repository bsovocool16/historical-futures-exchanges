"""Download selected page images of an Internet Archive volume.

Usage: python scripts/ocr/fetch_ia_pages.py <ia_identifier> <first_leaf> <last_leaf>

Fetches each leaf straight out of the volume's JP2 zip on archive.org (no need
to download the whole zip) to data/raw/ia/<id>/jp2/<id>_NNNN.jp2, plus the
leaf-to-printed-page map and the OCR text used by find_pages.py.
"""
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def fetch(url, dest):
    if dest.exists() and dest.stat().st_size:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
                while chunk := r.read(1 << 20):
                    f.write(chunk)
            tmp.rename(dest)
            return
        except OSError:
            if attempt == 3:
                raise


def main(ident, first, last):
    base = ROOT / "data/raw/ia" / ident
    dl = f"https://archive.org/download/{ident}/"
    for suffix in ("_page_numbers.json", "_hocr_searchtext.txt.gz", "_hocr_pageindex.json.gz"):
        try:
            fetch(dl + ident + suffix, base / f"{ident}{suffix}")
        except OSError:  # older scans have no hOCR / page-number files
            print(f"no {suffix} for {ident}")
    for leaf in range(first, last + 1):
        name = f"{ident}_{leaf:04d}.jp2"
        fetch(f"{dl}{ident}_jp2.zip/{ident}_jp2%2F{name}", base / "jp2" / name)
    print(f"leaves {first}-{last} in {base / 'jp2'}")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
