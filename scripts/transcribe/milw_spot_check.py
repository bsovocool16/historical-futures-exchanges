"""Blind spot check of the Milwaukee transcriptions against the page images.

    python3 scripts/transcribe/milw_spot_check.py render <out_dir>     # sample + image sheets
    python3 scripts/transcribe/milw_spot_check.py compare <reads.txt>   # score a blind re-read

render draws 30 random quoted cells per year (seed 20261130) and writes sheets of
15 row strips labelled only '<id> <month> c<column>/<columns>', without the
transcribed value. The cells are re-read from the sheets into reads.txt
('<id> <value>' per line, same notation as milw_<year>.txt); compare scores the
re-read against the transcription and writes data/interim/transcriptions/milw_spot_check.csv.
"""
import csv
import json
import random
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
import crop_rows  # noqa: E402
import milw_futures as mf  # noqa: E402

SEED, PER_YEAR = 20261130, 30
SAMPLE = ROOT / "data/interim/transcriptions/milw_spot_sample.json"
OUT = ROOT / "data/interim/transcriptions/milw_spot_check.csv"


def cells():
    out = []
    for y in crop_rows.CFG:
        if y.startswith("_"):
            continue
        _, rows = mf.parse(ROOT / f"data/interim/transcriptions/milw_{y}.txt")
        for r in rows:
            if r["val"] == "-":
                continue
            same = [q for q in rows if q["line"] == r["line"]]
            out.append({"year": int(y), "page": r["pdf_page"], "row": r["row"], "date": r["date"].isoformat(),
                        "label": r["label"], "col": same.index(r) + 1, "ncol": len(same), "val": r["val"]})
    return out


def render(out_dir):
    random.seed(SEED)
    allc, samp = cells(), []
    for y in sorted({c["year"] for c in allc}, reverse=True):
        samp += random.sample([c for c in allc if c["year"] == y], PER_YEAR)
    random.shuffle(samp)
    for i, c in enumerate(samp):
        c["id"] = i
    json.dump(samp, open(SAMPLE, "w"), indent=0)
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    cache = {}
    for b in range(0, len(samp), 15):
        tiles = []
        for c in samp[b:b + 15]:
            k = (c["year"], c["page"])
            if k not in cache:
                cache[k] = crop_rows.page_image(c["year"], c["page"])
            un, rows, box = cache[k]
            t = cv2.resize(crop_rows.row_strip(un, rows, box, c["row"]), None, fx=1.3, fy=1.3)
            lab = np.full((t.shape[0], 260), 255, np.uint8)
            cv2.putText(lab, f"{c['id']} {c['date'][5:7]} c{c['col']}/{c['ncol']}", (4, t.shape[0] // 2 + 10), 0, 0.8, 0, 2)
            tiles.append(np.hstack([lab, t]))
        w = max(x.shape[1] for x in tiles)
        rows_ = []
        for x in tiles:
            rows_ += [np.hstack([x, np.full((x.shape[0], w - x.shape[1]), 255, np.uint8)]), np.zeros((4, w), np.uint8)]
        cv2.imwrite(f"{out_dir}/spot_{b // 15}.png", np.vstack(rows_))
    print(len(samp), "cells")


def compare(reads):
    samp = json.load(open(SAMPLE))
    mine = dict(line.split()[:2] for line in open(reads) if line.strip())
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "year", "date", "contract_label", "pdf_page", "row", "column", "transcribed", "blind_reread", "agree"])
        n = 0
        for c in samp:
            r = mine.get(str(c["id"]))
            ok = r == c["val"]
            n += ok
            w.writerow([c["id"], c["year"], c["date"], c["label"], c["page"], c["row"], c["col"], c["val"], r, ok])
    print(f"{n} of {len(samp)} agree")


if __name__ == "__main__":
    {"render": render, "compare": compare}[sys.argv[1]](sys.argv[2])
