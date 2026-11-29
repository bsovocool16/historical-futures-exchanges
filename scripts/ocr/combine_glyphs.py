"""Concatenate several volumes' glyph dumps so one typeface model can be
labelled across them (used for Chicago 1888-1891, one shared model).

    python3 scripts/ocr/combine_glyphs.py data/interim/ocr/cbot1888_91/glyphs.npz \
        annualreportoftr3118chic annualreportoftr3218chic annualreportoftr3318chic annualreportoftr3418chic

Run extract_glyphs.py on each layout first. Records keep their month, so they
stay unique across volumes of different years.
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def main(out, ids):
    zs = [np.load(ROOT / "data/interim/ocr" / i / "glyphs.npz") for i in ids]
    out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, **{k: np.concatenate([z[k] for z in zs]) for k in zs[0].files})
    print(sum(len(z["rec"]) for z in zs), "glyphs ->", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
