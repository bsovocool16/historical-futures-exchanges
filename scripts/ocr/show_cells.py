"""Crop given cells from the deskewed pages into one sheet (for looking at a
few cells by eye while writing overrides).

    python3 scripts/ocr/show_cells.py <layout.json> <out.png> MONTH:ROW:COL [...]
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import page  # noqa: E402


def main(cfg_path, out, cells):
    cfg = json.load(open(cfg_path))
    geom = json.load(open(page.ROOT / "data/interim/ocr" / cfg["source_id"] / "geometry.json"))
    pages = {p["month"]: p for p in cfg["pages"]}
    imgs, tiles = {}, []
    for spec in cells:
        m, r, c = spec.split(":")
        r, c = int(r), int(c)
        if m not in imgs:
            imgs[m] = page.load_page(cfg, pages[m])[0]
        u, g = imgs[m], geom[m]
        lines = g["column_lines"]
        x0 = max((lines[c - 1] if c else lines[0] - 400) - 60, 0)
        x1 = min(lines[c] + 60, u.shape[1])
        cy = g["row_centers"][r] + g["column_drift"][c]
        crop = cv2.cvtColor(u[int(cy) - 30:int(cy) + 31, x0:x1], cv2.COLOR_GRAY2BGR)
        cv2.line(crop, (0, 30), (8, 30), (0, 0, 255), 2)
        head = np.full((18, 420, 3), 255, np.uint8)
        cv2.putText(head, spec, (2, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)
        w = max(head.shape[1], crop.shape[1])
        t = np.full((head.shape[0] + crop.shape[0] + 4, w, 3), 255, np.uint8)
        t[:18, :head.shape[1]] = head
        t[18:18 + crop.shape[0], :crop.shape[1]] = crop
        tiles.append(t)
    W = max(t.shape[1] for t in tiles)
    cols = 2 if W < 500 else 1
    tiles = [cv2.copyMakeBorder(t, 0, 0, 0, W - t.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255)) for t in tiles]
    if len(tiles) % cols:
        tiles.append(np.full_like(tiles[0], 255))
    rows = [np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]
    cv2.imwrite(out, np.vstack(rows))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
