"""Build a glyph model for a new typeface by labelling clusters by eye.

Step 1, cluster every glyph and draw one row of samples per cluster:

    python3 scripts/ocr/label_glyphs.py cluster <glyphs.npz> <work_dir> [k]

Step 2, write <work_dir>/cluster_labels.json mapping cluster id -> label
('0'-'9', ',', '.', '-', 'F' for any printed fraction, '(' / ')' for broken
halves of a 0, 'x' for letters and rules, '?' for mixed clusters to leave out
of training). Then split the fractions into numerator and denominator
clusters:

    python3 scripts/ocr/label_glyphs.py fractions <glyphs.npz> <work_dir>

Step 3, write <work_dir>/numerator_labels.json and denominator_labels.json
(cluster id -> '1','3','5','7' / '2','4','8' or '?'), then build the model.
Every glyph is labelled by 5-NN from the clean clusters, fractions by 7-NN on
their numerator and denominator, and one contact sheet per fraction class is
written for checking every fraction by eye. Wrong ones go into
<work_dir>/glyph_fixes.csv (month,row,col,glyph,label) and the step is re-run:

    python3 scripts/ocr/label_glyphs.py model <glyphs.npz> <work_dir> <model.npz>

Instead of step 3's numerator / denominator clusters, the fractions can be
clustered whole (`fracwhole <glyphs.npz> <work_dir> [k]`, then
<work_dir>/fraction_labels.json: cluster id -> '1/8' ... '7/8' or '?').
"""
import csv
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classify import knn  # noqa: E402
from review_glyphs import sheet  # noqa: E402


def montage(z, idx_by_cluster, path, per=14):
    rows = []
    for k, idx in idx_by_cluster:
        pick = idx[:per]
        tiles = [cv2.copyMakeBorder(z["img"][i][:64, :70], 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=128) for i in pick]
        while len(tiles) < per:
            tiles.append(np.full((66, 72), 255, np.uint8))
        row = cv2.copyMakeBorder(np.hstack(tiles), 0, 0, 90, 0, cv2.BORDER_CONSTANT, value=255)
        cv2.putText(row, f"{k}:{len(idx)}", (2, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.6, 0, 1)
        rows.append(row)
    for s in range(0, len(rows), 20):
        cv2.imwrite(str(path).replace(".png", f"_{s // 20}.png"), np.vstack(rows[s:s + 20]))


def kmeans(X, k, seed=0):
    cv2.setRNGSeed(seed)
    _, lab, cent = cv2.kmeans(X.astype(np.float32), k, None, (3, 50, 0.01), 3, cv2.KMEANS_PP_CENTERS)
    return lab.ravel(), cent


def ordered(X, lab, cent, k, rng):
    out = []
    for c in np.argsort([-np.sum(lab == j) for j in range(k)]):
        idx = np.where(lab == c)[0]
        near = idx[np.argsort(np.linalg.norm(X[idx] - cent[c], axis=1))][:7]
        rest = rng.choice(idx, min(7, len(idx)), replace=False)
        out.append((int(c), np.concatenate([near, rest])))
    return out


def cmd_cluster(gpath, wdir, k=140):
    z = dict(np.load(gpath))  # load once: indexing an NpzFile re-reads the array
    lab, cent = kmeans(z["feat"], k)
    np.save(wdir / "clusters.npy", lab)
    montage(z, ordered(z["feat"], lab, cent, k, np.random.RandomState(0)), wdir / "clusters.png")


def fraction_mask(z, wdir):
    lab = np.load(wdir / "clusters.npy")
    L = {int(a): b for a, b in json.load(open(wdir / "cluster_labels.json")).items()}
    y = np.array([L[int(c)] for c in lab], dtype=object)
    tr = y != "?"
    pred, _, _ = knn(z["feat"][tr], y[tr], z["feat"])
    return pred


def cmd_fractions(gpath, wdir):
    z = dict(np.load(gpath))  # load once: indexing an NpzFile re-reads the array
    pred = fraction_mask(z, wdir)
    F = np.where(pred == "F")[0]
    np.save(wdir / "fraction_index.npy", F)
    half = z["parts"].shape[1] // 2
    for name, sl, k in (("numerator", slice(0, half), 16), ("denominator", slice(half, None), 12)):
        X = z["parts"][F][:, sl]
        lab, cent = kmeans(X, k, 1)
        np.save(wdir / f"{name}_clusters.npy", lab)
        groups = [(c, np.random.RandomState(c).permutation(np.where(lab == c)[0])) for c in range(k)]
        montage(z, [(c, F[i]) for c, i in groups], wdir / f"{name}.png")


def cmd_fracwhole(gpath, wdir, k=60):
    """Cluster the fraction glyphs on their whole-glyph features instead of
    numerator / denominator crops (MPLS 1899-1900: bold and light fractions
    mixed, where the crops cluster badly). Write <work_dir>/fraction_labels.json
    (cluster id -> '1/8' ... '7/8', '?', or any other glyph label for a cluster
    that is not a fraction, e.g. 'W' for touching digit pairs); `model` then uses it."""
    z = dict(np.load(gpath))  # load once: indexing an NpzFile re-reads the array
    pred = fraction_mask(z, wdir)
    F = np.where(pred == "F")[0]
    np.save(wdir / "fraction_index.npy", F)
    lab, cent = kmeans(z["feat"][F], k, 1)
    np.save(wdir / "fraction_clusters.npy", lab)
    montage(z, [(c, F[i]) for c, i in ordered(z["feat"][F], lab, cent, k, np.random.RandomState(0))],
            wdir / "fraction.png")


def cmd_model(gpath, wdir, mpath, cap=150, fcap=400):
    z = dict(np.load(gpath))  # load once: indexing an NpzFile re-reads the array
    rec = z["rec"]
    pred = fraction_mask(z, wdir)
    F = np.load(wdir / "fraction_index.npy")
    half = z["parts"].shape[1] // 2
    parts = {}
    whole = (wdir / "fraction_labels.json").exists()  # from `fracwhole`
    for name, sl in () if whole else (("numerator", slice(0, half)), ("denominator", slice(half, None))):
        lab = np.load(wdir / f"{name}_clusters.npy")
        L = {int(a): b for a, b in json.load(open(wdir / f"{name}_labels.json")).items()}
        y = np.array([L[int(c)] for c in lab], dtype=object)
        X = z["parts"][F][:, sl]
        p, _, _ = knn(X[y != "?"], y[y != "?"], X, 7)
        parts[name] = p
    label = pred.astype(object).copy()
    if whole:
        L = {int(a): b for a, b in json.load(open(wdir / "fraction_labels.json")).items()}
        y = np.array([L[int(c)] for c in np.load(wdir / "fraction_clusters.npy")], dtype=object)
        X = z["feat"][F]
        label[F], _, _ = knn(X[y != "?"], y[y != "?"], X, 7)
    else:
        label[F] = [f"{a}/{b}" for a, b in zip(parts["numerator"], parts["denominator"])]
    fixes = wdir / "glyph_fixes.csv"
    if fixes.exists():
        key = {(str(r["month"]), int(r["row"]), int(r["col"]), int(r["gi"])): i for i, r in enumerate(rec)}
        for r in csv.DictReader(open(fixes)):
            label[key[(r["month"], int(r["row"]), int(r["col"]), int(r["glyph"]))]] = r["label"]
    # one sheet per fraction class, every glyph, captioned for glyph_fixes.csv
    fr = np.array(["/" in str(l) for l in label])
    for cls in sorted(set(label[fr])):
        idx = np.where(label == cls)[0]
        for s in range(0, len(idx), 192):
            part = idx[s:s + 192]
            caps = [f"{rec[i]['month'][5:]}.{rec[i]['row']}.{rec[i]['col']}.{rec[i]['gi']}" for i in part]
            sheet(z["img"][part], caps, wdir / f"fraction_{cls.replace('/', '-').replace(' ', '_')}_{s // 192}.png")
    rng = np.random.RandomState(0)
    keep = []
    for c in sorted(set(label.astype(str))):
        idx = np.where(label.astype(str) == c)[0]
        keep += list(rng.choice(idx, min(fcap if "/" in c else cap, len(idx)), replace=False))
    keep = np.array(sorted(keep))
    np.savez_compressed(mpath, feat=z["feat"][keep].astype(np.float16), parts=z["parts"][keep].astype(np.float16),
                        label=label[keep].astype(str))
    u, n = np.unique(label.astype(str), return_counts=True)
    print(dict(zip(u, n)), f"-> {len(keep)} training glyphs in {mpath}")


def cmd_splitmodel(gpath, wdir, mpath, min_w=26):
    """Model telling touching digit pairs ('W' clusters) from single wide
    glyphs ('@', fractions), for extract_glyphs' split step."""
    z = dict(np.load(gpath))  # load once: indexing an NpzFile re-reads the array
    rec, feat = z["rec"], z["feat"]
    lab = np.load(wdir / "clusters.npy")
    L = {int(a): b for a, b in json.load(open(wdir / "cluster_labels.json")).items()}
    y = np.array([L[int(c)] for c in lab], dtype=object)
    wide = (rec["x1"] - rec["x0"] >= min_w) & (y != "?")
    lbl = np.where(y[wide] == "W", "W", "keep")
    np.savez_compressed(mpath, feat=feat[wide].astype(np.float16), label=lbl.astype(str), min_w=min_w)
    print(dict(zip(*np.unique(lbl, return_counts=True))), "->", mpath)


if __name__ == "__main__":
    cmd, g, w = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    w.mkdir(parents=True, exist_ok=True)
    if cmd == "cluster":
        cmd_cluster(g, w, int(sys.argv[4]) if len(sys.argv) > 4 else 140)
    elif cmd == "fractions":
        cmd_fractions(g, w)
    elif cmd == "fracwhole":
        cmd_fracwhole(g, w, int(sys.argv[4]) if len(sys.argv) > 4 else 60)
    elif cmd == "model":
        cmd_model(g, w, sys.argv[4])
    elif cmd == "splitmodel":
        cmd_splitmodel(g, w, sys.argv[4])
