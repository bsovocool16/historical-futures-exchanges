"""Download an Internet Archive volume's page images and page-number map.

Usage: python scripts/ocr/fetch_ia_pages.py <ia_identifier> <first_leaf> <last_leaf>

Writes data/raw/ia/<id>/<id>_jp2.zip, <id>_page_numbers.json and extracts the
requested leaves to data/raw/ia/<id>/jp2/<id>_NNNN.jp2 (NNNN = IA leaf number).
"""
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def fetch(url, dest):
    if dest.exists():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(url) as r, open(tmp, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    tmp.rename(dest)


def main(ident, first, last):
    base = ROOT / "data/raw/ia" / ident
    dl = f"https://archive.org/download/{ident}/"
    fetch(dl + f"{ident}_page_numbers.json", base / f"{ident}_page_numbers.json")
    z = base / f"{ident}_jp2.zip"
    fetch(dl + f"{ident}_jp2.zip", z)
    out = base / "jp2"
    out.mkdir(exist_ok=True)
    with zipfile.ZipFile(z) as zf:
        for leaf in range(first, last + 1):
            name = f"{ident}_jp2/{ident}_{leaf:04d}.jp2"
            (out / Path(name).name).write_bytes(zf.read(name))
    print(f"{last - first + 1} pages in {out}")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
