"""Row-numbered crop sheets for reading a table page by eye.

    python3 scripts/transcribe/crop_rows.py <year> <pdf page> <out_dir> [rows_per_sheet]

Uses the page geometry in data/interim/transcriptions/milw_crops.json and the
row centres in data/interim/transcriptions/rows/ (written on first use if
missing). Each sheet shows the date column and the futures column(s) side by
side, with the row index printed at left; transcription lines cite that index.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/ocr"))
import layout  # noqa: E402

S = 0.58
CFG = json.load(open(ROOT / "data/interim/transcriptions/milw_crops.json"))


def page_image(year, page):
    c = CFG[str(year)]
    sid = c["source_id"]
    g0 = layout.load_gray(ROOT / f"data/raw/hathi/{sid}/{sid}_{int(page):04d}.png")
    rj = ROOT / f"data/interim/transcriptions/rows/{c['prefix']}_{page}_rows.json"
    d0, d1, f0, f1 = c["pages"][str(page)]
    if rj.exists():
        R = json.load(open(rj))
    else:
        g = cv2.resize(g0, None, fx=S, fy=S, interpolation=cv2.INTER_AREA)
        u, ang = layout.deskew(g)
        R = {"leaf": int(page), "deskew": ang,
             "rows": [round(x, 1) for x in layout.row_centers(u, d0, f1, 150, u.shape[0] - 30)]}
        json.dump(R, open(rj, "w"))
    H, W = g0.shape
    M = cv2.getRotationMatrix2D((W / 2, H / 2), R["deskew"], 1.0)
    un = cv2.warpAffine(g0, M, (W, H), flags=cv2.INTER_CUBIC, borderValue=255) if abs(R["deskew"]) > 1e-6 else g0
    return un, R["rows"], (d0, d1, f0, f1)


def row_strip(un, rows, box, r, pad=0.6):
    pitch = np.median(np.diff(rows)) / S
    y = rows[r] / S
    y0, y1 = int(y - pitch * pad), int(y + pitch * pad)
    d0, d1, f0, f1 = box
    return np.hstack([un[y0:y1, int(d0 / S):int(d1 / S)], np.zeros((y1 - y0, 4), np.uint8),
                      un[y0:y1, int(f0 / S):int(f1 / S)]])


def main(year, page, out, per=26):
    un, rows, box = page_image(year, page)
    Path(out).mkdir(parents=True, exist_ok=True)
    for k in range(0, len(rows), per):
        strips = []
        for r in range(k, min(k + per, len(rows))):
            s = row_strip(un, rows, box, r)
            lab = np.full((s.shape[0], 110), 255, np.uint8)
            cv2.putText(lab, str(r), (4, s.shape[0] // 2 + 10), cv2.FONT_HERSHEY_SIMPLEX, 1.0, 0, 2)
            strips.append(np.hstack([lab, s]))
        h = min(x.shape[0] for x in strips)
        im = np.vstack([x[:h] for x in strips])
        cv2.imwrite(f"{out}/{CFG[str(year)]['prefix']}_{page}_{k // per}.png", im)
    print(page, len(rows), "rows")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], *(int(a) for a in sys.argv[4:5]))
