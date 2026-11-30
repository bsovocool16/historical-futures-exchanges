"""Draw a random sample of extracted price cells for checking by eye.

    python3 scripts/ocr/spot_check.py scripts/ocr/layouts/mpls_1892.json <n> <out_dir> [seed]
    python3 scripts/ocr/spot_check.py scripts/ocr/layouts/mpls_1892.json low <out_dir>

With `low` instead of a number, the sheets show every price cell whose glyph
vote was not unanimous (low_confidence.csv from build_daily_record.py) rather
than a random sample: most misreads that pass the checks are among them.

Writes sheets with the page crop of each sampled cell next to the value the
pipeline produced, and sample.csv listing them. Fill in sample.csv's
`read_by_eye` column, then score with --score.
"""
import csv
import json
import random
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import page  # noqa: E402


def main(cfg_path, n, out_dir, seed=1892):
    cfg = json.load(open(cfg_path))
    src = cfg["source_id"]
    idir = page.ROOT / "data/interim/ocr" / src
    geom = json.load(open(idir / "geometry.json"))
    pages = {p["month"]: p for p in cfg["pages"]}
    cells = list(csv.DictReader(open(idir / "cells.csv")))
    ov = {(r["month"], r["row"], r["col"]) for r in csv.DictReader(open(page.ROOT / cfg["cell_overrides"]))}
    pool = []
    for r in cells:
        if r["kind"] != "day":
            continue
        cols = pages[r["month"]]["columns"]
        for c, name in enumerate(cols):
            if name.startswith(("future", "track", "cash", "arrive")) and r[f"c{c:02d}"].replace(".", "").strip("?()") \
                    and any(ch.isdigit() for ch in r[f"c{c:02d}"]) and (r["month"], r["row"], str(c)) not in ov:
                pool.append((r["month"], int(r["row"]), c, r["date"], name, r[f"c{c:02d}"].replace(".", "").strip("?()")))
    if n == "low":
        low = {(r["month"], int(r["row"]), int(r["col"])) for r in csv.DictReader(open(idir / "low_confidence.csv"))}
        sample = [p for p in pool if p[:3] in low]
    else:
        random.seed(seed)
        sample = random.sample(pool, int(n))
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    with open(out / "sample.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["n", "month", "row", "col", "date", "column", "pipeline", "read_by_eye"])
        for k, s in enumerate(sample):
            w.writerow([k, *s[:5], s[5], ""])
    imgs = {}
    tiles = []
    for k, (m, row, c, date, name, val) in enumerate(sample):
        if m not in imgs:
            imgs[m] = page.load_page(cfg, pages[m])[0]
        u, g = imgs[m], geom[m]
        x0, x1 = g["column_lines"][c - 1] - 6, g["column_lines"][c] + 6
        cy = g["row_centers"][row] + g["column_drift"][c]
        crop = u[int(cy) - 17:int(cy) + 18, x0:x1]
        crop = cv2.resize(crop, None, fx=1.5, fy=1.5)
        t = np.full((crop.shape[0], 520), 255, np.uint8)
        t[:, :crop.shape[1]] = crop[:, :520]
        cv2.putText(t, f"#{k}  {val}", (300, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.8, 0, 2)
        tiles.append(cv2.copyMakeBorder(t, 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=150))
    for s in range(0, len(tiles), 30):
        part = tiles[s:s + 30]
        while len(part) % 2:
            part.append(np.full_like(tiles[0], 255))
        rows = [np.hstack(part[i:i + 2]) for i in range(0, len(part), 2)]
        cv2.imwrite(str(out / f"sample_{s // 30}.png"), np.vstack(rows))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 1892)
