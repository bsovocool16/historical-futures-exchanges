"""Extend an existing glyph model with a new volume's glyphs, for a volume set
in the same typeface where the base model is mostly right but misses shapes it
never saw (touching pairs, other price levels, glyphs cut by a bad row).

    python3 scripts/ocr/augment_model.py <glyphs.npz> <work_dir> <base_model.npz> <out_model.npz>

<work_dir> holds (optionally, from `label_glyphs.py cluster`) clusters.npy and
cluster_labels.json, and glyph_labels.csv (month,row,col,glyph,label) with
glyphs labelled by eye, usually the base model's outliers (see `--outliers`).
Training rows added to the base model's:
  - glyphs in clean digit / '@' / '.' clusters, with the cluster's label
    (clusters labelled 'F' or '?' are skipped);
  - fractions the base model reads with a unanimous vote, with that reading;
  - every glyph in glyph_labels.csv, with its label.
Capped per class like `label_glyphs.py model`.

    python3 scripts/ocr/augment_model.py --outliers <glyphs.npz> <model.npz> <out_prefix> <n>

draws the n glyphs farthest from the model (or with a split vote) on numbered
sheets, with <out_prefix>_list.csv giving each number's month,row,col,glyph.
"""
import csv
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classify import classify, load_model  # noqa: E402


def outliers(gpath, mpath, out, n):
    z = np.load(gpath)
    lab, dist, vote = classify(load_model(mpath), z["feat"], z["parts"])
    rec = z["rec"]
    score = dist / np.median(dist) + 2 * (1 - vote)
    score[lab == "."] = -1
    order = np.argsort(-score)[:n]
    order = order[np.lexsort((rec["gi"][order], rec["col"][order], rec["row"][order], rec["month"][order]))]
    tiles = []
    with open(f"{out}_list.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["n", "month", "row", "col", "glyph", "pred"])
        for k, i in enumerate(order):
            r = rec[i]
            w.writerow([k, r["month"], r["row"], r["col"], r["gi"], lab[i]])
            t = cv2.copyMakeBorder(z["img"][i], 30, 2, 2, 2, cv2.BORDER_CONSTANT, value=255)
            cv2.putText(t, f"#{k} {lab[i]}", (1, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, 0, 1)
            cv2.putText(t, f"{r['month'][5:]}.{r['row']}.{r['col']}.{r['gi']}", (1, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.33, 0, 1)
            tiles.append(t)
    blank = np.full((96, 74), 255, np.uint8)
    for s in range(0, len(tiles), 120):
        ts = tiles[s:s + 120]
        ts += [blank] * ((-len(ts)) % 12)
        cv2.imwrite(f"{out}_{s // 120}.png", np.vstack([np.hstack(ts[k:k + 12]) for k in range(0, len(ts), 12)]))


def augment(gpath, wdir, base, out, cap=150, fcap=400):
    z = np.load(gpath)
    rec = z["rec"]
    m = load_model(base)
    pred, _, vote = classify(m, z["feat"], z["parts"])
    label = np.full(len(rec), "", dtype=object)
    if (wdir / "clusters.npy").exists():
        lab = np.load(wdir / "clusters.npy")
        L = {int(a): b for a, b in json.load(open(wdir / "cluster_labels.json")).items()}
        cl = np.array([L[int(c)] for c in lab], dtype=object)
    else:  # no clustering for this volume: add only the glyphs labelled by eye
        cl = np.full(len(rec), "?", dtype=object)
    clean = (cl != "F") & (cl != "?")
    label[clean] = cl[clean]
    frac = np.array(["/" in str(p) for p in pred]) & (vote == 1.0) & (cl == "F")
    label[frac] = pred[frac]
    key = {(str(r["month"]), int(r["row"]), int(r["col"]), int(r["gi"])): i for i, r in enumerate(rec)}
    hand = np.zeros(len(rec), bool)
    for r in csv.DictReader(open(wdir / "glyph_labels.csv")):
        i = key[(r["month"], int(r["row"]), int(r["col"]), int(r["glyph"]))]
        label[i] = r["label"]
        hand[i] = True
    rng = np.random.RandomState(0)
    keep = list(np.where(hand)[0])
    for c in sorted(set(label[(label != "") & ~hand])):
        idx = np.where((label == c) & ~hand)[0]
        keep += list(rng.choice(idx, min(fcap if "/" in c else cap, len(idx)), replace=False))
    keep = np.array(sorted(keep), dtype=int)
    feat = np.concatenate([m["feat"], z["feat"][keep]])
    parts = np.concatenate([m["parts"], z["parts"][keep]])
    lbl = np.concatenate([m["label"].astype(str), label[keep].astype(str)])
    np.savez_compressed(out, feat=feat.astype(np.float16), parts=parts.astype(np.float16), label=lbl)
    u, n = np.unique(label[keep].astype(str), return_counts=True)
    print(dict(zip(u, n)), f"-> {len(keep)} glyphs added to {len(m['label'])} from {base} in {out}")


if __name__ == "__main__":
    if sys.argv[1] == "--outliers":
        outliers(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]))
    else:
        augment(sys.argv[1], Path(sys.argv[2]), sys.argv[3], sys.argv[4])
