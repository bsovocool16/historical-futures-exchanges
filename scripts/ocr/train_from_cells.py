"""Build a glyph model from cells read by hand (data/interim/hand/*.txt).

    python3 scripts/ocr/train_from_cells.py <layout.json> <hand.txt> <out_model.npz> [base_model.npz]

For every hand-read cell, the printed text is split into tokens (digits, fractions,
'-'); the cell's glyphs (minus leader dots and specks, as the current model reads
them) are labelled with those tokens when the counts agree. Cells whose segmentation
does not match the reading are skipped. The labelled glyphs, plus the base model's
rows if given, are capped per class and written as a new model. Prints how many
cells and glyphs were used.
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hand"))
from classify import classify, load_model  # noqa: E402
from hand_table import parse, to_ascii  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
TOK = re.compile(r"[1357]/8|[13]/4|1/2|\d|-")


def main(cfg_path, hand_path, out, base=None):
    cfg = json.load(open(cfg_path))
    z = dict(np.load(ROOT / "data/interim/ocr" / cfg["source_id"] / "glyphs.npz"))
    rec = z["rec"]
    cur, _, _ = classify(load_model(ROOT / (base or cfg["glyph_model"])), z["feat"], z["parts"])
    by_cell = defaultdict(list)
    for i, r in enumerate(rec):
        by_cell[(str(r["month"]), int(r["row"]), int(r["col"]))].append(i)
    H = parse(hand_path)
    labels, used, tried = {}, 0, 0
    for month, p in H.items():
        for row, vals in p["rows"].items():
            for c, v in zip(p["cols"][1:], vals[1:]):
                if v in ("-", "?"):
                    continue
                toks = TOK.findall(to_ascii(v).rstrip("!BSN"))
                idx = sorted(by_cell.get((month, row, c), []), key=lambda i: rec[i]["gi"])
                w = rec["x1"] - rec["x0"]
                idx = [i for i in idx if not (cur[i] in (".", "x") and w[i] < 9)]
                tried += 1
                if len(idx) != len(toks):
                    continue
                used += 1
                for i, t in zip(idx, toks):
                    labels[i] = t
    keep_i = np.array(sorted(labels))
    lab = np.array([labels[i] for i in keep_i], dtype=object)
    feat, parts = z["feat"][keep_i], z["parts"][keep_i]
    # dots and junk from the current model's confident readings, so leaders are still recognised
    junk = np.where(np.isin(cur, [".", "x"]))[0]
    junk = np.setdiff1d(junk, keep_i)
    rng = np.random.RandomState(0)
    junk = rng.choice(junk, min(600, len(junk)), replace=False)
    feat = np.vstack([feat, z["feat"][junk]])
    parts = np.vstack([parts, z["parts"][junk]])
    lab = np.concatenate([lab, cur[junk]])
    keep = []
    for cl in sorted(set(lab)):
        ii = np.where(lab == cl)[0]
        keep += list(rng.choice(ii, min(500 if "/" in cl else 300, len(ii)), replace=False))
    keep = np.array(sorted(keep))
    np.savez_compressed(ROOT / out, feat=feat[keep].astype(np.float16), parts=parts[keep].astype(np.float16),
                        label=lab[keep].astype(str))
    u, n = np.unique(lab[keep].astype(str), return_counts=True)
    print(f"{used}/{tried} hand cells matched their segmentation; model classes {dict(zip(u, n))}")


if __name__ == "__main__":
    main(*sys.argv[1:])
