"""Page geometry for rotated (landscape) daily-record tables.

Finds orientation, ruled column boundaries and text-line bands on a scanned
page image. All coordinates are in the rotated (upright-text) image.
"""
import cv2
import numpy as np
import pytesseract


def load_gray(path):
    im = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if im is None:
        raise FileNotFoundError(path)
    return im


def upright(gray):
    """Rotate a sideways table page so its text reads left to right.

    Tries both quarter turns and keeps the one whose top strip OCRs to more
    dictionary-like words (the table title runs along the long edge)."""
    if gray.shape[1] > gray.shape[0]:
        cands = {"none": gray, "180": cv2.rotate(gray, cv2.ROTATE_180)}
    else:
        cands = {"cw": cv2.rotate(gray, cv2.ROTATE_90_CLOCKWISE),
                 "ccw": cv2.rotate(gray, cv2.ROTATE_90_COUNTERCLOCKWISE)}
    best, score = None, -1
    for name, im in cands.items():
        strip = im[: im.shape[0] // 6]
        txt = pytesseract.image_to_string(strip, config="--psm 6")
        s = sum(w in txt.upper() for w in ("TABLE", "DAILY", "RECORD", "MARKET", "MONTH", "ANNEXED", "DATE"))
        if s > score:
            best, score = (name, im), s
    return best


def _runs(mask_1d, min_len=1):
    out, s = [], None
    for i, v in enumerate(mask_1d):
        if v and s is None:
            s = i
        elif not v and s is not None:
            if i - s >= min_len:
                out.append((s, i))
            s = None
    if s is not None and len(mask_1d) - s >= min_len:
        out.append((s, len(mask_1d)))
    return out


def vertical_rules(gray, min_total=120, contrast=25, offset=4):
    """x positions of printed vertical rules.

    Rules in these scans are faint and broken, so detect thin dark ridges,
    close small gaps, keep vertical segments >= 60 px, then cluster by x and
    keep clusters whose summed segment length is at least min_total."""
    g = gray.astype(np.int16)
    L, R = np.roll(g, offset, 1), np.roll(g, -offset, 1)
    ridge = (((L - g) > contrast) & ((R - g) > contrast)).astype(np.uint8) * 255
    ridge = cv2.morphologyEx(ridge, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 9)))
    ridge = cv2.morphologyEx(ridge, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 60)))
    n, _, st, _ = cv2.connectedComponentsWithStats(ridge)
    segs = sorted((int(s[0] + s[2] / 2), int(s[3]), int(s[1])) for s in st[1:] if s[3] >= 60)
    clusters = []
    for x, h, y in segs:
        if clusters and x - clusters[-1]["x1"] <= 6:
            c = clusters[-1]
            c["x1"] = x
            c["xs"].append((x, h))
            c["total"] += h
            c["ys"].append((y, y + h))
        else:
            clusters.append({"x0": x, "x1": x, "xs": [(x, h)], "total": h, "ys": [(y, y + h)]})
    out = []
    for c in clusters:
        if c["total"] >= min_total:
            x = int(round(sum(a * b for a, b in c["xs"]) / c["total"]))
            out.append({"x": x, "total": c["total"], "top": min(a for a, _ in c["ys"]), "bottom": max(b for _, b in c["ys"])})
    return out


def ink_mask(gray, thresh=200, dot_max=(5, 4)):
    """Binary ink mask with leader dots and specks removed."""
    bw = (gray < thresh).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(bw)
    keep = np.ones(n, bool)
    keep[0] = False
    for i in range(1, n):
        w, h = st[i, 2], st[i, 3]
        if w <= dot_max[0] and h <= dot_max[1]:
            keep[i] = False
    return keep[lab].astype(np.uint8), st, lab


def text_bands(gray, x0, x1, y0, y1, min_ink=15):
    """Horizontal text lines between y0 and y1, counting only glyph-sized
    components (10-30 px tall) inside x0..x1."""
    bw = (gray < 200).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(bw)
    ok = np.zeros(n, bool)
    for i in range(1, n):
        if 10 <= st[i, 3] <= 30 and st[i, 2] < 40:
            ok[i] = True
    m = ok[lab[y0:y1, x0:x1]]
    prof = m.sum(1) > min_ink
    bands = []
    for a, b in _runs(prof):
        a, b = a + y0, b + y0
        if bands and a - bands[-1][1] <= 3:
            bands[-1] = (bands[-1][0], b)
        else:
            bands.append((a, b))
    return [(a, b) for a, b in bands if b - a >= 10]


def column_lines(gray, n_lines=None, suppress=35):
    """Column boundary x positions (left to right), ending with the table's
    right edge.

    Stacked right-aligned digits (a column of 1s) also look like short rules,
    but they only start in the table body, while real rules start in the
    header. So: drop anything right of the page-edge rule, keep only the
    earliest-starting candidate within `suppress` px, then keep the n_lines
    candidates that start highest on the page (or, if n_lines is None, those
    starting above the first body text line)."""
    cands = vertical_rules(gray)
    edge = max(cands, key=lambda c: c["total"])
    cands = [c for c in cands if c["x"] <= edge["x"] + 5]
    cands.sort(key=lambda c: c["x"])
    kept = []
    for c in cands:
        if kept and c["x"] - kept[-1]["x"] <= suppress:
            if c["top"] < kept[-1]["top"]:
                kept[-1] = c
        else:
            kept.append(c)
    if n_lines is not None:
        kept = sorted(sorted(kept, key=lambda c: c["top"])[:n_lines], key=lambda c: c["x"])
    return [c["x"] for c in kept], kept


def row_centers(gray, x0, x1, y0, y1, min_score=1.0, min_sep=24, glyph_h=(14, 26)):
    """Vertical centres of text rows, from full-height glyphs (14-26 px tall).

    Rows on some pages are only ~21 px apart with no blank gap, so take a
    smoothed histogram of the vertical centres of digit-sized components and
    keep its peaks (greedily, highest first, at least min_sep apart)."""
    bw = (gray[y0:y1, x0:x1] < 200).astype(np.uint8)
    n, lab, st, cen = cv2.connectedComponentsWithStats(bw)
    hist = np.zeros(y1 - y0 + 1)
    for i in range(1, n):
        if glyph_h[0] <= st[i, 3] <= glyph_h[1] and 5 <= st[i, 2] <= 30:
            hist[int(round(st[i, 1] + st[i, 3] / 2))] += 1
    k = np.exp(-0.5 * (np.arange(-6, 7) / 2.0) ** 2)
    sm = np.convolve(hist, k / k.sum() * 3, mode="same")
    order = np.argsort(sm)[::-1]
    peaks = []
    for y in order:
        if sm[y] < min_score:
            break
        if all(abs(y - p) >= min_sep for p in peaks):
            peaks.append(y)
    return sorted(float(p + y0) for p in peaks)


def row_bands(centers, half=14):
    """Turn row centres into (top, bottom) bands split at midpoints."""
    out = []
    for i, c in enumerate(centers):
        top = c - half if i == 0 else max(c - half, (centers[i - 1] + c) / 2)
        bot = c + half if i == len(centers) - 1 else min(c + half, (centers[i + 1] + c) / 2)
        out.append((int(round(top)), int(round(bot))))
    return out


def deskew(gray, max_deg=1.5, step=0.05):
    """Rotate by the small angle that makes text rows sharpest (max variance
    of the horizontal ink profile). Returns (image, angle_degrees)."""
    small = cv2.resize(gray, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    bw = (small < 200).astype(np.float32)
    h, w = bw.shape
    best, best_a = -1, 0.0
    for a in np.arange(-max_deg, max_deg + 1e-9, step):
        M = cv2.getRotationMatrix2D((w / 2, h / 2), a, 1.0)
        r = cv2.warpAffine(bw, M, (w, h), flags=cv2.INTER_NEAREST)
        v = r.sum(1).var()
        if v > best:
            best, best_a = v, a
    if abs(best_a) < 1e-6:
        return gray, 0.0
    H, W = gray.shape
    M = cv2.getRotationMatrix2D((W / 2, H / 2), best_a, 1.0)
    out = cv2.warpAffine(gray, M, (W, H), flags=cv2.INTER_CUBIC, borderValue=255)
    return out, float(best_a)


def column_drift(gray, bounds, centers, y0, y1, max_step=10):
    """Per-column vertical offset of the text rows relative to `centers`.

    Some pages are sheared or curled, so a row sits up to one full row lower
    at the right edge than at the left. A single column cannot tell a shift of
    one row from no shift, so walk left to right and only allow each column to
    differ from its neighbour by at most max_step px."""
    c = np.asarray(centers)
    out = []
    prev = 0.0
    for (x0, x1) in bounds:
        bw = (gray[y0:y1, x0 + 4:x1 - 3] < 200).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(bw)
        cys = np.array([st[i, 1] + st[i, 3] / 2 + y0 for i in range(1, n)
                        if 14 <= st[i, 3] <= 26 and 5 <= st[i, 2] <= 30])
        if len(cys) < 5:
            out.append(prev)
            continue
        best, best_s = -1, prev
        for s in np.arange(prev - max_step, prev + max_step + 0.5, 0.5):
            d = np.abs(cys[:, None] - (c[None, :] + s)).min(1)
            score = np.exp(-0.5 * (d / 3.0) ** 2).sum()
            if score > best:
                best, best_s = score, s
        out.append(float(best_s))
        prev = float(best_s)
    return out
