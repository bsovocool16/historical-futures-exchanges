"""Cut one daily-record page into rows and cells."""
from pathlib import Path
import cv2
import numpy as np
import layout

ROOT = Path(__file__).resolve().parents[2]
WIN = 24  # half-height of the window cut around a row centre


def load_page(cfg, pcfg):
    path = ROOT / cfg["image_pattern"].format(leaf=pcfg["leaf"])
    g = layout.load_gray(path)
    scale = pcfg.get("scale", cfg.get("scale", 1))  # a page scanned at another resolution sets its own
    if scale != 1:
        g = cv2.resize(g, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
    if cfg.get("normalize"):
        g = flatten(g)
    rot = cfg.get("rotation", "auto")
    if rot == "auto":
        rot, u = layout.upright(g)
    elif rot == "cw":
        u = cv2.rotate(g, cv2.ROTATE_90_CLOCKWISE)
    elif rot == "ccw":
        u = cv2.rotate(g, cv2.ROTATE_90_COUNTERCLOCKWISE)
    else:
        rot, u = "none", g
    u, angle = layout.deskew(u)
    return u, {"rotation": rot, "deskew_deg": angle}


def flatten(g):
    """Divide out the paper tone so the background is white (~250) on grey scans."""
    bg = cv2.dilate(g, cv2.getStructuringElement(cv2.MORPH_RECT, (25, 25)))
    bg = cv2.GaussianBlur(bg, (0, 0), 15)
    return np.clip(g.astype(np.float32) / np.maximum(bg, 1) * 255, 0, 255).astype(np.uint8)


def table_rows(u, table_index=0, min_rows=18, max_gap=45):
    """Row centres of the table_index-th block of >= min_rows evenly spaced
    text rows on a page holding several tables one above the other."""
    c = layout.row_centers(u, 60, u.shape[1] - 30, 150, u.shape[0] - 30)
    groups = [[c[0]]]
    for a, b in zip(c[:-1], c[1:]):
        if b - a < max_gap:
            groups[-1].append(b)
        else:
            groups.append([b])
    return [g for g in groups if len(g) >= min_rows][table_index]


def strong_rule_geometry(u, pcfg, cfg):
    """Grid for portrait pages with stacked tables: column rules are the long
    rules that start in the table header; the last column's unruled right
    edge is placed one typical column width further on."""
    ncol = len(pcfg["columns"])
    centers = table_rows(u, cfg.get("table_index", 0))
    y0, y1 = int(centers[0] - 20), int(centers[-1] + 20)
    hy = max(y0 - 300, 0)
    rules = layout.vertical_rules(u[hy:y1])
    xs = [r["x"] for r in rules if r["total"] > 0.75 * (y1 - y0) and r["top"] < (y0 - hy) - 60]
    if len(xs) < ncol - 2:
        raise ValueError(f"{pcfg['month']}: found {len(xs)} strong rules, expected {ncol}")
    while len(xs) < ncol:
        xs.append(xs[-1] + int(np.median(np.diff(xs[-4:]))))
    xs = xs[:ncol]
    widths = np.diff(xs)
    if widths.min() < 85 or widths.max() > 1.5 * np.median(widths):
        raise ValueError(f"{pcfg['month']}: implausible column widths {list(widths)}")
    left = max(xs[0] - cfg.get("date_tail", 700), 0)
    bounds = [(left, xs[0])] + list(zip(xs[:-1], xs[1:]))
    drift = [0.0] + layout.column_drift(u, bounds[1:], centers, y0, y1)
    return bounds, centers, drift


def regular_geometry(u, pcfg, cfg):
    """Grid for tables whose columns all have the same printed width but whose
    rules are faint or dashed on some pages: fit x0 + k * pitch (pitch near
    cfg["col_pitch"]) to whatever rule fragments are found, weighting each
    fragment by its length."""
    ncol = len(pcfg["columns"])
    cands = layout.vertical_rules(u, min_total=60)
    xs_c = np.array([c["x"] for c in cands], float)
    wt = np.array([c["total"] for c in cands], float)
    p0 = cfg["col_pitch"]
    best = (-1, None, None)
    for pitch in np.arange(p0 - 3, p0 + 3.01, 0.25):
        for x in xs_c:
            for k in range(ncol):
                x0 = x - k * pitch
                if x0 < 150 or ("grid_x0" in pcfg and abs(x0 - pcfg["grid_x0"]) > 12):
                    continue  # grid_x0: hand-measured date rule for pages whose rules are too faint
                grid = x0 + pitch * np.arange(ncol)
                d = np.abs(xs_c[:, None] - grid[None, :]).min(1)
                score = (wt * np.exp(-0.5 * (d / 3.0) ** 2)).sum()
                if score > best[0]:
                    best = (score, x0, pitch)
    _, x0, pitch = best
    xs = [int(round(x0 + k * pitch)) for k in range(ncol)]
    if xs[-1] > u.shape[1]:
        raise ValueError(f"{pcfg['month']}: regular grid runs off the page: {xs}")
    left = max(xs[0] - cfg.get("date_tail", 700), 0)
    bounds = [(left, xs[0])] + list(zip(xs[:-1], xs[1:]))
    centers = layout.row_centers(u, left, xs[-1], 150, u.shape[0] - 30)
    drift = [0.0] + layout.column_drift(u, bounds[1:], centers, 150, u.shape[0] - 30)
    return bounds, centers, drift


def geometry(u, pcfg, cfg=None):
    if cfg and cfg.get("grid") == "strong_rules":
        return strong_rule_geometry(u, pcfg, cfg)
    if cfg and cfg.get("grid") == "regular":
        return regular_geometry(u, pcfg, cfg)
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
