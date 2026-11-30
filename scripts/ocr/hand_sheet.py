"""Render a block of a layout page for reading cells by eye.

    python3 scripts/ocr/hand_sheet.py <layout.json> <month> <first_col> <last_col> <out.png> [row_from row_to] [zoom]

Crops the upright, scaled page (the same image extract_glyphs.py cuts) from the
date column to column last_col, for the detected rows row_from..row_to, and
writes each row's index in the left margin, so a reading can be entered as
cell overrides (month,row,col,value) for build_daily_record.py.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import page  # noqa: E402


def main(cfg_path, month, c0, c1, out, r0=None, r1=None, zoom=1.2):
    cfg = json.load(open(cfg_path))
    p = next(q for q in cfg["pages"] if q["month"] == month)
    u, _ = page.load_page(cfg, p)
    bounds, centers, drift = page.geometry(u, p, cfg)
    r0 = 0 if r0 is None else r0
    r1 = len(centers) - 1 if r1 is None else min(r1, len(centers) - 1)
    x0 = max(bounds[0][1] - 110, 0)
    x1 = bounds[c1][1] + 4
    y0 = int(centers[r0] - 24)
    y1 = int(centers[r1] + 20)
    img = cv2.cvtColor(u[y0:y1, x0:x1], cv2.COLOR_GRAY2BGR)
    img = cv2.copyMakeBorder(img, 0, 0, 70, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    for r in range(r0, r1 + 1):
        y = int(centers[r] - y0)
        cv2.putText(img, str(r), (2, y + 7), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        cv2.line(img, (55, y), (68, y), (0, 0, 255), 1)
    # column indices along the top
    top = np.full((26, img.shape[1], 3), 255, np.uint8)
    for c in range(c0, c1 + 1):
        xm = int((bounds[c][0] + bounds[c][1]) / 2 - x0 + 70) if c else 70 + 40
        cv2.putText(top, str(c), (xm - 6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
    img = np.vstack([top, img])
    img = cv2.resize(img, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(out, img)
    print(img.shape, "rows", r0, r1)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], int(a[2]), int(a[3]), a[4], *(int(x) for x in a[5:7]), *([float(a[7])] if len(a) > 7 else []))
