"""Cut every table cell on the configured pages into glyphs.

    python3 scripts/ocr/extract_glyphs.py scripts/ocr/layouts/mpls_1892.json

Writes data/interim/ocr/<source_id>/glyphs.npz: one record per glyph with its
page/row/column position, feature vector and fraction-part features, plus a
small rendered image per glyph for review montages, and geometry.json with the
detected rotation, deskew angle, column lines, row centres and column drift.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import glyphs  # noqa: E402
from classify import knn  # noqa: E402
import page  # noqa: E402

DATE_TAIL = 700  # px of the date column, left of its rule: month name and day number


def main(cfg_path):
    cfg = json.load(open(cfg_path))
    for k, v in cfg.get("glyph_params", {}).items():  # typeface-specific segmentation settings
        setattr(glyphs, k, v)
    if cfg.get("split_model"):
        sm = np.load(page.ROOT / cfg["split_model"])
        strain, slab = sm["feat"].astype(np.float32), sm["label"].astype(object)

        def is_pair(lab, g, line):
            return knn(strain, slab, glyphs.feature(lab, g, line)[None])[0][0] == "W"
        glyphs.SPLITTER = (int(sm["min_w"]), is_pair)
    merge_model = cfg.get("merge_model", cfg.get("glyph_model", ""))  # a layout may merge with a base model
    if cfg.get("merge_fractions_with_model") and (page.ROOT / merge_model).exists():
        gm = np.load(page.ROOT / merge_model)
        mtrain, mlab = gm["feat"].astype(np.float32), gm["label"].astype(object)

        def is_fraction(lab, g, line):
            lbl, _, vote = knn(mtrain, mlab, glyphs.feature(lab, g, line)[None])
            return "/" in str(lbl[0]) and vote[0] >= 0.8
        glyphs.MERGER = is_fraction
    out_dir = page.ROOT / "data/interim/ocr" / cfg["source_id"]
    out_dir.mkdir(parents=True, exist_ok=True)
    recs, feats, parts, imgs, geom = [], [], [], [], {}
    for p in cfg["pages"]:
        u, meta = page.load_page(cfg, p)
        bounds, centers, drift = page.geometry(u, p, cfg)
        geom[p["month"]] = {**meta, "column_lines": [b[1] for b in bounds], "row_centers": centers, "column_drift": drift}
        for ri, cy in enumerate(centers):
            for ci, (b, col) in enumerate(zip(bounds, p["columns"])):
                if col == "blank":
                    continue
                if col == "date":
                    b = (max(b[1] - cfg.get("date_tail", DATE_TAIL), 0), b[1])
                win, wcy = page.cell_window(u, b, cy + drift[ci], *p.get("cell_pad", cfg.get("cell_pad", (4, 3))))  # a page may override
                glyphs.CELL_COLUMN = col  # used only by the opt-in INT_RUNS
                if cfg.get("cell_clip"):
                    # blank the window above cy - a and below cy + b: on tightly set pages a fraction
                    # can touch the one in the row above or below, joining the two into one component
                    a, bb = cfg["cell_clip"]
                    win = win.copy()
                    win[:max(int(round(wcy - a)), 0)] = 255
                    win[int(round(wcy + bb)) + 1:] = 255
                gs, lab, line = glyphs.segment(win, wcy)
                for gi, g in enumerate(gs):
                    recs.append((p["month"], p["page"], ri, ci, gi, g["x0"] + b[0], g["x1"] + b[0]))
                    feats.append(glyphs.feature(lab, g, line))
                    num, den = glyphs.fraction_parts(win, lab, g, line)
                    parts.append(np.concatenate([num, den]))
                    im = glyphs.render(win, lab, g, line, scale=2)
                    pad = np.full((64, 70), 255, np.uint8)
                    pad[: min(64, im.shape[0]), : min(70, im.shape[1])] = im[:64, :70]
                    imgs.append(pad)
        print(p["month"], meta, f"{len(centers)} rows", f"{len(recs)} glyphs so far", flush=True)
    rec = np.array(recs, dtype=[("month", "U7"), ("page", "i4"), ("row", "i4"), ("col", "i4"), ("gi", "i4"), ("x0", "i4"), ("x1", "i4")])
    np.savez_compressed(out_dir / "glyphs.npz", rec=rec, feat=np.array(feats, np.float32),
                        parts=np.array(parts, np.float32), img=np.array(imgs, np.uint8))
    json.dump(geom, open(out_dir / "geometry.json", "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
