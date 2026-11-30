"""Draw a random sample of hand-read prices and put each next to its page image
for a second reading by eye.

    python3 scripts/hand/spot_check_hand.py <out_dir> <n_table> <n_closes> [seed]

Samples n_table cells of the Duluth 1895 OHLC tables (data/interim/hand/dlth_1895.txt,
cropped cell by cell with the OCR page geometry) and n_closes cells of the 1892-1894
closing-price statements (data/interim/hand/dlth_closes_1892_1894.txt, one sheet per
page with the Duluth columns and the sampled cells listed beside them). Writes the
sheets and sample.csv; fill in sample.csv's read_by_eye column and score with

    python3 scripts/hand/spot_check_hand.py --score <out_dir>/sample.csv
"""
import csv
import json
import random
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "ocr"))
import page  # noqa: E402
from hand_table import parse as parse_table  # noqa: E402
from build_hand_closes import parse as parse_closes  # noqa: E402

ROOT = page.ROOT
IMG = ROOT / "data/raw/hathi/chi.52060558/chi.52060558_{:04d}.png"
# Duluth block of the closing-price statements, as fractions of the upright page:
# (x0, x1, y0, y1) of the two or three Duluth columns and (x0, x1) of the date stub
# 1895-07: the page's opening rule is not found, so from the Sept. open on each
# geometric column holds the next semantic column (see the note in dlth_1895.txt)
GEOM_SHIFT = {"1895-07": (6, -1)}
CLOSE_CROP = {1892: ((0.51, 0.70, 0.36, 0.85), (0.09, 0.12)),
              1893: ((0.53, 0.74, 0.33, 0.88), (0.06, 0.20)),
              1894: ((0.53, 0.74, 0.33, 0.88), (0.06, 0.20))}


def caption(im, text, h=30):
    im = cv2.copyMakeBorder(im, h, 2, 2, 2, cv2.BORDER_CONSTANT, value=255)
    cv2.putText(im, text, (3, h - 9), cv2.FONT_HERSHEY_SIMPLEX, 0.55, 0, 1)
    return im


def table_cells(n, rng, out):
    cfg = json.load(open(ROOT / "scripts/ocr/layouts/dlth_1895.json"))
    pages = {p["month"]: p for p in cfg["pages"]}
    H = parse_table(ROOT / "data/interim/hand/dlth_1895.txt")
    pool = [(m, r, c, v) for m, hp in H.items() for r, vals in hp["rows"].items()
            for c, v in zip(hp["cols"][1:], vals[1:]) if v not in ("-", "?")]
    pick = sorted(rng.sample(pool, n))
    tiles, rows, geo = [], [], {}
    for k, (m, r, c, v) in enumerate(pick):
        if m not in geo:
            u, _ = page.load_page(cfg, pages[m])
            geo[m] = (u, *page.geometry(u, pages[m], cfg))
        u, bounds, centers, _ = geo[m]
        cy = int(centers[r])
        lo, by = GEOM_SHIFT.get(m, (99, 0))
        x0, x1 = bounds[c + by if c >= lo else c]
        d0 = bounds[0][1] - 110
        strip = np.hstack([u[cy - 26:cy + 27, d0:bounds[0][1]], np.zeros((53, 4), np.uint8), u[cy - 26:cy + 27, x0 - 6:x1 + 6]])
        strip = cv2.resize(strip, None, fx=1.4, fy=1.4, interpolation=cv2.INTER_CUBIC)
        tiles.append(caption(strip, f"#{k} {pages[m]['columns'][c].split('|')[-1]} = {v}"))
        rows.append({"n": k, "file": "dlth_1895.txt", "month": m, "row": r, "col": c,
                     "column": pages[m]["columns"][c], "hand": v, "read_by_eye": ""})
    W = max(t.shape[1] for t in tiles)
    tiles = [cv2.copyMakeBorder(t, 0, 0, 0, W - t.shape[1], cv2.BORDER_CONSTANT, value=255) for t in tiles]
    for s in range(0, len(tiles), 24):
        grp = tiles[s:s + 24]
        cols = [np.vstack(grp[i:i + 8]) for i in range(0, len(grp), 8)]
        hmax = max(c.shape[0] for c in cols)
        cols = [cv2.copyMakeBorder(c, 0, hmax - c.shape[0], 0, 10, cv2.BORDER_CONSTANT, value=255) for c in cols]
        cv2.imwrite(str(out / f"table_{s // 24}.png"), np.hstack(cols))
    return rows


def close_cells(n, rng, out, start=0):
    blocks = parse_closes(ROOT / "data/interim/hand/dlth_closes_1892_1894.txt")
    pool = [(b["month"], b["pdf"], day, lab, v) for b in blocks for _, day, vals, _ in b["rows"]
            for lab, v in zip(b["contracts"], vals) if v != "-"]
    pick = sorted(rng.sample(pool, n), key=lambda t: (t[1], t[2]))
    rows = []
    for pdf in sorted({p[1] for p in pick}):
        mine = [p for p in pick if p[1] == pdf]
        year = int(mine[0][0][:4])
        (x0, x1, y0, y1), (d0, d1) = CLOSE_CROP[year]
        g = cv2.rotate(cv2.imread(str(IMG).format(pdf), cv2.IMREAD_GRAYSCALE), cv2.ROTATE_90_CLOCKWISE)
        H, W = g.shape
        im = np.hstack([g[int(y0 * H):int(y1 * H), int(d0 * W):int(d1 * W)], g[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)]])
        im = cv2.resize(im, None, fx=0.75, fy=0.75, interpolation=cv2.INTER_AREA)
        panel = np.full((im.shape[0], 330), 255, np.uint8)
        for i, (m, _, day, lab, v) in enumerate(mine):
            k = start + len(rows)
            cv2.putText(panel, f"#{k} {m} day {day} {lab} {v}".replace("⅛", " 1/8").replace("¼", " 1/4")
                        .replace("⅜", " 3/8").replace("½", " 1/2").replace("⅝", " 5/8").replace("¾", " 3/4")
                        .replace("⅞", " 7/8"), (5, 30 + 28 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.5, 0, 1)
            rows.append({"n": k, "file": "dlth_closes_1892_1894.txt", "month": m, "row": day, "col": lab,
                         "column": f"close {lab} (pdf {pdf})", "hand": v, "read_by_eye": ""})
        cv2.imwrite(str(out / f"closes_pdf{pdf}.png"), np.hstack([im, panel]))
    return rows


def score(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    done = [r for r in rows if r["read_by_eye"]]
    bad = [r for r in done if r["read_by_eye"] != r["hand"]]
    print(f"{len(done)} of {len(rows)} read by eye; {len(bad)} differ")
    for r in bad:
        print(" ", r["file"], r["month"], r["row"], r["col"], "hand", r["hand"], "eye", r["read_by_eye"])


def main(out, n_table, n_closes, seed=1895):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(int(seed))
    rows = table_cells(int(n_table), rng, out)
    rows += close_cells(int(n_closes), rng, out, len(rows))
    for i, r in enumerate(rows):
        r["n"] = i
    with open(out / "sample.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "cells ->", out)


if __name__ == "__main__":
    if sys.argv[1] == "--score":
        score(sys.argv[2])
    else:
        main(*sys.argv[1:])
