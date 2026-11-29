"""Cut one daily-record page into rows and cells."""
from pathlib import Path
import numpy as np
import layout

ROOT = Path(__file__).resolve().parents[2]
WIN = 24  # half-height of the window cut around a row centre


def load_page(cfg, pcfg):
    path = ROOT / cfg["image_pattern"].format(leaf=pcfg["leaf"])
    g = layout.load_gray(path)
    rot, u = layout.upright(g)
    u, angle = layout.deskew(u)
    return u, {"rotation": rot, "deskew_deg": angle}


def geometry(u, pcfg):
    ncol = len(pcfg["columns"])
    xs, _ = layout.column_lines(u, ncol)
    if len(xs) != ncol:
        raise ValueError(f"{pcfg['month']}: found {len(xs)} column lines, expected {ncol}")
    widths = np.diff(xs)
    if widths.min() < 85:
        raise ValueError(f"{pcfg['month']}: implausible column width {widths.min()} in {xs}")
    left = max(xs[0] - 700, 0)
    bounds = [(left, xs[0])] + list(zip(xs[:-1], xs[1:]))
    centers = layout.row_centers(u, left, xs[-1], 150, u.shape[0] - 30)
    drift = [0.0] + layout.column_drift(u, bounds[1:], centers, 150, u.shape[0] - 30)
    return bounds, centers, drift


def cell_window(u, bound, cy, pad_l=4, pad_r=3):
    """Window around a row centre; returns (image, cy in window coords)."""
    x0, x1 = bound
    y0 = max(int(round(cy)) - WIN, 0)
    return u[y0:int(round(cy)) + WIN + 1, x0 + pad_l:x1 - pad_r], cy - y0
