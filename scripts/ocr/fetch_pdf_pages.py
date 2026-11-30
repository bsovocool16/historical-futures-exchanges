"""Pull the page scans out of a HathiTrust full-volume PDF.

    python3 scripts/ocr/fetch_pdf_pages.py <volume.pdf> <source_id> <first_pdf_page> <last_pdf_page>

Each PDF page holds the scan plus small HathiTrust/Google watermark images;
only the largest image is kept, written losslessly to
data/raw/hathi/<source_id>/<source_id>_<pdf page:04d>.png (gitignored).
Needs poppler's pdfimages.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main(pdf, src, first, last):
    out = ROOT / "data/raw/hathi" / src
    out.mkdir(parents=True, exist_ok=True)
    for p in range(first, last + 1):
        with tempfile.TemporaryDirectory() as td:
            subprocess.run(["pdfimages", "-f", str(p), "-l", str(p), "-png", pdf, f"{td}/i"], check=True)
            imgs = sorted(Path(td).glob("i-*.png"), key=lambda f: f.stat().st_size)
            dest = out / f"{src}_{p:04d}.png"
            dest.write_bytes(imgs[-1].read_bytes())
            print(dest)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
