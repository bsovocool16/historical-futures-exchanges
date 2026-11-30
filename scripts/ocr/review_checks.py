"""Image crops of every flagged cell, for correcting by eye.

    python3 scripts/ocr/review_checks.py scripts/ocr/layouts/mpls_1892.json <out_dir>

For each row of checks.csv, crops the cell (for a weekly-total check, the
whole week of that column) from the deskewed page, with the check number and
what was read, and stacks them into sheets of 12.
"""
import csv
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import page  # noqa: E402


def main(cfg_path, out_dir):
    cfg = json.load(open(cfg_path))
    idir = page.ROOT / "data/interim/ocr" / cfg["source_id"]
    geom = json.load(open(idir / "geometry.json"))
    checks = list(csv.DictReader(open(idir / "checks.csv")))
    pages = {p["month"]: p for p in cfg["pages"]}
    imgs = {}
    tiles = []
    for n, ch in enumerate(checks):
        if ch["row"] == "" or ch["col"] == "":
            continue
        m = ch["month"]
        if m not in imgs:
            imgs[m] = page.load_page(cfg, pages[m])[0]
        u, g = imgs[m], geom[m]
        lines = g["column_lines"]
        c = int(str(ch["col"]).split("/")[0])
        x0 = max((lines[c - 1] if c else lines[0] - 700) - 130, 0)
        x1 = min(lines[c] + 130, u.shape[1])
        r = ch["row"].split("-")
        cy0 = g["row_centers"][int(r[0])] + g["column_drift"][c]
        cy1 = g["row_centers"][int(r[-1])] + g["column_drift"][c]
        crop = u[int(cy0) - 22:int(cy1) + 23, x0:x1]
        crop = cv2.cvtColor(crop, cv2.COLOR_GRAY2BGR)
        # mark the column
        cv2.rectangle(crop, (lines[c - 1] - x0 if c else 0, 0), (lines[c] - x0, crop.shape[0] - 1), (0, 0, 255), 1)
        label = f"#{n} {m} {ch['date']} {ch['column'][:40]} | {ch['check']}: {ch['detail'][:70]}"
        head = np.full((22, max(crop.shape[1], 900), 3), 255, np.uint8)
        cv2.putText(head, label, (2, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)
        body = np.full((crop.shape[0], head.shape[1], 3), 255, np.uint8)
        body[:, : crop.shape[1]] = crop
        tiles.append(np.vstack([head, body, np.full((6, head.shape[1], 3), 200, np.uint8)]))
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    W = max(t.shape[1] for t in tiles)
    for s in range(0, len(tiles), 10):
        part = [cv2.copyMakeBorder(t, 0, 0, 0, W - t.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255)) for t in tiles[s:s + 10]]
        cv2.imwrite(str(out / f"checks_{s // 10:02d}.png"), np.vstack(part))
    print(len(tiles), "crops")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
