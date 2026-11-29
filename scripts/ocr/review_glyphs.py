"""Contact sheets for checking classified glyphs by eye.

    python3 scripts/ocr/review_glyphs.py <glyphs.npz> <model.npz> <out_dir> [labels...]

One PNG per label (split into sheets of 192), each tile captioned with
month/row/col/glyph so a wrong one can be corrected in the overrides file.
With --uncertain, only glyphs whose 5 neighbours did not all agree.
"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classify import classify, load_model  # noqa: E402


def sheet(imgs, caps, path, per_row=12):
    tiles = []
    for im, cap in zip(imgs, caps):
        t = cv2.copyMakeBorder(im[:56, :64], 0, 14, 0, 0, cv2.BORDER_CONSTANT, value=255)
        cv2.putText(t, cap, (1, 67), cv2.FONT_HERSHEY_PLAIN, 0.75, 0, 1)
        tiles.append(cv2.copyMakeBorder(t, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=160))
    while len(tiles) % per_row:
        tiles.append(np.full_like(tiles[0], 255))
    cv2.imwrite(str(path), np.vstack([np.hstack(tiles[r:r + per_row]) for r in range(0, len(tiles), per_row)]))


def main(gpath, mpath, out_dir, labels, uncertain=False):
    z = np.load(gpath)
    lab, dist, vote = classify(load_model(mpath), z["feat"], z["parts"])
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    rec = z["rec"]
    for L in labels:
        idx = np.where(lab == L)[0]
        if uncertain:
            idx = idx[vote[idx] < 1]
        for s in range(0, len(idx), 192):
            part = idx[s:s + 192]
            caps = [f"{rec[i]['month'][5:]}.{rec[i]['row']}.{rec[i]['col']}.{rec[i]['gi']}" for i in part]
            sheet(z["img"][part], caps, out / f"{L.replace('/', '-')}_{s // 192}.png")
    return lab


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0], args[1], args[2], args[3:], uncertain="--uncertain" in sys.argv)
